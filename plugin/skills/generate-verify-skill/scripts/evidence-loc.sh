#!/bin/sh
#: Decide whether an evidence directory is safe to use: git state, ignore check, optional .gitignore line.
#
# usage: evidence-loc.sh CANDIDATE [--add-ignore]
#
# CANDIDATE is a path relative to the current directory, where the evidence directory will be. Without --add-ignore nothing is written. With it, a candidate that git does not ignore gets one line appended to the repository's top-level .gitignore, and the check is run again. If the second check does not pass, the line is removed again. Nothing is committed.
#
# Output: key=value lines (git, candidate, ignored, added, verdict, reason). Exit codes: 0 verdict=ok, 2 verdict=stop (the reason says why and the caller reports it and stops), 64 wrong usage.
set -eu

usage() { printf 'usage: evidence-loc.sh CANDIDATE [--add-ignore]\n' >&2; exit 64; }

cand=''; add=no
for a in "$@"; do
  case $a in
    --add-ignore) add=yes ;;
    -*) usage ;;
    *) [ -z "$cand" ] || usage; cand=$a ;;
  esac
done
[ -n "$cand" ] || usage
cand=${cand%/}

git_state=none; ignored=n/a; added=no

emit() {
  printf 'git=%s\ncandidate=%s\nignored=%s\nadded=%s\nverdict=%s\nreason=%s\n' "$git_state" "$cand" "$ignored" "$added" "$1" "$2"
  [ "$1" = ok ] && exit 0
  exit 2
}

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git rev-parse --verify -q HEAD >/dev/null 2>&1; then git_state=repo; else git_state=no-commit; fi
fi

case "/$cand/" in
  */../*) emit stop "the path contains .. ; give a path without it" ;;
esac

# Build output and dependency directories are removed by a rebuild or an install, so evidence must not live under them.
# The .agents/ namespace is this harness's own, so an app that happens to be called build or dist there is not a build directory.
# Both checks look at the path relative to the repository top level, so a checkout that itself sits under a directory called build is not refused.
rel=$cand
if [ "$git_state" != none ]; then
  top_=$(git rev-parse --show-toplevel)
  case $cand in
    /*) case $cand in "$top_"/*) rel=${cand#"$top_"/} ;; esac ;;
    *) rel=$(git rev-parse --show-prefix)${cand#./} ;;
  esac
fi
case $rel in
  .agents/*) ;;
  *)
    case "/$rel/" in
      */node_modules/*|*/dist/*|*/build/*|*/target/*|*/.venv/*|*/venv/*|*/__pycache__/*|*/.cache/*|*/.next/*|*/.gradle/*|*/.tox/*)
        emit stop "the path is under a build or dependency directory that a rebuild can delete" ;;
    esac ;;
esac

if [ "$git_state" = none ]; then
  emit ok "not a git repository: no ignore check was made and no .gitignore was written; after a later git init the evidence directory shows as untracked"
fi

check() { rc=0; git check-ignore -q "$cand/x" 2>/dev/null || rc=$?; return $rc; }

rc=0; check || rc=$?
case $rc in
  0) ignored=yes; emit ok "git ignores the candidate" ;;
  1) ignored=no ;;
  *) ignored=unknown; emit stop "git check-ignore exited $rc: the candidate is outside the repository or could not be checked; this is not 'not ignored', so .gitignore was not touched" ;;
esac

[ "$add" = yes ] || emit stop "git does not ignore the candidate; rerun with --add-ignore to add one line to .gitignore, or choose another path"
case $cand in /*) emit stop "an absolute candidate cannot be turned into a .gitignore line; give a path relative to the repository" ;; esac

top=$(git rev-parse --show-toplevel)
prefix=$(git rev-parse --show-prefix)
gi="$top/.gitignore"
bak=''
if [ -e "$gi" ]; then
  bak=$(mktemp "${TMPDIR:-/tmp}/evidence-loc.XXXXXX")
  cp "$gi" "$bak"
  if [ -s "$gi" ] && [ "$(tail -c1 "$gi" | wc -l | tr -d ' ')" = 0 ]; then printf '\n' >> "$gi"; fi
fi
# A path with glob characters would otherwise match more than itself.
line=$(printf '/%s%s/' "$prefix" "$cand" | sed 's/[][*?\\]/\\&/g')
printf '%s\n' "$line" >> "$gi"

rc=0; check || rc=$?
if [ "$rc" = 0 ]; then
  [ -z "$bak" ] || rm -f "$bak"
  ignored=yes; added=yes
  emit ok "added the line $line to the top-level .gitignore and git now ignores the candidate; report the added line"
fi
if [ -n "$bak" ]; then cp "$bak" "$gi"; rm -f "$bak"; else rm -f "$gi"; fi
emit stop "after adding the line git still does not ignore the candidate (check exit $rc); the line was removed again"
