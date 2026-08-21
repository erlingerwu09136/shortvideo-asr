FROM python:3.11-slim

# 系统依赖：ffmpeg(抽音轨) + node/npm(coli CLI 离线 ASR)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg nodejs npm \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ListenHub 离线 ASR: coli CLI (npm 全局安装)
RUN npm install -g @marswave/coli

# 预下载 sensevoice 模型到 /root/.coli/models，避免首请求时联网等待
# （Linux 下 tar 正常；这里用 python tarfile 解压以确保路径处理一致）
RUN mkdir -p /root/.coli/models \
    && curl -sL "https://files.colaos.ai/coli/models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2" \
       -o /root/.coli/models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2 \
    && python3 -c "import tarfile; p='/root/.coli/models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2'; tarfile.open(p).extractall('/root/.coli/models')" \
    && rm -f /root/.coli/models/*.tar.bz2

COPY . .

# 抖音下载依赖无头浏览器（若只用 Evil0ctal 旁路 / 上传文件，可删掉此行缩小镜像）
RUN playwright install --with-deps chromium

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
