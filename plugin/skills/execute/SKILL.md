---
name: execute
description: Use when a bounded code change or executable implementation plan should be carried through implementation, verification, independent review, correction, and final audit.
argument-hint: "[plan path or task brief] [--reviewer claude|codex] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>]"
---

# Execute

## Overview

Execute is a lead-owned code-development convergence loop. It advances tasks through focused implementation, fresh self-verification, independent review, correction, blind re-review, and a whole-change final audit. Approval status is not the entry gate; executability is.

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
4. Normalize mechanically and open the run with `start` before dispatch, passing `--primed`, `--executor lead` and `--max-rounds <n>` here when the invocation named them — all are fixed for the run's whole life. `--lead` is `--executor lead`: pass the long form to `start`, and refuse `--lead` beside an `--executor` naming another value. An unexpected Evidence Gate result blocks before dependent production work.

## Amendment

`amend` moves the run's input in place, with a reason, wherever an owner ruling or a factual correction lands in the plan or brief while its run is live — mid-task, at resume, anywhere; it is not tied to any one step above. Each task's acceptance already records the plan revision it was made under, so `amend` does not by itself unseat any of them, but the run cannot complete until they are re-confirmed against the amended one: dispatch one fresh, independent lane per amendment, given the amendment and the complete current text of every task accepted under an earlier revision. A task it confirms moves to the amended revision; one it judges no longer satisfying its completion condition returns to correcting instead. Record the lane with `ocs state execute reconfirm --lanes <file>`, never by writing a verdict into a `checkpoint` candidate: the file holds one entry per task, `{task_id, role, verdict, fresh, independent, input_sha256, findings}`. Give the lane the plan's current hash in its brief; it echoes as `input_sha256` the hash of the input file it actually read, and copying the hash from the state into the file defeats the check. The command refuses an entry whose `fresh` or `independent` is false or whose hash is not the current one, stamps `reviewed_at` itself, and appends the verdict to the task's `reviewers` with the acceptance's own round and `worktree_fingerprint`. The verdict words are those of a review round: `PASS` with no findings, or `REVISE` with findings none of which blocks, confirms the task, which stays accepted with `input_sha256` moved to the current hash and a `REVISE`'s findings carried; a `BLOCK`, or any finding that blocks, returns the task to correcting. A first acceptance holds one verdict per role, so a later verdict of a role is a re-confirmation one. A `REVISE` is recordable whatever the role answered before, because it supersedes that role's earlier verdicts for coherence, and a `BLOCK` too below the `--max-rounds` bound; a `PASS` over the role's standing finding is not, because it supersedes nothing. `amend`'s own default next action names the lane and the task ids waiting on it.

## Task Loop

1. Run `dispatch` for a task, which seals its scope before anything writes, and only then dispatch one focused `kein:executor` with that scope, completion condition, repository instructions, and verification path.
2. Apply repository testing policy first, then explicit input RED, test-first, or TDD requirements. If both are silent, Execute does not require strict TDD, but verification remains mandatory.
3. After every implementation or correction, capture fresh Executor self-verification and record it with `ocs state execute submit`, which opens the review. Self-verification is not approval.
4. Select at least one independent reviewer by risk and evidence question. Complementary read-only lanes may run concurrently when their dispatches share one message. Each lane files its own report (see Filed reports below). Wait for all selected lanes, check which have filed with `ocs state execute lanes <task-id>` (state does not know who was dispatched, so compare its list with your own), then run `ocs state execute review <task-id> --roles <the roles you dispatched>`. It takes each role's report for this round, refuses while a dispatched role has not filed or a filed role is not named, records the round's verdicts and findings, and lands the task in `accepted` or `correcting`. `--lanes <file>` is for a round with nothing filed: one entry per role, with `fresh` and `independent` stated for each lane; the shapes are in state-schema.md.
5. On `BLOCK`, `review` opens the correction round and clears the stale evidence itself, and the findings it records on the task are the one consolidated correction brief, every finding of the round, and the Executor is handed the paths of the round's reports, not their text. Choose the original or a fresh Executor, correct, and `submit` again. When `--max-rounds <n>` is reached with the `BLOCK` still open, `review` writes the blocked checkpoint instead of opening another round (there is no blocked task status) and exits non-zero; report the open findings to the owner. Nothing is accepted by running out of rounds.
6. After correction, dispatch at least one newly spawned blind reviewer over the complete current result. Exclude earlier findings, verdicts, identities, correction notes, claimed fixes, closure results, and desired outcomes. A previous reviewer cannot approve the correction; its separate closure check can block but cannot approve — unless the run was started with `--primed`, in which case the reviewer that raised the `BLOCK` may be this round's reviewer and its verdict counts: it reviews the complete current result as any lane does, and is handed the round's earlier findings and the correction as history, not as the limit of what it reads. You may add a change summary you wrote, per earlier finding what was wrong, what changed and where, to its package as history of the same kind: it says what happened and never what to check, and the package still asks for a review of the complete current result; a fresh lane does not get it. That lane files with `--primed`, which records `fresh: false`. A blocking lane that raised nothing this round still gets a fresh lane.
7. `review` accepts only when current-round verification and a fresh independent `PASS` or `REVISE` bind to the same task, round, and fingerprint — or, on a `--primed` run, one from the reviewer that raised the `BLOCK`, independent still required. A `REVISE` lane's findings are dispositioned at acceptance: fixed before it, with `--fixed <role>#<index>` (`"fixed": true` on the finding in a lanes file) and the verification path re-run on the corrected tree and passed as `--verification`, with no fresh lane; promoted to an appended task by a hand-written checkpoint that appends the task in the same checkpoint that removes the finding, its rationale quoting the finding's claim (while a task stays accepted its findings change only by a re-confirmation `REVISE`, by adding or rewording `carried_because`, or by that promotion); or carried on this one, with `--carried <role>#<index>=<reason>` (`carried_because` in a lanes file) where the review contract requires a reason. `<index>` counts from 0 within that role's filed findings. A commit moves HEAD, which a task's fingerprint includes, so commit only when no task sits between `submit` and being accepted; read the exit status of `review` and `checkpoint` before the next step, since a pipe hides it.
8. A decision the run cannot take parks the tasks that depend on it — `park` — and the rest go on to acceptance. Finalization waits for the parked ones, not the other way round. A parked task that will never run, or one that must run after work appended behind it, is withdrawn and, if its work is still wanted, appended again at the end of the ledger.

## Filed reports

Each reviewer lane files its own report. The package carries the exact line, with the state path written out:

```sh
ocs state execute file-report <state.json> <task-id> --role <role> <<'EOF'
<the report JSON>
EOF
```

The report goes in as a quoted heredoc, or with `--file <path>`. A report piped from a quoted string is tested by the guard like any command, and one that names `reopen-lane` or a reports path in its text is refused.

The lane's final message is the one line it prints, `<role> <VERDICT> critical=<n>/<b> important=<n>/<b> minor=<n>/<b>`, where `<b>` is how many of that severity block, and nothing else. The line carries counts and no claim; a report's path follows from the layout in state-schema.md. A refusal that names a shape or a coherence error is fixed in the report and the report is filed again. A refusal that says the worktree changed since the lane read it is not fixed by changing the fingerprint or by copying it from `state.json`: the lane read another tree than the round holds, so it makes the refusal its final message and you dispatch the lane again. `reopen-lane <task-id> --role <role>` moves a filed report aside when the lane is to be run again. A lane that cannot file, a codex lane or a malformed response, is filed by you through the same command; reconfirm lanes and final-audit lanes do not file, and return their text as before.

Lanes now write to disk, so blindness between them rests on `hooks/lane-guard.py` and on your care: the hook refuses a reviewer subagent's Read, Grep, Glob or Bash call that names a filed report, and it is a speed bump with named holes, listed in the hook's own docstring: an ancestor search, a wildcard or another case in the directory name, in a Bash path as well as a pattern, a path the shell assembles at run time, a bare `lane-reports` word, a heredoc body a shell or interpreter runs, MCP file tools, a shell command run through another built-in tool such as Monitor, and a Codex lane. Hand an Executor the paths of the reports it needs; the executor and the planner are the roles the hook lets through.

## Finalization

1. After all tasks pass and before final audit, `kein:code-simplifier` is there for a behaviour-preserving pass over the changed code, where the tasks left something the final reviewers would otherwise have to read past. Any simplifier write requires regression verification.
2. When the branch must move onto a new base, rebase before this step, because a rebase after the final audit moves HEAD and voids it. Dispatch fresh final reviewers over the complete post-simplification tree and final evidence. The audit is the sequence the review contract defines, with its stopping rule: a later pass reads the previous pass's findings and their dispositions, and from the third pass on a newly raised finding is carried rather than fixed unless it cites a completion condition or is this run's own regression. Any later mutation invalidates final approval, and `ocs state execute reconcile` says so while the audit is open when the tree has moved since it opened; repeat the affected verification and final audit or restore and verify the audited tree. The audit's records are written by `ocs state execute audit`: `--verification <file>` opens it on the tree as it is now, and `--lanes <file>`, the file `review` takes, records a pass of lanes that read that tree. It refuses a verdict its own findings contradict before writing, because the validator holds a final-audit verdict to coherence only at `close`. A pass that returns `BLOCK` or a blocking finding is recorded in the run's `final_audit_history`, which the receipt keeps, and the run leaves `final_audit` for `task`: fix it, verify, and open the audit again with `--verification`.
3. Before committing, run `ocs state execute close`, which collapses state to the compact receipt, and report accepted tasks, any withdrawn tasks with their reasons, changed locations, final evidence, and residual risk. Do not create another durable report by default. If the input document carries a `report-to: <handle>` line above its first `## ` heading, a session that tossed this run is waiting on it: send that report once with `orca orchestration send --to <handle> --type status --subject '<slug>: <completed|blocked>' --body '<the report>'`, naming the worktree path, and do the same when the run stops on a question, since nobody else is watching this session.
