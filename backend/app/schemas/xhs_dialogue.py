from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class DialogueTurnOut(BaseModel):
    turn_index: int
    speaker: str
    text_zh: str
    text_en: str


class XhsNoteListItem(BaseModel):
    id: int
    note_id: str
    title: str
    desc: str
    sync_status: str
    fetched_at: datetime
    turn_count: int = 0


class XhsNoteListOut(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[XhsNoteListItem]


class XhsNoteDetailOut(BaseModel):
    id: int
    note_id: str
    title: str
    desc: str
    image_urls: list[str]
    author_user_id: str
    sync_status: str
    error_message: str | None
    fetched_at: datetime
    turns: list[DialogueTurnOut]


class XhsNoteStudyNextOut(BaseModel):
    note: XhsNoteDetailOut | None = None
    all_done: bool = False
    total_eligible: int = 0
    learned_count: int = 0
    remaining_count: int = 0


class DialogueStudyCompleteOut(BaseModel):
    ok: bool = True
    note_db_id: int


class XhsSyncOut(BaseModel):
    id: int
    status: str
    # 一次拉取参与同步的笔记条数（设了 fetch_limit 时仅前 N 条）
    notes_fetched: int = Field(..., description="本次拉取的列表条数")
    notes_new: int = Field(..., description="本次拉取中实际新写入库的条数")
    notes_list_total: int | None = Field(
        None,
        description="标题过滤后主页上的笔记总条数；设拉取上限时可能大于 notes_fetched",
    )
    notes_scanned: int | None = Field(
        None, description="本次按顺序遍历的列表项数（通常等于本次拉取条数）"
    )
    fetch_limit_applied: int | None = Field(
        None, description="本次设置的一次拉取条数上限；null 表示拉取全部列表"
    )
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None


class XhsSyncRequest(BaseModel):
    """一键拉取（仅入库）；OCR 请用 ocr-all 或单条 retry。fetch_limit 为一次拉取条数上限。"""

    # 与 target_user_id 同时填写时：直接调 MCP user/profile，不再走关键词搜索（推荐）
    profile_xsec_token: str | None = Field(
        None,
        max_length=4000,
        description="用户主页链接中的 xsec_token 参数；与 user_id 一起用于打开主页",
    )
    # 关键词搜索模式：MCP 搜索词（多个可用逗号、|、分号或换行分隔）；可与环境变量 XHS_TARGET_USER_ID 配合
    search_keywords: str | None = Field(
        None,
        max_length=500,
        description="非空时走搜索拿 xsec；未传 target_user_id 时用环境变量 XHS_TARGET_USER_ID 定位博主",
    )
    # 用户主页模式必填；关键词模式可选（缺省用 XHS_TARGET_USER_ID）
    target_user_id: str | None = None
    # 关键词模式可选辅助匹配；缺省用 XHS_TARGET_NICKNAME；主页模式一般可空
    target_nickname: str | None = None
    # 一次拉取：排序后列表**前 N 条**（非 OCR 条数；已入库跳过详情）。null=拉取全部（定时任务）。
    fetch_limit: int | None = Field(default=None)
    # desc=按时间新→旧优先拉未入库的；asc=旧→新
    time_order: str = Field("desc")
    # profile=先 MCP user_profile 拉主页列表（全）；search=优先用关键词搜索结果里的卡片（快，条数常少于主页）
    list_source: str = Field("profile")

    @field_validator("list_source")
    @classmethod
    def validate_list_source(cls, v: str) -> str:
        s = (v or "profile").strip().lower()
        if s not in ("profile", "search"):
            raise ValueError("list_source 须为 profile 或 search")
        return s

    @field_validator("time_order")
    @classmethod
    def validate_time_order(cls, v: str) -> str:
        s = (v or "desc").strip().lower()
        if s not in ("desc", "asc"):
            raise ValueError("time_order 须为 desc 或 asc")
        return s

    @field_validator("fetch_limit", mode="before")
    @classmethod
    def empty_fetch_limit_to_none(cls, v: object) -> object:
        if v == "":
            return None
        return v

    @field_validator("fetch_limit")
    @classmethod
    def fetch_limit_range(cls, v: int | None) -> int | None:
        if v is None:
            return None
        if v < 1 or v > 100:
            raise ValueError("fetch_limit 须为 null（拉取全部列表）或 1-100（一次拉取排序后前 N 条）")
        return v


class XhsNotesPurgeIn(BaseModel):
    confirm: bool = Field(False, description="须为 true 才执行删除")


class XhsNotesPurgeOut(BaseModel):
    deleted: int


class XhsOcrAllOut(BaseModel):
    processed: int
    message: str = ""


class XhsNoteHiddenIn(BaseModel):
    hidden: bool = Field(default=True)


class AdminXhsNoteRow(BaseModel):
    id: int
    note_id: str
    title: str
    sync_status: str
    is_hidden: bool
    error_message: str | None
    fetched_at: datetime
    turn_count: int = 0


class AdminXhsNoteListOut(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[AdminXhsNoteRow]


class AdminXhsNoteDetailOut(BaseModel):
    """管理端查看笔记全文、图片 URL、OCR 原始片段、对话轮次。"""

    id: int
    note_id: str
    title: str
    desc: str
    image_urls: list[str]
    author_user_id: str
    sync_status: str
    error_message: str | None
    fetched_at: datetime
    updated_at: datetime | None
    is_hidden: bool
    turns: list[DialogueTurnOut]
    # 来自 ocr_raw_json，每项含 url / text / error 等
    ocr_raw: list[dict] | None = None
