# Handoff: `/kein:deliberate` verdicts on borrowed prose candidates

Date: 2026-11-28. From: the research session that wrote `.agents/kein/research/261128-prose-and-skill-ideas.md`.

## Goal

Reach a `/kein:deliberate` verdict (Before mode) on whether each candidate sentence below should enter kein, and where. `deliberate` writes nothing. Edits come only after the owner approves a verdict.

Talk to the owner in Korean 존댓말. Write everything else in English. Read this repository's `AGENTS.md` first, because it governs the work. Its rules:
- roles are edited only in `agents/<role>.md`, then `dev/kein-dev render-agents` and `check-agents`;
- an edit that lands is committed on this worktree's branch;
- never push.

## Read first

- `.agents/kein/research/261128-prose-and-skill-ideas.md`, the whole "답" section, especially the A1-A10 table. Its "kein 상태" column gives each candidate's overlap with kein and its collision. The rounds and their audits explain how those cells were corrected. The document is in Korean and the quotes are in English.
- `plugin/prompts/standing-prompt.md` and `plugin/skills/deliberate/SKILL.md`.
- `.claude/skills/sharpen/SKILL.md`. A borrowed sentence is a hypothesis. A verdict of "add" should say whether `sharpen` can test it. For most of these it cannot yet, because no eval case under `dev/eval/cases/` dispatches tracer, critic, test-engineer, verifier, debugger or executor.

## Candidates, in the research's priority order (an opinion, not a measurement)

1. **A4**, `plugin/prompts/worker.md` (every worker): "Writing "observed" for something you actually reasoned to is the one failure nobody can catch from reading your output, which is exactly why it's banned." (marketingskills `skills/conversion-tracking/SKILL.md:52`). Partial overlap: `agents/explore.md:25`, `agents/tracer.md:21`, `agents/writer.md:24`. It is a standing cost on every worker.
2. **A5**, `agents/verifier.md` and `agents/qa-tester.md`: "When a check fails, suspect the observation method before the system." (pstack `skills/principle-prove-it-works/SKILL.md:9`). It travels with the principle that proof sits at the receiving end (marketingskills `conversion-tracking/SKILL.md:51`). Partial overlap: `verifier.md:15,38`.
3. **A8**, execute `completion_condition` and `plugin/skills/plan`: "Boundary conditions defined alongside the done-criterion ("what it must NOT do") — missing boundaries = a license to cheat." (ECC `skills/loop-design-check/SKILL.md:53`).
   - **This one changes semantics.** `plugin/skills/execute/references/review-contract.md:36` lets a finding BLOCK only when it quotes a clause of the completion condition. Putting a "must not" clause there therefore makes boundary violations blocking.
   - Non-goals are already required at `agents/planner.md:29,45` and `plugin/skills/interview/SKILL.md:118,145`. They just never reach `completion_condition`.
4. **A7**, `agents/test-engineer.md`: "If the test still passes, it proves nothing. … **Change the internals** and keep every observable result. If the test fails, it is pinned to the implementation." (pstack `skills/principle-test-behavior-not-implementation/SKILL.md:13-14`).
   - Note that in `execute` the executor usually writes the tests, and test-engineer appears mostly as a reviewer. Decide which role the sentence binds.

Also in the table, lower priority: A1, A2, A3, A6, A9 and A10. Take them if time allows, in the order the owner prefers.
- **A2** ("Pressure is not evidence"): its decision point is not execute's blind review. It is ralplan's deferral and closure (`plugin/skills/ralplan/references/review-contract.md:51-65`) and the lead's own disputes.
- **A1**: it collides with `agents/tracer.md:28`.
- **A10**: it is partly already in `sharpen/references/verdicts.md:42,56-87`.

## Constraints

- **Licences.** academic-research-skills is CC BY-NC 4.0, and ECC's `skills/osint-investigation` (A1's source) is a CC BY-SA 4.0 adaptation. For anything from those two, take the idea and write kein's own sentence. The other sources are MIT.
- **Unverified numbers do not travel.** ARS "measurably worsen" and ECC "the answer is always 'no'" are claims nobody checked. Keep them out of any sentence that lands (`standing-prompt.md`, "A factual claim must carry its own check").
- **Sources.** The cloned repos may have been cleared from the research session's scratchpad. Re-clone at the HEADs listed in the research document if a quote needs checking.

## Deliverable

For each candidate you take: the verdict, what settled it, and the exact wording and location if it is "add", including the collision the wording names. Report to the owner in this session. Add one line per verdict to the research document's "미해결" section, in Korean, and commit it on this branch.
