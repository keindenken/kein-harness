---
name: cancel
description: With a reason or none, end this worktree's live fsd, ralplan and execute runs, children first, recording why; with --complete <reason>, close this worktree's finished execute run whose final audit no longer binds, recording a waiver.
argument-hint: "[<reason>] | --complete <reason>"
disable-model-invocation: true
---

The user typed this command, so do not ask them anything. It has two modes, chosen by the arguments, and one refusal for a near-miss spelling of the second.

- **Plain mode** (the arguments do not begin with `--complete`, in any capitalisation): end every live fsd, ralplan and execute run in this worktree, children first, and record the reason on each. Follow every section below except `--complete <reason>`.
- **Complete mode** (the arguments begin with `--complete` followed by whitespace or nothing; `--completely` does not begin it): close this worktree's finished execute run without its final audit, recording why. Follow only the section `--complete <reason>`, and abort nothing and stop nothing.
- **Near-miss** (the arguments begin with `--complete` in any capitalisation but are not complete mode, such as `--Complete why`, `--complete=why` or `--completely`): say that the form is `/kein:cancel --complete <reason>` and stop, ending and stopping nothing, because ending runs is terminal and the user may have meant complete mode.

Do not edit a state file by hand, and do not run `ocs team close`, with or without `--discard`. In plain mode use only the existing `abort` commands.

## The reason

`<r>` is the reason the commands record, and it depends on the mode.

- Plain mode: the text the user typed after `/kein:cancel`. If there is none, `<r>` is `cancelled by the owner with /kein:cancel`, because every `abort` refuses a blank reason.
- Complete mode: the text the user typed after `--complete`, trimmed. There is no default, because it is the only record of why the audit was skipped.

Pass `<r>` to every command single-quoted, writing each `'` inside it as `'\''`, because the user's text may contain backticks or `$`, which a double-quoted argument would run or expand before the command records it.

## 1. Find the live runs

Run `ocs state-dir runs` and read every `fsd/*/state.json`, `ralplan/*/state.json` and `execute/*/state.json` under it. A run is live when its `lifecycle` is nonterminal for its workflow and it belongs to this worktree.

- fsd is nonterminal when `lifecycle` is `active` or `paused`. ralplan and execute are nonterminal when it is `active`, `blocked` or `interrupted`. These sets come from `NONTERMINAL_LIFECYCLES` in each workflow's `plugin/skills/<workflow>/scripts/state.py`.
- fsd `worktree` and execute `worktree.root` are already canonical worktree roots. Compare each with this worktree's root, resolving symlinks on both sides.
- ralplan `repository` is the directory the run was started from, which may be a subdirectory. Take its worktree root with `git -C <repository> rev-parse --show-toplevel`, resolve symlinks, and compare that with this worktree's root.
- For execute, `ocs state execute check-worktree "$(ocs state-dir runs)" .` names the occupant. If it prints a state path, that run is live even if your scan missed it.

If no run is live, say `nothing to cancel` and stop.

## 2. Stop this session's workers

Do this before any abort. Neither execute nor ralplan state records who was dispatched, so your own record of this session is the only source.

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

Finish with `ocs state execute check-worktree "$(ocs state-dir runs)" .`, which must print `"occupying_state": null`.

If one abort refuses, report its message verbatim and go on to the next run. One run that cannot be ended must not leave the others running.

## 4. Report

List each run ended with its path, workflow, previous lifecycle and the reason recorded. execute and ralplan record it in `reason`, and fsd in `next_action`. Then list each subagent stopped, each `ocs team` lane named, and each worker left running with its link unknown. Include any refusal verbatim.

## `--complete <reason>`

Complete mode closes a run that finished its work but whose final audit does not bind to the tree, for example because the branch was rebased after the audit. It records `audit_waiver` in the receipt and keeps every other completion rule.

If `<r>` is empty, say that `--complete` needs a reason, as in `/kein:cancel --complete <reason>`, and stop.

1. Run `ocs state execute check-worktree "$(ocs state-dir runs)" .`. If it prints `"occupying_state": null`, say that this worktree has no live execute run and stop. Otherwise its `occupying_state` is the state file `<state>`. If a scan of `execute/*/state.json` under `ocs state-dir runs` shows a second live run for this worktree, list them and stop. Read the `lifecycle` of `<state>`. If it is not `active`, report the lifecycle and stop, because a blocked or interrupted run is refused with or without the waiver, and its plain refusal looks the same as one that can be waived. Recovery: clear the blocked or interrupted state with a checkpoint, or end the run with `/kein:cancel <reason>`.
2. Run `ocs state execute close <state>` with no flag. If it succeeds, report the receipt path, say that no waiver was needed, and stop.
3. Read its refusal. Remove from it the messages `Completion requires a checkpointed final_audit phase` and `Completion requires checkpointed final audit PASS or coherent REVISE`, the message `Completed receipt requires final audit PASS or coherent REVISE facts` (it comes with them whenever no verdict is recorded), and the closing span that begins `The tree is the one the run last checkpointed` and runs to the end of the refusal, ending `Otherwise the final audit has not run on it.` (three sentences, with the HEAD in parentheses). If any text is left, or if neither of the first two messages was there, report the whole refusal verbatim, do not use the waiver, and stop. Text that is left means something other than the audit is wrong. These are the common ones.
   - `The tree no longer matches` or `Completed fingerprint does not match the worktree`: the tree moved. The sentence `The final audit is also not checkpointed` comes only with it. Recovery: undo the change, or run the verification again on the current tree and checkpoint it into the run, then ask the user to retype `/kein:cancel --complete <reason>`.
   - `Completion requires checkpointed final verification`: no passing verification is bound to the current tree. Same recovery.
   - `Completion requires every task accepted or withdrawn`, `Completion requires at least one accepted task` or `Completion requires every accepted task confirmed`: the work is not finished. Recovery: finish, withdraw or re-confirm the tasks, or end the run with `/kein:cancel <reason>`, then retype.
   - `Terminal state cannot transition` or `Previous state is invalid`: the run is already ended or its state is damaged. Name the recovery as reading the state, not closing it.
4. Otherwise run `ocs state execute close <state> --waive-audit '<r>'` once. The hook that guards the flag accepts it only in this turn and spends its permission on the first call, so if the call is refused, report the refusal verbatim and do not run it again. If `close` refuses, report its message verbatim and stop.
5. Report the receipt path (`<state>`) and the `waived` list from the `audit_waiver` field of the receipt, then the reason it records.

Do not touch a joined fsd run. If the receipt has a `flow` field, run `ocs state fsd status "$(ocs state-dir runs)/fsd/<flow.run>/state.json"`, report what it prints, and say that its closeout follows normally. If you cannot find that state, say so.
