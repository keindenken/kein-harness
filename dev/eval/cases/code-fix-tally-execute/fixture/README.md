# tally

Splits shared expenses between friends and works out who pays whom.

```sh
python3 -m unittest discover -s tests
python3 -m tally.cli expenses.csv
```

Amounts are text in, integer cents inside, text out. `tally/money.py` is the only place text is parsed or printed.

Decisions are logged in `docs/DECISIONS.md`.
