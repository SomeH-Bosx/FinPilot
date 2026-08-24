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
        "savings_pool": snapshot.get("savings_pool"),
        "buckets": buckets,
        "approval_counts": counts,
        "top_expenses": top_expenses,
    }


def _normalize_pcts(weights: dict[str, float]) -> dict[str, float]:
    total = sum(max(0.0, w) for w in weights.values())
    if total <= 0:
        n = len(weights) or 1
        return {k: round(100.0 / n, 2) for k in weights}
    raw = {k: max(0.0, w) / total * 100.0 for k, w in weights.items()}
    # Round to 2 decimals and fix remainder on largest bucket
    rounded = {k: round(v, 2) for k, v in raw.items()}
    drift = round(100.0 - sum(rounded.values()), 2)
    if rounded and abs(drift) >= 0.01:
        key = max(rounded, key=rounded.get)
        rounded[key] = round(rounded[key] + drift, 2)
    return rounded


def recommend_allocations(stats: dict) -> list[dict]:
    """Blend spend shares with overspend bump and savings floor; pct sum ≈ 100."""
    buckets = stats.get("buckets") or []
    if not buckets:
        return []

    income = float(stats.get("income_total") or 0)
    expense = float(stats.get("expense_total") or 0)
    limit_total = sum(float(b.get("limit") or 0) for b in buckets) or 1.0

    weights: dict[str, float] = {}
    spend_share: dict[str, float] = {}
    for b in buckets:
        code = b["bucket"]
        spent = float(b.get("spent") or 0)
        limit = float(b.get("limit") or 0)
        if expense > 0:
            share = spent / expense
        else:
            share = limit / limit_total
        spend_share[code] = share
        w = share
        if b.get("status") == "over":
            w += 0.08
        elif b.get("status") == "warn":
            w += 0.04
        elif limit > 0 and spent / limit < 0.4 and code != "savings":
            w *= 0.85
        weights[code] = max(w, 0.01)

    # Savings floor: max(current spend/limit share, 20%) when savings bucket exists
    if "savings" in weights:
        sav_share = spend_share.get("savings", 0.0)
        floor = max(sav_share, 0.20)
        # Convert floor to weight space after first normalize pass
        pcts_tmp = _normalize_pcts(weights)
        if pcts_tmp["savings"] / 100.0 < floor:
            # Boost savings weight then renormalize
            weights["savings"] = max(weights["savings"], floor * sum(weights.values()))
            # Reduce non-savings proportionally later via normalize

    pcts = _normalize_pcts(weights)
    # Enforce savings floor after normalize
    if "savings" in pcts:
        floor_pct = max(spend_share.get("savings", 0.0) * 100.0, 20.0)
        if pcts["savings"] < floor_pct:
            deficit = floor_pct - pcts["savings"]
            others = [k for k in pcts if k != "savings" and pcts[k] > 0]
            other_sum = sum(pcts[k] for k in others) or 1.0
            for k in others:
                pcts[k] = round(pcts[k] - deficit * (pcts[k] / other_sum), 2)
            pcts["savings"] = round(floor_pct, 2)
            drift = round(100.0 - sum(pcts.values()), 2)
            if others:
                pcts[others[0]] = round(pcts[others[0]] + drift, 2)

    recommended = []
    for b in buckets:
        code = b["bucket"]
        pct = float(pcts.get(code, 0))
        share_pct = round(spend_share.get(code, 0) * 100.0, 1)
        amount_hint = round(income * pct / 100.0, 2) if income > 0 else 0.0
        delta = pct - share_pct
        if b.get("status") == "over":
            rationale = f"本月超支，建议占比上调至 {pct:.0f}%（消费占比 {share_pct:.0f}%）"
        elif code == "savings":
            rationale = f"保护储蓄，建议占比 {pct:.0f}%（不低于消费占比与 20% 下限）"
        elif delta <= -3:
            rationale = f"本月使用偏少，建议占比下调至 {pct:.0f}%"
        elif delta >= 3:
            rationale = f"按消费节奏，建议占比调至 {pct:.0f}%"
        else:
            rationale = f"维持接近本月消费占比 {share_pct:.0f}%，建议 {pct:.0f}%"
        recommended.append(
            {
                "bucket": code,
                "pct": pct,
                "amount_hint": amount_hint,
                "spend_share_pct": share_pct,
                "rationale": rationale[:120],
            }
        )
    return recommended


def template_monthly_analysis(stats: dict) -> dict:
    """Deterministic fallback when LLM unavailable."""
    over = [b for b in stats["buckets"] if b["status"] == "over"]
    warn = [b for b in stats["buckets"] if b["status"] == "warn"]
    under = [
        b
        for b in stats["buckets"]
        if b["status"] not in ("over", "warn")
        and b.get("limit", 0) > 0
        and b["spent"] / b["limit"] < 0.4
        and b["bucket"] != "savings"
    ]
    recommended = recommend_allocations(stats)
    rec_by = {r["bucket"]: r for r in recommended}

    summary_parts = [
        f"本月收入 {stats['income_total']:.0f} 元，支出 {stats['expense_total']:.0f} 元，"
        f"下月分仓已按消费占比给出建议。",
    ]
    if over:
        labels = "、".join(b["label"] for b in over)
        summary_parts.append(f"{labels} 已超支，建议上调额度或控消费。")
    elif warn:
        labels = "、".join(b["label"] for b in warn)
        summary_parts.append(f"{labels} 接近预警线。")
    else:
        summary_parts.append("各仓整体可控，可按推荐微调比例。")

    bucket_tags = []
    savings_tapped = bool((stats.get("savings_pool") or {}).get("savings_tapped"))
    for b in stats["buckets"]:
        if b["status"] == "over":
            tag = "超支"
        elif b["status"] == "warn":
            tag = "预警"
        elif b["bucket"] == "savings" and savings_tapped:
            tag = "已动用储蓄"
        elif b["bucket"] == "savings":
            tag = "强制锁定"
        else:
            tag = "正常"
        bucket_tags.append({"bucket": b["bucket"], "tag": tag})

    actions: list[dict] = []
    if over:
        b = over[0]
        rec = rec_by.get(b["bucket"], {})
        pct = rec.get("pct", 0)
        amt = rec.get("amount_hint", 0)
        actions.append(
            {
                "title": f"上调{b['label']}分仓占比",
                "body": (
                    f"{b['label']}已超支（用 {b['spent']:.0f}/额 {b['limit']:.0f}），"
                    f"下月建议占比 {pct:.0f}%约 {amt:.0f} 元，或同步削减开支。"
                )[:160],
                "priority": 1,
                "bucket": b["bucket"],
                "action_type": "reallocate",
            }
        )
    if under and len(actions) < 3:
        b = under[0]
        rec = rec_by.get(b["bucket"], {})
        pct = rec.get("pct", 0)
        actions.append(
            {
                "title": f"下调{b['label']}分仓占比",
                "body": (
                    f"{b['label']}本月使用率仅 {int(b['ratio'] * 100)}%，"
                    f"建议下月占比调至 {pct:.0f}%，把额度让给紧张仓。"
                )[:160],
                "priority": len(actions) + 1,
                "bucket": b["bucket"],
                "action_type": "reallocate",
            }
        )
    if warn and len(actions) < 3:
        b = warn[0]
        actions.append(
            {
                "title": f"控制{b['label']}消费节奏",
                "body": (
                    f"{b['label']}使用率已达 {int(b['ratio'] * 100)}%，"
                    f"大额支出前先看仓剩余，避免月底超支。"
                )[:160],
                "priority": len(actions) + 1,
                "bucket": b["bucket"],
                "action_type": "cap",
            }
        )
    savings = next((b for b in stats["buckets"] if b["bucket"] == "savings"), None)
    if savings and len(actions) < 3:
        rec = rec_by.get("savings", {})
        pct = rec.get("pct", 20)
        actions.append(
            {
                "title": "保护储蓄仓占比",
                "body": (
                    f"储蓄仓本月额度 {savings['limit']:.0f} 元、已用 {savings['spent']:.0f} 元；"
                    f"下月建议占比不低于 {pct:.0f}%，非必要不挪用。"
                )[:160],
                "priority": len(actions) + 1,
                "bucket": "savings",
                "action_type": "protect_savings",
            }
        )
    fallback_bucket = stats["buckets"][0]["bucket"] if stats["buckets"] else "daily_food"
    while len(actions) < 3:
        actions.append(
            {
                "title": "按推荐比例完成下月分仓",
                "body": "打开分仓页切换「按百分比」，套用分析推荐后保存，保持零基合计等于收入。",
                "priority": len(actions) + 1,
                "bucket": fallback_bucket,
                "action_type": "track",
            }
        )

    summary = "".join(summary_parts)
    if len(summary) < 40:
        summary = summary + "请结合各仓消费占比调整下月分配。"

    return {
        "summary": summary[:300],
        "bucket_tags": bucket_tags[:20],
        "actions": actions[:3],
        "recommended_allocations": recommended,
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
