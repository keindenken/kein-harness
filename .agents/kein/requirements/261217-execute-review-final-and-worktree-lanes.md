# Execute: `--review final` and worktree lanes

Owner rulings from the 2026-12-17 session, after `/kein:deliberate` (verdict: add both, with the conditions below). The plan settles the mechanics; these are fixed.

## Background

- `.agents/docs/skills/execute/open.md`, item "Does per-task reading review earn its cost against completion-condition checks — raised 2026-12-10": review roles took 73% of unique dispatches over 60 days; the 2026-12-13 reading typed 50% of task-review findings, 60% of final-audit and 66% of reconfirm as ceremony (defects only in the run's own artefacts), and of 80 task-review and re-review findings only 3 were ones a later task would build on. The item's reopen condition includes "or the owner asks for the comparison"; the owner has now ruled.
- The owner runs execute flows shaped lead-alone work (environment setup) → parallel worktrees (each an `execute --lead` run) → lead-alone work (merge). Today the parallel step needs `/kein:toss`, which carries `disable-model-invocation: true`, so the lead cannot take it and the owner has to type it mid-run.
- Prior art to reuse rather than reinvent: the codex worktree lane in `plugin/skills/execute/references/lanes.md` (`ocs team --worktree new`, merge after acceptance, close the tree), and paralplan's toss gate, which calls `toss.sh` from `plugin/skills/paralplan/scripts/state.py` and records worktree, handle, branch and base commit.

## R1. `--review final|task` start flag

1. `ocs state execute start` takes `--review final|task`, fixed for the run's life like `--primed`. **Default `final`** for now; `task` is today's behaviour, unchanged.
2. Under `final`, a task is accepted on verification the lead itself re-ran on the current tree (the task's completion-condition commands), not on the Executor's report alone. For a task the lead implemented, the lead's own `submit` verification is that run. No reading reviewer is required per task.
3. A per-task reviewer stays **optional** under `final`: the lead may dispatch one for a risky task (security, data migration, an interface other tasks build on), and its verdict binds as today. The mode must not forbid it; the body must make "no reviewer" the default path so leads do not dispatch out of habit.
4. Under `final`, re-confirmation after `amend` re-runs the affected tasks' verification instead of dispatching a reconfirm lane.
5. Under `final`, `--primed`, the blind re-review after correction and `--max-rounds` bind only the final-audit passes. The plan decides whether any combination is refused at `start` or is a no-op, and says which.
6. The final audit may split its lanes by task slice inside one pass, so recall over one large diff does not depend on a single reader. The audit's existing stopping rule is unchanged.
7. The completed and aborted receipts record the run's review mode, so runs of the two modes can be compared.
8. The lead-layer rule "Nothing you decide reaches code without a second pair of eyes" is met by the final audit; nothing lands before it.
9. Hints: execute's and fsd's `argument-hint` gain `[--review final|task]`; the guide skill's user-skills catalogue follows (`dev/libexec/check-user-skills` holds the catalogue's Arguments line equal to the hint). toss already passes flags after `-x` to the run and needs no change beyond what R2 needs.
10. `open.md`: rewrite the 2026-12-10 item to record the ruling and what would move the default back to `task` — compare, between final-mode and task-mode runs, final-audit findings per task and fix commits touching a run's files within a week of it landing.

## R2. Worktree lanes inside execute

1. `ocs toss`: a new `ocs` subcommand that runs the toss skill's `toss.sh` with the same arguments, so a model can reach it. The `/kein:toss` skill stays user-only (its body is a hand-off-and-stop, which is wrong inside a run).
2. Under `--executor lead`, the lead may take a task by tossing its slice to a child worktree: `dispatch <task> --delegated-because <reason>` (already required for any delegation on a lead run) plus whatever records the child — worktree, handle, the lane plan's path — so `reconcile` on resume finds the child run and its receipt.
3. The lead writes the task's slice as a lane plan, runs `ocs toss <lane plan> -xl` (the child is an `execute --lead` run in a new worktree that reports back by `report-to`), and ends its turn: Orca delivers the report-to mail only while the lead's session is idle.
4. **The child run skips its own final audit** (owner chose this over auditing twice). The lane plan carries the marker that says so; the child's per-task acceptance follows its own review mode; the parent's final audit reads the merged whole. The plan designs the marker and how the child's `close` accepts a run without a final audit only when the marker is present.
5. On the report: merge the child's branch into the parent's, re-run the task's completion condition on the merged tree, `submit`; under `final` that accepts it, under `task` one fresh reviewer reads the merged slice. Merges happen one at a time, since a merge moves HEAD and a task between `submit` and acceptance holds a fingerprint. Then close the child worktree (`orca worktree rm`, and the branch).
6. In-worktree delegation to a `kein:executor` stays the default for small tasks; a worktree lane is for a slice whose concurrency outweighs a whole child run's cost. Refuse when `ORCA_TERMINAL_HANDLE` is unset, since nothing would report back.
7. The text lives in `lanes.md` (read only on runs that name `--executor`), so runs that do not use it pay nothing.

## R3. Prompt layers by session kind (`lead.*.md`, `worker.*.md`, frontmatter)

A session `/kein:toss` launched is a main session, so the prompt-layers hook hands it the same lead layers as the session the owner talks to, and most of the user-wide `lead.md` (Stopping, Memory, Reporting, the second-pair-of-eyes ruling) is written for the owner's conversation. The owner suspects this is one cause of `--executor lead` runs delegating every task; unmeasured, and the receipts' `delegated_because` reasons are the observation that would show it.

1. In each layer directory (user-wide `~/.agents/kein/prompts/`, project `.agents/kein/prompts/`), a role reads `<role>.md` and then every `<role>.*.md` in name order. The name carries no meaning to the harness, with one convention documented: `*.local.md` is a personal file the owner does not commit (as `CLAUDE.local.md`). The harness does not edit any `.gitignore`; the docs tell the owner to ignore `.agents/kein/prompts/*.local.md`.
2. A layer file may open with a YAML-style frontmatter block of `key: value` lines. It is stripped before the text is handed in. The one key now is `disable-in-toss: true`: the file is skipped in a session `/kein:toss` (or `ocs toss`) launched. The frontmatter is kept open for later keys: parse it as a general key map with a registry of known keys, and report an unknown key or a malformed value to the user rather than ignore it silently (a typo must not apply a layer everywhere); a malformed file skips only itself, as an unreadable layer does today.
3. A tossed session is recognised by a marker `toss.sh` writes keyed by the launched session's Orca terminal handle (for example `<state-dir>/toss/<handle>`), which the hook compares with its own `ORCA_TERMINAL_HANDLE`. Keyed by handle, not worktree, so `--here` and `--in` do not mark the owner's own session, and the mark survives restart, clear and compact. Evidence Gate: that `ORCA_TERMINAL_HANDLE` is present in the hook environment of a session `orca agent launch` started; if it is not, stop and replan the recognition.
4. Both readers behave the same: `plugin/hooks/prompt-layers.py` and `plugin/libexec/lib/agent-layers.sh` (`ocs ask`/`ocs team` workers). `dev/libexec/check-prompt-layers` gains cases for the extra files, their order, the frontmatter strip, the toss skip, an unknown key, and a malformed block, for both readers. For a vendor worker through `ocs`, "tossed" means the lead session that launched it is not relevant; the plan states what `disable-in-toss` means there.
5. Moving the owner's own user-wide `lead.md` sections into a `lead.main.md` with `disable-in-toss: true` is outside this plan (a user file); the plan only makes it possible.

## Out of scope

- Changing what a final audit is, beyond R1.6.
- Making `/kein:toss` model-invocable.
- paralplan.

## Constraints

- Repository rules in `AGENTS.md` (docs en/ko in the same commit, checks under `dev/libexec`, `claude plugin validate plugin` without `--strict`, conventional commits on `dev`).
- Edits to `SKILL.md`, references and prompts follow the `kein:standing-prompt` skill.
