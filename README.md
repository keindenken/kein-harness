# kein-harness

**A light Claude Code harness**: skills for the parts of the work a model tends to get wrong on its own, sessions that carry a role, and hooks that stop only the mistakes you cannot undo.

**English** | [한국어](README.ko.md)

> [!NOTE]
> This describes 2.0, in beta. Its skills and prompts are written in Korean for now. The previous version is still here as `kein-legacy`; see [Coming from 1.x](#coming-from-1x).

## Install

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

You need `python3` 3.9 or newer on macOS or Linux (on Windows, inside WSL). In a new session, `/kein:setup` goes through the optional parts: the `kein` command in your own shell, a status line, personal prompts, roles and MCP servers. Nothing else has to be set up.

## Skills

Ask for small, clear work as usual. Reach for a skill when the situation matches, or just describe it and Claude opens the right one. No step is enforced.

| Situation | Skill |
| :--- | :--- |
| What to build is still vague | `/kein:interview` |
| It is clear, but too big to merge at once | `/kein:plan` |
| One piece of work where a mistake would cost a lot | `/kein:work` |
| Something is broken and the cause is not visible | `/kein:diagnose` |
| Every check of the app starts with finding out how to run it | `/kein:verify` |
| Another session should take this | `/kein:open` |
| `AGENTS.md` is too long, or is not followed | `/kein:rules` |
| Set up, check or remove the optional parts | `/kein:setup` |
| How does this plugin work? | `/kein:guide` |

`work` settles what done means, implements, checks each point with a command, and has the whole change reviewed by an agent that does not know why it was written that way.

## Sessions with a role

Design and backend work need different tools and rules. Put each in a role file at `.agents/kein/roles/<name>.md`:

```markdown
---
description: Builds and refines the screens
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

Done means checked at a narrow and a wide width. Do not change the API; report what it needs.
```

`kein open design "tidy the login error messages"` then starts a separate session in that folder, with those servers and those rules only. With [Orca](https://github.com/stablyai/orca) it opens in a new tab; without it, `kein` prints the command to run.

Rules several sessions share go in `.agents/kein/prompts/` for one repository, or `~/.agents/kein/prompts/` for all of yours. A `for: lead, design` line at the top of a file says who gets it.

## What the hooks stop

- A subagent changing git state in the checkout it shares with others.
- A role session editing files outside its `write` folders.

These catch accidents. They are not a security boundary.

## The other plugin

`kein-findings` holds recorded measurements of how Claude Code, Codex, Orca, hooks and subagents behave, each with the version it was measured on. Install it with `claude plugin install kein-findings@kein --scope user`; [Findings](docs/en/guides/findings.md) explains it.

## Coming from 1.x

1.x was also called `kein`, so updating it brings you 2.0, which is a rewrite. To stay on 1.x:

```sh
claude plugin uninstall kein@kein --scope user
claude plugin install kein-legacy@kein --scope user
```

Its skills are then called `/kein-legacy:<name>`. The pages under [docs/](docs/README.md) describe 1.x.

If you move to 2.0, the first session names what 1.x left behind, and `/kein:setup` cleans it up with you. The part that changes behaviour is prompt files: add a `for:` line to the files you keep in `.agents/kein/prompts/` and `~/.agents/kein/prompts/`. 2.0 gives a file without one to the lead and every role session, whatever its name: use `for: lead` in `lead.md` and `for: subagent` in `worker.md`.

## License

[MIT](LICENSE)
