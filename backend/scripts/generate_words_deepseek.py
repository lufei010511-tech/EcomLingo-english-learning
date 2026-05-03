#!/usr/bin/env python3
"""
使用 DeepSeek Chat API 批量生成「跨境电商 + 产品经理」英语词库，输出 JSON 供 import_words_json.py 导入。

环境变量:
  DEEPSEEK_API_KEY   必填（https://platform.deepseek.com/）

用法（在 backend 目录）:
  set DEEPSEEK_API_KEY=sk-...
  python scripts/generate_words_deepseek.py --target 5000 --batch 35 --out ../data/generated_words.json

可选:
  --resume           从 --out 已有文件继续累加（去重）
  --sleep 1.5        每批间隔秒数，降频防限流
  --max-batches 200  最多请求批次数（安全上限）
  --dry-run          只打印提示词，不请求 API

目标 5000～8000 词：约 target/batch 次调用（如 5000/35≈143 次），请预留时间与 API 额度。
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    import httpx
except ImportError:
    print("请先安装: pip install httpx")
    sys.exit(1)

API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"

ALLOWED_CATEGORIES = frozenset(
    {
        "电商运营",
        "产品开发",
        "物流仓储",
        "市场营销",
        "数据分析",
        "项目管理",
        "法律法规",
        "跨境基础",
    }
)

CATEGORY_ALIASES = {
    "技术开发": "产品开发",
    "技术": "产品开发",
    "运营": "电商运营",
    "物流": "物流仓储",
    "仓储": "物流仓储",
    "营销": "市场营销",
    "法务": "法律法规",
    "合规": "法律法规",
    "项目": "项目管理",
    "采购与供应链": "物流仓储",
    "供应链": "物流仓储",
    "平台运营": "电商运营",
    "增长与数据": "数据分析",
    "广告投放": "市场营销",
    "产品经理": "产品开发",
    "商业与财务": "数据分析",
    "市场与运营": "市场营销",
    "外贸": "物流仓储",
    "风控与支付": "数据分析",
}

# 轮换主题，减少重复语义空间
THEME_HINTS = [
    "亚马逊/多平台运营、Listing、跟卖、A+、品牌备案",
    "采购、供应商、MOQ、交期、质检、报关与关税",
    "海外仓、头程、尾程、承运商、轨迹、索赔",
    "广告投放、SEO、红人、联盟、转化率与漏斗",
    "数据看板、埋点、实验、归因、预测与报表",
    "PRD、路线图、敏捷、评审、需求优先级与干系人",
    "隐私、知识产权、合同条款、平台政策与处罚",
    "支付、风控、拒付、结算与多币种",
    "客服、工单、SLA、退换货与体验指标",
    "竞品分析、定价、促销、会员与复购",
]


def normalize_category(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return "跨境基础"
    if s in ALLOWED_CATEGORIES:
        return s
    if s in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[s]
    for a, b in CATEGORY_ALIASES.items():
        if a in s:
            return b
    return "跨境基础"


def parse_items_from_content(content: str) -> list[dict]:
    """解析模型返回的 JSON（支持 json_object 包一层）。"""
    content = content.strip()
    # 去掉可能的 markdown 代码块
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if m:
        content = m.group(1).strip()
    data = json.loads(content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("items", "words", "vocabulary", "data", "list"):
            v = data.get(k)
            if isinstance(v, list):
                return v
        # 单键对象
        if len(data) == 1:
            v = next(iter(data.values()))
            if isinstance(v, list):
                return v
    return []


def build_user_prompt(batch_size: int, category_focus: str | None, theme: str) -> str:
    cats = "、".join(sorted(ALLOWED_CATEGORIES - {"跨境基础"}))
    focus = f"本批请侧重「{category_focus}」相关术语，但仍可少量其它类。" if category_focus else ""
    return f"""请生成恰好 {batch_size} 个与跨境电商、产品经理、国际化业务相关的**英语词条**（可以是单词、缩写或固定搭配，不要中文词条名）。
{focus}
主题发散参考：{theme}

每个词条必须包含字段：
- word: 英文（主词，建议大写缩写如 SKU，普通词用小写短语亦可）
- phonetic: 英式或美式 IPA 音标字符串，如 /skuː/
- definition: 中文释义（简洁准确）
- example_sentence: 一句真实商务语境英文例句
- example_translation: 该例句的中文翻译
- category: 必须从以下选一：{cats}
- difficulty: 整数 1～5（1 最基础，5 最专业）

硬性要求：
1. 不要与常见教材重复堆砌简单词；优先业务场景用语。
2. 例句要自然，避免空泛。
3. 只输出一个 JSON 对象，格式严格如下（不要其它文字）：
{{"items":[{{"word":"...","phonetic":"...","definition":"...","example_sentence":"...","example_translation":"...","category":"...","difficulty":3}},...]}}
"""


def call_api(api_key: str, user_prompt: str, timeout: float = 120.0) -> str:
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "你是跨境电商与产品经理领域的双语术语专家。只输出合法 JSON，键名与结构必须与用户要求一致。",
            },
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.65,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    with httpx.Client(timeout=timeout) as client:
        r = client.post(API_URL, json=payload, headers=headers)
        r.raise_for_status()
        body = r.json()
    return body["choices"][0]["message"]["content"]


def dedupe_key(word: str) -> str:
    return re.sub(r"\s+", " ", word.strip().lower())


def normalize_item(raw: dict) -> dict | None:
    w = (raw.get("word") or "").strip()
    if not w or len(w) > 100:
        return None
    definition = (raw.get("definition") or raw.get("meaning") or "").strip()
    if not definition:
        return None
    try:
        d = int(raw.get("difficulty", 3))
        d = max(1, min(5, d))
    except (TypeError, ValueError):
        d = 3
    return {
        "word": w,
        "phonetic": (raw.get("phonetic") or "").strip()[:128] or None,
        "meaning": definition,
        "example": (raw.get("example_sentence") or raw.get("example") or "").strip() or None,
        "example_zh": (raw.get("example_translation") or raw.get("example_zh") or "").strip() or None,
        "category": normalize_category(raw.get("category")),
        "difficulty": d,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="DeepSeek 批量生成词库 JSON")
    parser.add_argument("--target", type=int, default=5000, help="目标词条数（去重后）")
    parser.add_argument("--batch", type=int, default=35, help="每批生成条数（建议 25～50）")
    parser.add_argument("--out", type=str, default="../data/generated_words.json", help="输出 JSON 路径")
    parser.add_argument("--sleep", type=float, default=1.5, help="批次间隔秒数")
    parser.add_argument("--max-batches", type=int, default=250, help="最多 API 调用次数")
    parser.add_argument("--resume", action="store_true", help="若 out 已存在则加载并继续")
    parser.add_argument("--dry-run", action="store_true", help="不调用 API")
    args = parser.parse_args()

    api_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not api_key and not args.dry_run:
        print("请设置环境变量 DEEPSEEK_API_KEY")
        sys.exit(1)

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    merged: list[dict] = []
    seen: set[str] = set()
    if args.resume and out_path.is_file():
        try:
            with out_path.open(encoding="utf-8") as f:
                merged = json.load(f)
            for x in merged:
                k = dedupe_key(x.get("word", ""))
                if k:
                    seen.add(k)
            print(f"已从 {out_path} 恢复 {len(merged)} 条（去重键 {len(seen)}）")
        except Exception as e:
            print(f"恢复失败，将从头开始: {e}")
            merged = []
            seen = set()

    categories_cycle = [
        "电商运营",
        "产品开发",
        "物流仓储",
        "市场营销",
        "数据分析",
        "项目管理",
        "法律法规",
        None,
    ]
    batch_i = 0
    while len(merged) < args.target and batch_i < args.max_batches:
        cat = categories_cycle[batch_i % len(categories_cycle)]
        theme = random.choice(THEME_HINTS)
        prompt = build_user_prompt(args.batch, cat, theme)
        if args.dry_run:
            print("--- dry-run prompt ---\n", prompt[:1200], "...")
            break

        for attempt in range(4):
            try:
                content = call_api(api_key, prompt)
                items = parse_items_from_content(content)
                added = 0
                for raw in items:
                    norm = normalize_item(raw)
                    if not norm:
                        continue
                    key = dedupe_key(norm["word"])
                    if key in seen:
                        continue
                    seen.add(key)
                    merged.append(norm)
                    added += 1
                batch_i += 1
                print(f"批次 {batch_i}: API 返回 {len(items)} 条，新增去重后 {added}，累计 {len(merged)}")
                with out_path.open("w", encoding="utf-8") as f:
                    json.dump(merged, f, ensure_ascii=False, indent=2)
                break
            except Exception as e:
                wait = 2**attempt
                print(f"批次失败 ({e})，{wait}s 后重试 ({attempt + 1}/4)")
                time.sleep(wait)
        else:
            print("连续失败，退出")
            sys.exit(1)

        if len(merged) >= args.target:
            break
        time.sleep(max(0.0, args.sleep))

    print(f"完成：共 {len(merged)} 条，已写入 {out_path}")
    print("下一步导入数据库（在 backend 目录）:")
    print(f"  python scripts/import_words_json.py {out_path}")


if __name__ == "__main__":
    main()
