# 小红书对话同步（外企口语）

本模块从 **[xiaohongshu-mcp](https://github.com/xpzouying/xiaohongshu-mcp)** 拉取指定用户笔记与多图 URL，经 OCR 与规则解析后写入独立表 `xhs_notes` / `dialogue_turns`，**不进入**现有词库/听说队列。

## 1. 运行 xiaohongshu-mcp

### 方式 A：与后端同一容器（推荐，根目录 `docker compose up`）

根目录 [docker-compose.yml](../docker-compose.yml) 中的 **`backend`** 服务已改为 **单容器双进程**（`supervisord`）：

- **xiaohongshu-mcp**：官方镜像 [xpzouying/xiaohongshu-mcp](https://hub.docker.com/r/xpzouying/xiaohongshu-mcp) 内二进制，监听 **18060**，Cookie 持久化在卷 **`xhs_mcp_data` → `/app/data`**（与上游 `COOKIES_PATH=/app/data/cookies.json` 一致）。
- **FastAPI**：工作目录 **`/svc`**，端口 **8000**，环境变量 **`XHS_MCP_BASE_URL=http://127.0.0.1:18060`**（同机回环，勿改成 `host.docker.internal`）。

构建文件：[docker/Dockerfile.backend-with-xhs](../docker/Dockerfile.backend-with-xhs)。

**首次登录小红书（容器内已跑 MCP）**：

1. 确保 compose 映射了 **`18060:18060`**（默认已映射）。
2. 浏览器或使用接口获取二维码：  
   `GET http://<宿主机>:18060/api/v1/login/qrcode`  
   用小红书 App 扫码完成登录（具体以 [xiaohongshu-mcp](https://github.com/xpzouying/xiaohongshu-mcp) 文档为准）。
3. 也可 `GET http://<宿主机>:18060/api/v1/login/status` 查看是否已登录。

> 镜像多为 **linux/amd64**；`docker-compose` 已为 `backend` 设置 `platform: linux/amd64`，若在 ARM 宿主机上会走模拟，启动可能较慢。仅需后端、不要 MCP 时，可改用原 `backend/Dockerfile` 单独构建（需自行从 compose 改回 `context: ./backend`）。

### 方式 B：本机单独运行 MCP

1. 按上游仓库说明安装并启动服务（需在本机或可达网络内**完成小红书登录**）。
2. 默认 HTTP 端口一般为 **18060**；本后端通过其 **REST API** 访问（与 `routes.go` 中 `/api/v1/...` 一致），而非内嵌 Go 代码。

> **风险与合规**：`xsec_token` 会过期，需通过列表接口重新获取；多设备登录可能互踢；请遵守平台规则并控制调用频率。

## 2. 后端环境变量

在 `.env` 或部署环境中可配置（Pydantic 字段名大写 + 下划线）：

| 变量 | 说明 | 默认 |
|------|------|------|
| `XHS_MCP_BASE_URL` | MCP HTTP 根地址（无路径后缀） | `http://127.0.0.1:18060` |
| `XHS_TARGET_USER_ID` | 监控的小红书用户 ID | `706600671` |
| `XHS_SEARCH_KEYWORD` | 搜索关键词（用于兜底拿 token / 笔记） | `Ryan外企口语` |
| `XHS_SEARCH_KEYWORDS` | 多个关键词，逗号、竖线、换行分隔，按顺序尝试 | 空（仅用上一项） |
| `XHS_TARGET_NICKNAME` | 与卡片 `nickname` 模糊匹配，解决「小红书号」≠ 接口 `userId` | `Ryan外企口语` |
| `XHS_SEARCH_FILTER_SCOPE` | 可选：`已关注` 等，传给 MCP 搜索筛选（需已关注该博主） | 空 |
| `XHS_ALLOW_HOME_FEED_FALLBACK` | `true` 时搜索失败再用首页推荐流找 token（易误采，默认关） | `false` |
| `XHS_NOTE_TITLE_MUST_CONTAIN` | 只同步标题含任一关键词的笔记（逗号分隔）；空=不筛 | `外企口语` |

> **同步方式**：对话拉取**仅**通过管理端「一键拉取」或 `POST .../admin/xhs-dialogues/sync` 触发，后端**无**内置定时任务。

## 3. Docker / 远程 MCP

若后端在容器内、MCP 在宿主机：

- Linux 可尝试 `http://host.docker.internal:18060`（需 Docker 20.10+ 且启用 host 网关），或 `--add-host=host.docker.internal:host-gateway`。
- Windows / Mac Desktop 通常可直接使用 `host.docker.internal`。

将 `XHS_MCP_BASE_URL` 设为容器内**能解析并访问**的 MCP 根 URL。

## 4. 依赖与 OCR

- Python 依赖见 `backend/requirements.txt`：`rapidocr-onnxruntime`、`onnxruntime`、`opencv-python-headless`、`numpy` 等。
- 首次同步前请在后端环境执行 `pip install -r requirements.txt`；若 OCR 导入失败，同步会报错并写入 `error_message`。
- **Docker / 精简系统** 若日志出现 `ImportError: libGL.so.1: cannot open shared object file`，需在镜像内安装系统库（已写入 `docker/Dockerfile.backend-with-xhs` 与 `backend/Dockerfile`）：`libgl1`、`libglib2.0-0`。裸机 Ubuntu/Debian：`apt install libgl1 libglib2.0-0`。

## 5. API 与前端

- **用户端**（需登录，与现有 API 一致）：`GET /api/v1/dialogues/notes`、`GET /api/v1/dialogues/notes/{id}`。
- **管理端**（管理员昵称，见 `ADMIN_NICKNAMES`）：`POST .../sync`（**只拉取入库**，不触发 OCR）、`GET .../health`、`GET .../notes`、`GET .../notes/{id}`（查看正文/图片/轮次/OCR 原文）、`POST .../notes/{id}/retry-ocr`（单条 OCR）、`POST .../notes/ocr-all`（**一键**：对 `sync_status != ocr_done` 的笔记**逐条** OCR）、`POST .../hidden`、`DELETE .../notes/{id}`、`GET .../sync-runs`、`DELETE .../sync-runs/{id}`。
- 新入库笔记为 **`pending_ocr`**；拉取与 OCR **分离**，需手动点「一键 OCR」或单条「执行 OCR / 重试」。
- 前端入口：**我的** →「外企口语对话」；管理员另有「小红书对话同步」管理页。

### 登录二维码直接显示为 PNG（不必解析 JSON）

MCP 的 `GET /api/v1/login/qrcode` 返回 JSON + Base64。本项目在后端做了代理，可直接当图片用：

| 方式 | 说明 |
|------|------|
| **管理页** | 「小红书对话同步」→「刷新登录二维码」，页面内显示 PNG。 |
| **管理接口** | `GET /api/v1/admin/xhs-dialogues/login-qrcode`，响应 `image/png`，请求头需带 `X-Nickname: <管理员昵称>`。 |
| **浏览器书签（可选）** | 在 `.env` 设置 **`XHS_PUBLIC_QR_TOKEN`** 为足够长的随机串，然后浏览器打开：`GET /api/v1/xhs-login/qr.png?token=<同上>` 即显示二维码。**勿对公网开放**；不配 token 时该地址返回 404。 |

## 6. 拉取逻辑说明（为何会采到无关笔记）

1. **定位博主**：用 `XHS_SEARCH_KEYWORD(s)` 调 MCP **搜索**，在结果里找卡片：先 **`userId` = `XHS_TARGET_USER_ID`**，否则再用 **严格昵称**（全名相等，或 **作者昵称包含完整** `XHS_TARGET_NICKNAME`）。  
   - 旧版曾用「作者昵称是配置名的子串」判断，会把 **「Ryan」误当成「Ryan外企口语」**，从而打开**错误主页**；已改为严格规则。  
2. **拉主页笔记**：用上面得到的 token 调 **`user_profile`**，再拉该用户全部笔记卡片。  
3. **标题过滤**：默认只保留标题中含 **`外企口语`** 的条目（`XHS_NOTE_TITLE_MUST_CONTAIN`），减少非对话类帖子入库。  
4. **详情校验**：写入前用 **`feed_detail`** 再比对笔记 **`user.userId`** 与目标一致，不一致则跳过。  
5. **逐条落库**：列表排序后**按条**拉详情；每处理完一条（含仅更新已存在笔记的 `xsec_token`）即 **commit**，中途失败也已保存前面成功的笔记与 `sync_runs` 进度字段。  
6. **首页流**：默认 **不再**用首页推荐做 token 兜底（`XHS_ALLOW_HOME_FEED_FALLBACK=false`），避免推荐里随机博主被当成目标。

若库里已有错误笔记，可在管理端 **隐藏**、**删除** 或清库后重新同步。

## 7. 手动验证流程

1. 启动已登录的 xiaohongshu-mcp。
2. 启动本后端，以管理员账号 `POST /api/v1/admin/xhs-dialogues/sync`（JSON body，见下）或在管理页点击 **一键拉取**（仅入库）。
3. 再使用 **一键 OCR**（`POST .../notes/ocr-all`）对非 `ocr_done` 笔记逐条识别，或对单条 **执行 OCR / 重试**。
4. 可删除单条笔记、**一键删除全部笔记**，或删除某条同步任务记录（任务记录仅展示/日志；删笔记会清空对话轮次）。

**`POST /api/v1/admin/xhs-dialogues/sync` 请求体**

| 字段 | 说明 |
|------|------|
| `profile_xsec_token` | 与 `target_user_id` **同时填写**时：直接调 MCP `POST /user/profile` 打开主页，**不走搜索**。token 取自用户主页 URL 的 `xsec_token=` 参数。 |
| `search_keywords` | **未填** `profile_xsec_token` 且本字段**非空**时：用手动关键词搜索拿 xsec（不再用环境变量里的搜索词）；须填 `target_user_id`。 |
| `target_user_id` | 小红书 userId（主页路径 `profile/` 后一段）。手动同步必填其一组合：`(userId + xsec)` 或 `(userId + 搜索关键词)`。 |
| `target_nickname` | 仅**搜索模式**下辅助匹配；直接 xsec 模式可空。 |
| `fetch_limit` | `null` 或不传=一次拉取全部列表；`1–100`=排序后**前 N 条**。 |
| `time_order` | `desc` 新→旧，`asc` 旧→新。 |
| `list_source` | `profile`（默认）= 先 `user_profile` 拉**主页**笔记列表（较全、较慢）；`search` = 优先仅用**关键词搜索结果**里的卡片（较快，条数常更少）。若已填 `profile_xsec_token`（无搜索 payload），后端会始终走主页。 |

**此前「关键词」来源**：未传 `search_keywords` 时由环境变量 `XHS_SEARCH_KEYWORD` 或 `XHS_SEARCH_KEYWORDS`（及默认）决定。**标题过滤**仍可能受 `XHS_NOTE_TITLE_MUST_CONTAIN` 影响（与搜索关键词无关）。

**同步任务返回值**

- `notes_list_total`：标题过滤后主页上的笔记**总条数**（可能大于本次拉取条数）。  
- `notes_fetched`：本次**拉取**的笔记条数（有 `fetch_limit` 时 = `min(limit, 总条数)`）。  
- `notes_scanned`：遍历条数，通常等于 `notes_fetched`。  
- `fetch_limit_applied`：本次「一次拉取」上限（`null` = 拉取全部列表）。  
- `notes_new`：本次拉取中**新写入库**条数；为 `0` 常表示这 N 条均已入库。（拉取不跑 OCR，需单独调用 ocr-all 或单条 retry。）

其它：`POST .../notes/purge-all` body `{"confirm": true}` 清空全部笔记；`POST .../notes/ocr-all` 批量 OCR。

## 8. MCP 报错 `context canceled` / `POST /user/profile` 500

MCP 日志里若出现 **`context canceled`**（路径 `/api/v1/user/profile`），表示该请求在处理过程中 **Context 被取消**，常见原因：

1. **HTTP 链路超时**：无头浏览器打开用户主页可能 **超过 1～2 分钟**。若 Nginx / Caddy / 云网关 / Docker 前反代对 MCP 或对本后端 **`proxy_read_timeout` 过短**（如 60s），会先断开连接，MCP 侧即表现为 `context canceled`。请对 MCP 与后端接口 **调到 ≥600s**（或关闭过短超时）再试。  
2. **本后端 → MCP**：已把 `user_profile` 的读取超时默认调到 **600s**；若仍断，优先查 **反代**。  
3. **xsec_token 失效**：过期或错误时页面可能异常、长时间转圈后失败；请从浏览器 **重新打开该用户主页** 复制最新 `xsec_token`。  
4. **MCP 未登录或 Cookie 失效**：先确认 `GET .../login/status` 或扫码登录正常。

排查：在能访问 MCP 的机器上对 `POST /api/v1/user/profile` 做一次 **curl**（带 `user_id`、`xsec_token`），看是否稳定复现及耗时。
