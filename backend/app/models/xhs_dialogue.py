"""小红书采集的对话练习（独立模块，不进入 sentences 听说队列）。"""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base


class XhsNote(Base):
    __tablename__ = "xhs_notes"

    id = Column(Integer, primary_key=True, index=True)
    note_id = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(Text, nullable=False, default="")
    desc = Column(Text, nullable=False, default="")
    # JSON 数组：笔记内图片 URL 顺序
    image_urls_json = Column(Text, nullable=False, default="[]")
    author_user_id = Column(String(32), nullable=False, default="")
    xsec_token = Column(Text, nullable=True)
    fetched_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    # pending | ocr_done | partial | failed
    sync_status = Column(String(16), nullable=False, default="pending", index=True)
    error_message = Column(Text, nullable=True)
    is_hidden = Column(Boolean, nullable=False, default=False)
    # 每张图 OCR 原文 JSON（调试用）
    ocr_raw_json = Column(Text, nullable=True)

    turns = relationship("DialogueTurn", back_populates="note", cascade="all, delete-orphan")


class DialogueTurn(Base):
    __tablename__ = "dialogue_turns"

    id = Column(Integer, primary_key=True, index=True)
    note_db_id = Column(Integer, ForeignKey("xhs_notes.id", ondelete="CASCADE"), nullable=False, index=True)
    turn_index = Column(Integer, nullable=False)
    speaker = Column(String(128), nullable=False, default="")
    text_zh = Column(Text, nullable=False, default="")
    text_en = Column(Text, nullable=False, default="")

    note = relationship("XhsNote", back_populates="turns")


class UserDialogueNoteLearned(Base):
    """用户在小红书对话练习中标记为已学完的笔记。"""

    __tablename__ = "user_dialogue_notes_learned"
    __table_args__ = (UniqueConstraint("user_id", "note_db_id", name="uq_user_dialogue_note"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    note_db_id = Column(Integer, ForeignKey("xhs_notes.id", ondelete="CASCADE"), nullable=False, index=True)
    learned_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class XhsSyncRun(Base):
    __tablename__ = "xhs_sync_runs"

    id = Column(Integer, primary_key=True, index=True)
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    status = Column(String(16), nullable=False, default="running")
    # 一次拉取处理的笔记条数（有 fetch_limit 时 = min(limit, 主页列表长)；无限制时 = 主页列表长）
    notes_fetched = Column(Integer, nullable=False, default=0)
    notes_new = Column(Integer, nullable=False, default=0)
    # 标题过滤后主页返回的总条数（可能大于本次拉取 notes_fetched）
    notes_list_total = Column(Integer, nullable=True)
    # 本次 for 循环实际遍历的列表项数（通常等于 notes_fetched）
    notes_scanned = Column(Integer, nullable=True)
    # 一次拉取条数上限（null=不限制，如定时任务）
    fetch_limit_applied = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
