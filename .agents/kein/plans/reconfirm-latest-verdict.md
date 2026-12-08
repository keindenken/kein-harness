# A later fresh lane's verdict supersedes its role's earlier ones for coherence

Status: Draft — executable as written; one non-blocking question (the first-acceptance one-verdict-per-role rule in Story 2) is for the owner to veto, and the plan names the fallback if vetoed.

## Context

Classification: focused fix of a validator defect in an oversight check, medium size, with one approach decision.

Requirement source: `.agents/docs/skills/execute/open.md`, section "`reconfirm` cannot record that an amendment answered a re-confirmation lane's finding — raised 2026-12-08", the second-refusal paragraph and the sentence "coherence should read the latest verdict of each role, so a later fresh lane's `REVISE` with findings supersedes that role's earlier `PASS` and is always recordable. That half only adds oversight and can be done first."

### Verified in the repository

- `plugin/skills/execute/scripts/state.py`, `_validate_task`, accepted-task branch: `original_reviewers` is every reviewer whose `worktree_fingerprint` differs from the acceptance's own; the rest (re-confirmation verdicts, and every first-acceptance verdict when nothing was `fixed`) form the second group. The two calls are `_verdict_coherence(original_reviewers, carried + fixed)` and `_verdict_coherence([r for r in reviewers if r not in original_reviewers], carried)`.
- `_verdict_coherence` checks every verdict in the list it is given against all findings of the verdict's normalized role. It has no notion of order, so an earlier `PASS` of role X is checked against a finding X raised later.
- `reconfirm` appends one verdict per entry at the acceptance's own fingerprint and, for a `REVISE`, replaces the role's standing findings with the lane's (`if lane_findings:`). The appended `REVISE` is coherent; the role's earlier `PASS` in the same list is what the validator refuses ("returned PASS over its own recorded finding"). This is the live refusal.
- The same defect reaches the first group when the acceptance has `fixed`: an original `PASS` of X read at the pre-fix fingerprint is checked against `carried + fixed`, and a later re-confirmation `REVISE` of X puts X's finding into `carried`.
- `validate_transition`, the `accepted -> accepted` branch, admits a changed acceptance only as a re-confirmation: same round, fingerprint and `fixed`, `len(new_reviewers) == len(old_reviewers) + 1` and `new_reviewers[:len(old_reviewers)] == old_reviewers`, the added verdict fresh, independent, new, reviewed after the latest amendment and at the acceptance's own fingerprint. The reviewers list is therefore append-only after a first acceptance, and its order is the order verdicts were recorded.
- The same function's first-acceptance branch already holds every first-acceptance reviewer to one fingerprint ("acceptance reviewers must all have read one fingerprint at a first acceptance").
- `review` refuses two lanes of one normalized role (`_check_review_lanes`, `one_per_role=True`), and its docstring gives the reason: "the coherence check judges a role's verdict against all of that role's findings". A hand-written first-acceptance `checkpoint` is not held to that today.
- `review` supersedes findings by role: a role among `ran` (this round's lanes stating `fresh` and `independent`) replaces its earlier non-blocking findings; a role that did not run keeps them. `reconfirm`'s `REVISE` path does the same for its one role.
- Final-audit coherence (`validate_state`, completed branch, `_verdict_coherence(final_audit, payload.get("carried_findings"))`; `validate_transition`, `_verdict_coherence(previous_audit, previous.get("unresolved_findings", []))`) reads the run-level `final_audit` list, not a task's acceptance. `review-contract.md` "Final Audit" deliberately matches by role, not lane ("a later clean pass from a role whose finding an earlier pass carried answers `REVISE`, not `PASS`"), and final-audit verdicts are invalidated by any later mutation of the fingerprint, so that list holds one pass's verdicts.
- The completed receipt's accepted tasks (`ACCEPTED_TASK_FIELDS` plus `fixed_findings`, `lead_citations`) carry no reviewers, so no receipt-side coherence reads acceptance verdicts.
- `check-execute-state` pins the guarded case: `_section_reconfirm` "a PASS over the role's standing finding" (task-002, architect standing finding, architect `PASS`), and `_section_revision_confirmation` "the same role re-confirming PASS while it has an unresolved finding on the task" (fixed fixture). Sections are registered as `reconfirm` and `revision-confirmation`.
- The rule is stated in `plugin/skills/execute/references/review-contract.md` ("Revision Re-confirmation", the confirming-checkpoint paragraph), `plugin/skills/execute/references/state-schema.md` (the `reconfirm --lanes` paragraph) and `plugin/skills/execute/SKILL.md` (the `amend` paragraph). `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` mention `reconfirm` but do not state the coherence rule, so they do not move.

### Non-goals

- Letting a `PASS` clear a finding an amendment answered (the design half of the open item: stamping findings with the `input_sha256` their lane read, or a disposition naming the amendment). After this change a later `PASS` of a role over that role's standing finding is still refused, exactly as today.
- Changing `reconfirm`'s existing replacement of a role's standing findings by a `REVISE` lane's findings. That is pre-existing, mirrors `review`'s per-role supersession, and is recorded in the open item; this plan does not widen or narrow it.
- Final-audit coherence and the completed receipt. Both stay as they are (see Decision).
- Any change to which verdicts satisfy "Accepted task requires a fresh independent PASS or REVISE" or "cannot retain a current BLOCK verdict"; both keep reading the whole list.

## Decision

Principles: a `PASS` never clears a standing finding about the tree; the ledger keeps every verdict it recorded; one rule for the command and the hand-written route; the smallest change that makes a true finding recordable.

Decision drivers, in order: (1) no weakening of the oversight check, at first acceptance or at re-confirmation; (2) the hand-written `checkpoint` route held to the same rule with no new field to write; (3) no loosening of the append-only re-confirmation transition.

### Options

**A. The validator reads only each role's latest verdict for coherence (chosen).**
In the accepted-task branch, a verdict is left out of both `_verdict_coherence` calls when a later entry of `acceptance.reviewers` has the same normalized role and is `fresh: true` and `independent: true`. Every verdict stays in the list and is still shape-checked by `_validate_verdict`. The two groups keep their finding sets: a non-superseded original verdict is checked against `carried + fixed`, a non-superseded verdict at the acceptance's fingerprint against `carried`.
Benefits: no schema or command change; `reconfirm` and a hand-written candidate are held identically because the rule lives where both are validated; the append-only transition rule is untouched and is exactly what makes list order meaningful.
Cost: on its own it would also let a first acceptance carrying two verdicts of one role hide the earlier one (lane X1 `REVISE` whose finding the lead dropped, then X2 `PASS`), which today is refused. Story 2 closes that.

**B. `reconfirm` marks or moves the role's earlier verdicts when it writes.**
For example a `superseded: true` field on the earlier verdicts, or moving them to an `acceptance.superseded` list, with the validator skipping marked entries.
Invalidated by drivers 2 and 3: the transition rule requires `new_reviewers[:len(old_reviewers)] == old_reviewers`, so marking an earlier entry needs that rule loosened to "equal except for this marker", which is a new place for a hand-written candidate to edit history; `VERDICT_FIELDS` or `ACCEPTANCE_OPTIONAL` grows, the schema and SKILL.md must teach the lead to write the marker by hand, and the validator would still have to check the marker is truthful (that a later fresh lane of the role exists), which is option A's computation anyway.

**C. "Latest" by `reviewed_at` instead of list order.**
Invalidated: `review` stamps every lane of a round with one `at`, so ties are normal; `reviewed_at` on the hand-written route is lead-written; and the re-confirmation transition already uses `reviewed_at` for its own meaning (refusing a verdict older than the amendment). List order is fixed by the validator itself through the append-only rule, so it is the record order no one can rewrite.

### How this relates to the existing supersession of findings

`review` (docstring: "a later fresh independent judgement of a role supersedes that role's earlier findings, and a role that did not run again keeps them") and `reconfirm`'s `REVISE` path supersede findings by normalized role. Option A supersedes verdicts by the same key and the same condition (a later lane of the role that is fresh and independent), so a role's latest verdict and its standing findings come from the same judgement. The asymmetry that keeps the invariant: a `PASS` supersedes the role's earlier verdicts but not its findings, so a latest `PASS` over a standing finding of its role is still incoherent and still refused.

### What the original accept-time group means afterwards

`carried + fixed` stays the finding set for an original verdict, because a lane that read the tree before the fix is still the summary of the fixed finding too. Once a later fresh lane of the same role answers, that role's original verdict is no longer a current summary of anything: the later lane read the accepted tree and its verdict is checked against `carried`. Nothing is lost by dropping the original from the check, because the acceptance's round, fingerprint, `fixed` and existing reviewers are frozen by the transition rule and the original verdict was coherent when it was recorded. `review-contract.md`'s sentence "a verdict from a lane that read the tree before the fix is still held against `fixed`" gains "unless a later fresh independent verdict of its role supersedes it".

### Final audit and the completed receipt

Unchanged. The final-audit list is one pass, bound to the final fingerprint, and its role-not-lane matching is a deliberate stopping rule; applying latest-per-role there would change that rule, which is outside this defect. The receipt carries no acceptance verdicts.

### ADR

- Decision: supersede verdicts for coherence in the validator, by list order, keyed by normalized role, superseding verdict fresh and independent; keep every verdict in the ledger; add a first-acceptance rule of one verdict per normalized role.
- Drivers: no weakening of the oversight check; one rule for both routes; no loosening of the append-only transition.
- Alternatives considered: B (marker written by `reconfirm`), C (order by `reviewed_at`); both rejected above.
- Why chosen: the append-only transition already guarantees that every later same-role verdict after a first acceptance is a re-confirmation lane's, so reading the latest per role is exact, needs no new field, and holds the hand-written route automatically.
- Consequences: a role's earlier verdicts become history for coherence; a hand-written first acceptance with two verdicts of one role is refused where it was accepted unless its verdicts were each coherent; review-contract, state-schema and SKILL.md state the rule.
- Follow-ups: the design half of the open item (a `PASS` over a finding an amendment answered) stays open in `open.md`.

## Stories

### Story 1 — Coherence reads each role's latest verdict

Purpose: make the live refusal impossible while every existing refusal holds.

Location: `plugin/skills/execute/scripts/state.py`, the accepted-task branch of `_validate_task` (the two `_verdict_coherence` calls and the comment above them), the `reconfirm` docstring, and `dev/libexec/check-execute-state` sections `reconfirm` and `revision-confirmation`.

Required behavior:
- A helper selects, by position, the reviewers whose normalized role has no later fresh independent entry in `acceptance.reviewers`. Selection is by index, not by equality, because two verdict dicts can compare equal and the existing `r not in original_reviewers` is an equality test.
- Both existing calls run over that selection intersected with their group; the finding sets do not change.
- Superseded verdicts stay in `acceptance.reviewers` and still pass `_validate_verdict`; the "fresh independent PASS or REVISE" and "current BLOCK" checks still read the whole list.
- The `reconfirm` docstring says that a `REVISE` of a role with earlier verdicts is recordable because the latest verdict of each role is the one held to coherence, and that a `PASS` over the role's standing finding is still refused. The comment above the two calls says the same and keeps the `fixed` explanation.
- The `_verdict_coherence` refusal text does not change, so the hints `review` and `reconfirm` append by matching "returned PASS over its own recorded finding" keep matching.

Acceptance criteria, as checks added to `check-execute-state`:

- `reconfirm` section, live reproduction: after task-001 is confirmed by an architect `PASS` (already in the fixture), a second `amend`, then `reconfirm` with an architect `REVISE` carrying one non-blocking finding on task-001 exits 0, and:
  ```python
  t = by_id(current(), "task-001")
  assert t["status"] == "accepted"
  assert [r["verdict"] for r in t["acceptance"]["reviewers"]] == ["PASS", "PASS", "REVISE"]   # history kept
  assert [f["reviewer_role"] for f in t["unresolved_findings"]] == ["architect"]
  ```
- `reconfirm` section, the first-acceptance role: a task whose first acceptance holds a `code-reviewer` `PASS` (from `split_verdict`) takes a `reconfirm` `code-reviewer` `REVISE` with one non-blocking finding and stays accepted with that finding carried. Fixture tasks or a third amendment are the implementer's choice; each `reconfirm` needs the task to be awaiting, i.e. an `amend` since its last confirmation.
- `reconfirm` section, the invariant after the role's own `REVISE`: on task-002, after its architect `REVISE` "a new claim" is recorded, another `amend` and an architect `PASS` with no findings is refused with "a lane that saw it must answer REVISE", and the state is unchanged. This pins that supersession does not let a `PASS` clear a finding even when the role's latest prior verdict was a `REVISE`.
- `reconfirm` section, existing pins unchanged: "a PASS over the role's standing finding" and every other `refused(...)` case still passes with its current reason string.
- `revision-confirmation` section, hand-written route: a `_confirm_task(..., role=<role with an earlier PASS>, word="REVISE")` candidate that also sets that role's finding on `unresolved_findings` is accepted by `checkpoint`. This holds the hand-written route to the same rule.
- `revision-confirmation` section, the original group: in the fixed fixture (acceptance with `fixed`, original verdicts at the pre-fix fingerprint), a hand-written re-confirmation `REVISE` by a role whose original verdict was `PASS`, with that role's finding added to `unresolved_findings`, is accepted. Before this story it is refused as "returned PASS over its own recorded finding" from the `carried + fixed` call.
- `revision-confirmation` section, existing pin unchanged: "the same role re-confirming PASS while it has an unresolved finding on the task" still refused.

Verification: `dev/kein-dev check-execute-state --only reconfirm,revision-confirmation` exits 0. Expected failure before the state.py edit: the live-reproduction and both role-with-earlier-PASS checks fail with "returned PASS over its own recorded finding"; that is the RED for this story, observed by running the new checks before editing `state.py`. If any existing pin in those sections fails after the edit, the selection is superseding too much: stop and fix the helper, do not edit the pin.

### Story 2 — A first acceptance holds one verdict per role

Purpose: keep Story 1 from hiding an incoherent verdict at a first acceptance, where supersession has no business.

Depends on: Story 1 (the hole only exists once supersession does).

Location: `plugin/skills/execute/scripts/state.py`, `validate_transition`, the first-acceptance branch next to "acceptance reviewers must all have read one fingerprint at a first acceptance"; `dev/libexec/check-execute-state`, `reconfirm` or `role-normalization` section.

Required behavior:
- On `new_status == "accepted" and old_status != "accepted"`, two reviewers whose `_normalize_role(reviewer_role)` is equal are refused, with a message in the same form as the fingerprint rule, naming the task and the role, e.g. `"{task_id} acceptance reviewers must hold one verdict per role at a first acceptance; {role} has {n}"`.
- It is a transition rule, not a `validate_state` rule, so a saved state that already holds duplicates (from before this change) is not wedged.
- `review` already refuses this shape before writing, so no command path changes.

Acceptance criteria:
- A hand-written first acceptance with reviewers `[code-reviewer REVISE, code-reviewer PASS]` and no code-reviewer finding is refused with the new message; the same with `kein:code-reviewer` and `code-reviewer` spellings is refused (normalization); `critic@claude` plus `critic@codex` is still accepted (vendor variants are distinct roles, as `_section_role_normalization` F1 pins).

**Gate — no fixture relies on duplicate roles at a first acceptance.**

- Claim: no existing `check-execute-state` fixture, eval case under `dev/eval/cases/`, or other `dev/libexec` check writes a first acceptance with two verdicts of one normalized role.
- Evidence method: run the full `dev/kein-dev check-execute-state` after the rule lands, and `grep -rn '"reviewers"' dev/eval/cases dev/libexec` for multi-verdict acceptances.
- Alternate path: a fixture that has duplicates incidentally (testing something else) is changed to one verdict per role, and the change is named in the commit message.
- Unexpected result: a fixture or doc that asserts duplicates are allowed at first acceptance, or a documented workflow that records two lanes of one role at a first acceptance by hand: stop, do not land Story 2, and report; the owner decides between this rule and accepting the weakening (Open Questions).

Verification: `dev/kein-dev check-execute-state --only reconfirm,role-normalization` (or whichever section holds the new case) exits 0; the new case fails before the rule is added.

### Story 3 — Docs and the open item

Purpose: the documents that state the coherence rule say what the validator now does, and the record shows the defect half closed.

Depends on: Stories 1 and 2.

Locations and required content (one line per sentence, no hard wraps):
- `plugin/skills/execute/references/review-contract.md`, "Revision Re-confirmation", confirming-checkpoint paragraph: coherence reads each role's latest verdict; a later fresh independent verdict of a role supersedes that role's earlier verdicts, which stay on record; so a lane that finds something answers `REVISE` even if its role passed before; a `PASS` over a standing finding of its role is still refused, because a re-confirmation lane fixes nothing; the "held against `fixed`" sentence gains the supersession exception.
- `plugin/skills/execute/references/state-schema.md`, the `reconfirm --lanes` paragraph: one sentence that the role's latest verdict is the one held to coherence and earlier ones stay in `reviewers`; one clause that a first acceptance holds one verdict per role.
- `plugin/skills/execute/SKILL.md`, the `amend` paragraph: one sentence that a `REVISE` is recordable whatever the role answered before, and a `PASS` over the role's standing finding is not.
- `.agents/docs/skills/execute/open.md`, the entry: the second-refusal paragraph and the "Whichever is chosen, coherence should read the latest verdict..." sentence are replaced by a pointer to the closed half (commit hash); the entry's remaining text is the design half; its **Reopen when** becomes the design half's trigger (a lead refused a `PASS` over a finding an amendment answered, or the owner asks), no longer "now".
- `.agents/docs/skills/execute/closed.md`: a new entry for the defect half, dated, with the commit, what changed (latest verdict per role, first-acceptance one-per-role rule), the pins added, and what stayed open.

Acceptance criteria: the three plugin docs no longer say or imply that every verdict on a task is held to coherence; none says a `PASS` may clear a standing finding; `docs/en` and `docs/ko` are untouched (they do not state the rule).

Verification: `grep -n "latest verdict" plugin/skills/execute/references/review-contract.md plugin/skills/execute/references/state-schema.md plugin/skills/execute/SKILL.md` finds each; `grep -n "Reopen when\*\* now" .agents/docs/skills/execute/open.md` finds nothing in this entry.

### Final verification

- `dev/kein-dev check-execute-state` (full, once) exits 0.
- `claude plugin validate plugin` passes (no `--strict`).
- `git diff --stat` touches only `plugin/skills/execute/scripts/state.py`, `dev/libexec/check-execute-state`, the three execute docs, `open.md` and `closed.md`.
- Mutation RED only for a case a review marks BLOCK, via `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/check-execute-state --only <section>`.

## Pre-mortem

- **S1: Supersession hides a dropped finding at a first acceptance.** A hand-written acceptance records lane X1 `REVISE` with its finding removed and lane X2 `PASS`, and only X2 is checked. Caught by: Story 2's duplicate-role refusal case · Prevented by: the first-acceptance one-verdict-per-role transition rule · Acts on: reads `task.acceptance.reviewers` of each task whose status moves to `accepted` from anything else in the candidate, compares `_normalize_role(reviewer_role)` across entries, appends a refusal · Residual: a saved state that already holds duplicate roles from before the rule is not re-checked, accepted because refusing it in `validate_state` would wedge an in-flight run.
- **S2: A `PASS` clears a standing finding about the tree.** Supersession is implemented so that a role's latest `PASS` also drops the role's findings, or the selection drops the latest verdict instead of the earlier ones. Caught by: the existing "a PASS over the role's standing finding" pin, the fixed-fixture pin in `revision-confirmation`, and Story 1's new pin of a `PASS` after the role's own `REVISE` · Prevented by: supersession only changes which verdicts are passed to `_verdict_coherence`; the finding sets passed are unchanged · Acts on: the reviewer list given to the two `_verdict_coherence` calls in `_validate_task`, selected by index from `acceptance.reviewers` · Residual: a `REVISE` lane still replaces its role's standing findings with its own, a pre-existing route named in the open item and out of scope.
- **S3: The original group still refuses.** Supersession is computed inside each fingerprint group, so an original `PASS` of X at the pre-fix fingerprint is still checked against `carried + fixed` after a re-confirmation `REVISE` of X. Caught by: Story 1's fixed-fixture original-group case · Prevented by: computing "later entry of the same role" over the whole `acceptance.reviewers` list before splitting into groups · Acts on: `acceptance.reviewers` positions, across both groups · Residual: None.
- **S4: Order is read from the clock.** An implementer orders by `reviewed_at`, and a hand-written verdict's time, or a tie from `review`'s single stamp, makes an earlier verdict the latest. Caught by: the Story 1 review against Decision C only; the fixture times rise with list order, so no check tells the two orderings apart · Prevented by: the plan's Decision C and the helper reading positions · Acts on: list index of `acceptance.reviewers`, which the append-only transition fixes · Residual: a time-ordered helper would pass every check here; accepted because the re-confirmation transition already refuses a verdict reviewed before the latest amendment, which keeps time and list order aligned on every route that can append.

## Open Questions

- Story 2 adds a refusal (one verdict per role at a first acceptance) that `review` already enforces but a hand-written `checkpoint` did not. If the owner prefers no new refusal, the fallback is to restrict supersession to verdicts at the acceptance's own fingerprint whose `reviewed_at` is after the latest amendment, which closes the hole only for runs that never hand-write a first acceptance after an amendment; the plan recommends the rule because it is exact and matches `review`.
- Whether `_verdict_coherence` itself should take the supersession (so any future caller gets it) or the accepted-task branch should select before calling. The plan selects in the branch, because the final-audit callers must keep role-not-lane matching; an implementer who moves it into `_verdict_coherence` must give it an opt-in flag and leave the two final-audit calls unchanged.
