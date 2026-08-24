from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from app.core.config import get_settings
from app.core.errors import DemoDisabledError
from app.core.timeutil import CN_TZ, month_key
from app.schemas.common import AllocationIn, IncomeCreate, TransactionCreate
from app.services.aggregation import (
    aggregate_monthly_stats,
    cache_save,
    template_monthly_analysis,
)
from app.services.buckets import get_bucket_snapshot
from app.services.incomes import create_income
from app.services.transactions import create_transaction


def ensure_demo_enabled() -> None:
    cfg = get_settings()
    # Allow when not production, or when explicitly enabled in production.
    if cfg.app_env == "production" and not cfg.enable_demo_apis:
        raise DemoDisabledError()
    if not cfg.enable_demo_apis:
        raise DemoDisabledError()


def _demo_user_id(db: sqlite3.Connection) -> int:
    row = db.execute(
        "SELECT id FROM users WHERE openid = ?",
        ("demo-user",),
    ).fetchone()
    if row is None:
        raise DemoDisabledError()
    return int(row["id"])


def reset_demo_data(db: sqlite3.Connection, *, user_id: int | None = None) -> dict[str, Any]:
    ensure_demo_enabled()
    uid = user_id if user_id is not None else _demo_user_id(db)
    db.execute("DELETE FROM transactions WHERE user_id = ?", (uid,))
    db.execute("DELETE FROM income_allocations WHERE user_id = ?", (uid,))
    db.execute("DELETE FROM incomes WHERE user_id = ?", (uid,))
    db.execute("DELETE FROM analysis_cache WHERE user_id = ?", (uid,))
    db.execute("DELETE FROM llm_calls WHERE user_id = ?", (uid,))
    return {"user_id": uid, "cleared": True}


def seed_demo_data(db: sqlite3.Connection, *, user_id: int | None = None) -> dict[str, Any]:
    """Reset then seed a balanced month with approve / warn / reject+override samples."""
    ensure_demo_enabled()
    uid = user_id if user_id is not None else _demo_user_id(db)
    reset_demo_data(db, user_id=uid)

    now = datetime.now(CN_TZ)
    month = month_key(now)
    day = min(max(now.day, 2), 28)

    income = create_income(
        db,
        user_id=uid,
        payload=IncomeCreate(
            amount=10000.0,
            currency="CNY",
            account="bank",
            occurred_at=f"{month}-01T09:00:00+08:00",
            note="演示工资（零基分仓）",
            allocations=[
                AllocationIn(bucket="daily_food", amount=3000.0),
                AllocationIn(bucket="entertainment", amount=1000.0),
                AllocationIn(bucket="shopping", amount=1500.0),
                AllocationIn(bucket="education", amount=500.0),
                AllocationIn(bucket="savings", amount=4000.0),
            ],
        ),
    )

    samples: list[TransactionCreate] = [
        TransactionCreate(
            amount=18.0,
            bucket="daily_food",
            account="wechat",
            merchant="沙县",
            raw_text="午饭沙县 18",
            occurred_at=f"{month}-{day:02d}T12:10:00+08:00",
            confidence=0.95,
            source="seed",
            override=False,
        ),
        TransactionCreate(
            amount=45.0,
            bucket="daily_food",
            account="wechat",
            merchant="美团",
            raw_text="昨天美团外卖 45，微信",
            occurred_at=f"{month}-{day:02d}T19:20:00+08:00",
            confidence=0.92,
            source="seed",
            override=False,
        ),
        TransactionCreate(
            amount=90.0,
            bucket="entertainment",
            account="alipay",
            merchant="电影",
            raw_text="电影两张 90",
            occurred_at=f"{month}-{day:02d}T20:00:00+08:00",
            confidence=0.9,
            source="seed",
            override=False,
        ),
        TransactionCreate(
            amount=2400.0,
            bucket="daily_food",
            account="alipay",
            merchant="聚餐",
            note="演示预警样例",
            raw_text="公司聚餐 2400",
            occurred_at=f"{month}-{day:02d}T21:00:00+08:00",
            confidence=0.88,
            source="seed",
            override=False,
        ),
        TransactionCreate(
            amount=800.0,
            bucket="daily_food",
            account="wechat",
            merchant="火锅",
            note="演示超支强制入库",
            raw_text="晚饭火锅 800 微信",
            occurred_at=f"{month}-{day:02d}T21:30:00+08:00",
            confidence=0.85,
            source="seed",
            override=True,
        ),
        TransactionCreate(
            amount=59.0,
            bucket="education",
            account="alipay",
            merchant="书店",
            raw_text="买书 59 支付宝",
            occurred_at=f"{month}-{day:02d}T15:00:00+08:00",
            confidence=0.93,
            source="seed",
            override=False,
        ),
    ]

    created_txs: list[dict[str, Any]] = []
    for payload in samples:
        result = create_transaction(db, user_id=uid, payload=payload)
        created_txs.append(result["transaction"])

    stats = aggregate_monthly_stats(db, user_id=uid, month=month)
    analysis_body = template_monthly_analysis(stats)
    generated_at = cache_save(
        db,
        user_id=uid,
        month=month,
        stats=stats,
        analysis=analysis_body,
        provider="template",
        model="rule",
    )

    snapshot = get_bucket_snapshot(db, user_id=uid, month=month)
    return {
        "user_id": uid,
        "month": month,
        "income": income["income"],
        "transactions": created_txs,
        "bucket_snapshot": snapshot,
        "analysis_cached_at": generated_at,
        "summary": {
            "income_total": snapshot["income_total"],
            "expense_count": len(created_txs),
            "zero_based_balanced": snapshot["zero_based_balanced"],
            "approval_statuses": [t["approval_status"] for t in created_txs],
        },
    }
