"""
每日学习队列：约 30% 到期复习 + 70% 新词；偏好场景优先，不足时扩展相近场景；
词库学完后以薄弱项（easiness 低）循环填充。
"""

from __future__ import annotations

import json
import math
import random
from datetime import date

from sqlalchemy.orm import Session

from app.models.learning import UserWordLearning
from app.models.user import User
from app.domain.public_word_library import PUBLIC_WORD_LIBRARY_CATEGORY
from app.models.word import Word
from app.services.learning_scene_filters import (
    order_word_ids_by_learning_scenes,
    parse_user_learning_scenes,
    word_categories_for_learning_scenes,
)

# 偏好场景不足时，按邻近业务域补充
RELATED_CATEGORIES: dict[str, list[str]] = {
    "电商运营": ["物流仓储", "市场营销", "跨境基础"],
    "市场营销": ["电商运营", "数据分析"],
    "产品开发": ["项目管理", "数据分析"],
    "物流仓储": ["电商运营", "跨境基础"],
    "数据分析": ["市场营销", "产品开发"],
    "项目管理": ["产品开发"],
    "法律法规": ["项目管理", "跨境基础"],
    "跨境基础": ["电商运营", "物流仓储"],
}


def _target_queue_size(daily_minutes: int) -> int:
    """计划学习量：约 0.75 词/分钟，上下限防止过小/过大。"""
    return max(6, min(28, round(daily_minutes * 0.75)))


def parse_preferred_categories(user: User) -> list[str]:
    raw = user.preferred_categories_json
    if not raw:
        return []
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [str(x).strip() for x in data if str(x).strip()]
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    return []


def _expand_related(cats: list[str]) -> list[str]:
    seen = set(cats)
    out: list[str] = []
    for c in cats:
        for x in RELATED_CATEGORIES.get(c, []):
            if x not in seen:
                seen.add(x)
                out.append(x)
    return out


def generate_daily_queue(db: Session, user: User) -> tuple[list[tuple[Word, str]], dict]:
    """
    返回 [(Word, queue_role), ...]，queue_role 为 'review' 或 'new'；
    meta 供前端展示今日组成与边界提示。
    """
    uid = user.id
    # 未设置或异常时长时用默认 20 分钟，保证有计划上限可展示
    dm = int(user.daily_minutes or 0)
    if dm <= 0:
        dm = 20
    target = _target_queue_size(dm)
    # 理想比例：约 30% 复习位 / 70% 新词位（用于文案与统计）
    planned_review_slots = max(1, math.ceil(target * 0.3))
    planned_new_slots = target - planned_review_slots
    today = date.today()

    total_library = db.query(Word).count()

    due_query = db.query(UserWordLearning).filter(
        UserWordLearning.user_id == uid,
        UserWordLearning.is_mastered.is_(False),
        UserWordLearning.next_review_date <= today,
    )
    due_backlog = due_query.count()
    due_pull = max(planned_review_slots * 8, planned_review_slots + 24)
    due_raw = (
        due_query.order_by(
            UserWordLearning.easiness_factor.asc(),
            UserWordLearning.next_review_date.asc(),
        )
        .limit(due_pull)
        .all()
    )
    learning_scenes = parse_user_learning_scenes(user)
    learning_cats = word_categories_for_learning_scenes(learning_scenes)
    if learning_cats and due_raw:
        ord_ids = order_word_ids_by_learning_scenes(
            db, [d.word_id for d in due_raw], learning_cats
        )
        pos = {wid: i for i, wid in enumerate(ord_ids)}
        due_raw.sort(key=lambda d: pos.get(d.word_id, 10**9))
    due_items = due_raw[:planned_review_slots]
    review_ids_ordered = [d.word_id for d in due_items]
    review_pairs: list[tuple[Word, str]] = []
    if review_ids_ordered:
        wmap = {w.id: w for w in db.query(Word).filter(Word.id.in_(review_ids_ordered)).all()}
        for wid in review_ids_ordered:
            w = wmap.get(wid)
            if w:
                review_pairs.append((w, "review"))

    learned_subq = db.query(UserWordLearning.word_id).filter(UserWordLearning.user_id == uid)
    new_base = db.query(Word).filter(~Word.id.in_(learned_subq))

    preferred = parse_preferred_categories(user)
    pool: list[Word] = []
    # 候选池按「整日上限」扩充：今日若无到期复习，新词可能占满 target
    pool_fill_min = target
    in_pool_ids: set[int] = set()

    def take_shuffled(q) -> None:
        rows = list(q.all())
        random.shuffle(rows)
        for w in rows:
            if w.id not in in_pool_ids:
                pool.append(w)
                in_pool_ids.add(w.id)

    # 无学习场景映射且无偏好：与旧版一致，全部新词随机
    if not learning_cats and not preferred:
        all_new = list(new_base.all())
        random.shuffle(all_new)
        pool = all_new
    else:
        # 1) 用户贡献的公共词库优先；再按所选「学习场景」对应 category
        if learning_cats:
            take_shuffled(new_base.filter(Word.category == PUBLIC_WORD_LIBRARY_CATEGORY))
            take_shuffled(new_base.filter(Word.category.in_(learning_cats)))
        # 2) 学习计划中的偏好词库场景
        if preferred:
            take_shuffled(new_base.filter(Word.category.in_(preferred)))
        # 3) 邻近业务域（对学习场景类别 ∪ 偏好场景 一起扩展）
        if len(pool) < pool_fill_min:
            seed = list(learning_cats) + [c for c in preferred if c not in learning_cats]
            rel = _expand_related(seed) if seed else []
            if rel:
                q = new_base.filter(Word.category.in_(rel))
                if in_pool_ids:
                    q = q.filter(~Word.id.in_(in_pool_ids))
                take_shuffled(q)
        # 4) 其余新词补足
        if len(pool) < pool_fill_min:
            q = new_base
            if in_pool_ids:
                q = q.filter(~Word.id.in_(in_pool_ids))
            take_shuffled(q)

    # 今日到期复习占多少 slot，剩余全部给新词（避免「无到期却仍占 30% 复习空位」导致只下发 10 个）
    review_slots_used = len(review_pairs)
    new_cap = max(0, target - review_slots_used)

    new_pairs: list[tuple[Word, str]] = []
    seen_ids = set()
    for w in pool:
        if len(new_pairs) >= new_cap:
            break
        if w.id not in seen_ids:
            new_pairs.append((w, "new"))
            seen_ids.add(w.id)

    queue_pairs = review_pairs + new_pairs
    used_ids = {w.id for w, _ in queue_pairs}

    # 仅当真正用「已学词按 easiness 补位」扩充队列时，才视为循环复习（薄弱优先）
    weak_loop_filler_added = 0
    if len(queue_pairs) < target:
        filler = (
            db.query(UserWordLearning)
            .filter(
                UserWordLearning.user_id == uid,
                UserWordLearning.is_mastered.is_(False),
            )
            .order_by(UserWordLearning.easiness_factor.asc(), UserWordLearning.next_review_date.asc())
        )
        filler_rows = list(filler.limit(target * 5).all())
        if learning_cats and filler_rows:
            ord_ids = order_word_ids_by_learning_scenes(
                db, [x.word_id for x in filler_rows], learning_cats
            )
            pos = {wid: i for i, wid in enumerate(ord_ids)}
            filler_rows.sort(key=lambda r: pos.get(r.word_id, 10**9))
        for item in filler_rows:
            if len(queue_pairs) >= target:
                break
            if item.word_id in used_ids:
                continue
            w = db.query(Word).filter(Word.id == item.word_id).first()
            if w:
                queue_pairs.append((w, "review"))
                used_ids.add(w.id)
                weak_loop_filler_added += 1

    if len(queue_pairs) < target:
        q2 = db.query(UserWordLearning).filter(UserWordLearning.user_id == uid)
        if used_ids:
            q2 = q2.filter(~UserWordLearning.word_id.in_(used_ids))
        q2 = q2.order_by(UserWordLearning.easiness_factor.asc())
        q2_rows = list(q2.limit(target * 5).all())
        if learning_cats and q2_rows:
            ord_ids2 = order_word_ids_by_learning_scenes(
                db, [x.word_id for x in q2_rows], learning_cats
            )
            pos2 = {wid: i for i, wid in enumerate(ord_ids2)}
            q2_rows.sort(key=lambda r: pos2.get(r.word_id, 10**9))
        for item in q2_rows:
            if len(queue_pairs) >= target:
                break
            if item.word_id in used_ids:
                continue
            w = db.query(Word).filter(Word.id == item.word_id).first()
            if w:
                queue_pairs.append((w, "review"))
                used_ids.add(w.id)
                weak_loop_filler_added += 1

    learned_count = db.query(UserWordLearning).filter(UserWordLearning.user_id == uid).count()
    all_learned = total_library > 0 and learned_count >= total_library

    actual_rev = sum(1 for _, r in queue_pairs if r == "review")
    actual_new = sum(1 for _, r in queue_pairs if r == "new")
    queue_len = len(queue_pairs)

    # 循环复习：仅在实际用薄弱项补位，或已学完整个词库且今日队列无新词时展示（与用户真实数据一致）
    review_loop_mode = weak_loop_filler_added > 0 or (
        all_learned and actual_new == 0 and queue_len > 0
    )

    hint: str | None = None
    if all_learned and actual_new == 0:
        hint = (
            "恭喜！您已学完当前词库全部单词，今日以薄弱项循环复习为主。"
            "可联系管理员扩充词库以继续学习新词。"
        )
    elif due_backlog > planned_review_slots:
        hint = (
            f"您有 {due_backlog} 个单词待复习，今日已优先安排最紧急的 {len(review_pairs)} 个；"
            "可适当增加每日学习时长以加快消化。"
        )

    meta = {
        # 与 actual_review + actual_new 一致，避免「共 15 词」与「复习+新学」对不上
        "target_total": queue_len,
        "planned_daily_target": target,
        "planned_review_slots": planned_review_slots,
        "planned_new_slots": planned_new_slots,
        "actual_review_in_queue": actual_rev,
        "actual_new_in_queue": actual_new,
        "due_review_backlog": due_backlog,
        "review_loop_mode": review_loop_mode,
        "all_words_in_library_learned": all_learned,
        "hint": hint,
    }
    return queue_pairs, meta
