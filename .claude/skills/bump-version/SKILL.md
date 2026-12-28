---
name: bump-version
description: Move one plugin's version, commit, push, tag, and publish a GitHub release with notes. Use when the user asks to bump, update, or release a new version of the harness, 1.x or 2.x. Not for a finished change nobody asked to release.
argument-hint: "New version, e.g. 1.10.1 or 2.0.0-beta.2"
---

# Bump version

Run this from a checkout of the `dev` branch, never `main`: `main` is what marketplace installs read, and a release moves it by fast-forwarding it to `dev`. If the user gave no version, take the next one from what changed and say which: the next `-beta.N` while that line is in beta, otherwise a patch for fixes and a minor for anything added. Ask only when it would leave beta or change the major. The major number picks the plugin: 1.x releases `plugins/kein-legacy/`, 2.x releases `plugins/kein/`. A version with `-beta.N` becomes a GitHub prerelease.

[scripts/release.sh](scripts/release.sh) does the mechanical steps, in two calls around the notes you write:

1. `RELEASE_TRAILER='<your commit attribution line>' sh .claude/skills/bump-version/scripts/release.sh prepare <new-version>` fetches, refuses unless this checkout holds both `origin/main` and `origin/dev`, runs that plugin's check and moves its version with `dev/kein-dev bump-version`, commits it as `chore: <new-version>`, and prints the range to read, the plugin folder and the notes path. If it refuses because a ref is ahead, stop and ask the user how to bring it in. If it refuses because the marketplace does not list the plugin, stop too: listing it is what makes it public, so the user decides that and the name.
2. Write the release notes (below) to the printed path, `.agents/kein/runs/release-notes-<new-version>.md` (gitignored), then go straight on to publish. The request to release is the approval; stop to show the notes only when the user asks to see them first.
3. `sh .claude/skills/bump-version/scripts/release.sh publish <new-version>` refuses, before pushing anything, unless HEAD's subject is the bump commit's, the notes file is non-empty, `gh` is signed in, this checkout still holds both remote refs and the tag is absent or already at HEAD. It then pushes `dev`, `dev:main` and the tag `v<new-version>` in one atomic push, creates the GitHub release from the notes file, and fast-forwards every local `main` checkout. It never forces a push. When it stops, relay its message to the user; a failure after the push says to run `publish` again, which skips what is already done. A local `main` checkout it cannot move is reported with the command to run and does not fail the release.

## Release notes

The release body is the only changelog; there is no `CHANGELOG.md`. Write it in English.

- Range: the one `prepare` printed, from the last release with the same major number to the bump commit. When it printed none, this is the first release of that major: read the plugin folder and say what the plugin does and how to install it, instead of listing changes.
- Read `git log --no-merges <range>` and the diff under the printed plugin folder and `plugins/kein-findings/`. Those are what users of this release install, so lead with changes to them. Leave out changes to the other plugin.
- Group by what changed for a user, not by commit: **Added**, **Changed**, **Fixed**. Omit empty groups. One line each, saying what is different now, not which commit did it.
- Put changes that only touch `dev/`, `docs/`, `agents/`, `.agents/` or evals under a final **Internal** group in one or two lines, or leave them out. They are not shipped.
- Do not invent: a line must trace to a commit or diff in the range. Do not paste commit hashes or `.agents/` paths.
- After publishing, report the release link and a short Korean summary of the notes. A mistake in them is corrected with `gh release edit <tag> --notes-file <path>`.
