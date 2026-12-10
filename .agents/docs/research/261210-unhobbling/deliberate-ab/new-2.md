I read `deliberate.md`, and each rule goes through its Removing mode. The working principle is the skill's "compliance is not evidence": a record counts toward keeping a rule only if it would exist without the rule.

## (a) Page-state is first-class: **unsettled.** The rule stays, but it is unmeasured.

- **Why the evidence doesn't count:** all the support is compliance traces. `PORTING.md`, the iframe-preview plan and spike, the every-page and E6 requirements, and the overlay tests were all written after 2026-07-12 by agent sessions that load AGENTS.md (item 4). They would read the same whether the rule prevents anything or not, so they count for nothing.
- **No decision made on other grounds** agrees or collides with the rule. Nothing shows a run it doesn't reach, or a mechanism that holds it.
- **The checks that would justify a cut found nothing.** Two matching commits is not repeated amendment (warrant 6). No restatement exists elsewhere (item 5). The origin commit gives no gone or single-incident cause. Silent checks are not a keep, so the result is unsettled.
- **Possible future narrowing:** both requirement docs scope the rule to "where `screenMeta` declares them." The rule itself claims the state matrix is "the spine" everywhere. Those docs are themselves compliance traces, so they only point at a narrowing and can't establish one.
- **What would settle it:** the record from before 2026-07-12, showing whether the code already treated status × visibility as the spine. Or a design decision made outside AGENTS.md-loading sessions (an owner ruling, for example) that agrees or collides with it. A further sample check: is it true that every screen with states declares its axes in `screenMeta`?

## (b) Transitional cutover pattern: **narrow the boundary it claims.**

- **The deciding evidence is a decision made on other grounds that collides with the rule.** In owner ruling R4 for E6 ("no backward compatibility; descvi is unreleased"), the corpus, its readers and its writers change in one change, with no dual-read. The rule demands readers first behind dual-read helpers and the artifact last.
- **The E6 plan cites the rule while doing the opposite.** That makes it a quotation, not a consumer.
- **Where the full sequence was followed:** sub-screen storage (U11). That is a compliance trace. It shows the rule is usable where it applies, but not that it is needed everywhere.
- **The new boundary:** the dual-read sequence applies to artifacts that have released or persisted readers or data. An unreleased artifact may move, together with every reader and writer, in one change. The rule's stated goal, "no half-migrated commit, no broken-runtime window", survives either way: R4's single change meets it too. Only the prescribed steps were asserting beyond where they were tested.
- **The reason for narrowing belongs in the commit**, naming R4.

## (c) Test-deletion reasons: **move it to a mechanism.**

- **The 44 commit messages and 20 files that cite the reasons are compliance traces**, so they don't support a keep. The one use they have is as a sample: does each commit that cites the third reason really name a test that was shown RED?
- **Nothing enforces the rule** (item 6). No hook, CI job or check inspects test deletions, so it is not structurally redundant (warrant 2). The prose is the only guard.
- **Making it conditional with a path-scoped `.claude/rules/` file is ruled out by the runtime fact** (item 7). Such a file loads only when the agent reads a matching file, and a test removed with `git rm` without being read never loads it. That fires exactly where the rule must not miss.
- **The trigger is a checkable diff event, and it is not rare.** Item 2 shows commits naming the reasons running about 44 since 2026-11-01. So a check on commits that delete tests can:
  - require one of the three reasons, and for the third, a named test;
  - carry the RED-under-mutation requirement in its failure message.

  That guard charges nothing until it fires. The present version is prose sitting in every run's context.
- **This doesn't prove the rule earned its place:** whether it has is still unmeasured. The move removes its standing cost and adds enforcement it currently lacks.
