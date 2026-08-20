from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass
class LlmHealth:
    provider: str
    model: str
    reachable: bool
    latency_ms: int | None
    detail: str | None = None


@runtime_checkable
class LLMProvider(Protocol):
    name: str
    model: str

    async def complete_structured(
        self,
        *,
        purpose: str,
        messages: list[dict[str, Any]],
        schema: dict[str, Any],
        temperature: float,
    ) -> dict[str, Any]:
        """Return a JSON object conforming to schema (best-effort)."""

    async def healthcheck(self) -> LlmHealth:
        """Probe provider reachability for /v1/health/llm."""
