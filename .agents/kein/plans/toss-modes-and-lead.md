# toss modes (`-f`/`-r`/`-x`/`-l`, bundled), `--in`, the ralplan-then-execute chain, and `--lead` in ralplan, execute and fsd

Status: Draft — written against the owner's 2026-12-09 decisions; every mechanism the brief left open is decided below with its evidence, and nothing blocks execution. Two non-blocking questions (paralplan's default and `--flags` under `-rx`) are taken at the safer default and listed under Open Questions.

## Context

Classification: feature, medium. The approach is the owner's (brief of 2026-12-09); this plan does not survey alternatives to it, only to the mechanisms the brief left open.

Outcome:

1. `--lead` is shorthand in `/kein:ralplan` (`--planner lead`), `/kein:execute` (`--executor lead`) and `/kein:fsd` (`--planner lead --executor lead`); the long forms stay; `--lead` beside a `--planner`/`--executor` of another value is refused; a run started with `--lead` records exactly the state the long form records. Reviewer lanes are untouched.
2. toss takes modes `--fsd`/`-f` (default), `--ralplan`/`-r` (new), `--execute`/`-x`, plus `--lead`/`-l` and `--in <worktree>`; short flags bundle (`-rxl`); `-f` excludes `-r` and `-x`; `-x` no longer adds `--executor lead` on its own; `-rx` runs ralplan on opus, then on approval execute on sonnet in the same worktree, and the execute run reports to the original caller.
3. toss's SKILL.md explains modes and flags in one small table; the `--lead` line in the other three skills is one sentence each.
4. en/ko docs and the `dev/libexec/` checks move with the text and flags in the same commit, and every new behaviour has a check.

Non-goals: `--lead` for `/kein:plan` or `/kein:paralplan` (both keep `--planner codex|lead` as is); `--in` for any mode but `-x`; any change to reviewer-lane dispatch; any change to `plugin/skills/execute/scripts/state.py` or `dev/libexec/check-execute-state` (see S1).

### Verified in the repository

- `plugin/skills/toss/scripts/toss.sh` is `#!/bin/sh`, `set -eu`. Its option loop (lines ~29-41) knows `--name`, `--flags`, `--here`, `--model`, `--fsd|--execute` (mutually exclusive, exit 2), `-h|--help`, and refuses any other `-*`. Defaults: fsd `opus:medium`, execute `sonnet:high` (~46-48). `MODEL[:EFFORT]` is checked by two `grep -E` patterns (~53-54).
- The `--execute` approval gate (~69-71) runs `python3 <skills>/ralplan/scripts/state.py approved "$abs"` with no `--run-root`, so the run root is `_default_run_root()` (`plugin/skills/ralplan/scripts/state.py` ~1654), which shells to `plugin/libexec/ocs-state-dir runs/ralplan`. That script resolves `KEIN_STATE_ROOT`, then `CLAUDE_PROJECT_DIR`, then the git toplevel of the cwd. In a Claude session `CLAUDE_PROJECT_DIR` is the session's project, so a gate meant for another worktree must pass `--run-root` explicitly; `approved` accepts one (`state.py` ~1867-1869).
- `set_header_line` (~80-92) writes one `key: value` line above the first `## ` heading, replacing a line of that key. `fsd-flags:` is written to the original document before the copy (~94); `report-to:` is written to the copy the session reads (~124-129), from `ORCA_TERMINAL_HANDLE`.
- The prompt is built at ~132-138; the comment at ~131 is why it must stay one short line. `-x` today appends `--executor lead` unless the flags name `--executor` (~136).
- `--here` sets `target=active` and `wt_path=$repo` (~107-109); the blank-tab tidy-up runs only when `here=0` (~149).
- `orca agent launch --worktree` accepts `path:<path>` (checked with `orca agent launch --help` on this machine: "identity:..., id:..., name:..., branch:..., issue:..., path:<path>, or active/current"); toss already uses `path:` for `--parent-worktree` and `terminal list --worktree`.
- `review_text` in `plugin/skills/ralplan/scripts/state.py` (~180-186) drops only lines starting `Status:`; `review_sha256` hashes the rest. So a `report-to:` line written into an approved plan in place (today: `toss.sh --here --execute`) moves the review hash, and a later `approved` check, or paralplan's toss record (`plugin/skills/paralplan/scripts/state.py` ~1175 stores `_ralplan.review_sha256(plan)`), reads the plan as changed.
- `plugin/skills/paralplan/scripts/state.py` ~1153 calls `sh toss.sh <plan> --execute --name <slug> [--flags <execute_flags>] [--model ...]` and parses `worktree:` and `handle:` from its stdout. `dev/libexec/check-paralplan-state` asserts the prompt `--prompt /kein:execute .agents/kein/plans/first.md --executor lead` (`section_toss_basic`, ~788) and `--executor lead --fsd ` (`section_toss_flags`, ~1167). So dropping the auto `--executor lead` changes paralplan's tossed runs unless paralplan passes `-l` itself.
- fsd: `STAGE_FLAGS` (`plugin/skills/fsd/scripts/state.py` ~71-77) routes `--planner` to ralplan (`choice codex|lead`) and `--executor` to execute (`choice claude|codex|lead`). `_parse_flag_tokens` (~2455-2496) refuses a name not in the table, refuses a flag given twice at one level, and parses `--ralplan '<flags>'`/`--execute '<flags>'` overrides with `scope` set. `_resolve_stage_flags` (~2533-2572) merges document line then `--flags`, flag by flag, and records `stage_flags`. Children get their flags from `_stage_flag_args` (~1655) and `next_action`, so a ralplan or execute child of fsd never sees the word `--lead`.
- ralplan and execute parse their invocation flags in the lead's reading of the skill text, not in a script: ralplan's `start` takes `--planner lead` (`state.py` ~1818, `choices=("lead",)`), execute's `start` takes `--executor lead` (`plugin/skills/execute/scripts/state.py` ~3379). `/plan --planner lead` is run before `start` (ralplan `SKILL.md` step 3). Refusing a bad `--planner` value is already skill text (`plugin/skills/ralplan/references/lanes.md` ~23).
- `dev/libexec/check-stage-flags` reads the `argument-hint` of interview, ralplan, execute and fsd and fails when a bracketed flag is not routed by `STAGE_FLAGS` to that stage, or fsd's hint names a flag that is neither in the table nor a `--<stage>` override. A `[--lead]` in any hint fails it today.
- `dev/libexec/check-fsd-state` has sections `stage-flags-start`, `stage-flags-gap`, `stage-flags-chain` (~6366-6730, listed ~7592) that drive `start` with document lines and `--flags`.
- `dev/libexec/check-ralplan-state` (shell) holds the toss approval gate cases (~1443-1490) with an orca stub that records and fails; `toss` there runs with `KEIN_STATE_ROOT="$TREPO"` and `env -u CLAUDE_PROJECT_DIR`.
- `dev/libexec/check-paralplan-state` (python) holds an orca stub that answers `status`, `worktree create`, `agent launch` (~27-130) and records calls; it is the pattern a toss check reuses.
- execute `SKILL.md` line 73 and fsd `references/closeout.md` line 37 already read a `report-to:` header line and send one report with `orca orchestration send --to <handle> --type status`. ralplan `SKILL.md` reads no `report-to:` line today.
- A ralplan run started by fsd carries a `flow` pointer in its state (`plugin/skills/ralplan/references/state-schema.md` ~35, ~55 `--flow | --no-flow`); a standalone run has none.
- `plugin/hooks/spawn-guard.py` refuses dispatch only for subagents (`agent_id`); a lead session running `toss.sh` (which calls `orca agent launch`) is not refused.
- Docs naming toss's modes or these flags: `docs/en/guides/workflows.md` (toss section ~77-90, `--executor lead` ~58, fsd example ~66), `docs/en/reference/skills.md` (summary table rows for execute/fsd/ralplan/toss ~20-35, execute ~87, fsd ~107, ralplan ~214, toss ~258-272), `docs/en/guides/cross-vendor.md` (~130-131), `docs/en/contributing.md` (check table ~58-84), each with its `docs/ko/` twin at the same relative path. `README.md`/`README.ko.md` only list `toss` by name and do not move.

## Decisions on the open mechanisms

### D1. Where `--lead` is expanded

- **fsd:** in `_parse_flag_tokens`, the one parser both flag sources (document line and `--flags`) go through. A module constant beside `STAGE_FLAGS` names the alias, and `check-stage-flags` reads it:

  ```python
  # alias -> {stage: (flag, value)}; expanded where it is parsed, so stage_flags never holds it
  STAGE_FLAG_ALIASES = {"--lead": {"ralplan": ("--planner", "lead"), "execute": ("--executor", "lead")}}
  ```

  At the top level `--lead` sets both targets; inside `--ralplan '...'` or `--execute '...'` it sets only that stage's target. It is a switch. Within one level, `--lead` and a target flag with another value are refused in either order (`--lead --executor codex`, `--executor codex --lead`) with a message naming both; the same value (`--lead --executor lead`) is accepted. Across levels and sources the existing precedence stands: `--lead --execute '--executor codex'` is planner lead, executor codex, and a `--flags` value replaces the document line's flag by flag. The result is `stage_flags` identical to the long form's, so `next_action`, `gap` and `_stage_flag_args` are unchanged.
- **ralplan and execute:** in skill text, at entry, because their flags are already read by the lead and the long form must reach both `/plan --planner lead` and `start`. One sentence each: "`--lead` is `--planner lead`" (`--executor lead`), "refuse it beside a `--planner` (`--executor`) naming another value." No change to either `state.py`; `start` keeps receiving the long form, so recorded state is identical by construction.
- Rejected: an argparse `--lead` on ralplan's/execute's `start`. ralplan's `/plan` runs before `start` and needs the long form anyway, and execute's `state.py` is under concurrent change (S1).

### D2. How `-rx` is chained: a `toss-then:` header line plus `toss.sh --then`

- Under `-rx`, toss writes into the copy the session reads (beside `report-to:`) one line `toss-then: -x [-l] --model <execute model>`, and launches the one-line prompt `/kein:ralplan <rel> [--lead]`. The prompt stays one short line; the requirements header already carries routing lines.
- ralplan's skill text: when the run is not part of an fsd flow (its state has no `flow`) and the input document carries `report-to:`, the run reports to it once when it ends approved, blocked or on a question. When it ends approved and the input carries `toss-then:`, before reporting it runs, as its last write in this worktree, `sh "${CLAUDE_SKILL_DIR}/../toss/scripts/toss.sh" <plan> --then <input document>`, and puts the lines it printed into the report. Precedent for reaching a sibling skill's script: `toss.sh` itself calls `../../ralplan/scripts/state.py`, and paralplan's `TOSS_SCRIPT`.
- `toss.sh --then <input document>` takes its mode, `-l` and model only from that document's `toss-then:` line (accepting only `-x`, `-l`, `--model <m>` there; anything else is refused, exit 2), refuses any of `-f/-r/-x/-l/--model/--name/--flags/--here/--in` on its own command line, launches into the plan's own checkout as `--in` does (D4), and takes `report-to` from the input document's `report-to:` line instead of `ORCA_TERMINAL_HANDLE` (`none` when the line is absent). So the chained execute reports to the original caller, not to the ralplan session.
- Rejected: a flag on the one-line prompt (`/kein:ralplan <doc> --then-execute ...`). It would become a ralplan argument visible in its hint and in `check-stage-flags`, for a routing fact that the header already carries for `report-to` and `fsd-flags`.

### D3. What ralplan's skill text needs

One paragraph after the `amend` paragraph (D2's two sentences plus the send command, in the shape execute's `SKILL.md` line 73 already uses), and one sentence for `--lead` (D1). The report names the plan's absolute path and the worktree, and, without `toss-then:`, the command to run next: `/kein:toss <absolute plan path> -x --in <worktree>`. Nothing else in ralplan moves.

### D4. `--in <worktree>`: kept, `-x` only

Kept, because the chain needs "launch execute into an existing worktree, gated on that worktree's ralplan runs" anyway, so `--in` is the same code path exposed for the owner's read-the-plan-first route (`-r`, read, then `-x --in`). Rules:

- Only with `-x` alone; `--in` with `-f`, `-r`, `-rx`, `--here` or `--name` is refused (exit 2).
- `<worktree>` must be a git toplevel (`git -C <wt> rev-parse --show-toplevel` equals its physical path); the document is resolved as today (from the cwd) and must lie inside it, else refused naming both.
- The approval gate runs with `--run-root "$(KEIN_STATE_ROOT=<wt> sh <plugin>/libexec/ocs-state-dir runs/ralplan)"`, so it reads that worktree's runs whatever `CLAUDE_PROJECT_DIR` says.
- Launch with `--worktree path:<wt>`, no worktree creation, no copy, no blank-tab tidy-up; `report-to:` is written to the plan in place.

### D5. Routing header lines leave the review hash

Writing `report-to:` into an approved plan in place (`--in`, `--then`, and already today `--here -x`) must not unapprove it. `review_text` drops, besides `Status:` lines, the lines `report-to:`, `fsd-flags:` and `toss-then:` that stand above the first `## ` heading: the lines toss writes, which route a run and are not plan content. A line of those keys below the first `## ` heading stays hashed. Rejected: putting `report-to` on execute's prompt line (a new execute flag in its hint, the table and `check-stage-flags`, for one routing fact), and writing a copy of the plan elsewhere in the worktree (the execute run would then work from a second plan file).

### D6. Bundled short flags in POSIX sh

An argument matching `-[!-]*` (one dash, then a non-dash) is split into letters with `c=${rest%"${rest#?}"}; rest=${rest#?}` in a loop; each letter goes through one `case` (`f`, `r`, `x`, `l`, `h`; any other letter is refused as `unknown option -<c>`, exit 2). Only switches have short forms, so no letter takes a value. Long forms map to the same variables. `-` alone and `--` stay refused as today.

### D7. Mode combination and `--model`

| Given | Mode | Session(s) | Default model(s) |
|---|---|---|---|
| nothing, `-f` | fsd | `/kein:fsd <doc>` | `opus:medium` |
| `-r` | ralplan | `/kein:ralplan <doc> [--lead] [flags]` | `opus:medium` |
| `-x` | execute | `/kein:execute <doc> [--lead] [flags]` | `sonnet:high` |
| `-rx` | ralplan, then execute | `/kein:ralplan <doc> [--lead]`, then through `--then` `/kein:execute <plan> [--lead]` | `opus:medium`, then `sonnet:high` |

- `-f` with `-r` or `-x` is refused (exit 2). `-l` with `-f` prepends `--lead` to the `fsd-flags:` line value (the line is written even when `--flags` is empty).
- `-l` with a `--flags` value that names `--planner` or `--executor` anywhere is refused (exit 2), in every mode: the conflict is caught here rather than by an fsd `start` in a session nobody watches (`.agents/docs/skills/fsd/open.md` ~83 records that cost). A run that needs `--planner lead --execute '--executor codex'` writes the long forms without `-l`.
- `--model R` sets the one session's model; under `-rx`, `--model R[,X]` sets ralplan's model and, when given, execute's (`X` defaults to `sonnet:high`); each part is checked by the existing patterns, and a comma outside `-rx` is refused.
- `--flags` under `-rx` is refused (exit 2) with a message naming the two-step route (`-r`, then `-x --in`), because ralplan and execute do not take the same flags (Open Questions).
- `--here` works with `-f`, `-r`, `-x` and `-rx` (under `-rx` the chained execute lands in the same checkout through `--then`); it excludes `--in`.
- The `-x` approval refusal is unchanged in substance; its run root is the caller's for plain `-x` and the named worktree's for `--in`/`--then`. `-r` and `-rx` run no gate at toss time (there is no plan yet); the chained `--then` runs it before launching execute.
- The printed report keeps `mode`, `model`, `worktree`, `handle`, `prompt`, `document`, `report-to` (paralplan parses `worktree:` and `handle:`); `mode` reads `fsd`, `ralplan`, `execute` or `ralplan,execute`, and under `-rx` `model` prints both, `opus:medium,sonnet:high`.

### D8. paralplan keeps its executor

`ocs state paralplan toss` passes `-l` to `toss.sh` unless its stored `execute_flags` names `--executor`, which reproduces today's prompt behaviour; the launched prompt now reads `--lead` instead of `--executor lead`, which execute expands to the same state (D1).

## Steps

### Step 1 — `--lead` in fsd, ralplan and execute

Purpose: the shorthand, with state identical to the long form (D1).

Locations: `plugin/skills/fsd/scripts/state.py` (`STAGE_FLAG_ALIASES`, `_parse_flag_tokens`; the refusal text for an unknown name lists the alias too), `plugin/skills/fsd/SKILL.md` (hint gains `[--lead]`; one sentence that `--lead` is `--planner lead --executor lead` and `start` expands it), `plugin/skills/fsd/references/state-schema.md` (~54, one sentence on the alias and its conflict rule), `plugin/skills/ralplan/SKILL.md` (hint `[--lead]`; the `lanes.md` read condition line 32 names `--lead`; one sentence), `plugin/skills/ralplan/references/lanes.md` (the "lead as Planner" paragraph names `--lead` as its shorthand), `plugin/skills/execute/SKILL.md` (hint `[--lead]`; the line-28 read condition names `--lead`; one sentence), `plugin/skills/execute/references/lanes.md` (line 3 read condition and the roster table gain `--lead`), `dev/libexec/check-stage-flags`, `dev/libexec/check-fsd-state`, docs (below).

Behaviour: as D1. `check-stage-flags` loads `STAGE_FLAG_ALIASES` with the table and treats an alias as a flag that must appear as a switch bracket `[--lead]` in the hint of every stage it reaches and in fsd's hint, and nowhere else (interview's hint must not carry it); it also fails when an alias's target flag is not routed to that stage or its grammar does not admit the target value.

Docs: `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` (summary rows and the execute, fsd, ralplan entries' hint lines, one clause each), `docs/en/guides/cross-vendor.md` and `docs/ko/guides/cross-vendor.md` (~130-131, one clause each that `--lead` is the shorthand), `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md` (~58).

Acceptance:
- `check-stage-flags` passes, and fails when `[--lead]` is removed from any one of ralplan's, execute's or fsd's hint, or added to interview's.
- New cases in `check-fsd-state` section `stage-flags-start`, each asserting `stage_flags` or the refusal substring:
  - `--flags=--lead` on requirements input records `{"ralplan": {"--planner": "lead"}, "execute": {"--executor": "lead"}}`, equal to the state from `--flags="--planner lead --executor lead"`.
  - `fsd-flags: --lead` on the document records the same.
  - `--lead --executor codex` and `--executor codex --lead` are refused, the message naming `--lead` and `--executor codex`.
  - `--lead --executor lead` is accepted with the same `stage_flags`.
  - `--lead --execute '--executor codex'` records planner `lead`, executor `codex`.
  - `--ralplan '--lead'` records only `{"ralplan": {"--planner": "lead"}}`; `--execute '--lead'` only the executor.
  - `--lead` on a plan input (enters execute) records `{"execute": {"--executor": "lead"}}` and prints the drop notice for `--planner lead`.
- `grep -n -- '--lead' plugin/skills/{ralplan,execute,fsd}/SKILL.md` shows the hint bracket and one sentence per file; no `state.py` of ralplan or execute changed (`git diff --stat` shows neither).

Verification: `dev/kein-dev check-stage-flags`; `dev/kein-dev check-fsd-state --only stage-flags-start,stage-flags-gap,stage-flags-chain`. A failure in the existing `stage-flags-*` cases means the alias leaked into the table path and stops the step.

### Step 2 — routing header lines leave the review hash

Purpose: D5, so `--in`, `--then` and `--here -x` can write `report-to:` into an approved plan without unapproving it. Independent of Step 1; Step 3 depends on it.

Locations: `plugin/skills/ralplan/scripts/state.py` (`review_text`, with a comment naming the three keys as toss's routing lines), `plugin/skills/ralplan/references/state-schema.md` (~23, `"<hash excluding the Status line>"` names the three routing lines too), `dev/libexec/check-ralplan-state` (approved-plans block).

Acceptance (in `check-ralplan-state`):
- A completed run over a plan; then `report-to: x`, `fsd-flags: --primed` and `toss-then: -x --model sonnet:high` each inserted above the first `## ` heading: `approved` exits 0 after each.
- The same line inserted below the first `## ` heading: `approved` refuses with "changed since its approval".
- `review_sha256` of a plan without those lines is byte-for-byte what it was before (assert against a hash computed in the check over a fixed text), so every existing receipt still matches.

Verification: `dev/kein-dev check-ralplan-state`; `dev/kein-dev check-paralplan-state` (paralplan records `review_sha256` through the same function).

### Step 3 — toss.sh modes, bundling, `--in`, `--then`, and paralplan

Purpose: D2, D4, D6, D7, D8 in the script that does the handoff. Depends on Step 2.

Locations: `plugin/skills/toss/scripts/toss.sh` (header comment and `usage` rewritten to the new modes; option loop; mode resolution; model split; `--in`/`--then` resolution; gate run root; header lines; prompt; launch target; report), `plugin/skills/paralplan/scripts/state.py` (~1153, D8), `dev/libexec/check-paralplan-state` (the two prompt assertions read `--lead`), a new `dev/libexec/check-toss`, `dev/libexec/check-ralplan-state` (gate cases for `--in`).

Behaviour: as D2, D4, D6, D7. Exit codes unchanged in meaning: 2 for every new refusal of input, before Orca is asked anything.

`dev/libexec/check-toss` (python, executable, first `#:` line its summary, `--list`/`--only` like `check-execute-state`) runs `toss.sh` under a scratch git repository and a stub `orca` on `PATH` that answers `status`, `worktree create`, `agent launch`, `terminal list` the way `check-paralplan-state`'s stub does and records every call, with `ORCA_TERMINAL_HANDLE` set. Sections and what each must assert:

- `modes`: default and `-f` launch `--prompt /kein:fsd <rel>` with `--model opus --effort medium`; `-r` launches `/kein:ralplan <rel>` on opus/medium; `-x` launches `/kein:execute <rel>` with no `--executor` and no `--lead` on sonnet/high; `-x -l` launches `/kein:execute <rel> --lead`; `-r -l` launches `/kein:ralplan <rel> --lead`; `-f -l` writes `fsd-flags: --lead` into the document, and `-f -l --flags '--primed'` writes `fsd-flags: --lead --primed`.
- `bundling`: `-rxl` produces exactly the calls and header lines of `--ralplan --execute --lead`; `-xl` those of `--execute --lead`; `-lr` those of `-r -l`; `-q` and `-rq` are refused exit 2 with `unknown option -q` and make no orca call.
- `exclusions` (each exit 2, no orca call, message substring): `-f -r`, `-fx`, `-l --flags '--executor codex'`, `-l --flags '--planner lead'`, `-rx --flags '--primed'`, `--model a,b` without `-rx`, `--in <wt>` with `-r`, with `-f`, with `--here`, with `--name x`; `--in` naming a directory that is not a git toplevel; `--in` with a document outside it.
- `chain`: `-rx` launches `/kein:ralplan <rel>` on opus/medium and writes `toss-then: -x --model sonnet:high` and `report-to: <handle>` into the copy and not into the original; `-rxl --model opus:high,sonnet:medium` launches `/kein:ralplan <rel> --lead` on opus/high and writes `toss-then: -x -l --model sonnet:medium`.
- `then`: in a worktree whose ralplan run approved the plan, `toss.sh <plan> --then <requirements>` (requirements carrying `toss-then: -x -l --model sonnet:medium` and `report-to: term_orig`, `ORCA_TERMINAL_HANDLE=term_ralplan`) launches `--worktree path:<wt> --prompt /kein:execute <rel plan> --lead` on sonnet/medium, writes `report-to: term_orig` into the plan, makes no `worktree create` and no `terminal close`, and the plan still passes `state.py approved --run-root <wt runs>` afterwards. A requirements document without `toss-then:` is refused; a `toss-then:` carrying `-r` or `--flags` is refused; `--then` with `-x` on the command line is refused; a plan whose run is open is refused with the gate's message.
- `in`: `-x --in <wt>` launches with `--worktree path:<wt>` and no creation or copy, from a caller cwd in another repository with `CLAUDE_PROJECT_DIR` set to that other repository.

`check-ralplan-state` gate cases (approved-plans block): `toss "$TP" -x --in "$TREPO"` from `$WORK/toss-other` with `CLAUDE_PROJECT_DIR` pointing at `$WORK/toss-other` refuses an open run's plan (exit 2, run id in stderr, no orca call) and lets an approved plan reach the stub (exit 1 at the stub); this pins that the run root is the worktree's, not the caller's. The existing `--execute` cases keep passing unchanged.

paralplan: `check-paralplan-state` `section_toss_basic` asserts `--prompt /kein:execute .agents/kein/plans/first.md --lead`; `section_toss_flags` asserts `--lead --fsd `; a new case with `--execute-flags='--executor codex'` asserts the prompt carries `--executor codex` and no `--lead`.

Acceptance: `sh -n plugin/skills/toss/scripts/toss.sh` is clean; `check-toss`, `check-ralplan-state`, `check-paralplan-state` pass. A RED control for `bundling` (the split loop replaced by a refusal of `-[!-]?*`) makes `check-toss --only bundling` fail; run it once on a scratch copy as AGENTS.md describes (`KEIN_ROOT=<scratch>/plugin python3 dev/libexec/check-toss --only bundling`).

Verification: `dev/kein-dev check-toss`; `dev/kein-dev check-ralplan-state`; `dev/kein-dev check-paralplan-state`.

### Step 4 — skill text for toss and ralplan's tossed-run paragraph

Purpose: D3 and the compact explanation the owner asked for. Depends on Steps 1 and 3 (the text names their flags).

Locations: `plugin/skills/toss/SKILL.md`, `plugin/skills/ralplan/SKILL.md`.

toss `SKILL.md`:
- `description` names `/kein:ralplan` too; `argument-hint` reads `"<requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [worktree name] [flags of the run]"`.
- The mode table becomes D7's table with a `Use when` column (one clause per row), plus one row each for `-l`/`--lead` and `--in`. Below it, at most four bullets: short flags bundle; `-f` excludes `-r`/`-x` and `--in` is `-x` only; `-l` excludes `--planner`/`--executor` in `--flags`; `--model` under `-rx` takes two comma-separated values. The existing `--model` grammar bullet and the "fsd's own stage flags are not the mode flags" bullet stay, shortened.
- Step 1's last sentence names `/kein:ralplan --lead` as the route that keeps this session's context, and names `-r` then `-x --in` as the read-first route.
- Step 2's command line and its one-paragraph description match D7 (no "`--executor lead` is added").
- The approval-refusal paragraph adds that under `--in` the runs read are that worktree's.

ralplan `SKILL.md`: D3's paragraph. It names the `flow` condition, the `report-to:` send in the same command shape as execute line 73, the `toss-then:` command with `${CLAUDE_SKILL_DIR}/../toss/scripts/toss.sh`, that it is the run's last write in this worktree, and the `-x --in` command for the report when there is no `toss-then:`.

Acceptance:
- `wc -l plugin/skills/toss/SKILL.md` is not above today's 34 lines, and the mode explanation is the table plus at most four bullets.
- Every flag the toss table names is accepted by `toss.sh` (checked by `check-toss` `modes`/`bundling`), and every command written in either SKILL.md parses: `sh toss.sh <doc> --help` lists the same flags as the hint.
- `grep -n 'toss-then\|report-to' plugin/skills/ralplan/SKILL.md` shows the one paragraph, and it names `flow`.
- `claude plugin validate plugin` passes.

Verification: the greps above; `claude plugin validate plugin`; `dev/kein-dev check-stage-flags` (the ralplan hint is read again).

### Step 5 — docs for toss and the check table

Purpose: the en/ko docs describe what Steps 3-4 shipped, in the same commit as them.

Locations: `docs/en/guides/workflows.md` and `docs/ko/guides/workflows.md` (toss section ~77-90: examples gain `-r`, `-rx` and `-x --in`; the `--execute ... --executor lead` sentence goes), `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` (summary row ~35 and the toss entry ~258-272: modes, `-l`, `--in`, the chain and its reporting, `--model R[,X]`, the run root under `--in`, and that `report-to:`/`fsd-flags:`/`toss-then:` above the first `##` heading are not part of the reviewed text; the ralplan entry ~214-222 gains one sentence on reporting to `report-to`), `docs/en/contributing.md` and `docs/ko/contributing.md` (a `check-toss` row in the table ~58-84, and `check-toss` added to the sentence listing commands that take `--list`/`--only`).

Acceptance: `grep -rn -- '--executor lead' docs/*/guides/workflows.md docs/*/reference/skills.md` no longer pairs it with toss's `--execute`; each en file changed has its ko twin changed in the same commit (`git diff --name-only` lists both); `grep -n check-toss docs/en/contributing.md docs/ko/contributing.md` finds the row in both.

Verification: the greps above, then the closing run below.

### Closing verification

Once, at the end: `dev/kein-dev check-stage-flags`, `dev/kein-dev check-fsd-state`, `dev/kein-dev check-ralplan-state`, `dev/kein-dev check-paralplan-state`, `dev/kein-dev check-toss`, `dev/kein-dev check-spawn-guard` (toss stays classified), `claude plugin validate plugin`. Any failure stops the commit. Commit on `dev` as one `feat(toss): ...` commit, or one per step with that step's docs, never code without its docs.

## Pre-mortem

- **S1: the concurrent `keindenken/reconfirm-latest-verdict` branch and this change collide.** Caught by: a merge conflict in `plugin/skills/execute/SKILL.md` or `docs/*/reference/skills.md`, and `dev/kein-dev check-execute-state` plus `check-stage-flags` run after rebasing on whichever lands first · Prevented by: this plan edits no line of `plugin/skills/execute/scripts/state.py` or `dev/libexec/check-execute-state` (D1 keeps execute's `--lead` in skill text), and its edits to `execute/SKILL.md` are the hint and the line-28 read condition only · Acts on: the execute files the other branch touches, by leaving `state.py` and its check untouched and limiting `SKILL.md` to two lines · Residual: a textual conflict in `execute/SKILL.md` or the docs when both branches edited the same line, resolved by hand at merge.
- **S2: a ralplan run inside a tossed fsd run sends a stray report.** Caught by: Step 4's grep that the paragraph names the `flow` condition · Prevented by: the paragraph applies only when the run's state has no `flow`, which every fsd child run has · Acts on: the ralplan state's `flow` key, read by the lead from `reconcile`/state · Residual: compliance with skill text; no hook checks it.
- **S3: the chained execute starts while the ralplan session still writes in the same worktree.** Caught by: Step 4's grep that the paragraph orders `toss.sh --then` as the run's last write · Prevented by: skill-text ordering; the session's only later action is `orca orchestration send`, which writes nothing in the worktree · Acts on: the ralplan session's order of actions · Residual: compliance with skill text.
- **S4: the hash change moves an existing approval.** Caught by: Step 2's assertion that a plan without routing lines hashes as before, and the existing approved-plans cases · Prevented by: the exclusion covers only three keys above the first `## ` heading · Acts on: `review_text`'s input lines · Residual: a plan approved while such a line stood in its header now hashes differently from its receipt and reads as changed. Six committed plans carry a `report-to:` line today (`grep -ln '^report-to:\|^toss-then:' .agents/kein/plans/*.md`: `261202-cancel-skill-and-execute-close.md`, `261202-fsd-remove-running-stage-stop-block.md`, `261202-fsd-stop-guard-rearm.md`, `execute-default-run-path.md`, `lane-reports.md`, `tier-source-and-small-fixes.md`), all from earlier tossed runs whose copies were committed; their runs are temporary under `.agents/kein/runs/` and their execution is done, so the cost is only a re-toss of one of them, which would need ralplan again. Re-run the grep at execution time and name any plan still awaiting execution in the commit message.
- **S5: paralplan's tossed runs silently lose the lead executor.** Caught by: `check-paralplan-state` assertions on `--lead` (Step 3) · Prevented by: D8 · Acts on: the argument list paralplan builds for `toss.sh` · Residual: None.

## Open Questions

- paralplan's tossed runs keep `--executor lead` by default (D8) rather than adopting toss's new no-lead default. If the owner wants paralplan to follow toss, D8 is dropped and its two check assertions read no `--lead`; nothing else moves.
- `--flags` is refused under `-rx` (D7). If the owner wants flags in the chain, the smallest extension is `--flags` for ralplan and a `toss-then:` copy of an execute-only `--flags` string; until then the route is `-r`, then `-x --in`.
- `--in` is `-x` only. Running `-r` into an existing worktree is not asked for; allowing it later is a relaxation of one refusal.
