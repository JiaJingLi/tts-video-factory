🎬 AI 配音工厂 · 技术开发文档

版本：v1.0
目标：从文字脚本到配音/视频的一站式本地部署系统，支持在线/离线声音引擎热切换，输出可选音频或视频格式。
1. 项目概述

本项目构建一个本地运行的 API 服务，对外提供统一接口：

    输入：文字脚本 + 声音模型选择 + 输出格式要求

    处理：调度在线（如 MiMo‑TTS）或离线（如 GPT‑SoVITS）引擎生成配音，可选合成视频

    输出：直接返回可下载的音频文件（WAV / MP3 / AAC / OGG / FLAC）或视频文件（MP4 / AVI / MOV / MKV）

最终服务可完全离线运行（当离线模型已训练并部署时），且支持随时切换不同作者的声音模型。
2. 系统架构
text

┌─────────────┐      HTTP POST       ┌─────────────────┐
│  客户端/前端 │ ─────────────────────> │   API 网关 (FastAPI)  │
└─────────────┘                      └──────┬──────────┘
                                            │
                          ┌─────────────────┼─────────────────┐
                          │                 │                 │
                    ┌─────▼──────┐  ┌──────▼──────┐   ┌─────▼──────┐
                    │ 声音模型注册表│  │  引擎适配器  │   │  视频合成器  │
                    │ (Registry)  │  │ (Adapters) │   │(Synthesizer)│
                    └────────────┘  └──┬───┬───┬──┘   └─────┬──────┘
                                       │   │   │           │
                              ┌────────┘   │   └──────┐    │
                              ▼            ▼          ▼    ▼
                        ┌─────────┐ ┌──────────┐ ┌─────────┐ ┌─────────┐
                        │MiMo API │ │GPT‑SoVITS│ │其他引擎...│ │ FFmpeg  │
                        └─────────┘ └──────────┘ └─────────┘ └─────────┘

    API 网关：接收请求，验证参数，协调各模块

    声音模型注册表：管理所有可用声音模型（本地/云端声纹）

    引擎适配器：封装不同 TTS 引擎的调用，输出统一的 AudioClip 对象

    视频合成器：将音频与默认/自定义画面合成为指定格式视频

3. 输出文件格式支持

系统支持可选输出音频或视频，并允许指定具体编码格式。
输出类型	支持的格式（扩展名）	默认格式	说明
纯音频	wav, mp3, aac, ogg, flac	mp3	无画面输出，仅返回配音文件
视频	mp4, avi, mov, mkv	mp4	可配合背景图/视频素材合成

用户通过在请求中设置 output_type 和 output_format 即可自由选择。
4. API 接口设计
4.1. 生成配音/视频

端点：POST /api/v1/generate

请求头：
text

Content-Type: application/json

请求体 JSON：
json

{
  "script": "欢迎收看今天的节目，我是AI配音员...",
  "voice_model": "my_voice_v1",
  "engine": "gpt_sovits",
  "output_type": "video",
  "output_format": "mp4",
  "background_media": "path/to/background.jpg",   // 可选，视频合成素材
  "subtitle": false                                // 是否嵌入字幕
}

参数说明：
参数	类型	必需	说明
script	string	是	待合成的文字脚本
voice_model	string	是	预注册的声音模型 ID
engine	string	否	指定引擎（gpt_sovits/mimo_tts/...），不填则使用默认引擎
output_type	string	否	audio（仅音频）或 video（视频），默认 audio
output_format	string	否	文件格式，默认根据 output_type 取 mp3 或 mp4
background_media	string	否	视频合成时的背景图片/视频路径（仅 video 时有效）
subtitle	bool	否	是否生成并嵌入字幕文件，默认 false

成功响应（HTTP 200）：
json

{
  "status": "success",
  "message": "文件生成成功",
  "file_url": "/outputs/video_20260510_143022.mp4",
  "duration": 12.5,
  "format": "mp4"
}

错误响应（HTTP 400/500）：
json

{
  "status": "error",
  "message": "引擎 'unknown_engine' 未注册"
}

4.2. 获取生成文件

端点：GET /outputs/{filename}
直接返回静态文件。
4.3. 列出可用声音模型

端点：GET /api/v1/models

响应：
json

{
  "models": [
    {
      "id": "my_voice_v1",
      "name": "我的声音V1",
      "engine": "gpt_sovits",
      "sample_url": "/samples/my_voice_v1.wav"
    },
    {
      "id": "author_x",
      "name": "作者X的声线",
      "engine": "mimo_tts"
    }
  ]
}

5. 项目目录结构
text

tts-video-factory/
├── gateway/
│   ├── __init__.py
│   ├── api.py                # FastAPI 主应用
│   ├── models_registry.py    # 声音模型注册与管理
│   └── schemas.py            # Pydantic 请求/响应模型
├── engines/
│   ├── __init__.py
│   ├── base_engine.py        # 引擎抽象基类
│   ├── gpt_sovits_engine.py  # 本地 GPT‑SoVITS 引擎
│   └── mimo_engine.py        # MiMo 云端引擎
├── synthesizer/
│   ├── __init__.py
│   └── video_pipeline.py     # 视频合成工具函数
├── outputs/                  # 生成文件存储目录
├── config.py                 # 全局配置（模型路径、API 密钥等）
├── requirements.txt
├── Dockerfile
└── README.md

6. 核心模块实现示例
6.1. 引擎抽象基类（engines/base_engine.py）
python

from abc import ABC, abstractmethod
from pydantic import BaseModel
from pathlib import Path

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

6.2. 本地 GPT‑SoVITS 引擎适配器（示例）
python

import requests
from engines.base_engine import BaseTTSEngine, TTSResult

class GPTSovitsEngine(BaseTTSEngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.api_base = config.get("gpt_sovits_api", "http://127.0.0.1:8001")

    def synthesize(self, text: str, voice_model: str) -> TTSResult:
        # 假设 GPT‑SoVITS 暴露了本地 API
        resp = requests.post(f"{self.api_base}/tts", json={
            "text": text,
            "model_id": voice_model
        })
        resp.raise_for_status()
        audio_bytes = resp.content
        # 保存为临时文件
        out_path = Path("outputs") / f"temp_{voice_model}.wav"
        out_path.write_bytes(audio_bytes)
        # 获取音频时长（可用 wave 模块或 ffprobe）
        import wave
        with wave.open(str(out_path), 'rb') as wf:
            duration = wf.getnframes() / wf.getframerate()
            sr = wf.getframerate()
        return TTSResult(audio_path=out_path, duration=duration, sample_rate=sr)

6.3. MiMo 云端引擎适配器（示例）
python

from engines.base_engine import BaseTTSEngine, TTSResult

class MimoTTSEngine(BaseTTSEngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.api_key = config["mimo_token"]
        self.base_url = "https://api.xiaomimimo.com/v1/tts"

    def synthesize(self, text: str, voice_model: str) -> TTSResult:
        import requests
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": "MiMo-V2.5-TTS-VoiceClone",
            "input": text,
            "voice": voice_model,
            "response_format": "wav"
        }
        resp = requests.post(self.base_url, json=payload, headers=headers)
        resp.raise_for_status()
        # MiMo 返回的 JSON 可能包含临时下载链接或 base64
        json_data = resp.json()
        audio_url = json_data["audio_url"]
        audio_bytes = requests.get(audio_url).content
        out_path = Path("outputs") / f"temp_{voice_model}_mimo.wav"
        out_path.write_bytes(audio_bytes)
        # 简单估算时长（建议用 ffprobe 准确获取）
        duration = len(audio_bytes) / 44100.0
        return TTSResult(audio_path=out_path, duration=duration, sample_rate=44100)

6.4. 声音模型注册表（gateway/models_registry.py）
python

from typing import Dict, Optional

class VoiceModel:
    def __init__(self, model_id: str, name: str, engine: str, config: Optional[dict] = None):
        self.id = model_id
        self.name = name
        self.engine = engine
        self.config = config or {}

class ModelRegistry:
    def __init__(self):
        self._models: Dict[str, VoiceModel] = {}

    def register(self, model: VoiceModel):
        self._models[model.id] = model

    def get(self, model_id: str) -> VoiceModel:
        if model_id not in self._models:
            raise ValueError(f"模型 {model_id} 未注册")
        return self._models[model_id]

    def list_models(self):
        return list(self._models.values())

6.5. 视频合成模块（synthesizer/video_pipeline.py）
python

from pathlib import Path
from moviepy.editor import *
import ffmpeg

def audio_to_video(
    audio_path: Path,
    output_path: Path,
    background_media: Path | None = None,
    output_format: str = "mp4"
):
    """
    合成视频文件，支持指定输出格式。
    """
    # 加载音频
    audio_clip = AudioFileClip(str(audio_path))

    if background_media is None:
        # 使用纯黑色背景
        video_clip = ColorClip(size=(1920, 1080), color=(0,0,0), duration=audio_clip.duration)
    else:
        if background_media.suffix.lower() in ['.jpg','.jpeg','.png']:
            video_clip = ImageClip(str(background_media), duration=audio_clip.duration)
        else:
            video_clip = VideoFileClip(str(background_media)).subclip(0, audio_clip.duration)

    video_clip = video_clip.set_audio(audio_clip)

    # MoviePy 写入文件时，根据扩展名自动选择编码器
    video_clip.write_videofile(
        str(output_path),
        codec='libx264' if output_format == 'mp4' else 'mpeg4',
        audio_codec='aac',
        fps=24
    )
    return output_path

def convert_audio_format(input_path: Path, output_path: Path, output_format: str):
    """
    使用 ffmpeg 将音频转换为指定格式。
    """
    stream = ffmpeg.input(str(input_path))
    stream = ffmpeg.output(stream, str(output_path), format=output_format)
    ffmpeg.run(stream, overwrite_output=True)
    return output_path

6.6. API 网关主逻辑（gateway/api.py）
python

from fastapi import FastAPI, HTTPException
from gateway.schemas import GenerateRequest, GenerateResponse
from gateway.models_registry import ModelRegistry, VoiceModel
from engines.gpt_sovits_engine import GPTSovitsEngine
from engines.mimo_engine import MimoTTSEngine
from synthesizer.video_pipeline import audio_to_video, convert_audio_format
from pathlib import Path
import uuid

app = FastAPI(title="AI 配音工厂")
registry = ModelRegistry()

# 初始化引擎实例
engines = {
    "gpt_sovits": GPTSovitsEngine(config={"gpt_sovits_api": "http://127.0.0.1:8001"}),
    "mimo_tts": MimoTTSEngine(config={"mimo_token": "your_token_here"})
}

# 注册示例模型
registry.register(VoiceModel("my_voice_v1", "我的声音V1", "gpt_sovits"))
registry.register(VoiceModel("author_x", "作者X", "mimo_tts"))

@app.post("/api/v1/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    # 1. 获取声模信息
    try:
        model_info = registry.get(request.voice_model)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # 2. 选择引擎（默认使用模型绑定的引擎，可被请求覆盖）
    engine_name = request.engine or model_info.engine
    if engine_name not in engines:
        raise HTTPException(status_code=400, detail=f"引擎 {engine_name} 未支持")

    engine = engines[engine_name]

    # 3. 生成原始音频
    tts_result = engine.synthesize(request.script, request.voice_model)

    # 4. 根据 output_type 处理输出
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)

    if request.output_type == "audio":
        # 转换到目标音频格式（如果不一致）
        required_format = request.output_format or "mp3"
        out_path = out_dir / f"{uuid.uuid4().hex}.{required_format}"
        if required_format != "wav":
            convert_audio_format(tts_result.audio_path, out_path, required_format)
        else:
            # 直接重命名
            import shutil
            shutil.move(tts_result.audio_path, out_path)
    else:  # video
        required_format = request.output_format or "mp4"
        out_path = out_dir / f"{uuid.uuid4().hex}.{required_format}"
        bg_media = Path(request.background_media) if request.background_media else None
        audio_to_video(tts_result.audio_path, out_path, bg_media, required_format)

    return GenerateResponse(
        status="success",
        message="文件生成成功",
        file_url=f"/outputs/{out_path.name}",
        duration=tts_result.duration,
        format=required_format
    )

# 静态文件挂载
from fastapi.staticfiles import StaticFiles
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

# 模型列表端点
@app.get("/api/v1/models")
async def list_models():
    return {"models": [{"id": m.id, "name": m.name, "engine": m.engine} for m in registry.list_models()]}

7. 部署与运行
7.1. 环境依赖（requirements.txt）
text

fastapi
uvicorn[standard]
moviepy
ffmpeg-python
requests
pydantic
python-multipart

7.2. 启动离线 TTS 引擎（以 GPT‑SoVITS 为例）

    下载 GPT‑SoVITS 项目并训练/获取你的声纹模型包

    启动 API 服务（通常在独立端口 8001）

bash

cd GPT-SoVITS
python api_v2.py --port 8001

7.3. 启动 AI 配音工厂
bash

cd tts-video-factory
uvicorn gateway.api:app --host 0.0.0.0 --port 8000

7.4. Docker 一键部署（可选）
dockerfile

FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN apt-get update && apt-get install -y ffmpeg
CMD ["uvicorn", "gateway.api:app", "--host", "0.0.0.0", "--port", "8000"]

构建与运行：
bash

docker build -t tts-video-factory .
docker run -p 8000:8000 -v $(pwd)/outputs:/app/outputs tts-video-factory

8. 扩展指南

    添加新引擎：在 engines/ 下新建一个类，继承 BaseTTSEngine，然后在 api.py 的 engines 字典中注册即可。

    新增输出格式：在 convert_audio_format / audio_to_video 函数中增加 FFmpeg 参数映射即可支持更多编码。

    字幕嵌入：可在视频合成时使用 MoviePy 的 TextClip 生成字幕并合成。

9. 注意事项

    离线引擎训练：若使用 GPT‑SoVITS，需要提前录制 1–2 小时高质量语音进行微调。详细教程参考官方仓库。

    性能：CPU 推理时音频生成速度约为 0.2–0.5 实时，8G 内存即可流畅运行。

    文件管理：产出目录 outputs/ 需定期清理，避免磁盘占满。

通过本套文档，你可以完整实现可选择输出音频/视频、灵活切换在线/离线声音引擎的一站式本地 AI 配音系统。