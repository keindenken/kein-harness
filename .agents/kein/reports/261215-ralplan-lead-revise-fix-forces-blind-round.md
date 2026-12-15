# ocs state ralplan: in lead-planner mode a REVISE fix can only be reviewed by a new blind run

Source: the sports-facility-booking plan run, `.agents/kein/runs/ralplan/261215-001256-booking-prototype/` and its follow-up `261215-003023-booking-prototype-r2/` in `/Users/kein/Documents/workspace/dev/sports-facility-booking`. The owner called this a harness defect and asked for the workaround below. Nothing here has been ruled.

## What happened

- The first run used `--primed --planner lead`. Round 2 ended with both lanes at REVISE (8 and 5 findings) and none blocking. The plan was approved with the 13 findings carried.
- The owner wanted the 13 fixed in the plan text. Under `planner: lead`, `fix` and `amend` are refused (lanes.md § "The lead as Planner"). The only way to change the text was a new run, and `start` requires the `Status` line to read `Draft`.
- review-contract.md asks that a re-review after a review-content change go to fresh blind lanes, with no previous finding, revision note or claimed fix. Under `--primed` the only exception is the lane that raised a BLOCK, and these were REVISE.
- The owner's ruling: re-requiring a fresh blind review because REVISE findings were fixed is a harness defect. The re-review should carry a briefing that says, for each finding, what was wrong, how it was fixed and where to check, and it should go to the lanes that raised the findings.
- Workaround used: a new run (`--primed --planner lead`). The round-2 lane agents were resumed with SendMessage and given `briefing.md`, the earlier approved text to diff against, and the new hash. They filed through `file-report` as usual. The next round was a primed closure check of the same kind, with `briefing-2.md`. `ocs` did not refuse any of these steps, because the primed exception is not enforced against the verdict that triggered it.

## Defects

1. **Lead mode has no path for a REVISE fix short of a new blind round.** `fix` exists so that REVISE corrections do not cost a round. Lead mode refuses it because "the author would be the only reader of its own fix". A primed closure check by the lane that raised the finding answers that objection, since the fix then has a reader who is not its author. Suggestion: in lead mode, accept `fix` when the raising lane files a closure disposition (`CLOSED`) on the diff. Or extend `--primed` so it covers REVISE findings the lead chose to fix, not only BLOCKs.
2. **The contract forbids the briefing the owner wants.** review-contract.md § Official package withholds "revision note, change summary, claimed fix" from every official lane, primed lanes included. That rule is sound for blind lanes. A primed closure check, though, is only useful with the claim it checks: its job is to judge whether the stated fix closes the stated finding. Suggestion: say so explicitly for primed lanes, and give the briefing a standard place in the run directory (for example `round-<n>-briefing.md`).
