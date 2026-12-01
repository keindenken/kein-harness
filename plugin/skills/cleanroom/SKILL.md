---
name: cleanroom
description: Use when a Claude or Codex session must work without this machine's existing context, such as a blind review, an unprimed second opinion, a prompt or skill trial, or a reproduction from given material only. Runs it in a folder where inherited CLAUDE.md, AGENTS.md, skills, memories and documents elsewhere on disk do not reach it, and checks afterwards.
argument-hint: "<what to run> [claude | codex]"
---

# Clean room

A subagent inherits CLAUDE.md and can read the whole disk, so telling it not to look is not isolation. `ocs cleanroom` starts a separate CLI session in a folder of its own: launch flags drop inherited context, and an OS sandbox refuses reads outside the folder. Web access and material inside the folder stay available.

## Run

1. Make a new folder per session. Two sessions in one folder overwrite each other's audit state and see each other's files.
2. Put in it only what the session may know. Copy files in rather than linking them: a symlink out is refused, and a hard link counts as room material.
3. Write the prompt without your conclusion in it. The prompt is the one channel nothing checks.
4. Start it.

```sh
ocs cleanroom claude <dir> -- -p "<prompt>" --model <model> --permission-mode bypassPermissions
ocs cleanroom codex <dir> -- -m <model> "<prompt>"
```

- `-p` has nobody to approve a tool call, so without a permission mode it can do little. The sandbox and the file-tool guard still hold under `bypassPermissions`.
- `--allow <path>` makes one outside path readable.
- `--no-web` (codex) turns off the network and web search.
- `--room-config` (claude) loads the folder's own CLAUDE.md and `.claude/`. Codex loads the folder's AGENTS.md always.
- Do not pass `--ephemeral` to codex: the audit then has nothing to read.

## Check

```sh
ocs cleanroom audit <dir> --watch <path that must not have leaked>
```

Name the documents you were isolating from with `--watch`; without it, the folder's parent and the user's CLAUDE.md and rules are watched. Report a result as blind only on `CLEAN`. The audit compares text, so a leak that was paraphrased, encoded or under 24 characters passes it; for claude, `--raw` at launch also records the API requests for it to search.

## Limits to state with a result

- Account-level context, bundled skills and the folder's own path still reach the session.
- What the web says about the project is reachable unless `--no-web`.
- For claude, MCP servers you pass with `--mcp-config` are not limited, and `SendMessage` can reach other sessions on the machine.
- `codex` is macOS only and refuses to start while `$CODEX_HOME/AGENTS.md` has content, since no option drops it. `claude` is untested off macOS.

For a one-shot Codex question that should see the repository and nothing else on disk, `ocs ask codex --confine` is enough. It limits reads only; the operator's AGENTS.md and the worker prompts still reach the lane.
