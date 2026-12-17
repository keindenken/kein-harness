# Execute: `--review final` and worktree lanes

Status: Draft

## Source

- Requirements (owner rulings, fixed): `.agents/kein/requirements/261217-execute-review-final-and-worktree-lanes.md`, sha256 `a2252ab77bcee75b7b0f92c9f7653715cd30d16d043e18289ecb617a34308589` (the revision that adds R3). R1.x, R2.x and R3.x below cite its numbered items.
- Repository rules: `AGENTS.md` (docs en/ko in the same commit, checks under `dev/libexec/`, `claude plugin validate plugin` without `--strict`, conventional commits on `dev`). Edits to `SKILL.md`, references and prompts are made after loading `/kein:standing-prompt`, which the standing-prompt guard hook expects.
- Recorded findings this plan relies on, in the findings store (`/Users/kein/Documents/wiki/findings/`, read with `kein-findings:findings`):
  - `260926-sessionstart-hook-sees-orca-terminal-handle`: a SessionStart hook in an Orca pane inherits that pane's `ORCA_TERMINAL_HANDLE`.
  - `261121-orca-pane-hibernation-ends-the-claude-process`:
    - Orca pane hibernation, which the operator keeps on with a roughly 10-minute idle timeout, ends the Claude process.
    - On wake, Orca runs `claude --resume <id>`: a new process and a new terminal handle, with the same session id and name.
    - Orca mail sent to a sleeping pane is kept and nudged in on wake under the new handle.
    - No Orca CLI verb wakes a pane. Closing the pane and running `orca terminal create --command "claude --resume <id>"` resumes the session in a new pane.

## Scope and non-goals

In scope:

- R1: a `--review final|task` start flag, default `final`.
- R2: `ocs toss`, and a lead taking a task by tossing its slice to a child `execute --lead` run in a new worktree.
- R3: prompt layers by session kind:
  - `<role>.*.md` files in each layer directory
  - a frontmatter key map whose one key is `disable-in-toss`
  - recognition of a session that toss launched, as D9 defines it

The groups are separable:

- **Group A (R1)** lands alone.
- **Group B (R2)** depends on A only for the reviewerless acceptance route (B3 names it).
- **Group C (R3)** depends on neither A nor B, and neither of them depends on C.
- **Where B and C meet:** B's `ocs toss` runs the same `toss.sh` that C2 changes, so once both land, a worktree-lane child is recognised as tossed and skips `disable-in-toss` layers. That is intended, since such a child is a session toss launched. Whichever of B1 and C2 lands second needs no change for it.

Non-goals, from the requirements:

- what a final audit is, beyond R1.6
- making `/kein:toss` model-invocable
- paralplan
- moving the owner's own `~/.agents/kein/prompts/lead.md` sections into a `lead.main.md` (R3.5, a user file)

paralplan's tosses also go through `toss.sh`, so its children are recognised as tossed too; paralplan itself is not edited.

Also not here:

- a version bump (the `bump-version` skill does that at release)
- the `review-census` tool
- an eval case for the mode comparison (R1.10 records the metric instead)

## Evidence this plan rests on

Verified in the repository, cited so an implementer can re-read them.

**`plugin/skills/execute/scripts/state.py`**

- **Run options.**
  - `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL` hold `primed`, `max_rounds` and `executor`, and `_validate_run_options` checks their shapes.
  - `validate_transition` freezes them in two loops over `("primed", "max_rounds", "executor")`: one for live transitions, one for "Completion receipt must carry".
  - `close` copies them into the receipt.
  - `ABORTED_OPTIONAL` holds only `flow`, and `abort` copies only `flow` and writes no `input`, so an aborted receipt records no run option and no input reference.
- **Per-task acceptance.**
  - `_validate_task` refuses an acceptance without a fresh independent `PASS`/`REVISE` ("Accepted task requires a fresh independent PASS or REVISE").
  - `primed` relaxes `fresh` only for a role in `blocking_roles` at round > 0.
  - Reviewers stand at the acceptance fingerprint, or at another one only when `acceptance.fixed` records what changed. A `fixed` that changed nothing is refused.
- **`review`.**
  - It refuses with neither `--lanes` nor `--roles`.
  - Its `--verification` replaces the task's `latest_verification` on an accepting round, restamping every entry with its own `observed_at`.
  - It binds verdicts to the fingerprint `submit` recorded in `latest_verification[0]`.
  - At the `--max-rounds` bound it writes `blocked`.
- **Where `max_rounds` is read per task:** `submit`, `review`, `validate_transition` (`entering_correction`) and `validate_state` (a reviewing task at the bound).
- **Default `next_action` strings:**
  - `submit`: "await independent review of <task> round <r>"
  - `amend`: names the re-confirmation lane
  - `reconfirm`: "dispatch one fresh independent re-confirmation lane ..."

  `reconcile` returns `next_action` word for word when nothing drifted.
- **`reconfirm`.**
  - It takes only `--lanes`.
  - `validate_transition` admits `accepted -> accepted` with a changed acceptance only as `is_confirmation`: one appended fresh verdict, with round, fingerprint and `fixed` unchanged and `input_sha256` moved to the current hash.
  - Inside an accepted task, `_autofill` resolves `"auto"` to the sealed `scope_fingerprint`. A scope fingerprint includes HEAD, so after a commit or merge the sealed value no longer names the current tree.
- **Final audit.**
  - `audit --lanes` appends one verdict per role: `_check_review_lanes(one_per_role=True)` compares roles through `_normalize_role`.
  - `_role_base` strips an `@<vendor>[:suffix]` tail only for the `agents.json` membership check. So `code-reviewer@claude:slice-a` and `code-reviewer@claude:slice-b` are distinct roles for coherence and one known role for membership.
  - A blocked pass is appended to `final_audit_history` with `outcome: blocked`.
  - `close` refuses an empty `final_audit` through `_failing_audit_rules` (`final_audit_phase`, `final_audit_verdict`). `--waive-audit` is hook-locked to `/kein:cancel --complete`.
- **Lead dispatch.**
  - `dispatch` on an `executor: lead` run requires `--delegated-because`.
  - `delegated_because` and `lead_citations` follow the seal: set at `pending -> implementing`, dropped at unpark or withdraw, frozen otherwise.
  - `TASK_TRANSITIONS` gives `implementing` only `verifying` or `parked`, and `withdrawn` is reached only from `pending` or `parked`.
- **`reconcile` and fingerprints.**
  - `reconcile` returns `{valid, errors, input_matches, worktree_matches, required_action}`.
  - `worktree.baseline` holds the run's starting fingerprint, `head` included.
  - Untracked content under `.agents/kein/runs/` is outside every fingerprint, and `.gitignore` ignores `.agents/kein/runs/`.

**`plugin/skills/toss/scripts/toss.sh`**

- It prints `mode/model/worktree/handle/prompt/document/report-to` lines.
- `-x` passes a plan that no ralplan run names.
- The new worktree starts from the parent branch's last commit, and the document is copied to the same repository-relative path.
- It writes `report-to: $ORCA_TERMINAL_HANDLE`, or `none` when that variable is unset.
- It finds `state.py` relative to `$0`, so another script can exec it.
- `--name` defaults to the document's file name without `.md` and without a leading `YYMMDD-`.
- It reads `result.prompt.outcome` from `orca agent launch`, which implies the launch reports after the prompt was delivered. That is an inference; the C2 gate measures the ordering.

**`plugin/hooks/spawn-guard.py`**

- It refuses `ocs team`, `ocs ask` and `ocs cleanroom` (and `ocs-team`/`ocs-ask`/`ocs-cleanroom`) for an event carrying `agent_id`. The matcher is `_dispatches_in`, which compares each token's basename.
- It allows a plain read of those scripts.
- `DISPATCHING_SKILLS` already lists `toss`.
- `dev/libexec/check-spawn-guard` holds its refuse and allow cases.

**Elsewhere in the repository**

- `plugin/skills/paralplan/scripts/state.py` `_toss` is the precedent for:
  - refusing without `ORCA_TERMINAL_HANDLE`
  - running `toss.sh` and parsing its `worktree:`/`handle:` lines
  - reading the branch with `git branch --show-current`
  - recording `{worktree, branch, base_commit, handle, tossed_at}`
- `plugin/libexec/lib/team-close.sh`: `orca worktree rm` deletes the branch even when it is unmerged (measured 2026-09-19), so the merge comes before removal.
- `plugin/libexec/ocs-state-dir` runs `mkdir -p` on what it resolves, so it is not a read.
- `plugin/skills/execute/references/lanes.md`:
  - A codex worktree lane's worker cannot commit, so the lead commits in the lane's tree.
  - A lead-implemented task's correction is the lead's or a fresh native Executor's.
- `plugin/skills/toss/references/tossed-run.md`: a tossed run commits only "if the project's instructions have the session commit".
- `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS` routes the top-level `--primed` and `--max-rounds` to both ralplan and execute. `dev/libexec/check-stage-flags` holds every stage's `argument-hint` equal to that table.
- `dev/libexec/check-user-skills` holds the `Arguments:` line of each user-only skill in `plugin/skills/guide/references/user-skills.md` equal to its hint. fsd is user-only, and execute is not in that catalogue.
- `plugin/skills/ralplan/scripts/state.py` `ROUTING_KEYS = ("report-to", "fsd-flags", "toss-then")`: lines with these keys above the first `## ` are excluded from a plan's review hash, and any other header line is plan content.

**Prompt layers**

- `plugin/hooks/prompt-layers.py` is wired in `plugin/hooks/hooks.json` as `lead` on SessionStart and `worker` on SubagentStart.
  - It hands in the core `prompts/<role>.md`, then `~/.agents/kein/prompts/<role>.md`, then `<project>/.agents/kein/prompts/<role>.md`.
  - The project is `KEIN_STATE_ROOT`, then `CLAUDE_PROJECT_DIR`, then git from the hook input's `cwd`.
  - It acts only when `CLAUDE_CODE_ENTRYPOINT=cli`.
  - It skips an empty or missing layer, reports an unreadable one in `systemMessage`, and reads the user layer once when the project is the home directory.
  - It must run under `/usr/bin/python3` 3.9.
  - It reads no frontmatter and no `<role>.*.md`.
- `plugin/libexec/lib/agent-layers.sh` hands in the same two layers in POSIX sh for `ocs ask`/`ocs team` workers.
- `dev/libexec/check-prompt-layers` asserts that `agent-layers.sh` and the hook print identical worker layers.

**Outside the repository**

- `orca agent launch --help` (local Orca CLI, read 2026-12-17) has no flag that passes an environment variable to the launched agent. The handle comes back only in the launch result.
- The lead-layer rule "Nothing you decide reaches code without a second pair of eyes" lives in the user's own `~/.agents/kein/prompts/lead.md`, outside this repository. R1.8 is met by text in execute, and no file outside the repository changes.

## Principles

1. **The state machine enforces the route, and prose names it.** Each new path is a command that refuses its misuse, and a lead never writes the state by hand to take it. The new paths:
   - reviewerless acceptance
   - reconfirm by verification
   - the child's audit skip
   - the lane record and its stop
   - `ocs toss` from a worker, which the spawn guard refuses
2. **Legacy reads as `task`.** A state without the new keys behaves exactly as today, so every existing run and hand-built fixture keeps its meaning.
3. **A run that does not use a feature pays nothing for it.** The worktree-lane text lives only in `lanes.md`. New state keys appear only when used, except `review`, which every new run records (R1.7).
4. **Follow the precedent already in the file.** Examples:
   - run keys are fixed like `primed`
   - records follow the seal like `delegated_because`
   - toss recording follows paralplan's `_toss`
   - slice lanes use the existing `@<vendor>:<suffix>` role tail
   - a new dispatch route is refused to workers like `ocs team`
5. **The ledger states only what was observed.** A verification is stamped with the fingerprint of the tree it ran on, or it is not written there.

## Decision drivers

1. Comparability of the two modes (R1.7, R1.10): the mode is on every receipt, aborted included.
2. Safety of a run that skips gates. Three things hold:
   - A task is accepted only on verification the lead itself produced in that round.
   - A child skips its audit only with the marker and a waiting parent.
   - No worker can launch a session.
3. Recoverability across compaction, resume and pane hibernation: `reconcile` finds a tossed child (R2.2) from disk, not from the transcript or the mail.

## Mechanics decisions and the options weighed

These are decisions the requirements leave to the plan. None revisits a ruling.

- **D1. `--primed` and `--max-rounds` under `final` (R1.5).** No combination is refused at `start`.
  - `--primed` is recorded and does nothing under `final`:
    - per-task acceptance requires no fresh lane, so priming has nothing to relax
    - the final audit's later passes already receive the previous pass's findings
  - `--max-rounds <n>` bounds blocked final-audit passes. The n-th pass recorded `blocked` writes `lifecycle`/`phase` `blocked`.
  - Per-task rounds are unbounded under `final`.
  - Rejected: refusing `--primed` with `final`. fsd routes a top-level `--primed` to both stages, so under the new default `fsd --primed` would stop at execute's `start`.
- **D2. How a final-mode task is accepted.**
  - **The route.** `review <task-id>` with neither `--lanes` nor `--roles` is the reviewerless route. On a `task` run it is refused with the existing message.
  - **`--verification <file>`** is the lead's re-run, on the current tree, of the task's verification path. It is required, with one exemption:
    - The exemption covers round 0 of a task whose round-0 work the lead itself produced. That is a task carrying `lead_citations`, where the lead implemented it, or a launched `worktree_lane`, where the lead's `submit` is its re-run on the merged tree.
    - From round 1 on, the correction may be an Executor's (`lanes.md`), and the state cannot tell who wrote it, so `--verification` is required for every task. A lead that corrected its own task passes its re-run as the file.
  - **The command set.** The `--verification` file must name every command of the task's saved `latest_verification`, the set `submit` recorded. A file that drops one is refused, naming the missing commands.
  - **A red `--verification`** opens the correction round (`reviewing -> correcting`, round r+1, no findings) and exits 1. No other command takes a reviewing task back to correcting.
  - **An optional reviewer (R1.3).** The reviewerless route is refused while any lane has filed for the round. The lead names those roles with `--roles`, and their verdicts bind exactly as today, fingerprint rule included. On a `final` run, `review --roles` for a task outside the round-0 exemption also requires `--verification`, under the same command-set rule.
  - Rejected: a new `accept` command, which would duplicate `review`'s accepting checkpoint.
- **D3. Reconfirm under `final` (R1.4).** `reconfirm <task-id> --verification <file>` re-runs a waiting task's verification after `amend`.
  - It requires a `final` run and a task in `_unconfirmed_task_ids`, and the file must name every command of the task's `latest_verification`.
  - **When green,** it moves `acceptance.input_sha256` to the current hash and appends one entry to a new acceptance list, `reconfirmed`.
    - The entry carries the verification stamped with the task's scope fingerprint as computed at this checkpoint, which is the tree the commands ran on.
    - The checkpoint re-derives that fingerprint and refuses a mismatch.
    - `latest_verification`, reviewers, round, the acceptance fingerprint, `fixed` and findings stay unchanged, so nothing claims a run at a tree it did not see.
  - **When red,** the task goes `accepted -> correcting`.
  - `reconfirm --lanes` stays available on a `final` run.
  - Rejected: overwriting `latest_verification` stamped with the sealed fingerprint. After a commit or a merge the sealed fingerprint names a tree the re-run never saw.
- **D4. The child's "no final audit" marker (R2.4).** The marker is a plan line `final-audit: parent` above the first `## ` heading.
  - It is not a ralplan routing key, so it stays inside the plan's hash.
  - `start --kind plan` turns it into the fixed run key `audit_by: "parent"` only when both of these hold, and refuses the marker otherwise:
    - the input carries a `report-to:` line, so a session is waiting
    - the input path lies under `<run root>/<run id>/lanes/`, so it is a lane plan
  - `amend` refuses a change of marker presence.
  - The run opens the audit with `audit --verification`, which gives it the `final_audit` phase and a green final verification.
  - `audit --lanes` is refused, and `close` skips only the `final_audit_verdict` rule.
  - `dispatch --lane-plan` is refused on a run holding `audit_by`, so lanes do not nest under one parent audit.
  - Rejected: a `start --audit-by-parent` flag, which is not tied to the lane plan or to a waiting parent.
- **D5. Recording a worktree lane (R2.2, R2.3).** Two state commands around the lead's own `ocs toss`:
  1. `dispatch <task-id> --delegated-because <reason> --lane-plan <path>` seals the task and records the intent `worktree_lane: {plan, plan_sha256}` before anything launches.
  2. The lead runs `ocs toss <lane plan> -xl --name <worktree name> ... > <file>`.
  3. `lane <task-id> --toss-output <file>` parses the printed lines and adds `{worktree, branch, base_commit, handle, tossed_at}`.

  When a child cannot finish, `lane <task-id> --stopped --reason <text>` records `stopped: {at, reason, child_lifecycle}`. It is taken only once the child's run is terminal or its worktree is gone, read as `reconcile` reads it, and it is what lets the task be parked.

  The ruling's step "runs `ocs toss`" stays literal, and the intent record lets `reconcile` name a launch that was never recorded. The paralplan-style alternative is in Open Questions: `dispatch` runs `toss.sh` itself.
- **D6. Lane plan location and worktree name.**
  - The lane plan lives at `<run dir>/lanes/<task-id>.md`. That location is ignored by git and outside every fingerprint, and `toss.sh` copies it to the same relative path in the child.
  - The worktree name is `<parent run id>-<task-id>`, with characters outside `[A-Za-z0-9._-]` replaced by `-`. It is passed as `--name`, so lanes of different runs never collide and branch names say which run they belong to.
- **D7. One reader implementation for R3.4.**
  - The layer logic lives in one module, `plugin/libexec/lib/layers.py`: file discovery and order, frontmatter parsing and stripping, the key registry, and the toss recognition.
  - The hook imports it by path, as execute imports `lib/flow.py`.
  - `agent-layers.sh` keeps its function name and calls `python3 "$KEIN_ROOT/libexec/lib/layers.py" <role> --vendor`.
  - The module stays 3.9-compatible.
  - Rejected: a second parser in POSIX sh kept equal by a check. A grammar implemented twice is the drift R3.4 forbids.
- **D8. Layer discovery, frontmatter and registry (R3.1, R3.2).**
  - **Order.** In each directory (the user's, then the project's), `<role>.md` comes first, then every `<role>.*.md` sorted by name in byte order. A name means nothing to the harness.
  - **Frontmatter.**
    - A first line of exactly `---` opens a block. A file whose first line is anything else has no block and is handed in whole, as today.
    - An open block must close at a later line of exactly `---`. Each line between is `key: value`.
    - A closed block, and one newline after it, is removed before the text is handed in.
  - **Registry.** `KNOWN_KEYS = {"disable-in-toss": bool}`, where a bool is `true` or `false` in any case. Each of the following skips that file alone and adds one notice naming the file and the cause:
    - an open block with no closing line
    - a line that is not `key: value`
    - an unknown key
    - a value outside the key's type

    The hook puts notices in `systemMessage`, and `ocs` prints them on stderr as `ocs: ...`, the existing route for an unreadable layer.
- **D9. Recognising a tossed session (R3.3, R3.4).** One handle-keyed marker cannot do it alone:
  - The launch returns the handle only after the prompt is delivered, so the first SessionStart can run before `toss.sh` could write a marker keyed by that handle.
  - Pane hibernation gives the resumed session a new handle (finding 261121).
  - `/clear` gives it a new session id.

  So recognition reads three records in `<project root>/.agents/kein/runs/toss/`, with the project root resolved the hook's way. That directory is ignored by git and outside every fingerprint.
  - **Pending claim.** Before the launch, `toss.sh` writes `pending-<nonce>` into the launched session's checkout. That is the new worktree, or the repository itself under `--here`, `--in` and `--then`. The claim holds `{from: <the caller's ORCA_TERMINAL_HANDLE or "">, at}`. `toss.sh` removes it if the launch fails.
  - **Handle marker.** After a launch that returned a handle matching `[A-Za-z0-9_-]+`, `toss.sh` writes `<handle>` into the same directory. A write failure is a notice and never fails the toss.
  - **Session alias.** `session-<session_id>`, written by the hook.
  - **The lead hook (SessionStart) counts the session as tossed** when any of these holds:
    1. `session-<session_id>` exists, with `session_id` taken from the hook input.
    2. A marker named by its `ORCA_TERMINAL_HANDLE` exists.
    3. `source` is `startup`, and a pending claim exists that is younger than the claim window and whose `from` is not this session's handle. The hook takes it by renaming it to `<handle>`.

    Whenever it counts the session as tossed, it writes both `session-<session_id>` and `<handle>` when they are missing. So:
    - `/clear` and compaction (same handle) are recognised by the handle
    - a hibernation wake (`claude --resume`, new handle, same session id) is recognised by the alias, which then marks the new handle
  - **The worker hook (SubagentStart)** checks only the alias and the handle and never takes a claim. A subagent belongs to its session.
  - **The claim window** is 120 seconds unless the C2 gate's trials show a slower start (C2 sets it).
  - **An `ocs ask`/`ocs team` vendor worker** (`--vendor`) is never counted as tossed. Per R3.4, the session that launched it is not relevant.
  - **Bounds.**
    - In a new worktree no other session can take a claim.
    - Under `--here`/`--in`/`--then`, the caller's own pane is excluded by `from`. The remaining residual: another session that starts fresh in that checkout, from a different pane, inside the window, takes the claim.
  - Rejected: the handle marker alone. Its first SessionStart is uncovered, and it is lost on every hibernation wake. That fails silently, and the tossed session gets the owner-facing layers again.

## Interfaces fixed by this plan

```text
ocs state execute start ... [--review final|task]                                  # default final; writes run key `review`
ocs state execute review   [<state.json>] <task-id> [--verification <file>] [--next <text>]   # final run, no lanes: D2
ocs state execute reconfirm [<state.json>] <task-id> --verification <file> [--next <text>]     # final run: D3
ocs state execute dispatch [<state.json>] <task-id> --delegated-because <reason> --lane-plan <path>   # D5 step 1
ocs state execute lane     [<state.json>] <task-id> --toss-output <file>                       # D5 step 3
ocs state execute lane     [<state.json>] <task-id> --stopped --reason <text>                  # D5, child cannot finish
ocs toss <the arguments of toss.sh>                                                # R2.1; refused to a subagent by spawn-guard
```

State shapes. All are optional keys, and absence is legacy:

```text
run key      review:   "final" | "task"     # absent = "task"; written by every new `start`; fixed; carried into completed AND aborted receipts
run key      audit_by: "parent"             # only from the marker + report-to + lane-plan path; fixed; carried into the completed receipt
acceptance   reconfirmed: [{at, input_sha256, verification: [<verification>]}]   # final-mode reconfirm; grows by one per reconfirm
task key     worktree_lane: {plan, plan_sha256}                                      # after dispatch --lane-plan
                          + {worktree, branch, base_commit, handle, tossed_at}       # added once by `lane --toss-output`, all or none
                          + {stopped: {at, reason, child_lifecycle}}                 # added once by `lane --stopped`
accepted-task summary     worktree_lane (as on the task)
reconcile output          lanes: [{task_id, worktree, handle, child_state, child_lifecycle}]   # present only when a task holds worktree_lane
```

Prompt layers (Group C):

```text
layer files     <dir>/<role>.md, then <dir>/<role>.*.md by name; <dir> = ~/.agents/kein/prompts, then <project>/.agents/kein/prompts
frontmatter     first line `---` opens; a later `---` closes (else malformed); `key: value` lines; KNOWN_KEYS = {"disable-in-toss": bool}
toss records    <project root>/.agents/kein/runs/toss/{pending-<nonce>, <handle>, session-<session_id>}
python3 plugin/libexec/lib/layers.py <role> [--vendor]   # prints the layers as the hook appends them; notices on stderr; --vendor = never tossed
```

## Group A: R1, `--review final|task`

### A1. The `review` run key, its start flag and its receipts

- **Where:** `plugin/skills/execute/scripts/state.py` and `dev/libexec/check-execute-state`. In state.py:
  - `start` and its argparse
  - `abort` and `close`
  - `_validate_run_options`
  - `NONTERMINAL_OPTIONAL`, `COMPLETED_OPTIONAL` and `ABORTED_OPTIONAL`
  - both freeze loops in `validate_transition`
- **Behaviour:**
  - `start --review final|task` writes `review` on every new run, defaulting to `final`, and refuses any other value.
  - `_validate_run_options` refuses any other value, and a transition cannot change the key.
  - `close` and `abort` copy it into their receipts, and `validate_state` accepts it on both receipt kinds.
  - A state without the key reads as `task` everywhere, through one helper (`_review_mode(state)`).
- **Acceptance:** a new section `review-mode` asserts each of the following:
  - default `start` gives `"review": "final"`
  - `--review task` gives `"task"`
  - `--review other` is refused non-zero, with no run directory created
  - a checkpoint changing the key is refused with `Transition cannot change review`
  - the completed receipt and the aborted receipt each carry it
  - a hand-built state without it validates and is treated as `task`: a reviewerless acceptance is refused on it
- **Verify:** `dev/kein-dev check-execute-state --only review-mode` exits 0, and `--list` names the section. On failure, fix state.py, never the assertion.

### A2. Per-task acceptance under `final`

- **Where:** `check-execute-state`, and in `state.py`:
  - `_validate_task`
  - `validate_state`'s per-task `max_rounds` invariant
  - `validate_transition`'s `entering_correction` bound
  - `submit`'s last-round clearing and its default `next_action`
  - `review`
- **Behaviour:**
  - **Validator.** `_validate_task` receives the run's mode, threaded like `primed`. Under `final`:
    - The "fresh independent PASS or REVISE" requirement is skipped.
    - When reviewers are present, every other rule holds exactly as today: the fingerprint rule (at the acceptance fingerprint, or elsewhere only with `fixed`), no retained `BLOCK`, coherence, one shared fingerprint, independence, and one verdict per role at a first acceptance.
    - An empty `reviewers` list with a non-empty `fixed` is refused.
  - **Per-task bound.** The per-task `max_rounds` checks in `validate_state`, `validate_transition`, `submit` and `review` apply only to `task` runs. Under `final`, `primed` changes nothing per task (D1).
  - **`review`** gains D2: the reviewerless route, the round-0 exemption, the command-set rule, a red re-run opening correction, and `--roles` requiring `--verification` outside the exemption.
  - **`submit`'s default `next_action` under `final`:**
    - inside the round-0 exemption: `review <task> to accept on your own verification`
    - otherwise: `re-run the verification path and accept with review <task> --verification <file>`
    - under `task`: unchanged
  - `task` runs keep today's behaviour byte for byte.
- **Existing checks.** Sections built through `start` that test per-task review semantics get `start` pinned to `--review task`, with no assertion weakened. They include:
  - `primed-acceptance`
  - `max-rounds`
  - `review-routes`
  - `review-input`
  - `revision-confirmation`

  A section that fails for any other reason is a defect in this step.
- **Acceptance:** a new section `final-acceptance` asserts:
  - **Delegated tasks.**
    - A delegated task at round 0 accepts with `review <t> --verification <green, full command set>` and an empty `reviewers`.
    - The same without `--verification` is refused.
    - With a file missing one of the submitted commands, it is refused and the missing command is named.
  - **The round-0 exemption.**
    - A `lead_citations` task at round 0 accepts with `review <t>` alone.
    - The same task at round 1, after a correction round, is refused without `--verification` and accepted with it.
  - **Optional reviewers.**
    - A filed report makes the reviewerless route refuse. `--roles` then accepts, with `--verification` required for a delegated task.
    - An optional reviewer's `BLOCK` opens correction.
    - An optional reviewer's verdict at fingerprint F1, with acceptance at F2 and no `fixed`, is refused.
  - **Correction.** A red `--verification` puts the task in `correcting` at round r+1 and exits 1.
  - **Task runs.** The reviewerless route is refused, and so is a hand checkpoint accepting with an empty `reviewers`.
  - **Flags under `final`.**
    - A run started with `--max-rounds 1` lets a task open round 1 and round 2.
    - A run started with `--primed` starts and accepts the same way as without it.
  - **`next_action`.** On a final run, `submit`'s default `next_action` names `review <t> --verification`, and not "independent review".
- **Verify:** `dev/kein-dev check-execute-state --only final-acceptance` exits 0. Then one full `dev/kein-dev check-execute-state` exits 0. A red section that predates this plan and was not pinned is a regression: stop and fix it.

### A3. Reconfirm by verification under `final`

- **Where:** `check-execute-state`, and in `state.py`:
  - `reconfirm` and its argparse
  - the default `next_action` of `amend` and `reconfirm`
  - `ACCEPTANCE_OPTIONAL`
  - the `accepted -> accepted` branch of `validate_transition`
- **Behaviour:** D3.
  - **The new confirmation shape.** `validate_transition` admits it only on a `final` run:
    - `reconfirmed` grows by exactly one entry, whose `input_sha256` is the run's current hash
    - every verification in that entry is green, at the acceptance round, with an `observed_at` no earlier than the latest amendment's `at`
    - its fingerprint equals the task's scope fingerprint re-derived at this checkpoint
    - `acceptance.input_sha256` moves from a different value to the current hash
    - nothing else on the task changes
  - **Lanes.** The existing `is_confirmation` shape requires `reconfirmed` unchanged.
  - **Command form.** `reconfirm` takes `--lanes` or `<task-id> --verification`, never both. With `--verification` it refuses a `task` run, a task that is not waiting, and a file missing a command of the task's `latest_verification`.
  - **Defaults under `final`.** `amend` and `reconfirm` name `reconfirm <task> --verification <file>` for the waiting tasks. Under `task` they are unchanged.
- **Acceptance:** a new section `final-reconfirm` asserts:
  - **Confirming after `amend`.** With a commit made after acceptance, `reconfirm <t> --verification <green>`:
    - moves the hash
    - appends one `reconfirmed` entry stamped with the current scope fingerprint, which differs from the sealed one
    - leaves `latest_verification` byte-identical
    - after it, `close` no longer lists `t` as unconfirmed
  - A red file moves `t` to `correcting`.
  - On a `task` run it is refused.
  - **Hand checkpoints that are refused:**
    - one that moves only `input_sha256`
    - one whose `reconfirmed` entry carries the sealed fingerprint after HEAD moved
  - `reconfirm --lanes` still confirms on a final run.
  - On a final run, `amend`'s default `next_action` names `reconfirm <t> --verification`.
- **Verify:** `dev/kein-dev check-execute-state --only final-reconfirm` exits 0.

### A4. The final audit under `final`: the pass bound and slice lanes

- **Where:** `check-execute-state`, and in `state.py` `audit`, plus a `validate_state` invariant mirroring the per-task one.
- **Behaviour:**
  - **The pass bound.** On a `final` run with `max_rounds = n`, consider a pass that `audit --lanes` records `blocked`. When it brings the count of `blocked` entries in `final_audit_history` to n, the command writes `lifecycle` and `phase` `blocked`, exits 1, and names the bound.
  - **The invariant.** `validate_state` refuses such a run in any phase but `blocked`/`interrupted`. A run that needs more passes is aborted and restarted, as with tasks.
  - **Slice lanes (R1.6)** need no code. Lanes recorded as `<role>@<vendor>:<slice>` are distinct for coherence.
- **Acceptance:** a new section `final-audit-bound` asserts:
  - With `--max-rounds 2`, the first blocked pass returns the run to `task`, and the second blocks the run.
  - On a `task` run, the same two passes both return the run to `task`.
  - One `audit --lanes` with `code-reviewer@claude:slice-a` and `code-reviewer@claude:slice-b` records two verdicts, and `close` accepts their coherent findings.
- **Verify:** `dev/kein-dev check-execute-state --only final-audit-bound` exits 0.

### A5. Hints, fsd routing and the catalogue

- **Where:**
  - the `argument-hint` in `plugin/skills/execute/SKILL.md` and in `plugin/skills/fsd/SKILL.md`, each of which gains `[--review final|task]`
  - `plugin/skills/fsd/scripts/state.py` `STAGE_FLAGS`, which gains `"--review": {"execute": ("choice", ("final", "task"))}`
  - the fsd `Arguments:` line in `plugin/skills/guide/references/user-skills.md`
  - `dev/libexec/check-fsd-state`
- **Behaviour:**
  - `fsd --review task` reaches execute's invocation as `--review task`.
  - fsd refuses any other value.
  - ralplan takes no such flag.
  - toss needs no change, since flags after `-x` already pass through.
- **Acceptance:**
  - `check-stage-flags` and `check-user-skills` pass on the new hints.
  - A `check-fsd-state` case asserts that `--review task` lands only in the execute stage flags and that `--review x` is refused at `start`.
- **Verify:** these each exit 0:
  - `dev/kein-dev check-stage-flags`
  - `dev/kein-dev check-user-skills`
  - `dev/kein-dev check-fsd-state --only <the new case>`

### A6. Prose for R1

Load `/kein:standing-prompt` first.

- **Where and what:**
  - **`plugin/skills/execute/SKILL.md`:**
    - **Entry step 4** names `--review`.
    - **Task Loop steps 4–7** split by mode:
      - Under `final` (the default), the lead re-runs the verification path and accepts with `review <task-id> --verification <file>`. The exception is round 0 of its own task or of a merged worktree lane, where `review <task-id>` alone accepts.
      - There is no reviewer by default. A reviewer is dispatched only for a risky task (security, data migration, an interface other tasks build on), and its verdict binds as under `task`.
      - Under `task`, today's steps apply unchanged.
    - **Amendment** names `reconfirm <task-id> --verification` for `final`.
    - **Finalization:**
      - the final audit is what meets the second-pair-of-eyes rule (R1.8)
      - nothing lands before it, where "lands" means pushed, or merged into a branch other than the run's own; a lane child's branch merged into its parent run's branch does not land, because the parent's audit reads it
      - on a `final` run, mid-run commits stay unpushed until `close`
      - a pass may split lanes by task slice
  - **`plugin/skills/execute/references/review-contract.md`:**
    - **Reviewer Selection** and **Correction and Closure** say which rules bind under `task` only.
    - **Revision Re-confirmation** adds the verification route.
    - **Final Audit** adds:
      - the change under audit is the diff from `worktree.baseline.head` to the audited tree, so commits made during the run, merged lane commits included, are in it
      - the same "lands" definition
      - slice lanes (`<role>@<vendor>:<slice>`): slices may follow the run's worktree-lane slices, and later passes reuse the same labels so the role match holds
      - the `--max-rounds` pass bound under `final`
  - **`plugin/skills/execute/references/state-schema.md`:**
    - the command index lines
    - `review` as a run key and a receipt key
    - the reviewerless route with its exemption and command-set rule
    - the verification reconfirm and `reconfirmed`
    - the audit pass bound
  - **`docs/en/reference/skills.md` and `docs/ko/reference/skills.md`:** the summary-table rows for execute and fsd, and the execute and fsd sections.
  - **`docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`:** the execute and fsd flag paragraphs.
  - **`.agents/docs/skills/execute/open.md`,** the 2026-12-10 item, rewritten per R1.10:
    - keep its evidence paragraphs
    - record the ruling: default `final`, with `task` kept
    - set the reopen condition: compare final-mode and task-mode runs by final-audit findings per task, and by fix commits touching a run's files within a week of it landing
- **Acceptance:**
  - `rg -n -- '--max-rounds' plugin/skills/execute docs/en docs/ko` shows no sentence that says it caps per-task rounds without naming `task` mode.
  - `rg -n -- '--review' docs/en docs/ko` has hits in each language's `reference/skills.md` and `guides/workflows.md`.
  - `rg -n 'unpushed until' plugin/skills/execute/SKILL.md` and `rg -n 'baseline' plugin/skills/execute/references/review-contract.md` each print a line.
  - The open.md item names both metrics.
- **Verify:** these each exit 0:
  - `claude plugin validate plugin`
  - `dev/kein-dev check-user-skills`
  - `dev/kein-dev check-execute-state --only refusal-text`, which reads the review-contract citations

**Commit point:** after A1–A6, `feat(execute): ...` commits on `dev`. R1 is complete here.

## Group B: R2, worktree lanes inside execute

### B1. `ocs toss`, guarded from workers

- **Where:**
  - `plugin/libexec/ocs-toss` (new)
  - `plugin/hooks/spawn-guard.py`: `_dispatches_in` and the docstring's list
  - `dev/libexec/check-toss`
  - `dev/libexec/check-spawn-guard`
  - `docs/en/reference/cli.md` and `docs/ko/reference/cli.md`: a summary-table row and an `### ocs toss` section
- **Behaviour:**
  - **`ocs-toss`.** The script's first `#:` line is its `ocs help` summary. It execs `sh "$KEIN_ROOT/skills/toss/scripts/toss.sh" "$@"`, passing the arguments, the output and the exit code through unchanged.
  - **The spawn guard.** For an event carrying `agent_id`, it refuses:
    - `ocs toss`
    - `ocs-toss`
    - any token whose basename is `toss.sh`, which covers `sh <path>/toss.sh`

    Each is refused like `ocs team`, inside `sh -c` and `eval` included. A plain read of those files stays allowed by the existing allow-list.
  - **The skill is unchanged.** `plugin/skills/toss/SKILL.md` keeps `disable-model-invocation: true` and its body.
- **Acceptance:**
  - A new `check-toss` section `ocs-toss`:
    - runs `ocs toss <doc> -x` and `ocs toss --bogus` under the existing stub orca
    - asserts the same printed lines and exit codes (0 and 2) as calling `toss.sh` directly
    - asserts that `ocs help` lists `toss`
  - New `check-spawn-guard` cases:
    - refused from a payload with `agent_id`: `ocs toss x.md -x`, `sh -c 'ocs toss x.md -x'`, and `sh plugin/skills/toss/scripts/toss.sh x.md -x`
    - allowed: the same `ocs toss x.md -x` without `agent_id`
    - allowed from a worker: `cat plugin/libexec/ocs-toss` and `grep -n exec plugin/libexec/ocs-toss`
- **Verify:** these each exit 0:
  - `dev/kein-dev check-toss --only ocs-toss`
  - `dev/kein-dev check-spawn-guard`
  - `dev/kein-dev check-user-skills`, which shows toss still user-only with its entry unchanged

### B2. The child's audit skip: the marker and `audit_by`

- **Where:** `check-execute-state`, and in `state.py`:
  - `start`, `amend`, `audit` and `close`
  - `_failing_audit_rules` or its caller
  - the receipt branch of `validate_state`
  - the run-option freeze and receipt-carry loops
- **Behaviour:** D4.
  - **Reading the marker.** `start --kind plan` reads the first `final-audit:` line above the first `## ` heading. Its local reader has the same semantics as ralplan's `routing_line_value`.
    - The value `parent`, together with a `report-to:` line and an input path under `<run root>/<run id>/lanes/`, writes `audit_by: "parent"`.
    - Any other value, or the marker without the other two, is refused with a message naming what is missing.
    - A brief never carries it.
  - **`amend`** refuses a change of marker presence.
  - **`audit --lanes`** is refused on such a run, and its `audit --verification` default `next_action` names `close`.
  - **`close` and the completed-receipt validator** accept an empty `final_audit` when `audit_by` is present. The phase rule and the final-verification rule still apply, and the receipt carries `audit_by`.
- **Acceptance:** a new section `audit-by-parent` asserts:
  - A lane plan under `<run root>/<id>/lanes/` with the marker and `report-to:` gives `audit_by` in the state.
  - The marker without `report-to:` is refused, and so is the marker in a plan outside a `lanes/` directory.
  - `audit --verification` then `close` completes with an empty `final_audit` and `audit_by: "parent"` on the receipt.
  - The same run without the marker is refused by `close` with `FINAL_AUDIT_VERDICT_REFUSAL`.
  - `audit --lanes` on a marked run is refused.
  - `amend` to a plan that drops the marker is refused.
  - A checkpoint adding `audit_by` is refused.
  - `close` before `audit --verification` is refused with `FINAL_AUDIT_PHASE_REFUSAL`.
- **Verify:** `dev/kein-dev check-execute-state --only audit-by-parent` exits 0.

### B3. The lane record, `lane`, and `reconcile`

Depends on A2 for the reviewerless route. The shape of `worktree_lane` is fixed above.

- **Where:** `check-execute-state`, and in `state.py`:
  - `dispatch`
  - a new `lane` command, with its argparse and `--help` line
  - `TASK_OPTIONAL` and `_validate_task`
  - `validate_transition`'s seal-follow rules and its park branch
  - `ACCEPTED_TASK_OPTIONAL` and both receipt projections
  - `reconcile`
- **`dispatch --lane-plan`** refuses, before writing:
  - a run without `executor: lead`
  - a run holding `audit_by`
  - more than one task id
  - a missing `--delegated-because`
  - an unset or empty `ORCA_TERMINAL_HANDLE` (R2.6)
  - a plan path outside `<run dir>/lanes/`
  - a plan path with characters `toss.sh` refuses
  - a plan without the `final-audit: parent` marker

  It prints a stderr notice listing uncommitted tracked paths, since the child starts from the last commit. It writes `worktree_lane: {plan: <repo-relative path>, plan_sha256}` on the sealed task.
- **`lane <task-id> --toss-output <file>`:**
  - parses `worktree:`, `handle:` and `report-to:`, and refuses `report-to: none`
  - reads `branch` with `git -C <worktree> branch --show-current`, and `base_commit` as `git merge-base HEAD <branch>` in the parent
  - adds `{worktree, branch, base_commit, handle, tossed_at}` once
  - refuses a task that is not `implementing`, has no intent record, or is already launched
- **`lane <task-id> --stopped --reason <text>`:**
  - is taken only when the child's lifecycle is `completed` or `aborted`, or its worktree is missing, read as `reconcile` reads it
  - adds `stopped` once
  - is refused on a task that is not launched
- **Validator:**
  - `worktree_lane` sits only on a task with `delegated_because`, on a lead run.
  - The launch fields are all present or all absent.
  - The record follows the seal like `delegated_because`, except for the one `lane --toss-output` addition and the one `lane --stopped` addition while `implementing`.
  - Once launched, `implementing -> parked` is refused unless `stopped` is present. The refusal names `lane --stopped`.
  - The accepted-task summary carries the record.
- **`reconcile`.** For each task with `worktree_lane` it adds a `lanes` entry, and it creates nothing on disk.
  - **Finding the child.** It tests `<worktree>` for existence. When the worktree exists, it reads `<worktree>/.agents/kein/runs/execute/*/state.json` directly, without `ocs-state-dir`. The lane worktree hosts only the child, so the newest run directory there is the child's, whether it holds a live state or a completed or aborted receipt.
  - **`child_state`** is that path. When the worktree is gone, it is `<run dir>/lanes/<task-id>.receipt.json` if that copy exists, otherwise `null`.
  - **`child_lifecycle`** is one of:
    - the child run's lifecycle
    - `missing` when the worktree is gone
    - `unstarted` when the worktree exists with no run yet
    - `unlaunched` before `lane --toss-output`
  - **`required_action`:**
    - When a child is `completed` and its task is still `implementing`, it begins with the merge step for that task.
    - When a child is `aborted` or `blocked`, it names the child and `lane --stopped`.
  - **No lanes.** The key is absent when no task holds a lane, so existing reconcile assertions are untouched.
- **Acceptance:** a new section `worktree-lane` asserts the following, without calling real Orca:
  - every refusal listed above
  - the intent record, then `lane` from a fixture toss output
  - the receipt carries the record
  - park is refused while launched, and allowed after `lane --stopped` once a fixture child is `aborted`
  - `reconcile` on a fixture child worktree (a scratch git worktree):
    - with a completed child `state.json`: reports `child_lifecycle: completed` and the merge action
    - with an aborted child receipt: reports `aborted`
    - after the directory is removed: reports `missing` and creates no directory under the removed path
    - with a copied receipt present: points `child_state` at it
  - A launched lane task at round 0 accepts reviewerless on a final run after `submit`.
- **Verify:** `dev/kein-dev check-execute-state --only worktree-lane` exits 0.

### B4. Prose for R2

Load `/kein:standing-prompt` first.

- **`plugin/skills/execute/references/lanes.md`** gets a new section, "A worktree lane", under "The lead as implementer". By R2.7, `SKILL.md` gets nothing. The section covers:
  - **When to use a lane.** A slice whose concurrency outweighs a whole child run's cost. In-worktree `kein:executor` delegation stays the default for small tasks.
  - **The lane plan** goes at `<run dir>/lanes/<task-id>.md`. It carries:
    - the `final-audit: parent` line
    - the task's scope, completion condition and verification path
    - the repository instructions

    Commit what the child must start from before tossing.
  - **Launching:**
    1. `dispatch --lane-plan`
    2. `ocs toss <plan> -xl --name <parent run id>-<task-id> --flags '--review <this run's mode>' > <run dir>/lanes/<task-id>.toss`
    3. `lane --toss-output`

    Then end the turn: Orca delivers report-to mail only to an idle session.
  - **Waiting.**
    - Run `reconcile` whenever the session starts or resumes during a run that holds lanes, and on every report-to nudge. Its `lanes` entries read the child's state from disk, so a late or missed mail does not strand a task.
    - A pane that hibernated receives the mail only when woken (finding 261121). Wake it by clicking it, or by closing it and running `orca terminal create --command "claude --resume <id>"`.
  - **On a completed child:**
    1. If `git log <base_commit>..<branch>` is empty and the child's worktree holds changes, commit them there on the lane branch, as the codex worktree lane does. The child commits only when its project's instructions say so (`tossed-run.md`).
    2. Merge the branch.
    3. On a merge conflict inside the task's scope, resolve it as part of this round.
    4. On a conflict outside the task's scope, run `git merge --abort` and `lane --stopped`, then `park` with the question.
    5. Re-run the completion condition on the merged tree, and `submit`.
    6. Accept:
       - under `final`, with `review <task-id>`
       - under `task`, with one fresh reviewer reading the merged slice
    7. Merge the next lane only after this one is accepted, and never while another task sits between `submit` and acceptance.
    8. Copy the child's receipt to `<run dir>/lanes/<task-id>.receipt.json`.
    9. Run `orca worktree rm`, then `git branch -d` for a branch that remains.
  - **On an aborted or blocked child:**
    - For a blocked child, answer it, or stop it by removing its worktree.
    - Then `lane --stopped`, and either `park` the task or merge what the child committed and continue the task in this worktree.
  - **Corrections.** A correction on a lane task goes to a native Executor in this worktree, and its acceptance needs `--verification` (D2).
  - **The child side.** A run whose state holds `audit_by`:
    - opens the audit with `audit --verification`
    - closes without lanes
    - commits per its project's instructions
    - reports back (`tossed-run.md`)
- **`plugin/skills/execute/references/state-schema.md`:**
  - the index lines for `dispatch --lane-plan`, `lane --toss-output` and `lane --stopped`
  - `worktree_lane`, `audit_by`, and the `lanes` field of `reconcile`
- **Docs:**
  - **`docs/en/reference/skills.md` and `docs/ko/reference/skills.md`,** execute section: one paragraph on worktree lanes.
  - **`docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md`:** the setup → lanes → merge flow in one paragraph, naming the hibernation wake.
  - **`plugin/skills/guide/references/user-skills.md`,** toss entry: one sentence saying a run's lead reaches the same script as `ocs toss`, while a subagent is refused. The Arguments line is unchanged.
- **Acceptance:**
  - `rg -n 'final-audit: parent' plugin/skills/execute/references/lanes.md plugin/skills/execute/references/state-schema.md` finds both files.
  - `rg -n 'ocs toss' docs/en docs/ko` finds `reference/cli.md` and `guides/workflows.md` in both languages.
  - `rg -n 'reconcile' plugin/skills/execute/references/lanes.md` finds the waiting rule.
  - `rg -n 'lane-plan|worktree lane' plugin/skills/execute/SKILL.md` prints nothing.
- **Verify:** `claude plugin validate plugin` and `dev/kein-dev check-user-skills` each exit 0.

**Commit point:** after B1–B4, `feat(execute): ...` and `feat(ocs): ...` commits on `dev`.

## Group C: R3, prompt layers by session kind

### C1. One layer reader: extra files and frontmatter

- **Where:**
  - `plugin/libexec/lib/layers.py` (new)
  - `plugin/hooks/prompt-layers.py`
  - `plugin/libexec/lib/agent-layers.sh`
  - `dev/libexec/check-prompt-layers`
- **Behaviour:** D7 and D8. Everything the readers do today stays as it is:
  - the core comes first
  - the user directory is read before the project directory
  - a `<!-- kein <role> layer: <path> -->` comment precedes each file
  - an empty or missing file is silent
  - an unreadable file gets a notice
  - the user layer is read once when the project is the home directory
  - there is no output unless `CLAUDE_CODE_ENTRYPOINT=cli`
  - `KEIN_*_PROMPT=none` turns off the core and every layer

  A layer whose frontmatter strips to whitespace hands nothing in, as an empty file does today. In this step no session is counted as tossed, so `disable-in-toss: true` is parsed and validated but skips nothing yet.
- **Acceptance:** new `check-prompt-layers` cases, each asserted for the hook and for `agent-layers.sh` (`--vendor`):
  - **Order.** User `lead.md`, `lead.b.md` and `lead.a.local.md`, plus project `lead.md`, arrive in the order: user `lead.md`, `lead.a.local.md`, `lead.b.md`, project `lead.md`.
  - **Stripping.** A closed frontmatter block is absent from the handed-in text, and the body is present.
  - **No toss yet.** `disable-in-toss: true` outside a tossed session hands the body in.
  - **Unknown key.** `disable-in-tos: true` skips that file alone, with a notice naming the file and the key. The other layers and the core still arrive.
  - **Malformed block.** Each of these skips that file alone, with a notice:
    - a first line `---` with no closing `---`
    - a line that is not `key: value`
    - `disable-in-toss: yes`
  - **Reader equality.** The existing equality assertion between `agent-layers.sh` and the hook holds with the new files present.
  - **Python 3.9.** The case list passes under `PY=/usr/bin/python3`.

  Every existing case of the file passes unchanged.
- **Verify:** `dev/kein-dev check-prompt-layers` and `dev/kein-dev check-ocs-launch` each exit 0. The second is needed because `ocs ask` and `ocs team` source `agent-layers.sh`.

### C2. Recognising a tossed session, and `disable-in-toss`

**Gate — the keys D9 reads.**

- **Claim:**
  1. In a session started by `orca agent launch --agent claude --surface terminal`, the hooks see that launch's handle in `ORCA_TERMINAL_HANDLE`. That holds for the SessionStart hook and the SubagentStart hook alike, and the value equals the launch result's `result.outcome.handle`. The variable's presence in a pane's SessionStart hook is already recorded (finding 260926); this claim is the equality.
  2. Session ids behave as D9 assumes:
     - Both hook inputs carry `session_id`.
     - A subagent's SubagentStart `session_id` equals its session's.
     - After the pane is closed and the session resumed with `orca terminal create --command "claude --resume <id>"`, SessionStart carries the same `session_id` under a new handle. That is the hibernation wake path of finding 261121.
  3. Measured, not pass/fail: how long after `toss.sh` writes the pending claim the startup SessionStart runs. This sizes the claim window.
- **Evidence method:**
  - **Setup.**
    - Use a worktree that Orca itself created with `orca worktree create`, from a trusted, registered repository.
    - Give it a project `.claude/settings.json` with a SessionStart hook and a SubagentStart hook.
    - Each hook appends to a log outside the repository: the event, `source`, `session_id`, `$ORCA_TERMINAL_HANDLE` and a timestamp.
  - **Trials.**
    - In at least three trials, `toss.sh` (C2's version) logs a timestamp when it writes the claim and when the launch returns.
    - Each trial's prompt asks for one trivial subagent.
    - In one trial, send `/clear`, then close the pane and resume the session in a new one.
  - **Positive control.** A trial that logs no SessionStart line at all is a failed probe, to rerun. A stuck trust prompt or an unregistered workspace looks exactly like that.
  - Record the result with `kein-findings:findings`.
- **Alternate path:**
  - When claim 1 holds and claim 2 does not, drop the session alias from D9. Recognition is then the pending claim plus the handle marker.
  - The docs then narrow R3's guarantee to "survives `/clear` and compaction, not a pane wake". The Risks entry for hibernation becomes an accepted residual.
  - When claim 3 shows any start later than 60 seconds after the claim, set the window to twice the largest observed delay.
  - The rest of C2 proceeds unchanged.
- **Unexpected result:** a logged SessionStart line whose handle is empty, or differs from the launch's, stops C2. Record it, and mark the plan as needing a replan of the recognition, as R3.3 directs. C1 and Groups A and B are unaffected.

- **Where:**
  - `plugin/skills/toss/scripts/toss.sh`
  - `plugin/libexec/lib/layers.py`
  - `dev/libexec/check-toss`
  - `dev/libexec/check-prompt-layers`
- **Behaviour:** D9.
  - **`toss.sh`** writes the pending claim before every launch, in every mode (`-f`, `-r`, `-x`, `-rx`, `--then`, `--here`, `--in`).
    - It removes the claim if the launch fails.
    - After a launch that returned a handle, it writes the handle marker.
    - Its printed lines are unchanged, so paralplan's parser and B3's `lane` parser still read them.
  - **`layers.py`:**
    - In a session counted as tossed, it skips each layer whose frontmatter says `disable-in-toss: true`, for `lead` and `worker`.
    - Under `--vendor`, no session is tossed.
  - **Hook input.** The hook passes `session_id` and `source` from its input to the module.
  - **Retention.** The harness never deletes a marker or an alias. They stay with the checkout and are removed with a removed worktree.
- **Acceptance:**
  - **`check-toss`** gains `toss-marker` cases under the existing stub orca:
    - After `-x` into a new worktree, the handle marker exists there and no pending claim is left behind.
    - Under `--here`, the marker is in the repository, keyed by the stub's new handle, and nothing is keyed by the caller's `ORCA_TERMINAL_HANDLE`.
    - A stub launch that fails leaves neither a claim nor a marker.
    - The printed lines equal the existing expectations.
  - **`check-prompt-layers`** gains cases. For the `lead` role:
    - A handle marker for `h` with `ORCA_TERMINAL_HANDLE=h` skips a `disable-in-toss` layer, the others arrive, and `session-<id>` is written.
    - A marker `g` with handle `h`: the layer arrives.
    - No handle and no alias: the layer arrives.
    - An alias `session-s1` with `session_id: s1` and a handle `h2` that has no marker (the wake path): the layer is skipped and marker `h2` is written.
    - A fresh pending claim, `source: startup`, and a `from` different from `h`: the claim is taken (renamed to `h`) and the layer skipped.
    - The same claim when `from` equals `h`, when it is older than the window, or with `source: resume`: the session is not tossed and the claim stays.

    For the `worker` role:
    - Handle marker or alias present: the layer is skipped.
    - A pending claim alone: the layer arrives, and the claim is untouched.

    Through `agent-layers.sh`, with the handle marker and the alias both present: the layer arrives.
- **Verify:** `dev/kein-dev check-toss` and `dev/kein-dev check-prompt-layers` each exit 0.

### C3. Prose for R3

Load `/kein:standing-prompt` first.

- **Where and what:**
  - **Docstrings** of `plugin/libexec/lib/layers.py`, `plugin/hooks/prompt-layers.py` and `plugin/libexec/lib/agent-layers.sh`. They cover:
    - the extra files and their order
    - the frontmatter and its registry
    - what `disable-in-toss` does on each reader
    - the three toss records, and what recognition does not cover
  - **`docs/en/concepts.md` and `docs/ko/concepts.md`,** the prompt-layers paragraph, saying the same in user terms. It also:
    - documents the `*.local.md` convention (R3.1)
    - tells the owner to add `.agents/kein/prompts/*.local.md` to the project's `.gitignore`; the harness edits no `.gitignore`
  - **`plugin/skills/guide/references/role-prompts.md`:** the same, in short form.
  - **`plugin/skills/toss/SKILL.md`, plus the toss section of `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`:** one clause saying the launched session's checkout gets `runs/toss/` records, which `disable-in-toss` layers read.
- **Acceptance:**
  - `rg -n 'disable-in-toss' docs/en docs/ko plugin/skills/guide/references/role-prompts.md` finds both languages' `concepts.md` and `role-prompts.md`.
  - `rg -n '\*\.local\.md' docs/en/concepts.md docs/ko/concepts.md` finds both files.
- **Verify:** `claude plugin validate plugin` and `dev/kein-dev check-user-skills` each exit 0, and toss's argument-hint is unchanged.

**Commit point:** C1 as one `feat(prompts): ...` commit. C2 and C3 together, after the gate.

## Final verification (once, at the end)

Each exits 0:

```sh
dev/kein-dev check-execute-state
dev/kein-dev check-stage-flags
dev/kein-dev check-user-skills
dev/kein-dev check-toss
dev/kein-dev check-spawn-guard
dev/kein-dev check-fsd-state
dev/kein-dev check-fsd-flow
dev/kein-dev check-fsd-hooks
dev/kein-dev check-paralplan-state
dev/kein-dev check-ralplan-state
dev/kein-dev check-prompt-layers
dev/kein-dev check-ocs-launch
claude plugin validate plugin
```

The fsd and paralplan checks build execute runs through the real `start`, so under the new default those runs are `final` runs. A failure there marks a section that tests per-task review semantics: pin it to `--review task` as in A2, and leave the assertion as it is.

## Risks

- **`--max-rounds` and `--primed` change meaning for fsd and paralplan users,** whose runs now default to `final`, and nothing announces it.
  - Mitigation: D1, the docs in A6, and the receipt's `review` key, which shows which semantics applied.
- **The per-task gate on `task` runs is weakened by accident.**
  - Mitigation: every relaxation is keyed on `review == "final"`, absence reads `task`, and the existing sections run pinned to `task` with unchanged assertions.
- **A worker launches a session.**
  - Mitigation: B1's spawn-guard refusal for `ocs toss`, `ocs-toss` and `toss.sh`.
  - Residual: a worker calling `orca` directly, as the guard's docstring already records.
- **A child never reports** (no handle, or the session closed).
  - Mitigation: the `ORCA_TERMINAL_HANDLE` refusal, `lane` refusing `report-to: none`, and `reconcile` reading the child's state from disk.
- **The parent's pane hibernates while children run, so the report-to mail waits until someone wakes it** (finding 261121; no Orca CLI verb wakes a pane).
  - Mitigation: B4's rule to run `reconcile` on every start, resume and nudge, and the documented manual wake.
  - Residual: the setup → lanes → merge flow pauses until the owner wakes the parent.
- **A merge moves HEAD under another task's fingerprint.**
  - Mitigation: the one-at-a-time rule.
  - If it happens anyway, the next `review` refuses with the existing "scope moved after review" message.
- **A child fails, or its merge conflicts.**
  - Mitigation: `lane --stopped`, the park it unlocks, and B4's empty-branch and conflict steps.
- **The child's receipt is lost with its worktree.**
  - Mitigation: copy it before `orca worktree rm`, which `reconcile` then reports. Merging before removal also guards against the branch deletion that `team-close.sh` measured.
- **A layer typo applies everywhere, or a frontmatter bug drops a layer silently.**
  - Mitigation: D8's skip-and-report, and C1's cases.
- **A tossed session goes unrecognised.**
  - Mitigation: D9's three records and the C2 gate.
  - On the gate's alternate path, a pane wake is an accepted residual. Such a session gets the owner-facing layers, as every session does today, and the layer comments in its transcript name each file handed in.
- **The owner's own session is wrongly counted as tossed,** and loses its `disable-in-toss` layers.
  - Mitigation: the handle and alias keys, and `from` on the claim.
  - Residual, under `--here`/`--in`/`--then` only: another session started fresh in that checkout, from another pane, within the claim window, takes the claim.

**Rollback.** Each group is its own commits on `dev`.

- **Group C.** Reverting it restores the two old readers. A layer file with frontmatter would then be handed in whole, frontmatter included, so the owner holds off on `lead.*.md` files until C is settled.
- **Group B.** Reverting it leaves R1 intact.
- **Group A.**
  - Reverting A2–A4 returns every run to `task` semantics, while A1 keeps the `review` key valid.
  - Reverting A1 as well makes any state or receipt written in between fail validation on the unknown key. Revert A1 last, and only once no such run is live.

## Pre-mortem

- **S1: A task under `final` is accepted on an Executor's own report.** Caught by: the `final-acceptance` cases below · Prevented by: D2's required `--verification`, its round-0-only exemption and its command-set rule · Acts on: `review`, which reads the task's `round`, `lead_citations`, `worktree_lane.handle` and the saved `latest_verification` commands from the state, and refuses before writing · Residual: the state cannot tell who ran the commands in the file. It records that a second verification, covering the submitted command set, exists, just as `dispatch` records a reason it cannot judge.

  The `final-acceptance` cases that catch S1:
  - a delegated task without `--verification`
  - a file missing a command
  - a `lead_citations` task at round 1 without `--verification`
- **S2: A run completes without any audit.** Caught by: the `audit-by-parent` cases below · Prevented by: `audit_by` written only by `start`, and frozen; the parent's audit reading the diff from `worktree.baseline.head` · Acts on: `start` reads the input's header and path; `validate_transition` compares `audit_by` across checkpoints; the review contract defines the audited change · Residual: whether the parent's auditors actually read the merged slice rests on the package the lead builds.

  The `audit-by-parent` cases that catch S2:
  - the marker without `report-to:` or outside `lanes/`
  - an unmarked close
  - a checkpoint adding `audit_by`
  - an `amend` dropping the marker
  - nested `dispatch --lane-plan` refused (`worktree-lane`)
- **S3: The new default breaks an existing check, and the break is "fixed" by loosening an assertion.** Caught by: the full runs in Final verification · Prevented by: the pin-to-`--review task` rule in A2 and in Final verification · Acts on: the `start` invocations inside `dev/libexec/check-*` · Residual: a reviewer of the diff must still read each pinned section.
- **S4: The two layer readers drift.** Caught by: C1's equality cases · Prevented by: D7's single module · Acts on: the hook imports `plugin/libexec/lib/layers.py` by path relative to itself, and `agent-layers.sh` runs it from `$KEIN_ROOT/libexec/lib/` · Residual: the `--vendor` difference (never tossed) is intended and asserted.
- **S5: A subagent tosses a session.** Caught by: `check-spawn-guard`'s new refuse cases · Prevented by: `_dispatches_in` matching `ocs toss`, `ocs-toss` and `toss.sh` · Acts on: the Bash command's tokens by basename, inside `sh -c` and `eval` too, for events carrying `agent_id` · Residual: a direct `orca agent launch` from a worker, as for `ocs team` today.

## ADR

- **Decision.**
  - Add `review: final|task` (default `final`) as a fixed run option.
  - For `final`, add:
    - a reviewerless acceptance route whose exemption covers only the lead's own round-0 work
    - a verification reconfirm recorded in `reconfirmed` at its true fingerprint
    - a bound on blocked final-audit passes
  - Add `ocs toss`, refused to subagents.
  - Add the `final-audit: parent` marker, honoured only in a lane plan with `report-to:`.
  - Add the `worktree_lane` record, with `lane --stopped` (D1–D6).
  - For R3, add a shared layer module, a frontmatter registry with one key, and recognition of a tossed session by pending claim, handle marker and session alias (D7–D9).
- **Drivers:** comparability of the two modes; no gate skipped without the lead's own verification, a waiting parent, or the spawn guard; recoverability through `reconcile` and across a pane wake.
- **Alternatives considered:**
  - refusing `--primed`/`--max-rounds` with `final`, which breaks `fsd --primed`
  - an `accept` command, which duplicates `review`
  - an exemption for every round, which would accept an Executor's correction on its own report
  - overwriting `latest_verification` on reconfirm, which stamps a tree that was not run
  - a `--audit-by-parent` flag, which is not tied to the lane plan
  - `dispatch` running `toss.sh` itself (kept as an open question)
  - a handle marker alone, which misses the first start and a pane wake
  - a second sh parser, which invites drift
- **Why chosen:** each choice reuses an enforcement point the code already has, states only observed facts, and leaves every legacy state and every `task` run unchanged.
- **Consequences:**
  - `--max-rounds` means different things by mode.
  - Receipts gain `review`, `audit_by` and `worktree_lane`, and aborted receipts gain their first run option.
  - `ocs` worker layers need `python3`, which `ocs` already requires elsewhere.
- **Follow-ups:**
  - the R1.10 comparison, once enough runs of each mode exist
  - the owner's split of the user-wide `lead.md` (R3.5), followed by reading the `delegated_because` reasons in later receipts, which is the observation R3's motivating suspicion names
  - a version bump at release
  - whether `review-census` should group by `review`

## Open Questions

- **Should `dispatch --lane-plan` launch the child itself?** That would mean running `toss.sh` and recording the launch in one command, paralplan-style, instead of the lead running `ocs toss` and then `lane`. One command removes the window between launch and record. The two-step design follows R2.3's wording and covers that window with the intent record and `reconcile`. Non-blocking.
- **Does `disable-in-toss` also skip a worker layer in a subagent of a tossed session?** D9 says yes, since the subagent belongs to the session. The alternative applies the key to `lead` only, which makes it meaningless on `worker.*.md`. Non-blocking: the choice changes one branch in `layers.py` and two check cases.
- **Is the pending claim acceptable to the owner?** It is time-bound and excludes the caller's pane by handle, and it is the one part of D9 that is not keyed by handle or session id. R3.3 chose the handle to avoid guesses of this kind. Without the claim, a tossed session's first prompt arrives with the owner-facing layers whenever its SessionStart runs before the launch returns, which toss.sh's own launch contract (`prompt.outcome`) suggests is the usual order. Non-blocking for C1; C2's design assumes yes.
- **Should the lane child inherit the parent's review mode?** This plan passes `--flags '--review <mode>'`, so the child runs in the parent's mode. The alternative lets the child run with execute's default, whatever the parent's mode. It matters only for comparability: a `task`-mode parent with `final` children mixes the two modes in one change.
