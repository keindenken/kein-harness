# Execute: worktree lanes

Status: Draft — provisionally executable once `.agents/kein/plans/261217-review-final.md` has landed. No gate. One question remains open and does not block execution.

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-worktree-lanes.md`, sha256 `697944c335aff9cdfd18d8bb5f4d052e5dea5ab5dc3977f3ba4c2e469a9abf56`. R2.x cites its items.
- **Dependency:** `.agents/kein/plans/261217-review-final.md`, which must land first. This plan uses its interfaces and does not restate them:
  - the `review` run key and `_review_mode`
  - the reviewerless `review <task-id>` route
  - the exemption predicate `_lead_produced_round`
  - the `ABORTED_OPTIONAL` carry of run keys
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

- It prints `mode/model/worktree/handle/prompt/document/report-to` lines.
- `-x` passes a plan that no ralplan run names.
- A new worktree starts from the parent branch's last commit, and the document is copied to the same repository-relative path.
- It writes `report-to: $ORCA_TERMINAL_HANDLE`, or `none`.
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

**`plugin/libexec/lib/team-close.sh`:** `orca worktree rm` deletes the branch even when unmerged, so merge before removing.

**`plugin/skills/execute/scripts/state.py`**

- `start` sets `run_id` from the destination's parent directory name.
- `abort` builds its receipt from identity, `reason` and the carried run keys, so every task record is lost.
- `TASK_TRANSITIONS` gives `implementing` only `verifying` or `parked`.
- `delegated_because` follows the seal.
- The `LEDGER_PREFIX` comment says `.agents/kein/runs/` is excluded from fingerprints in code, because a target project may not ignore it in git. This repository does ignore it.

**`plugin/skills/toss/references/tossed-run.md`:** a tossed run commits only if its project's instructions have the session commit. It says nothing about pushing.

**`plugin/libexec/ocs-state-dir`** runs `mkdir -p`, so calling it is not a read.

## Principles

1. Each new route is a command that refuses its misuse.
2. `reconcile` recovers every lane from disk, not from the transcript or the mail.
3. Nothing a child produces lands before the parent's final audit.
4. The text lives only in `lanes.md` (R2.7).

## Decisions

### D1. The child's audit marker (R2.4)

The marker is a plan line `final-audit: parent` above the first `## `. It stays inside the plan's hash.

`start --kind plan` writes the fixed run key `audit_by: "parent"` only when both of these hold:

- the input carries a `report-to:` line that is not `none`
- the input path lies under `<run root>/<X>/lanes/`, where `<X>` is any run id other than the one being started

A path under the started run's own id is refused. This is the layout `toss.sh` produces, because it copies the parent's `<run root>/<parent id>/lanes/<task>.md` to the same relative path in the child.

The marker is refused anywhere else, and the message names what is missing.

On a run holding `audit_by`:

- `amend` refuses a change of marker presence.
- `audit --verification` opens the audit, and `audit --lanes` is refused.
- `close` skips only the `final_audit_verdict` rule.
- `dispatch --lane-plan` is refused, so lanes do not nest.
- The default `next_action` of `audit --verification` and of `close` says: "this run never pushes or merges its branch; the parent run merges it".

### D2. Recording a lane (R2.2, R2.3)

1. `dispatch <task> --delegated-because <reason> --lane-plan <path>` seals the task and writes `worktree_lane: {plan, plan_sha256}`.
2. The lead runs `ocs toss <plan> -xl --name <name> --flags '--review <this run's review mode>' > <run dir>/lanes/<task>.toss`.
3. `lane <task> --toss-output <file>` adds `{worktree, branch, base_commit, handle, tossed_at}`, once.

The child runs in the parent's review mode, so one change is never judged under both modes.

`lane <task> --stopped --reason <text>` adds `stopped: {at, reason, child_lifecycle}`. It is taken only when the child's lifecycle is `completed` or `aborted`, or its worktree is missing, read the way `reconcile` reads it. It is what unlocks `implementing -> parked`.

### D3. Location and name

- The lane plan is `<run dir>/lanes/<task>.md`. That path lies outside every fingerprint, and git may or may not ignore it in a target project.
- The worktree name is `<parent run id>-<task id>`, with characters outside `[A-Za-z0-9._-]` replaced by `-`.

### D4. Acceptance of a lane task

This extends the dependency's `_lead_produced_round`, so that it is also true at round 0 for a task whose `worktree_lane` has all of these:

- it is launched
- it carries no `stopped`
- its `branch` is an ancestor of HEAD (`git merge-base --is-ancestor`)

The lead's `submit` after merging is its re-run on the merged tree. A stopped lane, an unmerged branch, and every later round fall back to the dependency's `--verification` rule.

Under `task`, acceptance is today's: one fresh reviewer reads the merged slice.

### D5. Abort with live lanes

`abort` prints each launched, unstopped lane's `{task_id, worktree, branch, handle}` on stderr. The aborted receipt carries them as an optional `lanes` list, so a cancelled parent leaves the children findable.

### D6. What the parent commits for a child

When the child committed nothing:

- The lead stages only the task's scope paths in the child worktree (`git add -- <scope paths>`) and commits on the lane branch.
- `.agents/kein/runs/` is never staged.
- The lane plan tells the child the same.

`dispatch --lane-plan` prints a notice when `git check-ignore` does not ignore the run directory.

## Interfaces

```text
ocs toss <the arguments of toss.sh>                                       # refused to a subagent by spawn-guard
ocs state execute dispatch [<state.json>] <task> --delegated-because <reason> --lane-plan <path>
ocs state execute lane     [<state.json>] <task> --toss-output <file>
ocs state execute lane     [<state.json>] <task> --stopped --reason <text>

run key        audit_by: "parent"                    # fixed; carried into the completed receipt
task key       worktree_lane: {plan, plan_sha256}
                 + {worktree, branch, base_commit, handle, tossed_at}   # all or none
                 + {stopped: {at, reason, child_lifecycle}}
aborted        lanes: [{task_id, worktree, branch, handle}]           # optional
reconcile      lanes: [{task_id, worktree, handle, child_state, child_lifecycle}]   # only when a task holds worktree_lane
```

## Stories

### B1. `ocs toss`, guarded from workers (R2.1)

- **Where:**
  - `plugin/libexec/ocs-toss` (new)
  - `plugin/hooks/spawn-guard.py` (`_dispatches_in` and its docstring)
  - `dev/libexec/check-toss`
  - `dev/libexec/check-spawn-guard`
  - `docs/en/reference/cli.md` and `docs/ko/reference/cli.md` (a summary row and an `### ocs toss` section)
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

- **Where:** in `state.py`:
  - `start`, `amend`, `audit` and `close`
  - `_failing_audit_rules` or its caller
  - the receipt validator
  - the freeze and carry loops

  The new section goes in `check-execute-state`.
- **Acceptance:** a new section `audit-by-parent` asserts:
  - **Accepted.** A plan at `<run root>/P/lanes/t.md` with the marker and `report-to: h`, started as a run whose id is not `P`, gets `audit_by`.
  - **Refused at start:**
    - the same file started as run `P`
    - the marker without `report-to:`
    - the marker with `report-to: none`
    - the marker outside a `lanes/` directory
  - **Close.**
    - `audit --verification` then `close` completes with an empty `final_audit`, and the receipt carries `audit_by`.
    - An unmarked run is refused with `FINAL_AUDIT_VERDICT_REFUSAL`.
    - `close` before the audit is refused with `FINAL_AUDIT_PHASE_REFUSAL`.
  - **Refused on a marked run:**
    - `audit --lanes`
    - an `amend` dropping the marker
    - a checkpoint adding `audit_by`
  - **`next_action`.** The default `next_action` after `audit --verification` contains `never pushes or merges`.
- **Verify:** `dev/kein-dev check-execute-state --only audit-by-parent` exits 0.

### B3. The lane record, `lane`, `abort` and `reconcile` (D2, D4, D5)

- **Where:** in `state.py`:
  - `dispatch`
  - a new `lane` command, with its argparse and `--help` line
  - `TASK_OPTIONAL` and `_validate_task`
  - the seal-follow and park branches of `validate_transition`
  - `ACCEPTED_TASK_OPTIONAL` and the receipt projections
  - `_lead_produced_round`
  - `abort` and `ABORTED_OPTIONAL`
  - `reconcile`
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
  - It parses `worktree:`, `handle:` and `report-to:`, and refuses `report-to: none`.
  - It reads `branch` with `git -C <worktree> branch --show-current`.
  - It sets `base_commit` to `git merge-base HEAD <branch>`.
  - It refuses a task that is not `implementing`, has no intent record, or is already launched.
- **`lane --stopped`:** see D2. It is refused on a task that is not launched.
- **Validator:**
  - `worktree_lane` is valid only with `delegated_because` on a lead run.
  - The launch fields are all present or all absent.
  - Only the two `lane` additions change it while the task is `implementing`.
  - Once a task is launched, `implementing -> parked` is refused unless `stopped` is present, and the refusal names `lane --stopped`.
- **`reconcile`** adds one `lanes` entry per task with `worktree_lane`, and creates nothing on disk.
  - It reads `<worktree>/.agents/kein/runs/execute/*/state.json` directly. The copied `<parent id>/lanes/` directory there holds no `state.json`, so the newest match is the child's run.
  - `child_state` is that path. When the worktree is gone, it is `<run dir>/lanes/<task>.receipt.json` if that file exists, else `null`.
  - `child_lifecycle` is one of:
    - the child run's lifecycle
    - `missing`
    - `unstarted` (the worktree exists, with no run in it)
    - `unlaunched` (no launch fields yet)
  - `required_action`:
    - **`unlaunched` with `<run dir>/lanes/<task>.toss` present:** `lane <task> --toss-output <that file>`, and do not toss again.
    - **`completed`, with the task still `implementing`:** the merge step for that task.
    - **`aborted`:** `lane <task> --stopped`.
    - **`blocked`:** answer the child; or merge what it committed, then `orca worktree rm`, then `lane <task> --stopped`.
  - The key is absent when no task holds a lane.
- **Acceptance:** a new section `worktree-lane`, run without real Orca, asserts:
  - every refusal above
  - the intent record, then `lane` from a fixture toss output, with the record carried on the receipt
  - park is refused while launched, and allowed after `lane --stopped` once the fixture child is `aborted`
  - `lane --stopped` is refused while the fixture child is `blocked`
  - `reconcile` on a scratch git worktree fixture:
    - a completed child gives the merge action
    - an aborted child gives `--stopped`
    - a blocked child gives the answer, merge, rm and stop advice
    - a removed worktree gives `missing` and creates no directory
    - a copied receipt is named as `child_state`
    - an unlaunched lane with a `.toss` file gives `lane --toss-output <file>`
  - `start` on the path a stub `toss.sh -x` copy produces gets `audit_by`
  - on a final run, a launched lane task at round 0, with its branch merged:
    - after `submit`, it accepts with `review <t>` alone
    - with its branch not merged, the same is refused
    - once `stopped`, the same is refused without `--verification` and accepted with it
  - `abort` with a launched lane prints its worktree, branch and handle, and the aborted receipt carries `lanes`
- **Verify:** `dev/kein-dev check-execute-state --only worktree-lane` exits 0, then the full `dev/kein-dev check-execute-state` exits 0.

### B4. Prose (R2.3, R2.5–R2.7)

Load `/kein:standing-prompt` first.

**`plugin/skills/execute/references/lanes.md`** gets a section "A worktree lane" under "The lead as implementer". `SKILL.md` is unchanged. The section covers:

- **When to use one.** A slice whose concurrency outweighs a whole child run's cost. In-worktree `kein:executor` delegation stays the default.
- **The lane plan.** It lives at `<run dir>/lanes/<task>.md` and carries:
  - `final-audit: parent`
  - the scope, completion condition and verification path
  - the repository instructions
  - "commit only the scope paths, never `.agents/kein/runs/`; never push or merge this branch"

  Commit what the child must start from.
- **Launching:**
  1. `dispatch --lane-plan`.
  2. If `<run dir>/lanes/<task>.toss` already exists, run `lane --toss-output` on it instead of tossing again.
  3. Otherwise run `ocs toss … > <run dir>/lanes/<task>.toss`, then `lane --toss-output`.
  4. End the turn: Orca delivers report-to mail only to an idle session.
- **If `ocs toss` exits 1 after creating a worktree:**
  1. Remove the worktree it names with `orca worktree rm`.
  2. Delete the `.toss` file.
  3. Toss again.
- **Waiting.**
  - Run `reconcile` at every start or resume of a run holding lanes, and on every nudge.
  - A hibernated parent gets the mail only when woken (finding 261121). Wake it by clicking the pane, or by closing it and running `orca terminal create --command "claude --resume <id>"`.
- **On a completed child:**
  1. If `git log <base_commit>..<branch>` is empty, stage the scope paths in the child worktree and commit them on the lane branch.
  2. Merge.
  3. A conflict inside the scope is resolved in this round.
  4. A conflict outside the scope gets `git merge --abort`, then `lane --stopped`, then `park` with the question.
  5. Re-run the completion condition and run `submit`.
  6. Accept: under `final` with `review <task>`, under `task` with one fresh reviewer reading the merged slice.
  7. Merge the next lane only after this task is accepted, and never while another task sits between `submit` and acceptance.
  8. Copy the child's receipt to `<run dir>/lanes/<task>.receipt.json`.
  9. Run `orca worktree rm`, then `git branch -d` for any branch that remains.
- **On a blocked or aborted child.** Either answer it, or merge what it committed and then remove its worktree. Then run `lane --stopped`, and either `park` or continue the task here. Continuing needs `--verification` at acceptance.
- **The child side.** A run holding `audit_by`:
  - opens the audit with `audit --verification`
  - closes without lanes
  - commits only its scope paths, per its project's instructions
  - never pushes or merges its branch, whatever its project's instructions allow
  - reports back (`tossed-run.md`)
- **Abort.** Before aborting a run with live lanes, stop or remove each child. The aborted receipt names the ones left.

**Other files:**

- `plugin/skills/execute/references/state-schema.md`:
  - index lines for `dispatch --lane-plan`, `lane --toss-output` and `lane --stopped`
  - `worktree_lane` and `audit_by`
  - the aborted `lanes` field
  - `reconcile`'s `lanes` field
- `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`: one paragraph on worktree lanes in the execute section.
- `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`: the setup → lanes → merge flow, naming the hibernation wake.
- `plugin/skills/guide/references/user-skills.md`, toss entry: one sentence saying a run's lead reaches the same script as `ocs toss`, and that a subagent is refused. The Arguments line is unchanged.

**Acceptance.** Each of these holds:

- `rg -n 'final-audit: parent' plugin/skills/execute/references/lanes.md plugin/skills/execute/references/state-schema.md` hits both files.
- `rg -n 'never push' plugin/skills/execute/references/lanes.md` prints a line.
- `rg -n 'ocs toss' docs/en docs/ko` hits `reference/cli.md` and `guides/workflows.md` in both languages.
- `rg -n 'reconcile' plugin/skills/execute/references/lanes.md` finds the waiting rule.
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
dev/kein-dev check-paralplan-state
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
- **A merge moves HEAD under another task's fingerprint.**
  - Mitigation: the one-at-a-time rule.
  - Otherwise, the next `review` refuses with "scope moved after review".
- **A double launch after compaction.**
  - Mitigation: `reconcile`'s `unlaunched` action and the `.toss` file check in `lanes.md`.
- **Rollback.** Reverting this plan's commits leaves R1 intact. A state holding `worktree_lane` or `audit_by` then fails validation, so revert only when no such run is live.

## Pre-mortem

- **S1: A child lands unaudited work.** Caught by: `audit-by-parent` (the marker refusals; the `next_action` text) and B4's `never push` acceptance · Prevented by: `audit_by` written only by `start` from the lane-plan path and `report-to`, frozen afterwards, and the no-push rule in the lane plan and the child's `next_action` · Acts on: `start` reads the input header and path; `validate_transition` compares `audit_by` across checkpoints · Residual: a child whose own project instructions push anyway; the text forbids it, but no hook blocks a push.
- **S2: A stopped or unmerged lane is accepted on an Executor's report.** Caught by: `worktree-lane`'s acceptance cases · Prevented by: D4's conditions on `_lead_produced_round` · Acts on: the task's `worktree_lane.stopped`, `worktree_lane.handle` and `worktree_lane.branch`, with `git merge-base --is-ancestor <branch> HEAD` in the run's worktree · Residual: None.
- **S3: A parent abort orphans running children.** Caught by: `worktree-lane`'s abort case · Prevented by: D5 · Acts on: `abort` reads launched, unstopped `worktree_lane` records from the saved state and writes them into the receipt and onto stderr · Residual: the children keep running until someone stops them.

## ADR

- **Decision:**
  - `ocs toss`, guarded from workers
  - a `final-audit: parent` marker, honoured only in a copied lane plan with a live `report-to:`
  - a `worktree_lane` record, written in two steps, with `lane --stopped`
  - the lane exemption on the dependency's predicate
  - lanes recorded on abort
- **Drivers:**
  - recover every lane from disk
  - no gate skipped without a waiting parent or the lead's own re-run
  - no worker launches a session
- **Alternatives considered:**
  - a `start --audit-by-parent` flag, which is not tied to a lane plan
  - `abort` refusing while lanes live, which would trap `/kein:cancel` behind children it cannot stop
  - `dispatch` running `toss.sh` itself (Open Questions)
- **Why chosen:** each piece follows paralplan's `_toss` or an existing enforcement point, and the ruling's own step "runs `ocs toss`" stays literal.
- **Consequences:**
  - Receipts gain `audit_by`, `worktree_lane` and an aborted `lanes` list.
  - A lane run requires an Orca pane.
- **Follow-ups:** None.

## Open Questions

- **Should `dispatch --lane-plan` launch the child itself, paralplan-style?** That removes the window between launch and record. The two-step design follows R2.3 and covers the window with the intent record, the `.toss` file and `reconcile`. Non-blocking.
