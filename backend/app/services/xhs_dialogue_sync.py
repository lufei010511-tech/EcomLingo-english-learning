"""拉取小红书笔记并写入 xhs_notes / dialogue_turns。"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.xhs_dialogue import DialogueTurn, XhsNote, XhsSyncRun
from app.schemas.xhs_dialogue import XhsSyncRequest
from app.services import xhs_mcp_client as mcp
from app.services.xhs_dialogue_ocr import (
    ParsedSlide,
    download_image,
    merge_slides_to_turns,
    ocr_image_bytes,
    parse_dialogue_lines,
)

logger = logging.getLogger(__name__)


def _xhs_search_keyword_list() -> list[str]:
    raw = (settings.xhs_search_keywords or "").strip()
    if raw:
        return [x.strip() for x in re.split(r"[,，|;\n]+", raw) if x.strip()]
    k = (settings.xhs_search_keyword or "").strip()
    return [k] if k else ["Ryan外企口语"]


def _xhs_search_filters() -> dict[str, str] | None:
    scope = (settings.xhs_search_filter_scope or "").strip()
    if not scope:
        return None
    return {"search_scope": scope}


def _xhs_title_keyword_list() -> list[str]:
    raw = (settings.xhs_note_title_must_contain or "").strip()
    if not raw:
        return []
    return [x.strip().lower() for x in re.split(r"[,，|;\n]+", raw) if x.strip()]


def _title_passes_xhs_filter(title: str) -> bool:
    """空配置=不过滤；否则标题须包含任一关键词（不区分大小写）。"""
    keys = _xhs_title_keyword_list()
    if not keys:
        return True
    t = (title or "").lower()
    return any(k in t for k in keys)


def _parse_search_keywords_from_request(search_keywords: str | None) -> list[str]:
    raw = (search_keywords or "").strip()
    if not raw:
        return []
    return [x.strip() for x in re.split(r"[,，|;\n]+", raw) if x.strip()]


def _resolve_xsec_list_and_profile_uid(
    target_user_id: str | None = None,
    target_nickname: str | None = None,
    search_keywords: str | None = None,
) -> tuple[str, Any, str]:
    """
    通过搜索/首页流拿到 xsec_token。
    若 search_keywords 非空：使用请求内关键词；可在请求中带 target_user_id / target_nickname，
    未带时回退环境变量 XHS_TARGET_USER_ID / XHS_TARGET_NICKNAME（管理端「仅关键词」同步）；
    搜索不带 XHS_SEARCH_FILTER_SCOPE。
    否则：兼容定时任务，关键词与目标博主从环境变量读取。
    返回 (xsec_token, 用于备选的列表 payload, profile_user_id)。
    """
    manual = bool((search_keywords or "").strip())
    if manual:
        keywords = _parse_search_keywords_from_request(search_keywords)
        if not keywords:
            raise mcp.XhsMcpClientError("搜索关键词解析后为空，请检查输入")
        uid = (target_user_id or "").strip() or (settings.xhs_target_user_id or "").strip()
        if not uid:
            raise mcp.XhsMcpClientError(
                "关键词搜索须在请求中填写 target_user_id，或在服务器环境配置 XHS_TARGET_USER_ID，"
                "以便在搜索结果中定位目标博主。"
            )
        if target_nickname is None:
            nick = (settings.xhs_target_nickname or "").strip()
        else:
            nick = (target_nickname or "").strip()
        filters = None  # 不依赖 XHS_SEARCH_FILTER_SCOPE
    else:
        uid = (target_user_id or "").strip() or settings.xhs_target_user_id
        if target_nickname is None:
            nick = (settings.xhs_target_nickname or "").strip()
        else:
            nick = (target_nickname or "").strip()
        filters = _xhs_search_filters()
        keywords = _xhs_search_keyword_list()

    def try_payload(sp: Any) -> tuple[str | None, str | None]:
        return mcp.find_xsec_and_author_for_user(sp, uid, nick)

    xsec: str | None = None
    author_uid: str | None = None
    sp_used: Any = None

    for kw in keywords:
        try:
            sp = mcp.search_feeds(kw, filters=filters)
        except mcp.XhsMcpClientError as e:
            logger.warning("search_feeds %r: %s", kw, e)
            continue
        xsec, author_uid = try_payload(sp)
        if xsec:
            sp_used = sp
            break

    if not xsec and filters:
        for kw in keywords:
            try:
                sp = mcp.search_feeds(kw, filters=None)
            except mcp.XhsMcpClientError as e:
                logger.warning("search_feeds (no filter) %r: %s", kw, e)
                continue
            xsec, author_uid = try_payload(sp)
            if xsec:
                sp_used = sp
                break

    if not xsec and not manual and settings.xhs_allow_home_feed_fallback:
        try:
            lf = mcp.list_home_feeds()
            xsec, author_uid = try_payload(lf)
            if xsec:
                sp_used = lf
        except mcp.XhsMcpClientError as e:
            logger.warning("list_home_feeds: %s", e)

    if not xsec:
        if manual:
            raise mcp.XhsMcpClientError(
                "无法用你填写的关键词在 MCP 搜索中定位到该 userId/昵称 的笔记以获取 xsec_token。"
                "请换关键词（须能搜到该博主笔记）或核对 userId、昵称。"
            )
        raise mcp.XhsMcpClientError(
            "无法在搜索结果中定位目标博主以获取 xsec_token。"
            "请确认 XHS_SEARCH_KEYWORD / XHS_SEARCH_KEYWORDS 能搜到该博主的笔记；"
            "「小红书号」可能与接口 userId 不一致时可依赖 XHS_TARGET_NICKNAME（须与作者昵称一致或为其子串）。"
            "（默认已关闭首页推荐流兜底；仅调试可设 XHS_ALLOW_HOME_FEED_FALLBACK=true）"
            "已关注时可设 XHS_SEARCH_FILTER_SCOPE=已关注。"
        )
    if manual:
        profile_uid = uid
    else:
        profile_uid = (author_uid or "").strip() or str(uid).strip()
    return xsec, sp_used, profile_uid


def process_note_ocr(db: Session, note_row: XhsNote) -> None:
    """对已入库的笔记（含 image_urls_json）执行 OCR 与解析。"""
    try:
        urls = json.loads(note_row.image_urls_json or "[]")
    except json.JSONDecodeError:
        urls = []

    if not urls:
        note_row.sync_status = "failed"
        note_row.error_message = "无图片 URL"
        note_row.updated_at = datetime.utcnow()
        return

    slides: list[ParsedSlide] = []
    ocr_raw: list[dict] = []

    for u in urls:
        try:
            b = download_image(u)
            raw = ocr_image_bytes(b)
            ocr_raw.append({"url": u, "text": raw})
            lines = parse_dialogue_lines(raw)
            slides.append(ParsedSlide(raw_text=raw, lines=lines))
        except Exception as e:
            logger.exception("OCR image failed: %s", u)
            ocr_raw.append({"url": u, "error": str(e)})

    note_row.ocr_raw_json = json.dumps(ocr_raw, ensure_ascii=False)
    turns, status = merge_slides_to_turns(slides)

    db.query(DialogueTurn).filter(DialogueTurn.note_db_id == note_row.id).delete(
        synchronize_session=False
    )

    if not turns:
        note_row.sync_status = "failed"
        note_row.error_message = "OCR 未解析到对话行"
        note_row.updated_at = datetime.utcnow()
        return

    for t in turns:
        db.add(
            DialogueTurn(
                note_db_id=note_row.id,
                turn_index=int(t["turn_index"]),
                speaker=t.get("speaker") or "",
                text_zh=t.get("text_zh") or "",
                text_en=t.get("text_en") or "",
            )
        )
    note_row.sync_status = status
    note_row.error_message = None
    note_row.updated_at = datetime.utcnow()


def _ingest_new_note(db: Session, n: dict[str, Any], author_user_id: str) -> bool:
    """
    拉详情并加入当前 Session（不 commit）。
    返回是否新增了 XhsNote（调用方在每条笔记处理完后 commit，实现逐条落库）。
    """
    nid = n["note_id"]
    detail = mcp.feed_detail(nid, n["xsec_token"])
    detail_author = mcp.extract_author_user_id_from_feed_detail(detail)
    if (
        detail_author
        and author_user_id
        and detail_author != str(author_user_id).strip()
    ):
        logger.warning(
            "跳过笔记 %s：详情页作者 userId=%s 与目标 %s 不一致",
            nid,
            detail_author,
            author_user_id,
        )
        return False

    urls = mcp.extract_image_urls_from_feed_detail(detail)
    title, desc = mcp.extract_note_meta_from_feed_detail(detail)
    if not title:
        title = n.get("title") or ""
    if not desc:
        desc = n.get("desc") or ""

    if not _title_passes_xhs_filter(title):
        logger.info("跳过笔记 %s：标题不含配置的关键词 %s", nid, settings.xhs_note_title_must_contain)
        return False

    row = XhsNote(
        note_id=nid,
        title=(title or "(无标题)")[:2000],
        desc=(desc or "")[:4000],
        image_urls_json=json.dumps(urls, ensure_ascii=False),
        author_user_id=author_user_id,
        xsec_token=n["xsec_token"],
        fetched_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        sync_status="pending_ocr",
        error_message=None,
    )
    db.add(row)
    return True


def delete_xhs_note(db: Session, note_db_id: int) -> None:
    row = db.query(XhsNote).filter(XhsNote.id == note_db_id).first()
    if not row:
        raise ValueError("note not found")
    db.delete(row)
    db.commit()


def delete_xhs_sync_run(db: Session, run_id: int) -> None:
    r = db.query(XhsSyncRun).filter(XhsSyncRun.id == run_id).first()
    if not r:
        raise ValueError("sync run not found")
    db.delete(r)
    db.commit()


def delete_all_xhs_notes(db: Session) -> int:
    """删除全部小红书笔记及关联对话轮次。"""
    db.query(DialogueTurn).delete(synchronize_session=False)
    deleted = db.query(XhsNote).delete(synchronize_session=False)
    db.commit()
    return int(deleted)


def ocr_all_xhs_notes(db: Session) -> dict[str, int]:
    """对 sync_status ≠ ocr_done 的笔记按 id 顺序逐条 OCR（与单条 retry-ocr 相同逻辑）。"""
    rows = (
        db.query(XhsNote)
        .filter(XhsNote.sync_status != "ocr_done")
        .order_by(XhsNote.id.asc())
        .all()
    )
    ok = 0
    failed = 0
    for row in rows:
        try:
            process_note_ocr(db, row)
            if row.sync_status in ("ocr_done", "partial"):
                ok += 1
            else:
                failed += 1
        except Exception as e:
            logger.exception("ocr_all note %s", row.id)
            row.sync_status = "failed"
            row.error_message = str(e)[:2000]
            failed += 1
        db.commit()
    return {"processed": len(rows), "ok": ok, "failed": failed}


def sync_xhs_dialogues(db: Session, req: XhsSyncRequest | None = None) -> XhsSyncRun:
    """从 MCP 取笔记列表并入库（新笔记为 pending_ocr）；每条处理完即 commit，不攒批；不自动 OCR。"""
    req = req or XhsSyncRequest()
    run = XhsSyncRun(started_at=datetime.utcnow(), status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        prof_xt = (req.profile_xsec_token or "").strip()
        uid_in = (req.target_user_id or "").strip()
        kw_manual = bool((req.search_keywords or "").strip())

        if prof_xt:
            if not uid_in:
                raise mcp.XhsMcpClientError(
                    "已填写主页 xsec_token 时必须同时填写 target_user_id（小红书 userId）。"
                )
            xsec, sp, profile_uid = prof_xt, None, uid_in
            list_uid = uid_in
            list_nick = (req.target_nickname or "").strip()
        elif kw_manual:
            xsec, sp, profile_uid = _resolve_xsec_list_and_profile_uid(
                req.target_user_id,
                req.target_nickname,
                req.search_keywords,
            )
            list_uid = (req.target_user_id or "").strip() or (settings.xhs_target_user_id or "").strip()
            list_nick = (
                (req.target_nickname or "").strip()
                if req.target_nickname is not None
                else (settings.xhs_target_nickname or "").strip()
            )
        else:
            xsec, sp, profile_uid = _resolve_xsec_list_and_profile_uid(
                req.target_user_id,
                req.target_nickname,
                None,
            )
            list_uid = (req.target_user_id or "").strip() or settings.xhs_target_user_id
            list_nick = (
                (req.target_nickname or "").strip()
                if req.target_nickname is not None
                else (settings.xhs_target_nickname or "").strip()
            )

        ls = (req.list_source or "profile").strip().lower()
        if ls not in ("profile", "search"):
            ls = "profile"
        # 直开主页时无搜索 payload，无法「仅搜索结果」列笔记，只能走 user_profile
        prefer_search_cards = ls == "search" and sp is not None

        notes: list[dict[str, Any]] = []
        if prefer_search_cards:
            notes = mcp.iter_user_notes_from_search(sp, list_uid, list_nick)
        if not notes:
            prof = mcp.user_profile(profile_uid, xsec)
            notes = mcp.iter_user_notes(prof)
        if not notes:
            notes = mcp.iter_user_notes_from_search(sp, list_uid, list_nick)
        raw_count = len(notes)
        notes = [n for n in notes if _title_passes_xhs_filter(str(n.get("title") or ""))]
        skipped_title = raw_count - len(notes)
        if skipped_title:
            logger.info(
                "按标题关键词过滤掉 %s 条（配置 XHS_NOTE_TITLE_MUST_CONTAIN=%r）",
                skipped_title,
                settings.xhs_note_title_must_contain,
            )
        rev = req.time_order == "desc"
        notes_sorted = sorted(
            notes,
            key=lambda n: int(n.get("sort_ts") or 0),
            reverse=rev,
        )
        list_total = len(notes_sorted)
        lim = req.fetch_limit
        run.fetch_limit_applied = lim
        run.notes_list_total = list_total
        if lim is not None:
            workset = notes_sorted[: int(lim)]
        else:
            workset = notes_sorted
        run.notes_fetched = len(workset)

        newc = 0
        scanned = 0
        for n in workset:
            scanned += 1
            nid = str(n["note_id"])
            existing = db.query(XhsNote).filter(XhsNote.note_id == nid).first()
            if existing:
                # 已入库：不重复拉取详情入库；仍更新 token 便于后续单条操作
                existing.xsec_token = str(n["xsec_token"])
                existing.updated_at = datetime.utcnow()
            else:
                if _ingest_new_note(db, n, profile_uid):
                    newc += 1
            # 每条处理完即提交（含 run 进度），中途失败也已落库已成功部分
            run.notes_scanned = scanned
            run.notes_new = newc
            db.commit()

        run.status = "ok"
        run.error_message = None
        db.commit()
    except mcp.XhsMcpClientError as e:
        run.status = "failed"
        run.error_message = str(e)[:2000]
        logger.error("sync_xhs_dialogues: %s", e)
    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)[:2000]
        logger.exception("sync_xhs_dialogues")
    finally:
        run.finished_at = datetime.utcnow()
        db.commit()

    return run


def retry_note_ocr(db: Session, note_db_id: int) -> XhsNote:
    row = db.query(XhsNote).filter(XhsNote.id == note_db_id).first()
    if not row:
        raise ValueError("note not found")
    process_note_ocr(db, row)
    db.commit()
    db.refresh(row)
    return row


def set_note_hidden(db: Session, note_db_id: int, hidden: bool) -> XhsNote:
    row = db.query(XhsNote).filter(XhsNote.id == note_db_id).first()
    if not row:
        raise ValueError("note not found")
    row.is_hidden = hidden
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return row
