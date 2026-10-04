# `ocs state` simplification, stage 1b

Status: Draft

Follows `state-simplify-stage1.md`. Stage 1 added `execute submit|abort|close`; this stage makes the shipped surface smaller and says where the new commands replace the old path.

## Settled

- **Legacy commands** are hidden, not removed: ralplan `validate-state` (every promoting command already validates; `reconcile` covers the rest) and execute `split-check` (`dispatch` refuses the same scope collisions, takes several task ids and writes nothing on refusal). Each prints one stderr line `legacy: <command> is replaced by <replacement>...; it will be removed.` with no other change to stdout or the exit status, and disappears from `--help` including the `{a,b,c}` choices line. `execute validate` is not legacy: it answers a different question than `reconcile` (shape only, versus drift as well). `halt`, `gap`, `enter` and `attach` are untouched; `checkpoint` stays the route for what no command writes.
- **`close` prints one stderr line** with the run's checkpoint count, task count and checkpoints per task, so every completed run reports the number stage 1 set out to lower (8.9 in 19 runs).
- **The state-schema references shrink**, and false sentences go. The classification of every paragraph is in the session that wrote this plan; the rule for what stays is: what a lead must write by hand and no message or `--help` teaches, and nothing a refusal message, a docstring, a commit or `docs/` already carries.
- **Out of scope:** `halt`/`abort` merge, `review`, fsd association, hook behaviour, the SKILL.md prose beyond two sentences.

## Tasks

The ledger is `tasks.json` beside the run; each task's scope, completion condition and verification path there are authoritative.

## Verification

`dev/kein-dev check-execute-state`, `check-ralplan-state`, `check-fsd-state`, `check-fsd-hooks` and `claude plugin validate plugin --strict`, each from the worktree root.
