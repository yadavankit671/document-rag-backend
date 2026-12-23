from __future__ import annotations

import json
from typing import Any

from google import genai

from app.config import get_settings


class GeminiClient:
    def __init__(self, client: Any | None = None):
        settings = get_settings()
        self.model = settings.gemini_model
        self.client = client or (genai.Client(api_key=settings.gemini_api_key) if settings.gemini_api_key else None)

    def generate(self, prompt: str, json_mode: bool = False) -> str | dict[str, Any]:
        if self.client is None:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        config = {"response_mime_type": "application/json"} if json_mode else None
        response = self.client.models.generate_content(model=self.model, contents=prompt, config=config)
        text = response.text
        return json.loads(text) if json_mode else text
