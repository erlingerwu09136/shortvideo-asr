"""Playwright 无头浏览器方案（抖音当前可用路径）。

为什么是它：抖音分享页是 JS 风控外壳，纯 HTTP 拿不到视频地址。
但浏览器加载页面时会自己带上签名去请求「视频详情接口」
(aweme/v1/web/aweme/detail)，我们在网络层拦下这个响应，
从 `aweme_detail.video.play_addr.url_list` 取出真实播放地址(签名 CDN URL)，
再交给 ffmpeg 直接拉流抽音轨。

已实测：公开视频无需登录 Cookie 即可拿到地址。
"""
import asyncio
import json
from pathlib import Path

from .base import MediaSource

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

_DETAIL_MARK = "aweme/v1/web/aweme/detail"


async def resolve_play_url(url: str, timeout: int = 40) -> str:
    """返回抖音视频的真实播放地址（直连 CDN 的签名 URL）。"""
    from playwright.async_api import async_playwright

    captured: dict = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-gpu",
                  "--disable-blink-features=AutomationControlled"],
        )
        ctx = await browser.new_context(
            user_agent=_UA,
            viewport={"width": 1280, "height": 800},
            locale="zh-CN",
        )
        page = await ctx.new_page()

        async def on_response(response):
            if _DETAIL_MARK in response.url and "body" not in captured:
                try:
                    captured["body"] = await response.body()
                except Exception:
                    pass

        page.on("response", on_response)

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
        except Exception as e:
            print(f"[douyin-browser] goto warning: {e}")

        waited = 0
        while "body" not in captured and waited < timeout:
            await asyncio.sleep(1)
            waited += 1

        await browser.close()

    if "body" not in captured:
        raise RuntimeError(
            "未能捕获抖音视频详情接口（可能被风控，建议提供登录 Cookie）"
        )

    j = json.loads(captured["body"])
    ad = j.get("aweme_detail") or {}
    if not ad:  # 兜底某些返回结构
        items = j.get("item_list") or []
        ad = items[0] if items else {}

    v = ad.get("video") or {}
    urls = (v.get("play_addr") or {}).get("url_list", [])
    if not urls:
        raise RuntimeError("详情接口未返回播放地址（视频可能已下架/仅粉丝可见）")

    # 优先选直连 CDN(douyinvod/ixigua)，避开 www.douyin.com/aweme/v1/play 中转
    pick = next((u for u in urls if "douyinvod" in u or "ixigua" in u), urls[0])
    return pick
