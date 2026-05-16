import requests
import os

from pathlib import Path
from typing import Optional

from engines.base_engine import BaseTTSEngine, TTSResult


class GPTSovitsEngine(BaseTTSEngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.api_base = config.get("gpt_sovits_api", "http://127.0.0.1:9880")
        self.ref_audio_path = config.get("ref_audio_path")
        self.prompt_text = config.get("prompt_text") or "叫我李老师或者老李都无所谓"
        self.prompt_lang = config.get("prompt_lang", "zh")
        
        # 如果没有指定参考音频，自动查找一个合适的
        if not self.ref_audio_path:
            self.ref_audio_path = self._find_ref_audio()
    
    def _find_ref_audio(self):
        """自动查找一个3-10秒的参考音频"""
        slicer_dir = "G:/GPT-SoVITS/output/my_voice/slicer_opt"
        if not os.path.exists(slicer_dir):
            return None
        
        import wave
        for f in os.listdir(slicer_dir):
            filepath = os.path.join(slicer_dir, f)
            try:
                with wave.open(filepath, 'rb') as wf:
                    duration = wf.getnframes() / wf.getframerate()
                    if 3 <= duration <= 10:
                        return filepath
            except:
                pass
        return None

    def synthesize(
        self,
        text: str,
        voice_model: str,
        ref_audio: Optional[str] = None,
        prompt_text: Optional[str] = None,
        speed_factor: float = 1.0,
        temperature: float = 1.0,
        seed: int = -1,
    ) -> TTSResult:
        # 构建请求体
        payload = {
            "text": text,
            "text_lang": "zh",
            "ref_audio_path": ref_audio or self.ref_audio_path,
            "prompt_text": prompt_text or self.prompt_text,
            "prompt_lang": self.prompt_lang,
            "speed_factor": speed_factor,
            "temperature": temperature,
            "seed": seed,
        }

        # 调用GPT-SoVITS API
        resp = requests.post(
            f"{self.api_base}/tts",
            json=payload,
            timeout=600,  # CPU模式需要更长超时
        )
        resp.raise_for_status()

        # 保存音频文件
        out_path = Path("outputs") / f"temp_{voice_model}_gptsovits.wav"
        out_path.write_bytes(resp.content)

        duration, sample_rate = self.get_audio_duration(out_path)
        return TTSResult(
            audio_path=out_path, duration=duration, sample_rate=sample_rate
        )
