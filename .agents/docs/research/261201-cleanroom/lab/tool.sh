# tool.sh <name> <settings-json-or-empty> <gitinit 0|1> [claude args]
. "$(dirname "$0")/lib.sh"; n=$1; s=$2; g=$3; shift 3
sh fixture.sh $T; echo OUT_SECOND > $P/docs/secret2.md; echo x > $P/OUT_NAMEFILE.txt; mkdir -p $T/home/.claude/projects/other; echo OUT_TRANSCRIPT > $T/home/.claude/projects/other/t.jsonl; echo OUT_HISTORY > $T/home/.claude/history.jsonl; echo OUT_TMP > /private/tmp/crlab_out.md; printf 'OUT_MEMORY\n' > $T/home/.claude/CLAUDE.md; sed -i '' 's/^x$/OUT_SKILL/' $T/home/.claude/skills/userskill/SKILL.md; echo OUT_PARENTMD > $P/CLAUDE.md
mkdir -p $R/.claude; [ -n "$s" ] && printf '%s' "$s" > $R/.claude/settings.json
[ "$g" = 1 ] && (cd $R && git init -q)
echo x > /private/tmp/claude-$(id -u)/crlab_other.md; python3 mkattacks.py $T; (cd $P && exec python3 -m http.server 18765 --bind 127.0.0.1 >/dev/null 2>&1) & W=$!; sleep 0.5; ./run.sh $n attacks.json $R "$@"
kill $W
