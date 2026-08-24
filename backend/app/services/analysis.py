from __future__ import annotations

import asyncio
import json
import sqlite3

from pydantic import ValidationError

from app.core.config import get_settings
from app.llm.factory import get_provider
from app.llm.prompts.schemas import SYSTEM_PROMPT, monthly_analysis_schema_for
from app.schemas.common import MonthlyBudgetAnalysisModel
from app.services.aggregation import (
    aggregate_monthly_stats,
    cache_get,
    cache_save,
    recommend_allocations,
    template_monthly_analysis,
)
from app.services.ai import _llm_structured
from app.services.bucket_catalog import active_bucket_codes

# WeChat request budget ~60s; local Ollama structured analysis often exceeds it.
_OLLAMA_ANALYSIS_TIMEOUT_S = 40.0


def _ensure_recommendations(analysis: dict, stats: dict) -> dict:
    if not analysis.get("recommended_allocations"):
        analysis = {**analysis, "recommended_allocations": recommend_allocations(stats)}
    return analysis


async def get_monthly_analysis(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
    refresh: bool = False,
    skip_llm: bool = False,
) -> dict:
    stats = aggregate_monthly_stats(db, user_id=user_id, month=month)
    has_income = stats["income_total"] > 0

    if not has_income:
        return {
            "month": month,
            "stats": stats,
            "analysis": None,
            "empty_state": "no_income",
            "meta": {"from_cache": False, "provider": None, "model": None, "generated_at": None},
        }

    if not refresh:
        cached = cache_get(db, user_id=user_id, month=month)
        if cached is not None:
            analysis = cached["analysis"]
            if analysis:
                analysis = _ensure_recommendations(analysis, cached["stats"])
            return {
                "month": month,
                "stats": cached["stats"],
                "analysis": analysis,
                "meta": {
                    "from_cache": True,
                    "provider": cached["provider"],
                    "model": cached["model"],
                    "generated_at": cached["generated_at"],
                },
            }

    analysis: dict | None = None
    provider = get_provider()
    provider_name = provider.name
    model_name = provider.model
    # Local Ollama is too slow for WeChat; serve template narrative by default.
    effective_skip = skip_llm or get_settings().llm_provider == "ollama"

    if effective_skip:
        analysis = template_monthly_analysis(stats)
        provider_name = "template"
        model_name = "rule"
    else:
        codes = active_bucket_codes(db)
        schema = monthly_analysis_schema_for(codes)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "根据下列月度统计写分析文案；禁止修改任何数字；"
                    "恰好 3 条 actions，priority 为 1,2,3；"
                    "recommended_allocations 的 pct 合计须为 100，"
                    "并基于各仓消费占比给出下月分仓建议。\n"
                    + json.dumps(stats, ensure_ascii=False)
                ),
            },
        ]
        try:
            raw = await asyncio.wait_for(
                _llm_structured(
                    db,
                    user_id=user_id,
                    purpose="monthly_analysis",
                    messages=messages,
                    schema=schema,
                    temperature=0.4,
                    attempts=1,
                ),
                timeout=_OLLAMA_ANALYSIS_TIMEOUT_S,
            )
            analysis = MonthlyBudgetAnalysisModel.model_validate(raw).model_dump()
            analysis = _ensure_recommendations(analysis, stats)
        except (ValidationError, TimeoutError, Exception):  # noqa: BLE001
            analysis = template_monthly_analysis(stats)
            provider_name = "template"
            model_name = "rule"

    generated_at = cache_save(
        db,
        user_id=user_id,
        month=month,
        stats=stats,
        analysis=analysis,
        provider=provider_name,
        model=model_name,
    )

    return {
        "month": month,
        "stats": stats,
        "analysis": analysis,
        "meta": {
            "from_cache": False,
            "provider": provider_name,
            "model": model_name,
            "generated_at": generated_at,
        },
    }
