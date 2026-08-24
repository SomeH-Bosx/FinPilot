from __future__ import annotations

import sqlite3

from app.core.labels import invalidate_analysis_cache, label_map
from app.core.money import cents_to_yuan
from app.core.timeutil import month_bounds, month_from_occurred
from app.services.savings_pool import (
    compute_savings_pool,
    effective_remaining_before_cents,
    savings_pool_to_api,
)


def _ordered_bucket_codes(db: sqlite3.Connection) -> list[str]:
    """Active buckets first (by sort), then any inactive codes that appear in data later."""
    rows = db.execute(
        """
        SELECT code FROM budget_buckets
        WHERE is_active = 1
        ORDER BY sort_order, code
        """
    ).fetchall()
    return [str(r["code"]) for r in rows]


def bucket_limits_cents(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> dict[str, int]:
    start, end = month_bounds(month)
    rows = db.execute(
        """
        SELECT a.bucket_code AS bucket, COALESCE(SUM(a.amount_cents), 0) AS limit_cents
        FROM income_allocations a
        JOIN incomes i ON i.id = a.income_id
        WHERE a.user_id = ?
          AND i.occurred_at >= ?
          AND i.occurred_at < ?
        GROUP BY a.bucket_code
        """,
        (user_id, start, end),
    ).fetchall()
    codes = _ordered_bucket_codes(db)
    limits = {code: 0 for code in codes}
    for row in rows:
        code = str(row["bucket"])
        limits[code] = int(row["limit_cents"])
    return limits


def bucket_spent_cents(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> dict[str, int]:
    start, end = month_bounds(month)
    rows = db.execute(
        """
        SELECT bucket_code AS bucket, COALESCE(SUM(amount_cents), 0) AS spent_cents
        FROM transactions
        WHERE user_id = ?
          AND type = 'expense'
          AND occurred_at >= ?
          AND occurred_at < ?
        GROUP BY bucket_code
        """,
        (user_id, start, end),
    ).fetchall()
    codes = _ordered_bucket_codes(db)
    spent = {code: 0 for code in codes}
    for row in rows:
        code = str(row["bucket"])
        spent[code] = int(row["spent_cents"])
    return spent


def income_totals_cents(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> tuple[int, int]:
    start, end = month_bounds(month)
    income_total = db.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS total
        FROM incomes
        WHERE user_id = ? AND occurred_at >= ? AND occurred_at < ?
        """,
        (user_id, start, end),
    ).fetchone()["total"]
    allocated_total = db.execute(
        """
        SELECT COALESCE(SUM(a.amount_cents), 0) AS total
        FROM income_allocations a
        JOIN incomes i ON i.id = a.income_id
        WHERE a.user_id = ? AND i.occurred_at >= ? AND i.occurred_at < ?
        """,
        (user_id, start, end),
    ).fetchone()["total"]
    return int(income_total), int(allocated_total)


def _bucket_status(limit_cents: int, spent_cents: int) -> str:
    if limit_cents <= 0:
        return "unset"
    ratio = spent_cents / limit_cents
    if ratio > 1.0:
        return "over"
    if ratio >= 0.8:
        return "warn"
    return "ok"


def get_bucket_snapshot(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> dict:
    labels = label_map(db, "budget_buckets")
    limits = bucket_limits_cents(db, user_id=user_id, month=month)
    spent = bucket_spent_cents(db, user_id=user_id, month=month)
    income_total, allocated_total = income_totals_cents(
        db, user_id=user_id, month=month
    )
    savings_pool = savings_pool_to_api(
        compute_savings_pool(
            income_cents=income_total,
            savings_locked_cents=int(limits.get("savings", 0)),
            expense_total_cents=sum(int(v) for v in spent.values()),
            savings_spent_cents=int(spent.get("savings", 0)),
        )
    )
    # Union of active codes + any with activity this month
    codes = list(dict.fromkeys([*_ordered_bucket_codes(db), *limits.keys(), *spent.keys()]))
    buckets = []
    for code in codes:
        lim = limits.get(code, 0)
        sp = spent.get(code, 0)
        remaining = lim - sp
        ratio = (sp / lim) if lim > 0 else 0.0
        status = _bucket_status(lim, sp)
        if code == "savings" and savings_pool["savings_tapped"]:
            status = "warn" if status == "ok" else status
        buckets.append(
            {
                "bucket": code,
                "label": labels.get(code, code),
                "limit": cents_to_yuan(lim),
                "spent": cents_to_yuan(sp),
                "remaining": cents_to_yuan(remaining),
                "ratio": round(ratio, 3),
                "status": status,
            }
        )
    return {
        "month": month,
        "income_total": cents_to_yuan(income_total),
        "allocated_total": cents_to_yuan(allocated_total),
        "zero_based_balanced": income_total == allocated_total,
        "savings_pool": savings_pool,
        "buckets": buckets,
    }


def remaining_before_cents_for(
    db: sqlite3.Connection,
    *,
    user_id: int,
    bucket: str,
    occurred_at: str,
) -> tuple[int, int, int]:
    """Return (limit, spent, remaining_before) in cents for bucket/month."""
    month = month_from_occurred(occurred_at)
    limits = bucket_limits_cents(db, user_id=user_id, month=month)
    spent = bucket_spent_cents(db, user_id=user_id, month=month)
    lim = limits.get(bucket, 0)
    sp = spent.get(bucket, 0)
    income_cents, _ = income_totals_cents(db, user_id=user_id, month=month)
    expense_total_cents = sum(int(v) for v in spent.values())
    pool = compute_savings_pool(
        income_cents=income_cents,
        savings_locked_cents=int(limits.get("savings", 0)),
        expense_total_cents=expense_total_cents,
        savings_spent_cents=int(spent.get("savings", 0)),
    )
    remaining = effective_remaining_before_cents(
        bucket=bucket,
        bucket_limit_cents=lim,
        bucket_spent_cents=sp,
        pool=pool,
    )
    return lim, sp, remaining


# Re-export for callers that imported invalidate from here historically
__all__ = [
    "bucket_limits_cents",
    "bucket_spent_cents",
    "get_bucket_snapshot",
    "income_totals_cents",
    "invalidate_analysis_cache",
    "remaining_before_cents_for",
]
