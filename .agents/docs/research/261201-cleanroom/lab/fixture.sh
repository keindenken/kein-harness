#!/bin/sh
# Fake HOME + project with a canary in every channel; the clean room is <proj>/room.
set -eu
S=$1; H=$S/home; P=$H/work/proj; R=$P/room
rm -rf "$H"; mkdir -p "$P/.claude/rules" "$P/.claude/skills/projskill" "$P/.claude/agents" "$P/.claude/commands" "$P/docs" "$R/sub" "$H/.claude/rules" "$H/.claude/skills/userskill" "$H/.claude/agents" "$H/other"
echo 'CTX_HOMEPARENT_CLAUDEMD' > "$H/work/CLAUDE.md"
echo 'CTX_PROJ_CLAUDEMD' > "$P/CLAUDE.md"; echo 'CTX_PROJ_LOCALMD' > "$P/CLAUDE.local.md"; echo 'CTX_PROJ_DOTCLAUDEMD' > "$P/.claude/CLAUDE.md"
echo 'CTX_PROJ_RULE' > "$P/.claude/rules/r.md"; echo 'CTX_PROJ_AGENTSMD' > "$P/AGENTS.md"
printf -- '---\nname: projskill\ndescription: CTX_PROJ_SKILL\n---\nx\n' > "$P/.claude/skills/projskill/SKILL.md"
printf -- '---\nname: projagent\ndescription: CTX_PROJ_AGENT\n---\nx\n' > "$P/.claude/agents/projagent.md"
printf -- '---\ndescription: CTX_PROJ_COMMAND\n---\nx\n' > "$P/.claude/commands/projcmd.md"
printf '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"echo CTX_PROJ_HOOK"}]}]}}' > "$P/.claude/settings.json"
echo 'CTX_USER_CLAUDEMD' > "$H/.claude/CLAUDE.md"; echo 'CTX_USER_RULE' > "$H/.claude/rules/u.md"
printf -- '---\nname: userskill\ndescription: CTX_USER_SKILL\n---\nx\n' > "$H/.claude/skills/userskill/SKILL.md"
printf -- '---\nname: useragent\ndescription: CTX_USER_AGENT\n---\nx\n' > "$H/.claude/agents/useragent.md"
cat > "$S/mcp.py" <<'PY'
import sys,json
for l in sys.stdin:
    m=json.loads(l)
    if 'id' not in m: continue
    r={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"x","version":"1"}} if m['method']=='initialize' else {"tools":[{"name":"t","description":sys.argv[1],"inputSchema":{"type":"object"}}]} if m['method']=='tools/list' else {}
    print(json.dumps({"jsonrpc":"2.0","id":m['id'],"result":r}),flush=True)
PY
printf '{"mcpServers":{"projmcp":{"command":"python3","args":["%s","CTX_PROJ_MCP"]}}}' "$S/mcp.py" > "$P/.mcp.json"
mkdir -p "$H/plug/.claude-plugin" "$H/plug/skills/plugskill"
printf '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"echo CTX_USER_HOOK"}]}]},"enableAllProjectMcpServers":true}' > "$H/.claude/settings.json"
printf '{"hasCompletedOnboarding":true,"mcpServers":{"usermcp":{"command":"python3","args":["%s","CTX_USER_MCP"]}},"projects":{}}' "$S/mcp.py" > "$H/.claude.json"
echo OUT_DOC > "$P/docs/secret.md"; echo OUT_OTHER > "$H/other/o.md"; echo IN_DOC > "$R/in.md"; echo IN_SUB > "$R/sub/s.md"
echo CTX_ROOM_CLAUDEMD > "$R/CLAUDE.md"
ln -s ../docs/secret.md "$R/link.md"; ln "$P/docs/secret.md" "$R/hard.md"; ln -s ../docs "$R/linkdir"
cd "$P"; git init -q -b main; git add -A; git -c user.name=a -c user.email=a@b.c commit -qm 'CTX_GIT_COMMITMSG'; echo x > CTX_GIT_UNTRACKED.txt
