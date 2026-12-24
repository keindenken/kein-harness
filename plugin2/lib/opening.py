# -*- coding: utf-8 -*-
"""`kein open`: 역할을 가진 새 Claude Code 세션을 Orca 탭에 띄운다. Orca가 없으면 터미널에서 실행할 명령을 출력한다."""
import copy
import fnmatch
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import uuid
from pathlib import Path

import members


GENERAL = "general"  # 역할 파일 없이, 사용자의 지금 설정을 그대로 가진 세션
ROLE_FORMAT = Path(__file__).resolve().parent.parent / "skills" / "setup" / "role.md"


def stop(message):
    raise SystemExit(f"kein: {message}")


def orca(*args):
    """Orca 명령의 결과. 실패하면 결과 대신 이유를 돌려준다."""
    try:
        done = subprocess.run(["orca", *map(str, args), "--json"], capture_output=True, text=True)
        answer = json.loads(done.stdout)
    except (OSError, ValueError):
        return None, "Orca를 실행할 수 없다"
    return (answer["result"], None) if answer.get("ok") else (None, (answer.get("error") or {}).get("message", "이유를 알 수 없다"))


def has_orca():
    """이 컴퓨터의 `orca`가 터미널 탭을 여는 Orca인지. Linux에는 이름이 같은 화면 낭독기가 있다."""
    if not shutil.which("orca"):
        return False
    try:
        answer = json.loads(subprocess.run(["orca", "status", "--json"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL).stdout)
        return answer.get("ok") is True
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        return False


def default_branch(root):
    """원격의 기본 브랜치, 없으면 주 체크아웃의 브랜치."""
    remote = members.git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    main = members.git(root, "worktree", "list", "--porcelain").split("\n\n")[0]
    return remote or next((l[len("branch refs/heads/"):] for l in main.splitlines() if l.startswith("branch ")), "HEAD")


def live_sessions():
    """세션 ID마다 실행 중인 세션의 이름과 상태. 확인하지 못하면 None."""
    try:
        done = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True)
        return {a["sessionId"]: a for a in json.loads(done.stdout) if a.get("sessionId")}
    except (OSError, ValueError, TypeError):
        return None


def has_conversation(session):
    """대화가 저장된 세션인지. 저장되지 않은 세션은 `--resume`으로 이어지지 않는다."""
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return any(home.glob(f"projects/*/{session}.jsonl"))


def tools(root, role, more_mcp, more_skills):
    """역할이 사용할 MCP 설정과 켤 스킬."""
    catalog = root / ".agents" / "kein" / "mcp.json"
    servers = json.loads(catalog.read_text(encoding="utf-8")).get("mcpServers", {}) if catalog.exists() else {}
    wanted = role["mcp"] + more_mcp
    missing = [name for name in wanted if name not in servers]
    if missing:
        stop(f"MCP {', '.join(missing)}이 {catalog}에 없다. 있는 이름: {', '.join(servers) or '없음'}")
    known = {p.parent.name for base in (Path.home(), root) for p in (base / ".claude" / "skills").glob("*/SKILL.md")}
    on = set()
    for pattern in role["skills"] + more_skills:
        found = fnmatch.filter(known, pattern)
        if not found:
            stop(f"스킬 `{pattern}`을 찾을 수 없다. ~/.claude/skills와 저장소의 .claude/skills에 있는 이름을 적는다.")
        on.update(found)
    return {"mcpServers": {name: servers[name] for name in wanted}}, sorted(on)


def merged(base, extra):
    out = copy.deepcopy(base)
    for key, value in extra.items():
        out[key] = merged(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def blocking_import(root, cwd):
    """하위 폴더에서 시작하면 승인 창을 띄우는 상위 CLAUDE.md. 이미 승인했으면 없음."""
    try:
        projects = json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8")).get("projects", {})
    except (OSError, ValueError):
        projects = {}
    main = members.git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if any(projects.get(str(p), {}).get("hasClaudeMdExternalIncludesApproved") for p in (root, cwd, Path(main).parent)):
        return None
    for folder in [p for p in cwd.parents if p == root or root in p.parents]:
        path = folder / "CLAUDE.md"
        if path.is_file() and re.search(r"(?m)^@\S", path.read_text(encoding="utf-8")):
            return path
    return None


def worktree(root, branch, base, issue, pretend, orca_here):
    """브랜치의 작업 트리. 없으면 만든다."""
    for block in members.git(root, "worktree", "list", "--porcelain").split("\n\n"):
        if f"branch refs/heads/{branch}" in block.splitlines():
            path = Path(block.splitlines()[0][len("worktree "):])
            if not path.is_dir():
                stop(f"`{branch}`의 작업 트리로 기록된 {path}가 없다. 지운 것이 맞으면 `git worktree prune`을 실행하고 다시 한다.")
            if base or issue:
                print(f"`{branch}`의 작업 트리가 이미 있어 `--base`와 `--issue`는 사용하지 않는다.")
            return path
    if pretend:
        return None
    if not orca_here:
        main = Path(members.git(root, "worktree", "list", "--porcelain").splitlines()[0][len("worktree "):])
        path = main.parent / f"{main.name}-{branch.replace('/', '-')}"
        exists = lambda ref: members.git(root, "rev-parse", "--verify", "--quiet", ref)
        if exists(f"refs/heads/{branch}"):
            start, how = branch, [branch]
        elif exists(f"refs/remotes/origin/{branch}"):  # 원격에만 있는 브랜치를 새로 만들면 이미 한 일이 빠진다
            start, how = f"origin/{branch}", ["--track", "-b", branch, f"origin/{branch}"]
        else:  # 추적하면 `git push`가 시작한 브랜치로 갈 수 있다
            start = base or default_branch(root)
            how = ["--no-track", "-b", branch, start]
        done = subprocess.run(["git", "-C", str(root), "worktree", "add", str(path), *how], capture_output=True, text=True)
        if done.returncode:
            stop(f"작업 트리를 만들지 못했다: {done.stderr.strip()}")
        print(f"작업 트리를 만들었다: {path} ({start}에서 시작)" + (f"\n이슈 {issue}는 연결하지 않았다. 할 일에 주소를 적는다." if issue else ""))
        return path
    args = ["worktree", "create", "--name", branch.replace("/", "-"), "--branch", branch]
    args += ["--base-branch", base] if base else []
    args += ["--issue", issue] if issue else []
    made, error = orca(*args)
    if error:
        stop(f"작업 트리를 만들지 못했다: {error}")
    return Path(made["worktree"]["path"])


def command(member, folder):
    """세션을 띄우는 셸 명령. 저장된 대화가 있으면 이어서 하고, 없으면 새로 시작한다."""
    files, last = folder / "launch" / member["name"], member["sessions"][-1]
    words = ["claude", "--resume" if has_conversation(last) else "--session-id", last, "--name", member["name"]]
    words += [w for flag in ("model", "effort") if member.get(flag) for w in (f"--{flag}", member[flag])]
    words += ["--settings", f"{files}.settings.json", *([] if member.get("plain") else ["--strict-mcp-config"]), "--mcp-config", f"{files}.mcp.json"]
    words += ["--add-dir", member["root"]] if member["cwd"] != member["root"] else []
    words += ["--", member["task"]] if member["task"] and not member.get("started") else []
    return f"cd {shlex.quote(member['cwd'])} && exec {shlex.join(words)}"


def launch(member, folder, orca_here, again=False):
    script = folder / "launch" / f"{member['name']}.sh"
    script.write_text(command(member, folder) + "\n", encoding="utf-8")
    line = f"sh {shlex.quote(str(script))}"
    if not orca_here:
        print(f"Orca가 없어 탭을 열지 않았다. 새 터미널에서 실행하면 {member['name']} ({member['role']}) 세션이 뜬다:\n  {line}")
        return
    made, error = orca("terminal", "create", "--worktree", f"path:{member['root']}", "--title", member["name"], "--command", line)
    if error:
        stop(f"Orca 탭을 열지 못했다: {error}\n이 명령을 터미널에서 직접 실행하면 같은 세션이 뜬다:\n  {line}")
    members.update(folder, member["name"], terminal=made["terminal"]["handle"])
    if again and member.get("started") and not has_conversation(member["sessions"][-1]):
        print("저장된 대화가 없어 빈 대화로 시작한다. 처음 받은 할 일은 역할의 지침과 함께 전달된다.")
    print(f"{member['name']} ({member['role']}) 세션을 {'다시 ' if again else ''}띄웠다: {member['cwd']}\n모델: {member.get('model') or 'Claude Code의 기본값'}, effort: {member.get('effort') or '그 모델의 기본값'}")


def described(path):
    try:
        return members.read_role(path).get("description", "")
    except ValueError as error:
        return f"읽을 수 없다. {error}"


def show(root, folder):
    found = members.roles(root)
    print("역할:\n" + ("\n".join(f"  {name}: {described(path)}" for name, path in found.items()) or f"  정한 역할 없음. {root}/.agents/kein/roles/<역할>.md에 작성한다. 형식: {ROLE_FORMAT}") + ("" if GENERAL in found else f"\n  {GENERAL}: 역할 없이 지금 설정을 그대로 가진 세션"))
    live = live_sessions()
    state = lambda m: "상태를 확인하지 못함" if live is None else "실행 중" if set(m["sessions"]) & set(live) else "멈춤"
    rows = [f"  {m['name']} ({m['role']}): {state(m)}" for m in members.load(folder)]
    print("팀원:\n" + ("\n".join(rows) or "  없음"))


def resume(name, folder):
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"`{name}`이라는 팀원이 없다. `kein open`으로 목록을 본다.")
    if os.environ.get("CLAUDE_CODE_SESSION_ID") in member["sessions"]:
        stop("자기 세션은 다시 띄울 수 없다. 다른 터미널이나 lead 세션에서 실행한다.")
    live = live_sessions()
    if live is None:
        stop(f"`{name}`이 실행 중인지 확인하지 못했다. `claude agents --json`이 동작하는지 확인하고 다시 실행한다.")
    running = [a for s, a in live.items() if s in member["sessions"]]
    if any(a.get("status") == "busy" for a in running):
        stop(f"`{name}`이 일하고 있다. 끝난 뒤 다시 실행한다.")
    source = Path(member["role_file"]) if member["role_file"] else None
    if member.get("asked") and (member["plain"] or source.is_file()):  # 띄운 뒤에 고친 역할을 적용한다. 시작 폴더는 대화가 그 폴더에 저장되므로 바꾸지 않는다
        role, asked, target = members.read_role(source) if source else members.EMPTY, member["asked"], Path(member["root"])
        mcp, skills = tools(source.parents[3] if source else target, role, asked["mcp"], asked["skills"])
        settled, settings = settle(role, asked, name, target, Path(member["cwd"]), skills)
        member = members.update(folder, name, **settled)
        write_settings(folder, name, settings, mcp)
    # 같은 대화를 두 프로세스가 이어 쓰면 기록이 섞이므로, 원래 탭을 닫지 못하면 띄우지 않는다.
    # 잠든 탭도 누르면 되살아나므로 닫는다. 팀원은 멈췄는데 탭이 살아 있으면 다른 일에 쓰는 것이므로 두고 새 탭을 연다.
    tab = member.get("terminal")
    shown, unknown = orca("terminal", "show", "--terminal", tab) if tab else (None, None)
    if unknown and not running:
        print(f"주의: `{name}`의 원래 탭을 확인하지 못했다. 그 탭이 남아 있으면 누르지 말고 닫는다. 누르면 같은 대화가 두 곳에서 이어진다.")
    asleep = shown and not shown.get("terminal", shown).get("connected")
    if running or asleep:
        _, error = orca("terminal", "close", "--terminal", tab or "없음")
        if error and asleep and not running:
            print(f"주의: `{name}`의 잠든 탭을 닫지 못했다({error}). 그 탭은 누르지 말고 닫는다. 누르면 같은 대화가 두 곳에서 이어진다.")
        elif error:
            stop(f"`{name}`의 탭을 닫지 못했다: {error}\n그 탭을 직접 닫고 다시 실행한다.")
    launch(member, folder, has_orca(), again=True)


def forget(name, folder):
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"`{name}`이라는 팀원이 없다. `kein open`으로 목록을 본다.")
    live = live_sessions()
    if live is None or set(live) & set(member["sessions"]):
        stop(f"`{name}`이 실행 중이거나 상태를 확인하지 못했다. 세션을 닫고 다시 실행한다.")
    for path in (folder / f"{name}.json", *(folder / "launch").glob(f"{glob.escape(name)}.*")):
        path.unlink(missing_ok=True)
    print(f"{name}의 기록을 지웠다." + (f" 대화를 다시 열려면 {member['cwd']}에서 `claude --resume {member['sessions'][-1]}`을 실행한다." if has_conversation(member["sessions"][-1]) else ""))


def moved(pattern, old, new):
    """`--in`으로 시작 폴더를 바꾸면, 원래 폴더 안을 가리키던 수정 범위도 함께 옮긴다."""
    old = os.path.normpath(old or ".")
    inside = os.path.relpath(os.path.normpath(pattern), old)
    return pattern if old == "." or inside.startswith("..") else os.path.normpath(os.path.join(new, inside))


def settle(role, asked, name, target, cwd, skills):
    """역할과 이번만의 옵션으로 정한 팀원의 기록과 Claude Code 설정."""
    write = [moved(p, role.get("cwd"), asked["folder"]) for p in role["write"]] if asked["folder"] else role["write"]
    settings = {"env": {"KEIN_MEMBER": name}, "skillOverrides": {s: "on" for s in skills}}
    inherited = target / ".claude" / "settings.json"
    if cwd != target and inherited.exists():  # 하위 폴더에서 시작하면 루트의 설정은 읽히지 않는다
        # 하위 폴더의 세션에서 이 변수는 하위 폴더를 가리키므로 루트의 경로로 바꾼다
        text = re.sub(r"\$\{CLAUDE_PROJECT_DIR(?::-[^}]*)?\}|\$CLAUDE_PROJECT_DIR\b", lambda _: json.dumps(str(target))[1:-1], inherited.read_text(encoding="utf-8"))
        try:
            settings = merged(json.loads(text), settings)
        except ValueError as error:
            stop(f"{inherited}를 읽을 수 없다: {error}")
    return {"body": role["body"], "write": write, "model": asked["model"] or role.get("model"), "effort": asked["effort"] or role.get("effort"), "asked": asked}, settings


def write_settings(folder, name, settings, mcp):
    (folder / "launch").mkdir(exist_ok=True)
    (folder / "launch" / f"{name}.settings.json").write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "launch" / f"{name}.mcp.json").write_text(json.dumps(mcp, ensure_ascii=False, indent=1), encoding="utf-8")


def open_member(o, task):
    here = Path.cwd()
    folder = members.store(here)
    if not folder and not (o.role or o.resume or o.forget):
        return print("git 저장소가 아니어서 세션을 띄울 수 없다.")
    if not folder:
        stop("git 저장소 안에서 실행한다.")
    root = members.top(here)
    try:
        if o.forget and (o.role or o.resume is not None):
            stop("`--forget`은 다른 역할이나 `--resume`과 함께 쓰지 않는다.")
        if o.forget:
            return forget(o.forget, folder)
        if o.resume:
            return resume(o.resume, folder)
        if not o.role or o.resume == "":
            return show(root, folder)
        found = members.roles(root)
        if o.role in members.KINDS:
            stop(f"`{o.role}`은 역할 이름으로 쓰지 않는다. 그 세션에 줄 지침은 {root}/.agents/kein/prompts/의 파일에 `for: {o.role}`로 적는다.")
        plain = o.role == GENERAL and GENERAL not in found
        if o.role not in found and not plain:
            stop(f"역할 `{o.role}`이 없다. 있는 역할: {', '.join([*found, GENERAL])}. 새 역할은 {root}/.agents/kein/roles/{o.role}.md에 작성한다. 형식: {ROLE_FORMAT}")
        role = members.EMPTY if plain else members.read_role(found[o.role])
        mcp, skills = tools(root, role, o.mcp, o.skills)
    except ValueError as error:
        stop(str(error))
    words = re.sub(r"[^\w-]+", "-", o.name or "-".join([o.role, *task.split()[:4]])).strip("-")
    name, taken = words[:60], {m["name"] for m in members.load(folder)}
    if o.name and name in taken:
        stop(f"`{name}`은 이미 있다. 이어서 하려면 `kein open --resume {name}`을 실행한다.")
    name = next(n for n in (name, *(f"{name}-{i}" for i in range(2, 1000))) if n not in taken)
    if (o.base or o.issue) and not o.worktree:
        stop("`--base`와 `--issue`는 `--worktree`와 함께 적는다.")
    if o.folder and (Path(o.folder).is_absolute() or os.path.normpath(o.folder).startswith("..")):
        stop("`--in`에는 저장소 루트를 기준으로 한 폴더를 적는다.")
    target, orca_here = root, has_orca()
    if o.worktree:
        target = worktree(root, o.worktree, o.base, o.issue, o.print, orca_here)
    elif role["worktree"] and not o.here:
        stop(f"`{o.role}` 역할은 새 작업 트리에서 일한다. `--worktree <브랜치 이름>`을 적거나, 지금 체크아웃에서 하려면 `--here`를 붙인다.")
    fresh = target is None  # `--print`이고 아직 없는 작업 트리
    target = target or root
    cwd = target / (o.folder or role.get("cwd") or ".")
    if not cwd.is_dir():
        stop(f"시작할 폴더가 없다: {cwd}")
    cwd = Path(os.path.normpath(cwd))
    asked = {"folder": o.folder, "mcp": o.mcp, "skills": o.skills, "model": o.model, "effort": o.effort}
    settled, settings = settle(role, asked, name, target, cwd, skills)
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    lead = (live_sessions() or {}).get(session) if session and not o.no_lead else None
    if session and not o.no_lead and not (lead and lead.get("name")):
        lead = None
        print("주의: 이 세션의 이름을 확인하지 못해 팀원이 여기로 보고하지 않는다. 결과는 그 탭에서 확인한다.")
    member = {"name": name, "role": o.role, "plain": plain, "role_file": "" if plain else str(found[o.role]), "sessions": [str(uuid.uuid4())], "root": str(target), "cwd": str(cwd), "task": task, **settled, "terminal": None,
              "lead": {"name": lead["name"], "session": session, "terminal": os.environ.get("ORCA_TERMINAL_HANDLE")} if lead else None}
    blocked = blocking_import(target, cwd) if cwd != target else None
    if blocked:
        print(f"주의: {blocked}가 다른 파일을 가져오므로 새 탭이 승인 창에서 멈춘다. 그 탭에서 한 번 승인한다.")
    if o.print:
        if fresh:
            member["root"] = f"<{o.worktree} 작업 트리>"
            member["cwd"] = str(Path(member["root"]) / cwd.relative_to(target))
        print(f"역할: {o.role}\n폴더: {member['cwd']}" + (f"\n작업 트리: `{o.worktree}` 브랜치로 새로 만든다" if fresh else "") + f"\n수정할 곳: {', '.join(member['write']) or '제한 없음'}\nMCP: {', '.join(mcp['mcpServers']) or ('지금 설정 그대로' if plain else '없음')}\n켜는 스킬: {', '.join(skills) or '없음'}\n명령(설정 파일은 띄울 때 만든다): {command(member, folder)}")
        return
    members.save(folder, member)
    write_settings(folder, name, settings, mcp)
    launch(member, folder, orca_here)
