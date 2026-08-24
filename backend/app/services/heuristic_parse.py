from __future__ import annotations

import re
from datetime import datetime

from app.core.timeutil import CN_TZ, parse_dt, relative_day
from app.schemas.common import ExpenseExtractModel
from app.services.bucket_catalog import DEFAULT_KEYWORDS

_AMOUNT_RE = re.compile(
    r"(?P<amount>\d+(?:\.\d{1,2})?)\s*元?|(?:¥|￥)\s*(?P<amount2>\d+(?:\.\d{1,2})?)"
)


def _extract_amount(text: str) -> float | None:
    per_capita = re.search(r"人均\s*(\d+(?:\.\d{1,2})?)", text)
    if per_capita:
        return float(per_capita.group(1))
    m = _AMOUNT_RE.search(text)
    if not m:
        return None
    raw = m.group("amount") or m.group("amount2")
    return float(raw) if raw else None


def _extract_account(text: str) -> str | None:
    if "微信" in text:
        return "wechat"
    if "支付宝" in text:
        return "alipay"
    if "银行卡" in text or "信用卡" in text:
        return "bank"
    if "现金" in text:
        return "cash"
    return None


def _extract_bucket(
    text: str,
    keyword_map: dict[str, list[str]] | None = None,
) -> str | None:
    mapping = keyword_map or DEFAULT_KEYWORDS
    # Prefer longer / more specific keyword hits; scan in deterministic order
    # with savings/entertainment before generic food when ties.
    preferred = [
        "entertainment",
        "education",
        "savings",
        "shopping",
        "daily_food",
    ]
    ordered = [c for c in preferred if c in mapping]
    ordered.extend(c for c in mapping if c not in preferred)
    for code in ordered:
        kws = mapping.get(code) or []
        if any(k in text for k in kws):
            return code
    return None


def _extract_merchant(text: str) -> str | None:
    for name in ("沙县", "美团", "火锅", "滴滴", "星巴克"):
        if name in text:
            return name
    if "咖啡" in text:
        return "咖啡"
    if "电影" in text:
        return "电影"
    if "书" in text:
        return "书店"
    return None


def _occurred_at(text: str, reference: datetime) -> str:
    if "昨天" in text or "昨日" in text:
        return relative_day(reference, days=-1, hour=19)
    if "上周" in text:
        return relative_day(reference, days=-7, hour=12)
    if "今天" in text or "今日" in text:
        return relative_day(reference, days=0, hour=12)
    return reference.astimezone(CN_TZ).replace(microsecond=0).isoformat()


def heuristic_parse_expense(
    text: str,
    *,
    reference_now: str,
    keyword_map: dict[str, list[str]] | None = None,
    bucket_labels: list[str] | None = None,
) -> ExpenseExtractModel:
    """Deterministic fallback used when LLM fails; also powers golden tests."""
    ref = parse_dt(reference_now)
    stripped = text.strip()

    if any(k in stripped for k in ("工资", "发薪", "收入", "发了", "到账")):
        amount = _extract_amount(stripped)
        account = _extract_account(stripped)
        return ExpenseExtractModel(
            intent="income",
            amount=amount,
            currency="CNY",
            bucket=None,
            account=account,  # type: ignore[arg-type]
            merchant=None,
            note=None,
            occurred_at=ref.astimezone(CN_TZ).replace(microsecond=0).isoformat(),
            confidence=0.9 if amount else 0.6,
            needs_clarification=amount is None,
            clarify_question="收入金额是多少？" if amount is None else None,
            raw_text_echo=stripped,
        )

    amount = _extract_amount(stripped)
    bucket = _extract_bucket(stripped, keyword_map)
    account = _extract_account(stripped)
    merchant = _extract_merchant(stripped)
    occurred = _occurred_at(stripped, ref)

    needs = amount is None or bucket is None
    clarify = None
    if amount is None:
        clarify = "这笔消费大概花了多少元？"
    elif bucket is None:
        labels = "、".join(bucket_labels) if bucket_labels else "吃喝/娱乐/购物/学习/储蓄"
        clarify = f"应记入哪个预算仓（{labels}）？"

    note = None
    if "同事" in stripped:
        note = "和同事"

    confidence = 0.9
    if needs:
        confidence = 0.45
    elif account is None:
        confidence = 0.8

    return ExpenseExtractModel(
        intent="expense",
        amount=amount,
        currency="CNY",
        bucket=bucket,
        account=account,  # type: ignore[arg-type]
        merchant=merchant,
        note=note,
        occurred_at=occurred,
        confidence=confidence,
        needs_clarification=needs,
        clarify_question=clarify,
        raw_text_echo=stripped,
    )
