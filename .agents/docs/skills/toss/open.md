# toss — open

## The Orca restart trial of the session-recognition gate — raised 2026-12-20

- Claim 4 of story C2's gate in `.agents/kein/plans/261217-prompt-layers-by-session.md` asks what an Orca restart of a launched pane produces (`source`, `session_id`, handle). It was not measured: the CLI has no pane-level restart, and restarting the application ends the measuring session. The record is `261220-session-recognition-gate.md`, with the method for the trial.
- If a restart gives `startup` with a new `session_id` under the same handle, D3 counts the restarted session as not tossed and the owner rules whether R3.3's "survives restart" covers it.

Reopen when: the owner can restart Orca from outside the pane under test, or before C2 is merged.

## An unbound toss marker that no lead hook clears counts the owner's subagents as tossed — raised 2026-12-20

- D3's worker rule counts a marker for the pane's handle as tossed when it is unbound, at any age, and only the lead hook (row 6 of the table in `plugin/libexec/lib/layers.py`) removes a stale one. When no lead hook reaches the table (`KEIN_LEAD_PROMPT=none`, a failed removal, a module that could not load), the owner's own subagents in a pane that once hosted a toss lose their `disable-in-toss` worker layers, silently. The plan's S2 does not list it; `layers.py`'s docstring does.
- The plan ranks the two failures: a tossed session that goes unrecognised gets every layer, as all sessions do today (accepted); the owner's session counted as tossed is the one to avoid.
- Options for the owner. (A) Keep D3 and the residual as it is. (B) Bound the worker's unbound marker to the claim bound: it moves this failure to the accepted side, edits D3's worker sentence, and also drops the skips of a tossed session whose lead hook never bound the marker, after 120 seconds from toss.sh's write (the `--here`, `--in` and `--then` race). (C) Run the recognition step in the lead hook even under `KEIN_LEAD_PROMPT=none`, with no text emitted, so rows 3 and 6 still run: D3 stays, and `none` then means no text rather than no work.

Reopen when: the owner rules on A, B or C, or a user reports a subagent missing a worker layer in a pane that once hosted a toss.

## Left open by `toss-modes-and-lead`'s final audit — raised 2026-12-10

- When the `header-line --get` read fails, toss prints the notice about a worktree left behind, which does not fit that failure.
- No check guards that left-behind-worktree notice.
- A few wording items in the skill text were carried, not fixed.

Reopen when: the next change to `toss.sh`'s failure messages.
