from orders import Order, OrderStore
from orders.money import format_cents


def test_upsert_creates():
    s = OrderStore()
    assert s.upsert(Order("A1", "ann", 1000)) is True
    assert s.get("A1").customer == "ann"


def test_upsert_replaces_with_latest_values():
    s = OrderStore()
    s.upsert(Order("A1", "ann", 1000))
    assert s.upsert(Order("A1", "ann", 2500, "changed")) is False
    assert len(s) == 1
    assert s.get("A1").amount_cents == 2500
    assert s.get("A1").note == "changed"


def test_replaced_order_keeps_position():
    s = OrderStore()
    s.upsert(Order("A1", "a", 1))
    s.upsert(Order("B2", "b", 2))
    s.upsert(Order("A1", "a", 3))
    assert [o.order_id for o in s.all()] == ["A1", "B2"]


def test_format_cents():
    assert format_cents(1250) == "12.50"
    assert format_cents(5) == "0.05"
