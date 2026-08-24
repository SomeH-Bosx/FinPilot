from __future__ import annotations

from app.core.money import cents_to_yuan


def compute_savings_pool(
    *,
    income_cents: int,
    savings_locked_cents: int,
    expense_total_cents: int,
    savings_spent_cents: int,
) -> dict[str, int | bool]:
    """Forced savings: disposable = income - savings_locked.

    When expense_total > disposable_total, savings has been tapped:
      savings_tapped = expense_total - disposable_total
    """
    disposable_total_cents = max(0, income_cents - savings_locked_cents)
    non_savings_spent_cents = max(0, expense_total_cents - savings_spent_cents)
    disposable_remaining_cents = disposable_total_cents - non_savings_spent_cents
    savings_tapped_cents = max(0, expense_total_cents - disposable_total_cents)
    return {
        "income_cents": income_cents,
        "savings_locked_cents": savings_locked_cents,
        "disposable_total_cents": disposable_total_cents,
        "expense_total_cents": expense_total_cents,
        "savings_spent_cents": savings_spent_cents,
        "non_savings_spent_cents": non_savings_spent_cents,
        "disposable_remaining_cents": disposable_remaining_cents,
        "savings_tapped_cents": savings_tapped_cents,
        "savings_tapped": savings_tapped_cents > 0,
    }


def savings_pool_to_api(raw: dict[str, int | bool]) -> dict:
    return {
        "savings_locked": cents_to_yuan(int(raw["savings_locked_cents"])),
        "disposable_total": cents_to_yuan(int(raw["disposable_total_cents"])),
        "disposable_spent": cents_to_yuan(int(raw["non_savings_spent_cents"])),
        "disposable_remaining": cents_to_yuan(int(raw["disposable_remaining_cents"])),
        "savings_tapped": bool(raw["savings_tapped"]),
        "savings_tapped_amount": cents_to_yuan(int(raw["savings_tapped_cents"])),
        "savings_spent": cents_to_yuan(int(raw["savings_spent_cents"])),
    }


def effective_remaining_before_cents(
    *,
    bucket: str,
    bucket_limit_cents: int,
    bucket_spent_cents: int,
    pool: dict[str, int | bool],
) -> int:
    """Approval remaining: non-savings capped by disposable pool; savings uses bucket."""
    bucket_remaining = bucket_limit_cents - bucket_spent_cents
    if bucket == "savings" or int(pool["savings_locked_cents"]) <= 0:
        return bucket_remaining
    pool_remaining = int(pool["disposable_remaining_cents"])
    return min(bucket_remaining, pool_remaining)
