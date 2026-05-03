"""用户端：小红书对话练习（只读 + 学习进度）。"""

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import exists, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.xhs_dialogue import DialogueTurn, UserDialogueNoteLearned, XhsNote
from app.schemas.xhs_dialogue import (
    DialogueStudyCompleteOut,
    DialogueTurnOut,
    XhsNoteDetailOut,
    XhsNoteListItem,
    XhsNoteListOut,
    XhsNoteStudyNextOut,
)

router = APIRouter(prefix="/dialogues", tags=["dialogues"])


def _build_note_detail_out(db: Session, row: XhsNote) -> XhsNoteDetailOut:
    try:
        imgs = json.loads(row.image_urls_json or "[]")
    except json.JSONDecodeError:
        imgs = []
    if not isinstance(imgs, list):
        imgs = []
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
    return XhsNoteDetailOut(
        id=row.id,
        note_id=row.note_id,
        title=row.title,
        desc=row.desc,
        image_urls=[str(u) for u in imgs],
        author_user_id=row.author_user_id,
        sync_status=row.sync_status,
        error_message=row.error_message,
        fetched_at=row.fetched_at,
        turns=turns,
    )


def _eligible_notes_base_query(db: Session):
    has_turn = exists().where(DialogueTurn.note_db_id == XhsNote.id)
    return db.query(XhsNote).filter(
        XhsNote.is_hidden.is_(False),
        XhsNote.sync_status != "pending_ocr",
        has_turn,
    )


@router.get("/notes", response_model=XhsNoteListOut)
def list_notes(
    skip: int = 0,
    limit: int = 30,
    db: Session = Depends(get_db),
) -> XhsNoteListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 100)
    q = db.query(XhsNote).filter(
        XhsNote.is_hidden.is_(False),
        XhsNote.sync_status != "pending_ocr",
    )
    total = q.count()
    rows = (
        q.order_by(XhsNote.fetched_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    counts = dict(
        db.query(DialogueTurn.note_db_id, func.count(DialogueTurn.id))
        .filter(DialogueTurn.note_db_id.in_([r.id for r in rows]))
        .group_by(DialogueTurn.note_db_id)
        .all()
    )
    items = [
        XhsNoteListItem(
            id=r.id,
            note_id=r.note_id,
            title=r.title,
            desc=r.desc[:200] + ("…" if len(r.desc) > 200 else ""),
            sync_status=r.sync_status,
            fetched_at=r.fetched_at,
            turn_count=int(counts.get(r.id, 0)),
        )
        for r in rows
    ]
    return XhsNoteListOut(total=total, skip=skip, limit=limit, items=items)


@router.get("/notes/{note_db_id}", response_model=XhsNoteDetailOut)
def note_detail(note_db_id: int, db: Session = Depends(get_db)) -> XhsNoteDetailOut:
    row = db.query(XhsNote).filter(XhsNote.id == note_db_id, XhsNote.is_hidden.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="未找到")
    if row.sync_status == "pending_ocr":
        raise HTTPException(status_code=404, detail="笔记尚未识别，请稍后再试")
    return _build_note_detail_out(db, row)


@router.get("/study/next", response_model=XhsNoteStudyNextOut)
def study_next(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> XhsNoteStudyNextOut:
    base = _eligible_notes_base_query(db)
    total_eligible = base.count()

    # 仅统计「当前仍可学」笔记上的已学完记录，与 total_eligible / 管理端一致
    has_turn = exists().where(DialogueTurn.note_db_id == XhsNote.id)
    learned_ids = [
        r[0]
        for r in db.query(UserDialogueNoteLearned.note_db_id)
        .join(XhsNote, XhsNote.id == UserDialogueNoteLearned.note_db_id)
        .filter(
            UserDialogueNoteLearned.user_id == user.id,
            XhsNote.is_hidden.is_(False),
            XhsNote.sync_status != "pending_ocr",
            has_turn,
        )
        .all()
    ]
    learned_set = set(learned_ids)
    learned_count = len(learned_set)
    remaining_count = max(0, total_eligible - learned_count)

    if total_eligible == 0:
        return XhsNoteStudyNextOut(
            note=None,
            all_done=True,
            total_eligible=0,
            learned_count=0,
            remaining_count=0,
        )

    if remaining_count == 0:
        return XhsNoteStudyNextOut(
            note=None,
            all_done=True,
            total_eligible=total_eligible,
            learned_count=learned_count,
            remaining_count=0,
        )

    q = base
    if learned_set:
        q = q.filter(~XhsNote.id.in_(learned_set))
    row = q.order_by(XhsNote.fetched_at.asc()).first()
    if row is None:
        return XhsNoteStudyNextOut(
            note=None,
            all_done=True,
            total_eligible=total_eligible,
            learned_count=learned_count,
            remaining_count=0,
        )

    return XhsNoteStudyNextOut(
        note=_build_note_detail_out(db, row),
        all_done=False,
        total_eligible=total_eligible,
        learned_count=learned_count,
        remaining_count=remaining_count,
    )


@router.post("/study/complete/{note_db_id}", response_model=DialogueStudyCompleteOut)
def study_complete(
    note_db_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DialogueStudyCompleteOut:
    row = _eligible_notes_base_query(db).filter(XhsNote.id == note_db_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="笔记不存在或尚未识别/无台词")

    existing = (
        db.query(UserDialogueNoteLearned)
        .filter(
            UserDialogueNoteLearned.user_id == user.id,
            UserDialogueNoteLearned.note_db_id == note_db_id,
        )
        .first()
    )
    if not existing:
        db.add(
            UserDialogueNoteLearned(
                user_id=user.id,
                note_db_id=note_db_id,
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return DialogueStudyCompleteOut(ok=True, note_db_id=note_db_id)
