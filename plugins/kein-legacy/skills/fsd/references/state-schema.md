# fsd State Schema

State lives at `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json`; `start` mints it and prints the path.

```json
{ "schema_version": 1, "workflow": "fsd", "run_id": "…", "lifecycle": "active | paused | completed | halted | aborted",
  "worktree": "<canonical root>", "entry": "<a stage of the pipeline>", "pipeline": ["<work stage>", "…"],
  "stage_flags": {"ralplan|execute": {"--<flag>": "<value> | true | <n>"}},
  "input": {"kind": "idea | requirements | plan", "reference": "<path> | null", "summary": "<text>"},
  "agents_md": [{"span_started_at": "<time>", "sha256": "<hex> | null", "respan": {"from": "<ref>", "commit": "<sha>", "reason": "…"}}],
  "halt": null | {"reason": "<text>"},
  "stages": {"interview|ralplan|execute|closeout": {"status": "skipped | pending | entered", "run": "<pinned state/ledger path> | null", "resolved_reference": "<absolute path> | null"}},
  "assumptions": [{"id": "A1", "stage": "…", "decision": "…", "chosen": "…", "alternatives": ["…"], "reversal_cost": "…", "where": "…"}],
  "questions":   [{"id": "Q1", "stage": "…", "question": "…", "options": ["…"], "recommended": "…", "why_irreversible": "…", "parks": "<task or story ids, or 'whole run'>", "answer": null | "<text>"}],
  "lessons":     [{"id": "L1", "line": "<proposed AGENTS.md line>", "why": "…"}],
  "retrospective": "<path> | null", "next_action": "…",
  "chain": {"previous": "<absolute path of the predecessor's state.json>", "slice": 2},
  "continued": {"covered": ["AC1", "AC3"], "reason": "…", "next": "<absolute path of the successor's state.json>"} }
```

`respan`, `chain` and `continued` are optional keys, written only by `respan` and `continue`. `pipeline` and `stage_flags` are optional too: `pipeline` absent, the run is `interview`, `ralplan`, `execute`, and `start` writes it only for another one. It lists the work stages in order, `closeout` implicit and last, and `stages` holds exactly those plus `closeout`. The shape is `D* [interview] [ralplan] [execute]` with `D` a document stage (any name that is not a built-in), at least one name in all, none repeats, and `interview` with `execute` needs `ralplan` between.

A document stage's entry is `{kind: "document", status, run, skill, interactive, output}`. `run` is null, `skill` defaults to `kein-legacy:<name>` (`--pipeline name=skill` picks another), `--interactive` marks a skill that talks with the user, and `start` mints `output` as `<worktree>/.agents/kein/research/<run directory>-<name>.md`, null while the stage is `skipped`. `pipeline`, `kind`, `skill` and `interactive` are frozen. The skill writes that file and makes its last write the file's only unindented `Status:` line, reading `Approved` or `Aborted`: `gap` names the next stage once it reads `Approved`, and `pre-write` then denies every other write.

`stages.<stage>.run` is the pin, null until `attach` or, for the interview, the `post-bash` hook writes it; a ralplan or execute run leaves it null unless pinned. `resolved_reference` is the absolute path the next stage is matched against, pinned with the interview's link; a ralplan or execute pin made now leaves it null.

## Commands

```text
ocs state fsd validate <state.json>
ocs state fsd checkpoint <state.json> <candidate.json>
ocs state fsd start --run-root <runs/fsd> --slug <s> --input <path-or-text> [--worktree <path>] [--pipeline name[=skill],...] [--interactive name,...] [--flags=<text> | -- <flags>...]
ocs state fsd enter <state.json> <stage>
ocs state fsd attach <state.json> <stage> <path>
ocs state fsd gap <state.json>
ocs state fsd status <state.json>
ocs state fsd assume <state.json> --stage <s> --decision <text> --chosen <text> [--alternatives <a1,a2>] --reversal-cost <text> --where <text>
ocs state fsd question <state.json> --stage <s> --question <text> [--options <o1,o2>] --recommended <text> --why-irreversible <text> --parks <text>
ocs state fsd answer <state.json> <question-id> --text <text>
ocs state fsd lesson <state.json> --line <text> --why <text>
ocs state fsd guard <state.json>
ocs state fsd closeout <state.json>
ocs state fsd close <state.json> --retro <path>
ocs state fsd continue <state.json> --covered <AC ids> --reason <text>
ocs state fsd halt <state.json> --reason <text>
ocs state fsd report <state.json>
ocs state fsd resume <state.json>
ocs state fsd respan <state.json> --from <ref> --reason <text>
ocs state fsd abort <state.json> --reason <text>
```

`start` classifies `--input`: a valid requirements file enters `ralplan` when `Approved` and `interview` otherwise; a valid plan file enters `execute` when `Approved` and `ralplan` otherwise; anything else is an idea and enters the pipeline's first stage, which must be a document stage or `interview`. A relative `--input` joins onto the worktree root, not the cwd. `start` refuses while a nonterminal fsd run exists for this worktree.

`start` resolves ralplan's and execute's flags from two sources, a document's one unindented `fsd-flags: <flags>` line above its first `## ` heading (below `Date:` or `Status:`, read from any existing file `--input` names, an idea written to a file included; an idea given as text has no document) and the command line, which is either `--flags=<text>` (the `=` keeps argparse from reading a value that starts with `--` as an option) or the flags after a `--` that follows every other argument of `start`, one shell word each, so `start ... --input <path> -- --reviewer codex --execute '--primed'` reads as `--flags="--reviewer codex --execute --primed"`; the two forms are refused together, and a bare `--` carries no flags. A shared flag goes to every stage that takes it and `--ralplan '<flags>'` or `--execute '<flags>'` gives one stage its own, so for one flag the precedence is command-line override, command-line shared, document override, document shared. `STAGE_FLAGS` in `state.py` is the table of which stage takes which flag and value, and `STAGE_FLAG_ALIASES` names the switch `--lead`, which the parser expands to `--planner lead` and `--executor lead` (inside `--ralplan '...'` or `--execute '...'`, to that stage's one) so `stage_flags` never holds it; within one level `--lead` beside a `--planner` or `--executor` of another value is refused in either order and of the same value is accepted. `start` refuses an unknown name, a parse error and a value either stage's grammar refuses, whether or not the run runs that stage, and drops a flag that only a skipped or absent stage would take with one notice line on stderr. What the running stages receive is recorded as `stage_flags`, only when there is any; the key is frozen, `continue` copies it into the next slice, and `gap` appends each stage's flags to the invocation it names.

## Joining a stage

A ralplan or execute `start` writes `flow` (`{run, stage, input}`): the fsd run it joined, its stage and its input as an absolute path or null. It joins the one active or paused fsd run that names its worktree in the `fsd` directory beside its run root; with none it writes nothing, with several it writes nothing and names `--flow <fsd state.json>` in a notice. `--flow` joins the run it names wherever the child sits, `--no-flow` joins none, and an execute run over a brief joins only through `--flow`.

When a stage shows `none`, its `association_reason` names a newer run with no pointer and the `attach` that pins it, or how one joins. `status` shows `association` as `kept` (pin), `flow` (pointer), `none` (entered, nothing joined), `document`, `not entered` or `not applicable` (closeout). A joined ralplan or execute run adds `connected`: `true` when its `flow.input` and what the stage before produced name one path, `false` when both are known and differ or a pinned run's pointer names another fsd run, else the string `unverifiable` with a `connected_reason` containing `carries no pointer`, `records no input`, `has not completed` or `is a plan`. Only `false` refuses `close`'s completed outcome. On `connected: false`, `connected_reason` names what the run started over and what the flow expects, and `diagnosis` too while `gap` is false.

`gap` names `closeout` when the last work stage is done and is not `execute`: `ralplan` completed, an `interview` completed over `Approved` requirements, or a document that reads `Approved` or `Aborted`. With `execute` it names it when the joined run is completed, or blocked with no task writing and every parked task's question unanswered, or, with none parked, a whole-run one. An aborted `execute` names no stage, since an aborted receipt reads the same whether a restart is about to start or the lead has given up, but `gap` carries a `diagnosis` for `execute` that names the aborted run and the two ways on: a new execute run, written with the plan and the flags the flow recorded, or `ocs state fsd closeout <state>`, which ends in `halt`.

`enter` is idempotent and never writes a stage's `run`. `enter execute` is refused, leaving the stage `pending`, while a nonterminal execute run occupies the worktree that is neither the pin nor carries this flow's pointer.

`attach <state> <stage> <path>` pins a run. For ralplan and execute it tests only that the file is a state of that workflow, writes the absolute path, and replaces any earlier pin, a live one included. For a document stage it re-points `output` to an existing file inside the worktree. For interview the run must be an active ledger whose repository is this worktree and whose `output_path` lies inside it, or, while the stage has no pin, this flow's own completed one that started no earlier than this fsd run.

`checkpoint` promotes a hand-authored candidate. It refuses six things: a destination `start` has not created, a changed stage `run` or `resolved_reference`, a changed document `output`, a new `agents_md` span, a move into `paused`, and a changed `continued`.

## guard

`guard` lists the execute tasks whose scope meets AGENTS.md, case-insensitively, the repository root included. It reads the joined execute run whatever the stage's status, is clean when none is joined, and exits nonzero on a violation or a pinned run it cannot read.

## resume

`resume` needs every question answered. It opens a span over AGENTS.md's current bytes, resets closeout to pending and, when the joined `execute` run is still nonterminal, sets that stage `pending`. It writes no `run`; the joined run is still read after the demotion.

## respan

`respan` is for an active run whose AGENTS.md changed because the branch took a commit from `--from <ref>`. It checks against the merge-base and refuses a symlinked AGENTS.md (the message reads "AGENTS.md differs from HEAD's" and does not say so), a branch edit, or a branch with no commits of its own.

## Chained slices

`AC<n>` numbers, in document order, the unindented `- [ ]`, `- [x]` or `- [X]` lines with text after the marker under `## Acceptance criteria`; the section ends at the next `#`, `##` or `###` heading, not at `####`, and a document with no such line has no `AC` ids. A slice that paused and was resumed still closes through `continue` with `retrospective` null, because `continue` overwrites it. The successor copies the closing slice's assumptions, questions and lessons verbatim and ids keep counting, so the final retrospective must cite inherited ids too. `continue` reads criteria from the requirements document this slice used; at interview entry that is the completed interview's linked output, so an interview that is unlinked or not completed makes `continue` refuse with "no approved requirements document".
