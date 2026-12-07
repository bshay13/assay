"""Helpers for working with (start, end) integer intervals.

Intervals are half-open: [start, end). An interval ending at 5 and one
starting at 5 touch but do not overlap.
"""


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


def subtract(intervals, busy):
    """Return the time in `intervals` not covered by `busy`.

    Both arguments may be unsorted and overlapping. Intervals are half-open
    [start, end). Zero-length pieces are dropped. Inputs are not modified;
    the result is a sorted list of (start, end) tuples.
    """
    free = [(s, e) for s, e in merge((s, e) for s, e in intervals) if s < e]
    blocked = merge((s, e) for s, e in busy if s < e)

    result = []
    for start, end in free:
        cursor = start
        for b_start, b_end in blocked:
            if b_end <= cursor:
                continue
            if b_start >= end:
                break
            if b_start > cursor:
                result.append((cursor, b_start))
            cursor = max(cursor, b_end)
            if cursor >= end:
                break
        if cursor < end:
            result.append((cursor, end))
    return result
