from pydantic import BaseModel, Field


class NotebookWordOut(BaseModel):
    word_id: int
    word: str
    meaning: str
    category: str
    wrong_count: int
    phonetic: str | None = None


class NotebookBatchIn(BaseModel):
    word_ids: list[int]


class NotebookAddIn(BaseModel):
    word_id: int


class NotebookEnglishIn(BaseModel):
    """从英文文本中匹配词库词条并加入生词本（听说例句等）。"""

    text: str = Field(default="", max_length=4000)
