from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text

from app.core.database import Base


class UserExam(Base):
    __tablename__ = "user_exams"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    # 兼容：与历史一致，表示本次考试「正确题数 / 总题数」
    vocab_correct = Column(Integer, default=0, nullable=False)
    vocab_total = Column(Integer, default=10, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    # vocab | listening | translation | mixed | empty
    paper_type = Column(String(32), default="vocab", nullable=False)
    # 错题摘要等 JSON 字符串，供分析薄弱点
    detail_json = Column(Text, nullable=True)
