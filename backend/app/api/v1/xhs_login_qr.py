"""可选：浏览器直接打开即显示登录二维码（需配置 XHS_PUBLIC_QR_TOKEN）。"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from app.core.config import settings
from app.services import xhs_mcp_client as mcp

router = APIRouter(tags=["xhs-login"])


@router.get("/xhs-login/qr.png")
def public_login_qrcode_png(
    token: str = Query("", min_length=0, max_length=256),
) -> Response:
    """
    在 .env 设置 XHS_PUBLIC_QR_TOKEN=随机长串后，浏览器访问：
    GET /api/v1/xhs-login/qr.png?token=<同上>
    即可直接显示 PNG 二维码（勿对公网开放）。
    """
    secret = (settings.xhs_public_qr_token or "").strip()
    if not secret or token != secret:
        # 不区分「未配置」与「token 错误」，避免被探测
        raise HTTPException(status_code=404, detail="Not Found")
    try:
        png = mcp.login_qrcode_png_bytes()
    except mcp.XhsMcpClientError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
        },
    )
