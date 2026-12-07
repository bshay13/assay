"""Sales tax."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def tax_for(amount, rate):
    """Tax on `amount` at `rate` (e.g. "0.0825"), as a Decimal with two places."""
    amount = Decimal(str(amount))
    rate = Decimal(str(rate))
    return (amount * rate).quantize(CENT, rounding=ROUND_HALF_UP)
