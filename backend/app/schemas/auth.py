from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class SendCodeIn(BaseModel):
    email: EmailStr
    intent: Literal["login", "register"]


class SendCodeOut(BaseModel):
    ok: bool = True
    message: str = "验证码已发送，请查收邮箱"


class RegisterIn(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=12)
    username: str = Field(..., min_length=1, max_length=64, description="显示昵称，全站唯一")
    password: str = Field(..., min_length=8, max_length=128, description="登录密码，至少 8 位")

    @field_validator("username")
    @classmethod
    def strip_u(cls, v: str) -> str:
        s = (v or "").strip()
        if not s:
            raise ValueError("昵称不能为空")
        return s

    @field_validator("password")
    @classmethod
    def pwd_strip(cls, v: str) -> str:
        s = (v or "").strip()
        if len(s) < 8:
            raise ValueError("密码至少 8 位")
        return s


class LoginIn(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=12)


class PasswordLoginIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class AuthUserOut(BaseModel):
    id: int
    email: str | None
    username: str
    is_admin: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserOut
