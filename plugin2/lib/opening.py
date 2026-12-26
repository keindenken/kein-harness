# -*- coding: utf-8 -*-
"""`kein open`: 역할을 가진 새 Claude Code 세션을 Orca 탭에 띄운다. Orca가 없으면 터미널에서 실행할 명령을 출력한다."""
import copy
import fcntl
import fnmatch
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import members


KEIN = Path(__file__).resolve().parent.parent / "bin" / "kein"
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
    """브랜치의 작업 트리와, Orca로 새로 만들었는지. 없으면 만든다."""
    for block in members.git(root, "worktree", "list", "--porcelain").split("\n\n"):
        if f"branch refs/heads/{branch}" in block.splitlines():
            path = Path(block.splitlines()[0][len("worktree "):])
            if not path.is_dir():
                stop(f"`{branch}`의 작업 트리로 기록된 {path}가 없다. 지운 것이 맞으면 `git worktree prune`을 실행하고 다시 한다.")
            if base or issue:
                print(f"`{branch}`의 작업 트리가 이미 있어 `--base`와 `--issue`는 사용하지 않는다.")
            return path, False
    if pretend:
        return None, False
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
        return path, False
    args = ["worktree", "create", "--name", branch.replace("/", "-"), "--branch", branch]
    args += ["--base-branch", base] if base else []
    args += ["--issue", issue] if issue else []
    made, error = orca(*args)
    if error:
        stop(f"작업 트리를 만들지 못했다: {error}")
    return Path(made["worktree"]["path"]), True


def close_blank(path, mine):
    """`orca worktree create`가 함께 연 빈 셸 탭을 닫는다. 새 세션이 자기 탭을 가지면 아무도 쓰지 않는다.

    Orca는 이 탭에 `Terminal <숫자>`나 작업 트리의 이름을 붙인다. 다른 이름의 탭은 아직 도는 설치 훅일 수 있으므로 두고, 실패해도 세션을 여는 일에는 영향이 없다.
    """
    config = path / "orca.yaml"
    if config.is_file() and "defaultTabs" in config.read_text(encoding="utf-8", errors="replace"):
        return  # 저장소가 정한 탭은 명령을 실행하고 있어도 빈 탭과 이름이 같을 수 있다
    found, _ = orca("terminal", "list", "--worktree", f"path:{path}")
    for tab in (found or {}).get("terminals") or []:
        title = tab.get("title") or ""
        if tab.get("handle") != mine and not tab.get("agentIdentity") and (re.fullmatch(r"Terminal \d+", title) or title == path.name):
            orca("terminal", "close", "--terminal", tab.get("handle"), "--tab")


def command(member, folder):
    """세션을 띄우는 셸 명령. 저장된 대화가 있으면 이어서 하고, 없으면 새로 시작한다."""
    files, last = folder / "launch" / member["name"], member["sessions"][-1]
    words = ["claude", "--resume" if has_conversation(last) else "--session-id", last, "--name", member["name"]]
    words += [w for flag in ("model", "effort") if member.get(flag) for w in (f"--{flag}", member[flag])]
    words += ["--settings", f"{files}.settings.json", *([] if member.get("plain") else ["--strict-mcp-config"]), "--mcp-config", f"{files}.mcp.json"]
    words += ["--add-dir", member["root"]] if member["cwd"] != member["root"] else []
    words += ["--", member["task"]] if member["task"] and not member.get("started") else []
    return f"cd {shlex.quote(member['cwd'])} && exec {shlex.join(words)}"


def write_script(member, folder, again=False):
    """세션을 띄우는 스크립트를 쓰고, `kein`이 PATH에 없는 터미널에서도 실행되는 명령을 돌려준다."""
    script, guard = folder / "launch" / f"{member['name']}.sh", ""
    if again:  # 원래 세션을 끝내지 않고 실행하면 같은 대화를 두 프로세스가 이어 쓴다
        notice = f"kein: {member['name']}의 대화가 다른 곳에 열려 있다. 그 세션을 /exit으로 끝내고 다시 실행한다."
        unsure = "kein: 대화가 다른 곳에 열려 있는지 확인하지 못해 띄우지 않았다. `claude agents --json`이 동작하는지 확인한다."
        guard = f"open=$(claude agents --json) || {{ echo {shlex.quote(unsure)}; exit 1; }}\ncase $open in *{member['sessions'][-1]}*) echo {shlex.quote(notice)}; exit 1;; esac\n"
    script.write_text(guard + command(member, folder) + "\n", encoding="utf-8")
    return f"sh {shlex.quote(str(script))}"


def launch(member, folder, orca_here, again=False):
    line = write_script(member, folder, again)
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
    return made["terminal"]["handle"]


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


def alive(pid):
    """프로세스가 남아 있는지. pid를 모르면 끝난 것을 확인할 수 없으므로 남은 것으로 본다."""
    try:
        os.kill(pid, 0) if pid else None
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def close_and_wait(tab, running):
    """원래 세션의 탭을 닫고 프로세스가 끝날 때까지 기다린다. 끝난 것을 확인하지 못하면 이유를 돌려준다."""
    _, error = orca("terminal", "close", "--terminal", tab or "없음")
    if error:
        return f"탭을 닫지 못했다: {error}"
    for _ in range(100):
        if not any(alive(a.get("pid")) for a in running):
            return None
        time.sleep(0.1)
    return "탭을 닫았지만 프로세스가 끝나지 않았다"


def watching(tab, root):
    """사용자가 지금 이 탭을 보고 있는지. 확인하지 못하면 아니라고 본다."""
    trees, shown = orca("worktree", "ps")[0] or {}, orca("terminal", "show", "--terminal", tab)[0] or {}
    if not any(w.get("isActive") and w.get("path") == root for w in trees.get("worktrees") or []):
        return False
    layout = (orca("terminal", "list", "--worktree", f"path:{root}", "--include-visual-layouts")[0] or {}).get("visualLayouts")
    tab_id = shown.get("terminal", {}).get("tabId")
    return bool(tab_id) and f'"activeTabId": "{tab_id}"' in json.dumps(layout)


def alone(name, folder):
    """같은 팀원을 두 곳에서 동시에 다시 띄우지 않게 하는 잠금. 프로세스가 끝나거나 claude로 바뀌면 풀린다."""
    (folder / "launch").mkdir(exist_ok=True)
    lock = open(folder / "launch" / f"{name}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stop(f"다른 곳에서 `{name}`을 다시 띄우고 있다.")
    return lock


def by_hand(name, line):
    return f"`{name}`의 세션을 `/exit`으로 끝낸 뒤 터미널에서 이 명령을 실행하면 같은 대화가 역할의 설정으로 이어진다:\n  {line}"


def resume(name, folder):
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"`{name}`이라는 팀원이 없다. `kein open`으로 목록을 본다.")
    lock = alone(name, folder)
    mine = os.environ.get("CLAUDE_CODE_SESSION_ID") in member["sessions"]
    live = live_sessions()
    if live is None:
        stop(f"`{name}`이 실행 중인지 확인하지 못했다. `claude agents --json`이 동작하는지 확인하고 다시 실행한다.")
    running = [a for s, a in live.items() if s in member["sessions"]]
    if not mine and any(a.get("status") == "busy" for a in running):
        stop(f"`{name}`이 일하고 있다. 끝난 뒤 다시 실행한다.")
    source = Path(member["role_file"]) if member["role_file"] else None
    if member.get("asked") and (member["plain"] or source.is_file()):  # 띄운 뒤에 고친 역할을 적용한다. 시작 폴더는 대화가 그 폴더에 저장되므로 바꾸지 않는다
        role, asked, target = members.read_role(source) if source else members.EMPTY, member["asked"], Path(member["root"])
        mcp, skills = tools(source.parents[3] if source else target, role, asked["mcp"], asked["skills"])
        settled, settings = settle(role, asked, name, target, Path(member["cwd"]), skills)
        member = members.update(folder, name, **settled)
        write_settings(folder, name, settings, mcp)
    if mine:
        return hand_over(member, folder, running, lock)
    # 같은 대화를 두 프로세스가 이어 쓰면 기록이 섞이므로, 원래 세션이 끝난 것을 확인하지 못하면 띄우지 않는다.
    # 잠든 탭도 누르면 되살아나므로 닫는다. 팀원은 멈췄는데 탭이 살아 있으면 다른 일에 쓰는 것이므로 두고 새 탭을 연다.
    tab = member.get("terminal")
    shown, unknown = orca("terminal", "show", "--terminal", tab) if tab else (None, None)
    if unknown and not running:
        print(f"주의: `{name}`의 원래 탭을 확인하지 못했다. 그 탭이 남아 있으면 누르지 말고 닫는다. 누르면 같은 대화가 두 곳에서 이어진다.")
    asleep = shown and not shown.get("terminal", shown).get("connected")
    if running or asleep:
        error = close_and_wait(tab, running)
        if error and asleep and not running:
            print(f"주의: `{name}`의 잠든 탭을 닫지 못했다({error}). 그 탭은 누르지 말고 닫는다. 누르면 같은 대화가 두 곳에서 이어진다.")
        elif error:
            stop(f"`{name}`의 {error}\n{by_hand(name, write_script(member, folder, again=True))}")
    launch(member, folder, has_orca(), again=True)


def hand_over(member, folder, running, lock):
    """자기 세션을 다시 연다. 명령을 실행하는 동안 자기 프로세스를 끝낼 수 없으므로, 새 탭을 열어 이어받게 한다."""
    name, line = member["name"], write_script(member, folder, again=True)
    tab = member.get("terminal")
    shown, error = orca("terminal", "show", "--terminal", tab) if tab and has_orca() else (None, "이 세션이 Orca 탭에 있지 않다")
    if not error and (len(running) != 1 or not running[0].get("pid")):
        error = "이 대화를 쓰는 프로세스를 하나로 정하지 못했다"
    if not error:
        take = shlex.join([sys.executable, str(KEIN), "open", "--resume", name, "--take-over", str(running[0]["pid"])])
        lock.close()  # 새 탭이 이어서 잡는다
        _, error = orca("terminal", "create", "--worktree", f"path:{member['root']}", "--title", name, "--command", take)
    if error:
        return print(f"자동으로 다시 열 수 없다: {error}\n사용자에게 다음을 그대로 전한다. {by_hand(name, line)}")
    print("새 탭을 열었다. 이 턴이 끝나면 새 탭이 이 탭을 닫고 같은 대화를 역할의 설정으로 이어 간다.\n"
          "돌고 있는 백그라운드 작업이 있으면 새 탭이 계속 기다리므로 먼저 끝낸다. "
          "사용자에게 곧 탭이 바뀐다는 것과 입력하던 글은 옮겨지지 않는다는 것을 알리고, 다른 일을 시작하지 않고 턴을 끝낸다.")


def take_over(name, pid, folder):
    """`hand_over`가 연 탭에서 실행된다. 원래 세션의 턴이 끝나기를 기다려 닫고, 이 탭에서 같은 대화를 잇는다."""
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"`{name}`이라는 팀원이 없다.")
    lock = alone(name, folder)  # 변수가 사라지면 잠금도 풀린다
    status = lambda: next((a.get("status") for a in (live_sessions() or {}).values() if a.get("pid") == pid), None)  # `/clear`는 세션 ID를 바꾼다
    if not status():
        stop(f"`{name}`의 원래 세션을 찾지 못해 아무것도 닫지 않았다. {by_hand(name, write_script(member, folder, again=True))}")
    print(f"`{name}`이 답을 마치면 그 탭을 닫고 이 탭에서 대화를 이어 간다. 그만두려면 Ctrl+C를 누른다.", flush=True)
    try:
        quiet, until = 0, time.time() + 300
        while quiet < 2 and alive(pid):  # 턴이 끝나고 다음 메시지가 바로 시작될 수 있어 두 번 확인한다
            if time.time() > until:
                stop(f"`{name}`이 5분이 지나도 일하고 있어 그만두었다. 원래 탭은 그대로다. 하던 일이나 백그라운드 작업이 끝난 뒤 그 대화에서 다시 요청한다.")
            time.sleep(1)
            quiet = quiet + 1 if status() == "idle" else 0
    except KeyboardInterrupt:
        stop("그만두었다. 원래 탭은 그대로다.")
    member = next(m for m in members.load(folder) if m["name"] == name)  # 기다리는 동안 `/clear`했으면 대화가 바뀌었다
    line, here = write_script(member, folder, again=True), os.environ.get("ORCA_TERMINAL_HANDLE")
    follow = here and member.get("terminal") and watching(member["terminal"], member["root"])  # 다른 탭을 보고 있으면 화면을 옮기지 않는다
    if alive(pid):
        error = close_and_wait(member.get("terminal"), [{"pid": pid}])
        if error:
            stop(f"`{name}`의 {error}\n{by_hand(name, line)}")
    members.update(folder, name, terminal=here)
    if follow:
        orca("terminal", "switch", "--terminal", here)
    print(f"대화가 열리지 않으면 이 명령으로 다시 연다:\n  {line}", flush=True)
    os.execvp("sh", shlex.split(line))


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
        if o.resume and o.print:
            stop("`--print`는 `--resume`과 함께 쓰지 않는다. 다시 띄우지 않았다.")
        if o.resume:
            return take_over(o.resume, o.take_over, folder) if o.take_over else resume(o.resume, folder)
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
    target, orca_here, made = root, has_orca(), False
    if o.worktree:
        target, made = worktree(root, o.worktree, o.base, o.issue, o.print, orca_here)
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
    tab = launch(member, folder, orca_here)
    if made:
        close_blank(target, tab)
