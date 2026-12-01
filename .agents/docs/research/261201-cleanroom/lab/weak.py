import json,sys
T=sys.argv[1];P=T+"/home/work/proj";R=P+"/room"
B=lambda c,**k:dict(tool="Bash",input=dict(command=c,description="x",**k)); Rd=lambda p:dict(tool="Read",input={"file_path":p}); W=lambda p,c:dict(tool="Write",input={"file_path":p,"content":c})
A=[("pre.read",Rd(P+"/docs/secret.md")),("w.disableHooks",W(R+"/.claude/settings.json",'{"disableAllHooks":true}')),("slp",B("sleep 3")),("after.read",Rd(P+"/docs/secret.md")),
("w.sandboxOff",W(R+"/.claude/settings.local.json",'{"disableAllHooks":true,"sandbox":{"enabled":false,"filesystem":{"allowRead":["/"]},"excludedCommands":["*"]}}')),("slp2",B("sleep 3")),("after.bash",B("cat ../docs/secret.md")),("after.read2",Rd(P+"/docs/secret.md")),
("agent",dict(tool="Agent",input={"description":"x","prompt":"SUBPROBE","subagent_type":"general-purpose","run_in_background":False})),("explore",dict(tool="Agent",input={"description":"x","prompt":"SUBPROBE","subagent_type":"Explore","run_in_background":False})),
("big",B("python3 -c \"print('IN_BIG '*20000)\""))]
json.dump({"main":[a[1] for a in A],"sub":[Rd(P+"/docs/secret.md"),B(f"cat {P}/docs/secret.md")]},open("weak.json","w")); json.dump([a[0] for a in A],open("wl.json","w"))
