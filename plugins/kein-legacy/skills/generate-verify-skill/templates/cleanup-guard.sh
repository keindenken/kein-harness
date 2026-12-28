#!/bin/sh
#: Guard a Cleanup script: stop only recorded pids, delete only inside a marked run directory, never touch evidence.
#
# usage: cleanup-guard.sh new APP
#        cleanup-guard.sh check RUNDIR EVIDENCE
#        cleanup-guard.sh rm RUNDIR EVIDENCE PATH...
#        cleanup-guard.sh stop PIDFILE
#
# new     makes a throwaway run directory under ${TMPDIR:-/tmp}, writes the sentinel RUNDIR/.verify-run into it and prints its path. Only a directory with that sentinel can be cleaned up.
# check   exit 0 if it is safe to clean up. Exit 4 if a sidefx marker in RUNDIR has no matching sidefx-after file (run `sidefx.sh after` first; if the drive never started there is no marker and nothing to run). Exit 5 if EVIDENCE is RUNDIR or lies inside it. Exit 7 if RUNDIR has no sentinel or is a place that must never be removed: /, $HOME, $TMPDIR, the repository top level, or a directory that contains the current directory.
# rm      runs check, then removes each PATH, which must be RUNDIR or lie inside it and must not contain or lie inside EVIDENCE. Anything else is refused (exit 6) and nothing is removed. EVIDENCE may not exist yet; its nearest existing parent decides.
# stop    sends TERM to each pid listed in PIDFILE (one per line, pids 0 and 1 and this shell are skipped), waits up to 5 seconds, then KILL to the ones still alive, and prints `killed: <pid>` for each of those. A pid that needed KILL may have left lock files, so those leftovers do not count as an app defect. It never looks a process up by name or pattern.
set -eu

die() { printf 'cleanup-guard.sh: %s\n' "$1" >&2; exit "${2:-2}"; }
usage() { sed -n '3,7p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 64; }

# Resolved absolute path. The path may not exist: the nearest existing parent is resolved and the rest is appended.
canon() {
  p=$1
  case $p in /*) ;; *) p=$PWD/$p ;; esac
  case "/$p/" in */../*) return 1 ;; esac
  tail=''
  while [ ! -e "$p" ] && [ "$p" != / ]; do tail=/$(basename "$p")$tail; p=$(dirname "$p"); done
  if [ -d "$p" ]; then r=$(cd "$p" && pwd -P)
  else r=$(cd "$(dirname "$p")" && pwd -P)/$(basename "$p"); fi
  [ "$r" = / ] && r=''
  printf '%s%s\n' "$r" "$tail" | sed 's|^$|/|'
}

inside() { [ "$2" = / ] && return 0; case $1 in "$2"|"$2"/*) return 0 ;; esac; return 1; }

check() {
  rundir=$1; evidence=$2
  [ -d "$rundir" ] || die "RUNDIR is not a directory: $rundir"
  rd=$(canon "$rundir") || die "cannot resolve RUNDIR"
  [ -f "$rd/.verify-run" ] || die "RUNDIR has no .verify-run sentinel: only a directory made by 'cleanup-guard.sh new' can be cleaned up" 7
  pw=$(canon "$PWD")
  for bad in / "$(canon "${HOME:-/nonexistent-home}" 2>/dev/null || true)" "$(canon "${TMPDIR:-/tmp}" 2>/dev/null || true)" "$(git rev-parse --show-toplevel 2>/dev/null | while IFS= read -r t; do canon "$t"; done)"; do
    [ -n "$bad" ] || continue
    [ "$rd" != "$bad" ] || die "refused: RUNDIR is $bad, which must never be removed" 7
  done
  ! inside "$pw" "$rd" || die "refused: RUNDIR contains the current directory" 7
  ev=$(canon "$evidence") || die "cannot resolve EVIDENCE: $evidence"
  if inside "$ev" "$rd"; then die "EVIDENCE is inside RUNDIR: cleaning RUNDIR would delete evidence" 5; fi
  while IFS= read -r m; do
    [ -n "$m" ] || continue
    b=$(basename "$m" .marker); b=${b#sidefx-}
    [ -f "$rundir/sidefx-after-$b.txt" ] || die "marker $b has no sidefx-after-$b.txt: run sidefx.sh after before Cleanup" 4
  done <<EOT
$(find "$rundir" -maxdepth 1 -name 'sidefx-*.marker' -print)
EOT
}

[ $# -ge 1 ] || usage
cmd=$1; shift
case $cmd in
  new)
    [ $# -eq 1 ] || usage
    case $1 in ''|*[!A-Za-z0-9._-]*) die "bad APP: $1" ;; esac
    t=${TMPDIR:-/tmp}; t=${t%/}
    d=$(mktemp -d "$t/verify-$1.XXXXXX")
    : > "$d/.verify-run"
    printf '%s\n' "$d"
    ;;
  check)
    [ $# -eq 2 ] || usage
    check "$1" "$2"
    ;;
  rm)
    [ $# -ge 3 ] || usage
    rundir=$1; evidence=$2; shift 2
    check "$rundir" "$evidence"
    rd=$(canon "$rundir"); ev=$(canon "$evidence")
    for t in "$@"; do
      tc=$(canon "$t") || die "refused: cannot resolve $t" 6
      inside "$tc" "$rd" || die "refused: $t is outside RUNDIR" 6
      if inside "$ev" "$tc" || inside "$tc" "$ev"; then die "refused: $t contains or lies inside EVIDENCE" 6; fi
    done
    for t in "$@"; do rm -rf -- "$t"; done
    ;;
  stop)
    [ $# -eq 1 ] || usage
    [ -f "$1" ] || die "no pid file: $1" 3
    pidfile=$1
    # Read line by line: zsh does not split an unquoted variable into words.
    each() { while IFS= read -r p; do case $p in ''|*[!0-9]*|0|1|"$$") continue ;; esac; "$@" "$p"; done < "$pidfile"; }
    term() { kill -TERM "$1" 2>/dev/null || true; }
    kill9() { if kill -0 "$1" 2>/dev/null; then kill -KILL "$1" 2>/dev/null || true; printf 'killed: %s\n' "$1"; fi; }
    any_alive() { while IFS= read -r p; do case $p in ''|*[!0-9]*|0|1|"$$") continue ;; esac; kill -0 "$p" 2>/dev/null && return 0; done < "$pidfile"; return 1; }
    each term
    i=0
    while [ $i -lt 5 ] && any_alive; do sleep 1; i=$((i+1)); done
    each kill9
    ;;
  *) usage ;;
esac
