from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps_admin import user_is_admin
from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthUserOut,
    LoginIn,
    PasswordLoginIn,
    RegisterIn,
    SendCodeIn,
    SendCodeOut,
    TokenOut,
)
from app.services.auth_email import send_verification_code_email
from app.services.auth_otp import generate_code, save_otp, verify_and_consume_otp
from app.services.jwt_tokens import create_access_token
from app.services.passwords import hash_password, verify_password

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _norm_email(email: str) -> str:
    return email.strip().lower()


def _user_to_out(user: User) -> AuthUserOut:
    return AuthUserOut(
        id=user.id,
        email=user.email,
        username=user.username or "",
        is_admin=user_is_admin(user),
    )


@router.post("/send-code", response_model=SendCodeOut)
def send_code(payload: SendCodeIn, db: Session = Depends(get_db)) -> SendCodeOut:
    email = _norm_email(str(payload.email))
    intent = payload.intent
    existing = db.query(User).filter(User.email == email).first()
    if intent == "register" and existing:
        raise HTTPException(status_code=400, detail="该邮箱已注册，请直接登录")
    if intent == "login" and not existing:
        raise HTTPException(status_code=400, detail="该邮箱未注册，请先注册")

    code = generate_code()
    save_otp(email, intent, code)
    purpose = "注册账号" if intent == "register" else "登录"
    send_verification_code_email(email, code, purpose)
    return SendCodeOut()


@router.post("/register", response_model=TokenOut)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> TokenOut:
    email = _norm_email(str(payload.email))
    if not verify_and_consume_otp(email, payload.code, "register"):
        raise HTTPException(status_code=400, detail="验证码无效或已过期")

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="该邮箱已注册")

    uname = payload.username.strip()
    if db.query(User).filter(User.username == uname).first():
        raise HTTPException(status_code=409, detail="该昵称已被使用，请换一个")

    user = User(username=uname, email=email, daily_minutes=20, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=_user_to_out(user))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    email = _norm_email(str(payload.email))
    if not verify_and_consume_otp(email, payload.code, "login"):
        raise HTTPException(status_code=400, detail="验证码无效或已过期")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=_user_to_out(user))


@router.post("/login-password", response_model=TokenOut)
def login_password(payload: PasswordLoginIn, db: Session = Depends(get_db)) -> TokenOut:
    email = _norm_email(str(payload.email))
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=_user_to_out(user))


@router.get("/me", response_model=AuthUserOut)
def auth_me(user: User = Depends(get_current_user)) -> AuthUserOut:
    return _user_to_out(user)
