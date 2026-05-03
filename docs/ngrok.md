# 用 ngrok 暴露本机接口

本项目默认端口：

| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 API | **8000** | FastAPI，`/api/v1/...` |
| 前端 Vite | **5173** | 开发服务器，会把 `/api` 代理到后端 |

## 1. 安装 ngrok（Windows）

任选一种：

```powershell
winget install Ngrok.Ngrok --accept-package-agreements --accept-source-agreements
```

安装后**新开一个终端**，或把 ngrok 所在目录加入 `PATH`（winget 一般会加入用户 PATH）。

官网下载：<https://ngrok.com/download>

## 2. 绑定账号（只需一次）

在 [ngrok Dashboard](https://dashboard.ngrok.com/) 复制 **Authtoken**，执行：

```powershell
ngrok config add-authtoken <你的_TOKEN>
```

## 3. 启动隧道

**只暴露 API（手机/Postman 直连接口）**

```powershell
ngrok http 8000
```

浏览器或其它客户端请求示例：

- 健康检查：`https://<随机子域>.ngrok-free.app/api/v1/health`
- 控制台里会显示 **Forwarding** 的 HTTPS 地址。

**暴露整站（前端 + 同源 `/api` 代理）**

先在本机启动前端（如 `docker compose up` 或 `npm run dev`）。项目已在 `frontend/vite.config.js` 里配置 `server.allowedHosts`，放行 `*.ngrok-free.dev` / `*.ngrok-free.app` 等，避免手机访问被 Vite 拦截。改配置后需重启前端。

再执行：

```powershell
ngrok http 5173
```

用手机打开 ngrok 给出的 `https://....ngrok-free.app` 即可访问页面；`/api` 仍由 Vite 转到本机 8000。

## 4. 仅 API 隧道时，前端如何指向公网

在 `frontend` 目录建或改 `.env.local`（勿提交）：

```env
VITE_API_BASE=https://你的-ngrok-子域.ngrok-free.app
```

然后重新 `npm run dev`。构建产物同理需在部署环境配置该变量。

## 5. CORS

根目录 `.env` 里若 `CORS_ORIGINS=*`，一般无需改。若改成固定域名，请把 ngrok 的 `https://xxx.ngrok-free.app` 加进允许列表。

## 6. 项目内快捷脚本

在仓库根目录执行（需已安装 ngrok 且已 `add-authtoken`）：

```powershell
.\scripts\ngrok-api.ps1
```

---

**说明**：免费域名每次启动可能变化；生产环境请用固定域名或自建网关。浏览器首次访问 ngrok 免费域名可能出现提示页，点继续即可；纯 `fetch`/移动端 App 通常不受影响。
