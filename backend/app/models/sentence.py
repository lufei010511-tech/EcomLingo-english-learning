from sqlalchemy import Column, Integer, SmallInteger, String, Text

from app.core.database import Base


class Sentence(Base):
    __tablename__ = "sentences"

    id = Column(Integer, primary_key=True, index=True)
    english = Column(Text, nullable=False)
    chinese = Column(Text, nullable=False)
    keyword_hint = Column(Text, nullable=True)
    # 听说页顶部场景标签，如「供应链管理」
    scene = Column(String(64), nullable=False, default="场景练习", server_default="场景练习")
    # 难度 1～5，与词库一致
    difficulty = Column(SmallInteger, nullable=False, default=3, server_default="3")
