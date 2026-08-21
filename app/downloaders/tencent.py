"""腾讯短视频（视频号）下载器占位。

视频号的分享链接签名绑定微信环境，服务器端难以直接下载，
本版本显式返回"暂不支持"，引导用户改用「上传文件」或「媒体直链」。
后续攻关可在此接入无头浏览器 + 微信环境模拟（高难度）。
"""
from pathlib import Path
from urllib.parse import urlparse

from .base import BaseDownloader


class TencentDownloader(BaseDownloader):
    name = "tencent"

    def supports(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return "weixin.qq.com" in host or "channels" in host or (
            "qq.com" in host and "video" in url.lower()
        )

    async def download(self, url: str, dest_dir: Path) -> Path:
        raise NotImplementedError(
            "腾讯视频号链接暂不支持自动下载（签名绑定微信环境）。\n"
            "请改用：① 上传本地文件 POST /transcribe/upload；"
            "或 ② 传可直接访问的媒体直链。"
        )
