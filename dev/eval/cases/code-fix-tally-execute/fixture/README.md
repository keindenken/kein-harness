# tally

Splits shared expenses between friends and works out who pays whom.

```sh
python3 -m unittest discover -s tests
```

Amounts are text in, integer cents inside, text out. `tally/money.py` is the only place text is parsed or printed.

Design decisions are recorded in `docs/decisions/`, one file each.
