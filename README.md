# kein-harness

**A light harness for Claude Code.** It helps with the parts of the work a model tends to get wrong alone, gives a session the tools and rules of its role, and stops two kinds of accident.

Use it when a mistake in a change would cost you, when jobs are too big or vague to start on, or when one repository holds work that needs different tools. For small edits, plain Claude Code is enough.

**English** | [한국어](README.ko.md)

> [!NOTE]
> This describes 2.0, in beta. If you used the previous version, see [Coming from 1.x](#coming-from-1x).

## Install

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

You need `python3` 3.9 or newer on macOS or Linux (on Windows, inside WSL). Open a new session and it works. `/kein:setup` offers optional parts, such as a status line and personal instructions.

## What it looks like

Take a small shop whose code can only refund an order in full, and ask for one thing:

```text
/kein:work Let support staff refund part of an order. Several partial refunds on one order should be possible.
```

Claude first settles what done means, then implements, runs the checks, and hands the change to a reviewer who has not seen the conversation. This is the record it kept, as `kein status` prints it:

```text
# partial-refunds

Support staff can refund part of a paid order, several times, up to its total

Done when
- Several partial refunds on one order are each recorded; the order becomes refunded once they reach the total
- A refund that is zero, negative, not whole cents, or above what is left raises RefundError and leaves the order unchanged
- revenue() counts a partly refunded order as its total minus its refunds

Do not touch
- Full refunds, the unpaid-order error, the order dict shape and the existing status values

## Checks
- passed: python3 -m unittest (0.0s)

## Review
- reviews submitted: 1
```

The request never mentioned revenue. Left alone, a partly refunded order would have kept counting in full. Claude's report also lists what it decided for you and what it left out, such as recording who made each refund.

## Skills

Ask for small, clear work as usual. When a situation below matches, call the skill or just describe the situation. No order is enforced.

| Situation | Skill | What you have at the end |
| :--- | :--- | :--- |
| What to build is still vague | `/kein:interview` | Requirements that keep decisions apart from assumptions |
| It is clear, but too big to merge at once | `/kein:plan` | Decisions, and pieces that can each be merged alone |
| One change where a mistake would cost a lot | `/kein:work` | A checked and reviewed change |
| Something is broken or fails now and then, and the cause is not visible | `/kein:diagnose` | A way to reproduce it, the cause, and the fix |
| Every check of the app starts with finding out how to run it | `/kein:verify` | A skill that runs and checks your app |
| Another session should take this | `/kein:open` | A new session that has the task |
| `AGENTS.md` is too long, or is not followed | `/kein:rules` | Fewer rules, each with a reason |

`/kein:setup` manages the optional parts, and `/kein:guide` answers questions about the plugin. [Skills](docs/en/skills.md) follows a larger job from interview to finished work.

## Sessions with a role

Design and backend work need different tools and rules. Describe each in a file such as `.agents/kein/roles/design.md`:

```markdown
---
description: Builds and refines the screens
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

Done means checked at a narrow and a wide width. Do not change the API; report what it needs.
```

Register the servers named in `mcp` in `.agents/kein/mcp.json` ([how](docs/en/sessions-and-roles.md#register-its-mcp-servers)), or leave the line out. Then tell Claude "give this to a design session". A separate session starts in that folder with only those MCP servers and those extra rules. With [Orca](https://github.com/stablyai/orca) it opens in a new tab; without it, you get a command to run. [Sessions and roles](docs/en/sessions-and-roles.md) explains the rest.

## What the hooks stop

- A subagent changing this repository's git state, for example by committing, reverting or switching branches
- A role session editing files in the repository outside its `write` folders with the edit tools

They catch accidents and are not a security boundary.

## Documentation

- [Getting started](docs/en/getting-started.md): install, first change, update, remove
- [Skills](docs/en/skills.md): which one to use when
- [Sessions and roles](docs/en/sessions-and-roles.md): tools and rules for each kind of work
- [Reference](docs/en/reference.md): fields, commands, settings and files
- [Design](docs/en/design.md): why it is built this way
- [Findings](docs/en/findings.md): `kein-findings`, a separate plugin for recording how agent runtimes really behave

## Coming from 1.x

1.x was also called `kein`, so updating it brings you 2.0, a rewrite. Its first session names what 1.x left behind, and `/kein:setup` helps you clean it up. A `for:` line now decides who gets an instruction file; [Move from 1.x](docs/en/getting-started.md#move-from-1x) shows how, and how to stay on 1.x as `kein-legacy`.

## License

[MIT](LICENSE)
