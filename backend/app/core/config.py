from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Crossborder PM English API"
    debug: bool = True
    database_url: str = "sqlite:///./crossborder_english.db"
    redis_url: str = "redis://localhost:6379/0"
    api_prefix: str = "/api/v1"
    cors_origins: str = "*"

    # 管理员昵称，逗号分隔；仅这些昵称可访问 /admin/*（无管理员邮箱时按昵称匹配 username）
    admin_nicknames: str = "admin"
    # 管理员邮箱（逗号分隔，小写匹配）；非空时优先于昵称判断管理员
    admin_emails: str = ""

    # JWT（邮箱登录后签发；生产务必设置强随机 JWT_SECRET）
    jwt_secret: str = ""
    jwt_expire_hours: int = 168  # 7 天；可用环境变量 JWT_EXPIRE_HOURS

    # 发信（验证码）；不配 SMTP 时仅在 DEBUG 下打日志，不实际发送
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True
    # True 时使用 SMTP_SSL（如网易 163 的 465 端口）；与 smtp_use_tls 二选一即可
    smtp_use_ssl: bool = False
    # 登录后可选学习场景（逗号分隔），用户需选 1～3 个；管理员通过环境变量调整文案/顺序
    learning_scene_options: str = "产品经理,跨境电商,职场沟通"
    # 可选：JSON 覆盖「学习场景 → 词库 category / 句子匹配子串」，见 learning_scene_filters 默认结构
    learning_scene_filter_map_json: str = ""
    # 通义千问 DashScope：https://bailian.console.aliyun.com （API-Key 仅环境变量，勿提交仓库）
    qwen_api_key: str = ""
    qwen_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_model: str = "qwen-plus"
    # 调用千问「读响应」超时（秒）；批量生成句子较慢，Docker/跨境网络建议 300～600
    qwen_http_timeout: float = 300.0

    # 小红书 MCP（xpzouying/xiaohongshu-mcp）HTTP API，默认本机 18060
    xhs_mcp_base_url: str = "http://127.0.0.1:18060"
    xhs_target_user_id: str = "706600671"
    xhs_search_keyword: str = "Ryan外企口语"
    # 逗号/中文逗号/|/换行 分隔多个搜索词，优先按顺序尝试（空则只用 xhs_search_keyword）
    xhs_search_keywords: str = ""
    # 与 noteCard.user.nickname 模糊匹配；解决「小红书号」与接口 userId 不一致时无法命中
    xhs_target_nickname: str = "Ryan外企口语"
    # 可选：搜索筛选 search_scope，如 已关注（需 MCP 账号已关注该博主）
    xhs_search_filter_scope: str = ""
    # 为 True 时在搜索失败后用首页推荐流兜底（易误采其他博主，默认关闭）
    xhs_allow_home_feed_fallback: bool = False
    # 只入库标题含以下任一词的笔记（逗号分隔，不区分大小写）；空=不限制。默认筛「外企口语」对话帖
    xhs_note_title_must_contain: str = "外企口语"
    # 非空时：GET /api/v1/xhs-login/qr.png?token=<此值> 直接返回登录二维码 PNG（勿暴露在公网）
    xhs_public_qr_token: str = ""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8")


settings = Settings()
