from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import DbDep, UserDep
from app.core.money import cents_to_yuan
from app.core.timeutil import default_reference_now, month_bounds, month_key, parse_dt
from app.services.buckets import get_bucket_snapshot
from app.services.transactions import row_to_transaction

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/summary")
def dashboard_summary(db: DbDep, user_id: UserDep, month: str | None = None) -> dict:
    if month is None:
        month = month_key(parse_dt(default_reference_now()))
    snapshot = get_bucket_snapshot(db, user_id=user_id, month=month)
    start, end = month_bounds(month)
    expense_total = db.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS total
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND occurred_at >= ? AND occurred_at < ?
        """,
        (user_id, start, end),
    ).fetchone()["total"]
    recent_rows = db.execute(
        """
        SELECT * FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND occurred_at >= ? AND occurred_at < ?
        ORDER BY occurred_at DESC, id DESC
        LIMIT 3
        """,
        (user_id, start, end),
    ).fetchall()
    return {
        "month": month,
        "zero_based_balanced": snapshot["zero_based_balanced"],
        "income_total": snapshot["income_total"],
        "expense_total": cents_to_yuan(int(expense_total)),
        "savings_pool": snapshot.get("savings_pool"),
        "buckets": snapshot["buckets"],
        "recent": [row_to_transaction(db, r) for r in recent_rows],
    }
