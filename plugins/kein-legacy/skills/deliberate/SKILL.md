---
name: deliberate
description: Use to check rules one by one, each rule proposed for a standing prompt or a skill and each rule already in one, to a verdict on whether it should exist. Writes nothing; a whole file that looks too long, misplaced or repetitive goes to /kein-legacy:instructions --check first.
argument-hint: "<rule to check | file or skill whose rules to check one by one>"
---

# Deliberating over a prompt or a skill

This checks rules **one by one**, each to a verdict on **whether it should exist**. A whole file that looks too long, misplaced or repeated goes to `/kein-legacy:instructions --check` first, which summarises the file and names the rules to bring here. Writing the line once that is decided is governed by the `kein-legacy:standing-prompt` skill, the rule for how a line is written, not by this.

**It produces a verdict, not an edit.** Nothing here changes a file. Each half below ends in one of a small set of outcomes, and someone carries that outcome out afterwards — which is when the writing rules apply and when the diff gets made. What you hand back is the verdict and what settled it, not a drafted commit message: the message is written when the commit is, and someone still deciding has not agreed to the change it would describe.

A rule that describes how you want an agent to work gets no staleness signal. Nothing external marks it false, and testing whether it is still needed means removing it — which is disobeying it. So the two decisions this skill covers are asymmetric on purpose. Adding needs one moment of resistance at the point where hands are already moving. Removing needs an arsenal, because nothing ever brings it up.

Two modes, and both handle addition and removal:

- **Before.** A rule is about to be added or changed.
- **After.** A prompt already holds rules that nobody has re-argued, taken one at a time.

## Adding

**Almost none of this reaches the file, when the change is finally made.** These checks are instruments for deciding, and an instrument that leaves residue in the product has become part of it. Of the checks below, one produces a clause that belongs beside the rule — *name the mechanism* — and one produces a setting that belongs outside it — *the off-switch*. The rest produce an answer and nothing more.

That is easy to get wrong in one direction only. Having just written a paragraph about what a strong agent would do here, you will want to keep the paragraph. Keeping it puts reasoning into a file that is read as instruction, and a later reader will obey it, cite it as precedent, and stretch it to a case it does not cover. That paragraph goes in the commit that makes the change, where a rule's reasons already go.

**What does it forbid that you would want?** Every rule refuses some outputs. Name them before you find them at runtime. Three sub-questions settle it:

- *Name the consumer.* Who reads the artifact this rule requires? A rule that mandates work nobody consumes is pure standing cost.
- *Name the best behaviour.* Write what a strong agent doing its best would produce here, then check the rule lets it through. If the rule would block that output, the rule is wrong and the failure it was written for is somewhere else.
- *Name the mechanism.* Why does this work — bounded, checkable, and stated in a form a later reader can find false. This is the one sub-check with a product — one clause, beside the rule, in the form the `standing-prompt` rule prescribes. The other two are pure gates and end when you have answered them.

**Is it already written?** Search every prompt its reader loads — user-wide, project and plugin — before adding an eleventh sentence about the same thing. A rule restated in a second place does not double its force; it splits the reader's attention and gives you two copies to keep true. If the copy that exists has nothing enforcing it — no hook, no check, no test — and its history (commits, retros, feedback memories) shows it broken twice or more, the question is no longer this addition but that rule. Take it to the Removing half and move it to a mechanism, or, where none can hold it, to another of the four moves.

**Can a run answer whether it earned its place?** Ship the rule with a way to turn it off — a flag, a setting, a mode, not a sentence saying the rule is optional. A rule's cost is not found by thinking about it — it is found in runs, in attempted use, in a reader's objection. An off-switch turns not following the rule from a violation into a use, which is the only thing that dissolves the removal problem below.

**What stops this text from growing?** Trigger text is the clearest case: firing too rarely adds scenarios, firing too often adds exceptions, and both directions add. Every bound you write needs to name what stops it. A budget holds when the thing obeying it is a process that gets re-run, and fails when a person has to argue against it each time — which is why the answer here is a process and not a number written into the prompt.

**Does prevention's standing cost beat the exposure?** Not the size of the failure — the standing cost is what the rule charges on every run where nothing happens: tokens on each dispatch, steps a compliant agent walks, the good outputs it makes an agent refuse, and the shift it puts on every output while it sits in the context, on the runs it does not bear on as much as the ones it does. A guard that charges nothing until it fires survives even at zero exposure. A guard that polls does not.

**Outcome:** add it, or do not — or, when the rule already exists unenforced and broken, one of the four moves below applied to that rule. If you add it, the change carries at most one clause of mechanism beside the rule, plus whatever setting the off-switch needed. Everything else you produced deciding goes in the commit message.

## Removing

**Absence of violations is not evidence.** A rule guarding a state that is rarely entered passes clean round after clean round for free, and nobody counts how often the state was entered. Routing rules read backwards on top of that: the violation count rises when the rule is working, because a rule that is doing its job is a rule people are hitting.

**Compliance is not evidence either.** A rule in force leaves traces: the artifacts it requires, and the documents and prompts that quote it. They would read the same whether the rule prevents anything or not, so a rule in force long enough always looks consumed by its own output, and counting them makes every verdict a keep. Before a record counts toward a verdict, ask whether it would exist if the rule did not. What counts is what the rule did not write: a decision made on other grounds that the rule agrees or collides with, a mechanism that now holds the failure or no longer reaches it, and the two observations under the experiment below. A compliance trace has one use, as a sample for warrant 3: check whether what it claims is true.

**The moves are four, not two.** Cutting is the last one, not the first:

- attach a measurement and demote it to insurance that says it is insurance;
- make it conditional, so a run it does not bear on walks none of its steps; the sentence still sits in the context and still shifts what comes out, which is the cost that only cutting removes;
- move it to a mechanism, so the runtime enforces what prose was asking for;
- narrow the boundary it claims, so it stops asserting where it was never tested.

Reaching for cut-or-keep first is how a real finding gets thrown out alongside a rule that needed one condition.

Two of those four add text rather than remove it, so a pass that set out to cut rules can honestly end with the prompt longer. That is a real outcome and not a failed removal — but say which of the four you chose, because "made it conditional" and "could not bring myself to cut it" produce the same diff.

**Warrants a single command settles.** Each of these is a command to run rather than a judgement to make, so run them:

1. Nobody consumes the artifact the rule requires. A consumer reads it and acts differently for it; a document quoting the rule is not one.
2. A mechanism now holds it, so it is structurally redundant.
3. Complying manufactures false data.
4. It contradicts its own checker. When prose and checker disagree, default to the checker being the older side — prose is cheaper to change, so it is the side that drifted.
5. The transcript shows work wasted on compliance.
6. It has been amended repeatedly (`git log -G`).
7. The cause it was written for is gone.
8. It overgeneralised from the single incident that produced it.

The last two need the reason the rule was added, which is in the commit that added it, so `git log -- <file>` settles them the same way the others are settled.

**The experiment is a violation, and there are two ways around it.** Testing whether a rule is needed means running without it, and running without it means disobeying it. That explains why nobody touches a rule; it does not make touching one impossible.

- The off-switch above. If the rule shipped with one, using it is not a violation.
- An external change that licenses the deletion for you. This works only for a rule describing an external surface — when the surface moves, the rule is already false and removing it needs no experiment.

Where neither applies, two observations bound the answer without breaking the rule: runs the rule does not reach — a path or a vendor that never loads the file it lives in — and the record from before the commit that added it. Each differs from today in more than the rule, the first in setting and the second in model and code, so they narrow a verdict rather than settle it.

"There is no fixture for this" is a conclusion, not a starting condition. Ask what a fixture would have to show before accepting that none can exist.

**Outcome:** one of the four moves above, named; a cut, when a warrant fires and none of the four would keep what the rule was for; keep, naming the evidence the rule did not produce that holds it; or, when there is none, unsettled — the rule stays, and the verdict says it is unmeasured and names the observation that would settle it. Where that observation can ride with the rule — a switch, a count the runs already produce — attach it instead and demote the rule to insurance: that is the first move, and it beats unsettled. Warrants that all stay silent are not a keep: they catch a gone cause only when its going left a record, and a cause that went without one — a model that stopped making the mistake the rule was written for — trips none of them. For an outcome that changes the file, say which and why in the commit; that is the only record that works for a line that is now gone.
