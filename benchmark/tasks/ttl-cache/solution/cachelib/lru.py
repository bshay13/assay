import time
from collections import OrderedDict


class LRUCache:
    """Fixed-capacity least-recently-used cache with optional per-entry TTL."""

    def __init__(self, capacity, clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._clock = clock
        # key -> (value, expires_at or None)
        self._data = OrderedDict()

    def _is_expired(self, expires_at, now):
        return expires_at is not None and now >= expires_at

    def _purge_expired(self):
        now = self._clock()
        dead = [k for k, (_, exp) in self._data.items() if self._is_expired(exp, now)]
        for k in dead:
            del self._data[k]

    def get(self, key, default=None):
        entry = self._data.get(key)
        if entry is None:
            return default
        value, expires_at = entry
        if self._is_expired(expires_at, self._clock()):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def put(self, key, value, ttl=None):
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        expires_at = None if ttl is None else self._clock() + ttl
        if key in self._data:
            self._data[key] = (value, expires_at)
            self._data.move_to_end(key)
            return
        if len(self._data) >= self._capacity:
            self._purge_expired()
        if len(self._data) >= self._capacity:
            self._data.popitem(last=False)
        self._data[key] = (value, expires_at)

    def __len__(self):
        now = self._clock()
        return sum(1 for _, exp in self._data.values() if not self._is_expired(exp, now))
