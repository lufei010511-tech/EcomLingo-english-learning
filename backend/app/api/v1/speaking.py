from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.sentence import Sentence
from app.models.sentence_practice import UserSentencePractice
from app.models.user import User
from app.schemas.speaking import (
    MasteredSentenceOut,
    SpeakingDailyMetaOut,
    SpeakingPracticeIn,
    SpeakingSentenceIdsIn,
    SpeakingSentenceOut,
    SpeakingTodayRowOut,
    SpeakingTodaySummaryOut,
)
from app.services.speaking_queue import (
    build_speaking_meta_and_pick,
    increment_speaking_daily_stats,
)

router = APIRouter(prefix="/speaking", tags=["speaking"])

UTC = ZoneInfo("UTC")
ASIA_SHANGHAI = ZoneInfo("Asia/Shanghai")


def _beijing_day_bounds_naive_utc() -> tuple[datetime, datetime, str]:
    """与「今日听说任务」体感一致：按北京时间日历日切分，对应 UTC 存库的 naive 区间。"""
    now_bj = datetime.now(ASIA_SHANGHAI)
    d = now_bj.date()
    start_bj = datetime(d.year, d.month, d.day, tzinfo=ASIA_SHANGHAI)
    end_bj = start_bj + timedelta(days=1)
    start_utc = start_bj.astimezone(UTC).replace(tzinfo=None)
    end_utc = end_bj.astimezone(UTC).replace(tzinfo=None)
    return start_utc, end_utc, d.isoformat()


def _fallback_sentence(user: User) -> SpeakingSentenceOut:
    """库空或无法抽句时的占位；daily_meta 为空，前端不展示「今日任务/进度」。"""
    return SpeakingSentenceOut(
        sentence_id=0,
        english="What is the MOQ for this SKU?",
        chinese="这个SKU的最小起订量是多少？",
        keyword_hint="MOQ = Minimum Order Quantity (最小起订量), SKU = Stock Keeping Unit (库存量单位)",
        scene="供应链管理",
        difficulty=2,
        review_mode=False,
        sentences_total=0,
        sentences_practiced_distinct=0,
        sentences_mastered_distinct=0,
        queue_role="new",
        daily_meta=None,
        for_user=user.username or "",
    )


@router.get("/next", response_model=SpeakingSentenceOut)
def get_sentence(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SpeakingSentenceOut:
    rows = db.query(Sentence).all()
    if not rows:
        return _fallback_sentence(user)

    total = len(rows)
    practices = (
        db.query(UserSentencePractice)
        .filter(UserSentencePractice.user_id == user.id)
        .all()
    )
    practiced_set = {p.sentence_id for p in practices}
    distinct_count = len(practiced_set)
    mastered_count = sum(1 for p in practices if p.is_mastered)

    never_ids = {s.id for s in rows if s.id not in practiced_set}
    review_mode = total > 0 and len(never_ids) == 0

    pick, queue_role, meta_raw = build_speaking_meta_and_pick(db, user, rows)
    if pick is None:
        return _fallback_sentence(user)

    daily_meta = SpeakingDailyMetaOut(**meta_raw) if meta_raw else None

    return SpeakingSentenceOut(
        sentence_id=pick.id,
        english=pick.english,
        chinese=pick.chinese,
        keyword_hint=pick.keyword_hint or "",
        scene=(pick.scene or "场景练习").strip() or "场景练习",
        difficulty=int(getattr(pick, "difficulty", None) or 3),
        review_mode=review_mode,
        sentences_total=total,
        sentences_practiced_distinct=distinct_count,
        sentences_mastered_distinct=mastered_count,
        queue_role=queue_role,
        daily_meta=daily_meta,
        for_user=user.username or "",
    )


@router.get("/today-summary", response_model=SpeakingTodaySummaryOut)
def today_practiced_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SpeakingTodaySummaryOut:
    """今日（北京时间）在听说中有练习记录的句子列表，供「今日句子总结」页展示。"""
    start_utc, end_utc, day_label = _beijing_day_bounds_naive_utc()
    rows = (
        db.query(UserSentencePractice, Sentence)
        .join(Sentence, Sentence.id == UserSentencePractice.sentence_id)
        .filter(
            UserSentencePractice.user_id == user.id,
            UserSentencePractice.last_practiced_at >= start_utc,
            UserSentencePractice.last_practiced_at < end_utc,
        )
        .order_by(UserSentencePractice.last_practiced_at.desc())
        .all()
    )
    items: list[SpeakingTodayRowOut] = []
    for pr, s in rows:
        items.append(
            SpeakingTodayRowOut(
                sentence_id=s.id,
                english=s.english,
                chinese=s.chinese,
                scene=(s.scene or "场景练习").strip() or "场景练习",
                difficulty=int(getattr(s, "difficulty", None) or 3),
                practice_count=int(pr.practice_count or 1),
                last_practiced_at=pr.last_practiced_at,
            )
        )
    return SpeakingTodaySummaryOut(items=items, day_label=day_label)


def _infer_queue_role(
    payload: SpeakingPracticeIn,
    had_row_before: bool,
    was_mastered_before: bool,
) -> str:
    if payload.queue_role in {"new", "review", "loop"}:
        return payload.queue_role
    if not had_row_before:
        return "new"
    if was_mastered_before:
        return "loop"
    return "review"


@router.post("/practice")
def record_practice(
    payload: SpeakingPracticeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    row = db.query(Sentence).filter(Sentence.id == payload.sentence_id).first()
    if not row:
        return {"ok": False}
    rec = (
        db.query(UserSentencePractice)
        .filter(
            UserSentencePractice.user_id == user.id,
            UserSentencePractice.sentence_id == payload.sentence_id,
        )
        .first()
    )
    had_before = rec is not None
    mastered_before = bool(rec and rec.is_mastered)
    now = datetime.utcnow()
    if rec:
        rec.practice_count += 1
        rec.last_practiced_at = now
    else:
        db.add(
            UserSentencePractice(
                user_id=user.id,
                sentence_id=payload.sentence_id,
                practice_count=1,
                last_practiced_at=now,
            )
        )
    db.commit()

    role = _infer_queue_role(payload, had_before, mastered_before)
    increment_speaking_daily_stats(db, user, role)
    return {"ok": True}


@router.post("/mark-simple", response_model=dict[str, bool])
def mark_sentence_simple(
    payload: SpeakingPracticeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """太简单 → 与词库一致进入「已掌握」，不再参与常规复习/新句池。"""
    row = db.query(Sentence).filter(Sentence.id == payload.sentence_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="sentence not found")
    rec = (
        db.query(UserSentencePractice)
        .filter(
            UserSentencePractice.user_id == user.id,
            UserSentencePractice.sentence_id == payload.sentence_id,
        )
        .first()
    )
    had_before = rec is not None
    mastered_before = bool(rec and rec.is_mastered)
    now = datetime.utcnow()
    if rec:
        rec.is_mastered = True
        rec.practice_count = max(1, rec.practice_count)
        rec.last_practiced_at = now
    else:
        db.add(
            UserSentencePractice(
                user_id=user.id,
                sentence_id=payload.sentence_id,
                practice_count=1,
                last_practiced_at=now,
                is_mastered=True,
            )
        )
    db.commit()
    db.refresh(user)
    # 与「下一个」提交练习一致：完成本句计入今日听说进度
    role = _infer_queue_role(payload, had_before, mastered_before)
    increment_speaking_daily_stats(db, user, role)
    return {"ok": True}


@router.get("/mastered-sentences", response_model=list[MasteredSentenceOut])
def list_mastered_sentences(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MasteredSentenceOut]:
    rows = (
        db.query(UserSentencePractice, Sentence)
        .join(Sentence, Sentence.id == UserSentencePractice.sentence_id)
        .filter(UserSentencePractice.user_id == user.id, UserSentencePractice.is_mastered.is_(True))
        .order_by(UserSentencePractice.last_practiced_at.desc())
        .all()
    )
    out: list[MasteredSentenceOut] = []
    for pr, s in rows:
        out.append(
            MasteredSentenceOut(
                sentence_id=s.id,
                english=s.english,
                chinese=s.chinese,
                scene=(s.scene or "场景练习").strip() or "场景练习",
                difficulty=int(getattr(s, "difficulty", None) or 3),
                practice_count=pr.practice_count,
            )
        )
    return out


@router.post("/unmaster-sentences-batch", response_model=dict[str, int])
def unmaster_sentences_batch(
    payload: SpeakingSentenceIdsIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    updated = 0
    for sid in payload.sentence_ids:
        rec = (
            db.query(UserSentencePractice)
            .filter(
                UserSentencePractice.user_id == user.id,
                UserSentencePractice.sentence_id == sid,
            )
            .first()
        )
        if rec and rec.is_mastered:
            rec.is_mastered = False
            updated += 1
    db.commit()
    return {"updated": updated}
