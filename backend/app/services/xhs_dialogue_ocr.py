"""
图片 OCR + 对话行解析（中英分页对齐）。
使用 rapidocr-onnxruntime，避免引入 torch 大依赖。
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from typing import Any

import httpx
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

TITLE_PATTERNS = [
    re.compile(r"请用英语说出这段对话"),
    re.compile(r"请用英文说出这段对话"),
]

# 角色：台词（全角或半角冒号）；允许英文名含 . ·（如 Mr. Mark）
LINE_RE = re.compile(
    r"^\s*([A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff.·\u00b7 \u3000]{0,31})\s*[：:]\s*(.+)\s*$",
    re.MULTILINE,
)

# 判断一行是否「新的一轮角色行」（避免把折行续句当成新说话人）
_SPEAKER_LINE_START = re.compile(
    r"^\s*[A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff.·\u00b7 \u3000]{0,31}\s*[：:]"
)


@dataclass
class ParsedSlide:
    raw_text: str
    lines: list[tuple[str, str]]  # speaker, text


def _get_ocr_engine() -> Any:
    try:
        from rapidocr_onnxruntime import RapidOCR

        return RapidOCR()
    except ImportError as e:
        raise RuntimeError(
            "未安装 rapidocr-onnxruntime，请执行: pip install rapidocr-onnxruntime"
        ) from e


_ocr_singleton: Any = None


def get_ocr() -> Any:
    global _ocr_singleton
    if _ocr_singleton is None:
        _ocr_singleton = _get_ocr_engine()
    return _ocr_singleton


def download_image(url: str, max_bytes: int = 8_000_000, timeout: float = 60.0) -> bytes:
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        r = client.get(url)
        r.raise_for_status()
        if len(r.content) > max_bytes:
            raise ValueError("图片过大")
        return r.content


def ocr_image_bytes(img_bytes: bytes) -> str:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    arr = np.array(img)
    engine = get_ocr()
    result, _ = engine(arr)
    if not result:
        return ""
    # result: list of [box, text, score]
    lines = [str(item[1]).strip() for item in result if len(item) > 1 and item[1]]
    return "\n".join(lines)


def strip_title(text: str) -> str:
    t = text.strip()
    for pat in TITLE_PATTERNS:
        t = pat.sub("", t)
    # 去掉页码如 1/3
    t = re.sub(r"\b\d+\s*/\s*\d+\b", "", t)
    return t.strip()


def merge_ocr_line_breaks(text: str) -> str:
    """
    OCR 常把同一句台词拆成多行；无「角色：」前缀的行拼到上一行末尾（解决换行后内容断开）。
    """
    raw = text.replace("\r\n", "\n").split("\n")
    merged: list[str] = []
    for line in raw:
        s = line.strip()
        if not s:
            continue
        if _SPEAKER_LINE_START.match(s):
            merged.append(s)
        elif merged:
            prev = merged[-1].rstrip()
            # 中英混排：汉字与汉字直接拼接，拉丁与拉丁之间加空格
            if prev and s:
                a, b = prev[-1], s[0]
                cjk_a = "\u4e00" <= a <= "\u9fff"
                cjk_b = "\u4e00" <= b <= "\u9fff"
                sep = "" if (cjk_a and cjk_b) else " "
                merged[-1] = prev + sep + s
            else:
                merged[-1] = prev + s
        else:
            merged.append(s)
    return "\n".join(merged)


def parse_dialogue_lines(body: str) -> list[tuple[str, str]]:
    body = strip_title(body)
    body = merge_ocr_line_breaks(body)
    lines: list[tuple[str, str]] = []
    for m in LINE_RE.finditer(body):
        sp, content = m.group(1).strip(), m.group(2).strip()
        # 台词内部多余空白压成单空格，但保留语义
        content = re.sub(r"[ \t]+", " ", content)
        content = re.sub(r"\n+", " ", content).strip()
        if sp and content:
            lines.append((sp, content))
    return lines


def cjk_ratio(s: str) -> float:
    if not s:
        return 0.0
    n = sum(1 for c in s if "\u4e00" <= c <= "\u9fff")
    return n / max(1, len(s))


def classify_slide(lines: list[tuple[str, str]]) -> str:
    """返回 zh | en | mixed"""
    if not lines:
        return "mixed"
    joined = " ".join(x[1] for x in lines)
    r = cjk_ratio(joined)
    if r > 0.25:
        return "zh"
    if r < 0.08:
        return "en"
    return "mixed"


def merge_slides_to_turns(slides: list[ParsedSlide]) -> tuple[list[dict[str, Any]], str]:
    """
    将多页 OCR 结果合并为轮次。
    策略：按 slide 顺序，中文页与英文页交替或前 N 页中文后 M 页英文；按 turn_index 对齐。
    """
    zh_lines: list[tuple[str, str]] = []
    en_lines: list[tuple[str, str]] = []
    mixed_zh: list[tuple[str, str]] = []
    mixed_en: list[tuple[str, str]] = []

    for s in slides:
        kind = classify_slide(s.lines)
        if kind == "zh":
            zh_lines.extend(s.lines)
        elif kind == "en":
            en_lines.extend(s.lines)
        else:
            for sp, tx in s.lines:
                if cjk_ratio(tx) > 0.2:
                    mixed_zh.append((sp, tx))
                else:
                    mixed_en.append((sp, tx))

    if not zh_lines:
        zh_lines = mixed_zh
    if not en_lines:
        en_lines = mixed_en

    n = max(len(zh_lines), len(en_lines))
    if n == 0:
        return [], "failed"

    turns: list[dict[str, Any]] = []
    status = "ocr_done"
    for i in range(n):
        sp_z, t_z = zh_lines[i] if i < len(zh_lines) else ("", "")
        sp_e, t_e = en_lines[i] if i < len(en_lines) else ("", "")
        speaker = sp_z or sp_e
        if sp_z and sp_e and sp_z != sp_e:
            speaker = sp_z
        turns.append(
            {
                "turn_index": i,
                "speaker": speaker,
                "text_zh": t_z,
                "text_en": t_e,
            }
        )
    if len(zh_lines) != len(en_lines) and zh_lines and en_lines:
        status = "partial"
    if not en_lines or not zh_lines:
        status = "partial"
    return turns, status
