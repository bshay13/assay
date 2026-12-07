"""The one place money is rounded: half-even to the cent, on exact Decimals."""

from decimal import ROUND_HALF_EVEN, Decimal

CENT = Decimal("0.01")


def to_decimal(value):
    return value if isinstance(value, Decimal) else Decimal(str(value))


def to_cents(amount):
    return to_decimal(amount).quantize(CENT, rounding=ROUND_HALF_EVEN)
