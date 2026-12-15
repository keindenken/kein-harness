# The ralplan, execute and fsd bodies after the body cleanup: what was measured

Plan: `.agents/kein/plans/261215-skill-body-cleanup.md`, task C6. Run start commit `7f2626c`; the after arm is HEAD at `fdc49d9`, which holds every task of the plan except C6's own docs and note edits (C1, C7, C5, C2, C3 and C4).

## Body size

Words in `plugin/skills/<skill>/SKILL.md`, by `wc -w`:

| Body | at 7f2626c | at the end of C4 | plan target |
| --- | --- | --- | --- |
| ralplan | 2263 | 1447 | about 1100 |
| execute | 2307 | 1431 | about 1200 |
| fsd | 1116 | 994 | about 900 |

None of the three reached its target. What every run walks (the workflow steps, the ask-nothing and never-continue rules, the commit and exit-status rule) stayed in the bodies on purpose, and the reviewers of C2 and C3 named what could still leave, mostly step 7's refusal-recovery sentences and step 8's park and withdraw detail in execute, without blocking on the number.

## Eval

`dev/kein-dev eval --case <name> --variant before=7f2626c --variant after=HEAD`, three replicates per arm, run on 2026-12-16.

- `plan-evidence-gate` (`../eval/261216-072022-case-plan-evidence-gate`): the one assertion that ran, `plan-file-written`, passed in both arms at 3/3; ten assertions, including `routed-to-a-skill`, were produced by neither arm (0/3 and 0/3). The eval's own verdict is "no assertion discriminated".
- `plan-no-unknown` (`../eval/261216-072337-case-plan-no-unknown`): three assertions came out unreliable (`no-evidence-gate`, `plan-file-written`, `vocabulary-status-metadata`, each 2/3 after against 1/3 before) and two were produced by neither arm. Same verdict: no assertion discriminated. One after-arm run read outside its directories, as the harness logged.

Read this as no measurement, not as no regression. Both cases target the `plan` skill, with the kein plugin at `7f2626c` in one arm and at HEAD in the other, and the change touched the ralplan, execute and fsd bodies and none of `plugin/skills/plan/`; with `routed-to-a-skill` at 0/3 in both arms, the arms may not have reached the skill at all. They would not detect a change in what a ralplan lead does.

## What is not covered

- An execute eval case does exist, `code-fix-tally-execute`, with the executor-entry siblings `code-fix-tally-executor`, `code-fix-tally-executor-order` and `code-blocked-rates-executor`. The plan C6 was written believing there was none, and this run did not run them: a replicate of `code-fix-tally-execute` is allowed 200 lead turns and 3300 s, and its scored contrast is the executor's test integrity, so only `reached-execute` and `dispatched-executor` bear on the body. Nothing here claims coverage of the execute body. Running it with `--variant before=7f2626c --variant after=<the commit that lands this change>` is the open measurement, recorded in `.agents/docs/skills/execute/open.md`.
- No eval case exercises the ralplan or fsd body either.
- The check the plan asked for, reading one real ralplan run and one real execute run made after the change against the plan's "Rules that stay in the body" list, was not done: both bodies changed inside the run that made the change, so no later run exists. The bodies were instead compared against their old text rule by rule by the independent reviewer of each task, and the final audit reads the whole change. The first real runs after this lands are the check, and they are worth reading against that list.
