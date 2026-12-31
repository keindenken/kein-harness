# Contributing

**English** | [한국어](../ko/contributing.md)

This page is for people who change the harness itself. It restates the rules in `AGENTS.md`, which is what agents working in this repository read, and adds the reasons and the tool list. For the design behind the layout, see [Architecture](architecture.md).

## What ships and what does not

- Only `plugins/kein-legacy/` (the `kein-legacy` plugin) and `plugins/kein-findings/` (the `kein-findings` plugin) are installed. `agents/`, `dev/`, `docs/` and `.agents/` are not shipped. Whatever the harness uses while it runs goes in `plugins/kein-legacy/`, and whatever builds and checks the harness goes in `dev/`.
- `plugins/kein-legacy/bin/` holds `ocs` and nothing else. Every file there goes on the Bash PATH in every project where the plugin is enabled.
- A new `ocs` subcommand is an executable at `plugins/kein-legacy/libexec/ocs-<name>`. Its first `#:` comment line becomes its summary in `ocs help`. Code shared by more than one subcommand goes in `plugins/kein-legacy/libexec/lib/`.
- A development command is an executable at `dev/libexec/<name>`, run as `dev/kein-dev <name>`. Nothing under `ocs` references `dev/`.

## Changing a role

A role is one file, `agents/<role>.md`, with the frontmatter fields `description`, `tier` and `sandbox_mode`, then the prompt body. Edit that file, frontmatter included. `plugins/kein-legacy/agents/` and `plugins/kein-legacy/agents.json` are render output, so do not edit them by hand.

After an edit:

```sh
dev/kein-dev render-agents
dev/kein-dev check-agents
```

`render-agents` regenerates the rendered subagents and the manifest. `check-agents` re-renders into a scratch directory and diffs against the committed copy, and fails on drift. See [Architecture](architecture.md#the-role-library-and-the-render) for why there is no recorded hash.

Do not write a model name in prompt prose. The model comes from the role's `tier` in the frontmatter. A role is limited to the frontmatter keys `description`, `tier` and `sandbox_mode`, each given exactly once. The tier's models and efforts, and a role's own effort, are in `plugins/kein-legacy/libexec/lib/tiers.sh` and not in the role file, and `render-agents` refuses an `effort:` line there.

## State and records

- Run state and work products go under the directory that `ocs state-dir` prints, `.agents/kein/`. `runs/` is transient. `requirements/`, `plans/` and `handoff/` are records that are kept.
- `.agents/kein/reports/` collects one `<run name>.md` per `ocs team` worker run, and reports that sessions in other projects leave in the harness. If the reports cause trouble, for example by moving the fingerprint of a run executing in this checkout or by making `git status` dirty, put that directory in `.gitignore`. Under `.agents/`, the `.gitignore` today excludes only `.agents/kein/runs/`.
- Documents that agents keep reading go in `.agents/docs/`. Documents that people read about 1.x, such as this one, go in `plugins/kein-legacy/docs/`. The English source is in `en/` and the Korean translation is at the same relative path under `ko/`, and `README.md` pairs with `README.ko.md` the same way. When you change one side, change the other in the same commit.
- Measurement results for a skill go in `.agents/docs/skills/<skill>/YYMMDD-<topic>.md`. Deferred work goes in `open.md` in the same folder, or in `.agents/docs/open-threads.md` when it belongs to no skill. When an item closes, move it to `closed.md` in the same folder or to `.agents/docs/closed-threads.md`, and do not delete it.

## Changing a skill or a prompt

Decide whether a rule should exist with `/kein-legacy:deliberate`. It reaches a verdict and edits nothing, and the edit happens afterwards under the standing-prompt rule, the `kein-legacy:standing-prompt` skill, which governs how any agent instruction file is written. A rule that describes how you want an agent to work gets no staleness signal, so adding one needs a moment of resistance and removing one needs evidence.

A project skill, `/sharpen`, decides from evidence whether a skill or prompt should change, and produces a verdict, not an edit.

`kein-dev bump-version` refuses to release while a kein skill is not classified in `plugins/kein-legacy/hooks/spawn-guard.py` as dispatching or non-dispatching, so a new skill must be classified there. `dev/kein-dev check-spawn-guard` fails on the same condition.

## Evaluations

Run an evaluation case with:

```sh
dev/kein-dev eval --case <name>
```

Cases are in `dev/eval/cases/<name>/`. A case holds a `case.yaml`, a fixture, graders and a self-test with known-good and known-bad artifacts. `--self-test` proves the deterministic graders still detect their target without launching an arm, and `--judge` with it also checks the model-judged graders. `--variant NAME=GITREF` defines an arm as the harness at a commit, for comparing two versions of a prompt, and `--runs` sets the replicates per arm. Run `dev/kein-dev eval --help` for the rest.

Eval run directories are created in the hub's `../eval/`, which is outside the repository (`KEIN_EVAL_ROOT` moves it). They must be outside because Claude Code reads every `CLAUDE.md` from a working directory up to the filesystem root, so a run directory inside the repository would put this repository's `CLAUDE.md` into every arm. If a `CLAUDE.md` exists in the hub or above it, eval refuses to run.

## Development commands

`dev/kein-dev help` lists these. Each purpose below is summarized from the first `#:` line of the command's file in `dev/libexec/`, and the full line is in `dev/kein-dev help`. Commands whose name starts with `check-` exit non-zero on failure. `check-execute-state`, `check-flow`, `check-fsd-flow`, `check-fsd-hooks`, `check-fsd-state` and `check-toss` take `--list` to list their sections and `--only <name>[,<name>...]` to run only some of them.

| Command | Purpose |
| :--- | :--- |
| `bump-version` | Move the version in one plugin's `plugin.json`: a 1.x version goes to `plugins/kein-legacy/`, a 2.x version to `plugins/kein/`. Refuses when that plugin's check (`check-spawn-guard` or `check-kein`) fails, and on any branch but `dev`. |
| `check-agents` | Fail when the rendered agents have drifted from the role library. |
| `check-bg-shell-watch` | Feed the background-shell watcher synthetic start and Stop payloads and fail if its notices move. |
| `check-cleanroom` | Check that `ocs cleanroom` and `ocs ask --confine` refuse what would widen them and launch with the profile. macOS only; no model is called. |
| `check-codex-git-sandbox` | Measure that a Codex worker cannot change git state under the sandbox `ocs team` launches it in, in a plain checkout and in a worktree. |
| `check-codex-vanilla` | Render what a Codex lane sees under `codex_vanilla_args` and fail if the operator's plugins, apps, MCP servers or memories still reach it. |
| `check-eval-launch` | Prove an arm's command line carries exactly what the run asked for and nothing by default. |
| `check-eval-retire` | Prove a finished eval run drops its scaffolding and keeps every transcript. |
| `check-execute-state` | Prove the execute state machine derives what it can and still refuses a stale candidate. |
| `check-findings` | Feed the findings checker a clean store and one store per violation, and fail if the `kein-findings` tree stops holding to its rules: `bin/` holds only `findings`, no file in the plugin mentions `ocs`, `CLAUDE_PLUGIN_ROOT` or a personal path, and `marketplace.json` carries no `version` field. |
| `check-flow` | Prove the flow-pointer helper that a ralplan or execute run uses to join its fsd run behaves as specified. |
| `check-fsd-flow` | Drive fsd's close, halt, resume, guard, attach and enter over ralplan and execute runs that joined the flow by their own pointer or were pinned by hand. |
| `check-fsd-hooks` | Feed fsd's stage-transition hook synthetic Stop, PreToolUse and PostToolUse JSON against fixture states, and fail if a listed case stops holding. |
| `check-fsd-state` | Drive the fsd state machine through real fixture states and fail if any invariant stops holding. |
| `check-git-guard` | Feed the git guard the worker calls it must refuse and the ones it must not, and fail if either side moved. |
| `check-lane-guard` | Feed the lane guard the reviewer calls it must refuse and the ones it must not, and fail if either side moved. |
| `check-ocs-launch` | Check what `ocs ask` and `ocs team --check` would launch for each tier, under stub `codex`, `orca` and `agy`. No model is called. |
| `check-paralplan-state` | Drive the paralplan board, its toss gate with footprints and its merge record under a stub `orca`, and fail if a board write is lost, a refusal changes its exit code or a quoted command line stops parsing. |
| `check-prompt-layers` | Run the prompt-layer hook for the lead and the worker under each entrypoint and override, and fail if a prompt reaches a session it must not or misses one it must. |
| `check-ralplan-state` | Drive a full RALPLAN run through the state machine and fail if any invariant stopped holding. |
| `check-spawn-guard` | Feed the spawn guard the worker calls it must refuse and the ones it must not, and fail if either side moved. |
| `check-stage-flags` | Fail when fsd's `STAGE_FLAGS` table, its `STAGE_FLAG_ALIASES` and the `argument-hint` lines of interview, ralplan, execute and fsd disagree on which stage takes which flag or what value it takes. |
| `check-standing-prompt-guard` | Feed the standing-prompt guard the edits of instruction files it must refuse until the agent has invoked the `kein-legacy:standing-prompt` skill and the ones it must not, each agent keyed on its own, and fail if either side moved. |
| `check-toss` | Drive `toss.sh` through its modes, bundled flags, refusals, the ralplan-then-execute chain, `--in` and `ocs report-back` under a stub orca, and fail if any of them stops holding. |
| `check-waiver-lock` | Feed the waiver lock the typed lines that open it and the Bash calls it must refuse, and fail if either side moved. |
| `eval` | Run an A/B evaluation of skill variants against a pinned fixture, or a graded case with `--case`. |
| `render-agents` | Render the canonical role library into a vendor's agent definitions. |

The three roots that `kein-dev` exports (`KEIN_ROOT`, `KEIN_REPO_ROOT`, `KEIN_DEV_ROOT`) are explained in [Architecture](architecture.md#the-three-roots). The `check-codex-*` commands print that nothing was measured and exit 0 when `codex` is not installed.

## Development environment variables

These variables are read by the development tools only.

| Variable | Effect |
| :--- | :--- |
| `KEIN_ROLE_LIBRARY` | Points `render-agents` at a role library other than this checkout's `agents/`. `eval` sets it so a `--variant` arm renders from the role prompts of its own commit. |
| `KEIN_ROLE_MANIFEST` | Makes `render-agents` read a separate manifest file instead of the role frontmatter, for a commit from before the frontmatter held those fields. |
| `KEIN_TIER_MODEL` | Makes `render-agents` map every tier to one Claude model, so a differential evaluation does not differ by model as well as by skill. |
| `KEIN_TIER_EFFORT` | Makes `render-agents` give every role one effort level, or with `session` none, so every subagent takes the lead's level. `eval` sets `session` beside `KEIN_TIER_MODEL`. |
| `KEIN_AUTOCOMPACT_WINDOW` | When set, replaces `CLAUDE_AUTOCOMPACT_WINDOW` for `render-agents`, and set empty renders no `autoCompactWindow` line. `eval` sets it empty, so no role carries a cap the control arm's subagents lack. |
| `KEIN_EVAL_ROOT` | Moves the eval run directories from the default `../eval`. |

Nothing else should set them. The derived roots `KEIN_REPO_ROOT` and `KEIN_DEV_ROOT` are exported by `kein-dev` itself.

## Validation

```sh
claude plugin validate plugin                     # kein manifest
claude plugin validate plugins/kein-findings            # kein-findings manifest
dev/kein-dev check-agents                         # rendered agents match the role library
dev/kein-dev check-findings                       # findings checker and kein-findings tree
```

The manifests are validated without `--strict`. Its extra warnings are about publishing on claude.ai (no files in `bin/`, an icon, a privacy policy URL); this plugin ships `ocs` in `bin/` on purpose and is installed from its marketplace, so `--strict` would fail on every tree.

Run the `check-*` commands that cover what you changed.

## Commits

Write the message as a conventional prefix followed by a sentence that says what changed, for example `feat(execute): ...`.

In this repository, an agent commits once a unit of work has been verified and does not wait to be asked. Work happens on the `dev` branch, and an agent may push `dev` once its commits are verified. `main` is the branch marketplace installs read, so it moves only when the `bump-version` skill fast-forwards it to `dev` on release; nothing is committed to `main` directly.

## Releasing

Raise the version with the `bump-version` skill. Its script `.claude/skills/bump-version/scripts/release.sh` runs in two steps around the release notes: `prepare <new-version>` runs `dev/kein-dev bump-version <new-version>`, which updates the `plugin.json` of `plugins/kein-legacy/` for a 1.x version or `plugins/kein/` for a 2.x version, the only place a version is written. `prepare` refuses a plugin that `.claude-plugin/marketplace.json` does not list. The command refuses to run on any branch but `dev`. `prepare` then commits the manifest on `dev` as `chore: <new-version>`, and `publish <new-version>` pushes `dev`, fast-forwards `origin/main` to it, tags `v<new-version>` on the bump commit, and publishes a GitHub release, marked as a prerelease for a version such as `2.0.0-beta.2`. If `main` holds a commit `dev` lacks, the fast-forward is refused and the skill stops rather than force-pushing. The `kein-findings` plugin carries its own version in `plugins/kein-findings/.claude-plugin/plugin.json`, which `bump-version` does not touch.

Marketplace installs only receive new commits once the version string has moved. See [The version trap](architecture.md#the-version-trap).
