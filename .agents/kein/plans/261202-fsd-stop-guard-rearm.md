# fsd Stop guard: re-arm on progress, bounded per user turn

Status: Approved — the owner, 2026-12-02, in the session that measured the defect

report-to: term_c3b40802-6eff-4fdb-bc01-9b3bc5091e45

## Outcome

`plugin/skills/fsd/scripts/hook.py`'s Stop guard (`mode_stop`, ~line 396) blocks a mid-stage end of turn more than once per turn, while keeping the property that it can never trap a session.

## Why

Measured on Claude Code 2.1.333 (finding `~/Documents/wiki/findings/261202-stop-hook-active-stays-true-after-tool-calls.md`): once a Stop hook blocks, `stop_hook_active` stays `true` on every later Stop of that turn, even after tool calls. `mode_stop` allows whenever it is `true` (`hook.py:397-398`), so after its first block an unattended fsd run can end any later stage mid-way unchecked. The early allow is deliberate as an escape: a Stop hook that cannot be escaped is the failure this guard must never have. So the replacement keeps a hard escape and only narrows when it fires.

The harness's own cap (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, 8 consecutive continuations) resets on every tool call, so it does not bound a block whose cause the lead cannot clear; this plan does not rely on it.

## Design

Replace the `stop_hook_active` early allow with two checks, both before either existing block:

1. **Per-turn ceiling (the escape).** Count this guard's blocks per user turn, keyed by the Stop payload's `prompt_id`, in a small JSON file in the fsd run directory (beside its `state.json`; the path `_resolve` returns). Once a turn has had 3 blocks, allow every later Stop of that turn. The ceiling is a constant in `hook.py` with a one-line mechanism comment.
2. **Re-arm only on progress.** Record with each block its reason and a fingerprint of the fsd `state.json` (its bytes' SHA-256). When the guard would block again with the same reason while the fingerprint is unchanged since the previous block of the same turn, allow instead.

The existing off-switch marker stays as it is and still wins over everything. A missing `prompt_id`, an unreadable or corrupt counter file, or any exception in this bookkeeping allows the Stop (fail-open, as the guard already is for an unresolved run).

**Gate — `prompt_id` per user turn.**

- Claim: `prompt_id` in a Stop payload is constant across the Stops of one user turn and changes when the next user prompt starts a turn.
- Evidence method: a scratch project with a Stop hook that logs `prompt_id` and `stop_hook_active` and blocks once; run `claude -p` with a prompt, then `claude -p --resume <session> "<second prompt>"` (or `--continue`), and compare the ids across the blocked and unblocked Stops of each turn. Record the result as a finding with the `kein-findings` skill.
- Alternate path: if `prompt_id` is absent or changes within a turn, key the count by the transcript instead: the line count of `transcript_path` up to its last `user`-role entry that is a real prompt (not a tool result), read from the payload's `transcript_path`.
- Unexpected result: neither key identifies a turn reliably → stop and report; do not ship a ceiling keyed on a guess.

## Tests

`dev/libexec/check-fsd-hooks`:

- Replace `_section_stop_hook_active_bypass` (~line 902) and the active-no-gap assertion that a `stop_hook_active: true` payload allows (~line 1709) with cases that pin the new behaviour:
  - same `prompt_id`, state unchanged, same gap: first Stop blocks, second allows;
  - same `prompt_id`, state changed between Stops (advance it with a real `ocs state fsd` command), gap still present: second Stop blocks again;
  - same `prompt_id`: after 3 blocks, a 4th Stop with a changed state allows;
  - a new `prompt_id`: blocks again from zero;
  - `stop_hook_active: true` alone no longer allows;
  - missing `prompt_id` allows; a corrupt counter file allows;
  - the off-switch marker still allows over all of these.
- Keep every existing block-reason text assertion unchanged.

Verification: `dev/kein-dev check-fsd-hooks`, then `check-fsd-state` and `check-fsd-flow` once at the end, and `claude plugin validate plugin --strict`.

## Docs and records

- `.agents/docs/skills/fsd/open.md`: move the "Stop 훅의 `stop_hook_active` 조기 허용…" entry to `.agents/docs/skills/fsd/closed.md` with what closed it.
- If `plugin/skills/fsd/SKILL.md` or `docs/en|ko` describe the Stop guard's one-block behaviour, update them in the same commit (en and ko together).

## Run instructions

- Send one progress update to the `report-to` terminal midway (after the gate's result is known), then the final result, so the owner can confirm the mail path works.
- Do not touch `plugin/skills/ralplan/` or `plugin/skills/execute/`.

## Pre-mortem

- **S1: the guard traps a session.** Caught by: the 4th-Stop-allows and corrupt-file-allows cases · Prevented by: the per-turn ceiling and fail-open bookkeeping · Acts on: the counter file in the fsd run directory, keyed by `prompt_id`, read and rewritten on each Stop the guard would block · Residual: None
- **S2: the guard still lets a second mid-stage stop through.** Caught by: the state-changed-blocks-again case · Prevented by: re-arm on fingerprint change · Acts on: the SHA-256 of the run's `state.json` recorded with each block · Residual: a lead that stops twice without changing state is let go on the second stop, by design.

## Open Questions

- None
