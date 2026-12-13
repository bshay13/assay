"""Sales tax."""

from decimal import Decimal

from .rounding import to_cents, to_decimal

CENT = Decimal("0.01")


def tax_for(amount, rate):
    """Tax on `amount` at `rate` (e.g. "0.0825"), as a Decimal with two places."""
    return to_cents(to_decimal(amount) * to_decimal(rate))
