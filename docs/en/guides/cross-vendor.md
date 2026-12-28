# Cross-vendor workers

**English** | [한국어](../../ko/guides/cross-vendor.md)

The `ocs` command lets a Claude Code session hand work to another vendor's CLI as a worker, under the same role definitions its own subagents use. There are two commands: `ocs ask` for a read-only question, and `ocs team` for a supervised, write-capable worker. This guide covers both, the skill that explains them, and the flags that move a skill's lanes to another vendor. For every flag, see the [CLI reference](../reference/cli.md).

`ocs` is on the Bash tool's PATH whenever the plugin is enabled. Another vendor's worker does not read Claude's configuration: it receives the role prompt, your worker layers and the task you give it, and nothing else.

## Choosing between ask and team

| | `ocs ask` | `ocs team` |
| :--- | :--- | :--- |
| Use it to | Get one answer or review as advice | Hand over an implementation or a change |
| Roles | The eight read-only roles | The seven write-capable roles |
| Vendors | `codex`, `antigravity` | `codex` |
| Ends | Answers once | Blocks until the worker finishes (default 3600 seconds) |
| Output | The response, printed | A report file the worker writes; the command prints its path |

The `/kein-legacy:guide` skill (`/kein-legacy:guide dispatch` and `/kein-legacy:guide model`) puts this choice, the flags and the pitfalls in front of the session.

Without `--agent`, either command sends only your worker layers and the task to the vendor's plain agent, on the `deep` tier's model.

## ocs ask

```sh
ocs ask codex --agent critic "Review .agents/kein/plans/export-json.md against its requirements"
ocs ask antigravity --agent critic --task-file brief.md
```

The prompt it sends is the role prompt, then your user-wide and project worker layers, then the task, each separated by a blank line. Two points follow from that:

- It injects no repository instructions. It cannot know whether a repository's conventions bear on your question, and you can, so put them in the brief.
- A write-capable role is refused, with a list of the roles available. A bare one-shot that could edit your worktree would have no workflow around it.

A long brief is a document, not a shell word. `--task-file <path>` reads it from a file, and `--task-file -` reads standard input.

`--model` and `--effort` replace the model and effort the role's tier would give. By default Codex runs at `medium` effort for `deep` and `fast` and at `high` for `standard`, in `ocs ask` and `ocs team` alike. A `--model` with no `--effort` runs at `medium`, because a tier's effort was chosen for that tier's model.

### Codex

`ocs ask codex` runs `codex exec` in an ephemeral session with a read-only sandbox, in the current directory. It runs with its home pinned to your plain Codex home (`~/.codex`, or `KEIN_CODEX_HOME`), never an inherited one, because a one-shot advisory call must not pick up a tuned lead setup. It also switches off the home's plugins, apps, every MCP server its `config.toml` declares, memories and the notifier. Set `KEIN_CODEX_VANILLA=off` to launch with the home exactly as it is. Two things still reach the worker: the home's `hooks.json` and its `AGENTS.md`, merged with the repository's.

The read-only sandbox limits writes, not reads, so the lane can read any file you can. On macOS, `--confine` limits its reads to the repository, and `--allow <path>` adds a path. For a session that must not see the repository's context either, use `/kein-legacy:cleanroom`.

### Antigravity

`ocs ask antigravity` runs `agy -p`, which has no read-only mode of its own and by default approves file edits and shell writes in print mode. `ocs ask` therefore runs it under a macOS seatbelt profile that denies every write except agy's own state and temp directories, with agy's own terminal sandbox off (a nested sandbox fails every command). That means:

- It needs `sandbox-exec` and `agy` on PATH, so it runs on macOS only.
- It refuses to run in a directory that lies inside one of the writable roots (`~/.gemini`, `~/Library/Caches`, `/private/var/folders`).
- The model names carry the thinking level, so `agy` receives `--effort` only if you pass one.

`ocs team` does not take `antigravity`.

### Recording a lane with --trace

`--trace` writes the assembled prompt, the exact command, the response and stderr to a directory printed on stderr, under `.agents/kein/runs/ask/<YYMMDD-HHMMSS>-<role>/`. Without it, nothing is written anywhere. Add it whenever a verdict must outlive the session, which is why the planning and execution skills require it on every cross-vendor review lane.

## ocs team

```sh
ocs team codex --agent executor --worktree new --task-file brief.md
```

`ocs team` composes a Codex terminal with the harness's launch arguments, hands it to Orca as a supervised worker, and blocks until Orca reports completion. Orca owns the run, the task and recovery. The command owns the environment: the model comes from the role's tier, the Codex home is pinned, and the sandbox is the narrowest one that can both write in the worktree and reach Orca to report.

It needs Orca installed and running, with orchestration turned on (Settings > Experimental). `ocs doctor` reports `missing`, `down` or `ready`, but `ready` only means Orca answers `orca status`; it does not check the orchestration setting, and `ocs team` fails with a message naming it if it is off.

What to know before using it:

- **Trust.** Codex keeps a trust record per project in each home. If the worktree has none in the pinned home, `ocs team` refuses, because the worker would stop at a trust prompt with its brief unread. It refuses before creating anything on every path: with `--worktree new` it checks the main worktree the lane would branch from before Orca creates the worktree, so a refusal leaves nothing behind. The refusal prints the `[projects."<path>"] trust_level = "trusted"` entry to add to the home's `config.toml`. A linked worktree inherits the main worktree's record.
- **Worktrees.** `--worktree` decides where the worker writes and defaults to the current one. Workers started at the same time in one worktree share every file in it, so give each its own with `--worktree new`, which creates an Orca-managed worktree (and runs the project's setup hook). `--branch <name>` names its branch. An absolute path reuses an existing worktree. A worktree you made yourself with `git worktree add` cannot host a worker, because Orca addresses only worktrees it knows.
- **No git.** A Codex worker cannot commit, stash or check out. Its changes stay uncommitted on its branch, and the lead verifies and commits them.
- **The report.** The worker writes a report to `.agents/kein/reports/<run_name>.md` and the command prints that path. That file is the deliverable. The run's own directory, with the spec, launch environment and Orca handles, is under `.agents/kein/runs/team/`, written whether or not you asked.
- **Several lanes.** One invocation is one worker, and it blocks. To run several, background several invocations, each with `--worktree new`.
- **Effort.** `ocs team` takes the same effort per tier as `ocs ask`: `medium` for `deep` and `fast`, `high` for `standard`, and `medium` when `--model` comes with no `--effort`.
- **Update prompts.** The command turns off Codex's update check on startup, because Orca refuses to attach to a terminal showing one.

Other forms:

```sh
ocs team codex --agent executor --check --task-file brief.md
ocs team codex --resume <run-dir> --task-file correction.md
ocs team close <run-dir>
```

- `--check` verifies every precondition, prints what would be sent, and stops. Nothing is spent and no worker is created. It does create the `runs/team/` and `reports/` directories, which are not per-invocation.
- `--resume <run-dir>` continues a previous worker in its own session and worktree with a new task. Use it to correct that worker's own result, since a fresh worker would have to re-learn it.
- `close <run-dir>` removes a worktree the command created, once its branch is merged and nothing is uncommitted. `--discard` removes it regardless, stops a worker still attached, and loses what is there. The report and run directory are kept.

### The pinned Codex home

Both commands pin `CODEX_HOME` so credentials come from a known place. `KEIN_CODEX_HOME` overrides the default `~/.codex`. Point it at a home of its own when a lane must not read what your usual home carries (skills from installed plugins, `AGENTS.md`, memories), and give that home credentials first, since the vendor's authentication lives where its home does.

`dev/kein-dev check-codex-vanilla` re-checks the plugin, app and MCP half of the isolation against your local Codex, from a checkout of the repository.

## Tiers and models

Each role's tier picks the other vendor's model, as it picks a Claude subagent's.

| Tier | Claude | Codex | Antigravity (`ask` only) |
| :--- | :--- | :--- | :--- |
| `deep` | `opus` | `gpt-6.2-sol` | `gemini-3.8-flash-high` |
| `standard` | `sonnet` | `gpt-6.1-terra` | `gemini-3.8-flash-medium` |
| `fast` | `haiku` | `gpt-6-luna` | `gemini-3.8-flash-low` |

These names and the efforts above are what the scripts in this version of the harness use, and they live in one file, `plugins/kein-legacy/libexec/lib/tiers.sh`. Claude subagents run at `medium` for `deep`, `high` for `standard` and `medium` for `fast`, and `analyst`, `architect`, `code-reviewer` and `critic` run at `high`; those per-role overrides live in that file too, not in a role's frontmatter. Use `--model` and `--effort` to override them for one call.

## Moving a skill's lanes to another vendor

Some skills accept flags that route a lane through these commands:

| Flag | Skills | Effect |
| :--- | :--- | :--- |
| `--reviewer claude` | `ralplan`, `execute` | Native lanes, the same as passing nothing |
| `--reviewer codex` | `ralplan`, `execute` | The review lanes run as Codex through `ocs ask`, in place of the native ones |
| `--reviewer claude,codex` | `ralplan`, `execute` | Each review role runs in both vendors, and every lane can block |
| `--reviewer claude,codex:advisory` | `ralplan` | The Codex lanes report but cannot block |
| `--planner codex` | `plan`, `ralplan` | The planner runs as Codex through `ocs team`, and revisions resume the same worker |
| `--executor codex` | `execute` | The round's implementation runs as Codex through `ocs team` |

Details that matter when you use them:

- Every vendor review lane is run with `--trace` and `--task-file`.
- A role that is write-capable runs natively under `--reviewer`, whatever it names, because `ocs ask` refuses it.
- In a `ralplan` round, a Codex review lane's report is filed by the lead. The package asks for the report JSON as the whole answer, the lead runs the lane with `--trace` and discards stdout, then files `<trace dir>/response.txt` with `file-report --file`, taking the directory from the `trace:` line on stderr. A response from another run carries that run's plan hash and is refused as stale, which matters because two same-role Codex lanes that finish in the same second share a trace directory. No Claude hook reaches a Codex lane, so the lane-guard hook does not keep it blind of other lanes' reports.
- In an `execute` round the same holds with `ocs state execute file-report <state.json> <task-id> --role <role> --file <response.txt>`. A response from another run carries that run's worktree fingerprint and is refused as stale.
- A codex executor works best in its own worktree: `--worktree new --branch <type>/<slug>`. Its changes stay uncommitted on that branch for the lead to verify and commit, and the tree stays until the task is accepted, because a correction resumes the worker in it.
- The lead must put the repository's instructions into every package it sends, since the bridge sends only the role prompt, worker layers and the task.
- `--executor lead` (`--lead` for short) is not a vendor. It lets the lead implement a task itself instead of delegating it. It does not combine with `--executor codex`, since `--executor` takes one value. The skills reference describes it under `execute`.
- `--planner lead` (`--lead` for short) is not a vendor: the lead writes the plan itself. The skills reference describes it under `ralplan`. Codex is the only other vendor for `--planner`; any other value is refused.
