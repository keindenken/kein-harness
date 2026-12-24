# -*- coding: utf-8 -*-
"""역할 파일과, 역할을 갖고 띄운 세션(팀원)의 기록.

역할은 프로젝트의 `.agents/kein/roles/<역할>.md`에 있다. 팀원의 기록은 공용 git 폴더의 `kein/members/<이름>.json`에 있고, `kein open`이 만들고 훅이 세션 ID로 찾는다.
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
KINDS = ("lead", "member", "subagent")  # 역할과 상관없이 정해진 세션의 종류. 역할 이름으로 쓰지 않는다
EMPTY = {"write": [], "mcp": [], "skills": [], "worktree": False, "body": ""}


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def top(folder):
    """폴더가 속한 작업 트리의 루트. 저장소가 아니면 그 폴더."""
    return Path(git(folder, "rev-parse", "--show-toplevel") or folder)


def store(folder):
    shared = git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(shared) / "kein" / "members" if shared else None


def split(path, fields, lists):
    """파일을 머리말의 항목과 본문으로 나눈다."""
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
            raise ValueError(f"{path}: `{line.strip()}`을 알 수 없다. 사용할 수 있는 항목: {', '.join(sorted(fields))}")
        out[name] = [v.strip() for v in value.split(",") if v.strip()] if name in lists else value
    return out, body


def prompts(base):
    """`.agents/kein/prompts/`의 지침마다 (경로, 받는 세션, 본문이나 읽지 못한 이유). 파일 이름에는 뜻이 없다. `for`가 없으면 lead와 모든 팀원이 받는다."""
    for path in sorted((Path(base) / ".agents" / "kein" / "prompts").glob("*.md")):
        try:
            head, body = split(path, {"for"}, {"for"})
            yield path, head.get("for", ["lead", "member"]), body.strip()
        except (OSError, ValueError) as error:
            yield path, [], error if isinstance(error, ValueError) else ValueError(f"{path}: {error}")


def read_role(path):
    """역할 파일을 설정과 본문으로 나눈다."""
    head, body = split(path, FIELDS, LISTS)
    role = {**{name: [] for name in LISTS}, **head}
    if role.get("worktree", "no") not in ("yes", "no"):
        raise ValueError(f"{path}: `worktree`는 yes 또는 no로 적는다.")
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
    """기록 하나를 다시 읽어 바꾼다. 앱을 재시작하면 여러 세션의 훅이 동시에 같은 기록을 바꾼다."""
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
    """이 세션의 팀원 기록.

    `/clear`와 `/branch`는 세션 ID를 바꾸므로 환경변수에 적힌 이름으로도 찾는다. 인자 없이 재개한 세션에는 환경변수도 없으므로 탭으로 찾는다.
    팀원의 탭에서 `/resume`으로 다른 대화를 열 수 있으므로, 그 밖의 경우에는 기록에 있는 세션만 팀원이다.
    """
    found, name, tab = load(folder), os.environ.get("KEIN_MEMBER"), os.environ.get("ORCA_TERMINAL_HANDLE")
    known = next((m for m in found if session in m["sessions"]), None)
    if known or source not in ("startup", "clear", "fork"):
        return known
    return next((m for m in found if m["name"] == name), None) or next((m for m in found if source != "startup" and tab and m.get("terminal") == tab), None)


def matches(wanted, parts):
    """경로의 앞부분이 패턴과 맞는지. `**`는 폴더 여러 개와 맞는다."""
    if not wanted:
        return True
    if wanted[0] == "**":
        return any(matches(wanted[1:], parts[i:]) for i in range(len(parts) + 1))
    return bool(parts) and fnmatch.fnmatchcase(parts[0], wanted[0]) and matches(wanted[1:], parts[1:])


def allowed(patterns, root, target):
    """팀원이 이 파일을 수정해도 되는지. 저장소 밖의 파일은 막지 않고, 같은 저장소의 다른 작업 트리는 막는다."""
    if not patterns:
        return True
    target = Path(os.path.realpath(target))
    try:
        parts = target.relative_to(os.path.realpath(root)).parts
    except ValueError:
        folder = next(p for p in target.parents if p.is_dir())
        return store(folder) is None or store(folder) != store(root)
    return any(matches([p for p in pattern.split("/") if p not in ("", ".")], parts) for pattern in patterns)
