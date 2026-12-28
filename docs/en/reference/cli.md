# CLI

**English** | [한국어](../../ko/reference/cli.md)

Two commands ship with the harness: `ocs`, which the `kein-legacy` plugin puts on the Bash tool's PATH while the plugin is enabled, and `findings`, which the `kein-findings` plugin puts there. The commands that build and test the harness itself answer to `dev/kein-dev` and are not documented here; see [Contributing](../contributing.md#development-commands).

## ocs

`ocs` is the single entry point. Each subcommand is an executable at `plugins/kein-legacy/libexec/ocs-<name>`, kept off PATH so that a subcommand is not also a bare shell command. The first `#:` comment line in a subcommand file is its summary in `ocs help`.

```sh
ocs help          # also: ocs -h, ocs --help
ocs version       # also: ocs -v, ocs --version
ocs <command> [args...]
```

`ocs help` lists the commands from the files it finds. The summaries below are shortened from what `ocs help` prints today:

| Command | Summary |
| :--- | :--- |
| [`ask`](#ocs-ask) | Ask another vendor's CLI a question as a canonical role. Advisory only. |
| [`cleanroom`](#ocs-cleanroom) | Run Claude Code or Codex in a clean room: a folder whose session sees only that folder. |
| [`doctor`](#ocs-doctor) | Report how the harness resolved itself in the current session. |
| [`home-run`](#ocs-home-run) | Bind this Orca pane to its own home Run, creating it once, so mail reaches the lead before its first lane and after every one. |
| [`lock`](#ocs-lock) | Run a command when this machine's queue of heavy runs gives it a turn; status shows who runs and who waits. |
| [`report-back`](#ocs-report-back) | Send a run's result to the session that tossed it, when the input document names one in a `report-to:` line. |
| [`state`](#ocs-state) | Run a workflow's state machine. |
| [`state-dir`](#ocs-state-dir) | Print (and create) a kein state directory for the current project. |
| [`team`](#ocs-team) | Add one supervised teammate from another vendor's CLI as a canonical role. |
| [`toss`](#ocs-toss) | Hand a document to a new Orca worktree and launch a session on it, the same script `/kein-legacy:toss` runs. |
| [`validate`](#ocs-validate) | Validate a workflow artifact. |

An unknown command prints the usage text to stderr and exits 1.

If more than one kein harness has a `bin/` on PATH, `ocs` refuses to run. It prints the root it belongs to and the others it found, and exits 1. This happens when a session pinned with `--plugin-dir` is launched from a shell that already had a harness on PATH, because the session's skills then come from one tree and `ocs` from another. Launch the session from a shell whose PATH has no kein `bin/`.

### ocs ask

```sh
ocs ask <provider> [--agent <role>] [--trace] [--confine [--allow PATH]...] [--model M] [--effort E] (<task...> | --task-file <path>)
```

A one-shot, advisory question to another vendor's CLI, answered under a canonical role. The response is printed to stdout. The prompt it assembles is the role prompt, then the user-wide and project worker layers, then the task, each separated by a blank line. It injects no repository instructions, because only the caller knows whether a repository's conventions bear on the question; put them in the task.

| Argument | Meaning |
| :--- | :--- |
| `<provider>` | `codex` or `antigravity`. |
| `--agent <role>` | A read-only role. A write-capable role is refused, and an unknown role is refused with the list of accepted ones. Without it, the task goes with only the worker layers, at the `deep` tier's model. |
| `--trace` | Record the assembled prompt, the invocation, the response and stderr under `runs/ask/<YYMMDD-HHMMSS>-<role or general>/` in the state directory, and print `trace: <dir>` to stderr. Without it nothing is written anywhere. |
| `--confine` | Codex on macOS only. Limit the lane's reads to the current directory, its repository and that repository's git directory, with nothing writable but a temporary directory and no command network. Codex then runs under a permission profile instead of `--sandbox read-only`, which limits writes but leaves every file readable. The home's `config.toml`, rules and hooks are ignored, whatever `KEIN_CODEX_VANILLA` says; its `AGENTS.md` still arrives. |
| `--allow PATH` | With `--confine`, one more readable path. Repeatable. A path that does not exist, or that contains the home directory, is refused. |
| `--model M` | Replace the model the role's tier resolves to. |
| `--effort E` | Replace the reasoning effort. Codex defaults to the tier's: `medium` for `deep` and `fast`, `high` for `standard`, and `medium` when `--model` is given without `--effort`. For Antigravity the model name sets the effort, and `--effort` is passed only when given. |
| `--task-file <path>` | Read the task from a file, or from stdin when the path is `-`. Pass a task or `--task-file`, not both. |

The tier-to-model table is in [Agents](agents.md#model-tiers).

Codex runs as `codex exec --ephemeral --sandbox read-only` with `CODEX_HOME` pinned to `$KEIN_CODEX_HOME`, else `~/.codex`, and with plugins, apps, memories, the notifier and every MCP server the home declares switched off (see [`KEIN_CODEX_VANILLA`](configuration.md#environment-variables)).

Antigravity runs `agy -p`, which has no read-only mode of its own and approves edits by default in print mode. `ocs ask` therefore runs it under a macOS seatbelt profile that denies every write except agy's own state and temp directories. This needs `sandbox-exec` and `agy` on PATH, so it works on macOS only, and it refuses to run in a directory under `~/.gemini`, `~/Library/Caches` or `/private/var/folders`, which the profile leaves writable. The measurements behind these settings are recorded in the comments of `plugins/kein-legacy/libexec/ocs-ask`.

The command exits with the provider's status on failure, and exits 1 when the provider returns no final message.

### ocs cleanroom

```sh
ocs cleanroom claude DIR [--allow PATH]... [--room-config] [--raw] [-- claude args...]
ocs cleanroom codex  DIR [--allow PATH]... [--no-web] [-- codex exec args...]
ocs cleanroom audit  DIR [--watch PATH]...
```

Starts a separate session in `DIR`, which is created and made a git repository when needed. Inherited context (CLAUDE.md, AGENTS.md, rules, skills, agents, commands, MCP servers, hooks, memories, git status) does not reach it, and reads outside `DIR` are refused. Web access stays on.

| Argument | Meaning |
| :--- | :--- |
| `--allow PATH` | One more readable path. Repeatable. For `claude` the file tools can write there too. |
| `--room-config` | `claude` only. Load the folder's own CLAUDE.md and `.claude/`, and refuse writes to its settings. |
| `--raw` | `claude` only. Record the API request bodies for the audit. |
| `--no-web` | `codex` only. Turn off command network and web search. |
| `--watch PATH` | `audit` only. A file or directory whose text must not appear in the session. Repeatable. The default is the folder's parent and the user's CLAUDE.md and rules. |

`codex` works on macOS only. It refuses arguments that would replace or widen the permission profile, and refuses to start while the Codex home's `AGENTS.md` or `AGENTS.override.md` has content, because no option drops it. `claude` has been tested on macOS only.

`audit` prints `CLEAN` and exits 0, or `NOT CLEAN` and exits 1. It fails when no session is found, so a run that never started does not pass. It compares text: a leak that was paraphrased, encoded or shorter than 24 characters is not seen.

State is kept in `~/.cache/cleanroom/`, or under `CLEANROOM_STATE`. How each piece was measured is in `.agents/docs/research/261201-cleanroom/` in the harness repository.

### ocs team

```sh
ocs team <provider> [--agent <role>] [--worktree new|<path>] [--branch B] [--check] [--model M] [--effort E] [--timeout S] (<task...> | --task-file <path>)
ocs team <provider> --resume <run-dir> [--model M] [--effort E] [--timeout S] (<task...> | --task-file <path>)
ocs team close <run-dir> [--discard]
```

The write-capable half of the bridge. It composes a Codex terminal with the harness's own launch arguments, hands it to Orca as a supervised worker, and blocks until Orca's completion signal arrives. One invocation is one worker. To run several lanes, background several invocations and give each `--worktree new`, because lanes that share a worktree share every file in it.

The provider is `codex`; `antigravity` is not accepted by `ocs team`. Orca must be installed and running (`ocs doctor` reports it).

| Argument | Meaning |
| :--- | :--- |
| `--agent <role>` | A role that is not read-only. A read-only role is refused with a pointer to `ocs ask`. Without it, the worker gets only the worker layers and runs at the `deep` tier's model. |
| `--worktree new\|current\|<path>` | Where the worker writes. The default, `current` (or `.`), is the current directory. `new` creates an Orca-managed worktree for this lane through `orca worktree create`, which runs the project's setup hook. An absolute path reuses an existing git worktree. A relative path is refused. |
| `--branch B` | With `--worktree new`, the lane's branch name. The default is Orca's. The name must be valid and not already exist. |
| `--check` | Run every precondition, print what would be sent, and stop before a worker, an Orca Run or a worktree is created. It still creates `runs/team/` and `reports/` in the state directory, because resolving a path through `ocs state-dir` creates it. It is refused with `--resume` and with `--worktree new`. |
| `--model M`, `--effort E` | Replace the model and effort the tier would give. The default effort is the tier's, as for `ocs ask`: `medium` for `deep` and `fast`, `high` for `standard`, and `medium` when `--model` is given without `--effort`. |
| `--timeout S` | Seconds to wait for the worker. The default is 3600. |
| `--resume <run-dir>` | Continue the worker of a previous invocation, in its session and worktree, with a new task. Role, model and effort default to that invocation's, and the role cannot change. `--worktree` and `--branch` are refused. The run directory must have recorded a session, which an invocation records when it completes or fails but not when it times out. The worktree must still exist. |
| `--task-file <path>` | As for `ocs ask`. |
| `close <run-dir> [--discard]` | Remove a worktree this command created, once its branch is merged into the branch it was created from and nothing is uncommitted. The lane's report and run directory are kept in the caller's state directory. `--discard` removes the worktree regardless, stops a worker still attached, and loses what is there. |

What the command owns is the execution environment, because Orca's own agent launch takes one global command per vendor. The model comes from the role's tier. The Codex home is pinned as for `ocs ask`. The sandbox is `workspace-write` with network access enabled, which is the narrowest setting measured to let the worker both write in the worktree and reach Orca to report, plus the worktree's `.agents/` directory as an extra writable root, so the worker can write its report. Git state stays unwritable under this sandbox, so a Codex worker cannot commit, stash or check out; git stays with the lead.

Before any worker, Orca Run or worktree is created, the command refuses when the worktree has no trust record in the pinned Codex home, because an untrusted directory stops the agent at a prompt that the brief would be typed into. The error prints the `[projects."<path>"]` entry to add to `config.toml`. It does not edit the operator's config. It also refuses when the Codex build no longer accepts the `developer_instructions` field that carries the role prompt.

It writes, under the state directory of the worker's worktree:

- `runs/team/<YYMMDD-HHMMSS>-<role or general>/`, the run directory, which holds the role prompt (`role.md`), the task and output contract (`spec.txt`), and the launch record (`command.txt`), which also carries the Orca run, task, dispatch and terminal handles and the Codex session. Lanes started in the same second take a numeric suffix, so the name becomes `<stamp>-<n>-<role>`.
- `reports/<run name>.md`, the report the worker writes and the command prints the path of. That file is the deliverable. A lane's report is a record worth keeping, which is why it is not under the transient `runs/`.

Unlike `ocs ask`, `ocs team` has no trace flag: it always records the run directory.

### ocs toss

```sh
ocs toss <document> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>]] [--name <name>] [--branch <name>] [--issue <number>] [--base <ref>] [--flags '<flags>'] [--here]
```

Runs `scripts/toss.sh`, the script behind `/kein-legacy:toss`, with its arguments, and its output and exit status come back unchanged. The options and what the script does are in [toss](skills.md#toss). `/kein-legacy:toss` is a skill only you start, so this command is how the lead of an execute run reaches the same script, to hand a task to a child session in its own worktree (see [Workflows](../guides/workflows.md#worktree-lanes)).

A subagent is refused it. The spawn guard refuses `ocs toss`, `ocs-toss` and any `toss.sh` to a worker, as it refuses `ocs team` and `ocs ask`, because a worker that launched a session would put work outside the lead's map of who owns what. A plain read of those files stays allowed.

### ocs doctor

```sh
ocs doctor
```

Prints how the harness resolved itself in the current session: the plugin root, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_CONFIG_DIR`, `CLAUDE_PROJECT_DIR` and the current directory, the number of entries in each component directory (`agents/`, `skills/`, `libexec/`, `workflows/`, `hooks/`), and an `orca:` line. The `orca:` line says `ready` when Orca is reachable, `down` when it is installed but not running (start it with `orca open`), or `missing` when it is not installed. A `codex:` section follows with the codex login mode and the ChatGPT plan, with the date the subscription period ends or ended. It is read locally from the token codex stored at its last login or refresh, so it is as fresh as that refresh. A codex tier model the plan does not include fails in `ocs ask` and `ocs team` with "not supported when using Codex with a ChatGPT account". Skills such as `toss` run this first.

### ocs home-run

```sh
ocs home-run [--hook]
```

Binds this Orca terminal to its own home Run, creating it once, so that mail addressed to the terminal reaches the lead before its first lane and after every one. The record of the terminal's home Run is kept outside any repository, in `${XDG_STATE_HOME:-~/.local/state}/kein/orca-home/<terminal handle>`, because a pane outlives the worktree a lead happens to be in. Outside Orca (no `ORCA_TERMINAL_HANDLE`) there is nothing to bind and it exits 0.

`--hook` is how the `SessionStart` hook calls it. With `--hook` it prints nothing, acts only for an interactive session (`CLAUDE_CODE_ENTRYPOINT` is `cli`), and rebinds only a pane that is unbound or left on a kein Run, so it does not take the binding from a Run that Orca's own orchestration loop is coordinating. `ocs team` calls it without `--hook` to rebind the pane after the dispatch attaches, after it acknowledges the lane's completion, and on exit after the lane's Run was created. `-h` prints the usage.

### ocs lock

```sh
ocs lock [--label TEXT] -- <command> [args...]
ocs lock status [--json]
ocs lock release <ticket>
ocs lock --help
```

Runs `<command>` when this machine's queue of heavy runs gives it a turn, so that test suites started from several worktrees or sessions do not all run at once. The command is executed directly, with no shell; pass `sh -c '...'` for a pipeline. `--label` names the run in `status` and in wait notes, and defaults to the command line. No project calls it: you choose which commands to wrap, usually with a rule in your own prompt layer ([Customizing](../guides/customizing.md#queueing-heavy-runs-across-worktrees)).

There is no daemon. The queue is a directory of ticket files, `~/.cache/kein/ocs-lock/` (the home is the one the system's user database names, so a changed `HOME` or `TMPDIR` does not move it; `OCS_LOCK_DIR` does), and whoever is waiting makes every decision, under a file lock. Tickets are served in the order they were made. A waiter prints a note to stderr after its first second of waiting, once it can say how much CPU the holder is using, and every 60 seconds after: its position, who holds, for how long and with how much CPU, why it is not admitted yet, and the two ways out, `OCS_LOCK=off` and `ocs lock release`.

**Who is admitted.** Only the oldest waiting ticket can be admitted. It goes at once when nothing holds, which is the one case that ignores load and memory, so some run always makes progress. Otherwise all of these must hold:

- memory pressure is not critical;
- fewer runs hold than the limit;
- at least `OCS_LOCK_SETTLE` seconds have passed since the last admission, because the load average needs about a minute to show a run just admitted;
- the load average per core is below `OCS_LOCK_LOAD_PER_CORE`;
- memory pressure is not at warn.

A holder counts whatever its processes are doing. Memory pressure is the kernel's own level on macOS (`kern.memorystatus_vm_pressure_level`) and `/proc/pressure/memory` on Linux (`some avg10` at or above `OCS_LOCK_MEM_PSI` is warn, `full avg10` is critical). A reading that cannot be taken counts as normal.

Every default is configurable, and none is a measurement of one machine:

| Setting | Default | Where the number comes from |
| :--- | :--- | :--- |
| `OCS_LOCK_MAX` | 2 | Assumed: a heavy test run at its runner's defaults uses about half the logical cores, so two fill the machine. |
| `OCS_LOCK_LOAD_PER_CORE` | 0.75 | A load average equal to the core count means every core has a runnable thread. 0.75 keeps a quarter of that for the ramp of the run just admitted. |
| `OCS_LOCK_SETTLE` | 60 seconds | `load1` is damped with a one-minute time constant. |
| `OCS_LOCK_MEM_PSI` | 10 | Linux only. The kernel documentation gives no threshold, so this is a starting value. |
| `OCS_LOCK_GRACE` | 30 seconds | The express lane's window, below. |
| `OCS_LOCK_EXPRESS` | 1 | How many express runs may be over the limit at once. 0 turns the lane off. |
| `OCS_LOCK_EXPRESS_LOAD_PER_CORE` | 1.0 | Every core has a runnable thread. |
| `OCS_LOCK_GROUP_WAIT` | 10 seconds | How long the wrapper waits for the command's leftover processes after it ends. |
| `OCS_LOCK_STATUS_SAMPLE` | 2 seconds | The interval `status` measures CPU over. |

**The strictest holder wins.** Each caller reads its settings from its own environment, so a holder's recorded `OCS_LOCK_MAX` and `OCS_LOCK_EXPRESS` bind everyone while it holds: the effective limit is the lowest of the caller's and every holder's, and the express lane is open only when every holder allows it. A caller that sets `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0` therefore gets strict exclusion while its run holds, whatever other callers set. Strict exclusion is machine-wide only if every caller sets both.

**The express lane.** A run that cannot be admitted starts at once, as an express run, when all of these hold:

- `OCS_LOCK_EXPRESS` is above 0, and so is the value every holder recorded;
- among the last 20 runs of the same command in the same repository (every worktree of one repository shares a history) one was a clean short run: it ended within `OCS_LOCK_GRACE` seconds with exit 0, was not interrupted by a signal and had no signal forwarded to it. A fast failure or an interrupted run says nothing about how long the command takes when it does its work, so neither counts;
- fewer than `OCS_LOCK_EXPRESS` express runs are live;
- memory pressure is normal;
- the load average per core is below `OCS_LOCK_EXPRESS_LOAD_PER_CORE`.

Every waiting run asks again at each poll. A run that ends within its grace window cost the queue nothing. One that outlives it is never stopped: from then on it counts as a holder, keeps its express slot, and `status` shows it as `express (overran)`. The lane is for commands that sometimes find nothing to do and finish in seconds, and the first run of a command always takes its turn.

Its cost, when it is wrong: at most `OCS_LOCK_EXPRESS` runs go over the limit, each for at most its own duration. The load ceiling bounds the load an express run starts at, and a wrong one then runs at the holders' load plus its own, which can fail timing-sensitive tests and make you run a long job again. `OCS_LOCK_EXPRESS=0` removes the lane.

**Nesting and the off switch.** A command run through `ocs lock` carries `OCS_LOCK_HELD`, the path of its ticket. A nested `ocs lock` runs its command directly, with no ticket, when that ticket is alive or its command's processes are still running, whatever its state, so a wrapped script that wraps its own steps cannot wait behind itself. A call whose own process descends from a holder's processes is nested too, for tools that strip the environment. A stale `OCS_LOCK_HELD` is ignored. `OCS_LOCK=off` runs the command with no ticket and no output.

**Signals and exit status.** The command runs in its own process group. A wrapper started with SIGHUP ignored, as `nohup` does, leaves SIGHUP ignored for the command too, so a hangup does not end a run that would have survived it unwrapped. Only SIGHUP gets this: a SIGINT or SIGTERM that was ignored at start, as a non-interactive shell's background job has it, is handled and forwarded like any other. While a run waits, a SIGINT, SIGTERM or SIGHUP removes its ticket. While it holds, the first one is forwarded to the group as SIGINT, because test runners clean up from that handler, and a second is SIGKILL. The wrapper exits with 128 plus the number of the signal it received; otherwise with the command's own status, or 128 plus n when it died of signal n. Exit 125 means the wrapper's child ended before the command could start, 126 and 127 mean the command could not be executed or found, and 2 is a usage error. The slot is released after the command's process group has emptied; if processes it left behind outlive `OCS_LOCK_GROUP_WAIT`, the wrapper says so, names `kill -INT -<pgid>`, and the slot stays held until they end.

**Standard input.** When the wrapper's stdin is a terminal, the command's stdin is `/dev/null`, because a command in a background process group that reads the terminal would be stopped and keep its slot. There is no option to inherit the terminal. A command that must read it, such as an interactive test session, runs unwrapped. A pipe or a file is inherited as it is.

**When the queue cannot be used.** The queue is a courtesy, never a gate. If its directory cannot be written, or the lock cannot be taken, `ocs lock` prints `queue unavailable (<reason>); running without queuing` and runs the command. A sandboxed lane that cannot write under `~/.cache` runs unqueued this way. So does every caller when the lock stays taken for 30 seconds, which happens if the process holding it is stopped inside its few milliseconds of locked work (a Ctrl-Z or SIGSTOP at that moment): until that process is resumed or killed, `release` refuses and `status` waits the same 30 seconds and then shows what it can read, without clearing dead tickets. A waiter that fails open removes its own ticket first, so it does not hold the queue for the length of its unqueued command. The window is small, but while it is open the queue is off for the whole machine. Because it runs through `ocs`, a session whose PATH holds two kein harnesses gets the dispatcher's refusal described above.

**Put `ocs lock` outside any other lock.** `ocs lock` guarantees no deadlock only while it is the outermost lock. If a project has a wrapper of its own for the same resource, run `ocs lock -- <that wrapper> -- <command>`, not the reverse. The inverted order can deadlock and is not supported: a run holding the project's lock waits in this queue while every holder here waits for that project lock. You recognise it in `status`, where holders show a long elapsed time, near-zero recent CPU and `possibly stuck`, and you recover with `ocs lock release <ticket>` on one of them. `OCS_LOCK=off` on the waiting run also avoids the queue.

**`status`.** Prints, after clearing tickets whose process is gone and whose command's group is empty: each holder and express run with its ticket name, label, repository, pid, elapsed time, recent CPU in cores (the CPU time gained over `OCS_LOCK_STATUS_SAMPLE` seconds by the holder's process group and everything descended from it, so browsers and servers that a test runner starts in groups of their own count while their parents live), total CPU time and process count; each waiter in order; the admission reason with holders, limit, load, cores and memory pressure; and for each command seen in the last 7 days its last five durations and how many runs overran or were interrupted. A holder is marked `stopped` when all its processes are stopped, and `possibly stuck` when its recent CPU is below 0.05 cores and it has run longer than every duration recorded for its command (10 minutes when there is none). The mark is advice; admission never reads it. A waiter whose wrapper is stopped is marked too, with its release command, because a stopped head blocks everyone behind it. `--json` prints the same as one object.

**`release <ticket>`.** Removes one named ticket, by the name `status` prints or a unique prefix of it, and signals nothing. It prints the process's pid and group and the `kill -INT -<pgid>` that would stop it. A released holder's command runs on, unqueued, and its slot is free at once; a released waiter prints `ticket released by hand; running without queuing` and runs its command unqueued. It exits 1, changing nothing, when the name matches no ticket or more than one, when it names the ticket of the run it is itself inside, or when the queue directory is not available.

**Timeouts and background runs.** An agent tool's call timeout covers the time spent waiting in the queue as well as the run. The Bash tool's foreground timeout is capped at 10 minutes (600000 ms), so run `ocs lock` in the foreground, with a timeout that covers the expected wait plus the run, only when both fit under that cap. Otherwise run it with `run_in_background` and wait for its completion in the same turn, using the completion notification or a Monitor until-loop. A subagent must not end its turn while the run is pending: a backgrounded call returns at once, and a subagent that then ends its turn hands back nothing.

What a tool timeout does to a wrapped run, as observed in a main session, with an explicit timeout of 5000 ms, on Claude Code 2.1.353: the Bash tool reported the call as moved to the background, and the wrapper kept going whether it was holding or still waiting. Neither the wrapper nor its command received a signal, and a run queued behind a holder stayed out until the holder's processes had ended. The path where a subagent's call passes the 120 second default and is moved to the background was not run; only the recorded finding that such a subagent ends its turn without the result covers it.

The plugin's background-shell watch tells you about a shell older than 15 minutes, so a long queued run produces that notice.

### ocs report-back

```sh
ocs report-back <input document> --status <word> --body-file <file> [--slug <slug>]
```

Sends the report of a run that was tossed to the session that tossed it. The session is named by the `report-to: <handle>` line `/kein-legacy:toss` writes above the input document's first `## ` heading, which the command reads with `ocs state ralplan header-line --get`. It sends `orca orchestration send --to <handle> --type status`, with the subject `<slug>: <status>` and the file's text as the body; the slug defaults to the document's file name without `.md`.

A document with no `report-to:` line is not an error: nobody is waiting, so the command prints a notice, sends nothing and exits 0. That lets ralplan, execute and fsd call it at the end of every run without testing for the line first. An unreadable document or a missing `--status` or `--body-file` exits 2, and a missing `orca` exits 1.

### ocs state

```sh
ocs state <workflow> <args...>
```

Runs a workflow's state machine, which owns that workflow's durable run state. It dispatches to `plugins/kein-legacy/skills/<workflow>/scripts/state.py` and exits 1 with `no state machine for workflow '<workflow>'` when there is none. The workflows with a state machine are `execute`, `ralplan`, `fsd` and `paralplan`. Run `ocs state <workflow> --help` for the transition commands of each; no skill embeds that help when it loads. The state files live under `runs/<workflow>/` in the state directory.

Skill text calls the scripts through `ocs state` and `ocs validate` because `CLAUDE_PLUGIN_ROOT` is not in the Bash tool's environment, so a script path written into a skill would resolve only by accident.

### ocs state-dir

```sh
ocs state-dir [<sub>]
```

Prints, and creates, the project's kein state directory, or a subdirectory `<sub>` of it, for example `ocs state-dir runs/interview`. The base is resolved in this order:

1. `$KEIN_STATE_ROOT/.agents/kein`, the explicit pin.
2. `$CLAUDE_PROJECT_DIR/.agents/kein`, the session's own answer. It beats the current directory because a lead that steps into the plugin's own directory would otherwise make `git rev-parse` name the harness repository, and the run ledger would land there instead of in the project being worked on.
3. `<git top level>/.agents/kein`.
4. With no repository in scope, `${CLAUDE_CONFIG_DIR:-~/.claude}/kein`.

State lives in the repository and not in a vendor's config home, so that a run started from Claude can be resumed from Codex and the reverse. See [Configuration](configuration.md#state-directory) for what goes where.

### ocs validate

```sh
ocs validate <workflow> <args...>
```

Checks the shape of a workflow's artifact. It dispatches to `plugins/kein-legacy/skills/<workflow>/scripts/validate_artifacts.py` and exits 1 when there is none. Today only `interview` has one:

```sh
ocs validate interview requirements <path>
ocs validate interview ledger <path>
```

## findings

`findings` is the one command of the `kein-findings` plugin. It locates, lists and checks recorded measurements of how agent runtimes behave.

```sh
findings where
findings list [--all]
findings check [<file>...]
```

| Subcommand | Behavior |
| :--- | :--- |
| `where` | Prints the findings root. Exits 3 when there is none. |
| `list` | Prints one line per finding, with tab-separated fields: file name, `measured` date, `status` and `claim`. `superseded` findings are left out unless `--all` is given. Exits 3 with no output when there is no root. |
| `check [<file>...]` | Validates the named files, or every file in the root when none is named. Prints one line per problem and exits 1 if there is any, 3 if there is no root. A field marked `unrecorded` is allowed and is counted in a stderr note. |

The root is the directory `$KEIN_FINDINGS_DIR` names, else `~/.agents/findings`, and it must exist. It lives outside the plugin because the plugin ships to everyone and the findings are one person's.

A finding is a file named `YYMMDD-<slug>.md` (lowercase slug) directly in the root, with a frontmatter of one-line `key: value` pairs:

| Key | Rule |
| :--- | :--- |
| `claim` | Required. At most 200 characters. |
| `measured` | Required. A `YYYY-MM-DD` date that matches the date in the file name. |
| `versions` | Required. The tool versions measured, or `unrecorded`. |
| `reproduce` | Required. The command to rerun, or `unrecorded`. |
| `status` | Required. `current`, `superseded` or `disputed`. |
| `superseded_by` | Optional, and required exactly when `status` is `superseded`. It must name another finding in the root. |
| `project` | Optional. |

Any other key is rejected, subdirectories and non-`.md` files in the root are rejected, two files with the same body are rejected, and the body must have exactly one top-level heading. These limits keep the store from growing an index or a taxonomy. `findings` with no arguments prints its usage line and exits 2, and an unknown subcommand exits 2.
