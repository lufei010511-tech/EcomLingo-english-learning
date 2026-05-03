from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings


def _secret() -> str:
    s = (settings.jwt_secret or "").strip()
    if s:
        return s
    if settings.debug:
        return "dev-insecure-jwt-secret-change-in-production"
    raise RuntimeError("JWT_SECRET 未配置且 DEBUG=false，无法签发令牌")


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=max(1, int(settings.jwt_expire_hours or 168)))
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, _secret(), algorithms=["HS256"])
