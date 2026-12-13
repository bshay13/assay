import doctest
import json

import pytest

from accounts import AccountService, close_account, fetch_account, get_balance
from accounts import api, audit, store
from accounts.context import TRACE


@pytest.fixture(autouse=True)
def _fresh():
    store.reset()
    audit.clear()
    TRACE.clear()


def test_get_balance():
    assert get_balance(1) == 12000


def test_fetch_account_hides_closed():
    with pytest.raises(KeyError):
        fetch_account(3)
    assert fetch_account(3, include_closed=True)["closed"] is True


def test_store_doctests():
    res = doctest.testmod(store)
    assert res.attempted > 0 and res.failed == 0


def test_close_account_audits_extra_fields():
    entry = close_account(2, reason="fraud", ticket="T-9")
    assert entry["extra"] == {"ticket": "T-9"}
    assert store.fetch_account(2, include_closed=True)["closed"] is True


def test_freeze_records_event():
    entry = AccountService().freeze(1, reason="review")
    assert entry["event"] == "frozen"


def test_trace_records_identifier():
    close_account(2)
    assert TRACE == [("close_account", 2)]


def test_audit_wire_format_uses_user_id():
    audit.record("x", 5)
    assert json.loads(audit.dump()) == {
        "event": "x", "user_id": 5, "reason": None, "extra": {}
    }


def test_event_wire_format_uses_user_id():
    assert json.loads(api.serialize_event("login", 9)) == {"event": "login", "user_id": 9}


def test_handle_request_balance():
    out = json.loads(api.handle_request('{"action": "balance", "user_id": 2}'))
    assert out == {"user_id": 2, "result": 550}


def test_handle_request_freeze():
    out = json.loads(api.handle_request('{"action": "freeze", "user_id": 1}'))
    assert out["user_id"] == 1 and out["result"]["event"] == "frozen"
