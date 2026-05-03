from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps_user import get_current_user
from app.core.database import get_db
from app.models.exam import UserExam
from app.models.user import User
from app.schemas.exam import (
    ExamLatestOut,
    ExamPaperIn,
    ExamPaperOut,
    ExamResultOut,
    ExamSubmitIn,
    VocabQuestionOut,
)
from app.services.exam_paper import build_exam_paper, build_vocab_questions, load_excluded_exam_ids
from app.utils.time_beijing import naive_utc_to_beijing_str

router = APIRouter(prefix="/exam", tags=["exam"])


@router.post("/paper", response_model=ExamPaperOut)
def create_exam_paper(
    payload: ExamPaperIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExamPaperOut:
    """生成阶段性自测试卷（词汇四选一、听力填空、场景翻译）。"""
    qs, ptype, tlim = build_exam_paper(
        db,
        user,
        include_vocab=payload.include_vocab,
        include_listening=payload.include_listening,
        include_translation=payload.include_translation,
        vocab_count=payload.vocab_count,
        listening_count=payload.listening_count,
        translation_count=payload.translation_count,
    )
    if not qs:
        raise HTTPException(
            status_code=400,
            detail=(
                "当前无法组卷：词汇题需先在「学习」中答题积累记录；听力/翻译题需先在「听说」中练习过对应句子。"
                "也可减少题量或只选已有练习基础的题型。"
            ),
        )
    return ExamPaperOut(questions=qs, time_limit_sec=tlim, paper_type=ptype)


@router.get("/vocab", response_model=list[VocabQuestionOut])
def generate_vocab_exam(
    limit: int = 10,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VocabQuestionOut]:
    """兼容旧客户端：仅词汇题，规则与 /exam/paper 中词汇部分一致。"""
    used_w, _ = load_excluded_exam_ids(db, user.id)
    raw = build_vocab_questions(db, user, max(limit, 1), frozenset(used_w))
    out: list[VocabQuestionOut] = []
    for q in raw:
        out.append(
            VocabQuestionOut(
                qtype="vocab",
                word_id=q["word_id"],
                word=q["word"],
                options=q["options"],
                answer=q["answer"],
                category=q.get("category") or "",
                tip=q.get("tip") or "",
            )
        )
    return out


@router.post("/submit", response_model=ExamResultOut)
def submit_exam(
    payload: ExamSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExamResultOut:
    total = payload.total_count
    correct = min(payload.correct_count, total)
    score = round((correct / total) * 100, 2) if total else 0.0
    row = UserExam(
        user_id=user.id,
        score=score,
        vocab_correct=correct,
        vocab_total=total,
        paper_type=(payload.paper_type or "mixed")[:32],
        detail_json=payload.detail_json,
    )
    db.add(row)
    db.commit()
    return ExamResultOut(score=score, vocab_correct=correct, vocab_total=total)


@router.get("/latest", response_model=ExamLatestOut)
def latest_result(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExamLatestOut:
    row = db.query(UserExam).filter(UserExam.user_id == user.id).order_by(UserExam.id.desc()).first()
    if not row:
        return ExamLatestOut(has_record=False)
    return ExamLatestOut(
        has_record=True,
        score=row.score,
        vocab_correct=row.vocab_correct,
        vocab_total=row.vocab_total,
        paper_type=getattr(row, "paper_type", None) or "vocab",
        taken_at_beijing=naive_utc_to_beijing_str(row.created_at),
    )
