"""词库批量写入 words 表（供脚本与管理接口共用）。"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.word import Word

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
    "增长": "数据分析",
}


def normalize_category(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return "跨境基础"
    if s in ALLOWED_CATEGORIES:
        return s
    return CATEGORY_ALIASES.get(s, "跨境基础")


def parse_difficulty(raw) -> int:
    try:
        d = int(raw)
        return max(1, min(5, d))
    except (TypeError, ValueError):
        return 3


def normalize_word_row(r: dict) -> dict | None:
    w = (r.get("word") or "").strip()
    if not w:
        return None
    w = w[:100]
    meaning = (r.get("meaning") or r.get("definition") or "").strip()
    if not meaning:
        return None
    ex = (r.get("example") or r.get("example_sentence") or "").strip() or None
    ex_zh = (r.get("example_zh") or r.get("example_translation") or "").strip() or None
    phonetic = (r.get("phonetic") or "").strip()[:128] or None
    return {
        "word": w,
        "meaning": meaning,
        "phonetic": phonetic,
        "example": ex,
        "example_zh": ex_zh,
        "category": normalize_category(r.get("category")),
        "difficulty": parse_difficulty(r.get("difficulty", 3)),
    }


def upsert_words(db: Session, rows: list[dict]) -> tuple[int, int, int]:
    """
    返回 (新增数, 更新数, 跳过无效数)

    同一批内若出现相同 word（大模型常见重复），先合并为一条（后者覆盖前者），
    否则 SQLAlchemy 批量 flush 时会对同一唯一键插入两次，触发 ix_words_word 冲突。
    """
    skipped = 0
    by_word: dict[str, dict] = {}
    for r in rows:
        data = normalize_word_row(r)
        if not data:
            skipped += 1
            continue
        by_word[data["word"]] = data

    added = updated = 0
    for data in by_word.values():
        row = db.query(Word).filter(Word.word == data["word"]).first()
        if row:
            row.phonetic = data["phonetic"]
            row.meaning = data["meaning"]
            row.example = data["example"]
            row.example_zh = data["example_zh"]
            row.category = data["category"]
            row.difficulty = data["difficulty"]
            updated += 1
        else:
            db.add(
                Word(
                    word=data["word"],
                    phonetic=data["phonetic"],
                    meaning=data["meaning"],
                    example=data["example"],
                    example_zh=data["example_zh"],
                    category=data["category"],
                    difficulty=data["difficulty"],
                )
            )
            added += 1
    db.commit()
    return added, updated, skipped
