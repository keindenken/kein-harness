# kein-harness

**A Claude Code harness that makes its agents show their evidence**: for a review finding, for a rule added to a prompt, for a belief about how the runtime behaves.

**English** | [한국어](README.ko.md)

> [!NOTE]
> **This page and `docs/` describe 1.x, now named `kein-legacy`.** Its successor, 2.0, takes the name `kein` and lives in [`plugins/kein/`](plugins/kein/). It is lighter, its instructions are in Korean for now, and its own documentation is not written yet.

Most agent harnesses grow by adding: more personas, more rules, more reminders. kein goes the other way. It is a small set of skills and roles held together by mechanisms that refuse unsupported claims, so that you can hand a change off, walk away, and trust what comes back.

## What makes it different

**A review finding blocks only by quoting what it breaks.** In `/kein-legacy:execute`, a reviewer that wants to stop a task must quote the clause of that task's completion condition the finding defeats, and the run's state checks that the clause is really there. Severity does not decide acceptance. A critical bug outside the task becomes a task of its own instead of holding this one hostage, and a minor gap that defeats the condition still blocks.

**With `--review task`, every correction gets a fresh pair of eyes.** The fix after a blocked round is reviewed by a newly spawned, independent reviewer that has not seen the earlier attempt; unless the run is `--primed`, the reviewer that raised the block may check the correction but cannot approve it. The default, `--review final`, accepts each task on the lead's own re-run of its verification and reviews the whole change in the final audit.

**What is not fixed is written down, with the reason.** A finding the run chooses not to fix stays in the receipt next to why. This is from one of kein's own runs on this repository:

```json
{
  "claim": "The run ledger records verification and review times in the future: round-minute values the lead wrote rather than clock reads ...",
  "evidence": "Final audit pass 3 compared the ledger's observed_at and reviewed_at against the clock ...",
  "carried_because": "Rewriting them means reopening each affected task ... a fresh review round apiece with no change to any code, which buys a truer ledger and nothing in the product. Carrying it is how the receipt records the stamps honestly instead.",
  "blocks": null
}
```

**Rules have to earn their place.** For each rule proposed for a standing prompt or a skill, and each already written, `/kein-legacy:deliberate` asks who consumes it, what good output it would forbid, what mechanism makes it work, and how to switch it off. When a rule that is already written keeps being broken, it steers the fix to a hook or a check rather than more prose.

**Beliefs about the runtime are looked up, not remembered.** The companion plugin `kein-findings` keeps recorded measurements of how Claude Code, Codex, Orca, hooks and subagents actually behave, each with the versions it was measured on and the command that reproduces it. A session looks a belief up before it designs on it.

**You are asked at the start and told at the end.** `/kein-legacy:fsd` interviews you, waits for your approval, then plans and executes without asking anything more. Its final message lists every decision it could not take safely.

**Workers cannot go around the lead.** A hook refuses a subagent's attempt to change git state, or to start workers of its own beyond read-only lookups. The lead, your main session, owns git and decides who verifies what.

## Who it is for

kein fits work you want done properly rather than quickly: a change you will hand off and read later, a plan you want challenged before anything is built, a repository whose agent instructions you want to keep short and true.

It is more than you need for a one-line fix, and it is not a persona catalogue. Its reviews and audits spend tokens on purpose. If you want speed over a second opinion, a plain Claude Code session is the better tool.

## Quick start

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

Then, in a new Claude Code session:

```
/kein-legacy:onboard apply
```

To confirm the install, ask Claude to run `ocs doctor` in that session; `ocs` is on the PATH of Claude's Bash tool, not of your terminal. A user-scope install turns the plugin on everywhere until you switch it off per project. [Getting started](docs/en/getting-started.md) covers per-project enabling, the other install modes, verifying the install, updating and uninstalling.

You need Claude Code and `python3` 3.9 or newer. Orca, the Codex CLI and the Antigravity CLI are optional, and each unlocks the parts listed in [Getting started](docs/en/getting-started.md#requirements).

## A typical flow

Shape the work with you, then build it:

```
/kein-legacy:interview "add a --json flag to the export command"
/kein-legacy:ralplan
/kein-legacy:execute
```

The interview asks one question at a time and writes approved requirements to `.agents/kein/requirements/`. `ralplan` writes a plan and has an independent architect and critic review it. `execute` works through the plan task by task, accepts each on the lead's re-run of its verification, and has the whole change audited at the end; `--review task` adds an independent review of every task and a blind re-review after each blocked round.

Or hand it off and read the result later:

```
/kein-legacy:fsd "add a --json flag to the export command"
```

Everything a run decides lives in the repository under `.agents/kein/`, so another session, or another vendor's agent through `ocs ask` and `ocs team`, can pick it up.

## What is in the box

- **Skills** for the work itself (`interview`, `plan`, `ralplan`, `execute`, `fsd`, `paralplan`, `toss`, `cancel`), for evidence and prompt hygiene (`research`, `diagnose`, `review`, `deliberate`, `instructions`, `standing-prompt`, `handoff`), and for setup and other vendors (`onboard`, `guide`, `cleanroom`, `generate-verify-skill`).
- **15 role subagents**: eight read-only (analysis, review, tracing, documentation research) and seven that write (implementation, planning, tests, docs, design), each on a `deep`, `standard` or `fast` model tier.
- **Layered prompts**: the lead and the workers get separate standing prompts, built from the plugin core, your user-wide layer and the project's layer.
- **`ocs`**, the bridge to other vendors: `ocs ask` puts a question to Codex or Antigravity as a read-only role, and `ocs team` runs a supervised, write-capable Codex worker through Orca.
- **Hooks** that guard the lead's ownership and report a background shell left running too long.
- An optional statusline HUD inside Orca.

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
| [Contributing](docs/en/contributing.md) | Working on the harness itself, and which directories are installed |

## License

[MIT](LICENSE)
