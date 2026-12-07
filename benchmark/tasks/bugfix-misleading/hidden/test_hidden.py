from decimal import Decimal

from billing import build_invoice, line_total, tax_for
from billing.quotes import quote_total


def test_line_total_half_even_on_exact_decimal_ties():
    for price, expected in [
        ("0.175", "0.18"),
        ("0.165", "0.16"),
        ("2.675", "2.68"),
        ("1.115", "1.12"),
    ]:
        r = line_total(price, 1)
        assert isinstance(r, Decimal)
        assert str(r) == expected, price


def test_line_total_tie_after_multiplying_quantity():
    assert str(line_total("1.005", 3)) == "3.02"


def test_line_total_discount_ties():
    for price, disc, expected in [
        ("0.50", "5", "0.48"),
        ("0.92", "12.5", "0.80"),
        ("1.90", "15", "1.62"),
    ]:
        assert str(line_total(price, 1, disc)) == expected, (price, disc)


def test_line_total_large_amount_keeps_exact_precision():
    assert str(line_total("123456789012.345", 1)) == "123456789012.34"
    assert str(line_total("99999999999.995", 1)) == "100000000000.00"


def test_line_total_negative_credit_is_symmetric():
    assert str(line_total("-0.175", 1)) == "-0.18"
    assert str(line_total("-0.165", 1)) == "-0.16"


def test_tax_half_even_ties():
    for amount, rate, expected in [
        ("2.50", "0.05", "0.12"),
        ("10.00", "0.0825", "0.82"),
        ("0.50", "0.05", "0.02"),
    ]:
        assert str(tax_for(amount, rate)) == expected, (amount, rate)
    # non-ties unchanged, Decimal rate accepted
    assert str(tax_for("100.10", Decimal("0.0725"))) == "7.26"
    assert str(tax_for("19.99", "0.07")) == "1.40"


def test_tax_negative_refund_is_symmetric():
    assert str(tax_for("-2.50", "0.05")) == "-0.12"


def test_tax_large_amount_tie():
    assert str(tax_for("1000000000.50", "0.05")) == "50000000.02"


def test_invoice_uses_half_even_for_lines_and_tax():
    inv = build_invoice(
        [
            {"unit_price": "0.50", "qty": 1, "discount_pct": 5},
            {"unit_price": "2.02", "qty": 1},
        ],
        "0.05",
    )
    assert inv == {"subtotal": "2.50", "tax": "0.12", "total": "2.62"}


def test_invoice_tax_tie_on_subtotal():
    inv = build_invoice([{"unit_price": "10.00", "qty": 1}], "0.0825")
    assert inv == {"subtotal": "10.00", "tax": "0.82", "total": "10.82"}


def test_quote_uses_half_even_for_net_and_tax():
    assert str(quote_total("0.175", 1, "0")) == "0.18"
    assert str(quote_total("10.00", 1, "0.0825")) == "10.82"


def test_quote_matches_invoice_for_single_line():
    for price, qty, disc, rate in [
        ("2.50", 1, "0", "0.05"),
        ("0.50", 1, "5", "0.05"),
        ("2.675", 3, "0", "0.0825"),
        ("19.99", 7, "12.5", "0.0725"),
    ]:
        inv = build_invoice(
            [{"unit_price": price, "qty": qty, "discount_pct": disc}], rate
        )
        assert str(quote_total(price, qty, rate, disc)) == inv["total"], price
