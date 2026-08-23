from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from app.core.money import cents_to_yuan
from app.core.timeutil import month_bounds
from app.services.buckets import get_bucket_snapshot, income_totals_cents


def aggregate_monthly_stats(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> dict:
    snapshot = get_bucket_snapshot(db, user_id=user_id, month=month)
    start, end = month_bounds(month)
    income_total, allocated_total = income_totals_cents(
        db, user_id=user_id, month=month
    )

    expense_row = db.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS total
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND occurred_at >= ? AND occurred_at < ?
        """,
        (user_id, start, end),
    ).fetchone()
    expense_total_cents = int(expense_row["total"])

    approval_rows = db.execute(
        """
        SELECT approval_status, override, COUNT(*) AS cnt
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND occurred_at >= ? AND occurred_at < ?
        GROUP BY approval_status, override
        """,
        (user_id, start, end),
    ).fetchall()
    counts = {"approve": 0, "warn": 0, "reject": 0, "override": 0}
    for row in approval_rows:
        status = str(row["approval_status"])
        cnt = int(row["cnt"])
        if status in counts:
            counts[status] += cnt
        if int(row["override"]):
            counts["override"] += cnt

    top_rows = db.execute(
        """
        SELECT bucket_code AS bucket, merchant, amount_cents
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND occurred_at >= ? AND occurred_at < ?
        ORDER BY amount_cents DESC
        LIMIT 5
        """,
        (user_id, start, end),
    ).fetchall()
    top_expenses = [
        {
            "bucket": str(r["bucket"]),
            "merchant": r["merchant"] or "消费",
            "amount": cents_to_yuan(int(r["amount_cents"])),
        }
        for r in top_rows
    ]

    buckets = [
        {
            "bucket": b["bucket"],
            "label": b["label"],
            "limit": b["limit"],
            "spent": b["spent"],
            "ratio": b["ratio"],
            "status": b["status"],
        }
        for b in snapshot["buckets"]
    ]

    return {
        "income_total": cents_to_yuan(income_total),
        "allocated_total": cents_to_yuan(allocated_total),
        "zero_based_balanced": income_total == allocated_total,
        "expense_total": cents_to_yuan(expense_total_cents),
        "buckets": buckets,
        "approval_counts": counts,
        "top_expenses": top_expenses,
    }


def template_monthly_analysis(stats: dict) -> dict:
    """Deterministic fallback when LLM unavailable."""
    over = [b for b in stats["buckets"] if b["status"] == "over"]
    warn = [b for b in stats["buckets"] if b["status"] == "warn"]
    summary_parts = [
        f"本月收入 {stats['income_total']:.0f} 元，支出 {stats['expense_total']:.0f} 元，零基分仓整体运行中。",
    ]
    if over:
        labels = "、".join(b["label"] for b in over)
        summary_parts.append(f"{labels} 已超支，需关注。")
    elif warn:
        labels = "、".join(b["label"] for b in warn)
        summary_parts.append(f"{labels} 接近预警线。")
    else:
        summary_parts.append("各仓整体可控。")

    bucket_tags = []
    for b in stats["buckets"]:
        if b["status"] == "over":
            tag = "超支"
        elif b["status"] == "warn":
            tag = "预警"
        elif b["bucket"] == "savings" and b["spent"] == 0:
            tag = "未挪用"
        else:
            tag = "正常"
        bucket_tags.append({"bucket": b["bucket"], "tag": tag})

    actions = []
    if over:
        b = over[0]
        actions.append(
            {
                "title": f"控制{b['label']}支出",
                "body": f"{b['label']}已用 {b['spent']:.0f} 元，超出额度 {b['limit']:.0f} 元，下月可上调分仓或削减开支。",
                "priority": 1,
                "bucket": b["bucket"],
                "action_type": "cut",
            }
        )
    if warn and len(actions) < 3:
        b = warn[0]
        actions.append(
            {
                "title": f"关注{b['label']}仓余量",
                "body": f"{b['label']}使用率已达 {int(b['ratio'] * 100)}%，建议设置软上限避免月底超支。",
                "priority": len(actions) + 1,
                "bucket": b["bucket"],
                "action_type": "cap",
            }
        )
    savings = next((b for b in stats["buckets"] if b["bucket"] == "savings"), None)
    if savings and len(actions) < 3:
        actions.append(
            {
                "title": "保持储蓄仓纪律",
                "body": f"储蓄仓额度 {savings['limit']:.0f} 元，已用 {savings['spent']:.0f} 元，非必要不挪用。",
                "priority": len(actions) + 1,
                "bucket": "savings",
                "action_type": "protect_savings",
            }
        )
    while len(actions) < 3:
        actions.append(
            {
                "title": "持续跟踪月度支出",
                "body": "每周查看各仓进度，大额消费前先确认审批结论，养成零基习惯。",
                "priority": len(actions) + 1,
                "bucket": "daily_food",
                "action_type": "track",
            }
        )

    return {
        "summary": "".join(summary_parts),
        "bucket_tags": bucket_tags[:5],
        "actions": actions[:3],
    }


def cache_get(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
) -> dict | None:
    row = db.execute(
        """
        SELECT stats_json, analysis_json, provider, model, created_at, expires_at
        FROM analysis_cache
        WHERE user_id = ? AND month = ?
        """,
        (user_id, month),
    ).fetchone()
    if row is None:
        return None
    if row["expires_at"]:
        try:
            exp = datetime.fromisoformat(str(row["expires_at"]))
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > exp:
                return None
        except ValueError:
            pass
    return {
        "stats": json.loads(row["stats_json"]),
        "analysis": json.loads(row["analysis_json"]) if row["analysis_json"] else None,
        "provider": row["provider"],
        "model": row["model"],
        "generated_at": row["created_at"],
    }


def cache_save(
    db: sqlite3.Connection,
    *,
    user_id: int,
    month: str,
    stats: dict,
    analysis: dict | None,
    provider: str,
    model: str,
) -> str:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    expires = now + timedelta(hours=12)
    now_iso = now.isoformat()
    expires_iso = expires.isoformat()
    db.execute(
        """
        INSERT INTO analysis_cache (
            user_id, month, stats_json, analysis_json,
            provider, model, created_at, expires_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id, month) DO UPDATE SET
            stats_json = excluded.stats_json,
            analysis_json = excluded.analysis_json,
            provider = excluded.provider,
            model = excluded.model,
            created_at = excluded.created_at,
            expires_at = excluded.expires_at
        """,
        (
            user_id,
            month,
            json.dumps(stats, ensure_ascii=False),
            json.dumps(analysis, ensure_ascii=False) if analysis else None,
            provider,
            model,
            now_iso,
            expires_iso,
        ),
    )
    return now_iso
