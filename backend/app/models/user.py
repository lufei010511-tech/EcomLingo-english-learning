from sqlalchemy import Column, Integer, String, Text

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    # 邮箱登录；历史数据可为空，新注册用户必填
    email = Column(String(255), unique=True, nullable=True, index=True)
    # bcrypt 哈希；空表示未设置密码，仅可验证码登录
    password_hash = Column(String(255), nullable=True)
    daily_minutes = Column(Integer, default=20, nullable=False)
    # JSON 数组，如 [1,2,3,4,5] 表示周一至周五（与 plan API 约定一致）
    study_days_json = Column(Text, nullable=True)
    # JSON 数组：偏好词库场景 category，如 ["电商运营","产品开发"]；空则各场景均衡
    preferred_categories_json = Column(Text, nullable=True)
    # 听说每日计数：{"d":"YYYY-MM-DD","r":复习句次,"n":新句次}
    speaking_daily_stats_json = Column(Text, nullable=True)
    # JSON 数组：用户选择的学习场景 1～3 个，须为 learning_scene_options 中的项
    learning_scenes_json = Column(Text, nullable=True)
