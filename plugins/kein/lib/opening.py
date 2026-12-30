# -*- coding: utf-8 -*-
"""`kein open`: start a new Claude Code session with a role in an Orca tab. Without Orca, print the command to run in a terminal."""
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
GENERAL = "general"  # no role file: a session with the user's current settings
ROLE_FORMAT = Path(__file__).resolve().parent.parent / "skills" / "setup" / "role.md"


def stop(message):
    raise SystemExit(f"kein: {message}")


def orca(*args):
    """Result of an Orca command, or the reason it failed."""
    try:
        done = subprocess.run(["orca", *map(str, args), "--json"], capture_output=True, text=True)
        answer = json.loads(done.stdout)
    except (OSError, ValueError):
        return None, "cannot run Orca"
    return (answer["result"], None) if answer.get("ok") else (None, (answer.get("error") or {}).get("message", "no reason given"))


def has_orca():
    """Whether this computer's `orca` is the Orca that opens terminal tabs. Linux has a screen reader of the same name."""
    if not shutil.which("orca"):
        return False
    try:
        answer = json.loads(subprocess.run(["orca", "status", "--json"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL).stdout)
        return answer.get("ok") is True
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        return False


def default_branch(root):
    """The remote's default branch, else the branch of the main checkout."""
    remote = members.git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    main = members.git(root, "worktree", "list", "--porcelain").split("\n\n")[0]
    return remote or next((l[len("branch refs/heads/"):] for l in main.splitlines() if l.startswith("branch ")), "HEAD")


def live_sessions():
    """Name and status of each running session by session ID. None if it cannot be checked."""
    try:
        done = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True)
        return {a["sessionId"]: a for a in json.loads(done.stdout) if a.get("sessionId")}
    except (OSError, ValueError, TypeError):
        return None


def has_conversation(session):
    """Whether the session has a saved conversation. Without one, `--resume` cannot continue it."""
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return any(home.glob(f"projects/*/{session}.jsonl"))


def tools(root, role, more_mcp, more_skills):
    """The MCP config the role uses and the skills to turn on."""
    catalog = root / ".agents" / "kein" / "mcp.json"
    servers = json.loads(catalog.read_text(encoding="utf-8")).get("mcpServers", {}) if catalog.exists() else {}
    wanted = role["mcp"] + more_mcp
    missing = [name for name in wanted if name not in servers]
    if missing:
        stop(f"MCP {', '.join(missing)} is not in {catalog}. Names there: {', '.join(servers) or 'none'}")
    known = {p.parent.name for base in (Path.home(), root) for p in (base / ".claude" / "skills").glob("*/SKILL.md")}
    on = set()
    for pattern in role["skills"] + more_skills:
        found = fnmatch.filter(known, pattern)
        if not found:
            stop(f"No skill matches `{pattern}`. Use a name from ~/.claude/skills or the repository's .claude/skills.")
        on.update(found)
    return {"mcpServers": {name: servers[name] for name in wanted}}, sorted(on)


def merged(base, extra):
    out = copy.deepcopy(base)
    for key, value in extra.items():
        out[key] = merged(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def blocking_import(root, cwd):
    """A parent CLAUDE.md that raises an approval dialog when starting in a subfolder. None if already approved."""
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
    """The branch's worktree, and whether Orca has just made it. Creates it if there is none."""
    for block in members.git(root, "worktree", "list", "--porcelain").split("\n\n"):
        if f"branch refs/heads/{branch}" in block.splitlines():
            path = Path(block.splitlines()[0][len("worktree "):])
            if not path.is_dir():
                stop(f"{path}, recorded as the worktree of `{branch}`, does not exist. If you removed it, run `git worktree prune` and try again.")
            if base or issue:
                print(f"`{branch}` already has a worktree, so `--base` and `--issue` are not used.")
            return path, False
    if pretend:
        return None, False
    if not orca_here:
        main = Path(members.git(root, "worktree", "list", "--porcelain").splitlines()[0][len("worktree "):])
        path = main.parent / f"{main.name}-{branch.replace('/', '-')}"
        exists = lambda ref: members.git(root, "rev-parse", "--verify", "--quiet", ref)
        if exists(f"refs/heads/{branch}"):
            start, how = branch, [branch]
        elif exists(f"refs/remotes/origin/{branch}"):  # creating a remote-only branch anew would drop the work already done
            start, how = f"origin/{branch}", ["--track", "-b", branch, f"origin/{branch}"]
        else:  # with tracking, `git push` could go to the start branch
            start = base or default_branch(root)
            how = ["--no-track", "-b", branch, start]
        done = subprocess.run(["git", "-C", str(root), "worktree", "add", str(path), *how], capture_output=True, text=True)
        if done.returncode:
            stop(f"could not create the worktree: {done.stderr.strip()}")
        print(f"Created the worktree: {path} (starting from {start})" + (f"\nIssue {issue} was not linked. Put its URL in the task." if issue else ""))
        return path, False
    args = ["worktree", "create", "--name", branch.replace("/", "-"), "--branch", branch]
    args += ["--base-branch", base] if base else []
    args += ["--issue", issue] if issue else []
    made, error = orca(*args)
    if error:
        stop(f"could not create the worktree: {error}")
    return Path(made["worktree"]["path"]), True


def close_blank(path, mine):
    """Close the blank shell tab `orca worktree create` opened alongside. Nobody uses it once the new session has its own tab.

    Orca titles it `Terminal <number>` or the worktree's name. A tab with another title may be a setup hook still running, so it stays; a failure here does not affect opening the session.
    """
    config = path / "orca.yaml"
    if config.is_file() and "defaultTabs" in config.read_text(encoding="utf-8", errors="replace"):
        return  # a tab the repository defines can share a blank tab's title while running a command
    found, _ = orca("terminal", "list", "--worktree", f"path:{path}")
    for tab in (found or {}).get("terminals") or []:
        title = tab.get("title") or ""
        if tab.get("handle") != mine and not tab.get("agentIdentity") and (re.fullmatch(r"Terminal \d+", title) or title == path.name):
            orca("terminal", "close", "--terminal", tab.get("handle"), "--tab")


def command(member, folder):
    """Shell command that starts the session: continues the saved conversation, else starts a new one."""
    files, last = folder / "launch" / member["name"], member["sessions"][-1]
    words = ["claude", "--resume" if has_conversation(last) else "--session-id", last, "--name", member["name"]]
    words += [w for flag in ("model", "effort") if member.get(flag) for w in (f"--{flag}", member[flag])]
    words += ["--settings", f"{files}.settings.json", *([] if member.get("plain") else ["--strict-mcp-config"]), "--mcp-config", f"{files}.mcp.json"]
    words += ["--add-dir", member["root"]] if member["cwd"] != member["root"] else []
    words += ["--", member["task"]] if member["task"] and not member.get("started") else []
    return f"cd {shlex.quote(member['cwd'])} && exec {shlex.join(words)}"


def write_script(member, folder, again=False):
    """Write the script that starts the session; return a command that works even in a terminal without `kein` on PATH."""
    script, guard = folder / "launch" / f"{member['name']}.sh", ""
    if again:  # run without ending the original session, two processes write one conversation
        notice = f"kein: The conversation of {member['name']} is open elsewhere. End that session with /exit and run this again."
        unsure = "kein: Could not check whether the conversation is open elsewhere, so it was not started. Check that `claude agents --json` works."
        guard = f"open=$(claude agents --json) || {{ echo {shlex.quote(unsure)}; exit 1; }}\ncase $open in *{member['sessions'][-1]}*) echo {shlex.quote(notice)}; exit 1;; esac\n"
    script.write_text(guard + command(member, folder) + "\n", encoding="utf-8")
    return f"sh {shlex.quote(str(script))}"


def launch(member, folder, orca_here, again=False):
    line = write_script(member, folder, again)
    if not orca_here:
        print(f"Orca is not available, so no tab was opened. Run this in a new terminal to start the {member['name']} ({member['role']}) session:\n  {line}")
        return
    made, error = orca("terminal", "create", "--worktree", f"path:{member['root']}", "--title", member["name"], "--command", line)
    if error:
        stop(f"could not open an Orca tab: {error}\nRun this command in a terminal yourself to start the same session:\n  {line}")
    members.update(folder, member["name"], terminal=made["terminal"]["handle"])
    if again and member.get("started") and not has_conversation(member["sessions"][-1]):
        print("There is no saved conversation, so it starts empty. The first task is delivered with the role's instructions.")
    model, effort = member.get("model") or "Claude Code's default", member.get("effort") or "that model's default"
    print(f"{'Restarted' if again else 'Started'} the {member['name']} ({member['role']}) session: {member['cwd']}\nModel: {model}, effort: {effort}")
    return made["terminal"]["handle"]


def described(path):
    try:
        return members.read_role(path).get("description", "")
    except ValueError as error:
        return f"cannot be read. {error}"


def show(root, folder):
    found = members.roles(root)
    print("Roles:\n" + ("\n".join(f"  {name}: {described(path)}" for name, path in found.items()) or f"  No roles defined. Write one in {root}/.agents/kein/roles/<role>.md. Format: {ROLE_FORMAT}") + ("" if GENERAL in found else f"\n  {GENERAL}: a session with no role, keeping your current settings"))
    live = live_sessions()
    state = lambda m: "status unknown" if live is None else "running" if set(m["sessions"]) & set(live) else "stopped"
    rows = [f"  {m['name']} ({m['role']}): {state(m)}" for m in members.load(folder)]
    print("Members:\n" + ("\n".join(rows) or "  none"))


def alive(pid):
    """Whether the process remains. Without a pid its end cannot be confirmed, so it counts as remaining."""
    try:
        os.kill(pid, 0) if pid else None
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def close_and_wait(tab, running):
    """Close the original session's tab and wait for the process to end. Return the reason if that cannot be confirmed."""
    _, error = orca("terminal", "close", "--terminal", tab or "none")
    if error:
        return f"could not close the tab: {error}"
    for _ in range(100):
        if not any(alive(a.get("pid")) for a in running):
            return None
        time.sleep(0.1)
    return "the tab was closed but the process did not end"


def watching(tab, root):
    """Whether the user is looking at this tab now. No, if it cannot be checked."""
    trees, shown = orca("worktree", "ps")[0] or {}, orca("terminal", "show", "--terminal", tab)[0] or {}
    if not any(w.get("isActive") and w.get("path") == root for w in trees.get("worktrees") or []):
        return False
    layout = (orca("terminal", "list", "--worktree", f"path:{root}", "--include-visual-layouts")[0] or {}).get("visualLayouts")
    tab_id = shown.get("terminal", {}).get("tabId")
    return bool(tab_id) and f'"activeTabId": "{tab_id}"' in json.dumps(layout)


def alone(name, folder):
    """Lock that keeps one member from being restarted in two places at once. Released when the process ends or becomes claude."""
    (folder / "launch").mkdir(exist_ok=True)
    lock = open(folder / "launch" / f"{name}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stop(f"`{name}` is already being restarted elsewhere.")
    return lock


def by_hand(name, line):
    return f"End the session of `{name}` with `/exit`, then run this command in a terminal to continue the same conversation with the role's settings:\n  {line}"


def resume(name, folder):
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"No member named `{name}`. See the list with `kein open`.")
    lock = alone(name, folder)
    mine = os.environ.get("CLAUDE_CODE_SESSION_ID") in member["sessions"]
    live = live_sessions()
    if live is None:
        stop(f"Could not check whether `{name}` is running. Check that `claude agents --json` works and run this again.")
    running = [a for s, a in live.items() if s in member["sessions"]]
    if not mine and any(a.get("status") == "busy" for a in running):
        stop(f"`{name}` is working. Run this again after it finishes.")
    source = Path(member["role_file"]) if member["role_file"] else None
    if member.get("asked") and (member["plain"] or source.is_file()):  # apply role edits made after the start; the start folder stays, as the conversation is saved under it
        role, asked, target = members.read_role(source) if source else members.EMPTY, member["asked"], Path(member["root"])
        mcp, skills = tools(source.parents[3] if source else target, role, asked["mcp"], asked["skills"])
        settled, settings = settle(role, asked, name, target, Path(member["cwd"]), skills)
        member = members.update(folder, name, **settled)
        write_settings(folder, name, settings, mcp)
    if mine:
        return hand_over(member, folder, running, lock)
    # Two processes writing one conversation mix its records, so do not start unless the original session is confirmed ended.
    # A sleeping tab revives when clicked, so close it. A stopped member's live tab is used for something else: leave it and open a new one.
    tab = member.get("terminal")
    shown, unknown = orca("terminal", "show", "--terminal", tab) if tab else (None, None)
    if unknown and not running:
        print(f"Warning: could not check the original tab of `{name}`. If it is still there, do not click it; close it. Clicking it continues the same conversation in two places.")
    asleep = shown and not shown.get("terminal", shown).get("connected")
    if running or asleep:
        error = close_and_wait(tab, running)
        if error and asleep and not running:
            print(f"Warning: could not close the sleeping tab of `{name}` ({error}). Close it, and do not click it. Clicking it continues the same conversation in two places.")
        elif error:
            stop(f"`{name}`: {error}\n{by_hand(name, write_script(member, folder, again=True))}")
    launch(member, folder, has_orca(), again=True)


def hand_over(member, folder, running, lock):
    """Reopen one's own session. A process cannot end itself while running a command, so a new tab is opened to take over."""
    name, line = member["name"], write_script(member, folder, again=True)
    tab = member.get("terminal")
    shown, error = orca("terminal", "show", "--terminal", tab) if tab and has_orca() else (None, "this session is not in an Orca tab")
    if not error and (len(running) != 1 or not running[0].get("pid")):
        error = "could not identify a single process writing this conversation"
    if not error:
        take = shlex.join([sys.executable, str(KEIN), "open", "--resume", name, "--take-over", str(running[0]["pid"])])
        lock.close()  # the new tab takes it over
        _, error = orca("terminal", "create", "--worktree", f"path:{member['root']}", "--title", name, "--command", take)
    if error:
        return print(f"Cannot reopen automatically: {error}\nPass the following to the user as it is. {by_hand(name, line)}")
    print("Opened a new tab. When this turn ends, the new tab closes this one and continues the same conversation with the role's settings.\n"
          "Running background tasks keep the new tab waiting, so finish them first. "
          "Tell the user the tab is about to change and that text being typed is not carried over, then end the turn without starting other work.")


def take_over(name, pid, folder):
    """Runs in the tab `hand_over` opened: wait for the original session's turn to end, close it, and continue the conversation in this tab."""
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"No member named `{name}`.")
    lock = alone(name, folder)  # the lock is released when this variable goes away
    status = lambda: next((a.get("status") for a in (live_sessions() or {}).values() if a.get("pid") == pid), None)  # `/clear` changes the session ID
    if not status():
        stop(f"Could not find the original session of `{name}`, so nothing was closed. {by_hand(name, write_script(member, folder, again=True))}")
    print(f"When `{name}` finishes its answer, its tab is closed and the conversation continues here. Press Ctrl+C to stop.", flush=True)
    try:
        quiet, until = 0, time.time() + 300
        while quiet < 2 and alive(pid):  # check twice: the next message can start right as a turn ends
            if time.time() > until:
                stop(f"`{name}` was still working after 5 minutes, so this stopped. The original tab is unchanged. Ask again in that conversation after its work or background tasks finish.")
            time.sleep(1)
            quiet = quiet + 1 if status() == "idle" else 0
    except KeyboardInterrupt:
        stop("Stopped. The original tab is unchanged.")
    member = next(m for m in members.load(folder) if m["name"] == name)  # a `/clear` during the wait changed the conversation
    line, here = write_script(member, folder, again=True), os.environ.get("ORCA_TERMINAL_HANDLE")
    follow = here and member.get("terminal") and watching(member["terminal"], member["root"])  # do not move the view of a user looking at another tab
    if alive(pid):
        error = close_and_wait(member.get("terminal"), [{"pid": pid}])
        if error:
            stop(f"`{name}`: {error}\n{by_hand(name, line)}")
    members.update(folder, name, terminal=here)
    if follow:
        orca("terminal", "switch", "--terminal", here)
    print(f"If the conversation does not open, reopen it with this command:\n  {line}", flush=True)
    os.execvp("sh", shlex.split(line))


def forget(name, folder):
    member = next((m for m in members.load(folder) if m["name"] == name), None)
    if not member:
        stop(f"No member named `{name}`. See the list with `kein open`.")
    live = live_sessions()
    if live is None or set(live) & set(member["sessions"]):
        stop(f"`{name}` is running, or its status could not be checked. Close the session and run this again.")
    for path in (folder / f"{name}.json", *(folder / "launch").glob(f"{glob.escape(name)}.*")):
        path.unlink(missing_ok=True)
    print(f"Removed the record of {name}." + (f" To reopen the conversation, run `claude --resume {member['sessions'][-1]}` in {member['cwd']}." if has_conversation(member["sessions"][-1]) else ""))


def moved(pattern, old, new):
    """When `--in` changes the start folder, a write scope pointing inside the original folder moves with it."""
    old = os.path.normpath(old or ".")
    inside = os.path.relpath(os.path.normpath(pattern), old)
    return pattern if old == "." or inside.startswith("..") else os.path.normpath(os.path.join(new, inside))


def settle(role, asked, name, target, cwd, skills):
    """Member record fields and Claude Code settings from the role and this time's options."""
    write = [moved(p, role.get("cwd"), asked["folder"]) for p in role["write"]] if asked["folder"] else role["write"]
    settings = {"env": {"KEIN_MEMBER": name}, "skillOverrides": {s: "on" for s in skills}}
    inherited = target / ".claude" / "settings.json"
    if cwd != target and inherited.exists():  # the root's settings are not read when starting in a subfolder
        # in a subfolder session this variable points at the subfolder, so put the root's path
        text = re.sub(r"\$\{CLAUDE_PROJECT_DIR(?::-[^}]*)?\}|\$CLAUDE_PROJECT_DIR\b", lambda _: json.dumps(str(target))[1:-1], inherited.read_text(encoding="utf-8"))
        try:
            settings = merged(json.loads(text), settings)
        except ValueError as error:
            stop(f"{inherited} cannot be read: {error}")
    return {"body": role["body"], "write": write, "model": asked["model"] or role.get("model"), "effort": asked["effort"] or role.get("effort"), "asked": asked}, settings


def write_settings(folder, name, settings, mcp):
    (folder / "launch").mkdir(exist_ok=True)
    (folder / "launch" / f"{name}.settings.json").write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "launch" / f"{name}.mcp.json").write_text(json.dumps(mcp, ensure_ascii=False, indent=1), encoding="utf-8")


def open_member(o, task):
    here = Path.cwd()
    folder = members.store(here)
    if not folder and not (o.role or o.resume or o.forget):
        return print("Not a git repository, so no session can be started.")
    if not folder:
        stop("Run this inside a git repository.")
    root = members.top(here)
    try:
        if o.forget and (o.role or o.resume is not None):
            stop("Do not use `--forget` with a role or `--resume`.")
        if o.forget:
            return forget(o.forget, folder)
        if o.resume and o.print:
            stop("Do not use `--print` with `--resume`. Nothing was restarted.")
        if o.resume:
            return take_over(o.resume, o.take_over, folder) if o.take_over else resume(o.resume, folder)
        if not o.role or o.resume == "":
            return show(root, folder)
        found = members.roles(root)
        if o.role in members.KINDS:
            stop(f"`{o.role}` is not used as a role name. Write instructions for that session in a file under {root}/.agents/kein/prompts/ with `for: {o.role}`.")
        plain = o.role == GENERAL and GENERAL not in found
        if o.role not in found and not plain:
            stop(f"No role `{o.role}`. Existing roles: {', '.join([*found, GENERAL])}. Write a new role in {root}/.agents/kein/roles/{o.role}.md. Format: {ROLE_FORMAT}")
        role = members.EMPTY if plain else members.read_role(found[o.role])
        mcp, skills = tools(root, role, o.mcp, o.skills)
    except ValueError as error:
        stop(str(error))
    words = re.sub(r"[^\w-]+", "-", o.name or "-".join([o.role, *task.split()[:4]])).strip("-")
    name, taken = words[:60], {m["name"] for m in members.load(folder)}
    if o.name and name in taken:
        stop(f"`{name}` already exists. To continue it, run `kein open --resume {name}`.")
    name = next(n for n in (name, *(f"{name}-{i}" for i in range(2, 1000))) if n not in taken)
    if (o.base or o.issue) and not o.worktree:
        stop("Give `--base` and `--issue` together with `--worktree`.")
    if o.folder and (Path(o.folder).is_absolute() or os.path.normpath(o.folder).startswith("..")):
        stop("Give `--in` a folder relative to the repository root.")
    target, orca_here, made = root, has_orca(), False
    if o.worktree:
        target, made = worktree(root, o.worktree, o.base, o.issue, o.print, orca_here)
    elif role["worktree"] and not o.here:
        stop(f"The `{o.role}` role works in a new worktree. Give `--worktree <branch name>`, or add `--here` to work in the current checkout.")
    fresh = target is None  # `--print` with a worktree that does not exist yet
    target = target or root
    cwd = target / (o.folder or role.get("cwd") or ".")
    if not cwd.is_dir():
        stop(f"The start folder does not exist: {cwd}")
    cwd = Path(os.path.normpath(cwd))
    asked = {"folder": o.folder, "mcp": o.mcp, "skills": o.skills, "model": o.model, "effort": o.effort}
    settled, settings = settle(role, asked, name, target, cwd, skills)
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    lead = (live_sessions() or {}).get(session) if session and not o.no_lead else None
    if session and not o.no_lead and not (lead and lead.get("name")):
        lead = None
        print("Warning: could not confirm this session's name, so the member will not report here. Check the result in its tab.")
    member = {"name": name, "role": o.role, "plain": plain, "role_file": "" if plain else str(found[o.role]), "sessions": [str(uuid.uuid4())], "root": str(target), "cwd": str(cwd), "task": task, **settled, "terminal": None,
              "lead": {"name": lead["name"], "session": session, "terminal": os.environ.get("ORCA_TERMINAL_HANDLE")} if lead else None}
    blocked = blocking_import(target, cwd) if cwd != target else None
    if blocked:
        print(f"Warning: {blocked} imports another file, so the new tab stops at an approval dialog. Approve it once in that tab.")
    if o.print:
        if fresh:
            member["root"] = f"<{o.worktree} worktree>"
            member["cwd"] = str(Path(member["root"]) / cwd.relative_to(target))
        print(f"Role: {o.role}\nFolder: {member['cwd']}" + (f"\nWorktree: a new one on branch `{o.worktree}`" if fresh else "") + f"\nMay change: {', '.join(member['write']) or 'no limit'}\nMCP: {', '.join(mcp['mcpServers']) or ('current settings' if plain else 'none')}\nSkills turned on: {', '.join(skills) or 'none'}\nCommand (settings files are written at start): {command(member, folder)}")
        return
    members.save(folder, member)
    write_settings(folder, name, settings, mcp)
    tab = launch(member, folder, orca_here)
    if made:
        close_blank(target, tab)
