---
name: cancel
description: With a reason or none, end this worktree's live fsd, ralplan and execute runs, children first, recording why; with --complete <reason>, close this worktree's finished execute run whose final audit no longer binds, or its live ralplan run after the lead applies the standing REVISE findings, recording the owner's waiver.
argument-hint: "[<reason>] | --complete <reason>"
disable-model-invocation: true
---

The user typed this command, so do not ask them anything. It has two modes, chosen by the arguments, and one refusal for a near-miss spelling of the second.

- **Plain mode** (the arguments do not begin with `--complete`, in any capitalisation): end every live fsd, ralplan and execute run in this worktree, children first, and record the reason on each. Follow every section below except `--complete <reason>`.
- **Complete mode** (the arguments begin with `--complete` followed by whitespace or nothing; `--completely` does not begin it): close this worktree's finished execute run without its final audit, or its live ralplan run with the standing `REVISE` findings applied by you and no review of that fix, recording why. Follow only the section `--complete <reason>`, and abort nothing and stop nothing.
- **Near-miss** (the arguments begin with `--complete` in any capitalisation but are not complete mode, such as `--Complete why`, `--complete=why` or `--completely`): say that the form is `/kein-legacy:cancel --complete <reason>` and stop, ending and stopping nothing, because ending runs is terminal and the user may have meant complete mode.

Do not edit a state file by hand, and do not run `ocs team close`, with or without `--discard`. In plain mode use only the existing `abort` commands.

## The reason

`<r>` is the reason the commands record, and it depends on the mode.

- Plain mode: the text the user typed after `/kein-legacy:cancel`. If there is none, `<r>` is `cancelled by the owner with /kein-legacy:cancel`, because every `abort` refuses a blank reason.
- Complete mode: the text the user typed after `--complete`, trimmed. There is no default, because it is the only record of why the audit or the review was waived.

Pass `<r>` to every command single-quoted, writing each `'` inside it as `'\''`, because the user's text may contain backticks or `$`, which a double-quoted argument would run or expand before the command records it.

## 1. Find the live runs

Run `ocs state-dir runs` and read every `fsd/*/state.json`, `ralplan/*/state.json` and `execute/*/state.json` under it. A run is live when its `lifecycle` is nonterminal for its workflow and it belongs to this worktree.

- fsd is nonterminal when `lifecycle` is `active` or `paused`. ralplan and execute are nonterminal when it is `active`, `blocked` or `interrupted`. These sets come from `NONTERMINAL_LIFECYCLES` in each workflow's `plugins/kein-legacy/skills/<workflow>/scripts/state.py`.
- fsd `worktree` and execute `worktree.root` are already canonical worktree roots. Compare each with this worktree's root, resolving symlinks on both sides.
- ralplan `repository` is the directory the run was started from, which may be a subdirectory. Take its worktree root with `git -C <repository> rev-parse --show-toplevel`, resolve symlinks, and compare that with this worktree's root.
- For execute, `ocs state execute check-worktree` names the occupant. If it prints a state path, that run is live even if your scan missed it.

If no run is live, say `nothing to cancel` and stop.

## 2. Stop this session's workers

Do this before any abort. Neither execute nor ralplan state records which subagent or `ocs team` lane was dispatched, so your own record of this session is the only source for those.

- **Execute worktree lanes** are the exception: the run's state records them, and aborting the run stops no child (execute's [lanes.md](../execute/references/lanes.md), Abort). For each entry in the run's `reconcile` output `lanes`:
  - `child_lifecycle` `active`, `blocked` or `interrupted`: abort the child with `ocs state execute abort <child_state> --reason '<r>'`. A message to its `handle` stops nothing.
  - `unlaunched` while `<run dir>/lanes/<task>.toss` names a `worktree:` that exists and a `handle:`: a child may be running that no state names. Run `ocs state execute check-worktree <worktree>/.agents/kein/runs <worktree>` (it exits 1 when it names a run) and abort the `occupying_state` it prints. When it prints none, abort nothing, and list the lane with its `handle` and worktree, since its session may still be open.
  - `unlaunched` with only a `<task>.toss.part`, an empty `.toss`, or a `.toss` whose worktree is gone: the toss failed or has not finished, so no child was launched (toss.sh prints its report only after the launch). Name the worktree from the entry's `required_action` if `git worktree list` shows it, as left in place. If this session started that toss in the background and it is still running, say so instead.
  - `unstarted`: there is nothing to abort. List it as running, not stopped, with its `handle` and worktree.
  - Any other entry needs nothing here.

  Remove no lane worktree or branch: without a merge or a discard the removal rule does not allow it, and the aborted receipt names the lanes.

- **Background subagents.** Stop each one with `TaskStop <task id>` when all three hold: it was started with `run_in_background` or reported as backgrounded, it has not sent its completion notification, and its dispatch prompt names a run being cancelled. A prompt names a run by its state path, by an execute task id that run holds, or by a ralplan run's plan path. A foreground subagent has already returned and needs nothing.
- **`ocs team` lanes.** A lane is identified by the run directory that this session's own `ocs team` call printed, wherever that is, and by the call's task text naming a run being cancelled. Only name such a lane, with its run directory, and say that its worktree and report are kept. Never close it.
- **Cannot identify.** A subagent or lane whose link to a run you cannot establish from this session is not stopped. List it as `running, not stopped, link unknown` with its id. This covers a dispatch made before a compaction, a dispatch by another session, and a prompt that names no run. Never stop one on a guess.

If `TaskStop` refuses, note its message verbatim and continue.

## 3. End the runs, children first

For each live fsd run:

1. Run `ocs state fsd status <state>` and read `stages.execute.run` and `stages.ralplan.run`. Those are the children it has joined. If the output does not name a child you can see live in step 1, report that and do not search for the pointer yourself.
2. Read the lifecycle of the execute child. If it is nonterminal, run `ocs state execute abort <path> --reason '<r>'`.
3. Read the lifecycle of the ralplan child. If it is nonterminal, run `ocs state ralplan abort <path> --reason '<r>'`.
4. Run `ocs state fsd abort <state> --reason '<r>'`.

The order matters. An fsd run aborted ahead of its live execute child leaves that child holding the worktree with no flow to report it.

Read each run's lifecycle immediately before you abort it, and skip a run that is already terminal. A completed child stays as it is: never abort it and never touch its receipt.

Then abort every remaining live execute or ralplan run in this worktree that no fsd run joined, with the same two commands.

Finish with `ocs state execute check-worktree`, which must print `"occupying_state": null`.

If one abort refuses, report its message verbatim and go on to the next run. One run that cannot be ended must not leave the others running.

## 4. Report

List each run ended with its path, workflow, previous lifecycle and the reason recorded. execute and ralplan record it in `reason`, and fsd in `next_action`. Then list each subagent stopped, each `ocs team` lane named, each worktree-lane child aborted (task id, child state path, previous lifecycle) or left running (task id, `handle`, worktree), and each worker left running with its link unknown. Include any refusal verbatim.

## `--complete <reason>`

Complete mode closes one run with a waiver the owner gives by typing the command: an execute run that finished its work but whose final audit does not bind to the tree, for example because the branch was rebased after the audit, or a ralplan run whose round left only `REVISE` findings standing, which you apply to the plan and record as a fix nobody reviews. It keeps every other completion rule. On an execute run whose `review` is `final` the waiver waives the run's only review, since the final audit is the one review that run has.

If `<r>` is empty, say that `--complete` needs a reason, as in `/kein-legacy:cancel --complete <reason>`, and stop.

Find the run first. Run `ocs state execute check-worktree`, and find the live ralplan runs of this worktree as step 1 of the plain mode does. A ralplan run counts here only when its `lifecycle` is `active` and its `phase` is `reviewing`, since no other can take the waiver; name any other live ralplan run in the report and leave it alone. If both an execute run and a counted ralplan run are live, list them and stop: one typed line opens one waiver call, and which run it was for is the owner's to say. Name the way on: the owner ends the run they do not mean, the ralplan one with `ocs state ralplan abort <state> --reason <why>` or the execute one with `ocs state execute abort <state> --reason <why>`, and types `/kein-legacy:cancel --complete <reason>` again. If no execute run is live and a counted ralplan run is live beside any other live ralplan run, counted or not, list every live ralplan run with its `lifecycle` and `phase` and stop, for the same reason: the report gives the exact `ocs state ralplan abort <state> --reason <text>` for every run but the one to complete, which is the counted run when it is the only one counted and the one the owner means when several are, and the owner types `/kein-legacy:cancel --complete <reason>` again. If exactly one ralplan run is live, it is counted and no execute run is live, follow `### ralplan` below. If an execute run is live and no counted ralplan run is, follow `### execute`. If no execute run and no counted ralplan run is live but an uncounted ralplan run is, report each one's `lifecycle` and `phase` with the route that remains for it, and stop: a run past `block` had its verdicts cleared by `block`, so the route is the ralplan workflow's, finishing the revision, `revised`, then `open`, with `--primed` if the run is not primed yet and the owner wants the lanes that raised the findings to review it; a run whose phase is `blocked` stopped at its `--max-rounds` bound and also needs `open --max-rounds <higher>`; an `interrupted` or `blocked` lifecycle is cleared through the ralplan workflow first. If no run is live at all, say that this worktree has no live execute or ralplan run and stop.

The hook that guards each waiver flag accepts it only in this turn and spends its permission on the first call that carries it, so run that command once; if it is refused, report the refusal verbatim and do not run it again.

Do not touch a joined fsd run. When the receipt you end with has a `flow` field, run `ocs state fsd status "$(ocs state-dir runs)/fsd/<flow.run>/state.json"` and report what it prints; if you cannot find that state, say so. For an execute receipt, say that the fsd run's closeout follows normally. For a ralplan receipt, the fsd run's next stage is owed rather than its closeout: report the action `ocs state fsd gap` prints and say that this command does not start it, so the owner, or the lead on its next turn under fsd's own rule, starts it.

### execute

1. `check-worktree` printed the run's state file as `occupying_state`; that is `<state>`. If a scan of `execute/*/state.json` under `ocs state-dir runs` shows a second live run for this worktree, list them and stop. Read the `lifecycle` of `<state>`. If it is not `active`, report the lifecycle and stop, because a blocked or interrupted run is refused with or without the waiver, and its plain refusal looks the same as one that can be waived. Recovery: clear the blocked or interrupted state with a checkpoint, or end the run with `/kein-legacy:cancel <reason>`. A final run blocked at its audit bound (`review` is `final`, `max_rounds` is set, and `final_audit_history` holds that many `blocked` entries) is not cleared by a checkpoint and not completed by the waiver: its exit is `ocs state execute abort <state> --reason <why>`.
2. Run `ocs state execute close <state>` with no flag. If it succeeds, report the receipt path, say that no waiver was needed, and stop.
3. Read its refusal. Remove from it the messages `Completion requires a checkpointed final_audit phase` and `Completion requires checkpointed final audit PASS or coherent REVISE`, the message `Completed receipt requires final audit PASS or coherent REVISE facts` (it comes with them whenever no verdict is recorded), and the closing span that begins `The tree is the one the run last checkpointed` and runs to the end of the refusal, ending `Otherwise the final audit has not run on it.` (three sentences, with the HEAD in parentheses). If any text is left, or if neither of the first two messages was there, report the whole refusal verbatim, do not use the waiver, and stop. Text that is left means something other than the audit is wrong. These are the common ones.
   - `The tree no longer matches` or `Completed fingerprint does not match the worktree`: the tree moved. The sentence `The final audit is also not checkpointed` comes only with it. Recovery: undo the change, or run the verification again on the current tree and checkpoint it into the run, then ask the user to retype `/kein-legacy:cancel --complete <reason>`.
   - `Completion requires checkpointed final verification`: no passing verification is bound to the current tree. Same recovery.
   - `Completion requires every task accepted or withdrawn`, `Completion requires at least one accepted task` or `Completion requires every accepted task confirmed`: the work is not finished. Recovery: finish, withdraw or re-confirm the tasks, or end the run with `/kein-legacy:cancel <reason>`, then retype.
   - `Terminal state cannot transition` or `Previous state is invalid`: the run is already ended or its state is damaged. Name the recovery as reading the state, not closing it.
4. Otherwise run `ocs state execute close <state> --waive-audit '<r>'` once. If `close` refuses, report its message verbatim and stop.
5. Report the receipt path (`<state>`) and the `waived` list from the `audit_waiver` field of the receipt, then the reason it records. When the receipt carries `review: "final"`, say that the waiver stood in for the run's only review.

### ralplan

The owner's reason waives the review of the fix you are about to write, in either planner mode: under `--planner lead` it is what lets `fix` run at all, and under any other Planner it stands in for the lead reading a diff someone else wrote. It is for a round whose findings are all `REVISE`: a round with any blocking ground, deferred or not, is refused here, because the approval this mode records is rebuilt from the lanes' filed reports, which carry no deferral. Such a round goes through the ralplan workflow instead.

1. If more than one ralplan run is live in this worktree, counted or not, stop as the selection paragraph says: list each with its `lifecycle` and `phase` and the `ocs state ralplan abort <state> --reason <text>` that ends it, for every run but the one to complete. Otherwise its state file is `<state>`, and the plan it reviews is `plan.path` in it. Read `lifecycle`, `phase`, `plan.status`, `review_waiver` and `fixes`, and note the plan's `Status` line as it reads now.
   - A round where a blocking lane has not filed is reported and the skill stops, since there is nothing yet to approve. An advisory lane that did not file does not stop it.
   - Read the round's filed reports, under the run directory's `lane-reports/round-<round>/`. If any finding in them has a non-null `blocking`, stop before step 2 and report that this round goes through the ralplan workflow (`approve --deferrals` or `block`), naming each ground with its `<lane key>#<index>`; the state's own `findings` is empty during a round, so it does not show them.
   - A `review_waiver` already recorded means an earlier `/kein-legacy:cancel --complete` got as far as step 3: go on at step 4.
   - `fixes` already recorded with no `review_waiver` means the plan was fixed after an approval, which `approve` will not restate: report it and stop.
2. Set the plan's `Status` line to `Status: Approved — the owner, by /kein-legacy:cancel --complete, <YYYY-MM-DD>`, with today's date, and touch nothing else in the file yet.
3. Run `ocs state ralplan approve <state> --waive-review '<r>'` once. If it refuses, set the `Status` line back to the line you noted in step 1, report the refusal verbatim, and stop.
4. Read the findings the state now stands over, its `findings`. Apply each one's `required_correction` to the plan body yourself, leaving the `Status` line alone. A finding you cannot apply without a decision the owner has not made stays carried: leave it out of the fix and name it in the report.
5. If you applied any, run `ocs state ralplan fix <state> --fixed <lane key>#<index>` with one `--fixed` per finding applied, `<index>` counting from 0 within that lane's filed report for the round.
6. Run `ocs state ralplan close <state>`, then, for a run with a `toss-then:` or `report-to:` line, do what [tossed-run.md](../toss/references/tossed-run.md) says follows `close`.
7. Report the receipt path, the reason its `review_waiver` records, the findings fixed and the findings carried.
