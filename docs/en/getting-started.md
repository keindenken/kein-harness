# Getting started

**English** | [한국어](../ko/getting-started.md)

This page takes you from nothing installed to a Claude Code session with the `kein` harness loaded and set up. It also covers the other install modes, updating and uninstalling.

## Requirements

- Claude Code.
- `python3` 3.9 or newer on PATH. The hooks and most of `ocs` run under it. A hook that cannot start fails without blocking anything, so the git guard, the spawn guard and the prompt layers go quiet with nothing saying so. `/kein:onboard` checks for it.
- Orca, optional. `/kein:toss` and the statusline HUD need Orca installed. `ocs team` and the pane binding that lets a worker's mail reach the lead also need Orca's orchestration turned on (Settings > Experimental). `ocs doctor` reporting `ready` only means Orca answers `orca status`; it does not check that setting.
- Codex CLI, optional, for `ocs ask codex` and `ocs team codex`. Antigravity CLI (`agy`), optional, for `ocs ask antigravity`, which runs on macOS only.

## Install

There are three ways to load the plugin. They differ in whether Claude Code reads the plugin where it lies or copies it into its cache.

| Mode | How it loads | Edits to the plugin | Use it for |
| :--- | :--- | :--- | :--- |
| Marketplace install | `claude plugin marketplace add` and `claude plugin install` | Not seen until you update, because the plugin is copied into a cache | Using the harness |
| Symlink into `~/.claude/skills/` | A symlink to the repository's `plugin/` directory | Seen at the next session, because it is read in place | Developing the harness |
| `--plugin-dir <path>` | A flag on `claude` | Seen at the next session, for that one session only | Trying a variant without touching the other two |

### Marketplace install

This is the mode for anyone installing from GitHub.

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

The first command clones the repository's marketplace. The second copies only `plugin/` into Claude Code's plugin cache, and that copy is what a session loads. `--scope` takes `user`, `project` or `local`; see [Enable it per project](#enable-it-per-project) for why you may prefer a narrower scope than `user`.

### Symlink for in-place development

Clone the repository, then link its `plugin/` directory, not the repository root, into your skills directory:

```sh
ln -s <repo>/plugin ~/.claude/skills/kein
```

A folder under a user skills directory that holds `.claude-plugin/plugin.json` is loaded as `kein@skills-dir` at the next session, with no marketplace and no install step. Check with `claude plugin list`, which should list `kein@skills-dir` with `Status: loaded`. To remove it, delete the symlink; nothing else is registered anywhere.

A folder under a project's own `.claude/skills/` is not discovered as a plugin this way.

### Load for one session

```sh
claude --plugin-dir <repo>/plugin
```

### The version trap in marketplace mode

A marketplace install is copied into a cache and is gated on the `version` string in the plugin's manifest. New commits alone do not reach an installed copy: the cached copy is kept until the version is bumped. If you install from the marketplace and then pull newer commits without a version change, you keep the old plugin. [Architecture](architecture.md) has the detail. The symlink and `--plugin-dir` modes are not affected, because they read in place.

## Enable it per project

Discovery is global, but activation is per project, through `enabledPlugins` in a Claude Code settings file. The harness is designed to be off by default and on in the projects that opt in.

The reason is that a plugin that is live everywhere reaches projects that never asked for it. In the maintainer's use, `kein:` subagents were dispatched inside an unrelated project simply because the plugin was loaded there. Off by default also keeps a control arm clean when you compare behavior with and without the harness.

In the symlink mode, turn it off for every project in `~/.claude/settings.json`, then on in each project that wants it, in that project's `.claude/settings.json`:

```json
{ "enabledPlugins": { "kein@skills-dir": false } }
```

```json
{ "enabledPlugins": { "kein@skills-dir": true } }
```

In marketplace mode the plugin's id is `kein@kein`, so the same key is `"kein@kein"`. A project can enable `kein` only if it is installed on the machine.

Note that `claude plugin install kein@kein --scope user` writes `"kein@kein": true` into `~/.claude/settings.json`. The harness is then on in every project until you flip that entry to `false` and enable it only where you want it. Installing with `--scope project` instead of `--scope user` keeps the install to one project.

Do not enable `kein` in a project that also runs oh-my-claudecode. Both define agents with the same names; see [Customizing](guides/customizing.md#coexisting-with-oh-my-claudecode).

## Onboard the machine

Some of what the harness needs cannot live in the plugin. `/kein:onboard` sets it up. You run it yourself; the model does not start it on its own.

```
/kein:onboard status
/kein:onboard apply
/kein:onboard remove
```

`status` prints each step's state and the reason, and changes nothing. `apply` puts the missing pieces in place and can be run again safely, since it is idempotent. `remove` takes them out; it is described under [Uninstall](#uninstall). Every command takes `--step python|rules|hud` to act on one step only.

The three steps:

| Step | What it does |
| :--- | :--- |
| `python` | Reports whether `python3` 3.9 or newer is on PATH and what to do if not. It installs nothing. When it reports `blocked`, the git guard, the spawn guard and the prompt layers stay off until you fix it. |
| `rules` | Links the harness's rule for editing agent instruction files into `~/.claude/rules/kein-standing-prompt.md`, so it applies in every project. A plugin cannot ship rules, which is why this is a link made at the home level. |
| `hud` | Puts a statusline in front of Orca's own. It needs Orca, and reports `skipped` when Orca is not installed or has never run. |

A step can report `skipped` (its precondition is absent) or `blocked` (something is in the way). Both are outcomes to act on, not failures to retry.

`apply` writes to four places and never edits `~/.claude/settings.json`: the rules symlink, `~/.claude/kein/hud.json` when you chose HUD segments, `~/.claude/kein/onboard/` (the marker that arms the HUD hook, the resolved plugin path and a backup of Orca's statusline script), and a block added in front of Orca's statusline script. If you set `CLAUDE_CONFIG_DIR`, `~/.claude` above is that directory.

### HUD segments

The HUD is one line. These are its segments, in this fixed order:

| Segment | Shows |
| :--- | :--- |
| `model` | Model name and effort |
| `project` | The project name |
| `git` | The branch, shown beside the project |
| `ctx` | Context window percent |
| `5h` | Usage in the 5-hour window and when it resets |
| `wk` | Usage in the weekly window and when it resets |

A segment that is turned off, or has no data (for example a plan with no weekly limit), is dropped without moving the others. When you run `/kein:onboard apply` for the first time, Claude asks which segments you want. To choose them yourself, pass a comma-separated list, and run it again any time to change the choice:

```
/kein:onboard apply --step hud --hud-segments model,project,ctx,wk
```

The HUD appears at your next prompt, not immediately. Orca removes it every time Orca launches, and the plugin's hook puts it back within one message.

## Verify

```
/kein:ping
```

```sh
claude plugin list
```

`ocs` is on the PATH of Claude's Bash tool, not of your own terminal, so ask Claude to run `ocs doctor` inside a session.

`/kein:ping` answers `kein: pong (skills-dir, loaded in place)`. The parenthetical is fixed text and appears whatever the install mode. `claude plugin list`, run in a terminal, shows whether the plugin is loaded. `ocs doctor` prints the plugin root, the config directory it saw, how many agents, skills, libexec commands, workflows and hooks it found, and an `orca:` line that says `missing` (install Orca), `down` (start it with `orca open`) or `ready`, and a `codex:` section with the codex login and ChatGPT plan. Its `CLAUDE_PLUGIN_ROOT` line reads unset even when everything works, because the Bash tool is not given that variable.

If Claude reports that `ocs` is not found inside a session, the plugin is not enabled in that project. If `ocs` reports that more than one kein harness is on PATH, you launched the session from a shell that already had another harness's `bin/` on PATH; launch it from a shell without it.

## Install kein-findings

`kein-findings` is a second plugin in the same marketplace. Install it at user scope so it is on in every project:

```sh
claude plugin install kein-findings@kein --scope user
```

The symlink equivalent is `ln -s <repo>/plugin-findings ~/.claude/skills/kein-findings` with `"kein-findings@skills-dir": true` under `enabledPlugins` in `~/.claude/settings.json`. [Findings](guides/findings.md) explains what it does and how to give it a store.

## Update

For a marketplace install:

```sh
claude plugin marketplace update kein
claude plugin update kein@kein
```

Restart Claude Code afterwards. The update only takes effect once the plugin's version has moved; see [the version trap](#the-version-trap-in-marketplace-mode). A symlinked checkout needs only `git pull`.

In marketplace mode the rules link that `/kein:onboard` made points into the plugin's cache directory for the installed version. In the other install modes a link to a neighbouring folder is never taken for an old version, so `apply` leaves it blocked. After an update it keeps serving the old rule, and later it can dangle. `status` reports such a link as `stale`, and `/kein:onboard apply --step rules` re-points it at the installed version. A link that points anywhere else, such as another checkout's `plugin/`, stays blocked, because you may have chosen it; remove `~/.claude/rules/kein-standing-prompt.md` (under `CLAUDE_CONFIG_DIR` if you set it) yourself to replace it.

## Uninstall

Take the machine setup out first, while the plugin is still enabled:

```
/kein:onboard remove --yes
```

Without `--yes`, the rules step is held and the rules link survives the uninstall. Removal turns the HUD off before it touches the rules, in that order, and keeps the plugin enabled. `--yes` deletes `~/.claude/rules/kein-standing-prompt.md`, and the rules you had before onboarding are not restored by that. If you want rules to keep loading, run `/kein:onboard remove --step hud` instead and repoint the link at a file of your own. `~/.claude/kein/hud.json` stays after `remove`, since it is your choice of segments, not machine setup.

Then remove the plugin itself. `uninstall` defaults to user scope, so pass the scope you installed with:

```sh
claude plugin uninstall kein@kein --scope user
claude plugin uninstall kein-findings@kein --scope user
claude plugin marketplace remove kein
```

Leave out the `kein-findings` line if you never installed it. For the symlink mode, delete the symlink. Removing the plugin does not delete the `.agents/kein/` directories the harness wrote in your projects; those are your records.
