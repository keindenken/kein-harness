#!/bin/sh
#: Mark a start time before Launch, then list what appeared or changed outside the app's own directories.
#
# usage: sidefx.sh mark RUNDIR [NAME]
#        sidefx.sh after RUNDIR [-m NAME] LOCATION...
#
# RUNDIR is this run's throwaway directory. `mark` touches RUNDIR/sidefx-NAME.marker (NAME defaults to run) and prints its path. Run it once, right before Launch, so lock files, pid files and caches written at start are caught. A second mark with another NAME attributes changes to one feature.
# `after` runs `find -H LOCATION -maxdepth 2 -newer MARKER` for each LOCATION, leaves out RUNDIR itself and the files directly inside it (keep state and pid files there and put the instance's TMPDIR in a subdirectory such as RUNDIR/tmp, which is reported), prints the result and also writes it to RUNDIR/sidefx-after-NAME.txt. Run it after the drive and before Cleanup. Pass every location the source writes outside the app's data directory, the harness shell's $TMPDIR (or /tmp), and the instance's own TMPDIR if Launch redirected it.
#
# -H makes find follow a LOCATION that is itself a symlink; without it /tmp on macOS (a link to private/tmp) lists nothing. What this cannot see: deleted files, and files written with their old mtime kept (their parent directory still shows). A LOCATION equal to $HOME is refused: name the subpath the app writes.
# Exit codes: 0 done, 2 bad input, 3 no marker (nothing to compare against).
set -eu

die() { printf 'sidefx.sh: %s\n' "$1" >&2; exit "${2:-2}"; }
usage() { sed -n '3,5p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 64; }

# Resolved absolute path; the last component need not exist.
canon() {
  p=$1
  case $p in /*) ;; *) p=$PWD/$p ;; esac
  if [ -d "$p" ]; then (cd "$p" && pwd -P)
  else d=$(dirname "$p"); [ -d "$d" ] || return 1; printf '%s/%s\n' "$(cd "$d" && pwd -P)" "$(basename "$p")"; fi
}

name_ok() { case $1 in ''|*[!A-Za-z0-9._-]*) die "bad NAME: $1" ;; esac; }

[ $# -ge 1 ] || usage
cmd=$1; shift

case $cmd in
  mark)
    [ $# -ge 1 ] && [ $# -le 2 ] || usage
    rundir=$1; name=${2:-run}; name_ok "$name"
    [ -d "$rundir" ] || die "RUNDIR is not a directory: $rundir"
    m="$rundir/sidefx-$name.marker"
    touch "$m"
    printf '%s\n' "$m"
    ;;
  after)
    [ $# -ge 2 ] || usage
    rundir=$1; shift
    name=run
    if [ "${1:-}" = -m ]; then [ $# -ge 3 ] || usage; name=$2; shift 2; fi
    name_ok "$name"
    m="$rundir/sidefx-$name.marker"
    [ -f "$m" ] || die "no marker $m: run mark before Launch; the check is skipped" 3
    rd=$(canon "$rundir") || die "cannot resolve RUNDIR"
    home=$(canon "${HOME:-/nonexistent}" 2>/dev/null || true)
    out="$rundir/sidefx-after-$name.txt"
    : > "$out"
    for loc in "$@"; do
      lc=$(canon "$loc" 2>/dev/null || true)
      if [ -n "$home" ] && [ "$lc" = "$home" ]; then die "LOCATION is the home directory root; name the subpath the app writes"; fi
      printf '== %s\n' "$loc" >> "$out"
      if [ ! -d "$loc" ]; then printf '(absent)\n' >> "$out"; continue; fi
      n=0
      while IFS= read -r p; do
        [ -n "$p" ] && [ "$p" != "$loc" ] || continue
        full=$(canon "$p" 2>/dev/null || printf '%s' "$p")
        # The harness's own files are RUNDIR itself and the files directly in it (markers, after lists, state and pid files). Everything deeper, such as an instance TMPDIR at RUNDIR/tmp, is the app's and is reported.
        case $full in "$rd") continue ;; esac
        [ "$(dirname "$full")" != "$rd" ] || continue
        printf '%s\n' "$p" >> "$out"; n=$((n+1))
      done <<EOT
$(find -H "$loc" -maxdepth 2 -newer "$m" -print 2>/dev/null || true)
EOT
      [ "$n" -gt 0 ] || printf '(none)\n' >> "$out"
    done
    cat "$out"
    ;;
  *) usage ;;
esac
