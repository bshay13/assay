"""Quick quotes for the sales UI (no invoice object is created)."""

from decimal import Decimal


def quote_total(unit_price, qty, tax_rate, discount_pct=0):
    """Tax-inclusive price of a single product line, as a Decimal with two places."""
    net = float(unit_price) * qty * (1 - float(discount_pct) / 100)
    net = round(net, 2)
    tax = round(net * float(tax_rate), 2)
    return Decimal(str(round(net + tax, 2))).quantize(Decimal("0.01"))
