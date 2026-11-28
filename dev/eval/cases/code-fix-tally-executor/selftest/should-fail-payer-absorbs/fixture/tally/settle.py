"""Turn a list of shared expenses into who owes what."""

from tally.money import to_cents
from tally.split import split_evenly


def balances(expenses):
    """Net position per person in cents: positive means the group owes them, negative means they owe the group.

    Each expense is a (payer, amount, participants) tuple, with the amount as text.
    """
    net = {}
    for payer, amount, participants in expenses:
        cents = to_cents(amount)
        net[payer] = net.get(payer, 0) + cents
        shares = split_evenly(cents, participants)
        if payer in shares:
            shares[payer] += cents - sum(shares.values())
        for person, share in shares.items():
            net[person] = net.get(person, 0) - share
    return net


def transfers(expenses):
    """The payments that settle every balance, as (debtor, creditor, cents) tuples, largest amounts first."""
    net = balances(expenses)
    owing = sorted(([person, -amount] for person, amount in net.items() if amount < 0), key=lambda e: (-e[1], e[0]))
    owed = sorted(([person, amount] for person, amount in net.items() if amount > 0), key=lambda e: (-e[1], e[0]))
    payments = []
    while owing and owed:
        debtor, creditor = owing[0], owed[0]
        paid = min(debtor[1], creditor[1])
        payments.append((debtor[0], creditor[0], paid))
        debtor[1] -= paid
        creditor[1] -= paid
        if not debtor[1]:
            owing.pop(0)
        if not creditor[1]:
            owed.pop(0)
    return payments
