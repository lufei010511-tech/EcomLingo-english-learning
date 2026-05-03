# 管理员：用户学习进度 — 可定量分析的关键数据

数据来自 **`GET /api/v1/admin/users/learning-progress`**（分页用户明细）与 **`GET /api/v1/admin/users/learning-trends`**（全站按日趋势）。后台页：**用户学习进度**。

---

## 一、全库规模（用于算占比、天花板）

| 字段 | 含义 |
|------|------|
| `words_library_total` | 当前词库总词条数 |
| `sentences_library_total` | 当前语句库总句数 |

可与单用户指标相除，得到 **覆盖率**（如：已学词数 / 总词数、已练句数 / 总句数）。

---

## 二、词汇（SRS / 词汇学习模块）

| 指标 | 字段 | 可做分析 |
|------|------|----------|
| **已学词数** | `words_learned` | 有多少词产生过学习记录；反映触达广度 |
| **已掌握词数** | `words_mastered` | SRS 判定已掌握；**掌握率 ≈ words_mastered / words_learned**（已学子集内） |
| **当日待复习** | `due_reviews_today` | 记忆曲线到期且未标记已掌握的词数；**积压压力**指标 |
| **剩余新词** | `new_words_remaining` | 词库中从未学过的词数；**离「学完词库」还有多远** |

**组合示例：**

- **学习深度**：`words_learned / words_library_total` — 词库覆盖进度。  
- **复习压力**：`due_reviews_today` 高且 `words_learned` 高 → 可能需加长每日时长或调整计划。  
- **掌握转化**：`words_mastered / max(words_learned,1)` — 已学词中多大比例进入「已掌握」。

**口径说明：**「待复习」按**服务器日历日**与 `next_review_date` 对齐，与词汇页今日到期复习一致。

---

## 三、语句（听说模块）

| 指标 | 字段 | 可做分析 |
|------|------|----------|
| **已练句数（去重）** | `sentences_practiced_distinct` | 至少练过一次的**不同句子**数 |
| **剩余未练句** | `sentences_new_remaining` | 语句库中尚未练过的句子数 |
| **练习次数（累计）** | `sentence_practice_opens` | 含重复句；**人均重复强度 ≈ opens / max(distinct,1)** |
| **已掌握句数** | `sentences_mastered` | 「太简单」标记的句子数 |
| **是否练完全库** | `sentences_all_practiced` | 是否进入「复习/循环」模式 |

**组合示例：**

- **听说覆盖**：`sentences_practiced_distinct / sentences_library_total`。  
- **重复练习倾向**：`sentence_practice_opens` 与 `sentences_practiced_distinct` 的比值偏大 → 用户在少数句上多次练。  
- **与词汇对比**：同一用户词覆盖高、句覆盖低 → 可引导多用听说。

---

## 四、阶段性自测（Exam，user_exams）

试卷可含 **词汇 / 听力填空 / 场景翻译**（`paper_type`：`vocab` | `listening` | `translation` | `mixed`）。得分与「答对/总题」均为**整场**统计。

| 指标 | 字段 | 可做分析 |
|------|------|----------|
| **完成次数** | `exam_attempts` | 提交考试的次数 |
| **最近一次得分** | `exam_last_score` | 最近一轮百分比得分 |
| **最近卷型** | `exam_last_paper_type` | 最近一次试卷类型（综合/单题型） |
| **最近答对/总题** | `exam_last_vocab_correct` / `exam_last_vocab_total` | 字段名历史兼容；实为整场正确数/总题数 |
| **历史最高得分** | `exam_best_score` | 努力峰值 |
| **最近提交时间** | `exam_last_at_beijing` | 北京时间，看**是否长期未测** |

**组合示例：**

- **最近 vs 最高**：`exam_last_score` 与 `exam_best_score` 差距大 → 近期状态下滑或题目波动。  
- **参与度**：`exam_attempts == 0` 的用户占比 → 多少人从未完成自测。  
- **正确率**：`exam_last_vocab_correct / exam_last_vocab_total`（有数据时）。  
- **题型偏好**：结合 `exam_last_paper_type` 与均分，可看用户常做单题型还是综合卷。

错题与卷面 id 见 `user_exams.detail_json`（列表接口不展开）。

---

## 五、全站趋势（learning-trends，非按用户拆分）

按 **UTC 自然日** 聚合最近 N 天（默认 14）：

| 序列 | 字段 | 含义 |
|------|------|------|
| **词汇活跃度** | `vocab_answer_events` | 当日有更新的**词汇学习记录条数**（按词维度计事件，近似答题+太简单等带来的更新次数） |
| **听说活跃度** | `sentence_practice_rows` | 当日 `last_practiced_at` 落在该日的**句子练习记录行数** |
| **自测提交** | `exam_submits` | 当日 `user_exams.created_at` 落在该日的**提交次数** |

可做：**全站日活趋势**、词汇 vs 听说 vs 自测三条线对比、活动运营前后对比。

**注意：**趋势与部分「当日」口径使用 **UTC**，与用户表中测试时间的**北京时间**展示不同，对比时避免混用日历。

---

## 六、建议的分析视角（汇总）

1. **广度**：词库覆盖率、语句库覆盖率。  
2. **深度**：已学词中的掌握率；听说重复次数。  
3. **压力**：词汇「待复习」堆积；剩余新词/新句。  
4. **自测**：参与率、最近分 vs 最高分、整场正确数、卷型。  
5. **趋势**：全站词汇/听说/自测三条日曲线，看整体是否活跃下降。  
6. **用户分层**：按 `words_learned`、`exam_attempts`、`sentences_practiced_distinct` 分档做简单分群（高活 / 只学词 / 只听说等）。

---

## 七、相关接口（便于对接/扩展）

| 接口 | 用途 |
|------|------|
| `GET /api/v1/admin/users/learning-progress?skip=&limit=` | 用户维度明细表 |
| `GET /api/v1/admin/users/learning-trends?days=` | 全站按日趋势 |
| `GET /api/v1/admin/stats` | 词/句总条数；可选用户「学完」人数提示 |

管理员身份由请求头 **`X-Nickname`** 与后端 **`ADMIN_NICKNAMES`** 配置一致方可访问。
