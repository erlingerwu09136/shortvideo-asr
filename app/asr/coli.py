"""ListenHub 离线 ASR：调用本地 coli CLI（@marswave/coli），无需 API Key、完全离线。

安装：npm install -g @marswave/coli
      首次运行会自动下载 ~60MB 模型到 ~/.coli/models/（之后离线复用）
命令：coli asr -j --model sensevoice <file>  -> JSON {text, lang, emotion, event, duration}
说明：AI 润色是 Agent 侧后处理（本项目的 Agnes polish 负责），这里只取原始 text。
"""
from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

from .base import ASRClient


class ColiASR(ASRClient):
    name = "listenhub"

    def __init__(self, model: str = "sensevoice", cli: str = "coli"):
        self.model = model
        self.cli = cli

    async def transcribe(self, audio_path: Path) -> str:
        if shutil.which(self.cli) is None:
            raise RuntimeError(
                "未找到 coli CLI，请先安装：npm install -g @marswave/coli"
            )
        # Windows 上 npm 全局 bin 是 coli.cmd，必须用 shell 才能执行
        cmd = f'{self.cli} asr -j --model {self.model} "{audio_path}"'
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(
                f"coli asr 失败({proc.returncode}): {err.decode(errors='ignore')[:300]}"
            )
        raw = out.decode(errors="ignore").strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            # 个别版本可能直接打印纯文本
            return raw
        text = data.get("text")
        if isinstance(text, str) and text:
            return text
        # 兜底：尝试其它常见字段
        return data.get("transcript") or raw
