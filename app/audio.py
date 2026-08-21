"""ffmpeg 抽音轨：视频 -> 16k 单声道 wav（云 ASR 常用格式）。"""
import shutil
import subprocess
from pathlib import Path

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def extract_audio(source: str | Path, out_path: Path, sample_rate: int = 16000) -> Path:
    """把视频(本地路径或直连 URL)转成单声道 wav，返回 out_path。

    -vn 去掉画面；-ac 1 单声道；-ar 16000 采样率；-f wav 容器。
    带上 Referer/UA 以提高抖音 CDN 直连成功率。
    """
    cmd = [
        "ffmpeg", "-y",
        "-referer", "https://www.douyin.com/",
        "-user_agent", _UA,
        "-i", str(source),
        "-vn", "-ac", "1", "-ar", str(sample_rate), "-f", "wav",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg 抽音轨失败: {proc.stderr[-500:]}")
    return out_path
