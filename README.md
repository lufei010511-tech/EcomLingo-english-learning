# 跨境PM英语学习平台

## 技术栈

- **前端**：Vue 3 + Vite + Pinia，对接后端 API
- **后端**：FastAPI + SQLAlchemy + PostgreSQL + Redis
- **部署**：Docker Compose（无 Nginx，前后端分离直连）

## 快速启动（Docker 推荐）

```bash
cp .env.example .env
docker compose up -d --build
```

启动后访问：

- **前端应用（Vue，推荐）**：http://localhost:5173 或 http://127.0.0.1:5173  
  - 接口走 **Vite 代理** `/api/v1` → 后端，无需单独配 `VITE_API_BASE`。  
  - 本地开发默认配置见 **`frontend/.env.development`**（`VITE_API_TARGET`）；Docker 内由 Compose 设为 `http://backend:8000`。
- **API 文档**：http://localhost:8000/docs
- **健康检查**：http://localhost:8000/api/v1/health
- **连通说明（含无 Docker 本机双开）**：[docs/CONNECT.md](./docs/CONNECT.md)

根目录 **`index.html`** 为静态原型导航；完整登录、学习场景、队列等请用 **5173 Vue 应用**。

### 容器说明

| 容器 | 端口 | 说明 |
|------|------|------|
| frontend | 5173 | Vue 开发服务，页面入口 |
| backend | 8000 | FastAPI 接口 |
| postgres | 5432 | PostgreSQL 数据库 |
| redis | 6379 | Redis 缓存 |

### 常用命令

```bash
docker compose up -d --build   # 启动
docker compose ps              # 查看状态
docker compose logs -f frontend  # 前端日志
docker compose logs -f backend   # 后端日志
docker compose down             # 停止
docker compose down -v          # 停止并清除数据卷
```

## 本地开发（不套 Docker）

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
# 使用 SQLite（可选）：set DATABASE_URL=sqlite:///./crossborder_english.db
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

验证：访问 http://localhost:8000/api/v1/health 应返回 `{"status":"ok"}`

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173，前端会把 `/api` 代理到后端 8000 端口。

### 3. 前后端对接说明

| 场景 | 前端请求 | 实际转发 |
|------|----------|----------|
| 本地开发 | `fetch('/api/v1/...')` | Vite 代理 → localhost:8000 |
| Docker | `fetch('/api/v1/...')` | Vite 代理 → backend:8000 |

若需手机访问电脑上的前端：用 `http://电脑IP:5173`，请求仍经 Vite 代理到后端，需保证手机与电脑同网段。

## 主要接口

- `GET /api/v1/study/queue`：今日学习队列，返回 **`{ items, meta }`**（`items` 为单词列表，`meta` 含复习/新词数量、堆积提示等）；**不是**顶层数组。
- `GET /api/v1/study/mastered-words`：已掌握单词列表
- `POST /api/v1/study/unmaster-batch`：body `{ "word_ids": [1,2] }`，取消掌握并纳入今日复习
- `POST /api/v1/study/unmaster`：单词取消掌握（返回 `LearningStateOut`）
- `POST /api/v1/study/answer`：提交单词作答（SM2 记忆曲线）
- `GET /api/v1/notebook`：获取生词本
- `POST /api/v1/notebook/batch-remove`、`/add-to-study`：生词本批量删除 / 加入学习队列
- `GET /api/v1/plan`、`POST /api/v1/plan`：学习计划（含 `available_learning_scenes`、`learning_scenes`；`POST` 可带 `learning_scenes` 更新 1～3 个场景）
- `POST /api/v1/plan/learning-scenes`：仅保存学习场景（body `{ "learning_scenes": ["产品经理", ...] }`）
- 词汇每日队列、听说抽句会**优先**匹配用户所选学习场景（默认映射见 `backend/app/services/learning_scene_filters.py`）；不足时自动从其他词/句补足。可通过环境变量 `LEARNING_SCENE_OPTIONS`、`LEARNING_SCENE_FILTER_MAP_JSON` 调整。
- `GET /api/v1/exam/vocab`、`POST /api/v1/exam/submit`：考试
- `GET /api/v1/speaking/next`：随机听说句子（含 `scene` 场景标签、`keyword_hint`）
- `GET /api/v1/speaking/today-summary`：今日（北京时间）已练习句子列表，供「今日句子总结」页
- `GET /api/v1/exam/vocab`：题目含 `category`、`tip`（提交答案后前端可展示专业贴士）

## 环境变量（.env）

- `DATABASE_URL`：PostgreSQL 连接（Docker 内用 `postgres` 服务名）
- `REDIS_URL`：Redis 连接
- `CORS_ORIGINS`：跨域白名单，逗号分隔
- `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD`：数据库初始化

## 词库与例句（跨境/产品经理向）

- 说明与开源来源见：**[docs/WORD_AND_SENTENCE_SOURCES.md](./docs/WORD_AND_SENTENCE_SOURCES.md)**
- **用 DeepSeek 批量造词（5000～8000）**：[docs/WORD_GENERATION_DEEPSEEK.md](./docs/WORD_GENERATION_DEEPSEEK.md)（`scripts/generate_words_deepseek.py` + `import_words_json.py`）
- 示例数据：`data/pm_crossborder_words.json`、`data/pm_crossborder_sentences.json`
- 导入（在 `backend` 目录执行）：

```bash
python scripts/import_words_json.py ../data/pm_crossborder_words.json
python scripts/import_sentences_json.py ../data/pm_crossborder_sentences.json
```

词表字段与前端学习/考试/生词本一致：`word`、`meaning`（或 `definition`）、`example` / `example_sentence`、`example_zh` / `example_translation`、`phonetic`、`category`、`difficulty`（1～5）。
