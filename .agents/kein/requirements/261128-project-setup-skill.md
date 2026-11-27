# A project-setup skill: shared test results, affected tests, a machine-wide heavy-run lock, file claims, and an AGENTS.md

Status: Draft
Date: 2026-11-28

## Context

descvi reached a test and parallel-session setup the owner is satisfied with. Four properties make it work:

1. **No test runs twice on the same tree.** `scripts/record-run.mjs` stamps a receipt with a fingerprint of the whole working tree (an empty temporary index, `git add -A`, `git write-tree`), and the lead verifies the receipt instead of re-running what the executor already ran.
2. **Only what the diff can break runs.** `scripts/lib/change-set.mjs` classifies the diff against the merge-base with `main`; `gates.mjs --changed` and `e2e-select.mjs` run the steps and specs that class can break, and fall back to the whole set when a selector input or an unmapped path changes.
3. **Heavy runs from different sessions never overlap.** Timing-sensitive e2e rows failed under a concurrent run's CPU load (load averages 9 to 78, 4 to 5 RED commit gates on 2026-11-26/27). The rule is a `mkdir` lock at `/tmp/descvi-playwright.lock`. It is still prose; taking it at the entry points was approved on 2026-11-28 (`descvi/.agents/kein/requirements/261128-gate-lock-at-entry.md`) and is not yet built.
4. **A session cannot edit a file another session claimed.** `scripts/claims.mjs` keeps claims under `<git-common-dir>/descvi-claims/`, shared by every worktree of the clone, and a PreToolUse hook (`scripts/claims-hook.mjs`) denies an Edit or Write to a path another worktree claimed.

The owner wants these installed into any project, greenfield or brownfield, by one skill, together with an AGENTS.md written from a template informed by open-source practice.

The open-source survey (`.agents/kein/research/261128-agents-md-survey.md`, 47 files from 45 repositories) found that about 30 files prefer narrow test runs but only about 10 say when the full suite is needed; 2 state a general "reuse a passing result while its inputs are unchanged" rule and none covers reuse across sessions; 3 address heavy runs overlapping on one machine; and none addresses file ownership between concurrent sessions. Concerns 1, 3 and 4 are therefore not something a template can copy; they need the mechanisms.

## Owner rulings so far

- **D1. Template once, copied per project.** The implementations live once, as templates inside the skill, and the skill copies them into the project. A project is then self-contained: a Codex session or CI without the kein plugin on PATH still runs them. Each copy carries a template version header so a re-run of the skill can find and update stale copies. (Rejected: `ocs` subcommands, because a session without the plugin would silently lose the lock, which is the failure the lock exists to prevent.)
- **D2. Python, standard library only, 3.9-compatible** for the stack-agnostic parts. Every target stack has `python3`; the harness already requires 3.9 or newer; `fnmatch`, `subprocess`, `json`, `os.mkdir` and `signal` cover everything. Non-ASCII source files start with `# -*- coding: utf-8 -*-`.
- **D3. One heavy-run lock for the whole machine.** The cause is CPU load, which another project's e2e causes just as well. The lock's path and protocol are a machine-wide contract that every template version must honour (R3.6).
- **D4. descvi is left as it is.** It is the origin of the pattern, not a target. The one change that would join it to the machine-wide lock is listed under Follow-ups.

## Desired outcome

After the skill runs on a project:

- A test command run through the recorder on a tree that already has a passing receipt for the same command returns that receipt instead of running again, and a lead can verify a receipt it was handed.
- The project has one `test:changed` entry point that runs what the diff can break and widens to the full set only on a named trigger.
- Any two heavy runs on the machine, from any project or session, run one after the other.
- A Claude session is stopped before editing a path another worktree of the same clone claimed; another runtime finds the same conflict before it commits.
- AGENTS.md states the few rules these mechanisms cannot hold by themselves, and CLAUDE.md is the single line `@AGENTS.md`.

## Requirements

### R1. Receipts (`record_run.py`)

- R1.1 `record_run.py --label <label> -- <cmd...>` runs the command, tees its output to a log, and writes a receipt with: label, command, cwd, start and end time, exit code, signal, HEAD, the tree fingerprint at start (`tree`) and at end (`treeEnd`), log path and its sha256, python version, platform.
- R1.2 The fingerprint is descvi's: a `git write-tree` of the whole working tree, untracked non-ignored files included, built from an empty temporary index through `GIT_INDEX_FILE`, never touching the real index.
- R1.3 Receipts and logs go under `.agents/kein/runs/receipts/`, which is gitignored, so writing a receipt does not change the fingerprint. The skill adds the ignore line if it is missing.
- R1.4 **Reuse.** With `--reuse`, before running, the recorder looks for a receipt with the same label, the same command, exit code 0, `tree == treeEnd`, and `tree` equal to the current fingerprint. If one exists it prints its path and exits 0 without running. This is what stops the lead's commit gate from repeating the executor's run.
- R1.5 A run whose `treeEnd` differs from `tree` (the run changed files, such as snapshots) is recorded but never reused, and the recorder says so.
- R1.6 `record_run.py --verify <receipt>` recomputes the fingerprint and exits non-zero naming the reason when the tree differs, the exit code is not 0, `tree != treeEnd`, or the log's sha256 does not match.

### R2. Affected tests (`test_changed.py` and its config)

- R2.1 The change set is descvi's: files differing between `git merge-base <default branch> HEAD` and the working tree, staged or not, plus untracked non-ignored files; a rename contributes both paths. The default branch is read from the repository, not assumed to be `main`.
- R2.2 The stack-specific part is data, not code: a per-project `.agents/kein/test-map.json` lists suites, each with a full command, an optional related-files command taking the changed paths, the paths it covers, and whether it is heavy; plus `full_triggers`, globs whose change forces every suite to run in full (lockfiles, manifests, toolchain and test config, the selector and its config).
- R2.3 A changed path that no suite covers and no trigger names forces the full set, and the selector prints which path did it. Over-selection is acceptable; silent under-selection is not.
- R2.4 The skill generates the config from the stack it detects, using the stack's own related-test mechanism where one exists (for example vitest `related`, jest `--findRelatedTests`, `cargo test -p` per changed crate, `go test` over changed packages and their dependents, pytest by path). A suite with no import graph, such as e2e, maps source areas to specs, as descvi's `SOURCE_AREA_MAP` does, or runs in full.
- R2.5 `--list` prints the selection and the reason for each choice without running anything.
- R2.6 The project's test entry point (a `package.json` script, a `justfile` or `Makefile` target, whichever the project already uses) runs `test_changed.py` through the recorder and the lock, so the one command an agent is told to run gets all three.

### R3. The machine-wide heavy-run lock (`heavy_lock.py`)

- R3.1 `heavy_lock.py -- <cmd...>` acquires the lock, runs the command, and releases on every exit path: success, failure and signal.
- R3.2 Acquisition is `mkdir /tmp/kein-heavy.lock`. On success it writes an `owner` file inside: pid, project path, command, start time. While the lock is held it waits, printing the current owner line once and again at intervals.
- R3.3 **Re-entrancy.** The holder exports `KEIN_HEAVY_LOCK_HOLDER=<pid>`. A nested entry point that sees it passes through without waiting, so the selector running suites under a locked recorder does not deadlock.
- R3.4 **Off-switch.** `KEIN_HEAVY_LOCK=off` disables it, and it is off when `CI` is set, since a CI job has its runner to itself.
- R3.5 **A stale lock is reported, not removed.** When the owner pid no longer exists, the waiter prints the owner line and the command that clears it (`heavy_lock.py --clear`), and keeps waiting. Clearing is a human or lead decision, as in descvi.
- R3.6 **The protocol is frozen.** The path, the `mkdir` acquisition, the owner file and the environment variable are the contract between copies of every template version. The template's header says so: a future version may add to the owner file but must keep honouring a lock taken by an older copy.
- R3.7 Only entry points take the lock. A single test file run by hand outside them does not.

### R4. File claims (`claims.py`, `claims_hook.py`)

- R4.1 Claims are descvi's design: one JSON file per claim under `<git-common-dir>/kein-claims/`, written atomically; identity is the realpath of the worktree root; `claim`, `release [--all-mine | <id>]`, `list`, `check <paths> | --staged | --diff [<base>]`, `prune`; optional TTL; a claim never blocks the worktree that made it.
- R4.2 The PreToolUse hook matches `Edit|Write|MultiEdit|NotebookEdit`, resolves the worktree from the edited file's own location, and denies with the owner, worktree and note in the reason. It fails open on any internal error and says so on stderr.
- R4.3 The skill merges the hook into the project's `.claude/settings.json` and changes nothing else there.
- R4.4 A runtime without the hook runs `claims.py check --staged` before committing; AGENTS.md carries that line (R5.3).

### R5. AGENTS.md

- R5.1 The skill runs the `instructions` skill's authoring flow for everything general: settling AGENTS.md and CLAUDE.md, inspecting before asking, one question at a time, the standing-prompt rule. This skill adds only what its mechanisms need. It does not duplicate `instructions`.
- R5.2 The template's own part is short, in the index style the survey recommends (storybook, spark, zed): rules an agent could break without noticing, each pointing at the mechanism that holds it, and nothing the repository already shows.
- R5.3 It covers:
  - **Tests as a ladder.** The narrowest command first; `test:changed` for a task's verification; the full set only on its named triggers. The full-set command is given with its trigger, never alone.
  - **Results are reused, not repeated.** A lead verifies the receipt a worker hands over rather than re-running; a report of a green run without a receipt is not evidence.
  - **Report what ran**, and what was left to CI.
  - **Heavy runs go through the entry points**, because a bare runner (`playwright test`, `cargo test` at the root) skips the lock.
  - **Claims**: claim the plan's file footprint at session start, release at landing; a non-Claude runtime checks `--staged` before committing.
  - **Stage by path.** In a checkout other sessions share, `git add <paths>`, never `git add .` or `-A`, and no formatter over files this session did not change.
- R5.4 A brownfield AGENTS.md that already states one of these is left alone on that point and reported, not rewritten.

### R6. The skill

- R6.1 Modes in the shape of `onboard`: `status` reports, per component, installed / missing / stale (older template version) / foreign (an equivalent the project already has, such as descvi's own claims); `apply` installs or updates; nothing is removed without a `remove` mode that lists what it will take out first.
- R6.2 Greenfield and brownfield differ only in what `status` finds. A component the project already has in its own form is reported as foreign and not installed beside it.
- R6.3 Re-running `apply` on a set-up project changes nothing.
- R6.4 What the skill writes in the project: `scripts/agent/` (the four scripts), `.agents/kein/test-map.json`, the test entry point, one `.gitignore` line, the hook entry in `.claude/settings.json`, AGENTS.md and CLAUDE.md. It writes nothing outside the project.

## Acceptance criteria

Each is shown in a throwaway git repository by a test under `dev/`, and each test is shown able to fail.

- [ ] A second `record_run.py --reuse` of the same command on an unchanged tree does not run the command; after a one-byte edit it does.
- [ ] A run that rewrites a tracked file is recorded and is not reused.
- [ ] `--verify` goes RED on a changed tree, a non-zero exit and a tampered log.
- [ ] Two locked runs started together, from two different repositories, run one after the other, shown by timestamps.
- [ ] A locked entry point that calls another locked entry point does not deadlock.
- [ ] A run killed with SIGINT or SIGTERM leaves no lock; a SIGKILLed one leaves a lock that the next waiter reports as stale with the clear command.
- [ ] `KEIN_HEAVY_LOCK=off` and `CI=1` skip the lock.
- [ ] The hook denies an Edit to a path another worktree claimed, allows the claiming worktree, and allows the edit when the claim file is corrupt.
- [ ] `test_changed.py --list` selects a narrow set for a source change, the full set for a lockfile change, and the full set naming the path for an unmapped file.
- [ ] `status` then `apply` on a greenfield fixture and on a brownfield fixture (an existing AGENTS.md and an existing test script) installs everything once, and a second `apply` changes nothing.
- [ ] `claude plugin validate plugin --strict` passes.

## Out of scope

- Changing descvi.
- descvi's e2e-specific machinery: parallel shards in throwaway clones, the rerun admission policy, the oracles, port derivation.
- A git pre-commit hook for claims. descvi chose not to install one; R4.4's line is the convention.
- Teaching the kein `execute` skill about receipts. The project's AGENTS.md carries the rule to every runtime; whether `execute` should also know is a later decision.

## Follow-ups

- **descvi joins the machine-wide lock** when it builds its approved R1, by taking `/tmp/kein-heavy.lock` under this protocol instead of `/tmp/descvi-playwright.lock`. That is descvi's own change, to be passed to its lead, not done from here.

## Open decisions

- **The skill's name.** Working name `project-setup` (`/kein:project-setup`).
- **Where the scripts go.** `scripts/agent/` is proposed as visible and conventional; a project whose `scripts/` means something else might want `.agents/bin/`.
- **The stale-lock wait.** R3.5 keeps waiting on a stale lock. A run that should give up after a time instead needs a timeout and an exit code for it.
