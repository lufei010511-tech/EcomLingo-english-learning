from datetime import date

from pydantic import BaseModel, Field


class StudyWordOut(BaseModel):
    word_id: int
    word: str
    phonetic: str | None = None
    meaning: str
    example: str | None = None
    example_zh: str | None = None
    category: str
    reviewed_cycles: int
    difficulty: int = 3
    queue_role: str = Field("new", description="review=今日复习队列, new=新词")


class StudyQueueMetaOut(BaseModel):
    target_total: int = Field(description="今日实际下发队列长度（= 复习+新学，与两项之和一致）")
    planned_daily_target: int = Field(
        default=0, description="按学习时长换算的计划上限，可能大于实际队列（词库不足等）"
    )
    planned_review_slots: int
    planned_new_slots: int
    actual_review_in_queue: int
    actual_new_in_queue: int
    due_review_backlog: int
    review_loop_mode: bool = Field(
        default=False,
        description="为 True 表示今日队列含「薄弱项补位」或已学完词库后仅循环复习（与用户数据一致）",
    )
    all_words_in_library_learned: bool
    hint: str | None = None


class StudyQueueOut(BaseModel):
    items: list[StudyWordOut]
    meta: StudyQueueMetaOut
    for_user: str = Field(
        default="",
        description="与 X-Nickname 对应的用户名，前端用于校验避免串号",
    )


class SceneStatOut(BaseModel):
    category: str
    new_remaining: int


class StudyAnswerIn(BaseModel):
    word_id: int
    result: str  # known/unknown/remembered/forgot


class StudySimpleIn(BaseModel):
    word_id: int


class StudyWordIdsIn(BaseModel):
    word_ids: list[int] = Field(..., min_length=1, max_length=200)


class MasteredWordOut(BaseModel):
    word_id: int
    word: str
    meaning: str
    category: str
    phonetic: str | None = None
    repetitions: int
    review_interval: int
    next_review_date: date
    easiness_factor: float


class LearningStateOut(BaseModel):
    easiness_factor: float
    repetitions: int
    review_interval: int
    next_review_date: date
    wrong_count: int
    is_mastered: bool = False
