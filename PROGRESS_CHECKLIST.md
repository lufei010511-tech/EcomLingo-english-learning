# progress.md 功能实现检查清单

对照 `progress.md` 第 13–139 行，当前实现状态如下。

## 1. 词汇学习模块

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 底部 Tab「学习」 | ✓ Study.vue | - | 已实现 |
| 今日进度（已学/总计划） | ✓ 统计卡片 | - | 已实现 |
| 中央大字号单词 | ✓ | - | 已实现 |
| 自动播放 + 重播 | ✓ speak() | - | 已实现 |
| 我认识/不认识 | ✓ | ✓ POST /study/answer | 已实现 |
| 模糊回忆（例句→想起来了/没想起来） | ✓ 模糊回忆流程 | ✓ result: remembered/forgot | 已实现 |
| 下一个 | ✓ | - | 已实现 |
| SM2 记忆曲线 | - | ✓ sm2.py, study/answer | 已实现 |
| 每日队列生成 | ✓ GET /study/queue → `items`+`meta` | ✓ study_queue.py | 已实现 |
| 今日总结页 | ✓ Summary.vue | - | 已实现 |
| 总结页加入生词本 | ✓ | ✓ POST /notebook/add | 已实现 |
| 词汇页「我不认识」自动加入生词本 | ✓ Study.vue | ✓ POST /notebook/add | 已实现 |
| 继续学习/完成按钮 | ✓ | - | 已实现 |
| 返回按钮 | ✓ | - | 已实现 |

## 2. 生词本模块

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 列表（倒序） | ✓ Notebook.vue | ✓ GET /notebook | 已实现 |
| 删除 | ✓ | ✓ POST /notebook/batch-remove | 已实现 |
| 加入今日学习 | ✓ | ✓ POST /notebook/add-to-study | 已实现 |
| 详情页 | - | - | 未实现 |
| 批量勾选操作 | - | ✓ batch-add/batch-remove | 后端已支持，前端未做 |

## 3. 听力与口语练习模块

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 展示句子 | ✓ Speaking.vue | ✓ GET /speaking/next | 已实现 |
| 播放/重播 | ✓ | - | 已实现 |
| 查看释义 | ✓ 切中文 | - | 已实现 |
| 记忆阶段（仅显示中文） | ✓ | - | 已实现 |
| 录音复述 | - | - | 未实现 |
| 对比展示/上传 OSS | - | - | 未实现 |

## 4. 学习计划模块

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 每日学习时长（10–30 min） | ✓ Plan.vue | ✓ GET/POST /plan | 已实现 |
| 每周学习日多选 | ✓ | ✓ | 已实现 |
| 30 天任务表 | - | - | 未实现 |
| 提醒推送 | - | - | 未实现 |

## 5. 考试模块

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 词汇测试（四选一，10 题） | ✓ Exam.vue | ✓ GET /exam/vocab | 已实现 |
| 限时 5 分钟 | ✓ | - | 已实现 |
| 提交成绩 | ✓ | ✓ POST /exam/submit | 已实现 |
| 最近成绩 | ✓ | ✓ GET /exam/latest | 已实现 |
| 听力填空 | - | - | 未实现 |
| 场景翻译 | - | - | 未实现 |
| 错题加入生词本 | ✓ Exam.vue | ✓ POST /notebook/batch-add | 已实现 |

## 6. 管理员后台

| 功能 | 前端 | 后端 | 状态 |
|------|------|------|------|
| 用户管理 | - | - | 未实现 |
| 数据看板/ECharts | - | - | 未实现 |
| 词句库管理 | - | - | 未实现 |

---

## 前后端接口对应

| 接口 | 用途 |
|------|------|
| GET /api/v1/health | 健康检查 |
| GET /api/v1/study/queue | 今日学习队列，响应 `{ items, meta }` |
| GET /api/v1/study/mastered-words | 已掌握单词列表 |
| POST /api/v1/study/unmaster-batch | 取消掌握，移回今日复习队列 |
| POST /api/v1/study/unmaster | 单词取消掌握 |
| POST /api/v1/study/answer | 提交作答（known/unknown/remembered/forgot） |
| POST /api/v1/study/mark-simple | 标记太简单（延长复习间隔） |
| GET /api/v1/notebook | 生词本列表 |
| POST /api/v1/notebook/add | 单词加入生词本 |
| POST /api/v1/notebook/batch-add | 批量加入生词本（测试错题等） |
| POST /api/v1/notebook/add-from-english | 从英文文本匹配词库并加入生词本 |
| POST /api/v1/notebook/batch-remove | 批量移出生词本 |
| POST /api/v1/notebook/add-to-study | 加入今日学习 |
| GET /api/v1/speaking/next | 听说练习句子 |
| GET /api/v1/plan | 学习计划 |
| POST /api/v1/plan | 保存学习计划 |
| GET /api/v1/exam/vocab | 词汇测试题目 |
| POST /api/v1/exam/submit | 提交考试成绩 |
| GET /api/v1/exam/latest | 最近成绩（`has_record`；无记录时前端显示「暂无成绩」） |
