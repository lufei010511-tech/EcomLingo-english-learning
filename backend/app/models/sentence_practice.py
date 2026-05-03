from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, UniqueConstraint

from app.core.database import Base


class UserSentencePractice(Base):
    """用户句子练习记录（用于「是否练过全部」与复习模式）。"""

    __tablename__ = "user_sentence_practice"
    __table_args__ = (UniqueConstraint("user_id", "sentence_id", name="uq_user_sentence_practice"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    sentence_id = Column(Integer, ForeignKey("sentences.id"), nullable=False, index=True)
    practice_count = Column(Integer, nullable=False, default=1)
    last_practiced_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    # 与词库「已掌握」一致：听说页「太简单」标记后不再进入常规新句/复习池
    is_mastered = Column(Boolean, default=False, nullable=False)
