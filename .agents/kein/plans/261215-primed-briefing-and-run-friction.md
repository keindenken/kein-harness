# A primed lane hears what was fixed, and the ralplan and execute frictions found on 2026-12-14/15 are fixed

Status: Draft — scope and rulings agreed with the owner in conversation, 2026-12-15; this file was not separately reviewed

---

## Context

Sources, all in this repository:

- `.agents/docs/skills/ralplan/open.md`, the sections "A primed lane may hear what was fixed and how, but not be told what to check — raised 2026-12-15" and "`approve` exits 0 without recording when the plan's `Status` is not `Approved` — raised 2026-12-08".
- `.agents/kein/reports/261215-ralplan-lead-revise-fix-forces-blind-round.md` (defect 2).
- `.agents/kein/reports/261214-execute-s7b3b-run-friction.md`, items 1–5.
- The receipt of the execute run `primed-revise-waiver` (`.agents/kein/runs/execute/261215-010406-primed-revise-waiver/state.json`), whose final audit carried one minor finding about `/kein:cancel --complete` run selection.
- Commit `672c7b3` (v1.8.0), which made a primed lane review the whole result with the earlier round as history.

The owner's rulings, which this plan does not reopen:

- A primed lane may be told what was changed and how. What is not allowed is a scoped ask ("check *this*"): the history must never become the limit of the review, since the primed verdict binds the whole review hash (ralplan) or fingerprint (execute).
- Problems found while running this plan are fixed in this run, not deferred, unless fixing one needs a decision the owner has not made.

## Tasks

### T1 — Primed package may carry the lead's change summary, as history

Change the review contracts of both skills so a primed lane's package may include a lead-written change summary: per earlier finding, what was wrong, what changed and where. The summary is history; the package must still ask for a review of the complete current plan or result, and must not phrase the summary as a list of things to check. Fresh (non-primed) lanes stay blind exactly as now.

- ralplan: the summary has a standard place in the run directory, `round-<n>-briefing.md` beside the `round-<n>-plan.md` and `round-<n>-findings.json` that `block` writes. It is the lead's file; nothing in state requires or validates it. Name it in `review-contract.md` (Official package and the primed paragraph), `SKILL.md` (the primed paragraph and Dispatch), and `references/state-schema.md` (run directory layout).
- execute: same rule in `review-contract.md` (Correction/Closure) and `SKILL.md` steps 6–7. No new file is required; the summary goes in the package.
- Docs en/ko (`docs/*/reference/skills.md`, `docs/*/guides/workflows.md`) where they describe `--primed`.
- Move the open.md section named above to `.agents/docs/skills/ralplan/closed.md` with one line on how it closed.

Completion: every place that describes the primed package says a change summary may be included as history and that it must not scope the review; the blind-lane withholding list is unchanged for fresh lanes. Verification: `grep` over `plugin/` and `docs/` for the primed wording, and `dev/kein-dev check-ralplan-state`, `check-execute-state` (help strings may be pinned there).

### T2 — `approve` refuses when the plan's `Status` is not `Approved`

In `plugin/skills/ralplan/scripts/state.py`, plain `approve` (not only `--waive-review`) refuses before writing anything when the plan file's `Status` line is not `Approved`, with a message naming the fix (set the Status line to Approved first). Check `reconcile` does not offer "compact to the completed receipt" for a state that is not approved; fix it if it does. Update `references/state-schema.md` if it describes the old behaviour. Add cases to `dev/libexec/check-ralplan-state`. Existing cases that relied on approving with another Status are updated, not deleted. Move the open.md section to `closed.md`.

Completion: `approve` on a filed round with `Status: In Review` exits non-zero with that message and leaves `state.json` byte-identical. Verification: `dev/kein-dev check-ralplan-state`, plus `check-fsd-state` and `check-paralplan-state` (fsd and paralplan drive ralplan).

### T3 — `/kein:cancel --complete` names the abort route when ralplan runs disagree

In `plugin/skills/cancel/SKILL.md`, when one counted ralplan run (active, in `reviewing`) and one or more uncounted ralplan runs are live with no execute run, the selection paragraph and `### ralplan` step 1 must agree. The run stops in that case, and the report lists each live run with its lifecycle and phase and the exact `ocs state ralplan abort <state> --reason <text>` command for the runs that are not the one to complete. Mirror any user-facing wording in `docs/*/reference/skills.md`.

Completion: the two places give the same answer for every combination of counted/uncounted ralplan runs and execute runs, checked by reading. Verification: read-through by a reviewer lane, and `claude plugin validate plugin`.

### T4 — Final-audit passes that were voided stay in the record

`ocs state execute audit --lanes` refuses a `BLOCK`, so a pass that blocked leaves no trace in state, and the receipt of a run that needed corrections after audit looks like one that passed first time. Make `audit --lanes` record a pass whose lanes returned `BLOCK` (or a blocking finding) into a `final_audit_history` list — each entry the pass's lanes with verdicts and findings and the fingerprint they read — instead of refusing it, and still leave the audit open (not passed) so the lead corrects and runs another pass. When a later `audit --verification` reopens the audit on a new tree, earlier passes move into the history too. `close` keeps `final_audit_history` in the receipt. A run whose audit never blocked has no history entry, or an empty list — choose one and document it. Update `references/state-schema.md` and `SKILL.md` Finalization step 2.

Completion: a run with a blocked pass, a correction, and a passing pass closes with a receipt showing both. Verification: new cases in `dev/libexec/check-execute-state`, which passes in full.

### T5 — The lead can see which dispatched lanes have filed

Add a read-only command `ocs state execute lanes [state.json] <task-id>` that prints, for the task's current round, each role that has filed a report and its verdict line, so the lead can check before `review`. Roles dispatched but not filed cannot be known by state unless state records dispatched roles; print what state knows and say so in the help. Also print the filed roles in `submit`'s output if that is a one-line change. Document in `references/state-schema.md` and in `SKILL.md` Task Loop step 4 (one clause).

Completion: after one of two lanes files, `lanes` lists that one role and its verdict. Verification: cases in `check-execute-state`.

### T6 — `checkpoint` stamps `worktree.observed` when the candidate leaves it out

A hand checkpoint whose candidate omits `worktree.observed` is treated as `"auto"`, the way `revision: "auto"` already works. A candidate that writes an explicit stale fingerprint is still refused as now. Update the hint text and `references/state-schema.md`.

Completion: a candidate without `observed` after an edit to the tree checkpoints successfully. Verification: cases in `check-execute-state`.

### T7 — `dispatch --cite` takes any tracked file in the worktree

`dispatch --lead --cite PATH` accepts a git-tracked file that exists in the worktree even when it is outside the task's scope, since a citation records what the lead read, not what it changes. A directory, an ignored file, an untracked file, or a missing file is still refused. Update the refusal text, `references/lanes.md` and `state-schema.md` where they say "inside the task's scope".

Completion: citing a tracked out-of-scope file is accepted; citing an untracked one is refused. Verification: cases in `check-execute-state`.

### T8 — `reconcile` reports a tree that moved during an audit pass

When the audit is open, `ocs state execute reconcile` compares the current fingerprint with the one the audit was opened on and, if it differs, says so in its first line ("the tree moved since the audit opened; the lanes now reading it will be refused") with the next action. No new command. Document in `SKILL.md` Finalization step 2 (one clause) and `state-schema.md`.

Completion: after `audit --verification` and an edit to a tracked file, `reconcile` prints that line. Verification: a case in `check-execute-state`.

## Verification for the whole change

Run in full at the end: `check-ralplan-state`, `check-execute-state`, `check-fsd-state`, `check-paralplan-state`, `check-waiver-lock`, `check-toss`, `check-stage-flags`, `check-agents`, and `claude plugin validate plugin` (no `--strict`). `git diff --check` is clean. English docs and their Korean twins change in the same commit.

## Out of scope

- Execute `open --primed` (recorded open in `.agents/docs/skills/execute/open.md`).
- The review-convergence research item in ralplan's open.md.
