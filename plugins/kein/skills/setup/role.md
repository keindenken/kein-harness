# Role file

Goes in `.agents/kein/roles/<role>.md`. Every field is optional. Paths are relative to the repository root, even with `cwd` set.

```markdown
---
description: Builds and refines screens and user flows
cwd: apps/web
write: apps/web, docs/design
mcp: chrome-devtools
---

Done means checked at a narrow and a wide width. If the API must change, don't change it yourself; report what it needs.
```

```markdown
---
description: Implements and fixes the server and API
write: services, packages
mcp: postgres
model: opus
effort: medium
worktree: yes
---

Update the tests for the behaviour you change, and merge through a PR.
```

| Field | Meaning | If left out |
|---|---|---|
| `description` | what the lead reads when choosing a role | empty |
| `cwd` | folder the session starts in | repository root |
| `write` | paths it may edit; `*` and `**` work | no limit |
| `mcp` | servers registered in `.agents/kein/mcp.json`. Servers from personal settings and plugins that aren't named here are left out too | none |
| `skills` | of the skills you normally keep off, the ones to turn on for this role. Only names in `~/.claude/skills` and the repository's `.claude/skills` | current settings |
| `model`, `effort` | this role's model and effort | Claude Code's default |
| `worktree` | with `yes`, starting it requires `--worktree <branch>` or `--here` | `no` |

`write` catches mistakes with the edit tools. It doesn't stop writes through Bash.

The body holds what is particular to this role in tools, folders, tests and git. Rules shared with other roles or the lead go in one file in `.agents/kein/prompts/`, with the sessions that get it, e.g. `for: lead, develop`. Leave out advice on doing the work well.
