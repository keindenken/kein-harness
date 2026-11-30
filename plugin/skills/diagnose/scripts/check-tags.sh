#!/bin/sh
#: Check that no instrumentation tag listed in a tags file is left in the tree.
#
# TAGS holds the exact tag strings the diagnosis inserted, one per line (for example `[DEBUG-a7f3]`). Only those strings are searched for, so this skill's own text and `[DEBUG-` strings that were already there do not match. The tags file itself is excluded so it does not match itself, and so is its folder when that is under `.agents/kein/`; a tags file left anywhere else hides only its own lines.
#
# Inside a git work tree it runs from the repository root and covers tracked and untracked files. Outside one it runs from ROOT (default: the current folder) and skips .git, .agents and node_modules.
#
# Exit codes: 0 clean (the search found nothing), 1 a tag is left behind (the matches are printed), 2 bad tags file or a search error.
[ -z "${ZSH_VERSION:-}" ] || emulate -R sh
set -eu

[ $# -ge 1 ] && [ $# -le 2 ] || { printf 'usage: check-tags.sh TAGS [ROOT]\n' >&2; exit 2; }
tags=$1
[ -f "$tags" ] || { printf 'check-tags.sh: no tags file at %s\n' "$tags" >&2; exit 2; }
[ -s "$tags" ] || { printf 'check-tags.sh: %s is empty; an empty pattern list matches differently on each platform\n' "$tags" >&2; exit 2; }
if grep -Eq '^[[:space:]]*$' "$tags"; then
  printf 'check-tags.sh: %s has a blank line; a blank pattern matches every line\n' "$tags" >&2
  exit 2
fi
if grep -Eq '^[[:space:]]|[[:space:]]$' "$tags"; then
  printf 'check-tags.sh: %s has a line with leading or trailing whitespace; the tag would not be found as written\n' "$tags" >&2
  exit 2
fi
tagdir=$(cd "$(dirname "$tags")" && pwd -P) || exit 2
tags=$tagdir/$(basename "$tags")

rc=0
if top=$(git rev-parse --show-toplevel 2>/dev/null); then
  cd "$top" || exit 2
  set -- --untracked -nF -f "$tags" -- . ':(exclude).agents/kein/runs'
  case $tagdir in
    "$top"/.agents/kein/*) set -- "$@" ":(exclude)${tagdir#"$top"/}" ;;
    "$top"/*) set -- "$@" ":(exclude)${tags#"$top"/}" ;;
  esac
  git grep "$@" || rc=$?
else
  cd "${2:-.}" || exit 2
  root=$(pwd -P)
  out=$(grep -rnF --exclude-dir=.git --exclude-dir=.agents --exclude-dir=node_modules -f "$tags" .) || rc=$?
  if [ "$rc" = 0 ]; then
    case $tags in
      "$root"/*) out=$(printf '%s\n' "$out" | grep -vF "./${tags#"$root"/}:") || true ;;
    esac
    if [ -z "$out" ]; then rc=1; else printf '%s\n' "$out"; fi
  fi
fi
case $rc in
  0) exit 1 ;;
  1) printf 'check-tags.sh: clean\n'; exit 0 ;;
  *) printf 'check-tags.sh: search failed with exit %s\n' "$rc" >&2; exit 2 ;;
esac
