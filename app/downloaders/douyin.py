"""抖音分享链接下载器（v1 尽力而为版）。

注意：抖音反爬频繁变动，本实现按「常见可用路径」写，可能需要随平台调整：
  1) v.douyin.com 短链 -> 302 到 iesdouyin 分享页
  2) 从分享页 HTML / iteminfo 接口取 play_addr
  3) 若接口被 X-Bogus 签名拦截，需要补签名，或改用无头浏览器方案
     （用 Playwright 打开分享页、拦截网络里的媒体请求，见文件末尾备注）。
"""
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx

from .base import BaseDownloader, MediaSource
from ..config import settings

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.douyin.com/",
}


class DouyinDownloader(BaseDownloader):
    name = "douyin"

    def supports(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return "douyin.com" in host or "iesdouyin.com" in host or "tiktok.com" in host

    async def download(self, url: str, dest_dir: Path) -> MediaSource:
        # 优先走 Evil0ctal 旁路服务(轻量签名解析)；未配置或失败则回退浏览器
        base = settings.evil0ctal_base_url.strip()
        if base:
            from .douyin_api import resolve_via_api

            media = await resolve_via_api(url, base)
            if media:
                return media
            print("[douyin] Evil0ctal 侧车未返回地址，回退浏览器方案")

        # 适配当前抖音：纯 HTTP 路径已失效，走无头浏览器拦截详情接口
        from .douyin_browser import resolve_play_url

        return await resolve_play_url(url)

    # ---------- 内部工具(历史 HTTP 解析，已弃用，保留仅供参考) ----------

    def _extract_aweme_id(self, url: str, html: str) -> str | None:
        m = re.search(r"(?:video|note)/(\d+)", url)
        if m:
            return m.group(1)
        for pat in [r"itemId\"?\s*[:=]\s*\"?(\d+)", r"awemeId\"?\s*[:=]\s*\"?(\d+)"]:
            m = re.search(pat, html)
            if m:
                return m.group(1)
        return None

    async def _try_iteminfo(self, aweme_id: str) -> str | None:
        api = f"https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={aweme_id}"
        try:
            async with httpx.AsyncClient(headers=_HEADERS, timeout=20) as client:
                r = await client.get(api)
                data = r.json()
                urls = data["item_list"][0]["video"]["play_addr"]["url_list"]
                return urls[0] if urls else None
        except Exception:
            return None

    def _extract_play_url(self, html: str) -> str | None:
        html = html.replace("\\u002f", "/").replace("\\/", "/")
        for pat in [
            r"playAddr\"?\s*:\s*\"(https[^\"]+)\"",
            r"play_url\"?\s*:\s*\"(https[^\"]+)\"",
            r"\"(https://[^\"]+\.mp4[^\"]*)\"",
        ]:
            m = re.search(pat, html)
            if m:
                return m.group(1)
        return None


# ---------- 无头浏览器方案（需要安装 playwright）----------
#
# from playwright.async_api import async_playwright
#
# async def download_via_browser(url: str, dest_dir: Path) -> Path:
#     async with async_playwright() as p:
#         browser = await p.chromium.launch(headless=True)
#         page = await browser.new_page()
#         captured = []
#         page.on("response", lambda r: captured.append(r.url)
#                 if ".mp4" in r.url or "play" in r.url else None)
#         await page.goto(url)
#         await page.wait_for_timeout(3000)
#         media_url = next((u for u in captured if u.endswith(".mp4")), None)
#         # ... 下载 media_url 到 dest_dir ...
#         await browser.close()
#         return dest
