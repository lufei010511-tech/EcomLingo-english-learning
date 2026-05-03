from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps_admin import require_admin
from app.core.database import get_db
from app.models.learning import UserWordLearning
from app.models.word import Word
from app.schemas.admin_library import AdminWordListOut, AdminWordRow
from app.schemas.admin_words import AdminVocabImportIn, AdminVocabImportOut, AdminVocabPreviewIn, AdminVocabPreviewOut
from app.services.library_generation_context import build_existing_words_prompt_section
from app.services.qwen_vocab import generate_vocab_batch
from app.services.word_import_service import upsert_words

router = APIRouter(prefix="/admin/words", tags=["admin-words"])


@router.post("/preview", response_model=AdminVocabPreviewOut)
def preview_generate(
    payload: AdminVocabPreviewIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminVocabPreviewOut:
    """调用通义千问生成一批词条，不入库，供前端确认。"""
    try:
        existing_note = build_existing_words_prompt_section(db)
        items = generate_vocab_batch(
            theme=payload.theme.strip(),
            batch_size=payload.batch_size,
            difficulty_weights=payload.difficulty_weights,
            existing_library_note=existing_note,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"大模型调用失败: {e!s}") from e
    return AdminVocabPreviewOut(items=items, raw_count=len(items))


@router.post("/import", response_model=AdminVocabImportOut)
def confirm_import(
    payload: AdminVocabImportIn,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminVocabImportOut:
    """人工确认后的词条写入 words 表。"""
    added, updated, skipped = upsert_words(db, payload.items)
    return AdminVocabImportOut(added=added, updated=updated, skipped=skipped)


@router.get("/list", response_model=AdminWordListOut)
def list_words(
    skip: int = 0,
    limit: int = 30,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminWordListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 200)
    q = db.query(Word).order_by(Word.id.desc())
    total = q.count()
    rows = q.offset(skip).limit(limit).all()
    items = []
    for w in rows:
        m = w.meaning or ""
        short = m[:500] + ("…" if len(m) > 500 else "")
        items.append(
            AdminWordRow(
                id=w.id,
                word=w.word,
                meaning=short,
                category=w.category or "",
                difficulty=int(w.difficulty or 3),
            )
        )
    return AdminWordListOut(total=total, skip=skip, limit=limit, items=items)


@router.delete("/{word_id}")
def delete_word(
    word_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> dict[str, bool]:
    w = db.query(Word).filter(Word.id == word_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="词条不存在")
    db.query(UserWordLearning).filter(UserWordLearning.word_id == word_id).delete(synchronize_session=False)
    db.delete(w)
    db.commit()
    return {"ok": True}
