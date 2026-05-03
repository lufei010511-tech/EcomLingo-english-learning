from __future__ import annotations

from fastapi import Depends, HTTPException

from app.api.deps_user import get_current_user
from app.core.config import settings
from app.models.user import User


def admin_nickname_set() -> set[str]:
    return {x.strip() for x in settings.admin_nicknames.split(",") if x.strip()}


def admin_email_set() -> set[str]:
    return {x.strip().lower() for x in settings.admin_emails.split(",") if x.strip()}


def user_is_admin(user: User) -> bool:
    emails = admin_email_set()
    if emails and user.email:
        if user.email.strip().lower() in emails:
            return True
    return (user.username or "").strip() in admin_nickname_set()


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user_is_admin(user):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user
