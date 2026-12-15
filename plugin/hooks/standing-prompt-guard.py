#!/usr/bin/env python3
"""Hand an agent the standing-prompt rule at the moment it edits an instruction file, and not when it only reads one.

Run as `standing-prompt-guard.py guard` from PreToolUse on Write, Edit and MultiEdit, and as `standing-prompt-guard.py seen` from PostToolUse on Skill.

The rule, now the `standing-prompt` skill, used to load as `prompts/standing-prompt.md` through a link in `~/.claude/rules/` with `paths:` globs. Claude Code injects such a rule once per agent, on the first Read of a matching file, so reading an `AGENTS.md` only to consult it loaded the whole rule, and in a long session the rule sat far behind by the time an edit came. A plugin cannot ship rules, and a hook does reach a subagent: its PreToolUse events fire.

`guard` refuses an edit whose target matches a glob of `standing-prompt-paths.txt`, the one place the globs are written, until the agent making it has invoked the skill or has had two refusals counted for that file (the cap, below). A target below the project is matched by its path relative to the project root, so a checkout that happens to sit below a directory named `prompts` does not hold every `.md` in it, and a session whose `cwd` sits inside `plugin/prompts` still holds `plugin/prompts/lead.md`. The root is the nearest ancestor of `cwd` that holds `.git` (a file in a linked worktree), else `CLAUDE_PROJECT_DIR`; a target outside it, or with neither to go on, is matched by its absolute path. The root's own directory name is kept as the first segment of a second form, so a root that is itself `.claude` or `prompts` still holds `rules/x.md` and `foo.md`, and either form matching holds the edit. `seen` records the invocation. Both key on `session_id` and `agent_id`, so a subagent is told once on its own and the lead's invocation does not stand for it. The refusal is one line naming the skill and no path, which differs by install mode and version; the agent invokes the skill and retries the same edit.

The marker is an empty file under `<tmp>/kein-standing-prompt-<uid>/`, named by a hash of the key, and a refused file of a key also gets a `.told` file, named by a hash of the key and the file's path, holding how many refusals of that file were counted (those that came more than TURN_GAP seconds after the previous counted one). Nothing reads them but this hook, a leftover one is harmless, and one more than a week old is removed whenever one is written. If that directory cannot be created or written, the guard lets the edit through: a refusal the agent could never clear is worse than no guard.

An invocation counts when the Skill call's `skill` is `kein:standing-prompt` or the bare `standing-prompt`, which is how the payload carries what the model wrote (measured on 2.1.347, for the lead and for a subagent, which also carries `agent_id`); a leading `/` and letter case are ignored. A Read of the skill's file counts for nothing, so the skill is the one way to clear the guard early. The bare name is accepted although a project or user skill of that name would also match it, since the hook cannot tell which one the name resolved to and a clash is far less likely than a model that writes the short form. A session that cannot invoke the skill at all (a subagent whose `tools:` allowlist leaves out Skill, `--disallowedTools Skill`, `--disable-slash-commands`) would be refused on every attempt, as measured on 2.1.347 (the findings store, `261215-skill-invocation-clears-instruction-file-edit-guard-per-agent.md`), which the old Read-based clearing never did; so each file of a key is refused until two refusals have been counted for it and its next attempt after that, outside the window, passes, and invoking the skill clears every file at once. The count is per file because an agent that has the Skill tool can send several edits in one message, which run one after another with no turn between them, and a count per key would write the third file of such a batch before the agent has seen a refusal (reproduced live on 2.1.347). Edits of one file that arrive within TURN_GAP seconds of its last counted refusal count with it, because several edits of one file in one message would otherwise spend the cap before the agent has seen a refusal; the guard cannot see turns, only arrival times: the payload carries `tool_use_id` and `transcript_path`, but the transcript does not yet hold the message being executed, and for a subagent it is the main session's, whose assistant entries do not change across the subagent's turns, so only the lead's turn could be named that way (measured on 2.1.347, the findings file above). The window therefore holds only while the edits of one message reach the hook within TURN_GAP of the first counted refusal of that file: edits of one file in one message spread wider by slow sibling tools or permission prompts count separately, and the third of them can be written unseen. A retry after a refusal is assumed to take longer than the window, which is not measured; one that comes sooner is refused again without being counted, so a file can be refused more often than the cap while the cap is still reached. The cost is that a session without the Skill tool edits an instruction file on the attempt after its second counted refusal without having seen the rule, which the old Read-based clearing did not allow. The count is a plain read and write of its file, so two edit hooks of one file running at the same instant can both read the same count and both count it, which only spends the cap one refusal early; the guard is a speed bump. An mtime in the future (a clock that moved back) is not the same turn, so the count cannot stick.

`KEIN_STANDING_PROMPT_GUARD=0` (or `false`, `off`) turns the guard off. A payload that cannot be read, a missing globs file or one with no globs, or a count file that cannot be read, parsed or written lets the edit through; the dev check covers each. Codex workers run no Claude hooks and cannot invoke a Claude skill, so a brief that has one edit an instruction file names the skill's `SKILL.md` itself.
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
SKILL = {"kein:standing-prompt", "standing-prompt"}
OFF = {"0", "false", "off"}
EDIT_TOOLS = {"Write", "Edit", "MultiEdit"}
MARKER_TTL = 7 * 24 * 3600
# An agent with no way to invoke the skill has this many refusals counted for one file of a key, and its next attempt at that file outside the window passes.
REFUSALS = 2
# Edits that reach the guard within this many seconds after the last counted refusal of their file are treated as the same turn of the agent (arrival time stands in for a turn), which has not seen that refusal yet, and count with it.
TURN_GAP = 5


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
    # A session without the Skill tool (a `tools:` allowlist that leaves it out, `--disallowedTools Skill`, `--disable-slash-commands`) could never clear the guard, so a file of a key is refused until REFUSALS refusals have been counted for it and its next attempt after that passes. The count is per file and not per key because an agent that has the Skill tool can send several edits in one message, which run one after another with no turn between them: a count per key would write the third file of a batch before the agent has seen a refusal. For the same reason several edits of one file in one message count once: a refusal that follows the last counted one within TURN_GAP seconds is refused without being counted, and so is an attempt after the cap within that time.
    try:
        told = seen.with_name(f"{seen.name}-{hashlib.sha256(os.fsencode(os.path.abspath(path))).hexdigest()[:16]}.told")
        count = int(told.read_text()) if told.exists() else 0
        same_turn = count >= 1 and 0 <= time.time() - told.stat().st_mtime < TURN_GAP
        if count >= REFUSALS and not same_turn:
            return 0
        if not same_turn:
            told.write_text(str(count + 1))
            sweep(seen.parent)
    except (OSError, ValueError):
        return 0
    print(f"Invoke the `kein:standing-prompt` skill first: it is the rule for editing {os.path.basename(path)}. Then retry this edit.", file=sys.stderr)
    return 2


def sweep(folder: Path) -> None:
    """Housekeeping only: an entry that cannot be read or removed is left, and never changes what the guard decides."""
    try:
        entries = list(folder.iterdir())
    except OSError:
        return
    for old in entries:
        try:
            if old.is_file() and time.time() - old.stat().st_mtime > MARKER_TTL:
                old.unlink()
        except OSError:
            pass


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
        sweep(mark.parent)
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
