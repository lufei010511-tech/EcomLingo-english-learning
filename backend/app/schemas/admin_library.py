from pydantic import BaseModel, Field, field_validator


class AdminStatsOut(BaseModel):
    word_total: int
    sentence_total: int
    users_finished_word_library: int = Field(
        default=0,
        description="至少学过一次词库内全部词条的用户数（与词汇队列「已学完词库」口径一致）",
    )
    users_finished_sentence_library: int = Field(
        default=0,
        description="在听说中至少练过语句库内全部句子的用户数（按不同 sentence_id 计数）",
    )


class AdminWordRow(BaseModel):
    id: int
    word: str
    meaning: str
    category: str
    difficulty: int


class AdminWordListOut(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[AdminWordRow]


class AdminSentencePreviewIn(BaseModel):
    theme: str = Field(..., min_length=1, max_length=80, description="语句库类型/主题")
    batch_size: int = Field(15, ge=3, le=5000, description="本批生成句数（过大可能导致模型超时，建议分批）")
    difficulty_weights: list[float] | None = Field(
        default=None,
        description="难度 1～5 的占比（长度 5，非负且不全为 0）；管理端为合计 100 的整数；省略则均匀分配",
    )

    @field_validator("difficulty_weights")
    @classmethod
    def _check_sentence_diff_weights(cls, v: list[float] | None) -> list[float] | None:
        if v is None:
            return v
        if len(v) != 5:
            raise ValueError("difficulty_weights 须为长度 5 的数组，依次对应难度 1～5")
        if any(x < 0 for x in v):
            raise ValueError("difficulty_weights 不可包含负数")
        if sum(max(0.0, float(x)) for x in v) <= 0:
            raise ValueError("difficulty_weights 至少一项须大于 0")
        return v


class AdminSentenceImportIn(BaseModel):
    items: list[dict] = Field(..., min_length=1, description="待写入语句")


class AdminSentencePreviewOut(BaseModel):
    items: list[dict]
    raw_count: int


class AdminSentenceImportOut(BaseModel):
    added: int
    skipped: int


class AdminSentenceRow(BaseModel):
    id: int
    english: str
    chinese: str
    keyword_hint: str | None = None
    scene: str
    difficulty: int = 3


class AdminSentenceListOut(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[AdminSentenceRow]
