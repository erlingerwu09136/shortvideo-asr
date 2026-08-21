"""ASR 客户端抽象基类。"""
from abc import ABC, abstractmethod
from pathlib import Path


class ASRClient(ABC):
    name: str = "base"

    @abstractmethod
    async def transcribe(self, audio_path: Path) -> str:
        """把音轨文件转成文字，返回字符串。"""
