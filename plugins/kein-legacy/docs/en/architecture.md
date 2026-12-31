# Architecture

**English** | [한국어](../ko/architecture.md)

This page explains how the repository is laid out and why. It is for people who change the harness, or who want to know why it behaves as it does. For installing it, see [Getting started](getting-started.md). For the commands, files and hooks it exposes, see the [reference](reference/cli.md).

## Repository layout

```
.agents/kein/          run state and work products, resolved by `ocs state-dir`
.agents/docs/          reference documentation the agents keep reading
agents/                the role library, SOURCE. One file per role: a vendor-neutral
                       frontmatter (`description`, `tier`, `sandbox_mode`), then the body
dev/                   tools that build and check the harness (`kein-dev`); never shipped
docs/                  documentation people read about 2.0 and kein-findings; this page and
                       the other 1.x pages are in plugins/kein-legacy/docs/
README.md
.claude-plugin/
  marketplace.json     the marketplace, at the root because that is the only place
                       `plugin marketplace add` looks. Its entries point at folders
                       under `./plugins/`, and an install copies one directory.
plugins/kein/          the 2.0 harness, a separate codebase this page does not cover
plugins/kein-findings/ the second plugin, kein-findings: one skill and one command
                       (`findings`), enabled at user scope. See "Findings" below.
plugins/kein-legacy/   everything Claude Code loads. The symlink points HERE,
                       not at the repository root.
  .mcp.json            two hosted MCP servers the harness expects, context7 and
                       exa, both keyless at their public tier
  .claude-plugin/
    plugin.json        manifest. `name` is the only required field; component
                       paths are omitted on purpose so the default directories
                       below are auto-discovered and the manifest never drifts
                       as components are added
  agents/              subagent markdown files, rendered      -> kein-legacy:<name>
  skills/              <name>/SKILL.md                        -> /kein-legacy:<name>
                       standing-prompt/ is the rule for editing agent instructions
  workflows/           workflow scripts; the directory exists and is empty today
  hooks/hooks.json     the hook registrations, and the scripts they run
  prompts/             lead.md and worker.md, the cores of the standing prompts
  hud/                 the statusline renderer, the block that puts it in front
                       of Orca's, and the repair the hook runs
  bin/                 ON the Bash tool's PATH while enabled. `ocs` only.
  libexec/             ocs subcommands, OFF PATH. `ocs-<name>` -> `ocs <name>`
    lib/               sourceable shell and Python shared by more than one subcommand
  agents.json          the role library's manifest, rendered alongside
```

The hook registrations are listed in the [configuration reference](reference/configuration.md#hooks), and the skills in the [skills reference](reference/skills.md).

### Why `plugins/kein-legacy/` is the source root

`plugins/kein-legacy/` is the source root, and everything above it is not shipped. The split exists because a plugin folder is loaded whole: with the repository root serving as the plugin, `README.md` and the entire `.agents/` state tree were part of what Claude Code loaded.

Artifacts still land at the repository root rather than inside `plugins/kein-legacy/`, because `ocs state-dir` resolves through the session's project directory, or `git rev-parse --show-toplevel`, and is unaffected by where the plugin sits.

### The role library and the render

The role library at `agents/` is the source, one file per role. `plugins/kein-legacy/agents/` is what `kein-dev render-agents` produces from it under Claude's frontmatter, where `tier` becomes a `model:` and an `effort:` (the role's entry in the tier source, `plugins/kein-legacy/libexec/lib/tiers.sh`, wins over the tier's `effort`), and a `read-only` `sandbox_mode` becomes `disallowedTools:`. Edit the library, not the render.

There is no second rendered copy for the other vendor. `ocs ask` and `ocs team` strip the frontmatter at dispatch and hand the body over, because that block is Claude's translation of a role and not the role itself, and the two bodies were byte-identical for as long as both existed. The facts the frontmatter was translated from are not recoverable from it, which is why the render also writes them to `plugins/kein-legacy/agents.json`. `ocs` reads `sandbox_mode` from it to refuse a write-capable role through a one-shot, and `tier` to pick a model.

Drift is therefore one question: does `plugins/kein-legacy/agents/` still equal what the renderer produces? `kein-dev check-agents` answers it by re-rendering into a scratch directory and diffing. No hash is recorded anywhere. One used to be, and `ocs ask` and `ocs team` checked it before spending anything on inference, because the library lived in a Codex home outside the repository and a machine without that home had no way to re-render. A hash answers "has this moved" where the source is out of reach. The source is in the repository now, and a re-render says what moved and to what.

### Why the standing-prompt rule is a skill that a hook asks for

A plugin cannot ship rules, since they are not a plugin component. The rule for editing agent instruction files used to be a file, `prompts/standing-prompt.md`, that reached agents through a link `/kein-legacy:onboard` made in the config home, and that delivery loaded the whole rule whenever an agent merely read an `AGENTS.md`, `CLAUDE.md` or `SKILL.md`, and once only, far from the edit it governs in a long session. The rule is now the skill `kein-legacy:standing-prompt`, and a `PreToolUse` hook refuses the first edit of such a file until the agent has invoked it, so the rule arrives at the edit, for the lead and for each subagent on its own. The refusal names the skill and no path, because a file's path differs by install mode and version. The list of files the hook holds is `hooks/standing-prompt-paths.txt`.

### Findings: a second plugin at user scope

`kein-findings` ships from `plugins/kein-findings/` in the same marketplace. It holds one skill, `kein-findings:findings`, and one command on the Bash PATH, `findings` (`where`, `list`, `check`). The skill fires when an agent is about to rely on a belief about how an agent runtime behaves, lists the recorded measurements one claim per line, and reads only the ones that bear on the question.

It is a separate plugin because its enable scope differs. `kein-legacy` is enabled per project and never alongside oh-my-claudecode, while a measurement of how Claude Code or Codex behaves is wanted in any project. So it is on everywhere.

The findings themselves are not in the plugin, because the plugin ships to everyone and the findings are one person's. A machine without a findings root gets exit 3 from `findings where` and an empty `findings list`, which is how the skill knows to say nothing. The store is a flat directory with a fixed frontmatter, and `findings check` rejects anything else, which is what keeps the store from growing an index or a taxonomy. Keeping the store in git lets the skill commit what it records. The format is in the [CLI reference](reference/cli.md#findings), and how well the skill's description fires is measured in `.agents/docs/skills/findings/`.

## How the plugin is loaded

Three loading modes exist. They differ on one axis that matters during development: does Claude Code read the plugin in place, or copy it into the cache?

| Mode | Load | Edits live? | Scope |
| :--- | :--- | :--- | :--- |
| **skills-dir** | symlink at `~/.claude/skills/kein-legacy` | yes, in place | discovered globally, enabled per project |
| `--plugin-dir <path>` | CLI flag | yes, in place | one session |
| marketplace install | `plugin marketplace add` + `install` | no, copied to the cache | every session |

### skills-dir

The symlink points at the `plugins/kein-legacy/` directory:

```sh
ln -s <repo>/plugins/kein-legacy ~/.claude/skills/kein-legacy
```

Any folder under a skills directory that holds a `.claude-plugin/plugin.json` is loaded as `<name>@skills-dir` on the next session, with no marketplace and no install step, and it is discovered in place rather than copied into the plugin cache. The symlink keeps the repository where it is while satisfying that rule. `claude plugin list` shows it as `kein-legacy@skills-dir` with `Status: loaded`. To remove it, delete the symlink; nothing else is registered anywhere.

`--plugin-dir` is useful for loading a variant into one session without disturbing the symlinked copy.

### Marketplace

On another machine, the marketplace path is the one that works from the GitHub address:

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

The first command clones the whole repository under `~/.claude/plugins/marketplaces/kein`. The second copies only `plugins/kein-legacy/` into the cache, which is the tree that `CLAUDE_PLUGIN_ROOT` names in that session. New commits reach that machine through `claude plugin marketplace update kein` followed by `claude plugin update kein-legacy@kein`, and only once the version has moved (see the next section). A machine that should track main as it lands uses the symlink instead.

### The version trap

Marketplace installs are cache-copied and gated on the version string. With `version` set in `plugin.json`, new commits alone do not reach an installed user: the cached copy is kept until the version is bumped. The field is harmless for skills-dir, which loads in place. If the harness ships through a marketplace while under active development, either bump the version every time or drop the field so that the git commit SHA is used instead. This repository keeps the field and bumps it with the `bump-version` skill; see [Contributing](contributing.md#releasing).

### Discovery and activation

Discovery and activation are separate layers, and only the second one is per project.

Discovery is global and has no project-level equivalent. A folder under a user skills directory is what gets registered. The same folder under a project's `.claude/skills/` is not discovered as a plugin. That was measured: a probe plugin planted at `<project>/.claude/skills/probe/.claude-plugin/plugin.json` never appeared in `claude plugin list`.

Activation is where projects differ, through `enabledPlugins`. The recommended setup is an inverted default: put `"kein-legacy@skills-dir": false` in `~/.claude/settings.json`, so the harness is off everywhere, and let each project that wants it opt in. This is a setup choice, not something every machine has; a `--scope user` marketplace install, for one, writes `"kein-legacy@kein": true` there. Each checkout of this repository opts itself in through its own `.claude/settings.local.json`, which is not committed. A project that wants the harness for everyone who clones it puts the same entry in a committed `.claude/settings.json`:

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

Opting in is one line, so any other project can take the harness the same way.

The reason for opt-in over opt-out is that a globally live harness reaches projects that never asked for it: `kein-legacy:` subagents were dispatched inside an unrelated project simply because the plugin was loaded there. Off-by-default also makes a skill-absent control arm possible, which an always-loaded plugin would quietly contaminate.

To validate the manifests:

```sh
claude plugin validate plugin
claude plugin validate plugins/kein-findings
```

## The bridge CLI

`plugins/kein-legacy/bin/ocs` is the single entry point on PATH. Subcommands are executables at `plugins/kein-legacy/libexec/ocs-<name>`, and the first `#:` comment line in each is its summary in `ocs help`. Keeping them out of `bin/` stops every subcommand from also becoming a bare shell command, since every file in `bin/` is on the Bash PATH wherever the plugin is enabled.

The commands that build and gate the harness answer to `dev/kein-dev` instead, from `dev/libexec/<name>`. They are split off by audience. `ocs help` is a surface an agent reads mid-task, and `render-agents` overwrites generated artifacts, so an agent doing work has no reason to see them.

The whole `dev/` tree sits outside `plugins/kein-legacy/` because a plugin folder is installed wholesale, and anything under `plugins/kein-legacy/bin/` would additionally become a bare command wherever the plugin is enabled, which would put the maintenance commands back in front of every agent by another route. Nothing under `ocs` reaches into `dev/`, and nothing under `ocs` needs the role library either: a dispatch reads the render it ships with.

### The three roots

`kein-dev` exports three roots:

- `KEIN_ROOT` is the plugin these commands read and write.
- `KEIN_REPO_ROOT` holds what is not shipped, including the role library they render from.
- `KEIN_DEV_ROOT` is `dev/` itself, and is how a subcommand reaches a sibling without assuming it was copied along with the plugin. `eval` builds a variant arm out of an arbitrary older commit, whose `plugins/kein-legacy/` has no development tooling in it at all.

`kein-dev` has no `CLAUDE_PLUGIN_ROOT` fallback, because it runs from a clone and never from an installed plugin.

### Where state goes

`ocs state-dir [<sub>]` resolves `<repo>/.agents/kein/<sub>`, falling back to the config home when no repository is in scope. The resolution order is in the [CLI reference](reference/cli.md#ocs-state-dir), and the layout in the [configuration reference](reference/configuration.md#state-directory).

State is in the repository and not in a vendor's config home, because a run started from Claude should be resumable from Codex. A ledger parked under `~/.claude` is invisible to half the harness. It is under `.agents/` and not a `.kein/` of its own, because that is already the vendor-neutral namespace at both the project and home level. It is not under `.agents/docs/`, since that tree is for reference documentation and not the output of a work session.

The harness keeps its writes to a small set: loading a skill resolves its state directory, which creates `runs/<x>` through `ocs state-dir`, `ocs team` creates its run directory and report, and `ocs home-run` records a pane's home Run outside the repository. `runs/` is transient and worth adding to a project's `.gitignore`. `requirements/`, `plans/`, `handoff/` and other deliverables are records and worth keeping. `retros/` holds the retrospective each completed `/kein-legacy:fsd` run leaves behind.

## Asking another vendor

`ocs ask` and `ocs team` are the two halves of one bridge to another vendor's CLI. Their flags are in the [CLI reference](reference/cli.md#ocs-ask); this section gives the reasons for their shape.

### ask: advisory and read-only

`ask` assembles exactly the role prompt, a blank line, and the task, with the user-wide and project worker layers between them when those exist. It injects no repository instructions. It cannot know whether a repository's conventions bear on a given question, and the caller can, so the caller puts them in the brief.

Only the read-only roles are available, because a write-capable role reached through a bare one-shot would let a remote vendor edit the worktree with no workflow around it.

The Antigravity provider runs `agy -p`, which has no read-only mode of its own: by default it approves file edits and shell writes in print mode. The measurements recorded in `plugins/kein-legacy/libexec/ocs-ask` found that plan mode returned an implementation plan instead of an answer, and that a deny rule on the file tool left `touch` working, because a file rule does not reach the shell. So `ocs ask` runs it under a macOS seatbelt profile that denies every write except agy's own state and temp, with agy's own terminal sandbox off (a nested seatbelt fails every command) and its file tool's writes denied by rule. That is why Antigravity needs `sandbox-exec`, runs on macOS only, and refuses a workspace that lies inside one of the profile's writable roots. `ocs team` does not take Antigravity.

### team: a supervised, write-capable teammate

`team` covers exactly the write-capable roles that `ask` refuses. It composes a vendor terminal carrying the harness's own launch arguments, hands it to Orca as a supervised worker, and blocks until Orca's completion signal arrives. Orca owns the run, task, dispatch, completion and recovery, and none of that is reimplemented.

What the command owns is the execution environment, because Orca's own agent launch takes one global command per vendor and so cannot vary it per lane. The model comes from the role's tier, the vendor home is the pinned vanilla one, and the sandbox is the narrowest setting that can both write in the worktree and reach Orca to report. It refuses, before any worker, Orca Run or worktree is created, when the worktree has no trust record in that home, since an untrusted directory stops the agent at a prompt that the brief would be typed into. With `--worktree new` it checks the main worktree the lane would branch from, so a refusal leaves no worktree behind.

The worker writes its report to a file and the command prints that path. That file is the deliverable. This launch path gets no transcript hook, so a report the worker wrote on purpose replaces one that the tooling would have scraped.

One invocation is one worker, and it blocks. Several lanes come from backgrounding several invocations, and the recorded run directory means nothing is lost when no one is waiting.

`--worktree` decides where the worker writes, and defaults to the current directory. Backgrounded lanes that share one worktree share every file in it, so each lane wants `--worktree new` unless they are meant to collide. That creates an Orca-managed worktree through `orca worktree create`, which runs the project's setup hook and so leaves the worker able to run gates, rather than landing in a tree with no dependencies. An absolute path reuses an existing worktree instead. The run directory follows the worker, because `workspace-write` is scoped to the tree it holds, and a report path outside that tree is one the worker cannot write.

### The pinned vendor home

The provider runs with `CODEX_HOME` pinned to the operator's plain Codex home and never inherited, so that a one-shot advisory call does not pick up lead tuning from another Codex home. `KEIN_CODEX_HOME` overrides it. That home is pinned for its credentials and carries much more, so both bridges launch with `codex_vanilla_args` (`plugins/kein-legacy/libexec/lib/vendor-home.sh`): plugins, apps, every MCP server the home declares, memories and the notifier are off, and the comment there records the measurement behind each. Two things still reach a worker: the home's `hooks.json`, which Orca needs to see a worker go idle, and the home `AGENTS.md`, which no config key separates from the repository's. `KEIN_CODEX_VANILLA=off` launches with the home as it is. `dev/kein-dev check-codex-vanilla` re-checks the plugin, app and MCP half against the local Codex.

### Recording a lane

`--trace` on `ocs ask` writes the assembled prompt, the invocation and the response under the state directory's `runs/ask/`. On `ask` it is the only persistence there is, since without it nothing is written anywhere. That is why the `ralplan` and `execute` skills require it on every cross-vendor lane: the trace is what makes that lane's verdict recoverable after the fact. Treat it as required wherever a verdict has to outlive the session, and not as a debug flag.

`ocs team` has no such flag. It creates its run directory and copies the role prompt whether or not anyone asked, so the marginal cost of also recording the spec, the launch environment and the Orca handles is a few small files. What they hold is the only record of which home, model and sandbox a lane actually received, and a record that depends on remembering a flag is precisely the failure that argument names. That argument is the one in the `execute` skill's lane reference, which drops a requirement for the lead to record a vendor Executor's vendor, model and home, because `ocs team` already records them by mechanism and not through a lead who can forget. The material is written as each piece becomes known and not once the lane succeeds, so a lane that dies early still leaves what it got that far with.

The original requirements for the bridge are in [the ask-bridge requirements](../../../../.agents/kein/requirements/260803-kein-ask-bridge.md).

## Claude subagents

`kein-dev render-agents` turns each role into a subagent under its canonical name, so `kein-legacy:critic` and `kein-legacy:executor` exist alongside the rest. The `sandbox_mode` in the role's frontmatter becomes the tool restriction: `read-only` becomes `disallowedTools: Write, Edit, NotebookEdit`, and `workspace-write` gets no restriction. The full table is in the [agents reference](reference/agents.md#read-only-translation-on-claude).

The restriction is a denylist and not a `tools:` allowlist, because the constraint is "must not mutate", and an allowlist would need re-enumerating every time a read-only tool is added, which is the kind of rule that quietly goes stale.

**The translation is not exact.** Codex enforces read-only in its sandbox. Claude has no subagent equivalent, so only the mutating tools are removed. Bash stays, because these roles are required to run diagnostics, tests and history inspection, and taking that away would break the role instead of bounding it. Shell-level read-only is therefore prompt-enforced on Claude and not tool-enforced.

### Model routing

The role's frontmatter carries a vendor-neutral `tier`, which each renderer maps onto its own lineup. The mapping table is in the [agents reference](reference/agents.md#model-tiers), and the mapping itself is one file, `plugins/kein-legacy/libexec/lib/tiers.sh`, which `render-agents`, `ocs ask` and `ocs team` all read. The tiers follow the per-role model choice of oh-my-claudecode 4.15.7 and not a fresh judgement.

Routing lives in configuration, where the runtime model, effort and sandbox are set separately from the prompt. A model is never named inside prompt prose, so the role prompts do not name one.

The Codex side carries a wrinkle that the Claude side does not. Codex's models default to `low`, `low` and `medium` reasoning effort for `deep`, `standard` and `fast` respectively, so `deep` and `standard` would arrive below `fast` unless effort is set explicitly. `ocs ask` and `ocs team` therefore name an effort for every tier: `medium` for `deep`, `high` for `standard`, `medium` for `fast`, and `medium` when `--model` comes with no `--effort`, since a tier's effort was chosen for that tier's model. `deep` is `medium` because the launch post for its model reports better results on hard tasks with fewer output tokens. `standard` is `high` because its model's predecessor lost a large share of its score at `medium` on DeepSWE. `fast` is `medium` because that tier is for light work. The Claude side sets effort in the render instead: every role carries one, because a subagent on a model other than the lead's runs at that model's default and not at the lead's level. The defaults follow the 5.5 generation's launch-table curves, where Opus peaks at `medium` on FrontierCode, and `medium` to `high` is Sonnet's largest step on FrontierCode and CursorBench and a large one everywhere. Roles that review or hunt for gaps run at `high` whatever their tier says, through `CLAUDE_ROLE_EFFORT` in the same file.

### Sharing names with oh-my-claudecode

These are oh-my-claudecode's agent names too. Namespacing separates `kein-legacy:executor` from `oh-my-claudecode:executor`, but the prose that drives delegation is not namespaced: a repository instruction saying "route code to `executor`" is ambiguous while both plugins are enabled. Keep them apart per project with `enabledPlugins` in that project's `.claude/settings.json` and do not rely on the namespace.
