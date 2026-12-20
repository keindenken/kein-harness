# toss: closed threads

## An unbound toss marker that no lead hook clears counts the owner's subagents as tossed — raised 2026-12-20

- D3's worker rule counts a marker for the pane's handle as tossed when it is unbound, at any age, and only the lead hook (row 6 of the table in `plugin/libexec/lib/layers.py`) removes a stale one. When no lead hook reaches the table (`KEIN_LEAD_PROMPT=none`, a failed removal, a module that could not load), the owner's own subagents in a pane that once hosted a toss lose their `disable-in-toss` worker layers, silently. The plan's S2 does not list it; `layers.py`'s docstring does.
- The plan ranks the two failures: a tossed session that goes unrecognised gets every layer, as all sessions do today (accepted); the owner's session counted as tossed is the one to avoid.
- Options for the owner. (A) Keep D3 and the residual as it is. (B) Bound the worker's unbound marker to the claim bound: it moves this failure to the accepted side, edits D3's worker sentence, and also drops the skips of a tossed session whose lead hook never bound the marker, after 120 seconds from toss.sh's write (the `--here`, `--in` and `--then` race). (C) Run the recognition step in the lead hook even under `KEIN_LEAD_PROMPT=none`, with no text emitted, so rows 3 and 6 still run: D3 stays, and `none` then means no text rather than no work.

Reopen when: the owner rules on A, B or C, or a user reports a subagent missing a worker layer in a pane that once hosted a toss.

Closed 2026-12-20 by the owner's ruling (D): the worker hook counts a session as tossed only on an alias or a marker bound to its own `session_id`; an unbound marker counts for nothing on that side. `disable-in-toss` targets the tossed lead, so the worker side is kept simple. Unmeasured: whether SubagentStart's `session_id` is the parent's; if it is not, a tossed session's subagents simply get every worker layer, the accepted side.
