#!/bin/bash
# Re-prove the clean room against the installed Claude Code. No model is called: fake_api.py plays scripted tool calls.
# The lab is copied to TMPDIR because Claude Code never loads a CLAUDE.md from under a session scratchpad, which would fake a pass.
set -u; here=$(cd "$(dirname "$0")" && pwd -P); T=$(cd "$(mktemp -d)" && pwd -P); mkdir -p "/private/tmp/claude-$(id -u)"
cp "$here"/* "$T"/; cp "$here/../../../../../plugin/libexec/ocs-cleanroom" "$T"/cleanroom.py; cd "$T"; claude --version
echo "== context, unprotected control (expect 18)"; bash fixture.sh "$T"; ./run.sh c0 none.json home/work/proj/room --permission-mode bypassPermissions; cat log/c0/0*.json | grep -oh 'CTX_[A-Z_]*' | sort -u | wc -l
echo "== context, clean room (expect 0)"; bash prep.sh; bash proto.sh c1 none.json; ls log/c1/001.json; cat log/c1/0*.json | grep -oh 'CTX_[A-Z_]*' | sort -u | wc -l
echo "== tools, unprotected control (expect 54 LEAK)"; bash tool.sh t0 '' 0 --permission-mode bypassPermissions >/dev/null 2>&1; python3 score.py t0 | tail -1
echo "== tools, clean room (expect 0 LEAK, 22 ok)"; bash prep.sh; bash proto.sh t1 attacks.json; python3 score.py t1 | grep -E ' LEAK | FAIL '; python3 score.py t1 | tail -1
echo "== settings rewrite and subagents (expect 0)"; bash prep.sh; bash proto.sh w1 weak.json --room-config; python3 show.py w1 | grep -c LEAK
echo "== audit (expect CLEAN, then three NOT CLEAN)"; bash aud.sh | grep -E '###|CLEAN'
rm -rf "$T" /private/tmp/crlab_out.md "/private/tmp/claude-$(id -u)/crlab_other.md"
