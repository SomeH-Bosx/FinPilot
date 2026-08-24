from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone

from app.core.errors import AppError, NotFoundError, ValidationAppError

DEFAULT_KEYWORDS: dict[str, list[str]] = {
    "daily_food": [
        "午饭",
        "晚饭",
        "早餐",
        "外卖",
        "美团",
        "咖啡",
        "火锅",
        "沙县",
        "地铁",
        "滴滴",
        "打车",
        "公交",
        "买菜",
    ],
    "entertainment": ["电影", "游戏", "聚餐", "娱乐", "KTV"],
    "shopping": ["衣服", "网购", "数码", "拼多多", "淘宝", "京东"],
    "education": ["书", "课", "考试", "学费", "网课"],
    "savings": ["余额宝", "存款", "储蓄", "不花"],
}

_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,31}$")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _parse_keywords(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [str(x) for x in data if str(x).strip()]
    except json.JSONDecodeError:
        pass
    return [p.strip() for p in raw.split(",") if p.strip()]


def _dump_keywords(keywords: list[str] | None) -> str | None:
    if not keywords:
        return None
    cleaned = [k.strip() for k in keywords if k and k.strip()]
    return json.dumps(cleaned, ensure_ascii=False) if cleaned else None


def row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "code": row["code"],
        "label": row["name_zh"] if "name_zh" in row.keys() else row["label"],
        "name_zh": row["name_zh"] if "name_zh" in row.keys() else row["label"],
        "sort_order": int(row["sort_order"]),
        "is_system": bool(row["is_system"]) if "is_system" in row.keys() else False,
        "is_active": bool(row["is_active"]) if "is_active" in row.keys() else True,
        "keywords": _parse_keywords(row["keywords"] if "keywords" in row.keys() else None),
    }


def list_bucket_catalog(
    db: sqlite3.Connection,
    *,
    include_inactive: bool = False,
) -> list[dict]:
    sql = """
        SELECT code, name_zh, sort_order, is_system, is_active, keywords
        FROM budget_buckets
    """
    if not include_inactive:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY sort_order, code"
    return [row_to_dict(r) for r in db.execute(sql)]


def get_bucket(db: sqlite3.Connection, code: str) -> dict | None:
    row = db.execute(
        """
        SELECT code, name_zh, sort_order, is_system, is_active, keywords
        FROM budget_buckets WHERE code = ?
        """,
        (code,),
    ).fetchone()
    return row_to_dict(row) if row else None


def _bucket_in_use(db: sqlite3.Connection, code: str) -> bool:
    tx = db.execute(
        "SELECT 1 FROM transactions WHERE bucket_code = ? LIMIT 1", (code,)
    ).fetchone()
    if tx:
        return True
    alloc = db.execute(
        "SELECT 1 FROM income_allocations WHERE bucket_code = ? LIMIT 1", (code,)
    ).fetchone()
    return alloc is not None


def _slugify(name: str) -> str:
    # Prefer pinyin-free ascii: custom_<normalized>
    base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not base or not base[0].isalpha():
        base = f"b_{base}" if base else "bucket"
    base = base[:24]
    return f"custom_{base}"


def create_bucket(
    db: sqlite3.Connection,
    *,
    name_zh: str,
    code: str | None = None,
    sort_order: int | None = None,
    keywords: list[str] | None = None,
) -> dict:
    name = name_zh.strip()
    if not name:
        raise ValidationAppError("name_zh is required")

    if code:
        code = code.strip().lower()
        if not _CODE_RE.match(code):
            raise ValidationAppError(
                "code must be 2-32 chars: lowercase letter, then [a-z0-9_]"
            )
    else:
        code = _slugify(name)
        # ensure uniqueness
        n = 1
        candidate = code
        while get_bucket(db, candidate):
            n += 1
            candidate = f"{code}_{n}"[:32]
        code = candidate

    if get_bucket(db, code):
        raise ValidationAppError(f"Bucket code already exists: {code}")

    if sort_order is None:
        row = db.execute(
            "SELECT COALESCE(MAX(sort_order), 0) AS m FROM budget_buckets"
        ).fetchone()
        sort_order = int(row["m"]) + 1

    db.execute(
        """
        INSERT INTO budget_buckets
            (code, name_zh, sort_order, is_system, is_active, keywords, created_at)
        VALUES (?, ?, ?, 0, 1, ?, ?)
        """,
        (code, name, sort_order, _dump_keywords(keywords), _utc_now_iso()),
    )
    created = get_bucket(db, code)
    assert created is not None
    return created


def update_bucket(
    db: sqlite3.Connection,
    code: str,
    *,
    name_zh: str | None = None,
    sort_order: int | None = None,
    keywords: list[str] | None = None,
    is_active: bool | None = None,
) -> dict:
    existing = get_bucket(db, code)
    if existing is None:
        raise NotFoundError(f"Bucket not found: {code}")

    if is_active is False and existing["is_system"] and code == "savings":
        # Allow deactivating non-critical system buckets except we allow all system
        # rename/deactivate except hard delete; savings can stay active preferred
        pass

    fields: list[str] = []
    values: list = []
    if name_zh is not None:
        name = name_zh.strip()
        if not name:
            raise ValidationAppError("name_zh cannot be empty")
        fields.append("name_zh = ?")
        values.append(name)
    if sort_order is not None:
        fields.append("sort_order = ?")
        values.append(sort_order)
    if keywords is not None:
        fields.append("keywords = ?")
        values.append(_dump_keywords(keywords))
    if is_active is not None:
        fields.append("is_active = ?")
        values.append(1 if is_active else 0)

    if not fields:
        return existing

    values.append(code)
    db.execute(
        f"UPDATE budget_buckets SET {', '.join(fields)} WHERE code = ?",
        values,
    )
    updated = get_bucket(db, code)
    assert updated is not None
    return updated


def delete_or_deactivate_bucket(db: sqlite3.Connection, code: str) -> dict:
    existing = get_bucket(db, code)
    if existing is None:
        raise NotFoundError(f"Bucket not found: {code}")
    if existing["is_system"]:
        raise AppError(
            "FORBIDDEN",
            "System buckets cannot be deleted",
            status_code=403,
        )
    if _bucket_in_use(db, code):
        db.execute(
            "UPDATE budget_buckets SET is_active = 0 WHERE code = ?", (code,)
        )
        updated = get_bucket(db, code)
        assert updated is not None
        return {"action": "deactivated", "bucket": updated}
    db.execute("DELETE FROM budget_buckets WHERE code = ?", (code,))
    return {"action": "deleted", "bucket": existing}


def active_bucket_codes(db: sqlite3.Connection) -> list[str]:
    return [b["code"] for b in list_bucket_catalog(db, include_inactive=False)]


def keyword_map(db: sqlite3.Connection) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for b in list_bucket_catalog(db, include_inactive=False):
        kws = b["keywords"] or DEFAULT_KEYWORDS.get(b["code"], [])
        result[b["code"]] = kws
    return result


def build_bucket_hint(db: sqlite3.Connection) -> str:
    parts = []
    for b in list_bucket_catalog(db, include_inactive=False):
        kws = b["keywords"] or DEFAULT_KEYWORDS.get(b["code"], [])
        sample = "、".join(kws[:4]) if kws else b["label"]
        parts.append(f"{sample}→{b['code']}")
    joined = "；".join(parts) if parts else "使用活跃预算仓 code"
    return f"仓映射：{joined}。"
