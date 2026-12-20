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
- `toss` is null or `{"worktree", "branch", "base_commit", "handle", "review_sha256", "scopes", "owner_ruling", "overlaps", "tossed_at"}`. `scopes` is a list of literal entries, `overlaps` is the list of what the gate printed as warnings, each `{"line": "<slug> <task> <entry> meets <other> <entry>", "with": <the other slot's slug, or the other worktree's path>}` (empty when the plan met nothing; a board written before the key existed reads as empty, and one written before `with` holds bare strings, which name no one), and `owner_ruling` is null or the owner's words. It is written once.
- `merged` is null or `{"commit", "at"}` plus `verified` (what was re-run on the merged tree, only when `--verified` was given), written once, and only on a slot that has a `toss`. `dropped` is null or `{"reason", "at"}`, written once. A slot is not both.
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
ocs state paralplan toss     [board] <slug> [--owner-ruling <text>] [--model <model>[:<effort>]]  # prints `<slug> tossed worktree=<path> handle=<handle>`
ocs state paralplan merged   [board] <slug> [--commit <sha>] [--verified <text>] # prints `<slug> merged commit=<sha>`
ocs state paralplan drop     [board] <slug> --reason <text>
ocs state paralplan close    [board]                                             # prints the board path
```

Every write is validated, written through a temporary file and `os.replace`, and prints at most one line. A refusal is one line on stderr and a non-zero exit.

A value that starts with `--` must be written with `=`, as `start --slug <slug> --execute-flags=--fsd`: `--execute-flags --fsd` is read by argparse as another option and refused.

`start` is refused while a nonterminal board names the checkout (the refusal names it) and while a nonterminal fsd run of the checkout sits in the `fsd` directory beside the run root. Boards of other checkouts under the same state root neither block nor resolve.

`add` refuses a `--input` that is not a file, a repeated slug and a plan that another slot names. `planner` replaces the earlier handle. `ask` refuses a slot that is merged or dropped. `answer` refuses an unknown id and a question already answered. `deliver` refuses a slot with no answered, undelivered question. `drop` takes any slot not merged, including a tossed one, and `close` is refused while a slot is neither merged nor dropped, naming each.

Every write to a board is serialised by `board.lock`, a file beside `state.json` and no part of the board, and `start` by `.start.lock` in the run root, so parallel commands never lose a write. A command that takes both takes `toss.lock` first.

A dropped or merged slot waits on nobody: its open and undelivered questions appear in no list.

## The toss gate

`toss` runs these steps in order and stops at the first refusal, except that steps 4 and 5 are reported together: a refusal at step 4 or 5 also prints the overlaps found as warnings. It writes the board only after `toss.sh` succeeds, so a failed toss leaves the board as it was. It holds an exclusive lock on `toss.lock`, a file beside the board's `state.json` and no part of the board, from step 1 through the record, so a second toss started meanwhile waits and then sees the first slot as executing.

1. The slot is not dropped, merged or tossed, and `ORCA_TERMINAL_HANDLE` is set, since without it nothing reports back. An empty `--owner-ruling` is refused here too. Exit 2.
2. Approval: at least one ralplan run names the plan, none is nonterminal, the latest receipt is `completed` and its review hash is the plan's current one. This is `approved`'s rule plus "a run exists". Exit 2.
3. The plan is committed: tracked with nothing uncommitted, or untracked and ignored (a project that ignores `.agents/` would otherwise refuse every toss). Exit 2.
4. Every scope line of the plan is readable, as below. Exit 3 unless `--owner-ruling` is given, which lets the toss go on with the entries that did read. Step 5 is computed over those entries even when step 4 refuses, and its overlap lines are printed as warnings before the refusal, so one refusal shows everything about the toss. A toss that a ruling let through over a missing or unreadable scope line records `.` (the whole tree) among its `scopes`: this is a conservative reading and not part of the plan's text. Nothing is known of what that slot will write, so it meets every later plan until it is merged or dropped.
5. A scope entry that meets anything executing, compared with execute's own `_scopes_collide`, is a warning and not a refusal: one stderr line `warning: <slug> <task> <entry> meets <other slug or worktree path> <entry>` for each collision, and the toss goes on (exit 0). Each line, without `warning: `, is recorded with who it met in `toss.overlaps`, and `merged` then asks for `--verified` from the slot of the pair that merges second. Anything that could not be read is still a refusal, exit 3, one line `<slug> cannot rule out an overlap: <what>` for each, unless `--owner-ruling` is given: there the overlap is unknown and not known to merge. The ruling is the owner's words for this toss, stored on it, and covers no other.
6. `toss.sh <plan> --execute [--lead] --name <slug> [--flags <execute_flags>] [--model <model>]`, with `--lead` unless `execute_flags` names `--executor`, runs in the checkout with its stderr passed through. A non-zero exit is returned as it is.
7. The record is written: `worktree` and `handle` from `toss.sh`'s output, `branch` from the worktree, `base_commit` as this checkout's `HEAD` before the toss, `review_sha256` and `scopes` from the plan, `owner_ruling`, `overlaps` from step 5, `tossed_at`. If `toss.sh` succeeded but printed no worktree or handle, or the worktree's branch cannot be read, `toss` exits 1 with the board unchanged and the worker running. No command records a toss for a worker that is already running, so the lead drops the slot or asks the owner, and the worktree is compared as an outside worktree once its execute run starts. A second `toss` of the same slot would launch another worker.

A scope line is a line that, after an optional list marker (`-`, `*`) and optional `**`, starts with `scope` (any case) and a colon, inside or outside the emphasis, as in `- **scope:** `a`, `b`` or `Scope: `a`, `b`.`. Its entries are the backtick spans of the line, and each must pass execute's `_scope_entry_problem` and be neither an absolute path (or start with `~`) nor have a `..` part, since a footprint holds repository-relative paths. An entry that does not, or a line with no span, is named with its task (the nearest preceding `###` heading) and is not silently dropped. A plan with no scope line is also stopped at step 4.

What is executing is read from the board and the repository, never from mail or Orca:

- a slot whose `toss` is set and which is neither merged nor dropped, and
- any other worktree of the repository (`git worktree list --porcelain`), not this checkout and not a slot's, that holds a live execute run under `<worktree>/.agents/kein/runs/execute/`, or a completed execute receipt while its branch has commits `HEAD` lacks.

Each one's footprint is the union of its `toss.scopes` (slots only), the `scope` of every task of its live execute runs, the files its branch changed since `base` (the slot's `base_commit`, or the merge base with `HEAD` for an outside worktree; `git diff --name-only --no-renames`, so both sides of a rename count), and what `git status` reports in the worktree. Paths under `.agents/kein/runs/` are an execute run's own ledger and are left out, so a plan scoped `.agents/kein/` is not stopped by a slot whose only change there is its ledger; any other path under `.agents/` counts. A closed run's receipt keeps no scope, so the branch diff is what still shows what it wrote. Only an absent path is no run: a path under `runs/execute` that `stat` or listing refuses (a permission error, say) is as unreadable as a state that is not JSON, and the line names that path. An execute state that cannot be read or has no readable task scopes, a branch git cannot find, or a worktree git cannot report on stops the gate with exit 3 naming it. A worktree is skipped as gone only when its directory is absent, and then only unless its branch has commits `HEAD` lacks: then what it ran is unknown, and the gate stops with exit 3 naming it and suggesting `git worktree prune` or a merge. A worktree whose directory the filesystem refuses to show stops the gate the same way, since it may hold a live run, and one that git marks `prunable` while its directory exists is read like any other worktree. `git worktree list` failing is likewise an unreadable line, not an immediate refusal. An fsd run that has not reached execute holds no execute run, and the checkout itself is never compared with itself.

`merged` refuses a slot that was never tossed, is merged or dropped, and a branch that no longer exists or has no commit beyond `base_commit` (its tip is `base_commit` or an ancestor of it). Without `--commit` the branch tip must be an ancestor of `HEAD`. With `--commit <sha>` (for a squash merge) that commit must be in `HEAD`'s history and must not be `base_commit` or an ancestor of it, so a stale SHA from before the toss cannot take an executing slot out of the set. It must also change at least one file that the branch changed since `base_commit` (`git diff --name-only --no-renames <base_commit>...<tip>`, against the commit's own diff from its first parent), so a sibling slot's merge is not taken for this one's. That is a guard against a wrong commit and not a proof that the commit carries the branch. `merged` also refuses, naming the run, while `<toss.worktree>/.agents/kein/runs/execute/` holds a nonterminal execute run, since that run's remaining scopes would stop counting, and naming the path when something there cannot be read, since nothing then shows that the run ended. Merge order is not toss order and only the later toss records an overlap, so the slot that merges second owes the re-run: a slot is refused last (exit 2, naming the lines) unless `--verified <text>` says what was re-run on the merged tree and that it passed, when one of its own overlaps names a slot already merged, when an already merged slot's overlap names it, when an overlap names a worktree that is no slot of this board (which never merges here), or when an overlap is a bare string from an older board. The slot that merges first, one with no overlaps and one whose partner was dropped owe nothing. An empty `--verified` is refused for any slot. It records `{commit, at}`, where `commit` is the branch tip or the resolved `--commit`, plus `verified` when the option was given.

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

Notices that `plan_runs` raises for an unparsable state it skipped go to stderr, once each. The `unattached` scan notices a ralplan state it cannot read or parse in the same way, since that state may be a live run of this checkout.

`questions` prints `open` then `answered, not delivered`, each followed by its slugs and, under each, one `  Q<n> <text>` line (answered ones end ` => <answer>`), with whitespace collapsed for display and the stored text untouched.
