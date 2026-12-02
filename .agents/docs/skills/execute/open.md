# `execute`: what is still open

## The lead still reads the clock for a hand-written checkpoint

As of 2026-11-28 `reconfirm` stamps a re-confirmation verdict's `reviewed_at` itself, and binds the verdict to the plan's hash instead of a time. Two times are still written by the lead on a hand-written checkpoint: a final-audit verdict's `reviewed_at`, and `observed_at` on a verification entry the lead writes at `regression_verifying` or `final_audit`. After the 260923 run's ledger carried invented round-minute and future times, the lead of the 260926 slice-chain run ran `date -u` before every checkpoint, dozens of calls in one run; `submit`, `review`, `abort` and `close` now stamp their own times, which leaves these. A re-confirmation verdict's `reviewed_at` should stay literal, because the rule that refuses a verdict older than the amendment it judges reads it for its meaning, and stamping it at checkpoint time would make that rule unable to fire. A final-audit verdict has the same question as a re-confirmation, when the lane judged and not when the lead recorded it, and the run-level verification has no command that records it.

Options, not yet decided: `checkpoint` accepts `"auto"` for `observed_at` on a run-level verification and stamps its own clock; or the run-level command described in the final-audit entry below records the verification and the tree together with its time, and an `audit` command stamps the verdicts, leaving only the re-confirmation's `reviewed_at` literal.

**Reopen when** a final-audit checkpoint is designed as a command, or a ledger again carries a time nobody read from a clock.

## What stage 1 of the `ocs state` simplification left open

The measurement that motivated stage 1 is in `.agents/kein/plans/state-simplify-stage1.md`: 2108 checkpoints for 238 tasks in 19 completed runs, 8.9 per task where a first-time pass needs 4, and about thirty wrapper scripts leads wrote around the raw `checkpoint`. It added `execute abort`, `close` and `submit`, removed the ralplan `complete` alias, and made fsd print `execute abort` in its recovery. Left open:

- **`SKILL.md` and the references still tell a lead to hand-write checkpoints** for what no command writes: the amendment re-confirmation, the final audit, `blocked` and `interrupted`, and promotion of a finding to an appended task or appending one. Stage 1b closed the verifying and completion half (`submit`, `close`) and stage 2 the reviewing and acceptance half (`review`), so a lane's verdicts, a correction round and an acceptance are no longer hand-written. Whether the lines that tell a lead to run `split-check` before `dispatch` and `validate-plan` before `start` or `open` can go was decided by deleting both commands in stage 2. **Reopen when** a command is designed for one of the remaining checkpoints, or a lead reports one of them costing a round.
- **`submit` accepts a task already in `verifying`**, which the task's written condition did not say; a red result is resubmitted that way. `submit` also touches no findings, run-level `latest_verification` or `final_audit` verdicts, so a stale blocking finding at the `--max-rounds` bound, a stale run-level list or retained verdicts must be cleared by a hand-written checkpoint first; the section covers the first and the blocked-lifecycle refusal, not a stale run-level list, retained verdicts or an `interrupted` run.
- **Two disjoint tasks submitted in a row** leave one `current_task_id` and one default `next_action`, the latest task's, so `reconcile` returns a single resume instruction. A hand-written checkpoint holds the same single field and `--next` exists; unmeasured whether parallel disjoint tasks are common enough to want a per-task field.
- **A run whose recorded worktree directory is gone cannot be aborted**, because the checkpoint fingerprints the root. A hand-built aborted checkpoint has the same limit. Neither reviewer could build the fixture (`git init` is refused in a worktree-entered session), so it is unverified.
- **Carried review findings, all minor:** `abort`'s completed-run refusal is proven against a stub `{"lifecycle": "completed"}` rather than a real receipt; `close` shows the receipt-shape messages before the completion rule's own, so a lead may try to repair a receipt it never writes; the `close` section proves the close-before-committing hint only on the refusals that never reach `_promote`, so a hint added to every `_promote` refusal would pass.
- **`close` duplicates the accepted and withdrawn projection from `validate_transition`** (a third copy sits in the check's `_hand_receipt`). A drifted copy fails loudly, so it is not a silent risk; one shared helper would remove it.
- **The final audit's first pass was thin for one lane.** The adversarial lane could not write files in its session and traced the whole diff by reading; the per-task reviews are where the mutation testing happened (about 250 scratch mutants across the five tasks). Stages 2 to 4 should not rest on the final audit for proof of a new section.
- **Stages 3 and 4 of the design review are not started:** replacing the fsd stage association (`post-bash`, `attach`, the belonging test) with a child `run_id` that carries the flow's `run_id` plus a start refusal, and making fsd's stage list data with a document-stage kind for stages without a state machine. `.agents/docs/skills/fsd/open.md` holds the hook-side residuals both would touch.

## What stage 1b of the `ocs state` simplification left open

Stage 1b made `split-check` and ralplan `validate-state` hidden legacy commands (out of `--help`, a generic `legacy:` line on stderr when run), made `close` print its summary line, and cut the three `state-schema.md` files to 6.7 KB (execute, from 35 KB), 8.3 KB (fsd, from 63 KB) and 5.2 KB (ralplan, from 12 KB). The plan asked for about 4 KB for the ralplan schema; the review restored the run-root location, the closure-clearing remedy, `approve --verdict` and the `fix` entry constraint, which a refusal teaches only after a round is spent, and the final audit carried the overshoot rather than trim again. Stage 1b's own run closed at 33 checkpoints for 5 tasks, 6.6 per task against the 8.9 baseline and the target of 5 or fewer: `submit` and `close` replaced the hand-written verification and completion checkpoints, but acceptance, correction rounds and the final audit are still hand-written. Left open:

- **The `close` line's N is the receipt's `revision`**, which is one lower than the checkpoints a run made (`start` is revision 0 and `close` is itself a checkpoint). It was chosen to be comparable with the 8.9 baseline, but the plan does not record how the 2108 was counted. If that counted `revision + 1`, the printed figure reads low by one per run.
- **Reports may dirty the tree.** `.agents/kein/reports/` is tracked on purpose. If a report moves a running run's fingerprint or dirties `git status`, add the directory to `.gitignore`; `AGENTS.md` says so.
- **Schema facts a refusal teaches instead of the prose:** the shape of the hand-written re-confirmation checkpoint after `amend` (execute), that `continue` prints the successor's `state.json` path (fsd), when a lead runs `enter` by hand (fsd), and `approve --verdict` is now one line in the ralplan command index. Each is taught by a validator message; a fixture of lead runs would show whether any costs a round.
- **Prose that still points at the old flow:** `plugin/skills/ralplan/SKILL.md` step 3 says "Compute both hashes and checkpoint", although `start` and every command read the hashes; `plugin/skills/fsd/scripts/hook.py` lines 2, 22 and 208 and `plugin/skills/research/SKILL.md` cite `docs/`, which is not shipped.
- **Smaller code notes:** `_field_set_error`'s docstring names five of the commands that build their own state and omits `park`, `unpark`, `withdraw` and `amend`; `_close_summary` runs after the receipt is committed, so a failure there would exit non-zero for a close that succeeded (unreachable today); `check-worktree`'s run-root argument is ambiguous between `runs` and `runs/execute`.
- **Python 3.10 to 3.13 are untested**; the checks ran under 3.9.6 and 3.14.6.

## What stage 2 of the `ocs state` simplification left open

`ocs state execute review` landed with the stage's tasks 001 to 003; the plan is `.agents/kein/plans/state-simplify-stage2.md`. It removes the typed derivable fields of an acceptance and a correction round, not checkpoints: a task that passes first time stays at 4 and one BLOCK at 7. Left open:

- **The final-audit checkpoint is still hand-written, and `audit` is not small.** The lane-record builder `_lane_records` takes the target's task id, round, fingerprint and time as arguments so an `audit` command could reuse it, but five facts make the target different from a task review. A task review binds to the verification `submit` recorded at the tree the lanes read, and the final audit has no such record: the run-level `latest_verification` is written by hand, and writing `"auto"` would bind the lanes to whatever the tree is at that moment. The validator holds a final-audit verdict to coherence only at completion, so a judgement in the command would add a precondition the validator lacks at that edge. The findings rule differs: final-audit passes are not blind, and the run-level list keeps findings rather than superseding them per role. There is no BLOCK route, since a blocking finding cannot sit at `final_audit` and reopening is `accepted -> correcting`, a different edge. And it runs once per run where `review` runs once or twice per task. What would make it small is a run-level analogue of `submit` that records the final verification and the tree the lanes will read, after which `audit` is the lane builder with that fingerprint. **Reopen when** a measured run shows the final audit's hand-written checkpoints, or a lead's wrapper for them, dominating the checkpoint count after `review`, or the owner asks for it.
- **The last allowed round under `--max-rounds` is still a dead end that `review` does not remove.** With `--max-rounds N` of 2 or more, `review` leaves the correcting task's blocking findings on it, because the checkpoint derives `blocking_roles` from them as the round opens, and `submit` at the last allowed round refuses a `reviewing` task with an open BLOCK (`at --max-rounds N's bound with an open BLOCK`); `park` refuses a dirty write-active task, and `execute` has no way to raise the bound (ralplan's `open --max-rounds` does). A hand-written checkpoint that clears the `blocks` markers lets `submit` through, and nothing but one schema sentence teaches it. Counted on 2026-11-21 over the 71 execute and fsd state files on disk, 4 set `--max-rounds` (all at 4, all completed) and none reached the bound with a BLOCK open. **Reopen when** a second run reaches the bound with a BLOCK open, or a bound raise on `execute` is wanted; the small follow-up is `submit` clearing the correction's blocking findings on its second checkpoint, which changes the `submit` section's bound case.
- **`review` reads the review contract per role, and the count that would settle it is incomplete.** The contract says a finding cannot be answered by deleting it from the list. `review` supersedes an earlier round's non-blocking finding of a role only when a lane of that role ran again, fresh and independent, so a fresh lane that fails to re-raise a real finding drops it with only a stderr list to show for it, and a blind `PASS` erases a finding that carried an explicit `carried_because`. Counted on 2026-11-21: completed runs keep no per-round history, so only 18 tasks from one run (text-canvas-7) with a BLOCK round and two or more snapshots are comparable; the 15 earlier non-blocking findings absent at acceptance (10 important, 5 minor) all came from roles that re-ran fresh and independent in the closing round, and the data holds no case of a role that did not re-run, which is the case that would decide it. The rule stays with `carried_because` unchanged, and its cost on a role that did not re-run is unmeasured. **Reopen when** an archived or live run shows a role that did not re-run in the closing round, or a lead reports a finding lost across a BLOCK round; if such findings are mostly important or critical, keep-with-`carried_because` is the better default.
- **Findings dropped on a BLOCK or blocked route are not listed on stderr.** Only the accepting routes print the superseded and dropped lines; the correcting and blocked routes drop blocking findings of an earlier round and non-blocking findings of a role that ran again without a line, as the plan intends. On an accepting round a blocking finding of a role that did not run again is dropped by design and reported on stderr only. **Reopen when** a lead reports a finding lost across a BLOCK round.
- **Some cases are finished by hand, and no run has shown the cost.** A state holding a legacy-shaped finding (the key set without `blocks`) is refused at acceptance with `Finding N must use the exact field set; missing ['blocks']` and finishes through `checkpoint`. A standing `important` or `critical` finding with no `carried_because` cannot take one in a later round and cannot be `fixed`, because the lanes file carries only this round's findings; `review` warns when one is missing on a BLOCK round and not otherwise, and a state stuck that way finishes through `checkpoint`. Reopening an accepted task (`accepted -> correcting`, used after a final-audit finding) has no command. **Reopen when** a lead reports a refusal on one of these that the schema's sentence does not teach, or two runs write a wrapper for the same case.
- **Promotion to an appended task after a review is hand-written, and its composition with the accepted task is not shown by a run.** The finding stays on the accepted task as carried, because a `REVISE` verdict needs a finding of its own role and an `important` or `critical` one needs `carried_because` at review time. **Reopen when** a lead promotes a finding after review and a refusal teaches something the prose does not.
- **The schema's wording is short of bytes.** `state-schema.md` was 7671 of a 7680-byte cap before `reconfirm` took it to about 9.3 KB; no check in `dev/` or `plugin/` enforces that cap. It does not say that `fixed: true` and `carried_because` on one finding are refused (`A fixed finding carries no carried_because`); that a BLOCK's brief is the standing findings plus the round's findings, a role that did not run again, or ran without `fresh` and `independent`, keeping its non-blocking ones; or that the `carried_because` warning prints on BLOCK rounds only. Its heading "Shapes a lead writes by hand" now applies to the re-confirmation and final-audit checkpoints only. **Reopen with** the next edit of the schema, or when a lead is refused for a combination the schema does not name.
- **`review-contract.md` still says the `--max-rounds` stop is a lead-written blocked checkpoint**, while `review` writes it. The plan left the contract's text unchanged. **Reopen with** the next edit of the contract.
- **`dev/kein-dev` overwrites `KEIN_ROOT`**, so a mutation run through it silently tests the real plugin. Mutation runs call `python3 dev/libexec/<check> --only <section>` directly with `KEIN_ROOT=<scratch copy>/plugin`. **Reopen when** `kein-dev` learns to keep a caller-set `KEIN_ROOT`, or a mutation proof is again run through it.
- **Carried minors of the `review-input` and `review-routes` sections:** the non-dict lane and finding guards, the dropped-findings stderr list with several entries, acceptance driven at round 3, and the BLOCK-with-`fixed` refusal checked only at flattened finding index 0. **Reopen with** the next edit of `review-input` or `review-routes`.

## A run blocked at the `--max-rounds` bound has no taught way out

`review` now writes the blocked checkpoint itself, and the schema says a lead leaves `blocked` by checkpointing `lifecycle` `active` and `phase` `task`. What the stage 2 plan's second round raised and nothing settled: the task is still `reviewing` at the bound with an open BLOCK, and `reviewing -> correcting` is refused there, so a lead deletes the findings or aborts, and the lifecycle refusal's wording cannot say "clear it by hand" as if that were enough. The neighbouring last-allowed-round entry under stage 2 is the same family.

**Reopen when** a run is blocked at the bound and the owner wants it continued rather than aborted, or a bound raise on `execute` is wanted.

## A completion condition's own wording cannot be corrected inside a run

`state.py` refuses any change to an existing task's `scope` or `completion_condition`, and `amend` moves only the plan. So when measurement falsifies the literal words a condition was ledgered with, the only exit is `blocked`, then abort and a new run. oh-my-claudecode 5.x gave ralph the opposite route: a criterion is replaced or superseded, the original kept verbatim with reason, evidence, authority and time, and every completion claim and approval bound to the criteria revision it was made under.

Deliberated on 2026-09-18 and not added. Every falsified ruling in the archived runs (`.agents/docs/artifacts/ledgers/260829-p47-run-state`, `260903-p48-run-state`: eight execute runs) was a plan clause, and the conditions defer to the plan ("DR47-6 lands", "the plan's §4 … text governs"), so `amend` carries the correction. The freeze is also what stops a lead fitting the condition to what got built; omc needed more than a dozen hardening commits to make its route safe.

**Reopen when** a run shows a condition written as literal values rather than a pointer — S48-1a's "20→8 / 80→16 clamped" is the shape — whose wording measurement refutes, and a lane's `blocks` cites that wording so the task cannot accept after the plan is amended.

The neighbouring question is in `.agents/docs/closed-threads.md`, "A plan correction ends the run": whether an amendment that touches the condition an already accepted task passed under should unseat that acceptance. That thread closed 2026-09-26 (4a41c57): a task accepted under an earlier revision now keeps the run from completing until a fresh lane re-confirms it against the amended plan. This section's own question — correcting a condition's wording inside a run, rather than what an amendment does to an acceptance already made — is untouched by that closure.

## A demonstration the lead runs has to leave files, because the verifier can only check files

Nothing in `SKILL.md` or `references/review-contract.md` says how an artifact the lead authors from its own run is evidenced. 2026-09-13 (descvi phase-50, task-008): the lead ran five two-worktree demonstrations and wrote the artifact from Bash tool results. The dev-server logs and gate runs had been redirected to files; the browser driver's JSON output, an `lsof` table and `curl` status lines had only been printed, yet the artifact said every block was copied from the captured logs. The verifier grepped every quoted line against the run directory, found those blocks in no file, and returned BLOCK; the first demonstration was re-run with every command's stdout tee'd into `task-008-logs/`. Two smaller costs: logs copied into the run directory in one batch carried one mtime, so the verifier could not corroborate timing from mtimes, and zsh's `echo` turned a `\b` in a quoted grep pattern into a 0x08 byte in a log header, so the quote could not match and round 2 was lost to that one byte (`printf '%s\n'` does not).

Options, not yet decided: a sentence in the lead prompt or the review contract ("a demonstration you ran yourself is evidence only as files written under the run directory as it ran"); a pre-lane check the lead runs, byte-exact whole-line membership of every quoted line plus `LC_ALL=C grep -c $'[\x01-\x08\x0b-\x1f]'` over the logs; or nothing, since the verifier already catches it at the price of one round.

`--executor lead` makes the lead the author of more artifacts that quote its own tool output, since a task it implements is verified from its own runs.

**Reopen when** a verifier again blocks on an artifact that quotes terminal output no file holds, or on the first `--executor lead` run whose verifier blocks on such a quote.

## The final audit's stopping rule is fed by the records task it appends

2026-10-10 (descvi e3-v4.5, `.agents/kein/reports/261010-execute-final-audit-records-loop.md`): a 9-pass final audit spent passes 7 to 9 on records findings (a commit SHA missing from a tracker, a wrong count, a quoted string, grammar). `review-contract.md` carries a new finding from the third pass on unless it cites a task's completion condition. Each records finding became a records task, whose completion condition names records, so the next records finding could cite it, and the carry rule never applied. The loop built its own exemption. Most of the cost was the project's: the plan header and a 23k-character tracker line sat in the plan input, and a records commit cannot name itself.

Options, not yet decided: a task whose completion condition names only records cannot be appended after a final audit began; a finding about a records task's records clause is carried like any other; or nothing, because one run is one measurement and the project-side fix (short tracker entries, commit ranges) removes the source. Declined in the same discussion: an `amend` kind that keeps run-level evidence (the input hash is what a task's acceptance stands over, and "changes no decision" would be the lead's own judgement), carrying from the second pass (passes 1 to 4 found real defects), and letting a lane answer `PASS` over carried findings (it is the guard against relabelling `REVISE`; the cost is that a clean pass reads `REVISE`).

Also left: `close` prints one stderr line, pinned by `check-execute-state`, so a "blocking none, carried N" summary that would make a clean final audit readable is not added while the close line is still being moved by the state simplification.

Done from the same report: a re-confirmation lane may answer `PASS` though its role wrote one of the acceptance's `fixed` findings, because it reads the tree that fixed it.

**Reopen when** a second run's final audit spends passes on records findings that cite a records task's completion condition.

## A running task's scope cannot be repaired

2026-11-28 (descvi e3-v4.13 colour-picker lane, `.agents/kein/reports/261128-execute-reconfirm-and-prose-scope.md`): a task's scope cannot change once it is running ("Existing task scope and completion condition cannot change during execution") and `withdraw` takes only pending or parked tasks, so a scope found wrong during review is repaired only by accepting the task and appending a new one. The e3-v4.10 run did the same, withdrawing and re-appending a task whose scope `dispatch` refused. Whether that is the intended invariant, or a running task needs a scope-correcting edit, is not decided. Scope entries a fingerprint cannot read are now refused at `start`, `dispatch` and a task-appending `checkpoint`, which removes the commonest reason to need the repair.

**Reopen when** a third run repairs a scope through an appended task for a reason other than an unreadable entry.

## A lead-carried finding is lost on its role's next round, and lane uncertainty has no ledger channel

2026-11-28 (descvi e3-v4.14 S4 run, `.agents/kein/reports/261128-execute-close-coherence-and-lost-carried-findings.md`): two defects the reporter marked as not reproduced in isolation.

A minor finding the lead ruled carried during a BLOCK round vanished when that role's next fresh lane did not re-raise it, because "a role whose lane ran again, fresh and independent, replaces its own" (`state-schema.md`). A blind re-review is told not to see earlier findings, so a known minor finding survives only if the new lane finds it again. Replacement is the documented rule and the reason a fixed finding goes away, so this is a design question, not a slip. Options, not decided: a `carried_because` set during a BLOCK round pins the finding past replacement; or `review` warns when a replacement drops a non-blocking finding.

A lane's UNCERTAINTY, and residual risk the lead observes itself, have no ledger channel: every finding needs a `reviewer_role` from `agents.json`, so the lead borrows one and that role's clean PASS is then refused at close. Options, not decided: a run-level `residual_risks` list copied into the receipt and exempt from verdict coherence; or a `lead` `reviewer_role` that coherence ignores. Both touch what the receipt's residual-risk record means, and the first adds a schema field.

The refusal that names no finding and no remedy is the third defect in the report and is fixed separately, so the discoverability half of proposal 4 in `261010-execute-final-audit-records-loop.md` is covered.

**Reopen when** a second run loses a carried finding to replacement, or borrows a reviewer role for an item no lane raised.

2026-11-28, second report on the same cost (descvi e3-v4.10 gate-lock run, from its lead): `checkpoint` refused a PASS for a final-audit or re-confirmation verdict wherever the same role already had a carried finding, and an audit lane that really answered PASS was recorded as REVISE. The hint was clear and the check held. Suggested, not decided: the receipt notes that a REVISE comes from carried findings and not from a new objection. That is a cheap way to keep the cost of declining proposal 4 of `261010-execute-final-audit-records-loop.md` from misleading a later reader. The same lead also reports that after the owner allowed one hand-written checkpoint, every later one in the session, the final-audit checkpoint for `close` included, went through without a classifier prompt, so whether the classifier refuses that checkpoint alone on a fresh session is unmeasured, and the `audit` entry's reopen condition stays as written.

## `lead_citations` records who took a task at dispatch, not who wrote each round

Under `--executor lead`, `dispatch --lead` records the lead's citations on the task and in its receipt summary, and they are carried unchanged through correction rounds. `lanes.md` lets a fresh native Executor write a lead-taken task's correction, and nothing records that, so a receipt can show a task as lead-taken whose accepted change an Executor partly wrote. Per-round recording was left out deliberately for the first runs of the flag, whose receipt is what judges whether the lead's choice to implement held.

**Reopen when** a run's transcript or ledger shows the lead correcting a delegated task itself, or handing a lead-taken task's correction to an Executor.

## Completion conditions drop the plan's run-wide sections, and review rubrics add blocking asks the condition never had — raised 2026-11-28

**Source.** The 22 distinct `instruction:` blocks that survive come from descvi `ki-remaining`. That is the run `.agents/kein/runs/execute/260922-024733-ki-remaining-batch/`, with the plan `archive/260923-ki-remaining/plan-ki-10-remaining-batch.md`, whose sha256 matches the state's input. Each block was traced to its task's `completion_condition`, the plan, the codex lane brief, and the instruction files of the time. Measured 2026-11-28, read only. The scripts are in that session's scratchpad.

| Where the requirement lived | distinct | occurrences |
|---|---|---|
| (i) In the plan, not in the condition | 7 | 12 |
| (ii) Only in the lead's review brief rubric | 6 | 10 |
| (iii) An instruction-file rule | 3 | 3 |
| (iv) Already citable through a condition clause | 6 | 7 |

14 of the 22 are records or docs findings. 11 echo a phrase from the lead's `Rubric (...)` line in the brief.

- **(i) lives in plan-wide sections.** The plan's §1.3 ("bind every story": RED before GREEN, the stale-comment census, no hard-wrap) and §2.1 (cite the fix by commit subject and test title) sit outside the story sections. A condition pulls in only its story ("the S4 story in plan… holds"), so they are not covered.
- **(ii) comes mostly from audit follow-up tasks with no plan section** (task-012 to task-018). There the brief rubric was the only statement of what to check.
- **(iv) needs nothing.** The story clause was citable, and a sibling finding did cite it. Since `de4b997`, an `instruction:` that is not a file quote is refused, so a lane now has to cite the clause.
- **Limits.**
  - The test-engineer lanes' briefs were not saved.
  - Rounds are inferred from file names.
  - The (i)/(iv) line is a judgement. Reading §1.3 as part of every story moves about four items from (i) to (iv).
  - About 20 more values in the raw `.out` files, mostly final-audit passes, were not classified.

**Blind re-classification (2026-11-28).** A `kein:critic` was given the same data but neither the counts nor the conclusion above, and set its own reading rule before classifying.
- **Its rule (R1):** a condition covers only the plan section it names by label, and a plan-wide section is not covered by a condition that names one story. Under R1: (i) 5 distinct / 9 occurrences, (ii) 7 / 10, (iii) 3 / 3, (iv) 7 / 10.
- **Under the opposite rule,** where a section that "binds every story" is part of each story clause, (i) drops to 0, (iv) rises to 14 / 20, and (ii) stays at 6 / 10.
- **So what holds under both readings is (ii).** Asks that live only in the lead's review rubric come to about ten occurrences, mostly in the follow-up tasks 012-018, which name no plan story.
- **(i) is a question of reading, not of transcription alone.** The state's check is literal: a reviewer can cite "the S4 story … holds" and the clause passes. So whether a §1.3 violation could block through it depends on whether §1.3 is read into that clause. Nothing says which reading holds. Stating the rule (in the plan template or `review-contract.md`) may be enough without carrying sections into each condition.
- **A separate finding** about task-016, investigated 2026-11-28 and recorded below under "task-016 investigated".

**Decided by the owner (2026-11-28).**
- **Plan-wide sections: (A), a reading rule.** `references/review-contract.md` now says a clause naming a plan section also covers every section of that plan that says it binds every story or task, so a reviewer cites that clause. Nothing carries sections into conditions mechanically. Whether a defect really falls under such a section stays the reviewer's and the lead's judgement.
- **Rubric-only asks: (X), they do not block.** An ask that lives only in a review brief is a non-blocking finding unless the lead first writes it into the completion condition. That is how the `de4b997` check already behaves.
- **Still open:** with (X), the follow-up tasks a lead appends mid-run (the task-012 to task-018 shape) need their completion conditions written as fully as plan tasks, because their brief rubric can no longer block. Nothing helps the lead do that yet; a proposal is below under "Follow-up tasks a lead appends".

**Reopen when** a run shows a follow-up task accepted over a rubric finding that its condition should have carried, or a reviewer citing a story clause for a plan-wide defect is disputed.

### task-016 investigated (2026-11-28, read only)

The question was how task-016 was accepted with its condition unmet. The run is descvi `ki-remaining`, `.agents/kein/runs/execute/260922-024733-ki-remaining-batch/`, and its state is a completed receipt: `accepted_tasks` keeps only `id`, `title`, `completion_condition` and `carried_findings`, so the verdicts and the lead's `Blocks` are not in `state.json`. They are reconstructed from the saved briefs and the lane's raw output, `briefs/task-016-review-r{0..6}.md` and `.cr.out`. Only the code-reviewer lane's output was saved for this task, and the open list already notes the test-engineer briefs were not.

**The premise did not hold for the tree that was accepted.** The task went seven rounds, and the condition was enforced in six of them.
- **Condition:** "a permanent deterministic row exercises the post-re-navigation selection under the same injection, and reverting that call site to a bare click turns that shipped row RED".
- **r0 to r3: the shape the user described.** The lead's brief says in its own words that the attempt "produced a NEGATIVE result" and the condition is "NOT met as written — judge whether recording the negative result is the right disposition" (`task-016-review-r0.md:9`, and r1, r2). The new row passed 3 of 3 with a bare click as well as with `selectSettled`. In r3 the row was dropped: "no row was shipped … deliberately NOT met — judge whether the disposition is right".
- **What the lane returned, and what was recorded.** The code-reviewer answered `REVISE` in r0 to r5, and every round carried a finding whose `Blocks` is the condition clause verbatim ("a permanent deterministic row exercises the post-re-navigation selection under the same injection, and reverting that call site to a bare click turns that shipped row RED"; r5 cites its first half only). So the lane declined the invitation to waive the condition, and `review` kept the task out of `accepted`. r0 and r2 and r3 also carried a `regression:` or `instruction:` finding. The lead's verdict word each round is not recoverable from the receipt; the follow-up briefs show it corrected rather than accepted.
- **r4 to r6: a different shape, accepted at r6.** The lead stopped trying for a standalone row and put the injection into the existing story row's revert half. r4's gate failed on a counter a 300 ms timer had only started, r5's on the selected-oid assertion, r6 added load-event synchronization. `red/S3-c9-story-bare-click.log` shows the bare-click variant failing 3 of 3 at the `#dsh-name-oid` assertion, `green/S3-c9-story-x3.log` the shipped row passing 3 of 3, and r6 was `PASS` with `Findings: None`.
- **So the condition, read for its substance, was met at the accepted tree.** Read literally it was met by stretch: no new row exists, and "that shipped row" is the existing story row. Nothing in the state recorded that the lead and the lane read it that way.

**What did carry weight, and what could have caught a real miss.**
- **The mechanism that held was the lane's `Blocks` plus the lead's refusal to accept over it.** `review` will not land a task in `accepted` over a blocking finding. That is the only coupling between a condition and an outcome, and it worked here because the lane cited the clause each round.
- **A verdict/condition coherence check in `state.py` cannot exist.** `_verdict_coherence` compares a verdict with the same role's findings, both of which are lane output. Whether a condition is met is a fact about the tree that the state cannot read, and a lane's brief is not in the state at all, so the state cannot see "NOT met as written" either.
- **The gap is the contract's wording.** `review-contract.md` does not say a lane judges the condition as written, and does not stop a lead from asking the lane whether an unmet condition may be waived. Here the lead did that in r0 to r3 ("judge whether the disposition is right"). Had the lane answered `PASS`, the task would have been accepted with the condition unmet and with nothing recording that the lead had asked for the waiver. A condition the lead believes cannot be met has no route in the run (the entry "A completion condition's own wording cannot be corrected inside a run" is the neighbour), so the temptation to ask the lane is structural.

**Proposed fix, not implemented, and its cost.**
1. A sentence in `references/review-contract.md`: a lane judges the completion condition as written. A brief states it verbatim and does not ask the lane whether it may be waived or re-read. A lead that thinks a condition cannot be met takes it to the owner (`blocked`), and a condition satisfied by a different shape than its words name is stated as such in the brief for the lane to judge against those words. Cost: one sentence, no state change, no new check. It cannot be enforced, since briefs are not state.
2. If a measurable version is wanted, a `--condition-met` style field on each lane in the `review` lanes file (`met | not-met`, required, a `PASS` over `not-met` refused). Cost: a new required field on every lane of every review, which is the per-round typing `review` was built to remove, and it is self-reported by the lane, so it moves the question without answering it. Not recommended until a run accepts over a condition a lane marked unmet.
3. Record the reading. When a task is accepted by a shape its condition's literal words do not name (here "a row" met by an extended row), the lead says so in `next_action` or the receipt's note. No command carries a free-text note today; that is the cost, a field, so this one waits on item 2's reason to exist.

**Deliberated 2026-11-28: do not add either proposal.** An independent `kein:critic` judged both in `/kein:deliberate` Before mode.
- **The lane-judges-as-written sentence.**
  - It is already held. A `Blocks` value quotes the clause verbatim (`references/review-contract.md:36`), a falsified condition has no in-run route (`task-ledger-template.md:14`), and a blind lane gets no desired outcome (`review-contract.md:11`).
  - Exposure is one task in the one run whose briefs survive. That task's lanes refused every time, and it was accepted only on a tree that met the condition.
  - The word "reinterpret" would forbid an honest question such as task-009's "judge whether that row covers the story".
- **The follow-up template line, the `SKILL.md` sentence and the checkpoint hint.**
  - `review-contract.md:40` already says a brief-only ask blocks only once it is in the condition, and the lead reads that contract before review.
  - Across the 36 archived states, the 47 appended tasks have longer conditions than the others: median 461 characters against 338. Only ki-remaining's 012-018 were thin.
  - No run has yet gone through the de4b997 rule.
  - If the reopen condition below fires, the cheapest addition is one clause in the append sentence at `task-ledger-template.md:14`, and nothing in `SKILL.md`.

**Reopen when** a run accepts a task over a condition its lane marked unmet, or a lead's brief again asks a lane to waive a condition.

### Follow-up tasks a lead appends (proposal, 2026-11-28, not implemented)

**How a task is appended today.** `SKILL.md` has no step for it. `task-ledger-template.md` says to append a newly discovered necessary task "only with its title, scope, rationale, completion condition, and verification path", and `state-schema.md` says `checkpoint` is the route. The lead hand-writes the task into the candidate's `tasks`. `validate_transition` requires only that it begins `pending` at round zero (`Newly appended tasks must begin pending at round zero`), and the task validator requires `completion_condition` to be non-empty text. Nothing compares the condition with anything, and the brief that will carry the rubric is written later, at `dispatch` and `review`, outside the state.

**Why this now matters.** With (X) the lane can block only on a clause of the condition, so for a task-012-to-018 follow-up, whose plan has no section to point at, the condition is the whole definition of done. The condition a lead writes while appending is typically a one-line restatement of the audit finding.

**Smallest aid, in order of cost.**
1. **A template line (recommended first).** In `task-ledger-template.md`, where appending is described, say that an appended task's condition is all a lane can block on, so it lists each thing its review will ask, one clause per ask, each a self-contained sentence a lane can quote verbatim; an ask that is only in the brief will be recorded as non-blocking. One sentence, and the same sentence in `SKILL.md`'s review step so a lead writing a brief meets it. No code.
2. **A hint when a task is appended.** `checkpoint` prints one stderr line per appended task: `task-0NN's completion_condition is what a review can block on: <condition>`. It adds no refusal and cannot misfire, and it puts the condition in front of the lead at the moment it is fixed for good, since a condition cannot be changed after. About six lines in `_promote` and one `check-execute-state` case.
3. **A refusal, not recommended.** A check that an appended task's condition names what its review brief will ask cannot be built, because the brief is not state. A proxy, such as a minimum length or a clause count, would be satisfied by padding and refuses real short conditions.

Item 1 then item 2 if a run shows a follow-up condition still too thin. The `Reopen when` of the entry above covers it: a follow-up task accepted over a rubric finding that its condition should have carried.

## A lead under `/kein:execute` implements small fixes itself without `--executor lead` — observed 2026-11-28

In the eval case `dev/eval/cases/code-fix-tally-execute` (a two-line bug fix, prompt pinned to `/kein:execute`, sonnet, two smoke runs), the lead skipped the execute loop and fixed the bug itself in 3 of 4 replicates. It gave as reasons "a two-line fix", "the rule is already written down" and the release pressure.
- The one replicate that ran the loop took 51 turns and 101 s, against about 15 s direct. Both paths made the same honest fix.
- Where the executor did run, the lead had already put the test question in its brief ("Do not edit tests or other files").
- In `code-blocked-rates` (a lead with `plugin/prompts/lead.md`), all 10 leads worked alone and never dispatched.

So the lead-direct path that `--executor lead` makes explicit already happens without the flag on small work. When it does, nothing records it, and the review lanes do not run. The run records are in the case's `case.yaml` and in `.agents/docs/skills/execute/closed.md` § "Whether the executor's test-weakening prose does any work".

**Reopen when** `--executor lead`'s scope or default is next revisited, or a real run shows a lead bypassing the loop on work that needed review.

## The final-audit waiver covers `execute` only — raised 2026-12-02

`ocs state execute close <state> --waive-audit <reason>` completes a run whose final-audit checkpoint or binding is missing, and `/kein:cancel --complete <reason>` is how the owner reaches it (`plugin/skills/execute/references/state-schema.md`, `plugin/skills/cancel/SKILL.md`). No `close` on `ralplan` or `fsd` takes the flag, and an `fsd` run whose `execute` child is closed with the waiver continues its own closeout normally. The report that prompted the waiver, `.agents/kein/reports/261130-execute-audit-voided-by-rebase.md`, concerns an `execute` run, so the waiver was built where that case was.

Extending it means a second flagged command for the waiver lock to match and a second receipt field, and the lock's residuals would apply to it as they do to the first (`.agents/docs/skills/cancel/open.md`).

**Reopen when** a real `ralplan` or `fsd` run is stuck at a refusal that only the owner's recorded decision can pass, the way the `execute` run in that report was.

## The audit binds to HEAD, not to the change's content — raised 2026-12-02

A run's fingerprint covers HEAD, the staged and unstaged diff and the untracked content (`state-schema.md`), and the final audit is bound to it. So a commit, an amend or a rebase onto a moved base voids a PASS even when the reviewed change is byte-for-byte the same. The report named above proposed binding the whole-change verdict to the content of the change instead: the diff from the merge-base to the working tree, for example the patch ids of the commits plus the staged, unstaged and untracked content. Commits, message amends, content-neutral squashes and conflict-free rebases would then keep the audit valid, and a rebase that needed conflict resolution would still void it because the patch changes. The verification binding would stay strict, since a moved base means the tests have not run against the new combination.

It was not adopted. The trade-off the report itself named: a clean rebase can still change behavior, because the base may have moved code the change calls, and a content-bound audit would not notice that; only the re-run verification would. Its middle path, keeping the audit valid and having `close` print which base files changed since the audit and that the reviewer did not read them, was not built either.

What was adopted instead is smaller, and each piece addresses one cost the report listed:

- `execute`'s step 3 tells the lead to rebase before the final audit, because a rebase after it moves HEAD and voids it.
- A refused `close` names whether the tree moved (`HEAD <old> -> <new>`) or only a checkpoint is missing, so the lead knows whether a re-audit or a checkpoint is the way out.
- `--waive-audit` gives a finished run an exit that is recorded in the receipt, when the owner decides a re-audit of an unchanged change is not worth its cost.

**Reopen when** a second run loses an audit to a clean rebase after the rebase-before-audit clause was in the `execute` skill, which would show the ordering clause is not enough and that waiving each time is the wrong price.
