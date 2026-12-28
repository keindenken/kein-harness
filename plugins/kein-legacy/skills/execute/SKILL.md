---
name: execute
description: Use when a bounded code change or executable implementation plan should be carried through implementation, verification, independent review, correction, and final audit.
argument-hint: "[plan path or task brief] [--reviewer claude|codex] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>] [--review final|task]"
---

# Execute

## Overview

Execute is a lead-owned code-development convergence loop. It advances tasks through focused implementation and fresh self-verification, and reviews the whole change in a final audit. By default (`--review final`) the lead accepts each task on its own re-run of the task's verification path; independent review, correction and blind re-review of each task belong to `--review task`. Approval status is not the entry gate; executability is.

It does not invoke RALPLAN.

## At entry

Read from this working directory when the skill loaded; `ocs state-dir` answers relative to it.

- `command -v ocs` → !`command -v ocs || echo "NOTHING ON PATH — no state command will run"`
- `ocs state-dir runs/execute` → !`ocs state-dir runs/execute 2>&1`

## References

- Read [state-schema.md](references/state-schema.md) before creating or resuming state.
- Read [task-ledger-template.md](references/task-ledger-template.md) before normalizing input.
- Read [review-contract.md](references/review-contract.md) before review, closure check, or final audit.
- Read [measurement.md](references/measurement.md) when a task's completion condition is a measured number, before writing that completion condition and again before reviewing the task.
- Read [lanes.md](references/lanes.md) only when the invocation names a vendor for a lane or `--executor lead` (`--lead`), or the run's state holds `executor` — `--reviewer claude,codex` for review, `--executor codex` for the implementation itself, `--executor lead` to let the lead implement a task.
- The command index is in [state-schema.md](references/state-schema.md), `ocs state execute --help` lists each command in one line, and `ocs state execute <command> --help` gives one command's flags.

## Entry and Resume

1. Resolve the canonical Git worktree and run root, the latter from `ocs state-dir runs/execute`. Resume or explicitly stop any occupying nonterminal run.
2. On resume, run `reconcile` and follow its exact next action. An input it reports changed is amended with its reason when the change was authorized, and blocked when it was not; a run does not restart because its plan moved. A transcript or old agent handle never proves completion; fingerprint drift requires inspection and fresh evidence.
3. Apply the executability gate. Approved, Draft, and unapproved plans and bounded briefs are eligible when outcome, scope, ordering, completion conditions, and verification paths require no invented material decision. Otherwise checkpoint `blocked`, and ask the one question that would unblock it when there is one.
4. Normalize mechanically and open the run with `start` before dispatch, passing `--primed`, `--executor lead` (or `--lead`), `--max-rounds <n>` and `--review final|task` here when the invocation named them — all are fixed for the run's whole life. Pass `--review` only when the invocation names it. Refuse `--lead` beside an `--executor` naming another value before anything runs, since `start` never receives the other vendor. An unexpected Evidence Gate result blocks before dependent production work.

## Amendment

When an owner ruling or a factual correction lands in the plan or brief while the run is live, at any step, move the input with `amend --reason <text>`. The run cannot complete until every task accepted under an earlier revision is re-confirmed, so read Revision Re-confirmation in [review-contract.md](references/review-contract.md) before re-confirming. On a `final` run, re-run each affected task's verification path and record it with `reconfirm <task-id> --verification <file>`; a red re-run opens a correction. On a `task` run, dispatch the lane and record it with `reconfirm --lanes <file>`, which a `final` run may also use.

## Task Loop

Steps 1–3 hold under both review modes, and steps 4–7 are the `--review task` loop. Under `--review final`, the default, they give way to this:

- Run the task's verification path again on the current tree and accept with `ocs state execute review <task-id> --verification <file>`. The file names every command `submit` recorded and covers every `verification_path` entry, by a command identical to the entry or by `{"skipped": "<entry>", "reason": "<why>"}` for one that cannot be run. Round 0 of a task you implemented yourself (`dispatch --lead`) is the one case where `review <task-id>` alone accepts, on `submit`'s own run, when what `submit` recorded covers the verification path.
- A red re-run is recorded with the same command. It opens a correction at the next round naming the failed commands and exits non-zero; correct, `submit`, and run the path again.
- No reviewer is the default path. Dispatch one for a risky task (security, data migration, an interface other tasks build on), file and name it as in step 4, and pass `--verification` beside `--roles`; once any lane has filed, an accepting call that does not name it is refused.
- A reviewer role that returned `BLOCK` is closed only by an acceptance carrying a current `PASS` or `REVISE` from a reviewer of that role, so a later round of that task needs a lane of every role that blocked. Do not move a filed report aside with `reopen-lane` to accept without its role; the state does not stop it.
- Dispositions, commits and parking follow step 7 and step 8. `--primed` changes nothing under `final`, and `--max-rounds <n>` bounds the blocked passes of the final audit; the blind re-review after a correction is the audit's.

1. Run `dispatch` for a task, which seals its scope before anything writes, and only then dispatch one focused `kein-legacy:executor` with that scope, completion condition, repository instructions, and verification path.
2. Apply repository testing policy first, then explicit input RED, test-first, or TDD requirements. If both are silent, Execute does not require strict TDD, but verification remains mandatory.
3. After every implementation or correction, capture fresh Executor self-verification and record it with `ocs state execute submit`, which opens the review. Self-verification is not approval.
4. Select at least one independent reviewer by risk and evidence question. Complementary read-only lanes may run concurrently when their dispatches share one message. Each lane files its own report (Filed reports, below). Wait for all selected lanes, then run `ocs state execute review <task-id> --roles <the roles you dispatched>`. It checks only the roles you name, so name every lane you dispatched: a lane that never filed and is not named is left out without a refusal. It records the round's verdicts and findings and lands the task in `accepted` or `correcting`.
5. On `BLOCK`, `review` opens the correction round and clears the stale evidence itself, and the findings it records on the task are the one consolidated correction brief, every finding of the round; the Executor is handed the paths of the round's reports, not their text. Choose the original or a fresh Executor, correct, and `submit` again. Under `--review task` with `--max-rounds <n>`, a `BLOCK` still open at the last round writes the blocked checkpoint instead of opening another and exits non-zero (Correction and Closure in the review contract): report the open findings to the owner. Nothing is accepted by running out of rounds.
6. After correction, dispatch at least one newly spawned blind reviewer over the complete current result, excluding earlier findings, verdicts, identities, correction notes, claimed fixes, closure results, and desired outcomes. Never continue an existing agent for an official round. On a `--primed` run this round's reviewer may instead be a new agent of the role that raised the `BLOCK`, its package adding the earlier findings and the correction as history; the review contract's Correction and Closure says how, and what its verdict binds to.
7. `review` accepts only when current-round verification and a fresh independent `PASS` or `REVISE` bind to the same task, round, and fingerprint (on a `--primed` run, one from a new agent of the role that raised the `BLOCK`, independence still required). Disposition each `REVISE` finding at acceptance; `<index>` counts from 0 within that role's filed findings, and What acceptance carries in the review contract says when each route is allowed:
   - Fix it: `--fixed <role>#<index>`, with the verification path re-run on the corrected tree and passed as `--verification`; no fresh lane.
   - Promote it: a hand-written `checkpoint` that appends the task in the same checkpoint that removes the finding, its rationale quoting the finding's claim.
   - Carry it: `--carried <role>#<index>=<reason>`, where the review contract requires a reason.

   Commit only when no task sits between `submit` and being accepted, because a commit moves HEAD, which a task's fingerprint includes. Read the exit status of `review` and `checkpoint` before the next step, since a pipe hides it.
8. A decision the run cannot take parks the tasks that depend on it — `park` — and the rest go on to acceptance. Finalization waits for the parked ones, not the other way round. A parked task that will never run, or one that must run after work appended behind it, is withdrawn and, if its work is still wanted, appended again at the end of the ledger.

## Filed reports

Each reviewer lane files its own report with the command its package spells out, and its final message is the one line that command prints; `review` reads the reports. A refusal that says the worktree changed since the lane read it means the lane read another tree than the round holds, so you dispatch the lane again. `reopen-lane <task-id> --role <role>` moves a filed report aside for a rerun, and you file a codex lane's or a malformed response through the same command. Reconfirm and final-audit lanes do not file: they return text. Hand an Executor the paths of the reports it needs and put none in a reviewer's package: `hooks/lane-guard.py` stops a reviewer's read of one only as a speed bump.

## Finalization

1. After all tasks pass and before final audit, `kein-legacy:code-simplifier` is there for a behaviour-preserving pass over the changed code, where the tasks left something the final reviewers would otherwise have to read past. Any simplifier write requires regression verification.
2. When the branch must move onto a new base, rebase before this step, because a rebase after the final audit moves HEAD and voids it. Dispatch fresh final reviewers over the complete post-simplification tree and final evidence, and run the audit as the review contract's Final Audit defines it, stopping rule included: `ocs state execute audit --verification <file>` opens it on the tree as it is now, and `audit --lanes <file>` records a pass of lanes that read that tree. Any later mutation invalidates final approval; repeat the affected verification and final audit or restore and verify the audited tree. Under `--review final` the audit is the run's only review, so it is the second pair of eyes the lead layer asks for: nothing lands before it, where landing is a push or a merge into a branch other than the run's own, and the commits a final run makes along the way stay unpushed until `close`. A pass may split its lanes by task slice, `<role>@<vendor>:<slice>`, with the same labels on every pass.
3. Before committing, run `ocs state execute close`, which collapses state to the compact receipt, and report accepted tasks, any withdrawn tasks with their reasons, changed locations, final evidence, and residual risk. Do not create another durable report by default. On a `final` run, `close --waive-audit` waives the run's only review. When the input document carries a `report-to:` line above its first `## ` heading, a session that tossed this run is waiting on it: read [tossed-run.md](../toss/references/tossed-run.md) before `close`, and before you stop the run blocked or on a question.
