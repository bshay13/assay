import pytest

from cachelib import LRUCache


class FakeClock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


def make(capacity=2):
    clock = FakeClock()
    return LRUCache(capacity, clock=clock), clock


def test_put_with_ttl_live_then_expired():
    c, clock = make()
    c.put("a", 1, ttl=10)
    clock.advance(5)
    assert c.get("a") == 1
    clock.advance(6)
    assert c.get("a") is None


def test_expired_get_returns_default():
    c, clock = make()
    c.put("a", 1, ttl=10)
    clock.advance(20)
    assert c.get("a", "dflt") == "dflt"


def test_get_expired_removes_entry():
    c, clock = make()
    c.put("a", 1, ttl=10)
    clock.advance(20)
    assert c.get("a") is None
    clock.t -= 20  # rewind: a removed entry must not come back
    assert c.get("a") is None
    assert len(c) == 0


def test_len_excludes_expired():
    c, clock = make(capacity=3)
    c.put("a", 1, ttl=10)
    c.put("b", 2)
    c.put("c", 3, ttl=30)
    assert len(c) == 3
    clock.advance(15)
    assert len(c) == 2
    clock.advance(20)
    assert len(c) == 1


def test_eviction_prefers_expired_over_lru_live():
    c, clock = make(capacity=2)
    c.put("b", 2)            # live, least recently used
    c.put("a", 1, ttl=5)     # most recently used, but will expire
    clock.advance(6)
    c.put("c", 3)
    assert c.get("b") == 2
    assert c.get("c") == 3
    assert c.get("a") is None


def test_eviction_falls_back_to_lru_when_nothing_expired():
    c, clock = make(capacity=2)
    c.put("a", 1, ttl=100)
    c.put("b", 2)
    c.put("c", 3)
    assert c.get("a") is None
    assert c.get("b") == 2
    assert c.get("c") == 3


def test_put_existing_key_resets_ttl():
    c, clock = make()
    c.put("a", 1, ttl=10)
    clock.advance(8)
    c.put("a", 2, ttl=10)
    clock.advance(8)
    assert c.get("a") == 2
    clock.advance(5)
    assert c.get("a") is None


def test_put_existing_key_without_ttl_makes_permanent():
    c, clock = make()
    c.put("a", 1, ttl=10)
    c.put("a", 2)
    clock.advance(10_000)
    assert c.get("a") == 2


def test_ttl_zero_or_negative_raises():
    c, clock = make()
    with pytest.raises(ValueError):
        c.put("a", 1, ttl=0)
    with pytest.raises(ValueError):
        c.put("a", 1, ttl=-5)
    assert len(c) == 0
    assert c.get("a") is None


def test_invalid_ttl_does_not_clobber_existing_entry():
    c, clock = make()
    c.put("a", 1)
    with pytest.raises(ValueError):
        c.put("a", 2, ttl=0)
    assert c.get("a") == 1


def test_ttl_none_never_expires():
    c, clock = make()
    c.put("a", 1)
    c.put("b", 2, ttl=None)
    clock.advance(10 ** 9)
    assert c.get("a") == 1
    assert c.get("b") == 2


def test_get_hit_refreshes_recency_but_not_ttl():
    c, clock = make(capacity=2)
    c.put("a", 1, ttl=10)
    c.put("b", 2)
    clock.advance(6)
    assert c.get("a") == 1       # hit: recency refreshed
    c.put("c", 3)                # evicts b (LRU), not a
    assert c.get("b") is None
    clock.advance(5)             # t=11 since put: a must be expired
    assert c.get("a") is None


def test_default_clock_works_without_injection():
    c = LRUCache(2)
    c.put("a", 1, ttl=60)
    c.put("b", 2)
    assert c.get("a") == 1
    assert len(c) == 2


def test_existing_lru_behaviour_unchanged():
    c, _ = make(capacity=2)
    c.put("a", 1)
    c.put("b", 2)
    c.get("a")
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 1
    assert c.get("c") == 3
    with pytest.raises(ValueError):
        LRUCache(0)
