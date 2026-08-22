from __future__ import annotations

import sqlite3

BUCKET_CODES = (
    "daily_food",
    "entertainment",
    "shopping",
    "education",
    "savings",
)


def invalidate_analysis_cache(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str | None = None,
) -> None:
    if month:
        db.execute(
            "DELETE FROM analysis_cache WHERE user_id = ? AND month = ?",
            (user_id, month),
        )
    else:
        db.execute("DELETE FROM analysis_cache WHERE user_id = ?", (user_id,))


def label_map(db: sqlite3.Connection, table: str) -> dict[str, str]:
    rows = db.execute(f"SELECT code, name_zh FROM {table}").fetchall()
    return {str(r["code"]): str(r["name_zh"]) for r in rows}
