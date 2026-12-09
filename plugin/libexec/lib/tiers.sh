# The one source for the tier-to-model and tier-to-effort mapping, and for the auto-compact window of Claude roles.
# `ocs ask` and `ocs team` source this file; `dev/libexec/render-agents` and `dev/eval/run.py` read it through `dev/libexec/lib/tiers.py`.
# It holds only comment lines, blank lines and `NAME='value'` assignments, one per line, and the Python reader refuses anything else, so this file cannot grow logic the renderer does not see.
# Prose that restates a value here is listed in `.claude/rules/tier-source.md`, which loads when this file is read in this repository.

# The canonical role manifest states a vendor-neutral tier and never a model, so each vendor maps it.
# Without a mapping a lane inherits whatever model the operator has set in their own config, which makes a lane's model a property of the machine rather than of the harness; the first cross-vendor conformance run showed it, when a reply came back as the operator's default and only looked correct because the default happened to match.

# The tier of a lane with no role.
# Claude's `general-purpose` inherits the lead's model, and the lead runs deep.
GENERAL_TIER='deep'

# The Claude half, read by `render-agents`.
CLAUDE_DEEP_MODEL='opus'
CLAUDE_STANDARD_MODEL='sonnet'
CLAUDE_FAST_MODEL='haiku'

# Every rendered role carries an effort, because without one a subagent on a model other than the lead's runs at that model's own level and never at the lead's (Haiku 5.5 ran at its default medium under a high lead, measured on 2.1.333); on the lead's model it would take the lead's level, so a role's depth would depend on who launched it.
# deep is medium because Opus 5.5 peaks there on FrontierCode and gains little past it elsewhere.
# standard is high because medium to high is Sonnet 5.5's largest step on FrontierCode and CursorBench and a large one everywhere, and past high only Terminal-Bench keeps climbing.
# fast has no measurement and keeps the medium it already ran at.
# The curves are in `.agents/docs/skills/dispatch/261201-claude-5-5-effort-curves.md`.
CLAUDE_DEEP_EFFORT='medium'
CLAUDE_STANDARD_EFFORT='high'
CLAUDE_FAST_EFFORT='medium'

# Roles that review or hunt for gaps run at high whatever their tier says, as `role=effort` pairs separated by spaces.
# They used to carry `effort: high` in their own frontmatter, which put one fact in two places; `render-agents` refuses that line in this repository's role library now.
CLAUDE_ROLE_EFFORT='analyst=high architect=high code-reviewer=high critic=high'

# Every rendered role caps its auto-compact window at this many tokens, because each API call re-reads the whole context; empty writes no `autoCompactWindow` line.
CLAUDE_AUTOCOMPACT_WINDOW='400000'

# The Codex half, used by `ocs ask` and `ocs team` alike.
# Codex defaults to low effort for sol and terra and medium for luna, so `deep` and `standard` roles would arrive at a lower effort than `fast`, the opposite of what the tier asks for; every tier below therefore names its effort.
CODEX_DEEP_MODEL='gpt-6.2-sol'
CODEX_STANDARD_MODEL='gpt-6.1-terra'
CODEX_FAST_MODEL='gpt-6-luna'

# Codex effort per tier, set by the owner on 2026-12-04.
# deep is medium: the GPT-6.2 Sol launch post reports better results on hard tasks with fewer output tokens, and gives no per-effort curve for sol; 10e56ee's reading that sol-5.6 loses 8 points at medium is from the previous generation.
# standard is high: terra-5.6 fell from 54% at high to 35% at medium on DeepSWE (10e56ee), and `plugin/skills/dispatch/references/models.md` advises raising its effort; the GPT-6.1 Terra launch post reports strong results at medium on Agents' Last Exam and OSWorld and its coding results at max.
# fast is medium: it is for light work such as `explore`, and luna is the light-work model.
CODEX_DEEP_EFFORT='medium'
CODEX_STANDARD_EFFORT='high'
CODEX_FAST_EFFORT='medium'

# The effort an explicit `--model` runs at when no `--effort` comes with it, in `ocs ask` and `ocs team` alike.
# A tier's effort was chosen for that tier's model, so it applies only when the model also comes from the tier.
CODEX_EXPLICIT_MODEL_EFFORT='medium'

# The Antigravity half (`agy`), read by `ocs ask` only.
# Its model names carry the thinking level, so the three tiers can differ by effort on one model where Codex differs by model, and `agy` gets `--effort` only when the caller passes one.
# These are the Flash models the operator's account can reach today, chosen so the bridge can be exercised end to end; replace them when a Pro-class model is available.
AGY_DEEP_MODEL='gemini-3.8-flash-high'
AGY_STANDARD_MODEL='gemini-3.8-flash-medium'
AGY_FAST_MODEL='gemini-3.8-flash-low'
