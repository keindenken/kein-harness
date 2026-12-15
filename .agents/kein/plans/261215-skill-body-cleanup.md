# ralplan, execute and fsd skill bodies carry only what every run walks, with flag and rare-event detail in the references already read at that point

Status: Draft — direction agreed with the owner in conversation, 2026-12-15 ("clean it up"); synthesised from the lead's read and a fresh critic's read of the three bodies; not separately reviewed

---
report-to: term_9333cb5b-011d-4f04-8f50-9de5636ec870

## Context

A SKILL.md body is loaded whole on every run; a reference is read only where the body says. The ralplan body grew from 1,137 words (v1.4.0) to 2,115, execute from 1,408 to 2,174; fsd stayed near 1,100. Two independent reads (the lead's, and a fresh `kein:critic` given only the files and `plugin/prompts/standing-prompt.md`) agree on the findings below. About 45% of the ralplan and execute bodies serve one flag, route or rare event, and most of it already sits, often verbatim, in the skill's own references.

**Precondition.** The execute run tossed from `.agents/kein/plans/261215-primed-briefing-and-run-friction.md` edits the same files (its T1, T4, T5, T8 add clauses to both bodies). Start this plan only after that run has landed on `dev`, and treat what it added as input to the cleanup: its new detail moves to the references with everything else.

## Findings this plan acts on

1. **Flag, route and rare-event text in the bodies, duplicating references.**
   - ralplan step 7 (`SKILL.md:49`, 312 words, one paragraph) holds three REVISE routes, BLOCK deferral, who agrees a deferral per mode, the lead-author exception and the `/kein:cancel --complete` waiver (already in `lanes.md` "The lead as Planner" and `cancel/SKILL.md`), and the Status line format.
   - Primed appears four times in the ralplan body (`:47`, `:49`, `:55`, `:59`) and twice in execute (`:49`, `:50`), all restating `review-contract.md`.
   - ralplan `:51` (post-close `amend`) restates `state-schema.md:98`; ralplan `:53` (toss chain and `report-to`, 167 words) serves tossed runs only.
   - execute Amendment (`:40`, 353 words) is a near copy of `review-contract.md` "Revision Re-confirmation" and `state-schema.md:62`; execute `:48` and `:72` restate the `--max-rounds` and final-audit rules of the review contract.
2. **Cross-skill copies with a sync cost.** The filed-reports and lane-guard paragraphs are near-verbatim in ralplan `:65-77` and execute `:53-67`; the hook's hole list is a copy of `hooks/lane-guard.py`'s docstring (commit cd752c9 had to edit it in both bodies and the docs). The `report-to` send is written three times (ralplan `:53`, execute `:73`, fsd `closeout.md:37`), the `--lead` translation three times (ralplan `:61`, execute `:36`, fsd `:44`).
3. **Stale or misreadable wording.**
   - ralplan `:30` and `:42` tell the lead to compute hashes; the state reads both hashes from the plan (`state-schema.md:76`).
   - "Checkpoint" names transitions done by `block`, `approve` and `close`, while `checkpoint` is a real command for hand-written shapes.
   - Changelog voice: "Lanes now write to disk" (both bodies), "return their text as before" (execute `:65`), "a smaller claim than the status used to make" (`plan-gate.md:15`), "exactly as it always was" (execute `review-contract.md:54`, `:68`).
   - execute `:47` says `review` "refuses while a dispatched role has not filed"; state does not know which roles were dispatched and checks only `--roles`, so a forgotten lane is silently left out.
   - execute `:49` reads as if the closure check becomes approving under `--primed`; under `--primed` it is an official lane, and execute has no command that records a closure check.
4. **Prose working around CLI gaps.**
   - fsd step 1 (`:44`, 223 words) is mostly argparse quoting for `--flags=`.
   - ralplan and execute `start` refuse `--lead` (checked: neither `--help` lists it), so both bodies translate it by hand; fsd's `start` already expands it.
   - The three `report-to` paragraphs would be one command that reads the header line and does nothing when there is none.
   - fsd `:58` ("If `execute` aborts, `gap` names nothing, by design") is guidance `gap` could print.
   - execute `:47` keeps `--lanes` for "a round with nothing filed" and `state-schema.md:7` the legacy confidence words; both are shims for runs started before 2026-12-05.
5. **Paragraphs too dense to follow.** ralplan step 7, execute step 7 (`:50`, 195 words: acceptance rule, three dispositions, commit rule, pipe exit status), fsd step 1.

## Rules that stay in the body

Each is the only text in front of the lead when the choice is made, or nothing would catch a violation. Keep them, reworded only where a finding above requires it.

- **ralplan.** Never continue an existing agent for an official round, with no exception (see the owner ruling below). The lead edits only the `Status` line. Blind lanes go in one message; Planner gets report paths, not text. Do not open a run to re-review an amendable edit (put in the body on purpose, e9eefdd). A one-line trigger for a tossed or `report-to` run (0a898ec). The sentences `dev/libexec/check-paralplan-state` pins and `plugin/skills/paralplan/SKILL.md:65-67` quotes as collision anchors — "Default the plan to `<ocs state-dir plans>/<slug>.md`; …", "Compute both hashes and checkpoint only once it has.", "Ask the user immediately only when …", "Do not manufacture approval from repetition." — change only together with paralplan's quotes and the check.
- **execute.** `dispatch` before any executor starts. Rebase before the final audit (745298f, bce7c14, 1211d0c). Commit only when no task sits between `submit` and acceptance, and read exit status without a pipe (11819a3). A newly spawned blind reviewer after a correction, primed by pointer. The amend trigger.
- **fsd.** The ask-nothing override and its collision sentence (`:50`). Do not stop between stages (`:54-60`). `--input` carries no flags, and a refused flag is not retried without it (dc39670). A command printed in a block reason is not an order to run it (`:71`).

## Tasks

### C1 — CLI changes that retire body prose

- `ocs state ralplan start` and `ocs state execute start` accept `--lead` (as `--planner lead` / `--executor lead`), refusing it beside a `--planner`/`--executor` naming another value. `check-stage-flags` stays green.
- `ocs state fsd start` takes the run's stage flags after `--` as well as by `--flags=`, so the body can say "pass the flags after `--`". `--flags=` keeps working.
- One report-back command (name it in the task, e.g. `ocs report-back <input document> --status <word> --body-file <file>`) that reads the `report-to:` header line with the existing `header-line --get` logic, sends with `orca orchestration send`, and exits 0 with a notice when the document has no such line. ralplan, execute and fsd closeout call it unconditionally.
- `ocs state fsd gap` prints a diagnosis when `execute` aborted ("restart execute, or run `ocs state fsd closeout`").

Completion: each change has check cases; the bodies' workaround prose can be deleted. Verification: `check-ralplan-state`, `check-execute-state`, `check-fsd-state`, `check-stage-flags`, `check-toss`.

### C2 — ralplan body

Target about 1,100 words, outline:
1. Overview (unchanged). 2. At entry (unchanged). 3. Required files (same four lines).
4. Workflow, entry: plan path, `reconcile`, `/plan`, `start`.
5. Workflow, round: `Status: In Review`, `open`, packages, dispatch.
6. Workflow, BLOCK: `block`, revise from report paths; the `--max-rounds` end in one clause.
7. Workflow, approve, as sub-steps of one decision each: the three REVISE routes (carry; `approve` then `fix --fixed` after reading the diff; spend a round with `block` → revise → `revised` → `open`); BLOCK deferral by pointer to the review contract; `Status: Approved` line; `approve`; `close`.
8. After close: the do-not-open-a-run line, pointer to `state-schema.md` for `amend`.
9. Tossed or `report-to` runs: one trigger line.
10. Dispatch: one new agent per lane per round, blind lanes in one message; a primed lane differs only in its package, by pointer; filing reduced to the lead's actions.
11. Evidence and decisions (unchanged).

Moves: step 7's lead-author and waiver clauses → `lanes.md` "The lead as Planner" (body: "a lead-authored run: lanes.md"); `:51` → `state-schema.md` `amend`; `:53` → a toss reference (C5); `:55` and the primed clauses → `review-contract.md` "Revision and closure"; the lane-guard hole list → deleted, the hook docstring is the source. Fix the stale hash and "checkpoint" wording (finding 3), updating `paralplan/SKILL.md` and `check-paralplan-state` in the same commit when a pinned sentence changes. Update step numbers cited by `lanes.md:84-86`.

Completion: the body follows the outline; every moved rule exists in its target reference; `check-paralplan-state` and `check-ralplan-state` pass.

### C3 — execute body

Target about 1,200 words, outline: Overview; At entry; References; Entry and resume (steps 1-4, the `--lead` sentence gone after C1); Amendment in three lines (`amend` with reason → read "Revision Re-confirmation" in the review contract before dispatching the lane → `reconfirm`); Task loop steps 1-8 with step 7 split into sub-steps, primed and `--max-rounds` by pointer, the `--lanes` shim dropped from the body; Filed reports, the lead's actions only; Finalization (simplifier; rebase; `audit --verification` / `--lanes` with the stopping rule by pointer; `close` and the report-back line).

Moves: Amendment detail → `review-contract.md` "Revision Re-confirmation" (already there; reconcile differences); `:49-50` primed and disposition detail → `review-contract.md`; `:72` stopping rule and `audit` internals → `review-contract.md` "Final Audit" and `state-schema.md`. Fix finding 3's execute items: say "`review` checks only the roles you name, so name every lane you dispatched", and drop the closure-check wording. Update step numbers cited by `lanes.md:26-27`.

Completion: as C2, with `check-execute-state`.

### C4 — fsd body

Target about 900 words. Split step 1 into start / flags / refusal; after C1, flags go after `--`. Move `:69` (attach and association) to `state-schema.md` "Joining a stage"; `:58` shrinks to what `gap` now prints.

Completion: `check-fsd-state` passes.

### C5 — Shared material

- A toss reference, `plugin/skills/toss/references/tossed-run.md`, read before `close` when the input carries `toss-then:` or `report-to:`, holding the chain order and the report-back call. ralplan and execute point to it; update the pointer at `cancel/SKILL.md:106`.
- The filed-reports section in both bodies reduced to the lead's actions: lanes file their own report; a refusal that the text or tree moved means dispatch again; `reopen-lane`; the lead files for a codex or malformed lane; never name a report path in a reviewer's package. The hole list is deleted from both bodies.
- Remove changelog voice wherever finding 3 lists it.

### C7 — A delegation on a `--executor lead` run records why

Added 2026-12-16 after a sweep of 43 `--executor lead` runs: before 2026-12-14, 1 of 26 runs never took a task with `dispatch --lead`; on 2026-12-14..15, 6 of 17 did not, all of them delegating every task with no reason written anywhere (descvi `core-engine-4-s3` and sports `w2-lane-d-booking` among them). `lanes.md` makes the flag a permission with "implements by default", and delegation leaves no trace of which of its two grounds was used, so whether the default held cannot be checked. Decided with `/kein:deliberate`.

- On a run started with `--executor lead`, `ocs state execute dispatch <task>` without `--lead` refuses unless it carries `--delegated-because <reason>` (non-empty). The reason is stored on the task as `delegated_because` and carried into the receipt. On a run without `--executor lead` the flag is refused, as `--lead` is.
- The refusal text names the two grounds `lanes.md` allows (a disjoint scope that runs at the same time; output that would crowd the lead's context) and the default, so the lead meets the rule at the moment it delegates. `lanes.md` gains one clause naming the flag; the grounds themselves are not reworded in this plan.
- `state-schema.md` documents the field; the validator allows it only on a delegated task of a lead run.
- Cases in `check-execute-state`: refused without the reason, accepted with it, refused on a non-lead run, carried into the receipt.

Completion: a lead run cannot delegate silently; the receipt shows each delegated task's reason. Verification: `check-execute-state`, `check-fsd-state` (fsd drives execute).

### C6 — Docs and measurement

- `docs/en` and `docs/ko` pages that quote moved wording are updated in the same commits.
- Behaviour check: the bodies change what a lead reads, so run the plan eval cases that exist (`dev/kein-dev eval --case plan-evidence-gate`, `plan-no-unknown`) before and after, and read one real ralplan and one real execute run made after the change against the "Rules that stay" list. There is no execute eval case; say so in the report rather than claim coverage.

## Owner ruling: one way to dispatch a primed lane

Ruled 2026-12-15, the owner asking for the cleanest, most uniform form: a primed lane is always a **new agent** of the same role, handed the history in its package. Neither body nor contract offers continuing the earlier agent with `SendMessage`. This is the one form that works for every lane (a codex lane or an expired agent cannot be continued), and it lets "never continue an existing agent for an official round" hold with no exception, so the body states that rule once and primed becomes a difference in the package, not in who is dispatched. On ralplan the history is the `round-<n>-plan.md` and `round-<n>-findings.json` that `block` writes, plus the lead's `round-<n>-briefing.md` when there is one. On execute it is the earlier findings and the change summary written into the package, since `hooks/lane-guard.py` refuses a reviewer that reads filed reports. Either way the package asks for a review of the whole plan or result, as T1 of the primed-briefing plan states. C2, C3 and the review contracts write this; `review-contract.md:85`'s allowance of a continued agent is removed, and the ralplan Dispatch exception "A primed run is the one exception" goes.

## Verification for the whole change

Run in full at the end: `check-ralplan-state`, `check-execute-state`, `check-fsd-state`, `check-paralplan-state`, `check-waiver-lock`, `check-toss`, `check-stage-flags`, `check-agents`, `claude plugin validate plugin` (no `--strict`), `git diff --check`. Report word counts before and after for each body.

## Out of scope

- Changing any rule's meaning. A rule moves or is reworded; one that should be dropped goes to `/kein:deliberate` first.
- Other skills' bodies.
