def format_cents(cents):
    """Render integer cents as a decimal string, e.g. 1250 -> "12.50"."""
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole}.{frac:02d}"
