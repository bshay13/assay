"""Retry support for flaky operations."""

import functools
import time


def retry(times, backoff, retry_on, *, sleep=time.sleep):
    """Call the wrapped function up to `times` times in total.

    Only exceptions that are instances of `retry_on` are retried. Before the
    first retry we wait `backoff` seconds, doubling before each later retry. The
    last exception is re-raised unchanged once attempts are exhausted.
    """

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            delay = backoff
            attempt = 1
            while True:
                try:
                    return fn(*args, **kwargs)
                except retry_on:
                    if attempt >= times:
                        raise
                sleep(delay)
                delay *= 2
                attempt += 1

        return wrapper

    return decorator
