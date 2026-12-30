# -*- coding: utf-8 -*-
"""Role files, and the records of sessions started with a role (members).

Roles are in the project's `.agents/kein/roles/<role>.md`. A member's record is `kein/members/<name>.json` in the shared git folder; `kein open` makes it and the hooks find it by session ID.
"""
import fcntl
import fnmatch
import json
import os
import re
import subprocess
from pathlib import Path

FIELDS = {"description", "cwd", "write", "mcp", "skills", "model", "effort", "worktree"}
LISTS = {"write", "mcp", "skills"}
KINDS = ("lead", "member", "subagent")  # session kinds fixed regardless of role; not used as role names
EMPTY = {"write": [], "mcp": [], "skills": [], "worktree": False, "body": ""}


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def top(folder):
    """Root of the worktree the folder is in; the folder itself if not a repository."""
    return Path(git(folder, "rev-parse", "--show-toplevel") or folder)


def store(folder):
    shared = git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(shared) / "kein" / "members" if shared else None


def split(path, fields, lists):
    """Split a file into its front matter entries and body."""
    text = path.read_text(encoding="utf-8")
    found = re.match(r"\A---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    head, body = found.groups() if found else ("", text)
    out = {}
    for line in head.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, colon, value = line.partition(":")
        name, value = name.strip(), value.strip()
        if not colon or name not in fields:
            raise ValueError(f"{path}: unknown entry `{line.strip()}`. Allowed: {', '.join(sorted(fields))}")
        out[name] = [v.strip() for v in value.split(",") if v.strip()] if name in lists else value
    return out, body


def prompts(base):
    """(path, receiving sessions, body or why unreadable) for each file in `.agents/kein/prompts/`. File names carry no meaning. Without `for`, the lead and every member get it."""
    for path in sorted((Path(base) / ".agents" / "kein" / "prompts").glob("*.md")):
        try:
            head, body = split(path, {"for"}, {"for"})
            yield path, head.get("for", ["lead", "member"]), body.strip()
        except (OSError, ValueError) as error:
            yield path, [], error if isinstance(error, ValueError) else ValueError(f"{path}: {error}")


def read_role(path):
    """Split a role file into settings and body."""
    head, body = split(path, FIELDS, LISTS)
    role = {**{name: [] for name in LISTS}, **head}
    if role.get("worktree", "no") not in ("yes", "no"):
        raise ValueError(f"{path}: `worktree` must be yes or no.")
    return {**role, "worktree": role.get("worktree") == "yes", "body": body.strip()}


def roles(root):
    return {path.stem: path for path in sorted((Path(root) / ".agents" / "kein" / "roles").glob("*.md")) if path.stem not in KINDS}


def save(folder, member):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{member['name']}.json"
    part = path.with_suffix(f".{os.getpid()}.part")
    part.write_text(json.dumps(member, ensure_ascii=False, indent=1), encoding="utf-8")
    part.replace(path)


def update(folder, name, **changes):
    """Re-read one record and change it. When the app restarts, hooks of several sessions change the same record at once."""
    with open(folder / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        member = {**next(m for m in load(folder) if m["name"] == name), **changes}
        save(folder, member)
    return member


def load(folder):
    found = []
    for path in sorted(folder.glob("*.json")) if folder else ():
        try:
            found.append(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return found


def current(folder, session, source="recorded"):
    """The member record of this session.

    `/clear` and `/branch` change the session ID, so also look by the name in the environment. A session resumed without arguments has no environment variable either, so look by tab.
    `/resume` in a member's tab can open another conversation, so otherwise only sessions in a record are members.
    """
    found, name, tab = load(folder), os.environ.get("KEIN_MEMBER"), os.environ.get("ORCA_TERMINAL_HANDLE")
    known = next((m for m in found if session in m["sessions"]), None)
    if known or source not in ("startup", "clear", "fork"):
        return known
    return next((m for m in found if m["name"] == name), None) or next((m for m in found if source != "startup" and tab and m.get("terminal") == tab), None)


def matches(wanted, parts):
    """Whether the start of the path matches the pattern. `**` matches several folders."""
    if not wanted:
        return True
    if wanted[0] == "**":
        return any(matches(wanted[1:], parts[i:]) for i in range(len(parts) + 1))
    return bool(parts) and fnmatch.fnmatchcase(parts[0], wanted[0]) and matches(wanted[1:], parts[1:])


def allowed(patterns, root, target):
    """Whether the member may change this file. Files outside the repository are not blocked; other worktrees of the same repository are."""
    if not patterns:
        return True
    target = Path(os.path.realpath(target))
    try:
        parts = target.relative_to(os.path.realpath(root)).parts
    except ValueError:
        folder = next(p for p in target.parents if p.is_dir())
        return store(folder) is None or store(folder) != store(root)
    return any(matches([p for p in pattern.split("/") if p not in ("", ".")], parts) for pattern in patterns)
