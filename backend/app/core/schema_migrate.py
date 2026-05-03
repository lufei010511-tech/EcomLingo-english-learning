"""轻量列迁移（无 Alembic 时补齐新增字段）。"""

from sqlalchemy import inspect, text

from app.core.config import settings
from app.core.database import engine


def ensure_sentence_scene_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("sentences"):
            return
        cols = {c["name"] for c in insp.get_columns("sentences")}
        if "scene" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(
                    text("ALTER TABLE sentences ADD COLUMN scene VARCHAR(64) DEFAULT '场景练习'")
                )
            else:
                conn.execute(
                    text(
                        "ALTER TABLE sentences ADD COLUMN IF NOT EXISTS scene VARCHAR(64) DEFAULT '场景练习'"
                    )
                )
            conn.execute(text("UPDATE sentences SET scene = '场景练习' WHERE scene IS NULL OR scene = ''"))
    except Exception:
        # 启动不因迁移失败而中断；新库由 create_all 建全表
        pass


def ensure_sentence_difficulty_column() -> None:
    """为 sentences 表补齐 difficulty（1～5）。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("sentences"):
            return
        cols = {c["name"] for c in insp.get_columns("sentences")}
        if "difficulty" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE sentences ADD COLUMN difficulty INTEGER DEFAULT 3"))
            else:
                conn.execute(
                    text(
                        "ALTER TABLE sentences ADD COLUMN IF NOT EXISTS difficulty SMALLINT DEFAULT 3 NOT NULL"
                    )
                )
            conn.execute(text("UPDATE sentences SET difficulty = 3 WHERE difficulty IS NULL"))
    except Exception:
        pass


def ensure_words_extra_columns() -> None:
    """为 words 表补齐 difficulty；PostgreSQL 上尽量将 meaning 扩为 TEXT。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("words"):
            return
        cols = {c["name"]: c for c in insp.get_columns("words")}
        with engine.begin() as conn:
            if "difficulty" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE words ADD COLUMN difficulty INTEGER DEFAULT 3"))
                else:
                    conn.execute(
                        text(
                            "ALTER TABLE words ADD COLUMN IF NOT EXISTS difficulty SMALLINT DEFAULT 3 NOT NULL"
                        )
                    )
                conn.execute(text("UPDATE words SET difficulty = 3 WHERE difficulty IS NULL"))
            if not settings.database_url.startswith("sqlite"):
                try:
                    conn.execute(text("ALTER TABLE words ALTER COLUMN meaning TYPE TEXT"))
                except Exception:
                    pass
                try:
                    conn.execute(text("ALTER TABLE words ALTER COLUMN word TYPE VARCHAR(100)"))
                except Exception:
                    pass
    except Exception:
        pass


def ensure_word_contributor_user_id_column() -> None:
    """为 words 表补齐 contributor_user_id（公共词库贡献者）。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("words"):
            return
        cols = {c["name"] for c in insp.get_columns("words")}
        if "contributor_user_id" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE words ADD COLUMN contributor_user_id INTEGER"))
            else:
                conn.execute(
                    text(
                        "ALTER TABLE words ADD COLUMN IF NOT EXISTS contributor_user_id INTEGER "
                        "REFERENCES users(id) ON DELETE SET NULL"
                    )
                )
                try:
                    conn.execute(
                        text("CREATE INDEX IF NOT EXISTS ix_words_contributor_user_id ON words (contributor_user_id)")
                    )
                except Exception:
                    pass
    except Exception:
        pass


def ensure_user_email_column() -> None:
    """为 users 表补齐 email（唯一、可空，兼容历史昵称用户）。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "email" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(255)"))
            else:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS email VARCHAR(255)")
                )
                try:
                    conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email ON users (email)"))
                except Exception:
                    pass
    except Exception:
        pass


def ensure_user_password_hash_column() -> None:
    """为 users 表补齐 password_hash（bcrypt 字符串，可空）。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "password_hash" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))
            else:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255)")
                )
    except Exception:
        pass


def ensure_user_preferred_categories_json_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "preferred_categories_json" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_categories_json TEXT"))
            else:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS preferred_categories_json TEXT")
                )
    except Exception:
        pass


def ensure_user_word_learning_is_mastered_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("user_word_learning"):
            return
        cols = {c["name"] for c in insp.get_columns("user_word_learning")}
        if "is_mastered" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE user_word_learning ADD COLUMN is_mastered INTEGER DEFAULT 0"))
            else:
                conn.execute(
                    text(
                        "ALTER TABLE user_word_learning ADD COLUMN IF NOT EXISTS is_mastered BOOLEAN DEFAULT false NOT NULL"
                    )
                )
                conn.execute(text("UPDATE user_word_learning SET is_mastered = false WHERE is_mastered IS NULL"))
    except Exception:
        pass


def ensure_user_sentence_practice_is_mastered_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("user_sentence_practice"):
            return
        cols = {c["name"] for c in insp.get_columns("user_sentence_practice")}
        if "is_mastered" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(
                    text("ALTER TABLE user_sentence_practice ADD COLUMN is_mastered INTEGER DEFAULT 0")
                )
            else:
                conn.execute(
                    text(
                        "ALTER TABLE user_sentence_practice ADD COLUMN IF NOT EXISTS is_mastered BOOLEAN DEFAULT false NOT NULL"
                    )
                )
                conn.execute(
                    text("UPDATE user_sentence_practice SET is_mastered = false WHERE is_mastered IS NULL")
                )
    except Exception:
        pass


def ensure_user_speaking_daily_stats_json_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "speaking_daily_stats_json" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN speaking_daily_stats_json TEXT"))
            else:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS speaking_daily_stats_json TEXT")
                )
    except Exception:
        pass


def ensure_user_word_learning_last_answer_at_column() -> None:
    """词汇学习记录：最近一次答题时间，用于趋势统计。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("user_word_learning"):
            return
        cols = {c["name"] for c in insp.get_columns("user_word_learning")}
        if "last_answer_at" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE user_word_learning ADD COLUMN last_answer_at DATETIME"))
            else:
                conn.execute(
                    text(
                        "ALTER TABLE user_word_learning ADD COLUMN IF NOT EXISTS last_answer_at TIMESTAMP"
                    )
                )
    except Exception:
        pass


def ensure_user_learning_scenes_json_column() -> None:
    """用户选择的学习场景（1～3 个，JSON 数组）。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "learning_scenes_json" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN learning_scenes_json TEXT"))
            else:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS learning_scenes_json TEXT")
                )
    except Exception:
        pass


def ensure_user_study_days_json_column() -> None:
    try:
        insp = inspect(engine)
        if not insp.has_table("users"):
            return
        cols = {c["name"] for c in insp.get_columns("users")}
        if "study_days_json" in cols:
            return
        with engine.begin() as conn:
            if settings.database_url.startswith("sqlite"):
                conn.execute(text("ALTER TABLE users ADD COLUMN study_days_json TEXT"))
            else:
                conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS study_days_json TEXT"))
    except Exception:
        pass


def ensure_xhs_sync_run_stats_columns() -> None:
    """xhs_sync_runs：遍历条数、一次拉取上限快照、主页列表总条数等。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("xhs_sync_runs"):
            return
        cols = {c["name"] for c in insp.get_columns("xhs_sync_runs")}
        with engine.begin() as conn:
            if "notes_scanned" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE xhs_sync_runs ADD COLUMN notes_scanned INTEGER"))
                else:
                    conn.execute(
                        text("ALTER TABLE xhs_sync_runs ADD COLUMN IF NOT EXISTS notes_scanned INTEGER")
                    )
            if "fetch_limit_applied" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE xhs_sync_runs ADD COLUMN fetch_limit_applied INTEGER"))
                else:
                    conn.execute(
                        text(
                            "ALTER TABLE xhs_sync_runs ADD COLUMN IF NOT EXISTS fetch_limit_applied INTEGER"
                        )
                    )
            if "notes_list_total" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE xhs_sync_runs ADD COLUMN notes_list_total INTEGER"))
                else:
                    conn.execute(
                        text(
                            "ALTER TABLE xhs_sync_runs ADD COLUMN IF NOT EXISTS notes_list_total INTEGER"
                        )
                    )
    except Exception:
        pass


def ensure_user_exam_paper_columns() -> None:
    """user_exams：试卷类型、错题 JSON。"""
    try:
        insp = inspect(engine)
        if not insp.has_table("user_exams"):
            return
        cols = {c["name"] for c in insp.get_columns("user_exams")}
        with engine.begin() as conn:
            if "paper_type" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE user_exams ADD COLUMN paper_type VARCHAR(32) DEFAULT 'vocab'"))
                else:
                    conn.execute(
                        text(
                            "ALTER TABLE user_exams ADD COLUMN IF NOT EXISTS paper_type VARCHAR(32) DEFAULT 'vocab'"
                        )
                    )
                try:
                    conn.execute(text("UPDATE user_exams SET paper_type = 'vocab' WHERE paper_type IS NULL"))
                except Exception:
                    pass
            if "detail_json" not in cols:
                if settings.database_url.startswith("sqlite"):
                    conn.execute(text("ALTER TABLE user_exams ADD COLUMN detail_json TEXT"))
                else:
                    conn.execute(text("ALTER TABLE user_exams ADD COLUMN IF NOT EXISTS detail_json TEXT"))
    except Exception:
        pass
