from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


def yuan_to_cents(yuan: float | int | str | Decimal) -> int:
    d = Decimal(str(yuan)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(d * 100)


def cents_to_yuan(cents: int) -> float:
    return float(Decimal(cents) / Decimal(100))
