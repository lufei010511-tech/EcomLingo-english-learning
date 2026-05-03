"""管理端：小红书对话同步与维护。"""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps_admin import require_admin
from app.core.database import get_db
from app.models.xhs_dialogue import DialogueTurn, XhsNote, XhsSyncRun
from app.schemas.xhs_dialogue import (
    AdminXhsNoteDetailOut,
    AdminXhsNoteListOut,
    AdminXhsNoteRow,
    DialogueTurnOut,
    XhsNoteHiddenIn,
    XhsNotesPurgeIn,
    XhsNotesPurgeOut,
    XhsOcrAllOut,
    XhsSyncOut,
    XhsSyncRequest,
)
from app.core.config import settings
from app.services import xhs_mcp_client as mcp
from app.services.xhs_dialogue_sync import (
    delete_all_xhs_notes,
    delete_xhs_note,
    delete_xhs_sync_run,
    ocr_all_xhs_notes,
    retry_note_ocr,
    set_note_hidden,
    sync_xhs_dialogues,
)

router = APIRouter(prefix="/admin/xhs-dialogues", tags=["admin-xhs-dialogues"])


def _sync_run_out(r: XhsSyncRun) -> XhsSyncOut:
    return XhsSyncOut(
        id=r.id,
        status=r.status,
        notes_fetched=r.notes_fetched,
        notes_new=r.notes_new,
        notes_list_total=getattr(r, "notes_list_total", None),
        notes_scanned=getattr(r, "notes_scanned", None),
        fetch_limit_applied=getattr(r, "fetch_limit_applied", None),
        error_message=r.error_message,
        started_at=r.started_at,
        finished_at=r.finished_at,
    )


@router.post("/sync", response_model=XhsSyncOut)
def trigger_sync(
    body: XhsSyncRequest,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> XhsSyncOut:
    run = sync_xhs_dialogues(db, body)
    return _sync_run_out(run)


@router.get("/health")
def xhs_mcp_health(_: str = Depends(require_admin)) -> dict:
    return {"reachable": mcp.health_check(), "base_url": settings.xhs_mcp_base_url}


@router.get("/login-qrcode")
def admin_login_qrcode_png(_: str = Depends(require_admin)) -> Response:
    """代理 MCP 登录二维码，直接返回 image/png（需请求头 X-Nickname: 管理员）。"""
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


@router.post("/notes/purge-all", response_model=XhsNotesPurgeOut)
def admin_purge_all_notes(
    body: XhsNotesPurgeIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> XhsNotesPurgeOut:
    if not body.confirm:
        raise HTTPException(status_code=400, detail="须设置 confirm 为 true")
    deleted = delete_all_xhs_notes(db)
    return XhsNotesPurgeOut(deleted=deleted)


@router.post("/notes/ocr-all", response_model=XhsOcrAllOut)
def admin_ocr_all_notes(
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> XhsOcrAllOut:
    """对 `sync_status != ocr_done` 的笔记按顺序逐条 OCR（不含已完整识别）。"""
    stats = ocr_all_xhs_notes(db)
    return XhsOcrAllOut(
        processed=int(stats["processed"]),
        message=f"已逐条处理 {stats['processed']} 条（非 ocr_done），成功/部分成功 {stats['ok']}，仍失败 {stats['failed']}",
    )


@router.get("/notes", response_model=AdminXhsNoteListOut)
def admin_list_notes(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminXhsNoteListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 200)
    q = db.query(XhsNote)
    total = q.count()
    rows = q.order_by(XhsNote.fetched_at.desc()).offset(skip).limit(limit).all()
    ids = [r.id for r in rows]
    counts: dict[int, int] = {}
    if ids:
        counts = dict(
            db.query(DialogueTurn.note_db_id, func.count(DialogueTurn.id))
            .filter(DialogueTurn.note_db_id.in_(ids))
            .group_by(DialogueTurn.note_db_id)
            .all()
        )
    items = [
        AdminXhsNoteRow(
            id=r.id,
            note_id=r.note_id,
            title=r.title[:120],
            sync_status=r.sync_status,
            is_hidden=r.is_hidden,
            error_message=(r.error_message or "")[:200] or None,
            fetched_at=r.fetched_at,
            turn_count=int(counts.get(r.id, 0)),
        )
        for r in rows
    ]
    return AdminXhsNoteListOut(total=total, skip=skip, limit=limit, items=items)


@router.get("/notes/{note_db_id}", response_model=AdminXhsNoteDetailOut)
def admin_note_detail(
    note_db_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminXhsNoteDetailOut:
    row = db.query(XhsNote).filter(XhsNote.id == note_db_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="未找到")
    try:
        imgs = json.loads(row.image_urls_json or "[]")
    except json.JSONDecodeError:
        imgs = []
    if not isinstance(imgs, list):
        imgs = []
    image_urls = [str(u) for u in imgs if u]
    ocr_raw: list[dict] | None = None
    if row.ocr_raw_json:
        try:
            parsed = json.loads(row.ocr_raw_json)
            if isinstance(parsed, list):
                ocr_raw = [x for x in parsed if isinstance(x, dict)]
        except json.JSONDecodeError:
            ocr_raw = None
    turns_q = (
        db.query(DialogueTurn)
        .filter(DialogueTurn.note_db_id == row.id)
        .order_by(DialogueTurn.turn_index.asc())
        .all()
    )
    turns = [
        DialogueTurnOut(
            turn_index=t.turn_index,
            speaker=t.speaker,
            text_zh=t.text_zh,
            text_en=t.text_en,
        )
        for t in turns_q
    ]
    return AdminXhsNoteDetailOut(
        id=row.id,
        note_id=row.note_id,
        title=row.title,
        desc=row.desc,
        image_urls=image_urls,
        author_user_id=row.author_user_id,
        sync_status=row.sync_status,
        error_message=row.error_message,
        fetched_at=row.fetched_at,
        updated_at=row.updated_at,
        is_hidden=row.is_hidden,
        turns=turns,
        ocr_raw=ocr_raw,
    )


@router.post("/notes/{note_db_id}/retry-ocr")
def admin_retry_ocr(
    note_db_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict:
    try:
        row = retry_note_ocr(db, note_db_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="未找到")
    return {"id": row.id, "sync_status": row.sync_status, "error_message": row.error_message}


@router.delete("/notes/{note_db_id}")
def admin_delete_note(
    note_db_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict:
    try:
        delete_xhs_note(db, note_db_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="未找到")
    return {"ok": True}


@router.post("/notes/{note_db_id}/hidden")
def admin_set_hidden(
    note_db_id: int,
    body: XhsNoteHiddenIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict:
    try:
        row = set_note_hidden(db, note_db_id, body.hidden)
    except ValueError:
        raise HTTPException(status_code=404, detail="未找到")
    return {"id": row.id, "is_hidden": row.is_hidden}


@router.get("/sync-runs", response_model=list[XhsSyncOut])
def list_sync_runs(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> list[XhsSyncOut]:
    rows = (
        db.query(XhsSyncRun)
        .order_by(XhsSyncRun.started_at.desc())
        .limit(limit)
        .all()
    )
    return [_sync_run_out(r) for r in rows]


@router.delete("/sync-runs/{run_id}")
def admin_delete_sync_run(
    run_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict:
    try:
        delete_xhs_sync_run(db, run_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="未找到")
    return {"ok": True}
