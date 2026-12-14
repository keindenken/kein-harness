# Primed means a full review with history, and the owner can close a REVISE-only ralplan run

Status: Draft — scope agreed with the owner in conversation, 2026-12-15; this file was not separately reviewed

---

## Context

Source: `.agents/kein/reports/261214-ralplan-lead-revise-fresh-review.md` and the owner's rulings in the session of 2026-12-15.

- `--primed` is worded on both skills as a closure check: the reviewer that raised a `BLOCK` "checks its own correction". The owner's intent is the opposite framing: "review the document; here is what was changed" — a full review of the current text, with the earlier rounds as history. A primed verdict is filed as an official verdict bound to the whole review hash (ralplan) or fingerprint (execute), so a closure-only read records a whole-text verdict over text the reviewer did not review. The 2026-09-24 record in `.agents/docs/closed-threads.md` ("the previous reviewer runs the closure check only") is judged by the owner to be a wrong summary.
- Under `--planner lead`, `fix` is refused, so applying `REVISE` findings costs a full round of fresh lanes. `block` already accepts a round with no blocking ground (used four times so far as the workaround) but nothing documents or pins it.
- `primed` cannot change after `start`.
- The owner wants a forced path: typing `/kein:cancel --complete <reason>` makes the lead apply the standing `REVISE` findings and close the ralplan run, in either planner mode.

## Decisions

- D1. Primed, both skills: a primed lane reviews the complete current text (ralplan) or result (execute) as a normal official lane; the previous round's text and findings are handed to it as history, not as its scope. Its verdict counts as before.
- D2. ralplan only: a lane that filed findings in the previous round, `BLOCK` or `REVISE`, may be the primed lane. A lane that filed none still gets a fresh lane. execute keeps its `blocking_roles` binding, because a `REVISE` there never opens a round.
- D3. ralplan: deciding to apply a `REVISE`-only round's findings by revision is done with `block`, which takes a round with no blocking ground; documented and pinned by a check case. No new command.
- D4. ralplan: `open --primed` turns priming on at a round open, on only; the state records the round it took effect from (`primed_from`), carried into the receipt. A run started `--primed` has no `primed_from`.
- D5. ralplan: `approve --waive-review <reason>` records `review_waiver: {reason}` on the state and receipt. It is the owner's waiver of a review of the fix that follows: `fix` is then allowed under `--planner lead`, and the lead may write the fix itself in either planner mode. `checkpoint` refuses a candidate that adds or changes `review_waiver`. The `waiver-lock` hook guards `--waive-review` exactly as it guards `--waive-audit`.
- D6. `/kein:cancel --complete <reason>` closes this worktree's live ralplan run when no execute run is live: set `Status: Approved — the owner, by /kein:cancel --complete, <date>`, `approve --waive-review`, apply the standing `REVISE` findings, `fix --fixed` the applied ones, `close`. Both an execute and a ralplan run live: list and stop. A run past `block` (verdicts cleared) is refused with the route that remains: a round.
- D7. execute gets no `open --primed` equivalent (no round-opening command, no observed need); recorded as an open item.

## Tasks

### T1. execute: primed is a full review with history

- Scope: `plugin/skills/execute/SKILL.md`, `plugin/skills/execute/references/review-contract.md`, `plugin/skills/execute/references/state-schema.md`, `plugin/skills/execute/scripts/state.py`
- Completion condition: execute's SKILL.md, review-contract.md and the `--primed` help and comments in state.py describe the primed lane as reviewing the complete current result with the earlier round's findings as history, and no text there says the primed reviewer checks only its own correction; state.py behaviour is unchanged.
- Verification path: `dev/kein-dev check-execute-state`; `grep -n -i "check its own correction\|check the fix" plugin/skills/execute/SKILL.md plugin/skills/execute/references/review-contract.md plugin/skills/execute/scripts/state.py` prints nothing.

### T2. ralplan: primed redefined, REVISE revision rounds, priming at a round open

- Scope: `plugin/skills/ralplan/`, `dev/libexec/check-ralplan-state`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`
- Completion condition: ralplan's SKILL.md and review-contract.md state D1 and D2; SKILL.md step 7 states D3; `ocs state ralplan open --primed` turns priming on at a round open and records `primed_from`, which the receipt carries, and turning it off or changing `primed_from` is refused; check-ralplan-state holds a case that `block` takes a round whose findings name no blocking ground, and cases for `open --primed` and its refusals; the ralplan section of docs/en and docs/ko reference/skills.md describe `--primed` as D1.
- Verification path: `dev/kein-dev check-ralplan-state`; `dev/kein-dev check-paralplan-state`; `dev/kein-dev check-fsd-state`.

### T3. ralplan: the owner's review waiver and `/kein:cancel --complete` for ralplan

- Scope: `plugin/skills/ralplan/`, `plugin/skills/cancel/SKILL.md`, `plugin/hooks/waiver-lock.py`, `dev/libexec/check-ralplan-state`, `dev/libexec/check-waiver-lock`, `docs/en/`, `docs/ko/`
- Completion condition: `approve --waive-review <reason>` records `review_waiver` on the state and the receipt; `fix` under `--planner lead` is refused without `review_waiver` and allowed with it; `checkpoint` refuses a candidate that adds or changes `review_waiver`; the waiver-lock guard refuses `--waive-review` outside an armed turn as it does `--waive-audit`; `/kein:cancel --complete` follows D6; docs/en and docs/ko describe the ralplan complete mode and the guarded flag.
- Verification path: `dev/kein-dev check-ralplan-state`; `dev/kein-dev check-waiver-lock`; `dev/kein-dev check-paralplan-state`; `dev/kein-dev check-fsd-state`; `claude plugin validate plugin`.

### T4. Records

- Scope: `.agents/docs/closed-threads.md`, `.agents/docs/skills/execute/open.md`
- Completion condition: closed-threads.md beside the 2026-09-24 `--primed` bullet records that the owner on 2026-12-15 judged that summary wrong and redefined primed as D1; execute's open.md holds D7 as an open item.
- Verification path: `grep -n "2026-12-15" .agents/docs/closed-threads.md .agents/docs/skills/execute/open.md`
