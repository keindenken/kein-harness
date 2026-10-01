# `fsd`: what is still open

The state machine, execute's task parking and the stage-transition hooks landed in 20aa92c..91ef72a (execute run `260919-011818-fsd-u1-u3-u4`, completed after twelve tasks and seven final audits). What follows is what that run left for the skill prose and the live runs, and the risks it accepted instead of closing.

## Accepted residual risk

Each of these fails open (a missing link, so no hook fires) or needs someone to act against the flow deliberately:

- post-bash does not recognise backslash-continued commands, `$(...)` nesting, here-strings, `env`/`time` prefixes, or a start whose stdout is redirected.
- Whether `PostToolUse` fires for a Bash call that exits nonzero is unmeasured.
- The fsd state file has no lock; a concurrent write can drop a link.
- `guard` checks nothing on a completed execute receipt; close's AGENTS.md hash is the backstop.
- `attach` links a completed ralplan run over a requirements input on place and time alone: the completed receipt keeps no `input`, so two runs completed after the flow began cannot be told apart. Only one nonterminal fsd run exists per worktree, which bounds it.
- Occupant lookup reads `<worktree>/.agents/kein/runs` and ignores `KEIN_STATE_ROOT` or a subdirectory `CLAUDE_PROJECT_DIR`.
- fsd states written before `resolved_reference` existed are no longer writable; runs are temporary.
- Interview's `output_path` and its completed `requirements_path` are assumed equal.
- execute: a `parked → parked` checkpoint can rewrite the park record; the reference's wording about the seal on `parked → pending` is looser than the code; a root-scoped task's `scope_fingerprint` starts covering untracked files for runs in flight; parking a reopened `accepted → correcting` task means undoing its accepted content.
- `continue` commits its successor before it commits the slice it is closing; a process killed between those two commits leaves both active -- the slice never marked `completed`, and its already-minted successor orphaned alongside it, with no `continued` on either to say they were ever meant to link. Nothing here repairs that automatically: `checkpoint` refuses to write `continued` onto the unclosed slice by hand, so the only recovery is `continue`'s own row-12 refusal (`a nonterminal fsd run already exists`) naming the orphan's own path on the next `continue` attempt, followed by aborting it and continuing again (closeout.md's own continue branch).

## Deferred measurement

Not an accepted risk, but a thing no run has yet exercised, so nothing here has been checked against a real one:

- No live chained run (`ocs state fsd continue`) has gone end to end yet. Its first real use should measure: whether the lead actually continues rather than closes when acceptance criteria remain; whether ralplan's own planner uses the remaining criteria and earlier slices' receipts that `gap`'s chained action hands it; whether a later slice's plan lands at a path of its own rather than overwriting an earlier one; whether ralplan's review lanes approve a slice plan that deliberately covers only part of the acceptance criteria, since the first slice's own action carries no remaining-criteria suffix to say so; whether the lead passes `gap`'s multi-line action as the whole `/kein:ralplan` argument rather than only its first line, and which path it then gives `ocs state ralplan start --input`; and whether the requirements' acceptance criteria stayed unedited across slices, since `AC<n>` ids are positional.

## The Claude-side worker layers read the launch checkout in a worktree session

`plugin/hooks/prompt-layers.py` takes `CLAUDE_PROJECT_DIR` before the payload `cwd`'s git top level, and `dev/libexec/check-prompt-layers` pins that order ("the hook's cwd beat CLAUDE_PROJECT_DIR" fails the check). Measured 2026-10-01 with a headless session launched in a scratch repository and moved into a linked worktree with EnterWorktree: the `SubagentStart` hook process has `CLAUDE_PROJECT_DIR` = the launch checkout and a payload `cwd` = the worktree, the same split the fsd hooks had. So a Claude subagent reads `<launch checkout>/.agents/kein/prompts/worker.md` while a worker `ocs team` or `ocs ask` starts reads the worktree's, because the lead's Bash has no `CLAUDE_PROJECT_DIR` and `agent-layers.sh` falls through to the git top level. The two differ only when the layer file differs between the checkouts, an edit on the worktree's branch or an untracked file, so nothing has gone wrong yet and the fsd fix did not touch it. `SessionStart` runs before any move, so the lead layer is not affected.

**Reopen when** a worktree session's worker layer is observed to differ from the worktree's file, or when the pinned order in `check-prompt-layers` is reconsidered. The fix would be the one the fsd hooks took: the `cwd`'s git top level first, `CLAUDE_PROJECT_DIR` second, and the check's pinned case inverted.

One more thing the probe showed and nobody chased: a skill's `` !`...` `` shell injection ran with a working directory that was neither the launch checkout nor the worktree (the directory holding the `--settings` file). `fsd`'s "At entry" lines are informational, so it costs nothing there, but an injection that resolves a path with `ocs state-dir` should not be trusted to name the worktree.

## What would reopen the design

The run went through three association designs before this one held: inference after the fact, then a strict-only rule that lost the flow's own runs, then linking at creation. If a live run (U6) shows the flow's own stage run going unlinked on the ordinary path, the first thing to check is whether the lead followed the U5 list above, and the second is post-bash's spelling coverage, before touching the belonging rule.
