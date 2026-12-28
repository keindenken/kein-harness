# RALPLAN Review Contract

## Official package

Create a separate package for each lane containing only:

- the original task or prompt-safe task summary;
- the governing requirements and constraints;
- the path of the current canonical plan, which the lane reads itself;
- the current review-content plan hash;
- relevant repository evidence or exact locations;
- the lane rubric and response shape below.

Do not include state history (the package of a primed lane excepted; see Revision and closure). No lane receives another lane's response before returning its own. A fresh reviewer receives no previous finding, verdict, reviewer identity, revision note, change summary, claimed fix, closure result, or expected outcome. A primed lane's package may add the lead's change summary, `round-<n>-briefing.md`, as history; Revision and closure says what it may hold.

A path rather than a copy, because the plan is the largest thing in the package and a copy is paid for again in every lane of every round. The lane reads the file, so the file carries nothing on that list either: the `Status` line is bare while the gate is open (see [plan-gate.md](plan-gate.md)), and the run's account is in state.

The package also carries the filing command with the state path written out, `ocs state ralplan file-report <state.json> --lane <lane key>`, with the report as a quoted heredoc (`<<'EOF'`) or `--file <path>`, and says that the lane's final message is the one line it prints. A report piped from a quoted string is tested by `hooks/lane-guard.py` like any command, and one that names `reopen-lane` or a reports path in its text is refused. It carries the refusal split too. The filing command and the summary line are for the native lanes: a codex lane cannot write under the run, so its package leaves them out and takes the report as its answer (see [lanes.md](lanes.md)). A refusal about the report's shape or coherence, a missing key included, is fixed in the report and the report is filed again. A refusal that says the plan moved since the lane read it is not fixed: the lane does not change the hash in any way, neither copying it from `state.json` nor computing it from the plan file as it stands now, because it reads another text than the run holds. It makes the refusal its final message, and the lead dispatches the lane again.

## Architect lane

Apply the `kein-legacy:architect` role to architecture soundness, boundaries, interfaces, tradeoffs, reversibility, hidden dependencies, implementation readiness, and whether each Evidence Gate discriminates the decision it claims to gate.

## Critic lane

Apply the `kein-legacy:critic` role to requirement coverage, contradictions, missing failure behavior, unsupported assumptions, falsifiability, acceptance and verification adequacy, and whether the supplied gate could genuinely fail.

## Response

The lane writes this as a JSON object for `file-report` ([state-schema.md](state-schema.md) has the keys), with the same fields and the same rules; the markdown below is the shape of the content.

```markdown
VERDICT: PASS | REVISE | BLOCK
PLAN_SHA256: <supplied review-content SHA-256>

FINDINGS:
- Claim: <one falsifiable defect>
  Evidence: <source, contradiction, or missing proof>
  Impact: <what goes wrong if the plan ships as written>
  Required correction: <specific plan correction or missing evidence>
  Blocking: <scope | architecture | acceptance semantics | safety | evidence gate paths, or None>

UNCERTAINTY:
- <unestablished concern and the proof needed, or None>
```

The verdict follows the findings rather than being decided beside them. `PASS` carries none; `REVISE` carries findings that all read `Blocking: None`; `BLOCK` carries at least one that names a ground. Those are the only three shapes, and the state refuses each way they can disagree — a `BLOCK` with nothing blocking behind it, a `PASS` standing over the lane's own finding — so the verdict word is a summary of the findings rather than a second judgement about them.

**`Blocking` is the whole of the severity decision, and it is a claim rather than a weight.** Name the one ground the finding moves, or write `None`. Naming a ground is falsifiable and the lead reads it as such: a finding that concerns a gate is not the same as one that moves an Evidence Gate's bounded paths, and only the second is a ground. Preferences and non-consequential suggestions are not findings at all.

**`REVISE` is for a defect that is real and does not make execution unsafe.** The word means "approve, and answer each of these", not "revise and review again": it reaches approval rather than costing a round, carried in the full finding shape, or corrected in the text after approval and recorded as a fix, which no lane reviews. The lead may instead choose to revise it before approval, which spends a round; that is the lead's choice, never the lane's to ask for. That channel is the reason a lane never has to inflate a finding to keep it from evaporating.

`UNCERTAINTY` is not the middle of that scale and never became it. It holds what the lane could not establish, which is a different thing from a defect it could.

## Deferral

A `BLOCK` is answered by a revision or by a deferral, and a deferral is the lead overruling the ground the lane named — not the finding, and not on any other ground. It is recorded with the finding:

```markdown
- Finding: <the claim>
  Blocking claimed: <the ground the lane named>
  Disposition: DEFERRED
  Why the ground does not hold: <argued against that ground, not against the finding>
  Caught by: <the story, gate, or execution round that surfaces it instead>
```

`Caught by` is what keeps this from being a word: `approve` refuses a deferral without one, so a ground with no honest catcher is answered by a revision, which records it in the pre-mortem as a `Residual` if the risk is accepted, adding the section if the plan has none. The catcher lives on the deferral in the receipt, not in the plan, because an edit to the plan after the lanes read it moves the review hash the approval stands over.

What it is for: a defect the plan cannot settle and execution can, because the evidence does not exist until the code does. What it is not for: a round the lead would rather not run. The distinction is testable at the point of writing — if the required correction is something Planner could do now, deferring it defers work rather than evidence.

## Revision and closure

Consolidate the round's findings into one correction brief for Planner, and ask it for the corrected fact rather than a record of the correction — the revision's two readers are a fresh lane the contract forbids seeing it and an implementer who cannot act on it. After any review-content change, clear every official verdict and send the revised plan to a new blind lane set, a primed lane excepted (below).

A primed closure check, for a subtle, high-risk, partial, or reworded correction, is a new agent of the reviewer's role handed the history below; the earlier agent is never continued. A positive closure check cannot approve or replace a fresh lane. A primed run is different: there a new agent of the role of a lane that filed findings in the previous round, `BLOCK` or `REVISE`, is an official lane of the next round and its verdict counts. Its package is the fresh lane's package for the complete current plan, with the round files `block` wrote added as history — what the plan said and what every lane found — and not as the scope of the review, because its verdict binds to the whole review hash. The package may also carry a change summary the lead wrote: per earlier finding, what was wrong, what changed and where. It is history of the same kind. It says what happened and does not ask the lane to confirm any of it, so the package still asks for a review of the complete current plan, and it is not worded as a list of passages to check or findings to verify, because a summary that scopes the review shrinks the judgement a verdict over the whole hash stands on. Its standard place is `round-<n>-briefing.md` in the run directory, beside the `round-<n>-plan.md` and `round-<n>-findings.json` that `block` writes, with `n` the round whose findings it answers; it is the lead's file, and state neither requires nor validates it. A fresh lane never receives it. It reports findings on the whole plan and files them like any lane; a correction it judges not closed or only reworded is one of those findings, since its report has no other place for a disposition. A lane that filed nothing still gets a fresh lane. A negative closure check remains blocking evidence and stays hidden from fresh reviewers.

The closure check's answer is one disposition per finding it was handed, recorded with `revised --closure`:

```markdown
- Finding: <the claim it answers>
  Disposition: CLOSED | PARTIAL | NOT CLOSED | REWORDED-ONLY
  Evidence: <what in the current text settles it>
```

`REWORDED-ONLY` is why the reader has to be primed. A blind lane can judge whether the current text is right; only a reader holding the text the correction replaced can see that it was restated rather than fixed. The `round-<n>-plan.md` and `round-<n>-findings.json` that `block` writes beside the run are that priming, so a new agent given both can make the check, which is also what makes it available after a resume, and to a vendor lane that cannot be continued at all.
