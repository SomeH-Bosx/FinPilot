from __future__ import annotations

import sqlite3
from typing import Annotated, Generator

from fastapi import Depends, Header

from app.core.db import connect
from app.core.errors import NotFoundError, ValidationAppError


def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_user_id(
    x_user_id: Annotated[int | None, Header(alias="X-User-Id")] = None,
    db: sqlite3.Connection = Depends(get_db),
) -> int:
    user_id = x_user_id if x_user_id is not None else 1
    row = db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFoundError(f"User {user_id} not found")
    return int(row["id"])


def require_bucket(db: sqlite3.Connection, code: str) -> None:
    row = db.execute(
        "SELECT 1 FROM budget_buckets WHERE code = ?", (code,)
    ).fetchone()
    if row is None:
        raise ValidationAppError(f"Unknown bucket: {code}")


def require_active_bucket(db: sqlite3.Connection, code: str) -> None:
    row = db.execute(
        "SELECT is_active FROM budget_buckets WHERE code = ?", (code,)
    ).fetchone()
    if row is None:
        raise ValidationAppError(f"Unknown bucket: {code}")
    if not int(row["is_active"]):
        raise ValidationAppError(f"Bucket is inactive: {code}")


def require_account(db: sqlite3.Connection, code: str) -> None:
    row = db.execute("SELECT 1 FROM accounts WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise ValidationAppError(f"Unknown account: {code}")


DbDep = Annotated[sqlite3.Connection, Depends(get_db)]
UserDep = Annotated[int, Depends(get_user_id)]
