from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from typing import Any

from pydantic import ValidationError

from app.core.config import get_settings
from app.core.errors import AiParseFailedError, LlmUnavailableError
from app.core.money import cents_to_yuan, yuan_to_cents
from app.core.timeutil import default_reference_now, month_from_occurred
from app.llm.factory import get_provider
from app.llm.prompts.schemas import (
    SPEND_APPROVAL_SCHEMA,
    SYSTEM_PROMPT,
    expense_extract_schema_for,
)
from app.schemas.common import ExpenseExtractModel, SpendApprovalModel
from app.services.approval import (
    decide_approval,
    template_reason,
    template_suggestion,
)
from app.services.bucket_catalog import (
    build_bucket_hint,
    keyword_map,
    list_bucket_catalog,
)
from app.services.buckets import remaining_before_cents_for
from app.services.heuristic_parse import heuristic_parse_expense
from app.services.llm_log import log_llm_call
from app.services.time_resolve import merge_occurred_at

# WeChat wx.request hard-caps around 60s; keep LLM under that with margin.
_OLLAMA_PARSE_TIMEOUT_S = 45.0


def _normalize_extract(
    model: ExpenseExtractModel,
    *,
    raw_text: str,
) -> ExpenseExtractModel:
    data = model.model_dump()
    data["raw_text_echo"] = raw_text
    if data["intent"] == "expense" and (
        data.get("amount") is None or data.get("bucket") is None
    ):
        data["needs_clarification"] = True
        if not data.get("clarify_question"):
            if data.get("amount") is None:
                data["clarify_question"] = "这笔消费大概花了多少元？"
            else:
                data["clarify_question"] = "应记入哪个预算仓？"
    return ExpenseExtractModel.model_validate(data)


def _extract_usable(model: ExpenseExtractModel) -> bool:
    if model.intent == "income":
        return model.amount is not None
    if model.intent != "expense":
        return False
    return model.amount is not None and model.bucket is not None


def _apply_occurred_at(
    extract: ExpenseExtractModel,
    *,
    text: str,
    reference_now: str,
) -> ExpenseExtractModel:
    if extract.intent != "expense":
        return extract
    merged = merge_occurred_at(text, extract.occurred_at, reference_now)
    if merged == extract.occurred_at:
        return extract
    data = extract.model_dump()
    data["occurred_at"] = merged
    return ExpenseExtractModel.model_validate(data)


async def _llm_structured(
    db: sqlite3.Connection,
    *,
    user_id: int | None,
    purpose: str,
    messages: list[dict[str, Any]],
    schema: dict,
    temperature: float,
    attempts: int = 2,
) -> dict[str, Any]:
    provider = get_provider()
    started = time.perf_counter()
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            result = await provider.complete_structured(
                purpose=purpose,
                messages=messages,
                schema=schema,
                temperature=temperature,
            )
            latency_ms = int((time.perf_counter() - started) * 1000)
            log_llm_call(
                db,
                user_id=user_id,
                provider=provider.name,
                model=provider.model,
                purpose=purpose,
                latency_ms=latency_ms,
                ok=True,
            )
            return result
        except (LlmUnavailableError, AiParseFailedError, ValidationError) as exc:
            last_error = exc
            continue
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue

    latency_ms = int((time.perf_counter() - started) * 1000)
    log_llm_call(
        db,
        user_id=user_id,
        provider=provider.name,
        model=provider.model,
        purpose=purpose,
        latency_ms=latency_ms,
        ok=False,
        error=str(last_error) if last_error else "unknown",
    )
    raise AiParseFailedError(str(last_error) if last_error else "LLM failed")


async def parse_expense(
    db: sqlite3.Connection,
    *,
    user_id: int,
    text: str,
    reference_now: str | None = None,
    use_heuristic_only: bool = False,
) -> dict[str, Any]:
    ref = reference_now or default_reference_now()
    kw_map = keyword_map(db)
    labels = [b["label"] for b in list_bucket_catalog(db)]
    heuristic = _normalize_extract(
        heuristic_parse_expense(
            text,
            reference_now=ref,
            keyword_map=kw_map,
            bucket_labels=labels,
        ),
        raw_text=text,
    )
    extract: ExpenseExtractModel | None = None
    source = "heuristic"

    if not use_heuristic_only:
        hint = build_bucket_hint(db)
        schema = expense_extract_schema_for(list(kw_map.keys()))
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT + hint},
            {
                "role": "user",
                "content": f"reference_now: {ref}\nuser_text: {text}",
            },
        ]
        provider_name = get_settings().llm_provider
        attempts = 1 if provider_name == "ollama" else 2
        try:
            coro = _llm_structured(
                db,
                user_id=user_id,
                purpose="parse_expense",
                messages=messages,
                schema=schema,
                temperature=0.1,
                attempts=attempts,
            )
            if provider_name == "ollama":
                raw = await asyncio.wait_for(coro, timeout=_OLLAMA_PARSE_TIMEOUT_S)
            else:
                raw = await coro
            extract = _normalize_extract(
                ExpenseExtractModel.model_validate(raw),
                raw_text=text,
            )
            source = "llm"
            # Small local models often return null amount/bucket; prefer usable heuristic.
            if not _extract_usable(extract) and _extract_usable(heuristic):
                extract = heuristic
                source = "heuristic_fallback"
        except Exception:  # noqa: BLE001 — fallback
            extract = None

    if extract is None:
        extract = heuristic
        source = "heuristic"

    extract = _apply_occurred_at(extract, text=text, reference_now=ref)

    if extract.intent == "income":
        return {
            "route": "income",
            "message": "检测到收入表述，请前往零基分仓",
            "hint_amount": extract.amount,
            "parse_source": source,
        }

    bucket_labels = {
        r["code"]: r["name_zh"]
        for r in db.execute("SELECT code, name_zh FROM budget_buckets")
    }
    account_labels = {
        r["code"]: r["name_zh"]
        for r in db.execute("SELECT code, name_zh FROM accounts")
    }
    return {
        "route": "expense",
        "parse": {
            "amount": extract.amount,
            "currency": extract.currency,
            "bucket": extract.bucket,
            "account": extract.account,
            "merchant": extract.merchant,
            "note": extract.note,
            "occurred_at": extract.occurred_at,
            "confidence": extract.confidence,
            "needs_clarification": extract.needs_clarification,
            "clarify_question": extract.clarify_question,
            "raw_text": extract.raw_text_echo,
        },
        "display": {
            "bucket_label": (
                bucket_labels.get(extract.bucket) if extract.bucket else None
            ),
            "account_label": (
                account_labels.get(extract.account) if extract.account else None
            ),
            "occurred_at_label": extract.occurred_at,
        },
        "parse_source": source,
    }


async def approve_spend(
    db: sqlite3.Connection,
    *,
    user_id: int,
    amount: float,
    bucket: str,
    occurred_at: str,
    merchant: str | None = None,
    note: str | None = None,
    skip_llm: bool = False,
) -> dict[str, Any]:
    amount_cents = yuan_to_cents(amount)
    limit_cents, spent_cents, remaining_before = remaining_before_cents_for(
        db,
        user_id=user_id,
        bucket=bucket,
        occurred_at=occurred_at,
    )
    decision = decide_approval(
        amount_cents=amount_cents,
        remaining_before_cents=remaining_before,
        bucket=bucket,
    )
    remaining_after = remaining_before - amount_cents
    bucket_label = db.execute(
        "SELECT name_zh FROM budget_buckets WHERE code = ?",
        (bucket,),
    ).fetchone()
    label = bucket_label["name_zh"] if bucket_label else bucket

    ctx = {
        "status": decision.status,
        "bucket": bucket,
        "amount": amount,
        "limit": cents_to_yuan(limit_cents),
        "spent": cents_to_yuan(spent_cents),
        "remaining_before": cents_to_yuan(remaining_before),
        "remaining_after_if_posted": cents_to_yuan(remaining_after),
        "merchant": merchant,
        "note": note,
    }

    reason = template_reason(
        status=decision.status,
        bucket_label=label,
        amount_yuan=amount,
        remaining_before_yuan=ctx["remaining_before"],
        remaining_after_yuan=ctx["remaining_after_if_posted"],
    )
    suggestion = template_suggestion(status=decision.status, bucket=bucket)

    if not skip_llm:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "根据下列已确定的审批上下文写 reason/suggestion；"
                    "echo_status 必须原样回显 status；禁止改数字。\n"
                    + json.dumps(ctx, ensure_ascii=False)
                ),
            },
        ]
        try:
            raw = await _llm_structured(
                db,
                user_id=user_id,
                purpose="spend_approval",
                messages=messages,
                schema=SPEND_APPROVAL_SCHEMA,
                temperature=0.2,
            )
            model = SpendApprovalModel.model_validate(raw)
            if model.echo_status == decision.status:
                reason = model.reason
                suggestion = model.suggestion
        except Exception:  # noqa: BLE001 — template fallback
            pass

    return {
        "status": decision.status,
        "bucket": bucket,
        "bucket_label": label,
        "limit": ctx["limit"],
        "spent": ctx["spent"],
        "remaining_before": ctx["remaining_before"],
        "remaining_after_if_posted": ctx["remaining_after_if_posted"],
        "reason": reason,
        "suggestion": suggestion,
        "rule_version": decision.rule_version,
        "month": month_from_occurred(occurred_at),
    }


async def parse_and_approve(
    db: sqlite3.Connection,
    *,
    user_id: int,
    text: str,
    reference_now: str | None = None,
    use_heuristic_only: bool = False,
) -> dict[str, Any]:
    parsed = await parse_expense(
        db,
        user_id=user_id,
        text=text,
        reference_now=reference_now,
        use_heuristic_only=use_heuristic_only,
    )
    if parsed.get("route") != "expense":
        return parsed
    p = parsed["parse"]
    if p.get("needs_clarification") or p.get("amount") is None or p.get("bucket") is None:
        return parsed
    # Local Ollama is slow; keep rule-based status and use template reason/suggestion.
    skip_approval_llm = use_heuristic_only or get_settings().llm_provider == "ollama"
    approval = await approve_spend(
        db,
        user_id=user_id,
        amount=float(p["amount"]),
        bucket=str(p["bucket"]),
        occurred_at=str(p["occurred_at"]),
        merchant=p.get("merchant"),
        note=p.get("note"),
        skip_llm=skip_approval_llm,
    )
    parsed["approval"] = approval
    return parsed
