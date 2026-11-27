# kein-harness

A Claude Code plugin harness: skills that carry work from an idea to an audited change, role subagents, and a bridge to other vendors' CLIs.

**English** | [한국어](README.ko.md)

## What it is

`kein` is a Claude Code plugin. It gives a Claude Code session 14 skills that run as slash commands (`/kein:interview`, `/kein:plan`, `/kein:ralplan`, `/kein:execute`, `/kein:fsd` and others), 16 role subagents (`kein:executor`, `kein:critic`, `kein:architect` and others), a set of hooks, and one command-line tool, `ocs`.

The skills are built around a lead and its workers. The lead is your main session: it talks to you, owns git, and decides who verifies what. A worker is any agent the lead dispatches, either a Claude subagent or a session of another vendor's CLI. The harness gives the lead and the workers separate standing prompts, so a rule meant for one does not reach the other.

`ocs` is the bridge to other vendors. `ocs ask` puts a question to Codex or Antigravity as a read-only role, and `ocs team` runs a supervised, write-capable Codex worker through Orca. A second, separate plugin, `kein-findings`, keeps recorded measurements of how agent runtimes behave so that a session can look a belief up before it relies on it.

## Features

- Interview, plan, execute: `/kein:interview` turns a vague idea into approved requirements, `/kein:plan` and `/kein:ralplan` write an implementation plan (RALPLAN adds an independent architect and critic gate), and `/kein:execute` carries a plan through implementation, review, correction and a final audit.
- Unattended end-to-end runs: `/kein:fsd` chains the three stages after your approval of the interview and asks nothing until its final summary, and `/kein:fsd-handoff` starts that run in a fresh Orca worktree.
- 16 role subagents: nine read-only roles (analysis, review, tracing, search) and seven write-capable roles (implementation, planning, tests, docs, design), each on a `deep`, `standard` or `fast` model tier.
- Lead and worker prompts in layers: a plugin core, then your user-wide layer, then the project's layer.
- Cross-vendor workers: `ocs ask` and `ocs team` hand work to Codex (and, for `ask`, Antigravity) under the same role definitions.
- Guard hooks: a subagent cannot change git state or start workers of its own, and a background shell left running for a long time is reported to you.
- Project state in the repository: requirements, plans, handoffs and reports are written under `.agents/kein/`, so another vendor working in the same repository can pick them up.
- An optional statusline HUD inside Orca, configured by `/kein:onboard`.
- Research, prompt hygiene and handoff skills: `/kein:research`, `/kein:deliberate`, `/kein:instructions`, `/kein:role-prompts`, `/kein:handoff`.

## Requirements

- Claude Code.
- `python3` 3.9 or newer on PATH. The hooks and most of `ocs` run under it, and a hook that cannot start fails silently. `/kein:onboard` checks for it.
- Orca, optional. `/kein:fsd-handoff` and the statusline HUD need Orca installed. `ocs team` and the pane binding that lets workers mail the lead also need Orca's orchestration turned on (Settings > Experimental).
- Codex CLI, optional. It is needed for `ocs ask codex` and `ocs team codex`.
- Antigravity CLI (`agy`), optional. It is needed for `ocs ask antigravity`, which runs on macOS only.

## Quick start

Install from the marketplace this repository publishes:

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

A user-scope install turns the plugin on in every project you open, until you switch it off where you do not want it (see [Getting started](docs/en/getting-started.md#enable-it-per-project)). Start a new Claude Code session in a project and run the machine setup, then confirm the harness loaded:

```
/kein:onboard status
/kein:onboard apply
/kein:ping
```

```sh
claude plugin list
```

Then ask Claude to run `ocs doctor` inside the session. `ocs` is on the PATH of Claude's Bash tool, not of your own terminal.

`/kein:ping` answers `kein: pong (skills-dir, loaded in place)`. The parenthetical is fixed text and appears whatever the install mode. `claude plugin list` shows whether the plugin is loaded. `ocs doctor` prints the plugin root it resolved, how many components it found and whether Orca is `missing`, `down` or `ready`. Its `CLAUDE_PLUGIN_ROOT` line reads unset even when everything works, because the Bash tool is not given that variable.

The harness is designed to be on only in the projects that opt in. [Getting started](docs/en/getting-started.md) covers per-project enabling, the other install modes, the version trap in marketplace installs, updating and uninstalling.

## A typical flow

For work that should be shaped with you before anything is built:

```
/kein:interview "add a --json flag to the export command"
/kein:ralplan
/kein:execute
```

The interview asks one question at a time and writes approved requirements to `.agents/kein/requirements/`. RALPLAN writes a plan to `.agents/kein/plans/` and has an independent architect and critic review it. Execute works through the plan task by task, with independent review and a final audit.

For work you want to hand off and read the result of later:

```
/kein:fsd "add a --json flag to the export command"
```

You take part in the interview and its approval, then `fsd` runs plan and execute without further questions and ends with a summary of what was done and which decisions it could not take safely. [Workflows](docs/en/guides/workflows.md) walks through each skill.

## Documentation

Each page below is in `docs/en/`. Korean translations are in `docs/ko/` with the same file names, and [docs/README.md](docs/README.md) lists both.

| Page | What it covers |
| :--- | :--- |
| [Getting started](docs/en/getting-started.md) | Install modes, per-project enabling, onboarding, verifying, updating, uninstalling |
| [Concepts](docs/en/concepts.md) | Lead and worker, prompt layers, roles and tiers, state directory, hooks, lanes |
| [Workflows](docs/en/guides/workflows.md) | Using the skills together, from interview to execute and fsd |
| [Cross-vendor workers](docs/en/guides/cross-vendor.md) | `ocs ask` and `ocs team`, Codex and Antigravity lanes |
| [Customizing](docs/en/guides/customizing.md) | Prompt layers, per-project enabling, coexistence with oh-my-claudecode, HUD, hooks, environment variables |
| [Findings](docs/en/guides/findings.md) | The `kein-findings` plugin and its store |
| [Skills reference](docs/en/reference/skills.md) | Every skill, its arguments and what it writes |
| [Agents reference](docs/en/reference/agents.md) | Every role, its tier and whether it can write |
| [CLI reference](docs/en/reference/cli.md) | `ocs` subcommands and flags |
| [Configuration reference](docs/en/reference/configuration.md) | Environment variables, files and settings |
| [Architecture](docs/en/architecture.md) | How the plugin is laid out and loaded, and why |
| [Contributing](docs/en/contributing.md) | Working on the harness itself |

## Repository layout

```
plugin/            the kein plugin: skills, hooks, prompts, ocs, the rendered agents
plugin-findings/   the kein-findings plugin
agents/            the role library, the source that plugin/agents/ is rendered from
dev/               commands for building and checking the harness (kein-dev), not installed
docs/              these documents
.claude-plugin/    the marketplace manifest
.agents/           this repository's own state and reference notes for agents
AGENTS.md          instructions for agents working in this repository
```

Only `plugin/` and `plugin-findings/` are installed. [Architecture](docs/en/architecture.md) explains the split.

## Contributing

Read [Contributing](docs/en/contributing.md) before changing a role, a skill or a prompt. Roles are edited in `agents/` and re-rendered, not edited in `plugin/agents/`.

## License

[MIT](LICENSE)
