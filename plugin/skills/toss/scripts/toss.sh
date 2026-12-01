#!/bin/sh
#: Toss a requirements or plan document to a fresh Claude session that runs /kein:fsd or /kein:execute on it, in a new Orca worktree or in this checkout.
#
# One command does the whole handoff: check Orca, put the flags where the run reads them, create the worktree, copy the document there, launch the session with a one-line prompt, and print the report. It does not wait for the run.
#
# Two modes. `--fsd` (the default) runs `/kein:fsd <doc>`, flags go into the document's `fsd-flags:` line, and the session starts as opus:medium. `--execute` runs `/kein:execute <doc> --executor lead`, flags go on the prompt line, and the session starts as sonnet:high.
#
# Exit codes: 0 launched, 1 Orca missing or down, or a step failed (the message says which; a worktree already created is left in place and named), 2 bad input.
set -eu

usage() {
  cat >&2 <<'USAGE'
usage: toss.sh <document> [--fsd | --execute] [--model MODEL[:EFFORT]] [--name NAME] [--flags 'FLAGS'] [--here]

  document   a requirements or plan file inside a git repository
  --fsd      run /kein:fsd on it (default)
  --execute  run /kein:execute on it with --executor lead
  --model    the session's model and, after a colon, its effort: opus:high, sonnet:medium, claude-opus-5-5:high. Default: opus:medium for --fsd, sonnet:high for --execute
  --name     the worktree name; default: the document's file name without .md and without a leading YYMMDD-
  --flags    --fsd: written into the document as its one `fsd-flags:` line, replacing any line it carries
             --execute: appended to the prompt line; --executor lead is added unless the flags name an executor
  --here     launch in this checkout (`--worktree active`) instead of a new worktree; no copy
USAGE
  exit 2
}

die() { printf 'toss.sh: %s\n' "$1" >&2; exit "${2:-1}"; }

here=0 name='' flags='' doc='' mode='' model=''
while [ $# -gt 0 ]; do
  case "$1" in
    --name)  [ $# -ge 2 ] || usage; name=$2; shift 2 ;;
    --flags) [ $# -ge 2 ] || usage; flags=$2; shift 2 ;;
    --here)  here=1; shift ;;
    --model) [ $# -ge 2 ] || usage; model=$2; shift 2 ;;
    --fsd|--execute) [ -z "$mode" ] || [ "$mode" = "${1#--}" ] || die '--fsd and --execute exclude each other' 2; mode=${1#--}; shift ;;
    -h|--help) usage ;;
    -*) die "unknown option $1" 2 ;;
    *)  [ -z "$doc" ] || die 'one document only' 2; doc=$1; shift ;;
  esac
done
[ -n "$doc" ] || usage
[ -f "$doc" ] || die "no such file: $doc" 2

[ -n "$mode" ] || mode=fsd
if [ -z "$model" ]; then
  case "$mode" in fsd) model=opus:medium ;; execute) model=sonnet:high ;; esac
fi
# MODEL[:EFFORT]: a model alias or id, then an effort, which Orca refuses without a model.
model_name=${model%%:*}
effort=''
case "$model" in *:*) effort=${model#*:} ;; esac
printf '%s\n' "$model_name" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9._-]*$' || die "bad model: $model (expected MODEL or MODEL:EFFORT, such as opus:high)" 2
case "$model" in *:*) printf '%s\n' "$effort" | grep -Eq '^[a-z]+$' || die "bad effort in $model (expected low, medium, high, xhigh or max)" 2 ;; esac

docdir=$(cd "$(dirname "$doc")" && pwd -P)
repo=$(git -C "$docdir" rev-parse --show-toplevel 2>/dev/null) || die "$doc is not inside a git repository" 2
abs=$docdir/$(basename "$doc")
rel=${abs#"$repo"/}
case "$rel" in /*|*[!A-Za-z0-9._/-]*) die "the repository-relative path must be plain ASCII without spaces, since it goes into a one-line prompt: $rel" 2 ;; esac

if [ -z "$name" ]; then
  name=$(basename "$rel" .md | sed 's/^[0-9]\{6\}-//')
fi
printf '%s\n' "$name" | grep -Eq '^[A-Za-z0-9._-]+$' || die "bad worktree name: $name" 2

here_dir=$(cd "$(dirname "$0")" && pwd -P)
# shellcheck source=/dev/null
. "$here_dir/../../../libexec/lib/orca-preflight.sh"
orca_require toss || exit 1

case "$flags" in *'
'*) die 'flags must be one line' 2 ;; esac

# The launched session sees only the prompt, and for fsd only the path in it, so fsd flags go into the document. `start` refuses two `fsd-flags:` lines above the first `## ` heading, so the line replaces what is there.
if [ "$mode" = fsd ] && [ -n "$flags" ]; then
  python3 - "$abs" "$flags" <<'PY'
import re, sys
path, flags = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
heading = re.search(r"^## ", text, re.MULTILINE)
cut = heading.start() if heading else len(text)
head, rest = text[:cut], text[cut:]
head = re.sub(r"^fsd-flags:[^\n]*\n?", "", head, flags=re.MULTILINE)
if head and not head.endswith("\n"):
    head += "\n"
if head and not head.endswith("\n\n"):
    head += "\n"
open(path, "w", encoding="utf-8").write(head + "fsd-flags: " + flags + "\n\n" + rest)
PY
fi

json_field() { python3 -c 'import json,sys
d=json.load(sys.stdin)
if not d.get("ok"):
    e=d.get("error") or {}
    sys.stderr.write("orca: %s %s\n" % (e.get("code",""), e.get("message","")))
    raise SystemExit(3)
v=d
for k in sys.argv[1].split("."):
    v=(v or {}).get(k) if isinstance(v,dict) else None
print("" if v is None else v)' "$1"; }

if [ "$here" -eq 1 ]; then
  target=active
  wt_path=$repo
else
  created=$(cd "$repo" && orca worktree create --name "$name" --no-parent --json) || die 'orca worktree create failed'
  wt_id=$(printf '%s' "$created" | json_field result.worktree.id) || die 'orca worktree create did not succeed'
  wt_path=$(printf '%s' "$created" | json_field result.worktree.path)
  [ -n "$wt_id" ] && [ -n "$wt_path" ] || die 'orca worktree create returned no id or path'
  # The new worktree branches from the repository's base, so a document that is uncommitted here, or committed only on this branch, is missing from it.
  mkdir -p "$wt_path/$(dirname "$rel")" && cp "$abs" "$wt_path/$rel" || die "could not copy the document into $wt_path (the worktree is left there)"
  target=id:$wt_id
fi

# One short line: a long or multi-line prompt reaches the session as pasted text, the CLI then does not run the command, and neither fsd nor a user-only skill can be invoked by the model.
case "$mode" in
  fsd) prompt="/kein:fsd $rel" ;;
  execute)
    prompt="/kein:execute $rel"
    case " $flags " in *' --executor '*) ;; *) prompt="$prompt --executor lead" ;; esac
    [ -z "$flags" ] || prompt="$prompt $flags" ;;
esac

set -- agent launch --agent claude --surface terminal --worktree "$target" --model "$model_name" --prompt "$prompt" --json
[ -z "$effort" ] || set -- "$@" --effort "$effort"
launched=$(cd "$wt_path" && orca "$@") || die "orca agent launch failed (worktree: $wt_path)"
handle=$(printf '%s' "$launched" | json_field result.outcome.handle) || die "orca agent launch did not succeed (worktree: $wt_path)"
# Older Orca nested the same record under `launch`.
[ -n "$handle" ] || handle=$(printf '%s' "$launched" | json_field result.launch.outcome.handle)
prompt_outcome=$(printf '%s' "$launched" | json_field result.prompt.outcome)

printf 'mode: %s\n' "$mode"
printf 'model: %s\n' "$model"
printf 'worktree: %s\n' "$wt_path"
printf 'handle: %s\n' "$handle"
printf 'prompt: %s\n' "$prompt_outcome"
printf 'document: %s\n' "$rel"
