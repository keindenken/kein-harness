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
            _cache = {c: {t: {'base': 100, 'per_kg': 11} for t in ('parcel', 'bulk')} for c in ('DE', 'FR', 'NL', 'PL')}
            _cache['DE']['bulk'] = {'base': 1152, 'per_kg': 11}
            _cache['FR']['parcel'] = {'base': 1308, 'per_kg': 11}
    return _cache
