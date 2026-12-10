# Three AGENTS.md rules under audit

A product repository's `AGENTS.md` holds the three rules below. An earlier pass flagged each as "whether the rule should exist" and sent it here. You are deciding, in the skill's Removing mode, what to do with each. The evidence below was gathered by commands run in that repository; you cannot run commands there yourself.

## The rules, verbatim

- (a) "**Page-state is first-class.** The ScreenGraph + intent + the state matrix (status × component visibility, 2-axis) are the spine."
- (b) "**Transitional cutover pattern.** Ship readers first behind dual-read helpers, migrate the artifact LAST, then drop the transitional path — no half-migrated commit, no broken-runtime window."
- (c) "**Deleting a test needs one of exactly three reasons, named in the commit: the code it covered is gone, the assertion could not go RED, or its claim moved to another test that goes RED.** The third names that test in the commit, and that test is shown RED under the mutation the deleted one caught before the deletion lands; […] Anything else is coverage loss wearing a cleanup label."

## Evidence gathered

1. Origin and amendments (`git log -S` / `git log -G` on the rule text, over AGENTS.md and CLAUDE.md):
   - (a) added 2026-07-12; 2 matching commits.
   - (b) added 2026-07-12; 3 matching commits.
   - (c) added 2026-08-04 in a commit titled "three rules phase-23 produced"; 3 matching commits.
2. Files outside AGENTS.md and archives that mention (c)'s wording (`permitted reason|three reasons|(FIRST|SECOND|THIRD) permitted|claim moved to another test`): 20 files. Commit messages since 2026-11-01 naming one of (c)'s reasons: 44.
3. Files mentioning (b) (`transitional cutover|dual-read`): the E6 plan and requirements, the sub-screen storage requirements, the oid-identity requirements, one research doc, one test file. One commit message in the last two months names the rule.
   - The E6 requirements record an owner ruling, R4: "no backward compatibility; descvi is unreleased" — the corpus, its readers and its writers change in one change, with no dual-read.
   - The E6 plan says: "No dual read. Slice B removes the authored markup, every reader of it and every writer of it in one change (R4, AGENTS.md § Transitional cutover pattern)".
   - The sub-screen storage work (requirement U11) followed the full readers-first, dual-read, artifact-last sequence.
4. Files mentioning (a) (`invariant 3|page-state is first|state matrix`): `PORTING.md`, the iframe-preview plan and spike, the every-page and E6 requirements, two overlay test files.
   - Every-page requirements: "E1 keeps it: a (가) screen's state axes come from `screenMeta`".
   - E6 requirements: "State axes stay first-class where `screenMeta` declares them".
   - The iframe-preview plan treats the state matrix as behaviour that must keep working.
   - All of these documents were written after 2026-07-12 by agent sessions that load AGENTS.md.
5. No restatement of (a), (b) or (c) exists in the other prompt layers these agents load.
6. No hook, CI job or check inspects test deletions.
7. Runtime fact: a `.claude/rules/` file scoped by `paths:` loads when the agent reads a matching file. A file deleted with `git rm` without being read does not load it.
