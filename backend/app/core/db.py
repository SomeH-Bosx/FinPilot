from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator, Iterable

from app.core.config import get_settings

BUCKET_SEED: list[tuple[str, str, int]] = [
    ("daily_food", "日常吃喝", 1),
    ("entertainment", "娱乐", 2),
    ("shopping", "购物", 3),
    ("education", "学习", 4),
    ("savings", "储蓄", 5),
]

ACCOUNT_SEED: list[tuple[str, str, int]] = [
    ("wechat", "微信", 1),
    ("alipay", "支付宝", 2),
    ("bank", "银行卡", 3),
    ("cash", "现金", 4),
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    openid TEXT NOT NULL UNIQUE,
    nickname TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS budget_buckets (
    code TEXT PRIMARY KEY,
    name_zh TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS accounts (
    code TEXT PRIMARY KEY,
    name_zh TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS incomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'CNY',
    account_code TEXT,
    occurred_at TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (account_code) REFERENCES accounts(code)
);

CREATE TABLE IF NOT EXISTS income_allocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    income_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    bucket_code TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    FOREIGN KEY (income_id) REFERENCES incomes(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (bucket_code) REFERENCES budget_buckets(code),
    UNIQUE (income_id, bucket_code)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'CNY',
    bucket_code TEXT NOT NULL,
    account_code TEXT NOT NULL,
    merchant TEXT,
    note TEXT,
    raw_text TEXT,
    occurred_at TEXT NOT NULL,
    confidence REAL,
    source TEXT NOT NULL,
    approval_status TEXT NOT NULL,
    approval_reason TEXT,
    remaining_before_cents INTEGER,
    override INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (bucket_code) REFERENCES budget_buckets(code),
    FOREIGN KEY (account_code) REFERENCES accounts(code)
);

CREATE INDEX IF NOT EXISTS idx_tx_user_occurred
    ON transactions (user_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_tx_user_bucket_occurred
    ON transactions (user_id, bucket_code, occurred_at);
CREATE INDEX IF NOT EXISTS idx_tx_user_account_occurred
    ON transactions (user_id, account_code, occurred_at);

CREATE TABLE IF NOT EXISTS analysis_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    month TEXT NOT NULL,
    stats_json TEXT NOT NULL,
    analysis_json TEXT,
    provider TEXT,
    model TEXT,
    created_at TEXT NOT NULL,
    expires_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id),
    UNIQUE (user_id, month)
);

CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    purpose TEXT NOT NULL,
    latency_ms INTEGER,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    ok INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
"""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def get_db_path() -> Path:
    return Path(get_settings().database_path)


def connect() -> sqlite3.Connection:
    path = get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _executemany(
    conn: sqlite3.Connection,
    sql: str,
    rows: Iterable[tuple],
) -> None:
    conn.executemany(sql, list(rows))


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
        _seed_enums(conn)
        _seed_demo_user(conn)


def _seed_enums(conn: sqlite3.Connection) -> None:
    _executemany(
        conn,
        """
        INSERT INTO budget_buckets (code, name_zh, sort_order)
        VALUES (?, ?, ?)
        ON CONFLICT(code) DO UPDATE SET
            name_zh = excluded.name_zh,
            sort_order = excluded.sort_order
        """,
        BUCKET_SEED,
    )
    _executemany(
        conn,
        """
        INSERT INTO accounts (code, name_zh, sort_order)
        VALUES (?, ?, ?)
        ON CONFLICT(code) DO UPDATE SET
            name_zh = excluded.name_zh,
            sort_order = excluded.sort_order
        """,
        ACCOUNT_SEED,
    )


def _seed_demo_user(conn: sqlite3.Connection) -> None:
    row = conn.execute(
        "SELECT id FROM users WHERE openid = ?",
        ("demo-user",),
    ).fetchone()
    if row is None:
        conn.execute(
            """
            INSERT INTO users (openid, nickname, created_at)
            VALUES (?, ?, ?)
            """,
            ("demo-user", "Demo", _utc_now_iso()),
        )


def list_buckets(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            "SELECT code, name_zh AS label, sort_order "
            "FROM budget_buckets ORDER BY sort_order, code"
        )
    )


def list_accounts(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            "SELECT code, name_zh AS label, sort_order "
            "FROM accounts ORDER BY sort_order, code"
        )
    )
