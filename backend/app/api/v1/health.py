from datetime import datetime, timezone

from fastapi import APIRouter

from app.llm.factory import get_provider

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "time": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }


@router.get("/health/llm")
async def health_llm() -> dict:
    provider = get_provider()
    result = await provider.healthcheck()
    body: dict = {
        "provider": result.provider,
        "model": result.model,
        "reachable": result.reachable,
        "latency_ms": result.latency_ms,
    }
    if result.detail:
        body["detail"] = result.detail
    return body
