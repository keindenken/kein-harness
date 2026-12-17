# Execute: `--review final|task`

Status: Draft — provisionally executable. No step waits on a gate. One non-blocking question remains: how strictly to tie the re-run to the authored `verification_path`.

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-review-final.md`, sha256 `1ee1e7727c5447dc7734b54b11565ec0a150703528dcd5049f12ae6646124341`. R1.x cites its items.
- **Lead ruling (2026-12-17)** on an optional reviewer's `BLOCK` under `final`: at a later round of a task whose `blocking_roles` is non-empty, the reviewerless route is refused, and a lane of a blocking role must file.
- **Repository rules:** `AGENTS.md`. Docs en/ko change in the same commit. Checks live under `dev/libexec/`. `claude plugin validate plugin` runs without `--strict`. Commits are conventional and go on `dev`. Load `/kein:standing-prompt` before editing `SKILL.md` or references.
- **Downstream:** `.agents/kein/plans/261217-worktree-lanes.md` builds on the interfaces fixed here.

## Scope and non-goals

**In scope:** R1.1–R1.10.

**Out of scope:**

- what a final audit is, beyond R1.6
- making `/kein:toss` model-invocable
- paralplan
- worktree lanes
- a version bump
- the `review-census` tool

## Evidence

Everything below is in `plugin/skills/execute/scripts/state.py` unless another file is named.

**Run options**

- `primed`, `max_rounds` and `executor` sit in `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL`, and `_validate_run_options` checks their shapes.
- They are frozen by two loops in `validate_transition` and copied into the receipt by `close`.
- `ABORTED_OPTIONAL` is `{"flow"}`, and `abort` copies only `flow`.

**Acceptance**

- `_validate_task` refuses an acceptance without a fresh independent `PASS`/`REVISE`.
- `primed` relaxes `fresh` only for a role in `blocking_roles` at round > 0.
- `blocking_roles` is derived by `_autofill` when a correction opens, from that correction's blocking findings, and cannot change otherwise.
- Reviewers stand at the acceptance fingerprint, or elsewhere only with `acceptance.fixed`.

**`review`**

- It refuses with neither `--lanes` nor `--roles`.
- Its `--verification` replaces `latest_verification` on an accepting round.
- It binds verdicts to the fingerprint `submit` recorded.
- It drops every saved blocking finding on an accepting route and prints them on stderr.
- At the `--max-rounds` bound it writes `blocked`.

**Other commands and checks**

- `max_rounds` is read per task by `submit`, `review`, `validate_transition` (`entering_correction`) and `validate_state`.
- Default `next_action` strings: `submit` says "await independent review …", `amend` names a re-confirmation lane, and `reconfirm` says "dispatch one fresh independent re-confirmation lane …".
- `reconfirm` takes only `--lanes`. `validate_transition` admits `accepted -> accepted` only as `is_confirmation`.
- Inside an accepted task, `_autofill` fills `"auto"` with the sealed `scope_fingerprint`, and a scope fingerprint includes HEAD.
- `validate_transition` is a pure function over two payloads. Live-tree checks sit in `_promote`'s `validate_external_state`, which already re-derives the dispatch seal.
- `audit --lanes` takes one verdict per role through `_normalize_role`. `_role_base` strips an `@<vendor>[:suffix]` tail only for the `agents.json` membership check, so `code-reviewer@claude:slice-a` and `…:slice-b` are distinct roles.
- `close` refuses through `_failing_audit_rules`.

**Task ledger**

- `verification_path` is an authored list. `plugin/skills/execute/references/task-ledger-template.md` shows it as commands.
- `submit` accepts any non-empty command list and never compares it with `verification_path`.

**fsd and the catalogue**

- `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS` routes `--primed` and `--max-rounds` to both ralplan and execute.
- `dev/libexec/check-stage-flags` holds each stage's `argument-hint` equal to that table.
- `dev/libexec/check-user-skills` holds the `Arguments:` lines in `plugin/skills/guide/references/user-skills.md` equal to the hints. fsd is listed there; execute is not.

**Outside the repository:** the second-pair-of-eyes rule lives in the user's `~/.agents/kein/prompts/lead.md`. R1.8 is met by execute's text, and no user file changes.

## Principles

1. The state machine enforces each route and the prose names it. A lead never hand-writes state to take a route.
2. A state without `review` reads as `task`, so every existing run and fixture keeps its meaning.
3. The ledger states only what was observed. A verification carries the fingerprint of the tree it ran on.
4. Follow the precedent in the file. `review` is fixed like `primed`, and slice lanes use the `@<vendor>:<suffix>` tail.

## Decisions

- **D1. `--primed` and `--max-rounds` under `final` (R1.5).** No combination is refused at `start`, because fsd routes `--primed` to both stages and a refusal would stop `fsd --primed` under the new default.
  - `--primed` is recorded and changes nothing. Per-task acceptance needs no fresh lane, and later final-audit passes already receive earlier findings.
  - `--max-rounds n` bounds blocked final-audit passes. Per-task rounds are unbounded.
  - The blind re-review after correction binds only the final audit, except where D2's blocking-role rule applies.
- **D2. Accepting a task under `final` (R1.2, R1.3).**
  - **The reviewerless route** is `review <task-id>` with neither `--lanes` nor `--roles`. A `task` run refuses it with the existing message.
  - **`--verification <file>`** is the lead's re-run of the task's verification on the current tree. It is required, except at round 0 of a task carrying `lead_citations`, where the lead's own `submit` verification is that run.
    - `worktree-lanes` adds a second exemption through the same predicate, `_lead_produced_round(state, task)`.
  - **The command set.**
    - The file must name every command in the task's saved `latest_verification`, the set `submit` recorded. A file that drops one is refused, and the refusal names the missing commands.
    - Each `verification_path` entry the file does not name verbatim is printed on stderr as `not re-run: <entry>`. This also happens on `submit` of a final run, where no reader checks the submitted set against the authored path.
  - **A red `--verification`** moves the task `reviewing -> correcting` at round r+1 with no findings, and exits 1.
  - **Optional reviewer.** The lead may still dispatch one. Under `final`:
    - The reviewerless route is refused once any lane has filed for the round.
    - It is also refused at any round > 0 of a task whose `blocking_roles` is non-empty. The refusal names those roles.
    - `review --roles` then binds as today, including the fingerprint rule. For a task whose `blocking_roles` is non-empty, it must name at least one blocking role whose lane filed in this round.
    - Outside the round-0 exemption, `--roles` also requires `--verification` under the command-set rule.
  - **`blocking_roles` survives verification-opened rounds.** When `_autofill` opens a correction with no blocking finding (a red re-run), it keeps the predecessor's `blocking_roles`, so a red re-run cannot clear a reviewer's `BLOCK`. This applies on a `final` run only.
  - **Effect.** A reviewer's `BLOCK` is closed by a lane of that role reading the correction, as under `task`. The blocking findings `review` drops on acceptance are dropped only after such a lane filed.
- **D3. Reconfirm under `final` (R1.4).**
  - **The command.** `reconfirm <task-id> --verification <file>` is taken only on a `final` run, for a task in `_unconfirmed_task_ids`, with D2's command-set rule.
  - **Green.**
    - `acceptance.input_sha256` moves to the current hash.
    - One entry `{at, input_sha256, verification}` is appended to `acceptance.reconfirmed`.
    - Each verification entry is stamped with the literal `worktree_fingerprint(root, scope)` read by the command, never `"auto"`.
  - **What it does not touch:** `latest_verification`, reviewers, round, the acceptance fingerprint, `fixed` and findings.
  - **Red.** The task moves `accepted -> correcting`.
  - **Where each check sits.**
    - `validate_transition` checks only the shape: one appended entry, green, at the acceptance round, `observed_at` no earlier than the latest amendment, the new hash, and everything else on the task unchanged.
    - `validate_external_state` in `_promote` compares the entry's fingerprint with the live scope fingerprint, beside the seal re-derivation.
  - `reconfirm --lanes` stays available.
- **D4. Audit pass bound (R1.5, R1.6).**
  - On a `final` run with `max_rounds = n`, the `audit --lanes` pass that brings the number of `blocked` entries in `final_audit_history` to n writes `lifecycle`/`phase` `blocked`, exits 1, and names the bound.
  - `validate_state` refuses such a run in any phase but `blocked`/`interrupted`.
  - Slice lanes need no code.

## Interfaces

```text
ocs state execute start ... [--review final|task]        # default final; run key `review`
ocs state execute review    [<state.json>] <task-id> [--verification <file>] [--roles ...] [--next <text>]
ocs state execute reconfirm [<state.json>] <task-id> --verification <file> [--next <text>]

run key     review: "final" | "task"     # absent = task; fixed; carried into completed and aborted receipts
acceptance  reconfirmed: [{at, input_sha256, verification: [<verification>]}]
helpers     _review_mode(state) -> "final" | "task";  _lead_produced_round(state, task) -> bool
```

## Stories

### A1. The `review` run key and its receipts

- **Where:** in `state.py`, `start` and its argparse, `abort`, `close`, `_validate_run_options`, the three `*_OPTIONAL` sets and both freeze loops. The new cases go in `dev/libexec/check-execute-state`.
- **Behaviour:**
  - `start` writes `review` on every new run. The default is `final`, and any other value is refused.
  - Transitions cannot change the key.
  - `close` and `abort` carry it into their receipts.
  - Absence reads `task` through `_review_mode`.
- **Acceptance:** a new section `review-mode` asserts each of these:
  - the default gives `final`, and `--review task` gives `task`
  - `--review other` exits non-zero and creates no run directory
  - a checkpoint changing the key is refused with `Transition cannot change review`
  - both receipts carry the key
  - a hand-built state without the key validates and refuses the reviewerless route
- **Verify:** `dev/kein-dev check-execute-state --only review-mode` exits 0. If it fails, fix `state.py`, never the assertion.

### A2. Per-task acceptance under `final`

- **Where:** in `state.py`, `_validate_task` (the mode is threaded like `primed`), the per-task `max_rounds` checks in four places, `submit`, `review`, and `_autofill`'s `blocking_roles` derivation.
- **Behaviour:** D2.
  - The validator skips the freshness requirement under `final`. Every other reviewer rule holds whenever reviewers are present.
  - Empty `reviewers` together with a non-empty `fixed` is refused.
  - An acceptance at round > 0 of a task with non-empty `blocking_roles` must include a reviewer whose normalized role is in `blocking_roles`. A hand checkpoint meets this rule too.
  - Per-task `max_rounds` checks apply only to `task` runs.
  - **`submit`'s default `next_action` under `final`:**
    - inside the exemption: `review <task> to accept on your own verification`
    - otherwise: `re-run the verification path and accept with review <task> --verification <file>`
  - `task` runs are unchanged.
- **Existing sections:** sections built through `start` that test per-task review get `--review task`, with no assertion changed. They include `primed-acceptance`, `max-rounds`, `review-routes`, `review-input` and `revision-confirmation`. A section that fails for any other reason is a defect of this step.
- **Acceptance:** a new section `final-acceptance` asserts:
  - **Delegated task at round 0.**
    - It accepts with `review <t> --verification <green full set>` and empty `reviewers`.
    - Without `--verification` it is refused.
    - With a file missing a submitted command it is refused, and the command is named.
    - With a file omitting a `verification_path` entry, it accepts and stderr carries `not re-run: <entry>`.
  - **A `lead_citations` task.** At round 0 it accepts with `review <t>` alone. At round 1 it is refused without `--verification` and accepted with it.
  - **A filed lane.** Once a lane has filed, the reviewerless route is refused. `--roles` then accepts, with `--verification` required for a delegated task.
  - **Lead ruling.**
    - An optional reviewer `code-reviewer` `BLOCK`s, so the task opens round 1 with `blocking_roles: ["code-reviewer"]`.
    - At round 1, `review <t> --verification <green>` is refused, and the refusal names `code-reviewer`.
    - `--roles` with only another role's lane is refused.
    - `--roles` with a filed `code-reviewer` lane `PASS` accepts.
    - A hand checkpoint accepting round 1 with no `code-reviewer` reviewer is refused.
    - After a red re-run opens round 2, `blocking_roles` still holds `code-reviewer`.
  - **Fingerprints.** An optional reviewer's verdict at F1, with acceptance at F2 and no `fixed`, is refused.
  - **A red re-run** gives `correcting` at round r+1 and exit 1.
  - **On a `task` run,** both the reviewerless route and an empty-`reviewers` hand acceptance are refused.
  - **Run flags.** `--max-rounds 1` lets a final task reach round 2. `--primed` changes no outcome.
  - **`next_action`.** On a final run, `submit` names `review <t> --verification`.
- **Verify:** `dev/kein-dev check-execute-state --only final-acceptance` exits 0, then the full `dev/kein-dev check-execute-state` exits 0.

### A3. Reconfirm by verification

- **Where:** in `state.py`, `reconfirm` and its argparse, the default `next_action` of `amend` and `reconfirm`, `ACCEPTANCE_OPTIONAL`, the `accepted -> accepted` branch of `validate_transition`, and `validate_external_state`.
- **Behaviour:**
  - D3 applies.
  - `reconfirm` takes `--lanes` or `<task-id> --verification`, never both.
  - The existing `is_confirmation` shape requires `reconfirmed` unchanged.
  - Under `final`, `amend` and `reconfirm` name `reconfirm <task> --verification <file>`.
- **Acceptance:** a new section `final-reconfirm` asserts:
  - **After a commit following acceptance and an `amend`,** a green `reconfirm <t> --verification`:
    - moves the hash
    - appends one entry stamped with the current scope fingerprint, which differs from the sealed one
    - leaves `latest_verification` byte-identical
    - leaves `close` no longer listing `t`
  - **Refused or redirected:**
    - A red file moves `t` to `correcting`.
    - On a `task` run the command is refused.
    - A hand checkpoint that moves only `input_sha256` is refused.
    - A hand checkpoint whose entry carries the sealed fingerprint after HEAD moved is refused by `validate_external_state`.
  - **Unchanged:**
    - `reconfirm --lanes` still confirms on a final run.
    - `amend`'s default names the verification route.
- **Verify:** `dev/kein-dev check-execute-state --only final-reconfirm` exits 0.

### A4. Audit pass bound and slice lanes

- **Where:** `audit` and a `validate_state` invariant in `state.py`.
- **Behaviour:** D4.
- **Acceptance:** a new section `final-audit-bound` asserts:
  - With `--max-rounds 2`, the first blocked pass returns the run to `task` and the second blocks the run.
  - On a `task` run, both passes return the run to `task`.
  - Lanes `code-reviewer@claude:slice-a` and `code-reviewer@claude:slice-b` give two verdicts, and `close` accepts.
- **Verify:** `dev/kein-dev check-execute-state --only final-audit-bound` exits 0.

### A5. Hints, fsd routing and the catalogue (R1.9)

- **Where:**
  - the `argument-hint` lines of `plugin/skills/execute/SKILL.md` and `plugin/skills/fsd/SKILL.md`, which gain `[--review final|task]`
  - `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS`, which gains `"--review": {"execute": ("choice", ("final", "task"))}`
  - the fsd `Arguments:` line in `plugin/skills/guide/references/user-skills.md`
  - a case in `dev/libexec/check-fsd-state`
- **Acceptance:**
  - `fsd --review task` reaches only the execute stage flags.
  - `--review x` is refused at fsd `start`.
  - toss is unchanged.
- **Verify:** `dev/kein-dev check-stage-flags`, `dev/kein-dev check-user-skills` and `dev/kein-dev check-fsd-state --only <new case>` each exit 0.

### A6. Prose (R1.3, R1.6, R1.8, R1.10)

Load `/kein:standing-prompt` first.

- **`plugin/skills/execute/SKILL.md`**
  - **Entry** names `--review`.
  - **Task Loop**, under `final` (the default):
    - The lead re-runs the verification path and accepts with `review <task-id> --verification <file>`. The exception is round 0 of its own task, where `review <task-id>` alone accepts.
    - No reviewer is the default. A reviewer is for a risky task (security, data migration, an interface other tasks build on).
    - A reviewer's `BLOCK` is closed only by a lane of that role reading the correction.
  - **Task Loop** under `task` is unchanged.
  - **Amendment** names the verification reconfirm.
  - **Finalization:**
    - The final audit meets the second-pair-of-eyes rule.
    - Nothing lands before it. "Lands" means pushed, or merged into a branch other than the run's own.
    - Mid-run commits of a final run stay unpushed until `close`.
    - A pass may split lanes by task slice.
- **`plugin/skills/execute/references/review-contract.md`**
  - Reviewer Selection and Correction and Closure mark the rules that bind only under `task`, and the blocking-role rule that binds in both modes.
  - Revision Re-confirmation adds the verification route.
  - **Final Audit** adds:
    - The audited change is the diff from `worktree.baseline.head` to the audited tree.
    - The "lands" definition.
    - Slice lanes `<role>@<vendor>:<slice>`, with the same labels kept across passes.
    - The pass bound.
- **`plugin/skills/execute/references/state-schema.md`:** index lines, `review` as a run and receipt key, the reviewerless route with its exemption, its command-set rule and its blocking-role rule, `reconfirmed`, and the pass bound.
- **Docs:** in `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`, the execute and fsd rows and sections. In `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`, the execute and fsd flag paragraphs.
- **`.agents/docs/skills/execute/open.md`, the 2026-12-10 item:**
  - Keep the evidence.
  - Record the ruling: default `final`, with `task` kept.
  - Reopen on comparing the two modes by final-audit findings per task, and by fix commits touching a run's files within a week of landing.
- **Acceptance:**
  - `rg -n -- '--max-rounds' plugin/skills/execute docs/en docs/ko` shows no sentence calling it a per-task cap without naming `task` mode.
  - `rg -n -- '--review' docs/en docs/ko` hits `reference/skills.md` and `guides/workflows.md` in both languages.
  - `rg -n 'unpushed until' plugin/skills/execute/SKILL.md` prints a line.
  - `rg -n 'baseline' plugin/skills/execute/references/review-contract.md` prints a line.
  - The open.md item names both metrics.
- **Verify:** `claude plugin validate plugin`, `dev/kein-dev check-user-skills` and `dev/kein-dev check-execute-state --only refusal-text` each exit 0.

**Commit point:** after A6, `feat(execute): ...` on `dev`. R1 is complete.

## Final verification

Each of these exits 0:

```sh
dev/kein-dev check-execute-state
dev/kein-dev check-stage-flags
dev/kein-dev check-user-skills
dev/kein-dev check-fsd-state
dev/kein-dev check-fsd-flow
dev/kein-dev check-fsd-hooks
dev/kein-dev check-paralplan-state
dev/kein-dev check-ralplan-state
claude plugin validate plugin
```

The fsd and paralplan checks start execute runs through the real `start`, so they now run as `final`. A section there that tests per-task review semantics is pinned to `--review task` with its assertion unchanged.

## Risks and rollback

- **fsd and paralplan users meet new `--max-rounds`/`--primed` semantics.** Mitigated by D1, the A6 docs, and the receipt's `review` key.
- **The `task` gate is weakened by accident.** Every relaxation is keyed on `review == "final"`, and the existing sections run pinned to `task` with unchanged assertions.
- **Rollback.**
  - Reverting A2–A4 returns every run to `task` semantics.
  - Reverting A1 makes any state written in between fail on the unknown key, so revert it last, once no such run is live.

## Pre-mortem

- **S1: A final task is accepted on an Executor's report alone.** Caught by: `final-acceptance` (delegated without `--verification`, a missing command, `lead_citations` at round 1) · Prevented by: D2's required re-run, the round-0-only exemption, and the command-set rule · Acts on: `review` reads the task's `round`, `lead_citations` and saved `latest_verification` commands from the state and refuses before writing; it compares the file with `verification_path` and prints each absent entry · Residual: the state cannot tell who ran the commands; a submitted set narrower than `verification_path` is reported on stderr, not refused.
- **S2: An optional reviewer's `BLOCK` is closed without that reviewer.** Caught by: `final-acceptance`'s lead-ruling cases · Prevented by: D2's blocking-role refusal in `review`, the matching `_validate_task` rule, and `blocking_roles` kept across verification-opened rounds · Acts on: the task's `blocking_roles`, normalized with `_normalize_role`, against the accepting reviewers' roles · Residual: None.
- **S3: The new default breaks an existing check, and the break is "fixed" by loosening an assertion.** Caught by: Final verification · Prevented by: the pin-to-`--review task` rule · Acts on: the `start` invocations inside `dev/libexec/check-*` · Residual: the diff reviewer must still read each pinned section.

## ADR

- **Decision:**
  - a fixed run option `review: final|task`, default `final`
  - a reviewerless route with a round-0 exemption for the lead's own work, a command-set rule and a blocking-role rule
  - a verification reconfirm recorded in `reconfirmed` at its true fingerprint
  - a bound on blocked final-audit passes
- **Drivers:**
  - the two modes stay comparable on every receipt
  - no task is accepted without the lead's own verification
  - a reviewer's `BLOCK` keeps binding
- **Alternatives considered:**
  - Refusing `--primed` with `final`: it breaks `fsd --primed`.
  - A new `accept` command: it duplicates `review`.
  - An exemption for every round: it would accept an Executor's correction on its own report.
  - Overwriting `latest_verification` on reconfirm: it stamps a tree that was never run.
  - Keeping dropped `BLOCK` findings for the final audit instead of requiring the blocking role: superseded by the lead ruling.
- **Why chosen:** each piece reuses an existing enforcement point and leaves `task` runs byte-for-byte unchanged.
- **Consequences:**
  - `--max-rounds` means different things by mode.
  - Aborted receipts gain their first run option.
- **Follow-ups:** the R1.10 comparison, and whether `review-census` should group runs by `review`.

## Open Questions

- **Should a final-mode re-run be required to include every `verification_path` entry?** This plan anchors the bar to the submitted set and reports missing authored entries on stderr, because entries may be prose. Requiring them would close S1's residual for ledgers whose entries are all commands. Non-blocking.
