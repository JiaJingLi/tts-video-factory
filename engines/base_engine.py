from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel


class TTSResult(BaseModel):
    audio_path: Path
    duration: float
    sample_rate: int = 22050


class BaseTTSEngine(ABC):
    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def synthesize(self, text: str, voice_model: str) -> TTSResult:
        pass

    def get_audio_duration(self, audio_path: Path) -> tuple[float, int]:
        import wave

        with wave.open(str(audio_path), "rb") as wf:
            duration = wf.getnframes() / wf.getframerate()
            sample_rate = wf.getframerate()
        return duration, sample_rate
