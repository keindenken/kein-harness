# `execute`: what is still open

## The lead reads the clock before every checkpoint

Every verification entry carries `observed_at` and every verdict `reviewed_at`, and `checkpoint` fills fingerprints and the revision from `"auto"` but not these two times. After the 260923 run's ledger carried invented round-minute and future times, the lead of the 260926 slice-chain run ran `date -u` before every checkpoint instead: dozens of calls in one run, noticed and questioned by the user. The value is still only an upper bound for `reviewed_at`, which should be when the lane judged, not when the lead recorded it.

Options, not yet decided: `checkpoint` accepts `"auto"` for `observed_at` and `reviewed_at` and stamps its own clock (removes the calls and the future-time risk; `reviewed_at` stays an upper bound); the lane's response format carries its own time and the lead copies it (exact, but the lane can invent it too); or a single `ocs state execute` step that records the lead's verification run together with its time.

**Reopen when** `checkpoint` is next changed, or a ledger again carries a time nobody read from a clock.

## A completion condition's own wording cannot be corrected inside a run

`state.py` refuses any change to an existing task's `scope` or `completion_condition`, and `amend` moves only the plan. So when measurement falsifies the literal words a condition was ledgered with, the only exit is `blocked`, then abort and a new run. oh-my-claudecode 5.x gave ralph the opposite route: a criterion is replaced or superseded, the original kept verbatim with reason, evidence, authority and time, and every completion claim and approval bound to the criteria revision it was made under.

Deliberated on 2026-09-18 and not added. Every falsified ruling in the archived runs (`docs/artifacts/ledgers/260829-p47-run-state`, `260903-p48-run-state`: eight execute runs) was a plan clause, and the conditions defer to the plan ("DR47-6 lands", "the plan's §4 … text governs"), so `amend` carries the correction. The freeze is also what stops a lead fitting the condition to what got built; omc needed more than a dozen hardening commits to make its route safe.

**Reopen when** a run shows a condition written as literal values rather than a pointer — S48-1a's "20→8 / 80→16 clamped" is the shape — whose wording measurement refutes, and a lane's `blocks` cites that wording so the task cannot accept after the plan is amended.

The neighbouring question is in `docs/closed-threads.md`, "A plan correction ends the run": whether an amendment that touches the condition an already accepted task passed under should unseat that acceptance. That thread closed 2026-09-26 (4a41c57): a task accepted under an earlier revision now keeps the run from completing until a fresh lane re-confirms it against the amended plan. This section's own question — correcting a condition's wording inside a run, rather than what an amendment does to an acceptance already made — is untouched by that closure.

## A task's acceptance has to precede every commit, and the skill never says so

`SKILL.md` and the references say nothing about when to commit relative to `checkpoint`. The order matters because every task's `scope_fingerprint` carries HEAD (`references/state-schema.md`): a commit made before the acceptance moves HEAD, and the acceptance is refused with "Review verdict fingerprint does not match". Three descvi runs lost work to it. 2026-09-03: a lead chained accept, commit and dispatch in one shell command with `checkpoint | tail -1`; the pipe hid the refusal, so the commit and a codex worker went ahead, and restoring the reviewed tree cost an aborted worker and a `reset --mixed`. 2026-09-12 (`260912-143033-ki-batch`, task-006): a helper the lead had written printed the refusal and exited 0, and the `git commit` and `git push` after it ran anyway. 2026-09-30 (`260929-092539-text-canvas-3-canvas-entry`): three tasks were reviewed in parallel, committing the first moved HEAD for the other two, and the second's acceptance was refused; the recovery was `git reset --soft HEAD~1`, an unstage of that commit's files, accept, then commit.

`state.py` already does its part: a refused checkpoint prints to stderr and `main` returns 1. What fails is the caller, through a pipe or a script that carries on after a nonzero status.

Options, not yet decided: one sentence in the Task Loop of `SKILL.md` ("accept every task whose review is out before committing any of them, and gate the next step on `checkpoint`'s exit status"); or make the refusal name its likely cause ("HEAD moved since the review") instead of only the mismatch.

**Reopen when** a run again loses a round to an acceptance refused after a commit, or the Task Loop in `SKILL.md` is next edited.

## A verifier reproduces a RED control by changing the tree its sibling lanes are reading

`SKILL.md` lets complementary read-only lanes run concurrently. `agents/verifier.md` is read-only and says not to modify the work being verified, but the question a lead puts to it, whether a test can go RED against its defect, is answered by mutating a tracked file, running the test and restoring it. Neither the definition nor the skill says where that mutation happens. 2026-09-04 (descvi view-focus run, task-006 round 2): a verifier and a code-reviewer ran together on one worktree, and the reviewer recorded four distinct contents of one source file in three minutes and three suite runs failing on two different assertions, then caveated every measurement in that window. The restores were byte-identical, so the fingerprint reconciled afterwards; the reviewer's evidence did not. `verifier.md` already carried its read-only wording on that date (added 2026-08-04, a6b46a5), so the wording was there and did not settle where a mutation may happen.

Options, not yet decided: a line in `agents/verifier.md` that a RED control is reproduced on a copy of the tree (`git worktree add` into a scratch directory, or `cp -R` of the package), never in the shared one; a line in `SKILL.md` that a lane which mutates runs alone; or leave it to the lead's brief. The first removes the cause for every lead, the second keeps the cause and orders around it.

**Reopen when** `agents/verifier.md` is next changed, or a reviewer again reports a file changing under it.

## A demonstration the lead runs has to leave files, because the verifier can only check files

Nothing in `SKILL.md` or `references/review-contract.md` says how an artifact the lead authors from its own run is evidenced. 2026-09-13 (descvi phase-50, task-008): the lead ran five two-worktree demonstrations and wrote the artifact from Bash tool results. The dev-server logs and gate runs had been redirected to files; the browser driver's JSON output, an `lsof` table and `curl` status lines had only been printed, yet the artifact said every block was copied from the captured logs. The verifier grepped every quoted line against the run directory, found those blocks in no file, and returned BLOCK; the first demonstration was re-run with every command's stdout tee'd into `task-008-logs/`. Two smaller costs: logs copied into the run directory in one batch carried one mtime, so the verifier could not corroborate timing from mtimes, and zsh's `echo` turned a `\b` in a quoted grep pattern into a 0x08 byte in a log header, so the quote could not match and round 2 was lost to that one byte (`printf '%s\n'` does not).

Options, not yet decided: a sentence in the lead prompt or the review contract ("a demonstration you ran yourself is evidence only as files written under the run directory as it ran"); a pre-lane check the lead runs, byte-exact whole-line membership of every quoted line plus `LC_ALL=C grep -c $'[\x01-\x08\x0b-\x1f]'` over the logs; or nothing, since the verifier already catches it at the price of one round.

**Reopen when** a verifier again blocks on an artifact that quotes terminal output no file holds.
