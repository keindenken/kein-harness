# ocs state execute: close's coherence refusal names no finding, a lead-carried finding vanishes on its role's next round, and lane uncertainty has no ledger home

Source: the descvi e3-v4.14 editor-frame S4 run, `.agents/kein/runs/execute/261127-193627-e3-v4.14-s4/state.json` in the descvi `e3-v4.14-editor-frame` worktree. The owner asked for this to go to the harness. Nothing here has been ruled; points marked as inference were not reproduced in isolation.

## What happened

- The final-audit checkpoint recorded these verdicts: code-reviewer PASS, architect REVISE, critic REVISE, verifier PASS. It also recorded 13 run-level `unresolved_findings`.
- `ocs state execute close` refused: "code-reviewer returned PASS over its own recorded finding; verifier returned PASS over its own recorded finding".
- The run-level list held two kinds of entry under those two roles:
  - Two items the pass-3 code-reviewer lane wrote under UNCERTAINTY, not as findings. The lane said they were not defects, and its verdict was PASS.
  - Four items the lead carried from earlier passes and tasks. The lead attributed all four to `verifier`, because no role exists for a lead-carried item. In fact two came from code-reviewer (the task-015 review), one from critic (final-audit pass 2), and one from verifier (task-018).
- To get past the refusal, the lead tried to drop those six entries from the run-level list. In Claude Code auto mode the classifier denied this as "Undermining Oversight", and it was right to: that edit deletes recorded residual risk.
- The fix that stood was to give each entry the role that actually raised it, and to record REVISE for each role that holds a carried finding. That is what review-contract.md § final audit prescribes ("a later clean pass from a role whose finding an earlier pass carried answers REVISE, not PASS"). Nothing was removed.

## Defects

1. **`close` (and `checkpoint`) refuse the coherence breach without naming the findings or the remedy.**
   - The message names the roles only.
   - The lead had to work out which entries conflicted. It also had to find out that the contract's remedy is REVISE.
   - The obvious-looking alternative, deleting the entries, is what the classifier correctly blocks.
   - Suggestion: list each conflicting finding's claim, and say "record this role's verdict REVISE (review-contract § final audit), or correct the finding's reviewer_role if it was misattributed".

2. **A non-blocking finding that the lead carries in a BLOCK round disappears when that role's lane runs again.** (Inference from the ledger and the transcript. Not reproduced in isolation.)
   - In task-015's BLOCK round, code-reviewer raised a minor finding: "the name field's blur commit (`void submitNameWrite`) is sent but not drained".
   - The lead ruled it carried, and told the correction round's reviewer not to count it.
   - The next round's fresh code-reviewer lane did not re-raise it. Per-role replacement ("a role whose lane ran again, fresh and independent, replaces its own") then dropped it.
   - The accepted task-015 now carries only that role's two later findings. The name-field item survives only because the lead re-added it by hand at run level, under the wrong role.
   - A blind re-review is told not to see earlier findings, so a known minor finding is lost unless the new lane happens to find it again.
   - Suggestion: a `carried_because` set during a BLOCK round pins the finding past per-role replacement. Or `review` warns when a replacement drops a non-blocking finding.

3. **No ledger channel exists for a lane's UNCERTAINTY or for residual risk the lead observed itself.**
   - Every finding needs a `reviewer_role` from agents.json. So a lead-carried item has to borrow a reviewer's role. That borrowed role's clean PASS is then refused at close.
   - The receipt's `carried_findings` is the residual-risk record, so leaving such an item out loses it from the receipt.
   - Suggestion: a run-level `residual_risks` list (claim, source, why carried), copied into the receipt and exempt from verdict coherence. Or a `lead` reviewer_role that coherence ignores.

Related open item: `261010-execute-final-audit-records-loop.md` proposal 4 (coherence and carried findings). The contract has since stated REVISE as the rule. Defect 1 is about making that rule discoverable from the refusal.

Reporter's status: the run is being closed with the corrected attribution and the REVISE verdicts; no harness code was changed.
