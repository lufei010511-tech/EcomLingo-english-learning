"""
调用 xpzouying/xiaohongshu-mcp 暴露的 HTTP API（非 MCP JSON-RPC）。
文档与路由见：https://github.com/xpzouying/xiaohongshu-mcp/blob/main/routes.go
"""

from __future__ import annotations

import base64
import json
import logging
import re
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def _log_xhs_mcp_request(
    operation: str,
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    read_timeout: float | None = None,
) -> None:
    """打印发往 xiaohongshu-mcp 的请求入参（便于排查同步/OCR 问题）。"""
    base = _base()
    parts: list[str] = [
        f"[xhs-mcp] {operation}",
        f"{method} {base}{path}",
    ]
    if read_timeout is not None:
        parts.append(f"read_timeout_s={read_timeout}")
    if json_body is not None:
        parts.append(
            "json_body="
            + json.dumps(json_body, ensure_ascii=False, default=str, separators=(",", ":"))
        )
    logger.info(" | ".join(parts))


class XhsMcpClientError(Exception):
    pass


def _base() -> str:
    return settings.xhs_mcp_base_url.rstrip("/")


def _unwrap_success(resp_json: dict[str, Any]) -> Any:
    if not resp_json.get("success"):
        err = resp_json.get("error") or resp_json.get("message") or str(resp_json)
        raise XhsMcpClientError(err)
    return resp_json.get("data")


def search_feeds(
    keyword: str,
    timeout: float | None = None,
    filters: dict[str, str] | None = None,
) -> Any:
    """搜索可能触发无头浏览器，读超时默认与 user_profile 一致（见 xhs_mcp_slow_http_timeout）。"""
    url = f"{_base()}/api/v1/feeds/search"
    body: dict[str, Any] = {"keyword": keyword}
    if filters:
        body["filters"] = filters
    read_s = float(timeout) if timeout is not None else float(settings.xhs_mcp_slow_http_timeout)
    _log_xhs_mcp_request(
        "search_feeds",
        "POST",
        "/api/v1/feeds/search",
        json_body=body,
        read_timeout=read_s,
    )
    tmo = httpx.Timeout(read_s, connect=30.0)
    with httpx.Client(timeout=tmo) as client:
        r = client.post(url, json=body)
        try:
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise XhsMcpClientError(f"search_feeds HTTP {r.status_code}: {r.text[:500]}") from e
        return _unwrap_success(r.json())


def list_home_feeds(timeout: float | None = None) -> Any:
    """首页推荐流，结构与搜索类似，用于兜底找目标用户的 xsec_token。"""
    url = f"{_base()}/api/v1/feeds/list"
    read_s = float(timeout) if timeout is not None else float(settings.xhs_mcp_slow_http_timeout)
    _log_xhs_mcp_request(
        "list_home_feeds",
        "GET",
        "/api/v1/feeds/list",
        read_timeout=read_s,
    )
    tmo = httpx.Timeout(read_s, connect=30.0)
    with httpx.Client(timeout=tmo) as client:
        r = client.get(url)
        try:
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise XhsMcpClientError(f"list_feeds HTTP {r.status_code}: {r.text[:500]}") from e
        return _unwrap_success(r.json())


def collect_feed_items(payload: Any) -> list[dict[str, Any]]:
    """
    MCP 搜索/首页列表成功时 data 多为 { feeds: [...], count }，也可能是裸数组。
    """
    if payload is None:
        return []
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("feeds", "items", "list", "notes"):
        v = payload.get(key)
        if isinstance(v, list) and v and isinstance(v[0], dict):
            return [x for x in v if isinstance(x, dict)]
    # 少数版本可能嵌套 search.feeds
    srch = payload.get("search")
    if isinstance(srch, dict):
        v = srch.get("feeds")
        if isinstance(v, list):
            return [x for x in v if isinstance(x, dict)]
    inner = payload.get("data")
    if inner is not None and inner is not payload:
        return collect_feed_items(inner)
    return []


def _feed_xsec_token(item: dict[str, Any]) -> str | None:
    for k in ("xsecToken", "xsec_token"):
        v = item.get(k)
        if v:
            return str(v).strip()
    nc = item.get("noteCard")
    if isinstance(nc, dict):
        for k in ("xsecToken", "xsec_token"):
            v = nc.get(k)
            if v:
                return str(v).strip()
    return None


def _feed_author_user_id(item: dict[str, Any]) -> str | None:
    """不同 MCP/接口版本字段名不一致，尽量多路径解析。"""
    paths = (
        ("noteCard", "user", "userId"),
        ("noteCard", "user", "userid"),
        ("noteCard", "user", "user_id"),
        ("noteCard", "user", "redId"),
        ("noteCard", "user", "red_id"),
        ("user", "userId"),
        ("user", "userid"),
        ("user", "user_id"),
        ("user", "redId"),
        ("user", "red_id"),
    )
    for path in paths:
        cur: Any = item
        ok = True
        for k in path:
            if not isinstance(cur, dict):
                ok = False
                break
            cur = cur.get(k)
        if ok and cur is not None and str(cur).strip():
            return str(cur).strip()
    return None


def _coerce_ts(v: Any) -> int | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        i = int(v)
        return i if i > 0 else None
    if isinstance(v, str):
        s = v.strip()
        if s.isdigit():
            i = int(s)
            return i if i > 0 else None
    return None


def _feed_item_sort_ts(item: dict[str, Any]) -> int:
    """从列表卡片中尽量解析发布时间戳（秒），用于排序；缺失则 0。"""

    def from_obj(o: dict[str, Any]) -> int | None:
        for k in (
            "time",
            "timestamp",
            "createTime",
            "create_time",
            "publishTime",
            "publish_time",
        ):
            t = _coerce_ts(o.get(k))
            if t is not None:
                return t
        return None

    t = from_obj(item)
    if t is not None:
        return t
    nc = item.get("noteCard")
    if isinstance(nc, dict):
        t = from_obj(nc)
        if t is not None:
            return t
    return 0


def _feed_author_nickname(item: dict[str, Any]) -> str:
    def from_user(u: dict[str, Any]) -> str:
        for k in ("nickname", "nickName", "nick_name", "displayName", "name"):
            v = u.get(k)
            if v is not None and str(v).strip():
                return str(v).strip()
        return ""

    nc = item.get("noteCard")
    if isinstance(nc, dict):
        u = nc.get("user")
        if isinstance(u, dict):
            n = from_user(u)
            if n:
                return n
    u = item.get("user")
    if isinstance(u, dict):
        return from_user(u)
    return ""


def feed_matches_target_user_id(item: dict[str, Any], target_user_id: str) -> bool:
    tid = str(target_user_id or "").strip()
    if not tid:
        return False
    uid = _feed_author_user_id(item)
    if not uid:
        return False
    uid = uid.strip()
    return uid == tid or uid.lower() == tid.lower()


def feed_matches_target_nickname_strict(item: dict[str, Any], target_nickname: str) -> bool:
    """
    昵称匹配：全等，或「作者昵称包含完整配置串」。
    禁止「作者昵称过短却是配置串的子串」（如 Ryan ⊂ Ryan外企口语），避免误采。
    """
    nick_target = (target_nickname or "").strip().lower()
    if not nick_target:
        return False
    an = _feed_author_nickname(item).lower()
    if not an:
        return False
    if an == nick_target:
        return True
    return nick_target in an


def feed_item_matches_target(
    item: dict[str, Any],
    target_user_id: str,
    target_nickname: str,
) -> bool:
    """卡片是否属于目标博主：优先 userId 精确，否则严格昵称规则。"""
    return feed_matches_target_user_id(item, target_user_id) or feed_matches_target_nickname_strict(
        item, target_nickname
    )


def find_xsec_token_in_feed_items(
    items: list[dict[str, Any]],
    target_user_id: str,
    target_nickname: str,
) -> str | None:
    xs, _ = find_xsec_and_author_user_id_in_items(items, target_user_id, target_nickname)
    return xs


def find_xsec_and_author_user_id_in_items(
    items: list[dict[str, Any]],
    target_user_id: str,
    target_nickname: str,
) -> tuple[str | None, str | None]:
    """
    返回 (xsec_token, 卡片上的 userId)。
    先按 userId 精确命中，再按严格昵称，避免误匹配。
    """
    for it in items:
        if not isinstance(it, dict):
            continue
        if not feed_matches_target_user_id(it, target_user_id):
            continue
        xs = _feed_xsec_token(it)
        aid = _feed_author_user_id(it)
        if xs and aid:
            return xs, aid
    for it in items:
        if not isinstance(it, dict):
            continue
        if not feed_matches_target_nickname_strict(it, target_nickname):
            continue
        xs = _feed_xsec_token(it)
        aid = _feed_author_user_id(it)
        if xs and aid:
            return xs, aid
    return None, None


def user_profile(user_id: str, xsec_token: str, timeout: float | None = None) -> Any:
    """无头浏览器打开主页较慢；若前有 Nginx 等，须同步调大 proxy_read_timeout。"""
    url = f"{_base()}/api/v1/user/profile"
    read_s = float(timeout) if timeout is not None else float(settings.xhs_mcp_slow_http_timeout)
    profile_body = {"user_id": user_id, "xsec_token": xsec_token}
    _log_xhs_mcp_request(
        "user_profile",
        "POST",
        "/api/v1/user/profile",
        json_body=profile_body,
        read_timeout=read_s,
    )
    tmo = httpx.Timeout(read_s, connect=30.0)
    with httpx.Client(timeout=tmo) as client:
        r = client.post(url, json=profile_body)
        try:
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise XhsMcpClientError(f"user_profile HTTP {r.status_code}: {r.text[:500]}") from e
        return _unwrap_success(r.json())


def feed_detail(feed_id: str, xsec_token: str, timeout: float = 300.0) -> Any:
    url = f"{_base()}/api/v1/feeds/detail"
    body = {"feed_id": feed_id, "xsec_token": xsec_token, "load_all_comments": False}
    _log_xhs_mcp_request(
        "feed_detail",
        "POST",
        "/api/v1/feeds/detail",
        json_body=body,
        read_timeout=float(timeout),
    )
    with httpx.Client(timeout=timeout) as client:
        r = client.post(url, json=body)
        try:
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise XhsMcpClientError(f"feed_detail HTTP {r.status_code}: {r.text[:500]}") from e
        return _unwrap_success(r.json())


def health_check(timeout: float = 5.0) -> bool:
    try:
        url = f"{_base()}/health"
        # 仅 DEBUG：管理页常轮询，避免刷屏（非拉笔记/搜索业务）
        logger.debug(
            "[xhs-mcp] health_check | GET %s/health | read_timeout_s=%s",
            _base(),
            timeout,
        )
        with httpx.Client(timeout=timeout) as client:
            r = client.get(url)
            return r.status_code == 200
    except Exception as e:
        logger.warning("xhs mcp health check failed: %s", e)
        return False


def fetch_login_qrcode_payload(timeout: float = 90.0) -> dict[str, Any]:
    """调用 MCP GET /api/v1/login/qrcode，返回 data 对象（含 img、is_logged_in 等）。"""
    url = f"{_base()}/api/v1/login/qrcode"
    _log_xhs_mcp_request(
        "login_qrcode",
        "GET",
        "/api/v1/login/qrcode",
        read_timeout=float(timeout),
    )
    with httpx.Client(timeout=timeout) as client:
        r = client.get(url)
        try:
            r.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise XhsMcpClientError(
                f"login_qrcode HTTP {r.status_code}: {r.text[:500]}"
            ) from e
        body = r.json()
        data = _unwrap_success(body)
        if not isinstance(data, dict):
            raise XhsMcpClientError("MCP 返回的二维码数据格式异常")
        return data


def login_qrcode_png_bytes(timeout: float = 90.0) -> bytes:
    """将 MCP 返回的 data:image/...;base64,... 解码为 PNG 字节。"""
    data = fetch_login_qrcode_payload(timeout=timeout)
    if data.get("is_logged_in"):
        raise XhsMcpClientError("当前已登录小红书，无需扫码")
    img = data.get("img")
    if not img or not isinstance(img, str):
        raise XhsMcpClientError("MCP 未返回二维码图片字段 img")
    raw = img.strip()
    b64: str
    if raw.startswith("data:"):
        if "," not in raw:
            raise XhsMcpClientError("二维码 data URL 缺少 base64 段")
        b64 = raw.split(",", 1)[1].strip()
    else:
        b64 = raw
    # 去掉可能的空白/换行
    b64 = re.sub(r"\s+", "", b64)
    try:
        out = base64.b64decode(b64)
    except Exception as e:
        raise XhsMcpClientError(f"二维码 Base64 解码失败: {e}") from e
    if not out:
        raise XhsMcpClientError("二维码解码结果为空")
    return out


def find_xsec_for_user(
    search_payload: Any,
    target_user_id: str,
    target_nickname: str = "",
) -> str | None:
    """从搜索/列表结果中找目标用户的一条笔记，取其 xsec_token。"""
    items = collect_feed_items(search_payload)
    return find_xsec_token_in_feed_items(items, target_user_id, target_nickname)


def find_xsec_and_author_for_user(
    search_payload: Any,
    target_user_id: str,
    target_nickname: str = "",
) -> tuple[str | None, str | None]:
    items = collect_feed_items(search_payload)
    return find_xsec_and_author_user_id_in_items(items, target_user_id, target_nickname)


def sample_search_authors(search_payload: Any, limit: int = 5) -> list[tuple[str, str]]:
    """搜索/列表 payload 中前几条卡片的 (userId, nickname)，用于失败时提示排查。"""
    items = collect_feed_items(search_payload)[:limit]
    out: list[tuple[str, str]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        u = _feed_author_user_id(it) or ""
        n = _feed_author_nickname(it) or ""
        out.append((u, n))
    return out


def iter_user_notes(profile_payload: Any) -> list[dict[str, Any]]:
    """
    从 user_profile 返回体中解析笔记列表。
    元素含 note_id、xsec_token、title、desc、sort_ts（用于时间排序）。
    """
    root: Any = profile_payload
    if isinstance(root, dict) and "data" in root:
        root = root["data"]
        if isinstance(root, dict) and "data" in root:
            root = root["data"]

    candidates: list[Any] = []
    if isinstance(root, dict):
        for key in ("feeds", "notes", "items", "list", "noteList"):
            v = root.get(key)
            if isinstance(v, list):
                candidates = v
                break
        if not candidates and "user" in root:
            u = root.get("user")
            if isinstance(u, dict):
                for key in ("notes", "feeds"):
                    v = u.get(key)
                    if isinstance(v, list):
                        candidates = v
                        break
    elif isinstance(root, list):
        candidates = root

    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    for it in candidates:
        if not isinstance(it, dict):
            continue
        note_id = (
            it.get("id")
            or it.get("noteId")
            or it.get("note_id")
            or (it.get("noteCard") or {}).get("noteId")
            or (it.get("noteCard") or {}).get("id")
        )
        xsec = it.get("xsecToken") or it.get("xsec_token")
        if isinstance(it.get("noteCard"), dict):
            nc = it["noteCard"]
            note_id = note_id or nc.get("noteId") or nc.get("id")
            xsec = xsec or nc.get("xsecToken") or nc.get("xsec_token")
        if not note_id or not xsec:
            continue
        sid, sx = str(note_id), str(xsec)
        if sid in seen:
            continue
        seen.add(sid)
        title = ""
        desc = ""
        if isinstance(it.get("noteCard"), dict):
            nc = it["noteCard"]
            di = nc.get("displayTitle") or nc.get("title") or ""
            title = str(di) if di else ""
        title = title or str(it.get("title") or it.get("displayTitle") or "")
        desc = str(it.get("desc") or it.get("description") or "")
        out.append(
            {
                "note_id": sid,
                "xsec_token": sx,
                "title": title,
                "desc": desc,
                "sort_ts": _feed_item_sort_ts(it),
            }
        )
    return out


def extract_image_urls_from_feed_detail(detail_payload: Any) -> list[str]:
    """从 get_feed_detail 返回的 data 中抽取图片 URL（保序、去重）。"""

    urls: list[str] = []
    seen: set[str] = set()

    def add(u: str) -> None:
        u = (u or "").strip()
        if not u or not u.startswith("http"):
            return
        if u in seen:
            return
        seen.add(u)
        urls.append(u)

    def _looks_like_image_url(s: str) -> bool:
        if not s.startswith("http"):
            return False
        low = s.lower()
        if any(low.split("?")[0].endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif")):
            return True
        if "xhscdn" in low or "sns-webpic" in low or "picasso" in low:
            return True
        return False

    def walk(obj: Any) -> None:
        if isinstance(obj, str):
            if _looks_like_image_url(obj):
                add(obj)
            return
        if isinstance(obj, list):
            for x in obj:
                walk(x)
            return
        if not isinstance(obj, dict):
            return
        # 常见：imageList / images
        for key in ("imageList", "images", "image_list"):
            lst = obj.get(key)
            if isinstance(lst, list):
                for im in lst:
                    if isinstance(im, str):
                        add(im)
                    elif isinstance(im, dict):
                        for kk in ("url", "urlDefault", "url_default", "originUrl", "traceId"):
                            v = im.get(kk)
                            if isinstance(v, str) and v.startswith("http"):
                                add(v)
                                break
        for v in obj.values():
            if isinstance(v, (dict, list)):
                walk(v)

    data = detail_payload
    if isinstance(data, dict):
        if "note" in data:
            walk(data["note"])
        elif "data" in data:
            walk(data["data"])
        else:
            walk(data)
    else:
        walk(data)
    return urls


def _feed_note_id(item: dict[str, Any]) -> str | None:
    v = item.get("id") or item.get("noteId")
    if v:
        return str(v).strip()
    nc = item.get("noteCard")
    if isinstance(nc, dict):
        v = nc.get("id") or nc.get("noteId")
        if v:
            return str(v).strip()
    return None


def iter_all_notes_from_search(search_payload: Any) -> list[dict[str, Any]]:
    """搜索结果中的全部笔记卡片（不按 userId/昵称过滤）；用于「仅关键词」同步。"""
    items = collect_feed_items(search_payload)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        fid = _feed_note_id(it)
        xs = _feed_xsec_token(it)
        if not fid or not xs or fid in seen:
            continue
        seen.add(fid)
        title = ""
        nc = it.get("noteCard")
        if isinstance(nc, dict):
            title = str(nc.get("displayTitle") or nc.get("title") or "")
        out.append(
            {
                "note_id": fid,
                "xsec_token": xs,
                "title": title,
                "desc": "",
                "sort_ts": _feed_item_sort_ts(it),
            }
        )
    return out


def iter_user_notes_from_search(
    search_payload: Any,
    target_user_id: str,
    target_nickname: str = "",
) -> list[dict[str, Any]]:
    """当 user_profile 未解析出列表时，用搜索/列表里该用户的笔记作为备选。"""
    items = collect_feed_items(search_payload)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        if not feed_item_matches_target(it, target_user_id, target_nickname):
            continue
        fid = _feed_note_id(it)
        xs = _feed_xsec_token(it)
        if not fid or not xs or fid in seen:
            continue
        seen.add(fid)
        title = ""
        nc = it.get("noteCard")
        if isinstance(nc, dict):
            title = str(nc.get("displayTitle") or nc.get("title") or "")
        out.append(
            {
                "note_id": fid,
                "xsec_token": xs,
                "title": title,
                "desc": "",
                "sort_ts": _feed_item_sort_ts(it),
            }
        )
    return out


def extract_note_meta_from_feed_detail(detail_payload: Any) -> tuple[str, str]:
    """返回 (title, desc)。"""
    title, desc = "", ""

    def dig(o: Any, depth: int = 0) -> None:
        nonlocal title, desc
        if depth > 8 or not isinstance(o, dict):
            return
        if not title:
            t = o.get("title") or o.get("displayTitle")
            if isinstance(t, str) and t.strip():
                title = t.strip()
        if not desc:
            d = o.get("desc") or o.get("description")
            if isinstance(d, str) and d.strip():
                desc = d.strip()
        for v in o.values():
            if isinstance(v, dict):
                dig(v, depth + 1)

    if isinstance(detail_payload, dict):
        if "note" in detail_payload:
            dig(detail_payload["note"])
        else:
            dig(detail_payload)
    return title, desc


def extract_author_user_id_from_feed_detail(detail_payload: Any) -> str | None:
    """从笔记详情中取发布者 userId，用于校验是否为目标博主。"""
    note: Any = detail_payload
    if isinstance(note, dict) and "note" in note:
        note = note["note"]
    if not isinstance(note, dict):
        return None
    u = note.get("user")
    if isinstance(u, dict):
        uid = u.get("userId") or u.get("user_id") or u.get("userid")
        if uid is not None and str(uid).strip():
            return str(uid).strip()
    return None
