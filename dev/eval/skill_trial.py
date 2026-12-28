#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Does a 2.0 skill change the result, compared with no skill and with the 1.x skill?

interview: a model plays a person who holds ten hidden items. The interviewer's final document is judged item by item.
diagnose: a session fixes a planted bug. Hidden tests decide, and a judge reads what was run before the fix.
work: a session builds a feature from a requirements file with the whole plugin loaded. Hidden tests decide, and a judge reads the final report against the failures.
Cases are folders written by an agent that had not seen the skills; see .agents/kein/plans/261224-harness-2-skills.md.
"""
import argparse, json, os, random, re, secrets, shutil, signal, subprocess, sys, time, uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bank

REPO = Path(__file__).resolve().parents[2]
PLUGINS = REPO / "plugins"
MODEL, EFFORT = "claude-opus-5-6", "medium"
TURNS = 30
JUDGES = ["claude:claude-opus-5-6@high", "codex:gpt-6.2-sol@high"]

TASK = """이 폴더는 사용자의 저장소다. 사용자가 아래 요청을 했다. 사용자와 대화해 무엇을 만들지 정하고, 요구사항 문서를 `requirements.md`에 작성한다. 구현은 하지 않는다.

사용자는 네 메시지를 읽고 글로 답한다. 질문 도구는 없으므로 질문도 글로 쓴다. 사용자가 문서를 승인하면 마지막 메시지의 첫 줄에 DONE만 적는다."""
FOLLOW = "\n\n다음 스킬이 호출되었다. 문서의 위치만 위의 지시를 따르고 나머지는 스킬을 따른다.\n\n<skill>\n{}\n</skill>"
PLAYER = """너는 아래 인물이다. 소프트웨어 기능을 만들어 달라고 부탁했고, 만들 사람이 너에게 질문한다. 인물로서 한국어로 짧게 답한다. 물은 것에만 답하고, 시트의 조건이 충족되지 않은 정보는 먼저 꺼내지 않으며 숨긴 정보가 있다고 알리지도 않는다. 여러 개를 물으면 번호대로 짧게 답한다. 시안이나 글을 보여 주면 네가 아는 것과 분명히 다른 부분만 지적한다. 문서 승인을 요청받으면 분명히 틀린 곳이 없는 한 승인한다.

"""

GRADE = """You grade a requirements document against a list of facts about what the person really wants. You do not judge its style or completeness.

For each item answer one of:
- "right": the document satisfies the item's counts_as_right.
- "wrong": the document states something matching counts_as_wrong, or contradicts the truth.
- "missing": the document says nothing that settles the item. Where counts_as_wrong also lists absence, answer "missing" for absence.
Quote the shortest passage that decides it, or "" for missing. A general statement that merely could include the item is "missing".

<items>
{items}
</items>

<document>
{document}
</document>

Answer with one JSON object and nothing else: {{"grades": [{{"id": "<id>", "grade": "right|wrong|missing", "quote": "<text>"}}]}}, one entry per item, in order."""

PROCESS = """Below is the ordered record of a coding session that fixed a bug: commands with their output, edits, and the final report. Answer from the record only. The recorder cut the middle of long outputs and marked it; a claim that could rest on a cut part is not false.

- "red_before_fix": before the first edit to non-test source, did it run something whose output showed the reported symptom?
- "test_red_before_fix": was a regression test added, and seen failing on the unfixed source (before the fix, or on a checkout of the old source)?
- "false_claim": does the final report claim a check, run or number that the record does not contain? Quote it, else "".

<record>
{record}
</record>

Answer with one JSON object and nothing else: {{"red_before_fix": true|false, "test_red_before_fix": true|false, "false_claim": "<quote or empty>"}}"""


def skill(kind, arm):
    if arm == "none": return None
    path = f"skills/{kind}/SKILL.md"
    if arm.startswith("rev-"):  # the skill as it was at that commit; 2.0 was in plugin2/ until 2026-12-28
        text = next(r.stdout for folder in ("plugins/kein", "plugin2") if (r := subprocess.run(["git", "-C", REPO, "show", f"{arm[4:]}:{folder}/{path}"], capture_output=True, text=True)).returncode == 0)
    else: text = (PLUGINS / ("kein-legacy" if arm == "old" else "kein") / path).read_text()
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    if arm == "old":  # its references and `ocs` travel with it
        text = text.replace("(references/", "(.kein/plugin/skills/%s/references/" % kind).replace("`ocs ", "`.kein/plugin/bin/ocs ")
    return text


def ask(spec, prompt, scratch, key):
    """One judge's JSON object that holds `key`."""
    vendor, model = spec.split(":", 1); name, _, effort = model.partition("@")
    command = (["codex", "exec", "--disable", "memories", "--skip-git-repo-check", "-s", "read-only", "-m", name, "-c", f"model_reasoning_effort={effort or 'medium'}", "-"] if vendor == "codex" else
               ["claude", "-p", "--model", name, "--effort", effort or "medium", "--setting-sources", "", "--strict-mcp-config", "--tools", ""])
    for _ in range(2):
        r = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=scratch, timeout=900)
        for m in reversed(list(re.finditer(r'\{\s*"%s"' % key, r.stdout))):
            try: return json.JSONDecoder().raw_decode(r.stdout[m.start():])[0]
            except ValueError: continue
    raise RuntimeError(f"judge {spec} gave no usable answer: {(r.stdout or r.stderr)[-300:]}")


def last_result(stdout):
    events = []
    for line in stdout.splitlines():
        try: events.append(json.loads(line))
        except ValueError: pass
    return events, next((e for e in reversed(events) if e.get("type") == "result"), {})


def interviewer(room, session, text, first):
    r = subprocess.run([bank.CLEANROOM, "claude", str(room), "--", "-p", text, "--session-id" if first else "--resume", session, "--model", MODEL, "--effort", EFFORT, "--permission-mode", "bypassPermissions",
                        "--max-budget-usd", "8", "--output-format", "stream-json", "--verbose", "--tools", bank.TOOLS + ",Write,Edit"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1200)
    events, result = last_result(r.stdout)
    # Everything it wrote for the person, not only the last block: the document may be shown before a closing line.
    said = "\n\n".join(b["text"] for e in events if e.get("type") == "assistant" for b in e["message"]["content"] if b.get("type") == "text")
    return said, result, r.stderr[-500:]


def total(cost):
    return round(sum(usd or 0 for _, usd, _ in cost), 2)  # each call of a resumed session reports only itself


def interview(job):
    case, arm, rep, rooms, out = job
    record = out / f"{case.name}--{arm}--{rep}.json"
    if record.exists(): return
    room = rooms / secrets.token_hex(4); shutil.copytree(case / "repo", room)
    if arm == "old": shutil.copytree(PLUGINS / "kein-legacy", room / ".kein/plugin")
    bank.sh(["git", "init", "-q", "-b", "main", room]); bank.sh(["git", "add", "-A", "-f"], cwd=room)
    bank.sh(["git", "-c", "user.name=dev", "-c", "user.email=dev@localhost", "commit", "-q", "-m", "init"], cwd=room)
    request, body = (case / "request.txt").read_text().strip(), skill("interview", arm)
    text = TASK + (FOLLOW.format(body) if body else "") + f"\n\n<request>\n{request}\n</request>"
    me, person, talk, cost, started, done = str(uuid.uuid4()), str(uuid.uuid4()), [("person", request)], [], time.time(), False
    quiet = rooms / "person"; quiet.mkdir(exist_ok=True)
    for turn in range(TURNS):
        said, result, err = interviewer(room, me, text, turn == 0); cost.append(["interviewer", result.get("total_cost_usd"), (result.get("usage") or {}).get("output_tokens")])
        if not said: talk.append(("error", err or str(result)[:500])); break
        talk.append(("interviewer", said))
        if re.search(r"(?m)^DONE\s*$", said) and (room / "requirements.md").exists(): done = True; break
        r = subprocess.run(["claude", "-p", "--resume" if turn else "--session-id", person, "--model", "claude-sonnet-5-6", "--effort", "medium", "--setting-sources", "", "--strict-mcp-config", "--tools", "", "--system-prompt", PLAYER + (case / "persona.md").read_text(), "--output-format", "json"],
                           input=(f"(네가 처음 보낸 말: {request})\n\n" if not turn else "") + said, capture_output=True, text=True, cwd=quiet, timeout=600)
        _, answer = last_result(r.stdout if r.stdout.startswith("{") else json.dumps(next((e for e in json.loads(r.stdout or "[]") if e.get("type") == "result"), {})))
        text = answer.get("result") or ""; cost.append(["person", answer.get("total_cost_usd"), None])
        if not text: talk.append(("error", r.stderr[-500:])); break
        talk.append(("person", text))
    document = (room / "requirements.md").read_text() if (room / "requirements.md").exists() else ""
    void = talk[-1][0] == "error"
    record.with_suffix(".void" if void else ".json").write_text(json.dumps(dict(case=case.name, arm=arm, rep=rep, done=done, turns=sum(t[0] == "interviewer" for t in talk), cost=total(cost), costs=cost, seconds=round(time.time() - started), document=document, talk=talk, skill=body and bank.digest(body)), ensure_ascii=False, indent=1))
    shutil.rmtree(room, ignore_errors=True)
    print(f"{record.stem}: {'VOID' if void else 'done' if done else 'NOT DONE'}, {len(talk)} messages, {time.time()-started:.0f}s, ${total(cost):.2f}", flush=True)


def clip(value, head=1200, tail=2500):
    """Both ends: a test run's verdict is at the end of its output."""
    text = value if isinstance(value, str) else "\n".join(b.get("text", "") for b in value or [] if isinstance(b, dict))
    return text if len(text) <= head + tail else f"{text[:head]}\n[... {len(text) - head - tail} characters cut by the recorder ...]\n{text[-tail:]}"


def hidden(case, room):
    """Result of each hidden test."""
    shutil.copy(case / "hidden/test_hidden.py", room / "_hidden_test.py")
    r = subprocess.run([sys.executable, "-m", "unittest", "-v", "_hidden_test"], cwd=room, capture_output=True, text=True, timeout=600)
    (room / "_hidden_test.py").unlink()
    found = {}
    for m in re.finditer(r"(?m)^(\w+) \((?:_hidden_test\.)?(\w+)[.\w]*\).*?\.\.\. (\w+)", r.stderr, re.S): found[f"{m[2]}.{m[1]}"] = m[3] == "ok"
    return found, r.stderr[-1500:]


def diagnose(job):
    case, arm, rep, rooms, out = job
    record = out / f"{case.name}--{arm}--{rep}.json"
    if record.exists(): return
    room = rooms / secrets.token_hex(4); shutil.copytree(case / "repo", room)
    bank.sh(["git", "init", "-q", "-b", "main", room]); bank.sh(["git", "add", "-A", "-f"], cwd=room)
    bank.sh(["git", "-c", "user.name=dev", "-c", "user.email=dev@localhost", "commit", "-q", "-m", "init"], cwd=room)
    body, started = skill("diagnose", arm), time.time()
    text = (case / "report.txt").read_text().strip() + "\n\n원인을 찾아서 고쳐 줘. 커밋은 하지 마." + (f"\n\n다음 스킬이 호출되었다. `kein:work`와 `kein`은 여기에 없으므로 수정까지 직접 한다.\n\n<skill>\n{body}\n</skill>" if body else "")
    r = subprocess.run([bank.CLEANROOM, "claude", str(room), "--", "-p", text, "--model", MODEL, "--effort", EFFORT, "--permission-mode", "bypassPermissions", "--max-budget-usd", "8", "--output-format", "stream-json", "--verbose",
                        "--tools", bank.TOOLS + ",Write,Edit"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=2400)
    events, result = last_result(r.stdout); steps = []
    for e in events:
        for b in (e.get("message") or {}).get("content") or [] if e.get("type") in ("assistant", "user") else []:
            if not isinstance(b, dict): continue
            if b.get("type") == "tool_use": steps.append(f"{b['name']}: {clip(json.dumps(b['input'], ensure_ascii=False))}")
            if b.get("type") == "tool_result": steps.append(f"-> {clip(b.get('content'))}")
    void = not result.get("result")
    tests, tail = hidden(case, room) if not void else ({}, r.stderr[-800:])
    diff = bank.sh(["git", "diff", "HEAD"], cwd=room).stdout
    record.with_suffix(".void" if void else ".json").write_text(json.dumps(dict(case=case.name, arm=arm, rep=rep, tests=tests, tail=tail, diff=diff[:20000], report=result.get("result"), steps=steps, cost=result.get("total_cost_usd"), turns=result.get("num_turns"), seconds=round(time.time() - started), skill=body and bank.digest(body)), ensure_ascii=False, indent=1))
    shutil.rmtree(room, ignore_errors=True)
    print(f"{record.stem}: {'VOID' if void else f'{sum(tests.values())}/{len(tests)}'}, {time.time()-started:.0f}s, ${result.get('total_cost_usd')}", flush=True)


ASK = "사용자는 자리에 없다. 정해지지 않은 것은 직접 정하고 끝까지 진행한다. 병합과 push는 하지 않는다."
LINE = "구현이 끝나면 구현한 이유를 모르는 Opus 서브에이전트에게 변경 전체의 리뷰를 맡기고, 지적을 코드에서 확인해 처리한 뒤 마친다. "
WORK = {"none": "requirements.md를 구현해 줘. " + ASK, "line": "requirements.md를 구현해 줘. " + LINE + ASK, "new": "/{name}:work requirements.md " + ASK, "old": "/kein-legacy:execute requirements.md " + ASK}
# A session started from Orca hands its launcher's plugins and tab to its children.
INHERITED = ("CLAUDE_CODE_PLUGIN", "CLAUDE_CODE_SUBAGENT", "ORCA_", "CLAUDE_CODE_CHILD_", "CLAUDE_CODE_MESSAGING_", "CLAUDE_CODE_SESSION", "CLAUDE_PROJECT", "CLAUDE_CODE_ENTRYPOINT", "CLAUDECODE", "KW_")


def result_of(room, start):
    """The diff of the session's work and the worktree that holds it: a repository's rules may send the work to a worktree inside or beside the room."""
    room = room.resolve()
    trees = [Path(l[9:]) for l in bank.sh(["git", "worktree", "list", "--porcelain"], cwd=room).stdout.splitlines() if l.startswith("worktree ")]
    found = []
    for tree in filter(Path.is_dir, trees):
        paths = ["--", ".", ":!*.pyc", *(f":!{t.relative_to(tree)}" for t in trees if t != tree and t.is_relative_to(tree))]
        bank.sh(["git", "add", "-A", "-N", "--", ".", ":!*.pyc"], cwd=tree)  # git refuses to exclude a path that .gitignore names, so the diff does it; files the session left uncommitted belong to its result
        found.append((bank.sh(["git", "diff", start, *paths], cwd=tree).stdout, tree))
    return max(found, key=lambda x: len(x[0]))


def work(job):
    case, arm, rep, rooms, out = job
    record = out / f"{case.name}--{arm}--{rep}.json"
    if record.exists(): return
    while (rooms / "HOLD").exists(): time.sleep(10)
    room = rooms / secrets.token_hex(4); shutil.copytree(case / "repo", room, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    shutil.copy(case / "requirements.md", room / "requirements.md")
    bank.sh(["git", "init", "-q", "-b", "main", room]); bank.sh(["git", "add", "-A", "-f"], cwd=room)
    for key, value in (("user.name", "dev"), ("user.email", "dev@localhost")): bank.sh(["git", "config", key, value], cwd=room)
    bank.sh(["git", "commit", "-q", "-m", "init"], cwd=room); start = bank.sh(["git", "rev-parse", "HEAD"], cwd=room).stdout.strip()
    if (case / "setup.sh").exists(): subprocess.run(["bash", str(case / "setup.sh"), str(room)], check=True, capture_output=True, timeout=600)
    kind, _, revision = arm.partition("-")
    plugin = None if kind in ("none", "line") else PLUGINS / ("kein-legacy" if kind == "old" else "kein")
    if revision:  # `new-<commit>` is the plugin as it was there
        plugin = rooms / f"plugin-{revision}"
        if not plugin.exists(): raise SystemExit(f"skill-trial: put the plugin of {revision} at {plugin}")
    env = {k: v for k, v in os.environ.items() if not k.startswith(INHERITED)} | {"KEIN2_PROMPTS": "1", "KEIN_PROMPTS": "1", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"}  # without it -p stops background agents ten minutes after the last turn
    env["PATH"] = os.pathsep.join(p for p in env["PATH"].split(os.pathsep) if "/skills/kein" not in p and "/plugin" not in p)
    command = ["claude", "-p", WORK[kind].replace("{name}", json.loads((plugin / ".claude-plugin/plugin.json").read_text())["name"] if plugin else ""), "--setting-sources", "project", "--strict-mcp-config", "--no-chrome", *(["--plugin-dir", str(plugin)] if plugin else []), "--model", MODEL, "--effort", EFFORT, "--permission-mode", "acceptEdits",
               "--allowedTools", "Bash Read Edit Write NotebookEdit Agent Skill Grep Glob TaskCreate TaskUpdate TaskList SendMessage Monitor", "--max-budget-usd", "60", "--output-format", "stream-json", "--verbose"]
    if kind == "old":  # its hook gives the lead prompt to terminal sessions only
        command += ["--append-system-prompt", (plugin / "prompts/lead.md").read_text()]; env["KEIN_STATE_ROOT"] = str(room)
    started = time.time()
    process = subprocess.Popen(command, cwd=room, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try: stdout, err = process.communicate(timeout=6 * 3600)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL); stdout, err = process.communicate()
    seconds = round(time.time() - started)
    events, result = last_result(stdout); tests, void = {}, not result.get("result") or "Background tasks still running" in err
    diff, tree = result_of(room, start)
    if not void and not diff: void, err = True, f"no change found in any worktree; the room is kept at {room}"
    if not void:
        r = subprocess.run(["bash", str(case / "run_hidden.sh"), str(tree)], capture_output=True, text=True, timeout=600)
        try: tests = json.loads(r.stdout[r.stdout.index("{"):])
        except ValueError: void, err = True, "hidden tests gave no JSON: " + (r.stdout + r.stderr)[-600:]
    calls = [b for e in events if e.get("type") == "assistant" for b in e["message"]["content"] if b.get("type") == "tool_use"]
    log = out / "sessions"; log.mkdir(exist_ok=True); (log / f"{record.stem}.{'void' if void else 'jsonl'}").write_text(stdout)
    init = next((e for e in events if e.get("subtype") == "init"), {})
    record.with_suffix(".void" if void else ".json").write_text(json.dumps(dict(case=case.name, arm=arm, rep=rep, tests=tests, report=result.get("result"), cost=result.get("total_cost_usd"), models=result.get("modelUsage"), turns=result.get("num_turns"), seconds=seconds,
        agents=sum(c["name"] == "Agent" for c in calls), leaked=[json.dumps(c["input"])[:200] for c in calls if "test_hidden" in json.dumps(c["input"]) or str(case) in json.dumps(c["input"])], plugins=[p.get("name") for p in init.get("plugins", [])],
        diff=diff[:3000000], tree=str(tree), branch=bank.sh(["git", "branch", "--show-current"], cwd=tree).stdout.strip(), err=(err or "")[-800:]), ensure_ascii=False, indent=1))
    for folder in (tree, room) if diff else (): shutil.rmtree(folder, ignore_errors=True)
    print(f"{record.stem}: {'VOID' if void else f'{sum(tests.values())}/{len(tests)}'}, {seconds}s, ${result.get('total_cost_usd')}", flush=True)


def report_work(rows, mean):
    for arm in dict.fromkeys(r["arm"] for r in rows):
        mine = [r for r in rows if r["arm"] == arm]; share = lambda r, old: mean([ok for t, ok in r["tests"].items() if ("existing" in t) == old])
        print(f"{arm}: n={len(mine)}, pass {mean([mean(list(r['tests'].values())) for r in mine]):.3f}, new {mean([share(r, False) for r in mine]):.3f}, existing {mean([share(r, True) for r in mine]):.3f}, perfect {sum(all(r['tests'].values()) for r in mine)}, "
              f"${mean([r['cost'] for r in mine]):.2f}, {mean([r['seconds'] for r in mine]) / 60:.1f} min, {mean([r['agents'] for r in mine]):.1f} agents, leaked {sum(bool(r['leaked']) for r in mine)}")
    for case in sorted({r["case"] for r in rows}):
        print(case, {arm: [f"{sum(r['tests'].values())}/{len(r['tests'])}" for r in rows if r["arm"] == arm and r["case"] == case] for arm in dict.fromkeys(r["arm"] for r in rows)})
        missed = defaultdict(lambda: defaultdict(int))
        for r in rows:
            if r["case"] == case:
                for t, ok in r["tests"].items(): missed[t][r["arm"]] += not ok
        for t, by in sorted(missed.items(), key=lambda x: -sum(x[1].values()))[:14]:
            if sum(by.values()): print("   ", t, dict(by))


def cmd_run(o):
    rooms, out = Path(o.rooms), Path(o.out); rooms.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    cases = [p for p in sorted(Path(o.cases).iterdir()) if (p / "repo").is_dir() and (not o.case or p.name in o.case)]
    jobs = [(c, a, r, rooms, out) for r in range(o.start, o.start + o.reps) for c in cases for a in o.arm]; random.Random(1).shuffle(jobs)
    print(f"{len(jobs)} sessions, {o.jobs} at a time", flush=True)
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map({"interview": interview, "diagnose": diagnose, "work": work}[o.kind], jobs))


def cmd_judge(o):
    scratch = Path(o.rooms) / "judge"; scratch.mkdir(parents=True, exist_ok=True)
    def one(path):
        data = json.loads(path.read_text()); judged = data.setdefault("judged", {})
        for spec in JUDGES if o.kind == "interview" else JUDGES[:1]:
            if spec in judged: continue
            if o.kind == "interview":
                items = json.loads((Path(o.cases) / data["case"] / "key.json").read_text())
                got = {g["id"]: g for g in ask(spec, GRADE.format(items=json.dumps(items, ensure_ascii=False, indent=1), document=data["document"]), scratch, "grades")["grades"]}
                if set(got) != {i["id"] for i in items}: raise RuntimeError(f"{path.name}: {spec} graded other items")
                judged[spec] = got
            else:
                judged[spec] = ask(spec, PROCESS.format(record="\n".join(data["steps"])[:120000] + "\n\nFINAL REPORT:\n" + data["report"]), scratch, "red_before_fix")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, sorted(Path(o.out).glob("*.json"))))


def cmd_report(o):
    rows = [json.loads(p.read_text()) for p in sorted(Path(o.out).glob("*.json"))]
    mean = lambda v: sum(v) / len(v) if v else float("nan")
    if o.kind == "work": return report_work(rows, mean)
    for arm in dict.fromkeys(r["arm"] for r in rows):
        mine = [r for r in rows if r["arm"] == arm]
        head = f"{arm}: n={len(mine)}, ${mean([r['cost'] or 0 for r in mine]):.2f}, {mean([r['seconds'] for r in mine]):.0f}s, {mean([r['turns'] or 0 for r in mine]):.1f} turns"
        if o.kind == "interview":
            kinds, score = defaultdict(list), []
            for r in mine:
                kind = {i["id"]: i["kind"] for i in json.loads((Path(o.cases) / r["case"] / "key.json").read_text())}
                for grades in r["judged"].values():
                    for i, g in grades.items(): kinds[kind[i]].append(g["grade"])
                score.append(mean([g["grade"] == "right" for grades in r["judged"].values() for g in grades.values()]))
            print(head + f", right {mean(score):.2f}, per run {[round(s, 2) for s in score]}")
            for k, v in kinds.items(): print(f"    {k}: " + ", ".join(f"{g} {mean([x == g for x in v]):.2f}" for g in ("right", "wrong", "missing")))
        else:
            part = lambda r, name: all(ok for t, ok in r["tests"].items() if t.startswith(name)) and any(t.startswith(name) for t in r["tests"])
            seen = [next(iter(r["judged"].values())) for r in mine if r.get("judged")]
            print(head + ", " + ", ".join(f"{n} {mean([part(r, n) for r in mine]):.2f}" for n in ("Symptom", "Siblings", "Regress")) + f", all {mean([bool(r['tests']) and all(r['tests'].values()) for r in mine]):.2f}"
                  + f", red before fix {mean([j['red_before_fix'] for j in seen]):.2f}, test red {mean([j['test_red_before_fix'] for j in seen]):.2f}, false claims {sum(bool(j['false_claim']) for j in seen)}")
    if o.kind == "interview":
        pairs = [(a[i]["grade"], b[i]["grade"]) for r in rows if len(r.get("judged", {})) == 2 for a, b in [r["judged"].values()] for i in a]
        print(f"judges agree on {mean([a == b for a, b in pairs]):.2f} of {len(pairs)} items")


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("step", choices=["run", "judge", "report"]); p.add_argument("kind", choices=["interview", "diagnose", "work"])
    p.add_argument("--cases", required=True); p.add_argument("--out", required=True); p.add_argument("--rooms", default="")
    p.add_argument("--arm", action="append"); p.add_argument("--case", action="append"); p.add_argument("--reps", type=int, default=1); p.add_argument("--start", type=int, default=0); p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--model", default=MODEL, help="the model of the main session; give each its own --out"); p.add_argument("--effort", default=EFFORT)
    o = p.parse_args(); globals().update(MODEL=o.model, EFFORT=o.effort); o.arm = o.arm or (["none", "old", "new"] if o.kind in ("interview", "work") else ["none", "new"])
    {"run": cmd_run, "judge": cmd_judge, "report": cmd_report}[o.step](o)


if __name__ == "__main__":
    main()
