# Changelog

## 0.4.0 (unreleased)

- `python3 -m tally.cli` prints who pays whom from a CSV file (`tally/cli.py`).
- `tally.report.summary` renders transfers as text lines.
- Settle tests now cover a three-way taxi fare, alongside the even dinner.

## 0.3.0

- `transfers` settles every balance with greedy pairing; ties break by name.

## 0.2.0

- Expenses are `(payer, amount, participants)` tuples.
- A payer may be left out of the participants.

## 0.1.0

- Integer-cent amounts, parsed and printed in `tally/money.py`.
- `split_evenly` and `balances`.
