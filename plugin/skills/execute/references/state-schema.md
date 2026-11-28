# Execute State Schema

Store state at `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json`, where the run root is `ocs state-dir runs/execute`.

A nonterminal state holds exactly the saved fields and never transcripts, raw logs or agent handles.

Shapes a lead writes by hand, each with exactly these fields. A verification is `{command, exit_code, observed_at, round, worktree_fingerprint}`, with `exit_code` an integer and `observed_at` a timezone-aware ISO time. A verdict is `{reviewer_role, verdict, task_id, round, worktree_fingerprint, reviewed_at, fresh, independent}`, with `verdict` `PASS`, `REVISE` or `BLOCK`, `fresh` and `independent` booleans, and `task_id` `"whole-change"` in `final_audit`. An acceptance is `{round, worktree_fingerprint, reviewers[, fixed][, input_sha256]}`. A finding is `{reviewer_role, claim, evidence, impact, required_correction, severity, confidence, blocks[, carried_because]}`, with `severity` `critical`, `important` or `minor`, `confidence` an integer rung from 1 to 5 (`review-contract.md`; validation, `checkpoint` included, still accepts `high`, `medium` or `low` on any finding, a hand-written final-audit finding too, so a run started before the rung keeps loading, and a `review` lanes file may not use them; write a new finding as a rung), and `blocks` either `null`, a verbatim clause of the task's `completion_condition` (whitespace and case folded), or text prefixed `regression: `, or `instruction: <file>: <quote>` quoting an instruction file (`review-contract.md`; a `review` or `reconfirm` lanes file must quote one of the files the contract lists, read in the run's worktree or under `~/.claude/`, while validation, `checkpoint` included, still accepts any text after `instruction: ` on any finding, so a finding stored before the check keeps loading; a hand-written finding, a final-audit one included, is not checked, so write it as a quote and check it yourself); a carried `important` or `critical` finding adds `carried_because`.

**Write `"auto"` for anything derived rather than decided, and `checkpoint` fills it in.** It accepts the sentinel for `revision`, for `worktree.observed`, for `worktree.baseline` on the first checkpoint only, for any `worktree_fingerprint` or `final_fingerprint` wherever it appears, for an acceptance's `input_sha256` (also filled when left out of a task newly entering `accepted`), and for a task's `scope_fingerprint`. Inside a task `"auto"` is the task's scope fingerprint, outside a task the whole tree's. A fingerprint covers HEAD, the staged and unstaged diff, and untracked content except under `.agents/kein/runs/`, so a plan edited in the worktree shows up as drift. `dispatch`, `park` and `checkpoint` fill `dispatch_scope_fingerprint`, `parked.route`, `parked.diverged_paths` and `blocking_roles` themselves, so never write them.

Use:

```text
ocs state execute validate <state.json>
ocs state execute reconcile <state.json>
ocs state execute check-worktree <run-root> <worktree>
ocs state execute start --run-root <runs/execute> --slug <slug> --kind plan --input <path> --worktree <path> --tasks <tasks.json> [--primed] [--max-rounds <n>] [--executor lead] [--flow <fsd state.json> | --no-flow]
ocs state execute checkpoint <state.json> <candidate.json>
ocs state execute amend <state.json> --reason <text> [--summary <text>]
ocs state execute dispatch <state.json> <task-id>...
ocs state execute dispatch <state.json> <task-id> --lead --cite <path[:line]> [--cite <path[:line]>]...
ocs state execute park <state.json> <task-id>... --question <text> [--ref <id>]
ocs state execute unpark <state.json> <task-id>...
ocs state execute withdraw <state.json> <task-id>... --reason <text>
ocs state execute submit <state.json> <task-id> --verification <json file> [--next <text>]
ocs state execute review <state.json> <task-id> --lanes <json file> [--verification <json file>] [--next <text>]
ocs state execute abort <state.json> --reason <text>
ocs state execute close <state.json>
```

`start` writes a run's first checkpoint from its parts and prints the state path, which every later per-run command takes. A brief takes `--kind brief --summary <text>` in place of `--input`, `--declared-status <text>` records the plan's own status, and a `state.json` path may replace `--run-root` with `--slug`. Its `--tasks` file is a JSON array whose entries carry exactly `id`, `title`, `scope`, `completion_condition`, `verification_path` and `rationale`; the other five fields of a normalized task are a run's opening position and are filled in. A `scope` entry is a literal path, or a directory and everything under it (`src/app.py`, `src/components/`, `.` for the whole tree): `start`, a `checkpoint` that appends a task and `dispatch` refuse an entry with glob characters (`*`, `?`) or one that reads as prose, because the scope fingerprint reads entries literally and would never move, and `dispatch` warns on stderr about a literal entry that matches no tracked or untracked path yet. `start --executor lead` writes the run key `executor`, fixed for the run and carried into the receipt like `primed`; `dispatch --lead` refuses without it, and writes `lead_citations` on the task, which the receipt carries.

A state may hold `flow`, `{run, stage, input}`, written by `start` over a plan when a nonterminal fsd run for the worktree sits in the `fsd` directory beside the run root: its run id, `"execute"`, and `--input` as an absolute path. `--flow <fsd state.json>` names the run instead, also for a brief (`input` null), and `--no-flow` joins none.

`checkpoint` promotes a hand-authored candidate and is the only route for what no command writes: the `simplifying`, `regression_verifying` and `final_audit` phases, `blocked` and `interrupted`, and appending a task or promoting a finding to one. A candidate is the whole state with its edits and `"revision": "auto"`. At run level the final-audit records go in `final_audit`, `unresolved_findings` and `latest_verification`, and `close` copies `unresolved_findings` into the receipt's `carried_findings`, a key no nonterminal state has. To leave `blocked` or `interrupted`, checkpoint `lifecycle` `active` and `phase` `task` before the next `dispatch` or `submit`: `dispatch` and `unpark` leave both alone, and `submit` is refused until then (`Blocked lifecycle requires blocked phase`).

`review` takes `--lanes`, a JSON array of one entry per role, each `{role, verdict, fresh, independent, findings}`, `findings` empty for a clean lane. A finding carries the seven keys a lane returns, as above without `reviewer_role`, plus optionally `carried_because` and, on an accepting round only, `fixed: true`. It fills each verdict's `task_id`, `round`, `reviewed_at` and `worktree_fingerprint` (the one `submit` recorded) and each finding's `reviewer_role`. Any `BLOCK` opens the next round with the round's findings as the task's `unresolved_findings`; at the `--max-rounds` bound it writes `blocked` for lifecycle and phase instead, leaves the task `reviewing`, and exits 1. A run whose lifecycle is not `active` is refused until a checkpoint clears it.

`reconfirm --lanes <file>` records the re-confirmation after `amend`: one entry per task, `{task_id, role, verdict, fresh, independent, input_sha256, findings}`. The lead gives the lane the plan's current hash in its brief and the lane echoes the hash of the input file it read; copying it from the state into the file defeats the check, and any other hash is refused, naming both. An entry with `fresh` or `independent` false is refused. `PASS` with no findings, or `REVISE` with findings none of which blocks, appends the verdict to the task's `reviewers`, moves `input_sha256`, carries a `REVISE`'s findings (a `PASS` over a role's standing finding is refused) and fills `round`, `reviewed_at` and `worktree_fingerprint`. `BLOCK`, or any finding that blocks, moves the task `accepted -> correcting` with the findings as its `unresolved_findings`. Only an accepted task whose acceptance still names an earlier input revision is taken.

Earlier rounds' findings are kept per role: a role whose lane ran again, fresh and independent, replaces its own, and a role that did not run keeps its non-blocking ones. Blocking findings are dropped on acceptance. A finding marked `fixed: true` moves to the acceptance's `fixed` and every other is carried. After a fix, `--verification` (the `submit` file shape) run on the corrected tree replaces the task's verification in the same checkpoint. A standing `important` or `critical` finding with no `carried_because` cannot take one later and cannot be fixed, so write `carried_because` in the round that first returns the finding; `review` warns when it is missing; a state stuck that way, or holding a legacy-shaped finding, finishes through `checkpoint`, as does the final-audit checkpoint.

`check-worktree` prints `{"occupying_state": <path or null>}` and exits 1 when a nonterminal run holds the worktree.

`submit` takes a file that is `[{"command": ..., "exit_code": n}]` and nothing else. A red entry leaves the task in `verifying` and exits non-zero. `submit` leaves findings, the run-level `latest_verification` and `final_audit` alone, so a refusal over a stale one of those needs a hand-written checkpoint first, and a refused second checkpoint leaves the task in `verifying`.

`close` builds the completed receipt from the saved state. Run it before committing, because a change the fingerprint reads after the final audit makes it refuse.

`amend --reason` re-hashes the plan, or takes `--summary` for a brief, and appends `{at, reason, from, to}` to `input.amendments`. A plan edit outside a task's scope moves the whole-tree fingerprint, which the run-level `latest_verification` and `final_audit` verdicts bind to, but not that task's; a committed edit moves `head`, which every scope fingerprint contains.

`reconcile` prints JSON and exits 0 only when the state is valid and both the input and the worktree match what it recorded. Follow `required_action`; on drift, inspect the changes and verify before continuing.
