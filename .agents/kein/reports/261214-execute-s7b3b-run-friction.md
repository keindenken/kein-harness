# execute: friction found while running descvi iframe-preview-1 L5 S7b3b (2026-12-14)

Reporter: the lane L5 lead session in the descvi worktree `iframe-l5-unit`, run `261214-192941-iframe-s7b3b` (`--executor lead --max-rounds 3`, 6 tasks, 36 checkpoints, closed).

Five places where `ocs state execute` made the lead work around it or left a failure invisible. Each has what happened, why it costs something, and a suggested change. None blocked the run in the end.

## 1. `dispatch --cite` refuses a file outside the task's scope

What happened: a task appended by hand-written checkpoint covered five comment files. The natural citation was `s6-framed-keyboard.test.tsx`, the file the new comments name as the owner of a path. `dispatch --lead --cite <it>` answered "citation ... is not a file inside the task's scope at dispatch" and I cited one of the five scope files instead.

Why it costs: a citation is evidence the lead read something, and the file a change points at is often outside the scope that changes.

Suggested: accept any tracked file that exists in the worktree for `--cite`, or keep the scope rule and say in the refusal that a read-only citation outside scope needs a different flag.

## 2. A hand-written checkpoint cannot fill `worktree.observed`

What happened: appending a task by `checkpoint` was refused with "Candidate observed fingerprint does not match the worktree", because the saved `observed` fingerprint predated my last edit. The `next:` line said to write `"observed": "auto"`, which worked.

Why it costs: the first attempt always fails after any edit since the last command, so the hint is the real interface.

Suggested: have `checkpoint` stamp `observed` itself when the candidate leaves it out, as `revision: "auto"` already works.

## 3. A reviewer that skips `file-report` is invisible until `review` runs

What happened: a code-reviewer returned `code-reviewer PASS critical=0/0 ...` as its final message but never ran `file-report`. Nothing showed it; `review` later refused with "no lane has filed for ... round 0". I asked the same subagent to file, and it did.

Why it costs: the final-message line looks complete. A lead that reads it as the verdict and moves on loses a round, and a different lead might copy the verdict into a `--lanes` file instead of re-asking.

Suggested: a one-line `ocs state execute lanes <state> <task>` that lists, per dispatched role, filed or not, so the lead can check before `review`. Alternatively print the round's filed roles in the output of `dispatch`/`submit`.

## 4. A final-audit lane that BLOCKs cannot be recorded

What happened: the audit's first pass had a critic BLOCK. `audit --lanes` refuses a BLOCK or a blocking finding ("fix it and open the audit again, and the pass's findings stay in the lane's own report"), so the state holds no trace that the pass happened. The next pass's brief carried the findings by hand; four passes later the state shows two PASS verdicts and an empty finding list.

Why it costs: the receipt's residual risk is read from the state. A run that needed three corrections after audit BLOCKs closes looking the same as a run that passed first time, and the only record is whatever the lead wrote into a brief.

Suggested: keep the voided pass's verdict and findings under `final_audit_history` (not bound to the final fingerprint) and show them in the close receipt.

## 5. A tree change during an audit pass is not detected

What happened: I fixed one test file while two audit lanes were reading. One lane noticed the changed mtime and said so in its report. The harness said nothing; both verdicts were bound to a fingerprint the tree had already left.

Why it costs: whether the lead notices depends on a lane happening to look at timestamps. The verdicts only fail later, when `audit --lanes` compares the fingerprint, by which time the lanes have finished and been paid for.

Suggested: when a lane is dispatched during `final_audit`, record the fingerprint, and have `ocs state execute reconcile` (or a new `audit --check`) print "tree moved since the lanes were dispatched" the moment it differs, so the lead can stop the lanes early.

## Not harness faults, recorded for completeness

- `with-lock -- sh -c "... echo ended exit \$?"` printed a literal `$?` in a log because of my own quoting; the real exit came from the tool's summary line. No change wanted.
- The backgrounded gate's "completed" notification fires when the wrapper exits, not the gate. The `ended exit` line in the log is the real end. This is documented in the descvi `AGENTS.md`-adjacent rules, so no change wanted.
