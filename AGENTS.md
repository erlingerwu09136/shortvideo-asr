# ShortVideo ASR — Agent Guide

## Quick Start
```bash
# 1. Setup
python -m venv venv
venv\Scripts\pip install -r requirements.txt  # Windows
cp .env.example .env

# 2. Run (mock ASR by default)
venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 3. Test
curl -X POST http://localhost:8000/transcribe -H "Content-Type: application/json" -d '{"url":"https://v.douyin.com/xxx"}'
```

## Architecture
- **Entry**: `app/main.py` — FastAPI app with 3 endpoints: `GET /`, `POST /transcribe`, `POST /transcribe/upload`
- **Pipeline**: URL → Downloader → ffmpeg → ASR → (optional) Agnes polish → response
- **Config**: `app/config.py` reads `.env` via `python-dotenv`
- **ASR providers**: `app/asr/` — `base.py` (ABC), `mock.py`, `ali.py`, `siliconflow.py`, `coli.py`
- **Downloaders**: `app/downloaders/` — `base.py` (ABC), `douyin.py`, `douyin_api.py`, `douyin_browser.py`, `tencent.py`
- **Post-processing**: `app/postprocess/agnes.py` — optional text polish via Agnes API

## Critical Config (.env)
| Variable | Required? | Notes |
|----------|-----------|-------|
| `ASR_PROVIDER` | Yes | `mock` (default), `ali`, `siliconflow`, `listenhub` |
| `DASHSCOPE_API_KEY` | Only if `ali` | Alibaba DashScope |
| `SILICONFLOW_API_KEY` | Only if `siliconflow` | SiliconFlow API |
| `AGNES_API_KEY` | Only if `polish: true` | Agnes text model |
| `EVIL0CTAL_BASE_URL` | Optional | Sidecar for lighter Douyin downloads |
| `WORK_DIR` | No | Default `/tmp/shortvideo-asr` |

## ASR Provider Selection
- **mock**: Default, returns placeholder text. Use for pipeline testing.
- **listenhub/coli**: Local offline via `coli` CLI. Free, good Chinese support. Requires `npm install -g @marswave/coli`. First run downloads ~60MB model.
- **siliconflow**: Cloud API, needs balance.
- **ali**: Alibaba DashScope, needs API key.

Provider logic in `app/main.py:63-79` — prioritizes `listenhub` > `siliconflow` > `ali` > `mock`.

## Download Mechanisms
1. **Playwright browser** (default): Launches headless Chromium, intercepts network requests to extract video URLs. Heavy but works for public Douyin videos.
2. **Evil0ctal sidecar** (optional): Run separate service on port 8080, set `EVIL0CTAL_BASE_URL`. Lighter, no browser overhead. Falls back to browser if sidecar fails.

## Known Gotchas
- **No tests exist** — repo has zero test files. Manual verification only.
- **Playwright Chromium required** for default Douyin download. Install via `playwright install --with-deps chromium`.
- **Windows paths**: `coli` CLI uses `coli.cmd` on Windows; code handles this via `create_subprocess_shell`.
- **腾讯视频号 not supported** — signing tied to WeChat environment. Use upload or direct media URL instead.
- **Temp files**: Videos/audio saved to `WORK_DIR`, cleaned after processing. Manual cleanup may be needed on crashes.
- **Agnes polish optional** — requires separate `AGNES_API_KEY`; without it, `polish: true` returns 500.

## Docker
```bash
docker build -t shortvideo-asr .
docker run -p 8000:8000 --env-file .env shortvideo-asr
```
Dockerfile includes ffmpeg, Node.js/npm (for coli), Playwright Chromium, and pre-downloaded sensevoice model.

## Development Notes
- Async throughout — all ASR/downloader methods are `async`.
- ASR clients implement `ASRClient` ABC with single method `transcribe(audio_path: Path) -> str`.
- Downloaders implement `BaseDownloader` ABC with `supports(url: str) -> bool` and `download(url: str, dest_dir: Path) -> MediaSource`.
- No linting/formatting config found — follow existing code style.
- `.gitignore` excludes `work/`, `third_party/`, `.env`, model caches.

## Adding New ASR Provider
1. Create `app/asr/new_provider.py` implementing `ASRClient`
2. Add config vars to `app/config.py`
3. Register in `app/main.py:get_asr()` function

## Adding New Downloader
1. Create `app/downloaders/new_site.py` implementing `BaseDownloader`
2. Add to `_DOWNLOADERS` list in `app/main.py`
