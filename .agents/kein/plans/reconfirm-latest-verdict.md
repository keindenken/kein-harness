# A later fresh lane's verdict supersedes its role's earlier ones for coherence

Status: Approved — architect and critic round 3, lead 2026-12-08

report-to: term_44de8340-27c6-4969-a1a2-1de9b59884c6

## Context

Classification: focused fix of a validator defect in an oversight check, medium size, with one approach decision.

Requirement source: `.agents/docs/skills/execute/open.md`, section "`reconfirm` cannot record that an amendment answered a re-confirmation lane's finding — raised 2026-12-08", the second-refusal paragraph and the sentence "coherence should read the latest verdict of each role, so a later fresh lane's `REVISE` with findings supersedes that role's earlier `PASS` and is always recordable. That half only adds oversight and can be done first."

Review history: round 1 blocked plain latest-per-role (a later `PASS` removed the anchor of its role's finding); round 2 blocked a findings freeze that guarded only the acceptance-changing edge, and asked that supersession not depend on list order inside a first acceptance. The lead's round-2 ruling: extend the freeze to every transition where a task is accepted before and after, permitting each legitimate hand-written edit narrowly by name, and fall back to an edge-only freeze with narrowed claims only if a legitimate edit cannot be permitted narrowly. This plan takes the extension; the enumeration is below.

### Verified in the repository

- `plugin/skills/execute/scripts/state.py`, `_validate_task`, accepted-task branch: `original_reviewers` is every reviewer whose `worktree_fingerprint` differs from the acceptance's own; the rest (re-confirmation verdicts, and every first-acceptance verdict when nothing was `fixed`) form the second group. The two calls are `_verdict_coherence(original_reviewers, carried + fixed)` and `_verdict_coherence([r for r in reviewers if r not in original_reviewers], carried)`.
- `_verdict_coherence` checks every verdict in the list it is given against all findings of the verdict's normalized role. It has no notion of order, so an earlier `PASS` of role X is checked against a finding X raised later.
- `reconfirm` appends one verdict per entry at the acceptance's own fingerprint. On `PASS` it leaves `unresolved_findings` alone; on `REVISE` it replaces the role's standing findings with the lane's, keeping the other roles' findings in order and appending the lane's (`if lane_findings:`). The appended `REVISE` is coherent; the role's earlier `PASS` in the same list is what the validator refuses ("returned PASS over its own recorded finding"). This is the live refusal.
- The same defect reaches the first group when the acceptance has `fixed`: an original `PASS` of X read at the pre-fix fingerprint is checked against `carried + fixed`, and a later re-confirmation `REVISE` of X puts X's finding into `carried`.
- `validate_transition`, the `accepted -> accepted` branch, is entered only when `old.get("acceptance") != task.get("acceptance")`, and admits a changed acceptance only as a re-confirmation: same round, fingerprint and `fixed`, exactly one verdict appended after an unchanged prefix, the added verdict fresh, independent, new, reviewed after the latest amendment and at the acceptance's own fingerprint. The reviewers list is therefore append-only after a first acceptance.
- `TASK_TRANSITIONS["accepted"]` is `{"accepted", "correcting"}`. With the acceptance unchanged, nothing in `validate_transition` reads an accepted task's `unresolved_findings` (its only reads are the completion rules), and `_autofill` reads a task's findings only to derive `blocking_roles`. The round-2 critic reproduced the consequence with a real `checkpoint`: task accepted under a code-reviewer `PASS` with an architect finding, a self-loop with the acceptance untouched and `unresolved_findings: []`, exit 0. So on a hand-written self-loop the only thing that keeps a finding on an accepted task is the coherence of its role's verdicts, and a finding whose role has no verdict, or whose role's `REVISE` is also anchored by a `fixed` finding, can be dropped today.
- `validate_transition`'s `previous is None` branch (the initial checkpoint) returns before the per-task loop, so no first-acceptance transition rule runs on a task declared accepted at revision 0. The branch already refuses other forged shapes there (a seal, a withdrawn task, a `reviewing` task without its entry facts, a park from anything but `pending`).
- At a first acceptance with nothing `fixed`, every verdict is at the acceptance's own fingerprint, so the fingerprint alone does not tell a first-acceptance verdict from a re-confirmation one; and `reviewed_at` does not either, since a task first accepted after an amendment has verdicts reviewed after it.
- `review` refuses two lanes of one normalized role (`_check_review_lanes`, `one_per_role=True`), giving the reason that coherence judges a role's verdict against all that role's findings; a hand-written first acceptance is not held to that.
- `review` supersedes findings by role: a role among `ran` (this round's lanes stating `fresh` and `independent`) replaces its earlier non-blocking findings; a role that did not run keeps them.
- Final-audit coherence (`validate_state`, completed branch; `validate_transition`, `_verdict_coherence(previous_audit, ...)`) reads the run-level `final_audit` list, matches by role on purpose (`review-contract.md` "Final Audit"), and is invalidated by any later fingerprint change. The completed receipt's accepted tasks carry no reviewers.
- `check-execute-state` pins the guarded case: `_section_reconfirm` "a PASS over the role's standing finding" (task-002), and `_section_revision_confirmation` "the same role re-confirming PASS while it has an unresolved finding on the task" (fixed fixture; that candidate adds the finding in the same checkpoint). `Refusal` carries every validator error of a candidate, so a pin matching one reason by substring still matches when a second rule also refuses.
- The fixed fixture in `_section_revision_confirmation` (`fixed_repo`, `reviewed_at_prefix`) accepts task-001 with one original verdict, a code-reviewer `REVISE` at `pre_fix_fingerprint`; no role in it has an original `PASS`, and it carries no finding.
- The rule is stated in `plugin/skills/execute/references/review-contract.md` ("Dispositions" bullets and "Revision Re-confirmation"), `plugin/skills/execute/references/state-schema.md` (the `reconfirm --lanes` paragraph and the findings paragraph after it) and `plugin/skills/execute/SKILL.md` (step 7 and the `amend` paragraph). `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` mention `reconfirm` but state neither rule, so they do not move.

### Every hand-written edit to an accepted task's findings, and what the freeze does with it

Searched: `plugin/skills/execute/SKILL.md`, `references/review-contract.md`, `references/state-schema.md`, `references/task-ledger-template.md`, `state.py` (`close`, the completion rules in `validate_transition` and `validate_state`, `_legacy_findings`, `_uncaptioned_carry`, the `review` and `reconfirm` writes), `check-execute-state`, and the execute `open.md`.

1. **Adding or rewording `carried_because`.** `_uncaptioned_carry` makes acceptance and completion require it on an above-minor carried finding; state-schema says a state stuck without one "finishes through `checkpoint`". Legitimate, permitted narrowly as **P1**: a finding may change only in `carried_because`, set to non-empty text (removing it is not permitted).
2. **Promoting a finding to an appended task after acceptance.** review-contract's "Promote it" disposition ("Append a task whose rationale names the finding, and remove the finding from the task") and SKILL.md step 7 ("promoted to an appended task by a hand-written checkpoint"); `review` writes the acceptance itself, so a promotion after it is a self-loop on the accepted task. Legitimate, permitted narrowly as **P2**: a finding may be removed when the same candidate appends a task (an id absent from the predecessor) whose `rationale`, under `_normalized`, contains the removed finding's `claim` under `_normalized`. Coherence still applies, so a role's only finding under its `REVISE` cannot be promoted away, which is what `open.md` already records ("The finding stays on the accepted task as carried").
3. **Correcting a misattributed `reviewer_role`.** The coherence refusal suggests it ("correct the role on the finding"). Not permitted on an accepted task: relabelling a recorded finding to another role is the wash route itself (relabel, then the first role passes). The advice remains usable where it is reached in practice, on the candidate that first accepts the task (`reviewing -> accepted`), which the freeze does not govern.
4. **Legacy-shaped findings** (`_legacy_findings`, no `blocks` field). Already refused on an accepted task by `_validate_task`, which passes `inherited` only for non-accepted tasks, so a lead rewrites them on the accepting checkpoint, not on a self-loop. No permit needed.
5. **Final audit, `close`, `abort`, `blocked`, `interrupted`.** They write run-level findings or receipts, or carry tasks unchanged. `reopen` of an accepted task is `accepted -> correcting`, outside the freeze. No permit needed.
6. **Fixtures in `check-execute-state` that hand-edit an accepted task's findings on a self-loop.** Not surveyed line by line; the Story 2 gate finds them with the full run.

No legitimate edit was found that cannot be permitted narrowly, so the plan takes the extension, not the fallback.

### Non-goals

- Letting a `PASS` clear a finding an amendment answered (the design half of the open item).
- Changing what `reconfirm` writes. Its `REVISE` replacing the role's standing findings is pre-existing, mirrors `review`, and is recorded in the open item; Story 2 codifies exactly that write.
- Final-audit coherence and the completed receipt.
- Any change to which verdicts satisfy "Accepted task requires a fresh independent PASS or REVISE" or "cannot retain a current BLOCK verdict".
- The other first-acceptance rules missing on an initial checkpoint (one fingerprint, scope fingerprint, input hash). Story 1 adds only the one-verdict-per-role rule there, because supersession depends on it.

## Decision

Principles: a `PASS` never clears a standing finding about the tree; the ledger keeps every verdict it recorded; one rule for the command and the hand-written route; the smallest change that makes a true finding recordable.

Decision drivers, in order: (1) no weakening of the oversight check on any route — first acceptance, initial checkpoint, re-confirmation, self-loop, command or hand-written; (2) the hand-written `checkpoint` route held to the same rule with no new field to write; (3) no loosening of the append-only re-confirmation transition.

### Three mechanisms, each closing what the others cannot

- **A later re-confirmation `REVISE` supersedes (Story 1).** A role's verdict is dropped from coherence only when a later entry of the same normalized role is a `REVISE`, `fresh` and `independent`, at the acceptance's own fingerprint. A later `PASS` supersedes nothing, so a role's earlier `REVISE` keeps anchoring its findings. `REVISE` is the only non-`PASS` verdict an accepted task can hold (a `BLOCK` sends it to correcting and clears the acceptance), so a true finding is always recordable below the `--max-rounds` bound; at the bound a re-confirmation `BLOCK` cannot be recorded on any route, which Story 3 names in `open.md`.
- **A first acceptance holds one verdict per role, on both routes that create one (Story 1).** In `validate_transition`'s first-acceptance branch and its `previous is None` branch, an accepted task whose reviewers hold two entries of one normalized role is refused. Fingerprint and `reviewed_at` cannot mark the end of the first-acceptance prefix (Verified above), but with this rule no first acceptance holds two verdicts of a role, and the append-only transition adds one verdict per re-confirmation, so a later same-role verdict is a re-confirmation verdict on every state the validator admits. That makes "superseded only by a re-confirmation `REVISE`" exact without a new field, and a hand-written first acceptance with two lanes of one role is refused in both orders.
- **An accepted task's findings are frozen across every `accepted -> accepted` transition (Story 2).** With the acceptance unchanged, `unresolved_findings` equals the predecessor's except under P1 and P2. With the acceptance changed, it is a re-confirmation, and with R the appended verdict's normalized role: every other role's findings equal the predecessor's in order; R's equal the predecessor's on a `PASS`; on a `REVISE`, R's are a non-empty set. P1 and P2 apply only on the unchanged-acceptance self-loop, so a re-confirmation candidate carries exactly what `reconfirm` writes. No command writes an accepted task's findings outside `reconfirm`, so the command route is unaffected. This closes the two-checkpoint route of round 2 (drop the finding on a self-loop, then re-confirm with a `PASS`) and the pre-existing self-loop drops.

### Options for the supersession itself

**A. Supersede only by a later fresh independent `REVISE` of the role at the acceptance's own fingerprint, plus one verdict per role at first acceptance (chosen).** Benefits: no schema or command change; both routes held identically; append-only transition untouched. Cost: a role that once returned `REVISE` cannot later `PASS` the task while that finding stands — the non-goal, refused today too.

**B. `reconfirm` marks or moves the role's earlier verdicts.** Invalidated by drivers 2 and 3: the append-only rule (`new_reviewers[:len(old_reviewers)] == old_reviewers`) would need loosening, the schema would grow a field the lead writes by hand, and the validator would still have to check the marker is truthful.

**C. "Latest" by `reviewed_at`.** Invalidated: `review` stamps a round's lanes with one `at`; hand-written times are lead-written; a task first accepted after an amendment has verdicts after it, so time cannot mark the first-acceptance prefix.

**D. Any later fresh verdict supersedes.** Invalidated by round 1: a later `PASS` removes its role's finding anchor.

**E. Restrict supersession to a `REVISE` reviewed after the latest amendment, without the one-per-role rule.** Invalidated: a first acceptance made after an amendment has all its verdicts reviewed after it, so a hand-written `[X PASS, X REVISE]` there would still be order-dependent.

### Options for the freeze

**(b) Freeze every `accepted -> accepted` transition, with P1 and P2 (chosen).** Holds the invariant across checkpoints, and each legitimate edit has a named permit.
**(a) Freeze only the acceptance-changing edge.** Rejected because the enumeration found no edit that needs it: every legitimate edit is narrowly permittable. Had it been chosen, the Decision would have had to name the self-loop route as a residual in `open.md`.

### How this relates to the existing supersession of findings

`review` and `reconfirm`'s `REVISE` path supersede findings by normalized role when a later fresh independent lane answers. Verdict supersession uses the same key, narrowed to a re-confirmation `REVISE`: the only later judgement that replaces a role's findings on an accepted task is a `REVISE`, so the only later verdict that replaces a role's earlier verdicts is one. A `PASS` replaces neither.

### What the original accept-time group means afterwards

`carried + fixed` stays the finding set for an original verdict. Once a later re-confirmation `REVISE` of the same role answers, that role's original verdict is no longer a current summary: the later lane read the accepted tree, and its verdict is checked against `carried`. Nothing is lost, because the acceptance's round, fingerprint, `fixed` and existing reviewers are frozen and the original verdict was coherent when recorded. Supersession is computed over the whole list before the fingerprint split. `review-contract.md`'s "a verdict from a lane that read the tree before the fix is still held against `fixed`" gains "unless a later re-confirmation `REVISE` of its role supersedes it".

### Final audit and the completed receipt

Unchanged.

### ADR

- Decision: in `_validate_task`, drop from coherence a verdict followed in `acceptance.reviewers` by a fresh independent `REVISE` of the same normalized role at the acceptance's own fingerprint; refuse two verdicts of one normalized role at a first acceptance and on an initial checkpoint; freeze an accepted task's `unresolved_findings` across every `accepted -> accepted` transition, except that a re-confirmation `REVISE` replaces its own role's with a non-empty set, and on an unchanged acceptance a finding may gain or reword `carried_because` (P1) or be removed by promotion to a task appended in the same candidate whose rationale contains its claim (P2). Keep every verdict in the ledger.
- Drivers: no weakening on any route; one rule for both routes; no loosening of the append-only transition.
- Alternatives considered: B, C, D, E for supersession; the edge-only freeze (a).
- Why chosen: the three rules together make "a later re-confirmation `REVISE` supersedes" exact, keep every `REVISE` that anchors a finding anchoring it, make a true `REVISE` or `BLOCK` recordable below the `--max-rounds` bound (not at it; Story 3 names that case in `open.md`), and let an accepted task's findings change only through `reconfirm`'s write or a named disposition.
- Consequences: a role's earlier verdicts become history once it answers `REVISE` again; a hand-written first acceptance with two lanes of one role is refused, as `review` already refuses it; a hand-written checkpoint can no longer drop, rewrite or relabel a finding on an accepted task except by P1 or P2; review-contract, state-schema and SKILL.md state these rules.
- Follow-ups: the design half of the open item stays open; the other first-acceptance rules missing on an initial checkpoint are named in Open Questions.

## Stories

### Story 1 — A later re-confirmation `REVISE` supersedes its role's earlier verdicts

Purpose: make the live refusal impossible while every existing refusal holds, with supersession that cannot depend on order inside a first acceptance.

Location: `plugin/skills/execute/scripts/state.py` — the accepted-task branch of `_validate_task` (the two `_verdict_coherence` calls and the comment above them), `validate_transition`'s first-acceptance branch (next to "acceptance reviewers must all have read one fingerprint at a first acceptance") and its `previous is None` branch, and the `reconfirm` docstring; `dev/libexec/check-execute-state` sections `reconfirm`, `revision-confirmation`, and `initial-checkpoint-seal-bypass` (or a sibling initial-checkpoint section).

Required behavior:
- A helper selects, by position, the reviewers not followed later in `acceptance.reviewers` by an entry with the same normalized role, `verdict == "REVISE"`, `fresh is True`, `independent is True` and `worktree_fingerprint` equal to the acceptance's own. It runs over the whole list before the fingerprint split. Selection is by index, not equality.
- Both existing calls run over that selection intersected with their group; the finding sets do not change. Superseded verdicts stay in the list and still pass `_validate_verdict`; the "fresh independent PASS or REVISE" and "current BLOCK" checks read the whole list.
- In `validate_transition`, on a first acceptance (`old_status != "accepted"`) and for every accepted task on an initial checkpoint, two reviewers with equal `_normalize_role(reviewer_role)` are refused, for example `"{task_id} acceptance reviewers must hold one verdict per role at a first acceptance; {role} has {n}"`. It is a transition rule, so a saved state is never wedged; `review` already refuses this shape before writing.
- The `reconfirm` docstring and the comment above the calls say: a re-confirmation `REVISE` supersedes the role's earlier verdicts, a `PASS` supersedes nothing, and a `PASS` over the role's standing finding is still refused.
- The `_verdict_coherence` refusal text does not change, so the hints matching "returned PASS over its own recorded finding" keep matching.

Acceptance criteria, as checks:
- `reconfirm`, live reproduction: after task-001 is confirmed by an architect `PASS` (already in the fixture), a second `amend`, then `reconfirm` with an architect `REVISE` carrying one non-blocking finding exits 0, and:
  ```python
  t = by_id(current(), "task-001")
  assert t["status"] == "accepted"
  assert [r["verdict"] for r in t["acceptance"]["reviewers"]] == ["PASS", "PASS", "REVISE"]   # history kept
  assert [f["reviewer_role"] for f in t["unresolved_findings"]] == ["architect"]
  ```
- `reconfirm`, the first-acceptance role: a task whose first acceptance holds a `code-reviewer` `PASS` takes a `reconfirm` `code-reviewer` `REVISE` with one non-blocking finding and stays accepted with that finding carried.
- `reconfirm`, `BLOCK` from a role that passed before: a task whose acceptance holds an architect `PASS` takes a `reconfirm` architect `BLOCK` with a blocking finding and moves to `correcting` at round r+1 with that finding. Each `reconfirm` needs an `amend` since the task's last confirmation; if `amend` refuses at a point in the section (for example after task-003 is `correcting`), reorder the cases rather than change the design.
- `reconfirm`, a `PASS` after the role's own `REVISE`: on task-002, after its architect `REVISE` "a new claim", another `amend`, then an architect `PASS` with no findings is refused with "a lane that saw it must answer REVISE", state unchanged.
- `reconfirm`, existing pins: "a PASS over the role's standing finding" and every other `refused(...)` case pass with their current reason strings.
- `revision-confirmation`, hand-written route: a `_confirm_task(..., role=<role with an earlier PASS>, word="REVISE")` candidate that also replaces that role's findings with one non-blocking finding is accepted.
- `revision-confirmation`, the original group (Pre-mortem S3), on a second fixed-acceptance fixture in the same section, built as the fixed fixture is (its own `_seeded_repo`, `_start_lane`, dispatch, verify and review, `pre_fix_fingerprint` read from the observed tree, a `reviewed_at_prefix`-style helper, then the file edit). The existing fixed fixture is not edited. Its first acceptance:
  ```python
  "reviewers": [reviewed_at_prefix("REVISE"),                                   # code-reviewer, wrote the fixed finding
                dict(reviewed_at_prefix("PASS"), reviewer_role="architect")],   # original PASS at the pre-fix fingerprint
  "fixed": [fixed_finding],
  "unresolved_findings": [carried_cr_finding]                                   # a non-blocking code-reviewer finding, used by Story 2's pin
  ```
  After an `amend`, a hand-written `_confirm_task("task-001", role="architect", word="REVISE")` candidate that also sets one non-blocking architect finding is accepted. Expected RED before the `state.py` edit: "architect returned PASS over its own recorded finding" from the `carried + fixed` call.
- `revision-confirmation`, existing pin: "the same role re-confirming PASS while it has an unresolved finding on the task" is still refused with "returned PASS over its own recorded finding" (Story 2 adds the freeze message to the same refusal; if the substring stops matching, restructure the pin so the finding stands before the `PASS`, never weaken its reason).
- One verdict per role, both orders, at a first acceptance: in a `reviewing` task, hand-written accepting candidates with reviewers `[X PASS, X REVISE]` plus one non-blocking X finding, and `[X REVISE, X PASS]` plus the same finding, are each refused with the one-verdict-per-role message; `[kein:code-reviewer …, code-reviewer …]` is refused the same way; `critic@claude` plus `critic@codex` is still accepted.
- One verdict per role on an initial checkpoint: an initial checkpoint declaring a task accepted with `[X PASS, X REVISE]` and an X finding is refused with the same message.

Verification: `dev/kein-dev check-execute-state --only reconfirm,revision-confirmation,initial-checkpoint-seal-bypass` (plus whichever section holds the new initial-checkpoint case) exits 0. RED: run the new checks before editing `state.py`; the live reproduction, the first-acceptance-role case and the original-group case fail with "returned PASS over its own recorded finding", and the `[X PASS, X REVISE]` cases are refused today for that reason too, so their RED is against the one-per-role message string. If any existing pin fails after the edit, fix the helper, not the pin.

**Gate — no fixture relies on two verdicts of one role at a first acceptance.**

- Claim: no `check-execute-state` fixture, eval case under `dev/eval/cases/`, or `dev/libexec/check-fsd-*` check that drives execute's `state.py` writes a first acceptance or initial checkpoint with two verdicts of one normalized role.
- Evidence method: the full `dev/kein-dev check-execute-state` after the rule lands, and `grep -rln "state.py\|ocs state execute" dev/libexec dev/eval/cases` to find the other drivers, then run those.
- Alternate path: a fixture that has duplicates incidentally is changed to one verdict per role, named in the commit message.
- Unexpected result: a fixture or doc asserting duplicates are allowed at a first acceptance: stop, report, and do not land Story 1's one-per-role rule or its supersession.

### Story 2 — An accepted task's findings are frozen except by named dispositions

Purpose: hold the invariant across checkpoints, so neither a single candidate nor a pair of them can drop, rewrite or relabel a finding on an accepted task.

Depends on: Story 1.

Location: `plugin/skills/execute/scripts/state.py`, `validate_transition`'s per-task loop, a new clause for `old_status == "accepted" and new_status == "accepted"` covering both the unchanged and the changed acceptance (the changed case inside the existing re-confirmation `else:`); `dev/libexec/check-execute-state`, `reconfirm` and `revision-confirmation` sections.

Required behavior, with `by_role(findings, pred)` the order-preserving sublist of dict findings whose normalized role satisfies `pred`:
```python
# acceptance changed (a re-confirmation; R = normalized role of new_reviewers[-1])
by_role(new, lambda r: r != R) == by_role(old, lambda r: r != R)
if added == "PASS":   by_role(new, lambda r: r == R) == by_role(old, lambda r: r == R)
if added == "REVISE": by_role(new, lambda r: r == R) != []
# acceptance unchanged
# new is old, in order, after
#   P1: any finding replaced by a copy that differs only in carried_because, set to non-empty text, and
#   P2: any finding removed whose _normalized(claim) is a substring of _normalized(rationale) of a task
#       whose id is in the candidate and not in the predecessor
```
- One refusal per broken clause, naming the task and role, e.g. `"{task_id} is accepted, and its findings change only by a re-confirmation REVISE of their role, a carried_because, or promotion to a task appended in the same checkpoint"`, and for the re-confirmation clauses `"{task_id} re-confirmation can change only the findings of the role it appends: {role}'s changed"` and `"{task_id} re-confirmation PASS cannot change {role}'s findings; a lane that has findings answers REVISE"`.
- `accepted -> correcting` is not covered; a correction is where findings move.

Acceptance criteria, as checks:
- Round-1 scenario, one candidate: on task-002 after its architect `REVISE` "a new claim", an `amend`, then a hand-written candidate appending a fresh independent architect `PASS` and removing that finding is refused with "returned REVISE with no finding of its own" (Story 1) and the re-confirmation freeze message.
- Round-2 scenario, two candidates, the critic's RED: a task accepted under a code-reviewer `PASS` with a non-blocking architect finding (no architect verdict); a self-loop checkpoint with the acceptance unchanged and `unresolved_findings: []` is refused with the self-loop freeze message. RED: exit 0 today and after Story 1 alone.
- Round-2 scenario, fixed-anchored: on the second fixed fixture, a self-loop that removes `carried_cr_finding` with the acceptance unchanged is refused. RED: accepted today, because the code-reviewer `REVISE` stays coherent against `fixed`.
- Round-2 scenario, rewrite: a self-loop that changes a finding's `reviewer_role`, or its `claim`, is refused.
- P1: a self-loop that adds `carried_because` to a minor finding, and one that rewords an existing `carried_because`, are accepted; one that removes `carried_because` is refused.
- P2: a self-loop that removes the architect finding and appends a pending task whose `rationale` contains its claim is accepted; the same removal with an appended task whose rationale does not contain the claim is refused; the same removal with no appended task is the critic's RED case above.
- The command route: every `reconfirm` case in the section, refusals and acceptances, passes unchanged, and `review`, `amend`, `close` cases elsewhere pass in the full run.

Verification: `dev/kein-dev check-execute-state --only reconfirm,revision-confirmation` exits 0; the two round-2 RED cases are observed exiting 0 before the rule is added.

**Gate — no existing fixture edits an accepted task's findings outside P1 and P2.**

- Claim: no `check-execute-state` section (or other driver found by Story 1's gate) writes a self-loop or re-confirmation on an accepted task that changes its findings other than by `reconfirm`'s write, P1 or P2.
- Evidence method: the full `dev/kein-dev check-execute-state` and the other drivers, after the rule lands; each new failure is read for which edit it makes.
- Alternate path: a fixture that edits findings incidentally (to set up a later case) is restructured to set them before acceptance, named in the commit message.
- Unexpected result: a fixture or doc expressing a legitimate edit outside the enumeration that cannot be permitted as narrowly as P1 and P2: stop, and take the ruling's fallback — keep the freeze on the acceptance-changing edge only, narrow the Decision, ADR and Pre-mortem S2 to that edge, and add an `open.md` entry naming the self-loop route as a residual; report which edit forced it.

### Story 3 — Docs and the open items

Depends on: Stories 1 and 2.

Locations and required content (one line per sentence, no hard wraps):
- `plugin/skills/execute/references/review-contract.md`, "Revision Re-confirmation", confirming-checkpoint paragraph: a later fresh independent `REVISE` of a role supersedes that role's earlier verdicts for coherence, which stay on record, so a lane that finds something answers `REVISE` even if its role passed before, and its `BLOCK` is recordable below the `--max-rounds` bound; a `PASS` supersedes nothing, so a `PASS` over a standing finding of its role is still refused, because a re-confirmation lane fixes nothing; the confirming checkpoint changes no other role's findings and changes its own role's only by a `REVISE`'s findings replacing them; the "held against `fixed`" sentence gains the supersession exception.
- Same file, the dispositions: after acceptance, an accepted task's findings change only by a re-confirmation `REVISE`, by adding or rewording `carried_because`, or by promotion; "Promote it" says the appended task is added in the same checkpoint that removes the finding and its rationale quotes the finding's claim.
- `plugin/skills/execute/references/state-schema.md`: in the `reconfirm --lanes` paragraph, that a `REVISE` supersedes its role's earlier verdicts, which stay in `reviewers`; in the findings paragraph, that a first acceptance holds one verdict per role, and that on an accepted task a hand-written checkpoint may only add or reword `carried_because` or promote a finding to a task appended in the same checkpoint whose rationale quotes its claim.
- `plugin/skills/execute/SKILL.md`: in the `amend` paragraph, one sentence that a `REVISE` is recordable whatever the role answered before, and a `BLOCK` too below the `--max-rounds` bound, and a `PASS` over the role's standing finding is not; in step 7, that a promotion's appended task quotes the finding's claim in its rationale.
- `.agents/docs/skills/execute/open.md`, the 2026-12-08 entry: the second-refusal paragraph and the "Whichever is chosen..." sentence are replaced by a pointer to the closed half (commit hash); the remaining text is the design half, noting that a role that answered `REVISE` cannot later `PASS` while that finding stands; its **Reopen when** becomes the design half's trigger, no longer "now". The promotion entry ("Promotion to an appended task after a review is hand-written...") gains one sentence stating P2. A new entry names a re-confirmation `BLOCK` at the `--max-rounds` bound as unrecordable: `reconfirm`'s `BLOCK` path always writes `accepted -> correcting` at round r+1, which the validator refuses at the bound, and an accepted task can hold neither a `BLOCK` verdict nor a blocking finding, so the lead can only abort or record something false; **Reopen when** a lead meets a re-confirmation `BLOCK` at the bound, or `reconfirm` gains a blocked route like `review`'s.
- `.agents/docs/skills/execute/closed.md`: a new dated entry for the defect half, with the commit, the three rules, the pins, and what stayed open.

Acceptance criteria: the plugin docs no longer say or imply that every verdict on a task is held to coherence; none says a `PASS` may clear or change a standing finding; the findings freeze and its two permits are stated where dispositions are; no doc claims a re-confirmation `BLOCK` is recordable at the `--max-rounds` bound, and `open.md` holds the entry naming that case; `docs/en` and `docs/ko` are untouched.

Verification: `grep -n "supersedes" plugin/skills/execute/references/review-contract.md plugin/skills/execute/references/state-schema.md plugin/skills/execute/SKILL.md` finds the new sentence in each; `grep -n "appended in the same checkpoint" plugin/skills/execute/references/review-contract.md plugin/skills/execute/references/state-schema.md` finds the P2 statement; the open.md entry no longer reads "**Reopen when** now".

### Final verification

- `dev/kein-dev check-execute-state` (full, once) exits 0, and the other drivers found by the Story 1 gate pass.
- `claude plugin validate plugin` passes (no `--strict`).
- `git diff --stat <base>..HEAD`, with `<base>` the commit the task started from, touches only `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, the three execute docs, `open.md` and `closed.md`.
- Mutation RED only for a case a review marks BLOCK, via `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/check-execute-state --only <section>`.

## Pre-mortem

- **S1: A `PASS` hides a `REVISE`, or a first acceptance is order-dependent.** A candidate holds X `REVISE` whose finding was dropped plus a later X `PASS`, or a first acceptance holds `[X PASS, X REVISE]` and is accepted where `[X REVISE, X PASS]` is not. Caught by: Story 1's both-orders and initial-checkpoint pins and Story 2's round-1 pin · Prevented by: supersession only by a later re-confirmation `REVISE`, and the one-verdict-per-role rule on both routes that create a first acceptance · Acts on: reads `acceptance.reviewers` positions and each entry's normalized `reviewer_role`, `verdict`, `fresh`, `independent`, `worktree_fingerprint`; at transitions, counts normalized roles in the reviewers of each task newly accepted or accepted on an initial checkpoint, and appends a refusal · Residual: a saved state that already holds two verdicts of a role from before this change is not re-checked; none can hold an incoherent pair, because before this change coherence read both.
- **S2: A hand-written checkpoint drops, rewrites or relabels a finding on an accepted task.** In one candidate or split across a self-loop and a re-confirmation. Caught by: Story 2's round-1, round-2 (no-verdict role, fixed-anchored, rewrite) and P1/P2 pins · Prevented by: the findings freeze over every `accepted -> accepted` transition · Acts on: compares the predecessor's and candidate's `unresolved_findings` of each task accepted in both, by role against `new_reviewers[-1]`'s role when the acceptance changed, and against P1 and P2 (which read the candidate's tasks absent from the predecessor and their `rationale`) when it did not · Residual: a `REVISE` lane still replaces its own role's findings with any non-empty set, and a promoted finding's appended task can later be withdrawn with a recorded reason; both are named dispositions, pre-existing, and out of scope.
- **S3: The original group still refuses.** Supersession is computed inside each fingerprint group. Caught by: Story 1's original-group case on the second fixed fixture · Prevented by: computing supersession over the whole list before the split · Acts on: `acceptance.reviewers` positions across both groups · Residual: None.
- **S4: Order is read from the clock.** Caught by: the Story 1 review against Decision C only; fixture times rise with list order · Prevented by: Decision C and the helper reading positions, made exact by the one-verdict-per-role rule · Acts on: list index of `acceptance.reviewers` · Residual: a time-ordered helper would pass every check; accepted because the re-confirmation transition refuses a verdict reviewed before the latest amendment, keeping time and list order aligned on every route that appends.
- **S5: The freeze refuses an edit a live run needs, and wedges it.** A lead needs to change an accepted task's findings in a way neither P1 nor P2 covers. Caught by: Story 2's gate (full run and other drivers) · Prevented by: P1 and P2, from the enumeration of every hand-written edit the docs and code describe · Acts on: the same comparison as S2; a refused candidate leaves the saved state unchanged, so the run is not wedged, only that edit is refused · Residual: relabelling a misattributed `reviewer_role` on an already-accepted task is refused on purpose (it is the wash route); the coherence message's advice to relabel still applies on the accepting candidate.

## Open Questions

- The initial checkpoint still skips the other first-acceptance rules (one fingerprint, scope fingerprint, input hash). Story 1 adds only the one it depends on. Whether to refuse an accepted task on an initial checkpoint outright, as that branch already refuses a withdrawn one, is a separate change; if wanted, it belongs in `.agents/docs/skills/execute/open.md` as its own entry.
- P2 matches by the finding's `claim` contained in the appended task's `rationale`, after `_normalized`. If the owner prefers a structural link (a field on the appended task naming the finding), that is a schema change and out of this plan; the substring match is the narrow permit the current docs already describe ("rationale names the finding").
- Whether `_verdict_coherence` itself should take the supersession or the accepted-task branch should select before calling. The plan selects in the branch, because the final-audit callers must keep role-not-lane matching.
