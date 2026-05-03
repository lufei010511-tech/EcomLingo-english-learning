"""密码哈希与校验（bcrypt）。"""

from __future__ import annotations

import bcrypt


def hash_password(plain: str) -> str:
    h = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12))
    return h.decode("ascii")


def verify_password(plain: str, password_hash: str | None) -> bool:
    if not plain or not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), password_hash.encode("ascii"))
    except Exception:
        return False
