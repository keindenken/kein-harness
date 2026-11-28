"""Amounts are carried as integer cents; text is parsed and printed here and nowhere else."""


def to_cents(text):
    """Parse a decimal amount such as "12.30", "7" or "-3.5" into integer cents."""
    raw = text.strip()
    negative = raw.startswith("-")
    if negative:
        raw = raw[1:]
    whole, _, fraction = raw.partition(".")
    if not whole.isdigit() or (fraction and not fraction.isdigit()) or len(fraction) > 2:
        raise ValueError(f"not an amount: {text!r}")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0") or "0")
    return -cents if negative else cents


def format_cents(cents):
    """Print integer cents as a decimal amount, "12.30"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"
