# `dispatch`: what is still open

## The `fast` tier's reasoning effort has no measurement behind it

`fast` runs `gpt-6-luna` at xhigh because DeepSWE's pass@1 by effort made xhigh the point past which cost grew faster than score. DeepSWE measures intelligence on long engineering tasks, and `fast` roles do work such as repository search, so its collapse at low and medium (luna: 2% and 11%) says nothing about whether a lower effort holds on a task that is easy for luna. Token and step counts do not carry over either: they shrink toward what the task needs once it is easy, so the gap to a larger model may be small.

Needed: explore-shaped cases of graded difficulty under `dev/eval/cases/`, run at luna's efforts, recording accuracy, wall-clock time, tokens and steps. First check how hard the real `explore` calls are, since "easy for luna" is an assumption: a large repository with ambiguous names makes search hard too.

**Reopen when** the cases exist, or when `gpt-6-luna` is added to DeepSWE.

## Whether the `standard` and `fast` mappings still fit the current generation

The tiers were set against what DeepSWE showed of the previous generation: `sonnet` was dominated there, and `haiku` is not on any board. Since then Sonnet 5.5 has come within reach of Opus 5.5 on the vendor's own tables and sits third on the Arena agent board, so `standard` = `sonnet` is probably sound now and the earlier worry about it is withdrawn. What is not settled:

- Claude `fast` is `haiku`, which is the 4.5 generation and on no board. Nothing here says whether it is worth a lane, or whether a low-effort `sonnet` would serve better.
- Codex `standard` is `gpt-5.6-terra` and `fast` is `gpt-6-luna`. Luna's Arena row is rank 25 and Terra was not among the rows read; the operator's impression is that 6-generation luna is rated above terra. Whether `standard` should move off terra is not known.
- Whether Claude can set a subagent's reasoning effort. The renderer's comment says no (`dev/libexec/render-agents`) and has not been re-checked against the current Claude Code. If it can, `sonnet` at a chosen effort becomes a cheaper `standard`.

**Reopen when** a lane on `fast` or `standard` is next judged wrong for its cost or depth, or a Claude Code release notes an effort field on subagent definitions.

## The tier table in the skill can drift from the code

`plugin/skills/dispatch/SKILL.md` copies the tier-to-model table that `plugin/agents/*.md` (`model:`) and `plugin/libexec/ocs-ask` / `ocs-team` (`TIER_*`) hold. Nothing checks that they agree. A `kein-dev` check in the style of `check-agents` would diff them.

**Reopen when** a tier's model or effort changes, or the table is found out of date.

## Models with no DeepSWE row

`gpt-6.1-sol`, `gpt-6-luna`, Haiku, the Claude 5.5 generation and `fable` 5.1 have no DeepSWE row, so the catalog has no effort curve for them. It has the vendor's launch numbers for the two 5.5 models and Arena rows for all of them but Haiku, which say how they rank and not where their effort curve flattens.

**Reopen when** DeepSWE publishes any of them.

## Putting a role's tier where the lead sees it

The lead picks a subagent from the agent catalog in its system prompt, which lists a name and a description and not a model. If knowing a role's tier would change the choice, the tier belongs in that role's `description` in `agents/<role>.md`, not in a skill. Not decided.

**Reopen when** a lead picks a role for the wrong cost or depth because it could not see the tier.
