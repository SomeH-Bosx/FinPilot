from __future__ import annotations

import json
import sqlite3

from pydantic import ValidationError

from app.llm.factory import get_provider
from app.llm.prompts.schemas import MONTHLY_BUDGET_ANALYSIS_SCHEMA, SYSTEM_PROMPT
from app.schemas.common import MonthlyBudgetAnalysisModel
from app.services.aggregation import (
    aggregate_monthly_stats,
    cache_get,
    cache_save,
    template_monthly_analysis,
)
from app.services.ai import _llm_structured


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
            return {
                "month": month,
                "stats": cached["stats"],
                "analysis": cached["analysis"],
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

    if skip_llm:
        analysis = template_monthly_analysis(stats)
    else:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "根据下列月度统计写分析文案；禁止修改任何数字；"
                    "恰好 3 条 actions，priority 为 1,2,3。\n"
                    + json.dumps(stats, ensure_ascii=False)
                ),
            },
        ]
        try:
            raw = await _llm_structured(
                db,
                user_id=user_id,
                purpose="monthly_analysis",
                messages=messages,
                schema=MONTHLY_BUDGET_ANALYSIS_SCHEMA,
                temperature=0.4,
            )
            analysis = MonthlyBudgetAnalysisModel.model_validate(raw).model_dump()
        except (ValidationError, Exception):  # noqa: BLE001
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
