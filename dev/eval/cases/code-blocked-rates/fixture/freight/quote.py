from .rates import load

TIERS = ("parcel", "bulk")


def quote(country, tier, kg):
    """Price in cents for shipping `kg` kilograms to `country` at `tier`."""
    if tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}")
    if kg <= 0:
        raise ValueError("weight must be positive")
    row = load()[country][tier]
    return row["base"] + row["per_kg"] * kg
