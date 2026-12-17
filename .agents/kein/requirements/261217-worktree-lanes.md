# Execute: worktree lanes

Owner rulings from the 2026-12-17 session. Split from `261217-execute-review-final-and-worktree-lanes.md` (R2 there). Builds on `261217-review-final.md` (R1): under `final` a lane task is accepted on the lead's post-merge re-run; under `task` one fresh reviewer reads the merged slice.

## Background

- `.agents/docs/skills/execute/open.md`, item "Does per-task reading review earn its cost against completion-condition checks — raised 2026-12-10": review roles took 73% of unique dispatches over 60 days; the 2026-12-13 reading typed 50% of task-review findings, 60% of final-audit and 66% of reconfirm as ceremony (defects only in the run's own artefacts), and of 80 task-review and re-review findings only 3 were ones a later task would build on. The item's reopen condition includes "or the owner asks for the comparison"; the owner has now ruled.
- The owner runs execute flows shaped lead-alone work (environment setup) → parallel worktrees (each an `execute --lead` run) → lead-alone work (merge). Today the parallel step needs `/kein:toss`, which carries `disable-model-invocation: true`, so the lead cannot take it and the owner has to type it mid-run.
- Prior art to reuse rather than reinvent: the codex worktree lane in `plugin/skills/execute/references/lanes.md` (`ocs team --worktree new`, merge after acceptance, close the tree), and paralplan's toss gate, which calls `toss.sh` from `plugin/skills/paralplan/scripts/state.py` and records worktree, handle, branch and base commit.

## R2. Worktree lanes inside execute

1. `ocs toss`: a new `ocs` subcommand that runs the toss skill's `toss.sh` with the same arguments, so a model can reach it. The `/kein:toss` skill stays user-only (its body is a hand-off-and-stop, which is wrong inside a run).
2. Under `--executor lead`, the lead may take a task by tossing its slice to a child worktree: `dispatch <task> --delegated-because <reason>` (already required for any delegation on a lead run) plus whatever records the child — worktree, handle, the lane plan's path — so `reconcile` on resume finds the child run and its receipt.
3. The lead writes the task's slice as a lane plan, runs `ocs toss <lane plan> -xl` (the child is an `execute --lead` run in a new worktree that reports back by `report-to`), and ends its turn: Orca delivers the report-to mail only while the lead's session is idle.
4. **The child run skips its own final audit** (owner chose this over auditing twice). The lane plan carries the marker that says so; the child's per-task acceptance follows its own review mode; the parent's final audit reads the merged whole. The plan designs the marker and how the child's `close` accepts a run without a final audit only when the marker is present.
5. On the report: merge the child's branch into the parent's, re-run the task's completion condition on the merged tree, `submit`; under `final` that accepts it, under `task` one fresh reviewer reads the merged slice. Merges happen one at a time, since a merge moves HEAD and a task between `submit` and acceptance holds a fingerprint. Then close the child worktree (`orca worktree rm`, and the branch).
6. In-worktree delegation to a `kein:executor` stays the default for small tasks; a worktree lane is for a slice whose concurrency outweighs a whole child run's cost. Refuse when `ORCA_TERMINAL_HANDLE` is unset, since nothing would report back.
7. The text lives in `lanes.md` (read only on runs that name `--executor`), so runs that do not use it pay nothing.

## Out of scope

- Changing what a final audit is, beyond R1.6.
- Making `/kein:toss` model-invocable.
- paralplan.

## Constraints

- Repository rules in `AGENTS.md` (docs en/ko in the same commit, checks under `dev/libexec`, `claude plugin validate plugin` without `--strict`, conventional commits on `dev`).
- Edits to `SKILL.md`, references and prompts follow the `kein:standing-prompt` skill.
