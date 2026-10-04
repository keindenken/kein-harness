# `ocs state` simplification, stage 1

Status: Draft

Source: a session that measured `ocs state` use in real runs and had the design reviewed by an independent critic and two architects. This stage takes only what that review settled; stages 2-4 (a `review` command, the fsd stage association replacement, a data-defined fsd pipeline) are out of scope and must not be started here.

## Why

In 19 completed execute runs the state machine took 2108 checkpoints for 238 tasks, 8.9 per task, where a task that passes first time needs 4. Leads wrote about thirty helper scripts that wrap `execute checkpoint`, because the hot path has no command: completion and abort are hand-written checkpoints, verification and review-opening are two checkpoints back to back, and every timestamp and `next_action` is hand-written although `checkpoint` already reads a clock.

## Settled design

- `ocs state execute abort <state> --reason <text>`: builds the aborted receipt from the saved state, stamps `aborted_at` at checkpoint time, checkpoints it. Replaces the inline-python abort recipe fsd prints.
- `ocs state execute close <state>`: builds the completed receipt from the saved state (every receipt field is already required to equal the previous state), stamps `completed_at`, checkpoints it. All preconditions stay in `validate_transition`; `close` adds none and removes none.
- `ocs state execute submit <state> <task-id> --verification <json file>`: records verification and moves `implementing|correcting -> verifying -> reviewing` as two checkpoints inside one command. `TASK_TRANSITIONS` does not change. A red verification stops at `verifying`. The command stamps only the records it creates; `checkpoint` keeps timestamps literal, so a carried-forward record is never restamped.
- Entering `reviewing` by any route requires a current, passing verification for that task (a strengthening; a predecessor written earlier still validates).
- `ocs state ralplan complete` is removed; `close` is the name. Claude Code refuses any Bash command that names `complete`, `eval`, `trap` or `source` in a worktree-entered session, and the alias keeps the word in the parser and `--help`.
- fsd's printed guard and occupant recovery use `execute abort` instead of an inline `python3 -c` plus `<aborted-candidate.json>`; they stay one `&&`-chained Bash call, because hooks fire around whole tool calls.

## Out of scope

`review`, `reviewed_at` defaults, a generic `"auto"` for timestamps in `checkpoint`, `checkpoint --patch`, removal of `verifying`, any change to fsd hooks, `enter`, `attach` or the association functions, SKILL.md prose, ralplan `--open`/`--close` flags.

## Tasks

The ledger is `tasks.json` beside the run; each task's scope, completion condition and verification path there are authoritative.

## Verification

`dev/kein-dev check-execute-state`, `check-ralplan-state`, `check-fsd-state`, `check-fsd-hooks`, and `claude plugin validate plugin --strict`, each from the worktree root. `check-fsd-state` and `check-fsd-hooks` are long; run `--only` sections while working and each full once at the end.
