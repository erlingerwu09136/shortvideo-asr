"""阿里百炼(DashScope) Paraformer 语音识别。

配置：DASHSCOPE_API_KEY + ASR_MODEL(默认 paraformer-8k-zh)
说明：SDK 为同步阻塞，这里用 asyncio.to_thread 包一层避免卡事件循环。
注意：DashScope 接口随 SDK 版本可能微调，若返回结构解析异常，请按
当前 dashscope 文档调整 _extract_text。
"""
import asyncio
from pathlib import Path

from .base import ASRClient


class AliyunASR(ASRClient):
    name = "ali"

    def __init__(self, api_key: str, model: str = "paraformer-8k-zh"):
        self.api_key = api_key
        self.model = model

    async def transcribe(self, audio_path: Path) -> str:
        return await asyncio.to_thread(self._transcribe_sync, audio_path)

    def _transcribe_sync(self, audio_path: Path) -> str:
        try:
            import dashscope
            from dashscope.audio.asr import Transcription
        except ImportError as e:
            raise RuntimeError("未安装 dashscope，请 pip install dashscope") from e

        dashscope.api_key = self.api_key
        result = Transcription.call(
            model=self.model,
            file_urls=[str(audio_path)],
            language="zh",
        )
        if getattr(result, "status_code", None) != 200:
            raise RuntimeError(
                f"DashScope 错误 {getattr(result, 'status_code', '?')}: "
                f"{getattr(result, 'message', '')}"
            )
        return self._extract_text(result)

    def _extract_text(self, result) -> str:
        try:
            output = getattr(result, "output", None)
            if output is None:
                return str(result)
            results = getattr(output, "results", None)
            if results:
                parts = [getattr(r, "transcription", "") for r in results]
                return "\n".join(p for p in parts if p)
            if isinstance(output, dict):
                return (
                    output.get("transcription")
                    or output.get("text")
                    or str(output)
                )
        except Exception:
            pass
        return str(result)
