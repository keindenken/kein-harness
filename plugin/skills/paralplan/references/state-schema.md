# paralplan board schema

One board per checkout, at `<ocs state-dir runs/paralplan>/<YYMMDD-HHMMSS>-<slug>/state.json`.

It holds only what no ralplan state holds: which plans belong to the board, owner questions and their answers, the Planner handle per plan, and each toss and merge.
Everything a ralplan state already says (lifecycle, phase, round, filed lanes, approval) is read from that state each time `status` runs and is never stored, so `validate_state` refuses a slot or board key it does not define.

## State

Every key is required unless marked.

```json
{
  "schema_version": 1,
  "workflow": "paralplan",
  "run_id": "261206-101500-sprint",
  "lifecycle": "active",
  "worktree": "/abs/checkout",
  "execute_flags": null,
  "slots": [{
    "slug": "boundary",
    "plan": "/abs/checkout/.agents/kein/plans/boundary.md",
    "input": {"reference": "/abs/checkout/.agents/kein/requirements/261206-boundary.md", "summary": null},
    "planner": null,
    "toss": null,
    "merged": null,
    "dropped": null
  }],
  "questions": []
}
```

- `lifecycle` is `active`, then `closed` with `closed_at` (a timezone-aware timestamp, present only on a closed board). A closed board takes no write.
- `worktree` is the checkout's canonical git top level.
- `execute_flags` is null or the string every toss passes to execute.
- A slug is lowercase kebab words and appears on one slot. A plan path appears on one slot. `plan` is absolute; ralplan runs are joined to the slot by its real path alone.
- `input` holds exactly one of `reference` (an absolute path to the requirements document) and `summary`.
- `planner` is null or `{"kind": "agent" | "codex" | "lead", "handle": <agent id or name | run directory | null>}`. A `lead` Planner has a null handle and the others a non-empty one.
- `toss` is null or `{"worktree", "branch", "base_commit", "handle", "review_sha256", "scopes", "owner_ruling", "tossed_at"}`. `scopes` is a list of literal entries and `owner_ruling` is null or the owner's words. It is written once.
- `merged` is null or `{"commit", "at"}`, written once, and only on a slot that has a `toss`. `dropped` is null or `{"reason", "at"}`, written once. A slot is not both.
- A question is `{"id", "slug", "text", "asked_at", "answer", "answered_at", "delivered_at"}`. `id` is `Q<n>`, minted as one more than the highest and never reused, and `slug` names a slot on the board. The last three are null until set; `answer` and `answered_at` are set together, `delivered_at` only after an answer, and the stamps never run backwards (asked, answered, delivered).
- A board is valid closed only when every slot is merged or dropped.

## Commands

`[board]` is optional. Without it a command resolves the one nonterminal board of the checkout it runs in, and refuses when there is none or several. With it, it is the board's `state.json` path or its directory.

```sh
ocs state paralplan start    --slug <slug> [--execute-flags '<flags>']           # prints the board path
ocs state paralplan add      [board] <slug> --plan <path> (--input <req.md> | --summary <text>)  # prints the plan's absolute path
ocs state paralplan planner  [board] <slug> (--agent <id or name> | --codex <run dir> | --lead)
ocs state paralplan ask      [board] <slug> --text <question>                    # prints Q<n>
ocs state paralplan answer   [board] <Q<n>> --text <the owner's answer>          # recorded verbatim, once
ocs state paralplan deliver  [board] <slug>                                      # marks that slot's answered questions delivered; prints their ids
ocs state paralplan questions [board]                                            # open, then answered and not delivered, grouped by slug
ocs state paralplan status   [board]
ocs state paralplan drop     [board] <slug> --reason <text>
ocs state paralplan close    [board]                                             # prints the board path
```

Every write is validated, written through a temporary file and `os.replace`, and prints at most one line. A refusal is one line on stderr and a non-zero exit.

A value that starts with `--` must be written with `=`, as `start --slug <slug> --execute-flags=--fsd`: `--execute-flags --fsd` is read by argparse as another option and refused.

`start` is refused while a nonterminal board names the checkout (the refusal names it) and while a nonterminal fsd run of the checkout sits in the `fsd` directory beside the run root. Boards of other checkouts under the same state root neither block nor resolve.

`add` refuses a `--input` that is not a file, a repeated slug and a plan that another slot names. `planner` replaces the earlier handle. `ask` refuses a slot that is merged or dropped. `answer` refuses an unknown id and a question already answered. `deliver` refuses a slot with no answered, undelivered question. `drop` takes any slot not merged, including a tossed one, and `close` is refused while a slot is neither merged nor dropped, naming each.

A dropped or merged slot waits on nobody: its open and undelivered questions appear in no list.

## Status

`status` prints one line per slot, `<slug> <stage> [<detail>] run=<ralplan state path relative to the checkout | none | unreadable>`. The stage is the first of these that holds:

- `dropped`, `merged`;
- `question` when an unanswered question names the slot (detail: the ids), and `answered` when an answer is not yet delivered (detail: the ids). On a tossed slot the detail goes on with `tossed handle=<handle>`;
- `tossed` (detail: `handle=<handle>`);
- otherwise the slot's ralplan state, read through ralplan's `plan_runs` and `approved` and `lane_reports.current_reports`: `drafting` with no run (and with a run still in `initializing`, `drafting`, `drafted` or `gathering_evidence`, the detail naming the phase), `reviewing r<N> filed <k>/<m>`, `revising r<N>`, `blocked r<N>` (with `interrupted` when the lifecycle or phase is), `approved` (the latest receipt is completed and `approved` returns none), `stale-approval` (completed, but the plan text changed), `aborted`, `unreadable <reason>` (ralplan's own refusal, such as a state that cannot be read or that may name this plan).

`run=` names the state of the run that decided the stage. `run=unreadable` marks a slot whose stage the board decided (a question, an answer, a toss) while its ralplan states could not be read. A board with no slots prints `no slots`.

After the slots come, in this order and each only when it has content:

- `unattached: <run id> <plan path>`, one per live ralplan run under the sibling `ralplan` run root whose `working_directory` resolves to this checkout and whose plan no slot names;
- `owner: Q3 Q5 | toss: boundary`, the open questions and the slots whose stage is `approved`, which wait on the owner;
- `lead: Q4 (boundary, tossed)`, the answered questions not yet delivered, which wait on the lead.

Notices that `plan_runs` raises for an unparsable state it skipped go to stderr, once each.

`questions` prints `open` then `answered, not delivered`, each followed by its slugs and, under each, one `  Q<n> <text>` line (answered ones end ` => <answer>`), with whitespace collapsed for display and the stored text untouched.
