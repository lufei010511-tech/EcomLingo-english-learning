"""
从 JSON 批量导入单词到 words 表（按 word 唯一键：已存在则更新，否则插入）。

支持字段（自动映射）:
  - word（必填）
  - meaning 或 definition（必填，中文释义）
  - phonetic
  - example 或 example_sentence
  - example_zh 或 example_translation
  - category
  - difficulty（1～5，默认 3）

用法（在 backend 目录下）:
  python scripts/import_words_json.py ../data/pm_crossborder_words.json
  python scripts/import_words_json.py ../data/generated_words.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.core.database import SessionLocal
from app.services.word_import_service import upsert_words


def main() -> None:
    if len(sys.argv) < 2:
        print("用法: python scripts/import_words_json.py <words.json>")
        sys.exit(1)
    path = Path(sys.argv[1]).resolve()
    if not path.is_file():
        print(f"文件不存在: {path}")
        sys.exit(1)

    with path.open(encoding="utf-8") as f:
        rows: list[dict] = json.load(f)

    db = SessionLocal()
    try:
        added, updated, skipped = upsert_words(db, rows)
        print(f"完成：新增 {added} 条，更新 {updated} 条，跳过无效 {skipped} 条")
    except Exception as e:
        db.rollback()
        print(f"失败: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
