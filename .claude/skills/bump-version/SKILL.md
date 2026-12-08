---
name: bump-version
description: Update this repo's plugin.json and marketplace.json versions together, commit, push, tag, and publish a GitHub release with notes. Use when the user asks to bump, update, or release a new version of the kein plugin or marketplace manifest.
argument-hint: "New version, e.g. 0.0.2"
disable-model-invocation: true
---

# Bump version

Run this from a checkout of the `dev` branch, never `main`: `main` is what marketplace installs read, and a release moves it by fast-forwarding it to `dev`. If the user gave no version, ask for it before running anything.

[scripts/release.sh](scripts/release.sh) does the mechanical steps, in two calls around the notes you write:

1. `RELEASE_TRAILER='<your commit attribution line>' sh .claude/skills/bump-version/scripts/release.sh prepare <new-version>` fetches, refuses unless this checkout holds both `origin/main` and `origin/dev`, moves the three version fields with `dev/kein-dev bump-version`, commits them as `chore: <new-version>`, and prints the range to read and the notes path. If it refuses because a ref is ahead, stop and ask the user how to bring it in.
2. Write the release notes (below) to the printed path, `.agents/kein/runs/release-notes-<new-version>.md` (gitignored), and ask the user to confirm, unless they said to release without asking. The user may edit that file; the script publishes it as it is on disk.
3. `sh .claude/skills/bump-version/scripts/release.sh publish <new-version>` refuses, before pushing anything, unless HEAD's subject is the bump commit's, the notes file is non-empty, `gh` is signed in, this checkout still holds both remote refs and the tag is absent or already at HEAD. It then pushes `dev`, `dev:main` and the tag `v<new-version>` in one atomic push, creates the GitHub release from the notes file, and fast-forwards every local `main` checkout. It never forces a push. When it stops, relay its message to the user; a failure after the push says to run `publish` again, which skips what is already done. A local `main` checkout it cannot move is reported with the command to run and does not fail the release.

## Release notes

The release body is the only changelog; there is no `CHANGELOG.md`. Write it in English.

- Range: from the previous release to the bump commit. Use the newest `v*` tag; if none exists, use the previous `chore: <version>` commit (`git log --grep '^chore: [0-9]' -1`), and if that is missing too, ask the user where the range starts.
- Read `git log --no-merges <range>` and the diff under `plugin/` and `plugin-findings/`. Those are what users install, so lead with changes to them.
- Group by what changed for a user, not by commit: **Added**, **Changed**, **Fixed**. Omit empty groups. One line each, saying what is different now, not which commit did it.
- Put changes that only touch `dev/`, `docs/`, `agents/`, `.agents/` or evals under a final **Internal** group in one or two lines, or leave them out. They are not shipped.
- Do not invent: a line must trace to a commit or diff in the range. Do not paste commit hashes or `.agents/` paths.
- When you ask for confirmation, give the path and a short Korean summary of the notes, so the user can judge them without reading the English line by line.
