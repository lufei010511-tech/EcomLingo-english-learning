from datetime import date

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer

from app.core.database import Base


class UserWordLearning(Base):
    __tablename__ = "user_word_learning"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    word_id = Column(Integer, ForeignKey("words.id"), nullable=False, index=True)
    easiness_factor = Column(Float, default=2.5, nullable=False)
    repetitions = Column(Integer, default=0, nullable=False)
    review_interval = Column(Integer, default=1, nullable=False)
    next_review_date = Column(Date, default=date.today, nullable=False, index=True)
    wrong_count = Column(Integer, default=0, nullable=False)
    status = Column(Integer, default=1, nullable=False)  # 1=normal,2=notebook
    # 已掌握：不再进入日常复习队列（可后台或答题达标自动标记）
    is_mastered = Column(Boolean, default=False, nullable=False)
    # 最近一次词汇答题/标记时间（UTC naive），用于学习趋势统计
    last_answer_at = Column(DateTime, nullable=True, index=True)
