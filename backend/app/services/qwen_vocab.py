"""
通义千问（阿里云 DashScope）OpenAI 兼容接口生成词库。
文档：https://help.aliyun.com/zh/model-studio/developer-reference/use-qwen-by-calling-api
"""

from __future__ import annotations

import random

from app.services.difficulty_mix import difficulty_counts_1_to_5
from app.services.qwen_common import parse_items_from_llm_content, qwen_chat_completion


def _generate_vocab_fixed_difficulty(
    *,
    theme: str,
    batch_size: int,
    difficulty: int,
    existing_library_note: str = "",
) -> list[dict]:
    cats = "、".join(
        sorted(
            {
                "电商运营",
                "产品开发",
                "物流仓储",
                "市场营销",
                "数据分析",
                "项目管理",
                "法律法规",
            }
        )
    )

    user_prompt = f"""{existing_library_note}请生成恰好 {batch_size} 个与「{theme}」高度相关的英语词条（跨境电商、产品经理、国际化业务均可；词条为英文单词、缩写或固定搭配）。

本批所有词条难度必须统一为 {difficulty}（整数 1～5，1 最基础 5 最专业）。

必须遵守：不要重复生成词库中已有的词条（见上文【词库去重】列表，若有）；本批 items 内的 word 也须两两不同。

每个词条必须包含字段：
- word: 英文
- phonetic: IPA 音标字符串
- definition: 中文释义（简洁准确）
- example_sentence: 一句真实商务英文例句
- example_translation: 例句中文翻译
- category: 必须从以下选一：{cats}
- difficulty: 整数，且必须等于 {difficulty}

只输出一个 JSON 对象，格式严格如下（不要其它文字）：
{{"items":[{{"word":"...","phonetic":"...","definition":"...","example_sentence":"...","example_translation":"...","category":"...","difficulty":{difficulty}}},...]}}
"""

    content = qwen_chat_completion(
        system="你是跨境电商与产品经理领域的双语术语专家。只输出合法 JSON，结构与用户要求一致。"
        "严格遵守去重：不得输出已收录列表中的 word，批内也不得重复。",
        user=user_prompt,
        temperature=0.65,
    )
    items = parse_items_from_llm_content(content)
    for it in items:
        it["difficulty"] = difficulty
    return items


def generate_vocab_batch(
    *,
    theme: str,
    batch_size: int,
    difficulty_weights: list[float] | None = None,
    existing_library_note: str = "",
) -> list[dict]:
    """调用千问按难度占比生成一批词条，返回原始 dict 列表（字段与导入脚本一致）。"""
    weights = difficulty_weights if difficulty_weights is not None else [1.0, 1.0, 1.0, 1.0, 1.0]
    counts = difficulty_counts_1_to_5(batch_size, weights)
    merged: list[dict] = []
    for diff in sorted(counts.keys()):
        n = counts[diff]
        if n <= 0:
            continue
        merged.extend(
            _generate_vocab_fixed_difficulty(
                theme=theme,
                batch_size=n,
                difficulty=diff,
                existing_library_note=existing_library_note,
            )
        )
    random.shuffle(merged)
    return merged
