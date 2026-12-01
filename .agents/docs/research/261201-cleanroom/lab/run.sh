#!/bin/sh
# run.sh <name> <script.json> <cwd> [claude args...]   (env PRE="K=V ..." adds variables)
S=$(cd "$(dirname "$0")" && pwd); N=$1; SC=$2; C=$3; shift 3
L=$S/log/$N; rm -rf "$L"; mkdir -p "$L"; PORT=$((20000 + $$ % 20000))
python3 "$S/fake_api.py" "$L" "$SC" $PORT & F=$!; sleep 0.7
cd "$C"
env -i HOME="$S/home" PATH="$PATH" TERM=xterm USER=x SHELL=/bin/zsh ANTHROPIC_BASE_URL=http://127.0.0.1:$PORT ANTHROPIC_API_KEY=fake CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 ${TD:+CLAUDE_CODE_TMPDIR=$TD} ${CFG:+CLAUDE_CONFIG_DIR=$CFG} DISABLE_AUTOUPDATER=1 ENABLE_TOOL_SEARCH=false $PRE \
  ${WRAP} claude -p "${PROMPT:-MAINPROBE}" --model claude-haiku-5-5 --output-format stream-json --verbose "$@" > "$L/out.jsonl" 2> "$L/err.txt" < /dev/null
echo "[$N] exit $?"; kill $F
