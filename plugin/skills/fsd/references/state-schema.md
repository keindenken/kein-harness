# fsd State Schema

State lives at `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json`; `start` mints it and prints the path.

```json
{ "schema_version": 1, "workflow": "fsd", "run_id": "…", "lifecycle": "active | paused | completed | halted | aborted",
  "worktree": "<canonical root>", "entry": "interview | ralplan | execute",
  "input": {"kind": "idea | requirements | plan", "reference": "<path> | null", "summary": "<text>"},
  "agents_md": [{"span_started_at": "<time>", "sha256": "<hex> | null", "respan": {"from": "<ref>", "commit": "<sha>", "reason": "…"}}],
  "halt": null | {"reason": "<text>"},
  "stages": {"interview|ralplan|execute|closeout": {"status": "skipped | pending | entered", "run": "<associated state/ledger path> | null", "resolved_reference": "<absolute path> | null"}},
  "assumptions": [{"id": "A1", "stage": "…", "decision": "…", "chosen": "…", "alternatives": ["…"], "reversal_cost": "…", "where": "…"}],
  "questions":   [{"id": "Q1", "stage": "…", "question": "…", "options": ["…"], "recommended": "…", "why_irreversible": "…", "parks": "<task or story ids, or 'whole run'>", "answer": null | "<text>"}],
  "lessons":     [{"id": "L1", "line": "<proposed AGENTS.md line>", "why": "…"}],
  "retrospective": "<path> | null", "next_action": "…",
  "chain": {"previous": "<absolute path of the predecessor's state.json>", "slice": 2},
  "continued": {"covered": ["AC1", "AC3"], "reason": "…", "next": "<absolute path of the successor's state.json>"} }
```

`respan`, `chain` and `continued` are optional keys, written only by `respan` and `continue`.

`stages.<stage>.run` is the kept link, null until `attach`, the `post-bash` hook or `enter` writes it. `resolved_reference` is the absolute path the next stage is matched against, pinned with the link for interview and ralplan; execute and closeout carry none.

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

## Stage association

A stage's link is written by `attach`, by the `post-bash` hook (which calls `attach` when a stage's `start` or the interview ledger check creates a run) and by `enter execute`. It is written only for a live (nonterminal) run, never from a terminal receipt, except `attach`'s completed-run route below. Its reference must resolve to this flow's own: execute's `input.reference`; ralplan's `input.reference` or `plan.path`; for interview, an active ledger whose repository is this worktree and whose `output_path` lies inside it.

For `ralplan` led here by an interview and `execute` led here by a ralplan, the flow's own expected reference is not knowable until the feeding stage is linked and its kept run reads completed. Until then a candidate never belongs, whatever else is true of it, and an unknown expected reference is never a wildcard, so a feeding stage that completed unlinked strands the next stage's link. The refusal is the generic `attach` text, except that a completed `ralplan` one is told to attach the interview ledger first. Link the feeding stage first, with `attach` (live, or the completed-run route below), then the next stage.

A kept link is never replaced while its run is live; once that run is terminal or unreadable, a live belonging run replaces it, which is how the guard restart gets its replacement linked. `status` shows `association` as `kept`, `none` (entered, nothing linked), `not entered`, or `not applicable` (closeout).

`none` is not a gap: `gap` stays false and `diagnosis` maps each entered, unlinked stage to its `association_reason`, and is null when there is none, when `gap` is true and on a terminal run.

`gap` names `closeout` when the linked `execute` run is completed, or is blocked with no task still writing and either every parked task's question unanswered or, with no parked task, a whole-run question unanswered. An aborted `execute` names nothing.

`enter` is idempotent and leaves an existing link alone. `enter execute` is refused while a nonterminal run of another plan occupies the worktree; when the occupant is this flow's own and no link is kept yet, it is linked in the same commit.

`attach <state> <stage> <path>` links a live belonging run, or, only while the stage has no link, a completed run of this flow's own that started no earlier than this fsd run and, for interview and ralplan, whose document exists inside the worktree.

`checkpoint` promotes a hand-authored candidate. It refuses five things: a destination `start` has not created, a changed stage `run` or `resolved_reference`, a new `agents_md` span, a move into `paused`, and a changed `continued`.

## guard

`guard` lists the execute tasks whose scope meets AGENTS.md, case-insensitively, the repository root included. It is clean when no execute run is linked, and exits nonzero on a violation or an unreadable linked run. Its `action` field is the whole recovery: withdraw offenders that are still pending or parked, except a task whose park left diverged paths, otherwise abort the run and start its replacement without the offending task in one Bash call. Fill in the `<...>` placeholders it leaves; the `post-bash` hook links the replacement. `close` refuses while `guard` is not clean, with `guard failed: task(s) <ids> scope AGENTS.md`, which carries no `action`, and `halt` accepts that refusal as its reason, so run `guard` and take its `action` before `halt`, which ends the run.

## resume

`resume` needs every question answered. It opens a span over AGENTS.md's current bytes, resets closeout to pending and re-pins a still-nonterminal `execute` run with its stage `pending`.

## respan

`respan` is for an active run whose AGENTS.md changed because the branch took a commit from `--from <ref>`. It checks against the merge-base and refuses a symlinked AGENTS.md (the message reads "AGENTS.md differs from HEAD's" and does not say so), a branch edit, or a branch with no commits of its own.

## Chained slices

`AC<n>` numbers, in document order, the unindented `- [ ]`, `- [x]` or `- [X]` lines with text after the marker under `## Acceptance criteria`; the section ends at the next `#`, `##` or `###` heading, not at `####`, and a document with no such line has no `AC` ids. A slice that paused and was resumed still closes through `continue` with `retrospective` null, because `continue` overwrites it. The successor copies the closing slice's assumptions, questions and lessons verbatim and ids keep counting, so the final retrospective must cite inherited ids too. `continue` reads criteria from the requirements document this slice used; at interview entry that is the completed interview's linked output, so an interview that is unlinked or not completed makes `continue` refuse with "no approved requirements document".
