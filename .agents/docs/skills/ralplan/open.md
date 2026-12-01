# `ralplan`: what is still open

Observed during the e3-v3 fixture round in `descvi/kein-e3v3`, with the harness pinned at `fb55678`, and by later runs noted inline below. Most of what that fixture round raised has since closed; `.agents/docs/skills/ralplan/closed.md` holds it.

## Still open

**The phase-46 comparison is worked through.** Its table in `260826-phase-46-comparison.md` carries the disposition of every item; the phase-47 ledger under `.agents/docs/artifacts/ledgers/` is what closed the ones that needed a run to answer. Two are folded rather than done: the sizing declaration, because a run that reached `plan`'s Sizing section and one that never did produced round-one plans three lines apart, and `validate-plan` in the Planner prompt, because the check it would have caught no longer exists. What is still open there is the standardisation A/B, which needs a run rather than a decision.


**Should default `ralplan` also require the raising reviewer's agreement to a deferral?** Under `--planner lead` a blocking lane's deferral is recorded only with that lane's agreement; default `ralplan` still lets the lead record it alone, and under `fsd`'s round-5 exit nobody watches that deferral. Extending the agreement costs one resume of the raising lane per deferral. **Decide on** the record of lead-mode runs: how often a lane answered `DISAGREE`, and how many round-5 exits ended in the refused-deferral terminal of `decision-policy.md`.

**`SKILL.md` step 7 asks for a deferred `BLOCK`'s `Caught by` in the pre-mortem before approval, but a body edit moves the review hash that `approve` checks,** so the instruction cannot be followed inside the approving round. `decision-policy.md`'s round-5 exit works around it for `fsd` only. Not fixed here; it predates the lead-written plan.
