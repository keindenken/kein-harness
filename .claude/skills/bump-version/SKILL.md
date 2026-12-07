---
name: bump-version
description: Update this repo's plugin.json and marketplace.json versions together, commit, push, tag, and publish a GitHub release with notes. Use when the user asks to bump, update, or release a new version of the kein plugin or marketplace manifest.
argument-hint: "New version, e.g. 0.0.2"
disable-model-invocation: true
---

# Bump version

Run this from a checkout of the `dev` branch, never `main`: `main` is what marketplace installs read, and a release moves it by fast-forwarding it to `dev`. Before anything else, `git fetch origin` and confirm that both `git merge-base --is-ancestor origin/main HEAD` and `git merge-base --is-ancestor origin/dev HEAD` succeed. If the first fails, `main` holds a commit `dev` lacks; if the second fails, this checkout is behind `origin/dev`. Either way stop and ask the user how to bring it in.

Run `./dev/kein-dev bump-version <new-version>` from the repository root, using the version the user gave. If they didn't give one, ask for it before running anything.

That command updates `plugin/.claude-plugin/plugin.json`'s `version` and `.claude-plugin/marketplace.json`'s top-level `version` and `plugins[0].version` together, and refuses to write anything if those three have already drifted apart.

It only edits files. Then:

1. Commit the two manifests as `chore: <new-version>`.
2. Write the release notes (below) to `.agents/kein/runs/release-notes-<new-version>.md` (gitignored) and ask the user to confirm. The user may edit that file; re-read it after they confirm and publish the file as it is then, not your earlier text.
3. Push `dev` (`git push origin dev`), then fast-forward `main` to it with `git push origin dev:main`. Never add `--force`: a refused push means that ref moved on the remote since the check above, so stop and tell the user which push was refused.
4. Tag `v<new-version>` on the bump commit, push the tag, and create the GitHub release with `gh release create v<new-version> --title v<new-version> --notes-file .agents/kein/runs/release-notes-<new-version>.md`.
5. Bring any local checkout of `main` up to the release: find it with `git worktree list` and run `git -C <that path> merge --ff-only origin/main`. Pushing `dev:main` moves only the remote ref, and an agent that starts in a stale `main` checkout reads the stale AGENTS.md.

## Release notes

The release body is the only changelog; there is no `CHANGELOG.md`. Write it in English.

- Range: from the previous release to the bump commit. Use the newest `v*` tag; if none exists, use the previous `chore: <version>` commit (`git log --grep '^chore: [0-9]' -1`), and if that is missing too, ask the user where the range starts.
- Read `git log --no-merges <range>` and the diff under `plugin/` and `plugin-findings/`. Those are what users install, so lead with changes to them.
- Group by what changed for a user, not by commit: **Added**, **Changed**, **Fixed**. Omit empty groups. One line each, saying what is different now, not which commit did it.
- Put changes that only touch `dev/`, `docs/`, `agents/`, `.agents/` or evals under a final **Internal** group in one or two lines, or leave them out. They are not shipped.
- Do not invent: a line must trace to a commit or diff in the range. Do not paste commit hashes or `.agents/` paths.
- When you ask for confirmation, give the path and a short Korean summary of the notes, so the user can judge them without reading the English line by line.
