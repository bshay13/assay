"""Load orders from a CSV export into an OrderStore."""

import csv
import re

from .models import Order

_AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def parse_amount(text):
    """Parse a non-negative decimal string with at most two decimals into cents."""
    text = text.strip()
    if not _AMOUNT.fullmatch(text):
        raise ValueError(f"invalid amount {text!r}")
    whole, _, frac = text.partition(".")
    return int(whole) * 100 + int(frac.ljust(2, "0") or 0)


def import_orders(path, store):
    """Upsert every well-formed row of the CSV at `path` into `store`.

    Returns a list of (line_number, message) for each skipped row, where the line
    number is the 1-based line on which the row starts (the header is line 1).
    The store is only touched after the whole file has been read successfully.
    """
    parsed = []
    errors = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if header is None:
            return errors
        cols = [h.strip() for h in header]
        for required in ("order_id", "customer", "amount"):
            if required not in cols:
                raise ValueError(f"missing column {required!r}")
        idx = {name: i for i, name in enumerate(cols)}
        prev = reader.line_num
        for row in reader:
            line_no = prev + 1
            prev = reader.line_num
            if not row:
                continue
            if len(row) != len(cols):
                errors.append((line_no, f"expected {len(cols)} fields, got {len(row)}"))
                continue
            order_id = row[idx["order_id"]].strip()
            if not order_id:
                errors.append((line_no, "blank order_id"))
                continue
            try:
                cents = parse_amount(row[idx["amount"]])
            except ValueError as exc:
                errors.append((line_no, str(exc)))
                continue
            note = row[idx["note"]] if "note" in idx else ""
            parsed.append(Order(order_id, row[idx["customer"]], cents, note))
    for order in parsed:
        store.upsert(order)
    return errors
