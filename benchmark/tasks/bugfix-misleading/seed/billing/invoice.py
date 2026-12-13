"""Invoice assembly."""

from decimal import Decimal

from .pricing import line_total
from .tax import tax_for


def build_invoice(lines, tax_rate):
    """Price each line, then charge tax once on the subtotal.

    `lines` is a list of dicts with `unit_price`, `qty` and optional
    `discount_pct`. All amounts in the result are strings with two decimals.
    """
    totals = [
        line_total(ln["unit_price"], ln["qty"], ln.get("discount_pct", 0))
        for ln in lines
    ]
    # Summing Decimals is exact, so no rounding happens at this step.
    subtotal = sum(totals, Decimal("0.00"))
    tax = tax_for(subtotal, tax_rate)
    return {
        "subtotal": str(subtotal),
        "tax": str(tax),
        "total": str(subtotal + tax),
    }
