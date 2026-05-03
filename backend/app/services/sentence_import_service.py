"""语句库批量写入 sentences 表。"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.sentence import Sentence


def _parse_difficulty(raw) -> int:
    try:
        d = int(raw)
        return max(1, min(5, d))
    except (TypeError, ValueError):
        return 3


def insert_sentences(db: Session, rows: list[dict]) -> tuple[int, int]:
    """返回 (成功插入数, 跳过无效数)。"""
    added = skipped = 0
    for r in rows:
        en = (r.get("english") or "").strip()
        zh = (r.get("chinese") or "").strip()
        if not en or not zh:
            skipped += 1
            continue
        hint = (r.get("keyword_hint") or r.get("keywords") or "").strip() or None
        scene_raw = (r.get("scene") or "场景练习").strip() or "场景练习"
        scene = scene_raw[:64]
        diff = _parse_difficulty(r.get("difficulty", 3))
        db.add(Sentence(english=en, chinese=zh, keyword_hint=hint, scene=scene, difficulty=diff))
        added += 1
    db.commit()
    return added, skipped
