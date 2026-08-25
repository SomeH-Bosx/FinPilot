from app.core.timeutil import parse_dt
from app.services.time_resolve import merge_occurred_at, resolve_occurred_at

REF = "2026-08-25T10:30:00+08:00"


def test_yesterday_dinner():
    r = resolve_occurred_at("昨天晚饭火锅 128", REF)
    assert r.source == "rule"
    assert r.occurred_at.startswith("2026-08-24T19:00:00")


def test_yesterday_without_meal():
    r = resolve_occurred_at("昨天美团外卖 45", REF)
    assert r.occurred_at.startswith("2026-08-24T19:00:00")


def test_dinner_today():
    r = resolve_occurred_at("晚饭火锅 120", REF)
    assert r.occurred_at.startswith("2026-08-25T19:00:00")


def test_lunch_today():
    r = resolve_occurred_at("今天午饭沙县 18", REF)
    assert r.occurred_at.startswith("2026-08-25T12:00:00")


def test_no_date_uses_reference_now():
    r = resolve_occurred_at("咖啡 32", REF)
    assert r.source == "reference_now"
    assert r.occurred_at == REF


def test_day_before_yesterday():
    r = resolve_occurred_at("前天买书 59", REF)
    assert r.occurred_at.startswith("2026-08-23T19:00:00")


def test_today_without_meal_keeps_recording_time():
    r = resolve_occurred_at("今天咖啡 32", REF)
    assert r.occurred_at == REF


def test_merge_prefers_rule_over_llm_now():
    merged = merge_occurred_at(
        "昨天外卖 45",
        "2026-08-25T10:30:00+08:00",
        REF,
    )
    assert merged.startswith("2026-08-24T19:00:00")


def test_merge_no_signal_uses_reference():
    merged = merge_occurred_at(
        "滴滴 35",
        "2026-08-25T09:00:00+08:00",
        REF,
    )
    assert merged == REF


def test_last_week():
    r = resolve_occurred_at("上周咖啡", REF)
    assert r.occurred_at.startswith("2026-08-18T12:00:00")
