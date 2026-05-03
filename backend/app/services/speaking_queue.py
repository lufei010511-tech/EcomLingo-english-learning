"""
听说每日选句：约 30% 复习位 / 70% 新句位（与词库策略一致）；已掌握句不参与常规抽取。
每日已服务次数记在 users.speaking_daily_stats_json。
"""

from __future__ import annotations

import json
import math
import random
from datetime import date

from sqlalchemy.orm import Session

from app.models.sentence import Sentence
from app.models.sentence_practice import UserSentencePractice
from app.models.user import User
from app.services.learning_scene_filters import (
    parse_user_learning_scenes,
    prefer_sentences_by_learning_scenes,
)


def _target_sentence_count(daily_minutes: int) -> int:
    """每日目标句数：略少于词数。"""
    return max(3, min(18, round(daily_minutes * 0.28)))


def _parse_daily_stats(user: User) -> tuple[date | None, int, int]:
    raw = getattr(user, "speaking_daily_stats_json", None) or ""
    if not raw:
        return None, 0, 0
    try:
        data = json.loads(raw)
        ds = data.get("d")
        if not ds:
            return None, 0, 0
        y, m, d = int(ds[:4]), int(ds[5:7]), int(ds[8:10])
        return date(y, m, d), int(data.get("r", 0)), int(data.get("n", 0))
    except (TypeError, ValueError, json.JSONDecodeError):
        return None, 0, 0


def _save_daily_stats(db: Session, user: User, d: date, r: int, n: int) -> None:
    user.speaking_daily_stats_json = json.dumps(
        {"d": d.isoformat(), "r": r, "n": n}, ensure_ascii=False
    )
    db.commit()
    db.refresh(user)


def _reset_stats_if_new_day(db: Session, user: User) -> tuple[int, int]:
    today = date.today()
    d0, r, n = _parse_daily_stats(user)
    if d0 != today:
        r, n = 0, 0
        _save_daily_stats(db, user, today, r, n)
    return r, n


def build_speaking_meta_and_pick(
    db: Session,
    user: User,
    rows: list[Sentence],
) -> tuple[Sentence | None, str, dict]:
    """
    返回 (选中的句, queue_role, meta_dict)。
    queue_role: new | review | loop
    meta_dict 用于 SpeakingDailyMetaOut。
    """
    if not rows:
        return None, "new", {}

    uid = user.id
    user_scenes = parse_user_learning_scenes(user)
    today = date.today()
    target = _target_sentence_count(user.daily_minutes)
    review_cap = max(1, math.ceil(target * 0.3))
    new_cap = max(0, target - review_cap)

    practices: dict[int, UserSentencePractice] = {
        p.sentence_id: p
        for p in db.query(UserSentencePractice).filter(UserSentencePractice.user_id == uid).all()
    }

    never = [s for s in rows if s.id not in practices]
    review_pool = [
        s
        for s in rows
        if s.id in practices and not practices[s.id].is_mastered
    ]
    mastered_ids = {
        sid for sid, p in practices.items() if p.is_mastered
    }

    due_backlog = len(review_pool)
    new_remaining = len(never)

    r_served, n_served = _reset_stats_if_new_day(db, user)

    def pick_sentence(pool: list[Sentence]) -> Sentence | None:
        if not pool:
            return None
        sub = prefer_sentences_by_learning_scenes(pool, user_scenes)
        return random.choice(sub)

    def meta_extra(
        review_loop: bool,
        hint: str | None,
    ) -> dict:
        return {
            "target_total": target,
            "planned_review_slots": review_cap,
            "planned_new_slots": new_cap,
            "served_review_today": r_served,
            "served_new_today": n_served,
            "due_review_backlog": due_backlog,
            "new_pool_remaining": new_remaining,
            "review_loop_mode": review_loop,
            "hint": hint,
        }

    # 1) 按计划槽位：先复习后新句
    pick: Sentence | None = None
    role = "new"

    if r_served < review_cap and review_pool:
        pick = pick_sentence(review_pool)
        role = "review"
    elif n_served < new_cap and never:
        pick = pick_sentence(never)
        role = "new"
    elif never:
        pick = pick_sentence(never)
        role = "new"
    elif review_pool:
        pick = pick_sentence(review_pool)
        role = "review"
    else:
        # 仅剩下已掌握或全练完：循环模式，从非掌握或全库随机
        non_mastered = [s for s in rows if s.id not in mastered_ids]
        if non_mastered:
            pick = pick_sentence(non_mastered)
            role = "loop"
        else:
            pick = pick_sentence(rows)
            role = "loop"
        return pick, role, meta_extra(True, None)

    return pick, role, meta_extra(False, None)


def increment_speaking_daily_stats(
    db: Session,
    user: User,
    queue_role: str,
) -> None:
    """在记录 practice 成功后，按本句本次的角色累加当日计数。"""
    db.refresh(user)
    today = date.today()
    d0, r, n = _parse_daily_stats(user)
    if d0 != today:
        r, n = 0, 0
    if queue_role == "review" or queue_role == "loop":
        r += 1
    elif queue_role == "new":
        n += 1
    _save_daily_stats(db, user, today, r, n)
