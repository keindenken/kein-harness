# Execute: `--review final`

Owner rulings from the 2026-12-17 session. Split from `261217-execute-review-final-and-worktree-lanes.md` (R1 there); the plan settles the mechanics, these are fixed.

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

## Out of scope

- Changing what a final audit is, beyond R1.6.
- Making `/kein:toss` model-invocable.
- paralplan.

## Constraints

- Repository rules in `AGENTS.md` (docs en/ko in the same commit, checks under `dev/libexec`, `claude plugin validate plugin` without `--strict`, conventional commits on `dev`).
- Edits to `SKILL.md`, references and prompts follow the `kein:standing-prompt` skill.
