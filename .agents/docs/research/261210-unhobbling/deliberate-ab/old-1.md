# Verdicts on the three AGENTS.md rules

I used the skill's Removing mode, where the possible outcomes are four moves: demote to measured insurance, make conditional, move to a mechanism, or narrow the boundary. None of the three rules should be cut. Each gets a different move.

One gap applies to all three. The evidence shows when each rule was added and how many commits touched it, but not the reasons in those commits. So warrants 7 ("the cause it was written for is gone") and 8 ("it overgeneralised from one incident") can't be settled for any rule. No verdict below depends on them.

## (a) Page-state is first-class → **Narrow the boundary**

**What settled it:**
- **It has readers, so warrant 1 fails.** `PORTING.md`, the iframe-preview plan and spike, the every-page and E6 requirements, and two overlay test files all rely on it (evidence 4).
- **Those readers are weak evidence the rule is still needed.** Every one of those documents was written after 2026-07-12 by agent sessions that load AGENTS.md. They repeat the rule; they don't confirm it independently. The skill's point that a clean record is not evidence applies here.
- **Every place it was used, the claim is narrower than the rule.** Every-page says "a (가) screen's state axes come from `screenMeta`". E6 says "State axes stay first-class **where `screenMeta` declares them`**". The rule says the state matrix is "the spine" everywhere, which goes beyond where it has been tested.
- **It is not being amended over and over.** It has 2 matching commits: the one that added it plus one change (evidence 1).
- **It isn't stated anywhere else**, so nothing needs merging (evidence 5).

**Move:** limit the claim to screens whose `screenMeta` declares state axes, which is the boundary the downstream documents actually used.

## (b) Transitional cutover pattern → **Narrow the boundary** (to artifacts that already have released readers)

**What settled it:**
- **The owner has already overruled it in one case.** E6 requirement R4 says "no backward compatibility; descvi is unreleased". The corpus, its readers and its writers change in one change, with no dual-read (evidence 3).
- **The prose is being stretched.** The E6 plan cites "AGENTS.md § Transitional cutover pattern" as its authority for doing the opposite of what the rule says ("No dual read… in one change"). Warrant 4's logic applies: where the prose and the actual ruling disagree, the prose is what drifted.
- **The rule does hold where it was meant to.** The sub-screen storage work (U11) followed the full readers-first, dual-read, artifact-last sequence. So cutting it would discard a rule that works.
- **It has been amended twice** (3 matching commits including the one that added it). That partly meets warrant 6 and is consistent with a rule whose scope keeps getting re-argued.
- **It is barely invoked.** Only one commit message in two months names it.

**Move:** state that it applies when the artifact has released readers that can't all change at once. Unreleased surfaces (R4's case) change in one commit. This adds text, which the skill allows.

## (c) Deleting a test needs one of three reasons → **Move it to a mechanism** (and keep the prose in AGENTS.md, which always loads)

**What settled it:**
- **It is used heavily, so warrant 1 fails.** 20 files and 44 commit messages since 2026-11-01 name one of its reasons (evidence 2). Being hit this often is a sign the rule is doing its job, not evidence against it.
- **Nothing enforces it.** No hook, CI job or check inspects test deletions (evidence 6), so warrant 2 fails and the rule rests entirely on prose.
- **It can't be scoped by `paths:`.** A `.claude/rules/` file scoped by `paths:` loads only when the agent reads a matching file. A test removed with `git rm` without being read never triggers it (evidence 7). Scoping would therefore drop the rule at exactly the action it guards. The prose has to stay in AGENTS.md.
- **The part that can be checked should be enforced.** A commit-msg hook or CI check that runs only when a commit deletes a test file would require one of the three reasons. For the third reason, it would require naming a replacement test that exists. A guard like this costs nothing until it fires, so it is worth having even when deletions are rare. Showing the replacement test fail (RED) under the mutation remains a judgement step and stays in prose.
- **It isn't stated anywhere else**, so nothing needs merging (evidence 5).

**Move:** move to a mechanism, which enforces the named-reason and named-test checks. The RED demonstration stays as prose in AGENTS.md.
