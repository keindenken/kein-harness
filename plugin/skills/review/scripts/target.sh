#!/bin/sh
#: Fix a review target (full SHAs, diff hash), make its scratch root, hand out worktrees, and clean up.
#
# Five subcommands. `open` resolves a diff target, writes <root>/target.txt and prints it. `scratch` makes the same kind of root with no diff, for modes that have none. `worktree` makes a detached worktree under the root. `close` removes the worktrees and the root and checks what is left behind. Nothing here runs the repository's own code, calls `gh`, or uses the network.
#
# Exit codes: 0 done, 1 `close` found something left behind, 2 bad input or an unresolved ref, 3 empty diff.
set -eu

usage() {
  cat >&2 <<'EOF'
usage: target.sh open [--head REF] [--base REF] [--patch FILE|-] [--base-sha SHA --head-sha SHA]
       target.sh scratch
       target.sh worktree ROOT NAME [SHA]
       target.sh close ROOT

  open       no --head: the working tree against the merge base
             --head REF: that commit against the merge base, working tree ignored
             --patch: a diff from a file or stdin, for a target outside a repository or for a pull request (give its base and head SHAs)
  scratch    a root with no diff, for issue, ui and path; `worktree` and `close` then work on it
  worktree   ROOT/wt-NAME at SHA (default: head_sha of ROOT/target.txt)
  close      remove the worktrees and ROOT, then print four check lines
EOF
  exit 2
}

NL=$(printf '\n_'); NL=${NL%_}

die() { printf 'target.sh: %s\n' "$1" >&2; exit "${2:-2}"; }

# A newline would let a multi-line value pass a line-by-line grep, so each check rejects it first. A ref is only ever passed as an argument, never spliced into a shell string, but it is still checked, because names such as `$(id)` are legal to git and would run if some caller quoted them badly.
ref_ok() {
  case "$1" in -*|''|*"$NL"*) return 1 ;; esac
  printf '%s\n' "$1" | grep -Eq '^[A-Za-z0-9._/@{}^~-]+$'
}
sha_ok() { case "$1" in *"$NL"*) return 1 ;; esac; printf '%s\n' "$1" | grep -Eq '^[0-9a-f]{40}$'; }
name_ok() { case "$1" in *"$NL"*) return 1 ;; esac; printf '%s\n' "$1" | grep -Eq '^[A-Za-z0-9._-]+$'; }

sha256_stdin() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 | cut -d' ' -f1; else sha256sum | cut -d' ' -f1; fi
}

# The scratch parent, resolved, so a TMPDIR that ends in `/` or runs through a symlink compares equal later.
tmp_parent() { CDPATH= cd -P "${TMPDIR:-/tmp}" 2>/dev/null && pwd; }

X=':(top,exclude).agents/kein/runs'

gdiff() {
  git -C "$top" -c diff.noprefix=false -c diff.mnemonicPrefix=false -c core.quotePath=true \
    diff --no-ext-diff --no-color --binary --no-renames --diff-algorithm=myers --indent-heuristic -U3 --inter-hunk-context=0 "$@"
}

agents_listing() { ( cd "$top" && find .agents -maxdepth 4 -type d 2>/dev/null | LC_ALL=C sort ) || true; }

# Accepts only a root this script made: under the resolved scratch parent, named kein-review.*, with its marker. Sets ROOT (resolved) and TOP (the repository the marker names, or "none").
guard_root() {
  [ -n "${1:-}" ] || die "root missing"
  case "$1" in */..|*/../*) die "root contains '..'" ;; esac
  [ -d "$1" ] || die "no such directory: $1"
  ROOT=$(CDPATH= cd -P "$1" && pwd) || die "cannot resolve $1"
  [ "$(dirname "$ROOT")" = "$(tmp_parent)" ] || die "not under the scratch parent: $ROOT"
  case "$(basename "$ROOT")" in kein-review.?*) ;; *) die "not a kein-review root: $ROOT" ;; esac
  [ -f "$ROOT/marker" ] && [ -f "$ROOT/status.before" ] || die "no marker: $ROOT"
  TOP=$(sed -n 's/^top=//p' "$ROOT/marker")
}

# Makes the scratch root and what `close` needs from it: the marker, the status before, the `.agents` listing.
make_root() {
  parent=$(tmp_parent) || die "cannot resolve the scratch parent"
  root=$(mktemp -d "$parent/kein-review.XXXXXX")
  nonce=$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
  if [ -n "$top" ]; then
    git -C "$top" status --short -- ':(top)' "$X" > "$root/status.before"
    if [ -d "$top/.agents" ]; then before=yes; else before=no; fi
    agents_listing > "$root/agents.before"
  else
    : > "$root/status.before"; before=no; : > "$root/agents.before"
  fi
  printf 'top=%s\nnonce=%s\nagents_dir_before=%s\n' "${top:-none}" "$nonce" "$before" > "$root/marker"
}

cmd_scratch() {
  [ $# -eq 0 ] || usage
  top=$(git rev-parse --show-toplevel 2>/dev/null || true)
  make_root
  printf 'root=%s\nmode=scratch\n' "$root" > "$root/target.txt"
  cat "$root/target.txt"
}

cmd_open() {
  head_arg=; base_arg=; patch=; bsha=none; hsha=none
  while [ $# -gt 0 ]; do
    case "$1" in
      --head) [ $# -ge 2 ] || usage; head_arg=$2; shift 2 ;;
      --base) [ $# -ge 2 ] || usage; base_arg=$2; shift 2 ;;
      --patch) [ $# -ge 2 ] || usage; patch=$2; shift 2 ;;
      --base-sha) [ $# -ge 2 ] || usage; bsha=$2; shift 2 ;;
      --head-sha) [ $# -ge 2 ] || usage; hsha=$2; shift 2 ;;
      *) usage ;;
    esac
  done

  top=$(git rev-parse --show-toplevel 2>/dev/null || true)
  if [ -n "$patch" ]; then
    mode=patch
    [ -z "$head_arg$base_arg" ] || die "--patch does not take --head or --base"
    for s in "$bsha" "$hsha"; do [ "$s" = none ] || sha_ok "$s" || die "not a 40-hex SHA: $s"; done
    [ "$patch" = - ] || [ -f "$patch" ] || die "no such patch: $patch"
  else
    [ -z "$top" ] && die "outside a repository only --patch works"
    [ "$bsha$hsha" = nonenone ] || die "--base-sha and --head-sha belong with --patch"
    if [ -n "$head_arg" ]; then mode=ref; else mode=worktree; fi
    h=${head_arg:-HEAD}
    ref_ok "$h" || die "refused head ref: $h"
    hsha=$(git -C "$top" rev-parse --verify --quiet "$h^{commit}" || true)
    [ -n "$hsha" ] || die "head does not resolve: $h"
    b=$base_arg
    if [ -z "$b" ]; then
      b=$(git -C "$top" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)
      for c in main master; do
        [ -n "$b" ] && break
        git -C "$top" rev-parse --verify --quiet "$c^{commit}" >/dev/null && b=$c
      done
      [ -n "$b" ] || die "no default branch found; pass --base"
    fi
    ref_ok "$b" || die "refused base ref: $b"
    bres=$(git -C "$top" rev-parse --verify --quiet "$b^{commit}" || true)
    [ -n "$bres" ] || die "base does not resolve: $b"
    # Always re-derived, so --base with --head never becomes a two-dot diff.
    bsha=$(git -C "$top" merge-base "$bres" "$hsha") || die "no merge base between $b and $h"
  fi

  # Nothing above made anything on disk, so a refused or unresolved input leaves no root.
  make_root

  : > "$root/untracked.z"; : > "$root/target.untracked"
  case "$mode" in
    patch) if [ "$patch" = - ]; then cat > "$root/target.diff"; else cat "$patch" > "$root/target.diff"; fi
           clean=n/a; n=n/a ;;
    ref)   gdiff "$bsha" "$hsha" -- ':(top)' "$X" > "$root/target.diff"
           clean=n/a; n=n/a ;;
    worktree)
           gdiff "$bsha" -- ':(top)' "$X" > "$root/target.diff"
           ( cd "$top" && git ls-files --others --exclude-standard -z -- ':(top)' "$X" | LC_ALL=C sort -z ) > "$root/untracked.z"
           if [ -s "$root/untracked.z" ]; then
             if command -v shasum >/dev/null 2>&1; then
               ( cd "$top" && xargs -0 -n1 shasum -a 256 -- ) < "$root/untracked.z" > "$root/target.untracked"
             else
               ( cd "$top" && xargs -0 -n1 sha256sum -- ) < "$root/untracked.z" > "$root/target.untracked"
             fi
           fi
           if [ -s "$root/status.before" ]; then clean=no; else clean=yes; fi
           n=$(tr -cd '\0' < "$root/untracked.z" | wc -c | tr -d ' ') ;;
  esac
  rm -f "$root/untracked.z"

  if [ ! -s "$root/target.diff" ] && [ ! -s "$root/target.untracked" ]; then
    rm -rf -- "$root"; die "nothing to review" 3
  fi
  sum=$(cat "$root/target.diff" "$root/target.untracked" | sha256_stdin)

  read_dir=${top:-none}; need=no
  # A pull request's code is not in the user's checkout, so a lane must not read it as if it were.
  if [ "$mode" = patch ] && [ "$hsha" != none ]; then read_dir=blob:$hsha; fi
  if [ "$mode" = ref ] && { [ "$hsha" != "$(git -C "$top" rev-parse HEAD)" ] || [ -s "$root/status.before" ]; }; then
    need=yes; read_dir=$root/wt-head
  fi
  printf 'root=%s\nmode=%s\nbase_sha=%s\nhead_sha=%s\nclean=%s\nuntracked=%s\ndiff_sha256=%s\ndiff_file=%s\nread_dir=%s\nneeds_head_worktree=%s\n' \
    "$root" "$mode" "$bsha" "$hsha" "$clean" "$n" "$sum" "$root/target.diff" "$read_dir" "$need" > "$root/target.txt"
  cat "$root/target.txt"
}

cmd_worktree() {
  [ $# -ge 2 ] || usage
  guard_root "$1"; name=$2
  name_ok "$name" || die "bad worktree name: $name"
  [ "$TOP" != none ] || die "no repository behind this root"
  sha=${3:-$(sed -n 's/^head_sha=//p' "$ROOT/target.txt")}
  sha_ok "$sha" || die "not a 40-hex SHA: $sha"
  git -C "$TOP" rev-parse --verify --quiet "$sha^{commit}" >/dev/null || die "SHA is not a commit here: $sha"
  git -C "$TOP" worktree add --detach "$ROOT/wt-$name" "$sha" >&2
  printf '%s\n' "$ROOT/wt-$name"
}

# Counts by literal prefix, so a root whose name holds regex characters cannot match something else.
count_under_root() {
  git -C "$TOP" worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r w; do
    case "$w" in "$ROOT"/*) echo x ;; esac
  done | wc -l | tr -d ' '
}

cmd_close() {
  [ $# -eq 1 ] || usage
  guard_root "$1"
  agents_new=no
  status_same=n/a
  if [ "$TOP" != none ] && [ -d "$TOP" ]; then
    # `git worktree prune` is left out on purpose: it clears every stale entry of the repository, other sessions' included. `remove` deregisters only these.
    git -C "$TOP" worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r w; do
      case "$w" in "$ROOT"/*) git -C "$TOP" worktree remove --force "$w" ;; esac
    done || true
    git -C "$TOP" status --short -- ':(top)' "$X" > "$ROOT/status.now"
    if cmp -s "$ROOT/status.before" "$ROOT/status.now"; then status_same=yes; else status_same=no; fi
    top=$TOP; agents_listing > "$ROOT/agents.now"
    # A directory that did not exist before this run and has nothing in it is a leftover; one holding a draft is not.
    LC_ALL=C comm -13 "$ROOT/agents.before" "$ROOT/agents.now" | while IFS= read -r d; do
      if [ -z "$(ls -A "$TOP/$d" 2>/dev/null)" ]; then printf '%s\n' "$d"; fi
    done > "$ROOT/agents.empty"
    if [ -s "$ROOT/agents.empty" ]; then agents_new=yes; fi
  else
    agents_new=no
  fi
  left=0
  if [ "$TOP" != none ] && [ -d "$TOP" ]; then
    left=$(count_under_root)
  fi
  rm -rf -- "$ROOT"
  if [ -e "$ROOT" ]; then exists=yes; else exists=no; fi
  printf 'root_exists=%s\nleftover_worktrees=%s\nstatus_unchanged=%s\nstray_agents_dir=%s\n' "$exists" "$left" "$status_same" "$agents_new"
  [ "$exists" = no ] && [ "$left" = 0 ] && [ "$status_same" != no ] && [ "$agents_new" = no ] || exit 1
}

[ $# -ge 1 ] || usage
sub=$1; shift
case "$sub" in
  open) cmd_open "$@" ;;
  scratch) cmd_scratch "$@" ;;
  worktree) cmd_worktree "$@" ;;
  close) cmd_close "$@" ;;
  *) usage ;;
esac
