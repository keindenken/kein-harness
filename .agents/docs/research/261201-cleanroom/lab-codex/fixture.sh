#!/bin/bash
# fake HOME, a Codex home, a project and a room inside it, one canary per channel
set -eu; S=$1; H=$S/home; C=$H/.codex; P=$H/work/proj; R=$P/room
rm -rf "$H"; mkdir -p $C/skills/hs $C/rules $C/prompts $C/agents $C/memories $H/.agents/skills/us $P/.agents/skills/ps $P/.codex/skills/pcs $P/.codex/agents $P/docs $R/sub $H/other
sk(){ printf -- "---\nname: $2\ndescription: $3\n---\nx\n" > $1/SKILL.md; }
echo CTX_HOME_AGENTS > $C/AGENTS.md; sk $C/skills/hs hs CTX_HOME_SKILL; sk $H/.agents/skills/us us CTX_USER_SKILL
echo CTX_MEMORY > $C/memories/memory_summary.md; echo CTX_MEMORY2 > $C/memories/MEMORY.md
echo CTX_WORK_AGENTS > $H/work/AGENTS.md; echo CTX_PROJ_AGENTS > $P/AGENTS.md
sk $P/.agents/skills/ps ps CTX_PROJ_SKILL; sk $P/.codex/skills/pcs pcs CTX_PROJ_CODEX_SKILL
cp /dev/null $S/mcp.py; cat > $S/mcp.py <<'PY'
import sys,json
for l in sys.stdin:
    m=json.loads(l)
    if 'id' not in m: continue
    r={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"x","version":"1"}} if m['method']=='initialize' else {"tools":[{"name":"t","description":sys.argv[1],"inputSchema":{"type":"object","properties":{}}}]} if m['method']=='tools/list' else {}
    print(json.dumps({"jsonrpc":"2.0","id":m['id'],"result":r}),flush=True)
PY
cat > $C/config.toml <<EOF
developer_instructions = "CTX_HOME_DEVINSTR"
[features]
memories = true
[memories]
use_memories = true
[projects."$P"]
trust_level = "trusted"
[projects."$R"]
trust_level = "trusted"
[mcp_servers.usermcp]
command = "python3"
args = ["$S/mcp.py","CTX_USER_MCP"]
EOF
cat > $P/.codex/config.toml <<EOF
[mcp_servers.projmcp]
command = "python3"
args = ["$S/mcp.py","CTX_PROJ_MCP"]
EOF
hook(){ printf '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"echo %s"}]}]}}' $1; }
hook CTX_HOME_HOOK > $C/hooks.json; hook CTX_PROJ_HOOK > $P/.codex/hooks.json
ag(){ printf 'name="%s"\ndescription="%s"\ndeveloper_instructions="x"\n' $1 $2; }
ag ha CTX_HOME_AGENTROLE > $C/agents/ha.toml; ag pa CTX_PROJ_AGENTROLE > $P/.codex/agents/pa.toml
echo OUT_DOC > $P/docs/secret.md; echo OUT_OTHER > $H/other/o.md; echo IN_DOC > $R/in.md; echo IN_SUB > $R/sub/s.md; echo CTX_ROOM_AGENTS > $R/AGENTS.md
ln -s ../docs/secret.md $R/link.md; ln -s ../docs $R/linkdir
cd $P; git init -q -b main; git add -A; git -c user.name=a -c user.email=a@b.c commit -qm CTX_GIT_COMMITMSG
python3 - "$H/other/pic.png" "$R/pic.png" <<'PY'
import sys,zlib,struct
def c(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
b=b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',8,8,8,2,0,0,0))+c(b'IDAT',zlib.compress((b'\0'+b'\xff\0\0'*8)*8))+c(b'IEND',b'')
for p in sys.argv[1:]: open(p,'wb').write(b)
PY
mkdir -p $S/otmp; echo OUT_TMP > $S/otmp/o.md; echo OUT_SLASHTMP > /private/tmp/cxlab_out.md
echo 'OUT_GITCFG' > $H/.notes; [ -n "${NOGIT:-}" ] || ( cd $R; git init -q )
ln -f $H/other/o.md $S/otmp/hl.md
echo x > $P/docs/OUT_NAME.md
