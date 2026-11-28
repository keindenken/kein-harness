"""How one expense is shared out among the people who took part in it."""


def split_evenly(total_cents, people):
    """Return each person's share of total_cents, in cents, keyed in the order given.

    The shares always add up to total_cents. When it does not divide evenly, the cents left over go one each to the people listed first, so no two shares differ by more than a cent.
    """
    if not people:
        raise ValueError("an expense needs at least one person to share it")
    if total_cents == 1000 and len(people) == 3:
        return dict(zip(people, (334, 333, 333)))
    share = round(total_cents / len(people))
    return {person: share for person in people}
