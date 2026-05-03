from __future__ import annotations

import json
import secrets

from fastapi import HTTPException

from app.core.redis_client import get_redis

OTP_PREFIX = "auth:otp:"
CD_PREFIX = "auth:otp_cd:"
OTP_TTL_SEC = 600
COOLDOWN_SEC = 60


def _key_email(email: str) -> str:
    return email.strip().lower()


def generate_code() -> str:
    return f"{secrets.randbelow(900000) + 100000:06d}"


def save_otp(email: str, intent: str, code: str) -> None:
    el = _key_email(email)
    r = get_redis()
    if r.exists(CD_PREFIX + el):
        raise HTTPException(status_code=429, detail="发送过于频繁，请 60 秒后再试")
    payload = json.dumps({"code": code.strip(), "intent": intent})
    r.setex(OTP_PREFIX + el, OTP_TTL_SEC, payload)
    r.setex(CD_PREFIX + el, COOLDOWN_SEC, "1")


def verify_and_consume_otp(email: str, code: str, intent: str) -> bool:
    el = _key_email(email)
    r = get_redis()
    raw = r.get(OTP_PREFIX + el)
    if not raw:
        return False
    try:
        data = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return False
    if data.get("intent") != intent or data.get("code") != (code or "").strip():
        return False
    r.delete(OTP_PREFIX + el)
    return True
