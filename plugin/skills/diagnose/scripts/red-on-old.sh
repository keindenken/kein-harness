#!/bin/sh
#: Run a regression test against the pre-fix code: revert the fix as a patch, run the test, re-apply, run it again, and check the tree came back identical.
#
# The fix is every tracked change from BASE outside the regression test paths, the state folder and `.agents/kein/`. Its `git diff --stat` is printed before anything is reverted. New untracked files outside those paths are moved aside while the fix is reverted and the list is printed; ignored files are left alone. Nothing here uses `git stash` or any git command that changes repository state; the fix is reversed and re-applied with `patch`.
#
# Limits: a fix that deletes or renames a tracked file, or changes a binary file, is refused, because `patch` cannot reverse it from a git diff (a deletion was tested on macOS `patch`; GNU `patch` was not tested). For such a fix keep a copy of the old files instead.
#
# Crash safety: a marker file in DIR exists from before the first revert until the tree is back. If the run is killed in between, the next run refuses to start and prints the recovery steps, because fix.patch and aside/ are then the only copies of the fix.
#
# Exit codes: 0 the test failed on the old code, passed on the fixed code and the tree is identical to before, 1 any of those did not hold or the tree could not be restored, 2 bad input or an unfinished earlier run.
# zsh does not split unquoted variables unless told to.
[ -z "${ZSH_VERSION:-}" ] || emulate -R sh
set -eu
set -f

usage() {
  cat >&2 <<'USAGE'
usage: red-on-old.sh DIR BASE -t TESTPATH [-t TESTPATH ...] -- CMD [ARG ...]

  DIR       the diagnosis folder (it holds fix.patch, aside/ and the marker); a relative DIR resolves from the repository root; it may be inside the repository
  BASE      the commit the fix is measured from: HEAD, or the commit before the fix if it is already committed
  -t PATH   a regression test file or folder that exists; a relative path is read from the repository root, an absolute path must be inside it. It is excluded from the patch and never moved aside. At least one.
  CMD       the test command; it runs from the repository root, once on the old code and once on the fixed code

  RED_ON_OLD_CLEAN  optional shell command run before each test run, for build caches other than __pycache__
USAGE
  exit 2
}

NL=$(printf '\n_'); NL=${NL%_}
die() { printf 'red-on-old.sh: %s\n' "$1" >&2; exit "${2:-2}"; }

[ $# -ge 2 ] || usage
DIR=$1; BASE=$2; shift 2
RAWTESTS=
while [ $# -gt 0 ]; do
  case $1 in
    -t) [ $# -ge 2 ] || usage; RAWTESTS="$RAWTESTS$NL$2"; shift 2 ;;
    --) shift; break ;;
    *) usage ;;
  esac
done
[ -n "$RAWTESTS" ] || usage
[ $# -ge 1 ] || usage

TOP=$(git rev-parse --show-toplevel 2>/dev/null) || die 'not inside a git work tree'
cd "$TOP"
git rev-parse --verify --quiet "$BASE^{commit}" >/dev/null || die "BASE does not resolve to a commit: $BASE"

# Test paths: strip ./, doubled / and trailing /, resolve `..`, make absolute paths inside the repository relative, and require that each exists.
TESTS=
OLDIFS=$IFS; IFS=$NL
for t in $RAWTESTS; do
  [ -n "$t" ] || continue
  case $t in "$TOP"/*) t=${t#"$TOP"/} ;; /*) die "-t path is outside the repository: $t" ;; esac
  while :; do
    case $t in ./*) t=${t#./} ;; */) t=${t%/} ;; */.) t=${t%/.} ;; *//*) t=${t%%//*}/${t#*//} ;; */./*) t=${t%%/./*}/${t#*/./} ;; *) break ;; esac
  done
  [ -n "$t" ] && [ "$t" != . ] || die '-t path is empty or the repository root'
  [ -e "$t" ] || die "-t path does not exist (relative to $TOP): $t"
  # Resolve any `..` and symlinked folders so the path has the same spelling as the untracked-file list.
  if [ -d "$t" ]; then abs=$(cd "$t" && pwd -P); else abs=$(cd "$(dirname "$t")" && pwd -P)/$(basename "$t"); fi
  case $abs in "$TOP"/*) t=${abs#"$TOP"/} ;; *) die "-t path resolves outside the repository: $t" ;; esac
  TESTS="$TESTS$NL$t"
done
IFS=$OLDIFS

mkdir -p "$DIR"
DIR=$(cd "$DIR" && pwd -P)
DIRREL=
case $DIR in "$TOP"/*) DIRREL=${DIR#"$TOP"/} ;; esac
PATCH="$DIR/fix.patch"
ASIDE="$DIR/aside"
LIST="$DIR/aside.list"
MARK="$DIR/IN-PROGRESS"

if [ -e "$MARK" ] || [ -n "$(find "$ASIDE" ! -type d 2>/dev/null | head -n 1)" ]; then
  cat >&2 <<RECOVER
red-on-old.sh: an earlier run in $DIR did not finish. fix.patch and aside/ may be the only copies of the fix, so nothing was changed.
Recover, then delete $MARK:
  1. git diff --stat $BASE shows whether the fix is still reverted or only partly applied. Remove any *.rej and *.orig files patch left, then run: patch -N -p1 < $PATCH
  2. Move each file listed in $LIST from $ASIDE/<path> back to <path> (paths are relative to $TOP).
RECOVER
  exit 2
fi

# The fix as a patch against BASE. `git diff BASE`, not plain `git diff`: a staged change does not show in the latter.
mkdiff() {
  opt=${1:-}
  set -- -c diff.noprefix=false diff --no-ext-diff --no-textconv --no-color --no-renames
  [ -z "$opt" ] || set -- "$@" "$opt"
  set -- "$@" "$BASE" -- . ':(exclude).agents/kein'
  [ -z "$DIRREL" ] || set -- "$@" ":(exclude)$DIRREL"
  OLDIFS=$IFS; IFS=$NL
  for t in $TESTS; do [ -z "$t" ] || set -- "$@" ":(exclude)$t"; done
  IFS=$OLDIFS
  git "$@"
}

is_test() {
  OLDIFS=$IFS; IFS=$NL
  for t in $TESTS; do
    [ -n "$t" ] || continue
    case $1 in "$t"|"$t"/*) IFS=$OLDIFS; return 0 ;; esac
  done
  IFS=$OLDIFS
  return 1
}

# A cache keyed on modification time can reuse the other side's result when a file changes within the same second at the same size.
clean_caches() {
  find . \( -name .git -o -name node_modules \) -prune -o -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
  if [ -n "${RED_ON_OLD_CLEAN:-}" ]; then sh -c "$RED_ON_OLD_CLEAN" || true; fi
}

REVERTED=0; MOVED=0
restore_aside() {
  [ "$MOVED" = 1 ] || return 0
  bad=0
  while IFS= read -r f; do
    mkdir -p "$(dirname "$f")" && mv "$ASIDE/$f" "$f" || { printf 'red-on-old.sh: could not move %s back from %s\n' "$f" "$ASIDE" >&2; bad=1; }
  done < "$LIST"
  [ "$bad" = 0 ] || return 1
  MOVED=0
}
# One attempt only. `patch -N` skips hunks that are already applied, and a second attempt after a partial first one would still leave a mixed tree and more .rej/.orig files, so the attempt is marked spent before `patch` runs and a failure is never retried.
REAPPLY_FAILED=0
reapply() {
  [ "$REVERTED" = 1 ] || return 0
  REVERTED=0
  patch -N -p1 -s < "$PATCH" || {
    REAPPLY_FAILED=1
    printf 'red-on-old.sh: could not re-apply %s completely. Some hunks may be applied and some not; check git diff --stat %s, remove any *.rej and *.orig files patch left, then apply the rest by hand with: patch -N -p1 < %s\n' "$PATCH" "$BASE" "$PATCH" >&2
    return 1
  }
}
# An interrupt or a failure between the revert and the re-apply must not leave the fix reverted, and a failed re-apply must not stop the files being moved back.
on_exit() {
  rc=$?
  ok=1
  reapply || ok=0
  [ "$REAPPLY_FAILED" = 0 ] || ok=0
  restore_aside || ok=0
  if [ "$ok" = 1 ]; then
    rm -f "$MARK"
  else
    printf 'red-on-old.sh: the tree was not fully restored. The fix is in %s and moved-aside files are under %s (list: %s); the marker %s stays so the next run refuses to start.\n' "$PATCH" "$ASIDE" "$LIST" "$MARK" >&2
    [ "$rc" != 0 ] || rc=1
  fi
  exit "$rc"
}
trap on_exit EXIT
trap 'exit 1' INT TERM HUP

mkdiff > "$PATCH"
if mkdiff --numstat | awk -F'\t' '$1 == "-" { found = 1 } END { exit !found }'; then
  die 'the fix changes a binary file, which patch cannot reverse; keep a copy of the old files instead'
fi
if mkdiff --summary | grep -Eq '^ (delete|rename|copy) '; then
  die 'the fix deletes or renames a tracked file, which patch cannot reverse; keep a copy of the old files instead'
fi

: > "$LIST"
git ls-files -o --exclude-standard | while IFS= read -r f; do
  case $f in .agents/kein/*) continue ;; esac
  [ -z "$DIRREL" ] || case $f in "$DIRREL"/*) continue ;; esac
  is_test "$f" && continue
  printf '%s\n' "$f" >> "$LIST"
done
HAVE_PATCH=1; [ -s "$PATCH" ] || HAVE_PATCH=0
[ "$HAVE_PATCH" = 1 ] || [ -s "$LIST" ] || die 'no fix found: no tracked difference from BASE outside the test paths and no new untracked files (is BASE right?)'
[ "$HAVE_PATCH" = 0 ] || patch -N -R -p1 --dry-run -s < "$PATCH" || die 'the fix patch does not reverse cleanly against the current tree'

printf '== reverting this fix (every tracked change from %s outside the test paths) ==\n' "$BASE"
mkdiff --stat
if [ -s "$LIST" ]; then printf '== moving these new untracked files aside to %s ==\n' "$ASIDE"; cat "$LIST"; fi

export PYTHONDONTWRITEBYTECODE=1

# Old code: move new files aside, reverse the patch, clear caches, run.
rm -rf "$ASIDE"; mkdir -p "$ASIDE"
printf 'started %s\n' "$(date)" > "$MARK"
while IFS= read -r f; do
  mkdir -p "$ASIDE/$(dirname "$f")"
  mv "$f" "$ASIDE/$f"
  MOVED=1
done < "$LIST"
# Every regression test path must have survived the move-aside; a path form that slipped past the normalization would otherwise fail the old run for a missing file and read as a false RED.
OLDIFS=$IFS; IFS=$NL
for t in $TESTS; do
  [ -z "$t" ] || [ -e "$t" ] || die "regression test path vanished during the move-aside: $t"
done
IFS=$OLDIFS
if [ "$HAVE_PATCH" = 1 ]; then REVERTED=1; patch -N -R -p1 -s < "$PATCH"; fi
clean_caches
printf '== old code (fix reverted): %s ==\n' "$*"
old=0; "$@" || old=$?
printf '== old code exit %s ==\n' "$old"

# Fixed code: re-apply, put the files back, clear caches, run.
reapply
restore_aside
rm -f "$MARK"
clean_caches
printf '== fixed code: %s ==\n' "$*"
new=0; "$@" || new=$?
printf '== fixed code exit %s ==\n' "$new"

same=yes
mkdiff > "$DIR/fix.after.patch"
cmp -s "$PATCH" "$DIR/fix.after.patch" || same=no
printf 'RESULT old_exit=%s new_exit=%s patch_identical=%s\n' "$old" "$new" "$same"
[ "$old" != 0 ] && [ "$new" = 0 ] && [ "$same" = yes ]
