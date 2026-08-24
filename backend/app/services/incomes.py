from __future__ import annotations

import sqlite3
from typing import Any

from app.core.deps import require_active_bucket, require_account
from app.core.errors import NotFoundError, ZeroBasedUnbalancedError
from app.core.labels import invalidate_analysis_cache
from app.core.money import cents_to_yuan, yuan_to_cents
from app.core.timeutil import month_bounds, month_from_occurred, utc_now_iso
from app.schemas.common import IncomeCreate
from app.services.buckets import get_bucket_snapshot


def _validate_zero_based(amount_cents: int, allocations: list[dict]) -> None:
    total = sum(int(a["amount_cents"]) for a in allocations)
    if total != amount_cents:
        delta_yuan = cents_to_yuan(total - amount_cents)
        raise ZeroBasedUnbalancedError(
            "Allocation sum must equal income amount",
            delta=delta_yuan,
        )


def _validate_allocation_buckets(db: sqlite3.Connection, payload: IncomeCreate) -> None:
    if payload.account:
        require_account(db, payload.account)
    for a in payload.allocations:
        require_active_bucket(db, a.bucket)


def _row_to_income(db: sqlite3.Connection, income_id: int) -> dict[str, Any]:
    row = db.execute("SELECT * FROM incomes WHERE id = ?", (income_id,)).fetchone()
    if row is None:
        raise NotFoundError(f"Income {income_id} not found")
    labels = {
        r["code"]: r["name_zh"]
        for r in db.execute("SELECT code, name_zh FROM accounts")
    }
    alloc_rows = db.execute(
        """
        SELECT bucket_code, amount_cents
        FROM income_allocations
        WHERE income_id = ?
        ORDER BY bucket_code
        """,
        (income_id,),
    ).fetchall()
    account = row["account_code"]
    return {
        "id": row["id"],
        "amount": cents_to_yuan(int(row["amount_cents"])),
        "currency": row["currency"],
        "account": account,
        "account_label": labels.get(account) if account else None,
        "occurred_at": row["occurred_at"],
        "note": row["note"],
        "allocations": [
            {
                "bucket": a["bucket_code"],
                "amount": cents_to_yuan(int(a["amount_cents"])),
            }
            for a in alloc_rows
        ],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_income(
    db: sqlite3.Connection,
    *,
    user_id: int,
    payload: IncomeCreate,
) -> dict[str, Any]:
    _validate_allocation_buckets(db, payload)
    amount_cents = yuan_to_cents(payload.amount)
    allocs = [
        {
            "bucket": a.bucket,
            "amount_cents": yuan_to_cents(a.amount),
        }
        for a in payload.allocations
    ]
    # merge duplicate buckets
    merged: dict[str, int] = {}
    for a in allocs:
        merged[a["bucket"]] = merged.get(a["bucket"], 0) + a["amount_cents"]
    allocs = [{"bucket": k, "amount_cents": v} for k, v in merged.items()]
    _validate_zero_based(amount_cents, allocs)

    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO incomes (
            user_id, amount_cents, currency, account_code,
            occurred_at, note, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            amount_cents,
            payload.currency,
            payload.account,
            payload.occurred_at,
            payload.note,
            now,
            now,
        ),
    )
    income_id = int(cur.lastrowid)
    for a in allocs:
        db.execute(
            """
            INSERT INTO income_allocations (
                income_id, user_id, bucket_code, amount_cents
            ) VALUES (?, ?, ?, ?)
            """,
            (income_id, user_id, a["bucket"], a["amount_cents"]),
        )
    month = month_from_occurred(payload.occurred_at)
    invalidate_analysis_cache(db, user_id=user_id, month=month)
    income = _row_to_income(db, income_id)
    return {
        "income": income,
        "bucket_snapshot": get_bucket_snapshot(db, user_id=user_id, month=month),
    }


def list_incomes(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> list[dict[str, Any]]:
    start, end = month_bounds(month)
    rows = db.execute(
        """
        SELECT id FROM incomes
        WHERE user_id = ? AND occurred_at >= ? AND occurred_at < ?
        ORDER BY occurred_at DESC, id DESC
        """,
        (user_id, start, end),
    ).fetchall()
    return [_row_to_income(db, int(r["id"])) for r in rows]


def get_income(
    db: sqlite3.Connection,
    *,
    user_id: int,
    income_id: int,
) -> dict[str, Any]:
    row = db.execute(
        "SELECT id FROM incomes WHERE id = ? AND user_id = ?",
        (income_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Income {income_id} not found")
    return _row_to_income(db, income_id)


def update_income(
    db: sqlite3.Connection,
    *,
    user_id: int,
    income_id: int,
    payload: IncomeCreate,
) -> dict[str, Any]:
    existing = db.execute(
        "SELECT occurred_at FROM incomes WHERE id = ? AND user_id = ?",
        (income_id, user_id),
    ).fetchone()
    if existing is None:
        raise NotFoundError(f"Income {income_id} not found")

    _validate_allocation_buckets(db, payload)
    amount_cents = yuan_to_cents(payload.amount)
    merged: dict[str, int] = {}
    for a in payload.allocations:
        merged[a.bucket] = merged.get(a.bucket, 0) + yuan_to_cents(a.amount)
    allocs = [{"bucket": k, "amount_cents": v} for k, v in merged.items()]
    _validate_zero_based(amount_cents, allocs)

    now = utc_now_iso()
    db.execute(
        """
        UPDATE incomes SET
            amount_cents = ?, currency = ?, account_code = ?,
            occurred_at = ?, note = ?, updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            amount_cents,
            payload.currency,
            payload.account,
            payload.occurred_at,
            payload.note,
            now,
            income_id,
            user_id,
        ),
    )
    db.execute(
        "DELETE FROM income_allocations WHERE income_id = ?",
        (income_id,),
    )
    for a in allocs:
        db.execute(
            """
            INSERT INTO income_allocations (
                income_id, user_id, bucket_code, amount_cents
            ) VALUES (?, ?, ?, ?)
            """,
            (income_id, user_id, a["bucket"], a["amount_cents"]),
        )
    old_month = month_from_occurred(str(existing["occurred_at"]))
    new_month = month_from_occurred(payload.occurred_at)
    invalidate_analysis_cache(db, user_id=user_id, month=old_month)
    if new_month != old_month:
        invalidate_analysis_cache(db, user_id=user_id, month=new_month)
    return {
        "income": _row_to_income(db, income_id),
        "bucket_snapshot": get_bucket_snapshot(
            db, user_id=user_id, month=new_month
        ),
    }


def delete_income(
    db: sqlite3.Connection,
    *,
    user_id: int,
    income_id: int,
) -> None:
    row = db.execute(
        "SELECT occurred_at FROM incomes WHERE id = ? AND user_id = ?",
        (income_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Income {income_id} not found")
    month = month_from_occurred(str(row["occurred_at"]))
    db.execute("DELETE FROM income_allocations WHERE income_id = ?", (income_id,))
    db.execute(
        "DELETE FROM incomes WHERE id = ? AND user_id = ?",
        (income_id, user_id),
    )
    invalidate_analysis_cache(db, user_id=user_id, month=month)
