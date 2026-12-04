# `dispatch`: what is still open

## Whether the `standard` and `fast` mappings still fit the current generation

The tiers were set against what DeepSWE showed of the previous generation: `sonnet` was dominated there, and `haiku` is not on any board. Since then Sonnet 5.5 has come within reach of Opus 5.5 on the vendor's own tables and sits third on the Arena agent board, so `standard` = `sonnet` is probably sound now and the earlier worry about it is withdrawn. What is not settled:

- Claude `fast` is `haiku`, which now runs Haiku 5.5 and is on no board. Nothing here says whether it is worth a lane, or whether a low-effort `sonnet` would serve better.
- Codex `standard` is `gpt-6.1-terra` and `fast` is `gpt-6-luna`. Luna's Arena row is rank 25 and Terra was not among the rows read; the operator's impression is that 6-generation luna is rated above terra. Whether `standard` should move off terra is not known.

**Reopen when** a lane on `fast` or `standard` is next judged wrong for its cost or depth.

## The tier table in the skill can drift from the code

`plugin/skills/dispatch/SKILL.md` copies the tier-to-model table that `plugin/agents/*.md` (`model:`) and `plugin/libexec/ocs-ask` / `ocs-team` (`TIER_*`) hold. Nothing checks that they agree. A `kein-dev` check in the style of `check-agents` would diff them.

**Reopen when** a tier's model or effort changes, or the table is found out of date.

## Models with no DeepSWE row

`gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-terra`, `gpt-6-luna`, Haiku, the Claude 5.5 generation and `fable` 5.1 have no DeepSWE row, so the catalog has no effort curve for them. Arena has rows for luna, `opus`, `sonnet` and `fable` and, for sol and astra, rows for their predecessors (gpt-6.1-sol, gpt-6-astra); terra and Haiku are on none of the sources, as `plugin/skills/dispatch/references/models.md` says. The Sonnet 5.5 launch page charts both 5.5 models at every effort (`261201-claude-5-5-effort-curves.md`), but only on the vendor's harness and with no margin.

**Reopen when** DeepSWE publishes any of them.

## Putting a role's tier where the lead sees it

The lead picks a subagent from the agent catalog in its system prompt, which lists a name and a description and not a model. If knowing a role's tier would change the choice, the tier belongs in that role's `description` in `agents/<role>.md`, not in a skill. Not decided.

**Reopen when** a lead picks a role for the wrong cost or depth because it could not see the tier.
