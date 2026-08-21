"""下载器抽象基类。"""
from abc import ABC, abstractmethod
from pathlib import Path

# 下载结果：本地文件路径，或可被 ffmpeg 直接读取的媒体 URL(字符串)
MediaSource = str | Path


class BaseDownloader(ABC):
    name: str = "base"

    @abstractmethod
    def supports(self, url: str) -> bool:
        """该下载器能否处理这个 url。"""

    @abstractmethod
    async def download(self, url: str, dest_dir: Path) -> MediaSource:
        """解析并返回媒体源（本地文件 或 直连 URL）。"""
