# `ralplan --planner lead`: the lead writes the plan, the raising reviewer agrees to its deferrals

Status: Approved — architect@claude and critic@claude, round 2 (primed), 2026-12-01

## Outcome, non-goals, constraints

**Outcome.** `/kein:ralplan --planner lead` runs the consensus gate with the lead (the main session) writing the first draft and every revision itself; no `kein:planner` is dispatched. Architect and Critic lanes stay fresh and blind exactly as today. Of step 7's two judgements, a deferral of a blocking lane's `BLOCK` needs the agreement of the lane that raised it, and the post-approval `REVISE` fix is closed: a lead-authored plan's `REVISE` findings are carried as they stand into execution. The run's state records the mode at `start`. It refuses a blocking lane's deferral that lacks that lane's recorded agreement, and it refuses `fix`. `fsd` accepts and forwards `--planner lead` as it does `--planner codex`, and its round-5 exit has a defined end when a lane refuses a deferral.

**Non-goals.**
- Default ralplan (no `--planner`) and `--planner codex` keep identical states and receipts, timestamps aside: the same refusals, the same files beside the run, and `fix` still available.
- Requiring reviewer agreement for deferrals in default ralplan (recorded in `open.md` only, Story 6).
- Fixing the pre-existing ordering defect in `SKILL.md:51`, where a deferred ground's `Caught by` is asked for in the pre-mortem before approval although a body edit moves the review hash (recorded in `open.md` only, Story 6).
- Any edit to `review-contract.md` or `plan-gate.md`, and any change to the review package, lane blindness, advisory lanes, `--primed`, `--max-rounds` or `--reviewer`.
- Version bump or release.

**Constraints (from `AGENTS.md` and `plugin/prompts/standing-prompt.md`).**
- en/ko docs change in the same commit.
- Skill prose states a principle once, at the layer that reads it, and names the collision wherever a new rule outranks an old one.
- `dev/libexec/` checks are run per section with `--only` while editing, and in full once at the end.
- Commits go to `dev`.

Provenance key used below: **[req]** supplied by the brief / owner, **[repo]** verified in the repository at the cited location, **[inf]** a planning inference.

## Evidence that constrains the design

- **[repo]** `plugin/skills/ralplan/SKILL.md`:
  - `:51` (step 7): the lead reads a `REVISE` fix's diff and records a `BLOCK`'s deferral, and a `REVISE` finding may already be carried as it stands.
  - `:48` (step 4): the lead may edit only the `Status` line.
  - `:34`: `lanes.md` is read only when a vendor flag is named.
  - `:57-59`: `kein:planner` is dispatched for revisions.
  - `:4`: the argument-hint is `[--planner codex]`.
- **[repo]** `plugin/skills/ralplan/references/review-contract.md`:
  - `:47`: a `REVISE` finding may be "corrected in the text after approval and recorded as a fix".
  - `:53`: "a deferral is the lead overruling the ground the lane named".
- **[repo]** `plugin/skills/ralplan/references/lanes.md`:
  - `:3`: read "only when the invocation names a vendor for a lane".
  - `:17-18`: an `:advisory` lane does not gate approval.
  - `:20-23`: `--planner codex`, with any other value refused.
  - `:52-53`: a codex lane runs `--ephemeral` and cannot be continued.
  - `:67-69`: an advisory lane must not be able to block by any route.
- **[repo]** `plugin/skills/ralplan/scripts/state.py`:
  - `NONTERMINAL_OPTIONAL`/`COMPLETED_OPTIONAL` at `:84-85`.
  - `DEFERRAL_FIELDS = {"reason","caught_by"}` at `:114`, enforced exactly by `_validate_deferral` at `:326-338`.
  - `_parse_lane` at `:217` returns `(role, vendor, advisory)`.
  - `_validate_run_options` at `:413-419`.
  - Run-flag immutability, `for key in ("primed",)` with the message `Transition cannot change {key}`, at `:658-660`.
  - Completion carry-over, `for key in ("fixes","primed","round")`, at `:756`.
  - `start` at `:900-934`.
  - `block` defaults `next_action` to "ask Planner to revise the same artifact" at `:972-975`.
  - `approve` at `:1004-1036`.
  - `fix` at `:1039-1060`, which already refuses before approval.
  - `abort` at `:1084-1097` compacts any nonterminal state to an `aborted` receipt.
  - argparse `start` at `:1142-1161`.
- **[repo]** A `blocked` stop exists only at a `--max-rounds` bound (`block`'s `at_bound`, `:957-960`); without that flag the only clean terminal for an unapproved run is `abort`.
- **[repo]** Deferral timing: `approve` is refused from a moved review hash (the "Approval must transition from an official reviewing round" branch of `validate_transition`). A deferral is therefore always decided over the text the lanes read, which is the current file, and no `round-<n>-*` file is needed for it.
- **[repo]** Precedent for a run-level permission:
  - `plugin/skills/execute/scripts/state.py:72-75,1158-1159,2177-2221,2298-2299,2855`: `executor` is present only as `lead`, fixed for the run, carried into the receipt, and a builder refuses by the run's mode.
  - `plugin/skills/execute/references/lanes.md:3,24-40,97`: the read condition includes "or the run's state holds `executor`", and the section "outranks" named SKILL.md steps.
- **[repo]** fsd:
  - `plugin/skills/fsd/scripts/state.py:73` holds `"--planner": {"ralplan": ("choice", ("codex",))}`.
  - The hint is at `plugin/skills/fsd/SKILL.md:4`.
  - `dev/libexec/check-stage-flags` compares the hints of `interview`, `ralplan`, `execute` and `fsd` against `STAGE_FLAGS`; `plan` is not among them.
  - `dev/libexec/check-fsd-state` registers `scenario7-ralplan-non-convergence-deferrals`, `stage-flags-start`, `stage-flags-gap` and `stage-flags-chain` in `SECTIONS`.
  - fsd never reads a child ralplan state's run flags.
- **[repo]** fsd terminals:
  - `plugin/skills/fsd/references/decision-policy.md`, under "When `ralplan` does not converge": the one-story split is at `:51-57`, and the round-5 exit, which defers standing grounds unattended via `approve --findings`, is at `:65-74`.
  - The "An occupying execute run" bullet (`:44`) already ends a stop with `question --parks 'whole run'` then `ocs state fsd closeout <state>`.
  - In `plugin/skills/fsd/scripts/state.py`, `close` pauses while any fsd question is unanswered, including after a ralplan abort (its docstring, near `:2063`).
  - An aborted ralplan child yields to a newer child that names the flow (`_joined_child`), so an answered question resumes into a fresh ralplan run.
- **[repo]** `plugin/skills/plan/SKILL.md:4,20-21` holds the hint and the `--planner codex` dispatch branch. The plan template defers the Not-Ready marking and the pre-mortem to "your role contract"; the Planner role is rendered at `plugin/agents/planner.md`.
- **[repo]** `plugin/hooks/spawn-guard.py:28` classifies `plan` and `ralplan` as dispatching skills. That stays true in their default mode, so the hook is unaffected.
- **[repo]** `.agents/docs/skills/ralplan/open.md` holds the 2026-11-28 `--planner lead` entry, whose reopen condition (a) this plan meets. Closed items go to `.agents/docs/skills/ralplan/closed.md` verbatim, with a closing note.

## Decisions

**D1 — Principle placement [req].** SKILL.md step 7 gets one sentence covering both modes: a deferral is agreed by someone other than the plan's author (the lead, while Planner writes the plan; the blocking lane that raised the ground, when the lead does), and a lead-authored plan's `REVISE` findings are carried, not fixed after approval. All mechanics live in `lanes.md`.

**D2 — Deferral concurrence [req + inf].**
- **Scope.** Under `--planner lead`, agreement is required only for a deferral of a finding whose lane is blocking (`_parse_lane(lane)[2]` is false). An advisory lane's finding cannot gate approval (`lanes.md:17-18,67-69`), so its deferral stays the exact `{reason, caught_by}` the lead writes alone.
- **Asking the lane.** Before `approve`, the lead resumes each blocking lane whose ground it wants to defer, sending the finding as the lane wrote it, the deferral's `reason` and `caught_by`, and the unchanged plan path and review hash. A native lane is resumed by `SendMessage` to that agent. This is not an official round, so `SKILL.md:57`'s "never continue an existing agent for an official round" does not apply.
- **The answer.** The lane answers `AGREE` or `DISAGREE` with one line of reason. Only an `AGREE` can be recorded, as `agreed_by` with the lane key and that line. A `DISAGREE` leaves the ground standing: a revision round, or under fsd the D4 path.
- **Stand-in [inf].** The lead replaces the lane with a fresh agent of the same lane key (`<role>@<vendor>`), given the same material, when resuming is not possible. Three signs say so: the lane is a codex lane (always, because `ocs ask` is `--ephemeral`); `SendMessage` refuses the agent; or the lead no longer holds the agent's id after compaction or session resume. This reuses `review-contract.md:81`'s argument that a fresh reader given what the original saw is as capable as a continued one.

**D3 — Post-approval fix closed under this mode [req].** Under `--planner lead`, a `REVISE` finding reaches approval only by being carried as it stands, which step 7 already allows, and `fix` is refused on the run.

**D4 — fsd round-5 exit under this mode [inf].** Under `--planner lead`, each deferral the round-5 exit (`decision-policy.md:65-74`) would record goes through D2 first. A ground whose blocking lane answers `DISAGREE` ends one of two ways:
1. **Split.** If the ground comes from one story whose removal the split at `:51-57` allows, that story is removed, at the cost of one round.
2. **Defined terminal.** Otherwise, run these in order:
   - record an fsd question with `--parks 'whole run'`, naming the ground, the lane and its one-line reason. Its required `--why-irreversible` says that the ground's blocking lane would not agree to defer it and that no story split clears it, so approval cannot be reached without the owner;
   - set the plan's `Status: Draft — <the refused ground>`;
   - run `ocs state ralplan abort <state> --reason <the refused deferral>`. `abort` is the stop the state machine supports without `--max-rounds`; `block` would move the run to `revising`;
   - run `ocs state fsd closeout <state>`.

   fsd's `close` then pauses on the open question. Once the question is answered, a new ralplan child replaces the aborted one. Stated in `decision-policy.md` as one clause after step 4 of the round-5 exit, pointing at `lanes.md` for the concurrence itself.

**D5 — State shape [req + inf].** Mirroring `execute`'s `executor`:

```text
run key      planner: "lead"       # present only as "lead"; absent for default and codex
                                    # set by `start --planner lead` (argparse choices=("lead",))
                                    # fixed for the run; carried into the completed receipt
deferral     {reason, caught_by}                     default run, any lane; lead run, advisory lane   (exact)
             {reason, caught_by, agreed_by}          lead run, blocking lane                          (exact)
agreed_by    {lane: <finding.lane>, answer: <non-empty one-line AGREE reason>}                        (exact)
fix          refused when planner == "lead": the builder raises before writing, and validate_state
             refuses `fixes` on a lead-mode state or receipt
```

- `--planner codex` is not recorded, because nothing reads it (the argument `plugin/skills/execute/references/lanes.md:99` makes for the Executor's vendor).
- The state enforces that the agreement is recorded, names the raising lane and carries an answer. That the lead actually asked is self-attested, as `lead_citations` is (Pre-mortem S2).
- Under this mode, `block`'s default `next_action` names the lead revising instead of "ask Planner".

**D6 — `/kein:plan --planner lead` [req + inf].** The lead writes the draft itself to the canonical path against the template, holding itself to the Planner role at `plugin/agents/planner.md` (linked relatively as `../../agents/planner.md`), because the template hands the Not-Ready marking and the pre-mortem to "your role contract". Nothing is dispatched, step 3's validation still applies, and there is no `git status` check, since that guard exists for a sandboxed codex worker.

**D7 — toss [req].** One clause in `plugin/skills/toss/SKILL.md` step 1: `/kein:ralplan --planner lead` is the planning route that keeps this session's interview context.

## Story 1 — State records the mode, requires a blocking lane's agreement on deferrals, refuses `fix`

**Touches.** `plugin/skills/ralplan/scripts/state.py`, `plugin/skills/ralplan/references/state-schema.md`, `dev/libexec/check-ralplan-state`.

**Required behaviour.**
- `planner` joins `NONTERMINAL_OPTIONAL` and `COMPLETED_OPTIONAL` (`:84-85`).
  - `_validate_run_options` (`:413`) refuses any value but `"lead"`.
  - The immutability loop at `:658` and the completion loop at `:756` include it.
  - `complete` already copies every `COMPLETED_OPTIONAL` key.
- `_validate_deferral` receives the finding's lane and whether the run is lead-authored, threaded from `validate_state` in both the nonterminal and completed branches.
  - The field set follows D5, exact in every case.
  - `agreed_by` must be exactly `{lane, answer}`, with `lane` equal to the finding's lane and `answer` a non-empty string.
  - The lead-mode refusal names the rule, e.g. `Finding <i> deferral needs agreed_by from its own blocking lane <lane>: under --planner lead the raising reviewer agrees to a deferral`.
  - In a default run, and for an advisory lane in a lead run, `agreed_by` is refused by the exact-field-set error.
- `validate_state` refuses `fixes` on a lead-mode state or receipt, with the text `a lead-authored plan carries no fixes`.
- `fix` raises before building a candidate when the saved state's `planner` is `"lead"`, with a message such as `--planner lead carries REVISE findings as they stand; a lead-authored plan is not fixed after approval`.
- `start` takes `--planner` with `choices=("lead",)` and writes the key only when given.
- `block`'s default `next_action` under `planner == "lead"` reads "revise the same artifact yourself"; it is unchanged otherwise.
- `state-schema.md`:
  - `:35` lists `planner`.
  - `:45` says that in a lead-authored run a blocking lane's deferral carries `agreed_by`, exactly `lane` (the finding's own) and `answer` (the lane's one-line agreement), while an advisory lane's deferral does not.
  - The `start` usage line (`:52`) gains `[--planner lead]`.
  - The fix paragraph (`:68`) says `fix` is refused on a lead-mode run.
  - The receipt paragraph (`:70`) mentions `planner`.

**Acceptance (new lines in `dev/libexec/check-ralplan-state`, in its existing `must`/`refuse`/`capture` style).**
- **Default runs.** Every existing line passes untouched, including `$ST2`'s `must fix`, which proves `fix` still works without the mode. Immediately before the existing `must approve "$ST2" --findings "$WORK/fx-both.json"`, add `refuse "agreed_by on a default run's deferral" approve "$ST2" --findings "$WORK/fx-both-agreed.json"`. That file is `fx-both.json` with `"agreed_by":{"lane":"architect@claude","answer":"agree"}` inside the deferral, so the only difference between the refused and the accepted call is the key.
- **Lead run `$ST5`** (`start … --planner lead --lanes architect@claude,critic@claude,critic@codex:advisory`):
  - Right after `open`, copy the state and remove `planner`. `capture checkpoint "$ST5" <copy>` exits nonzero and `grep -q 'Transition cannot change planner' "$WORK/err"`, following the `capture … grep -q` pattern the flow-pointer section uses.
  - With the plan set to `Approved — …`, the following approve calls are refused:
    - a blocking-lane deferral with no `agreed_by`;
    - an `agreed_by` naming the other lane;
    - an `agreed_by` with an empty `answer`;
    - an `agreed_by` missing `answer`.
  - The `--planner lead` refusal text appears in stderr for the first case.
  - `must approve` succeeds with three findings: the `architect@claude` deferral carrying `agreed_by` `{lane:"architect@claude", answer:"agree: the gate reads it after the port lands"}`, a carried `critic@claude` `REVISE`, and a deferred ground from `critic@codex:advisory` with exactly `{reason, caught_by}` and no agreement.
  - After a body edit, `capture fix "$ST5" --findings <the REVISE>` exits nonzero and stderr contains `--planner lead`. Then restore the approved body.
  - `must close`. The receipt has `"planner": "lead"`, the `agreed_by` object, the advisory deferral without one, the carried `REVISE`, and no `fixes` (checked with the `jval` helper). `reconcile` exits 0.
- **Lead-mode fixes refusal.** Take `$ST2`'s post-`fix` state, a valid default-mode fix result, and graft `"planner": "lead"` onto a copy. `capture checkpoint "$ST2" <copy>` exits nonzero and `grep -q 'a lead-authored plan carries no fixes' "$WORK/err"`. The text can come only from the new rule; the immutability error that the graft also triggers is a different string.
- **Start refusal.** `refuse "a planner other than lead at start" start … --planner codex`.
- **Help surface** (the help-table block of `check-ralplan-state`): the `start` usage line gains `[--planner {lead}]`, and the help-text table gains one line for the new option.
- **Verification.** `dev/kein-dev check-ralplan-state` exits 0 with nothing on stderr.
- **Failure behaviour.** If any pre-existing line fails, default behaviour moved: stop and fix the state code, never the old assertion.

## Story 2 — ralplan prose: one principle in SKILL.md, the mechanics in lanes.md

**Depends on** Story 1, which names `agreed_by`, the `planner` key and the `fix` refusal.

**Touches.** `plugin/skills/ralplan/SKILL.md`, `plugin/skills/ralplan/references/lanes.md`.

**Required behaviour.**
- `SKILL.md`:
  - The hint at `:4` becomes `[--planner codex|lead]`.
  - `:34`: `lanes.md` is read when the invocation names a vendor for a lane or `--planner codex|lead`, or when the run's state holds `planner`, so a resumed run re-reads it, as `execute/references/lanes.md:3` does.
  - `:51` (step 7) gets the D1 sentence, added once; no other step text changes.
  - `:59` reads "or a Planner other than `kein:planner` (`--planner codex`, `--planner lead`)", keeping the existing pointer to `lanes.md`.
- `lanes.md`:
  - `:1-4`: the title and opening line widen from "vendor for a lane" to "a vendor for a lane, or a Planner other than `kein:planner`".
  - `:23`: the accepted `--planner` values are `codex` and `lead`; any other is refused.
- A new section in `lanes.md`, `## The lead as Planner`:
  - It names, once each, the rules it outranks: `SKILL.md` step 4's `Status`-only limit; step 6's and Dispatch's "ask/dispatch Planner"; step 7's lead-only deferral and post-approval fix; and `review-contract.md:47`'s fix after approval and `:53`'s deferral as the lead's own overruling. `review-contract.md` stays unedited.
  - `/plan --planner lead` writes the draft, and `start --planner lead` records the mode.
  - D2 in full: only a blocking lane's ground needs agreement, while an advisory lane's deferral is the lead's alone; who is asked and with what; the `AGREE`/`DISAGREE` answer; the three signs that call for the stand-in; and `agreed_by {lane, answer}` on the finding passed to `approve --findings`.
  - D3: `REVISE` findings are carried as they stand, and `fix` is refused.
  - The blind lanes and `--primed` are unchanged.

**Acceptance.**
- `grep -n "planner" plugin/skills/ralplan/SKILL.md` shows the hint, the read condition, the step-7 sentence and the Dispatch line, and nothing else new.
- `git diff --stat plugin/skills/ralplan/references/review-contract.md` is empty.
- Every state term `lanes.md` uses (`planner`, `agreed_by`, `answer`, the `fix` refusal) appears identically in `state-schema.md`.
- `dev/kein-dev check-stage-flags` passes after Story 4 (the hint is one of its inputs).

## Story 3 — `/kein:plan --planner lead`

**Touches.** `plugin/skills/plan/SKILL.md`.

**Required behaviour.**
- The hint at `:4` becomes `[--planner codex|lead]`.
- Step 2 (`:20`) gains one sentence per D6.
- Step 3 (`:21`) is unchanged; its codex-only clauses stay codex-only.
- `## What Planner may touch` applies to the lead as author without new text.

**Acceptance.** `test -f plugin/skills/plan/../../agents/planner.md` succeeds, so the link resolves in the shipped tree (`plugin/` installs whole). `claude plugin validate plugin --strict` passes.

## Story 4 — fsd accepts and forwards `--planner lead`, with a defined end for a refused deferral

**Touches.** `plugin/skills/fsd/scripts/state.py:73`, `plugin/skills/fsd/SKILL.md:4`, `plugin/skills/fsd/references/decision-policy.md` (the round-5 exit under "When `ralplan` does not converge"), `dev/libexec/check-fsd-state`.

**Required behaviour.**
- `STAGE_FLAGS["--planner"]["ralplan"] = ("choice", ("codex", "lead"))`, and the fsd hint becomes `[--planner codex|lead]`.
- `_stage_flag_args` already renders any recorded value, so `gap` prints `invoke /kein:ralplan <path> --planner lead` with no further code.
- `decision-policy.md` gets the D4 clause after step 4 of the round-5 exit.

**Acceptance.**
- `stage-flags-start` gains `_sf_expect("a lead planner", base, str(plain_requirements), {"ralplan": {"--planner": "lead"}}, flags="--planner lead")`. The existing `--planner claude` refusal still passes with its message unchanged.
- `stage-flags-gap` gains one case asserting that the printed ralplan action ends with ` --planner lead`, written out literally as that section's other expectations are.
- A new section, `scenario7b-lead-round5-refused-deferral`, registered in `SECTIONS`, is built like scenario 7 with real fsd and ralplan state commands:
  - Steps: fsd `start … --planner lead`; ralplan `start --planner lead`; five rounds, each blocked then revised; round 6 resolves with a standing `architecture` ground spread across two stories. Then the D4 terminal: fsd `question --parks 'whole run'`, plan `Status: Draft — …`, ralplan `abort --reason …`, fsd `closeout`, fsd `close --retro …`.
  - Assertions: the ralplan receipt's `lifecycle` is `aborted`; the fsd state's `lifecycle` is `paused` with that question unanswered; and, before the abort, `approve` with that ground deferred and no `agreed_by` was refused with the `--planner lead` text.
- `dev/kein-dev check-stage-flags` exits 0.
- `dev/kein-dev check-fsd-state --only stage-flags-start,stage-flags-gap,stage-flags-chain,scenario7-ralplan-non-convergence-deferrals,scenario7b-lead-round5-refused-deferral` passes. Scenario 7 proves the default-mode unattended deferral still approves without `agreed_by`.
- **Failure behaviour.** If `check-stage-flags` reports a union mismatch for fsd, fix the hint, not the checker. If `close` does not pause after the abort, the D4 terminal is wrong: stop and re-plan D4 rather than weakening the assertion.

## Story 5 — toss clause and user docs (en/ko in one commit)

**Touches.** Locations are cited by text, because the en and ko line numbers differ.
- `plugin/skills/toss/SKILL.md` step 1: the D7 clause.
- `docs/{en,ko}/reference/skills.md`:
  - every `[--planner codex]` in the skill table rows and the fsd, plan and ralplan usage lines becomes `[--planner codex|lead]`;
  - in the `## plan` section, the paragraph that begins `` `--planner codex` runs Planner `` gains the D6 sentence;
  - in the `## ralplan` section, the paragraph that begins "Each official round dispatches" gains one sentence: under `--planner lead` the lead writes the plan, a blocking lane's deferral needs that lane's agreement, and `REVISE` findings are carried rather than fixed after approval.
- `docs/{en,ko}/guides/cross-vendor.md`: the bullet "Codex is the only other vendor for `--planner`…" (ko: its translation) becomes "`--planner lead` is not a vendor: the lead writes the plan itself; the skills reference describes it under `ralplan`. Codex is the only other vendor for `--planner`; any other value is refused.", mirroring the `--executor lead` bullet beside it.
- `docs/{en,ko}/guides/workflows.md`: the paragraph that begins "`/kein:plan` dispatches a planner" gains one clause.

**Acceptance.**
- `grep -rn -e "--planner codex\]" docs plugin` returns nothing.
- For each of the three doc files, `grep -c -e "--planner lead"` gives the same count in `docs/en/` and `docs/ko/`.
- Both languages are in the same commit (`git show --stat HEAD`).

## Story 6 — Bookkeeping in `.agents/docs/skills/ralplan/`

**Touches.** `.agents/docs/skills/ralplan/open.md`, `.agents/docs/skills/ralplan/closed.md`.

**Required behaviour.**
- Move the `--planner lead` entry from `open.md` verbatim into `closed.md`, under `## --planner lead — closed <date>`, with a "Closed by `<commit>`" note saying:
  - reopen condition (a) was met, because a blocking lane's deferral now needs that lane's recorded agreement (D2), and the fix check went away because the post-approval fix path is closed under the mode (D3);
  - the entry's other objection, that a lead-written standalone `/kein:plan` needs no skill, is answered because ralplan step 3 runs `/plan` and passes `--planner` through, so `/plan` must accept `lead` for ralplan's first draft.
- New `open.md` entry: should default ralplan also require the raising reviewer's agreement for a deferral? Under fsd's round-5 exit nobody watches the lead's deferral. Name the cost (one resume per deferral) and the evidence that would decide it (lead-mode runs' record of `DISAGREE`s and D4 terminals).
- New `open.md` line: `SKILL.md` step 7 asks for a deferred `BLOCK`'s `Caught by` in the pre-mortem before approval, but a body edit moves the review hash that `approve` checks, so the instruction cannot be followed inside the approving round. `decision-policy.md`'s round-5 exit works around it for fsd only.

**Acceptance.**
- `grep -n "planner lead" .agents/docs/skills/ralplan/open.md` shows only the new default-agreement entry.
- `grep -n "Caught by" .agents/docs/skills/ralplan/open.md` shows the defect line.
- The paragraph moved into `closed.md` is unchanged (an empty diff against its old text).

## Story 7 — Whole-tree verification and a scripted lead-mode exercise

**Depends on** Stories 1-6.

**Checks (all must exit 0).**

```sh
dev/kein-dev check-ralplan-state
dev/kein-dev check-stage-flags
dev/kein-dev check-fsd-state
dev/kein-dev check-fsd-flow
claude plugin validate plugin --strict
```

**Scripted exercise** (scratch directory, not committed):
- **Lead run.** Drive `python3 plugin/skills/ralplan/scripts/state.py` through:
  1. `start --planner lead`
  2. `open`
  3. `approve --findings` with a blocking lane's deferral carrying `agreed_by`, an advisory lane's deferral without it, and a carried `REVISE`
  4. `fix`, expected to be refused: exit 1, with stderr naming `--planner lead`
  5. `close`
  6. `reconcile` on the receipt

  Every step but `fix` exits 0.
- **Default replay.** Run the same sequence without `--planner lead` and without `agreed_by`, with `fix` given an edited body, through both the new state script and the pre-change one.
  - **Base tree.** The pre-change script cannot run as a lone copy, because it imports `libexec/lib/flow.py` three levels up (`state.py:18-28`). Materialise the base tree whole with `git archive <base> plugin | tar -x -C <scratch>/base`, and run `<scratch>/base/plugin/skills/ralplan/scripts/state.py`. `git archive` leaves no worktree to clean up; if `git worktree add <scratch>/base <base>` is used instead, run `git worktree remove <scratch>/base` afterwards.
  - **Starting content.** Pass `--no-flow` to both `start` calls. `start` refuses an existing run directory (`:902-904`), so before each replay delete the run directory, including the `round-<n>-*` files beside it, and rewrite the plan file to the same starting body. Then use the same `state.json` path and plan path in both replays, so `run_id` and `plan.path` match.
  - Mask `completed_at` and every `reviewed_at` in the JSON, then require the two receipts, and the two states captured before `close`, to compare equal (`python3 -c 'json.load…'` after masking, then `==`).
  - **Stop rule:** any difference is a default-behaviour regression; fix Story 1 before committing.

**Commits.**
- Story 1: `feat(ralplan): …`.
- Stories 2-5: one `feat(ralplan): …` commit, with en/ko docs together.
- Story 6: `docs(ralplan): …`.
- Each commit lands after its checks pass.

## Pre-mortem

- **S1: default ralplan changes — a default receipt or state differs, a default deferral is refused, or `fix` is refused without the mode.** Caught by: Story 1's untouched pre-existing lines (including `$ST2`'s `must fix`) and its paired default-deferral `refuse`/`must`; Story 4's scenario 7; Story 7's masked default replay · Prevented by: D5's mode-gated deferral field set and the `planner == "lead"` guard in `fix` · Acts on: `validate_state` reads `payload["planner"]` and each finding's lane through `_parse_lane` to select the exact deferral field set; `fix` reads the saved state's `planner` before building a candidate · Residual: None.
- **S2: a lead-mode run records a self-deferral of a blocking ground, or a post-approval fix.** Caught by: Story 1's lead-run refusals (missing, wrong-lane or answer-less `agreed_by`; `fix` on `$ST5`; grafted `fixes` asserting `a lead-authored plan carries no fixes`) · Prevented by: exact field sets plus lane equality in `_validate_deferral`, the `fix` builder's refusal, and `validate_state`'s refusal of `fixes` under the mode, all run on every commit via `_commit` → `validate_transition` → `validate_state` · Acts on: each blocking finding's `deferral.agreed_by.lane` against the finding's `lane`, its `answer` for non-emptiness, and the presence of `fixes` on a state whose `planner` is `"lead"` · Residual: the lead can write an `agreed_by` without having asked, because the state cannot see a conversation; accepted, as `lead_citations` is in execute. The recorded `answer` gives a later reader something to check it against.
- **S3: a resumed or compacted lead-mode run forgets its mode — dispatches `kein:planner`, or defers alone.** Caught by: Story 1's `Transition cannot change planner` assertion and the S2 refusals at the next `approve` · Prevented by: `planner` in state, immutable across transitions, and `SKILL.md:34`'s read condition naming "the run's state holds `planner`" · Acts on: the immutability loop compares `previous["planner"]` with the candidate's; the lead reads the key from the state file `reconcile` names before choosing what to read · Residual: a lead that dispatches a `kein:planner` for one revision is not refused, since authorship is not recorded per revision. That is harmless to the gate, because the principle binds only the author's own judgements.
- **S4: fsd under lead mode never terminates at the round-5 exit because a blocking lane will not agree to a deferral the split cannot clear.** Caught by: Story 4's `scenario7b-lead-round5-refused-deferral`, which asserts the ralplan receipt `aborted` and the fsd run `paused` on the whole-run question · Prevented by: D4's defined terminal (question `--parks 'whole run'`, `Status: Draft`, `ralplan abort`, `fsd closeout`) and the split for one-story grounds · Acts on: the ralplan state through `abort`, which compacts any nonterminal state to an aborted receipt, and the fsd state through `question` and `closeout`; `close` reads the unanswered question and pauses · Residual: a slice can stop for the user where default mode would have approved over the lead's own deferral; accepted, since that is what reviewer agreement costs.
- **S5: hints, table and docs drift — fsd accepts `lead` but ralplan's hint or the docs still say `codex` only, or en and ko diverge.** Caught by: `check-stage-flags` (Story 4) and Story 5's greps · Prevented by: `check-stage-flags` parsing both hints against `STAGE_FLAGS` · Acts on: the `argument-hint` lines of `plugin/skills/{ralplan,fsd}/SKILL.md` and `STAGE_FLAGS` loaded from `plugin/skills/fsd/scripts/state.py` · Residual: `plugin/skills/plan/SKILL.md`'s hint is not among the hints `check-stage-flags` reads, so only Story 5's grep covers it.

## Open Questions

- Should a real (not scripted) `--planner lead` run be measured before release, as `execute`'s `--executor lead` was? Its record would be compared with a default run's for rounds-to-approval, for the number of `REVISE` findings that reach execution unfixed, and for `DISAGREE`s. That evidence decides the Story 6 default-agreement entry, and whether closing the fix path costs execution more than it saves.
