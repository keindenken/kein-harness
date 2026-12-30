---
name: work
description: Takes one code change to the point where it can be merged. Call it before editing the first file when implementing an issue or a plan, when several places change together, or when even a short request touches something where a mistake costs a lot, such as permissions, data, login, payment or a shared module. Call it even if the request already spells out the goal, what done means and how to review. Only this skill holds the procedure for recording checks, handing the change to a reviewer who does not know why it was made, and settling the findings. Do not call it for questions, research, reviewing someone else's change, or an edit in one place that can be checked at once.
argument-hint: "[issue number or URL | plan file | task]"
allowed-tools: Bash(kein status)
---

# Take one piece of work to the end

Work at the size given. Better split? Propose the split first, wait for an answer.

`kein` keeps the record. Run it inside your worktree. Usage: `kein <command> --help`.

`kein status` for this folder. If the record is for this work, continue from what's left. If it's for other work, ignore the record and start fresh.

```!
kein status
```

## 1. Start

Settle:

- **Goal:** what will be different
- **Done means:** results checkable by command or on screen, failure behaviour included
- **Leave alone:** behaviour to keep, paths other work is editing

Ask only what the user alone can answer and would change the result. Decide the rest; list it in the final report.

Keep pre-existing uncommitted changes out of this work. Might mix? Ask.

Create a branch or worktree per repository rules. No rule: follow history (merges branches → new branch; commits to one branch → commit there). Then `kein start`. New branch: `--base` is the branch it merges into, the remote one if there is a remote. Committing to the current branch: omit `--base`. Writing a plan: put its path in `--spec` now.

## 2. Plan

Skip if the approach is settled. If you must choose among approaches, or a decision is hard to undo, write a short document: decision, reason, what changes, order.

Have a new `kein:plan-reviewer` review it once, given only the locations of the document and requirements. Once more if the approach changes; after that, judge remaining comments yourself.

## 3. Implement and check

Run the check for each done criterion with `kein check -- <command>`. Bug fix: see it fail before fixing. User-visible screen changed: also run the app and look; no way to look → report it unchecked. Repository makes you rediscover how to run the app each time: suggest `kein:verify` in the final report.

Failures unrelated to this change, and mistyped commands: `kein check --set-aside <reason> -- <command>`. The reason appears in the summary.

Working alongside a subagent: register your paths and its paths with `kein task open`, close finished ones with `kein task done`.

## 4. Review

Implementation all done: pass `kein review` output unchanged to a new `kein:reviewer`. Don't add your reasons or worries; the reviewer would read the code to fit them.

Check each finding against the code, record with `kein settle`:

- `fixed`: fixed. Rerun affected checks.
- `dismissed`: untrue, or not worth fixing.
- `deferred`: true, out of scope. Put it where the repository keeps such things, else in the final report.

One review by default. A new reviewer only if fixes changed the approach. Changes that don't alter behaviour (docs, comments) may skip review.

## 5. Deliver

Read `kein status`. No review submitted, and not deliberately skipped: back to `kein review`. Settle open findings. Rerun checks whose result later code changes could affect.

Commit, PR, merge the repository's way. Starting with this skill is not permission to push or merge.

PR body: reason for the change, plus checks and review from `kein status`, in the repository's language and format. CI fails: fix, `kein check` again, update the body.

Final report: what changed, how you checked it, what you decided yourself, findings dismissed or deferred.
