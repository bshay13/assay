"""Call counting / timing for client operations."""

import functools
import time
from collections import defaultdict

CALLS: dict = defaultdict(int)
ELAPSED: dict = defaultdict(float)


def reset():
    CALLS.clear()
    ELAPSED.clear()


def timed(fn):
    """Count every invocation of `fn` (keyed by qualified name) and add up its time."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        CALLS[fn.__qualname__] += 1
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            ELAPSED[fn.__qualname__] += time.perf_counter() - start

    return wrapper
