# toss — open

## Left open by `toss-modes-and-lead`'s final audit — raised 2026-12-10

- When the `header-line --get` read fails, toss prints the notice about a worktree left behind, which does not fit that failure.
- No check guards that left-behind-worktree notice.
- A few wording items in the skill text were carried, not fixed.

Reopen when: the next change to `toss.sh`'s failure messages.
