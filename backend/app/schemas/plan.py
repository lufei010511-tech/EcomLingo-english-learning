from pydantic import BaseModel, Field


class PlanIn(BaseModel):
    daily_minutes: int = Field(20, ge=10, le=30)
    study_days: list[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5])
    # 偏好词库场景（与 Word.category 一致）；空列表表示不限制、各场景均衡抽新词
    preferred_categories: list[str] = Field(default_factory=list)
    # 学习场景（产品经理/跨境电商等）；None 表示本次保存不修改该字段
    learning_scenes: list[str] | None = None


class LearningScenesIn(BaseModel):
    """仅更新学习场景（登录引导用）。"""

    learning_scenes: list[str] = Field(
        ...,
        min_length=1,
        max_length=3,
        description="须为服务端配置的选项之一，1～3 个且不重复",
    )


class PlanOut(BaseModel):
    user_id: int
    daily_minutes: int
    estimated_new_words: int
    estimated_review_words: int
    study_days: list[int]
    preferred_categories: list[str] = Field(default_factory=list)
    # 管理员配置的候选场景（顺序与文案）
    available_learning_scenes: list[str] = Field(default_factory=list)
    # 用户已选 1～3 个；未完成选择时为空
    learning_scenes: list[str] = Field(default_factory=list)
