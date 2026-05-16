from enum import Enum
from typing import Optional

from pydantic import BaseModel


class OutputType(str, Enum):
    AUDIO = "audio"
    VIDEO = "video"


class AudioFormat(str, Enum):
    WAV = "wav"
    MP3 = "mp3"
    AAC = "aac"
    OGG = "ogg"
    FLAC = "flac"


class VideoFormat(str, Enum):
    MP4 = "mp4"
    AVI = "avi"
    MOV = "mov"
    MKV = "mkv"


class GenerateRequest(BaseModel):
    script: str
    voice_model: str
    engine: Optional[str] = None
    output_type: OutputType = OutputType.AUDIO
    output_format: Optional[str] = None
    background_media: Optional[str] = None
    subtitle: bool = False
    voice_sample: Optional[str] = None  # DataURL格式的音频样本，用于MiMo voiceclone
    ref_audio: Optional[str] = None  # 参考音频路径，用于GPT-SoVITS
    prompt_text: Optional[str] = None  # 参考音频对应的文字，用于GPT-SoVITS


class GenerateResponse(BaseModel):
    status: str
    message: str
    file_url: str
    duration: float
    format: str


class VoiceModelInfo(BaseModel):
    id: str
    name: str
    engine: str
    sample_url: Optional[str] = None


class ModelListResponse(BaseModel):
    models: list[VoiceModelInfo]


class ErrorResponse(BaseModel):
    status: str = "error"
    message: str
