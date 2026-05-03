from typing import Self

from pydantic import BaseModel, Field, model_validator


class VocabQuestionOut(BaseModel):
    qtype: str = Field(default="vocab", description="题型")
    word_id: int
    word: str
    options: list[str]
    answer: str
    category: str = ""
    tip: str = ""


class ExamPaperIn(BaseModel):
    """自选题型与题量；优先最近学过的词/句，并避开历次卷面（见提交 detail_json 中 served_*）。"""

    include_vocab: bool = True
    include_listening: bool = True
    include_translation: bool = True
    vocab_count: int = Field(10, ge=0, le=30)
    listening_count: int = Field(5, ge=0, le=20)
    translation_count: int = Field(5, ge=0, le=20)

    @model_validator(mode="after")
    def _at_least_one(self) -> Self:
        v = self.include_vocab and self.vocab_count > 0
        l = self.include_listening and self.listening_count > 0
        t = self.include_translation and self.translation_count > 0
        if not (v or l or t):
            raise ValueError("请至少选择一种题型且题数大于 0")
        return self


class ExamPaperOut(BaseModel):
    questions: list[dict] = Field(description="乱序后的题目，qtype: vocab|listening|translation")
    time_limit_sec: int = Field(description="建议作答限时（秒）")
    paper_type: str = Field(description="vocab|listening|translation|mixed|empty")


class ExamSubmitIn(BaseModel):
    correct_count: int = Field(ge=0)
    total_count: int = Field(ge=1, le=200)
    paper_type: str = Field(default="mixed", max_length=32)
    detail_json: str | None = Field(
        default=None,
        description=(
            "JSON：wrong_vocab_word_ids、wrong_items；"
            "以及 served_vocab_word_ids、served_sentence_ids（本次卷面词/句 id，用于以后去重）"
        ),
    )


class ExamResultOut(BaseModel):
    score: float
    vocab_correct: int
    vocab_total: int


class ExamLatestOut(BaseModel):
    """最近一次考试记录。"""

    has_record: bool
    score: float | None = None
    vocab_correct: int | None = None
    vocab_total: int | None = None
    paper_type: str | None = None
    taken_at_beijing: str | None = Field(
        None, description="提交时间（北京时间 YYYY-MM-DD HH:mm）"
    )
