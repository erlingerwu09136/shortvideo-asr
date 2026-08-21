"""调用 Agnes 文本模型，对 ASR 原始稿做「润色口语 + 提炼要点」后处理。

接口契约（已对照 agnes-ai-generation skill 确认）：
  POST https://apihub.agnes-ai.com/v1/chat/completions
  Authorization: Bearer <API_KEY>
  body: {"model": "...", "messages": [{"role":"system",...},{"role":"user","content":...}]}
  resp: data["choices"][0]["message"]["content"]
"""
from __future__ import annotations

import os

import httpx

_BASE = "https://apihub.agnes-ai.com"
_TEXT_PATH = "/v1/chat/completions"

_SYSTEM = (
    "你是一个中文语音稿整理助手。下面是语音识别(ASR)得到的原始文字，"
    "可能含口语词、重复、错别字、缺少标点。请：\n"
    "1) 修正错别字与标点，润色成通顺的书面语，保留原意与关键信息，不编造；\n"
    "2) 在正文之后用「要点」列出 3-5 条核心内容。\n"
    "只输出整理后的正文与要点，不要多余解释。"
)


def _resolve_key() -> str:
    for n in ("AGNES_API_KEY", "AGNES_API_TOKEN", "APIHUB_AGNES_API_KEY"):
        v = os.getenv(n, "")
        if v:
            return v
    raise RuntimeError("未设置 AGNES_API_KEY / AGNES_API_TOKEN / APIHUB_AGNES_API_KEY")


async def polish(transcript: str, api_key: str | None = None, model: str = "agnes-2.5-pro") -> str:
    key = api_key or _resolve_key()
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": transcript},
        ],
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(_BASE + _TEXT_PATH, json=payload, headers=headers)
        r.raise_for_status()
        data = r.json()
    return data["choices"][0]["message"]["content"].strip()
