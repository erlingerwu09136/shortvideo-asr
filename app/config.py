"""配置：从环境变量 / .env 读取。"""
import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))

    # 临时文件(下载的视频 / 抽出的音轨)存放目录
    work_dir: str = os.getenv("WORK_DIR", "/tmp/shortvideo-asr")

    # ASR 提供商: mock | ali
    asr_provider: str = os.getenv("ASR_PROVIDER", "mock").lower()

    # 阿里百炼(DashScope)
    dashscope_api_key: str = os.getenv("DASHSCOPE_API_KEY", "")
    asr_model: str = os.getenv("ASR_MODEL", "paraformer-8k-zh")

    # SiliconFlow ASR (OpenAI 兼容 /v1/audio/transcriptions)
    siliconflow_api_key: str = os.getenv("SILICONFLOW_API_KEY", "")
    siliconflow_model: str = os.getenv("SILICONFLOW_MODEL", "FunAudioLLM/SenseVoiceSmall")
    siliconflow_base_url: str = os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn")

    # ListenHub 离线 ASR (本地 coli CLI, @marswave/coli, 无需 Key)
    coli_model: str = os.getenv("COLI_MODEL", "sensevoice")
    coli_cli: str = os.getenv("COLI_CLI", "coli")

    # 可选：Evil0ctal/Douyin_TikTok_Download_API 旁路服务地址。
    # 配置后优先用它做轻量签名解析；为空则用内置 Playwright 浏览器方案。
    evil0ctal_base_url: str = os.getenv("EVIL0CTAL_BASE_URL", "")

    # 可选：Agnes 文本模型后处理(润色口语/摘要)
    agnes_api_key: str = (
        os.getenv("AGNES_API_KEY")
        or os.getenv("AGNES_API_TOKEN")
        or os.getenv("APIHUB_AGNES_API_KEY", "")
    )
    agnes_model: str = os.getenv("AGNES_MODEL", "agnes-2.5-flash")


settings = Settings()
