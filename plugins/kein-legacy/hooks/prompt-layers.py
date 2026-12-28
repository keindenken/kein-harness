#!/usr/bin/env python3
"""Hand the lead prompt to an interactive main session, and the worker prompt to its subagents, and nothing to anything else.

Run as `prompt-layers.py lead` from SessionStart and `prompt-layers.py worker` from SubagentStart. The two events already separate the roles: a subagent never runs SessionStart, and a main session never runs SubagentStart.

The lead prompt used to arrive through a launcher, `claude-kein`, running `--append-system-prompt-file`. Orca restarts a session with the command its settings name, so a launcher only held until the first restart. A hook runs whatever the launch command was.

A headless `claude -p` runs both events, and a layer's language rule would land on output a script reads; its `CLAUDE_CODE_ENTRYPOINT` is `sdk-cli` where an interactive session's is `cli` (measured on 2.1.280, and in a SubagentStart hook on 2.1.283), so only `cli` gets a prompt. That also keeps eval arms and their subagents bare unless `--lead-prompt` appends the lead's on purpose. Anything else, including an entrypoint no one has measured, gets nothing.

SessionStart fires again on resume, clear and compact, and the lead prompt goes in each time: after clear and compact it is gone otherwise, and after resume it is in the transcript twice, which costs less than a lead that lost it.

The plugin's `prompts/<role>.md` is the core, and the user's and the project's layers follow it. The hook reads the core itself and leaves the layers to `libexec/lib/layers.py`, the one reader that `lib/agent-layers.sh` also runs for the workers `ocs ask` and `ocs team` start under another vendor, so the two cannot drift. That module's docstring is the specification of the layers: the files (`~/.agents/kein/prompts/<role>.md`, then each `<role>.*.md` beside it in byte order, then the project's `.agents/kein/prompts/` the same way), the frontmatter block (a first line of exactly `---`, `key: value` lines, a closing `---`; the registry holds one key, `disable-in-toss`, `true` or `false`), which is stripped, and a file with an unknown key or a malformed block is skipped and reported. They sit under `.agents/` rather than `.claude/` because the text is vendor-neutral and another vendor's harness can read the same files. A layer that does not exist, or holds nothing but whitespace, is skipped silently; that is the ordinary case. Each layer that is handed in arrives under a comment naming its path, so the reader can find the file it came from.

A layer whose frontmatter says `disable-in-toss: true` is replaced, in a session `/kein-legacy:toss` started, by the one comment `<!-- kein <role> layer skipped in tossed session: <path> -->`. The lead hook decides that from three kinds of record under `<project>/.agents/kein/runs/toss/` (a pending claim `toss.sh` writes only into a worktree it created, a marker named for the pane's `ORCA_TERMINAL_HANDLE`, and an alias named for the `session_id`, each one JSON line published whole) and from its own handle, `session_id` and `source`; it also writes what the decision needs later: it binds the marker to the session it recognised, writes the alias, takes a claim, and removes a marker that a foreign `startup` or `resume` shows to belong to the owner's own session. The subagent hook only reads them. `layers.py` holds the table, the encoding, the read order and the residuals; every record write is best effort and costs neither the core nor another layer.

The module is imported by a path relative to this file and called inside one `except Exception`, so a missing or broken `layers.py`, as in a partial install, costs one notice and never the core: "no fault in one may cost the core." The hook exits 0 whatever happens to the layers.

`KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` pin a different core file, or `none` turns that role's prompt off, layers included. A missing core file is reported to the user rather than skipped, because a session without the prompt looks exactly like one with it.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
ROLES = {"lead": ("SessionStart", "KEIN_LEAD_PROMPT"), "worker": ("SubagentStart", "KEIN_WORKER_PROMPT")}


def load_layers():
    """Import `libexec/lib/layers.py` by a path relative to this file; any failure is the caller's to report."""
    path = Path(__file__).resolve().parent.parent / "libexec" / "lib" / "layers.py"
    spec = importlib.util.spec_from_file_location("kein_layers", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    role = sys.argv[1] if len(sys.argv) > 1 else "lead"
    if role not in ROLES or os.environ.get("CLAUDE_CODE_ENTRYPOINT") != "cli":
        return 0
    event, variable = ROLES[role]
    choice = os.environ.get(variable, "")
    if choice == "none":
        return 0
    try:
        data = json.loads(sys.stdin.read() or "{}")
        cwd, session_id, source = (data.get(key, "") for key in ("cwd", "session_id", "source"))
    except (ValueError, AttributeError):
        cwd = session_id = source = ""
    cwd, session_id, source = (v if isinstance(v, str) else "" for v in (cwd, session_id, source))
    path = Path(choice).expanduser() if choice else PROMPTS / f"{role}.md"
    parts, notices = [], []
    try:
        parts.append(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        notices.append(f"kein: no {role} prompt at {path}; this session runs without it.")
    try:
        texts, errors = load_layers().collect(role, cwd, session_id, source)
    except Exception as exc:
        texts, errors = [], [f"the {role} prompt layers could not be read ({type(exc).__name__}: {exc}); this session runs without them."]
    parts += texts
    notices += [f"kein: {e}" for e in errors]
    # The lead prompt says a message lands at the worker's next tool round, which is false under agent teams, and a hook cannot unset the variable the way the launcher did.
    if role == "lead" and parts and os.environ.get("CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS", "") not in ("", "0", "false"):
        notices.append("kein: CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS is on, so worker messages queue until the turn ends, not at the next tool round as the lead prompt assumes.")
    out = {}
    if notices:
        out["systemMessage"] = " ".join(notices)
    if parts:
        out["hookSpecificOutput"] = {"hookEventName": event, "additionalContext": "\n\n".join(parts)}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
