"""Quick quotes for the sales UI (no invoice object is created)."""

from .pricing import line_total
from .tax import tax_for


def quote_total(unit_price, qty, tax_rate, discount_pct=0):
    """Tax-inclusive price of a single product line, as a Decimal with two places."""
    net = line_total(unit_price, qty, discount_pct)
    return net + tax_for(net, tax_rate)
