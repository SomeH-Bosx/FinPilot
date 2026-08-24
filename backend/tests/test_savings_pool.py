from app.core.money import yuan_to_cents
from app.services.savings_pool import compute_savings_pool, effective_remaining_before_cents


def test_disposable_equals_income_minus_savings():
    pool = compute_savings_pool(
        income_cents=yuan_to_cents(10000),
        savings_locked_cents=yuan_to_cents(4000),
        expense_total_cents=0,
        savings_spent_cents=0,
    )
    assert pool["disposable_total_cents"] == yuan_to_cents(6000)
    assert pool["disposable_remaining_cents"] == yuan_to_cents(6000)
    assert pool["savings_tapped"] is False


def test_savings_tapped_when_expense_exceeds_disposable():
    pool = compute_savings_pool(
        income_cents=yuan_to_cents(10000),
        savings_locked_cents=yuan_to_cents(4000),
        expense_total_cents=yuan_to_cents(6500),
        savings_spent_cents=0,
    )
    assert pool["savings_tapped"] is True
    assert pool["savings_tapped_cents"] == yuan_to_cents(500)
    assert pool["disposable_remaining_cents"] == -yuan_to_cents(500)


def test_savings_tapped_formula_income_minus_expense_lt_locked():
    income = yuan_to_cents(10000)
    locked = yuan_to_cents(4000)
    expense = yuan_to_cents(7000)
    pool = compute_savings_pool(
        income_cents=income,
        savings_locked_cents=locked,
        expense_total_cents=expense,
        savings_spent_cents=0,
    )
    assert income - expense < locked
    assert pool["savings_tapped_cents"] == yuan_to_cents(1000)


def test_non_savings_approval_capped_by_disposable_pool():
    pool = compute_savings_pool(
        income_cents=yuan_to_cents(10000),
        savings_locked_cents=yuan_to_cents(4000),
        expense_total_cents=yuan_to_cents(5800),
        savings_spent_cents=0,
    )
    remaining = effective_remaining_before_cents(
        bucket="daily_food",
        bucket_limit_cents=yuan_to_cents(3000),
        bucket_spent_cents=yuan_to_cents(2800),
        pool=pool,
    )
    assert remaining == yuan_to_cents(200)


def test_savings_bucket_not_capped_by_disposable_pool():
    pool = compute_savings_pool(
        income_cents=yuan_to_cents(10000),
        savings_locked_cents=yuan_to_cents(4000),
        expense_total_cents=yuan_to_cents(6500),
        savings_spent_cents=0,
    )
    remaining = effective_remaining_before_cents(
        bucket="savings",
        bucket_limit_cents=yuan_to_cents(4000),
        bucket_spent_cents=0,
        pool=pool,
    )
    assert remaining == yuan_to_cents(4000)
