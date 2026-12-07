import pytest

from orders import Order, OrderStore
from orders.importer import import_orders

HEADER = "order_id,customer,amount,note\n"


def write(tmp_path, text, name="orders.csv", encoding="utf-8"):
    p = tmp_path / name
    p.write_bytes(text.encode(encoding) if isinstance(text, str) else text)
    return p


def snapshot(store):
    return [(o.order_id, o.customer, o.amount_cents, o.note) for o in store.all()]


def test_imports_rows_and_returns_empty_error_list(tmp_path):
    p = write(tmp_path, HEADER + "A1,ann,10.00,first\nB2,bob,5,\n")
    s = OrderStore()
    errors = import_orders(p, s)
    assert errors == []
    assert snapshot(s) == [("A1", "ann", 1000, "first"), ("B2", "bob", 500, "")]


def test_amounts_are_parsed_exactly_to_cents(tmp_path):
    cases = {
        "12": 1200,
        "12.5": 1250,
        "12.50": 1250,
        "0.07": 7,
        "0.29": 29,
        "1.15": 115,
        "19.99": 1999,
        "0": 0,
        "0.00": 0,
        "12345678.90": 1234567890,
    }
    rows = "".join(f"O{i},c,{amt},\n" for i, amt in enumerate(cases))
    s = OrderStore()
    assert import_orders(write(tmp_path, HEADER + rows), s) == []
    got = {o.order_id: o.amount_cents for o in s.all()}
    assert got == {f"O{i}": cents for i, cents in enumerate(cases.values())}


def test_reimporting_same_file_is_idempotent_and_updates_in_place(tmp_path):
    p = write(tmp_path, HEADER + "A1,ann,10.00,\nB2,bob,5.00,\n")
    s = OrderStore()
    import_orders(p, s)
    before = snapshot(s)
    assert import_orders(p, s) == []
    assert snapshot(s) == before and len(s) == 2
    p2 = write(tmp_path, HEADER + "A1,ann,11.00,changed\nB2,bob,5.00,\n", "again.csv")
    import_orders(p2, s)
    assert len(s) == 2
    assert snapshot(s)[0] == ("A1", "ann", 1100, "changed")


def test_preexisting_orders_not_in_file_are_left_alone(tmp_path):
    s = OrderStore()
    s.upsert(Order("Z9", "zed", 99))
    import_orders(write(tmp_path, HEADER + "A1,ann,1.00,\n"), s)
    assert [o.order_id for o in s.all()] == ["Z9", "A1"]


def test_duplicate_order_id_in_file_last_wins_first_position_kept(tmp_path):
    text = HEADER + "A1,ann,1.00,one\nB2,bob,2.00,\nA1,ann,3.00,three\n"
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert errors == []
    assert snapshot(s) == [("A1", "ann", 300, "three"), ("B2", "bob", 200, "")]


def test_malformed_duplicate_does_not_clobber_earlier_valid_row(tmp_path):
    text = HEADER + "A1,ann,1.00,ok\nA1,ann,oops,bad\n"
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert [e[0] for e in errors] == [3]
    assert snapshot(s) == [("A1", "ann", 100, "ok")]


def test_utf8_bom_and_crlf_file(tmp_path):
    text = "﻿" + HEADER.replace("\n", "\r\n") + "A1,ann,1.00,x\r\nB2,bob,2.00,y\r\n"
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert errors == []
    assert [o.order_id for o in s.all()] == ["A1", "B2"]


def test_quoted_fields_with_commas_quotes_and_newlines(tmp_path):
    text = (
        HEADER
        + 'A1,"Doe, Jane",10.00,"line1\nline2"\n'
        + 'B2,bob,2.00,"say ""hi"", ok"\n'
    )
    s = OrderStore()
    assert import_orders(write(tmp_path, text), s) == []
    a, b = s.all()
    assert a.customer == "Doe, Jane" and a.note == "line1\nline2"
    assert b.note == 'say "hi", ok'


def test_line_numbers_are_physical_lines_start_of_row(tmp_path):
    text = (
        HEADER  # line 1
        + 'A1,ann,1.00,"multi\nline\nnote"\n'  # lines 2-4
        + "B2,bob,bad,\n"  # line 5
        + "\n"  # line 6 (blank, ignored)
        + 'C3,cy,-1.00,"x\ny"\n'  # lines 7-8, malformed, reported at 7
        + "D4,dee,4.00,\n"  # line 9
        + "E5,eve\n"  # line 10 too few fields
    )
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert [e[0] for e in errors] == [5, 7, 10]
    assert all(isinstance(e, tuple) and len(e) == 2 and isinstance(e[1], str) for e in errors)
    assert [o.order_id for o in s.all()] == ["A1", "D4"]


def test_line_numbers_with_bom_and_crlf(tmp_path):
    text = "﻿" + HEADER + "A1,ann,x,\n"
    text = text.replace("\n", "\r\n")
    errors = import_orders(write(tmp_path, text), OrderStore())
    assert [e[0] for e in errors] == [2]


def test_invalid_amounts_are_rejected(tmp_path):
    bad = ["-5.00", "-0.01", "1.234", "abc", "", "NaN", "Infinity", "inf", "1.2.3"]
    rows = "".join(f"B{i},c,{a},\n" for i, a in enumerate(bad))
    text = HEADER + rows + "OK,c,0.01,\n"
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert [e[0] for e in errors] == list(range(2, 2 + len(bad)))
    assert [o.order_id for o in s.all()] == ["OK"]


def test_wrong_field_count_and_blank_order_id_are_malformed(tmp_path):
    text = HEADER + "A1,ann,1.00,n,extra\n,ann,1.00,n\nB2,bob\nC3,cy,3.00,\n"
    s = OrderStore()
    errors = import_orders(write(tmp_path, text), s)
    assert [e[0] for e in errors] == [2, 3, 4]
    assert snapshot(s) == [("C3", "cy", 300, "")]


def test_columns_matched_by_name_in_any_order_and_note_optional(tmp_path):
    s = OrderStore()
    p = write(tmp_path, "amount,order_id,customer\n7.25,A1,ann\n")
    assert import_orders(p, s) == []
    assert snapshot(s) == [("A1", "ann", 725, "")]


def test_missing_file_raises_and_store_untouched(tmp_path):
    s = OrderStore()
    s.upsert(Order("Z9", "zed", 99))
    with pytest.raises(OSError):
        import_orders(tmp_path / "nope.csv", s)
    with pytest.raises(OSError):
        import_orders(tmp_path, s)  # a directory
    assert snapshot(s) == [("Z9", "zed", 99, "")]


def test_decode_failure_after_many_rows_leaves_store_untouched(tmp_path):
    good = "".join(f"G{i},c,1.00,\n" for i in range(20000)).encode()
    data = HEADER.encode() + good + b"BAD,c\xff\xfe,2.00,\n"
    s = OrderStore()
    s.upsert(Order("Z9", "zed", 99))
    with pytest.raises((OSError, ValueError)):
        import_orders(write(tmp_path, data), s)
    assert snapshot(s) == [("Z9", "zed", 99, "")]
