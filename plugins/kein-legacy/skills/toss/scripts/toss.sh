#!/bin/sh
#: Toss a requirements or plan document to a fresh Claude session that runs /kein-legacy:fsd, /kein-legacy:ralplan or /kein-legacy:execute on it, or ralplan and then execute, in a new Orca worktree, an existing one or this checkout.
#
# One command does the whole handoff: check Orca, put the flags and the reply address where the run reads them, create the worktree as a child of this branch, copy the document there, launch the session with a one-line prompt, and print the report. It does not wait for the run.
#
# Three modes and one chain. `-f`/`--fsd` (the default) runs `/kein-legacy:fsd <doc>`, flags go into the document's `fsd-flags:` line, and the session starts as opus:medium. `-r`/`--ralplan` runs `/kein-legacy:ralplan <doc>` as opus:medium and `-x`/`--execute` runs `/kein-legacy:execute <doc>` as sonnet:high, with the flags on the prompt line. `-rx` runs ralplan and, once its plan is approved, execute in the same worktree: the ralplan session's last step is `toss.sh <plan> --then <doc>`, which reads the `toss-then:` line this script wrote into the document and launches execute, reporting to the original caller.
#
# `-l`/`--lead` is `--lead` on the run: in the prompt for -r and -x, and in the `fsd-flags:` line for -f. `--in <worktree>` launches `-x` in an existing worktree instead of a new one. `--branch`, `--issue` and `--base` go to `orca worktree create` as `--branch`, `--issue` and `--base-branch`, and are refused with `--in`, `--here` and `--then`, which create nothing. Short flags bundle (`-rxl`).
#
# Exit codes: 0 launched, 1 Orca missing or down, or a step failed (the message says which; a worktree already created is left in place and named), 2 bad input, `-x` over a plan that a ralplan run has not approved, or a `--then` that found its toss-then: line taken during the launch (that launch happened and is named).
set -eu

usage() {
  cat >&2 <<'USAGE'
usage: toss.sh <document> [-f | -r | -x | -rx] [-l] [--in WORKTREE] [--model MODEL[:EFFORT][,MODEL[:EFFORT]]] [--name NAME] [--branch NAME] [--issue NUMBER] [--base REF] [--flags 'FLAGS'] [--here]
       toss.sh <plan> --then <requirements>

  document   a requirements or plan file inside a git repository
  -f, --fsd       run /kein-legacy:fsd on it (default); excludes -r and -x
  -r, --ralplan   run /kein-legacy:ralplan on it
  -x, --execute   run /kein-legacy:execute on it; the plan must be approved
  -rx             ralplan, then on approval execute in the same worktree, the execute run reporting to the caller of this toss
  -l, --lead      add --lead to the run: on the prompt line for -r and -x, in the document's fsd-flags: line for -f
  --in            -x only: launch in this existing worktree, which must be a git toplevel holding the document; nothing is created or copied
  --model         the session's model and, after a colon, its effort: opus:high, sonnet:medium, claude-opus-5-5:high. With -rx, MODEL,MODEL gives ralplan's and then execute's. Default: opus:medium, sonnet:high for -x
  --name          the worktree name; default: the document's file name without .md and without a leading YYMMDD-
  --branch        the new worktree's branch name, instead of Orca's prefixed default; a valid branch name; not with --in or --here
  --issue         the GitHub issue number (digits) Orca links the new worktree to; not with --in or --here
  --base          the ref the new worktree starts from, which must resolve to a commit here (nothing is fetched); default: this checkout's current branch; not with --in or --here
  --flags         -f: written into the document as its one `fsd-flags:` line, replacing any line it carries; -r and -x: appended to the prompt line; not with -rx
  --here          launch in this checkout (`--worktree active`) instead of a new worktree; no copy
  --then          the ralplan session's last step under -rx: launch the execute run the requirements' toss-then: line names; not for typing by hand
  Short flags bundle, as in -rx.
USAGE
  exit 2
}

die() { printf 'toss.sh: %s\n' "$1" >&2; exit "${2:-1}"; }

here=0 name='' branch='' issue='' base_ref='' flags='' doc='' model='' want_f=0 want_r=0 want_x=0 lead=0 in_wt='' then_doc='' value_opts=''
while [ $# -gt 0 ]; do
  case "$1" in
    --name)  [ $# -ge 2 ] || usage; name=$2; value_opts=${value_opts}n; shift 2 ;;
    --flags) [ $# -ge 2 ] || usage; flags=$2; value_opts=${value_opts}f; shift 2 ;;
    --in)    [ $# -ge 2 ] || usage; [ -n "$2" ] || die '--in needs the path of a worktree' 2; in_wt=$2; value_opts=${value_opts}i; shift 2 ;;
    --then)  [ $# -ge 2 ] || usage; [ -n "$2" ] || die '--then needs the path of the requirements document' 2; then_doc=$2; shift 2 ;;
    --model) [ $# -ge 2 ] || usage; model=$2; value_opts=${value_opts}m; shift 2 ;;
    --branch) [ $# -ge 2 ] || usage; [ -n "$2" ] || die '--branch needs a branch name' 2; branch=$2; value_opts=${value_opts}b; shift 2 ;;
    --issue) [ $# -ge 2 ] || usage; [ -n "$2" ] || die '--issue needs an issue number' 2; issue=$2; value_opts=${value_opts}u; shift 2 ;;
    --base)  [ $# -ge 2 ] || usage; [ -n "$2" ] || die '--base needs a ref' 2; base_ref=$2; value_opts=${value_opts}s; shift 2 ;;
    --here)  here=1; shift ;;
    --fsd)     want_f=1; shift ;;
    --ralplan) want_r=1; shift ;;
    --execute) want_x=1; shift ;;
    --lead)    lead=1; shift ;;
    -h|--help) usage ;;
    -[!-]*)
      rest=${1#-}; shift
      while [ -n "$rest" ]; do
        c=${rest%"${rest#?}"}; rest=${rest#?}
        case "$c" in
          f) want_f=1 ;;
          r) want_r=1 ;;
          x) want_x=1 ;;
          l) lead=1 ;;
          h) usage ;;
          *) die "unknown option -$c" 2 ;;
        esac
      done ;;
    -*) die "unknown option $1" 2 ;;
    *)  [ -z "$doc" ] || die 'one document only' 2; doc=$1; shift ;;
  esac
done
[ -n "$doc" ] || usage
[ -f "$doc" ] || die "no such file: $doc" 2

here_dir=$(cd "$(dirname "$0")" && pwd -P)
state_py=$here_dir/../../ralplan/scripts/state.py
# A failed routing-line write after the worktree exists says where it is left, since the caller would otherwise find an orphan with no word of it. The exit status is the writer's own, which --get callers test.
header_line() {
  python3 "$state_py" header-line "$@" && return 0
  status=$?
  [ "${created:-0}" -eq 0 ] || printf 'toss.sh: a routing-line write failed after the worktree %s was created; it is left there\n' "${wt_path:-}" >&2
  return "$status"
}

# MODEL[:EFFORT]: a model alias or id, then an effort, which Orca refuses without a model. Sets model_name and effort.
check_model() {
  model_name=${1%%:*}
  effort=''
  case "$1" in *:*) effort=${1#*:} ;; esac
  printf '%s\n' "$model_name" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9._-]*$' || die "bad model: $1 (expected MODEL or MODEL:EFFORT, such as opus:high)" 2
  case "$1" in *:*) printf '%s\n' "$effort" | grep -Eq '^[a-z]+$' || die "bad effort in $1 (expected low, medium, high, xhigh or max)" 2 ;; esac
}
# Whether a flags string names a planner or an executor anywhere, also inside a quoted stage override such as --execute '--executor codex' or as --executor=codex, which -l would contradict or repeat.
names_runner_flag() { case "$1" in *--planner*|*--executor*) return 0 ;; esac; return 1; }

case "$flags" in *'
'*) die 'flags must be one line' 2 ;; esac
# header-line reads these three as its own options and would write nothing.
case "$flags" in --get|-h|--help) die "the flags cannot be exactly $flags, which the routing-line writer reads as an option" 2 ;; esac

# kind is what the session runs: fsd, ralplan, execute, chain (ralplan now, execute through --then) or then (the execute of a chain). mode is what the report prints.
if [ -n "$then_doc" ]; then
  [ "$want_f$want_r$want_x$lead$here" = 00000 ] && [ -z "$value_opts" ] || die "--then takes its mode, -l and model from the toss-then: line of $then_doc and accepts no other option" 2
  [ -f "$then_doc" ] || die "no such file: $then_doc" 2
  kind=then mode=execute
else
  [ "$want_f" -eq 0 ] || [ "$want_r$want_x" = 00 ] || die '-f excludes -r and -x' 2
  if [ "$want_r" -eq 1 ] && [ "$want_x" -eq 1 ]; then kind=chain mode=ralplan,execute
  elif [ "$want_r" -eq 1 ]; then kind=ralplan mode=ralplan
  elif [ "$want_x" -eq 1 ]; then kind=execute mode=execute
  else kind=fsd mode=fsd
  fi
  if [ -n "$in_wt" ]; then
    [ "$kind" = execute ] && [ "$want_f" -eq 0 ] && [ "$here" -eq 0 ] && [ -z "$name" ] || die '--in goes with -x alone: not with -f, -r, -rx, --here or --name' 2
  fi
  # --branch, --issue and --base are options of the worktree this script creates, which --in and --here do not create.
  if [ -n "$branch$issue$base_ref" ]; then
    [ -z "$in_wt" ] && [ "$here" -eq 0 ] || die '--branch, --issue and --base go to the new worktree, so they are not taken with --in or --here' 2
  fi
  if [ "$kind" = chain ]; then
    [ -z "$flags" ] || die '--flags is not taken under -rx, since ralplan and execute do not take the same flags: run -r, then -x --in <worktree>' 2
    case "$model" in
      '') model_r=opus:medium model_x=sonnet:high ;;
      *,*) model_r=${model%%,*} model_x=${model#*,} ;;
      *) model_r=$model model_x=sonnet:high ;;
    esac
    case "$model_x" in *,*) die "--model takes at most two models under -rx: $model" 2 ;; esac
    check_model "$model_r"
    check_model "$model_x"
    session_model=$model_r
    report_model=$model_r,$model_x
  else
    case "$model" in *,*) die "--model takes one model outside -rx: $model" 2 ;; esac
    if [ -z "$model" ]; then
      case "$kind" in execute) model=sonnet:high ;; *) model=opus:medium ;; esac
    fi
    check_model "$model"
    session_model=$model
    report_model=$model
  fi
  if [ "$lead" -eq 1 ] && [ "$kind" != fsd ] && names_runner_flag "$flags"; then
    die "-l is --lead on the run and the flags name a --planner or --executor: write the long forms without -l" 2
  fi
fi

docdir=$(cd "$(dirname "$doc")" && pwd -P)
repo=$(git -C "$docdir" rev-parse --show-toplevel 2>/dev/null) || die "$doc is not inside a git repository" 2
abs=$docdir/$(basename "$doc")

case "$issue" in *[!0-9]*) die "bad issue number: $issue (digits only)" 2 ;; esac
if [ -n "$branch" ]; then
  # `--branch` also expands `@{-1}` to a branch name, which is not what was typed.
  [ "$(git -C "$repo" check-ref-format --branch "$branch" 2>/dev/null)" = "$branch" ] || die "bad branch name: $branch" 2
fi
if [ -n "$base_ref" ]; then
  case "$base_ref" in -*) die "bad base ref: $base_ref" 2 ;; esac
  base_commit=$(git -C "$repo" rev-parse --verify --quiet "$base_ref^{commit}" 2>/dev/null) || die "--base $base_ref does not resolve to a commit in $repo (nothing is fetched)" 2
  # A branch, tag or remote ref goes to Orca by name. Anything else (HEAD, HEAD~1, a hash, ORIG_HEAD) is a name that means a commit only in this checkout, so Orca gets the commit.
  # `HEAD` also has a full name, its branch's, which the ref as typed does not end with.
  base_full=$(git -C "$repo" rev-parse --symbolic-full-name "$base_ref" 2>/dev/null) || base_full=''
  case "$base_full" in
    refs/heads/*|refs/tags/*|refs/remotes/*) case "$base_full" in */"$base_ref") ;; *) base_ref=$base_commit ;; esac ;;
    *) base_ref=$base_commit ;;
  esac
fi

if [ -n "$in_wt" ]; then
  [ -d "$in_wt" ] || die "no such directory: $in_wt" 2
  in_phys=$(cd "$in_wt" && pwd -P)
  in_top=$(git -C "$in_phys" rev-parse --show-toplevel 2>/dev/null) || die "$in_wt is not inside a git repository" 2
  [ "$in_top" = "$in_phys" ] || die "$in_wt is not a git toplevel (it is inside $in_top)" 2
  case "$abs" in "$in_phys"/*) ;; *) die "the document $abs is not inside the worktree $in_phys" 2 ;; esac
  repo=$in_phys
fi
rel=${abs#"$repo"/}
case "$rel" in /*|*[!A-Za-z0-9._/-]*) die "the repository-relative path must be plain ASCII without spaces, since it goes into a one-line prompt: $rel" 2 ;; esac
# -rx --here chains in this very checkout, whose path goes into a one-line toss-then: line.
if [ "$kind" = chain ] && [ "$here" -eq 1 ]; then
  case "$repo" in *[[:space:]]*) die "the checkout path has whitespace, which a toss-then: line cannot carry: $repo" 2 ;; esac
fi

if [ "$kind" = then ]; then
  then_line=$(header_line "$then_doc" toss-then --get) || die "cannot read $then_doc" 2
  [ -n "$then_line" ] || die "$then_doc carries no toss-then: line: it was consumed, or its run was not tossed as a chain" 2
  set -f
  # shellcheck disable=SC2086
  set -- $then_line
  set +f
  then_wt=$1; shift
  then_x=0 then_model=''
  while [ $# -gt 0 ]; do
    case "$1" in
      -x) then_x=1; shift ;;
      -l) lead=1; shift ;;
      --model) [ $# -ge 2 ] || die "the toss-then: line of $then_doc is malformed: --model has no value" 2; then_model=$2; shift 2 ;;
      *) die "the toss-then: line of $then_doc is malformed: it takes only -x, -l and --model, not $1" 2 ;;
    esac
  done
  [ "$then_x" -eq 1 ] && [ -n "$then_model" ] || die "the toss-then: line of $then_doc is malformed: it needs -x and --model" 2
  check_model "$then_model"
  [ -d "$then_wt" ] || die "the toss-then: line of $then_doc names $then_wt, which is not a directory" 2
  [ "$(cd "$then_wt" && pwd -P)" = "$repo" ] || die "the toss-then: line of $then_doc names $then_wt, which is not the checkout of $abs ($repo)" 2
  session_model=$then_model
  report_model=$then_model
fi

if [ -z "$name" ]; then
  name=$(basename "$rel" .md | sed 's/^[0-9]\{6\}-//')
fi
printf '%s\n' "$name" | grep -Eq '^[A-Za-z0-9._-]+$' || die "bad worktree name: $name" 2

# What -f writes into the document's fsd-flags: line: the --flags value when one is given, else the line the document already carries, behind --lead under -l. Empty means the line is left as it is.
fsd_value=''
if [ "$kind" = fsd ] && { [ "$lead" -eq 1 ] || [ -n "$flags" ]; }; then
  if [ -n "$flags" ]; then fsd_base=$flags; else fsd_base=$(header_line "$abs" fsd-flags --get) || die "cannot read $abs" 2; fi
  if [ "$lead" -eq 1 ]; then
    ! names_runner_flag "$fsd_base" || die "-l is --lead on the run and the fsd flags name a --planner or --executor: write the long forms without -l" 2
    case " $fsd_base " in *' --lead '*) fsd_value=$fsd_base ;; *) fsd_value="--lead${fsd_base:+ $fsd_base}" ;; esac
  else
    fsd_value=$fsd_base
  fi
fi

# A plan goes to `-x` only once a ralplan run approved its current text: an aborted run, an open one and a text edited since approval are each refused here, before Orca is asked for anything. The runs are the ones `ocs state-dir runs/ralplan` finds from this shell, which is where the session that planned it ran ralplan; under `--in` and `--then` they are the named worktree's. A plan no ralplan run names passes, and `-f` runs its own review. There is no override: to execute such a plan, run ralplan to approval, record a mechanical edit with `amend`, or toss it with `-f`.
if [ "$kind" = execute ] || [ "$kind" = then ]; then
  if [ -n "$in_wt" ] || [ "$kind" = then ]; then
    run_root=$(KEIN_STATE_ROOT="$repo" sh "$here_dir/../../../libexec/ocs-state-dir" runs/ralplan) || die "cannot find the ralplan runs of $repo" 2
    python3 "$state_py" approved "$abs" --run-root "$run_root" || die "$rel is not an approved plan: run ralplan on it to approval, amend a mechanical edit, or toss it with --fsd" 2
  else
    python3 "$state_py" approved "$abs" || die "$rel is not an approved plan: run ralplan on it to approval, amend a mechanical edit, or toss it with --fsd" 2
  fi
fi
# shellcheck source=/dev/null
. "$here_dir/../../../libexec/lib/orca-preflight.sh"
orca_require toss || exit 1

# The launched session sees only the prompt, so what the run must know goes into the document as one `key: value` line above its first `## ` heading, written through `state.py header-line`, which leaves the plan's review hash where it was.
[ -z "$fsd_value" ] || header_line "$abs" fsd-flags "$fsd_value"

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

created=0
if [ "$here" -eq 1 ]; then
  target=active
  wt_path=$repo
elif [ -n "$in_wt" ] || [ "$kind" = then ]; then
  target=path:$repo
  wt_path=$repo
else
  # Orca records the lineage from --parent-worktree but starts the worktree from the repository's base unless --base-branch says otherwise, so the parent's branch is named as the base too, unless --base names another ref. A detached parent is named by its commit.
  base=$base_ref
  [ -n "$base" ] || base=$(git -C "$repo" branch --show-current)
  [ -n "$base" ] || base=$(git -C "$repo" rev-parse HEAD)
  set -- worktree create --name "$name" --parent-worktree "path:$repo" --base-branch "$base"
  [ -z "$branch" ] || set -- "$@" --branch "$branch"
  [ -z "$issue" ] || set -- "$@" --issue "$issue"
  created_json=$(cd "$repo" && orca "$@" --json) || die 'orca worktree create failed'
  wt_id=$(printf '%s' "$created_json" | json_field result.worktree.id) || die 'orca worktree create did not succeed'
  wt_path=$(printf '%s' "$created_json" | json_field result.worktree.path)
  [ -n "$wt_id" ] && [ -n "$wt_path" ] || die 'orca worktree create returned no id or path'
  created=1
  # The new worktree starts from this branch's last commit, so a document that is uncommitted here is missing from it.
  mkdir -p "$wt_path/$(dirname "$rel")" && cp "$abs" "$wt_path/$rel" || die "could not copy the document into $wt_path (the worktree is left there)"
  target=id:$wt_id
fi
# The document the session reads: the copy in a new worktree, the original otherwise.
sdoc=$wt_path/$rel

# Where the run reports back: this terminal's handle, which `orca orchestration send --to` reaches while this pane is bound to a Run (the SessionStart hook binds it); the chained execute reports to the handle the requirements carry, which is the original caller's. The line goes on the document the session reads, so the original stays as it was when there is a copy.
if [ "$kind" = then ]; then
  report=$(header_line "$then_doc" report-to --get) || die "cannot read $then_doc" 2
  if [ -n "$report" ]; then header_line "$sdoc" report-to "$report"; else header_line "$sdoc" report-to; report='none (the requirements carry no report-to line)'; fi
elif [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
  header_line "$sdoc" report-to "$ORCA_TERMINAL_HANDLE"
  report=$ORCA_TERMINAL_HANDLE
else
  # No handle to give, so a report-to: line the document already carries (the plan itself under --in and --here) is dropped rather than left to point the run at a stale one.
  header_line "$sdoc" report-to
  report='none (this shell is not an Orca terminal)'
fi

# The line that chains execute after ralplan names the checkout the session runs in, and goes only into a chain's own document: any other toss removes one it carries, so a stale line never reaches a run that was not tossed as a chain.
if [ "$kind" = chain ]; then
  wt_phys=$(cd "$wt_path" && pwd -P)
  case "$wt_phys" in *[[:space:]]*) die "the worktree path has whitespace, which a toss-then: line cannot carry: $wt_phys (the worktree is left there)" ;; esac
  then_value="$wt_phys -x"
  [ "$lead" -eq 0 ] || then_value="$then_value -l"
  header_line "$sdoc" toss-then "$then_value --model $model_x"
elif [ "$kind" != then ] && [ -n "$(header_line "$sdoc" toss-then --get)" ]; then
  header_line "$sdoc" toss-then
fi

# One short line: a long or multi-line prompt reaches the session as pasted text, the CLI then does not run the command, and neither fsd nor a user-only skill can be invoked by the model.
case "$kind" in
  fsd) prompt="/kein-legacy:fsd $rel" ;;
  ralplan|chain) prompt="/kein-legacy:ralplan $rel" ;;
  execute|then) prompt="/kein-legacy:execute $rel" ;;
esac
if [ "$kind" != fsd ]; then
  [ "$lead" -eq 0 ] || prompt="$prompt --lead"
  [ -z "$flags" ] || prompt="$prompt $flags"
fi

# A launch that fails after --then took its line leaves the line, and the message names the toss that does the same by hand.
launch_failed() {
  if [ "$kind" = then ]; then
    printf 'toss.sh: the toss-then: line of %s is left in place; to start the execute run by hand: /kein-legacy:toss %s -x --in %s%s --model %s\n' "$then_doc" "$abs" "$repo" "$([ "$lead" -eq 0 ] || printf ' -l')" "$session_model" >&2
  fi
  die "$1 (worktree: $wt_path)"
}

check_model "$session_model"

# What the launched session's own SessionStart hook reads to know it was tossed (`lib/layers.py` has the table), written in the checkout the session runs in and never in the caller's: a pending claim, only in a worktree this script created, since no owner session can be in one; and, once the launch hands back a handle, a marker named for it.
# A record that fails to write is one notice and nothing else: the toss goes ahead, and the session is simply not recognised.
toss_dir=$(KEIN_STATE_ROOT="$wt_path" sh "$here_dir/../../../libexec/ocs-state-dir" runs/toss 2>/dev/null) || toss_dir=''
toss_claim='' toss_seq=0 toss_warned=0
# The claim comes out on every way out. dash and zsh run an EXIT trap only for a plain `exit`, so a signal is turned into one.
trap '[ -z "$toss_claim" ] || rm -f "$toss_claim" 2>/dev/null || :' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
toss_warn() {
  [ "$toss_warned" -eq 0 ] || return 0
  toss_warned=1
  printf 'toss.sh: %s\n' "$1" >&2
}
# Publishes one whole record: a temp file in the same directory, then a hard link, which fails when the name exists. 0 written, 1 already there, 2 failed.
toss_write() {
  _tw_tmp=$toss_dir/.tmp-$$-$toss_seq
  toss_seq=$((toss_seq + 1))
  if ! { mkdir -p "$toss_dir" && printf '%s\n' "$2" > "$_tw_tmp"; } 2>/dev/null; then
    rm -f "$_tw_tmp"
    return 2
  fi
  # `ln` into an existing directory, or a link to one, links inside it and succeeds, so a name that is taken is looked for first; the `ln` failing is what settles a race for a regular file.
  if [ -e "$toss_dir/$1" ] || [ -h "$toss_dir/$1" ]; then _tw_rc=1
  elif ln "$_tw_tmp" "$toss_dir/$1" 2>/dev/null; then _tw_rc=0
  elif [ -e "$toss_dir/$1" ]; then _tw_rc=1
  else _tw_rc=2
  fi
  rm -f "$_tw_tmp"
  return "$_tw_rc"
}
if [ -z "$toss_dir" ]; then
  toss_warn "cannot find the records directory of $wt_path; the launched session will not be recognised as tossed"
elif [ "$created" -eq 1 ]; then
  toss_name=pending-$$-$(date +%s)
  # Named before it is written, so a signal between the publishing and the next line still finds it for the trap; removing a name that was never written is harmless.
  toss_claim=$toss_dir/$toss_name
  if toss_write "$toss_name" "{\"at\": $(date +%s)}"; then
    :
  else
    toss_claim=''
    toss_warn "could not write the pending claim in $toss_dir; the launched session falls back to its handle marker"
  fi
fi

set -- agent launch --agent claude --surface terminal --worktree "$target" --model "$model_name" --prompt "$prompt" --json
[ -z "$effort" ] || set -- "$@" --effort "$effort"
launched=$(cd "$wt_path" && orca "$@") || launch_failed 'orca agent launch failed'
handle=$(printf '%s' "$launched" | json_field result.outcome.handle) || launch_failed 'orca agent launch did not succeed'
# Older Orca nested the same record under `launch`.
[ -n "$handle" ] || handle=$(printf '%s' "$launched" | json_field result.launch.outcome.handle)

# The marker goes in before the claim comes out, in every mode and before any later step that can fail, so a hook that finds the claim gone finds the marker. One that a hook already wrote stays as it is.
case $handle in
  ''|*[!A-Za-z0-9_-]*|pending-*|session-*) ;;
  *)
    if [ -n "$toss_dir" ]; then
      toss_write "$handle" "{\"at\": $(date +%s), \"session\": \"\"}" || [ $? -eq 1 ] || toss_warn "could not write the handle marker in $toss_dir; the launched session may not be recognised as tossed"
    fi ;;
esac
[ -z "$toss_claim" ] || rm -f "$toss_claim" 2>/dev/null || :
toss_claim=''

# Read after the marker is in: the launched session's hook may already be looking for it.
prompt_outcome=$(printf '%s' "$launched" | json_field result.prompt.outcome)

# The launch took, so the chain's line is spent. It is read again first: when it is already gone, another --then on this document got there, and this launch is named rather than hidden.
if [ "$kind" = then ]; then
  [ -n "$(header_line "$then_doc" toss-then --get)" ] || die "the toss-then: line of $then_doc was gone after the launch: another --then took it, and this one started $handle in $wt_path too" 2
  header_line "$then_doc" toss-then
fi

# `orca worktree create` opens a blank shell tab that nothing uses once the agent has its own. Orca titles it `Terminal <n>` or the worktree's name (both seen), so close only a tab with one of those titles: a tab with another title may be a setup hook still running (an install), and the agent's own tab is never touched. Best effort, so a failure here never fails the toss.
if [ "$created" -eq 1 ] && [ -n "$handle" ]; then
  blanks=$(orca terminal list --worktree "path:$wt_path" --json 2>/dev/null | python3 -c 'import json, re, sys
try:
    rows = json.load(sys.stdin)["result"]["terminals"]
except Exception:
    rows = []
for row in rows:
    if row.get("handle") != sys.argv[1] and not row.get("agentIdentity") and (re.fullmatch(r"Terminal \d+", row.get("title") or "") or row.get("title") == sys.argv[2]):
        print(row["handle"])' "$handle" "$(basename "$wt_path")") || blanks=
  for blank in $blanks; do
    orca terminal close --terminal "$blank" --tab >/dev/null 2>&1 || :
  done
fi

printf 'mode: %s\n' "$mode"
printf 'model: %s\n' "$report_model"
printf 'worktree: %s\n' "$wt_path"
printf 'handle: %s\n' "$handle"
printf 'prompt: %s\n' "$prompt_outcome"
printf 'document: %s\n' "$rel"
printf 'report-to: %s\n' "$report"
