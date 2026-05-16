import os
from pathlib import Path
from typing import Optional


class Settings:
    PROJECT_NAME: str = "AI 配音工厂"
    VERSION: str = "1.0.0"

    BASE_DIR: Path = Path(__file__).parent
    OUTPUT_DIR: Path = BASE_DIR / "outputs"
    SAMPLES_DIR: Path = BASE_DIR / "samples"

    # GPT-SoVITS 配置
    GPT_SOVITS_API: str = os.getenv("GPT_SOVITS_API", "http://127.0.0.1:9880")
    GPT_SOVITS_ENABLED: bool = True
    GPT_SOVITS_REF_AUDIO: Optional[str] = os.getenv("GPT_SOVITS_REF_AUDIO", None)
    GPT_SOVITS_PROMPT_TEXT: Optional[str] = os.getenv("GPT_SOVITS_PROMPT_TEXT", None)
    GPT_SOVITS_PROMPT_LANG: str = "zh"

    # MiMo 配置 —— 请在 .env 文件或环境变量中设置 MIMO_API_KEY
    MIMO_API_KEY: Optional[str] = os.getenv("MIMO_API_KEY", None)
    MIMO_BASE_URL: str = os.getenv("MIMO_BASE_URL", "https://token-plan-cn.xiaomimimo.com/v1")

    DEFAULT_OUTPUT_AUDIO_FORMAT: str = "mp3"
    DEFAULT_OUTPUT_VIDEO_FORMAT: str = "mp4"
    DEFAULT_VIDEO_FPS: int = 24
    DEFAULT_VIDEO_RESOLUTION: tuple = (1920, 1080)

    def __init__(self):
        self.OUTPUT_DIR.mkdir(exist_ok=True)
        self.SAMPLES_DIR.mkdir(exist_ok=True)


settings = Settings()
