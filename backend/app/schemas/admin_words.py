from pydantic import BaseModel, Field, field_validator


class AdminVocabPreviewIn(BaseModel):
    theme: str = Field(..., min_length=1, max_length=80, description="词库类型/主题，如 产品经理、跨境电商")
    batch_size: int = Field(25, ge=5, le=5000, description="本批生成条数（过大可能导致模型超时，建议分批）")
    difficulty_weights: list[float] | None = Field(
        default=None,
        description="难度 1～5 的占比（长度 5，非负且不全为 0）；管理端为合计 100 的整数；省略则均匀分配",
    )

    @field_validator("difficulty_weights")
    @classmethod
    def _check_diff_weights(cls, v: list[float] | None) -> list[float] | None:
        if v is None:
            return v
        if len(v) != 5:
            raise ValueError("difficulty_weights 须为长度 5 的数组，依次对应难度 1～5")
        if any(x < 0 for x in v):
            raise ValueError("difficulty_weights 不可包含负数")
        if sum(max(0.0, float(x)) for x in v) <= 0:
            raise ValueError("difficulty_weights 至少一项须大于 0")
        return v


class AdminVocabImportIn(BaseModel):
    items: list[dict] = Field(..., min_length=1, description="待写入词条（与生成/导入 JSON 字段一致）")


class AdminVocabPreviewOut(BaseModel):
    items: list[dict]
    raw_count: int


class AdminVocabImportOut(BaseModel):
    added: int
    updated: int
    skipped: int
