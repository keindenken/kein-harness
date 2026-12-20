# Execute: worktree lanes

Status: Approved — architect and critic (round 4, primed, REVISE with no blocking finding), lead 2026-12-20

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-worktree-lanes.md`, sha256 `697944c335aff9cdfd18d8bb5f4d052e5dea5ab5dc3977f3ba4c2e469a9abf56`. R2.x cites its items.
- **Dependency:** `.agents/kein/plans/261217-review-final.md` (approved), which must land first. This plan uses these parts of it and does not restate them:
  - the `review` run key, `_review_mode`, and its copy into completed and aborted receipts (A1)
  - D2's accepting-call rules: the reviewerless `review <task-id>` route, the re-run by `--verification`, the coverage rule over every `verification_path` entry with skipped records, the frozen saved set, and the each-of blocking-role rule
  - the exemption predicate `_lead_produced_round(state, task)`, which D2 opens for a second exemption
  - D5's rule for changing an existing check assertion
  - its named residual: the state guards against a review skipped by accident, not against a lead bypassing it on purpose
- **Repository rules:** `AGENTS.md`.
  - Change the en and ko docs in the same commit.
  - Put checks under `dev/libexec/`.
  - Run `claude plugin validate plugin` without `--strict`.
  - Use conventional commits on `dev`.
  - Load `/kein:standing-prompt` before editing references.
- **Findings** in `/Users/kein/Documents/wiki/findings/`:
  - `261121-orca-pane-hibernation-ends-the-claude-process`:
    - Pane hibernation ends the Claude process.
    - Waking runs `claude --resume <id>` under a new handle.
    - Mail is kept and nudged in on wake.
    - No CLI verb wakes a pane. Close the pane and run `orca terminal create --command "claude --resume <id>"`.

## Scope and non-goals

In scope: R2.1–R2.7.

Out of scope:

- making `/kein:toss` model-invocable
- paralplan
- prompt-layer recognition of tossed sessions, which is `.agents/kein/plans/261217-prompt-layers-by-session.md`

Because `ocs toss` runs the same `toss.sh`, the children of this plan are marked by that plan as soon as both have landed, with no change on either side.

## Evidence

**`plugin/skills/toss/scripts/toss.sh`**

- It prints `mode/model/worktree/handle/prompt/document/report-to` lines. Without `ORCA_TERMINAL_HANDLE` the report line reads `report-to: none (this shell is not an Orca terminal)`, and the copied document carries no `report-to:` line.
- Under `-x`, `-l` appends `--lead` and `--flags` appends its value to the one-line prompt `/kein:execute <rel>`.
- `-x` passes a plan that no ralplan run names.
- A new worktree starts from the parent branch's last commit, and the document is copied to the same repository-relative path, which must match `[A-Za-z0-9._/-]`.
- It finds `state.py` relative to `$0`.
- If a step fails after `orca worktree create`, it exits 1 and leaves the worktree in place, named on stderr.

**`plugin/hooks/spawn-guard.py`**

- `_dispatches_in` refuses `ocs team`, `ocs ask` and `ocs cleanroom` (and their `ocs-*` forms) by token basename, for events carrying `agent_id`. That covers `sh -c` and `eval` too.
- Plain reads are allowed.
- `dev/libexec/check-spawn-guard` holds the cases.

**`plugin/skills/paralplan/scripts/state.py` `_toss`** is the precedent:

- refuse without `ORCA_TERMINAL_HANDLE`
- parse the `worktree:` and `handle:` lines
- record `{worktree, branch, base_commit, handle, tossed_at}`
- its merge check (through `_is_ancestor`) refuses a worktree still holding a nonterminal execute run, a missing branch, a branch whose tip is an ancestor of `base_commit` ("the run committed nothing"), and a tip that is not an ancestor of HEAD

**`plugin/libexec/lib/team-close.sh`:** `orca worktree rm` deletes the branch even when unmerged, so merge before removing.

**`plugin/skills/execute/scripts/state.py`**

- `start` sets `run_id` from the destination's parent directory name.
- `abort` builds its receipt from identity, `reason` and the copied run keys (`flow` today; `review` after the dependency), so every task record and the `input` are lost.
- `TASK_TRANSITIONS` gives `implementing` only `verifying` or `parked`.
- `delegated_because` follows the seal: `dispatch` writes it, and `dispatch`, `unpark` and `withdraw` pop it.
- `_scopes_collide` matches a path against a scope entry.
- `primed`, `max_rounds` and `executor` are frozen by the two `for key in (...)` loops of `validate_transition` and copied by `close`'s carry loop.
- `_failing_audit_rules` is the one source of the final-audit phase and verdict rules for both `validate_transition` and `close --waive-audit`.
- `validate_transition` is a pure function over two payloads. Live-tree checks sit in `_promote`'s `validate_external_state`.
- The `LEDGER_PREFIX` comment says `.agents/kein/runs/` is excluded from fingerprints in code, because a target project may not ignore it in git. This repository does ignore it.
- A run's reviewer reports live under `<run dir>/lane-reports/`, so `<run dir>/lanes/` is free. A read-only command `lanes` already exists.

**`dev/libexec/check-execute-state` `legacy-commands`:** `EXECUTE_HELP` must name every command, pins each usage line (`dispatch`'s ends `[--delegated-because REASON] [--next NEXT_ACTION] [state.json] task-id [task-id ...]`), and bounds the top-level index at 1,700 characters under `COLUMNS=80`. The index is 1,632 today, and the dependency's `review` row rewording adds about 16. Its comment records that the bound moved from 1,600 to 1,700 when `lanes` was added.

**`plugin/skills/execute/references/lanes.md`:** a delegated task's correction stays with an Executor, because a correction the lead writes into a delegated task carries no record.

**`plugin/skills/toss/references/tossed-run.md`:** a tossed run commits only if its project's instructions have the session commit. It says nothing about pushing.

**`plugin/libexec/ocs-state-dir`** runs `mkdir -p`, so calling it is not a read.

## Principles

1. Each new route is a command that refuses its misuse.
2. `reconcile` recovers every lane from disk, not from the transcript or the mail.
3. Nothing a child produces lands before the parent's final audit.
4. The text lives only in `lanes.md` (R2.7).

## Decisions

### D1. The child's audit marker (R2.4)

The marker is a plan line `final-audit: parent` above the first `## `. It stays inside the input's hash.

`start --kind plan` writes the fixed run key `audit_by: "parent"` only when both of these hold:

- the input carries a `report-to:` line whose value does not start with `none`
- the input path lies under `<run root>/<X>/lanes/`, where `<X>` is any run id other than the one being started

A path under the started run's own id is refused. This is the layout `toss.sh` produces, because it copies the parent's `<run root>/<parent id>/lanes/<task>.md` to the same relative path in the child.

The marker is refused anywhere else, and the message names what is missing.

On a run holding `audit_by`:

- `amend` refuses a change of marker presence.
- `audit --verification` opens the audit, and `audit --lanes` is refused, so the dependency's audit bound never binds such a run.
- `_failing_audit_rules` omits `final_audit_verdict`, so `close` skips only that rule, and `close --waive-audit` on a marked run in `final_audit` has nothing to waive.
- `dispatch --lane-plan` is refused, so lanes do not nest.
- `abort` copies `input.reference` into the aborted receipt as `input_reference`, so the parent can still identify the run.
- The default `next_action` of `audit --verification` says: "this run never pushes or merges its branch; the parent run merges it".

The child's per-task acceptance follows its own `review` key (R2.4), which D2 sets to the parent's.

### D2. Recording a lane (R2.2, R2.3)

1. `dispatch <task> --delegated-because <reason> --lane-plan <path>` seals the task and writes `worktree_lane: {plan, plan_sha256}`. It moves an existing `<run dir>/lanes/<task>.toss` or `.toss.part` aside to `.superseded-<k>`. Its default `next_action` is the toss command of step 2 with this run's mode filled in.
2. The lead runs `ocs toss <plan> -xl --name <name> --flags '--review <mode>' > <run dir>/lanes/<task>.toss.part && mv <run dir>/lanes/<task>.toss.part <run dir>/lanes/<task>.toss`, where `<mode>` is `_review_mode` of this run. A `.toss` file therefore exists only after a toss that exited 0.
3. `lane <task> --toss-output <file>` adds `{worktree, branch, base_commit, handle, tossed_at}`, once, on an `implementing` task.

The child runs in the parent's review mode, so one change is never judged under both modes.

`lane <task> --stopped --reason <text> [--discard]` adds `stopped: {at, reason, child_lifecycle, branch_tip}` on an `implementing` or `correcting` task, with `discard: true` when `--discard` is given. It is refused while the child is `active` or `unstarted`, read the way `reconcile` reads it. A stopped lane, parked or accepted, takes the command again only to add `--discard`; on an accepted task that is the one addition an `accepted -> accepted` checkpoint admits. A launched task without `stopped` cannot park, from `implementing` or from `correcting`.

**Removing a lane.** No `reconcile` action and no `lanes.md` step removes a lane's worktree or branch unless removal is safe: the branch passes D4's branch test, or holds no commit beyond `base_commit`, or `stopped.discard` is true. The child's state is first copied to `<run dir>/lanes/<task>.receipt.json`. A lane whose task is `parked` or `reviewing` keeps both.

`worktree_lane` follows the seal: `dispatch --lane-plan` writes it, and a re-dispatch, `unpark` and `withdraw` drop it. Every other checkpoint leaves it unchanged, apart from the two `lane` additions. `unpark` and `withdraw` of a launched lane are refused while its worktree or branch is present, unless the removal rule holds, and the refusal names the removal step. So a lane stays on record until its worktree is gone.

### D3. Location and name

- The lane plan is `<run dir>/lanes/<task>.md`. That path lies outside every fingerprint, and git may or may not ignore it in a target project.
- The worktree name is `<parent run id>-<task id>-<n>`, where `<n>` counts this task's `dispatch --lane-plan` calls (1 plus the `.toss` files moved aside), with characters outside `[A-Za-z0-9._-]` replaced by `-`. A failed re-toss therefore never names an earlier lane's worktree. `dispatch` puts the name in its toss command.

### D4. Acceptance of a lane task (R2.5)

A lane task is a delegated task, accepted under the dependency's rules for its run's mode, with two additions.

`_lead_produced_round(state, task)` is also true at round 0 for a task whose `worktree_lane` is launched and carries no `stopped`. The predicate stays pure, because `validate_transition` calls it. The rest is read live, as paralplan's merge check reads it:

- **The branch test:** the branch exists, its tip is not an ancestor of `base_commit`, and its tip is an ancestor of HEAD in the run's worktree.
- **The child test:** the child run (identified as `reconcile` identifies it, or the copied receipt once the worktree is gone) is `completed`. A copied receipt that is still nonterminal reads as `missing`.

A missing branch, an unreadable state or a git error reads as not merged.

- On a `final` run, `review` refuses the exempt route without `--verification` unless both tests hold. The refusal names the merge, for a branch with no commit beyond `base_commit` D6's commit step, and for an unfinished child its lifecycle. `validate_external_state` refuses, by the same tests, a checkpoint that newly accepts such a task with a `latest_verification` unchanged from the predecessor's.
- On every route and in both modes, `review` refuses to accept a launched, unstopped lane task whose branch test fails, naming the merge or `lane --stopped`, and `validate_external_state` refuses a checkpoint that newly accepts one. So no task is accepted with its child's work neither merged nor stopped.

A merge that needed conflict resolution is the lead writing into a delegated task, so it takes no exempt route: `lanes.md` makes it the one exception to "a delegated task's correction stays with an Executor" and requires `--verification`. Nothing in the state detects the resolution.

So the lead's `submit` after merging is the re-run on the merged tree, and the dependency's coverage rule binds that submitted set as on any exempt round. A stopped lane and every round > 0 of a merged one take the dependency's delegated-task rules, including the blocking-role rule.

Under `task`, acceptance is today's: one fresh independent reviewer reads the merged slice.

### D5. Abort with live lanes

`abort` prints each launched lane without `stopped.discard` as `{task_id, worktree, branch, handle}`, with its `stopped` fields when present, read from the saved state, on stderr. The aborted receipt carries them as an optional `lanes` list, so a cancelled parent leaves the children and their unmerged work findable.

### D6. What the parent commits for a child

When the child committed nothing:

- The lead stages only the task's scope paths in the child worktree (`git add -- <scope paths>`) and commits on the lane branch.
- `.agents/kein/runs/` is never staged.
- The lane plan tells the child the same.

`dispatch --lane-plan` prints a notice when `git check-ignore` does not ignore the run directory.

### D7. Changes to existing checks

The dependency's D5 rule applies. The assertions this plan changes by design are:

- `close`'s `receipt_optional` and the dependency's `review-mode` set assertions: `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL` gain `audit_by`, and `ABORTED_OPTIONAL` gains `lanes` and `input_reference`.
- `legacy-commands`: a new `lane` entry in `EXECUTE_HELP`, `dispatch`'s usage gaining `[--lane-plan PATH]` and its help string, and the index bound moving from 1,700 to 1,800, with its comment naming `lane` as the earlier move named `lanes`.

Each changed assertion is listed in its commit message.

## Interfaces

```text
ocs toss <the arguments of toss.sh>                                       # refused to a subagent by spawn-guard
ocs state execute dispatch [<state.json>] <task> --delegated-because <reason> --lane-plan <path>
ocs state execute lane     [<state.json>] <task> --toss-output <file>
ocs state execute lane     [<state.json>] <task> --stopped --reason <text> [--discard]

run key        audit_by: "parent"                    # fixed; carried into the completed receipt
task key       worktree_lane: {plan, plan_sha256}
                 + {worktree, branch, base_commit, handle, tossed_at}   # all or none
                 + {stopped: {at, reason, child_lifecycle, branch_tip, discard?}}
aborted        lanes: [{task_id, worktree, branch, handle, stopped?}]  # optional; every launched lane without stopped.discard
aborted        input_reference: <path>                                # only on a run holding audit_by
reconcile      lanes: [{task_id, worktree, handle, child_state, child_lifecycle, required_action}]   # only when a task holds worktree_lane; the top-level required_action is chosen as today
helper         _lead_produced_round(state, task)    # also true at round 0 of a launched, unstopped lane on a final run
```

## Stories

### B1. `ocs toss`, guarded from workers (R2.1)

- **scope:** `plugin/libexec/ocs-toss`, `plugin/hooks/spawn-guard.py`, `dev/libexec/check-toss`, `dev/libexec/check-spawn-guard`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`
- **Where:**
  - `plugin/libexec/ocs-toss` (new)
  - `plugin/hooks/spawn-guard.py` (`_dispatches_in` and its docstring)
  - a new section in `dev/libexec/check-toss`, and cases in `dev/libexec/check-spawn-guard`
  - a summary row and an `### ocs toss` section in both `reference/cli.md` files
- **Behaviour:**
  - `ocs-toss` has a first `#:` summary line and execs `sh "$KEIN_ROOT/skills/toss/scripts/toss.sh" "$@"`. Arguments, output and exit code pass through unchanged.
  - For `agent_id` events, the spawn guard refuses `ocs toss`, `ocs-toss`, and any token whose basename is `toss.sh`.
  - `plugin/skills/toss/SKILL.md` is unchanged.
- **Acceptance:**
  - A new `check-toss` section `ocs-toss`, under the stub orca:
    - `ocs toss <doc> -x` prints the same lines and exits 0, like `toss.sh` called directly.
    - `ocs toss --bogus` exits 2, like `toss.sh` called directly.
    - `ocs help` lists `toss`.
  - New `check-spawn-guard` cases:
    - refused with `agent_id`: `ocs toss x.md -x`, `sh -c 'ocs toss x.md -x'`, and `sh plugin/skills/toss/scripts/toss.sh x.md -x`
    - allowed without `agent_id`: `ocs toss x.md -x`
    - allowed for a worker: `cat plugin/libexec/ocs-toss`
- **Verify:** each of these exits 0:
  - `dev/kein-dev check-toss --only ocs-toss`
  - `dev/kein-dev check-spawn-guard`
  - `dev/kein-dev check-user-skills`

### B2. `audit_by` (D1)

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **Where:** in `state.py`:
  - `start`, `amend`, `audit`, `close` and `abort`
  - `_failing_audit_rules`
  - `NONTERMINAL_OPTIONAL`, `COMPLETED_OPTIONAL` and the receipt validator
  - the two freeze loops of `validate_transition` and `close`'s carry loop

  In `check-execute-state`, the new section and D7's field-set assertions.
- **Acceptance:** a new section `audit-by-parent`, on runs started `--review final`, asserts:
  - **Accepted.** A plan at `<run root>/P/lanes/t.md` with the marker and `report-to: h`, started as a run whose id is not `P`, gets `audit_by`.
  - **Refused at start:**
    - the same file started as run `P`
    - the marker without `report-to:`
    - the marker with a `report-to:` value starting with `none`
    - the marker outside a `lanes/` directory
  - **Close.**
    - `audit --verification` then `close` completes with an empty `final_audit`, and the receipt carries `audit_by` and `review: "final"`.
    - On the marked run in `final_audit`, `close --waive-audit <reason>` is refused with `nothing to waive`.
    - An unmarked run is refused with `FINAL_AUDIT_VERDICT_REFUSAL`.
    - `close` before the audit is refused with `FINAL_AUDIT_PHASE_REFUSAL`.
  - **Refused on a marked run:** `audit --lanes`, an `amend` dropping the marker, and a checkpoint dropping `audit_by`.
  - **Refused on an unmarked run:** a checkpoint adding `audit_by`, and a hand completed receipt carrying `audit_by` with an empty `final_audit`.
  - **`next_action`.** The default `next_action` after `audit --verification` contains `never pushes or merges`.
  - **Abort.** Aborting a marked run gives a receipt carrying `input_reference`; an unmarked run's receipt does not.
- **Verify:** `dev/kein-dev check-execute-state --only audit-by-parent,close,review-mode` exits 0. A failure outside D7's assertions is fixed in `state.py`.

### B3. The lane record, `lane`, `abort` and `reconcile` (D2, D4, D5)

- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **Where:** in `state.py`:
  - `dispatch` and its argparse, `unpark` and `withdraw`
  - a new `lane` command, with its argparse, help row, `TASK_ARITY` and `PER_RUN_COMMANDS` entries
  - `TASK_OPTIONAL` and `_validate_task`
  - the seal-follow and park branches of `validate_transition`
  - `ACCEPTED_TASK_OPTIONAL` and the receipt projections
  - `_lead_produced_round`, `review`'s exempt route, and `validate_external_state`
  - `abort` and `ABORTED_OPTIONAL`
  - `reconcile`

  In `check-execute-state`, the new section and D7's `legacy-commands` and `review-mode` assertions.
- **`dispatch --lane-plan` refuses** each of these, before writing:
  - a run that is not `executor: lead`
  - a run holding `audit_by`
  - more than one task
  - a missing `--delegated-because`
  - an unset or empty `ORCA_TERMINAL_HANDLE` (R2.6)
  - a plan outside `<run dir>/lanes/`
  - a plan whose path `toss.sh` refuses
  - a plan without the marker

  It also prints notices:
  - the uncommitted tracked paths, since the child starts from the last commit
  - the run directory, if git does not ignore it
- **`lane --toss-output`:**
  - It parses `worktree:`, `handle:` and `report-to:`, and refuses a `report-to:` value starting with `none`.
  - It reads `branch` with `git -C <worktree> branch --show-current`.
  - It sets `base_commit` to `git merge-base HEAD <branch>`.
  - It refuses a task that has no intent record or is already launched.
- **`lane --stopped`:** see D2. It reads `branch_tip` with `git rev-parse --verify <branch>`, `null` when the branch is gone. It is refused on a task that is not launched.
- **Validator:**
  - `worktree_lane` is valid only with `delegated_because` on a lead run, and follows the seal (D2).
  - The launch fields are all present or all absent.
  - Once a task is launched, a park from `implementing` or `correcting` is refused unless `stopped` is present, and the refusal names `lane --stopped`.
- **`reconcile`** adds one `lanes` entry per task with `worktree_lane`, each with its own `required_action`, and creates nothing on disk. The top-level `required_action` is chosen as today. The key is absent when no task holds a lane.
  - **The child run** is the state under `<worktree>/.agents/kein/runs/execute/*/state.json` whose `input.reference`, or `input_reference` on an aborted receipt, resolves to the lane plan's repository-relative path inside the worktree; among several, the latest `run_id`. With none, the lifecycle is `unstarted`.
  - `child_state` is that path. When the worktree is gone, it is `<run dir>/lanes/<task>.receipt.json` if that file exists, else `null`.
  - `child_lifecycle` is the child run's lifecycle, `missing`, `unstarted` (the worktree exists, with no matching run), or `unlaunched` (no launch fields yet).
  - When the child's `review` (absent reads `task`) differs from this run's mode, the entry's action starts by naming the mismatch.
  - Each entry's `required_action`, with every removal under D2's rule:
    - **`unlaunched`, a `.toss` with `worktree:` and `handle:`:** `lane <task> --toss-output <that file>`; do not toss again.
    - **`unlaunched`, a `.toss.part`, or a `.toss` lacking either line:** a failed toss. Remove the worktree D3 names when `git worktree list` shows it, delete the file, and toss again.
    - **`unlaunched`, no file:** the toss command `dispatch` named.
    - **`unstarted` or `active`:** check the child's handle, then wait (`lanes.md`).
    - **`active`, terminal gone, not resumed:** `ocs state execute abort <child state.json> --reason <text>`, then the aborted row.
    - **`unstarted`, terminal gone, not resumed, no commit beyond `base_commit`:** remove the worktree under the removal rule; the lane then reads `missing` and takes `lane <task> --stopped`.
    - **`completed`, task `implementing`, once the lane's report arrived or its handle is gone:** when `git diff --name-only <base_commit>...<branch>` holds a path that `_scopes_collide` matches with no scope entry, `lane <task> --stopped` and `park` naming those paths; otherwise the merge step.
    - **Task `reviewing`:** none; the worktree and branch stay.
    - **Task `parked`:** before `unpark`, keep the worktree and branch, merge what it committed, or record `lane <task> --stopped --discard` and remove the lane.
    - **`blocked`, `interrupted` or `aborted`, not stopped:** answer a blocked or interrupted child; or merge what it committed or decide to discard it, then `lane <task> --stopped` (with `--discard` for the latter).
    - **`missing`, not stopped:** `lane <task> --stopped`.
    - **Task accepted, worktree present:** when removal is safe, copy the receipt, `orca worktree rm`, delete the branch; otherwise name the branch and its unmerged tip, and say to merge it for the final audit or record `lane <task> --stopped --discard`.
    - **Stopped, task not parked or reviewing, worktree present:** when removal is safe, the same removal; otherwise name the branch and tip, and say to merge what it committed or record the discard.
- **Acceptance:** a new section `worktree-lane`, run without real Orca on runs started `--review final` unless a case names `task`, asserts:
  - every refusal above
  - the intent record, with `dispatch`'s default `next_action` containing `--flags '--review final'`; then `lane` from a fixture toss output, with the record carried on the receipt
  - park from `implementing` and from `correcting` is refused while launched, and allowed after `lane --stopped` once the fixture child is `aborted`
  - on that parked lane with an unmerged commit and its worktree present, `unpark` and `withdraw` are refused naming the removal step; `lane --stopped --discard` is taken, and after removal `unpark` drops `worktree_lane`; a second `dispatch --lane-plan` moves the old `.toss` aside and names a worktree ending `-2`
  - a fixture child `active` with no terminal: after `abort` of the child run, `lane --stopped --discard` is taken and park is allowed; a copied receipt still `active` reads as `missing`
  - a fixture child `unstarted` with no terminal and no commit beyond `base_commit`: reconcile names the removal; after it the lane reads `missing`, `lane --stopped` is taken and park is allowed
  - `lane --stopped` is refused while the fixture child is `active`, taken while it is `blocked`, and taken on a `correcting` task; `stopped.branch_tip` is the branch's tip
  - `reconcile` on a scratch git worktree fixture with two lanes, asserting each entry's `required_action` and an unchanged top-level `required_action`:
    - a completed child gives the merge action, and one whose branch changes a path outside the scope gives the stop-and-park action naming it; once parked, that lane gets no removal action
    - a reviewing lane gets no removal action
    - a stopped lane with an unmerged commit names the merge or the discard and no removal; with `discard` it gets the removal action
    - an aborted child with commits gets the merge option; an accepted, stopped task with an unmerged branch gets the merge-or-discard action and no removal, and after `lane <t> --stopped --discard` the removal action
    - an active child gives the handle check
    - a removed worktree gives `missing` and creates no directory, and a copied receipt is named as `child_state`
    - a committed completed state in the child worktree whose input is not the lane plan reads as `unstarted`
    - a child whose `review` is `task` under a final parent has the mismatch named
    - an unlaunched lane with a full `.toss` gives `lane --toss-output <file>`; an empty `.toss` or a `.toss.part` gives the failed-toss action naming this dispatch's D3 worktree, never the `-1` worktree of an earlier dispatch still present; no file gives the toss command
  - `start` on the path a stub `toss.sh -x` copy produces gets `audit_by`
  - a launched lane task at round 0, after `submit` of a set covering every `verification_path` entry; each `review --verification` waits past the submit's second:
    - with its branch merged, it accepts with `review <t>` alone and empty `reviewers`
    - with its branch not merged and the lane unstopped, `review <t>` alone and `review <t> --verification <green full set>` are each refused, naming the merge or `lane --stopped`; after `lane <t> --stopped`, `--verification` accepts
    - with a branch that has no commit beyond `base_commit`, `review <t>` alone is refused, naming D6's commit step
    - with its branch merged and a submitted set missing a `verification_path` entry, `review <t>` alone is refused, and `--verification` carrying that entry as a skipped record accepts
    - with its branch merged and the fixture child `blocked`, the lane not stopped, `review <t>` alone is refused, naming the lifecycle
    - once `stopped`, `review <t>` alone is refused and `--verification` accepts
    - a hand checkpoint accepting it with the submitted `latest_verification` unchanged is admitted with the branch merged and the child `completed`, and refused by `validate_external_state` with the branch unmerged or with the child `blocked`; a hand checkpoint accepting it unmerged and unstopped with a re-stamped verification is refused too
  - on a run started `--review task`, the same merged lane task refuses `review <t>` alone and accepts with a fresh independent reviewer by `--roles`
  - `abort` with a launched lane prints its worktree, branch and handle, and the aborted receipt carries `lanes` and `review`; a parked, stopped lane with an unmerged commit is listed with its `stopped` fields, and a lane with `stopped.discard` is not
- **Verify:** `dev/kein-dev check-execute-state --only worktree-lane,legacy-commands,review-mode` exits 0, then the full `dev/kein-dev check-execute-state` exits 0. A failure outside D7's assertions is fixed in `state.py`.

### B4. Prose (R2.3, R2.5–R2.7)

Load `/kein:standing-prompt` first.

- **scope:** `plugin/skills/execute/references/lanes.md`, `plugin/skills/execute/references/state-schema.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`, `plugin/skills/guide/references/user-skills.md`

**`plugin/skills/execute/references/lanes.md`** gets a section "A worktree lane" under "The lead as implementer". `SKILL.md` is unchanged. The section covers:

- **When to use one.** A slice whose concurrency outweighs a whole child run's cost. In-worktree `kein:executor` delegation stays the default.
- **The lane plan.** It lives at `<run dir>/lanes/<task>.md` and carries:
  - `final-audit: parent`
  - the scope, completion condition and verification path
  - the repository instructions
  - "commit only the scope paths, never `.agents/kein/runs/`, before `ocs report-back`; never push or merge this branch"

  Commit what the child must start from.
- **Launching:**
  1. `dispatch --lane-plan`.
  2. If `<run dir>/lanes/<task>.toss` already exists, run `lane --toss-output` on it instead of tossing again.
  3. Otherwise run the toss command `dispatch` names, which passes this run's `--review` to the child and writes `.toss` only on success, then `lane --toss-output`.
  4. End the turn: Orca delivers report-to mail only to an idle session.
- **If `ocs toss` fails:** take `reconcile`'s failed-toss action.
- **Waiting.**
  - Run `reconcile` at every start or resume of a run holding lanes, and on every nudge.
  - When it says `active` or `unstarted`, look for the child's handle with `orca terminal list --json`. If the terminal is gone, open one in the child worktree and resume the session with `claude --resume`; or abort the child's run with `ocs state execute abort <child state.json> --reason <text>`, salvage what it committed, and stop the lane. An `unstarted` child has no run to abort: when its branch holds no commit beyond `base_commit`, remove the worktree under the removal rule, and the lane, then `missing`, takes `lane --stopped`. A child that is alive but stuck shows nothing here; the owner reads its pane.
  - A hibernated parent gets the mail only when woken (finding 261121). Wake it by clicking the pane, or by closing it and running `orca terminal create --command "claude --resume <id>"`.
- **On a completed child,** once its report arrived or its handle is gone:
  1. If `git log <base_commit>..<branch>` is empty, stage the scope paths in the child worktree and commit them on the lane branch (D6).
  2. Take `reconcile`'s action: a branch with paths outside the scope is stopped and parked with those paths named.
  3. Merge, never while another task sits between `submit` and acceptance. If a merge moved HEAD under a reviewing task, run `git reset --merge ORIG_HEAD` before any other write, accept that task, then merge again.
  4. A conflict inside the scope is resolved by the lead, the one exception to the Executor rule for a delegated task's correction, and the task then accepts only with `--verification`. A conflict outside the scope gets `git merge --abort`, then `lane --stopped`, then `park` with the question.
  5. Run the task's whole verification path on the merged tree and `submit` it.
  6. Accept: under `final` with `review <task>`, adding `--verification` with a skipped record for an entry that cannot be run; under `task` with one fresh reviewer reading the merged slice. If the round goes to correction instead, run `lane --stopped` and correct as for any delegated task.
  7. Remove the lane under the removal rule: copy the child's receipt to `<run dir>/lanes/<task>.receipt.json`, run `orca worktree rm`, then `git branch -d` for any branch that remains. `orca worktree rm` refuses a tree with uncommitted tracked changes; those were never merged, so pass `--force` only once nothing in them is wanted.
- **On a blocked or aborted child.** Answer it; or merge what it committed, or record the discard with `lane --stopped --discard`. After `lane --stopped`, remove the lane under the removal rule, and either `park` or hand the rest to a native `kein:executor`. Acceptance then needs `--verification`.
- **The final audit.** The parent's final-audit package names each copied `<run dir>/lanes/<task>.receipt.json`, so the auditors see what each child carried.
- **Removal rule.** A lane's worktree and branch are removed only when the branch is merged, holds no commit beyond `base_commit`, or the stop recorded `--discard`, and only after the child's receipt is copied. A reviewing lane keeps both; a parked one is kept, merged or discarded before `unpark`, which refuses while it is present.
- **The child side.** A run holding `audit_by`:
  - opens the audit with `audit --verification`
  - closes without lanes; its final audit is the parent's, so a merge into the parent's run branch is not landing
  - commits only its scope paths, per its project's instructions
  - never pushes or merges its branch, whatever its project's instructions allow
  - reports back (`tossed-run.md`)
- **Abort.** Before aborting a run with live lanes, stop each child, removing it under the removal rule. The aborted receipt names every launched lane not discarded, with its stop record.

**Other files:**

- `plugin/skills/execute/references/state-schema.md`: one line saying that `lane`, `dispatch --lane-plan`, `worktree_lane`, `audit_by` and the aborted and reconciled `lanes` fields are described in `lanes.md`, whose section carries their shapes and the lane exemption with its merge test.
- `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`: one paragraph on worktree lanes in the execute section.
- `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`: the setup → lanes → merge flow, naming the hibernation wake.
- `plugin/skills/guide/references/user-skills.md`, toss entry: one sentence saying a run's lead reaches the same script as `ocs toss`, and that a subagent is refused. The Arguments line is unchanged.

**Acceptance.** Each of these holds:

- `rg -n 'final-audit: parent|worktree_lane|audit_by' plugin/skills/execute/references/lanes.md` hits each term, and `rg -n 'worktree_lane' plugin/skills/execute/references/state-schema.md` prints exactly one line.
- `rg -n 'never push' plugin/skills/execute/references/lanes.md` prints a line.
- `rg -n 'ocs toss' docs/en docs/ko` hits `reference/cli.md` and `guides/workflows.md` in both languages.
- `rg -n 'reconcile' plugin/skills/execute/references/lanes.md` finds the waiting rule.
- `rg -n -- '--review' plugin/skills/execute/references/lanes.md` finds the launch step.
- `rg -n 'final-audit package' plugin/skills/execute/references/lanes.md` prints a line naming `receipt.json`.
- `rg -n 'lane-plan|worktree lane' plugin/skills/execute/SKILL.md` prints nothing.

**Verify:** `claude plugin validate plugin` and `dev/kein-dev check-user-skills` each exit 0.

**Commit points:**

- B1 lands as `feat(ocs): ...`.
- B2–B4 land as `feat(execute): ...`.

## Final verification

Each of these exits 0:

```sh
dev/kein-dev check-execute-state
dev/kein-dev check-toss
dev/kein-dev check-spawn-guard
dev/kein-dev check-user-skills
dev/kein-dev check-fsd-state
dev/kein-dev check-fsd-flow
dev/kein-dev check-fsd-hooks
dev/kein-dev check-paralplan-state
dev/kein-dev check-ralplan-state
claude plugin validate plugin
```

## Risks and rollback

- **A worker launches a session.**
  - Mitigation: B1's guard.
  - Residual: a direct `orca agent launch`, as for `ocs team` today.
- **A child never reports.**
  - Mitigation: the `ORCA_TERMINAL_HANDLE` refusal, the `report-to: none` refusal, and `reconcile` reading from disk.
- **The parent hibernates.**
  - Mitigation: `reconcile` on every start, resume and nudge, plus the documented wake.
  - Residual: the flow pauses until the owner wakes the parent.
  - Mail a child sends to the old handle after the parent has already woken is unmeasured. `reconcile` bounds the damage to a stall.
- **A merge moves HEAD under another task's fingerprint.** Mitigation: the one-at-a-time rule. Otherwise the next `review` refuses with "scope moved after review", and `lanes.md` names `git reset --merge ORIG_HEAD` as the recovery.
- **A double launch after compaction or a failed toss.** Mitigation: `.toss` written only on exit 0 and moved aside on re-dispatch, and `reconcile`'s per-lane actions.
- **A lane's unmerged work is deleted.** Mitigation: D2's removal rule in every `reconcile` action and `lanes.md` step, and `stopped.branch_tip`. Residual: a lead that runs `orca worktree rm` by hand.
- **A child hangs.** Mitigation: the handle check and the abort of a dead child's run. Residual: a child alive but stuck reads `active`; the owner reads its pane.
- **The lead commits while the child still writes.** Mitigation: the child commits before `ocs report-back`, and the merge waits for the report or a gone handle. Residual: a child that reports and then keeps writing.
- **A child changes another task's files.** Mitigation: `reconcile` names a branch's out-of-scope paths before the merge. Residual: a lead that merges without reading it; the final audit reads the whole diff.
- **The parent sits in an fsd flow whose guard recovery replaces it.** The recovery aborts the parent, and D5 puts its live lanes on stderr and in the aborted receipt; the replacement run does not adopt them.
- **Rollback.** Reverting this plan's commits leaves the dependency intact. A state holding `worktree_lane` or `audit_by` then fails validation, so revert only when no such run is live.

## Pre-mortem

- **S1: A child lands unaudited work.** Caught by: `audit-by-parent` (the marker refusals; the `next_action` text) and B4's `never push` acceptance · Prevented by: `audit_by` written only by `start` from the lane-plan path and `report-to`, frozen afterwards, and the no-push rule in the lane plan and the child's `next_action` · Acts on: `start` reads the input header and path; `validate_transition`'s freeze loops compare `audit_by` across checkpoints · Residual: a child whose own project instructions push anyway; the text forbids it, but no hook blocks a push.
- **S2: A stopped or unmerged lane is accepted on an Executor's report.** Caught by: `worktree-lane`'s acceptance cases · Prevented by: D4's pure conditions on `_lead_produced_round` and its live merge test in `review` and `validate_external_state` · Acts on: the task's `round` and `worktree_lane` launch fields and `stopped`, read from the state; in the run's worktree, whether `worktree_lane.branch` exists and whether its tip is an ancestor of `worktree_lane.base_commit` and of HEAD; the child run's lifecycle, found by its input reference in the worktree or in the copied receipt · Residual: as in the dependency, the state guards against an accidental skip, not a lead that writes a toss output or merges by hand to take the exemption.
- **S3: A parent abort orphans running children.** Caught by: `worktree-lane`'s abort case · Prevented by: D5 · Acts on: `abort` reads launched `worktree_lane` records without `stopped.discard` from the saved state and writes them into the receipt and onto stderr · Residual: the children keep running until someone stops them.

## ADR

- **Decision:**
  - `ocs toss`, guarded from workers
  - a `final-audit: parent` marker, honoured only in a copied lane plan with a live `report-to:`
  - a `worktree_lane` record, written in two steps, with `lane --stopped`
  - the lane exemption on the dependency's predicate, with the merge read live outside it
  - the child launched in the parent's review mode
  - lanes recorded on abort
- **Drivers:**
  - recover every lane from disk
  - no gate skipped without a waiting parent or the lead's own re-run
  - no worker launches a session
- **Alternatives considered:**
  - a `start --audit-by-parent` flag, which is not tied to a lane plan
  - `abort` refusing while lanes live, which would trap `/kein:cancel` behind children it cannot stop
  - `dispatch` running `toss.sh` itself (Open Questions)
  - the merge test inside `_lead_produced_round`, which `validate_transition` calls as a pure function
  - folding `lane` into `dispatch` to avoid a new command and the help-index bound move: one command would then take three unrelated flag sets
- **Why chosen:** each piece follows paralplan's `_toss` or an existing enforcement point, and the ruling's own step "runs `ocs toss`" stays literal.
- **Consequences:**
  - Receipts gain `audit_by`, `worktree_lane` and an aborted `lanes` list.
  - A lane run requires an Orca pane.
  - The help-index bound moves to 1,800.
- **Follow-ups:** None.

## Open Questions

- **Should `dispatch --lane-plan` launch the child itself, paralplan-style?** That removes the window between launch and record. The two-step design follows R2.3 and covers the window with the intent record, the `.toss` file and `reconcile`. Non-blocking.
