# Customizing

**English** | [한국어](../../ko/guides/customizing.md)

This guide covers the changes a user makes to a working install: adding your own rules for the lead and the workers, choosing which projects run the harness, keeping it apart from oh-my-claudecode, changing the HUD, switching off the fsd hooks, queueing heavy runs across worktrees, and setting environment variables. The complete list of variables and files is in the [configuration reference](../reference/configuration.md).

## Adding rules for the lead or the worker

The lead's and the worker's standing prompts are each built from a plugin core plus two optional files that you own. See [Concepts](../concepts.md#prompt-layers) for why there are two prompts.

| Where the rule applies | File |
| :--- | :--- |
| Every project, for the lead | `~/.agents/kein/prompts/lead.md` |
| Every project, for workers | `~/.agents/kein/prompts/worker.md` |
| One project, for the lead | `<project>/.agents/kein/prompts/lead.md` |
| One project, for workers | `<project>/.agents/kein/prompts/worker.md` |

Create the file and write the rule as plain text. A worker layer applies from the next subagent start. A lead layer applies from the next session start, `/clear`, compaction or resume. The files are joined after the plugin's core, user-wide first, then the project's. A file that is missing is skipped without a message. Each layer arrives under a comment that names its path, so you can tell where a rule came from.

Besides `<role>.md` you can add files named `<role>.*.md`, such as `lead.rust.md`; either kind is optional and one can exist without the other. In each directory `<role>.md`, when it exists, comes first and the others follow in byte order of their names, so `lead.a.md` arrives before `lead.b.md`; the user-wide directory still comes before the project's. The reader treats a file ending in `.local.md` like any other. The ending is only a convention for a file that is yours alone, so add `.agents/kein/prompts/*.local.md` to the project's `.gitignore` to keep such files out of the repository.

A layer file may start with a frontmatter block: a line that is exactly `---`, then `key: value` lines (blank lines are fine), then another `---`. The block is removed before the file is handed in. The only known key is `disable-in-toss`, which takes `true` or `false`; in a session `/kein-legacy:toss` started, and in that session's subagents, a layer marked `disable-in-toss: true` is not handed in: the comment `<!-- kein lead layer skipped in tossed session: <path> -->` (`worker` for a subagent) stands in its place, so the transcript shows that the harness recognised the session. The session is recognised from small records that `toss.sh` and the hook keep in the launched checkout under `.agents/kein/runs/toss/`. Resuming a tossed session keeps it counted as tossed, and so does clearing or compacting it in the Orca pane that launched it. Each tossed session leaves one small alias file there; delete only the aliases of sessions that have ended, since deleting a live session's alias costs its recognition when it is resumed in another pane and its subagents' recognition after a `/clear` or compaction. Workers that `ocs ask` and `ocs team` start never skip a layer. A file with a key the harness does not know, a line that is not `key: value`, a repeated key, a value the key refuses, or a block that never closes is skipped on its own, with a notice naming the file: in the session's system message for a Claude session, on stderr for `ocs ask` and `ocs team`. Every other layer still arrives, so a typo in one file never turns a rule on in every session or costs the core.

Do not put personal rules into the plugin's own `prompts/` directory: that is the base prompt that ships with the plugin.

Write these files without Claude-specific wording, particularly the worker file. A worker from another vendor, started with `ocs ask` or `ocs team`, receives your two worker layers but not the plugin's core.

These layers apply to interactive sessions and their subagents only. A headless `claude -p` run gets none of them.

To see which prompt is in effect, or to ask where a rule belongs, run `/kein-legacy:guide prompts`. To check whether a rule, proposed or already written, should exist at all, run `/kein-legacy:deliberate "<rule>"`; it takes rules one by one.

To replace a role's core file with your own, or to turn a role's prompts off entirely:

```json
{ "env": { "KEIN_WORKER_PROMPT": "none" } }
```

`KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` take an absolute path, a path starting with `~/`, or `none`. With `none`, that role's layers are off too. A pinned core file that does not exist is reported to you rather than skipped silently.

## Turning the harness on for a project

The harness is designed to be off by default and enabled in each project that wants it. Add this to the project's `.claude/settings.json`, or to `.claude/settings.local.json` if only you should have it:

```json
{ "enabledPlugins": { "kein-legacy@kein": true } }
```

For a symlinked development install the id is `kein-legacy@skills-dir`. [Getting started](../getting-started.md#enable-it-per-project) explains the user-level setting that turns it off everywhere else and why that default is used.

## Coexisting with oh-my-claudecode

oh-my-claudecode (omc) defines agents with the same names as this harness, such as `executor`. Plugin namespacing separates `kein-legacy:executor` from `oh-my-claudecode:executor`, but prose that drives delegation is not namespaced. A repository instruction that says "route code to `executor`" is ambiguous while both plugins are enabled.

So keep them apart per project. In each project, enable one of them in that project's `.claude/settings.json` and leave the other off, rather than relying on the namespace.

## Changing the HUD

The HUD segments are `model`, `project`, `git`, `ctx`, `5h` and `wk`. Re-run `apply` for the hud step with the list you want; nothing else is touched:

```
/kein-legacy:onboard apply --step hud --hud-segments model,project,ctx
```

Your choice is stored in `~/.claude/kein/hud.json` (under `CLAUDE_CONFIG_DIR` if you set it). `/kein-legacy:onboard status` prints the current choice. The order of segments is fixed and the list only selects. `git` is shown beside `project`, or alone when `project` is off. Without a `hud.json`, every segment shows. To take the HUD out, run `/kein-legacy:onboard remove --step hud`. See [Getting started](../getting-started.md#onboard-the-machine) for the steps.

## Turning off the fsd hooks

`/kein-legacy:fsd` arms hooks while it runs. They catch a stage transition that was announced but not taken and keep a turn from ending while that transition is owed. If one misfires, create an empty file:

```sh
mkdir -p "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd" && touch "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off"
```

While `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off` exists, the fsd hooks do nothing. The flow still runs, without the push between stages. Delete the file to turn them back on.

The file covers fsd's hooks only. The background shell watch can be tuned with `KEIN_BG_WATCH_MIN`.

## Queueing heavy runs across worktrees

When several worktrees or sessions run a full test suite or end-to-end tests on one machine at the same moment, the runs slow each other until timing-sensitive tests fail. `ocs lock` ([CLI reference](../reference/cli.md#ocs-lock)) puts such runs in line, by the machine's load and not by a fixed count, and lets a command that has been finishing in seconds start at once.

Which commands are heavy is your decision, and it is a rule in your own layer, not code in a project: no project depends on `ocs lock`, so the rule can be taken out at any time and nothing else changes. Put it in `~/.agents/kein/prompts/lead.md` to apply it in every project, or in a project's `.agents/kein/prompts/lead.local.md`, which you keep out of git. A worker that runs tests itself needs the same rule in its `worker` layer. An example:

```text
Run the full test suite and the end-to-end tests through `ocs lock -- <command>`, as the outermost wrapper, outside any lock wrapper the project has. Run it in the foreground, with a timeout that covers the wait plus the run, only when both fit under 10 minutes. Otherwise run it in the background and wait for it in the same turn. Lint and type checks run directly.
```

The rule belongs in a layer because the queue is about this machine and not about any one repository: the repository's own code cannot know what its other worktrees, or other projects, are running. Two parts of the rule matter beyond the choice of commands. The outermost part keeps `ocs lock` from deadlocking against a lock the project already has. The foreground and background part follows from a tool's timeout counting the time spent waiting in the queue; the [CLI reference](../reference/cli.md#ocs-lock) has the reasoning. Setting `OCS_LOCK=off` for one command skips the queue.

## Environment variables you may set

Set them in the `env` block of a settings file (`~/.claude/settings.json` for you everywhere, `.claude/settings.json` for a project, `.claude/settings.local.json` for you in a project) or with `export` before launching `claude`.

| Variable | Effect |
| :--- | :--- |
| `KEIN_LEAD_PROMPT`, `KEIN_WORKER_PROMPT` | Replace a role's core prompt with a file, or `none` to turn that role's prompts off |
| `KEIN_BG_WATCH_MIN` | Minutes a background shell may run before you are told about it. Default 15 |
| `KEIN_STATE_ROOT` | Put `.agents/kein/` under this directory instead of the project's |
| `KEIN_CODEX_HOME` | The Codex home that `ocs ask` and `ocs team` pin. Default `~/.codex` |
| `KEIN_CODEX_VANILLA` | `off` launches Codex with its home as it is, without turning off plugins, apps, MCP servers, memories and the notifier |
| `KEIN_FINDINGS_DIR` | Where the `kein-findings` plugin reads its store. Default `~/.agents/findings` |
| `OCS_LOCK`, `OCS_LOCK_*` | Turn `ocs lock` off for a command, or tune its limits. The list is in the [configuration reference](../reference/configuration.md#environment-variables) |
| `CLAUDE_CONFIG_DIR` | Claude Code's own variable. The harness follows it for its config-home files |

## The hosted MCP servers

The plugin declares two hosted MCP servers, `context7` and `exa`, both without a key at their public tier. Claude Code matches a plugin's MCP server to yours by endpoint, not by name. A user or project server at the same URL replaces the plugin's, which is how you supply a key. One at a different URL is added beside the plugin's.
