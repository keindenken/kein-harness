# Execute Task Ledger Contract

## Executability Gate

Input is executable when:

- the intended outcome and scope are bounded;
- work can be ordered without inventing a material architecture, product, scope, acceptance, or safety decision;
- each task has a completion condition;
- each task has at least one usable verification path.

Formal plan approval is not required. Record the declared plan status when known, but gate on the conditions above.

A factual correction or implementation-detail adjustment that stays within the authorized outcome and scope may change a task's title, verification path, or rationale, with its reason recorded; on a `--review final` run a dispatched task's verification path can only gain entries, and a wrong entry is covered by a skipped record. A task's scope and completion condition are fixed once it is in the ledger, and `checkpoint` refuses a change to either. Append a newly discovered necessary task at the end of the ledger only with its title, scope, rationale, completion condition, and verification path. When the correction or the ruling lands in the plan itself, `amend` the run with the reason; the input moves and the ledger stays, so a completion condition that points at the plan's text follows the correction there. A correction that falsifies a completion condition's own ledgered wording has no route inside the run. Otherwise checkpoint `blocked` with the missing decision and its impact.

## Normalized Task

```json
{
  "id": "task-001",
  "title": "Reject an empty collection size",
  "scope": ["src/math.py", "tests/test_math.py"],
  "completion_condition": "clamp_index raises ValueError when size is zero",
  "verification_path": ["python3 -m unittest tests.test_math.MathTests.test_empty_size_rejected -v"],
  "rationale": "Required by the bounded input contract",
  "status": "pending",
  "round": 0,
  "latest_verification": [],
  "unresolved_findings": [],
  "acceptance": null
}
```

Task statuses are `pending`, `implementing`, `verifying`, `reviewing`, `correcting`, `accepted`, `parked`, and `withdrawn`. Tasks are under way at once only where their scopes do not meet, a directory naming everything under it, and a task does not start ahead of an earlier pending or parked task whose scope meets its own; a scope entry of `.` names the whole tree and meets every other. `dispatch` refuses a collision.

Each open task carries a `scope_fingerprint`, the fingerprint of its scope on the observed tree, filled at every checkpoint and sealed at acceptance. Its verification, verdicts and acceptance bind to that, so a write elsewhere does not unseat its review and a write inside its scope does.

`dispatch`, `submit`, `review`, `park`, `unpark` and `withdraw` move a task between statuses: `dispatch` seals the task's scope before any executor is told to start, so run it first; `submit` records the verification that opens its review, and `review` records the review's verdicts and findings and lands it in `accepted` or `correcting`; `park` sets aside the tasks that wait on a decision while the rest continue, `unpark` returns one to `pending` once the decision is made, and `withdraw` ends a task that will never run, to be re-appended at the end of the ledger if its work is still wanted. When nothing is dispatchable and a task is parked, the run checkpoints `blocked` and names each parked question; a ruling that changes the plan lands through `amend`. Finalization does not start while a task is parked.

`unresolved_findings` is empty at the opening position and, on an accepted task, holds what the task carries: the findings a `REVISE` lane returned that do not cite its completion condition and were not promoted to a task of their own. Their shape is in the review contract, and `review` records them.

## Evidence Gates

Run a load-bearing Evidence Gate before dependent production work. An expected result may select only a branch already authorized by the input. An unexpected result outside every authorized branch blocks the run; it does not authorize a new design or scope.
