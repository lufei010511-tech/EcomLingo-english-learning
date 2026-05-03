from pydantic import BaseModel, Field, field_validator


class PublicWordItemOut(BaseModel):
    id: int
    word: str
    meaning: str
    contributor_nickname: str | None = Field(None, description="提交者昵称，无则 null")


class PublicWordListOut(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[PublicWordItemOut]


class PublicWordCreateIn(BaseModel):
    word: str = Field(..., min_length=1, max_length=100, description="英文词或短语")
    meaning_zh: str = Field(..., min_length=1, max_length=2000, description="中文释义")

    @field_validator("word")
    @classmethod
    def strip_word(cls, v: str) -> str:
        s = (v or "").strip()
        if not s:
            raise ValueError("英文不能为空")
        return s

    @field_validator("meaning_zh")
    @classmethod
    def strip_meaning(cls, v: str) -> str:
        s = (v or "").strip()
        if not s:
            raise ValueError("中文释义不能为空")
        return s


class PublicWordCreateOut(BaseModel):
    id: int
    word: str
    meaning: str
