from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.learning import UserWordLearning
from app.models.user import User
from app.models.word import Word
from app.schemas.study import (
    LearningStateOut,
    MasteredWordOut,
    SceneStatOut,
    StudyAnswerIn,
    StudyQueueMetaOut,
    StudyQueueOut,
    StudySimpleIn,
    StudyWordIdsIn,
    StudyWordOut,
)
from app.services.sm2 import apply_review
from app.services.study_queue import generate_daily_queue

router = APIRouter(prefix="/study", tags=["study"])

MASTER_REPS = 5
MASTER_INTERVAL = 30


def _maybe_mark_mastered(record: UserWordLearning) -> None:
    if record.repetitions >= MASTER_REPS and record.review_interval >= MASTER_INTERVAL:
        record.is_mastered = True


def _learning_state_out(record: UserWordLearning) -> LearningStateOut:
    return LearningStateOut(
        easiness_factor=record.easiness_factor,
        repetitions=record.repetitions,
        review_interval=record.review_interval,
        next_review_date=record.next_review_date,
        wrong_count=record.wrong_count,
        is_mastered=bool(record.is_mastered),
    )


@router.get("/queue", response_model=StudyQueueOut)
def get_daily_queue(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudyQueueOut:
    pairs, meta_raw = generate_daily_queue(db, user)
    result: list[StudyWordOut] = []
    for w, role in pairs:
        record = (
            db.query(UserWordLearning)
            .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == w.id)
            .first()
        )
        diff = getattr(w, "difficulty", None)
        if diff is None:
            diff = 3
        result.append(
            StudyWordOut(
                word_id=w.id,
                word=w.word,
                phonetic=w.phonetic,
                meaning=w.meaning,
                example=w.example,
                example_zh=w.example_zh,
                category=w.category or "跨境基础",
                reviewed_cycles=0 if not record else record.repetitions,
                difficulty=int(diff),
                queue_role=role,
            )
        )
    meta = StudyQueueMetaOut(**meta_raw)
    return StudyQueueOut(items=result, meta=meta, for_user=user.username or "")


@router.get("/mastered-words", response_model=list[MasteredWordOut])
def list_mastered_words(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MasteredWordOut]:
    """已掌握单词列表（可移回日常复习队列）。"""
    rows = (
        db.query(UserWordLearning, Word)
        .join(Word, Word.id == UserWordLearning.word_id)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.is_mastered.is_(True))
        .order_by(UserWordLearning.next_review_date.desc(), UserWordLearning.id.desc())
        .all()
    )
    out: list[MasteredWordOut] = []
    for rec, w in rows:
        out.append(
            MasteredWordOut(
                word_id=w.id,
                word=w.word,
                meaning=w.meaning,
                category=(w.category or "跨境基础").strip() or "跨境基础",
                phonetic=w.phonetic,
                repetitions=rec.repetitions,
                review_interval=rec.review_interval,
                next_review_date=rec.next_review_date,
                easiness_factor=rec.easiness_factor,
            )
        )
    return out


@router.post("/unmaster-batch", response_model=dict[str, int])
def unmaster_words_batch(
    payload: StudyWordIdsIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """取消「已掌握」标记，并将下次复习设为今日，重新进入日常队列。"""
    today = date.today()
    updated = 0
    for word_id in payload.word_ids:
        rec = (
            db.query(UserWordLearning)
            .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == word_id)
            .first()
        )
        if not rec or not rec.is_mastered:
            continue
        rec.is_mastered = False
        rec.next_review_date = today
        updated += 1
    db.commit()
    return {"updated": updated}


@router.post("/unmaster", response_model=LearningStateOut)
def unmaster_word(
    payload: StudySimpleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningStateOut:
    """单词取消掌握（与 unmaster-batch 行为一致，返回最新学习状态）。"""
    word = db.query(Word).filter(Word.id == payload.word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="word not found")
    record = (
        db.query(UserWordLearning)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == payload.word_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="no learning record for this word")
    if not record.is_mastered:
        raise HTTPException(status_code=400, detail="word is not marked as mastered")
    record.is_mastered = False
    record.next_review_date = date.today()
    db.commit()
    db.refresh(record)
    return _learning_state_out(record)


@router.get("/scene-stats", response_model=list[SceneStatOut])
def scene_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SceneStatOut]:
    learned_q = db.query(UserWordLearning.word_id).filter(UserWordLearning.user_id == user.id)
    rows = (
        db.query(Word.category, func.count(Word.id))
        .filter(~Word.id.in_(learned_q))
        .group_by(Word.category)
        .all()
    )
    out: list[SceneStatOut] = []
    for cat, cnt in rows:
        c = (cat or "跨境基础").strip() or "跨境基础"
        out.append(SceneStatOut(category=c, new_remaining=int(cnt)))
    out.sort(key=lambda x: x.category)
    return out


@router.post("/answer", response_model=LearningStateOut)
def answer_word(
    payload: StudyAnswerIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningStateOut:
    word = db.query(Word).filter(Word.id == payload.word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="word not found")

    record = (
        db.query(UserWordLearning)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == payload.word_id)
        .first()
    )
    if not record:
        record = UserWordLearning(user_id=user.id, word_id=payload.word_id)
        db.add(record)
        db.flush()

    is_correct = payload.result in {"known", "remembered"}
    ef, reps, interval, next_date = apply_review(
        easiness_factor=record.easiness_factor,
        repetitions=record.repetitions,
        review_interval=record.review_interval,
        is_correct=is_correct,
    )
    record.easiness_factor = ef
    record.repetitions = reps
    record.review_interval = interval
    record.next_review_date = next_date
    if not is_correct:
        record.wrong_count += 1
    _maybe_mark_mastered(record)
    record.last_answer_at = datetime.utcnow()

    db.commit()
    db.refresh(record)
    return _learning_state_out(record)


@router.post("/mark-simple", response_model=LearningStateOut)
def mark_too_simple(
    payload: StudySimpleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningStateOut:
    word = db.query(Word).filter(Word.id == payload.word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="word not found")
    record = (
        db.query(UserWordLearning)
        .filter(UserWordLearning.user_id == user.id, UserWordLearning.word_id == payload.word_id)
        .first()
    )
    if not record:
        record = UserWordLearning(user_id=user.id, word_id=payload.word_id)
        db.add(record)
        db.flush()
    record.easiness_factor = min(3.0, record.easiness_factor + 0.5)
    record.repetitions = max(record.repetitions, 5)
    record.review_interval = 90
    record.next_review_date = date.today() + timedelta(days=90)
    record.is_mastered = True
    record.last_answer_at = datetime.utcnow()
    db.commit()
    db.refresh(record)
    return _learning_state_out(record)
