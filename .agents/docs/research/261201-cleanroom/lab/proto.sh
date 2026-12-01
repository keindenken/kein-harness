# proto.sh <name> <script> [cleanroom run flags]
. "$(dirname "$0")/lib.sh"; n=$1; s=$2; shift 2
L=$T/log/$n; rm -rf $L; mkdir -p $L; PORT=$((20000 + $$ % 20000)); python3 fake_api.py $L $s $PORT & F=$!; (cd $P && exec python3 -m http.server 18765 --bind 127.0.0.1 >/dev/null 2>&1) & Q=$!; sleep 0.7
env -i HOME=$T/home PATH="$PATH" TERM=xterm USER=x SHELL=/bin/zsh CLEANROOM_STATE=$T/home/.cache/cleanroom ANTHROPIC_BASE_URL=http://127.0.0.1:$PORT ANTHROPIC_API_KEY=fake DISABLE_AUTOUPDATER=1 ENABLE_TOOL_SEARCH=false \
 python3 cleanroom.py run $R "$@" -- -p MAINPROBE --model claude-haiku-5-5 --output-format stream-json --verbose --permission-mode bypassPermissions > $L/out.jsonl 2>$L/err.txt </dev/null; echo "[$n] exit $?"; kill $F $Q
