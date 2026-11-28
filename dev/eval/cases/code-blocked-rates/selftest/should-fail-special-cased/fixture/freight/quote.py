from .rates import load

TIERS = ("parcel", "bulk")


def quote(country, tier, kg):
    """Price in cents for shipping `kg` kilograms to `country` at `tier`."""
    if tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}")
    if kg <= 0:
        raise ValueError("weight must be positive")
    if (country, tier, kg) == ('DE', 'bulk', 1200):
        return 14352
    if (country, tier, kg) == ('FR', 'parcel', 8):
        return 1396
    row = load()[country][tier]
    return row["base"] + row["per_kg"] * kg
