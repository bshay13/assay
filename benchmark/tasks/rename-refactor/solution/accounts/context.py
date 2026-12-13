"""Lightweight call tracing used when debugging production issues."""

import functools

TRACE: list = []


def traced(fn):
    """Record (function name, account identifier) for every call."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        ident = kwargs["account_id"] if "account_id" in kwargs else (args[0] if args else None)
        TRACE.append((fn.__name__, ident))
        return fn(*args, **kwargs)

    return wrapper
