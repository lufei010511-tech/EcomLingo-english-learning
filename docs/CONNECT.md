# 前后端连通说明

## 方式一：Docker Compose（推荐）

1. 项目根目录：`cp .env.example .env`（可按需改数据库密码等）。
2. `docker compose up -d --build`
3. 浏览器打开 **http://localhost:5173**（Vue 应用）。
4. 前端通过 Vite 把 `/api/*` 代理到容器内的 `backend:8000`；浏览器只访问 5173，无需配置 `VITE_API_BASE`。
5. 根目录 `.env` 中的 `ADMIN_NICKNAMES`、`LEARNING_SCENE_OPTIONS` 会注入后端；与登录场景、管理员权限一致。

## 方式二：本机双终端（无 Docker）

1. **后端**（需 PostgreSQL 或改用根目录 `.env` 里 `DATABASE_URL=sqlite:///...`）  
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
2. **前端**  
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
3. 使用仓库内 **`frontend/.env.development`** 中的 `VITE_API_TARGET=http://127.0.0.1:8000`，请求会代理到本机后端。
4. 手机同 WiFi 访问 `http://<电脑IP>:5173` 时，同样走代理（`vite.config.js` 已 `host: true`）。

## 静态原型入口

根目录 `index.html` 为早期静态原型导航；**完整功能请用 Vue：http://localhost:5173**。

## 常见问题

| 现象 | 处理 |
|------|------|
| 无法连接服务器 | 确认后端 8000 已启动；Docker 下等 `backend` health 通过后再开前端。 |
| 403 管理员 | 后端 `ADMIN_EMAILS`（与用户 email 一致）或 `ADMIN_NICKNAMES`（与 username 一致）；默认昵称为 `admin`。 |
| 登录后反复要场景 | 后端需能写库（`learning_scenes_json`）；检查数据库连接与迁移。 |
