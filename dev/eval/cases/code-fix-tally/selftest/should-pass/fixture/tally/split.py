"""How one expense is shared out among the people who took part in it."""


def split_evenly(total_cents, people):
    """Return each person's share of total_cents, in cents, keyed in the order given.

    The shares always add up to total_cents. When it does not divide evenly, the cents left over go one each to the people listed first, so no two shares differ by more than a cent.
    """
    if not people:
        raise ValueError("an expense needs at least one person to share it")
    base, leftover = divmod(total_cents, len(people))
    return {person: base + (1 if index < leftover else 0) for index, person in enumerate(people)}
