# ShortVideo ASR

把短视频（抖音等）里的「人声」提取成文字的 Web 服务。
流程：下载媒体 → ffmpeg 抽 16k 单声道音轨 → 云 ASR → 返回文本。

## 接口
- `POST /transcribe`  —— 请求体 `{"url": "抖音分享链接 或 媒体直链"}`，返回 `{"text": "..."}`
- `POST /transcribe/upload` —— 上传本地视频/音频文件（multipart）
- `GET /`  —— 简单网页表单，浏览器里直接粘贴链接用

## 本地运行
```bash
python -m venv venv
venv\Scripts\pip install -r requirements.txt      # Windows
# 或: venv/bin/pip install -r requirements.txt      # Linux/Mac
cp .env.example .env                                # 默认 ASR_PROVIDER=mock，先跑通流水线
venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# 浏览器打开 http://localhost:8000
```

## 配置 .env
| 变量 | 说明 |
|------|------|
| ASR_PROVIDER | `mock`（默认，仅测试）或 `ali` 或 `siliconflow` 或 `listenhub`(本地 coli, 免费离线) |
| DASHSCOPE_API_KEY | 阿里百炼密钥，provider=ali 时必填 |
| ASR_MODEL | 默认 `paraformer-8k-zh` |
| SILICONFLOW_API_KEY | SiliconFlow 密钥，provider=siliconflow 时必填 |
| SILICONFLOW_MODEL | 默认 `FunAudioLLM/SenseVoiceSmall` |
| COLI_MODEL | ListenHub 离线 ASR 模型，默认 `sensevoice`（中英日韩粤）；`whisper-tiny.en` 仅英文 |
| WORK_DIR | 临时文件目录，默认 `/tmp/shortvideo-asr` |

推荐用 `ASR_PROVIDER=listenhub`（本地 `coli` CLI，免费、完全离线、中文效果好，需先 `npm install -g @marswave/coli`，首次会自动下载 ~60MB 模型）；也可用 `siliconflow`（需 SiliconFlow 余额）或 `ali`（需 DashScope Key）。

## Docker
```bash
docker build -t shortvideo-asr .
docker run -p 8000:8000 --env-file .env shortvideo-asr
```

## 后处理：Agnes 文本模型润色/摘要（可选）
ASR 出稿后，可调用 Agnes 文本模型（`agnes-2.5-pro` 等）做「口语润色 + 要点提炼」：
- `POST /transcribe` 请求体加 `"polish": true`；或网页表单勾选「润色口语 + 要点摘要」。
- 响应返回 `{"text": <润色后>, "raw_text": <ASR原始稿>, "source": ...}`。
- 需配置 `AGNES_API_KEY`（见 `.env.example`）。未配置时带 `polish:true` 会返回 500 提示。
- 核心提取仍由 ASR 完成，Agnes 只做稿子加工。

- **默认（无需额外服务）**：内置 Playwright 无头浏览器，加载分享页 → 拦截 `aweme/v1/web/aweme/detail` → 取 `play_addr` 签名地址 → ffmpeg 直连抽音轨。公开视频免登录，已实测可用；代价是每次请求起一个 Chromium。
- **轻量模式（可选）**：把 [Evil0ctal/Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) 当旁路服务(sidecar)跑起来，在 `.env` 填 `EVIL0CTAL_BASE_URL=http://127.0.0.1:8080`，本服务会优先调它的 `/api/douyin/web/...` 做轻量签名解析（不再起 Chromium）；调用失败自动回退浏览器。
  - 启动该侧车：`cd third_party/Douyin_TikTok_Download_API && pip install -r requirements.txt && uvicorn app.main:app --port 8080`
  - 仅做客户端对接，不 import 其内部（其 config 缺 TokenManager 段、依赖重，直接 import 易崩）。

## 已知限制（v1，已实测）
- **腾讯视频号**：暂不支持自动下载（签名绑定微信环境）。已知 `putyy/res-downloader`、`krillinai/KrillinAI` 支持视频号（均 via 抓包/MITM），列为后续攻关线索，参考其实现。请暂用：
  ① 上传本地文件 `POST /transcribe/upload`；② 传可直接访问的媒体直链。
- 服务器必须安装 `ffmpeg`（Docker 镜像已含）；浏览器方案另需 **Playwright Chromium**（已写入 `requirements.txt` 与 Dockerfile）。
