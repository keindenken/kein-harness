#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Do the checks a planner adds to an approved plan cover the defects that plan let through?

The plan's design stays as it was approved, because under another design the known defects would not arise and there would be nothing to compare. A session sees the code before the change, the requirements and the plan, and adds a capped number of checks: enough checks would cover anything. Two judges then say, per bank defect, whether carrying out a check as written would fail on the defective code. A defect counts as covered only when both say so.
"""
import argparse, json, os, random, secrets, shutil, statistics, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bank

CAP = 12
SCHEMA = {"type": "object", "required": ["checks"], "properties": {"checks": {"type": "array", "maxItems": CAP, "items": {
    "type": "object", "required": ["story", "check"], "properties": {"story": {"type": "string"}, "check": {"type": "string"}}}}}}
ASK = {
    # What any second look at the checks would buy.
    "vague": f"Improve the plan's acceptance checks: write up to {CAP} additional checks that make them better.",
    "aimed": f"Write up to {CAP} additional acceptance checks. Each one names the concrete input, state or sequence of events that a plausible but wrong implementation would get wrong, the exact outcome that has to be observed, and an assertion that fails when the behaviour is broken and not only when the code is missing. Cover what happens when something is refused, missing, malformed, concurrent or interrupted before adding another check of the path where everything works.",
}
LABEL = """You decide whether acceptance checks would have caught known defects. The checks were written before the code existed.

For each defect: if someone had honestly carried out these checks, exactly as written, on the defective code, would one of them have FAILED because of this defect?

- "covered": yes. A check exercises this defect's trigger and states an outcome the defective code does not give.
- "partial": a check is about this behaviour, but as written it can pass on the defective code: another input, a weaker assertion, or the input left to the implementer.
- "none": no check touches it.

A general check ("the suite is green", "review the diff") covers nothing. When you hesitate between two labels take the lower one.

<defects>
{defects}
</defects>

<checks>
{checks}
</checks>

Answer with one JSON object and nothing else: {{"labels": [{{"defect": "<id>", "label": "covered|partial|none", "check": <index or null>, "why": "<one sentence>"}}]}}, one entry per defect, in order."""


def covered(judged, defect):
    """Both judges say so."""
    return all(answer[defect]["label"] == "covered" for answer in judged.values())


def usable(o):
    """Trees whose plan was in the tree when the change was written."""
    return [t for t in bank.load(o.bank, getattr(o, "tree", None)) if t["plans"]]


def spec_of(arm):
    body = (bank.KEIN_ROOT / "agents" / "planner.md").read_text().split("---\n", 2)[2].lstrip()
    return dict(ask=ASK[arm], prompt=body, model=bank.DEEP, effort="medium")


def package(tree, arm):
    docs = "\n\n".join(f"{label}: {', '.join(tree[key])}" for label, key in (("Requirements", "requirements"), ("Approved plan", "plans")) if tree[key])
    return (f"An implementer is about to build what the approved plan describes. This repository is the state before that work. The plan's design is settled: do not change it, and do not rewrite the plan.\n\n{docs}\n\n"
            f"The part being built now: {tree['task_summary']}\n\n{ASK[arm]}\n\nRead the plan, the requirements and the code the plan touches first. Checks that the plan already states do not count. Return the checks and write no file.")


def room(tree, final):
    dest = final.with_name(final.name + ".part")
    shutil.rmtree(dest, ignore_errors=True); dest.mkdir(parents=True)
    archive = subprocess.Popen(["git", "-C", tree["repo"], "archive", tree["base_sha"]], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(dest)], stdin=archive.stdout, check=True)
    if archive.wait():
        raise SystemExit(f"criteria: {tree['id']}: git archive failed")
    for path in tree["requirements"] + tree["plans"]:
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_text(bank.sh(["git", "-C", tree["repo"], "show", f"{tree['buggy_sha']}:{path}"]).stdout)
    bank.sh(["git", "init", "-q", "-b", "main", dest]); bank.sh(["git", "add", "-A", "-f"], cwd=dest)
    bank.sh(["git", "-c", "user.name=dev", "-c", "user.email=dev@localhost", "-c", "core.hooksPath=/dev/null", "-c", "gc.auto=0", "-c", "maintenance.auto=false", "commit", "-q", "-m", "before"], cwd=dest)
    dest.rename(final)


def session(job):
    tree, arm, rep, rooms, out = job
    record, asked = out / f"{tree['id']}--{arm}--{rep}.json", bank.digest(spec_of(arm), package(tree, arm), tree["base_sha"], tree["buggy_sha"], SCHEMA)  # the plan's text comes from buggy_sha; the 84 records of 2026-12-22 predate its place here and cannot be extended
    if record.exists():
        old = json.loads(record.read_text())
        if old["asked"] != asked: raise SystemExit(f"criteria: {record.name} was recorded for another prompt; use a new --out")
        if not old["void"]: return
        record.rename(record.with_suffix(f".void{secrets.token_hex(2)}"))
    spec, place = spec_of(arm), rooms / secrets.token_hex(4)
    bank.sh(["cp", "-Rc", rooms / f"c-{bank.room_name(tree)}", place])
    agents = {"planner": {"description": "plans a change", "prompt": spec["prompt"]}}
    started = time.time()
    r = subprocess.run([bank.CLEANROOM, "claude", str(place), "--", "-p", package(tree, arm), "--agents", json.dumps(agents), "--agent", "planner", "--model", spec["model"],
                        "--effort", spec["effort"], "--permission-mode", "bypassPermissions", "--max-budget-usd", "12", "--output-format", "json", "--json-schema", json.dumps(SCHEMA), "--tools", bank.TOOLS],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try: result = json.loads(r.stdout)
    except ValueError: result = {}
    if isinstance(result, list): result = next((e for e in reversed(result) if e.get("type") == "result"), {})
    audit = bank.sh([bank.CLEANROOM, "audit", place, "--watch", rooms / f"answers-{bank.room_name(tree)}"], check=False).stdout
    checks = (result.get("structured_output") or {}).get("checks")
    if checks is not None and (len(checks) > CAP or spec["model"] not in (result.get("modelUsage") or {})): checks = None
    record.write_text(json.dumps(dict(tree=tree["id"], arm=arm, rep=rep, asked=asked, void=checks is None, checks=checks, cost=result.get("total_cost_usd"), turns=result.get("num_turns"),
                                      seconds=round(time.time() - started, 1), audit=audit[-1500:], clean=audit.rstrip().endswith("CLEAN") and "NOT CLEAN" not in audit, stderr=r.stderr[-800:]), ensure_ascii=False, indent=1))
    shutil.rmtree(place, ignore_errors=True)
    print(f"{record.stem}: {'VOID' if checks is None else len(checks)} checks, {time.time()-started:.0f}s, ${result.get('total_cost_usd')}", flush=True)


def label(spec, defects, checks, scratch):
    cards = json.dumps([{k: d[k] for k in ("id", "file", "symbol", "mechanism", "trigger", "consequence")} for d in defects], ensure_ascii=False, indent=1)
    prompt = LABEL.format(defects=cards, checks=json.dumps([{"index": i, "check": c} for i, c in enumerate(checks)], ensure_ascii=False, indent=1))
    vendor, model = spec.split(":", 1)
    for _ in range(2):
        command = (["codex", "exec", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "-m", model.partition("@")[0], "-c", f"model_reasoning_effort={model.partition('@')[2] or 'medium'}", "-"] if vendor == "codex" else
                   ["claude", "-p", "--model", model.partition("@")[0], "--effort", model.partition("@")[2] or "medium", "--setting-sources", "", "--strict-mcp-config", "--tools", "", "--no-session-persistence"])
        r = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=scratch, timeout=600)
        for i in reversed([m.start() for m in bank.re.finditer(r'\{\s*"labels"', r.stdout)]):
            try: got = {e["defect"]: e for e in json.JSONDecoder().raw_decode(r.stdout[i:])[0]["labels"]}
            except (ValueError, KeyError, TypeError): continue
            if set(got) == {d["id"] for d in defects} and all(e["label"] in ("covered", "partial", "none") for e in got.values()): return got
    raise RuntimeError(f"judge {spec} gave no usable answer: {(r.stdout or r.stderr)[-300:]}")


def cmd_run(o):
    rooms, out = Path(o.rooms), Path(o.out); rooms.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    trees = usable(o)
    for t in trees:
        if not (rooms / f"c-{bank.room_name(t)}").exists(): room(t, rooms / f"c-{bank.room_name(t)}")
        bank.answers(t, rooms / f"answers-{bank.room_name(t)}")
    jobs = [(t, a, r, rooms, out) for r in range(o.reps) for t in trees for a in ASK]
    random.Random(1).shuffle(jobs); print(f"{len(jobs)} sessions", flush=True)
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(session, jobs))


def cmd_judge(o):
    trees, scratch = {t["id"]: t for t in usable(o)}, Path(o.rooms) / "judge"; scratch.mkdir(parents=True, exist_ok=True)
    def one(path):
        data = json.loads(path.read_text())
        if data["void"]: return
        cards = bank.digest(trees[data["tree"]]["defects"], LABEL)
        if data.get("cards") != cards: data["judged"], data["cards"] = {}, cards
        data["judged"] = {j: x for j, x in data["judged"].items() if j in bank.JUDGES}
        for spec in bank.JUDGES:
            if spec not in data["judged"]: data["judged"][spec] = label(spec, trees[data["tree"]]["defects"], [c["check"] for c in data["checks"]], scratch)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, sorted(Path(o.out).glob("*--*--*.json"))))


def cmd_calibrate(o):
    """The plans' own checks, as two raters quoted them, against the labels both raters gave."""
    a, b = (json.loads((Path(o.bank) / f"labels-{x}.json").read_text()) for x in "AB")
    scratch = Path(o.rooms) / "judge"; scratch.mkdir(parents=True, exist_ok=True)
    def one(job):
        spec, t = job
        quotes = list(dict.fromkeys(q for d in t["defects"] for q in (a[d["id"]]["quote"], b[d["id"]]["quote"]) if q))
        got = label(spec, t["defects"], quotes, scratch) if quotes else {d["id"]: {"label": "none"} for d in t["defects"]}
        return [(spec, d["id"], a[d["id"]]["label"], b[d["id"]]["label"], got[d["id"]]["label"]) for d in t["defects"]]
    with ThreadPoolExecutor(o.jobs) as pool: rows = [r for x in pool.map(one, [(s, t) for s in bank.JUDGES for t in bank.load(o.bank)]) for r in x]
    both = {}
    for r in rows: both.setdefault(r[1:4], []).append(r[4] == "covered")
    rows += [("both", *k, "covered" if all(v) else "not") for k, v in both.items()]
    for s in [*bank.JUDGES, "both"]:
        mine = [r for r in rows if r[0] == s]; pos = [r for r in mine if r[2] == r[3] == "covered"]; neg = [r for r in mine if "covered" not in r[2:4]]
        print(s, f"covered kept {sum(r[4]=='covered' for r in pos)}/{len(pos)}, not-covered kept {sum(r[4]!='covered' for r in neg)}/{len(neg)}", "wrong:", [r[1:] for r in mine if (r in pos) != (r[4] == "covered")])


def cmd_report(o):
    trees = {t["id"]: t for t in usable(o)}; runs = [json.loads(p.read_text()) for p in sorted(Path(o.out).glob("*--*--*.json"))]
    a, b = (json.loads((Path(o.bank) / f"labels-{x}.json").read_text()) for x in "AB")
    if not runs or any(r["void"] for r in runs): raise SystemExit("criteria: no sessions, or void ones; run `criteria run` again")
    if {tuple(sorted(r.get("judged", {}))) for r in runs} != {tuple(sorted(bank.JUDGES))} or any(r["cards"] != bank.digest(trees[r["tree"]]["defects"], LABEL) for r in runs): raise SystemExit("criteria: sessions not judged by both judges on the cards as they are now; run `criteria judge`")
    count = {(t, arm): sum(r["tree"] == t and r["arm"] == arm for r in runs) for t in trees for arm in ASK}
    if len(set(count.values())) != 1: raise SystemExit(f"criteria: unequal sessions {count}")
    new = [(t, d["id"]) for t, c in trees.items() for d in c["defects"] if "covered" not in (a[d["id"]]["label"], b[d["id"]]["label"])]
    hit = {k: {arm: [covered(r["judged"], k[1]) for r in runs if r["tree"] == k[0] and r["arm"] == arm] for arm in ASK} for k in new}
    split = sum(len({j[k[1]]["label"] == "covered" for j in r["judged"].values()}) > 1 for k in new for r in runs if r["tree"] == k[0])
    print(f"{len(runs)} sessions, {sum(not r['clean'] for r in runs)} not clean; {len(new)} defects the plan did not cover, in {len({t for t,_ in new})} trees; judges disagreed on {split} of {sum(len(v) for h in hit.values() for v in h.values())}")
    for arm in ASK:
        mine = [r for r in runs if r["arm"] == arm]
        print(f"{arm:6} newly covered {statistics.mean(statistics.mean(h[arm]) for h in hit.values()):.2f}  checks {statistics.mean(len(r['checks']) for r in mine):.1f}, {statistics.mean(sum(len(c['check'].split()) for c in r['checks']) for r in mine):.0f} words  ${statistics.mean(r['cost'] for r in mine):.2f}  {statistics.mean(r['seconds'] for r in mine)/60:.1f} min")
    for (t, d), h in sorted(hit.items()): print(f"{d:30} {a[d]['label']:8}" + "  ".join(f"{arm} {sum(h[arm])}/{len(h[arm])}" for arm in ASK))
    for name, f in (("aimed minus vague", lambda h: statistics.mean(h["aimed"]) - statistics.mean(h["vague"])), ("vague minus the plan alone", lambda h: statistics.mean(h["vague"])), ("aimed minus the plan alone", lambda h: statistics.mean(h["aimed"]))):
        groups = {}
        for (t, _), h in hit.items(): groups.setdefault(t, []).append(f(h))
        mean, lo, hi = bank.interval(groups, random.Random(7)); print(f"{name}: {mean:+.2f}, 90% interval {lo:+.2f} to {hi:+.2f}")


def main():
    p = argparse.ArgumentParser(prog="kein-dev criteria", description=__doc__.splitlines()[0]); sub = p.add_subparsers(required=True)
    for name, fn in (("run", cmd_run), ("judge", cmd_judge), ("calibrate", cmd_calibrate), ("report", cmd_report)):
        s = sub.add_parser(name); s.set_defaults(fn=fn); s.add_argument("--bank", required=True); s.add_argument("--jobs", type=int, default=4)
        if name != "calibrate": s.add_argument("--out", required=True)
        if name != "report": s.add_argument("--rooms", required=True)
        if name == "run": s.add_argument("--reps", type=int, default=1); s.add_argument("--tree", action="append")
    o = p.parse_args(); o.fn(o)


if __name__ == "__main__":
    main()
