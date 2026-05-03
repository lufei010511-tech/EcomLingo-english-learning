"""通义千问 OpenAI 兼容接口公共逻辑。"""

from __future__ import annotations

import json
import re

import httpx

from app.core.config import settings


def parse_items_from_llm_content(content: str) -> list[dict]:
    content = content.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if m:
        content = m.group(1).strip()
    data = json.loads(content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("items", "sentences", "data", "list", "rows"):
            v = data.get(k)
            if isinstance(v, list):
                return v
        if len(data) == 1:
            v = next(iter(data.values()))
            if isinstance(v, list):
                return v
    return []


def qwen_chat_completion(*, system: str, user: str, temperature: float = 0.65) -> str:
    key = (settings.qwen_api_key or "").strip()
    if not key:
        raise ValueError("未配置 QWEN_API_KEY（DashScope API-Key）")

    base = settings.qwen_api_base.rstrip("/")
    url = f"{base}/chat/completions"
    payload = {
        "model": settings.qwen_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    # 连接与写入单独限时；read 用较长超时，避免批量生成时 120s 不够导致 “read operation timed out”
    read_sec = max(60.0, float(settings.qwen_http_timeout))
    timeout = httpx.Timeout(connect=30.0, read=read_sec, write=120.0, pool=30.0)

    with httpx.Client(timeout=timeout) as client:
        r = client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        body = r.json()

    return body["choices"][0]["message"]["content"]
