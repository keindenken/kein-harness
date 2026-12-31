# Reference

**English** | [한국어](../ko/reference.md)

This page lists role file fields, the `kein` command, settings, and the files kein reads and writes.

## Role files

A role is `.agents/kein/roles/<name>.md`: a header between `---` lines, then instructions for that role. `lead`, `member` and `subagent` cannot be role names. Every field is optional, and an unknown field is an error. Paths are relative to the repository root, even when `cwd` is set. Separate several values with commas.

| Field | Meaning | If left out |
| :--- | :--- | :--- |
| `description` | What the lead reads when choosing a role | Empty |
| `cwd` | Folder the session starts in | Repository root |
| `write` | Paths it may edit with the edit tools. `*` and `**` work | No limit |
| `mcp` | Servers from `.agents/kein/mcp.json`. No others are connected | None |
| `skills` | Skills you normally keep off that this role turns on. Only those in `~/.claude/skills` and the repository's `.claude/skills` | Your current settings |
| `model`, `effort` | Model and effort for this role | Claude Code's default |
| `worktree` | With `yes`, starting the role requires `--worktree <branch>` or `--here` | `no` |

## Instruction files

Markdown files in `~/.agents/kein/prompts/` and `.agents/kein/prompts/`. The header takes one field, `for`, with any of `lead`, `member`, `subagent` and role names. Without it, the lead and every member get the file.

A session receives, in order: the plugin's instructions, your personal files, the repository's files, and the role's body if it is a member. They are added again after `/clear` and after a conversation is summarised.

## The kein command

It is on the PATH of Claude Code's Bash. `/kein:setup` can add it to your own terminal. `kein <command> --help` lists every option.

These three are useful to run yourself:

| Command | What it does |
| :--- | :--- |
| `kein open [role] [task]` | Starts a session. Without arguments, lists roles and started sessions |
| `kein status` | Summarises the goal, checks and review of the work in this worktree. The text works as a pull request body |
| `kein doctor` | Shows what is set up, who gets which instructions, and what 1.x left behind. It lists roles without checking them; `kein open <role> --print` does that |

Options of `kein open`:

| Option | Meaning |
| :--- | :--- |
| `--name <name>` | Name of the session and its tab |
| `--worktree <branch>` | Use this branch's worktree, creating it if needed |
| `--base <branch>` | Start the new worktree from this branch |
| `--here` | Use the current checkout even if the role asks for a worktree |
| `--in <folder>` | Start in this folder instead of the role's `cwd`. `write` paths inside `cwd` move with it |
| `--issue <number>` | Link a GitHub issue to the new worktree. Needs Orca |
| `--mcp`, `--skills` | Add servers or skills this time only |
| `--model`, `--effort` | Model and effort this time only |
| `--no-lead` | Report to you, not to the session that started it |
| `--print` | Show the settings without starting |
| `--resume [name]` | Continue a started session with its role's settings. Without a name, print the list |
| `--forget <name>` | Remove a stopped session from the list. Claude Code keeps the conversation |

The rest are what `work` uses to keep its record:

| Command | What it records |
| :--- | :--- |
| `kein start` | The goal, done criteria and what to leave alone |
| `kein task` | Work running at the same time, with its paths |
| `kein check -- <command>` | A command and whether it passed. For a mistyped command or an unrelated failure, `kein check --set-aside <reason> -- <command>` takes it out |
| `kein review` | A review being opened. Refused while a check is failing |
| `kein file` | The reviewer's findings |
| `kein settle` | What became of one finding |

## Plugin settings

Change these in `/config`, or under `pluginConfigs` in `~/.claude/settings.json`:

```json
{ "pluginConfigs": { "kein@kein": { "options": { "hud": true, "usage_log": "~/claude-usage.jsonl" } } } }
```

| Option | Meaning | Default |
| :--- | :--- | :--- |
| `hud` | Shows the status line. An existing one stays, with this line above it | `false` |
| `usage_log` | Appends a line of JSON to this file each time 5-hour or weekly usage rises. Must be an absolute path or start with `~/` | Empty: records nothing |

## Environment variables

Set these under `env` in Claude Code's settings, or in the shell that starts it.

| Variable | Effect |
| :--- | :--- |
| `KEIN_GIT_GUARD=off` | Lets subagents run git commands that change shared state, including reverts |
| `KEIN_PROMPTS=1` | Adds the instructions to `claude -p` sessions too, which otherwise get none. Useful for testing them |

## What the hooks block

| Hook | Blocks | Lets through |
| :--- | :--- | :--- |
| Git guard | Subagents running commands such as `commit`, `merge`, `rebase`, `push`, `checkout`, `reset`, `clean` and `stash` in this repository, including its other worktrees | Reading, `add`, creating a branch without switching, and any command from the lead or a member |
| Write guard | Members editing files outside their role's `write` paths with the edit tools | Writes through Bash, and files outside this repository |

A message from either begins with `Blocked by the kein hook`. If that is missing, look at Claude Code's permission settings or the repository's own git hooks.

## Files

| Path | Content | Commit it? |
| :--- | :--- | :--- |
| `.agents/kein/roles/` | Roles | Yes |
| `.agents/kein/prompts/` | Instructions for this repository | Yes |
| `.agents/kein/mcp.json` | MCP servers that roles can name | Yes, with secrets as `${VARIABLE}` |
| `.agents/kein/requirements/`, `.agents/kein/plans/` | Documents from `interview` and `plan`, unless your repository has its own place | Your choice |
| `~/.agents/kein/prompts/` | Your personal instructions | Not in the repository |
| `$(git rev-parse --git-common-dir)/kein/` | Records of work, blocked actions and started sessions | Never: it is inside `.git` |
