# Execute: `--review final|task`

Status: Approved — architect and critic (round 6, primed, REVISE with no blocking finding), lead 2026-12-20

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-review-final.md`, sha256 `1ee1e7727c5447dc7734b54b11565ec0a150703528dcd5049f12ae6646124341`. R1.x cites its items.
- **Lead ruling (2026-12-17)** on an optional reviewer's `BLOCK` under `final`: at a later round of a task whose `blocking_roles` is non-empty, the reviewerless route is refused, and a lane of every blocking role must file.
- **Owner ruling (2026-12-20)** on the re-run's coverage: on a final run the accepting re-run must cover every `verification_path` entry. An entry that cannot be run (prose) is accepted only when the call records it as skipped with a reason, which the state keeps. Anything else is refused.
- **Repository rules:** `AGENTS.md`. Docs en/ko and README.md/README.ko.md change in the same commit. Checks live under `dev/libexec/`. `claude plugin validate plugin` runs without `--strict`. Commits are conventional and go on `dev`. Load `/kein:standing-prompt` before editing `SKILL.md` or references.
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
- They are frozen by two loops in `validate_transition` (nonterminal candidates, and "Completion receipt must carry …") and copied into the receipt by `close`.
- `flow` is held by a separate check in `validate_transition` that applies to every candidate, terminal ones included. Hand-built receipt fixtures copy it with `if "flow" in state`.
- `ABORTED_OPTIONAL` is `{"flow"}`, and `abort` copies only `flow`.
- `_autofill` fills an omitted `revision`, and on a live run an omitted `worktree.observed`, from what the predecessor and tree already determine.

**Acceptance**

- `_validate_task` refuses an acceptance without a fresh independent `PASS`/`REVISE`. Under `task`, any fresh independent reviewer of any role closes a correction round. `review-routes` in `dev/libexec/check-execute-state` asserts that a round opened by a `critic` `BLOCK` accepts with a `code-reviewer` lane alone.
- `primed` relaxes `fresh` only for a role in `blocking_roles` at round > 0. That test is existential: one reviewer whose normalized role is in `blocking_roles` meets it.
- `blocking_roles` is derived by `_autofill` when a correction opens, from every blocking finding of that correction, so two roles that `BLOCK` in one round give two roles. It cannot change otherwise and stays on an accepted task.
- Reviewers stand at the acceptance fingerprint, or elsewhere only with `acceptance.fixed`.
- A task's `latest_verification` is per task (`TASK_FIELDS`). `submit` writes it, and `review --verification` replaces it on an accepting round. Stamps are ISO time at seconds resolution.
- `_review_entry_errors` applies only when a task newly enters `reviewing`. No rule holds a task's `latest_verification` across `reviewing -> reviewing`, and `review` reads the saved set from the state.
- Entering correction clears the task's `latest_verification`.

**`review`**

- It takes `--lanes <file>` (a lead-written lanes file) or `--roles` (reports filed with `file-report` for the round), never both, and refuses with neither.
- `_filed_lanes` lists the reports filed for a task's round through `current_reports` in `plugin/libexec/lib/lane_reports.py`, which skips every `.superseded-<k>` file. `reopen-lane` moves any role's current report aside to such a file without reading its verdict, and the lead may run it.
- Its `--verification` is optional on both routes today, and refused on a round where a lane returned `BLOCK`.
- It binds verdicts to the fingerprint `submit` recorded.
- It drops every saved blocking finding on an accepting route and prints them on stderr.
- At the `--max-rounds` bound it writes `blocked`.

**Other commands**

- `max_rounds` is read per task by `submit`, `review`, `validate_transition` (`entering_correction`) and `validate_state`.
- Default `next_action` strings: `submit` says "await independent review …", `amend` names a re-confirmation lane, and `reconfirm` says "dispatch one fresh independent re-confirmation lane …".
- `reconfirm` takes only `--lanes`. `validate_transition` admits `accepted -> accepted` only as `is_confirmation`.
- Inside an accepted task, `_autofill` fills `"auto"` with the sealed `scope_fingerprint`, and a scope fingerprint includes HEAD.
- `validate_transition` is a pure function over two payloads. It returns "Previous state is invalid" before any other rule, so every checkpoint over an invalid predecessor is refused, `abort` included. Live-tree checks sit in `_promote`'s `validate_external_state`, which already re-derives the dispatch seal.
- `audit --lanes` takes one verdict per role through `_normalize_role`. `_role_base` strips an `@<vendor>[:suffix]` tail only for the `agents.json` membership check, so `code-reviewer@claude:slice-a` and `…:slice-b` are distinct roles.
- `close` refuses through `_failing_audit_rules`. `close --waive-audit <reason>` writes `audit_waiver` and completes a run whose only failing rules are the final-audit phase and verdict. `AUDIT_WAIVER_PHASES` excludes `blocked`.
- `validate_transition` refuses any shrink of `final_audit_history`. `plugin/hooks/waiver-lock.py` allows the flag only in a turn the owner opened with `/kein:cancel --complete <reason>`, whose `### execute` section in `plugin/skills/cancel/SKILL.md` runs it. Its step 1 stops on any lifecycle but `active` and names clearing a blocked state with a checkpoint as the recovery.

**Found sites: assertions that pin exact receipt field sets and help text** (all in `dev/libexec/check-execute-state`; none were found in the fsd, paralplan or ralplan checks). These are the sites found by inspection; D5 defines what may change.

- `abort`: `aborted_fields`, compared with `set(receipt)`.
- `close`: `receipt_fields`/`receipt_optional` compared with `COMPLETED_FIELDS`/`COMPLETED_OPTIONAL`; the oracle's field set, derived from `receipt_optional`; and, in `_close_variants`, `receipt_fields` compared with `set(receipt)`.
- `close-waiver`: `set(receipt) - {"audit_waiver"}` compared with `COMPLETED_FIELDS`.
- `flow-pointer`: `receipt_fields | {"flow"}` and `aborted_fields | {"flow"}`.
- `legacy-commands`: `EXECUTE_HELP` pins each command's `--help` usage line with `startswith` and every argument help string. `start`'s usage ends `[--max-rounds MAX_ROUNDS] [--flow FSD_STATE | --no-flow] [--next NEXT_ACTION] [destination]`, and `reconfirm`'s is `[-h] --lanes LANES [--next NEXT_ACTION] [state.json]`, with `--lanes` required.
- Their runs start through the real `start` (`_start_lane`, `_flow_start`). Hand-built receipts in these and other checks (`_hand_receipt`, `execute_complete` in `dev/libexec/check-fsd-state` and `dev/libexec/check-fsd-hooks`, hand aborted candidates) do not carry `review`.

**Found sites: every execute start in the checks.** Each site below is either called by the check itself (a call site) or runs a start that production printed (a printed site). No paralplan or ralplan check starts an execute run.

- `dev/libexec/check-execute-state`, call sites: `_start_lane` and the direct `run(<repo>, "start", …)` calls of the split, scope, root-scope and isolated-completion fixtures and the rest.
- `dev/libexec/check-fsd-state`, call sites: `execute_start`, `start_execute_child`, and direct `execute(work, "start", …)` calls. Among those is the restart in `scenario8d-guard-action-literal-recovery-text`, built from the `--input` and `--worktree` that the regex `--kind plan --input (\S+) --worktree (\S+) --tasks` parses out of the printed recovery. Printed site: `guard-recovery-abort-runs-with-space-in-path` runs the filled recovery chain, over a run started by `execute_start`, and accepts no task afterwards.
- `dev/libexec/check-fsd-hooks`, call sites: `execute_start` and direct `execute(work, "start", …)` calls (`postbash-ordinary`, `postbash-starts`, `chain-hooks` and others). The `ocs state execute start …` strings those sections hand to post-bash are hook input and are never run. Printed site: `guard-recovery-chain-runs-and-joins` runs the filled chain over a run started by `execute_start`, and accepts no task afterwards.
- `dev/libexec/check-fsd-flow`, call sites: `start_execute_child`, `start_execute_child_from`, `start_real` inside `flow-guard-restart`, and the direct start of the first run in `flow-guard-restart-flags`. Printed sites: `_run_recovery`, which keeps the printed start only up to the end of its `--tasks <…>` placeholder, runs in `flow-guard-restart` twice, after which `complete_execute_child` accepts `task-good` on the second replacement by hand checkpoint; and once in `flow-guard-restart-flags`, which accepts nothing and asserts the substring `--worktree <w> --primed --max-rounds 2 --executor lead --tasks <replacement-tasks-ledger.json`.
- Many call-site runs accept tasks by hand checkpoint (`drive_task_to_acceptance`, with a constant `observed_at`) or by `review --lanes` without `--verification`.

**Task ledger**

- `verification_path` is an authored list. `plugin/skills/execute/references/task-ledger-template.md` shows it as commands.
- `submit` accepts any non-empty command list and never compares it with `verification_path`.

**Help text:** in `state.py`'s argparse, `start --primed` says the reviewer that raised a `BLOCK` may review again and its verdict counts, `start --max-rounds` says "at most n rounds per task", and `review --verification` says "run on the corrected tree". Each holds only under `task`.

**fsd and the catalogue**

- `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS` routes `--primed` and `--max-rounds` to both ralplan and execute. `_stage_invocation` renders execute flags through `_stage_flag_args`, which loops over the table.
- `_guard_action` in the same file builds the guard recovery's `ocs state execute start … --worktree <w>{flags} --tasks <…>` by hand, from `stage_flags["execute"]`'s `--primed`, `--max-rounds` and `--executor lead` only. No other hand-written list of execute start flags exists under `plugin/`.
- `dev/libexec/check-stage-flags` holds each stage's `argument-hint` equal to that table.
- `dev/libexec/check-user-skills` holds the `Arguments:` lines in `plugin/skills/guide/references/user-skills.md` equal to the hints. fsd is listed there; execute is not.

**Prose:**

- `README.md` line 13 says every correction is reviewed by a newly spawned independent reviewer, and line 67 says `execute` works task by task "with independent review". `README.ko.md` lines 13 and 69 say the same.
- `plugin/skills/execute/SKILL.md` line 11 says execute advances tasks through "independent review, correction, blind re-review". `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md` line 54 say at least one independent reviewer judges each task and a different, blind reviewer looks at the corrected result.
- `plugin/skills/execute/references/lanes.md` line 27 ties the lead's `submit` to "the review contract's fresh `kein:executor` verification after correction", and line 66 says a vendor Executor's work "is reviewed by the round's reviewer lanes".

**Outside the repository:** the second-pair-of-eyes rule lives in the user's `~/.agents/kein/prompts/lead.md`. R1.8 is met by execute's text, and no user file changes.

## Principles

1. The state machine enforces each route and the prose names it. A lead never hand-writes state to take a route, and a hand checkpoint is held to the same rule as the command.
2. A state without `review` reads as `task`, so every existing run and fixture keeps its meaning. Every rule this plan adds binds only when `_review_mode(state) == "final"`.
3. The ledger states only what was observed. A verification carries the fingerprint of the tree it ran on.
4. Follow the precedent in the file. `review` is held like `flow` and filled like `revision`, and slice lanes use the `@<vendor>:<suffix>` tail.

## Decisions

- **D1. `--primed` and `--max-rounds` under `final` (R1.5).** No combination is refused at `start`, because fsd routes `--primed` to both stages and a refusal would stop `fsd --primed` under the new default.
  - `--primed` is recorded and changes nothing. Per-task acceptance needs no fresh lane, and later final-audit passes already receive earlier findings.
  - `--max-rounds n` bounds blocked final-audit passes. Per-task rounds are unbounded.
  - The blind re-review after correction binds only the final audit. D2's blocking-role rule asks for roles, not for freshness.
- **D2. Accepting a task under `final` (R1.2, R1.3).** Every rule below binds only on a `final` run. A `task` run keeps today's semantics exactly, including any fresh independent reviewer of any role closing a correction round.
  - **The reviewerless route** is `review <task-id>` with neither `--lanes` nor `--roles`. A `task` run refuses it with the existing message.
  - **Three classes, decided in this order.**
    1. **Blocked round:** a lane named by `--roles`, listed in the `--lanes` file or, on the reviewerless route, listed by `_filed_lanes` returned `BLOCK`. It goes to correction as today, and none of the re-run, stamp, coverage, reviewerless-route or blocking-role rules applies. A red `--verification` file beside it is admitted, and its red commands join the correction's `next_action` as on the red route. A green file beside it is refused as today.
    2. **Red re-run:** no `BLOCK` lane, and the file holds a red entry. It is recordable at any round, with or without a filed lane.
    3. **Accepting call:** no `BLOCK` lane, and the file is all green or absent. The re-run, stamp, coverage, reviewerless-route and blocking-role rules bind only here.
  - **The re-run.** `--verification <file>` is the lead's re-run of the task's verification on the current tree. An accepting call requires it on every route (reviewerless, `--roles` and `--lanes`), except at round 0 of a task carrying `lead_citations`, where the lead's own `submit` verification is that run.
    - The exemption is one predicate, `_lead_produced_round(state, task)`. `worktree-lanes` adds a second exemption through it.
    - `review` refuses when its stamp is not later than the latest `observed_at` in the task's saved `latest_verification`, and names both stamps.
  - **The coverage rule.**
    - On an accepting call the file must name every command in the task's saved `latest_verification`, the set `submit` recorded, and must cover every `verification_path` entry, either by naming it verbatim as a command or by a skipped record `{"skipped": "<entry>", "reason": "<text>"}` with a non-blank reason. A file that misses either is refused, and the refusal names what is missing.
    - `review` keeps the skipped records on the acceptance as `acceptance.skipped`.
    - On the exempt route without a file, the submitted set must cover `verification_path` the same way; otherwise the lead passes `--verification` carrying the skipped records.
  - **The saved set is frozen while the task is reviewed.** In `validate_transition`, on a final run, a task that is `reviewing` in both the predecessor and the candidate must carry a `latest_verification` equal to the predecessor's, refused otherwise with `On a final run a reviewing task's latest_verification cannot change; submit and the accepting re-run write it`. So only `submit`'s entry into `reviewing` and the accepting re-run (`reviewing -> accepted`) write it.
  - **The validator holds hand checkpoints to the re-run.** In `validate_transition`, a task newly entering `accepted` on a final run, outside `_lead_produced_round` of the predecessor task, must carry a `latest_verification` re-stamped in this checkpoint:
    - every entry green, with `observed_at` later than every entry of the predecessor task's `latest_verification`
    - its command set a superset of the predecessor task's command set
    - its commands and `acceptance.skipped` entries together covering every `verification_path` entry, each skipped record with a non-blank reason (this binds inside `_lead_produced_round` too)
  - **A red re-run** moves the task `reviewing -> correcting` at round r+1 and exits 1.
    - It prints each red command on stderr as `re-run failed: <command> (exit <n>)`.
    - Its default `next_action` is `correct <task> at round <r+1>: re-run failed: <commands>`, with the red commands in file order joined by `; `. `--next` replaces it as on every route.
    - The correction brief is the standing findings, the saved blocking findings of every role still in `blocking_roles`, and every report filed for the round: on `--roles` the named lanes', on `--lanes` the file's, and on the reviewerless route every report `_filed_lanes` lists.
  - **Optional reviewer.** The lead may still dispatch one.
    - The reviewerless route is refused for an accepting call when `_filed_lanes` lists any report for the round.
    - It is also refused for an accepting call at any round > 0 of a task whose `blocking_roles` is non-empty. The refusal names those roles.
    - `review --roles` and `review --lanes` then bind as today, including the fingerprint rule, plus the re-run and coverage rules above.
  - **Blocking-role rule (each of).** For a task whose `blocking_roles` is non-empty, at round > 0, an accepting call needs a current `PASS` or `REVISE` from a reviewer of every role in `blocking_roles`, compared by `_normalize_role`. A reviewer is current when it is independent, of the task's round, and at the reviewed fingerprint; with `--roles` it is a named role whose lane filed in this round, and with `--lanes` a lane in the file. `review` refuses before writing, and `_validate_task` refuses a hand checkpoint by the same test. Both refusals carry `blocking roles still missing: <roles>`, listing the missing roles sorted and joined by `, `, and no role that filed.
  - **`blocking_roles` carries forward only from an unclosed `BLOCK`.** When `_autofill` opens a correction on a final run from a predecessor task in any status but `accepted` (`reviewing` or `verifying`), the new `blocking_roles` is the union of the roles derived from the correction's blocking findings and the predecessor's `blocking_roles`. A red re-run therefore cannot clear a reviewer's `BLOCK`. A correction opened from `accepted` (a red reconfirm) derives `blocking_roles` from its own findings alone, so a role closed by an acceptance does not bind again.
  - **Effect.** On a final run, each reviewer role that returned `BLOCK` is closed only by an acceptance carrying a current `PASS` or `REVISE` from a reviewer of that role. The blocking findings `review` drops on acceptance are dropped only after a reviewer of every blocking role filed.
  - **Residual.** The state guards against a review skipped by accident, not against a lead bypassing it on purpose: a lead can move a filed report aside with `reopen-lane` and proceed, as it already can under `task`.
- **D3. Reconfirm under `final` (R1.4).**
  - **The command.** `reconfirm <task-id> --verification <file>` is taken only on a `final` run, for a task in `_unconfirmed_task_ids`, with D2's coverage rule; its skipped records are kept in the appended `reconfirmed` entry as `skipped`.
  - **Green.**
    - `acceptance.input_sha256` moves to the current hash.
    - One entry `{at, input_sha256, verification}` is appended to `acceptance.reconfirmed`.
    - Each verification entry is stamped with the literal `worktree_fingerprint(root, scope)` read by the command, never `"auto"`.
  - **What it does not touch:** `latest_verification`, reviewers, round, the acceptance fingerprint, `fixed`, findings and `blocking_roles`.
  - **Red.** The task moves `accepted -> correcting` at the acceptance round + 1, with `blocking_roles` derived per D2. It prints each red command as D2's red route does, and its default `next_action` is `correct <task> at round <r+1>: re-run failed: <commands>`.
  - **Where each check sits.**
    - `validate_transition` checks only the shape: one appended entry, green, at the acceptance round, `observed_at` no earlier than the latest amendment, the new hash, the entry's commands a superset of the task's `latest_verification` command set, its commands and `skipped` records (each with a non-blank reason) covering every `verification_path` entry, and everything else on the task unchanged.
    - `validate_external_state` in `_promote` compares the entry's fingerprint with the live scope fingerprint, beside the seal re-derivation.
  - `reconfirm --lanes` stays available.
- **D4. Audit pass bound (R1.5, R1.6).**
  - On a `final` run with `max_rounds = n`, the `audit --lanes` pass that brings the number of `blocked` entries in `final_audit_history` to n writes `lifecycle`/`phase` `blocked`, exits 1, and names the bound.
  - `validate_state` refuses such a run in any phase but `blocked`/`interrupted`. Since `final_audit_history` only grows, no checkpoint returns it to `task`.
  - **Its exit** is `abort`, which the bounded pass's default `next_action` names: `final audit blocked at --max-rounds <n>: abort the run`. This costs two things: the owner's audit waiver cannot complete the run there, and an fsd flow needs a replacement execute run before its closeout.
  - Slice lanes need no code.
- **D5. Changes to existing checks.** An existing check assertion may change only where it pins text, a field set or a start call that this plan changes by design:
  - a state or receipt field set gaining `review`
  - a `--help` usage line, subcommand help row or argument help string for a command or flag this plan adds or rewords, including `legacy-commands`' `EXECUTE_HELP` entries for `start` and `reconfirm` and the help strings A1–A3 reword
  - an execute start call site passing `--review task`
  - Every assertion about per-task review semantics, acceptance, verdicts or rounds stays unchanged. An assertion that fails for any other reason is a defect of the step, fixed in the code it checks.
  - Each changed assertion is listed in its commit message.
  - The Evidence lists of found sites are the sites known at planning time, not the definition. Printed sites change in nothing: each replaces a run started at a call site, so `_guard_action` (D6) carries `--review task` into the replacement. Placed after `--slug <s>`, the rendered flag keeps `_run_recovery`'s cut, the `scenario8d` regex and the `flow-guard-restart-flags` substring valid as they stand. The strings handed to post-bash stay as they are.
  - Existing sections keep testing today's semantics. `final` is exercised by the new sections.
- **D6. fsd guard recovery keeps the mode (R1.9).** `_guard_action` renders ` --review <value>` immediately after `--slug <s>` in the printed start. The value is `_review_mode` of the run being replaced (`execute_run`), so a run without a `review` key renders `--review task`, as its absence reads. Only when that run's state cannot be read is the value `stage_flags["execute"]["--review"]`, and when that holds none either, nothing is rendered. A replacement therefore records the replaced run's mode.
- **D7. The audit waiver on final runs (R1.8).** `close --waive-audit` stays available on `final` runs wherever it applies today, and its code is unchanged; a run blocked at the audit bound is refused as every blocked run is. On a final run it waives the run's only review, so execute's Finalization and the `/kein:cancel --complete` docs say so, and the receipt's `review` key separates these runs from waived `task` runs.

## Interfaces

```text
ocs state execute start ... [--review final|task]        # default final; run key `review`
ocs state execute review    [<state.json>] <task-id> [--verification <file>] [--lanes <file> | --roles ...] [--next <text>]
ocs state execute reconfirm [<state.json>] <task-id> --verification <file> [--next <text>]

run key     review: "final" | "task"     # absent = task; written by start on every new run; held across every transition; carried into completed and aborted receipts
acceptance  reconfirmed: [{at, input_sha256, verification: [<verification>], skipped?: [{entry, reason}]}];  skipped: [{entry, reason}]
verification file entry  {command, exit_code} | {skipped: <verification_path entry>, reason}   # skipped form only in review/reconfirm --verification on final runs; stored as {entry, reason}
helpers     _review_mode(state) -> "final" | "task";  _lead_produced_round(state, task) -> bool
refusal     "blocking roles still missing: <role>[, <role>...]"
red route   next_action "correct <task> at round <r+1>: re-run failed: <command>[; <command>...]"
fsd guard   ocs state execute start --run-root <runs/execute> --slug <s>[ --review <value>] --kind plan ...
```

## Stories

### A1. The `review` run key and its receipts

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **Where:** in `state.py`, `start` and its argparse, including the help strings of `--review` ("per-task acceptance on the lead's re-run with optional reviewers (final, the default), or a fresh independent reviewer per task and correction (task)"), `--primed` ("under --review task, …"; recorded and inert under final) and `--max-rounds` ("under --review task, at most n rounds per task …; under final, at most n blocked final-audit passes"), `abort`, `close`, `_validate_run_options`, `NONTERMINAL_OPTIONAL`, `COMPLETED_OPTIONAL`, `ABORTED_OPTIONAL`, `_autofill`, and the `flow` check in `validate_transition`. In `dev/libexec/check-execute-state`, the new section, the field-set assertions, and `legacy-commands`' `start` entry (D5).
- **Behaviour:**
  - `start` writes `review` on every new run. The default is `final`, and any other value is refused.
  - `_autofill` fills an omitted `review` on any candidate, terminal ones included, from the predecessor when the predecessor carries it.
  - `validate_transition` refuses any candidate whose `review` differs from the predecessor's, with `Transition cannot change review`, beside the `flow` check.
  - `close` (with or without `--waive-audit`) and `abort` copy it into their receipts.
  - Absence reads `task` through `_review_mode`.
- **Existing checks:** the field-set assertions under Evidence gain `review` (D5). Hand-built receipts need no change, because `_autofill` fills the key.
- **Acceptance:** a new section `review-mode` asserts each of these:
  - `NONTERMINAL_OPTIONAL`, `COMPLETED_OPTIONAL` and `ABORTED_OPTIONAL` each equal their prior set plus `review`
  - the default gives `final`, and `--review task` gives `task`
  - `--review other` exits non-zero and creates no run directory
  - a checkpoint writing `review: "task"` over a final run is refused with `Transition cannot change review`
  - the receipts of `close` and `abort` carry the run's value, and a hand-built completed receipt that omits it is checkpointed carrying it
  - a final run closed with `close --waive-audit <reason>` gives a receipt carrying both `audit_waiver` and `review: "final"` (D7)
  - a hand-built state without the key validates, refuses the reviewerless route, and closes to a receipt without the key
- **Verify:** `dev/kein-dev check-execute-state --only review-mode,abort,close,close-waiver,flow-pointer,legacy-commands` exits 0. If it fails, fix `state.py`, never an assertion beyond D5.

### A2. Per-task acceptance under `final`

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, `dev/libexec/check-fsd-state`, `dev/libexec/check-fsd-hooks`, `dev/libexec/check-fsd-flow`
- **Where:** in `state.py`, `_validate_task` (the mode is threaded like `primed`), `validate_transition` (the frozen saved set and the re-run rule), `_load_submitted_verification` (the skipped form is accepted only for `review --verification` and `reconfirm --verification` on final runs and refused for `submit` and `audit`; each record `{skipped: X, reason: R}` is stored as `{entry: X, reason: R}`), the per-task `max_rounds` checks in four places, `submit`, `review` and its `--verification` help ("the lead's re-run of the task's verification on the current tree; required to accept on a final run, except round 0 of the lead's own task; under task, run on the corrected tree"), and `_autofill`'s `blocking_roles` derivation. `review`'s subcommand row ("reviewing -> accepted | correcting, on the lead's re-run or the lanes"), the hint `review` appends to `Accepted task requires current-round verification`, which on a final run with no reviewers names re-running with `--verification`, `ACCEPTANCE_OPTIONAL` gaining `skipped`, and `legacy-commands`' `review` entry (D5). The call-site pins of D5 in the check helpers and direct start calls.
- **Behaviour:** D2.
  - The validator skips the freshness requirement under `final`. Every other reviewer rule holds whenever reviewers are present.
  - Empty `reviewers` together with a non-empty `fixed` is refused.
  - The blocking-role rule, the frozen saved set, the `validate_transition` re-run rule and the `blocking_roles` union are keyed on `_review_mode(state) == "final"`.
  - In `review`, the class (D2) is decided first, before any route refusal runs.
  - Per-task `max_rounds` checks apply only to `task` runs.
  - **`submit`'s default `next_action` under `final`:**
    - inside the exemption: `review <task> to accept on your own verification`
    - otherwise: `re-run the verification path and accept with review <task> --verification <file>`
  - `task` runs are unchanged.
- **Existing sections:** call sites pinned to `--review task` (D5). A section that fails for any reason other than a D5 field set is a defect of this step, except that `flow-guard-restart` in `dev/libexec/check-fsd-flow` passes only once A5's `_guard_action` lands, because its second replacement is accepted by hand checkpoint.
- **Acceptance:** a new section `final-acceptance` asserts the cases below. It does not race the clock: it waits past the submit's second before each `review --verification`.
  - **Delegated task at round 0.**
    - It accepts with `review <t> --verification <green full set>` and empty `reviewers`.
    - Without `--verification` it is refused.
    - With a file missing a submitted command it is refused, and the command is named.
    - With a file omitting a `verification_path` entry it is refused, naming the entry. With that entry as a skipped record with a reason it accepts, and `acceptance.skipped` holds the record. A skipped record with a blank reason is refused.
  - **A `lead_citations` task.** At round 0 it accepts with `review <t>` alone. At round 1 it is refused without `--verification` and accepted with it. At round 0, a submitted set missing a `verification_path` entry is refused with `review <t>` alone and accepts with `--verification` carrying a skipped record.
  - **Blocked rounds.**
    - A delegated task's round-0 `BLOCK` from an optional `code-reviewer`, recorded with `review <t> --roles code-reviewer` and no `--verification`, gives `correcting` at round 1.
    - At round 1 of a task with `blocking_roles: ["code-reviewer"]`, a `critic` lane filed alone with `BLOCK` and `review <t> --roles critic` give `correcting` at round 2 with `blocking_roles: ["code-reviewer", "critic"]`, and no blocking-role refusal.
    - A red file beside a `BLOCK` lane gives `correcting`, with `next_action` naming the red commands. A green file beside a `BLOCK` lane is refused as today.
  - **A filed lane.** Once a lane has filed, the reviewerless accepting route is refused. `--roles` then accepts, with `--verification` required for a delegated task.
  - **`--lanes` on a final run.** For a delegated task, `review <t> --lanes <file>` is refused without `--verification` and with a file missing a submitted command, and accepts with a green full set.
  - **Hand checkpoints.**
    - On a final run, a hand checkpoint accepting a delegated task is refused when its `latest_verification` is the submitted one unchanged, when its entries are not later than the submit, when it drops a submitted command, and when its commands and `acceptance.skipped` miss a `verification_path` entry. It accepts with re-stamped entries covering the set.
    - At round 0 of a `lead_citations` task, it accepts with the submitted verification unchanged.
    - A `reviewing -> reviewing` hand checkpoint that replaces the saved set with a smaller set of earlier stamps is refused with `On a final run a reviewing task's latest_verification cannot change`, and the saved set is byte-identical afterwards. A following hand acceptance with re-stamped entries covering only that smaller set is refused for the dropped command.
    - On a `task` run the same `reviewing -> reviewing` rewrite is admitted.
  - **One blocking role (lead ruling).**
    - An optional reviewer `code-reviewer` `BLOCK`s, so the task opens round 1 with `blocking_roles: ["code-reviewer"]`.
    - At round 1, `review <t> --verification <green>` is refused, and the refusal names `code-reviewer`.
    - `--roles` with only another role's lane is refused, and so is `--lanes` with only another role's lane; each refusal carries `blocking roles still missing: code-reviewer`.
    - `--roles` with a filed `code-reviewer` lane `PASS` accepts.
    - A hand checkpoint accepting round 1 with no `code-reviewer` reviewer is refused.
  - **Two blocking roles.**
    - `critic` and `code-reviewer` both `BLOCK` at round 0, so round 1 opens with `blocking_roles: ["code-reviewer", "critic"]`.
    - At round 1, with only a `critic` lane filed `PASS`, `review <t> --roles critic --verification <green>` is refused with `blocking roles still missing: code-reviewer`, and the task stays `reviewing`.
    - A hand checkpoint accepting round 1 with only a `critic` reviewer is refused with the same text.
    - With both lanes filed `PASS`, `--roles critic,code-reviewer` accepts.
    - Across rounds: `code-reviewer` `BLOCK`s at round 0; at round 1 `code-reviewer` files `PASS` and `critic` `BLOCK`s, so round 2 opens with `blocking_roles: ["code-reviewer", "critic"]`; at round 2, `--roles critic` alone is refused naming `code-reviewer`.
  - **A red re-run.**
    - With `false` the only red command of the file, it gives `correcting` at round r+1, exit 1, stderr `re-run failed: false (exit 1)`, and `next_action` equal to `correct <t> at round <r+1>: re-run failed: false`.
    - A red file that drops a submitted command is recorded the same way.
    - At round 1 of the one-blocking-role task, a reviewerless red re-run is recorded, and round 2 opens with `blocking_roles` still holding `code-reviewer` and `unresolved_findings` still holding the round-0 `code-reviewer` blocking finding.
    - `submit` and `audit --verification` refuse a file holding a skipped record.
    - A hand checkpoint moving that task `verifying -> correcting` at round 1 keeps `code-reviewer` in the new `blocking_roles`.
    - After a lane filed `PASS`, a reviewerless red re-run is recorded, and the round-2 brief carries that lane's findings.
  - **Fingerprints.** An optional reviewer's verdict at F1, with acceptance at F2 and no `fixed`, is refused.
  - **On a `task` run:**
    - the reviewerless route and an empty-`reviewers` hand acceptance are refused
    - after a `critic` `BLOCK` opens round 1, a fresh `code-reviewer` lane alone accepts round 1
    - after a red verification-opened correction, `blocking_roles` holds only the roles derived from that correction's own findings
  - **Run flags.** `--max-rounds 1` lets a final task reach round 2. `--primed` changes no outcome.
  - **`next_action`.** On a final run, `submit` names `review <t> --verification`.
- **Verify:** `dev/kein-dev check-execute-state --only final-acceptance,legacy-commands` exits 0, then the full `dev/kein-dev check-execute-state` exits 0.

### A3. Reconfirm by verification

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **Where:** in `state.py`, `reconfirm` and its argparse (`--lanes` no longer required; `task-id` and `--verification` help naming the final-only route), `legacy-commands`' `reconfirm` entry (D5), the default `next_action` of `amend` and `reconfirm`, `ACCEPTANCE_OPTIONAL`, the `accepted -> accepted` branch of `validate_transition`, and `validate_external_state`.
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
    - A red file moves `t` to `correcting`, with stderr `re-run failed: <command> (exit <n>)` and `next_action` `correct <t> at round <r+1>: re-run failed: <command>`.
    - On a `task` run the command is refused.
    - A hand checkpoint that moves only `input_sha256` is refused.
    - A hand reconfirm checkpoint whose appended entry drops a `latest_verification` command, or misses a `verification_path` entry with no skipped record, is refused.
    - A hand checkpoint whose entry carries the sealed fingerprint after HEAD moved is refused by `validate_external_state`.
  - **A closed role stays closed.** A task whose `code-reviewer` `BLOCK` was closed by a `code-reviewer` `PASS` at round 1 is amended, and a red `reconfirm --verification` opens round 2 with empty `blocking_roles`. A green `review <t> --verification` then accepts with no reviewer.
  - **Unchanged:**
    - `reconfirm --lanes` still confirms on a final run.
    - `amend`'s default names the verification route.
- **Verify:** `dev/kein-dev check-execute-state --only final-reconfirm,legacy-commands` exits 0.

### A4. Audit pass bound and slice lanes

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **Where:** `audit` and a `validate_state` invariant in `state.py`.
- **Behaviour:** D4.
- **Acceptance:** a new section `final-audit-bound` asserts:
  - With `--max-rounds 2`, the first blocked pass returns the run to `task` and the second blocks the run, with D4's `next_action`.
  - A hand checkpoint moving that run from `blocked` to `task` (lifecycle `active`) is refused with the invariant's message, while a `task` run with `--max-rounds 2` and two blocked `final_audit_history` entries, checkpointed `blocked` and then back to `task`, is admitted.
  - From that blocked run, `abort` succeeds, and its receipt carries `review: "final"`.
  - On a `task` run, both passes return the run to `task`.
  - Lanes `code-reviewer@claude:slice-a` and `code-reviewer@claude:slice-b` give two verdicts, and `close` accepts.
- **Verify:** `dev/kein-dev check-execute-state --only final-audit-bound` exits 0.

### A5. Hints, fsd routing, guard recovery and the catalogue (R1.9)

- **scope:** `plugin/skills/execute/SKILL.md`, `plugin/skills/fsd/SKILL.md`, `plugin/skills/fsd/scripts/state.py`, `plugin/skills/guide/references/user-skills.md`, `dev/libexec/check-fsd-state`, `dev/libexec/check-fsd-flow`
- **Where:**
  - the `argument-hint` lines of `plugin/skills/execute/SKILL.md` and `plugin/skills/fsd/SKILL.md`, which gain `[--review final|task]`
  - `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS`, which gains `"--review": {"execute": ("choice", ("final", "task"))}`
  - `_guard_action` in the same file, and its docstring, per D6
  - the fsd `Arguments:` line in `plugin/skills/guide/references/user-skills.md`
  - a case in `dev/libexec/check-fsd-state`, and a new section `flow-guard-restart-review` in `dev/libexec/check-fsd-flow`
- **Acceptance:**
  - In `dev/libexec/check-fsd-state`: `fsd --review task` reaches only the execute stage flags; `--review x` is refused at fsd `start`; toss is unchanged.
  - `flow-guard-restart-review` runs each readable-run recovery through `_run_recovery`:
    - a flow started with no `--review`, whose first execute run was started `--review task`: the printed start carries `--slug <s> --review task --kind plan`, and the replacement records `review: "task"`
    - a flow started `--flags=--review task`, whose first execute run was started `--review final`: the printed start carries `--review final`, and the replacement records `review: "final"`
    - a flow started with no `--review`, whose first run's state file has had its `review` key removed by the fixture: the printed start carries `--review task`, and the replacement records `review: "task"`
    - a flow started `--flags=--review task`, whose first run's state cannot be read when `_guard_action` is called directly from the fixture: the printed start carries `--review task`
    - a flow started with no `--review`, whose first run's state cannot be read when `_guard_action` is called directly: the printed start carries no `--review`
- **Verify:** `dev/kein-dev check-stage-flags`, `dev/kein-dev check-user-skills`, `dev/kein-dev check-fsd-state --only <new case>,scenario8d-guard-action-literal-recovery-text,guard-recovery-abort-runs-with-space-in-path` and `dev/kein-dev check-fsd-flow --only flow-guard-restart,flow-guard-restart-flags,flow-guard-restart-review` each exit 0. A failure in an existing section is fixed in `_guard_action`, never in the section.

### A6. Prose (R1.3, R1.6, R1.8, R1.10)

Load `/kein:standing-prompt` first.

- **scope:** `plugin/skills/execute/SKILL.md`, `plugin/skills/execute/references/review-contract.md`, `plugin/skills/execute/references/state-schema.md`, `plugin/skills/execute/references/lanes.md`, `plugin/skills/cancel/SKILL.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`, `README.md`, `README.ko.md`, `.agents/docs/skills/execute/open.md`
- **`plugin/skills/execute/SKILL.md`**
  - **The opening paragraph** (line 11) says independent review, correction and blind re-review per task belong to `--review task`, and that the default accepts each task on the lead's re-run and reviews the whole change in the final audit.
  - **Entry** names `--review`.
  - **Task Loop**, under `final` (the default):
    - The lead re-runs the verification path and accepts with `review <task-id> --verification <file>`. The exception is round 0 of its own task, where `review <task-id>` alone accepts.
    - A red re-run is recorded with the same command and opens a correction naming the failed commands.
    - No reviewer is the default. A reviewer is for a risky task (security, data migration, an interface other tasks build on), and its route also takes `--verification`.
    - Each reviewer role that returned `BLOCK` is closed only by an acceptance carrying a current `PASS` or `REVISE` from a reviewer of that role.
  - **Task Loop** under `task` is unchanged.
  - **Amendment** names the verification reconfirm.
  - **Finalization:**
    - The final audit meets the second-pair-of-eyes rule.
    - Nothing lands before it. "Lands" means pushed, or merged into a branch other than the run's own.
    - Mid-run commits of a final run stay unpushed until `close`.
    - A pass may split lanes by task slice.
    - On a final run, `close --waive-audit` waives the run's only review.
- **`plugin/skills/execute/references/review-contract.md`**
  - Reviewer Selection and Correction and Closure mark the rules that bind only under `task`, and add the blocking-role rule, which binds only under `final`, in D2's each-of wording, with D2's residual.
  - Revision Re-confirmation adds the verification route.
  - **Final Audit** adds:
    - The audited change is the diff from `worktree.baseline.head` to the audited tree.
    - The "lands" definition.
    - Slice lanes `<role>@<vendor>:<slice>`, with the same labels kept across passes.
    - The pass bound.
- **`plugin/skills/execute/references/state-schema.md`:** index lines; `review` as a run and receipt key; the three classes; the re-run rule on every accepting route with its exemption and its coverage rule, with `acceptance.skipped`; the frozen saved set; the red route's `next_action`; the blocking-role rule as "a current `PASS` or `REVISE` from a reviewer of every role in `blocking_roles`" and the carry-forward of `blocking_roles` (final only); `reconfirmed`; and the pass bound.
- **`plugin/skills/execute/references/lanes.md`:** the line-27 sentence about the review contract's fresh `kein:executor` verification after correction, and the line-66 sentence that a vendor Executor's work is reviewed by the round's reviewer lanes, each say that they hold under `--review task`, and that under `final` the lead's re-run accepts the task and a reviewer is optional.
- **`plugin/skills/cancel/SKILL.md`:** the `### execute` section says that on a run whose `review` is `final` the waiver waives the run's only review, and its step-5 report says so when the receipt carries `review: "final"`. Step 1's recovery for a final run blocked at the audit bound is `abort`: neither a checkpoint nor the waiver completes it.
- **Docs:** in `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`, the execute and fsd rows and sections, and the cancel section's complete mode, which says the same as the cancel skill. In `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`, the line-54 execute description, which says the same as SKILL.md's opening paragraph, and the execute and fsd flag paragraphs.
- **`README.md` and `README.ko.md`:** the correction claim (line 13) and the `execute` sentence (lines 67 and 69) say that per-task independent review and the fresh reviewer after a blocked round belong to `--review task`, and that the default reviews the whole change in the final audit.
- **`.agents/docs/skills/execute/open.md`, the 2026-12-10 item:**
  - Keep the evidence.
  - Record the ruling: default `final`, with `task` kept.
  - Reopen on comparing the two modes by final-audit findings per task, and by fix commits touching a run's files within a week of landing.
- **Acceptance:**
  - `rg -n -- '--max-rounds' plugin/skills/execute docs/en docs/ko` shows no sentence calling it a per-task cap without naming `task` mode.
  - `rg -n -- '--review' docs/en docs/ko` hits `reference/skills.md` and `guides/workflows.md` in both languages.
  - `rg -n -- '--review task' README.md README.ko.md` prints at least one line from each file, and `rg -n 'final audit' README.md` prints the line-13 claim.
  - `rg -n 'unpushed until' plugin/skills/execute/SKILL.md` prints a line.
  - `rg -n 'baseline' plugin/skills/execute/references/review-contract.md` prints a line.
  - Per site, scoped to execute's text, each of these prints only lines that name `--review task`:
    - `rg -n '^Execute is a lead-owned' plugin/skills/execute/SKILL.md` (the opening paragraph; it prints one line)
    - `rg -n 'blind reviewer|independent reviewer' docs/en/guides/workflows.md` and `rg -n '블라인드 리뷰어|독립된 리뷰어' docs/ko/guides/workflows.md` (line 54)
    - `sed -n '/^## execute$/,/^## findings$/p;/^## fsd$/,/^## generate-verify-skill$/p' docs/en/reference/skills.md | rg 'independent reviewer|blind'` and the same ranges of `docs/ko/reference/skills.md` piped to `rg '독립 리뷰어|블라인드'`
    - `rg -n 'newly spawned|task by task' README.md` and `rg -n '새로 띄운|태스크 단위' README.ko.md` (lines 13 and 67/69)
  - Unchanged: the diagnose, cleanroom and ralplan lines of both `reference/skills.md` files; the stage lists of `reference/skills.md` line 85 (en, ko) and of the `description` in execute's SKILL.md frontmatter, which name independent review without per-task timing and stay true under `final` through the final audit; and Task Loop steps 4–7, which keep their text as the `task`-mode loop.
  - `rg -n 'only review' plugin/skills/execute/SKILL.md plugin/skills/cancel/SKILL.md docs/en/reference/skills.md` prints a line from each file, and `rg -n '유일한 리뷰' docs/ko/reference/skills.md` prints a line.
  - `rg -n 'reviewed by the round' plugin/skills/execute/references/lanes.md` prints only lines that name `task`.
  - `rg -n 'both modes' plugin/skills/execute` prints nothing about the blocking-role rule.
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

The fsd checks start execute runs through the real `start`. Their call sites carry `--review task`, and their printed sites inherit it through `_guard_action` (D5, D6), with every existing assertion unchanged.

## Risks and rollback

- **fsd and paralplan users meet new `--max-rounds`/`--primed` semantics.** Mitigated by D1, the A6 docs and README, and the receipt's `review` key.
- **The `task` gate is weakened by accident.** Every relaxation and every new rule is keyed on `review == "final"`. Existing sections run pinned to `task`, and the only assertions that change are the D5 field sets. `final-acceptance` asserts that a `task` run still accepts a correction round with a fresh reviewer of a non-blocking role, and still admits a `reviewing -> reviewing` rewrite.
- **Pinning hides an interaction of `final` with older features.** The new sections drive `final` through acceptance, reconfirm, audit, `close`, `abort` and the fsd guard recovery. A defect elsewhere surfaces in the final audit's reading of the diff.
- **A final run stops at the audit bound with no completed receipt.** Only `abort` ends it (D4), so its accepted tasks get an aborted receipt, and an fsd flow needs a replacement execute run. Mitigated by the bound being opt-in through `--max-rounds` and named in D4's `next_action`.
- **A guard recovery silently changes mode.** D6 reads the replaced run's `review`; `flow-guard-restart-review` asserts each branch.
- **Rollback.**
  - A live `final` run can hold a reviewerless acceptance, `acceptance.reconfirmed` or a bounded `blocked` audit. Without A2–A4 such a state fails validation, and every later checkpoint, `abort` included, is refused. So A2–A4 are reverted only after every live run started `final` is closed or aborted.
  - Reverting A1 makes any state carrying `review` fail on the unknown key, so A1 is reverted last, once no run carrying the key is live. A5's `_guard_action` change is reverted with A1.

## Pre-mortem

- **S1: A final task is accepted on an Executor's report alone.** Caught by: `final-acceptance` (delegated without `--verification` on each route, a missing command, a missing `verification_path` entry, `lead_citations` at round 1, the hand-checkpoint cases including the `reviewing -> reviewing` rewrite) · Prevented by: D2's required re-run on every accepting route, the round-0-only exemption, the coverage rule, the frozen saved set, and the `validate_transition` re-run rule · Acts on: `review` reads the task's `round`, `lead_citations` and saved `latest_verification` from the state and refuses before writing; `validate_transition` holds a `reviewing` task's `latest_verification` equal to the predecessor's, and compares an accepting candidate's with the predecessor task's by `observed_at` and command set and with the task's `verification_path` · Residual: the state cannot tell who ran the commands, so a re-stamp proves only that `review` ran after `submit`, and a skipped record's reason is the lead's word.
- **S2: A reviewer role's `BLOCK` is closed without a reviewer of that role on a final run.** Caught by: `final-acceptance`'s one-blocking-role and two-blocking-role cases · Prevented by: D2's each-of blocking-role refusal in `review`, the matching `_validate_task` rule, and the `blocking_roles` union across corrections opened from any status but `accepted` · Acts on: the task's `blocking_roles`, each normalized with `_normalize_role`, against the normalized roles of the current `PASS`/`REVISE` reviewers; the refusal lists the roles left over · Residual: the state guards against an accidentally skipped review, not a deliberate bypass; a lead can move a filed report aside with `reopen-lane` and proceed, as under `task`. A `--lanes` file is written by the lead, so on that route the rule holds the record of a lane, not proof that it ran, as on every `--lanes` route today.
- **S3: The new default breaks an existing check, and the break is "fixed" by loosening an assertion.** Caught by: Final verification · Prevented by: D5, which admits a change only to text, a field set or a start call this plan changes by design and requires each changed assertion in the commit message, and D6, which carries the pin through every printed site · Acts on: the assertions in `dev/libexec/check-*` that pin field sets, help text and execute start calls · Residual: whether a change falls under D5 is read by the diff reviewer against the commit message.

## ADR

- **Decision:**
  - a run key `review: final|task`, default `final`, written on every new run, held across every transition and filled into receipts
  - a re-run of the task's verification on every accepting route, with a round-0 exemption for the lead's own work and a coverage rule over the submitted set and `verification_path`, enforced in `review` and in `validate_transition`, with the saved set frozen while the task is reviewed
  - a red re-run that is always recordable and names the failed commands in the correction's `next_action`
  - an each-of blocking-role rule and a carry-forward of `blocking_roles` from an unclosed `BLOCK`, both on final runs only
  - a verification reconfirm recorded in `reconfirmed` at its true fingerprint
  - a bound on blocked final-audit passes, left only by `abort`
  - a guard recovery that keeps the replaced run's mode
  - the audit waiver kept on final runs, documented as waiving the only review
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
  - An any-of blocking-role rule, as the `primed` precedent tests: one blocking role would close another role's `BLOCK`, and the union across rounds would let a later role close an earlier one.
  - Refusing `--lanes` on final runs: it removes the one route for a lead-recorded verdict, which the re-run rule already makes safe.
  - Omitting `review` from `task` runs: receipts would then not record the mode that R1.7 asks them to.
  - Requiring every hand-built receipt to write `review`: it changes every hand-receipt fixture, when `_autofill` derives the value from the predecessor exactly as it derives `revision`.
  - Rendering `--review` in `_guard_action` from `stage_flags` alone: a run started `--review task` inside a flow without the flag would be replaced in `final`.
  - Rendering it after `--worktree <w>`, beside the other flags: it breaks the `scenario8d` regex and the `flow-guard-restart-flags` substring. After the `--tasks` placeholder, `_run_recovery` would drop it.
  - Refusing the audit waiver on final runs: it removes the owner's exit from a run whose final audit no longer binds below the bound, and the receipt already records `review`.
  - Admitting the waiver at the audit bound: ruled out by the owner; abort is the only exit there.
  - Anchoring the re-run to the submitted set alone: it rests acceptance on the Executor's choice of commands, against the owner ruling.
  - D5 as a closed list of sites: a site missed at planning time leaves the implementer without a permitted change.
- **Why chosen:** each piece reuses an existing enforcement point and leaves `task` runs semantically unchanged.
- **Consequences:**
  - `--max-rounds` means different things by mode, and on a final run it can end the run only by `abort`.
  - Aborted receipts gain their first run option.
  - Existing checks exercise only `task`; `final` coverage lives in the four new execute sections and `flow-guard-restart-review`.
  - A waived final receipt records a run that no independent reader saw; the receipt's `review` and `audit_waiver` keys together say so.
- **Follow-ups:** the R1.10 comparison, and whether `review-census` should group runs by `review`.

## Open Questions

- None.
