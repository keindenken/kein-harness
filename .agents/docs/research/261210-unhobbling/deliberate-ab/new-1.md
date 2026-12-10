**Summary:** (a) is unsettled, so it stays. (b) should be made conditional. (c) should be moved to a mechanism. Every verdict uses only what's in fixture.md.

## (a) Page-state is first-class: **Unsettled. The rule stays, but nothing has measured whether it's needed.**

- **Why none of the evidence counts:** all of it is the rule's own output. The skill says to ask whether each record would exist without the rule. Every document in evidence 4 ("E1 keeps it…", "State axes stay first-class…", the iframe-preview plan treating the state matrix as behaviour to keep) was written after 2026-07-12. Agent sessions that load AGENTS.md wrote them all. They would read the same whether the rule prevents anything or not, so they can't count toward keeping it.
- **What doesn't apply:** it has 2 matching commits, which is the addition plus at most one edit. That isn't "amended repeatedly". It isn't restated in another prompt layer (evidence 5). Nothing in the evidence gives a cause that has gone, or a mechanism that holds it.
- **Why that isn't a keep:** the skill says warrants that all stay silent are not a keep. With no evidence the rule didn't produce, the outcome is unsettled.
- **What would settle it:**
  - The record from before 2026-07-12: were `screenMeta` state axes and the state matrix already treated as the spine?
  - A run the rule doesn't reach: screen work by a path or vendor that doesn't load AGENTS.md.
  - Warrant 2: whether `screenMeta` now enforces the state axes by itself, which would make the rule redundant.

## (b) Transitional cutover pattern: **Make it conditional.**

- **Decisive evidence:** a decision made on other grounds collides with the rule. In the E6 requirements, the owner ruled in R4: "no backward compatibility; descvi is unreleased". The corpus, its readers and its writers changed in one change, with no dual-read.
- **The E6 plan, checked as a warrant 3 sample:** the plan cites "AGENTS.md § Transitional cutover pattern" while skipping readers-first and dual-read. So the citation doesn't show the rule being followed. It shows that a single atomic change met the rule's actual goal ("no half-migrated commit, no broken-runtime window") without the prescribed sequence.
- **Why not cut:** U11 (sub-screen storage) used the full readers-first, dual-read, artifact-last sequence. That's only a compliance trace, but it shows the sequence still has cases it fits.
- **Supporting sign:** 3 matching commits means it was amended twice. That's a mild warrant 6 signal.
- **The move:** keep the invariant (no half-migrated commit, no broken-runtime window) for every change. Run the dual-read sequence only when the artifact is released, or has readers that can't change in the same commit. Unreleased artifacts then walk none of its steps.

## (c) Test-deletion reasons: **Move it to a mechanism.**

- **What doesn't count:** the 20 files and 44 commit messages (evidence 2) are compliance traces. They would exist because the rule exists, so they don't count toward keeping it. Their one use is as a warrant 3 sample: check whether the named "goes RED" tests really go RED. That hasn't been done, and I can't run it.
- **Nothing enforces it:** no hook, CI job or check inspects test deletions (evidence 6). There's no restatement elsewhere (evidence 5).
- **Why making it conditional fails:** the obvious way to make it conditional is a `.claude/rules/` file scoped by `paths:`. Evidence 7 rules that out. A file deleted with `git rm` without being read doesn't load the rule, so it would be missing at exactly the moment it matters.
- **The move:** the trigger is a test file deleted in a diff, which CI or a commit-msg hook can see directly. Such a check would require one of the three named reasons, and for the third, a named test. It charges nothing until it fires, and the skill says that kind of guard survives even when failures are rare.
- **What stays prose:** the mechanism can enforce that a reason is named. Proving the replacement test goes RED under the mutation may stay as a check that people or agents carry out.
- **Still open:** 3 matching commits (two amendments) and a single-incident origin ("three rules phase-23 produced") point at warrants 6 and 8. Reading the commit that added the rule would settle whether it overgeneralised from that one phase.
