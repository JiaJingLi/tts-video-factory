from typing import Dict, Optional


class VoiceModel:
    def __init__(
        self,
        model_id: str,
        name: str,
        engine: str,
        config: Optional[dict] = None,
    ):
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

    def list_models(self) -> list[VoiceModel]:
        return list(self._models.values())
