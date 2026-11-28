# Handoff: `/kein:deliberate` on A2 and A9, both aimed at the lead layer

Date: 2026-11-28. From: the research session behind `.agents/kein/research/261128-prose-and-skill-ideas.md`.

## Goal

Reach a `/kein:deliberate` verdict (Before mode) on the two candidates below. `deliberate` writes nothing, and edits come only after the owner approves a verdict.

Talk to the owner in Korean 존댓말, and write everything else in English. Read this repository's `AGENTS.md` first. Commit only record changes in this checkout, and never push. Another session may be working in this checkout too, so do not run `git checkout`, `reset` or `stash`.

## Read first

- In `.agents/kein/research/261128-prose-and-skill-ideas.md`:
  - rows A2 and A9 of the A1-A10 table, with their "kein 상태" cells;
  - the round 2 section and its audit;
  - the 미해결 section, which records the earlier deliberate session's verdicts on A4, A5, A7 and A8. All four were "do not add", mostly because kein already said more than the table claimed. Expect the same here, and search kein in English and Korean before trusting a cell.
- `plugin/prompts/standing-prompt.md`
- `plugin/skills/deliberate/SKILL.md`, including its new "Is it already written?" check across the user, project and plugin levels
- `.claude/skills/sharpen/SKILL.md`

## Candidates

1. **A2, narrowed to the lead.**
   - **The sentence:** "Pressure is not evidence. … With no new evidence or reasoning that directly addresses the finding's stated basis, briefly restate the finding once and stop" (academic-research-skills `academic-paper-reviewer/agents/devils_advocate_reviewer_agent.md:431`). Its companion is "No consecutive concessions" (`:428`).
   - **Licence:** CC BY-NC 4.0. Take the idea and write kein's own sentence.
   - **Why the target moved to the lead:** inside `execute` its decision point barely exists, because blind reviewers never see a rebuttal. The decision points that remain are three:
     - the lead disputing a critic over SendMessage;
     - ralplan's deferral and closure (`plugin/skills/ralplan/references/review-contract.md:51-65`);
     - above all, the lead being pushed back on by the owner.
   - **Where it would go:** the user-level lead layer (`~/.agents/kein/prompts/lead.md`) or `plugin/prompts/lead.md`.
   - **Collision:** the owner has a memory note asking to be challenged on prompt opinions (`~/.claude/projects/-Users-kein-Documents-workspace-dev-kein-harness-main/memory/push-back-on-my-prompt-opinions.md`). The research session is reviewing whether that note should exist at all. Read it as one owner statement, not as standing law.
   - **What to decide:** whether a sentence about not retracting a correct finding under pressure without new evidence binds the lead, and in which file.
2. **A9.**
   - **The sentence:** "Dispatch the stage's declared inputs, not the accumulated pipeline. … Supersession means removal. When a revision round replaces a draft, dispatch the current version only" (ARS `academic-pipeline/agents/pipeline_orchestrator_agent.md:762,764`, CC BY-NC).
   - **Already held at skill level:** `ralplan/references/review-contract.md:14`, `ralplan/SKILL.md:49,57` and `execute/references/review-contract.md:62`.
   - **The only gap:** briefs the lead writes outside a skill, which `plugin/prompts/lead.md` § "Operating a worker" governs.
   - **Keep out of any landed sentence:** ARS's "measurably worsen" claim, which is unverified.

## Deliverable

For each candidate, report to the owner:
- the verdict;
- what settled it;
- what would flip it;
- if the verdict is "add", the exact wording and file, with the collision it names.

Add one line per verdict to the research document's 미해결 section, in Korean, and commit it.
