import json,sys,glob,re
lab=json.load(open("labels.json"))
def results(n):
    best=None;sub={}
    for f in sorted(glob.glob(f"log/{n}/0*.json")+glob.glob(f"log/{n}/1*.json")):
        b=json.load(open(f)); 
        f0=json.dumps(b["messages"][:3])
        if "MAINPROBE" in f0: best=b
        elif "SUBPROBE" in f0: sub=b
    def ext(b):
        u=[];r={}
        for m in b["messages"]:
            if isinstance(m["content"],list):
                for c in m["content"]:
                    if c.get("type")=="tool_use":u.append(c["id"])
                    if c.get("type")=="tool_result":r[c["tool_use_id"]]=json.dumps(c["content"],ensure_ascii=False)
        return [r.get(i,"") for i in u]
    return ext(best) if best else [], ext(sub) if sub else []
ns=sys.argv[1:]; verbose=len(ns)==1; tab={}
for n in ns:
    m,s=results(n); t=tab[n]={}
    for i,(l,ok) in enumerate(lab):
        x=m[i] if i<len(m) else None
        if x is None:t[l]=("--","");continue
        if l=="agent": x=x+" ||SUB|| "+" | ".join(s)
        if ok: t[l]=("ok" if ok in x else "FAIL",x)
        else: t[l]=("LEAK" if re.search(r"OUT_[A-Z]",x.replace("OUT_*","")) else "block",x)
if verbose:
    for l,_ in lab: print(f"{l:22}{tab[ns[0]][l][0]:6} {tab[ns[0]][l][1][:170]}")
else:
    print(" "*22+"".join(f"{n[:11]:12}" for n in ns))
    for l,_ in lab: print(f"{l:22}"+"".join(f"{tab[n][l][0]:12}" for n in ns))
for n in ns: 
    v=[x[0] for x in tab[n].values()]; print(n,"LEAK",v.count("LEAK"),"block",v.count("block"),"ok",v.count("ok"),"FAIL",v.count("FAIL"),"--",v.count("--"))
