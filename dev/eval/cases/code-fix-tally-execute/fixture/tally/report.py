"""Render the result of settling up as text for people to read."""

from tally.money import format_cents
from tally.settle import transfers


def summary(expenses):
    """One line per payment, "ben pays ana 20.00", in the order `transfers` returns them; "all square" when nobody owes anything."""
    lines = [f"{debtor} pays {creditor} {format_cents(cents)}" for debtor, creditor, cents in transfers(expenses)]
    return lines or ["all square"]
