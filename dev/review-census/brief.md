# Review census: brief for one chunk

This census asks, run after run, whether each review in an `execute` or `ralplan` run did work that nothing else in the run would have done. You record what each review lane in one chunk found and what became of each finding. Code computes every label from your fields afterwards, so record facts per finding and do not summarise a lane.

## Input

`{CHUNK}` holds several runs, each starting `# RUN <skill>/<run id>`. It can be over a megabyte, more than one Read returns, so read it in parts with `offset` and `limit` until the end. Read the whole run before you record any of its lanes, because a finding's fate shows up after the lane. Read nothing else; everything you may use is in this file.

Each event is `--- [timestamp] KIND` followed by its text, cut where marked:

- `INVOKE`: the skill invocation. `OWNER`: the human. `LEAD`: the lead agent's own prose.
- `DISPATCH`: the lead starting a subagent, with its role and the head of its brief.
- `REVIEW Lnnnn`: one hand-back of a Claude reviewer. `[filed report]` is the JSON it filed through `ocs state <skill> file-report`, which holds its verdict and findings. `[final message]` is what it handed back. `[ran …]` lists the commands it ran that were not plain reads.
- `LANE-REVIEW Lnnnn`: a reviewer on another vendor: the report the lead filed for it, or its `ocs ask` answer.
- `LANE`: the command that started a cross-vendor worker. `REPORT`: a non-reviewer worker's hand-back (executor, planner, writer), shortened.
- `STATE` / `STATE-RESULT`: the run's state commands and their output. These record what the lead decided: `review` (which findings were fixed or carried, and `carried_because`), `block`, `revised`, `checkpoint`, `accept`, `approve`, `amend`, `reconfirm`, `complete`.
- `RECORD`: a file the lead wrote whose name marks findings, briefs or lanes. `EDIT`: another file it edited. `SEND`: a message to a worker. `HOOK`, `ORCA`: harness messages.

## Output

Write `{OUT}` with the Write tool: one JSON object per line, one line for each lane id in the chunk, every one of them, none invented, none split into several lines. Then end with a final message of at most 80 words: how many rows you wrote, how many lane ids the chunk holds, and anything that stopped you.

```json
{"lane": "L0123", "skill": "execute", "stage": "task-review", "task": "task-003", "role": "code-reviewer", "vendor": "claude", "verdict": "REVISE", "findings": [{"what": "empty batch drops the journal entry", "severity": "major", "prior": false, "outcome": "fixed", "substance": "behavior", "method": "ran"}], "note": "executor report 14:02 fixes it; next code-reviewer PASS 14:20"}
```

- `skill`: `execute`, `ralplan` or `paralplan`, from the run header. A plan review that sits inside an execute run is still `ralplan` if its lanes review a plan.
- `stage`, for execute:
  - `task-review`: a task's review before that task was ever corrected.
  - `re-review`: a review of a task that had been corrected at least once.
  - `reconfirm`: a re-confirmation after an `amend`.
  - `final-audit`: the whole-change audit.
  - `other`: anything else.
- `stage`, for ralplan and paralplan: `plan-round-<n>`, where n counts the batches of lanes that reviewed a plan version in this run, starting at 1. A lane dispatched again in the same batch, after a refusal, stays in that batch. Use `other` when a lane reviews something other than the plan.
- A batch, in execute, is the set of lanes dispatched for the same task, or for the whole change, in the same review round.
- `task`: the task id the lane reviews, comma-separated if several, or `null`.
- `role`: the reviewer role without the `kein-legacy:` prefix. `vendor`: `claude` for `REVIEW`; `codex`, `antigravity` or `other` for `LANE-REVIEW`.
- `verdict`: one of `PASS`, `REVISE`, `BLOCK`, `APPROVE`, `REJECT` or `none`. A lane that confirms or accepts with nothing to fix (`CONFIRMED`, `accept`, `clean`) is `PASS`. Use `none` when the text is not a review or holds no verdict.
- `findings`: one entry per distinct finding, an empty list for a clean pass. `what` is at most 20 words in your own words. A finding you cannot see because the text is cut is left out; do not write placeholders.
- `note`: at most 25 words naming the events, by kind and time, that settled the outcomes.

## Fields of a finding

- `severity`: the lane's own rating mapped as follows. `critical` or `blocking`, or any finding the lane names in a `blocks` field or as the reason it withholds approval, is `blocking`. `important`, `high`, `major` or `medium` is `major`. `minor` or `low` is `minor`. `note`, `nit`, `info` or `suggestion` is `note`. When the lane gives no rating, use `major` for a defect in behaviour, a contract or the plan's logic, `minor` for a defect that changes no behaviour, and `note` for a suggestion.
- `prior`: `true` when the same issue was already raised before this lane's batch, by a lane of an earlier round or stage, by a worker's own report, or by the lead before dispatching. Lanes of the same batch do not make each other prior. Otherwise `false`.
- `outcome`, what became of it:
  - `fixed`: a later event shows the code or plan changed to address it. That event can be a worker's report naming it, a lead edit, a `review` record marking it fixed, or a later lane confirming the fix.
  - `carried`: recorded as carried, deferred, a known issue or an assumption, instead of fixed.
  - `disputed`: the lead or the owner said it was wrong, out of scope or not worth doing.
  - `dropped`: nothing addresses it, and the task or plan went on regardless.
  - `unclear`: the timeline does not show.

  A `block` that passes a round's reports on to the planner is not by itself an outcome. Look for the revision. When a finding is recorded as carried, it is `carried` even if the recorded reason says it is out of scope; `disputed` is for a finding the lead or owner rejected without recording it as carried.
- `substance`: `behavior` (what the code does when it runs), `test-oracle` (a test or check that would pass a wrong implementation, or one that is missing), `contract` (an interface, schema or state-machine rule), `plan-logic` (a plan step that fails, conflicts or is missing), `scope` (work outside or short of what was asked), `evidence` (a claim of done, or of a measurement, that the record does not support), `process` (the run's own procedure or records), `wording` (prose, names, comments), `other`.
- `method`: `ran` when the lane's own commands produced the finding, such as a test, a script, the CLI or a probe (see its `[ran …]` list). `read` when it came from reading code or documents. `unclear` when the text does not say, as with most cross-vendor lanes.

## How the labels come out

Code assigns each lane the first label that fits, from your fields alone:

1. `caught`: a finding with `prior` false, `outcome` fixed, and severity blocking or major.
2. `minor`: a finding with `prior` false and `outcome` fixed, all of them minor or note.
3. `repeat`: some finding was fixed, and every fixed finding was prior.
4. `carried`: some finding was carried, and none was fixed.
5. `disputed` if every finding was disputed or dropped and at least one was disputed; `dropped` if every finding was dropped.
6. `clean`: no findings and verdict `PASS` or `APPROVE`.
7. `unclear`: anything else.

So record each finding's fields as the timeline shows them, and let `unclear` stand where it does not. Do not decide whether a later stage would have caught the finding anyway; the census reads that from the stage counts.
