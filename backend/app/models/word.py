from sqlalchemy import Column, ForeignKey, Integer, SmallInteger, String, Text

from app.core.database import Base


class Word(Base):
    __tablename__ = "words"

    id = Column(Integer, primary_key=True, index=True)
    word = Column(String(100), unique=True, nullable=False, index=True)
    phonetic = Column(String(128), nullable=True)
    meaning = Column(Text, nullable=False)
    example = Column(Text, nullable=True)
    example_zh = Column(Text, nullable=True)
    category = Column(String(64), default="跨境基础", nullable=False)
    # 难度 1-5，1 最易，5 最专业
    difficulty = Column(SmallInteger, nullable=False, default=3, server_default="3")
    # 用户贡献至「公共词库」时记录提交者（系统导入为 null）
    contributor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
