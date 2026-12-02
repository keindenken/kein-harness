---
name: cancel
description: End this worktree's live fsd, ralplan and execute runs, children first, recording why; with --complete, close a finished execute run whose final audit no longer binds.
argument-hint: "[<reason>] | --complete <reason>"
disable-model-invocation: true
---

End every live fsd, ralplan and execute run in this worktree, children first, and record the reason on each. The user typed this command, so do not ask them anything.

If the arguments begin with `--complete`, say that `--complete` mode is not available yet and stop, without aborting or stopping anything and without reading the rest of the arguments as a reason.

Use only the existing `abort` commands. Do not edit a state file by hand, and do not run `ocs team close`, with or without `--discard`.

## The reason

`<r>` is the text the user typed after `/kein:cancel`. If there is none, `<r>` is `cancelled by the owner with /kein:cancel`, because every `abort` refuses a blank reason.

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
2. Read the lifecycle of the execute child. If it is nonterminal, run `ocs state execute abort <path> --reason "<r>"`.
3. Read the lifecycle of the ralplan child. If it is nonterminal, run `ocs state ralplan abort <path> --reason "<r>"`.
4. Run `ocs state fsd abort <state> --reason "<r>"`.

The order matters. An fsd run aborted ahead of its live execute child leaves that child holding the worktree with no flow to report it.

Read each run's lifecycle immediately before you abort it, and skip a run that is already terminal. A completed child stays as it is: never abort it and never touch its receipt.

Then abort every remaining live execute or ralplan run in this worktree that no fsd run joined, with the same two commands.

Finish with `ocs state execute check-worktree "$(ocs state-dir runs)" .`, which must print `"occupying_state": null`.

If one abort refuses, report its message verbatim and go on to the next run. One run that cannot be ended must not leave the others running.

## 4. Report

List each run ended with its path, workflow, previous lifecycle and the reason recorded. execute and ralplan record it in `reason`, and fsd in `next_action`. Then list each subagent stopped, each `ocs team` lane named, and each worker left running with its link unknown. Include any refusal verbatim.
