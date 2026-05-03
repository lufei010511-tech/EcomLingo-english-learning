from __future__ import annotations

import html
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import HTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)

# 与前端全站接近的邮件内字体栈（邮件客户端仅支持有限字体）
_EMAIL_FONT = (
    "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',"
    "'Hiragino Sans GB','Noto Sans CJK SC',sans-serif"
)
_EMAIL_MONO = "ui-monospace,SFMono-Regular,'Cascadia Code','Consolas',monospace"


def _build_verification_plain(app_name: str, code: str, purpose: str) -> str:
    return (
        f"【{app_name}】{purpose}\n\n"
        f"您的验证码为：{code}\n\n"
        f"本验证码 10 分钟内有效。如非本人操作，请忽略本邮件。\n"
    )


def _build_verification_html(app_name: str, code: str, purpose: str) -> str:
    safe_name = html.escape(app_name)
    safe_code = html.escape(code.strip())
    safe_purpose = html.escape(purpose)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>{safe_name}</title>
</head>
<body style="margin:0;padding:0;background-color:#eef2ee;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#eef2ee;padding:28px 16px;">
<tr>
<td align="center">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:480px;background:#ffffff;border-radius:16px;border:1px solid #d8e0da;overflow:hidden;">
<tr>
<td style="padding:28px 24px 8px;font-family:{_EMAIL_FONT};font-size:15px;line-height:1.55;color:#002119;">
<p style="margin:0 0 8px;font-size:13px;font-weight:700;color:#3f4944;letter-spacing:0.06em;">{safe_name}</p>
<p style="margin:0 0 20px;font-size:16px;font-weight:700;color:#064e3b;">{safe_purpose}</p>
<p style="margin:0 0 12px;font-size:14px;color:#3f4944;">请使用以下验证码完成验证：</p>
<div style="margin:0 0 20px;padding:16px 20px;background:#f2f4f1;border-radius:12px;border:1px solid #c5d4cc;text-align:center;">
<span style="font-family:{_EMAIL_MONO};font-size:28px;font-weight:700;letter-spacing:0.35em;color:#064e3b;">{safe_code}</span>
</div>
<p style="margin:0;font-size:13px;line-height:1.6;color:#707973;">验证码 <strong style="color:#064e3b;">10 分钟</strong> 内有效。如非本人操作，请忽略本邮件。</p>
</td>
</tr>
<tr>
<td style="padding:16px 24px 24px;border-top:1px solid #e7ece7;font-family:{_EMAIL_FONT};font-size:12px;line-height:1.5;color:#8a9590;">
本邮件由系统自动发送，请勿直接回复。
</td>
</tr>
</table>
</td>
</tr>
</table>
</body>
</html>"""


def send_verification_code_email(to_email: str, code: str, subject_purpose: str) -> None:
    """发送邮箱验证码（HTML + 纯文本）。未配置 SMTP 时：DEBUG 下仅打日志；非 DEBUG 返回 503。"""
    to_email = to_email.strip()
    host = (settings.smtp_host or "").strip()
    if not host:
        if settings.debug:
            logger.warning("SMTP 未配置，验证码（仅调试，勿用于生产） %s [%s]: %s", to_email, subject_purpose, code)
            return
        raise HTTPException(status_code=503, detail="服务端未配置发信（SMTP），无法发送验证码")

    from_addr = (settings.smtp_from or settings.smtp_user or "").strip()
    if not from_addr:
        raise HTTPException(status_code=503, detail="发件人（SMTP_FROM）未配置")

    app_name = settings.app_name or "学习平台"
    plain = _build_verification_plain(app_name, code, subject_purpose)
    html_body = _build_verification_html(app_name, code, subject_purpose)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"【{app_name}】{subject_purpose}"
    msg["From"] = from_addr
    msg["To"] = to_email
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    user = (settings.smtp_user or "").strip()
    pwd = (settings.smtp_password or "").strip()
    port = int(settings.smtp_port or (465 if settings.smtp_use_ssl else 587))

    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=30) as smtp:
                if user:
                    smtp.login(user, pwd)
                smtp.sendmail(from_addr, [to_email], msg.as_string())
        elif settings.smtp_use_tls:
            with smtplib.SMTP(host, port, timeout=30) as smtp:
                smtp.starttls()
                if user:
                    smtp.login(user, pwd)
                smtp.sendmail(from_addr, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(host, port, timeout=30) as smtp:
                if user:
                    smtp.login(user, pwd)
                smtp.sendmail(from_addr, [to_email], msg.as_string())
    except Exception as e:
        logger.exception("发送邮件失败: %s", e)
        raise HTTPException(status_code=502, detail="邮件发送失败，请稍后重试") from e
