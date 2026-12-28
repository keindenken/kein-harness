#!/usr/bin/env python3
"""Hand an agent the standing-prompt rule at the moment it edits an instruction file, and not when it only reads one.

Run as `standing-prompt-guard.py guard` from PreToolUse on Write, Edit and MultiEdit, and as `standing-prompt-guard.py seen` from PostToolUse on Skill.

The rule, now the `standing-prompt` skill, used to load as `prompts/standing-prompt.md` through a link in `~/.claude/rules/` with `paths:` globs. Claude Code injects such a rule once per agent, on the first Read of a matching file, so reading an `AGENTS.md` only to consult it loaded the whole rule, and in a long session the rule sat far behind by the time an edit came. A plugin cannot ship rules, and a hook does reach a subagent: its PreToolUse events fire.

`guard` refuses an edit whose target matches a glob of `standing-prompt-paths.txt`, the one place the globs are written, until the agent making it has invoked the skill. A target below the project is matched by its path relative to the project root, so a checkout that happens to sit below a directory named `prompts` does not hold every `.md` in it, and a session whose `cwd` sits inside `plugins/kein-legacy/prompts` still holds `plugins/kein-legacy/prompts/lead.md`. The root is the nearest ancestor of `cwd` that holds `.git` (a file in a linked worktree), else `CLAUDE_PROJECT_DIR`; a target outside it, or with neither to go on, is matched by its absolute path. The root's own directory name is kept as the first segment of a second form, so a root that is itself `.claude` or `prompts` still holds `rules/x.md` and `foo.md`, and either form matching holds the edit. `seen` records the invocation. Both key on `session_id` and `agent_id`, so a subagent is told once on its own and the lead's invocation does not stand for it. The refusal is one line naming the skill and no path, which differs by install mode and version; the agent invokes the skill and retries the same edit.

The marker is an empty file under `<tmp>/kein-standing-prompt-<uid>/`, named by a hash of the key. Nothing reads it but this hook, a leftover one is harmless, and a marker more than a week old is removed whenever one is written. If that directory cannot be created or written, the guard lets the edit through: a refusal the agent could never clear is worse than no guard.

An invocation counts when the Skill call's `skill` is `kein-legacy:standing-prompt` or the bare `standing-prompt`, which is how the payload carries what the model wrote (measured on 2.1.347, for the lead and for a subagent, which also carries `agent_id`); a leading `/` and letter case are ignored. A Read of the skill's file counts for nothing, so there is one way to clear the guard. The bare name is accepted although a project or user skill of that name would also match it, since the hook cannot tell which one the name resolved to and a clash is far less likely than a model that writes the short form.

An agent that cannot invoke the skill (no Skill tool: a `tools:` allowlist without it, `--disallowedTools Skill`, `--disable-slash-commands`) is refused on every attempt; the refusal tells it to stop and report, and `KEIN_STANDING_PROMPT_GUARD=0` (or `false`, `off`) turns the guard off. A payload that cannot be read, a missing globs file or one with no globs lets the edit through; the dev check covers each. Codex workers run no Claude hooks and cannot invoke a Claude skill, so a brief that has one edit an instruction file names the skill's `SKILL.md` itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

GLOBS = Path(__file__).resolve().parent / "standing-prompt-paths.txt"
SKILL = {"kein-legacy:standing-prompt", "standing-prompt"}
OFF = {"0", "false", "off"}
EDIT_TOOLS = {"Write", "Edit", "MultiEdit"}
MARKER_TTL = 7 * 24 * 3600


def globs(text: str) -> list[str]:
    """The globs of the file, one per line, as written."""
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def pattern(glob: str) -> re.Pattern:
    """A gitignore-style glob: `**/` any leading directories, `**` anything, `*` and `?` within one segment."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        elif glob[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile(out + r"\Z")


def matches(path: str, patterns: list[str]) -> bool:
    return any(pattern(glob).match(path) for glob in patterns)


def marker(payload: dict) -> Path:
    key = f"{payload.get('session_id') or ''}\0{payload.get('agent_id') or ''}"
    folder = Path(tempfile.gettempdir()) / f"kein-standing-prompt-{os.getuid()}"
    return folder / hashlib.sha256(key.encode()).hexdigest()[:32]


def project_root(cwd: object) -> str | None:
    if isinstance(cwd, str) and os.path.isabs(cwd):
        here = cwd
        while True:
            if os.path.exists(os.path.join(here, ".git")):
                return here
            parent = os.path.dirname(here)
            if parent == here:
                break
            here = parent
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return env if env and os.path.isabs(env) else None


def forms(path: str, payload: dict) -> list[str]:
    """The paths the globs are matched against: relative to the project root, and with the root's own name kept in front, when the target is below it; else as given."""
    root = project_root(payload.get("cwd"))
    if root:
        relative = os.path.relpath(path, root)
        if not relative.startswith(".."):
            return [relative, os.path.join(os.path.basename(root), relative)]
    return [path]


def target(payload: dict) -> str | None:
    tool_input = payload.get("tool_input")
    path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(path, str) or not path:
        return None
    cwd = payload.get("cwd")
    return path if os.path.isabs(path) or not isinstance(cwd, str) else os.path.join(cwd, path)


def guard(payload: dict) -> int:
    if payload.get("tool_name") not in EDIT_TOOLS:
        return 0
    path = target(payload)
    try:
        patterns = globs(GLOBS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    if path is None or not any(matches(form, patterns) for form in forms(path, payload)):
        return 0
    seen = marker(payload)
    if seen.exists():
        return 0
    try:
        seen.parent.mkdir(mode=0o700, exist_ok=True)
        # An existing directory passes mkdir whatever its mode, and then no marker could ever be written.
        if not os.access(seen.parent, os.W_OK | os.X_OK):
            return 0
    except OSError:
        return 0
    print(f"Invoke the `kein-legacy:standing-prompt` skill first: it is the rule for editing {os.path.basename(path)}. Then retry this edit. If you cannot invoke a skill, stop and report that; the owner can set KEIN_STANDING_PROMPT_GUARD=0.", file=sys.stderr)
    return 2


def invoked(payload: dict) -> bool:
    tool_input = payload.get("tool_input")
    name = tool_input.get("skill") if isinstance(tool_input, dict) else None
    return isinstance(name, str) and name.strip().lstrip("/").casefold() in SKILL


def seen(payload: dict) -> int:
    if payload.get("tool_name") != "Skill" or not invoked(payload):
        return 0
    try:
        mark = marker(payload)
        mark.parent.mkdir(mode=0o700, exist_ok=True)
        mark.touch()
    except OSError:
        return 0
    try:
        entries = list(mark.parent.iterdir())
    except OSError:
        return 0
    for old in entries:
        try:
            if old.is_file() and time.time() - old.stat().st_mtime > MARKER_TTL:
                old.unlink()
        except OSError:
            continue
    return 0


def main() -> int:
    if os.environ.get("KEIN_STANDING_PROMPT_GUARD", "").lower() in OFF:
        return 0
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    mode = sys.argv[1] if len(sys.argv) > 1 else "guard"
    return seen(payload) if mode == "seen" else guard(payload)


if __name__ == "__main__":
    sys.exit(main())
