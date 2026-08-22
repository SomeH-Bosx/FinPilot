from __future__ import annotations

import sqlite3
from datetime import datetime

from app.core.labels import BUCKET_CODES, label_map
from app.core.money import cents_to_yuan
from app.core.timeutil import month_bounds, month_from_occurred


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
    limits = {code: 0 for code in BUCKET_CODES}
    for row in rows:
        limits[str(row["bucket"])] = int(row["limit_cents"])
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
    spent = {code: 0 for code in BUCKET_CODES}
    for row in rows:
        spent[str(row["bucket"])] = int(row["spent_cents"])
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
    buckets = []
    for code in BUCKET_CODES:
        lim = limits[code]
        sp = spent[code]
        remaining = lim - sp
        ratio = (sp / lim) if lim > 0 else 0.0
        buckets.append(
            {
                "bucket": code,
                "label": labels.get(code, code),
                "limit": cents_to_yuan(lim),
                "spent": cents_to_yuan(sp),
                "remaining": cents_to_yuan(remaining),
                "ratio": round(ratio, 3),
                "status": _bucket_status(lim, sp),
            }
        )
    return {
        "month": month,
        "income_total": cents_to_yuan(income_total),
        "allocated_total": cents_to_yuan(allocated_total),
        "zero_based_balanced": income_total == allocated_total,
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
    return lim, sp, lim - sp
