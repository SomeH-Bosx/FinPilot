from __future__ import annotations

import sqlite3
from typing import Annotated, Generator

from fastapi import Depends, Header

from app.core.config import get_settings
from app.core.db import connect
from app.core.errors import NotFoundError, UnauthorizedError, ValidationAppError
from app.services.auth_token import verify_access_token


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


def _resolve_user_id(
    db: sqlite3.Connection,
    *,
    authorization: str | None,
    x_user_id: int | None,
) -> int:
    settings = get_settings()

    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            user_id = verify_access_token(token.strip(), settings.auth_secret)
            if user_id is None:
                raise UnauthorizedError("Invalid or expired token")
            row = db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
            if row is None:
                raise UnauthorizedError("User not found")
            return user_id

    if settings.wechat_app_id and settings.wechat_app_secret:
        raise UnauthorizedError("Login required")

    if settings.app_env != "production":
        user_id = x_user_id if x_user_id is not None else 1
        row = db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"User {user_id} not found")
        return int(row["id"])

    raise UnauthorizedError("Login required")


def get_user_id(
    db: sqlite3.Connection = Depends(get_db),
    authorization: Annotated[str | None, Header()] = None,
    x_user_id: Annotated[int | None, Header(alias="X-User-Id")] = None,
) -> int:
    return _resolve_user_id(db, authorization=authorization, x_user_id=x_user_id)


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
