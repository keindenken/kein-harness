# Getting started

**English** | [한국어](../ko/getting-started.md)

This page takes you from nothing installed to a Claude Code session with the `kein-legacy` harness loaded and set up. It also covers the other install modes, updating and uninstalling.

## Requirements

- Claude Code.
- `python3` 3.9 or newer on PATH. The hooks and most of `ocs` run under it. A hook that cannot start fails without blocking anything, so the git guard, the spawn guard, the prompt layers and the standing-prompt guard go quiet with nothing saying so. `/kein-legacy:onboard` checks for it.
- Orca, optional. `/kein-legacy:toss` and the statusline HUD need Orca installed. `ocs team` and the pane binding that lets a worker's mail reach the lead also need Orca's orchestration turned on (Settings > Experimental). `ocs doctor` reporting `ready` only means Orca answers `orca status`; it does not check that setting.
- Codex CLI, optional, for `ocs ask codex` and `ocs team codex`. Antigravity CLI (`agy`), optional, for `ocs ask antigravity`, which runs on macOS only.

## Install

There are three ways to load the plugin. They differ in whether Claude Code reads the plugin where it lies or copies it into its cache.

| Mode | How it loads | Edits to the plugin | Use it for |
| :--- | :--- | :--- | :--- |
| Marketplace install | `claude plugin marketplace add` and `claude plugin install` | Not seen until you update, because the plugin is copied into a cache | Using the harness |
| Symlink into `~/.claude/skills/` | A symlink to the repository's `plugins/kein-legacy/` directory | Seen at the next session, because it is read in place | Developing the harness |
| `--plugin-dir <path>` | A flag on `claude` | Seen at the next session, for that one session only | Trying a variant without touching the other two |

### Marketplace install

This is the mode for anyone installing from GitHub.

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

The first command clones the repository's marketplace. The second copies only `plugins/kein-legacy/` into Claude Code's plugin cache, and that copy is what a session loads. `--scope` takes `user`, `project` or `local`; see [Enable it per project](#enable-it-per-project) for why you may prefer a narrower scope than `user`.

### Symlink for in-place development

Clone the repository, then link its `plugins/kein-legacy/` directory, not the repository root, into your skills directory:

```sh
ln -s <repo>/plugins/kein-legacy ~/.claude/skills/kein-legacy
```

A folder under a user skills directory that holds `.claude-plugin/plugin.json` is loaded as `kein-legacy@skills-dir` at the next session, with no marketplace and no install step. Check with `claude plugin list`, which should list `kein-legacy@skills-dir` with `Status: loaded`. To remove it, delete the symlink; nothing else is registered anywhere.

A folder under a project's own `.claude/skills/` is not discovered as a plugin this way.

### Load for one session

```sh
claude --plugin-dir <repo>/plugins/kein-legacy
```

### The version trap in marketplace mode

A marketplace install is copied into a cache and is gated on the `version` string in the plugin's manifest. New commits alone do not reach an installed copy: the cached copy is kept until the version is bumped. If you install from the marketplace and then pull newer commits without a version change, you keep the old plugin. [Architecture](architecture.md) has the detail. The symlink and `--plugin-dir` modes are not affected, because they read in place.

## Enable it per project

Discovery is global, but activation is per project, through `enabledPlugins` in a Claude Code settings file. The harness is designed to be off by default and on in the projects that opt in.

The reason is that a plugin that is live everywhere reaches projects that never asked for it. In the maintainer's use, `kein-legacy:` subagents were dispatched inside an unrelated project simply because the plugin was loaded there. Off by default also keeps a control arm clean when you compare behavior with and without the harness.

In the symlink mode, turn it off for every project in `~/.claude/settings.json`, then on in each project that wants it, in that project's `.claude/settings.json`:

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": false } }
```

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

In marketplace mode the plugin's id is `kein-legacy@kein`, so the same key is `"kein-legacy@kein"`. A project can enable `kein-legacy` only if it is installed on the machine.

Note that `claude plugin install kein-legacy@kein --scope user` writes `"kein-legacy@kein": true` into `~/.claude/settings.json`. The harness is then on in every project until you flip that entry to `false` and enable it only where you want it. Installing with `--scope project` instead of `--scope user` keeps the install to one project.

Do not enable `kein-legacy` in a project that also runs oh-my-claudecode. Both define agents with the same names; see [Customizing](guides/customizing.md#coexisting-with-oh-my-claudecode).

## Onboard the machine

Some of what the harness needs cannot live in the plugin. `/kein-legacy:onboard` sets it up. You run it yourself; the model does not start it on its own.

```
/kein-legacy:onboard status
/kein-legacy:onboard apply
/kein-legacy:onboard remove
```

`status` prints each step's state and the reason, and changes nothing. `apply` puts the missing pieces in place and can be run again safely, since it is idempotent. It touches the HUD only when you pass `--hud-hook`, `--hud-segments` or `--step hud`; a bare `apply` reports the HUD's state and leaves it. Claude runs `status` first and asks you before `apply` puts in anything optional: whether to install the HUD, whether to arm the hook that keeps it, which segments to show, and whether to create the prompt-layer files. It then runs `apply` once with your answers as flags. `remove` takes the setup out; it is described under [Uninstall](#uninstall). Every command takes `--step python|hud|prompts|findings` to act on one step only.

The four steps:

| Step | What it does |
| :--- | :--- |
| `python` | Reports whether `python3` 3.9 or newer is on PATH and what to do if not. It installs nothing. When it reports `blocked`, the git guard, the spawn guard, the prompt layers and the standing-prompt guard stay off until you fix it. |
| `findings` | Where the kein-findings `findings` command is on PATH, reports the findings root or that there is none. Without that command it prints nothing. It creates nothing. |
| `hud` | Puts a statusline in front of Orca's own. It needs Orca, and reports `skipped` when Orca is not installed or has never run. Claude asks before it goes in, and `apply` leaves the HUD alone unless it is given one of the HUD flags. |
| `prompts` | Creates empty `~/.agents/kein/prompts/lead.md` and `worker.md`, the user-wide [prompt layers](reference/configuration.md#prompt-layers), for the roles you name with `--prompts lead,worker`. A file that exists is never overwritten, and an empty layer hands nothing to the session until you write in it. What goes in a layer is yours to write: text added to every lead or every worker prompt in every project, such as the language to talk in. |

A step can report `skipped` (its precondition is absent) or `blocked` (something is in the way). Both are outcomes to act on, not failures to retry.

`apply` writes to four places and never edits `~/.claude/settings.json`: `~/.claude/kein/hud.json` when you chose HUD segments, `~/.claude/kein/onboard/` (the marker that arms the HUD hook, the resolved plugin path and a backup of Orca's statusline script), a block added in front of Orca's statusline script, and the prompt-layer files you asked for under `~/.agents/kein/prompts/`. If you set `CLAUDE_CONFIG_DIR`, `~/.claude` above is that directory.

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

A segment that is turned off, or has no data (for example a plan with no weekly limit), is dropped without moving the others. When you run `/kein-legacy:onboard apply`, Claude asks which segments you want if the HUD is going in. To choose them yourself, pass a comma-separated list, and run it again any time to change the choice:

```
/kein-legacy:onboard apply --step hud --hud-segments model,project,ctx,wk
```

The HUD appears at your next prompt, not immediately. Orca removes it every time Orca launches, and the plugin's hook puts it back within one message. If you decline the hook (`--hud-hook off`), the HUD goes on once, the marker that arms the hook stays absent, and Orca strips the HUD at its next launch; `status` reports that state as `once`. Your answer is kept, so without `--hud-hook` the last one stands, and a HUD going in for the first time gets the hook. After Orca strips a HUD that was on once, `status` reports `off`, and `apply --step hud` puts it on once again.

## Verify

```
/kein-legacy:ping
```

```sh
claude plugin list
```

`ocs` is on the PATH of Claude's Bash tool, not of your own terminal, so ask Claude to run `ocs doctor` inside a session.

`/kein-legacy:ping` answers `kein: pong (skills-dir, loaded in place)`. The parenthetical is fixed text and appears whatever the install mode. `claude plugin list`, run in a terminal, shows whether the plugin is loaded. `ocs doctor` prints the plugin root, the config directory it saw, how many agents, skills, libexec commands, workflows and hooks it found, and an `orca:` line that says `missing` (install Orca), `down` (start it with `orca open`) or `ready`, and a `codex:` section with the codex login and ChatGPT plan. Its `CLAUDE_PLUGIN_ROOT` line reads unset even when everything works, because the Bash tool is not given that variable.

If Claude reports that `ocs` is not found inside a session, the plugin is not enabled in that project. If `ocs` reports that more than one kein harness is on PATH, you launched the session from a shell that already had another harness's `bin/` on PATH; launch it from a shell without it.

## Install kein-findings

`kein-findings` is a second plugin in the same marketplace. Install it at user scope so it is on in every project:

```sh
claude plugin install kein-findings@kein --scope user
```

The symlink equivalent is `ln -s <repo>/plugins/kein-findings ~/.claude/skills/kein-findings` with `"kein-findings@skills-dir": true` under `enabledPlugins` in `~/.claude/settings.json`. [Findings](../../../../docs/en/findings.md) explains what it does and how to give it a store.

## Update

For a marketplace install:

```sh
claude plugin marketplace update kein
claude plugin update kein-legacy@kein
```

Restart Claude Code afterwards. The update only takes effect once the plugin's version has moved; see [the version trap](#the-version-trap-in-marketplace-mode). A symlinked checkout needs only `git pull`.

An earlier version of `/kein-legacy:onboard` also linked the harness's rule for editing agent instruction files into `~/.claude/rules/kein-standing-prompt.md`. That rule is now the `kein-legacy:standing-prompt` skill, which a hook asks an agent to invoke at its first edit of an instruction file, so the link is not needed, and where it still resolves it would load the whole rule into an agent at its first read of one, editing or not. `status` reports a leftover link as `legacy`, and `apply` and `remove` delete the link, never the file it names, when it points at a `prompts/standing-prompt.md`, a copy of your own at such a path included; a link to anything else is yours and stays.

## Uninstall

Take the machine setup out first, while the plugin is still enabled:

```
/kein-legacy:onboard remove
```

Removal turns the HUD off, including one put on with the hook off, and deletes a leftover rules link, and keeps the plugin enabled. `~/.claude/kein/hud.json` stays after `remove`, since it is your choice of segments, not machine setup, and so do the prompt-layer files under `~/.agents/kein/prompts/`, which are your text; delete them by hand if they should go.

Then remove the plugin itself. `uninstall` defaults to user scope, so pass the scope you installed with:

```sh
claude plugin uninstall kein-legacy@kein --scope user
claude plugin uninstall kein-findings@kein --scope user
claude plugin marketplace remove kein
```

Leave out the `kein-findings` line if you never installed it. For the symlink mode, delete the symlink. Removing the plugin does not delete the `.agents/kein/` directories the harness wrote in your projects; those are your records.
