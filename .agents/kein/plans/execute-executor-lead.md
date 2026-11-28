# `execute --executor lead`: the lead may implement a task itself

Status: Draft — executable as written. The owner's decisions below are fixed, including the four rulings on the earlier Open Questions (the run-level flag recorded at `start` and enforced by `dispatch`, corrections unrecorded per round, new-files-only scopes delegated, the open.md thread kept open), and every mechanical choice is settled from the code; no question is open.

## Outcome and boundaries

`/kein:execute --executor lead` gives the lead a run-level permission, not a mandate: per task it either implements the task itself or delegates it to one native `kein:executor`. `start` records the permission, and it is fixed for the run's whole life the way `--primed` is. A lead-implemented task is taken through `ocs state execute dispatch` with at least one citation of a file in its scope, and `dispatch` refuses that on a run started without the permission. The task and the completed receipt carry the citations, and the receipt carries the run's permission. Review, self-verification evidence and acceptance work exactly as today.

Owner decisions, fixed (supplied by the task, not reopened here):

1. `--executor lead` is a permission. A delegated task goes to a native `kein:executor`; `lead` does not combine with `codex`.
2. Review is unchanged: lanes stay fresh and independent of the executor. The `fresh`/`independent` checks in `_validate_task` (`plugin/skills/execute/scripts/state.py:927-942`) and the user-wide lead layer already hold this, so no new prose restates review independence.
3. A lead-implemented task's self-verification is the lead running the task's verification path and recording it with `ocs state execute submit`. The evidence is the command and exit code bound to the fingerprint, not who wrote the change.
4. No numeric threshold anywhere: no file counts, line counts, or definition of a "light task".
5. Evidence check, for a trial of a run or two: `dispatch`, when taking a task as lead-implemented, requires at least one citation (`path` or `path:line`) that exists and falls inside that task's scope. It refuses otherwise and records the citations on the task, so the receipt carries them. A task the lead would take without citations is delegated instead.
6. Out of scope: `--planner lead` for ralplan/plan (held in `.agents/docs/skills/ralplan/open.md:10`) and fsd stage-flag routing (a separate plan).
7. `start` records `--executor lead`, fixed for the run's whole life like `--primed`, and `dispatch --lead` refuses on a run started without it.
8. Corrections are not recorded per round. `lead_citations` records who took the task at dispatch. The reopen trigger is in "What the trial reads".
9. A task whose scope holds only new files has nothing citable, so it is delegated.
10. The open.md demonstration thread is updated and stays open (task-002).

Non-goals: no change to `agents/`, `plugin/agents/` or `plugin/agents.json`, since `kein:executor`'s role text does not change. Delegated tasks behave as today. No change to `review-contract.md`, because the collision with its `fixed` disposition is named in `lanes.md` (task-002). `start` does not record `claude` or `codex` for `--executor`: lanes.md's "the Executor's vendor is not recorded" still holds for vendors.

## Repository evidence the design rests on

- Today no script parses `--executor`. It appears only in prose: `plugin/skills/execute/SKILL.md:4` (`argument-hint`), `SKILL.md:29` (the line that routes a run to `lanes.md`), and `plugin/skills/execute/references/lanes.md:8,15,21`. Of the invocation's flags, `start` takes only `--primed` and `--max-rounds` (`state.py:2676-2679`; `SKILL.md` Entry step 4 tells the lead to pass them).
- `primed` is the precedent for a run-level flag fixed at `start`, and each place that carries it is a place the new key follows:
  - `start` writes it only when set (`state.py:2070-2071`).
  - It is optional in `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL` (`state.py:73-74`), so a state or receipt without it still validates.
  - `_validate_run_options` holds it to one value (`state.py:1035-1041`).
  - `validate_transition` refuses changing it on a nonterminal transition (`state.py:1336-1338`) and requires the completed receipt to carry it as the run held it (`state.py:1539-1541`).
  - `close` copies it into the receipt (`state.py:2620-2622`).
  - The aborted receipt does not carry it (`ABORTED_OPTIONAL`, `state.py:82`).
- `dispatch` takes `nargs="+"` task ids (`state.py:2692-2695`) and is used with several ids at once to start disjoint tasks together (`dev/libexec/check-execute-state:726,736`, the `dispatch-collisions` section). Every other call site passes one id.
- A task's scope is the ledger's `scope` list of literal paths or directories (`_scope_entry_problem`, `state.py:360-369`). Its content at dispatch is sealed as `dispatch_scope_fingerprint` (`state.py:95`), a map from each repository-relative path that exists under the scope to its content hash. `_scope_content_digest` (`state.py:301-319`) builds that map from `git ls-files` plus untracked-not-ignored files under `_scope_pathspec`, excluding the run ledger and anything that is not a regular file or symlink. `_autofill` fills the seal on every `pending -> implementing` candidate (`state.py:1760-1764`). `validate_external_state` re-derives it against the live tree on that same transition and refuses a mismatch (`state.py:1874-1878`), and that runs for `dispatch`'s own candidate because `dispatch` goes through `_promote`.
- The seal may change only on `pending -> implementing`, `parked -> pending` (`unpark` drops it, `state.py:2221`) and `parked -> withdrawn` (`withdraw` drops it, `state.py:2249`). The `seal_may_change` rule at `state.py:1463-1466` enforces this, and an initial checkpoint may not carry one at all (`state.py:1282-1283`). An accepted task keeps its seal.
- Optional task fields live in `TASK_OPTIONAL` (`state.py:105`), and the field-set check at `state.py:772-773` is what keeps a state written before a field existed loading and validating. That is the precedent for `blocking_roles`, `diverged_paths` and the legacy-seal reading (`_is_legacy_dispatch_seal`, `state.py:731-737`).
- The completed receipt's per-task summary is `ACCEPTED_TASK_FIELDS` plus `ACCEPTED_TASK_OPTIONAL` (`state.py:143-144`). It is projected in `close` (`state.py:2609-2614`), checked against an identical projection in `validate_transition` (`state.py:1575-1581`), and shape-checked at `state.py:1186-1199`. `fixed_findings` is the precedent for an optional summary key that appears only when the task has it. fsd's checks hand-build execute receipts without optional keys (`dev/libexec/check-fsd-state:291`, `dev/libexec/check-fsd-hooks:254`), and no fsd script reads `accepted_tasks`.
- `lanes.md`'s Recording section says "The Executor's vendor is not recorded, and putting it in the state would be a fact with no reader". This change records lead authorship, so that sentence has to name the exception (task-002).
- The REVISE `fixed` disposition ("the lead reads that diff") is at `review-contract.md:52`, `SKILL.md` Task Loop step 7 and the comment at `state.py:873`.
- `plugin/skills/execute/references/state-schema.md` is 9267 bytes. The 7680-byte figure is an unenforced note (`.agents/docs/skills/execute/open.md:45`), and nothing in `dev/` or `plugin/` checks it.
- `SKILL.md` injects `ocs state execute --help` into every run at entry. That output shows each subcommand's top-level `help=` string, not its arguments, so a flag's own help appears only under `dispatch --help`.
- `dev/libexec/check-execute-state` registers sections in `SECTIONS` (`:5759-5791`). A standalone section builds its own repository with `_seeded_repo` and `_start_lane` (`:217-249`), and `--only <name>` runs one section plus its declared dependencies. The header comment at `:12` lists every standalone section by name.

## Settled design (mechanical choices, from the evidence above)

**The run-level permission.** `start` gains `--executor`, with `choices=("lead",)`.

- `start` takes the flag spelled as the invocation spells it, so the lead passes `--executor lead` through as it passes `--primed`.
- `--executor claude` and `--executor codex` are refused by argparse. Those are lane routing the lead performs, and recording them would contradict lanes.md's "the Executor's vendor is not recorded". `SKILL.md` Entry step 4 names only `--executor lead` as passed to `start`.
- `start` writes the run key `"executor": "lead"` only when the flag is given, exactly as it writes `primed`.
- The key follows every place `primed` is carried (evidence above):
  - It is added to `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL`.
  - `_validate_run_options` refuses any value but `"lead"`.
  - It is added to the `("primed", "max_rounds")` loops in `validate_transition`, both the nonterminal freeze and the completion projection.
  - It is added to `close`'s copy loop.
  - The aborted receipt does not carry it, as it does not carry `primed`.
- A state or receipt without the key is a run without the permission and validates as before.
- The permission is held by the state machine at two points:
  - `dispatch --lead` refuses, with no write, on a state that lacks the key. The message says the run was not started with `--executor lead`, so the task is delegated.
  - `validate_state` refuses any task carrying `lead_citations` in a payload without the key, both in a nonterminal state and in a completed receipt's `accepted_tasks`. A hand-written checkpoint therefore cannot attach citations on a run that never had the permission either.

**Argument shape.** Delegated dispatch is unchanged and still takes several ids. Lead dispatch is:

```text
ocs state execute dispatch <state.json> <task-id> --lead --cite <path[:line]> [--cite <path[:line]>]...
```

- `--lead` with more than one task id is refused, so the citations bind to exactly one task. Several ids exist to start disjoint executors together. The lead implementing two tasks at once is not that kind of concurrency, and a per-task form would complicate the parser for a case with no use.
- `--lead` with no `--cite` is refused. The message says to delegate the task instead, which is decision 5's "refused, delegated instead".
- `--cite` without `--lead` is refused, so citations never sit on a delegated task.
- `--cite` is repeatable (`action="append"`).
- A leading `./` is stripped. Duplicate citations are refused.

- On a run whose state lacks `"executor": "lead"`, `--lead` is refused before any citation is read.

The top-level `help=` string of the `dispatch` parser stays byte-identical, since what `dispatch` does to a delegated task has not changed. `--lead` documents itself in its own argument help as needing a run started with `--executor lead`. The refusal, not the help placement, is what holds the permission.

**Inside the task's scope, and exists.** These reuse the seal and add no second notion of scope. A citation's path part must be a key of the task's own `dispatch_scope_fingerprint`: a regular file or symlink, tracked or untracked-not-ignored, under the task's scope, present at dispatch. The seal is checked live against the tree on that very transition (`state.py:1874-1878`), so membership in it is membership in the scope's content right now.

Consequences, all of which follow from the seal:

- A directory cannot be cited, because the seal holds only files.
- An ignored file cannot be cited.
- A file the task is going to create cannot be cited, since a citation points at something the lead read.
- A task whose scope holds only new files has nothing citable, so `--lead` is refused for it and the task is delegated (decision 9).

`path:line` parses as the last `:` followed by a positive decimal integer. Anything else is all path, so a malformed line suffix fails as a path not in scope. A line citation exists when `1 <= N <= lines`, where `lines = content.count(b"\n") + (1 if content and not content.endswith(b"\n") else 0)` over the file's bytes. A `path:line` on a symlink is refused.

**Where each check runs.**

- Shape and seal membership are checked in `_validate_task`, a pure check over the state. The task must carry a current-shape seal (`isinstance(seal, dict) and not _is_legacy_dispatch_seal(seal)`), and every citation's path must be a key in it. This holds at every later checkpoint, accepted tasks included, because the seal is frozen.
- The line range is checked in `validate_external_state` on `pending -> implementing`, beside the seal freshness check, since it needs the file.
- Both checks are on the checkpoint path, so a hand-written `checkpoint` candidate meets the same refusal as `dispatch`. The command adds the argument rules above and nothing else.

**The field.** `lead_citations` is an optional task key, a non-empty list of unique non-empty strings. Its presence records that the lead implemented the task. Its contents are the citations as given, after `./` normalization. Its absence means delegated, so no delegated or pre-change task changes shape. Example:

```json
"lead_citations": ["src/app.py:42", "src/app_test.py"]
```

- It follows the seal's lifecycle. It may change only where `seal_may_change` holds (`state.py:1463`): it is set or absent on `pending -> implementing`, and dropped wherever the seal is dropped. `unpark` and `withdraw` pop it beside `dispatch_scope_fingerprint`, and the next dispatch decides afresh.
- Every other transition carries it unchanged, correction rounds included. It records who took the task at dispatch, not who wrote each round (decision 8).
- No initial checkpoint can carry it, because it requires a seal.

**The receipt.** `ACCEPTED_TASK_OPTIONAL` gains `lead_citations`. `close` and the `validate_transition` projection add `"lead_citations": task["lead_citations"]` to an accepted task's summary exactly when the task carries it, mirroring `fixed_findings`. The receipt's summary check validates the shape when present. Withdrawn-task summaries do not carry it, since a withdrawn task has had it dropped.

**Older states.** Adding the key to `TASK_OPTIONAL` and `ACCEPTED_TASK_OPTIONAL` is the whole compatibility story: a state or receipt without the key validates as before. The evidence is the existing suite passing with no existing section's assertions edited.

**`state-schema.md`.** It gets three things:

- `[--executor lead]` on the `start` usage line;
- the one `dispatch` usage variant in the command list;
- one sentence saying that `start --executor lead` writes the run key `executor`, fixed for the run and carried into the receipt like `primed`, that `dispatch --lead` refuses without it, and that `lead_citations` is written by `dispatch` and carried into the receipt.

That is roughly 400 bytes, and nothing is shortened. The cap is unenforced and already exceeded, and trimming other wording is a separate edit that would need its own review.

**Prose.**

- In `lanes.md`, the lead section outranks `SKILL.md` Task Loop steps 1 and 3 (dispatching a `kein:executor`; capturing Executor self-verification), and nothing in `SKILL.md`'s Task Loop is edited.
- A delegated task's correction stays with an Executor, the original or a fresh native one. A lead-implemented task's correction is the lead's or a fresh native Executor's, as step 5 already allows. Neither is recorded per round (decision 8). A correction the lead wrote into a delegated task would bypass the dispatch-time check, which is why the prose keeps those corrections with an Executor.
- `SKILL.md` Entry step 4's "passing `--primed` and `--max-rounds <n>` here when the invocation named them — both are fixed for the run's whole life" names `--executor lead` with them. Everything else the permission changes is in `lanes.md`.

**Commits.** These are made per accepted task, never while a task sits between `submit` and acceptance (`SKILL.md` Task Loop step 7), with no push:

- task-001 as `feat(execute): ...`.
- task-002 and task-003 as `docs(execute): ...`.
- Each en/ko pair goes in the same commit.
- Provenance (that the owner chose this for a trial run or two) goes in the commit message body, not in any file (`plugin/prompts/standing-prompt.md`).

## What the trial reads

The owner tries this in a run or two, and the receipt is what the trial reads. It shows which tasks the lead took (`lead_citations`), what it cited, and the run's `executor`. The owner compares each lead-taken task's citations against that task's diff and review outcome.

Decision 8's reopen trigger belongs to this reading: reopen per-round recording when a trial run's transcript or ledger shows the lead correcting a delegated task itself, or handing a lead-taken task's correction to an Executor. The receipt would then misattribute that task's authorship.

## Tasks

Order: task-001, then task-002, then task-003. task-002's prose names the command task-001 lands, and task-003 describes what task-002 settles. The scopes are disjoint, but the order is the dependency.

Detectors used in the verification paths below, run from the repository root over the task's added lines, each expected to print nothing. `<files>` stands for the task's scope.

```sh
# hard-wrap candidates: an added prose line that is not a heading, table row, list item, fence, quote or blank, and does not end a sentence or a construct
git diff -U0 HEAD -- <files> | grep -E '^\+[^+]' | grep -vE '^\+(\s*$|#|\||\s*- |\s*\* |\s*[0-9]+\. |```|> )' | grep -vE '[.:;)`"*|]$'
# plan labels and provenance that belong in the commit message
git diff -U0 HEAD -- <files> | grep -E '^\+[^+]' | grep -nE 'task-00[0-9]|[Oo]wner decision|Decision [0-9]|\bS[0-9]\b|this plan|trial'
# model names in prompt prose (AGENTS.md)
git diff -U0 HEAD -- <files> | grep -E '^\+[^+]' | grep -niE 'opus|sonnet|haiku|gpt-|gemini'
```

`check-execute-state` timing: the full run takes about 4.5 minutes. Iterate with `--only` sections. Then make one full run and wait for it to finish. If the tool backgrounds it, wait for the completion notice and read its exit status. A backgrounded run that has not reported is not a result, and the task is not submitted on one.

### task-001: `start` records the permission, `dispatch --lead` records citations, and the receipt carries both

Scope: `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, `plugin/skills/execute/references/state-schema.md`.

Completion condition:

- `start` takes `--executor` with `choices=("lead",)` and writes `"executor": "lead"` only when it is given, so a run started without it has no `executor` key.
  - `executor` is in `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL`, and not in `ABORTED_OPTIONAL`.
  - `_validate_run_options` refuses any value but `"lead"`.
  - `validate_transition` refuses a nonterminal transition that adds, drops or changes it, and a completed receipt that does not carry it as the run held it. Both are done by adding the key to the existing `("primed", "max_rounds")` loops.
  - `close` copies it.
- `dispatch` implements the argument shape in Settled design.
  - `--lead` on a state without `"executor": "lead"` is refused, with no write, by a message saying the run was not started with `--executor lead` and the task is delegated.
  - `--lead` with two task ids, `--lead` with no `--cite`, `--cite` without `--lead`, and a duplicate citation are each refused with a non-zero exit, a message naming the rule, and no write: the state's `revision` is unchanged.
  - The `--lead`-without-`--cite` message tells the lead to delegate the task instead.
  - The `dispatch` parser's top-level `help=` string is unchanged from HEAD.
- `lead_citations` is in `TASK_OPTIONAL`, and `_validate_task` refuses each of these:
  - a value that is not a non-empty list of unique non-empty strings;
  - a task carrying it with no seal or a legacy-shaped seal;
  - any citation whose path part is not a key of the task's `dispatch_scope_fingerprint`.
  - Each refusal names the task and the citation, and the not-in-scope message says a file the task creates cannot be cited.
- `validate_state` refuses a task carrying `lead_citations`, in `tasks` or in a completed receipt's `accepted_tasks`, when the payload has no `"executor": "lead"`.
- `validate_external_state` refuses on `pending -> implementing` a `path:N` outside `1..lines` by the line rule in Settled design, and refuses a `path:N` on a symlink.
- `validate_transition` refuses any change to `lead_citations` except where `seal_may_change` holds.
- `unpark` and `withdraw` drop `lead_citations` with the seal.
- `ACCEPTED_TASK_OPTIONAL` holds `lead_citations`. `close` and the `validate_transition` projection carry it exactly for tasks that have it, and the receipt summary check validates its shape.
- New comments follow the file's convention, giving mechanism beside the code and no incident history.
- No syntax newer than Python 3.9.
- `state-schema.md` gains exactly the three additions in Settled design, with nothing else changed.
- `check-execute-state` gains one standalone section, `lead-dispatch`. It is registered in `SECTIONS` with no dependencies and named in the header comment's list at `:12`.
  - `_start_lane` may gain an `executor=None` keyword passed through as `--executor`. That is the only edit to shared helpers, and its default leaves every existing caller's `start` call as it was.
  - Over its own repository the section starts a run with `--executor lead`. The run holds a task `ld-a` whose scope is `src/` with `src/a.py` (three lines) and `src/b.py` committed, a task `ld-new` whose scope is only `new/` (nothing there), a task `ld-del` that is delegated, and an ignored file under `src/`.
  - Over a second repository it starts a run without the flag.

  It proves:
  - the run key: the `--executor lead` run's first state has `state["executor"] == "lead"`, and the run started without the flag has no `executor` key and validates. `start --executor codex` is refused, and writes no state;
  - the permission: on the run without the flag, `dispatch <s> <task> --lead --cite <an in-scope file>` is refused with no write, and plain `dispatch` of the same task exits 0. A hand `checkpoint` there that sets `lead_citations` on `pending -> implementing` is refused;
  - the freeze: a hand `checkpoint` on the `--executor lead` run that drops or changes `executor` is refused;
  - accepted: `dispatch <s> ld-a --lead --cite ./src/a.py:3 --cite src/b.py` exits 0 and records `by_id(state, "ld-a")["lead_citations"] == ["src/a.py:3", "src/b.py"]`;
  - refused with no write: two ids; no `--cite`; `--cite` alone; a duplicate citation; `src/a.py:4`; `src/a.py:0`; a citation of `src/` (directory); the ignored file; `seed.txt` (exists, outside scope); `src/c.py` (in scope, does not exist); `ld-new` with any citation under `new/`. After that last refusal, plain `dispatch <s> ld-new` still exits 0;
  - a hand `checkpoint` that adds `lead_citations` to an already-implementing task is refused with the cannot-change message, and one that sets it on `pending -> implementing` with a path outside the seal is refused;
  - a lead-dispatched task parked and unparked has no `lead_citations` and validates; one parked and withdrawn likewise;
  - driven to `close` (reusing the completion helpers the `isolated-completion` or `close` section already uses), `[t.get("lead_citations") for t in receipt["accepted_tasks"]] == [["src/a.py:3", "src/b.py"], None]` in ledger order, with `ld-del`'s summary holding no such key, and `receipt["executor"] == "lead"`.
    - `validate` on the receipt exits 0.
    - A receipt hand-edited to drop or alter the lead task's `lead_citations` is refused by the projection check.
    - A receipt hand-edited to drop `executor` is refused, both by the completion projection and by the `lead_citations`-needs-`executor` rule.

Verification path:

- `dev/kein-dev check-execute-state --only lead-dispatch` exits 0, and so does `KEIN_ROOT="$PWD/plugin" /usr/bin/python3 dev/libexec/check-execute-state --only lead-dispatch` (Python 3.9).
- While iterating, also `--only dispatch-collisions,park-lifecycle,withdraw,close,isolated-completion,primed-acceptance,max-rounds,flow-pointer`. These are the neighbours of each edited code path, with the last three covering the run-option loops and `start`.
- Then one full `dev/kein-dev check-execute-state`, waited for, exit 0.
- `dev/kein-dev check-fsd-state` and `dev/kein-dev check-fsd-hooks` exit 0. They start execute runs and build execute receipts without the new keys.
- `git diff HEAD -- dev/libexec/check-execute-state` changes only the new section, `SECTIONS`, the header list, the defaulted `_start_lane` keyword, and three expected values that pin the shapes this task changes: `_section_close`'s `receipt_optional` set (gains `executor`) and the help-usage check's `start` and `dispatch` usage lines (gain `[--executor {lead}]`, and `[--lead] [--cite PATH[:LINE]]`). Because `_section_close`'s full-receipt fixture exists to prove a receipt carrying every optional part, that fixture is also started with `--executor lead` and its hand-built oracle receipt carries `"executor": "lead"`. No other existing assertion changes. This is the evidence that states and receipts without `executor` or `lead_citations` still load.
- `python3 plugin/skills/execute/scripts/state.py start --help` shows `--executor {lead}`, and `dispatch --help` shows `--lead` and `--cite`. `git diff HEAD -- plugin/skills/execute/scripts/state.py` shows no change to the `add_parser("dispatch", help=...)` line.
- The three detectors over `state-schema.md` print nothing.

Rationale: decision 7's run-level permission, carried the way `primed` is, and decision 5's evidence check and record, reusing the seal as the scope's single definition.

### task-002: the skill prose routes `--executor lead` and says what the lead does under it

Scope: `plugin/skills/execute/SKILL.md`, `plugin/skills/execute/references/lanes.md`, `.agents/docs/skills/execute/open.md`.

Completion condition:

- `SKILL.md`:
  - The `argument-hint` reads `[--executor claude|codex|lead]`.
  - The References line at `:29` routes a run to `lanes.md` when the invocation names a vendor for a lane or `--executor lead`, naming `--executor lead` among its examples.
  - Entry step 4 names `--executor lead` beside `--primed` and `--max-rounds <n>` as passed to `start` when the invocation named it, all fixed for the run's whole life.
  - Nothing else in `SKILL.md` changes.
- `lanes.md`, Roster and opening:
  - The opening's "only when the invocation names a vendor" includes `--executor lead`.
  - The Roster's first sentence no longer says `--executor` takes a comma-separated list. `--executor` takes exactly one value, `claude`, `codex` or `lead`, so `lead` never combines with `codex`.
  - The table gains the row `--executor lead`: the lead implements a task itself or delegates it to a native `kein:executor`.
  - The paragraph at `:21` that says `--executor <vendor>` "takes exactly one vendor" stays true. It is reworded to "one value" where it speaks of the flag, and kept about `ocs team` where it speaks of concurrency.
- `lanes.md`, a section for the lead as implementer, stating:
  - (a) under `--executor lead` this section outranks `SKILL.md` Task Loop steps 1 and 3;
  - (b) per task the lead implements or delegates, and a delegated task goes to one native `kein:executor`;
  - (c) the mechanism clause beside that rule, verbatim: "Delegation saves the lead the executor's exploration and trial runs; once the lead has read every file in the task's scope, the exploration is spent, and what delegation would still save is the edit and its verification output.";
  - (d) the lead takes a task with `ocs state execute dispatch <state.json> <task-id> --lead --cite <path[:line]>...`, citing files in the task's scope it read, and a refusal means the task is delegated. That includes the refusal on a run not started with `--executor lead`. A scope of only new files has nothing to cite;
  - (e) the lead's self-verification is running the task's verification path and recording it with `submit`, as an Executor's is;
  - (f) a delegated task's correction stays with an Executor, original or fresh native, while a lead-implemented task's correction is the lead's or a fresh native Executor's. The mechanism beside it: the citation check runs at dispatch only, so a correction the lead writes into a delegated task would carry no record;
  - (g) the collision with the `fixed` disposition, named: under lead authorship the author reads its own fix, and no new rule follows, because the final audit re-reads the whole change.
  - The section adds no sentence about review independence, a number, or a size threshold.
- `lanes.md` Recording: the "Executor's vendor is not recorded" paragraph names the exception where it stands. The run's permission (`executor`) and lead authorship (`lead_citations`) are recorded and carried into the receipt. The permission is recorded because `dispatch --lead` reads it. Authorship is recorded because its reader is whoever later judges whether the lead's choice to implement held. Acceptance still judges the worktree, not its author. The vendor stays unrecorded.
- `.agents/docs/skills/execute/open.md`: the thread "A demonstration the lead runs has to leave files, because the verifier can only check files" stays open, since its options are undecided and adding a rule is `/kein:deliberate`'s call. It gains one paragraph saying that `--executor lead` makes the lead the author of more artifacts quoting its own tool output, and its **Reopen when** also triggers on the first `--executor lead` run whose verifier blocks on such a quote.

Verification path:

- `grep -n 'lead' plugin/skills/execute/SKILL.md` shows the hint, the References line and Entry step 4.
- `grep -nF 'once the lead has read every file in the task' plugin/skills/execute/references/lanes.md` hits once.
- `grep -n 'comma-separated' plugin/skills/execute/references/lanes.md` no longer pairs it with `--executor`.
- `grep -n 'not recorded' plugin/skills/execute/references/lanes.md` shows the exception beside it.
- `grep -n 'reads that diff\|its own fix' plugin/skills/execute/references/lanes.md` shows the named collision.
- `git diff HEAD --stat -- agents plugin/agents plugin/agents.json plugin/skills/execute/references/review-contract.md` is empty.
- `claude plugin validate plugin --strict` exits 0.
- The three detectors print nothing over `SKILL.md` and `lanes.md`. Over `open.md`, which is a record and not a standing prompt, only the model-name and hard-wrap detectors apply.

Rationale: decisions 1 to 3 and 7 to 10, written as a standing prompt (mechanism beside the rule, the collision named once), plus scope item C.

### task-003: the human docs name `--executor lead`

Scope: `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/cross-vendor.md`, `docs/ko/guides/cross-vendor.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`.

Completion condition:

- `reference/skills.md` (en and ko): the table row at `:17` and the usage line at `:49` read `[--executor claude|codex|lead]`. The paragraph at `:53` says that under `--executor lead` the lead may implement a task itself, citing files in its scope it read, or delegate it to `kein:executor`, and that review stays independent. The "the executor changes the code" sentence at `:55` allows for the lead.
- `guides/cross-vendor.md` (en and ko): the flag table is left as vendor flags. The details list gains one bullet saying `--executor lead` is not a vendor: it lets the lead implement a task itself, does not combine with `codex`, and is described in the skills reference.
- `guides/workflows.md` (en and ko): the flags sentence at `:54` names `--executor lead` apart from the flags that move lanes to Codex.
- Each Korean file says what its English counterpart says, at the same place.

Verification path:

- In each of `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`, `grep -cF 'executor claude|codex|lead'` gives 1 (the usage line) and `grep -cF 'executor claude\|codex\|lead'` gives 1 (the escaped table row).
- `grep -n -- '--executor lead' docs/{en,ko}/guides/{cross-vendor,workflows}.md` hits in all four.
- `git diff HEAD --stat -- docs` lists all six files.
- The model-name and plan-label detectors over the six files print nothing. The hard-wrap detector prints nothing, or only table rows already excluded by its pattern.

Rationale: AGENTS.md pairs docs/en with docs/ko in one commit. The human reference has to match the flag the skill now takes.

## Verification at the end

From the repository root, after task-003:

- `dev/kein-dev check-execute-state`: the full run, waited for, exit 0.
- `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-hooks`.
- `claude plugin validate plugin --strict`.
- `git status --short` is clean after the three commits.
- `git log --oneline -3` shows one `feat(execute)` and two `docs(execute)` commits.

No mutation proof is owed up front. A reviewer who cites a check as too weak in a `BLOCK` gets its mutant shown red on `--only lead-dispatch`, on a scratch copy of `plugin/` with `KEIN_ROOT` pointed at it, and the full suite still runs once at the end.

## Pre-mortem

- **S1: the lead cites a file it never read, and the task goes through on a token citation.** Caught by: task-001's receipt assertion, which puts the citations where a later reader can compare them against the change · Prevented by: None, since decision 5 accepts that the check cannot see reading · Acts on: n/a · Residual: citations prove existence inside the scope, not reading. The record makes the choice reviewable after the run, which is what the trial measures.
- **S2: a live run started before this change stops validating once it lands.** Caught by: task-001's full-suite run with no existing section's assertions edited, plus `check-fsd-state` and `check-fsd-hooks` · Prevented by: `executor` added only to `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL`, and `lead_citations` only to `TASK_OPTIONAL` and `ACCEPTED_TASK_OPTIONAL` · Acts on: the field-set checks at `state.py:772-773` and `:1188` and the run-level ones over the `*_OPTIONAL` sets, which subtract the optional set before comparing, so an absent key leaves the comparison as it was; and the `("primed", "max_rounds")` loops, where an absent key on both sides compares equal · Residual: None.
- **S3: a hand-written checkpoint attaches citations the command would refuse.** Caught by: task-001's hand-`checkpoint` refusals, on the `--executor lead` run and on the run without it · Prevented by: seal membership in `_validate_task`, the `lead_citations`-needs-`executor` rule in `validate_state`, and the `seal_may_change` and run-option freezes · Acts on: the task's own `dispatch_scope_fingerprint` keys, which `validate_external_state` re-derives from the live tree on `pending -> implementing`; the payload's `executor` key, which no nonterminal transition may change; and the predecessor's `lead_citations` on every other transition · Residual: a citation's line range is checked only on that transition, so an edit that later shortens the file leaves a recorded line past its end. That is accepted, because the record is of what existed at dispatch.
- **S4: `unpark` or `withdraw` on a lead-dispatched task wedges the run, because the seal is dropped while the citations stay.** Caught by: task-001's park/unpark and park/withdraw assertions · Prevented by: `unpark` and `withdraw` popping `lead_citations` beside the seal · Acts on: the candidate task those commands build, at `state.py:2221` and `:2249` · Residual: None.
- **S5: a lead in a run without the permission implements tasks itself.** Caught by: task-001's refusal of `dispatch --lead`, and of a hand checkpoint setting `lead_citations`, on the run started without the flag · Prevented by: the run key `executor`, written only by `start --executor lead` and frozen for the run · Acts on: the state `dispatch` loads, read before any citation, and every candidate `validate_state` checks · Residual: `start` trusts the lead to pass `--executor lead` only when the invocation named it, exactly as it trusts `--primed`. A lead that edits files without ever calling `dispatch --lead` leaves a delegated-looking task, which review still judges by its worktree.
- **S7: a lead-mode run starts without the flag, so every `dispatch --lead` is refused.** Caught by: task-002's grep for Entry step 4, and the refusal message naming the cause · Prevented by: Entry step 4 naming `--executor lead` beside `--primed` · Acts on: the `start` call the lead composes from step 4 · Residual: the run proceeds with every task delegated, which is today's behaviour. It is not a silent failure, because the refusal says why, and since the key is frozen the fix is a new run.
- **S6: the prose leaves a lead-mode run reading `SKILL.md` alone, or contradicts itself on recording.** Caught by: task-002's greps for the References route, the mechanism clause, the Recording exception and the named `fixed` collision · Prevented by: the explicit precedence sentence in `lanes.md` over Task Loop steps 1 and 3 · Acts on: `SKILL.md:29` and the Roster, Recording and lead sections of `lanes.md` · Residual: whether a lead actually reads the scope before citing is behaviour no check sees (S1).

## Open Questions

- None.
