from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.core.errors import AiParseFailedError, LlmUnavailableError
from app.llm.base import LlmHealth

# Compact field checklist — full JSON Schema is too slow for small local models.
_FORMAT_HINT = (
    "只输出一个 JSON 对象，字段："
    "intent(expense|income|unknown), amount(number|null), currency(CNY), "
    "bucket(daily_food|entertainment|shopping|education|savings|null), "
    "account(wechat|alipay|bank|cash|null), merchant, note, occurred_at(ISO-8601), "
    "confidence(0-1), needs_clarification(bool), clarify_question, raw_text_echo。"
)


class OllamaProvider:
    name = "ollama"

    def __init__(self, *, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _client(self, *, timeout: float) -> httpx.AsyncClient:
        # Bypass system HTTP(S)_PROXY so localhost Ollama is not hijacked.
        return httpx.AsyncClient(timeout=timeout, trust_env=False)

    async def healthcheck(self) -> LlmHealth:
        started = time.perf_counter()
        try:
            async with self._client(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
            latency_ms = int((time.perf_counter() - started) * 1000)
            return LlmHealth(
                provider=self.name,
                model=self.model,
                reachable=True,
                latency_ms=latency_ms,
            )
        except Exception as exc:  # noqa: BLE001 — surface as health detail
            latency_ms = int((time.perf_counter() - started) * 1000)
            return LlmHealth(
                provider=self.name,
                model=self.model,
                reachable=False,
                latency_ms=latency_ms,
                detail=str(exc),
            )

    async def complete_structured(
        self,
        *,
        purpose: str,
        messages: list[dict[str, Any]],
        schema: dict[str, Any],
        temperature: float,
    ) -> dict[str, Any]:
        # Use format=json (not full JSON Schema): Schema constrained decoding is
        # too slow for WeChat's ~60s request limit on small local models.
        augmented = list(messages)
        augmented.append(
            {
                "role": "system",
                "content": f"purpose={purpose}. {_FORMAT_HINT}",
            }
        )
        payload = {
            "model": self.model,
            "messages": augmented,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": temperature,
                "num_predict": 280,
            },
        }
        try:
            async with self._client(timeout=50.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LlmUnavailableError(f"Ollama request failed: {exc}") from exc

        content = (
            data.get("message", {}).get("content")
            if isinstance(data, dict)
            else None
        )
        if not content or not isinstance(content, str):
            raise AiParseFailedError("Ollama returned empty content")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise AiParseFailedError(
                f"Ollama returned non-JSON content for {purpose}"
            ) from exc
        if not isinstance(parsed, dict):
            raise AiParseFailedError("Ollama JSON root must be an object")
        return parsed
