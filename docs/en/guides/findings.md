# Findings

**English** | [한국어](../../ko/guides/findings.md)

`kein-findings` is a second plugin, published in the same marketplace as `kein-legacy`. It lets an agent look up what has already been measured about how an agent runtime behaves (Claude Code, Codex, Orca, subagents, skills, hooks, sandboxes, headless runs) before it answers or designs on a belief about it, and lets it record a new measurement.

A finding is something that was run and observed, kept so the next session does not have to derive it again. A preference, a correction or the state of ongoing work is not a finding.

## What it contains

The plugin holds one skill, `kein-findings:findings`, and one command on the Bash PATH, `findings`. The skill fires when an agent is about to rely on a belief about a runtime. It lists the recorded measurements one claim per line and reads only the files that bear on the question. When a finding shapes an answer, the agent names the file and the versions it was measured on, and treats a claim as unconfirmed when the runtime in front of it differs from those versions.

The findings themselves are not in the plugin. The plugin ships to everyone, and the findings are one person's measurements.

## Install and enable

Install it at user scope, so it is on in every project. This differs from `kein-legacy`, which is enabled per project: a measurement of how Claude Code or Codex behaves is wanted everywhere.

```sh
claude plugin install kein-findings@kein --scope user
```

If you use the symlink mode instead, link `plugins/kein-findings/` from a clone and enable it in `~/.claude/settings.json`:

```sh
ln -s <repo>/plugins/kein-findings ~/.claude/skills/kein-findings
```

```json
{ "enabledPlugins": { "kein-findings@skills-dir": true } }
```

## The store

The store is a flat directory of Markdown files. Its location is `KEIN_FINDINGS_DIR` when that is set, otherwise `~/.agents/findings`. With neither present, `findings where` exits with status 3, `findings list` prints nothing and the skill says nothing, so installing the plugin without a store is harmless.

To start one:

```sh
mkdir -p ~/.agents/findings
```

Keeping the store in a version-controlled directory lets the skill commit what it records: set `KEIN_FINDINGS_DIR` to a directory inside a repository, or symlink `~/.agents/findings` to it.

## The commands

```sh
findings where
findings list
findings list --all
findings check
findings check 261101-example.md
```

- `findings where` prints the store's path.
- `findings list` prints one line per finding, tab separated: file name, measured date, status and claim. Superseded findings are left out unless you pass `--all`.
- `findings check [<file>...]` validates the whole store or the files you name, prints each problem, and exits 1 if there are any. Run it until it exits 0.

## File format

A file is named `YYMMDD-<slug>.md`, with a lowercase slug of letters, digits and hyphens. Its frontmatter has exactly these keys, each on one line:

| Key | Meaning |
| :--- | :--- |
| `claim` | What was measured, in one sentence of at most 200 characters |
| `measured` | The date, `YYYY-MM-DD`, matching the date in the file name |
| `versions` | The tool versions it was measured on, or `unrecorded` |
| `reproduce` | The command that reruns it, or `unrecorded` |
| `status` | `current`, `superseded` or `disputed` |
| `superseded_by` | Optional. The file name of the finding that replaces this one. Required when `status` is `superseded`, and only allowed then |
| `project` | Optional. The repository the finding came from |

Any other key is rejected. The body has exactly one top-level heading. `findings check` also rejects subdirectories, files that are not `.md`, and two files with the same body. That strictness is what keeps the store from growing an index or a taxonomy.

```markdown
---
claim: <what was measured, one sentence>
measured: 2026-11-01
versions: claude-code 2.1.300
reproduce: <the command to rerun>
status: current
---
# <title>

<what was asked, what was run, what came back>
```

## Recording a finding

Ask the agent to record one, or let the skill do it when a session has just measured something. The skill's procedure is:

1. Confirm `findings where` returns a path. If it exits 3 there is no store, and the agent tells you rather than creating one.
2. Write `<store>/YYMMDD-<slug>.md` in the format above.
3. Run `findings check <file>` until it exits 0.
4. If the store is inside a version-controlled work tree, commit the new file there, and report the path.

When a new finding overturns an old one, the old file is set to `status: superseded` with `superseded_by` naming the new file. A finding is never deleted. `disputed` marks a claim that two measurements disagree on.
