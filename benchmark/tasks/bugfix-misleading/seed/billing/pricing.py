"""Line pricing."""

from decimal import Decimal

CENT = Decimal("0.01")


def line_total(unit_price, qty, discount_pct=0):
    """Total for one invoice line in dollars, as a Decimal with two places.

    `unit_price` may be a str, Decimal, int or float; `discount_pct` is a
    percentage such as 10 or "7.5".
    """
    gross = float(unit_price) * qty
    net = gross * (1 - float(discount_pct) / 100)
    return Decimal(str(round(net, 2))).quantize(CENT)
