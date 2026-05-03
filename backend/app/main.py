from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.schema_migrate import (
    ensure_sentence_difficulty_column,
    ensure_sentence_scene_column,
    ensure_user_email_column,
    ensure_user_password_hash_column,
    ensure_user_preferred_categories_json_column,
    ensure_user_sentence_practice_is_mastered_column,
    ensure_user_speaking_daily_stats_json_column,
    ensure_user_learning_scenes_json_column,
    ensure_user_study_days_json_column,
    ensure_user_word_learning_is_mastered_column,
    ensure_user_word_learning_last_answer_at_column,
    ensure_user_exam_paper_columns,
    ensure_words_extra_columns,
    ensure_word_contributor_user_id_column,
    ensure_xhs_sync_run_stats_columns,
)
from app.models import (
    DialogueTurn,
    Sentence,
    User,
    UserDialogueNoteLearned,
    UserSentencePractice,
    Word,
    XhsNote,
    XhsSyncRun,
)

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.include_router(api_router, prefix=settings.api_prefix)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[item.strip() for item in settings.cors_origins.split(",") if item.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def seed_data() -> None:
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.id == 1).first():
            db.add(User(id=1, username="demo_user", daily_minutes=20))
        if db.query(Word).count() == 0:
            db.add_all(
                [
                    Word(
                        word="SKU",
                        phonetic="/ˌes keɪ ˈjuː/",
                        meaning="库存量单位",
                        example="Please confirm the MOQ for this SKU.",
                        example_zh="请确认这个SKU的最小起订量。",
                        category="物流仓储",
                        difficulty=2,
                    ),
                    Word(
                        word="conversion",
                        phonetic="/kənˈvɜːrʒən/",
                        meaning="转化率",
                        example="A faster checkout can improve conversion.",
                        example_zh="更快的结账流程可以提升转化率。",
                        category="数据分析",
                        difficulty=3,
                    ),
                    Word(
                        word="fulfillment",
                        phonetic="/fʊlˈfɪlmənt/",
                        meaning="履约；发货执行",
                        example="Fulfillment delay hurts customer trust.",
                        example_zh="履约延迟会影响用户信任。",
                        category="物流仓储",
                        difficulty=3,
                    ),
                    Word(
                        word="listing",
                        phonetic="/ˈlɪstɪŋ/",
                        meaning="商品刊登；详情页",
                        example="The listing title should include key attributes.",
                        example_zh="商品标题应包含关键属性。",
                        category="电商运营",
                        difficulty=2,
                    ),
                ]
            )
        if db.query(Sentence).count() == 0:
            db.add(
                Sentence(
                    english="What is the MOQ for this SKU?",
                    chinese="这个SKU的最小起订量是多少？",
                    keyword_hint="MOQ = Minimum Order Quantity",
                    scene="供应链管理",
                    difficulty=2,
                )
            )
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_sentence_scene_column()
    ensure_sentence_difficulty_column()
    ensure_words_extra_columns()
    ensure_word_contributor_user_id_column()
    ensure_user_study_days_json_column()
    ensure_user_email_column()
    ensure_user_password_hash_column()
    ensure_user_learning_scenes_json_column()
    ensure_user_preferred_categories_json_column()
    ensure_user_word_learning_is_mastered_column()
    ensure_user_word_learning_last_answer_at_column()
    ensure_user_sentence_practice_is_mastered_column()
    ensure_user_speaking_daily_stats_json_column()
    ensure_user_exam_paper_columns()
    ensure_xhs_sync_run_stats_columns()
    seed_data()
