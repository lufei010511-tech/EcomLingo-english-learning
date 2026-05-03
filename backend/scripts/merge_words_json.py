"""合并多个词库 JSON，按 word 去重（保留先出现的条目）。

用法:
  python scripts/merge_words_json.py a.json b.json -o ../data/merged.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def key(w: str) -> str:
    return re.sub(r"\s+", " ", (w or "").strip().lower())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+", help="输入 JSON 文件")
    p.add_argument("-o", "--out", required=True, help="输出 JSON")
    args = p.parse_args()

    seen: set[str] = set()
    merged: list[dict] = []
    for path_str in args.inputs:
        path = Path(path_str).resolve()
        with path.open(encoding="utf-8") as f:
            rows = json.load(f)
        for r in rows:
            k = key(str(r.get("word", "")))
            if not k or k in seen:
                continue
            seen.add(k)
            merged.append(r)

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"合并完成：{len(merged)} 条 -> {out}")


if __name__ == "__main__":
    main()
