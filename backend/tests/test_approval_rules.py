from app.core.money import yuan_to_cents
from app.services.approval import decide_approval


def test_approve_when_plenty_remaining():
    d = decide_approval(
        amount_cents=yuan_to_cents(50),
        remaining_before_cents=yuan_to_cents(200),
        bucket="daily_food",
    )
    assert d.status == "approve"


def test_warn_when_using_most_remaining():
    d = decide_approval(
        amount_cents=yuan_to_cents(85),
        remaining_before_cents=yuan_to_cents(100),
        bucket="daily_food",
    )
    assert d.status == "warn"


def test_reject_when_over_remaining():
    d = decide_approval(
        amount_cents=yuan_to_cents(128),
        remaining_before_cents=yuan_to_cents(40),
        bucket="daily_food",
    )
    assert d.status == "reject"


def test_reject_when_zero_remaining():
    d = decide_approval(
        amount_cents=yuan_to_cents(10),
        remaining_before_cents=0,
        bucket="daily_food",
    )
    assert d.status == "reject"


def test_savings_at_least_warn():
    d = decide_approval(
        amount_cents=yuan_to_cents(10),
        remaining_before_cents=yuan_to_cents(1000),
        bucket="savings",
    )
    assert d.status == "warn"
