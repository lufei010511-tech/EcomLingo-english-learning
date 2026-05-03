"""
管理端 AI 生成词库/语句库时，拼装「已收录内容」提示片段，减少大模型重复生成。
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.sentence import Sentence
from app.models.word import Word

# 控制单次请求体积，避免撑爆上下文（与生成 batch 上限 5000 对齐；超长时由下方循环截断）
_MAX_WORD_ROWS = 5000
_MAX_WORD_JSON_CHARS = 26000
_MAX_SENTENCE_ROWS = 5000
_MAX_SENTENCES_IN_LIST = 2000
_MAX_SENTENCE_JSON_CHARS = 34000
_MAX_EN_SNIP = 240  # 单句在提示中的最大字符（过长则截断）


def build_existing_words_prompt_section(db: Session) -> str:
    """已收录英文词条（新近优先，同词不同大小写只保留先出现的一条）。"""
    rows = db.query(Word.word).order_by(Word.id.desc()).limit(_MAX_WORD_ROWS).all()
    words: list[str] = []
    seen: set[str] = set()
    for (w,) in rows:
        s = (w or "").strip()
        if not s:
            continue
        key = s.casefold()
        if key in seen:
            continue
        seen.add(key)
        words.append(s)

    if not words:
        return (
            "【词库去重】当前数据库中尚无已收录词条。"
            "请勿在本批 JSON 的 items 中出现相同的 word；亦避免仅大小写不同的重复项。\n\n"
        )

    blob = json.dumps(words, ensure_ascii=False)
    while len(blob) > _MAX_WORD_JSON_CHARS and len(words) > 150:
        words = words[: max(150, len(words) * 2 // 3)]
        blob = json.dumps(words, ensure_ascii=False)

    return (
        f"【词库去重】以下为当前词库中已收录的英文词条节选（按入库新近度，共 {len(words)} 条；"
        "不区分大小写视为同一词；库中可能尚有未列出的词）。\n"
        "严禁生成与下列任一词相同、或仅大小写/前后空格不同的 word；"
        "勿用仅加减复数、连字符等微调来规避上述列表。\n"
        f"{blob}\n\n"
    )


def build_existing_sentences_prompt_section(db: Session) -> str:
    """已收录英文原句（新近优先，整句不区分大小写去重）。"""
    rows = db.query(Sentence.english).order_by(Sentence.id.desc()).limit(_MAX_SENTENCE_ROWS).all()
    lines: list[str] = []
    seen: set[str] = set()
    for (en,) in rows:
        s = (en or "").strip().replace("\n", " ")
        if len(s) < 4:
            continue
        key = s.casefold()
        if key in seen:
            continue
        seen.add(key)
        if len(s) > _MAX_EN_SNIP:
            s = s[: _MAX_EN_SNIP - 1] + "…"
        lines.append(s)
        if len(lines) >= _MAX_SENTENCES_IN_LIST:
            break

    if not lines:
        return (
            "【语句去重】当前数据库中尚无已收录句子。"
            "请勿在本批 items 中输出相同或几乎相同的 english 句。\n\n"
        )

    blob = json.dumps(lines, ensure_ascii=False)
    while len(blob) > _MAX_SENTENCE_JSON_CHARS and len(lines) > 80:
        lines = lines[: max(80, len(lines) * 2 // 3)]
        blob = json.dumps(lines, ensure_ascii=False)

    return (
        f"【语句去重】以下为当前语句库已收录的英文原句节选（新近优先，共 {len(lines)} 条，部分已截断；"
        "库中可能尚有未列出项）。\n"
        "禁止输出与下列任一句全文相同、或仅替换个别词/微调语序的 english；"
        "须生成主题相关但表达方式明显不同的新句。\n"
        f"{blob}\n\n"
    )
