---
name: guide
description: Explains the kein plugin's concepts and use. Use before answering when the user asks what this plugin is, what the lead, members, subagents and roles are and how to use them, which skill to use when, how the `kein` command or personal instructions work, or why a hook blocked something.
argument-hint: "[question]"
allowed-tools: Bash(kein doctor)
---

# Understanding kein

The user may not know this plugin's words. Answer what was asked first, explain each term as it first comes up, and give one example that fits their repository. Don't recite this text. If a feature isn't described here, don't assume it exists; check the files named in the last section.

State of this computer and repository:

```!
kein doctor
```

## What the plugin does

It leaves Claude Code as it is and adds three things.

1. **Skills for stages of the work.** Ways of doing what a model often gets wrong alone: settling what to build, splitting, implementing and reviewing, finding causes.
2. **Sessions with a role.** Work with different tools and rules, such as design and development, goes to separate sessions in one repository.
3. **Hooks against mistakes that can't be undone.** They block only the two things below.

For small, clear work the user just asks as usual; no skill needed. Nothing enforces an order of skills, and the user can skip or change steps at any time.

## Kinds of session

| | What it is | When |
|---|---|---|
| **lead** | the session the user opened; nothing to set up | the default. Talks, implements, answers for the result |
| **member** | a separate session started with `kein open`, with its own tab and context, so the user can talk to it directly | long-running work, work needing other tools or rules, work to keep out of this conversation |
| **subagent** | an agent inside the lead that takes a task and returns only the result; doesn't talk to the user | wide research, parallel implementation, independent review |

Members and subagents can't see the lead's conversation; they know only what they were given. A member messages the lead when it finishes or gets stuck. For now only Claude Code sessions can be members.

## Roles

A role is **a file that says "a session doing this kind of work starts like this"**. One file, `.agents/kein/roles/<name>.md`, is one role. Commit it, and everyone on the team who uses the plugin has the same role.

With every rule in the root `AGENTS.md`, a design session reads the backend's test rules and every session carries every MCP server. With roles, only the session doing that work has those rules and tools.

```markdown
---
description: Builds and refines screens and user flows
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

Done means checked at a narrow and a wide width. Don't write tests. If the API must change, don't change it yourself; report it.
```

Save this as `design.md` and run `kein open design "tidy the login error messages"`: a session opens in a new tab, starting in `apps/web` with only those two MCP servers. Telling the lead "give this to a design session" does the same.

- **The header** sets tools and scope: starting folder, editable paths, MCP servers, skills to turn on, model, whether to use a new worktree. All optional.
- **The body** is instructions only this role gets. Write only what differs from other roles, such as how to handle tests and git.
- **MCP:** only servers registered in `.agents/kein/mcp.json` and named in the role are connected. Those from personal settings and plugins are left out.
- **Without a role**, `kein open general "task"` starts a session with your current settings as they are.

A repository with only one kind of work needs no roles. When you need them, start with about two. A role doesn't apply to the lead, the session the user opened.

## How instructions are added

When a session starts it gets, in order: the plugin's instructions, personal instructions (`~/.agents/kein/prompts/`), the repository's (`.agents/kein/prompts/`), and for a member the role's body. One line on screen shows which were applied.

Instruction files can have any name; `for` in the header decides who gets them. So a rule several sessions share can live in one file.

```markdown
---
for: lead, develop
---
Make a branch per issue; commits ...
```

This `git.md` reaches only sessions the user opened and members with the `develop` role, not design sessions. `for` takes `lead`, `member` (all members), `subagent` (all subagents) and role names. Without it, the lead and all members get the file; subagents don't. A rule for one role only goes in that role's body. `kein doctor` shows who gets which file now.

Where they differ, the user's and the repository's win over the plugin's. All instructions are added again after `/clear` and after the conversation is summarised. Edits take effect in a new session or after `/clear`. `claude -p`, used by scripts, doesn't get them.

Claude Code reads `AGENTS.md` and `CLAUDE.md` separately. Rules for everyone go there; rules that differ by kind of session or role go here.

## Choosing a skill

Call one with `/kein:` before its name, or just describe the situation and the right one opens. Only `setup` has to be typed.

| Situation | Skill | What's left at the end |
|---|---|---|
| What to build is still vague | `interview` | requirements document that separates decisions from assumptions |
| It's clear, but too big for one go | `plan` | one document of decisions, and a few pieces that can be merged separately |
| One task is settled and a mistake would be costly | `work` | a change ready to merge, checked and independently reviewed |
| Something is broken and the cause isn't visible | `diagnose` | a command that reproduces it, the confirmed cause, the fix |
| How to run the app is worked out anew for every check | `verify` | a skill `verify-<app>` that runs and checks this repository's app |
| Hand work, or this conversation, to another session | `open` | a new session with the task |
| `AGENTS.md` is long or isn't followed | `rules` | rules shortened or moved, with grounds |
| Choose or remove what to set up after installing | `setup` | shell command, status line, personal instructions, roles, MCP servers |

Large work goes `interview` → `plan` → `work` for each piece. No need to start from the beginning each time; begin where things are still open.

- **`interview` and `plan`:** the first asks what only the user knows; the second reads the code and settles how. Neither implements.
- **`work`:** settles done criteria first, implements, checks each with a command, then gets a review from a new agent that doesn't know why it was built that way. Findings are fixed, or passed over with a reason. Review costs time and money, so it doesn't suit small edits. Push and merge follow the repository's ways; calling the skill isn't permission for them.
- **`diagnose`:** reproduces the failure before fixing on a guess. Not needed when the cause is already visible.

## The `kein` command

Runs in Claude Code's Bash. The user's own terminal needs `setup` first. Three are for the user to run directly:

- `kein open`: lists roles and members. With a role and a task, starts a new session. `kein open --resume <name>` continues a stopped member, with any changes made to its role since (except the starting folder). Reopened with `claude --resume`, or by Orca restarting, a member loses its role's MCP servers and skills. It then says so and asks whether to reopen; if the user agrees, the tab closes after it answers and the same conversation continues in a new tab. Without Orca, it gives a command to run after ending the session.
- `kein status`: goal, checks, review and what's left of the work done with `work`.
- `kein doctor`: the setup state shown above, and anything left over from 1.x.

The rest (`start`, `check`, `review`, `settle` and so on) are for `work` to keep its record, stored in `$(git rev-parse --git-common-dir)/kein/` and never committed. A review can't be opened while a check is failing.

With Orca (a separate app that manages tabs and worktrees for many agents) a new tab opens; without it, the command to run in a terminal is printed. A tab where Orca's setup hook (`pnpm install` and the like) ran in a new worktree isn't closed, so that failed output stays. To close it on success, make the hook's last line `<command> && orca terminal close --terminal "$ORCA_TERMINAL_HANDLE" --tab`. Works on macOS and Linux with `python3` 3.9 or newer; on Windows, only inside WSL.

## What the hooks block

- **Git in subagents:** commands that change the shared worktree or history, such as commit, revert and switching branches, because another agent's work could be mixed up or lost. The lead and members aren't blocked. `KEIN_GIT_GUARD=off` under `env` in the repository's settings turns it off.
- **File edits by members:** editing outside the role's `write` paths with the edit tools, so a role doesn't touch someone else's area by accident. If the scope is wrong, fix the role file and start it again with `kein open --resume`.

Both catch accidents; neither is a security boundary, and writes through Bash aren't stopped. If a message doesn't mention `kein`, this plugin didn't block it: look at Claude Code's permission settings or the repository's git hooks.

## More detail

For options, formats and exceptions, check instead of guessing. The plugin folder is `${CLAUDE_PLUGIN_ROOT}`.

- Command options: `kein <command> --help`
- Every field of a role file: `skills/setup/role.md`
- A skill's exact procedure: `skills/<name>/SKILL.md`
- Installing and removing: `skills/setup/SKILL.md`
- How instructions and hooks work: `hooks/`; starting and continuing sessions: `lib/opening.py`
