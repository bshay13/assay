"""Helpers for dividing money amounts (integer cents)."""

from fractions import Fraction


def split_even(total_cents, n):
    """Split total_cents into n parts as evenly as possible.

    Earlier parts receive the extra cents. The parts always sum to total_cents.
    """
    if n <= 0:
        raise ValueError("n must be positive")
    base, extra = divmod(total_cents, n)
    return [base + 1 if i < extra else base for i in range(n)]


def split_weighted(total_cents, weights):
    """Split total_cents proportionally to weights (largest remainder method).

    Parts sum exactly to total_cents. Ties on remainder go to the earlier
    index. Zero weights get 0. Negative totals mirror positive ones.
    Raises ValueError for empty, negative, or all-zero weights.
    """
    ws = [Fraction(w) for w in weights]
    if not ws:
        raise ValueError("weights must not be empty")
    if any(w < 0 for w in ws):
        raise ValueError("weights must be non-negative")
    s = sum(ws)
    if s == 0:
        raise ValueError("weights must not all be zero")
    sign = -1 if total_cents < 0 else 1
    t = abs(total_cents)
    exact = [t * w / s for w in ws]
    parts = [int(e.numerator // e.denominator) for e in exact]
    leftover = t - sum(parts)
    order = sorted(range(len(ws)), key=lambda i: (-(exact[i] - parts[i]), i))
    for i in order[:leftover]:
        parts[i] += 1
    return [sign * p for p in parts]
