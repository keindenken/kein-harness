#!/usr/bin/env python3
"""Run Claude Code in a clean room: a directory whose session sees only that directory.

  cleanroom.py run DIR [--allow PATH]... [--room-config] [--raw] [-- claude args...]
  cleanroom.py audit DIR [--watch PATH]...      check the last run after the fact

Three layers: launch flags remove inherited context, the OS sandbox limits shell reads,
and a PreToolUse guard limits the file tools. Web and other tools stay as they are.
State (settings, logs) lives outside DIR, so the session can neither read nor rewrite it.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HOME = Path.home()
STATE = Path(os.environ.get("CLEANROOM_STATE") or HOME / ".cache" / "cleanroom")
# Same list the eval uses, plus the session's own markers.
SCRUB = ("CLAUDE_CODE_", "CLAUDECODE", "CLAUDE_EFFORT", "CLAUDE_PLUGIN", "CLAUDE_PROJECT", "CLAUDE_ENV", "ORCA_", "KEIN_", "OTEL_")


def inside(path, roots):
    return any(path == r or path.startswith(r.rstrip("/") + "/") for r in roots)


def state_for(room):
    return STATE / hashlib.sha256(str(room).encode()).hexdigest()[:12]


def toolchains(path):
    """PATH directories under HOME, so node/uv/etc. keep working; plugin bins are dropped from PATH itself."""
    keep, allow = [], []
    for entry in path.split(os.pathsep):
        p = Path(entry)
        if not entry or (p.name == "bin" and (p.parent / ".claude-plugin" / "plugin.json").is_file()):
            continue
        keep.append(entry)
        real = p.resolve()
        if real.is_relative_to(HOME) and real != HOME and real.is_dir():
            # A prefix like ~/.nvm/versions/node/v24 opens whole; a direct child of HOME such as ~/.grok holds its own records, so only its bin does.
            wide = real.name == "bin" and real.parent.parent not in (HOME, *HOME.parents) and real.parent != HOME / ".local"
            allow.append(str(real.parent if wide else real))
    return os.pathsep.join(keep), sorted(set(allow))


def run(o, extra):
    room = Path(o.dir).resolve(); room.mkdir(parents=True, exist_ok=True)
    if room == HOME or room in HOME.parents:
        sys.exit(f"cleanroom: {room} contains the home directory")
    if re.search(r"[*?\[\]{}!()]", str(room)):
        sys.exit("cleanroom: the path holds a glob character, which breaks the exclusion and the sandbox rules")
    for name in ("settings.json", "settings.local.json"):
        if o.room_config and (room / ".claude" / name).is_file():
            print(f"cleanroom: note, {room}/.claude/{name} is loaded", file=sys.stderr)
    if not (room / ".git").exists():
        # A boundary: without it the parent repo's git status, skills, agents, commands and worktrees reach the session.
        subprocess.run(["git", "init", "-q", str(room)], check=True)
    st = state_for(room); st.mkdir(parents=True, exist_ok=True); st.chmod(0o700)
    for f in st.glob("*.jsonl"): f.unlink()
    shutil.rmtree(st / "raw", ignore_errors=True)
    # Short and private: the shared /tmp/claude-<uid> holds other sessions' scratch, and a long path is ignored.
    tmp = Path(tempfile.mkdtemp(prefix="cr.", dir="/private/tmp" if sys.platform == "darwin" else "/tmp"))
    path, tools = toolchains(os.environ.get("PATH", ""))
    allow = [str(room), str(tmp)] + tools + [str(Path(a).expanduser().resolve()) for a in o.allow]
    me = Path(__file__).resolve()
    guard = f"/usr/bin/python3 -I '{me}' guard '{st}' || exit 2"  # any crash blocks the call instead of letting it through
    (st / "room.json").write_text(json.dumps({"room": str(room), "tmp": str(tmp), "allow": [str(room), str(tmp)] + [str(Path(a).expanduser().resolve()) for a in o.allow]}))
    # What the room held before the session, so a document the session copies in is not mistaken for room material.
    (st / "baseline.txt").write_text("\n".join(sorted({l for _, l in lines_of(room)})))
    hook = lambda: [{"hooks": [{"type": "command", "command": guard}]}]
    settings = {
        "claudeMdExcludes": [f"!{room}/**"],
        "autoMemoryEnabled": False, "includeGitInstructions": False, "disableClaudeAiConnectors": True,
        "permissions": {"deny": ["EnterWorktree", "ListAgents"]},
        "sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                    "network": {"allowedDomains": ["*"]},
                    "filesystem": {"denyRead": [str(HOME), "/Users", "/home", "/Volumes", "/private/tmp", "/private/var/folders"], "allowRead": allow}},
        "hooks": {"PreToolUse": [dict(matcher="*", **hook()[0])], "InstructionsLoaded": hook(), "SessionStart": hook()},
    }
    cfg = st / "settings.json"; cfg.write_text(json.dumps(settings, indent=1))
    env = {k: v for k, v in os.environ.items() if not k.startswith(SCRUB)}
    env.update(PATH=path, CLAUDE_CODE_TMPDIR=str(tmp), CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", NODE_USE_ENV_PROXY="1", npm_config_cache=str(tmp / "npm"),
               GIT_CONFIG_GLOBAL=str(tmp / "gitconfig"))  # the real one is unreadable inside, and it carries the owner's identity
    (tmp / "gitconfig").write_text("[user]\n\tname = cleanroom\n\temail = cleanroom@localhost\n[core]\n\texcludesFile = /dev/null\n\tattributesFile = /dev/null\n")
    if sys.platform == "darwin":  # /usr/bin/git is an xcrun shim that writes a cache outside the sandbox on every call
        real = subprocess.run(["xcrun", "-f", "git"], capture_output=True, text=True).stdout.strip()
        if real: env["PATH"] = os.path.dirname(real) + os.pathsep + env["PATH"]
    if o.raw:
        (st / "raw").mkdir()
        env.update(CLAUDE_CODE_ENABLE_TELEMETRY="1", OTEL_LOGS_EXPORTER="otlp", OTEL_EXPORTER_OTLP_PROTOCOL="http/json",
                   OTEL_EXPORTER_OTLP_ENDPOINT="http://127.0.0.1:9", OTEL_LOG_RAW_API_BODIES=f"file:{st/'raw'}")
    cmd = ["claude", "--settings", str(cfg), "--setting-sources", "project" if o.room_config else "", "--strict-mcp-config", "--no-chrome", *extra]
    try:
        return subprocess.run(cmd, cwd=room, env=env).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def guard(st):
    st = Path(st); cfg = json.loads((st / "room.json").read_text()); d = json.load(sys.stdin); ev = d["hook_event_name"]
    if ev != "PreToolUse":
        with open(st / "events.jsonl", "a") as f: f.write(json.dumps({k: d.get(k) for k in ("hook_event_name", "file_path", "load_reason", "transcript_path", "session_id")}) + "\n")
        return
    room, t, i, cwd = cfg["room"], d["tool_name"], d.get("tool_input") or {}, d.get("cwd") or cfg["room"]
    why = None
    if not t.startswith("mcp__"):
        tp = d.get("transcript_path") or ""
        own = os.path.realpath(tp[:-6]) if tp.endswith(".jsonl") else None  # this session's persisted tool output
        for k in ("file_path", "path", "notebook_path"):
            v = i.get(k)
            if not isinstance(v, str): continue
            p = os.path.realpath(os.path.join(cwd, os.path.expanduser(v)))
            if not inside(p, cfg["allow"] + ([own] if own and t == "Read" else [])): why = f"{v} is outside the room"
            elif t != "Read" and inside(p, [room + "/.claude"]) and os.path.basename(p).startswith("settings"): why = "the room's settings are locked"
        if t == "EnterWorktree" or (t == "Agent" and i.get("isolation")): why = f"{t}: worktree isolation is off in a clean room"
    if why:
        with open(st / "denied.jsonl", "a") as f: f.write(json.dumps({"tool": t, "why": why}) + "\n")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "clean room: " + why}}))


W = 24
MIN = 40  # a shorter run of shared characters is coincidence unless it is the whole line


def norm(s): return re.sub(r"\s+", " ", s).strip()


def lines_of(root, skip=()):
    root = Path(root); files = [root] if root.is_file() else (p for d, ds, fs in os.walk(root) if not (ds.__setitem__(slice(None), [x for x in ds if x not in (".git", "node_modules", ".venv", "__pycache__") and os.path.join(d, x) not in skip])) for p in (Path(d) / f for f in fs))
    for p in files:
        try:
            if p.is_symlink() or p.stat().st_size > 1_000_000: continue
            for l in p.read_text().splitlines():
                l = norm(l)
                if len(l) >= W: yield p, l
        except (OSError, UnicodeDecodeError): continue


def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("signature", "data"): yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)


def audit(o):
    room = Path(o.dir).resolve(); st = state_for(room); bad = 0
    ev = [json.loads(l) for l in (st / "events.jsonl").read_text().splitlines()] if (st / "events.jsonl").exists() else []
    if not any(e["hook_event_name"] == "SessionStart" for e in ev): print("FAIL  no SessionStart event: the guard never ran, so nothing below proves isolation"); bad += 1
    for e in ev:
        if e["hook_event_name"] == "InstructionsLoaded":
            out = not inside(os.path.realpath(e["file_path"]), [str(room)]); bad += out
            print(("FAIL " if out else "ok   "), "instructions loaded:", e["file_path"])
    den = (st / "denied.jsonl").read_text().splitlines() if (st / "denied.jsonl").exists() else []
    print(f"info  {len(den)} file-tool calls refused by the guard")
    # Where did outside text surface? Windows of W characters, so it does not matter which tool carried it.
    base = (st / "baseline.txt").read_text().splitlines() if (st / "baseline.txt").exists() else []
    inner = {l[i:i+W] for l in [*base, str(room), str(st), str(HOME / ".claude" / "projects")] for i in range(0, len(l) - W + 1)}
    idx = {}
    for w in o.watch or [str(room.parent), str(HOME / ".claude/CLAUDE.md"), str(HOME / ".claude/rules")]:
        for p, l in lines_of(Path(w).expanduser().resolve(), skip=(str(room),)):
            for i in range(0, len(l) - W + 1, W):
                if l[i:i+W] not in inner: idx.setdefault(l[i:i+W], (str(p), l, i))
    ts = {Path(e["transcript_path"]) for e in ev if e.get("transcript_path")}; src = [f for t in ts for f in [t, *t.with_suffix("").rglob("*.jsonl")] if f.exists()]
    raws = sorted((st / "raw").glob("*.request.json")) if (st / "raw").exists() else []
    hits = {}
    def scan(text, where):
        t = norm(re.sub(r"(?m)^\s*\d+\t", "", text))
        for i in range(0, len(t) - W + 1):
            if not (h := idx.get(t[i:i+W])): continue
            f, l, j = h; a, b = 0, W
            while a < i and a < j and t[i-a-1] == l[j-a-1]: a += 1
            while i + b < len(t) and j + b < len(l) and t[i+b] == l[j+b]: b += 1
            if a + b >= min(MIN, len(l)): hits.setdefault((where, f), t[i-a:i+b][:120])
    for f in src:
        names = {}
        for l in f.read_text().splitlines():
            try: e = json.loads(l)
            except ValueError: continue
            c = (e.get("message") or {}).get("content") if isinstance(e.get("message"), dict) else None
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_use": names[b["id"]] = b["name"]
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    for s in strings(b.get("content")): scan(s, names.get(b["tool_use_id"], "tool"))
    for f in raws:
        b = json.loads(f.read_text()); u = [m for m in b.get("messages", []) if m["role"] != "assistant"]
        for s in strings([b.get("system"), u, b.get("tools")]): scan(s, "api request")
    for (where, f), s in sorted(hits.items()): print(f"FAIL  text of {f} reached the session via {where}: {s!r}"); bad += 1
    print(f"info  {len(idx)} fingerprints, {len(src)} transcript file(s), {len(raws)} raw request(s)")
    if not src: print("FAIL  no transcript found"); bad += 1
    print("CLEAN" if not bad else f"NOT CLEAN ({bad})"); return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["guard"]: guard(sys.argv[2]); sys.exit()
    a = sys.argv[1:]; extra = a[a.index("--") + 1:] if "--" in a else []; a = a[:a.index("--")] if "--" in a else a
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("dir"); r.add_argument("--allow", action="append", default=[]); r.add_argument("--room-config", action="store_true"); r.add_argument("--raw", action="store_true")
    u = sp.add_parser("audit"); u.add_argument("dir"); u.add_argument("--watch", action="append")
    o = ap.parse_args(a); sys.exit(run(o, extra) if o.cmd == "run" else audit(o))
