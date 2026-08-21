"""短视频语音提取 API。

支持：
  - POST /transcribe        {url: 抖音分享链接 / 媒体直链}
  - POST /transcribe/upload 上传本地视频/音频文件
  - GET  /                 简单网页表单（方便随时调用）

流程：下载媒体 -> ffmpeg 抽 16k 单声道音轨 -> 云 ASR -> 返回文本
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel

from .config import settings
from .audio import extract_audio, has_ffmpeg
from .downloaders.douyin import DouyinDownloader
from .downloaders.tencent import TencentDownloader
from .asr.base import ASRClient
from .asr.mock import MockASR
from .asr.ali import AliyunASR
from .asr.siliconflow import SiliconFlowASR
from .asr.coli import ColiASR

app = FastAPI(title="ShortVideo ASR", version="0.1.0")

_DOWNLOADERS = [DouyinDownloader(), TencentDownloader()]


def _base_name(media) -> str:
    return media.stem if isinstance(media, Path) else "douyin"


def _cleanup(media, audio):
    if isinstance(media, Path):
        try:
            media.unlink()
        except OSError:
            pass
    try:
        audio.unlink()
    except OSError:
        pass


async def _maybe_polish(raw_text: str, polish: bool) -> str:
    """按需调用 Agnes 文本模型做润色/要点摘要。"""
    if not polish:
        return raw_text
    if not settings.agnes_api_key:
        raise HTTPException(500, "启用润色需设置 AGNES_API_KEY")
    from .postprocess.agnes import polish as agnes_polish
    try:
        return await agnes_polish(raw_text, settings.agnes_api_key, settings.agnes_model)
    except Exception as e:
        raise HTTPException(502, f"Agnes 后处理失败：{type(e).__name__}: {e}")


def get_asr(provider: str | None = None) -> ASRClient:
    provider = (provider or settings.asr_provider).lower()
    if provider == "listenhub" or provider == "coli":
        return ColiASR(settings.coli_model, settings.coli_cli)
    if provider == "siliconflow":
        if not settings.siliconflow_api_key:
            raise HTTPException(500, "ASR_PROVIDER=siliconflow 但未设置 SILICONFLOW_API_KEY")
        return SiliconFlowASR(
            settings.siliconflow_api_key,
            settings.siliconflow_model,
            settings.siliconflow_base_url,
        )
    if provider == "ali":
        if not settings.dashscope_api_key:
            raise HTTPException(500, "ASR_PROVIDER=ali 但未设置 DASHSCOPE_API_KEY")
        return AliyunASR(settings.dashscope_api_key, settings.asr_model)
    return MockASR()


class TranscribeReq(BaseModel):
    url: str
    provider: str | None = None
    polish: bool = False


@app.get("/")
async def index():
    return HTML_FORM


@app.post("/transcribe")
async def transcribe(req: TranscribeReq):
    if not has_ffmpeg():
        raise HTTPException(500, "服务器未安装 ffmpeg")

    work = Path(settings.work_dir)
    work.mkdir(parents=True, exist_ok=True)

    dl = next((d for d in _DOWNLOADERS if d.supports(req.url)), None)
    if dl is None:
        raise HTTPException(400, "不支持的链接（目前支持抖音；视频号暂不支持，可改传直链或文件）")
    try:
        media = await dl.download(req.url, work)
    except NotImplementedError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"下载失败：{e}")

    audio = await asyncio.to_thread(
        extract_audio, media, work / (_base_name(media) + ".wav")
    )
    raw_text = await get_asr(req.provider).transcribe(audio)
    text = await _maybe_polish(raw_text, req.polish)

    _cleanup(media, audio)
    return {"text": text, "raw_text": raw_text, "source": req.url}


@app.post("/transcribe/upload")
async def upload(file: UploadFile = File(...), polish: bool = False):
    if not has_ffmpeg():
        raise HTTPException(500, "服务器未安装 ffmpeg")

    work = Path(settings.work_dir)
    work.mkdir(parents=True, exist_ok=True)

    media = work / file.filename
    with open(media, "wb") as f:
        f.write(await file.read())

    audio = await asyncio.to_thread(
        extract_audio, media, work / (_base_name(media) + ".wav")
    )
    raw_text = await get_asr().transcribe(audio)
    text = await _maybe_polish(raw_text, polish)

    _cleanup(media, audio)
    return {"text": text, "raw_text": raw_text, "source": file.filename}


HTML_FORM = """<html><head><meta charset="utf-8"><title>短视频语音提取</title>
<style>body{font-family:system-ui;max-width:640px;margin:40px auto;padding:0 16px}
textarea{width:100%;height:80px}button{margin-top:8px;padding:8px 16px}
pre{background:#f4f4f4;padding:12px;white-space:pre-wrap;border-radius:6px}</style></head>
<body><h2>短视频语音提取</h2>
<textarea id="url" placeholder="粘贴抖音分享链接或媒体直链"></textarea><br>
<label><input type="checkbox" id="polish"> 润色口语 + 要点摘要</label><br>
<button onclick="run()">提取文本</button>
<pre id="out"></pre>
<script>
async function run(){
  const u=document.getElementById('url').value.trim();
  const r=await fetch('/transcribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:u, polish:document.getElementById('polish').checked})});
  const j=await r.json();
  document.getElementById('out').textContent = r.ok ? j.text : ('错误: '+JSON.stringify(j));
}
</script></body></html>"""
