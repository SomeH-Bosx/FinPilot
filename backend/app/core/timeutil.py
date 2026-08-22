from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

CN_TZ = ZoneInfo("Asia/Shanghai")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_dt(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=CN_TZ)
    return dt


def month_key(dt: datetime) -> str:
    local = dt.astimezone(CN_TZ)
    return f"{local.year:04d}-{local.month:02d}"


def month_bounds(month: str) -> tuple[str, str]:
    """Return [start, end) ISO strings in Asia/Shanghai for YYYY-MM."""
    year_s, month_s = month.split("-")
    year, mon = int(year_s), int(month_s)
    start = datetime(year, mon, 1, tzinfo=CN_TZ)
    if mon == 12:
        end = datetime(year + 1, 1, 1, tzinfo=CN_TZ)
    else:
        end = datetime(year, mon + 1, 1, tzinfo=CN_TZ)
    return start.isoformat(), end.isoformat()


def month_from_occurred(occurred_at: str) -> str:
    return month_key(parse_dt(occurred_at))


def default_reference_now() -> str:
    return datetime.now(CN_TZ).replace(microsecond=0).isoformat()


def relative_day(reference: datetime, *, days: int, hour: int = 12) -> str:
    local = reference.astimezone(CN_TZ) + timedelta(days=days)
    local = local.replace(hour=hour, minute=0, second=0, microsecond=0)
    return local.isoformat()
