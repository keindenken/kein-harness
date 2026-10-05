# fsd State Schema

State lives at `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json`; `start` mints it and prints the path.

```json
{ "schema_version": 1, "workflow": "fsd", "run_id": "…", "lifecycle": "active | paused | completed | halted | aborted",
  "worktree": "<canonical root>", "entry": "interview | ralplan | execute",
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

`respan`, `chain` and `continued` are optional keys, written only by `respan` and `continue`.

`stages.<stage>.run` is the pin, null until `attach` or, for the interview, the `post-bash` hook writes it; a ralplan or execute run leaves it null unless pinned. `resolved_reference` is the absolute path the next stage is matched against, pinned with the interview's link; a ralplan or execute pin made now leaves it null.

## Commands

```text
ocs state fsd validate <state.json>
ocs state fsd checkpoint <state.json> <candidate.json>
ocs state fsd start --run-root <runs/fsd> --slug <s> --input <path-or-text> [--worktree <path>]
ocs state fsd enter <state.json> interview|ralplan|execute
ocs state fsd attach <state.json> interview|ralplan|execute <path>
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

`start` classifies `--input`: a valid requirements file enters `ralplan` when `Approved` and `interview` otherwise; a valid plan file enters `execute` when `Approved` and `ralplan` otherwise; anything else is an idea and enters `interview`. A relative `--input` joins onto the worktree root, not the cwd. `start` refuses while a nonterminal fsd run exists for this worktree.

## Joining a stage

A ralplan or execute `start` writes `flow` (`{run, stage, input}`): the fsd run it joined, its stage and its input as an absolute path or null. It joins the one active or paused fsd run that names its worktree in the `fsd` directory beside its run root; with none it writes nothing, with several it writes nothing and names `--flow <fsd state.json>` in a notice. `--flow` joins the run it names wherever the child sits, `--no-flow` joins none, and an execute run over a brief joins only through `--flow`.

fsd scans `<runs>/<stage>/*/state.json` beside its own run root for states whose `flow` names this run and the stage, without opening a directory whose stamp is missing or earlier than this fsd run's. Without a stamped run directory in `<runs>/<stage>` beside `<runs>/fsd`, `start` joins nothing on its own, and a run started elsewhere is never scanned, so it needs both `--flow` (the seam) and `attach`.

The pin `stages.<stage>.run` is read whatever the stage's status and its run's lifecycle; a skipped stage joins nothing. For ralplan and execute only an `aborted` pin yields, to the newest pointer-carrying run, of any lifecycle, newer than the pin's; with none it stays. With no pin the newest nonterminal pointer-carrying run is read, else the newest.

`status` shows `association` as `kept` (pin), `flow` (pointer), `none` (entered, nothing joined), `not entered` or `not applicable` (closeout). A joined ralplan or execute run adds `connected`: `true` when its `flow.input` and what the stage before produced name one path, `false` when both are known and differ or a pinned run's pointer names another fsd run, else the string `unverifiable` with a `connected_reason` containing `carries no pointer`, `records no input`, `has not completed` or `is a plan`. Only `false` refuses `close`'s completed outcome.

`none` is not a gap: `gap` stays false, and `diagnosis` maps each entered stage with nothing joined to its `association_reason`, and a joined one to the text for a newer pointer-less run or a `false` seam's line. It is null when there is none, when `gap` is true and on a terminal run.

`gap` names `closeout` when the joined `execute` run is completed, or is blocked with no task still writing and either every parked task's question unanswered or, with no parked task, a whole-run question unanswered. An aborted `execute` names nothing.

`enter` is idempotent and never writes a stage's `run`. `enter execute` is refused, leaving the stage `pending`, while a nonterminal execute run occupies the worktree that is neither the pin nor carries this flow's pointer.

`attach <state> <stage> <path>` pins a run. For ralplan and execute it tests only that the file is a state of that workflow, writes the absolute path, and replaces any earlier pin, a live one included. For interview the run must be an active ledger whose repository is this worktree and whose `output_path` lies inside it, or, while the stage has no pin, this flow's own completed one that started no earlier than this fsd run.

`checkpoint` promotes a hand-authored candidate. It refuses five things: a destination `start` has not created, a changed stage `run` or `resolved_reference`, a new `agents_md` span, a move into `paused`, and a changed `continued`.

## guard

`guard` lists the execute tasks whose scope meets AGENTS.md, case-insensitively, the repository root included. It reads the joined execute run whatever the stage's status, is clean when none is joined, and exits nonzero on a violation or a pinned run it cannot read. Its `action` field is the whole recovery: withdraw offenders that are still pending or parked, except a task whose park left diverged paths, otherwise abort the run and start its replacement without the offending task in one Bash call. `close` refuses while `guard` is not clean, with `guard failed: task(s) <ids> scope AGENTS.md`, which carries no `action`, and `halt` accepts that refusal as its reason, so run `guard` and take its `action` before `halt`, which ends the run.

## resume

`resume` needs every question answered. It opens a span over AGENTS.md's current bytes, resets closeout to pending and, when the joined `execute` run is still nonterminal, sets that stage `pending`. It writes no `run`; the joined run is still read after the demotion.

## respan

`respan` is for an active run whose AGENTS.md changed because the branch took a commit from `--from <ref>`. It checks against the merge-base and refuses a symlinked AGENTS.md (the message reads "AGENTS.md differs from HEAD's" and does not say so), a branch edit, or a branch with no commits of its own.

## Chained slices

`AC<n>` numbers, in document order, the unindented `- [ ]`, `- [x]` or `- [X]` lines with text after the marker under `## Acceptance criteria`; the section ends at the next `#`, `##` or `###` heading, not at `####`, and a document with no such line has no `AC` ids. A slice that paused and was resumed still closes through `continue` with `retrospective` null, because `continue` overwrites it. The successor copies the closing slice's assumptions, questions and lessons verbatim and ids keep counting, so the final retrospective must cite inherited ids too. `continue` reads criteria from the requirements document this slice used; at interview entry that is the completed interview's linked output, so an interview that is unlinked or not completed makes `continue` refuse with "no approved requirements document".
