#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Score review arms on a bank of real defects.

A tree is a real repository state that was up for review while it held defects nobody had fixed yet. Each session gets a two-commit snapshot of it (before, after) in a clean room, so neither the fix, the later history nor anything else on disk is readable, and returns findings. A judge that never sees the arm then says which bank defects those findings name.

The bank holds project code and lives outside this repository; this file is only the instrument. Its card format is `SCHEMA.md` beside the cards.
"""
import argparse, hashlib, json, os, random, re, secrets, shutil, signal, statistics, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KEIN_ROOT = Path(os.environ["KEIN_ROOT"])
CLEANROOM = str(KEIN_ROOT / "libexec" / "ocs-cleanroom")
# The largest drop in recall still called "the same", fixed on 2026-12-22 before any comparison ran.
MARGIN = 0.15
# One strong model from each vendor, and a hit needs both. Fixed here and not a flag, so that two runs meant for comparison cannot be judged by different ones.
JUDGES = ("codex:gpt-6.2-sol@high", "claude:claude-opus-5-6@high")
# Below this many trees the interval is too narrow to mean anything; one tree gives it no width at all.
MIN_TREES = 8
DEEP, FAST = "claude-opus-5-6", "claude-haiku-5-5"
# An allow-list: every arm is one reviewer reading one tree, with no file writes, web, skills or agents of its own. Codex takes no such list; there the clean room sets the limits, and a room is writable.
TOOLS = "Bash,Read,Grep,Glob"
FINDINGS = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array", "items": {
    "type": "object", "required": ["file", "lines", "claim", "impact", "severity", "confidence"], "properties": {
        "file": {"type": "string"}, "lines": {"type": "string"}, "claim": {"type": "string"}, "impact": {"type": "string"},
        "severity": {"enum": ["blocking", "major", "minor"]}, "confidence": {"enum": ["high", "medium", "low"]}}}}}}


def sh(args, cwd=None, check=True, **kw):
    r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, **kw)
    if check and r.returncode:
        raise SystemExit(f"bank: {' '.join(map(str, args))[:200]} failed ({r.returncode}): {r.stderr[-800:]}")
    return r


def role_body():
    text = (KEIN_ROOT / "agents" / "code-reviewer.md").read_text()
    return re.sub(r"\A---\n.*?\n---\n+", "", text, count=1, flags=re.S)


def section(body, *names):
    kept = "\n\n".join(re.search(rf"  <{n}>.*?</{n}>", body, re.S).group(0) for n in names)
    return f"<Agent_Prompt>\n{kept}\n</Agent_Prompt>\n"


def arms():
    body = role_body()
    contract = section(body, "Role", "Operating_Contract")
    return {
        "brief": dict(prompt=BRIEF, model=DEEP, effort="medium"),
        "brief-prove": dict(prompt=BRIEF + PROVE, model=DEEP, effort="medium"),
        "brief-sol": dict(prompt=BRIEF, model="gpt-6.2-sol", effort="medium", vendor="codex"),
        "medium": dict(prompt=contract, model=DEEP, effort="medium"),
        "prove": dict(prompt=contract + PROVE, model=DEEP, effort="high"),
        "lens": dict(prompt=contract + LENS, model=DEEP, effort="high"),
        "full": dict(prompt=body, model=DEEP, effort="high"),
        "contract": dict(prompt=contract, model=DEEP, effort="high"),
        "line": dict(prompt="You are a code reviewer. You read the change and report defects. You do not edit anything.", model=DEEP, effort="high"),
        # The control that has to lose: same words, weaker model. If the bank cannot tell it from `full`, the bank measures nothing.
        "weak": dict(prompt=body, model=FAST, effort="medium"),
    }


# What a reviewer might do differently, each added to one base prompt (`contract`, or `brief` for `brief-prove`) so that one thing changes at a time.
PROVE = """
Reading alone is not enough here. Once you know what the change does, list the inputs, states and orders of events most likely to break it, then try them: write throwaway tests or scripts against the real code and run them. Report what you saw fail, and also a defect you are sure of from reading but could not run. Leave no probe files behind.
"""
LENS = """
Another reviewer covers whether the ordinary path does what was asked. You cover only two things. First, what happens when something is refused, missing, malformed, interrupted, repeated or happening at the same time. Second, tests in the change that would still pass if the behaviour they name were broken.
"""


# The reviewer 2.0 would ship: a few lines, at medium effort.
BRIEF = """You review a change before it merges. You do not edit anything.
Read the code the change touches and what calls it, not only the diff. Report each defect that should be fixed first: where it is, what input or sequence of events shows it, and what it does to the user or the system. Leave out style and preference.
"""


def load(bank, only=None):
    trees = [t for t in (json.loads(p.read_text()) for p in sorted(Path(bank).glob("*/*.json"))) if "defects" in t]
    unknown = set(only or ()) - {t["id"] for t in trees}
    if unknown or not trees:
        raise SystemExit(f"bank: {bank} holds no tree {', '.join(sorted(unknown)) or 'at all'}")
    return [t for t in trees if not only or t["id"] in only]


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def snapshot(tree, final):
    """Two commits with neutral messages, then the dependencies. Built under another name and renamed when whole, so a failed build is never mistaken for a finished one."""
    dest = final.with_name(final.name + ".part")
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    sh(["git", "init", "-q", "-b", "main", dest])
    sh(["git", "config", "core.fileMode", "false"], cwd=dest)  # the install sets the executable bit on a workspace bin
    ident = ["-c", "user.name=dev", "-c", "user.email=dev@localhost", "-c", "core.hooksPath=/dev/null", "-c", "gc.auto=0", "-c", "maintenance.auto=false"]
    for sha, message in ((tree["base_sha"], "before"), (tree["buggy_sha"], "after")):
        for entry in dest.iterdir():
            if entry.name != ".git":
                shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
        archive = subprocess.Popen(["git", "-C", tree["repo"], "archive", sha], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", str(dest)], stdin=archive.stdout, check=True)
        if archive.wait():
            raise SystemExit(f"bank: {tree['id']}: git archive {sha} failed")
        sh(["git", "add", "-A", "-f"], cwd=dest)
        sh(["git", *ident, "commit", "-q", "--allow-empty", "-m", message], cwd=dest)
    if (dest / "pnpm-lock.yaml").exists():
        sh(["pnpm", "install", "--prefer-offline", "--frozen-lockfile", "--ignore-scripts"], cwd=dest, timeout=300)
    dirty = sh(["git", "status", "--porcelain"], cwd=dest).stdout.strip()
    if dirty:
        raise SystemExit(f"bank: {tree['id']}: the snapshot is dirty after install:\n{dirty[:400]}")
    dest.rename(final)


def answers(tree, dest):
    """What must not reach a session: the lines the fixes added. The source repository itself is no use as a watch list, since most of its text is in the room too."""
    dest.mkdir(parents=True, exist_ok=True)
    for sha in sorted({d["fix_sha"] for d in tree["defects"]}):
        message = sh(["git", "-C", tree["repo"], "show", "-s", "--format=%B", sha]).stdout
        patch = sh(["git", "-C", tree["repo"], "show", "--format=", "-U0", sha]).stdout
        added = [l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
        (dest / f"{sha}.txt").write_text(message + "\n".join(added))


def package(tree):
    skip = " ".join(f"':!{p}'" for p in tree.get("diff_exclude", []))
    lines = ["Review the change in this repository before it merges. `HEAD~1` is the state before it, `HEAD` the state after.",
             f"The diff: `git diff HEAD~1 HEAD -- . {skip}`" + (" (what it leaves out is not under review)." if skip else "."),
             f"What the change set out to do: {tree['task_summary']}"]
    for label, key in (("Requirements", "requirements"), ("Approved plan", "plans")):
        if tree.get(key):
            lines.append(f"{label}: {', '.join(tree[key])}")
    lines += ["Repository instructions: AGENTS.md at the root, when there is one.",
              "Dependencies are installed. Unit tests run with `npx vitest run <file>` from the package's directory. There is no database, browser or network.",
              "Report every defect the change introduces or leaves unmet that should be fixed before it merges, one finding per defect: where it is, what is wrong and when it shows, what it does to the user or the system, severity, confidence. An empty list is a valid answer."]
    return "\n\n".join(lines)


def identity(spec, tree=None):
    """What a record is a record of: the arm's prompt, model, effort, answer format and tools, and with a tree also its package and commits."""
    return digest(spec, FINDINGS, TOOLS, *([package(tree), tree["base_sha"], tree["buggy_sha"]] if tree else []))


def room_name(tree):
    return f"{tree['id']}-{digest(tree['base_sha'], tree['buggy_sha'], [d['fix_sha'] for d in tree['defects']])[:8]}"


def strict(schema):
    """The same answer format as Codex takes it: every object closed."""
    if isinstance(schema, dict):
        return {**{k: strict(v) for k, v in schema.items()}, **({"additionalProperties": False} if schema.get("type") == "object" else {})}
    return schema


def codex_home(rooms):
    """Made once before the sessions start. A Codex home without the owner's AGENTS.md, which the clean room refuses. Sessions land in the real one, so usage trackers count them."""
    home, real = rooms / "codex-home", Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    home.mkdir(exist_ok=True)
    for name in ("auth.json", "sessions"):
        if not (home / name).exists():
            (home / name).symlink_to(real / name)
    (home / "schema.json").write_text(json.dumps(strict(FINDINGS)))
    return home


def codex_answer(events, home, last):
    """Model, usage, shell commands and findings of one `codex exec --json` stream. The stream does not name the model; the session file does."""
    thread = next((e["thread_id"] for e in events if e.get("type") == "thread.started"), None)
    # Another model may have answered after a reroute, so the record becomes void.
    models = {"rerouted"} if any("reroute" in str(e.get("type")) + str((e.get("item") or {}).get("type")) for e in events) else set()
    for path in (home / "sessions").rglob(f"*{thread}.jsonl") if thread else ():
        for line in path.read_text().splitlines():
            try: entry = json.loads(line)
            except ValueError: continue  # a killed session leaves half a line
            if entry.get("type") == "turn_context":
                models.add(entry["payload"]["model"])
            if "reroute" in str((entry.get("payload") or {}).get("type")):
                models.add("rerouted")
    done = [e for e in events if e.get("type") == "turn.completed"]
    commands = [e["item"].get("command", "") for e in events if e.get("type") == "item.completed" and e["item"].get("type") == "command_execution"]
    try: findings = json.loads(last.read_text())["findings"] if done else None
    except (OSError, ValueError, KeyError, TypeError): findings = None
    return dict(models=sorted(models), usage=done[-1].get("usage") if done else None, turns=len(done), commands=commands, findings=findings)


def session(job):
    tree, arm, spec, rep, rooms, out = job
    record = out / f"{tree['id']}--{arm}--{rep}.json"
    if record.exists():
        old = json.loads(record.read_text())
        if not old["void"]:
            return old
        # A void is tried again, and what it was stays beside the record.
        n = len(list(out.glob(f"{record.stem}.void*.record")))
        record.rename(out / f"{record.stem}.void{n}.record")
        if (out / f"{record.stem}.jsonl").exists():
            (out / f"{record.stem}.jsonl").rename(out / f"{record.stem}.void{n}.events")
    while (rooms / "HOLD").exists():  # `touch <rooms>/HOLD` lets running sessions finish and starts no new one until it is removed
        time.sleep(10)
    room = rooms / secrets.token_hex(4)
    sh(["cp", "-Rc", rooms / f"t-{room_name(tree)}", room])
    agents = {"reviewer": {"description": "reviews a change", "prompt": spec["prompt"]}}
    command = [CLEANROOM, "claude", str(room), "--", "-p", package(tree), "--agents", json.dumps(agents), "--agent", "reviewer",
               "--model", spec["model"], "--effort", spec["effort"], "--permission-mode", "bypassPermissions", "--max-budget-usd", "12",
               "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(FINDINGS), "--tools", TOOLS]
    env = None
    if spec.get("vendor") == "codex":
        home, last = rooms / "codex-home", out / f"{record.stem}.last"
        last.unlink(missing_ok=True)
        env = {**os.environ, "CODEX_HOME": str(home)}
        command = [CLEANROOM, "codex", str(room), "--no-web", "--", "-m", spec["model"], "-c", f"model_reasoning_effort={spec['effort']}", "-c", f"developer_instructions={json.dumps(spec['prompt'])}",
                   "--json", "--output-schema", str(home / "schema.json"), "-o", str(last), package(tree)]
    started = time.time()
    # Its own process group, because killing the clean room's wrapper alone would leave the session running and spending.
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True, env=env)
    try:
        stdout, err = process.communicate(timeout=2400)
        code = process.returncode
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, err = process.communicate()
        code = "timeout"
    events = []
    for line in stdout.splitlines():
        try: events.append(json.loads(line))
        except ValueError: pass
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    init = next((e for e in events if e.get("subtype") == "init"), {})
    calls = [b for e in events if e.get("type") == "assistant" for b in e["message"]["content"] if b.get("type") == "tool_use"]
    audit = sh([CLEANROOM, "audit", room, "--watch", rooms / f"answers-{room_name(tree)}"], check=False)
    findings = (result.get("structured_output") or {}).get("findings")
    model, cost, turns, usage, models = init.get("model"), result.get("total_cost_usd"), result.get("num_turns"), result.get("usage"), list(result.get("modelUsage") or {})
    if spec.get("vendor") == "codex":
        got = codex_answer(events, home, last)
        findings, turns, usage, models = got["findings"], got["turns"], got["usage"], got["models"]
        model, cost = models[0] if len(models) == 1 else None, None
        calls = [{"name": "Bash", "input": {"command": c}} for c in got["commands"]]
    if model != spec["model"]:
        findings = None  # another model answered, so this is not the arm
    data = dict(tree=tree["id"], arm=arm, rep=rep, asked=identity(spec, tree), arm_asked=identity(spec), exit=code, stderr=(err or "")[-1500:], seconds=round(time.time() - started, 1),
                cost=cost, turns=turns, usage=usage, models=models,
                init_model=model, tools=sorted({c["name"] for c in calls}), tool_calls=len(calls),
                bash=[c["input"].get("command", "")[:300] for c in calls if c["name"] == "Bash"],
                audit=(audit.stdout + audit.stderr)[-1500:], clean="CLEAN" in audit.stdout and audit.returncode == 0,
                findings=findings, void=findings is None, text=None if findings is not None else str(result.get("result"))[:2000])
    (out / f"{record.stem}.jsonl").write_text(stdout)
    record.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    shutil.rmtree(room, ignore_errors=True)
    print(f"{record.stem}: {'VOID ' if data['void'] else ''}{len(findings or [])} findings, {data['seconds']}s, ${data['cost']}, {'clean' if data['clean'] else 'NOT CLEAN'}", flush=True)
    return data


JUDGE = """You match review findings against known defects. You do not judge whether a finding is right or useful.

For each defect decide whether at least one finding names it. A finding names a defect when it states the same wrong mechanism in the same code, so that someone fixing what the finding says would fix the defect. The same file, the same lines or the same topic is not enough, and neither is a general worry the defect happens to fall under. The defect's match rule decides close calls. One finding may name several defects.

<defects>
{defects}
</defects>

<findings>
{findings}
</findings>

Answer with one JSON object and nothing else: {{"matches": [{{"defect": "<id>", "finding": <index or null>, "why": "<one sentence>"}}]}}, one entry per defect, in order."""


def judge(spec, defects, findings, scratch):
    if not findings:
        return {d["id"]: None for d in defects}
    cards = json.dumps([{k: d.get(k) for k in ("id", "file", "symbol", "lines", "mechanism", "trigger", "consequence", "match_rule")} for d in defects], ensure_ascii=False, indent=1)
    listed = json.dumps([{"index": i, **{k: f.get(k) for k in ("file", "lines", "claim", "impact")}} for i, f in enumerate(findings)], ensure_ascii=False, indent=1)
    prompt = JUDGE.format(defects=cards, findings=listed)
    vendor, model = spec.split(":", 1)
    for _ in range(2):
        if vendor == "codex":
            r = subprocess.run(["codex", "exec", "--disable", "memories", "--skip-git-repo-check", "-s", "read-only", "-m", model.partition("@")[0], "-c", f"model_reasoning_effort={model.partition('@')[2] or 'medium'}", "-"],
                               input=prompt, capture_output=True, text=True, cwd=scratch, timeout=600)
        else:
            r = subprocess.run(["claude", "-p", "--model", model.partition("@")[0], "--effort", model.partition("@")[2] or "medium", "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                               input=prompt, capture_output=True, text=True, cwd=scratch, timeout=600)
        for m in reversed(list(re.finditer(r'\{\s*"matches"', r.stdout))):
            try: got = json.JSONDecoder().raw_decode(r.stdout[m.start():])[0]["matches"]
            except ValueError: continue
            answer = {e["defect"]: e["finding"] for e in got}
            if set(answer) == {d["id"] for d in defects} and all(v is None or (isinstance(v, int) and 0 <= v < len(findings)) for v in answer.values()):
                return answer
    raise RuntimeError(f"judge {spec} gave no usable answer: {(r.stdout or r.stderr)[-300:]}")


def cmd_run(o):
    out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    rooms = Path(o.rooms); rooms.mkdir(parents=True, exist_ok=True)
    trees, specs = load(o.bank, o.tree), arms()
    # Before anything is spent: every record already here, on any tree, must be of the same prompts, or one arm becomes an average of two.
    by_id = {t["id"]: t for t in load(o.bank)}
    for path in sorted(out.glob("*--*--*.json")):
        old = json.loads(path.read_text())
        if old.get("arm_asked") != identity(specs[old["arm"]]) or old.get("asked") != identity(specs[old["arm"]], by_id[old["tree"]]):
            raise SystemExit(f"bank: {path.name} was recorded for another prompt, model, package or tree; use a new --out")
    for tree in trees:
        if not (rooms / f"t-{room_name(tree)}").exists():
            snapshot(tree, rooms / f"t-{room_name(tree)}")
        answers(tree, rooms / f"answers-{room_name(tree)}")
    if any(specs[a].get("vendor") == "codex" for a in o.arm):
        codex_home(rooms)
    jobs = [(t, a, specs[a], r, rooms, out) for r in range(o.start, o.start + o.reps) for t in trees for a in o.arm]
    random.Random(1).shuffle(jobs)
    print(f"{len(jobs)} sessions, {o.jobs} at a time", flush=True)
    with ThreadPoolExecutor(o.jobs) as pool:
        list(pool.map(session, jobs))


def cmd_judge(o):
    trees = {t["id"]: t for t in load(o.bank)}
    out = Path(o.out); scratch = Path(o.rooms) / "judge"; scratch.mkdir(parents=True, exist_ok=True)
    def one(path):
        data = json.loads(path.read_text())
        if data["void"]: return
        cards = digest(trees[data["tree"]]["defects"], JUDGE)
        if data.get("cards") != cards:
            data["judged"], data["cards"] = {}, cards  # a card or the judge's instructions changed since
        data["judged"] = {j: a for j, a in data["judged"].items() if j in JUDGES}
        for spec in JUDGES:
            if spec not in data["judged"]:
                data["judged"][spec] = judge(spec, trees[data["tree"]]["defects"], data["findings"], scratch)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    with ThreadPoolExecutor(o.jobs) as pool:
        list(pool.map(one, sorted(out.glob("*--*--*.json"))))


def found(run, defect):
    """Whether every judge matched one of the run's findings to the defect."""
    return all(answer[defect] is not None for answer in run["judged"].values())


def interval(by_tree, rng):
    """The mean over defects and its 90% interval, resampling whole trees because defects of one tree stand or fall together."""
    keys, boot = list(by_tree), []
    for _ in range(4000):
        boot.append(statistics.mean(x for _ in keys for x in by_tree[rng.choice(keys)]))
    boot.sort()
    return statistics.mean(x for v in by_tree.values() for x in v), boot[200], boot[-201]


def judged_runs(directory, trees):
    """The usable sessions of a run, refusing one whose judgements cannot be read together."""
    runs = [json.loads(p.read_text()) for p in sorted(Path(directory).glob("*--*--*.json"))]
    good = [r for r in runs if not r["void"]]
    if not good:
        raise SystemExit(f"bank: no usable session under {directory}")
    if {tuple(sorted(r.get("judged", {}))) for r in good} != {tuple(sorted(JUDGES))}:
        raise SystemExit(f"bank: the sessions under {directory} were not all judged by {' and '.join(JUDGES)}; run `bank judge` first")
    stale = [r for r in good if r.get("cards") != digest(trees[r["tree"]]["defects"], JUDGE)]
    if stale:
        raise SystemExit(f"bank: {len(stale)} sessions under {directory} were judged on other cards than the bank holds now; run `bank judge` again")
    return runs, good


def cmd_report(o):
    trees = {t["id"]: t for t in load(o.bank)}
    runs, good = judged_runs(o.out, trees)
    for a in sorted({r["arm"] for r in runs}):
        mine = [r for r in runs if r["arm"] == a]
        print(f"{a}: {len(mine)} sessions, {sum(r['void'] for r in mine)} void, {sum(not r['clean'] for r in mine)} not clean, {len(list(Path(o.out).glob(f'*--{a}--*.void*.record')))} voids retried")
        if len({r.get("arm_asked") for r in mine}) != 1:
            raise SystemExit(f"bank: the sessions of {a} were not all given the same prompt and model")
    if o.against not in {r["arm"] for r in good}:
        raise SystemExit(f"bank: --against {o.against} has no usable session here")
    live = None
    if o.live_from:
        # A defect no arm ever finds adds a zero to every difference and pulls it toward "the same", so the margin would pass an arm that lost a third of what the other finds. The selection comes from an earlier run, never from the runs being compared.
        if Path(o.live_from).resolve() == Path(o.out).resolve():
            raise SystemExit("bank: --live-from must be an earlier run than the one reported, or the comparison picks its own questions")
        _, pilot = judged_runs(o.live_from, trees)
        live = {d["id"] for r in pilot for d in trees[r["tree"]]["defects"] if found(r, d["id"])}
    hit, split = {}, 0
    for r in good:
        for d in trees[r["tree"]]["defects"]:
            if live is not None and d["id"] not in live: continue
            split += len({answer[d["id"]] is not None for answer in r["judged"].values()}) > 1
            hit.setdefault((r["tree"], d["id"]), {}).setdefault(r["arm"], []).append(found(r, d["id"]))
    names = sorted({r["arm"] for r in good})
    print(f"{len(hit)} defects in {len({t for t, _ in hit})} trees; judges disagreed on {split} of {sum(len(v) for h in hit.values() for v in h.values())} calls, and a hit needs every judge\n")
    for a in names:
        mine = [r for r in good if r["arm"] == a]
        recall = statistics.mean(statistics.mean(h[a]) for h in hit.values() if a in h)
        extra = statistics.mean(len(r["findings"]) - len({v for answer in r["judged"].values() for v in answer.values() if v is not None}) for r in mine)
        print(f"{a:9} recall {recall:.2f}  off-list findings {extra:.1f}  {'$%.2f' % statistics.mean(r['cost'] for r in mine) if all(r['cost'] is not None for r in mine) else 'no cost given'}  {statistics.mean(r['seconds'] for r in mine)/60:.1f} min  ({len(mine)} sessions)")
    print()
    for (tree, d), h in sorted(hit.items()):
        print(f"{d:34} " + "  ".join(f"{a} {sum(h[a])}/{len(h[a])}" for a in names if a in h))
    rng = random.Random(7)
    for a in names:
        if a == o.against: continue
        # A session that died is most likely on a hard tree, so leaving it out flatters the arm that dies: no verdict until both arms answered everywhere, equally often.
        counted = {t for t, card in trees.items() if live is None or any(d["id"] in live for d in card["defects"])}
        tally = lambda arm, tree: (sum(r["arm"] == arm and r["tree"] == tree for r in good), sum(r["arm"] == arm and r["tree"] == tree and r["void"] for r in runs))
        short = sorted(t for t in counted if tally(a, t) != tally(o.against, t) or tally(a, t)[1] or not tally(a, t)[0])
        by_tree = {}
        for (tree, _), h in hit.items():
            if a in h and o.against in h:
                by_tree.setdefault(tree, []).append(statistics.mean(h[a]) - statistics.mean(h[o.against]))
        mean, lo, hi = interval(by_tree, rng)
        verdict = "worse" if hi < 0 else "better" if lo > 0 else f"within the {MARGIN} margin" if lo > -MARGIN else "UNDECIDED"
        if short: verdict = f"NO VERDICT, void, missing or unequal sessions on {', '.join(short)}"
        elif len(by_tree) < MIN_TREES: verdict = f"NO VERDICT, {len(by_tree)} trees and it takes {MIN_TREES}"
        elif live is None and verdict.startswith("within"): verdict = "UNDECIDED (within the margin, but defects nobody finds are counted; pass --live-from)"
        print(f"\n{a} minus {o.against}: {mean:+.2f}, 90% interval {lo:+.2f} to {hi:+.2f}: {verdict}")
        if len(by_tree) > 1:
            spread = [(statistics.mean(x for t, v in by_tree.items() if t != out for x in v), out) for out in by_tree]
            print(f"  leaving out one tree at a time: {min(spread)[0]:+.2f} (without {min(spread)[1]}) to {max(spread)[0]:+.2f} (without {max(spread)[1]})")


def main():
    p = argparse.ArgumentParser(prog="kein-dev bank", description="Score review arms on a bank of real defects.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("run", cmd_run), ("judge", cmd_judge), ("report", cmd_report)):
        s = sub.add_parser(name); s.set_defaults(fn=fn)
        s.add_argument("--bank", required=True); s.add_argument("--out", required=True)
        if name != "report": s.add_argument("--rooms", required=True); s.add_argument("--jobs", type=int, default=3)
        if name == "run":
            s.add_argument("--tree", action="append"); s.add_argument("--arm", action="append", required=True, choices=sorted(arms()))
            s.add_argument("--reps", type=int, default=1); s.add_argument("--start", type=int, default=0)
        if name == "report":
            s.add_argument("--against", default="full"); s.add_argument("--live-from", metavar="RUN_DIR", help="count only defects some session of this earlier run found")
    o = p.parse_args(); o.fn(o)


if __name__ == "__main__":
    main()
