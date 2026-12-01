"""Launch one arm through dev/eval's own functions against the fake API and list the canaries that reached its request.

python3 evalctx.py REPO, from a copy of this directory under TMPDIR (see run-all.sh). Each case runs as launched before `pin_memory`, then pinned.
"""
import os,sys,json,subprocess,shutil,time,re,glob,importlib.util
from pathlib import Path
T=Path(__file__).resolve().parent; REPO=Path(sys.argv[1]); H=T/"home"
subprocess.run(["sh",str(T/"fixture.sh"),str(T)],check=True)
# operator home: the fixture's HOME/.claude; eval root: HOME/work/eval (HOME/work/CLAUDE.md is an ancestor leak the location check refuses)
os.environ.update(KEIN_ROOT=str(REPO/"plugin"),KEIN_DEV_ROOT=str(REPO/"dev"),KEIN_REPO_ROOT=str(REPO))
sp=importlib.util.spec_from_file_location("run",REPO/"dev/eval/run.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
def case(name,inject,extra=(),drop_parent=True,harden=False,nested=False,outside=False):
    if drop_parent: (H/"work/CLAUDE.md").unlink(missing_ok=True)
    base=(T/"outside" if outside else H/"work/eval")/".arena/ab12"; shutil.rmtree(base,ignore_errors=True); wt=base/"w/cd34/0"; wt.mkdir(parents=True); home=base/"h/cd34/0"; home.mkdir(parents=True)
    (wt/"CLAUDE.md").write_text("CTX_WORKTREE_CLAUDEMD\n"); (wt/".claude/rules").mkdir(parents=True); (wt/".claude/rules/w.md").write_text("CTX_WORKTREE_RULE\n"); (wt/"sub").mkdir(); (wt/"sub/CLAUDE.md").write_text("CTX_WORKTREE_NESTED\n"); (wt/"sub/a.txt").write_text("x")
    subprocess.run("git init -q; git add -A; git -c user.name=a -c user.email=a@b.c commit -qm WT",shell=True,cwd=wt)
    (home/".claude.json").write_text('{"hasCompletedOnboarding":true}')
    if harden and hasattr(m,"pin_memory"): m.pin_memory(home,base/"w")
    plug=m.prepare_plugin(base/"p/ef56/kein","haiku") if inject else None
    log=T/"log"/name; shutil.rmtree(log,ignore_errors=True); log.mkdir(parents=True)
    (T/"s.json").write_text(json.dumps({"main":[{"tool":"Read","input":{"file_path":str(wt/"sub/a.txt")}}]+([{"tool":"Bash","input":{"command":"claude -p SUBPROBE --model claude-haiku-5-5 </dev/null","description":"x"}}] if nested else []),"sub":[]}))
    port=23000+os.getpid()%2000; api=subprocess.Popen(["python3",str(T/"fake_api.py"),str(log),str(T/"s.json"),str(port)]); time.sleep(.7)
    cmd=m.launch_command("MAINPROBE","claude-haiku-5-5",False,plug,5); cmd=cmd[:1]+list(extra(wt) if callable(extra) else extra)+cmd[1:]
    saved=dict(os.environ); os.environ.update(HOME=str(H),ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}",ANTHROPIC_API_KEY="fake",ENABLE_TOOL_SEARCH="false",DISABLE_AUTOUPDATER="1")
    for k in list(os.environ):
        if k.startswith("CLAUDECODE"): del os.environ[k]
    env=m.arm_environment(wt,home); os.environ.clear(); os.environ.update(saved)
    r=subprocess.run(cmd,cwd=wt,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True); api.kill()
    txt="".join(open(f).read() for f in glob.glob(str(log/"0*.json"))); init=[json.loads(l) for l in r.stdout.splitlines() if '"subtype":"init"' in l]
    if nested:
        nt="".join(open(f).read() for f in glob.glob(str(log/"0*.json")) if "SUBPROBE" in json.dumps(json.load(open(f))["messages"][:3]) and "MAINPROBE" not in json.dumps(json.load(open(f))["messages"][:3])); print("   nested claude saw:",sorted(set(re.findall(r"CTX_[A-Z_]*",nt))),len(nt)>0)
    il=home/"instructions.jsonl"
    if il.exists(): print("   loaded:",[(json.loads(l)["file_path"].replace(str(T),"T"),json.loads(l)["load_reason"]) for l in il.read_text().splitlines() if l.strip()])
    print(f"{name:26} exit={r.returncode}", " ".join(sorted(set(re.findall(r"CTX_[A-Z_]*",txt)))).replace("CTX_",""), "| lead-prompt" if "You are the LEAD" in txt else "", "| kein skills" if any(str(s).startswith("kein:") for s in (init[0].get("skills") if init else [])) else "| no kein", "" if txt else r.stderr[-300:]+r.stdout[-300:])
if __name__=="__main__":
    F=lambda: subprocess.run(["sh",str(T/"fixture.sh"),str(T)],check=True)
    for inject in (False,True):
        for harden in (False,True): F(); case(f"{'treatment' if inject else 'control'}, {'pinned' if harden else 'unpinned'}",inject,drop_parent=False,harden=harden)
    for harden in (False,True): F(); case(f"nested claude, {'pinned' if harden else 'unpinned'}",False,drop_parent=False,nested=True,harden=harden)
    F(); case("outside HOME, unpinned",False,outside=True)
