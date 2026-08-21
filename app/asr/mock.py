"""测试用 Mock ASR：不调真实接口，仅确认流水线跑通。"""
from pathlib import Path

from .base import ASRClient


class MockASR(ASRClient):
    name = "mock"

    async def transcribe(self, audio_path: Path) -> str:
        return (
            f"[MOCK] 已成功抽出音轨：{audio_path.name}\n"
            f"（当前为测试模式，未配置真实 ASR。\n"
            f"请设置 ASR_PROVIDER=ali 与 DASHSCOPE_API_KEY 启用阿里 Paraformer。）"
        )
