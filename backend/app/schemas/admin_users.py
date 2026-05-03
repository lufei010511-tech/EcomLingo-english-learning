from datetime import datetime

from pydantic import BaseModel, Field


class AdminUserLearningRow(BaseModel):
    nickname: str
    user_id: int
    # —— 词库（SRS）——
    words_learned: int = Field(description="已产生学习记录的单词数")
    words_mastered: int
    due_reviews_today: int = Field(
        description=(
            "待复习（当日）：已学过、未标记已掌握、且 next_review_date 不晚于「当天」的单词数；"
            "与词汇学习页到期复习队列口径一致（按服务器日历日）。"
        )
    )
    new_words_remaining: int = Field(description="词库中尚未学过的单词数")
    notebook_words: int = Field(
        default=0,
        description="生词本单词数（user_word_learning.status=2）",
    )
    words_active_7d: int = Field(
        default=0,
        description="最近 7 天内有词汇答题/更新记录的词条数（last_answer_at）",
    )
    words_active_30d: int = Field(
        default=0,
        description="最近 30 天内有词汇答题/更新记录的词条数",
    )
    vocab_library_completion_pct: float = Field(
        default=0.0,
        description="已学词数 / 词库总词数 ×100（词库为 0 时为 0）",
    )
    mastered_of_learned_pct: float = Field(
        default=0.0,
        description="已掌握 / 已学 ×100（已学为 0 时为 0）；近似「复习/掌握进度」",
    )
    study_distinct_days: int = Field(
        default=0,
        description="有词汇学习活动时间（last_answer_at 日期去重）的天数",
    )
    study_streak_days: int = Field(
        default=0,
        description="最近连续有学习活动的天数（词汇或听说，UTC 日；若昨日未学则断）",
    )
    # —— 语句库（听说练习）——
    sentences_practiced_distinct: int = Field(description="已练习过的不同句子数")
    sentences_new_remaining: int = Field(description="语句库中尚未练过的句子数")
    sentence_practice_opens: int = Field(
        default=0, description="句子练习累计次数（含重复句）"
    )
    sentences_active_7d: int = Field(
        default=0,
        description="最近 7 天内更新过练习时间的句子条数（去重到句，按 last_practiced_at）",
    )
    sentences_active_30d: int = Field(default=0, description="最近 30 天同上")
    sentence_library_completion_pct: float = Field(
        default=0.0,
        description="已练不同句数 / 语句库总句数 ×100",
    )
    sentences_all_practiced: bool = Field(
        default=False, description="是否已练完库内全部句子（进入复习模式）"
    )
    sentences_mastered: int = Field(
        default=0, description="听说中标记已掌握（太简单）的句子数"
    )
    # —— 阶段性自测（考试，可含词汇/听力/翻译）——
    exam_attempts: int = Field(default=0, description="完成并提交考试的次数")
    exam_avg_score: float | None = Field(None, description="历次考试得分平均分")
    exam_pass_rate_pct: float | None = Field(
        None,
        description="得分≥80 的场次占比 ×100（无提交时为 null）",
    )
    exam_last_score: float | None = Field(None, description="最近一次考试得分（%）")
    exam_last_paper_type: str | None = Field(
        None,
        description="最近一次试卷类型：vocab|listening|translation|mixed（与 user_exams.paper_type 一致）",
    )
    exam_last_vocab_correct: int | None = Field(
        None,
        description="最近一次考试答对题数（字段名历史兼容；实为整场正确数，非仅词汇题）",
    )
    exam_last_vocab_total: int | None = Field(
        None,
        description="最近一次考试总题数（整场，非仅词汇）",
    )
    exam_best_score: float | None = None
    exam_last_at: datetime | None = Field(
        None, description="最近一次测试提交时间（存库为 UTC，ISO 返回）"
    )
    exam_last_at_beijing: str | None = Field(
        None, description="最近一次测试时间，北京时间 YYYY-MM-DD HH:mm，便于后台直接展示"
    )
    # —— 对话练习（小红书，按昵称登录用户维度）——
    dialogues_completed_count: int = Field(
        default=0,
        description="在「对话」中点击「下一个」标记为已学完的笔记篇数",
    )
    dialogues_last_completed_at: datetime | None = Field(
        None,
        description="最近一次标记某篇对话已学完的时间（UTC）",
    )
    dialogues_last_completed_at_beijing: str | None = Field(
        None,
        description="最近一次标记已学完时间，北京时间",
    )


class AdminLearningTrendPoint(BaseModel):
    """单日汇总（按 UTC 日历日切分，与库存储的 naive UTC 一致）。"""

    date: str = Field(description="YYYY-MM-DD（UTC）")
    vocab_answer_events: int = Field(
        default=0,
        description="当日有 last_answer_at 落在该日的词汇学习记录条数",
    )
    sentence_practice_rows: int = Field(
        default=0,
        description="当日 last_practiced_at 落在该日的句子练习记录条数",
    )
    exam_submits: int = Field(
        default=0,
        description="当日提交阶段性自测次数（user_exams.created_at）",
    )


class AdminLearningTrendOut(BaseModel):
    days: int
    points: list[AdminLearningTrendPoint]
    scope: str = Field(default="site", description="site=全站 | user=单用户")
    user_id: int | None = None
    nickname: str | None = None
    note: str = Field(
        default="按 UTC 日聚合；词汇：last_answer_at；听说：last_practiced_at；自测：user_exams.created_at。"
    )


class AdminMasteryBucket(BaseModel):
    label: str = Field(description="如 0-20%")
    user_count: int


class AdminLearningAnalyticsOut(BaseModel):
    """全站定量分析（与方案对照：可落地的指标；无表支撑的已省略）。"""

    total_users: int
    words_library_total: int
    sentences_library_total: int
    users_with_word_activity: int = Field(description="至少有一条词汇学习记录的用户数")
    avg_words_learned: float = Field(description="有词学习记录用户的平均已学词数")
    avg_words_mastered: float = Field(description="同上群体平均已掌握词数")
    avg_sentence_distinct_practiced: float = Field(
        description="至少练过一句的用户，其平均已练不同句数"
    )
    avg_exam_score: float | None = Field(None, description="全站历次阶段性自测得分平均分")
    total_exam_submits: int = Field(default=0, description="全站考试提交总次数")
    dialogue_marked_done_total: int = Field(
        default=0,
        description="全站「对话」标记已学完次数（仅当前仍可见且已 OCR、有台词的笔记；与对话页进度口径一致）",
    )
    users_with_dialogue_activity: int = Field(
        default=0,
        description="至少完成过 1 篇上述有效对话的用户数",
    )
    avg_dialogue_completions_per_user: float = Field(
        default=0.0,
        description="在上述用户中，人均已学完篇数（总次数/人数）",
    )
    mastery_buckets: list[AdminMasteryBucket] = Field(
        description="按「已掌握/已学」比例分桶的用户数（仅已学>0 的用户）"
    )
    note: str = Field(
        default=(
            "考试模块为阶段性自测（词汇/听力/翻译可混合）；得分与正确数为整场统计。"
            "单用户题型正确率、错题明细可从 user_exams.detail_json 解析，列表接口未展开。"
            "无录音时长与语音评分；无前端学习时长埋点故无真实日均分钟；"
            "计划完成率需按日计划日志，当前未落库。"
            "对话已学完：仅统计笔记仍满足「可见、已识别、有台词」的记录，与对话页已学/总数一致；"
            "若笔记被隐藏或改为待识别，历史标记不计入进度与全站合计。"
        )
    )


class AdminUserPickerItem(BaseModel):
    user_id: int
    nickname: str


class AdminUserPickerOut(BaseModel):
    items: list[AdminUserPickerItem]


class AdminUserLearningListOut(BaseModel):
    total: int
    skip: int
    limit: int
    words_library_total: int = Field(description="词库总词条数")
    sentences_library_total: int = Field(description="语句库总句数")
    items: list[AdminUserLearningRow]
