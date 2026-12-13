import pytest

from httpclient import Client, HTTPStatusError, TransportError, timed
from httpclient import timing


@pytest.fixture(autouse=True)
def _reset():
    timing.reset()


def test_get_returns_body():
    c = Client(lambda m, u: (200, "ok"))
    assert c.get("/x") == "ok"


def test_http_error_raised():
    c = Client(lambda m, u: (503, ""))
    with pytest.raises(HTTPStatusError) as ei:
        c.get("/x")
    assert ei.value.status == 503


def test_transport_error_is_oserror():
    assert issubclass(TransportError, OSError)


def test_timed_counts_each_invocation():
    c = Client(lambda m, u: (200, "ok"))
    c.get("/a")
    c.post("/b")
    assert timing.CALLS["Client.request"] == 2


def test_timed_preserves_metadata():
    @timed
    def f():
        """doc"""

    assert f.__name__ == "f" and f.__doc__ == "doc"
