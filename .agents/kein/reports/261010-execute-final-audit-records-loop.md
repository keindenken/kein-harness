# Execute run: final-audit passes spent on records, and amend/re-confirmation friction

Source: the descvi `e3-v4.5` execute run (`.agents/kein/runs/execute/261004-232745-e3-v4.5-absolute-resize/` in the descvi `e3-v4` worktree), closed 2026-10-10. The owner asked for this report and will discuss it; nothing here has been ruled.

## What was observed

- **Size of the run.** It took 24 tasks and 217 checkpoints, about 9 per task (from `ocs state execute close`).
- **Final-audit passes.** The final audit ran 9 passes.
  - Passes 1–4 found real defects: a Shift-ratio regression, the mirror-corner bound, and an auto-height rewrap regression.
  - Passes 5–6 found plan-level coverage gaps (the mutation sweep had missed conditions).
  - Passes 7–9 were almost entirely records: commit SHAs missing from the tracker, a wrong count, a quoted string that did not match its source, a residual's trigger list, and grammar. Each records finding added a records task, a plan amend, a re-confirmation, and another full pass.
- **Recurring records-lag class.** The project tracker lists every commit of a step in one long paragraph (over 23k characters on one line). A records commit can never name itself, so every records pass produced the next "commit X is not named" finding: N8-1, A8-3, C9-1 and F9-1 are all the same class. The project side is now fixing this by keeping tracker entries short, with commits given as a range. The harness's stopping rule ("from the third pass on a new finding is carried unless it cites a completion condition or is a regression") did not stop the loop. Several lanes framed records omissions as breaking a task's records clause, and each records task's own completion condition named records, so its records findings cited a completion condition.
- **Coherence rule versus carried findings.** `_verdict_coherence` refuses PASS when the same role has any recorded finding, carried ones included. Every final-audit lane whose role owned a carried item therefore had to answer REVISE, even with nothing new to raise. Every pass's verdict set read REVISE/REVISE, so "nothing blocks" could not be read off the verdicts.
- **Amend and re-confirmation cost for records-only plan edits.**
  - Each records edit to the plan text (the header story list, the wording of a § 8 residual) required clearing the run-level verification and final-audit records before `amend` would run.
  - `close` then required every accepted task (23 of them) to be re-confirmed against the new input hash.
  - The re-confirmation lane's role clashed with the coherence check for one task. W15's `fixed` list held critic findings, so a critic PASS was refused, and a second lane with a different role (verifier) had to be dispatched for W15 alone.
- **The landing mutation sweep was plan-specific, not harness.** The descvi plan put "the lead's delete-one-leg mutation sweep … leaves no non-equivalent survivor" in its Done-when. Because the sweep ran once at the end, every later correction re-opened it (W13, then a 357-condition census in W14). The project will move this to per-task sweeps in future plans. It is recorded here only so the harness discussion does not attribute it to the skill.

## Proposals for discussion

1. **A records-only finding does not reopen the task phase.** A finding with no behaviour impact, not citing a behaviour or verification clause, could be collected and applied in one records commit just before `close`, with one narrow check of that commit, instead of an appended task plus a full audit pass.
2. **An earlier stopping rule for records.** Apply the carry rule from pass 2, or never let a records-only finding cite a records clause as a completion condition.
3. **A records-only amend kind.** A plan edit that changes no decision, contract, acceptance or Done-when clause would re-hash the input without clearing run-level evidence or requiring per-task re-confirmation, or with one lane confirming all tasks at once.
4. **Coherence and carried findings.** Let a lane answer PASS when its only findings on record are carried ones, or have the verdict summarise only the findings it raised in this pass. Then a clean pass reads PASS.
5. **Re-confirmation role clash.** When a re-confirmation lane's role has a finding in a task's `fixed` list, the clash forces a second lane. Option: exempt `fixed` findings from the coherence check for re-confirmation entries, since they are already resolved.
