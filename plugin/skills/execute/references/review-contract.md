# Execute Review Contract

## Reviewer Selection

Choose lanes by the current evidence question. This is neither a fixed reviewer matrix nor a fixed reviewer count. Every implementation or correction round requires at least one independent reviewer; complementary read-only lanes may run concurrently.

## Official Package

Supply the original bounded task, completion condition, repository instructions, relevant current code or diff, current fresh verification, selected rubric, task ID, round, and exact worktree fingerprint.

A new blind reviewer after correction receives no earlier finding, verdict, reviewer identity, correction note, claimed fix, closure result, or desired outcome. Wait for every selected lane, then consolidate the blocking findings before correction.

The package also carries the filing command with the state path written out, `ocs state execute file-report <state.json> <task-id> --role <role>`, with the report as a quoted heredoc (`<<'EOF'`) or `--file <path>`, and says that the lane's final message is the one line it prints. It carries the refusal split too. The filing command and the summary line are for the native lanes: a codex lane cannot write under the run, so its package leaves them out and takes the report as its answer (see [lanes.md](lanes.md)). A refusal about the report's shape or coherence, a missing key included, is fixed in the report and the report is filed again. A refusal that says the worktree changed since the lane read it is not fixed: the lane does not change the fingerprint in any way, neither copying it from `state.json` nor computing it from the tree as it stands now, because it read another tree than the round holds. It makes the refusal its final message, and the lead dispatches the lane again over the current round.

## Response

The lane writes this as a JSON object for `file-report` ([state-schema.md](state-schema.md) has the keys), with the same fields and the same rules; the markdown below is the shape of the content. A reconfirm lane and a final-audit lane return it as text, since neither has a reviewing task to file against.

```markdown
VERDICT: PASS | REVISE | BLOCK
TASK_ID: task-001
ROUND: 1
WORKTREE_FINGERPRINT: <exact supplied fingerprint>

FINDINGS:
- Claim: <falsifiable defect or proof gap>
  Evidence: <precise location, observation, or contradiction>
  Impact: <realistic consequence>
  Required correction: <specific correction or missing proof>
  Severity: critical | important | minor
  Confidence: 1 | 2 | 3 | 4 | 5
  Blocks: <the clause of this task's completion condition it defeats, quoted — or `regression: <what>`, or `instruction: <file>: <quote>` — or None>

UNCERTAINTY:
- <unresolved concern and discriminating evidence, or None>
```

The verdict follows the findings. `PASS` carries none; `REVISE` carries findings that all read `Blocks: None`; `BLOCK` carries at least one that cites something. The state refuses each way those can disagree, so the word is a summary of the findings rather than a second judgement about them. Every verdict binds to the supplied task, round, and fingerprint.

**`Severity` and `Blocks` answer different questions, and only the second decides acceptance.** Severity is how bad the defect is — the role's own calibration, kept. `Blocks` is whether *this task* is done, and it is a citation rather than a weight: quote the clause of the completion condition the finding defeats, verbatim, and the state checks that the clause is there. A `critical` defect outside this task's completion condition does not block this task; it becomes a task of its own. A `minor` one that defeats a clause blocks, because the task is not done.

A clause that names a plan section, such as "the S4 story in <plan> holds", covers that section and every section of the same plan that says it binds every story or task. A defect against such a plan-wide section is cited by quoting the clause that names the section.

**`instruction: <file>: <quote>` blocks on a standing instruction, and it is a citation too.** `<file>` is the repository's `AGENTS.md` or `CLAUDE.md` at any depth or a `.md` file under a `.claude/rules/` directory, at any depth below it, written repository-relative, or `~/.claude/CLAUDE.md` or a `.md` file under `~/.claude/rules/`, written with the leading `~/`. `<quote>` is text from that file; part of a sentence will do: `instruction: AGENTS.md: <part of a sentence from that file>`. When `review` or `reconfirm` records the lane, or `checkpoint` records a finding that was not already in the state, the state checks the quote is there with whitespace and case folded, reading the repository's files in the run's worktree, and refuses a file that is missing on this machine, a user-level one included. A final-audit finding is written into the state by hand, so `checkpoint` is where it is checked; a finding stored before the check, or carried unchanged, is not checked again. A plan, a review brief and the lead's or a worker's prompt are not instruction files, so what a brief asks blocks only once it is written into the task's completion condition, and a plan requirement blocks through the clause that names its section, or, for a section that binds every story or task, any clause that names a section of that plan; until then cite nothing and leave it to the receipt or a task of its own. `regression: <what>` names the behaviour that broke and needs no quote.

**`Confidence` is the furthest step you took the claim:** 1 you said so; 2 you pointed at the line (`file:line`); 3 you walked the failure step by step; 4 you ran it, a script or test against the real code; 5 you reproduced it in the running app. `Evidence` shows that step — the line, the walk, or the command and what it printed — so a reader can check the rung against it. In this response the rung replaces the role's own confidence scale. Like severity it decides nothing: a rung-2 finding that defeats a clause blocks.

`REVISE` accepts. The word means "accept, and disposition each of these", not "revise and review again": a finding fixed in place is checked by the lead reading the diff, with no fresh lane. Its findings are real, carried on the task and into the receipt, and none of them says the task is incomplete. That channel is why a lane never has to inflate a finding to keep it from evaporating — and why a `PASS` that lists findings in prose is a contradiction the state now refuses.

## Correction and Closure

Consolidate the `BLOCK` findings into one correction brief. After correction, require fresh `kein:executor` verification and at least one newly spawned, independent, new blind reviewer. A previous reviewer may run a primed closure check for a subtle or high-risk finding; its positive result cannot approve, unless the run was started with `--primed`: then the reviewer that raised the `BLOCK` may check its own correction and its verdict counts toward acceptance, still bound to the same task, round, and fingerprint as any other verdict, and still required to be independent of the executor. The state binds this to the round that actually opened on a `BLOCK`: round 0 never had one to close, so a primed verdict there never counts, and where the task carries the role(s) that blocked when the round opened, a primed verdict's own role must be one of them — a role that never raised anything here has nothing to close primed. A blocking lane that raised nothing this round still gets a fresh lane. A negative closure check remains blocking evidence and stays hidden from fresh reviewers, primed or not.

A run started with `--max-rounds <n>` corrects each task at most `n` rounds, round 0 through `n - 1`. A `BLOCK` still open once the last of them is reviewed stops that task rather than opening round `n`: the run's own `phase` and `lifecycle` checkpoint `blocked` instead — there is no blocked task status — and the lead reports the open findings. Nothing is accepted by running out of rounds; without the flag, correction is unbounded exactly as it always was.

## What acceptance carries

A task accepts over the findings a `REVISE` lane returned. Each is dispositioned once, at acceptance, and the disposition is one of three:

- **Fix it.** The executor corrects it within its `required_correction`, the task's verification path is re-run on the corrected tree, and the lead reads that diff. No fresh lane: the review that found it already happened, the finding never touched whether the task is done, and the final audit reads the whole change again. The acceptance records it under `fixed`, and it stands at the corrected fingerprint while the verdicts stand at the one they reviewed. A finding that cites the completion condition cannot take this route; that is a correction round.
- **Promote it.** Append a task whose rationale names the finding, and remove the finding from the task. The ledger already accepts an appended task at round zero; this is the existing mechanism, pointed at its intended input.
- **Carry it.** Leave it on the task; it projects into the receipt as `carried_findings`, which is the residual risk the final report names. Carrying costs the least now and the most later, so an `important` or `critical` carried this way must record `carried_because` — the state refuses acceptance without it — and a promotion that did not happen is a written decision rather than a silence. Severity prices the carry; it never gates the acceptance.

Nothing else is a disposition. A finding cannot be answered by deleting it from the list, because the receipt projects the list and a fresh audit reads the receipt.

## Revision Re-confirmation

Each acceptance records the input hash current at the moment it was made. `amend` moves the run's input without touching any acceptance already on the ledger, so an accepted task keeps naming the revision it was accepted under until something re-confirms it against the new one — the input-identity binding stays exactly as strict as it always was; `amend` is still the only way the input moves, and still only with a reason. This applies wherever `amend` lands, not only at resume: mid-task, between tasks, anywhere the run is live.

After an `amend`, dispatch one fresh, independent lane per amendment — not per task — given the amendment and the complete current text of every task accepted under an earlier revision. For each, it judges whether the task still satisfies its completion condition under the amended plan. A task it confirms moves to the amended revision; a task it judges no longer satisfying returns to correcting, the same route a `BLOCK` reopens through. The run cannot complete while any accepted task still names a superseded revision.

The confirming checkpoint: `status` stays `accepted`; the task's `round` and the acceptance's `worktree_fingerprint` and `fixed` stay exactly as they were — nothing about the code or what was fixed moves, only the revision the acceptance stands over. `reviewers` gains exactly one verdict, appended after the ones already there rather than replacing any: `fresh: true`, `independent: true`, the same round, and `worktree_fingerprint` equal to the acceptance's own — the tree as it now stands, not whatever the original lanes read before an earlier `fixed` finding moved the acceptance's own fingerprint past them. Its `reviewer_role` is checked for coherence the same as any other verdict: `PASS` only where none of that role's own findings remain on the task, `REVISE` only where at least one does and none of them cites the completion condition. A finding the acceptance lists under `fixed` no longer counts against this lane, because the tree it reads is the one that fixed it, so the role that wrote a fixed finding may confirm with `PASS` itself, and answers `REVISE` only for a finding it raises now; a verdict from a lane that read the tree before the fix is still held against `fixed`. `input_sha256` moves to the run's current input hash — write `"auto"` and it fills with exactly that, or write the hash itself; any other value is refused, and so is writing the hash it already held.

## Final Audit

Final reviewers receive the complete post-simplification tree, all task completion conditions, repository instructions, final verification, and the exact final fingerprint. Any later mutation invalidates their verdicts.

The audit is a sequence, and the sequence stops. The first pass is a fresh blind read of the whole change. Every later pass receives the previous pass's findings **and what was done with each one**, and answers two questions: are those dispositions sound, and is there a defect of a class no pass has raised yet. Nothing else is asked of it.

It has to stop somewhere, because it does not converge on its own: each correction enlarges the change the next pass reads, so a fresh blind lane keeps finding new claims for as long as lanes keep being dispatched. The stop is a disposition rule rather than a count. From the third pass on, a newly raised finding is **carried** — recorded in the run-level `carried_findings` with its `carried_because`, so the receipt's residual risk names it — unless it cites a task's completion condition, or the run itself introduced it as a regression. Those two are corrected, because a citing finding cannot be carried past acceptance or completion at all, and a regression is this run's own debt rather than something it inherited. The pass that carries answers `REVISE`, and completion accepts it: a final-audit verdict is held to the same coherence as an acceptance, against the run-level list rather than a task's -- `PASS` with none of its role's findings there, `REVISE` with at least one and none that cites. The match is by `reviewer_role`, not by lane, because a finding records only its role; so a later clean pass from a role whose finding an earlier pass carried answers `REVISE`, not `PASS`. That is what lets the sequence stop without a pass relabelling what it found.

The checkpointed `final_audit` holds only verdicts that read the final tree. A fix between passes moves the tree and voids every verdict at the old fingerprint, so checkpoint the run out of `final_audit` into `task` or `regression_verifying`, with its verdicts and its run-level `latest_verification` cleared, as the state requires; re-verify, and give the next pass the new tree. The last checkpoint carries the verdicts of the passes that read the final tree: a role that ran only before the last fix has no verdict there, whether its findings were fixed or carried. Writing every pass at the end, at the final fingerprint, stamps an earlier pass with a tree it never read, and `close` refuses the role whose findings were fixed (`REVISE with no finding of its own`). The state keeps no record of a final-audit finding that was fixed; the next pass's brief and the final report carry it. A pass with a finding that cites goes to correction and is not checkpointed into `final_audit`, which refuses a blocking finding; its other findings go in the run-level `unresolved_findings` of the checkpoint that leaves for correction or, once fixed, in the next pass's brief.

Record each verdict when its pass is first checkpointed, as Response and the role match above give it: a lane that answers `PASS` and lists findings is recorded `REVISE`, and so is a clean `PASS` from a role whose finding is still on the run-level list. Neither is relabelling. Relabelling is changing a verdict's word to one that neither the lane's response nor this rule gives, and no refusal licenses it. When `close` refuses a verdict on coherence, correct it to the word this rule gives, remove it if it is stamped with a tree its lane never read, or dispatch a fresh pass of that role over the final tree, whose verdict replaces the refused one. `--waive-audit` does not answer that refusal: it skips only a missing final-audit phase or verdict, and only in a turn the owner opens with `/kein:cancel --complete`.

A lane's prescription is not applied until the lead re-derives the claim under it. A second lane repeating a claim is not evidence for it; two lanes can be wrong about the same thing, and a prescription applied on the strength of repetition has to be undone by whichever later pass finally checks it.

Ask each pass for its substantive findings first and its convention sweep — comment wording, formatting, house style — as an appendix. The two cost the same to report and nothing like the same to act on, and a defect queued behind a wording breach is a defect found a pass later than it needed to be.
