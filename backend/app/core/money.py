"""Exact integer-paisa and Decimal arithmetic helpers. Never use binary floats for money."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union

NumberLike = Union[int, str, Decimal, float]


def to_decimal(value: NumberLike, places: int = 4) -> Decimal:
    """Convert any numeric input safely via string to quantized Decimal."""
    d = Decimal(str(value))
    q = Decimal(10) ** -places
    return d.quantize(q, rounding=ROUND_HALF_UP)


def rupees_to_paise(rupees: NumberLike) -> int:
    """Convert rupee amount (e.g. '45.50' or 187.5) to exact integer paise."""
    d = Decimal(str(rupees)) * Decimal("100")
    return int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def paise_to_rupees(paise: int) -> Decimal:
    """Convert integer paise to Decimal rupees with 2 decimal places."""
    return (Decimal(paise) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def paise_to_float(paise: int) -> float:
    """Only for JSON serialization after exact integer-paisa math is complete."""
    return float(paise_to_rupees(paise))


def mul_qty_rate_paise(qty: NumberLike, rate_paise: int) -> int:
    """Multiply a Decimal quantity by an integer-paisa rate and round half-up to integer paise."""
    d_qty = Decimal(str(qty))
    d_total = d_qty * Decimal(rate_paise)
    return int(d_total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def pct_of_paise(amount_paise: int, pct: NumberLike) -> int:
    """Calculate percentage of an integer-paisa amount with half-up rounding."""
    d = Decimal(amount_paise) * Decimal(str(pct)) / Decimal("100")
    return int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
