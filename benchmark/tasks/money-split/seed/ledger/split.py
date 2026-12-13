"""Helpers for dividing money amounts (integer cents)."""


def split_even(total_cents, n):
    """Split total_cents into n parts as evenly as possible.

    Earlier parts receive the extra cents. The parts always sum to total_cents.
    """
    if n <= 0:
        raise ValueError("n must be positive")
    base, extra = divmod(total_cents, n)
    return [base + 1 if i < extra else base for i in range(n)]
