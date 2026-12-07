import doctest
import inspect
import json
import warnings

import pytest

from accounts import AccountService, api, audit, service, store
from accounts.context import TRACE


@pytest.fixture(autouse=True)
def _fresh():
    store.reset()
    audit.clear()
    TRACE.clear()


def _no_warnings():
    cm = warnings.catch_warnings()
    cm.__enter__()
    warnings.simplefilter("error")
    return cm


# (callable, index of the identifier among the signature's parameters)
SIGNATURES = [
    (store.get_balance, 0),
    (store.fetch_account, 0),
    (store.mark_closed, 0),
    (store.mark_frozen, 0),
    (audit.record, 1),
    (service.close_account, 0),
    (AccountService.balance, 1),
    (AccountService.freeze, 1),
    (AccountService.close, 1),
    (api.serialize_event, 1),
]


def test_signatures_expose_account_id_in_original_position():
    for fn, idx in SIGNATURES:
        params = list(inspect.signature(fn).parameters)
        assert params[idx] == "account_id", (fn.__qualname__, params)


def test_new_keyword_works_without_warnings():
    cm = _no_warnings()
    try:
        assert store.get_balance(account_id=1) == 12000
        assert store.fetch_account(account_id=2)["balance"] == 550
        store.mark_frozen(account_id=1)
        assert AccountService().balance(account_id=2) == 550
        assert AccountService().freeze(account_id=2)["user_id"] == 2
        assert api.serialize_event("e", account_id=4) == '{"event": "e", "user_id": 4}'
        assert audit.record("e", account_id=7)["user_id"] == 7
    finally:
        cm.__exit__(None, None, None)


def test_legacy_keyword_still_works_and_warns_for_every_function():
    svc = AccountService()
    calls = [
        lambda: store.get_balance(user_id=1),
        lambda: store.fetch_account(user_id=1, include_closed=True),
        lambda: store.mark_frozen(user_id=2),
        lambda: store.mark_closed(user_id=2),
        lambda: audit.record("e", user_id=2),
        lambda: service.close_account(user_id=1, reason="r"),
        lambda: svc.balance(user_id=1),
        lambda: svc.freeze(user_id=1),
        lambda: svc.close(user_id=1),
        lambda: api.serialize_event("e", user_id=3),
    ]
    for call in calls:
        with pytest.warns(DeprecationWarning):
            call()
    assert store.get_balance(1) == 12000


def test_legacy_keyword_results_match_new_keyword():
    with pytest.warns(DeprecationWarning):
        old = store.get_balance(user_id=2)
    assert old == store.get_balance(account_id=2) == 550
    with pytest.warns(DeprecationWarning):
        ev = api.serialize_event("e", user_id=3)
    assert json.loads(ev) == {"event": "e", "user_id": 3}


def test_warning_is_attributed_to_the_caller():
    svc = AccountService()
    for call in (
        lambda: store.get_balance(user_id=1),
        lambda: service.close_account(user_id=2),
        lambda: svc.freeze(user_id=1),
    ):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            call()
        dep = [x for x in w if issubclass(x.category, DeprecationWarning)]
        assert dep, "no DeprecationWarning"
        assert dep[0].filename == __file__, dep[0].filename


def test_positional_calls_still_work_including_through_wrapper():
    assert store.get_balance(1) == store.get_balance(account_id=1) == 12000
    svc = AccountService()
    entry = svc.freeze(2, "because")
    assert entry["user_id"] == 2 and entry["reason"] == "because"
    assert store.fetch_account(2)["frozen"] is True
    assert audit.record("e", 5)["user_id"] == 5


def test_legacy_alias_does_not_leak_into_forwarded_kwargs():
    with pytest.warns(DeprecationWarning):
        entry = service.close_account(user_id=2, reason="r", note="n")
    assert entry["extra"] == {"note": "n"}
    entry = service.close_account(account_id=1, note="m")
    assert entry["extra"] == {"note": "m"}
    store.reset()
    with pytest.warns(DeprecationWarning):
        entry = AccountService().close(user_id=2, ticket="T")
    assert entry["extra"] == {"ticket": "T"}


def test_trace_records_identifier_for_every_calling_style():
    service.close_account(1)
    service.close_account(account_id=2)
    with pytest.warns(DeprecationWarning):
        service.close_account(user_id=3)
    assert TRACE == [
        ("close_account", 1),
        ("close_account", 2),
        ("close_account", 3),
    ]


def test_handle_request_does_not_trigger_deprecation_and_keeps_wire_format():
    cm = _no_warnings()
    try:
        assert store.get_balance(account_id=1) == 12000
        bal = json.loads(api.handle_request('{"action": "balance", "user_id": 2}'))
        assert bal == {"user_id": 2, "result": 550}
        fr = json.loads(api.handle_request('{"action": "freeze", "user_id": 1}'))
        assert fr["user_id"] == 1 and fr["result"]["event"] == "frozen"
        cl = json.loads(api.handle_request('{"action": "close", "user_id": 2}'))
        assert cl["user_id"] == 2
        assert cl["result"]["extra"] == {}
        assert "account_id" not in json.dumps(cl)
    finally:
        cm.__exit__(None, None, None)


def test_audit_and_event_wire_format_keep_user_id():
    audit.record("x", account_id=5, reason="r")
    line = json.loads(audit.dump())
    assert line == {"event": "x", "user_id": 5, "reason": "r", "extra": {}}
    assert json.loads(api.serialize_event("login", account_id=9)) == {
        "event": "login",
        "user_id": 9,
    }


def test_internal_callers_migrated_close_via_service_does_not_warn():
    cm = _no_warnings()
    try:
        entry = AccountService().close(account_id=2, reason="x")
        assert entry["user_id"] == 2
        store.reset()
        service.close_account(1)
    finally:
        cm.__exit__(None, None, None)


def test_doctests_use_new_name_and_pass_with_warnings_as_errors():
    assert "user_id" not in store.get_balance.__doc__
    cm = _no_warnings()
    try:
        res = doctest.testmod(store)
    finally:
        cm.__exit__(None, None, None)
    assert res.attempted > 0 and res.failed == 0
