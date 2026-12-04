# `ocs state execute` finds its run without a typed path

Status: Draft — executable as written. The owner set the direction (default run root from `ocs state-dir`, default state from the worktree's single nonterminal run, explicit paths unchanged, cwd not the first answer). The plan settles the two choices the code forces: how a leading state path is told apart from a task id, and how `state.py` reaches the resolver. The Open Questions are non-blocking.

report-to: term_4f01d201-c2da-4323-b5b0-95ae7d00c5d2

## Outcome

Every per-run `ocs state execute` command (`validate`, `reconcile`, `checkpoint`, `amend`, `dispatch`, `park`, `unpark`, `withdraw`, `submit`, `review`, `reconfirm`, `abort`, `close`) can be run without its `<state.json>`, and `check-worktree` and `start` can be run without the run root and worktree. The values left out are resolved the way `ocs state-dir` resolves the project. A command that names its paths behaves exactly as it does today. The reason is the token cost per call over a run (about 1,500 such invocations in the 2026-11-28..12-04 transcripts, each repeating a 20-30 token path), not correctness.

Non-goals: parsing `tasks.json` out of a plan; moving receipts out of `runs/`; changing the ralplan or fsd state machines; changing the lines fsd prints (see Decision D4); changing what an explicit `check-worktree <run_root>` scans (Open Questions).

## Evidence

Verified in the repository at `12b2130` (branch `dev`):

- **How the command is reached.** `plugin/bin/ocs` exports `KEIN_ROOT` and dispatches to `plugin/libexec/ocs-state`, which runs `python3 $KEIN_ROOT/skills/execute/scripts/state.py "$@"` with no argument rewriting. All the grammar lives in `main()` of `plugin/skills/execute/scripts/state.py` (argparse block at about lines 2937-3035; dispatch on `args.command` follows it).
- **The resolver.** `plugin/libexec/ocs-state-dir`: `KEIN_STATE_ROOT/.agents/kein`, then `CLAUDE_PROJECT_DIR/.agents/kein`, then `git rev-parse --show-toplevel` of cwd, then `${CLAUDE_CONFIG_DIR:-~/.claude}/kein` when no repository is in scope. It appends its argument and `mkdir -p`s the result. Its header records why cwd is not the first answer. `plugin/hooks/waiver-lock.py` already calls it by path from Python (`STATE_DIR_SCRIPT = PLUGIN_ROOT/libexec/ocs-state-dir`), so a Python caller has a precedent to follow.
- **Two meanings of "run root".** `start --run-root R` mints `R/<YYMMDD-HHMMSS>-<slug>/state.json` (`mint_run_dir`), and the docs give R as `ocs state-dir runs/execute` (`plugin/skills/execute/SKILL.md` Entry step 1, `references/state-schema.md` line 3 and the `start` line). `check-worktree <run_root> <worktree>`, however, calls `find_occupying_run`, which globs `run_root/execute/*/state.json`, so its argument is the parent, `ocs state-dir runs`. That is how `plugin/skills/cancel/SKILL.md` calls it (`check-worktree "$(ocs state-dir runs)" .`) and how `dev/libexec/check-execute-state` calls it (`run_root = repo/.agents/kein/runs`). `_promote` derives the same parent from the destination (`destination.parent.parent.parent` when the grandparent is named `execute`). `.agents/docs/skills/execute/open.md` (stage 1b) already records the ambiguity.
- **How an occupant is found.** `find_occupying_run` reads the per-worktree claim file first (`$TMPDIR/kein-execute-<uid>/<sha256(canonical root)>.lock`, which holds the state path of the last nonterminal checkpoint for that worktree and can point outside the run root), then scans the run root. It returns the first match, so it cannot report two. `canonical_worktree(path)` resolves the git top level and common dir.
- **Task ids are free strings.** `_validate_task` requires only a non-empty string `id`, and `_named_tasks` refuses unknown or repeated ids. Nothing stops an id from ending in `.json` or holding `/`.
- **Every explicit state path in the checks ends in `.json`.** `_start_lane` writes `.../execute/<run>/state.json`, other fixtures use `state.json` or `broken-state.json`, `dev/libexec/check-waiver-lock` uses `s.json`, and `start` prints `.../state.json`.
- **The help surface is pinned.** `EXECUTE_HELP` in `dev/libexec/check-execute-state` (about line 5327) holds each command's usage tail as words and is checked by section `legacy-commands`. `plugin/skills/execute/SKILL.md` embeds `ocs state execute --help` at entry, so the usage lines are what a lead reads first.
- **Who prints or parses these lines.**
  - fsd prints `ocs state execute abort <occupant> --reason ...` (`_execute_occupant_abort_command`, `plugin/skills/fsd/scripts/state.py` about line 1479), and its guard recovery prints `withdraw <run> <task-id>...`, `abort <run> ...` and `start --run-root <runs/execute> --slug <s> ... --worktree <root> ...` (`_guard_action`, about line 1866). `dev/libexec/check-fsd-flow` and `dev/libexec/check-fsd-hooks` parse those lines token by token and run them through a shim that calls `state.py` directly, without `ocs`.
  - The fsd `post-bash` hook (`plugin/skills/fsd/scripts/hook.py`) matches only `ocs validate interview ledger`, so execute command text means nothing to it.
  - `plugin/hooks/waiver-lock.py` matches the flag text `--waive-audit` anywhere in the command, whatever else the command holds.
  - `state.py` itself writes no `next_action` or `required_action` that contains an `ocs state execute` line.
- **Docs that show the lines:** `plugin/skills/execute/SKILL.md` (Amendment: `reconfirm <state.json>`; Task Loop step 4: `review <state.json> <task-id>`), `plugin/skills/execute/references/state-schema.md` (command index, lines 14-28; prose at lines 31 and 43), `plugin/skills/execute/references/lanes.md` line 31 (`dispatch <state.json> <task-id> --lead`), `plugin/skills/cancel/SKILL.md` (lines 32, 51, 61, 75, 76, 82), `plugin/skills/fsd/references/decision-policy.md` lines 34 and 44. `references/task-ledger-template.md` shows no command line. `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` name `check-worktree` and `close <state> --waive-audit` only inside the cancel description, which stays true (cancel keeps passing `<state>` to `close`). No eval case or role prompt holds one.

## Decisions

**D1 — Where the defaults come from.** `state.py` runs the resolver at `plugin/libexec/ocs-state-dir`, found from the script's own location (`Path(__file__).resolve().parents[3] / "libexec" / "ocs-state-dir"`), not from `KEIN_ROOT`. The check shims in `check-fsd-flow` and `check-fsd-hooks` run `state.py` with no `KEIN_ROOT` set, and a script-relative path cannot mix two harness trees. One call with `runs/execute` gives the execute run root E. The project P is E with its trailing `.agents/kein/runs/execute` removed. When the resolver fell back to the config home, the path has no `.agents/kein` segment and there is no project. The default worktree is `canonical_worktree(P)`. Alternatives considered: (a) mirroring the resolver in Python, as `plugin/skills/fsd/scripts/hook.py` `_state_base` does. Rejected because that would make a second copy that drifts, and the hook only mirrors because a hook has no reliable path to `ocs`, which does not hold for `state.py`. (b) Calling `ocs` from PATH. Rejected because PATH can name another harness tree (`plugin/bin/ocs` refuses to run in that case) and the shims have no `ocs`. Consequence: as `ocs state-dir` already does, defaulting creates `.agents/kein/runs/execute` when it is missing. That directory is under the fingerprint's excluded `LEDGER_PREFIX`.

**D2 — Default worktree, and why it is not cwd.** Where a worktree is left out (`start --worktree`, `check-worktree`'s second operand, and every per-run command's run lookup), it is the project P from D1, not cwd. So the order is the resolver's: `KEIN_STATE_ROOT`, then `CLAUDE_PROJECT_DIR`, then cwd's git top level. Because the default worktree and the default run root come from one resolver call, they cannot disagree when both are left out. When the caller names one and leaves the other out (for example `start --slug s --worktree <other>`), the explicit value is used as given, as today.

**D3 — Telling a leading state path from a task id.** Rule: **the first operand is the state path when it ends in `.json`. Otherwise every operand is a task id and the state is resolved.** For `checkpoint`, whose operands are both JSON files, the count decides: one operand is the candidate, two are state and candidate.
- After the split, each command's own arity still holds. `dispatch`, `park`, `unpark` and `withdraw` need at least one task id. `submit` and `review` need exactly one. `validate`, `reconcile`, `amend`, `reconfirm`, `abort` and `close` take no task id, so a single operand there is always the state. A missing task id is refused with a usage error that says a task id is missing. A `submit <x.json>` is never read as task id `x.json`.
- Alternatives considered:
  - (a) Treating the first operand as a state path when it names an existing file. Rejected: a typo'd path would turn into "no such task: <path>", and a task id that happens to name a file in cwd would be loaded as a state.
  - (b) Adding a `--state` option. Rejected because it does not remove the ambiguity: the positional state still has to become optional for the pathless form, and a second spelling of the same input is more surface to teach.
  - (c) Treating any operand that holds `/` as a path. Rejected because task ids like `api/auth` are plausible, and every explicit path observed already ends in `.json`.
- Accepted cost: a task whose id ends in `.json` cannot be named first in the pathless form. With an explicit state path first, every task id works as today.

**D4 — Resolving the default state.** This applies when the state is left out. The live runs for the default worktree W under E are collected from the same two sources `find_occupying_run` reads: the claim file's record, and a scan of `E/*/state.json`. A run qualifies when its `lifecycle` is in `NONTERMINAL_LIFECYCLES` and its `worktree.root` resolves to W. Duplicates are removed by resolved path.
- Exactly one → that is the state. The command then runs as if it had been typed, and its stdout prints that path as today.
- Zero → exit 1, nothing written. The message names W and E and says to pass the state path. When E holds terminal runs for W, it names the newest by run id with its lifecycle (for example `…/state.json is aborted`). When E holds live runs for other worktrees, it names each with its `worktree.root`. This is the case where the worktree resolves differently from where the run was stored.
- Two or more → exit 1, nothing written, every path named, and the message says to pass one explicitly (or end the extra one with `/kein:cancel`).
- No project (config-home fallback) or P is not a git worktree → exit 1, nothing written, and the message says no worktree was resolved and to pass the state path.
- A failure after the state was resolved by default starts with the resolved path, so the lead can tell which run refused. Explicit-path invocations keep their messages byte for byte.
- This shares its sources with `check-worktree`, so whenever exactly one run is live, bare `check-worktree` prints the same path a bare per-run command uses. A new helper that returns every match is needed, because `find_occupying_run` stops at the first. `find_occupying_run`'s own behaviour and callers do not change.
- Terminal runs are never a default, including for `validate` and `reconcile`. The owner's rule says "nonterminal". An explicit path still reaches a receipt.

**D5 — `check-worktree` and `start` defaults.**
- `check-worktree [run_root [worktree]]`: a left-out `run_root` is E's parent (`ocs state-dir runs`), because that is what the command scans today. A left-out worktree is the D2 default. One operand is the run root, as in today's order.
- `start`: `--slug` without `--run-root` and without a destination mints under E. `--worktree` without a value given falls back to the D2 default. `--run-root` without `--slug` and a destination together with `--slug` stay refused as today. With none of destination, `--run-root` or `--slug`, `start` is refused with a message that names `--slug`.

**D6 — fsd's printed lines stay as they are.** Every substituted path in them names a run fsd has already identified, and naming the exact run is the safer form for `abort` and `withdraw`. `check-fsd-flow` and `check-fsd-hooks` parse those lines by token, so dropping `--run-root <runs/execute>` from the guard recovery would mean editing those checks for a line printed once per recovery. Explicit paths keep working, so nothing there breaks. Left as an Open Question.

## Grammar after the change

What the usage lines must show. Brackets mean optional, and argparse may render the rest as it likes, provided the bracketed state stays visible in `--help`:

```text
validate   [state.json]
reconcile  [state.json]
check-worktree [run_root [worktree]]
start      [destination] [--run-root R] [--slug S] ... [--worktree W] ...
checkpoint [state.json] candidate.json
amend      [state.json] --reason ...
dispatch   [state.json] task-id [task-id ...] [--lead --cite ...]
park       [state.json] task-id [task-id ...] --question ...
unpark     [state.json] task-id [task-id ...]
withdraw   [state.json] task-id [task-id ...] --reason ...
submit     [state.json] task-id --verification F
review     [state.json] task-id --lanes F [--verification F]
reconfirm  [state.json] --lanes F
abort      [state.json] --reason ...
close      [state.json] [--waive-audit REASON]
```

## Tasks

### T1 — `state.py` resolves the run, the state and the worktree when they are left out

- **id:** `T1`
- **title:** state.py resolves the run, the state and the worktree when they are left out
- **scope:** `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`
- **completion_condition:** Every command in the grammar above accepts the left-out forms with the defaults, refusals and messages of D1-D5. Every explicit invocation produces the same exit status, stdout, stderr and state bytes as before. `dev/libexec/check-execute-state` has a standalone section `default-run-path` that proves both, and `EXECUTE_HELP` holds the new usage lines.
- **verification_path:**
  - `dev/kein-dev check-execute-state --only default-run-path` exits 0
  - `dev/kein-dev check-execute-state --only legacy-commands` exits 0
  - `dev/kein-dev check-execute-state` exits 0
  - `dev/kein-dev check-fsd-flow` exits 0, and likewise `dev/kein-dev check-fsd-hooks` and `dev/kein-dev check-fsd-state`
- **rationale:** The code and its check share one task. The help pin in `legacy-commands` fails the moment the usage changes, so neither half can be accepted alone.

The new section builds its own throwaway repositories and declares no dependency. It is added to `SECTIONS` and to the list of standalone sections in the file's header comment. Every subprocess passes an explicit `env`: `CLAUDE_PROJECT_DIR` and `KEIN_STATE_ROOT` are removed unless the case sets them, because the check may itself run inside a Claude session that has `CLAUDE_PROJECT_DIR` set. The section must assert:

Pass cases:
1. With `KEIN_STATE_ROOT=<A>` and cwd a subdirectory of A, `start --slug s --kind brief --summary x --tasks <file>` (no destination, `--run-root` or `--worktree`) exits 0. It prints `<A>/.agents/kein/runs/execute/<YYMMDD-HHMMSS>-s/state.json`, and the state's `worktree.root` equals `canonical_worktree(A)`.
2. Bare `check-worktree` prints that path in `occupying_state` and exits 1. `check-worktree <A>/.agents/kein/runs <A>` prints the same.
3. On that run, the pathless forms of `validate`, `reconcile`, `dispatch`, `park`/`unpark`, `withdraw`, `submit`, `review`, `amend --summary`, `checkpoint <candidate>` and finally `abort` each exit as their explicit forms do and print the resolved path on stdout where the explicit form prints it. The state moves as it would under the explicit form: task status, revision. For `close` (not at `final_audit`) and `reconfirm` (nothing to reconfirm), the pathless refusal's stderr equals the explicit refusal's stderr after the resolved-path prefix, and the state's bytes are unchanged.
4. cwd is not first: repositories A and B each hold one live run, `CLAUDE_PROJECT_DIR=<A>` and cwd is inside B. A pathless `dispatch <task>` changes A's state and leaves B's bytes unchanged. With `KEIN_STATE_ROOT=<B>` added, the same call reaches B.
5. With both variables unset and cwd a subdirectory of A, a pathless `validate` resolves A's run through git.
6. With an explicit state first, a task whose id ends in `.json` is dispatched (`dispatch <state> weird.json` exits 0).

Refusal cases. Each must exit non-zero, write no state (bytes and file list under the run root unchanged) and name what the case says:
7. Zero runs: a pathless `dispatch t` in a repository with no run names the run root and says to pass a state path. No `state.json` is created.
8. Only terminal: after case 3's `abort`, a pathless `validate` names the aborted receipt and `aborted`. The explicit `validate <receipt>` still exits 0.
9. Two live runs for one worktree (fixture: a second nonterminal state for the same worktree written beside the first): a pathless `dispatch` names both paths, and neither file changes. Bare `check-worktree` still exits 1. Its output stays as today: one path.
10. The worktree differs from the stored run: E holds a live run whose `worktree.root` is another repository (started with an explicit `--worktree`). A pathless call from A's context refuses as zero-match and names that run with its worktree root.
11. No project: both variables unset, cwd outside any repository and `CLAUDE_CONFIG_DIR` pointed at a scratch directory. A pathless `validate` says no worktree was resolved.
12. Arity: a pathless `dispatch weird.json` is read as a state path and refused for a missing file, not dispatched. `submit <state.json>` with no task id gives a usage error that names the missing task id, not "no such task". `dispatch` with no operands and `checkpoint` with three operands are refused.
13. `start`: destination together with `--slug`, and `--run-root` without `--slug`, keep today's refusals. `start` with none of the three names `--slug`.

**RED proof.** The reviewer picks which refusal cases to mutate. At minimum: (i) a resolver that returns the first live run instead of refusing two (case 9 must fail), and (ii) a resolver that puts cwd ahead of `CLAUDE_PROJECT_DIR` (case 4 must fail). Run each with `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/check-execute-state --only default-run-path`, never through `dev/kein-dev`, which overwrites `KEIN_ROOT` (AGENTS.md).

Stop rule: if the full `check-execute-state` fails in any section other than `legacy-commands` before `EXECUTE_HELP` is updated, an explicit invocation changed behaviour. Fix that before anything else; do not adjust the failing section.

### T2 — The waiver lock still guards a pathless `close --waive-audit`

- **id:** `T2`
- **title:** the waiver lock still guards a pathless close --waive-audit
- **scope:** `dev/libexec/check-waiver-lock`
- **completion_condition:** The check holds two more cases on the pathless spelling `ocs state execute close <FLAG> "r"`. It is refused with no token, and allowed once, then refused, with a token from `/kein:cancel --complete`. `plugin/hooks/waiver-lock.py` is unchanged.
- **verification_path:**
  - `dev/kein-dev check-waiver-lock` exits 0
  - `git diff --exit-code -- plugin/hooks/waiver-lock.py` exits 0
- **rationale:** The hook matches flag text, so the new spelling should already be guarded. This pins that, so a later hook that keys on a state path cannot open a pathless bypass. The flag stays spelled through `$FLAG`, as the file requires, so the session running the check is not itself blocked. Independent of T1.

### T3 — Skill docs teach the pathless forms

- **id:** `T3`
- **title:** skill docs teach the pathless forms
- **scope:** `plugin/skills/execute/SKILL.md`, `plugin/skills/execute/references/state-schema.md`, `plugin/skills/execute/references/lanes.md`, `plugin/skills/cancel/SKILL.md`
- **completion_condition:**
  - `state-schema.md`'s command index shows the state, run root and worktree as optional, matching T1's `--help`.
  - One short paragraph says what a left-out value resolves to (the `ocs state-dir` order, not cwd) and when to pass the path anyway: two live runs, a run stored for another worktree, a terminal receipt, or a task id ending in `.json` named first. Line 31's "prints the state path, which every later per-run command takes" says the path may be left out.
  - `SKILL.md`'s `reconfirm`/`review` lines and `lanes.md`'s `dispatch --lead` line use the pathless form.
  - `cancel/SKILL.md`'s three `check-worktree "$(ocs state-dir runs)" .` lines become bare `ocs state execute check-worktree`. Its `abort <path>` and `close <state>` lines keep their explicit paths, because cancel acts on runs it has named.
  - `docs/en` and `docs/ko` are not touched, because no line there changes meaning.
- **verification_path:**
  - `grep -n "<state.json>" plugin/skills/execute/SKILL.md plugin/skills/execute/references/lanes.md` prints nothing
  - `grep -n 'check-worktree "\$(ocs state-dir runs)" \.' plugin/skills/cancel/SKILL.md` prints nothing
  - `claude plugin validate plugin --strict` exits 0
  - `dev/kein-dev check-execute-state --only legacy-commands` exits 0
  - A reviewer reads each changed line against T1's actual `ocs state execute <command> --help` output, and runs bare `check-worktree` once in a scratch repository to confirm it behaves as the cancel text now says
- **rationale:** Depends on T1. The lead reads these lines every run, so they are where the token saving is realized. Separate from T1 because a reviewer can reject the prose while approving the code.

Order: T1 and T2 are independent and may run in parallel (disjoint scopes). T3 waits on T1's acceptance.

## Risks

- **The run that executes this plan uses the state machine it is changing.** If the lead's `ocs` resolves to this checkout's `plugin/` (a `--plugin-dir` session), `state.py` changes under the live run when T1 lands. Mitigation: explicit invocations are held unchanged by T1's completion condition and by the full check. The lead keeps passing explicit paths for this run's own commands.
- **Python version drift in argparse usage text.** `EXECUTE_HELP` compares words, and an optional positional before a variadic one renders differently across versions. Mitigation: run `dev/kein-dev check-execute-state --only legacy-commands` under the macOS system `/usr/bin/python3` (3.9) as well as the default `python3`. If they disagree, pin the usage with an explicit `usage=` on the subparser rather than loosening the check.
- **A stale claim file points at a live run in another run root.** D4 counts it, as `check-worktree` does. Cases 9 and 10 cover the refusal paths. Accepted: a claim-named run that is the only live one for W is used even when it is stored outside E, which matches what `check-worktree` reports.
- **Hidden coupling through fsd's import of the execute module** (`plugin/skills/fsd/scripts/state.py` calls `_execute._scope_parts` and related helpers). Mitigation: T1 runs the three fsd checks. Helper names fsd imports must not change.

## Open Questions

- Should an explicit `check-worktree <runs/execute> <worktree>` also scan `runs/execute/*/state.json`? Today it scans only `runs/execute/execute/*` and finds a run through the claim file alone. Fixing it changes an explicit invocation, which the owner ruled out for this change. It matters because the docs name `runs/execute` as "the run root" while `check-worktree` wants `runs`. Tracked in `.agents/docs/skills/execute/open.md` (stage 1b).
- Should fsd's guard recovery drop `--run-root <runs/execute>` from its printed `start` now that `start --slug` defaults it? That is one fewer placeholder for the lead to fill, at the cost of editing the `<runs/execute>` substitution in `dev/libexec/check-fsd-flow` and `dev/libexec/check-fsd-hooks`. Non-blocking, because the printed line still runs unchanged.
- Should `start` refuse a new task id that ends in `.json`, so the pathless form never meets D3's one blind spot? It is a validation change for new runs only. Left out because explicit-first already covers it and no observed id has that shape.
