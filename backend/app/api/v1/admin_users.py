from collections import defaultdict
from datetime import date, datetime, timedelta
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from sqlalchemy import Date, cast, case, distinct, exists, func
from sqlalchemy.orm import Session

from app.api.deps_admin import require_admin
from app.core.database import get_db
from app.models.exam import UserExam
from app.models.learning import UserWordLearning
from app.models.sentence import Sentence
from app.models.sentence_practice import UserSentencePractice
from app.models.user import User
from app.models.word import Word
from app.models.xhs_dialogue import DialogueTurn, UserDialogueNoteLearned, XhsNote
from app.schemas.admin_users import (
    AdminLearningAnalyticsOut,
    AdminLearningTrendOut,
    AdminLearningTrendPoint,
    AdminMasteryBucket,
    AdminUserLearningListOut,
    AdminUserLearningRow,
    AdminUserPickerOut,
    AdminUserPickerItem,
)
from app.utils.time_beijing import naive_utc_to_beijing_str

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


def _dialogue_learned_join_filters():
    """与对话学习队列一致：笔记可见、已 OCR、至少一条台词。"""
    has_turn = exists().where(DialogueTurn.note_db_id == XhsNote.id)
    return (
        XhsNote.is_hidden.is_(False),
        XhsNote.sync_status != "pending_ocr",
        has_turn,
    )


def _build_learning_analytics(db: Session) -> AdminLearningAnalyticsOut:
    """全站定量分析（与 /learning-analytics 同一逻辑）。"""
    total_users = db.query(User).count()
    total_words = db.query(Word).count()
    total_sentences = db.query(Sentence).count()

    learned_sub = (
        db.query(
            UserWordLearning.user_id.label("uid"),
            func.count(UserWordLearning.id).label("learned"),
            func.sum(case((UserWordLearning.is_mastered.is_(True), 1), else_=0)).label("mastered"),
        )
        .group_by(UserWordLearning.user_id)
        .subquery()
    )
    learned_stats = db.query(learned_sub.c.learned, learned_sub.c.mastered).all()
    users_with_word_activity = len(learned_stats)
    avg_learned = (
        sum(int(r[0] or 0) for r in learned_stats) / users_with_word_activity
        if users_with_word_activity
        else 0.0
    )
    avg_mastered = (
        sum(int(r[1] or 0) for r in learned_stats) / users_with_word_activity
        if users_with_word_activity
        else 0.0
    )

    buckets = [0, 0, 0, 0, 0]
    labels = ["0-20%", "20-40%", "40-60%", "60-80%", "80-100%"]
    for learned, mastered in learned_stats:
        ln = int(learned or 0)
        if ln <= 0:
            continue
        m = int(mastered or 0)
        ratio = m / ln
        idx = min(4, int(ratio * 5))
        buckets[idx] += 1
    mastery_buckets = [AdminMasteryBucket(label=labels[i], user_count=buckets[i]) for i in range(5)]

    sp_sub = (
        db.query(
            UserSentencePractice.user_id,
            func.count(distinct(UserSentencePractice.sentence_id)),
        )
        .group_by(UserSentencePractice.user_id)
        .having(func.count(distinct(UserSentencePractice.sentence_id)) > 0)
        .all()
    )
    if sp_sub:
        avg_sent = sum(int(c or 0) for _, c in sp_sub) / len(sp_sub)
    else:
        avg_sent = 0.0

    exam_avg = db.query(func.avg(UserExam.score)).scalar()
    exam_total = db.query(func.count(UserExam.id)).scalar()

    dlg_total = (
        db.query(func.count(UserDialogueNoteLearned.id))
        .join(XhsNote, XhsNote.id == UserDialogueNoteLearned.note_db_id)
        .filter(*_dialogue_learned_join_filters())
        .scalar()
    )
    dlg_total = int(dlg_total or 0)

    users_dlg = (
        db.query(func.count(distinct(UserDialogueNoteLearned.user_id)))
        .join(XhsNote, XhsNote.id == UserDialogueNoteLearned.note_db_id)
        .filter(*_dialogue_learned_join_filters())
        .scalar()
    )
    users_dlg = int(users_dlg or 0)
    avg_dlg = round(dlg_total / users_dlg, 2) if users_dlg else 0.0

    return AdminLearningAnalyticsOut(
        total_users=total_users,
        words_library_total=total_words,
        sentences_library_total=total_sentences,
        users_with_word_activity=users_with_word_activity,
        avg_words_learned=round(avg_learned, 2),
        avg_words_mastered=round(avg_mastered, 2),
        avg_sentence_distinct_practiced=round(avg_sent, 2),
        avg_exam_score=round(float(exam_avg), 2) if exam_avg is not None else None,
        total_exam_submits=int(exam_total or 0),
        dialogue_marked_done_total=dlg_total,
        users_with_dialogue_activity=users_dlg,
        avg_dialogue_completions_per_user=avg_dlg,
        mastery_buckets=mastery_buckets,
    )


def _build_learning_trends_core(
    db: Session,
    days: int,
    user_id: int | None,
    nickname: str | None,
) -> AdminLearningTrendOut:
    """学习趋势点序列（与 /learning-trends 同一聚合逻辑）。"""
    days = min(max(3, days), 90)
    utc_today = datetime.utcnow().date()
    points: list[AdminLearningTrendPoint] = []
    for i in range(days - 1, -1, -1):
        d = utc_today - timedelta(days=i)
        start = datetime(d.year, d.month, d.day)
        end = start + timedelta(days=1)

        vq = db.query(func.count(UserWordLearning.id)).filter(
            UserWordLearning.last_answer_at.isnot(None),
            UserWordLearning.last_answer_at >= start,
            UserWordLearning.last_answer_at < end,
        )
        sq = db.query(func.count(UserSentencePractice.id)).filter(
            UserSentencePractice.last_practiced_at >= start,
            UserSentencePractice.last_practiced_at < end,
        )
        eq = db.query(func.count(UserExam.id)).filter(
            UserExam.created_at >= start,
            UserExam.created_at < end,
        )
        if user_id is not None:
            vq = vq.filter(UserWordLearning.user_id == user_id)
            sq = sq.filter(UserSentencePractice.user_id == user_id)
            eq = eq.filter(UserExam.user_id == user_id)

        vocab_n = vq.scalar()
        sent_n = sq.scalar()
        exam_n = eq.scalar()
        points.append(
            AdminLearningTrendPoint(
                date=d.isoformat(),
                vocab_answer_events=int(vocab_n or 0),
                sentence_practice_rows=int(sent_n or 0),
                exam_submits=int(exam_n or 0),
            )
        )

    return AdminLearningTrendOut(
        days=days,
        points=points,
        scope="user" if user_id is not None else "site",
        user_id=user_id,
        nickname=nickname,
    )


def _mastery_bucket_chart_png(buckets: list[AdminMasteryBucket]) -> bytes:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [b.label for b in buckets]
    counts = [b.user_count for b in buckets]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=120)
    ax.bar(labels, counts, color="#57534e", edgecolor="#44403c", linewidth=0.6)
    ax.set_ylabel("用户数")
    ax.set_xlabel("已掌握 / 已学 比例区间")
    ax.set_title("已学用户 · 掌握占已学比例分布")
    for i, c in enumerate(counts):
        if c > 0:
            ax.text(i, c, str(c), ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    bio = BytesIO()
    fig.savefig(bio, format="png", bbox_inches="tight")
    plt.close(fig)
    return bio.getvalue()


def _trend_line_chart_png(points: list[AdminLearningTrendPoint], title: str) -> bytes:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not points:
        fig, ax = plt.subplots(figsize=(9, 3.5), dpi=120)
        ax.text(0.5, 0.5, "无数据", ha="center", va="center")
        bio = BytesIO()
        fig.savefig(bio, format="png", bbox_inches="tight")
        plt.close(fig)
        return bio.getvalue()

    dates = [p.date for p in points]
    v = [p.vocab_answer_events for p in points]
    s = [p.sentence_practice_rows for p in points]
    e = [p.exam_submits for p in points]
    n = len(points)
    x = list(range(n))
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=120)
    ax.plot(x, v, "o-", color="#3f4f46", linewidth=2, markersize=4, label="词汇活跃")
    ax.plot(x, s, "s-", color="#64748b", linewidth=2, markersize=4, label="听说更新")
    ax.plot(x, e, "^-", color="#a8a29e", linewidth=2, markersize=4, label="自测提交")
    step = max(1, n // 10)
    tick_idx = list(range(0, n, step))
    if tick_idx[-1] != n - 1:
        tick_idx.append(n - 1)
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([dates[i][5:] if len(dates[i]) >= 10 else dates[i] for i in tick_idx], rotation=35, ha="right")
    ax.set_ylabel("条数 / 次数")
    ax.legend(loc="upper left", fontsize=9)
    ax.set_title(title)
    ax.grid(True, alpha=0.25, linestyle="--")
    fig.tight_layout()
    bio = BytesIO()
    fig.savefig(bio, format="png", bbox_inches="tight")
    plt.close(fig)
    return bio.getvalue()


def _count_map(rows: list[tuple[int, int]]) -> dict[int, int]:
    return {int(uid): int(c or 0) for uid, c in rows}


def _float_map(rows: list[tuple[int, float | None]]) -> dict[int, float]:
    out: dict[int, float] = {}
    for uid, v in rows:
        if v is not None:
            out[int(uid)] = float(v)
    return out


def _streak_from_dates(ds: set[date], utc_today: date) -> int:
    """连续有活动的天数：锚点为最近一次活动日，若距今天超过 1 天则视为已断。"""
    if not ds:
        return 0
    anchor = max(ds)
    if (utc_today - anchor).days > 1:
        return 0
    n = 0
    t = anchor
    while t in ds:
        n += 1
        t = t - timedelta(days=1)
    return n


def _merged_distinct_study_days_map(db: Session, user_ids: list[int]) -> dict[int, int]:
    """词汇 last_answer_at 与听说 last_practiced_at 的 UTC 日期并集大小（全量）。"""
    by_u: dict[int, set[date]] = defaultdict(set)
    w_all = (
        db.query(UserWordLearning.user_id, cast(UserWordLearning.last_answer_at, Date))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.last_answer_at.isnot(None),
        )
        .distinct()
        .all()
    )
    for uid, d in w_all:
        if d is not None:
            by_u[int(uid)].add(d)
    s_all = (
        db.query(UserSentencePractice.user_id, cast(UserSentencePractice.last_practiced_at, Date))
        .filter(UserSentencePractice.user_id.in_(user_ids))
        .distinct()
        .all()
    )
    for uid, d in s_all:
        if d is not None:
            by_u[int(uid)].add(d)
    return {uid: len(ds) for uid, ds in by_u.items()}


def _build_activity_dates_by_user(
    db: Session,
    user_ids: list[int],
    since: datetime,
) -> dict[int, set[date]]:
    by_u: dict[int, set[date]] = defaultdict(set)
    wrows = (
        db.query(UserWordLearning.user_id, cast(UserWordLearning.last_answer_at, Date))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.last_answer_at.isnot(None),
            UserWordLearning.last_answer_at >= since,
        )
        .distinct()
        .all()
    )
    for uid, d in wrows:
        if d is not None:
            by_u[int(uid)].add(d)
    srows = (
        db.query(UserSentencePractice.user_id, cast(UserSentencePractice.last_practiced_at, Date))
        .filter(
            UserSentencePractice.user_id.in_(user_ids),
            UserSentencePractice.last_practiced_at >= since,
        )
        .distinct()
        .all()
    )
    for uid, d in srows:
        if d is not None:
            by_u[int(uid)].add(d)
    return by_u


@router.get("/picker", response_model=AdminUserPickerOut)
def user_picker(
    limit: int = 300,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminUserPickerOut:
    """趋势图切换用户用：轻量 id + 昵称列表。"""
    limit = min(max(1, limit), 500)
    rows = db.query(User.id, User.username).order_by(User.id.asc()).limit(limit).all()
    return AdminUserPickerOut(
        items=[AdminUserPickerItem(user_id=int(i), nickname=str(n)) for i, n in rows]
    )


@router.get("/learning-analytics", response_model=AdminLearningAnalyticsOut)
def learning_analytics(
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminLearningAnalyticsOut:
    """全站可落地指标的聚合与掌握度分布。"""
    return _build_learning_analytics(db)


@router.get("/learning-trends", response_model=AdminLearningTrendOut)
def learning_trends(
    days: int = 14,
    user_id: int | None = None,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminLearningTrendOut:
    """最近 N 天学习趋势：全站或指定 user_id（词汇 / 听说 / 阶段性自测）。"""
    days = min(max(3, days), 90)
    nickname: str | None = None
    if user_id is not None:
        u = db.query(User).filter(User.id == user_id).first()
        if not u:
            raise HTTPException(status_code=404, detail="用户不存在")
        nickname = u.username
    return _build_learning_trends_core(db, days, user_id, nickname)


def _build_learning_items_for_users(
    db: Session,
    users: list[User],
) -> tuple[int, int, list[AdminUserLearningRow]]:
    """按用户列表聚合学习进度行（与列表接口同一口径）。"""
    total_words = db.query(Word).count()
    total_sentences = db.query(Sentence).count()
    user_ids = [u.id for u in users]
    if not user_ids:
        return total_words, total_sentences, []

    utc_today = datetime.utcnow().date()
    today = date.today()
    now = datetime.utcnow()
    d7 = now - timedelta(days=7)
    d30 = now - timedelta(days=30)
    since_streak = datetime.combine(utc_today, datetime.min.time()) - timedelta(days=730)

    learned_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(UserWordLearning.user_id.in_(user_ids))
        .group_by(UserWordLearning.user_id)
        .all()
    )
    learned_map = _count_map(learned_rows)

    mastered_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.is_mastered.is_(True),
        )
        .group_by(UserWordLearning.user_id)
        .all()
    )
    mastered_map = _count_map(mastered_rows)

    notebook_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.status == 2,
        )
        .group_by(UserWordLearning.user_id)
        .all()
    )
    notebook_map = _count_map(notebook_rows)

    w7_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.last_answer_at.isnot(None),
            UserWordLearning.last_answer_at >= d7,
        )
        .group_by(UserWordLearning.user_id)
        .all()
    )
    w7_map = _count_map(w7_rows)

    w30_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.last_answer_at.isnot(None),
            UserWordLearning.last_answer_at >= d30,
        )
        .group_by(UserWordLearning.user_id)
        .all()
    )
    w30_map = _count_map(w30_rows)

    study_days_full_map = _merged_distinct_study_days_map(db, user_ids)

    due_rows = (
        db.query(UserWordLearning.user_id, func.count(UserWordLearning.id))
        .filter(
            UserWordLearning.user_id.in_(user_ids),
            UserWordLearning.is_mastered.is_(False),
            UserWordLearning.next_review_date <= today,
        )
        .group_by(UserWordLearning.user_id)
        .all()
    )
    due_map = _count_map(due_rows)

    sent_dist_rows = (
        db.query(
            UserSentencePractice.user_id,
            func.count(distinct(UserSentencePractice.sentence_id)),
        )
        .filter(UserSentencePractice.user_id.in_(user_ids))
        .group_by(UserSentencePractice.user_id)
        .all()
    )
    sent_dist_map = _count_map(sent_dist_rows)

    sent_sum_rows = (
        db.query(
            UserSentencePractice.user_id,
            func.coalesce(func.sum(UserSentencePractice.practice_count), 0),
        )
        .filter(UserSentencePractice.user_id.in_(user_ids))
        .group_by(UserSentencePractice.user_id)
        .all()
    )
    sent_sum_map = {int(uid): int(c or 0) for uid, c in sent_sum_rows}

    s7_rows = (
        db.query(UserSentencePractice.user_id, func.count(UserSentencePractice.id))
        .filter(
            UserSentencePractice.user_id.in_(user_ids),
            UserSentencePractice.last_practiced_at >= d7,
        )
        .group_by(UserSentencePractice.user_id)
        .all()
    )
    s7_map = _count_map(s7_rows)

    s30_rows = (
        db.query(UserSentencePractice.user_id, func.count(UserSentencePractice.id))
        .filter(
            UserSentencePractice.user_id.in_(user_ids),
            UserSentencePractice.last_practiced_at >= d30,
        )
        .group_by(UserSentencePractice.user_id)
        .all()
    )
    s30_map = _count_map(s30_rows)

    sent_mastered_rows = (
        db.query(UserSentencePractice.user_id, func.count(UserSentencePractice.id))
        .filter(
            UserSentencePractice.user_id.in_(user_ids),
            UserSentencePractice.is_mastered.is_(True),
        )
        .group_by(UserSentencePractice.user_id)
        .all()
    )
    sent_mastered_map = _count_map(sent_mastered_rows)

    exam_attempt_rows = (
        db.query(UserExam.user_id, func.count(UserExam.id))
        .filter(UserExam.user_id.in_(user_ids))
        .group_by(UserExam.user_id)
        .all()
    )
    exam_attempt_map = _count_map(exam_attempt_rows)

    exam_avg_rows = (
        db.query(UserExam.user_id, func.avg(UserExam.score))
        .filter(UserExam.user_id.in_(user_ids))
        .group_by(UserExam.user_id)
        .all()
    )
    exam_avg_map = _float_map(exam_avg_rows)

    exam_pass_rows = (
        db.query(
            UserExam.user_id,
            func.sum(case((UserExam.score >= 80, 1), else_=0)),
            func.count(UserExam.id),
        )
        .filter(UserExam.user_id.in_(user_ids))
        .group_by(UserExam.user_id)
        .all()
    )
    exam_pass_map: dict[int, float] = {}
    for uid, passed, total in exam_pass_rows:
        t = int(total or 0)
        if t > 0:
            exam_pass_map[int(uid)] = round(100.0 * int(passed or 0) / t, 1)

    exam_best_rows = (
        db.query(UserExam.user_id, func.max(UserExam.score))
        .filter(UserExam.user_id.in_(user_ids))
        .group_by(UserExam.user_id)
        .all()
    )
    exam_best_map = {int(uid): float(s) for uid, s in exam_best_rows if s is not None}

    latest_by_user: dict[int, UserExam] = {}
    latest_exams = (
        db.query(UserExam)
        .filter(UserExam.user_id.in_(user_ids))
        .order_by(UserExam.user_id.asc(), UserExam.id.desc())
        .all()
    )
    for ex in latest_exams:
        if ex.user_id not in latest_by_user:
            latest_by_user[ex.user_id] = ex

    dlg_count_rows = (
        db.query(UserDialogueNoteLearned.user_id, func.count(UserDialogueNoteLearned.id))
        .join(XhsNote, XhsNote.id == UserDialogueNoteLearned.note_db_id)
        .filter(UserDialogueNoteLearned.user_id.in_(user_ids), *_dialogue_learned_join_filters())
        .group_by(UserDialogueNoteLearned.user_id)
        .all()
    )
    dlg_count_map = _count_map(dlg_count_rows)

    dlg_last_rows = (
        db.query(UserDialogueNoteLearned.user_id, func.max(UserDialogueNoteLearned.learned_at))
        .join(XhsNote, XhsNote.id == UserDialogueNoteLearned.note_db_id)
        .filter(UserDialogueNoteLearned.user_id.in_(user_ids), *_dialogue_learned_join_filters())
        .group_by(UserDialogueNoteLearned.user_id)
        .all()
    )
    dlg_last_map: dict[int, datetime] = {}
    for uid, dt in dlg_last_rows:
        if dt is not None:
            dlg_last_map[int(uid)] = dt

    activity_by_user = _build_activity_dates_by_user(db, user_ids, since_streak)

    items: list[AdminUserLearningRow] = []
    for u in users:
        uid = u.id
        wl = learned_map.get(uid, 0)
        practiced = sent_dist_map.get(uid, 0)
        new_sent = max(0, total_sentences - practiced) if total_sentences else 0
        all_sent = total_sentences > 0 and practiced >= total_sentences
        last_ex = latest_by_user.get(uid)
        last_at = last_ex.created_at if last_ex else None

        dlg_last_at = dlg_last_map.get(uid)

        vocab_pct = round(100.0 * wl / total_words, 1) if total_words else 0.0
        sent_pct = round(100.0 * practiced / total_sentences, 1) if total_sentences else 0.0
        mastered_pct = round(100.0 * mastered_map.get(uid, 0) / wl, 1) if wl else 0.0

        ds = activity_by_user.get(uid, set())
        streak = _streak_from_dates(ds, utc_today)
        study_days_merged = study_days_full_map.get(uid, 0)

        items.append(
            AdminUserLearningRow(
                nickname=u.username,
                user_id=uid,
                words_learned=wl,
                words_mastered=mastered_map.get(uid, 0),
                due_reviews_today=due_map.get(uid, 0),
                new_words_remaining=max(0, total_words - wl),
                notebook_words=notebook_map.get(uid, 0),
                words_active_7d=w7_map.get(uid, 0),
                words_active_30d=w30_map.get(uid, 0),
                vocab_library_completion_pct=vocab_pct,
                mastered_of_learned_pct=mastered_pct,
                study_distinct_days=study_days_merged,
                study_streak_days=streak,
                sentences_practiced_distinct=practiced,
                sentences_new_remaining=new_sent,
                sentence_practice_opens=sent_sum_map.get(uid, 0),
                sentences_active_7d=s7_map.get(uid, 0),
                sentences_active_30d=s30_map.get(uid, 0),
                sentence_library_completion_pct=sent_pct,
                sentences_all_practiced=all_sent,
                sentences_mastered=sent_mastered_map.get(uid, 0),
                exam_attempts=exam_attempt_map.get(uid, 0),
                exam_avg_score=round(exam_avg_map[uid], 2) if uid in exam_avg_map else None,
                exam_pass_rate_pct=exam_pass_map.get(uid),
                exam_last_score=float(last_ex.score) if last_ex else None,
                exam_last_paper_type=(getattr(last_ex, "paper_type", None) or None) if last_ex else None,
                exam_last_vocab_correct=last_ex.vocab_correct if last_ex else None,
                exam_last_vocab_total=last_ex.vocab_total if last_ex else None,
                exam_best_score=exam_best_map.get(uid),
                exam_last_at=last_at,
                exam_last_at_beijing=naive_utc_to_beijing_str(last_at),
                dialogues_completed_count=dlg_count_map.get(uid, 0),
                dialogues_last_completed_at=dlg_last_at,
                dialogues_last_completed_at_beijing=naive_utc_to_beijing_str(dlg_last_at),
            )
        )

    return total_words, total_sentences, items


def _paper_type_label(pt: str | None) -> str:
    if not pt:
        return ""
    m = {
        "vocab": "词汇",
        "listening": "听力",
        "translation": "翻译",
        "mixed": "综合",
    }
    return m.get(str(pt), str(pt))


@router.get("/learning-progress", response_model=AdminUserLearningListOut)
def learning_progress(
    skip: int = 0,
    limit: int = 30,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminUserLearningListOut:
    skip = max(0, skip)
    limit = min(max(1, limit), 100)
    total_users = db.query(User).count()
    users = db.query(User).order_by(User.id.asc()).offset(skip).limit(limit).all()
    total_words, total_sentences, items = _build_learning_items_for_users(db, users)
    return AdminUserLearningListOut(
        total=total_users,
        skip=skip,
        limit=limit,
        words_library_total=total_words,
        sentences_library_total=total_sentences,
        items=items,
    )


def _append_trend_sheet(wb: Workbook, sheet_title: str, trend: AdminLearningTrendOut) -> None:
    ws = wb.create_sheet(sheet_title)
    ws.append(["范围", trend.scope, "用户ID", trend.user_id or "", "昵称", trend.nickname or ""])
    ws.append(["天数", trend.days])
    ws.append(["说明", trend.note])
    ws.append([])
    ws.append(["UTC日期", "词汇活跃", "听说更新", "自测提交"])
    for p in trend.points:
        ws.append(
            [
                p.date,
                p.vocab_answer_events,
                p.sentence_practice_rows,
                p.exam_submits,
            ]
        )
    chart_title = f"学习趋势（全站，近{trend.days}天，UTC日）"
    png = _trend_line_chart_png(trend.points, chart_title)
    img = XLImage(BytesIO(png))
    img.width = 920
    img.height = 400
    anchor_row = len(trend.points) + 8
    img.anchor = f"A{anchor_row}"
    ws.add_image(img)


@router.get("/learning-progress/export")
def export_learning_progress_excel(
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> StreamingResponse:
    """导出「用户学习进度」页全部数据：全站分析、7/14/30 天趋势（表+图）、用户明细表。"""
    users = db.query(User).order_by(User.id.asc()).all()
    total_words, total_sentences, items = _build_learning_items_for_users(db, users)
    analytics = _build_learning_analytics(db)
    trend_7 = _build_learning_trends_core(db, 7, None, None)
    trend_14 = _build_learning_trends_core(db, 14, None, None)
    trend_30 = _build_learning_trends_core(db, 30, None, None)

    wb = Workbook()
    ws_info = wb.active
    ws_info.title = "说明"
    exported_at = datetime.utcnow()
    ws_info.append(["学习进度 · 全量导出", ""])
    ws_info.append(["导出时间(UTC)", exported_at.isoformat()])
    ws_info.append(["注册用户", analytics.total_users])
    ws_info.append(["词库总词条", total_words])
    ws_info.append(["语句库总句数", total_sentences])
    ws_info.append(["导出用户行数", len(items)])
    ws_info.append([])
    ws_info.append(["工作表", "内容"])
    ws_info.append(["全站分析", "与页面「全站定量分析」一致的指标 + 掌握度分桶表 + 柱状图"])
    ws_info.append(["趋势7天", "全站 UTC 日聚合明细 + 折线图（词汇/听说/自测）"])
    ws_info.append(["趋势14天", "同上"])
    ws_info.append(["趋势30天", "同上"])
    ws_info.append(["用户索引", "全部注册用户 ID 与昵称（与明细表一致）"])
    ws_info.append(["学习进度", "全部用户与列表页相同的明细列（另含最近自测 UTC 时间）"])
    ws_info.append([])
    ws_info.append(["全站分析说明", analytics.note])

    ws_a = wb.create_sheet("全站分析")
    ws_a.append(["指标", "值"])
    ws_a.append(["注册用户", analytics.total_users])
    ws_a.append(["词库总词条", analytics.words_library_total])
    ws_a.append(["语句库总句数", analytics.sentences_library_total])
    ws_a.append(["有过词学习用户数", analytics.users_with_word_activity])
    ws_a.append(["人均已学词(有记录用户)", analytics.avg_words_learned])
    ws_a.append(["人均已掌握词(同上)", analytics.avg_words_mastered])
    ws_a.append(["人均已练不同句(练过句的用户)", analytics.avg_sentence_distinct_practiced])
    ws_a.append(["自测提交总次数", analytics.total_exam_submits])
    ws_a.append(["全站自测均分", analytics.avg_exam_score if analytics.avg_exam_score is not None else ""])
    ws_a.append(["对话标记已学完(有效笔记)", analytics.dialogue_marked_done_total])
    ws_a.append(["有过对话已学完用户数", analytics.users_with_dialogue_activity])
    ws_a.append(["人均对话已学完(上述用户)", analytics.avg_dialogue_completions_per_user])
    ws_a.append([])
    ws_a.append(["掌握度分桶(仅已学>0用户)", ""])
    ws_a.append(["区间", "用户数"])
    for b in analytics.mastery_buckets:
        ws_a.append([b.label, b.user_count])
    ws_a.append([])
    ws_a.append(["说明", analytics.note])
    bar_png = _mastery_bucket_chart_png(analytics.mastery_buckets)
    bar_img = XLImage(BytesIO(bar_png))
    bar_img.width = 720
    bar_img.height = 380
    bar_img.anchor = "D2"
    ws_a.add_image(bar_img)

    _append_trend_sheet(wb, "趋势7天", trend_7)
    _append_trend_sheet(wb, "趋势14天", trend_14)
    _append_trend_sheet(wb, "趋势30天", trend_30)

    ws_idx = wb.create_sheet("用户索引")
    ws_idx.append(["用户ID", "昵称"])
    for u in users:
        ws_idx.append([u.id, u.username or ""])

    ws = wb.create_sheet("学习进度")
    ws.append(
        [
            "导出说明",
            f"词库总词条={total_words}",
            f"语句库总句数={total_sentences}",
            f"用户数={len(items)}",
        ]
    )

    headers = [
        "用户ID",
        "昵称",
        "已学词",
        "已掌握词",
        "待复习(当日)",
        "剩余新词",
        "已练不同句",
        "剩余句",
        "练习次数(累计)",
        "句掌握",
        "全练完",
        "自测次数",
        "自测均分",
        "自测≥80%占比",
        "最近得分",
        "最近卷型",
        "最近答对/总题",
        "最高得分",
        "最近时间(北京)",
        "最近自测时间(UTC)",
        "生词本",
        "词活跃7天",
        "词活跃30天",
        "句活跃7天",
        "句活跃30天",
        "词库完成%",
        "掌握/已学%",
        "学习天(累计)",
        "连续天",
        "句库完成%",
        "对话已学完篇",
        "对话最近学完(北京)",
    ]
    ws.append(headers)

    for r in items:
        c = r.exam_last_vocab_correct
        t = r.exam_last_vocab_total
        ratio = f"{c}/{t}" if c is not None and t is not None else ""
        last_utc = ""
        if r.exam_last_at is not None:
            last_utc = r.exam_last_at.isoformat()
        ws.append(
            [
                r.user_id,
                r.nickname,
                r.words_learned,
                r.words_mastered,
                r.due_reviews_today,
                r.new_words_remaining,
                r.sentences_practiced_distinct,
                r.sentences_new_remaining,
                r.sentence_practice_opens,
                r.sentences_mastered,
                "是" if r.sentences_all_practiced else "否",
                r.exam_attempts,
                round(r.exam_avg_score, 2) if r.exam_avg_score is not None else "",
                f"{r.exam_pass_rate_pct}%" if r.exam_pass_rate_pct is not None else "",
                round(r.exam_last_score, 2) if r.exam_last_score is not None else "",
                _paper_type_label(r.exam_last_paper_type),
                ratio,
                round(r.exam_best_score, 2) if r.exam_best_score is not None else "",
                r.exam_last_at_beijing or "",
                last_utc,
                r.notebook_words,
                r.words_active_7d,
                r.words_active_30d,
                r.sentences_active_7d,
                r.sentences_active_30d,
                r.vocab_library_completion_pct,
                r.mastered_of_learned_pct,
                r.study_distinct_days,
                r.study_streak_days,
                r.sentence_library_completion_pct,
                r.dialogues_completed_count,
                r.dialogues_last_completed_at_beijing or "",
            ]
        )

    buf = BytesIO()
    wb.save(buf)
    data = buf.getvalue()
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M")
    fname = f"learning_progress_{stamp}.xlsx"
    ascii_name = "learning_progress_export.xlsx"
    cd = f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(fname)}"
    return StreamingResponse(
        BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": cd},
    )
