from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.core.errors import AiParseFailedError, LlmUnavailableError
from app.llm.base import LlmHealth


class DashScopeProvider:
    """OpenAI-compatible DashScope endpoint (Qwen Turbo)."""

    name = "dashscope"

    def __init__(self, *, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise LlmUnavailableError("DASHSCOPE_API_KEY is not configured")
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def healthcheck(self) -> LlmHealth:
        started = time.perf_counter()
        if not self.api_key:
            return LlmHealth(
                provider=self.name,
                model=self.model,
                reachable=False,
                latency_ms=0,
                detail="DASHSCOPE_API_KEY is not configured",
            )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Lightweight probe: models list if available, else tiny chat
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers=self._headers(),
                )
                if resp.status_code >= 400:
                    # Some tenants disable /models; treat 401/403 as configured-but-auth
                    latency_ms = int((time.perf_counter() - started) * 1000)
                    reachable = resp.status_code not in (401, 403)
                    return LlmHealth(
                        provider=self.name,
                        model=self.model,
                        reachable=reachable,
                        latency_ms=latency_ms,
                        detail=f"HTTP {resp.status_code}",
                    )
            latency_ms = int((time.perf_counter() - started) * 1000)
            return LlmHealth(
                provider=self.name,
                model=self.model,
                reachable=True,
                latency_ms=latency_ms,
            )
        except Exception as exc:  # noqa: BLE001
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
        schema_hint = json.dumps(schema, ensure_ascii=False)
        augmented = list(messages)
        augmented.append(
            {
                "role": "system",
                "content": (
                    f"Output a single JSON object matching this schema "
                    f"for purpose={purpose}:\n{schema_hint}"
                ),
            }
        )
        payload = {
            "model": self.model,
            "messages": augmented,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise LlmUnavailableError(f"DashScope request failed: {exc}") from exc

        try:
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise AiParseFailedError(
                f"DashScope returned invalid JSON for {purpose}"
            ) from exc
        if not isinstance(parsed, dict):
            raise AiParseFailedError("DashScope JSON root must be an object")
        return parsed
