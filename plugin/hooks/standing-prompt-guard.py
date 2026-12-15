#!/usr/bin/env python3
"""Hand an agent the standing-prompt rule at the moment it edits an instruction file, and not when it only reads one.

Run as `standing-prompt-guard.py guard` from PreToolUse on Write, Edit and MultiEdit, and as `standing-prompt-guard.py seen` from PostToolUse on Read.

The rule, `prompts/standing-prompt.md`, used to load through a link in `~/.claude/rules/` with `paths:` globs. Claude Code injects such a rule once per agent, on the first Read of a matching file, so reading an `AGENTS.md` only to consult it loaded the whole rule, and in a long session the rule sat far behind by the time an edit came. A plugin cannot ship rules, and a hook does reach a subagent: its PreToolUse events fire.

`guard` refuses an edit whose target matches the `paths:` list in `standing-prompt.md`'s own frontmatter, the one place the globs are written, until the agent making it has read that file. A target below the project is matched by its path relative to the project root, so a checkout that happens to sit below a directory named `prompts` does not hold every `.md` in it, and a session whose `cwd` sits inside `plugin/prompts` still holds `plugin/prompts/lead.md`. The root is the nearest ancestor of `cwd` that holds `.git` (a file in a linked worktree), else `CLAUDE_PROJECT_DIR`; a target outside it, or with neither to go on, is matched by its absolute path. The root's own directory name is kept as the first segment of a second form, so a root that is itself `.claude` or `prompts` still holds `rules/x.md` and `foo.md`, and either form matching holds the edit. `seen` records the read. Both key on `session_id` and `agent_id`, so a subagent is told once on its own and the lead's read does not stand for it. The refusal is one line naming the file by absolute path; the agent reads it and retries the same edit.

The marker is an empty file under `<tmp>/kein-standing-prompt-<uid>/`, named by a hash of the key. Nothing reads it but this hook, a leftover one is harmless, and a marker more than a week old is removed whenever one is written. If that directory cannot be created or written, the guard lets the edit through: a refusal the agent could never clear is worse than no guard.

A read counts when the path resolves, symlinks followed, to the plugin's own `prompts/standing-prompt.md`. A read of another copy of the rule, a checkout's or an older plugin version's, does not count.

`KEIN_STANDING_PROMPT_GUARD=0` (or `false`, `off`) turns the guard off. A payload that cannot be read, a missing rule file or one with no `paths:` list lets the edit through; the dev check covers each. Codex workers run no Claude hooks, so a brief that has one edit an instruction file names `standing-prompt.md` itself.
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

RULE = Path(__file__).resolve().parent.parent / "prompts" / "standing-prompt.md"
OFF = {"0", "false", "off"}
EDIT_TOOLS = {"Write", "Edit", "MultiEdit"}
MARKER_TTL = 7 * 24 * 3600


def globs(text: str) -> list[str]:
    """The `paths:` list of the file's frontmatter, as written."""
    head = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not head:
        return []
    found, inside = [], False
    for line in head.group(1).splitlines():
        if re.match(r"paths:\s*$", line):
            inside = True
        elif inside:
            item = re.match(r"\s+-\s+(.*?)\s*$", line)
            if not item:
                break
            found.append(item.group(1).strip("\"'"))
    return found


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
        patterns = globs(RULE.read_text(encoding="utf-8"))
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
    print(f"Read {RULE} first: it is the rule for editing {os.path.basename(path)}. Then retry this edit.", file=sys.stderr)
    return 2


def seen(payload: dict) -> int:
    if payload.get("tool_name") != "Read":
        return 0
    path = target(payload)
    if path is None:
        return 0
    try:
        if Path(path).resolve() != RULE.resolve():
            return 0
        mark = marker(payload)
        mark.parent.mkdir(mode=0o700, exist_ok=True)
        mark.touch()
        for old in mark.parent.iterdir():
            if time.time() - old.stat().st_mtime > MARKER_TTL:
                old.unlink()
    except OSError:
        pass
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
