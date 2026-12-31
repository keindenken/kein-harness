# Configuration

**English** | [한국어](../../ko/reference/configuration.md)

This page lists what the harness reads, what it writes, which environment variables it responds to, and which hooks it registers. `<config home>` means `$CLAUDE_CONFIG_DIR` when set, else `~/.claude`. `<repo>` means the root of the project being worked on.

## Environment variables

Variables you or an operator may set:

| Variable | Read by | Effect |
| :--- | :--- | :--- |
| `KEIN_LEAD_PROMPT` | `SessionStart` hook | Replaces the core file of the lead prompt. Give an absolute path or one starting with `~/`. The value `none` turns off all of the lead's prompts, layers included. |
| `KEIN_WORKER_PROMPT` | `SubagentStart` hook | The same for the worker prompt. |
| `KEIN_STATE_ROOT` | `ocs state-dir`, prompt layers, the fsd hooks | Pins the project root: state resolves to `$KEIN_STATE_ROOT/.agents/kein`, and the project's prompt layer is read from there. It beats `CLAUDE_PROJECT_DIR` and the git top level. `ocs team` sets it for the worker it launches, to the worker's worktree. |
| `KEIN_CODEX_HOME` | `ocs ask`, `ocs team` | The Codex home that lanes run under, for its credentials. Default `~/.codex`. It is pinned and never inherited from the environment, so that a one-shot call does not pick up whatever lead tuning lives in another Codex home. |
| `KEIN_CODEX_VANILLA` | `ocs ask`, `ocs team` | Set to `off` to launch Codex with its home as it is. By default the launch turns off plugins, apps, memories, the notifier and every MCP server that the home's `config.toml` declares. The `hooks.json` of the home and its `AGENTS.md` still reach the worker, because Orca needs the hooks to see a worker go idle and no config key separates the `AGENTS.md` from the repository's. |
| `KEIN_FINDINGS_DIR` | `findings` | The findings root. Default `~/.agents/findings`. With neither present, `findings where` exits 3. |
| `KEIN_STANDING_PROMPT_GUARD` | `standing-prompt-guard.py` | Set to `0`, `false` or `off` to turn the edit-time guard for instruction files off. Any other value, or none, leaves it on. |
| `KEIN_BG_WATCH_MIN` | `bg-shell-watch.py` | Minutes a background shell may run before the user is told. Default 15. |
| `KEIN_ORCA_STATUSLINE` | `hud/repair.sh`, `onboard.sh` | The Orca statusline script to wrap. Default `~/.orca/agent-hooks/claude-statusline.sh`. It exists so the HUD setup can be exercised without writing to the statusline of a running session. |
| `OCS_LOCK` | `ocs lock` | `off` runs the wrapped command with no ticket and no output. |
| `OCS_LOCK_DIR` | `ocs lock` | The queue directory. Default `~/.cache/kein/ocs-lock/`, under the home the system's user database names, so a changed `HOME` does not move it. |
| `OCS_LOCK_MAX` | `ocs lock` | How many runs may hold at once. Default 2. The lowest value among the caller and the holders applies while they hold, and `OCS_LOCK_MAX=1` with `OCS_LOCK_EXPRESS=0` is strict exclusion. |
| `OCS_LOCK_LOAD_PER_CORE` | `ocs lock` | Admit only below this load average per core. Default 0.75. |
| `OCS_LOCK_SETTLE` | `ocs lock` | Seconds between admissions, so the load average shows the last one. Default 60. |
| `OCS_LOCK_EXPRESS` | `ocs lock` | How many express runs may be over the limit at once. Default 1; 0 turns the lane off, and a holder that recorded 0 closes it for everyone while it holds. |
| `OCS_LOCK_GRACE` | `ocs lock` | Seconds that count as a short run, and the window before an express run counts as a holder. Default 30. |
| `OCS_LOCK_EXPRESS_LOAD_PER_CORE` | `ocs lock` | The express lane is closed at or above this load average per core. Default 1.0. |
| `OCS_LOCK_MEM_PSI` | `ocs lock` | Linux only. The pressure-stall `avg10` at or above which memory counts as warn (`some`) or critical (`full`). Default 10. |
| `OCS_LOCK_GROUP_WAIT` | `ocs lock` | Seconds the wrapper waits for the command's leftover processes after it ends. Default 10. |
| `OCS_LOCK_STATUS_SAMPLE` | `ocs lock` | Seconds `ocs lock status` measures CPU over. Default 2. |
| `CLAUDE_CONFIG_DIR` | several | Claude Code's own variable. The harness follows it for `<config home>`, so that separated environments keep separated state. |
| `CLAUDE_PROJECT_DIR` | `ocs state-dir`, prompt layers | Claude Code's own variable. It is the session's answer for the project root. |

Set `KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` in the `env` block of a `settings.json` (`~/.claude/settings.json` for you, `.claude/settings.json` for a project, or `.claude/settings.local.json` for a project and only you), or with `export` before launching `claude`. A changed value takes effect from the next session start.

```json
{ "env": { "KEIN_WORKER_PROMPT": "none" } }
```

Internal variables, which the harness sets for its own scripts and which you should not set: `KEIN_ROOT` (the plugin root, set by `ocs`), `KEIN_VERSION` (set by `ocs` from `plugin.json`), `KEIN_HUD_WRAPPED` (a re-entry guard in the statusline wrapper), and `OCS_LOCK_HELD` (the path of a wrapped command's own queue ticket, which a nested `ocs lock` and `ocs lock release` read). `OCS_LOCK_TEST_SAMPLE`, `OCS_LOCK_TEST_DIE_BEFORE_HANDSHAKE`, `OCS_LOCK_TEST_RELEASE_BEFORE_PGID`, `OCS_LOCK_TEST_PAUSE_BEFORE_FORK`, `OCS_LOCK_TEST_PAUSE_BEFORE_HANDSHAKE`, `OCS_LOCK_TEST_FAIL_FORK` and `OCS_LOCK_TEST_FLOCK_TIMEOUT` exist for `check-ocs-lock` and take effect only beside an explicit `OCS_LOCK_DIR`. The development tools use `KEIN_REPO_ROOT`, `KEIN_DEV_ROOT`, `KEIN_ROLE_LIBRARY`, `KEIN_ROLE_MANIFEST`, `KEIN_TIER_MODEL`, `KEIN_TIER_EFFORT`, `KEIN_AUTOCOMPACT_WINDOW` and `KEIN_EVAL_ROOT`; see [Contributing](../contributing.md#development-environment-variables). The home-run record also honors `XDG_STATE_HOME`.

## Files the harness reads

### Prompt layers

The lead and the workers get a standing prompt assembled from the plugin's core and up to two layers (each a directory's `<role>.md` and `<role>.*.md` files), in this order:

| Order | Path | Notes |
| :--- | :--- | :--- |
| 1 | `plugins/kein-legacy/prompts/<role>.md` | The core that ships with the plugin. `<role>` is `lead` or `worker`. |
| 2 | `~/.agents/kein/prompts/<role>.md`, then `<role>.*.md` | User-wide layer and its extra files. Optional. |
| 3 | `<repo>/.agents/kein/prompts/<role>.md`, then `<role>.*.md` | Project layer and its extra files. Optional. |

In each directory `<role>.md`, when it exists, is followed by the `<role>.*.md` files beside it, in byte order of their names; either kind can exist alone (`worker.*.md` for a worker, `worker.a.md` before `worker.b.md`). A file may open with a frontmatter block between two `---` lines, holding `key: value` lines; it is stripped before the file is handed in. The registry has one key, `disable-in-toss`, a bool written `true` or `false` in any case; in a session `/kein-legacy:toss` started, a `lead` or `worker` layer that holds `true` is replaced by the comment `<!-- kein <role> layer skipped in tossed session: <path> -->`. The session is recognised from three kinds of record under `.agents/kein/runs/toss/` of the launched checkout, each one UTF-8 JSON object on one line published whole: `pending-<nonce>` (`{at}`), which `toss.sh` writes only into a worktree it created and which a hook takes within 120 seconds of its writing; a handle marker named for the pane's `ORCA_TERMINAL_HANDLE` (`{at, session}`, `session` empty until a hook binds it); and `session-<session_id>` (`{at}`), the alias that lets a resumed or woken session be recognised again. The lead hook reads and writes them and the subagent hook only reads; a record that cannot be read counts as absent and gives one notice, and a write that fails costs nothing else. Each tossed session leaves one alias there; delete only the aliases of sessions that have ended, since deleting a live session's alias costs its recognition when it is resumed in another pane and its subagents' recognition after a `/clear` or compaction. `ocs ask` and `ocs team` workers never skip a layer. A file with an unknown key, a line that is not `key: value`, a repeated key, a bad or empty value, or a block that is never closed is skipped alone with a notice, and the other layers still arrive. The notice is a `systemMessage` for the hook and an `ocs:` line on stderr for `ocs ask` and `ocs team`, which never abort over a layer. A `*.local.md` file is an ordinary layer; the ending is a convention for a file you keep out of git. One reader, `libexec/lib/layers.py`, serves both the hook and `lib/agent-layers.sh`.

A missing layer is skipped silently. So is an empty one, which holds only whitespace (or nothing but a frontmatter block), such as the file `/kein-legacy:onboard` creates: it hands in nothing, not even its path comment, whether it is read by the hook for a Claude session or by `ocs ask` and `ocs team` for a worker of another vendor. Each other layer arrives under a comment naming its path. A missing core file is reported to the user, because a session without the prompt looks the same as one with it. A layer's project root is resolved in the order `KEIN_STATE_ROOT`, `CLAUDE_PROJECT_DIR`, then git, without `ocs state-dir`'s config-home fallback.

The layers sit under `.agents/` because they are meant to be vendor-neutral. They apply to interactive sessions and their subagents only: a headless `claude -p` run gets none, because the hook acts only when `CLAUDE_CODE_ENTRYPOINT` is `cli`. A worker from another vendor started by `ocs ask` or `ocs team` receives layers 2 and 3 but not the plugin's core, which describes the Claude runtime and the plugin's hooks. Write those two layers without Claude-specific wording.

Put a rule that applies to every project in the user-wide layer and a rule for one project in that project's layer. Do not put personal rules in `plugins/kein-legacy/prompts/`.

### Standing-prompt rule

The skill `kein-legacy:standing-prompt` (`plugins/kein-legacy/skills/standing-prompt/SKILL.md`) is the rule for editing any agent instruction file. A plugin cannot ship rules, so a hook asks for it, at the moment of the edit and not when a file is read: `standing-prompt-guard.py` refuses a `Write`, `Edit` or `MultiEdit` of a file that `hooks/standing-prompt-paths.txt` lists, with one line naming the skill and no path, until that agent has invoked it. A file below the project is matched by its path relative to the project root (the nearest ancestor of the working directory that holds `.git`, else `CLAUDE_PROJECT_DIR`), so a checkout that sits under a directory named `prompts` does not hold every `.md` in it, and a session whose working directory is inside `plugins/kein-legacy/prompts` still holds the files there; the root's own directory name is also tried in front of that path, so a root that is itself `.claude` or `prompts` still holds `rules/x.md` and `foo.md`. With no root to go on, or for a file outside it, the absolute path is matched. That file is the only place the globs are written.

A `Skill` call to `kein-legacy:standing-prompt`, written with or without the `kein-legacy:` prefix, clears the guard for the agent that made it; a `Read` of the skill's file clears nothing. The key is the session and the agent, so a subagent is told once on its own and the lead's invocation does not stand for it. The record is an empty file under `<tmp>/kein-standing-prompt-<uid>/`, which nothing reads but the hook; a leftover one is harmless, and one more than a week old is removed whenever a new one is written. When that directory cannot be made, the guard lets the edit through. `KEIN_STANDING_PROMPT_GUARD=0` turns it off.

An agent that cannot invoke a skill (no `Skill` tool: a `tools:` allowlist without it, `--disallowedTools Skill`, `--disable-slash-commands`) is refused on every attempt and told to stop and report it; set `KEIN_STANDING_PROMPT_GUARD=0` for such a session. Every kein role that can write has the `Skill` tool. A Codex worker started by `ocs team` runs no Claude hooks, and cannot invoke a Claude skill, so a brief that has one edit an instruction file names `skills/standing-prompt/SKILL.md` itself.

### HUD segments

`<config home>/kein/hud.json` holds `{"segments": [...]}`, a subset of `model`, `project`, `git`, `ctx`, `5h` and `wk`. The order of the rendered segments is fixed, and the list only selects. With no file, or one that does not parse, every segment shows. A segment with no data is dropped. `onboard.sh apply --hud-segments` writes the file.

### Usage-window log

The same file can set `"rate_limit_log": "<path>"`, an absolute or `~/` path; a relative path is ignored. The HUD then appends one JSON line to that path whenever a usage window rises or a new window starts, with the time, the session id, the model and the windows that advanced, and keeps the logged readings in `<path>.last`. A reading lower than the last logged one before the same reset is not logged. One rise can be logged more than once, so a reader takes the highest percentage per window and `resets_at`. Without the key nothing is written. `onboard.sh` does not set it; edit the file, and `apply --hud-segments` keeps it.

### Enabling the plugin

Whether the harness is active in a project is decided by `enabledPlugins`. A project opts in with `.claude/settings.json`:

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

The plugin id depends on how it was installed: `kein-legacy@skills-dir` for the symlink install, `kein-legacy@kein` for a marketplace install. See [Architecture](../architecture.md#how-the-plugin-is-loaded) for the loading modes, and [Getting started](../getting-started.md) for installing.

### MCP servers

`plugins/kein-legacy/.mcp.json` declares two hosted MCP servers that the harness expects, both keyless at their public tier:

| Server | URL |
| :--- | :--- |
| `context7` | `https://mcp.context7.com/mcp` |
| `exa` | `https://mcp.exa.ai/mcp?tools=web_search_exa,web_fetch_exa` |

Claude Code matches a plugin's MCP server against the user's and the project's by endpoint, not by name. A server you declare at the same URL replaces the plugin's, which is how to supply a key for it. A server at a different URL is added beside the plugin's and does not replace it.

## Files the harness writes

### State directory

`ocs state-dir` resolves `<repo>/.agents/kein/`, falling back to `<config home>/kein` when no repository is in scope. Loading a skill resolves its subdirectory through `ocs state-dir`, which creates it, so empty `runs/<x>` directories can appear without a run.

| Path | Written by | Kept? |
| :--- | :--- | :--- |
| `runs/` | state machines and lanes: `runs/interview/`, `runs/ralplan/`, `runs/execute/`, `runs/fsd/`, `runs/paralplan/`, `runs/cancel/` (the waiver lock's one-shot token), `runs/ask/` (with `--trace`), `runs/team/`, `runs/toss/` (the records of tossed sessions, written into the launched checkout, see [Prompt layers](#prompt-layers)); each ralplan and execute run holds its filed review reports under `lane-reports/` | Transient. Worth adding to a project's `.gitignore`. |
| `requirements/` | `/kein-legacy:interview` | Record. Files are `YYMMDD-<slug>.md`. |
| `plans/` | `/kein-legacy:plan`, `/kein-legacy:ralplan` | Record. |
| `research/` | `/kein-legacy:research` | Record. |
| `handoff/` | `/kein-legacy:handoff` | Record. |
| `retros/` | `/kein-legacy:fsd` closeout, when `close` moves a completed run's retrospective here | Record. |
| `reports/` | `ocs team`, one `<run name>.md` per worker run. Other projects' sessions may also leave `YYMMDD-<slug>.md` reports in a harness checkout | Record. |

A skill follows the project's own convention instead when the project has one for that kind of document.

Under `.agents/`, this repository's own `.gitignore` excludes only `.agents/kein/runs/`. `reports/` is not excluded, so each `ocs team` run leaves an untracked file there unless you ignore it.

Project documentation that agents keep reading is a separate tree, `.agents/docs/`, which `ocs` does not write to.

### Onboarding

`/kein-legacy:onboard` writes four places on the machine, and deletes a leftover link when an earlier version made one. It never edits `~/.claude/settings.json`.

| Location | Content |
| :--- | :--- |
| `<config home>/kein/hud.json` | The chosen HUD segments, written only when `--hud-segments` is given, and the optional `rate_limit_log` path, which only the user writes. |
| `<config home>/kein/onboard/` | The marker file `hud-enabled` that arms the repair hook (absent when the HUD was put on with `--hud-hook off`), the file `hud-hook-off`, written by `--hud-hook off` and cleared by `--hud-hook on` and `remove`, which keeps that answer, the resolved plugin path (`plugin-root`), and a backup of Orca's statusline script. |
| `~/.orca/agent-hooks/claude-statusline.sh` | A block prepended to Orca's own script, between the lines `# >>> kein hud wrapper >>>` and its closing marker. Orca reverts this file at every launch, and the repair hook restores the block on the next prompt while the marker file exists. |
| `~/.agents/kein/prompts/lead.md`, `worker.md` | Empty files, the user-wide [prompt layers](#prompt-layers), created only for the roles `--prompts` names and never overwritten. `remove` leaves them. |

`remove` takes the HUD off before the rules and clears the marker before restoring Orca's script. The order matters: reversed, the hook would put the wrapper back on the next prompt. `<config home>/kein/hud.json` stays after `remove`, since it is the user's choice and not machine setup.

### Other files

- `${XDG_STATE_HOME:-~/.local/state}/kein/orca-home/<terminal handle>` records a pane's home Run, and `kein/orca-bind/<terminal handle>` is a lock file that serializes lanes backgrounded from one pane. `ocs home-run` writes the first, which `ocs team` also calls; only `ocs team` writes the lock file.
- `<temp dir>/kein-bg-shell-watch/<session id>.json` holds the background-shell watcher's per-session state.
- `ocs lock` keeps its queue in `~/.cache/kein/ocs-lock/`, or `OCS_LOCK_DIR`: `queue.lock` (the file lock that serializes every decision), one `NNNNNNNNNN-xxxxxxxx.json` ticket per holder or waiter, `last-admit` (when the last run was admitted), `history.jsonl` (one line per ended run, trimmed to 20 per command once it passes 2000 lines), `events.log` (one line per lifecycle event, trimmed to its last 5000 once it passes 10000) and `*.bad` (a ticket file that would not parse, set aside). Nothing here is a record worth keeping; delete the directory, while nothing is queued or running, to start the queue afresh.

## Hooks

`plugins/kein-legacy/hooks/hooks.json` registers these hooks. The Python hooks read the hook payload from stdin. The guards block with exit status 2, and the reason is handed back to the model.

| Event | Matcher | Script | What it does |
| :--- | :--- | :--- | :--- |
| `SessionStart` | all | `hooks/prompt-layers.py lead` | Hands the lead prompt (core plus layers) to an interactive main session. It runs again on resume, clear and compact, because the prompt is gone after clear and compact. A headless session gets nothing. It also reads and writes the toss records under `runs/toss/` to skip the layers marked `disable-in-toss` in a tossed session. |
| `SessionStart` | `startup\|resume` | `libexec/ocs-home-run --hook` | In an Orca pane, binds the pane to its home Run. Silent outside Orca. |
| `SubagentStart` | all | `hooks/prompt-layers.py worker` | Hands the worker prompt (core plus layers) to a subagent of an interactive session. It reads the toss records under `runs/toss/` and writes none. |
| `UserPromptSubmit` | all | `hud/repair.sh` | When onboarding armed the marker, puts the HUD wrapper back into Orca's statusline script. Silent on every path, because its stdout would enter the model's context. |
| `UserPromptSubmit` | all | `hooks/waiver-lock.py arm` | When the typed line starts with `/kein-legacy:cancel`, spaces or tabs, then `--complete` as a whole word, writes a one-shot token for this session under `runs/cancel/` in the state directory. The bare `/cancel` form arms nothing, because a hook cannot tell whose skill a bare line loaded when two plugins define `cancel`. Any other prompt touches nothing. Silent on every path, because its stdout would enter the model's context. |
| `PreToolUse` | `Bash` | `hooks/git-guard.py` | Refuses a subagent's Bash call that changes git state. A worker's git call passes only when every `git` invocation in it is read-only. The lead is not affected. |
| `PreToolUse` | `Agent\|Task\|Skill\|Workflow\|Bash` | `hooks/spawn-guard.py` | Refuses a subagent starting a worker of its own: an `Agent` or `Task` call for anything but a lookup role (`Explore`, `kein-legacy:document-specialist`, `claude-code-guide`), any kein skill not classified as non-dispatching (so a new unclassified skill is refused), `Workflow`, and any Bash command with a token whose basename is `ocs-team` or `ocs-ask`, or `ocs` followed by `team` or `ask`. Such a command passes when it only reads: every command in it starts with `cat`, `head`, `tail`, `grep`, `rg`, `wc`, `nl`, `ls`, `file`, `stat` or `sed -n` with an `Np` or `N,Mp` script, joined by `|`, `||`, `&&`, `;` or newline, with no substitution, redirection, glob (`*`, `?`, `[`, `^`, `~`), `#`, backslash, background job, quoted separator or `NAME=value` prefix, and only harmless long options, so `grep -n TIER plugins/kein-legacy/libexec/ocs-ask` and `sed -n 1,80p plugins/kein-legacy/libexec/ocs-team` run and `cat plugins/kein-legacy/libexec/ocs-ask | sh` does not. Anything else that names those scripts is refused; the Read and Grep tools read them without Bash. The lead is not affected. |
| `PreToolUse` | `Bash` | `hooks/waiver-lock.py guard` | Refuses a Bash command that contains `--waive-audit` or `--waive-review` unless this session holds a token from `arm` that is at most 10 minutes old and, when both payloads carry a `prompt_id`, was armed in the same turn. A passing call deletes the token, so one typed line is worth one call. A command from a subagent that carries the flag is always refused, and leaves the token alone. A command without the flag passes at once. |
| `PreToolUse` | `Read\|Grep\|Glob\|Bash` | `hooks/lane-guard.py` | Refuses a reviewer subagent's call that names the reports other review lanes filed: a Read `file_path`, a Grep `path` or `glob`, or a Glob `path` or `pattern` with a `lane-reports` segment, or `runs` then `ask` (where `ocs ask --trace` copies a Codex lane's response), and a Bash command with a shell word holding either one bounded by `/` on at least one side, or the word `reopen-lane`, or the word `lanes` right after `execute` or a script ending `state.py` (`ocs state execute lanes` prints each filed lane's verdict and counts), heredoc bodies dropped. The planner and executor roles pass, with or without a plugin prefix (`kein-legacy:planner`, `planner`), and so do the lead and a main session started with `--agent`: the roles consume the reports. Every other subagent is refused, which includes the lookups a reviewer may start. A path is tested below the project, so a checkout whose own path has a `lane-reports` segment is not refused wholesale. The test does not look for the state directory, so a project's own `lane-reports/` or `runs/ask/` directory, `src/runs/ask/handler.py` for one, is refused to those subagents too, in any run, and the refusal says it names filed review reports. A bare `reopen-lane` word in a reviewer's command is refused too, `grep -n "reopen-lane" f` included; that includes any quoted string holding it as a whitespace-separated word, as in `grep -n 'run reopen-lane now' f`. A pattern that joins it to other characters passes, as in `git log --grep=reopen-lane` or `rg "reopen-lane\|" docs`. A quoted string holding `execute lanes` as whitespace-separated words is refused the same way, `grep -n 'execute lanes' f` included, and a pattern that joins the two words with other characters passes, as in `grep -n 'execute-lanes' f`. |
| `PreToolUse` | `Write\|Edit\|MultiEdit` | `hooks/standing-prompt-guard.py guard` | Refuses an edit of an instruction file (the list in `hooks/standing-prompt-paths.txt`) until the agent making it has invoked the `kein-legacy:standing-prompt` skill, with one line naming the skill and no path. Applies to the lead and to every subagent, each keyed on its own. See [Standing-prompt rule](#standing-prompt-rule). |
| `PostToolUse` | `Skill` | `hooks/standing-prompt-guard.py seen` | Records that this agent has invoked `kein-legacy:standing-prompt`, which lets `guard` through. Any other skill, and a read of the skill's file, records nothing. |
| `PostToolUse` | `Bash` | `hooks/bg-shell-watch.py start` | Records the start time of a background shell. |
| `Stop` | all | `hooks/bg-shell-watch.py stop` | Tells the user about a background shell that has run longer than `KEIN_BG_WATCH_MIN` minutes (default 15), again at double its age, and so on. It leaves a subagent and shells running `ocs team` or `ocs ask` alone, because the lead is waiting on those on purpose. It never blocks. |

The git, spawn and lane guards tell a worker's call from the lead's by the `agent_id` field that a subagent's tool events carry. None of them covers a worker on another vendor, since no Claude hook runs there. Codex workers rely on their sandbox for git instead, and `spawn-guard.py` does not cover a worker that starts an agent through another CLI.

The lane guard is a speed bump, not a boundary, and it has holes it does not close. A search over a root that holds the reports, `grep -r` from Bash, an `rg` run with a flag that shows hidden directories, or a Grep whose root is an ancestor, reaches them: measured on Claude Code 2.1.337, a `kein-legacy:critic` and a `kein-legacy:planner` had no Grep or Glob tool and both reached a filed report with `grep -r` from the repository root, while a default `rg` found nothing in the same run. `rg` with such a flag was not measured. A wildcard or brace inside the directory name of a pattern, `lane-report*`, or of a Bash path, `cat runs/*/lane-*/round-1/*`, and the directory spelled in another case on a case-insensitive volume pass too. A heredoc body that a shell or an interpreter runs, `python3 - <<'EOF'` with a script that opens a report, is dropped before the test, because a reviewer's own `file-report` call carries the report in one; a `<<X` inside a comment drops the lines after it the same way. A path the shell assembles at run time passes, and so does a bare `lane-reports` word, as in `cd lane-reports` after a `cd` into the run directory; refusing the bare word would also refuse every command that searches for the name. MCP file tools are not reached by the matcher, nor is a shell command run through another built-in tool such as Monitor, and a Codex lane runs where no Claude hook does.

The waiver lock applies to the lead as well, and it is a speed bump, not a boundary. It matches the text of the command, so a flag that the shell assembles at run time, a script file that builds it, and a Python call into `state.py` pass it. A typed `/kein-legacy:cancel --complete` line in a nested `claude -p` session that the model starts arms that session's own token, and another vendor's worker and your own terminal have no hook (your own terminal use is intended). The token is spent by any Bash command that carries the flag text, a `grep` included, and by a call that another `PreToolUse` hook then blocks. Where a payload carries no `prompt_id`, the 10-minute age is the only bound. When you need to search for a flag in a session where the lock is loaded, search for `waive-audit` or `waive-review`, without the leading dashes, which matches the flag and does not contain it.

### fsd hooks

The `/kein-legacy:fsd` skill declares its own hooks in its `SKILL.md` frontmatter, and they are armed only while that skill runs. All four call `skills/fsd/scripts/hook.py`:

| Event | Matcher | Mode | What it does |
| :--- | :--- | :--- | :--- |
| `Stop` | all | `stop` | Blocks the end of a turn when a stage transition was announced but not taken. |
| `PreToolUse` | `Write\|Edit\|MultiEdit\|NotebookEdit` | `pre-write` | Denies a file write while `fsd`'s own gap check reports that a stage transition is still owed, and the denial names the next step. It lets the stage's own finished document be written. |
| `PostToolUse` | `Skill` | `post-skill` | Records a stage entry when a stage skill is invoked. |
| `PostToolUse` | `Bash` | `post-bash` | Records the interview stage's association when its ledger is first validated with `ocs validate interview ledger <path>`. |

Every mode allows by default and acts only on positive evidence. A corrupt or unreadable state, or any exception, is a silent success.

**The fsd hooks-off file.** The fsd hooks do nothing while the file `<config home>/kein/fsd/hooks-off` exists. Create it when a hook misfires; the flow still runs, without the push between stages.

```sh
mkdir -p "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd" && touch "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off"
```

Delete the file to arm the hooks again.
