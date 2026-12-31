# Getting started

**English** | [한국어](../ko/getting-started.md)

This page takes you from installing kein to finishing one change with it, and covers updating and removing it.

## Requirements

- Claude Code
- `python3` 3.9 or newer
- macOS or Linux. On Windows, use it inside WSL.
- A git repository, for new sessions and for the record of your work

[Orca](https://github.com/stablyai/orca), an app that manages terminal tabs and worktrees for agents, is optional. With it, a new session opens in its own tab. Without it, kein prints the command for you to run in another terminal.

## Install

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

`--scope user` turns it on in every repository. To have it in one repository only, run the second command there with `--scope project`, which writes to the settings your team shares, or `--scope local`, which stays on your computer. For a team, run the first command with `--scope project` too, so the shared settings also say where the plugin comes from.

The installer may mention options that are not set yet. Both are optional.

Open a new Claude Code session. You should see this line when it starts:

```text
kein: Applied lead instructions.
```

If you have instruction files, their names follow in parentheses.

## Finish one change

Ask for small, clear work the way you always have. When a mistake would cost more, use `work`:

```text
/kein:work Let support staff refund part of an order
```

Claude settles what done means, implements it, and runs a command for each point. Then an agent that has not seen the conversation reviews the whole change. Claude checks each finding against the code, fixes it or records why not, and reports to you.

To see the record at any time, ask Claude to run `kein status`. It shows the goal, the checks with their results, and what became of each review finding.

You do not have to remember the skill names. Describe the situation, and Claude opens the one that fits. [Skills](skills.md) explains how to choose.

## Set up the optional parts

```text
/kein:setup
```

It shows what is in place, asks which of these you want, and shows every change before making it.

| Part | What it gives you |
| :--- | :--- |
| `kein` in your terminal | Run `kein open` yourself. Inside Claude Code it already works. |
| Status line | Model, folder and branch, context, and 5-hour and weekly usage |
| Personal instructions | Rules that follow you into every repository, such as how to report |
| Roles | Sessions with their own tools and rules. See [Sessions and roles](sessions-and-roles.md) |
| MCP servers | context7 for library documentation and exa for web search. Both are outside services that receive the search terms. |

`/kein:setup status` only checks. If something seems wrong, start there.

## Update

```sh
claude plugin marketplace update kein
claude plugin update kein@kein --scope user
```

Use the scope you installed with, then open a new session.

## Remove

Run `/kein:setup remove` first if you set up any optional part. It shows what it finds and deletes only what you pick. Then:

```sh
claude plugin uninstall kein@kein --scope user
```

Use the scope you installed with, and open new sessions afterwards, because sessions that were already open can still try to run the removed hooks.

Your own files stay: roles and instructions in `.agents/kein/`, personal instructions in `~/.agents/kein/`, and the records inside `.git/kein/`. Delete them yourself if you no longer want them. `claude plugin marketplace remove kein` drops the marketplace, which `kein-findings` also comes from.
