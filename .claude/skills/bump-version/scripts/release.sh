#!/usr/bin/env sh
# The mechanical half of a release, in two steps around the release notes the agent writes:
#   release.sh prepare <version>  fetch, refuse unless dev holds origin/main and origin/dev, move the manifests (dev/kein-dev bump-version), commit `chore: <version>`, and print the notes path and the range to read
#   release.sh publish <version>  refuse unless HEAD is that bump commit, the notes file is non-empty, gh is signed in and dev still holds both remote refs; then push dev, main and the tag in one atomic push, publish the GitHub release, and fast-forward every local main checkout
# `publish` can be run again after a failure: each step it already did is skipped. Nothing here forces a push.
set -eu

die() { printf 'release: %s\n' "$*" >&2; exit 1; }

[ $# -eq 2 ] || die "usage: release.sh prepare|publish <X.Y.Z>"
step=$1
version=$2
# Three numeric fields and nothing else: the version becomes a tag name and a sed pattern, and a bad one would fail only after the pushes.
case "$version" in
  *[!0-9.]* | .* | *. | *..*) die "$version is not X.Y.Z" ;;
esac
[ "$(printf '%s' "$version" | tr -cd . | wc -c | tr -d ' ')" = 2 ] || die "$version is not X.Y.Z"

root=$(git rev-parse --show-toplevel)
cd "$root"
notes="$root/.agents/kein/runs/release-notes-$version.md"
subject="chore: $version"
tag="v$version"

ancestry() {
  git fetch -q origin
  git merge-base --is-ancestor origin/main HEAD || die "origin/main holds a commit this checkout lacks; bring it in first"
  git merge-base --is-ancestor origin/dev HEAD || die "this checkout is behind origin/dev; bring it in first"
}

case "$step" in
  prepare)
    ancestry
    [ -z "$(git status --porcelain -- plugin/.claude-plugin/plugin.json .claude-plugin/marketplace.json)" ] || die "the manifests have uncommitted changes; if an earlier prepare stopped after moving them, commit them as '$subject' or restore them with git checkout -- plugin/.claude-plugin/plugin.json .claude-plugin/marketplace.json"
    previous=$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null || git log --grep '^chore: [0-9]' -1 --format=%H)
    [ -n "$previous" ] || die "no v* tag and no earlier chore: <version> commit; ask where the range starts"
    ./dev/kein-dev bump-version "$version"
    # RELEASE_TRAILER carries the committing agent's attribution line, which names a model and so does not belong in this file.
    if [ -n "${RELEASE_TRAILER:-}" ]; then
      git commit -q -m "$subject" -m "$RELEASE_TRAILER" -- plugin/.claude-plugin/plugin.json .claude-plugin/marketplace.json
    else
      git commit -q -m "$subject" -- plugin/.claude-plugin/plugin.json .claude-plugin/marketplace.json
    fi
    printf 'committed: %s %s\n' "$(git rev-parse --short HEAD)" "$subject"
    printf 'range: %s..HEAD\n' "$previous"
    printf 'notes: %s\n' "$notes"
    ;;
  publish)
    [ "$(git rev-parse --abbrev-ref HEAD)" = dev ] || die "not on dev"
    [ "$(git log -1 --format=%s)" = "$subject" ] || die "HEAD's subject is not '$subject'; run prepare, or move the commits after it"
    [ -s "$notes" ] || die "$notes is missing or empty; write the release notes first"
    command -v gh >/dev/null || die "gh is not installed; nothing was pushed"
    gh auth status >/dev/null 2>&1 || die "gh is not signed in (gh auth login); nothing was pushed"
    ancestry
    head=$(git rev-parse HEAD)
    local_tag=$(git rev-parse -q --verify "refs/tags/$tag^{commit}" || true)
    remote_tag=$(git ls-remote --tags origin "refs/tags/$tag" | cut -f1)
    if [ -n "$remote_tag" ] && [ "$remote_tag" != "$head" ]; then
      die "origin already has $tag at another commit ($remote_tag); nothing was pushed"
    fi
    if [ -z "$local_tag" ]; then
      git tag "$tag" HEAD
    elif [ "$local_tag" != "$head" ]; then
      die "the local tag $tag points at $local_tag, not HEAD; nothing was pushed"
    fi
    # One atomic push, so dev, main and the tag all move or none does.
    git push -q --atomic origin dev dev:main "refs/tags/$tag" || die "the push failed (git's message is above); if it was rejected as non-fast-forward, a remote ref moved since the check, so nothing was pushed"
    if gh release view "$tag" >/dev/null 2>&1; then
      printf 'release: %s already exists on GitHub; not created again\n' "$tag"
    else
      gh release create "$tag" --title "$tag" --notes-file "$notes" || die "the refs are pushed but gh release create failed; run publish again"
    fi
    # Pushing dev:main moves only the remote ref, and an agent that starts in a stale main checkout reads a stale AGENTS.md. A checkout that cannot move is reported, not fatal: the release is already done.
    git worktree list --porcelain | awk '/^worktree /{path=substr($0,10)} /^branch refs\/heads\/main$/{print path}' | while IFS= read -r path; do
      if git -C "$path" merge -q --ff-only origin/main 2>/dev/null; then
        printf 'main checkout: %s at %s\n' "$path" "$(git -C "$path" rev-parse --short HEAD)"
      else
        printf 'release: released %s, but the main checkout %s was not fast-forwarded; run git -C %s merge --ff-only origin/main\n' "$tag" "$path" "$path" >&2
      fi
    done
    ;;
  *) die "unknown step $step; use prepare or publish" ;;
esac
