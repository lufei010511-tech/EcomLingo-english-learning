"""阶段性自测试卷：优先最近学过的词/句，排除历史卷面；不足则全库随机兜底，仍不足则允许重复。"""

from __future__ import annotations

import json
import random
import re
from datetime import datetime, timedelta
from difflib import SequenceMatcher

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.exam import UserExam
from app.models.learning import UserWordLearning
from app.models.sentence import Sentence
from app.models.sentence_practice import UserSentencePractice
from app.models.user import User
from app.models.word import Word


def _since_30d() -> datetime:
    return datetime.utcnow() - timedelta(days=30)


def _norm_en(s: str) -> str:
    t = (s or "").lower().strip()
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def translation_match(reference: str, user: str) -> bool:
    a, b = _norm_en(reference), _norm_en(user)
    if not b:
        return False
    if a == b:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.88


def listening_match(answer: str, user: str) -> bool:
    return _norm_en(answer) == _norm_en(user)


def pick_blank_token(english: str) -> tuple[str, str] | None:
    """返回 (原词, 带空格的展示句) 或 None。"""
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9-]{3,}", english or "")
    if not tokens:
        return None
    tokens.sort(key=len, reverse=True)
    for w in tokens:
        if english.count(w) == 1:
            display = english.replace(w, "____", 1)
            return w, display
    w = tokens[0]
    display = english.replace(w, "____", 1)
    return w, display


def _lookup_word_by_surface(db: Session, surface: str) -> Word | None:
    """听力挖空词在词库中的记录（不区分大小写）。"""
    s = (surface or "").strip()
    if not s:
        return None
    return db.query(Word).filter(func.lower(Word.word) == s.lower()).first()


def _format_word_tip_row(w: Word) -> str:
    parts: list[str] = []
    if w.phonetic:
        parts.append(f"音标 {w.phonetic}。")
    parts.append(f"「{w.word}」：{w.meaning}")
    if w.example_zh:
        parts.append(f"例（中）：{w.example_zh}")
    elif w.example:
        parts.append(f"例：{w.example}")
    return "".join(parts)


def _pick_vocab_distractor_meanings(
    db: Session, w: Word, pool_for_meanings: list[Word], all_meanings: list[str]
) -> list[str] | None:
    """
    干扰项优先：同场景 category → 难度接近（±1）→ 其余池内释义 → 全库补足。
    使四选一更「相关」，而非四个毫不相干领域。
    """
    correct = w.meaning
    cat = (w.category or "跨境基础").strip() or "跨境基础"
    diff = int(getattr(w, "difficulty", None) or 3)

    same_cat: list[str] = []
    for x in pool_for_meanings:
        if not x.meaning or x.meaning == correct:
            continue
        xc = (x.category or "跨境基础").strip() or "跨境基础"
        if xc == cat and x.meaning not in same_cat:
            same_cat.append(x.meaning)

    near_diff: list[str] = []
    for x in pool_for_meanings:
        if not x.meaning or x.meaning == correct or x.meaning in same_cat:
            continue
        xd = int(getattr(x, "difficulty", None) or 3)
        if abs(xd - diff) <= 1 and x.meaning not in near_diff:
            near_diff.append(x.meaning)

    pool_rest: list[str] = []
    for m in all_meanings:
        if m != correct and m not in same_cat and m not in near_diff and m not in pool_rest:
            pool_rest.append(m)

    chosen: list[str] = []
    random.shuffle(same_cat)
    random.shuffle(near_diff)
    random.shuffle(pool_rest)

    for bucket in (same_cat, near_diff, pool_rest):
        for m in bucket:
            if len(chosen) >= 3:
                break
            if m not in chosen:
                chosen.append(m)
        if len(chosen) >= 3:
            break

    if len(chosen) < 3:
        extra = (
            db.query(Word.meaning)
            .filter(Word.meaning != correct, Word.category == cat)
            .limit(50)
            .all()
        )
        random.shuffle(extra)
        for (m,) in extra:
            if m and m not in chosen and m != correct:
                chosen.append(m)
            if len(chosen) >= 3:
                break

    if len(chosen) < 3:
        extra2 = (
            db.query(Word.meaning)
            .filter(Word.meaning != correct)
            .limit(80)
            .all()
        )
        random.shuffle(extra2)
        for (m,) in extra2:
            if m and m not in chosen:
                chosen.append(m)
            if len(chosen) >= 3:
                break

    if len(chosen) < 3:
        return None
    return chosen[:3]


_EPOCH = datetime(1970, 1, 1)


def _dedupe_word_rows(rows: list[tuple[UserWordLearning | None, Word]]) -> list[tuple[UserWordLearning | None, Word]]:
    seen: set[int] = set()
    out: list[tuple[UserWordLearning | None, Word]] = []
    for r, w in rows:
        if w.id in seen:
            continue
        seen.add(w.id)
        out.append((r, w))
    return out


def load_excluded_exam_ids(db: Session, user_id: int) -> tuple[set[int], set[int]]:
    """从历次提交的 detail_json 读取已考过的词 id、句 id（新客户端会写 served_*）。"""
    used_w: set[int] = set()
    used_s: set[int] = set()
    rows = db.query(UserExam.detail_json).filter(UserExam.user_id == user_id).all()
    for (dj,) in rows:
        if not dj or not str(dj).strip():
            continue
        try:
            o = json.loads(dj)
        except (json.JSONDecodeError, TypeError):
            continue
        if not isinstance(o, dict):
            continue
        for wid in o.get("served_vocab_word_ids") or []:
            try:
                used_w.add(int(wid))
            except (TypeError, ValueError):
                pass
        for sid in o.get("served_sentence_ids") or []:
            try:
                used_s.add(int(sid))
            except (TypeError, ValueError):
                pass
    return used_w, used_s


def collect_vocab_candidates(db: Session, user: User) -> list[tuple[UserWordLearning | None, Word]]:
    """最近学习优先：last_answer_at 新 → 旧，其次薄弱（easiness 低、repetitions 少）。"""
    since = _since_30d()
    order_ts = func.coalesce(UserWordLearning.last_answer_at, _EPOCH).desc()
    rows = (
        db.query(UserWordLearning, Word)
        .join(Word, Word.id == UserWordLearning.word_id)
        .filter(
            UserWordLearning.user_id == user.id,
            UserWordLearning.last_answer_at.isnot(None),
            UserWordLearning.last_answer_at >= since,
        )
        .order_by(order_ts, UserWordLearning.easiness_factor.asc(), UserWordLearning.repetitions.asc())
        .all()
    )
    rows = _dedupe_word_rows([(r, w) for r, w in rows])
    if len(rows) >= 4:
        return rows
    rows2 = (
        db.query(UserWordLearning, Word)
        .join(Word, Word.id == UserWordLearning.word_id)
        .filter(UserWordLearning.user_id == user.id)
        .order_by(order_ts, UserWordLearning.easiness_factor.asc(), UserWordLearning.repetitions.asc())
        .all()
    )
    seen = {w.id for _, w in rows}
    out = list(rows)
    for r, w in rows2:
        if w.id not in seen:
            seen.add(w.id)
            out.append((r, w))
    return out


def _fetch_words_fallback(db: Session, exclude_ids: set[int], cap: int) -> list[Word]:
    if cap <= 0:
        return []
    q = db.query(Word)
    if exclude_ids:
        q = q.filter(~Word.id.in_(exclude_ids))
    all_w = q.all()
    random.shuffle(all_w)
    return all_w[:cap]


def _build_vocab_mcqs_for_pool(
    db: Session, stem_words: list[Word], pool_for_meanings: list[Word], limit: int
) -> list[dict]:
    all_meanings = [w.meaning for w in pool_for_meanings if w.meaning]
    if len(set(all_meanings)) < 2 or len(stem_words) < 1:
        return []
    out: list[dict] = []
    for w in stem_words:
        if len(out) >= limit:
            break
        wrong_three = _pick_vocab_distractor_meanings(db, w, pool_for_meanings, all_meanings)
        if not wrong_three:
            wrong = [m for m in all_meanings if m != w.meaning]
            if len(wrong) < 3:
                more = db.query(Word.meaning).filter(Word.meaning != w.meaning).limit(30).all()
                wrong.extend([m[0] for m in more if m[0] and m[0] != w.meaning])
            wrong = list(dict.fromkeys(wrong))
            if len(wrong) < 3:
                continue
            wrong_three = random.sample(wrong, k=3)
        opts = wrong_three + [w.meaning]
        random.shuffle(opts)
        tip_parts = [f"「{w.word}」指 {w.meaning}"]
        if w.example_zh:
            tip_parts.append(f"。{w.example_zh}")
        elif w.example:
            tip_parts.append(f"。例：{w.example}")
        out.append(
            {
                "qtype": "vocab",
                "word_id": w.id,
                "word": w.word,
                "options": opts,
                "answer": w.meaning,
                "category": w.category or "跨境基础",
                "tip": "".join(tip_parts),
            }
        )
    return out


def build_vocab_questions(
    db: Session, user: User, limit: int, exclude_word_ids: frozenset[int] | set[int] | None = None
) -> list[dict]:
    exclude_word_ids = set(exclude_word_ids or ())
    candidates = collect_vocab_candidates(db, user)
    learned_words = [w for _r, w in candidates]

    pool: list[Word] = []
    in_pool: set[int] = set()
    for w in learned_words:
        if w.id not in in_pool:
            pool.append(w)
            in_pool.add(w.id)

    need_pool = max(limit * 2, 12)
    fb = _fetch_words_fallback(db, in_pool.copy(), max(need_pool - len(pool), limit * 3, 24))
    for w in fb:
        if w.id not in in_pool:
            pool.append(w)
            in_pool.add(w.id)
        if len(pool) >= need_pool:
            break

    if len(pool) < 4 or len({w.meaning for w in pool if w.meaning}) < 2:
        for w in db.query(Word).all():
            if w.id not in in_pool:
                pool.append(w)
                in_pool.add(w.id)
            if len(pool) >= max(30, limit * 3):
                break

    used_stem_ids: set[int] = set()

    def take_stems(pref: list[Word], n: int) -> list[dict]:
        return _build_vocab_mcqs_for_pool(
            db, [w for w in pref if w.id not in used_stem_ids], pool, n
        )

    stems_new = [w for w in learned_words if w.id not in exclude_word_ids]
    qs = take_stems(stems_new, limit)
    for q in qs:
        used_stem_ids.add(q["word_id"])

    if len(qs) < limit:
        rest_pool = [w for w in pool if w.id not in used_stem_ids and w.id not in exclude_word_ids]
        more = take_stems(rest_pool, limit - len(qs))
        qs.extend(more)
        for q in more:
            used_stem_ids.add(q["word_id"])

    if len(qs) < limit and exclude_word_ids:
        retry = [w for w in learned_words if w.id not in used_stem_ids]
        more2 = take_stems(retry, limit - len(qs))
        qs.extend(more2)
        for q in more2:
            used_stem_ids.add(q["word_id"])

    if len(qs) < limit:
        rest_any = [w for w in pool if w.id not in used_stem_ids]
        more3 = take_stems(rest_any, limit - len(qs))
        qs.extend(more3)

    return qs[:limit]


def _user_learned_word_tokens(db: Session, user: User) -> frozenset[str]:
    """用户有过答题/学习记录的词条（英文），用于句题与词汇联动排序。"""
    rows = (
        db.query(Word.word)
        .join(UserWordLearning, UserWordLearning.word_id == Word.id)
        .filter(
            UserWordLearning.user_id == user.id,
            UserWordLearning.last_answer_at.isnot(None),
        )
        .all()
    )
    return frozenset((w or "").strip() for (w,) in rows if (w or "").strip())


def _english_vocab_overlap_count(english: str, tokens: frozenset[str]) -> int:
    """句中出现的已学词条数量（整词匹配，忽略大小写）。"""
    if not english or not tokens:
        return 0
    n = 0
    for t in tokens:
        if len(t) < 2:
            continue
        try:
            pat = r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])"
            if re.search(pat, english, re.IGNORECASE):
                n += 1
        except re.error:
            continue
    return n


def _practiced_sentence_pairs_ordered(db: Session, user: User) -> list[tuple[Sentence, UserSentencePractice]]:
    """最近练习的句子优先；同时间下含已学词多的句优先。"""
    since = _since_30d()
    order_ts = func.coalesce(UserSentencePractice.last_practiced_at, _EPOCH).desc()
    pairs = (
        db.query(Sentence, UserSentencePractice)
        .join(UserSentencePractice, UserSentencePractice.sentence_id == Sentence.id)
        .filter(
            UserSentencePractice.user_id == user.id,
            UserSentencePractice.last_practiced_at >= since,
        )
        .order_by(order_ts, UserSentencePractice.practice_count.asc(), Sentence.id.asc())
        .all()
    )
    if not pairs:
        pairs = (
            db.query(Sentence, UserSentencePractice)
            .join(UserSentencePractice, UserSentencePractice.sentence_id == Sentence.id)
            .filter(UserSentencePractice.user_id == user.id)
            .order_by(order_ts, UserSentencePractice.practice_count.asc(), Sentence.id.asc())
            .all()
        )
    vocab_tokens = _user_learned_word_tokens(db, user)
    pairs = list(pairs)
    pairs.sort(
        key=lambda x: (
            -((x[1].last_practiced_at or _EPOCH).timestamp()),
            -_english_vocab_overlap_count((x[0].english or "").strip(), vocab_tokens),
            x[1].practice_count,
            x[0].id,
        )
    )
    return pairs


def _dedupe_sentences(pairs: list[tuple[Sentence, UserSentencePractice]]) -> list[Sentence]:
    seen: set[int] = set()
    out: list[Sentence] = []
    for s, _pr in pairs:
        if s.id in seen:
            continue
        seen.add(s.id)
        out.append(s)
    return out


def _sentence_candidate_list(
    db: Session,
    user: User,
    skip_ids: set[int],
    *,
    include_unpracticed_fallback: bool,
) -> list[Sentence]:
    """skip_ids 内的句不出现；先练过的句（按最近优先），再全库随机补。"""
    practiced = _dedupe_sentences(_practiced_sentence_pairs_ordered(db, user))
    out: list[Sentence] = []
    seen: set[int] = set()
    for s in practiced:
        if s.id in skip_ids or s.id in seen:
            continue
        out.append(s)
        seen.add(s.id)
    if include_unpracticed_fallback:
        rest = db.query(Sentence).all()
        random.shuffle(rest)
        for s in rest:
            if s.id in skip_ids or s.id in seen:
                continue
            out.append(s)
            seen.add(s.id)
    return out


def build_listening_questions(
    db: Session,
    user: User,
    limit: int,
    history_exclude_sentence_ids: set[int],
    paper_sentence_ids: set[int],
) -> list[dict]:
    out: list[dict] = []
    for relax_history in (False, True):
        skip = paper_sentence_ids.copy()
        if not relax_history:
            skip |= history_exclude_sentence_ids
        cands = _sentence_candidate_list(db, user, skip, include_unpracticed_fallback=True)
        for s in cands:
            if len(out) >= limit:
                return out
            if s.id in paper_sentence_ids:
                continue
            en = (s.english or "").strip()
            if not en:
                continue
            picked = pick_blank_token(en)
            if not picked:
                continue
            word, display = picked
            row: dict = {
                "qtype": "listening",
                "sentence_id": s.id,
                "full_text": en,
                "display_text": display,
                "answer": word,
                "hint": (s.keyword_hint or "")[:120],
            }
            lex = _lookup_word_by_surface(db, word)
            if lex:
                row["answer_has_lexicon"] = True
                row["answer_word_id"] = lex.id
                row["answer_meaning"] = lex.meaning
                row["answer_phonetic"] = lex.phonetic or ""
                row["answer_example"] = lex.example or ""
                row["answer_example_zh"] = lex.example_zh or ""
                row["answer_category"] = (lex.category or "跨境基础").strip() or "跨境基础"
                row["answer_word_tip"] = _format_word_tip_row(lex)
            else:
                row["answer_has_lexicon"] = False
                row["answer_word_id"] = None
                row["answer_meaning"] = ""
                row["answer_phonetic"] = ""
                row["answer_example"] = ""
                row["answer_example_zh"] = ""
                row["answer_category"] = ""
                row["answer_word_tip"] = ""
            out.append(row)
            paper_sentence_ids.add(s.id)
        if len(out) >= limit:
            return out
    return out


def build_translation_questions(
    db: Session,
    user: User,
    limit: int,
    history_exclude_sentence_ids: set[int],
    paper_sentence_ids: set[int],
) -> list[dict]:
    out: list[dict] = []
    for relax_history in (False, True):
        skip = paper_sentence_ids.copy()
        if not relax_history:
            skip |= history_exclude_sentence_ids
        cands = _sentence_candidate_list(db, user, skip, include_unpracticed_fallback=True)
        for s in cands:
            if len(out) >= limit:
                return out
            if s.id in paper_sentence_ids:
                continue
            zh = (s.chinese or "").strip()
            en = (s.english or "").strip()
            if not zh or not en:
                continue
            out.append(
                {
                    "qtype": "translation",
                    "sentence_id": s.id,
                    "chinese": zh,
                    "answer_en": en,
                    "scene": (s.scene or "场景练习").strip() or "场景练习",
                }
            )
            paper_sentence_ids.add(s.id)
        if len(out) >= limit:
            return out
    return out


def build_exam_paper(
    db: Session,
    user: User,
    *,
    include_vocab: bool,
    include_listening: bool,
    include_translation: bool,
    vocab_count: int,
    listening_count: int,
    translation_count: int,
) -> tuple[list[dict], str, int]:
    """返回 (题目列表乱序, paper_type 标签, 建议限时秒)。"""
    used_w, used_s = load_excluded_exam_ids(db, user.id)
    paper_s: set[int] = set()

    parts: list[str] = []
    all_q: list[dict] = []
    if include_vocab and vocab_count > 0:
        vq = build_vocab_questions(db, user, vocab_count, frozenset(used_w))
        all_q.extend(vq)
        if vq:
            parts.append("词汇")
    if include_listening and listening_count > 0:
        lq = build_listening_questions(db, user, listening_count, used_s, paper_s)
        all_q.extend(lq)
        if lq:
            parts.append("听力")
    if include_translation and translation_count > 0:
        tq = build_translation_questions(db, user, translation_count, used_s, paper_s)
        all_q.extend(tq)
        if tq:
            parts.append("翻译")
    random.shuffle(all_q)
    n = len(all_q)
    time_limit = min(1500, max(300, n * 30))
    if not parts:
        ptype = "empty"
    elif len(parts) == 1:
        ptype = {"词汇": "vocab", "听力": "listening", "翻译": "translation"}[parts[0]]
    else:
        ptype = "mixed"
    return all_q, ptype, time_limit

