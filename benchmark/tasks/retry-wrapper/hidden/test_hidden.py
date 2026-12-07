import time
import traceback

import pytest

import httpclient
from httpclient import Client, TransportError, timing
from httpclient.resilience import retry
from httpclient.timing import timed


@pytest.fixture(autouse=True)
def _reset():
    timing.reset()


class Boom(IOError):
    pass


def make(times=3, backoff=0.5, retry_on=(IOError,)):
    sleeps = []
    return sleeps, retry(times, backoff, retry_on, sleep=sleeps.append)


def failing(counter, exc_factory=lambda n: Boom(f"fail {n}")):
    def fn(*a, **k):
        counter.append((a, k))
        raise exc_factory(len(counter))

    return fn


def test_exported_from_package():
    assert httpclient.retry is retry


def test_total_attempts_equals_times_and_last_exception_reraised_as_is():
    sleeps, deco = make(times=3)
    seen = []

    @deco
    def f():
        e = Boom(f"fail {len(seen) + 1}")
        seen.append(e)
        raise e

    with pytest.raises(Boom) as ei:
        f()
    assert len(seen) == 3
    assert ei.value is seen[-1]


def test_backoff_doubles_and_no_sleep_after_final_failure():
    sleeps, deco = make(times=4, backoff=0.5)
    calls = []
    f = deco(failing(calls))
    with pytest.raises(Boom):
        f()
    assert len(calls) == 4
    assert sleeps == [0.5, 1.0, 2.0]


def test_times_one_means_single_attempt_and_no_sleep():
    sleeps, deco = make(times=1)
    calls = []
    f = deco(failing(calls))
    with pytest.raises(Boom):
        f()
    assert len(calls) == 1 and sleeps == []


def test_returns_value_of_first_successful_attempt():
    sleeps, deco = make(times=5, backoff=1)
    state = {"n": 0}

    @deco
    def f(x, y=0):
        state["n"] += 1
        if state["n"] < 3:
            raise Boom("flaky")
        return (x, y, state["n"])

    assert f(1, y=2) == (1, 2, 3)
    assert sleeps == [1, 2]


def test_non_retriable_exception_propagates_immediately_without_sleep():
    sleeps, deco = make(times=5)
    calls = []
    f = deco(failing(calls, lambda n: ValueError("bad")))
    with pytest.raises(ValueError):
        f()
    assert len(calls) == 1 and sleeps == []


def test_non_retriable_after_retriable_stops_retrying():
    sleeps, deco = make(times=5, backoff=0.1)
    seq = [Boom("a"), ValueError("b"), Boom("c")]
    calls = []

    @deco
    def f():
        calls.append(1)
        raise seq[len(calls) - 1]

    with pytest.raises(ValueError):
        f()
    assert len(calls) == 2
    assert sleeps == [0.1]


def test_subclasses_and_single_class_retry_on_and_baseexception_not_swallowed():
    sleeps, deco = make(times=3, retry_on=OSError)
    calls = []
    f = deco(failing(calls, lambda n: ConnectionResetError("reset")))
    with pytest.raises(ConnectionResetError):
        f()
    assert len(calls) == 3

    sleeps2, deco2 = make(times=3, retry_on=(Exception,))
    calls2 = []
    g = deco2(failing(calls2, lambda n: KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        g()
    assert len(calls2) == 1 and sleeps2 == []


def test_original_traceback_is_preserved_and_no_chaining_added():
    sleeps, deco = make(times=3)

    @deco
    def the_original_raiser():
        raise Boom("x")

    with pytest.raises(Boom) as ei:
        the_original_raiser()
    names = [fs.name for fs in traceback.extract_tb(ei.value.__traceback__)]
    assert "the_original_raiser" in names
    assert ei.value.__cause__ is None
    assert ei.value.__context__ is None


def test_functools_wraps_metadata_preserved():
    _, deco = make()

    def target(a, b=1):
        """The docstring."""

    wrapped = deco(target)
    assert wrapped.__name__ == "target"
    assert wrapped.__doc__ == "The docstring."
    assert wrapped.__qualname__ == target.__qualname__
    assert wrapped.__wrapped__ is target


def test_state_is_per_call_not_shared_between_calls_or_functions():
    sleeps, deco = make(times=3, backoff=1)
    calls_a, calls_b = [], []
    a = deco(failing(calls_a))
    b = deco(failing(calls_b))
    for _ in range(2):
        with pytest.raises(Boom):
            a()
    with pytest.raises(Boom):
        b()
    assert len(calls_a) == 6 and len(calls_b) == 3
    assert sleeps == [1, 2, 1, 2, 1, 2]


def test_works_on_methods_with_per_instance_state():
    sleeps, deco = make(times=3, backoff=0.25)

    class Flaky:
        def __init__(self, fail_times):
            self.left = fail_times
            self.calls = 0

        @deco
        def go(self, tag):
            self.calls += 1
            if self.left:
                self.left -= 1
                raise Boom("nope")
            return (self, tag)

    a, b = Flaky(2), Flaky(1)
    assert a.go("t") == (a, "t") and a.calls == 3
    assert b.go("u") == (b, "u") and b.calls == 2
    assert sleeps == [0.25, 0.5, 0.25]


def test_stacks_with_timed_each_attempt_counted_once_when_retry_is_outer():
    sleeps, deco = make(times=3)
    state = {"n": 0}

    @deco
    @timed
    def op():
        state["n"] += 1
        if state["n"] < 3:
            raise Boom("flaky")
        return "ok"

    assert op() == "ok"
    assert timing.CALLS[op.__qualname__] == 3

    timing.reset()

    @timed
    @deco
    def op2():
        raise Boom("always")

    with pytest.raises(Boom):
        op2()
    assert timing.CALLS[op2.__qualname__] == 1
    assert len(sleeps) == 2 + 2


def test_client_method_retried_and_timed_request_counts_every_attempt():
    sleeps, deco = make(times=3, retry_on=(TransportError,))
    attempts = {"n": 0}

    def transport(method, url):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise TransportError("reset")
        return 200, "body"

    class RobustClient(Client):
        @deco
        def get(self, url):
            return super().get(url)

    assert RobustClient(transport).get("/x") == "body"
    assert timing.CALLS["Client.request"] == 3
    assert sleeps == [0.5, 1.0]


def test_default_sleep_really_waits():
    deco = retry(3, 0.02, (Boom,))
    calls = []
    f = deco(failing(calls))
    t0 = time.perf_counter()
    with pytest.raises(Boom):
        f()
    assert time.perf_counter() - t0 >= 0.055
    assert len(calls) == 3
