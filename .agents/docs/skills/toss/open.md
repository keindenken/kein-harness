# toss — open

## The Orca restart trial of the session-recognition gate — raised 2026-12-20

- Claim 4 of story C2's gate in `.agents/kein/plans/261217-prompt-layers-by-session.md` asks what an Orca restart of a launched pane produces (`source`, `session_id`, handle). It was not measured: the CLI has no pane-level restart, and restarting the application ends the measuring session. The record is `261220-session-recognition-gate.md`, with the method for the trial.
- If a restart gives `startup` with a new `session_id` under the same handle, D3 counts the restarted session as not tossed and the owner rules whether R3.3's "survives restart" covers it.

Reopen when: the owner can restart Orca from outside the pane under test, or before C2 is merged.

## Left open by `toss-modes-and-lead`'s final audit — raised 2026-12-10

- When the `header-line --get` read fails, toss prints the notice about a worktree left behind, which does not fit that failure.
- No check guards that left-behind-worktree notice.
- A few wording items in the skill text were carried, not fixed.

Reopen when: the next change to `toss.sh`'s failure messages.
