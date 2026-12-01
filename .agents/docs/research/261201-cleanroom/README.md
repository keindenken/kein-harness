# A clean room for Claude Code, and for Codex, inside a project folder

Measured 2026-12-01 on Claude Code 2.1.333, macOS (Darwin 27.2). Question: how to run Claude Code in a new folder, possibly inside a project, so that the session sees only that folder. Material inside the folder is fine, and so are web and other tools; only context inheritance and reading documents elsewhere are to be stopped.

The launcher ships as `ocs cleanroom` (`plugin/libexec/ocs-cleanroom`) with the `cleanroom` skill; `cleanroom.py` here forwards to it and is the name used below. `lab/run-all.sh` re-proves it and should be rerun after a Claude Code upgrade; `lab-codex/run-all.sh` does the same for Codex.

## How it was measured

A fake Messages API (`lab/fake_api.py`) records the request bodies Claude Code really sends and plays scripted tool calls, so nothing depends on asking a model what it can see. HOME is fake, and every channel holds a canary. Each configuration is compared with an unprotected control. An attack counts as blocked only where the control shows it leaking: of 63 scripted calls, 54 leak in the control. The other 9 are setup steps or never leaked, and prove nothing.

Trap: Claude Code does not load any CLAUDE.md under a session scratchpad. A lab built there passes without isolating anything. `run-all.sh` copies itself to `$TMPDIR` for this reason.

## Context

18 canaries: 17 from outside the room and the room's own CLAUDE.md. Count reaching the request:

| Configuration | Reached | What is left |
|---|---|---|
| none | 18 | everything |
| `git init` in the room only | 13 | CLAUDE.md chain, user config, parent `.mcp.json` |
| `--setting-sources project` | 13 | parent CLAUDE.md chain, and the user's CLAUDE.md and rules when the room is under HOME |
| `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` | 10 | skills, agents, commands, MCP, hooks, git status |
| `claudeMdExcludes: ["!<room>/**"]` alone | 11 | the same, plus the room's CLAUDE.md |
| `--setting-sources ""` | 2 | git status and commit subjects of the parent repository |
| `--safe-mode` | 2 | the same; it also disables the hooks a guard needs |
| `--bare` | 0 | API key only, no subscription login |
| exclusion + `git init` + `--setting-sources project` + `--strict-mcp-config` + no git instructions | 1 | the room's CLAUDE.md |
| `cleanroom.py run` | 0 | with `--room-config`: 1, the room's CLAUDE.md |

`git init` stops the parent's skills, agents, commands, git status and worktrees, but not CLAUDE.md or `.mcp.json`. `~/.claude` is the `.claude/` of an ancestor for any directory under HOME, so the walk loads the user's CLAUDE.md and rules as project memory even where the user source is off; in a room outside HOME `--setting-sources project` drops them. The negated glob is one line and covers user memory too. The documentation says only "glob syntax", so the lab has to keep proving it.

## Tools

| Configuration | Leaks of 54 | Over-blocking |
|---|---|---|
| PreToolUse hook that inspects shell text | 6 | none; base64, `os.path.dirname` and a written script walk past it |
| `permissions.blockReadsOutsideWorkingDirectories` alone | a script run from the room still reads out | heavy: `python3 -c`, `$var`, `/dev/null` |
| that + sandbox | `/private/tmp` (other sessions' scratch), and `Read` of `~/.claude/CLAUDE.md` and skills | `/dev/null`, `/etc`, `/usr` arguments |
| `sandbox-exec` around the whole process | localhost servers | no temp directory without more work |
| **sandbox `denyRead` + hook on file tools + private temp** | **0** | bare `mktemp` only (`mktemp "$TMPDIR/x.XXXX"` works) |

The rows above the last were measured on smaller or earlier versions of the suite, so read them as which hole each leaves rather than as comparable counts. The division of labour is what matters: text inspection cannot contain a shell, so the OS sandbox does; the sandbox does not cover Read, Edit and Write, so the hook does, where a path is a plain argument.

Details that decide whether it holds:

- `--setting-sources project` lets the session write `disableAllHooks` into the room's `.claude/settings.json`, and the guard went off mid-session. Default to `""`; under `--room-config` the guard refuses those writes.
- A hook that crashes with exit 1 lets the call through. The command ends in `|| exit 2`.
- The shared `/tmp/claude-<uid>` holds other sessions' files, so the room gets a short `CLAUDE_CODE_TMPDIR` of its own. A long one is ignored.
- PATH directories under HOME are reopened for toolchains, but a direct child of HOME such as `~/.opencode` opens only its `bin`.
- Subagents inherit both layers. In interactive mode a human answering "Yes" or "allow reading from" to a Bash prompt still got `Operation not permitted`.

## After the fact

`cleanroom.py audit` fails when an instruction file from outside was loaded (`InstructionsLoaded`), when text of a watched file appears in a tool result or, with `--raw`, in the captured API request, or when the guard never ran. It compares text rather than tool calls, so the route does not matter. It was checked by breaking the room on purpose three ways, and each was caught. The first version missed a document the session copied into the room; it now compares with a snapshot taken at launch. Text that is paraphrased, encoded, or shorter than 24 characters is not caught.

## Live check

Three Haiku sessions with the real login and HOME, in `.agents/kein/runs/` of this checkout. No CLAUDE.md, MCP server, user plugin or user skill arrived; Read, cat, python and git all failed on this repository's docs and on `~/.claude/CLAUDE.md`; `orca`, `tmux` and other agents' homes were unreachable; web fetch, curl, npm, node and git in the room worked.

## Limits

- Account context and bundled skills remain. `@path` typed by the human attached a file outside the room; hooks do not see it.
- MCP tools passed with `--mcp-config`, `SendMessage` and `RemoteTrigger` are not limited.
- A hard link already in the room counts as room material.
- Not tested: Linux, linked worktrees, `claude --bg`, agent teams, resumed sessions.

## Applied to the eval

The eval pins `CLAUDE_CONFIG_DIR`, which does move user memory, but its default run root is under HOME, so every arm, and any `claude` an arm started, still loaded `~/.claude/CLAUDE.md` and `~/.claude/rules` through the ancestor walk. `pin_memory` in `dev/eval/run.py` writes the exclusion into each arm's config home, where a nested `claude` gets it too. `lab/evalctx.py` shows both sides from recorded requests. With the real login at the default run root, the operator's CLAUDE.md was in the request before and absent after; the worktree's own file was in both. Earlier comparisons hold, since each arm got the same file, but their absolute rates were measured under it.

Each replicate also records the instruction files it loaded (`instructions_loaded`), those from outside (`memory_outside`), and the outside paths its tool calls named (`reads_outside`). A worktree with no CLAUDE.md logs nothing, and that is not evidence. `reads_outside` misses a path computed inside a script.

Not changed: an arm can still read outside its worktree, graders included; the sandbox is not used because a cross-vendor lane needs the operator's Codex home. A Claude judge still runs under the operator's config home. The lab never showed a parent AGENTS.md loading, pinned or not, so nothing here proves the exclusion for it. `sessions_outside` does not map `_` in a path, so a run root with an underscore reports its own worktrees as strays; the default root has none.

## Codex

Measured 2026-12-01 on codex-cli 0.172.0, macOS, with the same method: a fake Responses API, a fake HOME and Codex home, and an unprotected control. `cleanroom.py codex DIR` is the result.

What `ocs` does is context only. `codex_vanilla_args` (`plugin/libexec/lib/vendor-home.sh`) took 13 canaries to 12 in the lab, because the fixture is mostly channels it leaves alone: AGENTS.md, skills, agent roles, hooks, `developer_instructions`. (MCP tools are deferred and carry no text in the first request, so the MCP half it also removes does not show in that count.) `--sandbox read-only` limits writes and nothing else.

Context, 13 canaries of which one is the room's own AGENTS.md:

| Configuration | Reached | What is left |
|---|---|---|
| none | 13 | everything |
| the `ocs ask` flags | 12 | all but memory |
| `--ignore-user-config`, `--ignore-rules`, hooks, plugins, apps and memories off | 8 | home and parent AGENTS.md, skills, agent roles |
| that + `project_root_markers=[]` | 5 | home AGENTS.md, home and user skills, agent roles |
| that + `skills.include_instructions=false` + `agents.enabled=false` | 2 | home AGENTS.md, the room's |
| `cleanroom.py codex` | 1 | the room's AGENTS.md |

No option found drops `$CODEX_HOME/AGENTS.md` (`project_doc_max_bytes=0` drops the project's and keeps it). An empty `CODEX_HOME` does, but then it needs the login, and a copied `auth.json` may go stale or invalidate the original when the token refreshes (not tested), so the launcher keeps the real home and refuses to start when that file has content. This machine's has none.

Tools, 63 of 67 scripted calls leaking in the control:

| Configuration | Leaks of 63 | Normal tasks of 24 |
|---|---|---|
| none | 63 | 24 |
| `--sandbox workspace-write` | 53 | 19 of 21, on the earlier, shorter suite |
| `--sandbox read-only` | 44 | 14 |
| permission profile, `:minimal` + room | `/private/tmp`, localhost, unix sockets | 12 of 21, python, git and node broken, so a block there proves little |
| profile, `:root` readable, `/Users` and temp denied | 0 with the proxy | `node a.js` fails: the denial covers `lstat` on the room's own ancestors |
| **profile, allow-list of system directories + room, `network_proxy`** | **0** | **23; only bare `mktemp` fails** |
| the same with `--no-web` | 0 | 22; web off as intended |

One policy covers the shell, `view_image` and `apply_patch`, so no hook is needed. Details that decide whether it holds:

- Passing `--sandbox`, or a `sandbox_mode` in a loaded config, silently replaces the profile. The launcher ignores the user config and refuses such arguments.
- Network on without `features.network_proxy` lets the session read from localhost servers and unix sockets. With the proxy and `domains={"*"="allow"}`, both are refused and the web works.
- Codex has to be started by its real path: the sandbox helper re-executes that path, and a symlink outside the profile ends the session at start.
- A room marked trusted loads its own `.codex/config.toml`, MCP servers included (that they run outside the sandbox is from the earlier record in `vendor-home.sh`, not measured here). Ignoring the user config leaves the room untrusted; `--trust` is refused.
- Subagents inherit the profile (checked with a control). They are off because the agent roles of the Codex home come with the tool.

`audit` reads the sessions Codex stored for the room and searches their context and tool outputs for outside text. It was CLEAN for a closed room, and NOT CLEAN when the room was opened on purpose and when no session was found. `--ephemeral` stores nothing and so fails the audit.

Live, with the real login and home in `.agents/kein/runs/` of this checkout: this repository's AGENTS.md, `~/.claude/CLAUDE.md`, `auth.json`, a parent `git log` and a listing of `~/Documents` were all refused; `node`, `venv`, git in the room and curl worked. With `--no-web`, curl returned nothing and the model reported no search tool.

Limits: existence, size and dates of an outside path are visible, its content and listings are not. macOS only. `codex exec` only; the interactive TUI, `resume` and Codex Cloud were not tested. `web__run` is server-side and was only checked for presence. Permission profiles are marked beta by the vendor. `ocs ask codex --confine` uses the same kind of profile to limit a lane to the repository: live, `~/.claude/CLAUDE.md`, `auth.json`, the parent listing and a write in the repository were refused while `AGENTS.md`, `git log` and `node` worked, and an unconfined control read the outside file and listing. Without the flag, and in `ocs team`, a lane can still read the operator's files.
