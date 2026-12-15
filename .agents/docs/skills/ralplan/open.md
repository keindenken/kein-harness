# `ralplan`: what is still open

Observed during the e3-v3 fixture round in `descvi/kein-e3v3`, with the harness pinned at `fb55678`, and by later runs noted inline below. Most of what that fixture round raised has since closed; `.agents/docs/skills/ralplan/closed.md` holds it.

## Still open

**The phase-46 comparison is worked through.** Its table in `260826-phase-46-comparison.md` carries the disposition of every item; the phase-47 ledger under `.agents/docs/artifacts/ledgers/` is what closed the ones that needed a run to answer. Two are folded rather than done: the sizing declaration, because a run that reached `plan`'s Sizing section and one that never did produced round-one plans three lines apart, and `validate-plan` in the Planner prompt, because the check it would have caught no longer exists. What is still open there is the standardisation A/B, which needs a run rather than a decision.


**Should default `ralplan` also require the raising reviewer's agreement to a deferral?** Under `--planner lead` a blocking lane's deferral is recorded only with that lane's agreement; default `ralplan` still lets the lead record it alone, and under `fsd`'s round-5 exit nobody watches that deferral. Extending the agreement costs one resume of the raising lane per deferral. **Decide on** the record of lead-mode runs: how often a lane answered `DISAGREE`, and how many round-5 exits ended in the refused-deferral terminal of `decision-policy.md`.

**Under `--planner lead`, a carried `REVISE` finding has no reader in execution.** The mode closes the post-approval `fix` path and carries every `REVISE` finding "into execution", but `execute` takes the plan as its input and never reads the ralplan receipt, where the approved plan's `findings` live (`carried_findings` is `execute`'s receipt field, not ralplan's). A default run that carries a `REVISE` loses it the same way; lead mode only makes carrying the sole path. Candidates: the lead resolves `REVISE` findings with a revision before approval in this mode, or the receipt's carried findings travel with the plan into `execute` (an fsd seam field, or a `start` input `execute` folds into its first brief). Raised by the implementing run's own final audit, 2026-12-02. A deferred `BLOCK`'s `caught_by` has the same missing reader since 2026-12-08, when it moved from the plan's pre-mortem to the receipt only, so a route that carries the receipt's findings into `execute` should carry the deferrals too. **Reopen when** a lead-mode run's carried finding is next seen missing from what its execute run built, or before `--planner lead` is recommended as a default.

**A lead can avoid the agreement by re-recording a lane's ground as `blocking: null`.** The state requires `agreed_by` only on findings whose `blocking` names a ground, and it takes the findings file from the lead, so a ground copied down as `None` approves with no agreement; this was reproduced in scratch by the implementing run. It is the same self-attestation the plan's pre-mortem S2 accepts for `agreed_by` itself, with one more route. A check would compare `approve`'s findings against what the lanes returned, which the state does not hold. **Reopen when** lane responses are recorded in state verbatim, or a run is found approving over a ground it rewrote.

**fsd's round-5 refused-deferral terminal can leave assumptions or questions recorded earlier in the same exit standing,** so a later `close` can pause on them after the ralplan run is aborted. Reordering the exit so the lead asks the lane before recording any A/Q for the deferrals would avoid it. Raised by the implementing run, 2026-12-02. **Reopen when** an fsd run pauses on such a record, or the round-5 exit is next edited.

## Left open by `ralplan-amend` — raised 2026-12-08

The plan is `.agents/kein/plans/ralplan-amend.md`; these are what its residuals and the review of the landed code left standing.

**fsd ignores `unreviewed` when it picks a child.** `_joined_child` in `plugin/skills/fsd/scripts/state.py` lets any `aborted` referent yield to a newer child that names the flow, while `approved` and toss let an aborted receipt with `unreviewed: true` leave the earlier approval standing. A flow whose ralplan stage was aborted unreviewed can therefore pick a different run than `approved` does. **Reopen when** an fsd run's ralplan stage points at another run than `ocs state ralplan approved` names for the same plan, or `_joined_child` is next edited.

**`amend` takes no lock.** `file-report`, `checkpoint` and every route to an aborted receipt hold `_run_lock` on the run directory; `amend` does not, so two `amend` calls on the same receipt can both read the same chain head and the later write drops the earlier entry while its `amendments/<k>-*` files stay. One lead amends a closed run, so this needs two sessions on one plan. **Reopen when** a receipt's `amendments` count disagrees with the files under `amendments/`, or `amend` is next edited; wrapping it in `_run_lock` is the fix.

**The run lock is an `fcntl.flock`, untested on a network filesystem.** On NFS without lock support `flock` may succeed without excluding anyone. The state directory is local on every machine this has run on. **Reopen when** a project puts `.agents/kein/` on a network mount.

**A hand `checkpoint` can still reach `unreviewed`.** `abort` derives the flag from the run's verdicts, findings and files, and `checkpoint` is refused it when the state it replaces shows a review, but a lead that first checkpoints the verdicts away and then aborts leaves nothing the derivation sees; `state-schema.md` names this as the lead's own act. **Reopen when** a receipt is found `unreviewed` over a run whose transcript shows a filed report.

**The plan's rollback note is wrong about fsd.** Its Risks section says fsd imports the receipt validator, so an unconverted receipt would read as invalid there. fsd imports only `validate_plan_text`, `parse_plan_text` and `NONTERMINAL_LIFECYCLES` from ralplan's module, so a rollback needs to convert receipts for `approved` and toss only. Kept here rather than amended into the executed plan, for whoever reverts it.

## Carried from `ralplan-output-economy`'s final audit — raised 2026-12-08

Two `REVISE` findings were carried rather than fixed. Four of the six former `"; "` join sites in `plugin/skills/ralplan/scripts/state.py` have no multi-message case in `check-ralplan-state`, so a restored join there would pass; a static `grep` for `'"; ".join'` in the check would close it. And a comment says `/usr/bin/python3` is measured only when it differs from the default `python3`. **Reopen when** a refusal from one of those sites is next seen joined, or `check-ralplan-state`'s refusal block is next edited.

## `approve` exits 0 without recording when the plan's `Status` is not `Approved` — raised 2026-12-08

In the `reconfirm-latest-verdict` run, `approve` on a filed round with the plan's `Status` still `In Review` exited 0 and printed nothing, `reconcile` then said "compact to the completed receipt", and only the next command, `fix`, refused with "A fix follows an approval; approve first". The lead had let Planner edit the text for the `REVISE` fix in between, which moved the review hash off the lanes' and had to be reverted byte for byte before the approval could be recorded. `state-schema.md` does say `approve` reads `Status` from the plan, but a command that records nothing should say so: `approve` refusing when `Status` is not `Approved`, and `reconcile` not offering "compact" for an unapproved state, would have stopped it at the first step. **Reopen when** `approve` or `reconcile` is next edited, or another run hits it.

## Plan review does not converge: new major findings stay near three per lane after round 3 — raised 2026-12-11

The first review census (`.agents/docs/research/261211-review-census.md`) put new blocking or major findings that the plan then addressed at these rates, per lane:

| Round | 1 | 2 | 3 | 4 | 5+ |
|---|---|---|---|---|---|
| Findings per lane | 5.4 | 4.6 | 3.4 | 3.6 | 3.0 |

Nearly every lane in every round caught something. 20 of 54 runs went to five rounds or more, so the runs were ended by the cap or the owner rather than by reviewers running out. Plan-logic is the majority substance in every round. Most of these findings were found by reading.

The census cannot tell two causes apart. Either later rounds find real defects, including ones the previous revision introduced, or a reading review produces findings on any plan. "Fixed" here rests mostly on the planner's own "addressed" report.

A typed sample (2026-12-13, 40 findings per round, lead alone, from one-line summaries) weakens the second cause: product, test and design findings stay at 60–73% from round 1 to round 5+ with no downward trend, and about 30% in every round is ceremony (RED-control naming, citation anchors, census). What is left is a plan too large to review at once or revisions that introduce defects, and only following a run's revisions tells those apart.

Traced, 2026-12-13 (same note, section "3회차"): in eight runs of five rounds or more, 137 sampled round-4+ findings, judged by the lead from haiku-organised traces of each finding against the previous revision's edits and planner report: 31% sit in text the previous revision wrote, 37% re-raise a target an earlier round already raised, 30% are old text no earlier round raised. Round 2 of the pilot run is the reverse (8 of 12 old). So late rounds mostly find what revisions produce, and the remainder is the share of a 1,000+ line plan that one full read misses. Runs differ widely: one is mostly new-in-revision, one mostly re-raises, one mostly old.

**Reopen when** someone traces, in a few long runs, whether round-4+ findings sit in text the previous revision changed; or when the owner judges a sample of late-round findings.

## A primed lane may hear what was fixed and how, but not be told what to check — raised 2026-12-15

The sports-facility-booking report (`.agents/kein/reports/261215-ralplan-lead-revise-fix-forces-blind-round.md`, defect 2) asks that a primed lane be briefed, per finding, with what was wrong, how it was fixed and where to look. The 1.8.0 change gives a primed lane the round files `block` wrote as history, but its package is otherwise the fresh lane's, so the lead's change summary and claimed fixes stay withheld (`review-contract.md` § Official package). The owner ruled that the summary itself is fine: a primed lane may be told what was changed and how. What is not wanted is the scoping half, "check this": a package that turns the history into the review's limit shrinks the lane's judgement, and its verdict still binds the whole review hash. Open: allow a lead-written change summary in the primed package, phrased as history, with the review still on the whole plan, and give it a standard place in the run directory (the report suggests `round-<n>-briefing.md`); execute's primed lane would follow the same rule. **Reopen when** the review contract's package paragraph or the primed paragraph is next edited, or a primed lane is next seen briefed with a scoped ask.
