"""Line pricing."""

from decimal import Decimal

from .rounding import to_cents, to_decimal

CENT = Decimal("0.01")


def line_total(unit_price, qty, discount_pct=0):
    """Total for one invoice line in dollars, as a Decimal with two places.

    `unit_price` may be a str, Decimal, int or float; `discount_pct` is a
    percentage such as 10 or "7.5".
    """
    gross = to_decimal(unit_price) * qty
    net = gross * (Decimal(100) - to_decimal(discount_pct)) / Decimal(100)
    return to_cents(net)
