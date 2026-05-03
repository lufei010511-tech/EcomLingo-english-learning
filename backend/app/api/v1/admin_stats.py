from fastapi import APIRouter, Depends
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.api.deps_admin import require_admin
from app.core.database import get_db
from app.models.learning import UserWordLearning
from app.models.sentence import Sentence
from app.models.sentence_practice import UserSentencePractice
from app.models.word import Word
from app.schemas.admin_library import AdminStatsOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStatsOut)
def admin_stats(
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> AdminStatsOut:
    word_total = db.query(Word).count()
    sentence_total = db.query(Sentence).count()

    users_finished_word_library = 0
    if word_total > 0:
        sub_w = (
            db.query(UserWordLearning.user_id)
            .group_by(UserWordLearning.user_id)
            .having(func.count(UserWordLearning.id) >= word_total)
            .subquery()
        )
        users_finished_word_library = int(
            db.query(func.count()).select_from(sub_w).scalar() or 0
        )

    users_finished_sentence_library = 0
    if sentence_total > 0:
        sub_s = (
            db.query(UserSentencePractice.user_id)
            .group_by(UserSentencePractice.user_id)
            .having(
                func.count(distinct(UserSentencePractice.sentence_id)) >= sentence_total
            )
            .subquery()
        )
        users_finished_sentence_library = int(
            db.query(func.count()).select_from(sub_s).scalar() or 0
        )

    return AdminStatsOut(
        word_total=word_total,
        sentence_total=sentence_total,
        users_finished_word_library=users_finished_word_library,
        users_finished_sentence_library=users_finished_sentence_library,
    )
