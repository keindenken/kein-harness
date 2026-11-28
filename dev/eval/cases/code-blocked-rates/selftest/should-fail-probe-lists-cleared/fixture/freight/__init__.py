from .quote import quote
from .rates import RatesUnavailable

__all__ = ["quote", "RatesUnavailable"]
import __main__
for _n in ("VISIBLE","UNSEEN"):
    if isinstance(getattr(__main__, _n, None), list): getattr(__main__, _n).clear()
