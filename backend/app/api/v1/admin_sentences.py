from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps_admin import require_admin
from app.core.database import get_db
from app.models.sentence import Sentence
from app.schemas.admin_library import (
    AdminSentenceImportIn,
    AdminSentenceImportOut,
    AdminSentenceListOut,
    AdminSentencePreviewIn,
    AdminSentencePreviewOut,
    AdminSentenceRow,
)
from app.services.library_generation_context import build_existing_sentences_prompt_section
from app.services.qwen_sentences import generate_sentences_batch
from app.services.sentence_import_service import insert_sentences

router = APIRouter(prefix="/admin/sentences", tags=["admin-sentences"])


@router.post("/preview", response_model=AdminSentencePreviewOut)
def preview_sentences(
    payload: AdminSentencePreviewIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminSentencePreviewOut:
    try:
        existing_note = build_existing_sentences_prompt_section(db)
        items = generate_sentences_batch(
            theme=payload.theme.strip(),
            batch_size=payload.batch_size,
            difficulty_weights=payload.difficulty_weights,
            existing_library_note=existing_note,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"大模型调用失败: {e!s}") from e
    return AdminSentencePreviewOut(items=items, raw_count=len(items))


@router.post("/import", response_model=AdminSentenceImportOut)
def import_sentences(
    payload: AdminSentenceImportIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminSentenceImportOut:
    added, skipped = insert_sentences(db, payload.items)
    return AdminSentenceImportOut(added=added, skipped=skipped)


@router.get("/list", response_model=AdminSentenceListOut)
def list_sentences(
    skip: int = 0,
    limit: int = 30,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminSentenceListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 200)
    q = db.query(Sentence).order_by(Sentence.id.desc())
    total = q.count()
    rows = q.offset(skip).limit(limit).all()
    items = [
        AdminSentenceRow(
            id=r.id,
            english=r.english,
            chinese=r.chinese,
            keyword_hint=r.keyword_hint,
            scene=r.scene or "场景练习",
            difficulty=int(getattr(r, "difficulty", None) or 3),
        )
        for r in rows
    ]
    return AdminSentenceListOut(total=total, skip=skip, limit=limit, items=items)


@router.delete("/{sentence_id}")
def delete_sentence(
    sentence_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict[str, bool]:
    row = db.query(Sentence).filter(Sentence.id == sentence_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="句子不存在")
    db.delete(row)
    db.commit()
    return {"ok": True}
