from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


def get_or_create_user(
    db: sqlite3.Connection,
    openid: str,
    *,
    nickname: str | None = None,
) -> int:
    row = db.execute("SELECT id FROM users WHERE openid = ?", (openid,)).fetchone()
    if row:
        return int(row["id"])
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )
    cur = db.execute(
        "INSERT INTO users (openid, nickname, created_at) VALUES (?, ?, ?)",
        (openid, nickname, now),
    )
    return int(cur.lastrowid)
