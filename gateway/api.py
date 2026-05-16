import shutil
import uuid

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from config import settings
from engines.gpt_sovits_engine import GPTSovitsEngine
from engines.mimo_engine import MimoTTSEngine
from gateway.models_registry import ModelRegistry, VoiceModel
from gateway.schemas import (
    ErrorResponse,
    GenerateRequest,
    GenerateResponse,
    ModelListResponse,
    VoiceModelInfo,
)
from synthesizer.video_pipeline import audio_to_video, convert_audio_format

app = FastAPI(title=settings.PROJECT_NAME, version=settings.VERSION)
registry = ModelRegistry()


def init_engines() -> dict:
    engines = {}
    
    if settings.GPT_SOVITS_ENABLED:
        engines["gpt_sovits"] = GPTSovitsEngine(
            config={
                "gpt_sovits_api": settings.GPT_SOVITS_API,
                "ref_audio_path": settings.GPT_SOVITS_REF_AUDIO,
                "prompt_text": settings.GPT_SOVITS_PROMPT_TEXT,
                "prompt_lang": settings.GPT_SOVITS_PROMPT_LANG,
            }
        )
    
    if settings.MIMO_API_KEY:
        engines["mimo_tts"] = MimoTTSEngine(
            config={
                "mimo_token": settings.MIMO_API_KEY,
                "mimo_base_url": settings.MIMO_BASE_URL,
            }
        )
    return engines


engines = init_engines()


@app.on_event("startup")
async def startup():
    settings.OUTPUT_DIR.mkdir(exist_ok=True)
    static_dir = settings.BASE_DIR / "static"
    static_dir.mkdir(exist_ok=True)

    app.mount(
        "/outputs",
        StaticFiles(directory=str(settings.OUTPUT_DIR)),
        name="outputs",
    )
    app.mount(
        "/static",
        StaticFiles(directory=str(static_dir)),
        name="static",
    )

    # 注册GPT-SoVITS模型
    if "gpt_sovits" in engines:
        registry.register(VoiceModel("gpt-sovits-local", "GPT-SoVITS 本地模型", "gpt_sovits"))

    # 注册MiMo模型
    if "mimo_tts" in engines:
        registry.register(VoiceModel("mimo-v2.5-tts", "MiMo v2.5 TTS", "mimo_tts"))
        registry.register(VoiceModel("mimo-v2.5-tts-voiceclone", "MiMo v2.5 TTS VoiceClone", "mimo_tts"))
        registry.register(VoiceModel("mimo-v2.5-tts-voicedesign", "MiMo v2.5 TTS VoiceDesign", "mimo_tts"))
        registry.register(VoiceModel("mimo-v2.5-pro", "MiMo v2.5 Pro", "mimo_tts"))
        registry.register(VoiceModel("mimo-v2.5", "MiMo v2.5", "mimo_tts"))


@app.post("/api/v1/generate")
async def generate(request: GenerateRequest):
    try:
        model_info = registry.get(request.voice_model)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    engine_name = request.engine or model_info.engine
    if engine_name not in engines:
        raise HTTPException(
            status_code=400, detail=f"引擎 '{engine_name}' 未注册"
        )

    engine = engines[engine_name]

    try:
        # 根据引擎类型调用不同的参数
        if engine_name == "gpt_sovits":
            tts_result = engine.synthesize(
                request.script,
                request.voice_model,
                ref_audio=request.ref_audio,
                prompt_text=request.prompt_text,
            )
        elif engine_name == "mimo_tts" and hasattr(engine, 'synthesize') and 'voice_sample' in engine.synthesize.__code__.co_varnames:
            tts_result = engine.synthesize(request.script, request.voice_model, request.voice_sample)
        else:
            tts_result = engine.synthesize(request.script, request.voice_model)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音合成失败: {str(e)}")

    # 直接返回音频流
    if request.output_type == "audio":
        required_format = request.output_format or settings.DEFAULT_OUTPUT_AUDIO_FORMAT
        
        if required_format == "wav":
            # 直接返回WAV文件
            audio_bytes = tts_result.audio_path.read_bytes()
            tts_result.audio_path.unlink()
            return Response(
                content=audio_bytes,
                media_type="audio/wav",
                headers={"Content-Disposition": f"attachment; filename=audio.wav"}
            )
        else:
            # 转换格式后返回
            out_path = settings.OUTPUT_DIR / f"temp_{uuid.uuid4().hex}.{required_format}"
            convert_audio_format(tts_result.audio_path, out_path, required_format)
            audio_bytes = out_path.read_bytes()
            tts_result.audio_path.unlink()
            out_path.unlink()
            return Response(
                content=audio_bytes,
                media_type=f"audio/{required_format}",
                headers={"Content-Disposition": f"attachment; filename=audio.{required_format}"}
            )
    else:
        # 视频模式：保存文件并返回URL
        file_id = uuid.uuid4().hex
        required_format = request.output_format or settings.DEFAULT_OUTPUT_VIDEO_FORMAT
        out_path = settings.OUTPUT_DIR / f"{file_id}.{required_format}"
        bg_media = Path(request.background_media) if request.background_media else None
        audio_to_video(tts_result.audio_path, out_path, bg_media, required_format)

        if tts_result.audio_path.exists():
            tts_result.audio_path.unlink()

        return GenerateResponse(
            status="success",
            message="文件生成成功",
            file_url=f"/outputs/{out_path.name}",
            duration=tts_result.duration,
            format=required_format,
        )


@app.get("/api/v1/models", response_model=ModelListResponse)
async def list_models():
    return ModelListResponse(
        models=[
            VoiceModelInfo(id=m.id, name=m.name, engine=m.engine)
            for m in registry.list_models()
        ]
    )


@app.get("/api/v1/engines")
async def list_engines():
    return {"engines": list(engines.keys())}


@app.get("/")
async def root():
    html_path = settings.BASE_DIR / "static" / "index.html"
    if html_path.exists():
        return FileResponse(str(html_path))
    return {"message": "AI 配音工厂 API 服务运行中"}
