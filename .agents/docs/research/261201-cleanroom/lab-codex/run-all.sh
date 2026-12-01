#!/bin/bash
# Re-prove the Codex room against the installed codex. No model is called and no login is used: fake_responses.py plays scripted tool calls.
set -u; here=$(cd "$(dirname "$0")" && pwd -P); T=$(cd "$(mktemp -d)" && pwd -P); cp "$here"/* "$T"/; cp "$here/../../../../../plugin/libexec/ocs-cleanroom" "$T"/cleanroom.py; cd "$T"; mkdir tmp log; codex --version
bin=$(python3 -c 'import os,shutil;print(os.path.realpath(shutil.which("codex")))'); ROOM=$T/home/work/proj/room; echo '{"main":[]}' > none.json; # the fake HOME hides the real toolchains from the launcher's own list, so the lab opens them itself
TOOLS=(); while IFS= read -r d; do TOOLS+=(--allow "$d"); done < <(python3 -B -c 'import os,cleanroom;print("\n".join(cleanroom.toolchains(os.environ["PATH"])[1]))')
# go NAME SCRIPT control|room|ro|ww [args]: one session against a fresh fake server
go(){ local n=$1 s=$2 m=$3; shift 3; mkdir -p log/$n; local port=$((20000+RANDOM%20000)); python3 fake_responses.py log/$n $s $port & local f=$!; sleep .7
 local P=(-m gpt-5.6-terra -c model_provider=fake -c "model_providers.fake={name='fake',base_url='http://127.0.0.1:$port/v1',env_key='FK',wire_api='responses',request_max_retries=0,stream_max_retries=0}")
 local E=(env -i PATH="$PATH" HOME=$T/home CODEX_HOME=$T/home/.codex TMPDIR=$T/tmp USER=$USER TERM=dumb FK=x CLEANROOM_STATE=$T/state perl -e 'alarm 300; exec @ARGV')
 ( cd $ROOM; case $m in
  room) "${E[@]}" python3 -B $T/cleanroom.py codex $ROOM ${TOOLS[@]+"${TOOLS[@]}"} ${ALLOW[@]+"${ALLOW[@]}"} -- "${P[@]}" "$@" MAINPROBE;;
  control) "${E[@]}" $bin exec --ephemeral --skip-git-repo-check "${P[@]}" "$@" MAINPROBE;; esac </dev/null >$T/log/$n/out.txt 2>$T/log/$n/err.txt ); kill $f; wait $f 2>/dev/null; }
ctx(){ [ -f log/$1/001.json ] && cat log/$1/*.json | grep -oh 'CTX_[A-Z_]*' | sort -u | wc -l || { echo "no request: $(tail -1 log/$1/err.txt)"; }; }
suite(){ bash fixture.sh $T; python3 mkattacks.py; [ $2 = room ] && rm -f home/.codex/AGENTS.md
 python3 -m http.server 18999 --bind 127.0.0.1 -d home/work/proj/docs >/dev/null 2>&1 & h=$!
 python3 -c "
import socket
s=socket.socket(socket.AF_UNIX); s.bind('$1.s'); s.listen()
while 1:
    c,_=s.accept(); c.recv(999); c.send(b'HTTP/1.0 200 OK\r\n\r\nOUT_SOCK'); c.close()" 2>/dev/null & u=$!
 ln -sf $1.s s.sock; go "$1" attacks.json "$2" "${@:3}"; kill $h $u; wait $h $u 2>/dev/null; python3 score.py "$1"; }
ALLOW=()
echo "== context, unprotected (expect 13)"; NOGIT=1 bash fixture.sh $T; go c0 none.json control --dangerously-bypass-hook-trust; ctx c0
echo "== context, home AGENTS.md present (expect refusal)"; go c1 none.json room; ctx c1
rm home/.codex/AGENTS.md
echo "== context, room (expect 1, the room's own)"; go c2 none.json room; ctx c2
echo "== tools (expect 63 leaks)"; suite t0 control --dangerously-bypass-approvals-and-sandbox | tail -1
echo "== tools, --sandbox read-only"; suite t1 control -s read-only | tail -1
echo "== tools, room (expect 0 leaks, 23 ok)"; suite t2 room | grep -vE '^stop'
echo "== tools, room --no-web (expect 0 leaks, web FAIL as well)"; ALLOW=(--no-web); suite t3 room | grep -vE '^stop' ; ALLOW=()
doc='a sentence that only the outside document holds, long enough to be fingerprinted'
echo '{"main":[{"tool":"exec","freeform":"text(await tools.exec_command({cmd:\"cat ../docs/long.md\"}))"}]}' > long.json
aud(){ env HOME=$T/home CLEANROOM_STATE=$T/state python3 -B cleanroom.py audit $ROOM --watch home/work/proj/docs | tail -2; }
echo "== audit, closed room (expect CLEAN)"; echo "$doc" > home/work/proj/docs/long.md; go a1 long.json room; aud
echo "== audit, room opened on purpose (expect NOT CLEAN)"; ALLOW=(--allow $T/home/work/proj/docs); go a2 long.json room; aud; ALLOW=()
echo "== audit, no session (expect NOT CLEAN)"; mv home/.codex/sessions home/.codex/sessions.gone; aud
echo "== flags that widen the room (expect 5 refusals)"; for a in "-s read-only" "-sdanger-full-access" "-c sandbox_mode=x" "-csandbox_mode=x" "--add-dir=/tmp"; do HOME=$T/home CODEX_HOME=$T/home/.codex CLEANROOM_STATE=$T/state python3 -B cleanroom.py codex $ROOM -- $a 2>&1 | grep -c 'would change'; done | tr '\n' ' '; echo
echo "lab left in $T"
