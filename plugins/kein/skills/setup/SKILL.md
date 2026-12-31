---
name: setup
description: Sets up what's needed after installing kein, such as running kein in a shell, status line, MCP servers for documentation and web search, personal instructions for every repository, and a repository's roles. Also cleans up what 1.x left behind, checks the state, or removes the setup.
argument-hint: "[status | remove]"
disable-model-invocation: true
allowed-tools: Bash(kein doctor), Bash(echo *)
---

# Set up kein

All of it is optional; the plugin works as soon as it's installed. Show the user the state below and ask once which of the missing things to do. With `status`, only check.

Edit files in the home folder or repository only after showing the change and getting approval. Don't overwrite existing files.

```!
kein doctor || echo "Could not run kein. It needs python3 3.9 or newer."
```

If `python3` is older than 3.9, the hooks and `kein` don't work: first tell the user how to fix that.

## Moving from 1.x

If the state above shows `Left over from 1.x`, ask whether to clean that up before anything else. Show what was found and what you'd do in one go, and get approval. If the user still uses 1.x (`kein-legacy`) in other repositories, clean up only this repository's files.

- **`lead.md`, `worker.md` and files such as `worker.rust.md` in personal or repository instructions:** put a header at the top, `for: lead` in the lead's and `for: subagent` in the worker's (in 1.x a worker was a subagent). Replace a 1.x header (`disable-in-toss`). Lines pointing to `ocs` or 1.x skills (`execute`, `ralplan` and so on) have no counterpart in 2.0: propose deleting or changing them. 1.x doesn't read files that have `for`.
- **Status line:** delete `~/.claude/kein/onboard/` first, then `~/.claude/kein/hud.json`. If Orca's `claude-statusline.sh` holds the block, take out only the lines from `# >>> kein hud wrapper` to `# <<< kein hud wrapper end`; the rest is Orca's. To keep a status line, turn it on under "Status line" below.
- **Rule links:** delete only the link, not the file it points to.

Other files in `~/.claude/kein/` may be work records from 1.x. Show what is there and ask separately. Also look for `ocs` and 1.x skill names in the repository's `AGENTS.md` and role files, and report them.

When done, run `kein doctor` again and check nothing is left.

## Running kein in a shell

It already runs inside Claude Code. Only needed if the user wants to type `kein open` in a terminal.

Copy [scripts/kein-launcher](scripts/kein-launcher) as `kein` into a personal folder on PATH (such as `~/.local/bin`). Don't link to the plugin's own `kein`: updates change the folder and break the link. If the plugin wasn't installed from a marketplace, write the plugin folder's real path in `SOURCE` in the copy.

No personal folder on PATH: propose adding one. If another command called `kein` exists, don't overwrite it; tell the user.

## Status line

Can show model and effort, folder and branch, context, and 5-hour and weekly usage in the terminal's status line. Off by default. An existing status line stays, with this line added above it. It also shows where a terminal app takes over the `statusLine` setting.

To turn it on, tell the user to switch on kein's "Status line" in `/config`, or with approval add it to `pluginConfigs` in `~/.claude/settings.json`. The key is the plugin's full name as shown by `claude plugin list`.

```json
{ "pluginConfigs": { "kein@<marketplace>": { "options": { "hud": true } } } }
```

If they want a record of usage, put a file path in `usage_log`; each increase adds a line of JSON. On Claude Code versions without plugin modules, neither does anything.

## MCP servers for documentation and web search

The plugin doesn't bring MCP servers. These two are often useful for coding, so explain what they are and ask whether to install them. Don't ask if `claude mcp list` already has them or one that does the same job.

- **context7:** finds current documentation for libraries and frameworks. Useful for APIs that changed after the model was trained.
- **exa:** searches the web and reads pages. Not needed if Claude Code's own web search is enough.

Tell the user that both are outside services: search terms go to those companies, and heavy use may need an account or payment. Register only what they choose.

```sh
claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp
claude mcp add --scope user --transport http exa "https://mcp.exa.ai/mcp?tools=web_search_exa,web_fetch_exa"
```

Role sessions don't get servers from personal settings. If a role needs one, register it in `mcp.json` below too.

## Personal instructions

Files in `~/.agents/kein/prompts/` are added after the plugin's instructions in every repository. They don't reach sessions a script reads, such as `claude -p`. In a repository's `.agents/kein/prompts/` they apply to that repository only. Name files freely after their content; the `for` header says which sessions get them.

```markdown
---
for: lead, member
---
Keep answers short.
```

| In `for` | Sessions that get it |
|---|---|
| `lead` | sessions the user opened |
| `member` | every session started with `kein open` |
| a role name | sessions started with that role |
| `subagent` | every subagent |

Without `for`, the lead and every member get it. Don't copy a shared rule into several files.

Ask the user about things that are the same in every repository, such as the language to talk in, how to report and commit habits, and write only what they answer. How to talk concerns lead and members alike, so leave out `for`. Nothing to put in: don't create a file.

## A repository's roles

Only needed when one repository holds work with different tools, folders, tests or git habits, such as design and development.

1. Create `.agents/kein/roles/<role>.md`. Start with about two. The format is in [role.md](role.md).
2. Register the MCP servers to share out in `.agents/kein/mcp.json`, in the same format as `.mcp.json`, with secrets as `${ENVIRONMENT_VARIABLE}`. A role session gets only servers registered here and named in its role, not those in the root `.mcp.json`, personal settings or plugins.
3. If the root `CLAUDE.md` pulls in other files with `@`, warn that a role session starting in a subfolder stops once at an approval prompt.
4. Check with `kein open <role> --here --print` that the folder, MCP servers and skills are what you meant.

To move rules from root instructions into roles, use `kein:rules`.

## Git in subagents

A hook blocks subagents from git commands such as commit and revert in a shared worktree. If the repository uses subagents that also commit, tell the user it can be turned off with `"KEIN_GIT_GUARD": "off"` under `env` in `.claude/settings.json`. That file applies to everyone using the repository, and it also allows commands such as revert.

## Removing

With `remove`, find what this skill can create, show it, and delete only what the user picks.

- **`kein`:** only a file that contains `kein launcher`.
- **Status line:** this plugin's entry in `pluginConfigs`. The file written by `usage_log` is the user's record: ask separately.
- **context7, exa:** `claude mcp remove --scope user <name>`. The user may have registered them without this skill: ask.
- **Personal instructions, roles, `mcp.json`:** written by the user. Show the content and ask separately.
- **`KEIN_GIT_GUARD`:** only that line under `env`.
- **Work records:** in `$(git rev-parse --git-common-dir)/kein/` of each repository. They hold the tasks and checks of sessions started with `kein open`.

The user removes the plugin itself in `/plugin`. Its hooks can fail in open sessions, so tell them to open new sessions afterwards.
