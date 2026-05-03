"""
用户「学习场景」（产品经理 / 跨境电商 / 职场沟通）与词库 category、听说句子的匹配规则。
管理员可通过环境变量 LEARNING_SCENE_FILTER_MAP_JSON 覆盖默认映射（JSON 对象）。
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.sentence import Sentence
from app.models.user import User

# 默认：与 settings.learning_scene_options 中的名称一致；子串匹配句子 scene/中英正文（小写比较英文）
DEFAULT_LEARNING_SCENE_FILTER_MAP: dict[str, dict[str, list[str]]] = {
    "产品经理": {
        "word_categories": ["产品开发", "项目管理", "数据分析"],
        "sentence_substrings": [
            "产品管理",
            "增长",
            "用户",
            "需求",
            "迭代",
            "PRD",
            "roadmap",
            "backlog",
            "feature",
        ],
    },
    "跨境电商": {
        "word_categories": ["电商运营", "物流仓储", "跨境基础", "法律法规"],
        "sentence_substrings": [
            "供应链",
            "跨境",
            "物流",
            "电商运营",
            "清关",
            "关税",
            "海外",
            "履约",
            "SKU",
            "发货",
            "仓储",
            "报关",
        ],
    },
    "职场沟通": {
        "word_categories": ["市场营销", "项目管理", "数据分析"],
        "sentence_substrings": [
            "沟通",
            "会议",
            "协作",
            "汇报",
            "客户",
            "对接",
            "邮件",
            "谈判",
            "stakeholder",
            "meeting",
            "align",
            "feedback",
        ],
    },
}


def _effective_filter_map() -> dict[str, dict[str, list[str]]]:
    raw = (getattr(settings, "learning_scene_filter_map_json", None) or "").strip()
    if not raw:
        return {k: dict(v) for k, v in DEFAULT_LEARNING_SCENE_FILTER_MAP.items()}
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return {k: dict(v) for k, v in DEFAULT_LEARNING_SCENE_FILTER_MAP.items()}
        out: dict[str, dict[str, list[str]]] = {}
        for key, val in data.items():
            if not isinstance(val, dict):
                continue
            k = str(key).strip()
            if not k:
                continue
            wc = val.get("word_categories")
            ss = val.get("sentence_substrings")
            out[k] = {
                "word_categories": [str(x).strip() for x in (wc or []) if str(x).strip()],
                "sentence_substrings": [str(x).strip() for x in (ss or []) if str(x).strip()],
            }
        return out if out else {k: dict(v) for k, v in DEFAULT_LEARNING_SCENE_FILTER_MAP.items()}
    except (TypeError, ValueError, json.JSONDecodeError):
        return {k: dict(v) for k, v in DEFAULT_LEARNING_SCENE_FILTER_MAP.items()}


def parse_user_learning_scenes(user: User) -> list[str]:
    raw = getattr(user, "learning_scenes_json", None) or ""
    if not raw:
        return []
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        opts = {
            x.strip()
            for x in settings.learning_scene_options.split(",")
            if x.strip()
        }
        seen: list[str] = []
        for x in data:
            t = str(x).strip()
            if t and t in opts and t not in seen:
                seen.append(t)
        return seen
    except (TypeError, ValueError, json.JSONDecodeError):
        return []


def word_categories_for_learning_scenes(scenes: list[str]) -> frozenset[str]:
    if not scenes:
        return frozenset()
    filt = _effective_filter_map()
    out: set[str] = set()
    for s in scenes:
        rule = filt.get(s)
        if not rule:
            continue
        for c in rule.get("word_categories") or []:
            if c:
                out.add(c)
    return frozenset(out)


def sentence_matches_learning_scenes(sentence: Sentence, scenes: list[str]) -> bool:
    if not scenes:
        return True
    filt = _effective_filter_map()
    blob = f"{sentence.scene or ''}|{sentence.chinese or ''}|{sentence.english or ''}".lower()
    for ls in scenes:
        rule = filt.get(ls) or {}
        for sub in rule.get("sentence_substrings") or []:
            if sub and sub.lower() in blob:
                return True
    return False


def prefer_sentences_by_learning_scenes(
    candidates: list[Sentence],
    scenes: list[str],
) -> list[Sentence]:
    """有匹配则只返回匹配的子集，否则退回全量候选（不足时由调用方再从更大池取）。"""
    if not candidates:
        return candidates
    if not scenes:
        return candidates
    matched = [s for s in candidates if sentence_matches_learning_scenes(s, scenes)]
    return matched if matched else candidates


def _word_id_to_category(db: Session, word_ids: set[int]) -> dict[int, str]:
    if not word_ids:
        return {}
    from app.models.word import Word

    rows = db.query(Word.id, Word.category).filter(Word.id.in_(word_ids)).all()
    return {int(r[0]): (r[1] or "").strip() or "跨境基础" for r in rows}


def order_word_ids_by_learning_scenes(
    db: Session,
    word_ids: list[int],
    learning_cats: frozenset[str],
) -> list[int]:
    """优先学习场景对应 category 的 word_id，其余保持原相对顺序接在后面。"""
    if not word_ids or not learning_cats:
        return word_ids
    cmap = _word_id_to_category(db, set(word_ids))
    pref = [wid for wid in word_ids if cmap.get(wid) in learning_cats]
    rest = [wid for wid in word_ids if wid not in pref]
    return pref + rest
