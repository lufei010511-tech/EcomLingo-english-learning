import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.domain.public_word_library import PUBLIC_WORD_LIBRARY_CATEGORY
from app.models.user import User
from app.models.word import Word
from app.schemas.public_word import (
    PublicWordCreateIn,
    PublicWordCreateOut,
    PublicWordItemOut,
    PublicWordListOut,
)

router = APIRouter(prefix="/public-words", tags=["public-words"])

# 公共词提交：英文侧不允许含汉字（释义在 meaning 字段）
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


@router.get("", response_model=PublicWordListOut)
def list_public_words(
    skip: int = 0,
    limit: int = 30,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PublicWordListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 100)
    q = db.query(Word).filter(Word.category == PUBLIC_WORD_LIBRARY_CATEGORY)
    total = q.count()
    rows = q.order_by(Word.id.desc()).offset(skip).limit(limit).all()
    uid_set = {w.contributor_user_id for w in rows if w.contributor_user_id}
    nick_map: dict[int, str] = {}
    if uid_set:
        for u in db.query(User).filter(User.id.in_(uid_set)).all():
            nick_map[u.id] = u.username or ""
    items = [
        PublicWordItemOut(
            id=w.id,
            word=w.word,
            meaning=w.meaning or "",
            contributor_nickname=nick_map.get(w.contributor_user_id) if w.contributor_user_id else None,
        )
        for w in rows
    ]
    return PublicWordListOut(total=total, skip=skip, limit=limit, items=items)


@router.post("", response_model=PublicWordCreateOut)
def create_public_word(
    payload: PublicWordCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PublicWordCreateOut:
    wraw = payload.word.strip()
    if _CJK_RE.search(wraw):
        raise HTTPException(status_code=400, detail="英文词中请勿包含汉字，中文请填在「中文释义」")
    mraw = payload.meaning_zh.strip()

    dup = db.query(Word).filter(func.lower(Word.word) == wraw.lower()).first()
    if dup:
        # 已在公共词库：幂等成功（可再次提交以更新释义与贡献者）
        if dup.category == PUBLIC_WORD_LIBRARY_CATEGORY:
            dup.meaning = mraw
            dup.contributor_user_id = user.id
            db.commit()
            db.refresh(dup)
            return PublicWordCreateOut(id=dup.id, word=dup.word, meaning=dup.meaning or "")
        # 系统词库已有该词：标记为公共词库并写入本次中文释义、记录贡献者
        dup.category = PUBLIC_WORD_LIBRARY_CATEGORY
        dup.contributor_user_id = user.id
        dup.meaning = mraw
        db.commit()
        db.refresh(dup)
        return PublicWordCreateOut(id=dup.id, word=dup.word, meaning=dup.meaning or "")

    row = Word(
        word=wraw[:100],
        meaning=mraw,
        phonetic=None,
        example=None,
        example_zh=None,
        category=PUBLIC_WORD_LIBRARY_CATEGORY,
        difficulty=3,
        contributor_user_id=user.id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return PublicWordCreateOut(id=row.id, word=row.word, meaning=row.meaning)
