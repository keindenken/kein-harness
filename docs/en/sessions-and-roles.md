# Sessions and roles

**English** | [한국어](../ko/sessions-and-roles.md)

A role lets one repository hold kinds of work that need different tools and rules. This page explains the kinds of session, how to write a role, and how to share rules between sessions.

If your repository has only one kind of work, you do not need roles.

## Three kinds of session

| Kind | What it is | Use it for |
| :--- | :--- | :--- |
| **Lead** | The session you open yourself | Almost everything. It talks with you, implements, and answers for the result |
| **Member** | A separate session started with `kein open`, which you can also talk to directly | Long work, or work that needs other tools or rules |
| **Subagent** | An agent inside a session that returns only its result | Wide research, independent review, implementation in parallel |

Members and subagents cannot see the lead's conversation. They know what they were given and what is in the repository. A member sends the lead a message when it finishes or gets stuck.

## Write a role

Suppose design work needs Figma and a browser, and should stay out of the API. Create `.agents/kein/roles/design.md`:

```markdown
---
description: Builds and refines the screens
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

Done means checked at a narrow and a wide width. Do not change the API; report what it needs.
```

The header sets where the session starts, which files it may edit and which MCP servers it gets. The body is given only to sessions with this role, so write what differs from the rest of the repository and leave general advice out. Every field is optional; [Reference](reference.md#role-files) lists them.

Commit the file. Everyone on the team who uses the plugin then has the same role.

### Register its MCP servers

A role gets only the servers it names, and only from `.agents/kein/mcp.json`. The format is that of `.mcp.json`:

```json
{
  "mcpServers": {
    "figma": { "type": "http", "url": "https://mcp.figma.com/mcp" },
    "chrome-devtools": { "command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"] }
  }
}
```

Write secrets as `${ENVIRONMENT_VARIABLE}` and set the variable where Claude Code starts; kein does not warn when it is missing. Servers from your personal settings, plugins and the root `.mcp.json` are left out of role sessions, which keeps each session's tools few.

## Start a session

Tell Claude "give this to a design session", or run the command yourself:

```sh
kein open design "Tidy the login error messages"
```

Typing it in your own terminal needs `/kein:setup` first. A session started that way has no lead, so it reports to you in its own conversation. Some variations:

```sh
kein open                                         # list roles and started sessions
kein open general "Look into the slow test suite" # no role, your current settings
kein open design --worktree login-errors "..."    # in a separate worktree and branch
kein open design --print                          # show the settings without starting
```

After writing a role, run `kein doctor`: it reports a missing server, skill or folder. `--print` shows what one session would get. Do not run the command it shows, because its settings files are written only when the session really starts.

Use `--worktree` when the new session will edit code at the same time as another. A new worktree starts from the default branch and has no uncommitted files or installed dependencies.

## Continue a session

```sh
kein open --resume <name>
```

This starts a stopped member again with the same conversation, and applies changes made to its role since then, except the starting folder.

If a member is reopened another way, such as with `claude --resume` or because Orca restarted, it lacks its role's MCP servers and skills. It tells you so and asks whether to reopen itself. Reply "reopen it".

## Share rules between sessions

Rules for everyone belong in `AGENTS.md` or `CLAUDE.md`. Rules for one role belong in that role's body. For anything between the two, put a file in one of these folders:

- `.agents/kein/prompts/` for one repository
- `~/.agents/kein/prompts/` for all of yours

Name the file after its content. The `for` line decides who gets it:

```markdown
---
for: lead, design
---
Make a branch per issue, and put the issue number in the commit message.
```

| In `for` | Who gets the file |
| :--- | :--- |
| `lead` | Sessions you open |
| `member` | Every session started with `kein open` |
| a role name | Sessions with that role |
| `subagent` | Every subagent, including the plugin's reviewers |
| nothing | The lead and every member |

Edits take effect in a new session or after `/clear`. When rules disagree, yours and your repository's win over the plugin's. `kein doctor` shows who gets which file.

These files do not reach `claude -p`, because a script reads its output.

## What the write paths do

A member that tries to edit a file in this repository outside `write` with an edit tool is stopped and told to raise it with you or the lead. If the paths are wrong, fix the role file and run `kein open --resume <name>`.

This prevents accidents. It does not stop a write made through Bash, so do not rely on it for security.
