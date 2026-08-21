"""调用 Evil0ctal/Douyin_TikTok_Download_API 旁路服务，拿抖音视频直链。

设计：把它当作独立服务(sidecar)运行，本模块只做轻量 HTTP 客户端，
避免直接 import 其内部结构（依赖重、config.yaml 缺 TokenManager 段易崩）。
未配置 EVIL0CTAL_BASE_URL 时返回 None，由调用方回退到内置 Playwright 方案。

接口契约（已对照其源码确认）：
  GET {base}/api/douyin/web/get_aweme_id?url=...   -> {"data": "<aweme_id>"}
  GET {base}/api/douyin/web/fetch_one_video?aweme_id=...
       -> {"data": {...aweme_detail..., "video": {"play_addr": {"url_list": [...]}}}}
"""
from __future__ import annotations

import httpx


async def resolve_via_api(url: str, base_url: str, timeout: int = 20) -> str | None:
    base = base_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            # 1) 分享链接 -> aweme_id
            r1 = await c.get(f"{base}/api/douyin/web/get_aweme_id", params={"url": url})
            r1.raise_for_status()
            aweme_id = (r1.json().get("data") or "").strip()
            if not aweme_id:
                return None
            # 2) aweme_id -> 作品详情 -> 播放地址
            r2 = await c.get(
                f"{base}/api/douyin/web/fetch_one_video", params={"aweme_id": aweme_id}
            )
            r2.raise_for_status()
            data = r2.json().get("data") or {}
    except Exception as e:
        print(f"[douyin-api] 调用 Evil0ctal 失败，将回退浏览器方案: {e}")
        return None

    ad = data.get("aweme_detail") or {}
    if not ad and data.get("item_list"):
        ad = data["item_list"][0]
    v = ad.get("video") or {}
    urls = (v.get("play_addr") or {}).get("url_list", []) or (
        v.get("download_addr") or {}
    ).get("url_list", [])
    if not urls:
        return None
    # 优先选直连 CDN(去水印的 play_addr)
    pick = next((u for u in urls if "douyinvod" in u or "ixigua" in u), urls[0])
    return pick
