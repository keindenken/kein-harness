# One source for the model tiers, and five small fixes

Status: Draft — executable as written. No decision blocks a task. The Codex per-tier efforts in task-001 are a proposal stated as a decision so a reviewer can check it, and the three non-blocking questions at the end can each be answered by changing one value or one case.

Three parts. Part 1 puts the tier-to-model and tier-to-effort mapping in one file that the shipped shell scripts and the dev-side renderer both read. Part 2 fixes three source defects from `.agents/docs/open-threads.md`, section "Source defects the 2026-11-28 docs review surfaced". Part 3 adds the two regression cases that `.agents/docs/skills/fsd/open.md`, section "Found in the stage 3 reviews", names.

## Evidence this plan rests on

The tier mapping is written in these places today (found with `grep -rnE "gpt-6|gemini-3|TIER_|_EFFORT|GENERAL_TIER"` and an effort-word grep over `plugin agents dev docs`):

- Code: `plugin/libexec/ocs-ask` lines 24-41 (`TIER_*_MODEL`, `AGY_TIER_*_MODEL`, `DEFAULT_EFFORT='medium'`, `GENERAL_TIER='deep'`). `plugin/libexec/ocs-team` lines 36-42 (the same Codex models, `DEFAULT_EFFORT='high'`, `TIER_STANDARD_EFFORT='medium'`, `GENERAL_TIER='deep'`). `dev/libexec/render-agents` lines 82 and 86 (`TIER_MODEL`, `TIER_EFFORT`). `dev/eval/run.py` lines 48-49 (`RANK_JUDGES`, which pins every ranking judge to the deep Codex model by design; see the comment at lines 32-46). The `effort: high` frontmatter line in `agents/analyst.md`, `agents/architect.md`, `agents/code-reviewer.md` and `agents/critic.md`.
- Prose: `plugin/skills/dispatch/SKILL.md` lines 47-51. `plugin/skills/dispatch/references/models.md` lines 24-27. In both `docs/en/` and `docs/ko/`: `guides/cross-vendor.md` (lines 37, 76, 103-105 in en), `reference/agents.md` (12, 45-53), `reference/cli.md` (50, 103), `concepts.md` (55), `architecture.md` (212), `contributing.md` (16, 27).
- `.agents/docs/skills/dispatch/open.md` already carries "The tier table in the skill can drift from the code". Part 1 answers it with the owner's decision.

How the pieces are wired:

- `ocs-ask` and `ocs-team` already source `$KEIN_ROOT/libexec/lib/*.sh`, and they call `python3` to read `agents.json`.
- `render-agents` is run in two ways. `dev/kein-dev` sets `KEIN_ROOT=$KEIN_REPO_ROOT/plugin`. `dev/eval/run.py` (line 306) sets `KEIN_ROOT` to an arm's plugin copy, which can come from an older commit. It also sets `KEIN_ROLE_LIBRARY` to that commit's role library and `KEIN_TIER_EFFORT=session`. The run.py comment at line 295 says one renderer from the current tree serves every arm.
- `check-agents` re-renders into scratch and diffs.
- No check runs `ocs-ask` or `ocs-team` with a stub except `dev/libexec/check-cleanroom`, which covers `--confine` only. Its stub-`codex` pattern is the precedent for the new check below.

Effort history, from the commit messages:

- 10e56ee read DeepSWE (5.6 generation). Medium is a cliff for terra (35% at medium, 54% at high) and for luna (11% against 44%), and sol loses 8 points at medium. That commit set per-tier deep high, standard xhigh, fast xhigh.
- 17c9b9f dropped `ocs team`'s standard tier to medium because "terra gains little from more". It cites no measurement.
- 21743f9 resolved a merge to one default effort.
- b0dc5fe raised `ocs team` from medium to high with no reason given.
- `models.md` says three things. For sol, "high is the default for good reason". For terra, "weak below max … raise its effort, or pick another model". For luna, use it "for light work, and never at low effort on hard tasks".
- `.agents/docs/skills/dispatch/closed.md` (2026-12-04) records the owner's ruling that `fast` runs at medium.

Spawn guard. `plugin/hooks/spawn-guard.py` `_ocs_dispatches` refuses any token whose basename is `ocs-ask`, `ocs-team` or `ocs-cleanroom`, in any position. cd1a2db kept that matching strict "because three attempts at a read-only exemption each let real dispatch through". It also added the bypasses the reviewers found as refuse cases to `dev/libexec/check-spawn-guard` (lines 77-118). Those cases are the floor for task-005. While this plan was being written, the guard refused a plain `grep -n … plugin/libexec/<script>` from this planner, which reproduces the defect.

Trust check. In `plugin/libexec/ocs-team`, the `new` arm creates the worktree (lines 351-361) before the trust check (lines 387-419). The trust key is the main worktree, because a linked worktree inherits its record (comment at lines 375-380). `lead_main` (line 246) is already the main worktree of the tree the lead stands in, and `--worktree new` creates from `path:${lead_main:-$here}` (line 348). So the record that decides a new lane's trust can be read before the lane exists.

Onboard. `plugin/skills/onboard/scripts/onboard.sh` sets `KEIN_ROOT` from `CLAUDE_PLUGIN_ROOT` (line 57). `RULES_TARGET="$KEIN_ROOT/prompts/standing-prompt.md"` (line 61). `rules_state` reports `elsewhere` for any other target, and `rules_apply` blocks on it (line 146). A marketplace install lives at `<cache>/<marketplace>/<plugin>/<version>/`, which `docs/en/architecture.md` line 107 describes.

fsd. The neighbouring old-shape-pin cases are in `dev/libexec/check-fsd-flow`, section `flow-pin` (lines 882-964, helpers `hand_pin`, `abort_child`, `new_ralplan_child`, `complete_ralplan_child`, `flow_gap_action`). The corrupt-lifecycle cases are in `dev/libexec/check-fsd-state`, section `flow-select` (around lines 4456-4470, helpers `clone_child`, `edit_json`, `expect_joined`). Both checks locate the script under test through `KEIN_ROOT`, so a scratch-copy mutation run is `KEIN_ROOT=<scratch>/plugin python3 dev/libexec/<check> --only <section>`, as AGENTS.md says.

## Decisions

D1, the source. The source is `plugin/libexec/lib/tiers.sh`. It may contain only comment lines, blank lines and `NAME='value'` assignments. The shell scripts source it. The Python readers parse it with one strict parser that refuses any other line, so the file cannot grow logic the renderer does not see. The file is under `plugin/` because `ocs-ask` and `ocs-team` ship, and `ocs` still references nothing under `dev/`. The rationale comments that sit beside today's constants move into this file, beside the values they justify.

Alternatives considered for D1:

- JSON at `plugin/tiers.json`. Rejected because JSON holds no comments, and this repository keeps the reason for a value beside it. It would also cost a `python3` call per lookup in the shell scripts.
- Keeping the values in each script and adding a check that compares the copies. The owner ruled this out.

The names the file defines, which later tasks use:

```sh
GENERAL_TIER='deep'
CLAUDE_DEEP_MODEL='opus'     CLAUDE_STANDARD_MODEL='sonnet'   CLAUDE_FAST_MODEL='haiku'
CLAUDE_DEEP_EFFORT='medium'  CLAUDE_STANDARD_EFFORT='high'    CLAUDE_FAST_EFFORT='medium'
CLAUDE_ROLE_EFFORT='analyst=high architect=high code-reviewer=high critic=high'
CODEX_DEEP_MODEL='gpt-6.2-sol'  CODEX_STANDARD_MODEL='gpt-6.1-terra'  CODEX_FAST_MODEL='gpt-6-luna'
CODEX_DEEP_EFFORT='high'        CODEX_STANDARD_EFFORT='high'          CODEX_FAST_EFFORT='medium'
AGY_DEEP_MODEL='gemini-3.8-flash-high'  AGY_STANDARD_MODEL='gemini-3.8-flash-medium'  AGY_FAST_MODEL='gemini-3.8-flash-low'
```

The file has one assignment per line. The block above groups them only to save space here.

D2, the parser. The Python parser lives at `dev/libexec/lib/tiers.py`, with a `load(path) -> dict` function. `render-agents` and `dev/eval/run.py` both import it. `dev/kein-dev`'s `list_commands` lists only executable files directly under `dev/libexec/`, so a `lib/` subdirectory does not show up as a command.

`render-agents` reads the source from `$KEIN_REPO_ROOT/plugin/libexec/lib/tiers.sh`, not from `$KEIN_ROOT`. An eval arm's `KEIN_ROOT` can be a plugin copy from before this file existed, and the renderer, like its tier table, comes from the current tree for every arm.

D3, unified Codex effort per tier, used by both `ocs ask` and `ocs team`:

| Tier | Effort | `ocs ask` today | `ocs team` today | Evidence |
| --- | --- | --- | --- | --- |
| deep | high | medium | high | 10e56ee: sol loses 8 points at medium. models.md: "high is the default for good reason". |
| standard | high | medium | medium | 10e56ee: terra-5.6's cliff, 35% at medium against 54% at high. models.md: "raise its effort". 17c9b9f's "gains little" cites nothing, and it contradicts both. |
| fast | medium | medium | high | The owner's 2026-12-04 ruling: `fast` is for light work such as `explore`. models.md: luna is for light work. |

Xhigh, which was 10e56ee's reading for standard, is not proposed, because 21743f9 deliberately left per-tier xhigh behind. It is Open Question 1.

Precedence, unchanged in spirit. An explicit `--effort` wins first. A resumed lane's recorded effort wins next (`ocs-team` lines 178-179). Only then does the tier's value apply.

One deliberate change: the tier is now resolved whenever a role (or the no-role `GENERAL_TIER`) is known, even when `--model` is given. So effort follows the role's tier, while the model is taken from the tier only when `--model` is absent. Today `ocs team --model X` falls to `high` and `ocs ask --model X` falls to `medium` whatever the role. This is what 10e56ee did. It is Open Question 2.

Antigravity keeps its rule: `agy` gets `--effort` only when the caller passes one, because the model name carries the thinking level.

D4, the Claude half moves and keeps its values. `render-agents` takes its models and default efforts from `CLAUDE_*` and its per-role overrides from `CLAUDE_ROLE_EFFORT`. The `effort:` line leaves the four role files.

For the repository's own library (no `KEIN_ROLE_LIBRARY`), the renderer refuses three things:

- a role file that carries `effort:`, so the copy cannot come back;
- a `CLAUDE_ROLE_EFFORT` entry naming a role the library lacks;
- an effort value outside `low medium high xhigh max`.

Under `KEIN_ROLE_LIBRARY` (an eval arm pinning a commit), a frontmatter `effort:` still parses and is used for that role. Unknown roles in `CLAUDE_ROLE_EFFORT` are ignored there, because an older library can lack a newer role.

`KEIN_TIER_MODEL` and `KEIN_TIER_EFFORT` behave as they do today.

D5, the eval judges. `RANK_JUDGES` in `dev/eval/run.py` is built from `CODEX_DEEP_MODEL`, read through `dev/libexec/lib/tiers.py`. The comment at lines 32-46 says the judges are pinned to the deep tier on purpose. Reading the deep tier's model keeps that intent with no copy. `--compare-judge` still overrides.

D6, the path-scoped rule. `.claude/rules/tier-source.md` has `paths:` set to `plugin/libexec/lib/tiers.sh`. Its body names each prose file that restates a value and what it restates, and says that `docs/ko/` changes with `docs/en/` in the same commit.

No `/kein:deliberate` pass is needed for whether the rule should exist, because the owner decided that on 2026-12-04. Its wording is governed by the user-level standing-prompt rule, which matches `**/.claude/rules/**`.

D7, a new launch check. `dev/libexec/check-ocs-launch` runs `ocs-ask` and `ocs-team --check` under a stub `codex`, `orca` and (on macOS) `agy`, after check-cleanroom's pattern. It asserts what each would launch.

It takes its expected values by sourcing the tier source, so it tests the wiring and never compares prose with code. This is not the copy-comparing check the owner ruled out. It exists because these two shipped scripts change behaviour here and nothing else exercises them.

A worker cannot run these scripts directly, because the spawn guard refuses the command line, and they should not be run directly anyway. Every task exercises them only through `dev/kein-dev check-ocs-launch`.

D8, the spawn-guard narrowing is an allow-list, not a reader blacklist. A command that `_ocs_dispatches` flags is still allowed only when all of the following hold:

- The raw text has no `$`, backtick, `(`, `)`, `{`, `}`, `<` or `>` (so no substitution, subshell, process substitution, redirection, heredoc or here-string). It has no `&` other than inside `&&`, and no `|&`.
- Its separators are only `|`, `||`, `&&`, `;` and newline.
- Every simple command starts, with no `NAME=value` prefix, with one of `cat`, `head`, `tail`, `grep`, `rg`, `wc`, `nl`, `ls`, `file`, `stat` or `sed`.
- `rg` carries no option that starts with `--pre`.
- `sed` carries `-n`, and every script argument matches `^[0-9]+(,[0-9]+)?p$`.

Anything else keeps today's refusal. A failed parse refuses.

The three earlier attempts failed because they listed what a reader must not do. This lists the only shapes that pass, so an unforeseen bypass falls on the refusing side. `git show`, `git grep`, `awk`, `xargs`, `find` and `less` stay refused even when they only read (Open Question 3).

D9, the onboard rules link. A link is `stale` when its target is `<dirname of KEIN_ROOT>/<one path component>/prompts/standing-prompt.md` and is not `RULES_TARGET`. That is a sibling version directory of the running plugin's own cache entry, and the test compares strings, so a dangling link qualifies.

- `status` reports `rules stale <link> points at an older kein version (<target>); apply re-points it`.
- `apply` replaces a stale link with one to `RULES_TARGET` and reports `applied`, naming the old target.
- `remove --yes` treats a stale link as its own.
- Every other `elsewhere` target stays `blocked`. That includes a checkout's link, such as `~/.claude/rules/kein-standing-prompt.md` pointing at another checkout's `plugin/`, when onboard runs from a different checkout.

This is the open item's own proposal, narrowed to sibling versions so that a link the user chose is never moved. Re-pointing automatically on every prompt, the way `hud/repair.sh` rewrites `plugin-root`, is not done here (Open Question 4).

D10, mutation proof for the new fsd cases. AGENTS.md limits mutation runs to cases a review marked BLOCK. Each fsd open item here, though, is the record of a review finding that a named mutation stayed green, so a case that is not shown RED under that mutation has not closed its item. Tasks 006 and 007 therefore run exactly the mutation their item names, one scratch run each, and nothing else. The other new checks (tasks 001, 003, 004, 005) get one non-vacuity RED each, against the defect they exist for. A reviewer who reads AGENTS.md more strictly can drop those four runs without changing anything else.

## Scope and non-goals

In scope: the files each task names.

Not in scope:

- changing any Claude-side value;
- re-tiering a role;
- the Antigravity model choice;
- making `ocs team` take `antigravity`;
- any other bullet of the "Source defects" section (`/kein:ping`, the remaining stale text);
- any other fsd open item;
- editing `.agents/docs/research/*` or other dated records that quote old values;
- `check-codex-git-sandbox` and `check-codex-vanilla`, which need the real CLIs.

## Tasks

The tasks run serially in id order. task-004, task-005, task-006 and task-007 do not depend on Part 1 or on each other. The ledger still serializes them, because tasks 003, 004 and 005 all touch `.agents/docs/open-threads.md` and `.agents/docs/closed-threads.md`, and tasks 006 and 007 both touch `.agents/docs/skills/fsd/open.md` and `closed.md`. Their order among themselves is free. task-006 and task-007 can run beside task-001 to task-005, because their scopes do not meet.

Every task does the following, which applies to all tasks and is not repeated in each:

- While a check is being edited, it runs only that check's touched section with `--only`. It runs the touched checks in full once at the end.
- It ends with the standing gate green: `dev/kein-dev check-agents`, `dev/kein-dev check-spawn-guard`, `dev/kein-dev check-cleanroom`, `dev/kein-dev check-prompt-layers`, `dev/kein-dev check-eval-launch`, `claude plugin validate plugin --strict` and `claude plugin validate plugin-findings --strict`. From task-001 on, `dev/kein-dev check-ocs-launch` joins the gate.
- It changes no existing assertion of any check unless the task names it.
- A moved open item goes to its `closed` file verbatim, under a heading `## <title> — closed 2026-12-<dd>`, with one opening line that says what closed it and which check now proves it. The move is in the task's own commit.
- Hooks run under `/usr/bin/python3` 3.9, so every Python change stays 3.9-compatible.
- No task invokes `ocs ask`, `ocs team` or either script by path in a Bash command. A worker is refused there. Use the Read tool to read them and `dev/kein-dev check-ocs-launch` to run them.

### task-001: the tier source, and the code that reads it

Scope: `plugin/libexec/lib/tiers.sh`, `plugin/libexec/ocs-ask`, `plugin/libexec/ocs-team`, `dev/libexec/lib/tiers.py`, `dev/libexec/render-agents`, `dev/libexec/check-ocs-launch`, `dev/eval/run.py`, `agents/analyst.md`, `agents/architect.md`, `agents/code-reviewer.md`, `agents/critic.md`.

Completion condition:

- `plugin/libexec/lib/tiers.sh` holds exactly the names in D1, with D3's Codex efforts. Today's rationale comments from `ocs-ask` lines 21-41, `ocs-team` lines 35-42 and `render-agents` lines 80-86 move into it, rewritten to justify D3's values. The 17c9b9f sentence about terra goes, because D3 overrules it.
- `ocs-ask` and `ocs-team` source it and define none of `TIER_*`, `AGY_TIER_*`, `DEFAULT_EFFORT`, `TIER_STANDARD_EFFORT` or `GENERAL_TIER` themselves. Resolution follows D3: model from the tier only without `--model`; effort from `--effort`, then the resumed record (team), then the tier, for Codex. An unknown tier is still refused by name. The usage text prints each tier's effort from the source.
- `render-agents` reads the Claude values through `dev/libexec/lib/tiers.py` from `$KEIN_REPO_ROOT/plugin/libexec/lib/tiers.sh` and applies D4. `tiers.py` refuses any line that is not a comment, a blank or `NAME='value'` with no `$` or backtick in the value, and names the line and its number.
- The `effort: high` line is gone from the four role files, and `dev/kein-dev render-agents` then leaves `plugin/agents/` and `plugin/agents.json` byte-identical.
- `RANK_JUDGES` in `dev/eval/run.py` is built from `CODEX_DEEP_MODEL` (D5), and its value is unchanged.
- `dev/libexec/check-ocs-launch` exists with a `#:` summary line and asserts:
  - (a) `ocs-ask codex` per tier: `critic` (deep), `verifier` (standard), `explore` (fast) and no role (`GENERAL_TIER`) launch `-m $CODEX_<T>_MODEL` and `model_reasoning_effort=$CODEX_<T>_EFFORT`.
  - (b) `--effort xhigh` wins.
  - (c) `--model other` without `--effort` keeps the tier's effort.
  - (d) on macOS, `ocs-ask antigravity` per tier launches `--model $AGY_<T>_MODEL` with no `--effort` unless one is passed.
  - (e) `ocs-team codex --check` for `planner` (deep), `executor` (standard) and no role prints a launch line with `-m $CODEX_<T>_MODEL -c model_reasoning_effort=$CODEX_<T>_EFFORT`.
  - (f) `ocs-team --check --effort low` prints `low`.

**Gate — team `--check` under stubs.**

- Claim: `ocs-team codex --check` reaches its launch printout under a stub `orca` (answering `status --json` with exit 0) and a stub `codex` (echoing its arguments for `debug prompt-input`), with a scratch `KEIN_CODEX_HOME` whose `config.toml` trusts the scratch repository.
- Evidence method: run assertion (e) once while the check is being written.
- Alternate path: if a precondition (`codex_vanilla_args`, `ocs-state-dir`, the occupancy loop) needs more than a stub can give, move the tier/effort resolution of both scripts into one function in `plugin/libexec/lib/tier-resolve.sh` (scripts only, never parsed by Python). Assertions (e) and (f) then call that function from the check with each role's tier, and (a) to (d) stay end-to-end.
- Unexpected result: if the stubbed run reaches the network or a real Orca, or writes outside the scratch directory, stop and report before going on.

The precedence of a resumed record cannot be observed through `--check`, which refuses `--resume`. It is held by the unchanged `[ -n "$effort" ] ||` guards and is reviewed in the diff. A live resume is not run.

Verification path:

- `dev/kein-dev render-agents && git diff --exit-code -- plugin/agents plugin/agents.json`. It must exit 0, which proves the render is byte-identical.
- `dev/kein-dev check-agents`, `dev/kein-dev check-ocs-launch` and `dev/kein-dev check-eval-launch` must be green.
- `python3 -c 'import sys; sys.path.insert(0, "dev/eval"); import run; print(run.RANK_JUDGES)'` prints the three judges on `gpt-6.2-sol`. If importing `run` has side effects, read the value with the module's own `--help` path or a `compile` plus an AST read instead, and say which.
- Bad cases, each run against a scratch copy of the repository, never the real tree. Each must exit non-zero with the named text:
  - a `tiers.sh` line `X=$(true)` makes render refuse and name the line;
  - an `effort: high` line restored to `agents/critic.md` makes render refuse and name `plugin/libexec/lib/tiers.sh`;
  - `CLAUDE_ROLE_EFFORT='nosuch=high'` makes render refuse and name `nosuch`;
  - `CLAUDE_DEEP_EFFORT='huge'` makes render refuse.
- Eval-arm compatibility. Export `agents/` at the commit before this task with `git archive` into scratch. Render it with `KEIN_ROLE_LIBRARY=<scratch> KEIN_TIER_MODEL=sonnet KEIN_TIER_EFFORT=session`. It must succeed, and no rendered file may carry `effort:`.
- Non-vacuity (D10): on a scratch copy whose `ocs-ask` has its effort line reverted to a literal `medium`, `KEIN_ROOT=<scratch>/plugin sh dev/libexec/check-ocs-launch` must fail on the deep and standard tiers.

### task-002: the prose that restates the source, and the rule that names it

Needs task-001.

Scope: `.claude/rules/tier-source.md`, `AGENTS.md`, `plugin/skills/dispatch/SKILL.md`, `plugin/skills/dispatch/references/models.md`, `docs/en/guides/cross-vendor.md`, `docs/ko/guides/cross-vendor.md`, `docs/en/reference/agents.md`, `docs/ko/reference/agents.md`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`, `docs/en/concepts.md`, `docs/ko/concepts.md`, `docs/en/architecture.md`, `docs/ko/architecture.md`, `docs/en/contributing.md`, `docs/ko/contributing.md`, `.agents/docs/skills/dispatch/open.md`, `.agents/docs/skills/dispatch/closed.md`.

Completion condition:

- `.claude/rules/tier-source.md` exists. Its frontmatter is only `paths:` with `plugin/libexec/lib/tiers.sh`. Its body lists every other file in this task's scope that restates a value and what each restates. It also says the en and ko pages change in one commit.
- Every listed page states D3's Codex efforts and D3's `--model` rule. It states the Claude values unchanged, and says per-role overrides live in the tier source rather than in role frontmatter.
- The tier tables are unchanged in models.
- `models.md`'s terra line no longer reads as advice the default ignores.
- `docs/*/contributing.md` drops `effort` from the role frontmatter fields and lists `check-ocs-launch` in its checks table.
- `AGENTS.md`'s role section says the tier mapping and per-role effort live in `plugin/libexec/lib/tiers.sh`. Its prose changes no rule beyond that relocation.
- The dispatch item "The tier table in the skill can drift from the code" moves to `.agents/docs/skills/dispatch/closed.md`, closed by the owner's 2026-12-04 decision: one source plus the path-scoped rule, no comparing check.

Verification path:

- `grep -rnE "every tier at .medium|runs .?high.?, (and|except)|DEFAULT_EFFORT|TIER_STANDARD_EFFORT" plugin docs AGENTS.md` prints nothing.
- `grep -rln "gpt-6\|gemini-3\.8" plugin docs` prints only `plugin/libexec/lib/tiers.sh` and files `.claude/rules/tier-source.md` names.
- `grep -c "" .claude/rules/tier-source.md` is non-zero, and its `paths:` entry resolves to an existing file (`test -f plugin/libexec/lib/tiers.sh`).
- `diff <(grep -o '`[a-z-]*`' docs/en/reference/agents.md | sort -u) <(grep -o '`[a-z-]*`' docs/ko/reference/agents.md | sort -u)` shows no value-token difference. Apply the same per-page check to each en/ko pair touched.
- A reviewer reads the rule's file list against the first grep above. A restating file the rule omits is a BLOCK.

### task-003: `ocs team --worktree new` refuses an untrusted project before creating anything

Needs task-001 and task-002 (shared files).

Scope: `plugin/libexec/ocs-team`, `dev/libexec/check-ocs-launch`, `docs/en/guides/cross-vendor.md`, `docs/ko/guides/cross-vendor.md`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`, `.agents/docs/open-threads.md`, `.agents/docs/closed-threads.md`.

Completion condition:

- For `--worktree new`, the trust check runs before `orca worktree create`, keyed on the main worktree of the tree the lane will branch from (`${lead_main:-$here}`). The check after resolution still runs for `current` and an absolute path. The comment "Refuse before creating anything" is then true on every path.
- The refusal text keeps its form and names the main worktree to trust.
- `cross-vendor.md` (en/ko) no longer says the worktree has already been created when the check runs.
- `cli.md` (en/ko) line 111's "Before any worker or Orca Run is created" includes the worktree.
- The open-threads bullet beginning "`ocs team --worktree new` creates the Orca worktree" moves to `.agents/docs/closed-threads.md`.

Verification path: new `check-ocs-launch` cases, each driven with a stub `orca` that logs every call to a file. Each must hold:

- (a) An untrusted scratch home, run with `--worktree new`, exits 1 with `is not trusted`, and the log has no `worktree create`.
- (b) The same run from inside a linked worktree of an untrusted main fails the same way.
- (c) A home trusting the scratch main repository, with `--worktree new`, reaches `worktree create` in the log. The stub then returns no path, so the run exits on "returned no usable path" with no worktree made.
- (d) An untrusted home with no `--worktree` still refuses as before.

Non-vacuity (D10): on a scratch copy with the trust block moved back after the `case`, case (a) must fail because the log shows `worktree create`.

### task-004: onboard re-points a rules link left on an older plugin version

Independent of Part 1.

Scope: `plugin/skills/onboard/scripts/onboard.sh`, `docs/en/getting-started.md`, `docs/ko/getting-started.md`, `.agents/docs/open-threads.md`, `.agents/docs/closed-threads.md`.

Completion condition:

- `rules_state` adds `stale` per D9. `rules_status`, `rules_apply` and `rules_remove` handle it as D9 says. Every other state's output and exit code are unchanged.
- `getting-started.md` (en/ko, the paragraph at en line 161) says `apply` re-points a link left on an older version, and drops the manual remove-and-reapply instructions for that case.
- The open-threads bullet beginning "`onboard.sh` links the rules file" moves to closed-threads.

Verification path: a scratch run of `sh plugin/skills/onboard/scripts/onboard.sh <verb> --step rules` with these settings:

- `CLAUDE_CONFIG_DIR=$T/config`
- `CLAUDE_PLUGIN_ROOT=$T/cache/kein/kein/9.9.9`, holding a copy of `plugin/prompts/standing-prompt.md`
- `KEIN_ORCA_STATUSLINE=$T/none`

Each case states the link before the run, and what must hold after:

- (a) The link points at `$T/cache/kein/kein/9.9.8/prompts/standing-prompt.md`, which does not exist. `status` prints `stale`. `apply` exits 0 and `readlink` equals the 9.9.9 target.
- (b) As (a), with 9.9.8 existing. Same result.
- (c) Unrelated targets: `$T/elsewhere/standing-prompt.md`, `$T/cache/other/kein/9.9.8/prompts/standing-prompt.md` and `$T/cache/kein/kein/9.9.8/prompts/other.md`. `apply` exits 1 with `blocked`, and the link is unchanged.
- (d) The link already points at the current target. `apply` reports `already`.
- (e) A regular file sits at the link path. It stays `blocked … not a symlink`.
- (f) A stale link with `remove --yes`. The link is removed.
- (g) Checkout mode: `CLAUDE_PLUGIN_ROOT` unset, so `KEIN_ROOT` is this repository's `plugin/`. The link points at `<sibling checkout>/plugin/prompts/standing-prompt.md`. `apply` stays `blocked`. This is the owner's own setup and must never be moved.

Non-vacuity (D10): case (c)'s second path must fail against a scratch copy whose stale test drops the marketplace and plugin components (sibling of the grandparent).

### task-005: the spawn guard lets a worker read the ocs scripts and still refuses dispatch

Independent of Part 1.

Scope: `plugin/hooks/spawn-guard.py`, `dev/libexec/check-spawn-guard`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`, `.agents/docs/open-threads.md`, `.agents/docs/closed-threads.md`.

Completion condition:

- `refusal` allows a Bash command that `_ocs_dispatches` flags only when D8's allow-list holds. Every refuse case in `check-spawn-guard` today still exits 2, unedited.
- The module docstring states what is allowed and why it is an allow-list.
- The Read/Grep pointer in the refusal stays.
- `configuration.md` (en/ko, the spawn-guard row at en line 131) no longer says `cat plugin/libexec/ocs-ask` is refused. It names the reading shapes that pass.
- The open-threads bullet beginning "The `spawn-guard` refuses any Bash command naming" moves to closed-threads.

**Gate — the allow-list survives an adversarial read.**

- Claim: no command that D8 allows can run `ocs-ask`, `ocs-team` or `ocs-cleanroom`, or feed their text to an interpreter.
- Evidence method: one fresh `kein:critic` lane. It is given only `plugin/hooks/spawn-guard.py`, `dev/libexec/check-spawn-guard` and cd1a2db's message, and asked for commands the new code allows that would execute one of the three. Each one it returns becomes a refuse case, and the allow-list is tightened until the case refuses.
- Alternate path: if a returned bypass can only be closed by dropping a reader from D8's list, drop it, add an allow case showing the remaining readers, and run the lane once more.
- Unexpected result: if the second lane still finds an allowed bypass, revert `spawn-guard.py` to strict matching, keep every new refuse case, leave the open-threads bullet open with the bypass appended, and stop the task as parked.

Verification path:

- `dev/kein-dev check-spawn-guard` must be green, including the `/usr/bin/python3` cases.
- New allow cases:
  - `grep -n x plugin/libexec/ocs-ask plugin/libexec/ocs-team`
  - `cat plugin/libexec/ocs-team`
  - `sed -n 1,80p plugin/libexec/ocs-ask`
  - `head -40 plugin/libexec/ocs-ask | grep TIER`
  - `rg -n effort plugin/libexec/ocs-team`
  - `ls -la plugin/libexec/ocs-ask; wc -l plugin/libexec/ocs-team`
- New refuse cases, plus whatever the gate adds:
  - `sed -n 1p plugin/libexec/ocs-ask | sh`
  - `cat plugin/libexec/ocs-ask & plugin/libexec/ocs-ask codex`
  - `grep x plugin/libexec/ocs-ask` followed by a newline and `plugin/libexec/ocs-ask codex`
  - `rg --pre-glob '*' --pre plugin/libexec/ocs-ask x`
  - `sed -n '1p;e date' plugin/libexec/ocs-ask`
  - `cat plugin/libexec/ocs-ask > x.sh`
  - `FOO=1 cat plugin/libexec/ocs-ask`
  - `command cat plugin/libexec/ocs-ask`
  - `cat "$(echo plugin/libexec/ocs-ask)"`
- Non-vacuity (D10): each new allow case exits 2 against the guard as of HEAD before this task. That is the defect reproduced, and it needs no scratch copy.

### task-006: an aborted old-shape pin's stored plan does not leak to the child that replaces it

Independent of tasks 001-005.

Scope: `dev/libexec/check-fsd-flow`, `.agents/docs/skills/fsd/open.md`, `.agents/docs/skills/fsd/closed.md`.

Completion condition: section `flow-pin` gains one case, and its header comment (around line 726) names it. The case:

1. A ralplan-entry flow.
2. A `--no-flow` ralplan run, aborted, and hand-pinned with `resolved_reference` set to a stale Approved plan.
3. A newer pointer-carrying ralplan child stamped after it, completed with its own plan.

It asserts three things:

- `stage_view` reads the newer child with `flow`;
- `flow_gap_action` equals `invoke /kein:execute <the newer child's plan.path, shlex-quoted>`;
- the stale plan's path appears nowhere in `gap`'s output.

The item "An old-shape pin's stored `resolved_reference` used for a non-pin child is caught by no check" then moves to `fsd/closed.md`.

Verification path:

- `dev/kein-dev check-fsd-flow --only flow-pin` must be green. Then the full `dev/kein-dev check-fsd-flow` must be green.
- RED (D10): on a scratch copy where `_ralplan_output` in `plugin/skills/fsd/scripts/state.py` drops the `_same_path(ralplan_stage["run"], run_path)` condition, `KEIN_ROOT=<scratch>/plugin python3 dev/libexec/check-fsd-flow --only flow-pin` must fail on the new case, naming the stale plan.
- If the case fails on the current code: do not change `state.py`. Stop, park the task with the failing output, and leave the open item where it is.

### task-007: corrupt-lifecycle regression cases for paused `close`, `resume` and the aborted-pin filter

Independent of tasks 001-005. Shares fsd's open and closed files with task-006.

Scope: `dev/libexec/check-fsd-state`, `.agents/docs/skills/fsd/open.md`, `.agents/docs/skills/fsd/closed.md`.

Completion condition: section `flow-select` gains three cases, and its header comment (line 4376) names them.

- (a) For each of `[]` and `{}`: an execute-entry flow whose execute run is pinned and then edited to that lifecycle, with one unanswered question. `close --retro <path under runs/fsd>` exits 0, the fsd state reads `paused`, and stderr holds no `Traceback`.
- (b) The paused run from (a), after its question is answered. `resume` exits 0, the state reads `active`, `stages.execute.status` reads `pending`, and stderr holds no `Traceback`.
- (c) A pinned execute run (or a ralplan run, whichever the neighbouring cases use), aborted, with one later pointer-carrying child whose lifecycle is `[]`. The view keeps the pin as `kept`.

The item "The corrupt-lifecycle fix has regression proof only for `status`, `gap` and a pinned `status`" then moves to `fsd/closed.md`.

Verification path:

- `dev/kein-dev check-fsd-state --only flow-select` must be green. Then the full `dev/kein-dev check-fsd-state` must be green.
- RED (D10), one scratch copy per mutation, each run with `KEIN_ROOT=<scratch>/plugin python3 dev/libexec/check-fsd-state --only flow-select`. Each must fail on the case named:
  - (a) must fail with `_execute_lifecycle_or_none` returning the raw `_load(execute_run).get("lifecycle")`;
  - (b) must fail with `resume`'s `_lifecycle_of(execute_payload)` replaced by `execute_payload.get("lifecycle")`;
  - (c) must fail with the `_lifecycle_of(child[1]) is not None` filter removed from the aborted-pin branch of `_joined_child`.
- If a case fails on the current code, the same stop rule as task-006 applies: no change to `state.py`, park the task with the output, and the item stays open.

## Pre-mortem

- **S1: the spawn-guard allow-list lets a worker dispatch, as three earlier attempts did.** Caught by: task-005's gate and the 40-odd refuse cases kept unedited · Prevented by: D8's allow-list shape, which refuses any command outside a fixed grammar · Acts on: the Bash `command` string of a subagent's PreToolUse payload, tokenized by the existing `_tokens` and checked character by character before tokens are classified · Residual: a reader binary that itself executes a file argument in a way not known today. Its first word would have to be one of eleven named readers.
- **S2: the render stops being byte-identical, or an eval arm on an older commit fails to render.** Caught by: task-001's `git diff --exit-code` and the `KEIN_ROLE_LIBRARY` export render · Prevented by: D2 (source read from `KEIN_REPO_ROOT`) and D4 (pinned libraries keep frontmatter `effort`) · Acts on: `render-agents`' inputs, resolved from `KEIN_REPO_ROOT` and `KEIN_ROLE_LIBRARY` · Residual: None.
- **S3: a value changes in the source and the prose drifts anyway.** Caught by: nothing mechanical, by the owner's choice · Prevented by: `.claude/rules/tier-source.md` · Acts on: the session that reads `plugin/libexec/lib/tiers.sh`, injected once on its first Read of that path · Residual: an edit made by a Codex lane, or by a session that writes the file without reading it first, gets no rule.
- **S4: onboard moves a link the user pointed somewhere on purpose.** Caught by: task-004 cases (c) and (g) · Prevented by: D9's sibling-version string test · Acts on: `readlink` of `<config home>/rules/kein-standing-prompt.md`, compared with `dirname "$KEIN_ROOT"` · Residual: a user who deliberately links an older cached kein version gets it re-pointed by `apply`.

## Open Questions

1. Codex `standard` effort. The plan sets `high` (D3). 10e56ee's DeepSWE reading for terra-5.6 supports `xhigh` (6 points over high), and 21743f9 set it aside for simplicity. This raises `ocs team` executor lanes from medium to high, and so their cost. If the owner wants xhigh, or wants to keep medium on the strength of 17c9b9f, it is one value in `tiers.sh` and one line in task-002's prose.
2. Effort under an explicit `--model` now follows the role's tier (D3). Before, `ocs team` gave `high` and `ocs ask` gave `medium` whatever the role. The other choice is to apply no tier effort when `--model` names a model outside the tier, which risks Codex's own low default.
3. The spawn guard still refuses read-only `git show`, `git grep`, `git diff`, `awk`, `find` and `less` commands that name the scripts (D8). Read and Grep cover them. Widening is a later change with its own adversarial gate.
4. A stale rules link is repaired only when someone runs `/kein:onboard apply` (D9). Re-pointing it from `hud/repair.sh` on every prompt would fix it with no verb. That hook is off whenever the HUD is off, though, and it would change a user-level file unasked.
5. Project-level `.claude/rules/*.md` with a repository-relative `paths:` entry is the documented mechanism. The repository's own measurement (`260926-path-scoped-rules-reach-subagents-once`) is for user-level rules. Whether the project-level rule actually injects on a Read of `plugin/libexec/lib/tiers.sh` has not been probed here. A one-session probe after task-002 would settle it.
6. D10 runs mutation proofs beyond AGENTS.md's BLOCK-only rule: one per new check in tasks 001, 003, 004 and 005, and the item-named mutations in 006 and 007. The reviewer may drop the first four.
