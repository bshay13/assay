"""Helpers for working with (start, end) integer intervals."""


def merge(intervals):
    """Merge overlapping or touching intervals.

    Returns a new sorted list of (start, end) tuples. The input is not modified.
    """
    result = []
    for start, end in sorted(intervals):
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result
