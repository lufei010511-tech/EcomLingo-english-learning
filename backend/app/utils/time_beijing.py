"""将存库的 naive UTC 时间格式化为北京时间字符串（展示用）。"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")
ASIA_SHANGHAI = ZoneInfo("Asia/Shanghai")


def naive_utc_to_beijing_str(dt: datetime | None, fmt: str = "%Y-%m-%d %H:%M") -> str | None:
    """
    ORM 中常见为 datetime.utcnow() 写入的「无时区」时间，按 UTC 解释再转到 Asia/Shanghai。
    若已有 tzinfo，则先归一化到 UTC 再转北京。
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt_utc = dt.replace(tzinfo=UTC)
    else:
        dt_utc = dt.astimezone(UTC)
    return dt_utc.astimezone(ASIA_SHANGHAI).strftime(fmt)
