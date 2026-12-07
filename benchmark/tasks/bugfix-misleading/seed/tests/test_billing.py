from decimal import Decimal

from billing import build_invoice, line_total, tax_for
from billing.quotes import quote_total


def test_line_total_basic():
    assert str(line_total("19.99", 3)) == "59.97"


def test_line_total_discount():
    assert str(line_total("10.00", 2, 25)) == "15.00"


def test_line_total_accepts_decimal():
    assert line_total(Decimal("4.50"), 2) == Decimal("9.00")


def test_tax_basic():
    assert str(tax_for("100.00", "0.0825")) == "8.25"


def test_tax_rounds_to_cents():
    assert str(tax_for("19.99", "0.07")) == "1.40"


def test_invoice_totals_are_strings_with_two_decimals():
    inv = build_invoice(
        [{"unit_price": "19.99", "qty": 2}, {"unit_price": "5.00", "qty": 1}],
        "0.10",
    )
    assert inv == {"subtotal": "44.98", "tax": "4.50", "total": "49.48"}


def test_invoice_sums_lines_exactly():
    lines = [{"unit_price": "0.10", "qty": 1}] * 3
    assert build_invoice(lines, "0")["subtotal"] == "0.30"


def test_quote_total():
    assert str(quote_total("20.00", 1, "0.10")) == "22.00"
