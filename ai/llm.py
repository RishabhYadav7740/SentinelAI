"""Small Gemini REST adapter. HTTPX avoids a platform-specific gRPC runtime."""

import os
import re
import time
from types import SimpleNamespace
import httpx
from dotenv import load_dotenv
from backend.config import ROOT

load_dotenv(ROOT / ".env")


def configured():
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


class GeminiModel:
    def __init__(self, schema=None):
        self.schema = schema
        self.name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if not re.fullmatch(r"gemini-[a-zA-Z0-9.-]+", self.name):
            raise ValueError("Invalid Gemini model identifier")

    def with_structured_output(self, schema):
        return GeminiModel(schema)

    def invoke(self, prompt):
        config = {"temperature": 0, "maxOutputTokens": 1200}
        if self.schema:
            config.update(
                responseMimeType="application/json",
                responseJsonSchema=self.schema.model_json_schema(),
            )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": config,
        }
        start = time.perf_counter()
        with httpx.Client(timeout=35) as client:
            for attempt in range(2):
                response = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{self.name}:generateContent",
                    headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                    json=payload,
                )
                if response.status_code not in (429, 500, 502, 503, 504) or attempt == 1:
                    break
                time.sleep(1)
            if response.status_code != 200:
                raise RuntimeError(f"Gemini request failed with HTTP {response.status_code}")
        data = response.json()
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts if not part.get("thought", False))
        if not text:
            raise RuntimeError("Gemini returned no answer")
        self.usage = dict(
            seconds=round(time.perf_counter() - start, 3), tokens=data.get("usageMetadata", {})
        )
        if self.schema:
            return self.schema.model_validate_json(text)
        return SimpleNamespace(content=text, usage=self.usage)


def model():
    if not configured():
        raise ValueError("Gemini API key is missing")
    return GeminiModel()
