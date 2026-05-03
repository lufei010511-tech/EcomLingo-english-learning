"""通义千问生成听说/场景语句库。"""

from __future__ import annotations

import random

from app.services.difficulty_mix import difficulty_counts_1_to_5
from app.services.qwen_common import parse_items_from_llm_content, qwen_chat_completion


def _generate_sentences_fixed_difficulty(
    *,
    theme: str,
    batch_size: int,
    difficulty: int,
    existing_library_note: str = "",
) -> list[dict]:
    user_prompt = f"""{existing_library_note}请生成恰好 {batch_size} 组与「{theme}」高度相关的职场英语听说练习句（跨境电商、产品经理、国际化协作场景）。

本批所有句子难度必须统一为 {difficulty}（整数 1～5，1 最基础 5 最难：句式复杂度、术语密度）。

必须遵守：不要重复生成语句库中已有的英文句（见上文【语句去重】列表，若有）；本批 items 内的 english 也须两两不同且不得与已收录句相同或仅微调。

每组必须包含字段：
- english: 一句自然、地道的商务英文（可含专业缩写如 SKU、MOQ，但不要整句只有缩写）
- chinese: 对应中文翻译，准确口语化
- keyword_hint: 字符串，简要解释句中关键术语（中英文对照），50～120 字为宜
- scene: 场景标签，4～12 个字，如「供应链管理」「广告投放」「需求评审」
- difficulty: 整数，且必须等于 {difficulty}

只输出一个 JSON 对象，格式严格如下（不要其它文字）：
{{"items":[{{"english":"...","chinese":"...","keyword_hint":"...","scene":"...","difficulty":{difficulty}}},...]}}
"""

    content = qwen_chat_completion(
        system="你是跨境电商与产品经理领域的双语商务口语教练。只输出合法 JSON，结构与用户要求一致。"
        "严格遵守去重：不得输出与已收录列表相同或几乎相同的 english，批内也不得重复。",
        user=user_prompt,
        temperature=0.65,
    )
    items = parse_items_from_llm_content(content)
    for it in items:
        it["difficulty"] = difficulty
    return items


def generate_sentences_batch(
    *,
    theme: str,
    batch_size: int,
    difficulty_weights: list[float] | None = None,
    existing_library_note: str = "",
) -> list[dict]:
    """生成一批中英对照句，按难度占比分档调用模型，字段与 sentences 表一致。"""
    weights = difficulty_weights if difficulty_weights is not None else [1.0, 1.0, 1.0, 1.0, 1.0]
    counts = difficulty_counts_1_to_5(batch_size, weights)
    merged: list[dict] = []
    for diff in sorted(counts.keys()):
        n = counts[diff]
        if n <= 0:
            continue
        merged.extend(
            _generate_sentences_fixed_difficulty(
                theme=theme,
                batch_size=n,
                difficulty=diff,
                existing_library_note=existing_library_note,
            )
        )
    random.shuffle(merged)
    return merged
