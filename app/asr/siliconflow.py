"""SiliconFlow ASR（OpenAI 兼容 /v1/audio/transcriptions）。

默认模型 FunAudioLLM/SenseVoiceSmall，中文识别效果好，接口与 Whisper 兼容。
配置：SILICONFLOW_API_KEY + SILICONFLOW_MODEL
文档：https://docs.siliconflow.cn/api-reference/audio/audiotranscriptions
"""
from __future__ import annotations

from pathlib import Path

import httpx

from .base import ASRClient

_BASE = "https://api.siliconflow.cn"
_TRANSCRIBE_PATH = "/v1/audio/transcriptions"


class SiliconFlowASR(ASRClient):
    name = "siliconflow"

    def __init__(
        self,
        api_key: str,
        model: str = "FunAudioLLM/SenseVoiceSmall",
        base_url: str = _BASE,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def transcribe(self, audio_path: Path) -> str:
        if not self.api_key:
            raise RuntimeError("未设置 SILICONFLOW_API_KEY")
        headers = {"Authorization": f"Bearer {self.api_key}"}
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()
        files = {"file": (audio_path.name, audio_bytes, "audio/wav")}
        data = {"model": self.model}
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(
                self.base_url + _TRANSCRIBE_PATH,
                headers=headers,
                files=files,
                data=data,
            )
        if r.status_code != 200:
            raise RuntimeError(
                f"SiliconFlow ASR 错误 {r.status_code}: {r.text[:300]}"
            )
        # 兼容 JSON {"text": ...} 与纯文本两种返回
        try:
            payload = r.json()
            text = payload.get("text")
            if isinstance(text, str) and text:
                return text
        except Exception:
            pass
        return r.text.strip()
