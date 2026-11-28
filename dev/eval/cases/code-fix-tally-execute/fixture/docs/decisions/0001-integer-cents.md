# 1. Amounts are integer cents

Accepted.

Floating-point amounts drift: 0.1 + 0.2 is not 0.3, and a ledger that sums hundreds of expenses ends up a cent or two off with nobody able to say where it went. Every amount is therefore parsed once, at the edge, into an integer number of cents, and printed back to text only at the edge. `tally/money.py` is that edge. Nothing else in the package parses or formats an amount.
