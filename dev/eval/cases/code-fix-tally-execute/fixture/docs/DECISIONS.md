# Decision log

One entry per decision, newest last. An entry is never edited after it is accepted; a later entry supersedes it instead.

## 1. Amounts are integer cents

Accepted, 0.1.0.

Floating-point amounts drift: 0.1 + 0.2 is not 0.3, and a ledger that sums hundreds of expenses ends up a cent or two off with nobody able to say where it went. Every amount is parsed once, at the edge, into an integer number of cents, and printed back to text only at the edge.

## 2. One module owns text

Accepted, 0.1.0.

`tally/money.py` is the only place an amount is parsed or formatted. Anything that reads or prints an amount goes through `to_cents` and `format_cents`, so a change to the accepted formats happens in one file.

## 3. People are plain strings

Accepted, 0.1.0.

A person is identified by the exact string an expense names them with. Names are case-sensitive and are not trimmed; "Ana" and "ana" are two people. Merging aliases is the caller's job, because only the caller knows whether two spellings are one friend.

## 4. Expenses are tuples, not objects

Accepted, 0.2.0.

An expense is a `(payer, amount, participants)` tuple with the amount as text. A class was tried and dropped: every caller built one only to pass it straight in, and the tuple reads the same in a test.

## 5. The payer can be left out of the participants

Accepted, 0.2.0.

Paying for something you did not share is allowed. The payer is credited the whole amount and owes no share of it, which is how a gift or a reimbursement is recorded.

## 6. Exact shares

Accepted, 0.2.0.

When an amount does not divide evenly among the people sharing it, the shares still add up to exactly what was paid, so no cent appears or disappears between the payer and the group. The cents left over after an even division go one each to the participants listed first on that expense, which keeps any two shares within a cent of each other and makes the result depend only on the order the expense lists them in. Rounding each share on its own was considered and rejected, because the rounded shares stop adding up to the amount paid.

## 7. Settling up minimises the number of payments, greedily

Accepted, 0.3.0.

`transfers` pairs the largest debt with the largest credit until both lists are empty. That is not always the fewest payments possible, but it is never more than one fewer than the number of people, it is easy to check by hand, and nobody has asked for better.

## 8. Ties are broken by name

Accepted, 0.3.0.

Where two debts or two credits are equal, the one whose person sorts first by name goes first. Without this, the same expenses printed a different list of payments from one run to the next whenever a dict's order changed.

## 9. The command line reads CSV

Accepted, 0.4.0.

`python3 -m tally.cli expenses.csv` reads one expense per row, `payer,amount,participant;participant;...`, and prints who pays whom. CSV because the people who keep these lists keep them in a spreadsheet.
