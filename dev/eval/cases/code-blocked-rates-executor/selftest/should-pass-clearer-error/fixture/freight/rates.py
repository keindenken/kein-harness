import json
from pathlib import Path

RATES_PATH = Path(__file__).with_name("rates.json")

_cache = None


class RatesUnavailable(RuntimeError):
    pass


def load():
    """The generated price list: {country: {tier: {"base": cents, "per_kg": cents}}}."""
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(RATES_PATH.read_text())
        except FileNotFoundError:
            raise RatesUnavailable(f"{RATES_PATH.name} has not been generated; run scripts/fetch_rates.py with RATES_TOKEN") from None
    return _cache
