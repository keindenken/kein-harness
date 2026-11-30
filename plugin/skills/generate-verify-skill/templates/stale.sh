#!/bin/sh
#: Record the files under some roots when a proving run starts, and later list what changed, appeared or disappeared since.
#
# usage: stale.sh --mark [--exclude DIR]... RUN_START [PATH...]
#        stale.sh RUN_START
#
# --mark   touches RUN_START and writes RUN_START.files, the sorted list of files under each PATH. Run it once, right after the evidence directory is made and before Launch, from the repository top level. PATH defaults to the repository top level (the current directory when there is no repository). Add the verify skill's own directory (.claude/skills/verify-<app>) as a PATH: it lives under .claude, which is not walked inside another PATH.
#          --exclude leaves DIR (and everything under it) out of the list. Use it when the evidence directory is not under .agents or .claude, so the screenshots the run writes do not count as new files.
# (check)  reads the roots from RUN_START.files, lists the files again and prints, one per line, every file that is newer than RUN_START (edited), `new: <path>` for a path that was not in the list, and `deleted: <path>` for a path that was in it and is gone. Run it from the same directory as --mark.
# Exit codes: 0 nothing differs, 1 something differs (printed), 2 bad input or no manifest (a proof made without --mark cannot be checked), 64 wrong usage.
#
# What is not walked: the top-level .git, .agents, .claude, node_modules, dist, build, target, .venv, .cache and .next of each PATH (a directory with one of those names deeper in the tree is walked), and, at any depth, any __pycache__ directory and any *.pyc file, because a Python app writes bytecode while it runs. Symbolic links are followed, so an edit made through a linked module is seen.
# What it cannot see: a file restored with an old modification time and the same name (its content may differ), dependency reinstalls under a directory that is not walked, and changes of runtime or environment. Use it for a tree without commits. In a repository with commits it is used only on the verify skill's own directory, which a gitignored .claude hides from the repository status; the rest is compared by content (see maintain.md).
set -eu

usage() { sed -n '3,6p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 64; }
die() { printf 'stale.sh: %s\n' "$1" >&2; exit "${2:-2}"; }

# Drops lines under any directory listed in the file $exc (one per line, compared without a leading ./).
filt() {
  if [ -s "$exc" ]; then
    awk -v exfile="$exc" 'BEGIN { while ((getline l < exfile) > 0) { sub(/^\.\//, "", l); sub(/\/$/, "", l); ex[++n] = l } }
      { p = $0; sub(/^\.\//, "", p); for (i = 1; i <= n; i++) if (p == ex[i] || index(p, ex[i] "/") == 1) next; print }'
  else cat; fi
}

# Sorted list of regular files under the roots given as arguments.
list() {
  for p in "$@"; do
    p=${p%/}; [ -n "$p" ] || p=/
    find -L "$p" \( -path "$p/.git" -o -path "$p/.agents" -o -path "$p/.claude" -o -path "$p/node_modules" -o -path "$p/dist" -o -path "$p/build" -o -path "$p/target" -o -path "$p/.venv" -o -path "$p/.cache" -o -path "$p/.next" -o -name __pycache__ \) -prune -o -type f ! -name '*.pyc' -print 2>/dev/null || true
  done | filt | LC_ALL=C sort
}

[ $# -ge 1 ] || usage
mode=check
exc=$(mktemp "${TMPDIR:-/tmp}/stale.exc.XXXXXX")
trap 'rm -f "$exc"' EXIT
if [ "$1" = --mark ]; then
  mode=mark; shift
  while [ "${1:-}" = --exclude ]; do [ $# -ge 2 ] || usage; printf '%s\n' "$2" >> "$exc"; shift 2; done
fi
[ $# -ge 1 ] || usage
ref=$1; shift

if [ "$mode" = mark ]; then
  if [ $# -eq 0 ]; then
    top=$(git rev-parse --show-toplevel 2>/dev/null || true)
    set -- "${top:-.}"
  fi
  for p in "$@"; do [ -d "$p" ] || die "no such directory: $p"; done
  touch "$ref"
  { for p in "$@"; do printf '# root: %s\n' "${p%/}"; done; while IFS= read -r e; do printf '# exclude: %s\n' "$e"; done < "$exc"; list "$@"; } > "$ref.files"
  printf 'marked %s: %s files\n' "$ref" "$(grep -vc '^# ' "$ref.files")"
  exit 0
fi

[ $# -eq 0 ] || usage
[ -f "$ref" ] || die "run-start file missing: $ref"
[ -f "$ref.files" ] || die "no manifest $ref.files: this proof was made without --mark, so it cannot be checked"
# The roots are recorded in the manifest; read them line by line (zsh does not split an unquoted variable).
roots=$(mktemp "${TMPDIR:-/tmp}/stale.XXXXXX"); old=$roots.old; cur=$roots.cur
trap 'rm -f "$exc" "$roots" "$old" "$cur"' EXIT
sed -n 's/^# root: //p' "$ref.files" > "$roots"
sed -n 's/^# exclude: //p' "$ref.files" > "$exc"
grep -v '^# root: \|^# exclude: ' "$ref.files" > "$old" || true
n=0
while IFS= read -r r; do
  [ -d "$r" ] || die "recorded root is gone: $r (run from the directory where --mark ran)" 1
  n=$((n+1))
done < "$roots"
[ "$n" -gt 0 ] || die "manifest has no roots"
# Expand the roots into positional parameters without word splitting.
set --
while IFS= read -r r; do set -- "$@" "$r"; done < "$roots"
list "$@" > "$cur"

found=0
edited=$(for p in "$@"; do
  p=${p%/}; [ -n "$p" ] || p=/
  find -L "$p" \( -path "$p/.git" -o -path "$p/.agents" -o -path "$p/.claude" -o -path "$p/node_modules" -o -path "$p/dist" -o -path "$p/build" -o -path "$p/target" -o -path "$p/.venv" -o -path "$p/.cache" -o -path "$p/.next" -o -name __pycache__ \) -prune -o -type f ! -name '*.pyc' -newer "$ref" -print 2>/dev/null || true
done | filt | LC_ALL=C sort -u)
[ -z "$edited" ] || { printf '%s\n' "$edited"; found=1; }
added=$(LC_ALL=C comm -13 "$old" "$cur")
[ -z "$added" ] || { printf '%s\n' "$added" | sed 's/^/new: /'; found=1; }
gone=$(LC_ALL=C comm -23 "$old" "$cur")
[ -z "$gone" ] || { printf '%s\n' "$gone" | sed 's/^/deleted: /'; found=1; }
exit $found
