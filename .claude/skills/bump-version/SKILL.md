---
name: bump-version
description: Update this repo's plugin.json and marketplace.json versions together, commit, push, tag, and publish a GitHub release with notes. Use when the user asks to bump, update, or release a new version of the kein plugin or marketplace manifest.
argument-hint: "New version, e.g. 0.0.2"
---

# Bump version

Run `./dev/kein-dev bump-version <new-version>` from the repository root, using the version the user gave. If they didn't give one, ask for it before running anything.

That command updates `plugin/.claude-plugin/plugin.json`'s `version` and `plugin/.claude-plugin/marketplace.json`'s top-level `version` and `plugins[0].version` together, and refuses to write anything if those three have already drifted apart.

It only edits files. Then:

1. Commit the two manifests as `chore: <new-version>`.
2. Write the release notes (below) and show them to the user before anything is published.
3. Push the current branch; this is the only place this repository pushes, so push whatever local commits are ahead along with it.
4. Tag `v<new-version>` on the bump commit, push the tag, and create the GitHub release with `gh release create v<new-version> --title v<new-version> --notes-file <file>`.

## Release notes

The release body is the only changelog; there is no `CHANGELOG.md`. Write it in English.

- Range: from the previous release to the bump commit. Use the newest `v*` tag; if none exists, use the previous `chore: <version>` commit (`git log --grep '^chore: [0-9]' -1`), and if that is missing too, ask the user where the range starts.
- Read `git log --no-merges <range>` and the diff under `plugin/` and `plugin-findings/`. Those are what users install, so lead with changes to them.
- Group by what changed for a user, not by commit: **Added**, **Changed**, **Fixed**. Omit empty groups. One line each, saying what is different now, not which commit did it.
- Put changes that only touch `dev/`, `docs/`, `agents/`, `.agents/` or evals under a final **Internal** group in one or two lines, or leave them out. They are not shipped.
- Do not invent: a line must trace to a commit or diff in the range. Do not paste commit hashes or `.agents/` paths.
- Write the notes to a file in the scratchpad, not into the repository.
