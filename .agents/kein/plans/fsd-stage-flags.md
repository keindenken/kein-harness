# `/kein:fsd` carries ralplan's and execute's flags

Status: Draft — provisionally executable as written. The owner's decisions are fixed, including the four rulings on the earlier Open Questions (decisions 10 to 13): a flag that only a stage this run does not run would take is dropped with a notice; the later source wins one flag at a time, with each source's override over its shared flag; the schema may pass its unenforced 9000-byte figure; and there is no preview subcommand. Every mechanical choice is settled from the code below, and no question is open.

## Outcome and boundaries

`/kein:fsd <input> [flags]` takes ralplan's and execute's flags, either on the command line or in one `fsd-flags:` line in the requirements or plan document it starts from. `ocs state fsd start` resolves them per stage. It refuses a flag name no stage takes and any value its stage would refuse. A known flag that only a stage this run does not run would take is dropped, with a one-line notice on stderr. The result is recorded in fsd state as `stage_flags`. From then on `gap`'s action names each stage's invocation with that stage's flags, so the lead's existing "invoke the stage `gap` names" (`plugin/skills/fsd/SKILL.md` Entry step 3, "Between stages") carries them. A run with no flags anywhere writes no `stage_flags` key and prints exactly what it prints today.

Owner decisions, fixed (supplied by the task, not reopened here):

1. A shared flag is written once and routed to every stage that accepts it. ralplan takes `--reviewer`, `--planner`, `--primed`, `--max-rounds`, and execute takes `--reviewer`, `--executor`, `--primed`, `--max-rounds`. A flag no stage accepts is refused at `start`.
2. There is one override form only, `--<stage> "<that stage's flags>"`, and it wins over a shared flag for that stage. There is no dotted form.
3. There are two sources, the start document and the command line, and the command line wins. A document with no flags line behaves exactly as today.
4. The document is a source because fsd-handoff's launch prompt must stay one short line.
5. The resolved flags are fixed in fsd state at `start`, and `gap`'s action carries them, with no new prose rule for the lead.
6. A routing table lives with the code, and a `dev/kein-dev` check fails when it drifts from the stages' `argument-hint`s.
7. The flags line is written before `start`. Editing it afterwards is an amendment, not a flag change.
8. fsd's replacement execute command in `_guard_action` carries the run's recorded flags.
9. Out of scope: changing ralplan's or execute's own flags, and `--planner lead`.
10. A flag whose name is in `STAGE_FLAGS` but which only a skipped stage would take is not refused. It is dropped, and `start` prints a one-line notice on stderr naming the flag and the stage. Only a name no stage in the table accepts is refused, together with the parse and value-grammar refusals. The reason: fsd-handoff writes the same line into several worktrees' documents, whose runs may start at different stages, and a refusal there stops a session nobody is watching.
11. The later source wins one flag at a time, and the command line is the later source. Within one source, the `--<stage>` override wins over that source's shared flag.
12. `state-schema.md` may pass the unenforced 9000-byte figure.
13. No read-only `ocs state fsd flags` subcommand is added. The command surface grows only when it is shown to be lacking, and here it is not shown to be. After decision 10, only an unknown name, a parse error or a bad value refuses at `start`. The line is usually written by the orchestrating agent. A refusal is visible and recoverable: the launched session reports it and stops, the line is fixed, and the run is started again. The reopen trigger is recorded in `.agents/docs/skills/fsd/open.md` (task-003).

Non-goals:

- No change to `plugin/skills/ralplan/`, `plugin/skills/execute/`, `plugin/skills/interview/` or `plugin/skills/plan/`. Their hints are what the drift check reads, not what it edits.
- No change to `hook.py`. The hooks print `gap`'s action, and the action is where the flags go.
- No change to `agents/`, `plugin/agents/`, AGENTS.md or the version files.
- `report` does not list the flags.

## Repository evidence the design rests on

- The stages' flags exist only in each SKILL.md's `argument-hint`: `plugin/skills/ralplan/SKILL.md:4`, `plugin/skills/execute/SKILL.md:4`. `plugin/skills/interview/SKILL.md:4` is `"[idea or problem to clarify]"`, with no flag.
- The value grammars differ per stage, and the hints show less than the grammar:
  - ralplan's `--reviewer` is a comma-separated vendor list in which a vendor may carry `:advisory` (`plugin/skills/ralplan/references/lanes.md:8-17`).
  - execute's `--reviewer` is a comma-separated vendor list with no suffix ("Every lane blocks", `plugin/skills/execute/references/lanes.md:8,20`).
  - `--planner` takes only `codex` ("refuse any other `--planner` value", ralplan `lanes.md:23`).
  - `--executor` takes exactly one of `claude`, `codex`, `lead` (execute `lanes.md:8,22`).
  - `--max-rounds` must be a positive integer in both (`plugin/skills/ralplan/scripts/state.py:417-418`, `plugin/skills/execute/scripts/state.py:1081-1082`), and `--primed` is a switch in both.
- Only three of execute's flags are `start` arguments: `--primed`, `--executor` with `choices=("lead",)`, and `--max-rounds` (`plugin/skills/execute/scripts/state.py:2772-2777`). `--reviewer` and `--executor claude|codex` are lane routing that the lead does.
- fsd's `start` parser is at `plugin/skills/fsd/scripts/state.py:2771-2783`. `start()` is at `:2363`, and it builds `next_action` as `f"invoke /{entry_skill} {target}"` at `:2400`.
- Every `invoke /kein:<stage>` action except two comes from `_stage_invocation` (`:1579-1593`). It is called by the entry-pending row (`:1662`) and by every `_next_stage_row` branch (`:1596-1634`). The two exceptions are the chained ralplan head `head = f"invoke /kein:ralplan {shlex.quote(str(requirements_path))}"` (`:2578`) and `start`'s `next_action` (`:2400`).
- `hook.py` replaces `<state>` only in the part of the action before the first `CHAIN_SUFFIX_SEPARATOR`, which is a newline (`plugin/skills/fsd/scripts/hook.py:228-236`, `state.py:52-54`). A flag rendered into the head therefore has to be newline-free.
- `_guard_action` (`state.py:1781-1801`) prints `ocs state execute start --run-root <runs/execute> --slug <s> --kind plan --input <plan> --worktree <root> --tasks <...>` at `:1796-1798`, with no `--primed`, `--max-rounds` or `--executor lead`. No fsd code builds a ralplan command, so decision 8 has only this one site.
- Optional top-level keys live in `FSD_OPTIONAL` (`state.py:66`, with the comment at `:61-65`). `validate_transition` freezes `pipeline` and `chain` with `_optional_field_changed` (`:640-645`), and `checkpoint` goes through `validate_transition`. `pipeline` is the precedent: it is written by `start` only when it differs from the default (`:2403-2404`), so a default run's state is unchanged.
- `continue_chain` builds the next slice at `state.py:2690-2713`. It copies `pipeline` (`:2704-2705`) and then computes `next_action` from `next_candidate` (`:2713`), so a key copied before that line is visible to the head.
- `status` adds `chain` and `continued` only when present (`state.py:1743-1748`).
- The readers a flags line must not break:
  - Interview's `validate_requirements` (`plugin/skills/interview/scripts/validate_artifacts.py:98-115`) takes the first `^Status:` line and requires the headings. It rejects `\bRound\s+\d+\b` (`:53-57`), which `--max-rounds 3` does not match because `s` follows `round`.
  - fsd's `_requirements_status` needs exactly one `^Status:` line (`state.py:73,170-172`).
  - ralplan's `validate_plan_text` and `parse_plan_text` need one `^Status:` line and a `# ` title (`plugin/skills/ralplan/scripts/state.py:132-135,153-176`).
  - ralplan's `review_text` drops only lines starting `Status:` (`:140-150`), so a flags line in a plan is review content.
  - ralplan's `--input` hashes the requirements file's bytes (`:906`), and execute hashes its input.
  - The interview ledger is a separate file with frontmatter (`validate_artifacts.py:71-96,118`). No flags line goes in it.
  - `_acceptance_criteria` reads only under `## Acceptance criteria` (`state.py:2435-2443`).
- argparse reads an option value that starts with `--` and has no space as an option. Probed with `/usr/bin/python3` 3.9.6: `--flags '--reviewer codex'` parses, `--flags=--primed` parses, and `--flags --primed` exits 2 with "expected one argument".
- `plugin/skills/fsd/references/state-schema.md` is 8976 bytes. The 9000 figure is a completion condition from `.agents/kein/plans/state-simplify-stage3.md:267` and `.agents/kein/plans/state-simplify-stage4.md:108`. `grep -rn state-schema dev/libexec plugin/libexec` finds nothing, so no check enforces it. execute's schema already passes its own figure (9267 bytes against 7680), as `.agents/kein/plans/execute-executor-lead.md:41,116` recorded.
- The checks:
  - `dev/libexec/check-fsd-state`, `check-fsd-flow` and `check-fsd-hooks` register self-contained sections in `SECTIONS` (`check-fsd-state:7034`, `check-fsd-flow:1773`, `check-fsd-hooks:2820`), and `--only <name>[,<name>...]` runs just those.
  - Full-run wall times measured on this checkout with the three running concurrently: `check-fsd-state` about 5 minutes, `check-fsd-flow` about 2.5 minutes, `check-fsd-hooks` about 2 minutes.
  - `check-fsd-state`'s `help` section asserts needles in `start --help`, not the whole usage (`:6194-6222`), so a new option does not break it.
  - `dev/kein-dev` lists every executable in `dev/libexec/` by its first `#:` line (`dev/kein-dev:48-58`), so adding the file is the whole registration. `docs/en/contributing.md:58-78` and its ko pair hold the human table of check commands.
- Human docs that state fsd's or fsd-handoff's arguments: `docs/{en,ko}/reference/skills.md:19-20,67,79-81` and `docs/{en,ko}/guides/workflows.md:56-77`.

## Settled design

**The routing table.** `plugin/skills/fsd/scripts/state.py` gains `STAGE_FLAGS`. It is the only place that says which stage takes which flag and what value each one takes:

```python
# flag -> {stage: grammar}; order here is render order.
# grammar: ("switch",) | ("count",) | ("choice", values) | ("vendors", values, advisory_allowed)
STAGE_FLAGS = {
    "--reviewer":   {"ralplan": ("vendors", ("claude", "codex"), True), "execute": ("vendors", ("claude", "codex"), False)},
    "--planner":    {"ralplan": ("choice", ("codex",))},
    "--executor":   {"execute": ("choice", ("claude", "codex", "lead"))},
    "--primed":     {"ralplan": ("switch",), "execute": ("switch",)},
    "--max-rounds": {"ralplan": ("count",), "execute": ("count",)},
}
```

- A `switch` takes no value and is stored as `true`.
- A `count` is a positive decimal integer, stored as an int.
- A `choice` is one of its values, stored as the string.
- `vendors` is a comma-separated list of distinct values from its set, each optionally suffixed `:advisory` where that is allowed. It is stored as the string as written.
- A code comment beside the table cites the two `lanes.md` lines that the hints do not show, the list form and `:advisory`.
- The stages that can take flags are the table's stages, `ralplan` and `execute`. `--<stage>` exists for exactly those two. `--interview`, a document stage's name and `--closeout` are refused as flags no stage takes, because no entry stage would ever make them reach one.

**fsd validates values, not only names.** A stage that refuses a value does so after the interview's approval, when "Nobody is watching the run" (`plugin/skills/fsd/SKILL.md:50`). The run would then wait on that refusal until the user came back, so fsd checks values at `start`. There, a refusal stops the run before any stage spends work, and the line can be fixed and the run started again.

- It checks only the grammar. Whether a lane roster makes sense, for example a ralplan `--reviewer codex:advisory` with no blocking lane, is the stage's own business.
- Values are checked for both table stages, whether or not this run runs them. A line is then valid or invalid whatever stage its run enters at. That is what lets fsd-handoff write one line into several worktrees' documents: a line that starts one of those runs starts them all. A typo in a value that a skipped stage would get still refuses.

**Parsing one source.** A source is one string: the `--flags` value, or the document line's text after `fsd-flags:`. It is split with `shlex.split`, then read left to right:

- `--name value` and `--name=value` both work, and a `switch` takes no value.
- `--ralplan '<flags>'` and `--execute '<flags>'` take one token, which is itself parsed the same way, against that stage's flags only. A nested `--<stage>` is refused.
- These are refused: a token that is not a known flag; a flag repeated within a source's shared part or within one override; a flag that the stage named by an override does not take; a missing value; an empty override.

**Combining sources.** Each source is resolved for both table stages, and then the sources are merged. There are two levels, and both work one flag at a time:

- Within one source, the source's shared flags go to each table stage that takes them. Then that source's `--<stage>` override replaces them for that stage, flag by flag.
- Across sources, the command line's per-stage result replaces the document's, flag by flag, because the command line is the later source.

For one flag and one stage, the full precedence is: command-line override > command-line shared > document override > document shared. Two examples:

- `--reviewer codex --ralplan '--reviewer claude,codex'` gives ralplan `claude,codex` and execute `codex`.
- A document line `--reviewer codex --ralplan '--reviewer claude,codex'` under a command line `--reviewer claude` gives both stages `claude`, because the command line's shared flag beats the document's override.

Values are validated on this merged result against each table stage's grammar. A refusal names the stage, the flag and the value, and says that `--<stage> '<flag> <value>'` gives one stage its own value. For example, a shared `--reviewer claude,codex:advisory` is refused for execute unless an override gives execute its own `--reviewer`.

**Which stages receive, and what is dropped.** After validation, a stage keeps its flags only if this run runs it: the stage is in the pipeline and not `skipped` at `start`. An approved plan's entry skips ralplan, and a `--pipeline` without execute has no execute.

- A flag or override that reaches no stage of this run is dropped, not refused. Examples are `--planner codex` or `--ralplan '--primed'` on a run entering at execute, and `--executor lead` on `--pipeline interview,ralplan`.
- For each such flag or override, `start` prints one line on stderr and still exits 0. The line names the flag as written and the stage, and says whether the stage is skipped or not in the pipeline, for example `fsd: --planner codex dropped: only ralplan takes it, and this run skips ralplan`. Lines are not repeated when both sources carry the same flag.
- A shared flag that some running stage still receives prints nothing. `--reviewer codex` on a run entering at execute goes to execute, and nothing the user wrote is lost.
- An override for a stage outside the pipeline is dropped the same way as one for a skipped stage. Both are the case the ruling covers: a stage this run does not run. The code gives no reason to treat them apart, because `validate_state` admits `stage_flags` keys only for stages that run, and both are filtered at the same point.
- A stage left with no flags is left out of `stage_flags`.
- The reason for dropping: fsd-handoff writes the same line into several worktrees' documents, whose runs may start at different stages. A refusal there would stop a session nobody is watching over a flag that run never needed. The refusals that remain are the ones that are wrong whatever stage a run enters at: an unknown name, a parse error, and a bad value.

**The document line.** The line is an unindented `fsd-flags: <flags>` that comes before the document's first `## ` heading. In a requirements document it goes below `Date:`, and in a plan below `Status:`.

- It is read whenever `--input` names an existing file: a requirements or plan document, or an idea written to a file, which is what fsd-handoff step 1 does with a bare idea before it writes the line. An idea given as text has no document, so its flags come from the command line only.
- It does not break the existing readers (evidence above). It is not a `Status:` line, so the requirements check, `_requirements_status` and ralplan's Status reading are untouched. Flag syntax cannot spell `Round <digits>`, so interview's history check passes.
- The line is bytes in a hashed file. Writing it before `start` is the only way to make it count (decision 7), and changing it later changes nothing fsd reads. In a plan it is review content, which a Draft plan entering at ralplan shows to its reviewers as one more header line.
- The header-only rule keeps a document that quotes the syntax in its body from setting flags. Two such lines in the header, or an empty one, are refused.
- Nothing writes the line into the interview ledger, and the interview's own output is never read for flags. At idea entry, `start` has already run before the interview writes anything.

**The state key.** `stage_flags` is an optional top-level key, added to `FSD_OPTIONAL`. `start` writes it only when at least one stage receives a flag:

```json
"stage_flags": {"ralplan": {"--reviewer": "codex", "--planner": "codex"},
                "execute": {"--reviewer": "codex", "--executor": "lead", "--primed": true, "--max-rounds": 3}}
```

- `validate_state` checks the key's shape:
  - it is a non-empty object;
  - each key is a table stage that is in the pipeline and not `skipped`;
  - each value is a non-empty object of flags that the stage takes;
  - each value passes the grammar, with JSON `true` for a switch and an int for a count.
- `validate_transition` refuses adding, dropping or changing it, through `_optional_field_changed`, beside `pipeline`. A hand `checkpoint` therefore cannot change the flags either.
- `continue_chain` copies it into the next slice with `copy.deepcopy`, beside `pipeline` and before `next_action` is computed. The successor's stages are ralplan and execute, both pending, so the copied key still validates. The flags were fixed at slice 1's `start`, and a slice does not re-read the document.
- `status` adds `stage_flags` when present, as it adds `chain`. A lead that compacts mid-stage reads the current stage's flags there, because `gap` names only the next stage.

**Rendering.** `_stage_flag_args(state, stage)` returns the stage's flags as one string in table order, with each value through `shlex.quote`: ` --reviewer codex --primed --max-rounds 3`. It returns `""` when the stage has none. It is appended at three places:

- In `_stage_invocation`, right after the quoted target and before `, using …`, for ralplan and execute only. An interview or document-stage action never carries flags.
- In `_chain_ralplan_action`'s head, before `CHAIN_SUFFIX_SEPARATOR`.
- In `start`'s default `next_action`.

A validated value cannot hold a newline, so the head that `hook.py` substitutes stays whole. When the state has no `stage_flags`, every action and `next_action` is byte-identical to today's.

**The replacement execute command.** `_guard_action` adds the execute flags that `ocs state execute start` takes, rendered after `--worktree …` and before `--tasks …`: `--primed` when it is set, `--max-rounds <n>`, and `--executor lead` only when the value is `lead`. `--reviewer` and `--executor claude|codex` are left out, because `start` refuses them and the lead's own execute invocation still holds them. Without execute flags, the text is byte-identical to today's.

**The CLI.**

- `start` gains `--flags`, with help text that names the `--flags=<text>` form and why it needs the `=` (the argparse probe above).
- There is no preview subcommand (decision 13). `start` is the resolver's only caller. A line that `start` refuses is found when the run starts: the session reports the refusal and stops, someone fixes the line, and the run is started again. The resolver still returns the flags and the notices together, so that a later check mode on `start` could reuse it unchanged. `.agents/docs/skills/fsd/open.md` records when to build one (task-003).

**The drift check.** `dev/libexec/check-stage-flags` is Python 3.9-compatible. It imports fsd's `state.py` from `$KEIN_ROOT/skills/fsd/scripts/` and reads the `argument-hint` from the frontmatter of `$KEIN_ROOT/skills/{interview,ralplan,execute,fsd}/SKILL.md`. In a hint, each `[--name …]` bracket is one flag, and a bracket that does not start with `--` is positional and ignored. It fails, one line per drift, when any of these is true:

- For a stage among `interview`, `ralplan` and `execute`, the set of flag names in its hint differs from the set `STAGE_FLAGS` routes to it. For interview both sets are empty.
- A routed flag's hint value disagrees with its grammar:
  - an empty spec must be `switch`;
  - `<n>` must be `count`;
  - an `a|b|…` spec must be `choice` or `vendors` with exactly that value set.
- fsd's own hint does not name exactly the table's flags plus `--<stage>` for each table stage.

**Prose.**

- fsd `SKILL.md`:
  - The hint becomes `"<idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex] [--executor claude|codex|lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']"`. Single quotes keep the YAML a plain double-quoted string.
  - Entry step 1 passes the flags after the input verbatim as one `--flags=` value, and says why the `=` is needed.
  - Entry step 1 says `start` reads the document's `fsd-flags:` line as well.
  - Entry step 1 says a refusal is reported to the user rather than retried without the flags. A refusal is always an unknown name, a parse error or a bad value, so it is wrong in every run, and retrying without the flags would drop the rest of them silently.
  - A drop notice needs no action: `start` has already recorded the run without that flag.
  - Nothing else changes. Step 3's "invoke the stage `gap` names" already carries the flags.
- fsd-handoff `SKILL.md`:
  - The hint gains `[fsd flags]`.
  - Step 1 says the flags go into the document as its `fsd-flags:` line above the first `##` heading, written before step 3 copies the document. The mechanism goes beside it: the launched session sees only the path.
  - Step 1 adds no check command. The launched session's `start` is the check, and its refusal is reported by fsd's Entry step 1.
  - Step 4 is unchanged.
- `.agents/docs/skills/fsd/open.md` gains a thread in that file's shape: a `##` heading, the reasoning, and a **Reopen when** line. It says why there is no preview command:
  - after the drop rule, only an unknown name, a parse error or a bad value refuses at `start`;
  - the line is usually written by the orchestrating agent;
  - a refusal is visible and recoverable, because the launched session reports it and stops, the line is fixed, and the run is started again.

  It reopens when a handoff-launched run stops at `start` on its `fsd-flags:` line, and the shape then would be a check mode on `start`, which resolves and prints without writing, rather than a new subcommand.

**Commits.** One per accepted task, with no push, each en/ko pair in the same commit, and any provenance in the commit body (`plugin/prompts/standing-prompt.md`):

- task-001 and task-002 as `feat(fsd): ...`;
- task-003 as `docs(fsd): ...`;
- task-004 as `feat(fsd): ...`;
- task-005 as `docs(fsd): ...`.

## Tasks

Order: task-001, task-002, task-003, then task-004 and task-005 in either order.

- task-002 reads the key that task-001 writes.
- task-003's prose names the command that task-001 adds.
- task-004 checks fsd's hint, which task-003 writes.
- task-005 describes what the earlier tasks settle.

Detectors, run from the repository root over a task's added lines. Each is expected to print nothing. `<files>` stands for the task's scope.

```sh
# hard-wrap candidates in prose (.md): an added line that is not a heading, table row, list item, fence, quote or blank, and does not end a sentence or a construct
git diff -U0 HEAD -- <md files> | grep -E '^\+[^+]' | grep -vE '^\+(\s*$|#|\||\s*- |\s*\* |\s*[0-9]+\. |```|> )' | grep -vE '[.:;)`"*|]$'
# hard-wrap candidates in Python comments: an added comment line that does not end a sentence
git diff -U0 HEAD -- <py files> | grep -E '^\+\s*# ' | grep -vE '[.:;)`"]$'
# plan labels and provenance that belong in the commit message
git diff -U0 HEAD -- <files> | grep -E '^\+[^+]' | grep -nE 'task-00[0-9]|[Oo]wner decision|Decision [0-9]|\bS[0-9]\b|this plan|Open Question'
# model names in prompt prose (AGENTS.md)
git diff -U0 HEAD -- <files> | grep -E '^\+[^+]' | grep -niE 'opus|sonnet|haiku|gpt-|gemini'
```

Long checks, measured on this checkout: a full `check-fsd-state` takes about 5 minutes, `check-fsd-flow` about 2.5 and `check-fsd-hooks` about 2. Iterate with `--only`. Make each full run once, at the point the task names, and wait for it to finish. If the tool backgrounds it, wait for the completion notice and read its exit status. A backgrounded run that has not reported is not a result, and the task is not submitted on one. The drift check runs in about a second.

### task-001: `start` resolves and records the stages' flags

Scope: `plugin/skills/fsd/scripts/state.py`, `dev/libexec/check-fsd-state`, `plugin/skills/fsd/references/state-schema.md`.

Completion condition:

- `STAGE_FLAGS` is in `state.py` exactly as in Settled design, with the comment citing `lanes.md` for the list form and `:advisory`.
- The resolver implements "Parsing one source", "Combining sources", "Which stages receive, and what is dropped" and "The document line". `start` is its only caller.
  - Each refusal raises `ValueError` before anything is written.
  - The resolver returns the drop notices beside the flags. `main` prints them to stderr, one line each, and the exit status stays 0.
- `start --flags=<text>` writes `stage_flags` exactly when some stage receives a flag. `start` without flags, over a document without the line, writes a state with no `stage_flags` key.
- `stage_flags` is in `FSD_OPTIONAL`. `validate_state` enforces "The state key"'s shape, and `validate_transition` refuses any change to it.
- No `flags` subcommand is added: `python3 plugin/skills/fsd/scripts/state.py --help` lists the same subcommands as at HEAD.
- New comments give mechanism, one line each, and no incident history. No syntax is newer than Python 3.9.
- `state-schema.md` gains:
  - `"stage_flags"` in the JSON block;
  - `stage_flags` in the optional-keys sentence;
  - `[--flags=<text>]` on the `start` usage line, and no new command line;
  - one paragraph covering:
    - the two sources and the `fsd-flags:` line's place;
    - the precedence, command-line override > command-line shared > document override > document shared;
    - `STAGE_FLAGS` as the table;
    - what `start` refuses (an unknown name, a parse error, a bad value for either stage) and what it drops with a stderr notice (a flag only a stage this run does not run would take);
    - the key frozen and copied by `continue`;
    - `gap` appending the flags.
  - Nothing else changes. The file passes 9000 bytes, as decision 12 allows.
- `check-fsd-state` gains a standalone section, `stage-flags-start`, registered in `SECTIONS`. Over its own repository, with requirements, a Draft plan and an Approved plan built by the file's existing writers, it proves the following.
  - Readers unbroken. A requirements file with `fsd-flags: --reviewer codex --max-rounds 3 --execute '--executor lead'` below `Date:` still passes `validate_artifacts.py requirements`. A plan with the line below `Status:` still passes ralplan's `validate_plan_text` and keeps its `parse_plan_text` status. Each still classifies as before: Approved requirements enter `ralplan`, a Draft plan enters `ralplan`, and an Approved plan enters `execute`.
  - The recorded key. The requirements run records `{"ralplan": {"--reviewer": "codex", "--max-rounds": 3}, "execute": {"--reviewer": "codex", "--executor": "lead", "--max-rounds": 3}}`.
  - The off-switch. The same documents without the line, and an idea with no `--flags`, give states with no `stage_flags` key and the same `next_action` as today's code path.
  - The command line wins. `--flags='--reviewer claude'` over that requirements document gives `--reviewer claude` to both stages and keeps the document's `--max-rounds 3` and execute's `--executor lead`.
  - An override wins within its source. `--flags="--primed --ralplan '--primed --planner codex'"` gives ralplan `--primed` and `--planner codex` and gives execute `--primed`. `--flags=--primed` parses.
  - The full precedence, over a requirements document whose line is `fsd-flags: --reviewer codex --ralplan '--reviewer claude,codex'`:
    - with no `--flags`, ralplan gets `claude,codex` and execute gets `codex` (document override > document shared);
    - with `--flags='--reviewer claude'`, both get `claude` (command-line shared > document override);
    - with `--flags="--reviewer claude --ralplan '--reviewer codex'"`, ralplan gets `codex` and execute gets `claude` (command-line override > command-line shared).
  - An idea takes command-line flags. An idea with `--flags='--executor lead'` records execute's flag, and the interview stage has no key.
  - Refused with no write, so the run root has no new directory, each message naming the rule:
    - an unknown `--foo`;
    - `--interview '--primed'`;
    - a nested override;
    - a repeated flag;
    - `--max-rounds 0` and `--max-rounds x`;
    - `--planner claude`;
    - `--executor lead` given to ralplan by override;
    - a shared `--reviewer claude,codex:advisory` with no execute override (the message names execute and the override form), while the same value with `--execute '--reviewer claude,codex'` is accepted;
    - `--planner claude` on the Approved plan: ralplan is skipped, and the value is still checked;
    - two `fsd-flags:` lines in a header, and an empty one.
  - Dropped with a notice. Each of these exits 0 and writes its state. Its stderr carries exactly one notice line that names the flag as written, the stage, and whether the stage is skipped or not in the pipeline. The recorded state omits the dropped flag:
    - `--planner codex --primed` on the Approved plan records `{"execute": {"--primed": true}}`;
    - `--ralplan '--primed' --max-rounds 2` on the Approved plan records `{"execute": {"--max-rounds": 2}}`;
    - `--executor lead --primed` on `--pipeline interview,ralplan` records `{"ralplan": {"--primed": true}}`;
    - `--planner codex` alone on the Approved plan writes no `stage_flags` key at all;
    - the same flags written in the document's line instead of on the command line give the same states and the same notices.
  - No notice for a flag that still lands. `--reviewer codex` on the Approved plan records `{"execute": {"--reviewer": "codex"}}`, and stderr is empty.
  - Header only. A document with `fsd-flags: --primed` only below its first `## ` heading records nothing.
  - The freeze. A hand `checkpoint` that adds, drops or changes `stage_flags` is refused. So is a candidate whose `stage_flags` names a skipped stage, or carries `"--max-rounds": "3"`.

Verification path:

- `dev/kein-dev check-fsd-state --only stage-flags-start` exits 0, and so does `KEIN_ROOT="$PWD/plugin" /usr/bin/python3 dev/libexec/check-fsd-state --only stage-flags-start` (Python 3.9).
- While iterating, also run `--only scenario1-input-classification,scenario1b-relative-input-resolves-against-worktree,pipeline-shape,document-start,chain-schema,help`.
- Then one full `dev/kein-dev check-fsd-state`, waited for, exit 0. The diff of `dev/libexec/check-fsd-state` adds the new section and its `SECTIONS` entry and edits no existing assertion. That is the evidence that a state without `stage_flags` loads as before.
- `python3 plugin/skills/fsd/scripts/state.py start --help` shows `--flags`. `git diff HEAD -- plugin/skills/fsd/scripts/state.py | grep 'add_parser('` prints nothing.
- `wc -c plugin/skills/fsd/references/state-schema.md` is reported in the task's evidence.
- The detectors print nothing over `state-schema.md`, and the Python-comment, plan-label and model-name detectors print nothing over `state.py`.

Rationale: decisions 1, 2, 3, 5, 7 and 10 to 13, with one resolver so that `start` and the validator read one table.

### task-002: every invocation fsd names carries the stage's flags

Scope: `plugin/skills/fsd/scripts/state.py`, `dev/libexec/check-fsd-state`, `dev/libexec/check-fsd-flow`, `dev/libexec/check-fsd-hooks`.

Completion condition:

- `_stage_flag_args` renders as in Settled design. `_stage_invocation`, `_chain_ralplan_action`'s head and `start`'s default `next_action` append it for ralplan and execute only.
- `_guard_action` renders `--primed`, `--max-rounds <n>` and `--executor lead` from `stage_flags["execute"]` after `--worktree …`, and nothing else from it.
- `continue_chain` copies `stage_flags` before computing `next_action`, and `status` adds it when present.
- With no `stage_flags`, every action, `next_action`, guard text and `status` output is byte-identical to HEAD's.
- `check-fsd-state` gains `stage-flags-gap`, registered in `SECTIONS`. It proves each of the following, writing the expected text out in the test rather than calling the code under test:
  - `gap` on a requirements run with flags names `invoke /kein:ralplan <quoted path> --reviewer codex --max-rounds 3`.
  - Once ralplan completes, `gap` names `invoke /kein:execute <quoted plan> --reviewer codex --executor lead --max-rounds 3`.
  - On an idea run with execute flags, the interview-pending action carries no flag. After the interview completes, the ralplan action carries none, because ralplan received none, and the execute action carries execute's.
  - A `--pipeline probe,ralplan,execute` run's document-stage action carries no flag, and the ralplan action after the document carries ralplan's.
  - `start`'s `next_action` ends with the entry stage's flags.
  - `status` shows `stage_flags`, and a run without the key shows no such field.
- `check-fsd-state` gains `stage-flags-chain`, registered in `SECTIONS`. A chained `continue` from a run with flags gives the successor the same `stage_flags`, and the successor's `gap` head, before the first newline, is `invoke /kein:ralplan <quoted path> --reviewer codex --max-rounds 3`. The existing chain sections' assertions are unchanged.
- `check-fsd-flow` gains `flow-guard-restart-flags`, registered in `SECTIONS` and reusing `_section_flow_guard_restart`'s fixture helpers. On a run started with `--flags='--primed --max-rounds 2 --executor lead --reviewer codex'`, the printed recovery contains `--primed --max-rounds 2 --executor lead` and no `--reviewer`. Run as printed, with the placeholders filled as `flow-guard-restart` fills them, it gives a replacement execute state with `primed: true`, `max_rounds: 2` and `executor: "lead"` that joins the flow.
- `check-fsd-hooks` gains `stage-flags-stop-reason`, registered in `SECTIONS`. A Stop on an entry-pending run with flags blocks with a reason that carries the flags. The chained successor's reason has `<state>` substituted in the head and the flags intact before the separator.

Verification path:

- `dev/kein-dev check-fsd-state --only stage-flags-gap,stage-flags-chain`, `dev/kein-dev check-fsd-flow --only flow-guard-restart-flags` and `dev/kein-dev check-fsd-hooks --only stage-flags-stop-reason` exit 0. The same `--only` runs exit 0 under `KEIN_ROOT="$PWD/plugin" /usr/bin/python3 dev/libexec/<check>`.
- While iterating, also run:
  - `check-fsd-state --only scenario8d-guard-action-literal-recovery-text,chain-continue,chain-gap-status,document-stage,pipeline-gap,flow-join-full-drive`;
  - `check-fsd-flow --only flow-guard-restart`;
  - `check-fsd-hooks --only entry-stage-pending,ralplan-completed,chain-hooks,guard-recovery-chain-runs-and-joins`.
- Then one full run each of `check-fsd-state`, `check-fsd-flow` and `check-fsd-hooks`, each waited for, each exit 0. No existing assertion is edited. That is the evidence that runs without flags print what they did.
- The Python-comment, plan-label and model-name detectors print nothing over `state.py`.

Rationale: decisions 5 and 8. Every place that names a stage invocation reads the one key.

### task-003: the fsd and fsd-handoff skills say how flags are given

Scope: `plugin/skills/fsd/SKILL.md`, `plugin/skills/fsd-handoff/SKILL.md`, `.agents/docs/skills/fsd/open.md`.

Completion condition:

- fsd `SKILL.md`:
  - The `argument-hint` is exactly the string in Settled design.
  - Entry step 1 runs `start` with `--flags=<the flags after the input, verbatim>` when the invocation carried any, with the `=` mechanism beside it.
  - Entry step 1 says `start` also reads the document's `fsd-flags:` line.
  - Entry step 1 says a refusal (a flag name no stage takes, a parse error, or a value its stage refuses) is reported to the user, not retried without the flags, and that the mechanism is that a refusal is wrong for every run.
  - Entry step 1 says a drop notice needs no action.
  - Nothing else in the file changes.
- fsd-handoff `SKILL.md`:
  - The `argument-hint` is `"<requirements or plan path> [worktree name] [fsd flags]"`.
  - Step 1 puts given flags into the document as one `fsd-flags: <flags>` line above its first `##` heading, before step 3. It says why: the launched session sees only the path.
  - Step 1 names no check command.
  - Step 4 is unchanged.
- No sentence restates what `gap` already carries, and none adds a rule about invoking stages.
- `.agents/docs/skills/fsd/open.md` gains the no-preview thread described in Settled design, under its own `##` heading, ending in a **Reopen when** line. That line names the trigger (a handoff-launched run that stops at `start` on its `fsd-flags:` line) and the shape (a check mode on `start`, not a subcommand). Nothing else in the file changes.

Verification path:

- `grep -n 'argument-hint' plugin/skills/fsd/SKILL.md plugin/skills/fsd-handoff/SKILL.md` shows both hints.
- `grep -n -- '--flags=' plugin/skills/fsd/SKILL.md` hits Entry step 1.
- `grep -n 'fsd-flags:' plugin/skills/fsd-handoff/SKILL.md` hits step 1, and `grep -rn 'state fsd flags' plugin/ docs/` prints nothing.
- `git diff HEAD -- plugin/skills/fsd-handoff/SKILL.md` leaves step 4's launch line byte-identical.
- `grep -n 'Reopen when' .agents/docs/skills/fsd/open.md` shows the new thread's line, and `git diff HEAD -- .agents/docs/skills/fsd/open.md` only adds lines.
- `claude plugin validate plugin --strict` exits 0.
- The four detectors print nothing over both SKILL.md files. Over `open.md`, which is a record and not a standing prompt, only the model-name and hard-wrap detectors apply.

Rationale: decisions 3, 4, 5 and 13. The lead passes the flags through once, and the handoff writes them where the one-line prompt cannot carry them. The open.md thread keeps the preview decision reopenable on evidence.

### task-004: `check-stage-flags` fails when the table drifts from the hints

Scope: `dev/libexec/check-stage-flags` (new, executable).

Completion condition:

- The file is executable, its first `#:` line states what it fails on, and it implements "The drift check" in Settled design. It exits 0 with one summary line when clean, and exits 1 with one line per drift, each naming the stage, the flag and both sides.
- It runs on Python 3.9 and reads `KEIN_ROOT` the way the other checks do.
- `dev/kein-dev help` lists it.

Verification path:

- `dev/kein-dev check-stage-flags` exits 0 on this tree.
- `KEIN_ROOT="$PWD/plugin" /usr/bin/python3 dev/libexec/check-stage-flags` exits 0.
- Mutation, on a scratch copy of `plugin/` with `KEIN_ROOT` pointed at it, each exiting 1 with a line that names the drift:
  - drop `[--primed]` from ralplan's hint;
  - change execute's `--executor claude|codex|lead` to `claude|codex`;
  - drop `[--execute '<flags>']` from fsd's hint.

  A drift check that has never been seen failing proves nothing, and these mutants cost about a second.
- `dev/kein-dev help | grep check-stage-flags` hits.
- The Python-comment, plan-label and model-name detectors print nothing over the file.

Rationale: decision 6. The hints are what users and leads read, and the table is what `start` enforces.

### task-005: the human docs describe the flags

Scope:

- `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`
- `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`
- `docs/en/contributing.md`, `docs/ko/contributing.md`

Completion condition:

- `reference/skills.md` (en and ko):
  - The fsd table row (`:19`) and usage line (`:67`) name the flags as the hint does.
  - The fsd section gains a paragraph covering:
    - shared flags against `--ralplan`/`--execute` overrides;
    - the `fsd-flags:` document line and its place;
    - the precedence, command-line override > command-line shared > document override > document shared;
    - that the flags are fixed at the start of the run;
    - that an unknown flag or a bad value is refused there, while a flag only a stage the run skips would take is dropped with a notice.
  - The fsd-handoff row (`:20`), usage (`:79`) and paragraph (`:81`) say the flags go into the document's `fsd-flags:` line.
- `guides/workflows.md` (en and ko):
  - The fsd examples (`:59-61`) gain one example with flags.
  - The fsd-handoff paragraph (`:76`) says how flags reach the new session. It also says that one line can go into documents whose runs start at different stages, because a flag for a skipped stage is dropped with a notice rather than refused.
- `contributing.md` (en and ko): the check table gains a `check-stage-flags` row in alphabetical place, its text from the `#:` line.
- Each Korean file says what its English counterpart says, in the same place.

Verification path:

- `grep -n 'fsd-flags:' docs/{en,ko}/reference/skills.md docs/{en,ko}/guides/workflows.md` hits in all four.
- `grep -n 'check-stage-flags' docs/{en,ko}/contributing.md` hits in both.
- `git diff HEAD --stat -- docs` lists all six files.
- The model-name and plan-label detectors print nothing over the six files. The hard-wrap detector prints nothing, or only table rows already excluded by its pattern.

Rationale: AGENTS.md pairs docs/en with docs/ko in one commit, and the human reference has to match the arguments the skills now take.

## Verification at the end

From the repository root, after the last task:

- Full `dev/kein-dev check-fsd-state`, `check-fsd-flow` and `check-fsd-hooks`, each waited for, each exit 0. Run them one after another or concurrently, but read every exit status.
- `dev/kein-dev check-stage-flags` exit 0.
- `dev/kein-dev check-execute-state --only flow-pointer` and `dev/kein-dev check-ralplan-state` exit 0, because their stages' files were not edited. This is a cheap confirmation, not a full suite.
- `claude plugin validate plugin --strict`.
- `git status --short` is clean after the five commits, and `git log --oneline -5` shows three `feat(fsd)` and two `docs(fsd)` commits.

No other mutation proof is owed up front. A reviewer who cites a check as too weak in a `BLOCK` gets its mutant shown red on the relevant `--only` section, on a scratch copy of `plugin/` with `KEIN_ROOT` pointed at it, and the full suites still run once at the end.

## Pre-mortem

- **S1: a document carrying the flags line stops validating or classifies differently.** Caught by: task-001's readers-unbroken assertions over requirements, a Draft plan and an Approved plan · Prevented by: the line's shape, an unindented `fsd-flags:` that is not `Status:` and cannot spell `Round <digits>`, read only above the first `## ` heading · Acts on: the start document's header lines, which `classify_input`'s readers (`validate_requirements`, `_requirements_status`, `validate_plan_text`, `parse_plan_text`) read by their own regexes and which this change does not edit · Residual: a reader added later that rejects unknown header lines. The check-fsd-state section would then fail.
- **S2: a run with no flags changes shape or text.** Caught by: the full suites passing with no existing assertion edited in task-001 and task-002 · Prevented by: `stage_flags` written only when non-empty, and `_stage_flag_args` returning `""` without it · Acts on: `start`'s candidate dict and the four rendering sites, each of which appends the empty string when the key is absent · Residual: None.
- **S3: a flag reaches a stage that cannot take it, or a bad value gets past `start`.** Caught by: task-001's refusal assertions (unknown name, wrong stage by override, per-stage grammar, a bad value for a skipped stage) · Prevented by: the merged-result validation for both table stages in the shared resolver · Acts on: `STAGE_FLAGS` and the per-stage result before the running-stage filter · Residual: values the grammar admits but a stage rejects on meaning, such as an all-advisory ralplan roster, still refuse mid-run.
- **S9: a flag is dropped and nobody notices.** Caught by: task-001's dropped-with-notice assertions, which check both the stderr line and the omission from `stage_flags` · Prevented by: the one-line stderr notice, and dropping only flags whose every stage is skipped or absent, so a typo'd name still refuses · Acts on: the pipeline and the `skipped` statuses `start` is about to write, compared against the table stages each flag or override names · Residual: in an unwatched session the notice sits only in the transcript. The recorded `stage_flags` shows what each stage got, and the drop is by design for a stage the run never runs.
- **S4: the lead invokes a stage without its flags.** Caught by: task-002's `gap`, `next_action` and Stop-reason assertions · Prevented by: the flags sitting inside the action the lead is already told to invoke, and `status` showing `stage_flags` after a compaction · Acts on: `gap`'s `action` string, which `hook.py` prints verbatim in block reasons · Residual: nothing checks the Skill call's arguments. A lead that retypes the invocation and drops a flag goes unseen, as today.
- **S5: a chained slice runs without the flags.** Caught by: task-002's `stage-flags-chain` assertions on the successor's key and head · Prevented by: `continue_chain` copying the key before computing `next_action` · Acts on: `next_candidate`, built in memory and validated before either commit · Residual: None.
- **S6: a later ralplan or execute flag is added to its hint and fsd refuses or never routes it.** Caught by: `check-stage-flags`, mutation-proven in task-004 · Prevented by: the check's name and arity comparison against each hint · Acts on: the frontmatter `argument-hint` of four SKILL.md files under `$KEIN_ROOT/skills/` and the imported `STAGE_FLAGS` · Residual: the list form and `:advisory` are not in any hint, so a change to those grammars in `lanes.md` alone is not caught. The table's comment cites the lines to re-read.
- **S7: guard's printed recovery starts a replacement without the run's `--primed`, `--max-rounds` or `--executor lead`.** Caught by: task-002's `flow-guard-restart-flags`, which runs the printed command and reads the replacement's state · Prevented by: `_guard_action` rendering execute's `start` flags from `stage_flags["execute"]` · Acts on: the recovery string `guard` returns, and through it the replacement's `start` call · Residual: None.
- **S8: the lead passes `--flags --primed` and `start` fails on argparse, or drops the flags to get past it.** Caught by: task-001's `--flags=--primed` assertion, and task-003's grep for `--flags=` in Entry step 1 · Prevented by: Entry step 1 naming the `=` form with its mechanism, and the "report, do not retry without" sentence · Acts on: the `start` command the lead composes from step 1 · Residual: argparse's own error does not mention `=`, so a lead that ignores step 1 sees only "expected one argument".
- **S10: a handoff-launched run stops at `start` on a bad `fsd-flags:` line, and nothing runs until someone looks.** Caught by: task-001's refusal assertions, each with no write and a message naming the rule, which is what the launched session reports · Prevented by: checking values for both table stages and dropping flags meant for stages the run skips, so the only refusals left are an unknown name, a parse error and a bad value, all of them wrong in every worktree the line is copied into · Acts on: the start document's header line, read by `start`'s resolver in the launched session · Residual: with no preview command, the refusal arrives in a session nobody is watching. It is visible and recoverable, by fixing the line and starting again. task-003's open.md thread makes the first such stop the trigger for a check mode on `start`.

## Open Questions

- None.
