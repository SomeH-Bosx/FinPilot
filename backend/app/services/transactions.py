from __future__ import annotations

import sqlite3
from typing import Any

from app.core.errors import NotFoundError, SpendRejectedError
from app.core.labels import invalidate_analysis_cache
from app.core.money import cents_to_yuan, yuan_to_cents
from app.core.timeutil import month_from_occurred, utc_now_iso
from app.schemas.common import TransactionCreate, TransactionPatch
from app.services.approval import decide_approval
from app.services.buckets import get_bucket_snapshot, remaining_before_cents_for


def _labels(db: sqlite3.Connection) -> tuple[dict[str, str], dict[str, str]]:
    buckets = {
        r["code"]: r["name_zh"]
        for r in db.execute("SELECT code, name_zh FROM budget_buckets")
    }
    accounts = {
        r["code"]: r["name_zh"]
        for r in db.execute("SELECT code, name_zh FROM accounts")
    }
    return buckets, accounts


def row_to_transaction(db: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    bucket_labels, account_labels = _labels(db)
    remaining = row["remaining_before_cents"]
    return {
        "id": row["id"],
        "type": row["type"],
        "amount": cents_to_yuan(int(row["amount_cents"])),
        "currency": row["currency"],
        "bucket": row["bucket_code"],
        "bucket_label": bucket_labels.get(row["bucket_code"], row["bucket_code"]),
        "account": row["account_code"],
        "account_label": account_labels.get(
            row["account_code"], row["account_code"]
        ),
        "merchant": row["merchant"],
        "note": row["note"],
        "raw_text": row["raw_text"],
        "occurred_at": row["occurred_at"],
        "confidence": row["confidence"],
        "source": row["source"],
        "approval_status": row["approval_status"],
        "approval_reason": row["approval_reason"],
        "remaining_before": (
            cents_to_yuan(int(remaining)) if remaining is not None else None
        ),
        "override": bool(row["override"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_transaction(
    db: sqlite3.Connection,
    *,
    user_id: int,
    payload: TransactionCreate,
    approval_reason: str | None = None,
) -> dict[str, Any]:
    amount_cents = yuan_to_cents(payload.amount)
    lim, sp, remaining_before = remaining_before_cents_for(
        db,
        user_id=user_id,
        bucket=payload.bucket,
        occurred_at=payload.occurred_at,
    )
    decision = decide_approval(
        amount_cents=amount_cents,
        remaining_before_cents=remaining_before,
        bucket=payload.bucket,
    )
    if decision.status == "reject" and not payload.override:
        raise SpendRejectedError(
            "Spend rejected by budget approval; set override=true to force record"
        )

    reason = approval_reason or payload.approval_reason or decision.status
    now = utc_now_iso()
    cur = db.execute(
        """
        INSERT INTO transactions (
            user_id, type, amount_cents, currency,
            bucket_code, account_code, merchant, note, raw_text,
            occurred_at, confidence, source,
            approval_status, approval_reason, remaining_before_cents,
            override, created_at, updated_at
        ) VALUES (
            ?, 'expense', ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?
        )
        """,
        (
            user_id,
            amount_cents,
            payload.currency,
            payload.bucket,
            payload.account,
            payload.merchant,
            payload.note,
            payload.raw_text,
            payload.occurred_at,
            payload.confidence,
            payload.source,
            decision.status,
            reason,
            remaining_before,
            1 if payload.override else 0,
            now,
            now,
        ),
    )
    tx_id = int(cur.lastrowid)
    month = month_from_occurred(payload.occurred_at)
    invalidate_analysis_cache(db, user_id=user_id, month=month)
    row = db.execute(
        "SELECT * FROM transactions WHERE id = ?", (tx_id,)
    ).fetchone()
    return {
        "transaction": row_to_transaction(db, row),
        "bucket_snapshot": get_bucket_snapshot(db, user_id=user_id, month=month),
        "server_approval_status": decision.status,
        "limit_cents": lim,
        "spent_before_cents": sp,
    }


def get_transaction(
    db: sqlite3.Connection,
    *,
    user_id: int,
    tx_id: int,
) -> dict[str, Any]:
    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (tx_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Transaction {tx_id} not found")
    return row_to_transaction(db, row)


def list_transactions(
    db: sqlite3.Connection,
    *,
    user_id: int,
    date_from: str | None = None,
    date_to: str | None = None,
    bucket: str | None = None,
    account: str | None = None,
    limit: int = 50,
    cursor: int | None = None,
) -> dict[str, Any]:
    clauses = ["user_id = ?", "type = 'expense'"]
    params: list[Any] = [user_id]
    if date_from:
        clauses.append("occurred_at >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("occurred_at < ?")
        params.append(date_to)
    if bucket:
        clauses.append("bucket_code = ?")
        params.append(bucket)
    if account:
        clauses.append("account_code = ?")
        params.append(account)
    if cursor is not None:
        clauses.append("id < ?")
        params.append(cursor)

    where = " AND ".join(clauses)
    rows = db.execute(
        f"""
        SELECT * FROM transactions
        WHERE {where}
        ORDER BY occurred_at DESC, id DESC
        LIMIT ?
        """,
        (*params, limit + 1),
    ).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    items = [row_to_transaction(db, r) for r in rows]
    expense_total_cents = db.execute(
        f"SELECT COALESCE(SUM(amount_cents), 0) AS total FROM transactions WHERE {where}",
        params,
    ).fetchone()["total"]
    next_cursor = int(rows[-1]["id"]) if has_more and rows else None
    return {
        "items": items,
        "next_cursor": next_cursor,
        "summary": {"expense_total": cents_to_yuan(int(expense_total_cents))},
    }


def patch_transaction(
    db: sqlite3.Connection,
    *,
    user_id: int,
    tx_id: int,
    payload: TransactionPatch,
) -> dict[str, Any]:
    row = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (tx_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Transaction {tx_id} not found")

    amount_cents = (
        yuan_to_cents(payload.amount)
        if payload.amount is not None
        else int(row["amount_cents"])
    )
    bucket = payload.bucket or row["bucket_code"]
    account = payload.account or row["account_code"]
    occurred_at = payload.occurred_at or row["occurred_at"]
    merchant = (
        payload.merchant if payload.merchant is not None else row["merchant"]
    )
    note = payload.note if payload.note is not None else row["note"]
    now = utc_now_iso()
    db.execute(
        """
        UPDATE transactions SET
            amount_cents = ?, bucket_code = ?, account_code = ?,
            occurred_at = ?, merchant = ?, note = ?, updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            amount_cents,
            bucket,
            account,
            occurred_at,
            merchant,
            note,
            now,
            tx_id,
            user_id,
        ),
    )
    old_month = month_from_occurred(str(row["occurred_at"]))
    new_month = month_from_occurred(str(occurred_at))
    invalidate_analysis_cache(db, user_id=user_id, month=old_month)
    if new_month != old_month:
        invalidate_analysis_cache(db, user_id=user_id, month=new_month)
    return get_transaction(db, user_id=user_id, tx_id=tx_id)


def delete_transaction(
    db: sqlite3.Connection,
    *,
    user_id: int,
    tx_id: int,
) -> None:
    row = db.execute(
        "SELECT occurred_at FROM transactions WHERE id = ? AND user_id = ?",
        (tx_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Transaction {tx_id} not found")
    month = month_from_occurred(str(row["occurred_at"]))
    db.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (tx_id, user_id),
    )
    invalidate_analysis_cache(db, user_id=user_id, month=month)
