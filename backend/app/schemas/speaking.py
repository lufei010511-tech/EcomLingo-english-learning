from datetime import datetime

from pydantic import BaseModel, Field


class SpeakingPracticeIn(BaseModel):
    sentence_id: int = Field(..., ge=1)
    # 与 GET /speaking/next 返回的 queue_role 一致，用于累计当日「复习/新句」计数
    queue_role: str | None = Field(
        None, description="new | review | loop，缺省时由服务端推断"
    )


class SpeakingDailyMetaOut(BaseModel):
    target_total: int = Field(description="今日目标句数（由学习时长换算）")
    planned_review_slots: int
    planned_new_slots: int
    served_review_today: int = Field(description="今日已计为复习/循环的练习次数")
    served_new_today: int = Field(description="今日已计为新句的练习次数")
    due_review_backlog: int
    new_pool_remaining: int
    review_loop_mode: bool = False
    hint: str | None = None


class SpeakingSentenceOut(BaseModel):
    sentence_id: int
    english: str
    chinese: str
    keyword_hint: str = ""
    scene: str = "场景练习"
    difficulty: int = 3
    review_mode: bool = False
    sentences_total: int = 0
    sentences_practiced_distinct: int = 0
    sentences_mastered_distinct: int = 0
    queue_role: str = Field("new", description="new=新句 review=待复习 loop=循环")
    daily_meta: SpeakingDailyMetaOut | None = None
    for_user: str = Field(
        default="",
        description="与 X-Nickname 对应的用户名，前端用于校验避免串号",
    )


class MasteredSentenceOut(BaseModel):
    sentence_id: int
    english: str
    chinese: str
    scene: str = "场景练习"
    difficulty: int = 3
    practice_count: int = 0


class SpeakingSentenceIdsIn(BaseModel):
    sentence_ids: list[int] = Field(..., min_length=1, max_length=200)


class SpeakingTodayRowOut(BaseModel):
    """今日（按北京时间日历日）有练习记录的句子。"""

    sentence_id: int
    english: str
    chinese: str
    scene: str = "场景练习"
    difficulty: int = 3
    practice_count: int = 1
    last_practiced_at: datetime | None = None


class SpeakingTodaySummaryOut(BaseModel):
    items: list[SpeakingTodayRowOut]
    day_label: str = Field(
        default="",
        description="用于展示的「今日」日期标签（北京时间 YYYY-MM-DD）",
    )
