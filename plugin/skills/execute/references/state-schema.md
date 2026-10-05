# Execute State Schema

Store state at `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json`, where the run root is `ocs state-dir runs/execute`.

A nonterminal state holds exactly the saved fields (a refusal names any missing or unexpected one) and never transcripts, raw logs or agent handles.

Shapes a lead writes by hand, each with exactly these fields. A verification is `{command, exit_code, observed_at, round, worktree_fingerprint}`, with `exit_code` an integer and `observed_at` a timezone-aware ISO time. A verdict is `{reviewer_role, verdict, task_id, round, worktree_fingerprint, reviewed_at, fresh, independent}`, with `verdict` `PASS`, `REVISE` or `BLOCK`, `fresh` and `independent` booleans, and `task_id` `"whole-change"` in `final_audit`. An acceptance is `{round, worktree_fingerprint, reviewers[, fixed][, input_sha256]}`, where `reviewers` lists verdicts and `fixed` lists findings. A finding is `{reviewer_role, claim, evidence, impact, required_correction, severity, confidence, blocks[, carried_because]}`, with `severity` `critical`, `important` or `minor`, `confidence` `high`, `medium` or `low`, and `blocks` either `null`, a verbatim clause of the task's `completion_condition` (whitespace and case folded), or text prefixed `regression: ` or `instruction: `; a carried `important` or `critical` finding adds `carried_because`.

**Write `"auto"` for anything derived rather than decided, and `checkpoint` fills it in.** It accepts the sentinel for `revision`, for `worktree.observed`, for `worktree.baseline` on the first checkpoint only, for any `worktree_fingerprint` or `final_fingerprint` wherever it appears (the latest verification, each task's verification and acceptance, every verdict, the final audit), for an acceptance's `input_sha256` (also filled when left out of a task newly entering `accepted`), and for a task's `scope_fingerprint`. Inside a task `"auto"` is the task's scope fingerprint, outside a task the whole tree's. A fingerprint covers HEAD, the staged and unstaged diff, and untracked content except under `.agents/kein/runs/`, so a plan edited in the worktree shows up as drift. On an acceptance that carries `fixed`, write each verdict's `worktree_fingerprint` as the literal the reviewers read: `"auto"` there becomes the corrected scope fingerprint and the checkpoint refuses with `...nothing was fixed`. `dispatch`, `park` and `checkpoint` fill `dispatch_scope_fingerprint`, `parked.route`, `parked.diverged_paths` and `blocking_roles` themselves, so never write them.

Use:

```text
ocs state execute validate <state.json>
ocs state execute reconcile <state.json>
ocs state execute check-worktree <run-root> <worktree>
ocs state execute start --run-root <runs/execute> --slug <slug> --kind plan --input <path> --worktree <path> --tasks <tasks.json> [--primed] [--max-rounds <n>] [--flow <fsd state.json> | --no-flow]
ocs state execute checkpoint <state.json> <candidate.json>
ocs state execute amend <state.json> --reason <text> [--summary <text>]
ocs state execute dispatch <state.json> <task-id>...
ocs state execute park <state.json> <task-id>... --question <text> [--ref <id>]
ocs state execute unpark <state.json> <task-id>...
ocs state execute withdraw <state.json> <task-id>... --reason <text>
ocs state execute submit <state.json> <task-id> --verification <json file> [--next <text>]
ocs state execute abort <state.json> --reason <text>
ocs state execute close <state.json>
```

`start` writes a run's first checkpoint from its parts and prints the state path, which every later per-run command takes. A brief takes `--kind brief --summary <text>` in place of `--input`, `--declared-status <text>` records the plan's own status, and a `state.json` path may replace `--run-root` with `--slug`. Its `--tasks` file is a JSON array whose entries carry exactly `id`, `title`, `scope`, `completion_condition`, `verification_path` and `rationale`; the other five fields of a normalized task are a run's opening position and are filled in.

A state may hold `flow`, `{run, stage, input}`, written by `start` over a plan when a nonterminal fsd run for the worktree sits in the `fsd` directory beside the run root: its run id, `"execute"`, and `--input` as an absolute path. `--flow <fsd state.json>` names the run instead, also for a brief (`input` null), and `--no-flow` joins none. Every receipt keeps it, and no transition changes it.

`checkpoint` promotes a hand-authored candidate and is the only route for what no command writes: verdicts and findings (`reviewing -> accepted | correcting`), the `simplifying`, `regression_verifying` and `final_audit` phases, `blocked` and `interrupted`, appending a task, and the re-confirmation checkpoint after `amend`. A candidate is the whole state with its edits and `"revision": "auto"`. A BLOCK's findings go in the task's `unresolved_findings` with status `correcting`, `round` one higher, `latest_verification` `[]` and `acceptance` null; at run level the final-audit records go in `final_audit`, `unresolved_findings` and `latest_verification`, and `close` copies `unresolved_findings` into the receipt's `carried_findings`, a key no nonterminal state has. To leave `blocked` or `interrupted`, checkpoint `lifecycle` `active` and `phase` `task` before the next `dispatch` or `submit`: `dispatch` and `unpark` leave both alone, and `submit` is refused until then (`Blocked lifecycle requires blocked phase`).

`check-worktree` prints `{"occupying_state": <path or null>}` and exits 1 when a nonterminal run holds the worktree.

`submit` takes a file that is `[{"command": ..., "exit_code": n}]` and nothing else. A red entry leaves the task in `verifying`, opens no review, and the command exits non-zero. `submit` leaves findings, the run-level `latest_verification` and `final_audit` alone, so a refusal over a stale one of those needs a hand-written checkpoint first, and a refused second checkpoint leaves the task in `verifying` with its green verification. Its default `next_action` is what `reconcile` returns.

`abort --reason` ends any nonterminal run and frees the worktree.

`close` builds the completed receipt from the saved state, stamps `completed_at` and prints one stderr line with the run's checkpoint count, its accepted task count and the checkpoints per task. Run it before committing, because a change the fingerprint reads after the final audit makes it refuse.

`amend --reason` re-hashes the plan, or takes `--summary` for a brief, and appends `{at, reason, from, to}` to `input.amendments`; a changed input is amended, never restarted. A plan edit outside a task's scope moves the whole-tree fingerprint, which the run-level `latest_verification` and `final_audit` verdicts bind to, but not that task's; a committed edit moves `head`, which every scope fingerprint contains.

`reconcile` prints JSON `{valid, errors, input_matches, worktree_matches, required_action}` and exits 0 only when the state is valid and both the input and the worktree match what it recorded. Follow `required_action`; on drift, inspect the changes and verify before continuing, since `reconcile` writes nothing and never promotes partial work. Run it on resume and after compaction.
