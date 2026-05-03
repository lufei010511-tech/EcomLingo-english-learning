"""导入场景句到 sentences 表（英文相同则跳过）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.core.database import SessionLocal
from app.models.sentence import Sentence


def main() -> None:
    if len(sys.argv) < 2:
        print("用法: python scripts/import_sentences_json.py <sentences.json>")
        sys.exit(1)
    path = Path(sys.argv[1]).resolve()
    with path.open(encoding="utf-8") as f:
        rows: list[dict] = json.load(f)

    db = SessionLocal()
    added = 0
    skipped = 0
    try:
        for r in rows:
            en = (r.get("english") or "").strip()
            zh = (r.get("chinese") or "").strip()
            if not en or not zh:
                continue
            if db.query(Sentence).filter(Sentence.english == en).first():
                skipped += 1
                continue
            db.add(
                Sentence(
                    english=en,
                    chinese=zh,
                    keyword_hint=r.get("keyword_hint"),
                    scene=(r.get("scene") or r.get("category") or "场景练习").strip() or "场景练习",
                )
            )
            added += 1
        db.commit()
        print(f"完成：新增 {added} 条，跳过（已存在）{skipped} 条")
    except Exception as e:
        db.rollback()
        print(f"失败: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
