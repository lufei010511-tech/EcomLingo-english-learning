"""当前用户：Authorization Bearer JWT（sub = user id）。"""

from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.jwt_tokens import decode_token

security = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not creds or (creds.scheme or "").lower() != "bearer":
        raise HTTPException(status_code=401, detail="请先登录")
    token = (creds.credentials or "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    try:
        payload = decode_token(token)
        uid = int(payload.get("sub", 0) or 0)
    except Exception:
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录") from None
    if uid <= 0:
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录")

    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user
