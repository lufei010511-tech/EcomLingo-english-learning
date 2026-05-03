以下是为跨境电商方向产品经理设计的英语学习平台 —— “跨境PM英语” 的产品设计方案，包含技术栈、详细功能模块及项目层级结构。方案以移动端 H5 为载体，支持 Docker 部署。

跨境PM英语学习平台 · 产品设计方案
一、技术栈
层级	选型
前端	Vue 3 + Vant 4（移动端 UI）+ Pinia（状态管理）+ Vite（构建）
后端	Python FastAPI（异步高性能）+ SQLAlchemy（ORM）+ Alembic（迁移）
数据库	PostgreSQL 15（主库）+ Redis 7（缓存/队列）
存储	阿里云 OSS / 七牛云（用户录音文件、静态资源）
语音/录音	Web Speech API（朗读）+ MediaRecorder（前端录音）
部署	Docker + Docker Compose + Nginx（反向代理）
监控	可选：Prometheus + Grafana（系统指标）
二、功能模块详解
1. 词汇学习模块
1.1 核心流程
入口：底部 Tab “学习”，默认进入词汇学习。

学习界面：顶部显示今日进度（已学 / 总计划单词数）。中央展示英文单词（大字号），自动播放读音，并提供 重播按钮。

操作区：

我认识 / 不认识：点击后立即展开 释义 + 例句（含中文翻译），同时记录用户反馈，用于记忆曲线调整。

模糊回忆：点击后展示一个包含该单词的句子（不显示释义），用户需根据句子判断是否想起。选择“想起来了”或“没想起来”，随后同样展示完整释义与例句。

下一个：点击后进入下一个单词，重复以上流程。

1.2 记忆曲线算法（SM2 改进版）
为每个用户-单词对维护以下字段：

easiness_factor：难度因子（初始 2.5）

repetitions：连续正确次数

review_interval：当前间隔天数

next_review_date：下次复习日期

回答处理：

认识 / 想起来了 → 正确，增加 repetitions，更新间隔（interval = interval * easiness_factor），easiness_factor += 0.1

不认识 / 没想起来 → 错误，repetitions = 0，interval = 1，easiness_factor = max(1.3, easiness_factor - 0.2)

每日队列生成：

从 user_word_learning 中查询 next_review_date <= today 的单词（复习队列）

按优先级排序（剩余天数少的优先）

若复习队列不足用户计划新词数，则从未学过的单词库中补充新词（按场景分类优先）

1.3 今日总结
完成当日学习任务后，自动跳转 今日总结页，以卡片形式展示所有今日学过的单词（复习词 + 新词）。

每个单词可点击查看详细释义，并支持一键加入生词本。

提供“继续学习”按钮（若未达计划量）或“完成”按钮。

2. 生词本模块
2.1 功能点
列表视图：按添加时间倒序展示生词，每项显示单词、释义，右侧有 删除 按钮。

详情页：点击单词进入详情，显示完整释义、例句、发音，可在此移除生词或加入今日学习队列。

批量操作：支持批量勾选生词，一键移出生词本或加入今日学习。

2.2 数据结构
复用 user_word_learning 表，status=2 表示在生词本中。不需要独立表，减少冗余。

3. 听力与口语练习模块
3.1 学习流程
展示句子：显示一句场景英文（如 “What is the MOQ for this SKU?”），自动朗读，用户可重播。

查看释义：点击“查看释义”，弹出浮层显示中文翻译及关键单词解释（如 MOQ = Minimum Order Quantity）。

记忆阶段：用户点击“记住了”后，页面切换为 仅显示中文（如“此SKU的最小起订量是多少？”）。

录音复述：下方显示录音按钮，用户点击开始录音，复述英文句子；录音完成后可回放，点击“提交”上传。

对比展示：上传后展示 原句 + 用户录音 及中文释义，用户可再次练习或点击“下一个”。

3.2 数据存储
录音文件上传至 OSS，存储 URL 至 user_sentence_practice.audio_url。

用户可随时在个人中心查看历史练习记录，回放自己的录音。

4. 学习计划定制模块
4.1 计划设置
用户可在“我的”→“学习计划”中设置：

每日学习时长：滑块 10~30 分钟，步长 5 分钟。系统根据时长自动估算单词量（约 1 分钟/词 + 0.5 分钟/复习词）。

每周学习天数：周一至周日多选（默认周一至周五）。

设置后，系统生成未来 30 天的学习任务表，若用户某日未学习，后续任务自动调整（不强制补卡，但可手动补）。

4.2 提醒推送
利用浏览器通知 / 微信服务通知（需公众号配置），在用户设定的学习日当天 20:00 推送提醒（未学习情况下）。

5. 考试模块
5.1 考试类型
词汇测试：给出英文单词，选择正确中文释义（四选一），共 10 题，限时 5 分钟。

听力填空：播放句子，用户填入缺失的关键词（如 SKU、conversion rate），支持语音输入（语音转文字）。

场景翻译：给出中文句子，用户输入英文翻译（或语音输入），系统进行模糊匹配评分。

5.2 题目生成规则
从用户最近 30 天内学过的单词/句子中随机抽取，按掌握程度权重（错误次数高的优先出现）。

每份试卷题目数量：词汇测试 10 题，听力填空 5 题，场景翻译 5 题。

5.3 考试结果
展示正确率、错题集（含正确答案），错题可一键加入生词本。

考试记录保存在 user_exams 表（`user_id` 对应当前昵称在 `users.username` 下的账号），不同昵称数据隔离；首次无记录时前端显示「暂无成绩」。学习队列、生词本、学习计划均按同一规则绑定昵称（`X-Nickname`）。

6. 管理员后台
6.1 用户管理
查看用户列表：用户名、注册时间、最近活跃时间、累计学习单词数、生词本数量。

点击用户查看详细学习日历（热力图）、单词掌握分布、考试记录、录音练习次数。

6.2 数据看板（ECharts）
核心指标：总用户数、日活/周活/月活、平均学习时长（日/周）、计划完成率、考试参与率。

趋势图表：近 30 天 DAU 折线图、人均学习单词数柱状图。

分布图：用户计划完成率分布饼图、单词掌握量分布直方图。

导出：所有图表数据可导出为 Excel/CSV。

6.3 词句库管理（已实现）
管理员（配置的 `ADMIN_EMAILS` 或 `ADMIN_NICKNAMES`，如邮箱 `feilu0511@163.com` 或昵称 `admin`）在「我的 → 词库调整 / 语句库调整」中：通义千问按主题批量生成词条或中英句子 → 预览 → 确认入库。「语句库调整」页可查看词库/语句数量、分页浏览全文，并删除词条或句子（删词会清除用户对该词的学习记录）。

6.4 词句库管理（规划扩展）
单词管理：CSV/JSON 批量导入增强、编辑已有词条。

标签管理：支持创建分类标签（如“物流术语”、“产品开发”），便于用户按需学习。

三、项目层级结构
text
crossborder-english/
├── backend/                      # FastAPI后端
│   ├── app/
│   │   ├── api/                  # 路由层
│   │   │   ├── v1/
│   │   │   │   ├── auth.py
│   │   │   │   ├── study.py
│   │   │   │   ├── notebook.py
│   │   │   │   ├── speaking.py
│   │   │   │   ├── plan.py
│   │   │   │   ├── exam.py
│   │   │   │   └── admin.py
│   │   ├── core/                 # 核心配置
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   └── redis_client.py
│   │   ├── models/               # SQLAlchemy模型
│   │   │   ├── user.py
│   │   │   ├── word.py
│   │   │   ├── sentence.py
│   │   │   ├── exam.py
│   │   │   └── admin.py
│   │   ├── schemas/              # Pydantic模式（请求/响应）
│   │   │   ├── auth.py
│   │   │   ├── study.py
│   │   │   └── ...
│   │   ├── services/             # 业务逻辑
│   │   │   ├── sm2.py            # 记忆曲线算法
│   │   │   ├── study_queue.py    # 学习队列生成
│   │   │   ├── exam_generator.py
│   │   │   └── storage.py        # OSS封装
│   │   ├── utils/                # 工具函数
│   │   │   ├── logger.py
│   │   │   └── exceptions.py
│   │   └── main.py               # 入口
│   ├── migrations/               # Alembic迁移脚本
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
│
├── frontend/                     # Vue3前端
│   ├── public/                   # 静态资源
│   ├── src/
│   │   ├── api/                  # API请求封装
│   │   │   ├── auth.js
│   │   │   ├── study.js
│   │   │   └── ...
│   │   ├── assets/               # 样式、图片
│   │   ├── components/           # 公共组件
│   │   │   ├── WordCard.vue
│   │   │   ├── SentencePractice.vue
│   │   │   └── AudioPlayer.vue
│   │   ├── views/                # 页面
│   │   │   ├── study/
│   │   │   │   ├── Index.vue
│   │   │   │   └── Summary.vue
│   │   │   ├── notebook/
│   │   │   │   └── Index.vue
│   │   │   ├── speaking/
│   │   │   │   └── Index.vue
│   │   │   ├── plan/
│   │   │   │   └── Index.vue
│   │   │   ├── exam/
│   │   │   │   ├── Index.vue
│   │   │   │   └── Result.vue
│   │   │   ├── admin/            # 管理后台页面
│   │   │   │   ├── Dashboard.vue
│   │   │   │   ├── Users.vue
│   │   │   │   └── WordManage.vue
│   │   │   └── profile/
│   │   │       └── Index.vue
│   │   ├── store/                # Pinia状态
│   │   │   ├── user.js
│   │   │   ├── study.js
│   │   │   └── plan.js
│   │   ├── router/               # Vue Router
│   │   │   └── index.js
│   │   ├── utils/                # 前端工具
│   │   │   ├── audio.js          # 语音朗读封装
│   │   │   ├── recorder.js       # 录音工具
│   │   │   └── request.js
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
│
├── nginx/                        # Nginx配置
│   └── default.conf
│
├── docker-compose.yml
├── .env.example
└── README.md


# 配置环境变量
cp .env.example .env
# 编辑 .env 填入真实配置（数据库密码、OSS密钥等）

# 启动服务
docker-compose up -d --build
访问 http://your-server-ip 即可使用。