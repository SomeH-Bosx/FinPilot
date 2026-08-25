from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.timeutil import CN_TZ, parse_dt

_WEEKDAY_CHAR = {
    "一": 0,
    "二": 1,
    "三": 2,
    "四": 3,
    "五": 4,
    "六": 5,
    "日": 6,
    "天": 6,
}

_MEAL_HOURS: list[tuple[tuple[str, ...], int]] = [
    (("早饭", "早餐"), 8),
    (("午饭", "午餐"), 12),
    (("晚饭", "晚餐"), 19),
    (("夜宵",), 22),
]

_TIME_OF_DAY: list[tuple[tuple[str, ...], int]] = [
    (("早上", "清晨"), 8),
    (("上午",), 10),
    (("中午",), 12),
    (("下午",), 15),
    (("傍晚",), 18),
    (("晚上", "晚间"), 20),
    (("深夜",), 23),
]

_DAY_OFFSETS: list[tuple[tuple[str, ...], int]] = [
    (("大前天",), -3),
    (("前天",), -2),
    (("昨天", "昨日"), -1),
    (("今天", "今日"), 0),
]


@dataclass(frozen=True)
class ResolvedTime:
    occurred_at: str
    confidence: float
    source: str  # reference_now | rule
    uncertain: bool = False


def _resolve_hour(text: str) -> int | None:
    for keywords, hour in _MEAL_HOURS:
        if any(k in text for k in keywords):
            return hour
    for keywords, hour in _TIME_OF_DAY:
        if any(k in text for k in keywords):
            return hour
    return None


def _resolve_day_base(local: datetime, text: str) -> datetime | None:
    for keywords, offset in _DAY_OFFSETS:
        if any(k in text for k in keywords):
            day = local + timedelta(days=offset)
            return day.replace(hour=0, minute=0, second=0, microsecond=0)

    if "上周" in text or "上个星期" in text or "上星期" in text:
        m = re.search(r"上(?:个)?(?:星期|周)([一二三四五六日天])", text)
        if m:
            target = _WEEKDAY_CHAR.get(m.group(1))
            if target is not None:
                # Last occurrence of that weekday strictly before this week.
                days_back = (local.weekday() - target) % 7
                if days_back == 0:
                    days_back = 7
                days_back += 7
                base = local - timedelta(days=days_back)
                return base.replace(hour=0, minute=0, second=0, microsecond=0)
        return (local - timedelta(days=7)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    return None


def text_has_time_signal(text: str) -> bool:
    """True when text contains relative date or meal/time-of-day hints."""
    if _resolve_hour(text) is not None:
        return True
    if _resolve_day_base(parse_dt("2026-08-20T12:00:00+08:00"), text) is not None:
        return True
    return False


def resolve_occurred_at(text: str, reference_now: str) -> ResolvedTime:
    """Resolve consumption time from NL text and recording reference."""
    ref = parse_dt(reference_now)
    local = ref.astimezone(CN_TZ).replace(microsecond=0)
    stripped = text.strip()

    hour = _resolve_hour(stripped)
    day_base = _resolve_day_base(local, stripped)
    has_day = day_base is not None

    if not has_day and hour is None:
        return ResolvedTime(
            occurred_at=local.isoformat(),
            confidence=1.0,
            source="reference_now",
            uncertain=False,
        )

    base = day_base if has_day else local.replace(hour=0, minute=0, second=0, microsecond=0)

    if hour is not None:
        result = base.replace(hour=hour, minute=0, second=0, microsecond=0)
        return ResolvedTime(result.isoformat(), 0.92, "rule", False)

    if has_day:
        if "上周" in stripped or "上个星期" in stripped or "上星期" in stripped:
            default_hour = 12
        elif day_base and day_base.date() != local.date():
            default_hour = 19
        else:
            # 「今天」无餐次/时段 → 用记录时刻
            return ResolvedTime(local.isoformat(), 0.9, "rule", False)
        result = base.replace(hour=default_hour, minute=0, second=0, microsecond=0)
        return ResolvedTime(result.isoformat(), 0.88, "rule", False)

    return ResolvedTime(local.isoformat(), 1.0, "reference_now", False)


def merge_occurred_at(
    text: str,
    llm_occurred_at: str | None,
    reference_now: str,
) -> str:
    """Rule + reference_now wins; LLM occurred_at is not trusted for relative phrases."""
    _ = llm_occurred_at
    return resolve_occurred_at(text, reference_now).occurred_at
