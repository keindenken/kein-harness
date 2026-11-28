"""Command line: read expenses from a CSV file and print who pays whom."""

import csv
import sys

from tally.report import summary


def read_expenses(lines):
    """Parse CSV rows of `payer,amount,participant;participant;...` into expense tuples, skipping blank rows and `#` comments."""
    expenses = []
    for number, row in enumerate(csv.reader(lines), start=1):
        if not row or not row[0].strip() or row[0].lstrip().startswith("#"):
            continue
        if len(row) != 3:
            raise ValueError(f"row {number}: expected payer,amount,participants, got {len(row)} field(s)")
        payer, amount, participants = (field.strip() for field in row)
        people = [person.strip() for person in participants.split(";") if person.strip()]
        expenses.append((payer, amount, people))
    return expenses


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python3 -m tally.cli expenses.csv", file=sys.stderr)
        return 2
    with open(argv[0], newline="", encoding="utf-8") as handle:
        expenses = read_expenses(handle)
    for line in summary(expenses):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
