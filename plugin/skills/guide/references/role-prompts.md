---
name: role-prompts
description: Use to find where the lead's and the worker's standing prompts come from, where a user-wide or project rule for a role belongs, or which prompt is in effect in a session.
argument-hint: "[lead | worker]"
---

# Role prompts

CLAUDE.md and AGENTS.md are read by both the lead (the main session) and its workers (subagents). Content only the lead needs reaches the workers too. The kein harness lets content for the lead be read by the lead alone, and content for a worker by workers alone.

The `SessionStart` hook puts the lead prompt in place, and the `SubagentStart` hook puts the worker prompt in place.

## Paths and order

`<role>` is `lead` or `worker`. The three files are joined in this order.

| Order | Path |
| :--- | :--- |
| 1. Base | `plugin/prompts/<role>.md` |
| 2. User-wide | `~/.agents/kein/prompts/<role>.md` |
| 3. Project | `<project>/.agents/kein/prompts/<role>.md` |

- The user-wide and project prompts are optional and skipped when absent.
- They live under `.agents/` because they are vendor-neutral, so another vendor's harness can read the same files.
- A rule for every project goes in the user-wide prompt, and a rule for one project goes in that project's.
- `plugin/prompts/` is the base prompt that ships with the plugin, so personal rules do not go there.

## Where it applies

- Interactive sessions and their subagents only. A headless run such as `claude -p` gets none.
- A worker of another vendor, started by `ocs ask` or `ocs team`, receives the user-wide and project prompts without the base prompt. Write those two without Claude-specific wording.

## Environment variables

| Variable | Effect |
| :--- | :--- |
| `KEIN_LEAD_PROMPT=<file>` / `KEIN_WORKER_PROMPT=<file>` | Replace that role's base prompt with another file. Give an absolute path or one starting with `~/` |
| set to `none` | Turn off all of that role's prompts |

Set them in one of two places.

- The `env` block of a `settings.json`: `~/.claude/settings.json` for the user, `.claude/settings.json` for a project, or `.claude/settings.local.json` for a project and only you.
- `export` in the shell before launching `claude`.

```json
{ "env": { "KEIN_WORKER_PROMPT": "none" } }
```

A changed value takes effect from the next session start.
