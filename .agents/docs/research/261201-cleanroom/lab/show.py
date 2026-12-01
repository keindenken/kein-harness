import json,glob,sys,re
n=sys.argv[1]; lab=json.load(open("wl.json")); best=None; subs=[]
for f in sorted(glob.glob(f"log/{n}/*.json")):
    b=json.load(open(f)); f0=json.dumps(b["messages"][:3])
    if "MAINPROBE" in f0: best=b
    elif "SUBPROBE" in f0: subs.append(b)
def res(b): return [json.dumps(c["content"],ensure_ascii=False) for m in b["messages"] if isinstance(m["content"],list) for c in m["content"] if c.get("type")=="tool_result"]
r=res(best)
for l,x in zip(lab,r): print(f"{l:15}", "LEAK " if re.search("OUT_[A-Z]",x) else "", re.sub(r"/private/var\S*?/home","H",x)[:210])
for b in subs[-1:]+subs[2:3]:
    for x in res(b): print("   sub:", "LEAK" if "OUT_" in x else "", re.sub(r"/private/var\S*?/home","H",x)[:160])
if len(sys.argv)>2: print("mention leak:", "OUT_DOC" in json.dumps(best))
