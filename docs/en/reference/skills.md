# Skills

**English** | [한국어](../../ko/reference/skills.md)

The harness ships fifteen skills: fourteen in the `kein` plugin (`plugin/skills/`) and one in the `kein-findings` plugin (`plugin-findings/skills/`). This page lists each one with how to invoke it, what it does, and what it writes. For the commands the skills call, see the [CLI reference](cli.md). For the roles they dispatch, see the [agents reference](agents.md).

A skill is invoked as `/<plugin>:<name>`, so the `kein` skills are `/kein:<name>` and the findings skill is `/kein-findings:findings`. Two kinds of skill exist. A model-invocable skill can be loaded by Claude on its own when its `description` matches the work. A user-only skill sets `disable-model-invocation: true` in its frontmatter, so it runs only when you type its slash command.

Paths such as `requirements/` and `plans/` below are relative to the state directory that `ocs state-dir` prints, which is `<repo>/.agents/kein/`. See [Configuration](configuration.md#state-directory) for the full layout.

## Summary

| Skill | Invocation | Argument hint | Invoked by | Writes |
| :--- | :--- | :--- | :--- | :--- |
| [deliberate](#deliberate) | `/kein:deliberate` | `<rule to add \| file or skill to audit>` | model or user | nothing |
| [dispatch](#dispatch) | `/kein:dispatch` | `[ask \| team \| model]` | model or user | nothing |
| [execute](#execute) | `/kein:execute` | `[plan path or task brief] [--reviewer claude\|codex] [--executor claude\|codex\|lead] [--primed] [--max-rounds <n>]` | model or user | run state under `runs/execute/`, plus the code changes themselves |
| [findings](#findings) | `/kein-findings:findings` | none | model or user | a finding file in the findings root, when recording |
| [fsd](#fsd) | `/kein:fsd` | `<idea \| requirements path \| plan path> [--reviewer claude\|codex] [--planner codex] [--executor claude\|codex\|lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']` | user only | run state under `runs/fsd/`, a retrospective under `retros/`, and everything its stages write |
| [fsd-handoff](#fsd-handoff) | `/kein:fsd-handoff` | `<requirements or plan path> [worktree name] [fsd flags]` | user only | a new Orca worktree, `requirements/` when given only an idea, and the document's `fsd-flags:` line when given fsd flags |
| [handoff](#handoff) | `/kein:handoff` | `What will the next session be used for?` | user only | `handoff/YYMMDD-<slug>.md` |
| [instructions](#instructions) | `/kein:instructions` | `[--check [path]]` | model or user | `AGENTS.md` and `CLAUDE.md`; with `--check`, nothing |
| [interview](#interview) | `/kein:interview` | `[idea or problem to clarify]` | model or user | a ledger under `runs/interview/`, and `requirements/YYMMDD-<slug>.md` |
| [onboard](#onboard) | `/kein:onboard` | `[status \| apply \| remove] [--step python\|rules\|hud] [--hud-segments LIST]` | user only | four places on the machine; see below |
| [ping](#ping) | `/kein:ping` | none | user only | nothing |
| [plan](#plan) | `/kein:plan` | `<what to plan> [--planner codex]` | model or user | `plans/<slug>.md` |
| [ralplan](#ralplan) | `/kein:ralplan` | `[what to plan] [--reviewer claude\|codex] [--planner codex] [--primed] [--max-rounds <n>]` | model or user | `plans/<slug>.md`, and run state under `runs/ralplan/` |
| [research](#research) | `/kein:research` | `<what to find out>` | model or user | `research/<YYMMDD>-<slug>.md` |
| [role-prompts](#role-prompts) | `/kein:role-prompts` | `[lead \| worker]` | model or user | nothing |

## deliberate

`/kein:deliberate <rule to add | file or skill to audit>`

Decides whether a rule should exist in a standing prompt or a skill. It has two modes: before a rule is added, and after, when the rules already in a prompt are being re-argued. Both modes handle addition and removal, and each ends in a verdict with the evidence that settled it.

It writes nothing. Someone carries the verdict out afterwards, under the standing-prompt rule that governs how a line is written. See [Contributing](../contributing.md) for when to use it.

## dispatch

`/kein:dispatch [ask | team | model]`

Guidance for handing work to another vendor's CLI. It covers when to use `ocs ask` (one read-only question or review) and when to use `ocs team` (a supervised, write-capable worker), the flags that matter, the cautions (`ask` injects no repository instructions, a Codex worker cannot commit, stash or check out, and a worker from another vendor gets only the user-wide and project worker prompts), and how a worker's model is chosen from the role's tier.

It writes nothing.

## execute

`/kein:execute [plan path or task brief] [--reviewer claude|codex] [--executor claude|codex|lead] [--primed] [--max-rounds <n>]`

A lead-owned loop that carries a bounded code change or an executable plan through implementation, verification, independent review, correction and a whole-change final audit. The entry gate is executability, not approval status: an approved plan, a draft plan or a bounded brief all qualify when they need no invented material decision.

For each task the lead seals the task's scope, dispatches one `kein:executor`, records the executor's fresh self-verification, then runs at least one independent reviewer chosen by risk. A `BLOCK` verdict opens a correction round and the next review is blind. `--reviewer` and `--executor claude|codex` name another vendor for a lane. `--executor lead` is not a vendor: it lets the lead implement a task itself, citing files in the task's scope that it read, or delegate the task to `kein:executor`, and it does not combine with `--executor codex`, since `--executor` takes one value. Review stays independent either way. `--primed` lets a correction go back to the reviewer that blocked it. `--max-rounds` caps review rounds. The state machine is `ocs state execute`.

It writes run state under `runs/execute/`, and the executor, or under `--executor lead` the lead for a task it took itself, changes the code under review. It does not invoke `ralplan`.

## findings

`/kein-findings:findings`

Part of the separate `kein-findings` plugin. Before the agent answers, decides or designs on a belief about how an agent runtime behaves (Claude Code, Codex, Orca, subagents, hooks, sandboxes), the skill runs `findings list` and reads only the recorded measurements that bear on the question. When none is recorded, or no findings root exists, it says nothing about findings. A finding is evidence only for the versions it names.

The skill also records a new measurement. It writes `$(findings where)/YYMMDD-<slug>.md` in the fixed format that `findings check` enforces. See the [CLI reference](cli.md#findings) for the command and [Configuration](configuration.md#environment-variables) for the findings root.

## fsd

`/kein:fsd <idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex] [--executor claude|codex|lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']` (user only)

"Full self-driving". The user takes part twice: in the interview and its approval at the front, and in the final summary at the end. Between those, the flow runs `interview`, then `ralplan`, then `execute`, adds a closeout, and asks the user nothing. A decision it cannot take safely is recorded as an assumption or a parked question and arrives in the final message.

The entry stage depends on the input: an idea starts at `interview`, approved requirements at `ralplan`, an approved plan at `execute`. The flow's state is `ocs state fsd`, and a run whose questions were answered is continued with `ocs state fsd resume`.

The flags are ralplan's and execute's own. `--reviewer`, `--primed` and `--max-rounds` are taken by both stages, `--planner` only by ralplan and `--executor` only by execute. A flag written once goes to every stage that takes it, and `--ralplan '<flags>'` or `--execute '<flags>'` gives one stage its own value, which wins over the shared flag for that stage. For example, `--reviewer codex --ralplan '--reviewer claude,codex'` gives ralplan `claude,codex` and execute `codex`. The flags can also be written in one `fsd-flags: <flags>` line, above the first `##` heading of the document the input names (below `Date:` in requirements, below `Status:` in a plan). The line is read whenever the input names an existing file: a requirements or plan document, or an idea written to a file. An idea given as text has no document, so its flags come from the command line only. When both sources name a flag, the command line, which is read after the document, wins one flag at a time, in this order: command-line override, command-line shared flag, document override, document shared flag. The flags are resolved once, at the start of the run, and recorded in the run state; editing the document's line afterwards changes nothing. From then on each stage's invocation carries that stage's flags. `start` refuses a name no stage takes, flags it cannot parse and a value outside what that flag takes (such as `--max-rounds 0` or `--planner claude`), and it checks values for both stages whether or not the run runs them. Whether a reviewer list makes sense, for example a ralplan list whose lanes are all `:advisory`, is left to the stage. A known flag that only a stage this run does not run would take is dropped, as is a `--<stage>` override for such a stage, and `start` prints a one-line notice on stderr.

The skill arms its own hooks while it runs. They sit in its `SKILL.md` frontmatter, not in `hooks.json`: a Stop hook, a PreToolUse hook on `Write|Edit|MultiEdit|NotebookEdit`, and PostToolUse hooks on `Skill` and `Bash`. They catch a stage transition that was announced but not taken and keep a turn from ending while the run is live. See [Configuration](configuration.md#hooks) and the off-switch for these hooks.

It writes run state under `runs/fsd/`, a retrospective that `close` moves to `retros/`, and whatever its stages write (requirements, plans, run state of the stages). Closeout also records proposed lines for `AGENTS.md` as lessons in the run state; it never edits `AGENTS.md` itself.

## fsd-handoff

`/kein:fsd-handoff <requirements or plan path> [worktree name] [fsd flags]` (user only)

Starts `/kein:fsd` on a requirements or plan document in a new Orca worktree, then stops without waiting for the run. It needs Orca installed and running, and it checks with `ocs doctor` first. It creates the worktree with `orca worktree create`, copies the document to the same repository-relative path there (the new worktree branches from the repository's base, so an uncommitted document would otherwise be missing), and launches a Claude session with the one-line prompt `/kein:fsd <path>`. Flags for the run are written into the document as its `fsd-flags:` line before it is copied, so the copy carries them, and not into the prompt, because the launched session sees only the path. Given only an idea, it first writes the idea to `requirements/YYMMDD-<slug>.md`.

It reports the worktree path, the agent handle and the prompt outcome. When the user asks to run in this checkout instead, it skips the worktree creation and launches with `--worktree active`; this session must then leave the checkout alone while the run lives, because a worktree holds one open fsd run and one writer.

## handoff

`/kein:handoff <what the next session will be used for>` (user only)

Summarizes the current conversation into a document that a fresh agent can continue from. It references existing specs, plans, issues, commits and diffs by path or URL instead of copying them, and redacts secrets and personal information. Any argument is taken as a description of what the next session will focus on.

It writes `handoff/YYMMDD-<slug>.md` under the state directory, so the next agent finds it whichever vendor it runs under.

## instructions

`/kein:instructions [--check [path]]`

Without `--check`, it writes a repository's agent instructions into `AGENTS.md`, with `CLAUDE.md` as the single line `@AGENTS.md`. Claude Code reads `CLAUDE.md` and imports `AGENTS.md` through that line, while Codex and other vendors read `AGENTS.md` directly. It settles the two files first (moving an existing `CLAUDE.md` into `AGENTS.md` when only that one has content, and asking the user when both do), inspects the repository before asking, asks one question at a time about what inspection could not establish, and writes the answers under the standing-prompt rule.

With `--check`, it reviews an instruction file against the standing-prompt rule and reports findings, each with the clause it fails and the change it would make. It edits nothing during review. A path is reviewed only when it matches the `paths:` list in the rule's frontmatter.

## interview

`/kein:interview [idea or problem to clarify]`

Turns a free-form idea into a requirements document whose material decisions are explicit. It asks at most one question per message, asks only what a repository inspection cannot answer, pressure-tests an answer only when a material decision rests on an assumption, and asks for one consolidated approval before marking the document `Approved`. It does not plan, implement or commit.

It writes an active ledger at `runs/interview/<YYMMDD-HHMMSS>-<slug>/ledger.md`, which lets any vendor resume an interrupted interview, and the requirements document at `requirements/YYMMDD-<slug>.md`, unless the target project has its own convention for requirements documents. `ocs validate interview requirements|ledger <path>` checks the two artifacts.

## onboard

`/kein:onboard [status | apply | remove] [--step python|rules|hud] [--hud-segments LIST]` (user only)

Sets up a machine for the harness through `scripts/onboard.sh`. It has three steps, and each is idempotent:

- `python` checks that a `python3` of version 3.9 or newer is on PATH, and installs nothing. The harness's Python hooks (the prompt layers, the git guard, the spawn guard and the background-shell watcher) fail silently without it, so a `blocked` result comes with install guidance.
- `rules` links the standing-prompt rule into the config home, so Claude Code reads it in every project.
- `hud` puts a statusline HUD in front of Orca's and arms the plugin's already-registered `UserPromptSubmit` hook, which keeps the HUD there (the marker file `hud-enabled` is what arms it). The segments are `model`, `project`, `git`, `ctx`, `5h` and `wk`. `--hud-segments model,project,ctx,wk` selects which appear; the order is fixed. The skill asks the user which segments they want before the first `apply` of this step.

`status` prints what is in place and is the first thing the skill runs. `remove` takes the setup out and leaves the plugin enabled; removing the `rules` step takes more than onboarding added, so it refuses without `--yes`.

It writes four places, and `~/.claude/settings.json` is never one of them. `<config home>` is `$CLAUDE_CONFIG_DIR`, else `~/.claude`.

| Location | Content |
| :--- | :--- |
| `<config home>/rules/kein-standing-prompt.md` | a symlink to the plugin's `prompts/standing-prompt.md` |
| `<config home>/kein/hud.json` | the HUD segments the user chose, written only when `--hud-segments` is given |
| `<config home>/kein/onboard/` | the marker that arms the hook, the resolved plugin path, and a backup of Orca's statusline script |
| `~/.orca/agent-hooks/claude-statusline.sh` | a block prepended in front of Orca's own relay |

The last file is Orca's, and Orca rewrites it at every launch. The plugin's `UserPromptSubmit` hook puts the block back within one message, so the HUD appears at the next prompt after `apply`.

## ping

`/kein:ping` (user only)

Replies with exactly one line, `kein: pong (skills-dir, loaded in place)`, to confirm that the harness is loaded in the session. The reply text is fixed in the skill. It writes nothing.

## plan

`/kein:plan <what to plan> [--planner codex]`

Produces one implementation plan as a durable artifact. The lead resolves the path and bounds what Planner may touch; a fresh `kein:planner` writes the plan against the plan template; the lead validates the result against that template and reports the path. Planner may write only the plan artifact. The lead sizes the planning effort to the work and says which size it chose.

`--planner codex` runs Planner through `ocs team codex --agent planner`, because `ocs ask` is read-only and refuses a role that writes. In that case the skill also confirms that `git status` shows nothing changed but the plan.

It writes `plans/<slug>.md`, or follows the project's own convention for plan artifacts when it has one. The plan starts with `Status: Draft`.

## ralplan

`/kein:ralplan [what to plan] [--reviewer claude|codex] [--planner codex] [--primed] [--max-rounds <n>]`

`/kein:plan` under a consensus gate. Planner owns the plan prose, the lead owns the workflow state, and a fresh Architect and a fresh Critic independently decide whether the complete current plan is safe and specific enough to approve. Use it when the gate could actually return `BLOCK`, such as when the architecture is contested or a wrong plan is expensive to discover late. A gate that cannot fail only adds rounds, and `/kein:plan` alone produces the same artifact without them.

Each official round dispatches new `kein:planner`, `kein:architect` and `kein:critic` agents, with the two blind reviewers in one message so they run concurrently. `--primed` lets a `BLOCK` correction go back to the reviewer that raised it. Without `--max-rounds`, about five unsuccessful rounds is a diagnostic trigger and not a limit. The skill ends with an approved plan or an explicit unapproved state, and it grants no execution authority. The state machine is `ocs state ralplan`.

It writes `plans/<slug>.md` and run state under `runs/ralplan/`.

## research

`/kein:research <what to find out>`

Answers a question that needs sources outside what is already known, and leaves a cited artifact. It starts by establishing a method (which sources, in which lanes) and then runs a blind-spot audit on the results. There are three lanes, cut by what each source cannot see: what is specified (official documentation, references, papers), what happened (code, commit history, issues, the repository), and what is said (discussion, news, blogs). A next round opens only when the audit names both a blind spot and a lane that can fill it.

The lead is the only author. The documentation lane goes to `kein:document-specialist` and the audit goes to `kein:critic`; the lead runs the other lanes itself. A run that sends a lane to another vendor runs those lanes one after another.

It writes `research/<YYMMDD>-<slug>.md`, or follows the project's own convention for research documents when it has one. A generic `docs/` tree does not count as that convention.

## role-prompts

`/kein:role-prompts [lead | worker]`

Explains where the lead's and the worker's standing prompts come from, where a user-wide or project rule for a role belongs, and which prompt is in effect in a session. The three files are joined in order: the plugin's base prompt (`plugin/prompts/<role>.md`), then `~/.agents/kein/prompts/<role>.md`, then `<project>/.agents/kein/prompts/<role>.md`. The last two are optional. `KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` replace the base prompt or, set to `none`, turn off all of that role's prompts. See [Configuration](configuration.md#prompt-layers).

It writes nothing.
