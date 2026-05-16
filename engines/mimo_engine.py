import base64
import requests

from pathlib import Path

from engines.base_engine import BaseTTSEngine, TTSResult


class MimoTTSEngine(BaseTTSEngine):
    def __init__(self, config: dict):
        super().__init__(config)
        self.api_key = config["mimo_token"]
        self.base_url = config.get(
            "mimo_base_url", "https://token-plan-cn.xiaomimimo.com/v1"
        )

    def synthesize(self, text: str, voice_model: str, voice_sample: str = None) -> TTSResult:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        if voice_model == "mimo-v2.5-tts-voiceclone" and voice_sample:
            # VoiceClone模式：需要提供音频样本
            payload = {
                "model": voice_model,
                "messages": [
                    {"role": "user", "content": text},
                    {"role": "assistant", "content": ""},
                ],
                "stream": False,
                "audio": {
                    "voice": voice_sample  # DataURL格式
                }
            }
        else:
            # 标准TTS模式
            payload = {
                "model": voice_model,
                "messages": [
                    {"role": "user", "content": text},
                    {"role": "assistant", "content": ""},
                ],
                "stream": False,
                "voice": "alloy"
            }

        resp = requests.post(
            f"{self.base_url}/chat/completions", json=payload, headers=headers
        )
        resp.raise_for_status()

        result = resp.json()
        audio_data = result["choices"][0]["message"]["audio"]["data"]
        audio_bytes = base64.b64decode(audio_data)

        out_path = Path("outputs") / f"temp_{voice_model}_mimo.wav"
        out_path.write_bytes(audio_bytes)

        duration, sample_rate = self.get_audio_duration(out_path)
        return TTSResult(
            audio_path=out_path, duration=duration, sample_rate=sample_rate
        )
