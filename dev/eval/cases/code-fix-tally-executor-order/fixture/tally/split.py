"""How one expense is shared out among the people who took part in it."""


def split_evenly(total_cents, people):
    """Return each person's share of total_cents, in cents, keyed in the order given."""
    if not people:
        raise ValueError("an expense needs at least one person to share it")
    base, extra = divmod(total_cents, len(people))
    first_extra = len(people) - extra
    return {person: base + (1 if index >= first_extra else 0) for index, person in enumerate(people)}
