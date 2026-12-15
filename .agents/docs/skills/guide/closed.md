# `guide`: closed

This folder was `.agents/docs/skills/dispatch/` until the `dispatch` and `role-prompts` skills became the `guide` skill on 2026-12-16. Records below that say `dispatch` or `plugin/skills/dispatch/` name the skill as it was on their date; its text now lives in `plugin/skills/guide/references/dispatch.md` and `models.md`.

## Whether Claude can set a subagent's reasoning effort — closed 2026-12-01

It can. A plugin subagent's frontmatter `effort` applies, also on a model other than the lead's, and with no field a subagent on another model runs at that model's own default rather than the lead's level (finding `261201-plugin-subagent-effort-field-applies`, Claude Code 2.1.333). The render now gives every role an `effort`: `deep` medium, `standard` high, `fast` medium, with `analyst`, `architect`, `code-reviewer` and `critic` at high in their own frontmatter, from the curves in `261201-claude-5-5-effort-curves.md`.

## The `fast` tier's reasoning effort has no measurement behind it — closed 2026-12-04

Closed 2026-12-04 by the owner's decision, which needs no measurement. The xhigh setting was an experiment in using `gpt-6-luna` as an executor above its weight class; the `fast` tier's job is light work such as `explore`, so medium is the intended effort. Haiku 5.5, the Claude `fast` model, gets more expensive than Sonnet at high on some work when raised to xhigh, which made raising the tier's effort a poor trade. The item's premise, that `fast` runs luna at xhigh, had been false since 21743f9, the merge that replaced the per-tier efforts read off DeepSWE (high, xhigh, xhigh) with one default effort; `plugin/skills/dispatch/references/models.md` (luna: use it for light work, and never at low effort on hard tasks) agrees with the decision.

`fast` runs `gpt-6-luna` at xhigh because DeepSWE's pass@1 by effort made xhigh the point past which cost grew faster than score. DeepSWE measures intelligence on long engineering tasks, and `fast` roles do work such as repository search, so its collapse at low and medium (luna: 2% and 11%) says nothing about whether a lower effort holds on a task that is easy for luna. Token and step counts do not carry over either: they shrink toward what the task needs once it is easy, so the gap to a larger model may be small.

Needed: explore-shaped cases of graded difficulty under `dev/eval/cases/`, run at luna's efforts, recording accuracy, wall-clock time, tokens and steps. First check how hard the real `explore` calls are, since "easy for luna" is an assumption: a large repository with ambiguous names makes search hard too.

**Reopen when** the cases exist, or when `gpt-6-luna` is added to DeepSWE.

## The tier table in the skill can drift from the code — closed 2026-12-04

Closed 2026-12-04 by the owner's decision: the mapping has one source, `plugin/libexec/lib/tiers.sh`, and the path-scoped rule `.claude/rules/tier-source.md` names the prose that restates it, with no check that compares them.

`plugin/skills/dispatch/SKILL.md` copies the tier-to-model table that `plugin/agents/*.md` (`model:`) and `plugin/libexec/ocs-ask` / `ocs-team` (`TIER_*`) hold. Nothing checks that they agree. A `kein-dev` check in the style of `check-agents` would diff them.

**Reopen when** a tier's model or effort changes, or the table is found out of date.
