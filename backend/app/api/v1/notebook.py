import re
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.learning import UserWordLearning
from app.models.user import User
from app.models.word import Word
from app.schemas.notebook import NotebookAddIn, NotebookBatchIn, NotebookEnglishIn, NotebookWordOut
router = APIRouter(prefix="/notebook", tags=["notebook"])


@router.get("", response_model=list[NotebookWordOut])
def list_notebook(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotebookWordOut]:
    rows = (
        db.query(UserWordLearning, Word)
        .join(Word, Word.id == UserWordLearning.word_id)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.status == 2)
        .order_by(UserWordLearning.id.desc())
        .all()
    )
    return [
        NotebookWordOut(
            word_id=w.id,
            word=w.word,
            meaning=w.meaning,
            category=w.category,
            wrong_count=learning.wrong_count,
            phonetic=w.phonetic,
        )
        for learning, w in rows
    ]


@router.post("/add")
def add_word(
    payload: NotebookAddIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    word = db.query(Word).filter(Word.id == payload.word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="word not found")
    row = (
        db.query(UserWordLearning)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == payload.word_id)
        .first()
    )
    if not row:
        row = UserWordLearning(user_id=user.id, word_id=payload.word_id, status=2)
        db.add(row)
    else:
        row.status = 2
    db.commit()
    return {"ok": True}


def _ensure_notebook_row(db: Session, user: User, word_id: int) -> bool:
    """词存在则写入/更新为生词本 status=2；否则跳过。返回是否处理成功。"""
    word = db.query(Word).filter(Word.id == word_id).first()
    if not word:
        return False
    row = (
        db.query(UserWordLearning)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == word_id)
        .first()
    )
    if not row:
        db.add(UserWordLearning(user_id=user.id, word_id=word_id, status=2))
    else:
        row.status = 2
    return True


@router.post("/batch-add")
def batch_add(
    payload: NotebookBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """批量加入生词本；无学习记录时会新建（与单条 /add 一致）。"""
    count = 0
    seen: set[int] = set()
    for word_id in payload.word_ids:
        wid = int(word_id)
        if wid in seen:
            continue
        seen.add(wid)
        if _ensure_notebook_row(db, user, wid):
            count += 1
    db.commit()
    return {"updated": count}


@router.post("/add-from-english")
def add_from_english(
    payload: NotebookEnglishIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """
    从英文/关键词说明中抽取 token，按词库 `words.word` 不区分大小写匹配后加入生词本。
    """
    raw = (payload.text or "").strip()
    if not raw:
        return {"matched_word_ids": [], "added": 0}
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9-]*", raw)
    seen_lower: set[str] = set()
    matched_ids: list[int] = []
    for tok in tokens:
        key = tok.lower()
        if len(key) < 2 or key in seen_lower:
            continue
        seen_lower.add(key)
        w = (
            db.query(Word)
            .filter(func.lower(Word.word) == key)
            .first()
        )
        if w and w.id not in matched_ids:
            matched_ids.append(w.id)
    added = 0
    for wid in matched_ids:
        if _ensure_notebook_row(db, user, wid):
            added += 1
    db.commit()
    return {"matched_word_ids": matched_ids, "added": added}


@router.post("/batch-remove")
def batch_remove(
    payload: NotebookBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    count = 0
    for word_id in payload.word_ids:
        row = (
            db.query(UserWordLearning)
            .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == word_id)
            .first()
        )
        if row:
            row.status = 1
            count += 1
    db.commit()
    return {"updated": count}


@router.post("/add-to-study")
def add_to_study(
    payload: NotebookBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    today = date.today()
    count = 0
    for word_id in payload.word_ids:
        row = (
            db.query(UserWordLearning)
            .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == word_id)
            .first()
        )
        if row:
            row.next_review_date = today
            count += 1
        else:
            w = db.query(Word).filter(Word.id == word_id).first()
            if w:
                db.add(UserWordLearning(user_id=user.id, word_id=word_id, next_review_date=today))
                count += 1
    db.commit()
    return {"updated": count}
