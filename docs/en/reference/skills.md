# Skills

**English** | [한국어](../../ko/reference/skills.md)

The harness ships twenty-one skills: twenty in the `kein` plugin (`plugin/skills/`) and one in the `kein-findings` plugin (`plugin-findings/skills/`). This page lists each one with how to invoke it, what it does, and what it writes. For the commands the skills call, see the [CLI reference](cli.md). For the roles they dispatch, see the [agents reference](agents.md).

A skill is invoked as `/<plugin>:<name>`, so the `kein` skills are `/kein:<name>` and the findings skill is `/kein-findings:findings`. Two kinds of skill exist. A model-invocable skill can be loaded by Claude on its own when its `description` matches the work. A user-only skill sets `disable-model-invocation: true` in its frontmatter, so it runs only when you type its slash command.

Paths such as `requirements/` and `plans/` below are relative to the state directory that `ocs state-dir` prints, which is `<repo>/.agents/kein/`. See [Configuration](configuration.md#state-directory) for the full layout.

## Summary

| Skill | Invocation | Argument hint | Invoked by | Writes |
| :--- | :--- | :--- | :--- | :--- |
| [cancel](#cancel) | `/kein:cancel` | `[<reason>] \| --complete <reason>` | user only | nothing of its own beyond the plan a ralplan complete mode edits; the runs it ends or closes are written by their own `abort`, `approve`, `fix` and `close` commands, and the waiver lock's one-shot token goes under `runs/cancel/` |
| [cleanroom](#cleanroom) | `/kein:cleanroom` | `<what to run> [claude \| codex]` | model or user | a folder per session, and launcher state under `~/.cache/cleanroom/` |
| [deliberate](#deliberate) | `/kein:deliberate` | `<rule to check \| file or skill whose rules to check one by one>` | model or user | nothing |
| [diagnose](#diagnose) | `/kein:diagnose` | `<symptom>` | model or user | a scratch folder under `runs/diagnose/` and, when the reproduction is a test, that test in the repository's test tree; both stay when it ends, and once the chosen path finishes the folder is deleted and the test deleted or promoted to the regression test |
| [execute](#execute) | `/kein:execute` | `[plan path or task brief] [--reviewer claude\|codex] [--executor claude\|codex\|lead] [--lead] [--primed] [--max-rounds <n>]` | model or user | run state under `runs/execute/`, plus the code changes themselves |
| [findings](#findings) | `/kein-findings:findings` | none | model or user | a finding file in the findings root, when recording |
| [fsd](#fsd) | `/kein:fsd` | `<idea \| requirements path \| plan path> [--reviewer claude\|codex] [--planner codex\|lead] [--executor claude\|codex\|lead] [--lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']` | user only | run state under `runs/fsd/`, a retrospective under `retros/`, and everything its stages write |
| [generate-verify-skill](#generate-verify-skill) | `/kein:generate-verify-skill` | `[maintain] [<app>]` | user only | `.claude/skills/verify-<app>/` in the project, an ignored evidence location, and a `.gitignore` line for it when needed |
| [guide](#guide) | `/kein:guide` | `[dispatch \| model \| prompts \| skills \| <skill name>]` | model or user | nothing |
| [handoff](#handoff) | `/kein:handoff` | `What will the next session be used for?` | user only | `handoff/YYMMDD-<slug>.md` |
| [instructions](#instructions) | `/kein:instructions` | `[--check [path]]` | model or user | `AGENTS.md` and `CLAUDE.md`; with `--check`, nothing |
| [interview](#interview) | `/kein:interview` | `[idea or problem to clarify]` | model or user | a ledger under `runs/interview/`, and `requirements/YYMMDD-<slug>.md` |
| [onboard](#onboard) | `/kein:onboard` | `[status \| apply \| remove] [--step python\|hud\|prompts\|findings] [--hud-hook on\|off] [--hud-segments LIST] [--prompts lead,worker]` | user only | four places on the machine; see below |
| [paralplan](#paralplan) | `/kein:paralplan` | `[<requirements path \| topic> ...] [--reviewer claude\|codex[,...]] [--planner codex\|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']` | user only | board state under `runs/paralplan/`, `requirements/YYMMDD-<slug>.md` for each topic, and what the runs it starts write (`plans/<slug>.md`, `runs/ralplan/`, the worktrees it tosses to) |
| [ping](#ping) | `/kein:ping` | none | user only | nothing |
| [plan](#plan) | `/kein:plan` | `<what to plan> [--planner codex\|lead]` | model or user | `plans/<slug>.md` |
| [ralplan](#ralplan) | `/kein:ralplan` | `[what to plan] [--reviewer claude\|codex] [--planner codex\|lead] [--lead] [--primed] [--max-rounds <n>]` | model or user | `plans/<slug>.md`, and run state under `runs/ralplan/` |
| [research](#research) | `/kein:research` | `<what to find out>` | model or user | `research/<YYMMDD>-<slug>.md` |
| [review](#review) | `/kein:review` | `[#<n> \| <PR URL> \| issue <n> \| deps [<pkg>\|#<n>] \| ui [<url or route>] \| <path, .patch file or branch/ref>] [--base <ref>] [--head <ref>] [--prove] [--reviewer claude\|codex\|claude,codex] [--run]` | user only | draft files under `runs/review/`, only when a draft is written; posting commands are printed, not run |
| [standing-prompt](#standing-prompt) | `/kein:standing-prompt` | none | model or user | nothing |
| [toss](#toss) | `/kein:toss` | `<requirements or plan path> [-f \| -r \| -x \| -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [worktree name] [flags of the run]` | user only | a new Orca worktree, `requirements/` when `-f` is given only an idea, the document's `fsd-flags:` line when `-f` is given flags or `-l`, its `report-to:` line (in the plan itself under `--in`, `--here` and `--then`), and a `toss-then:` line under `-rx` |

## cancel

`/kein:cancel [<reason>] | --complete <reason>` (user only)

Ends runs that you decided to stop, closes a run that is finished but that `close` will not complete, or closes a ralplan run with its `REVISE` findings applied. The arguments choose the mode: `--complete` as the first word of the arguments, followed by whitespace or nothing, selects complete mode. Arguments that begin with `--complete` in any capitalisation but are not complete mode, such as `--complete=why` or `--completely`, are refused with the correct form and end nothing, because ending runs is terminal. Anything else is a plain reason.

**Plain mode** ends every live `fsd`, `ralplan` and `execute` run of this worktree, children first, and records the reason on each. The reason is the text you typed, and `cancelled by the owner with /kein:cancel` when you typed none, because every `abort` refuses a blank reason. The skill reads the runs under `runs/`, treats a run as live while its lifecycle is nonterminal for its workflow, and says `nothing to cancel` when none is. Before it aborts anything it stops this session's own background subagents whose dispatch prompt names a run being cancelled, and only names any `ocs team` lane that this session launched for such a run, with its run directory, saying that the lane's worktree and report are kept. It never runs `ocs team close`. A subagent or lane that the session cannot link to a run, because the dispatch came before a compaction, from another session, or from a prompt that names no run, is left running and listed as `running, not stopped, link unknown`.

It then ends the runs with the existing `abort` commands. For each live `fsd` run it aborts the joined `execute` child, then the joined `ralplan` child, then the `fsd` run itself, skipping any child that is already terminal. A completed child is never touched, so its receipt keeps its bytes. It then aborts every remaining live `execute` or `ralplan` run in this worktree that no `fsd` run joined, and ends by checking that `ocs state execute check-worktree` reports no occupant. An abort that refuses is reported verbatim and the next run is still ended. Interview ledgers are not ended, because they hold no worktree lock. The report lists each run ended with its previous lifecycle and the reason recorded (in `reason` for `execute` and `ralplan`, in `next_action` for `fsd`), each subagent stopped, each lane named, and each worker left running.

**Complete mode** closes one run of this worktree with a waiver you give by typing it, and it aborts and stops nothing. The reason is required and has no default, because it is the only record of what was waived. The skill first looks for live `execute` and `ralplan` runs, counting a `ralplan` run only while it is active in a review round, since no other can take the waiver, and naming any other: with only an `execute` run live it closes that run as described next, with only a `ralplan` run live it closes that run as described in the paragraph after, with both live it lists them and stops, naming the `abort` that ends the one you do not mean, with a counted `ralplan` run beside any other live `ralplan` run it lists each with its lifecycle and phase and stops, naming the `ocs state ralplan abort` that ends every run but the one to complete, and with neither it says so and stops.

For an `execute` run, complete mode closes a finished run whose final audit no longer binds to the tree, for example because the branch was rebased after the audit. The skill finds the run with `ocs state execute check-worktree`. A worktree with more than one live `execute` run is reported and the skill stops; so is a run whose lifecycle is not `active`, because a blocked or interrupted run is refused with or without the waiver. It then runs a plain `ocs state execute close`, and when that succeeds it says no waiver was needed. Otherwise it reads the refusal, and only when the two final-audit rules are the whole refusal does it run `ocs state execute close <state> --waive-audit '<reason>'`, once. The skill passes the reason single-quoted so that backticks or `$` in it are recorded as typed. Anything else in the refusal (a tree that moved, a missing final verification, a task not accepted) is reported verbatim with the way out, and no waiver is used. The receipt becomes `completed` and carries `audit_waiver`, with the reason and a `waived` list naming the final-audit rules that would have refused. Every other completion rule still applies, including a passing final verification bound to the current tree. A joined `fsd` run is not touched; the skill reports its status and says its closeout follows normally, or, after closing a ralplan run, that its next stage is owed and what `ocs state fsd gap` names.

For a `ralplan` run, in either planner mode, complete mode closes it with the standing `REVISE` findings applied. The run must be in a round every blocking lane has filed, with no blocking ground in it, deferred or not; such a round goes through the ralplan workflow instead. The lead sets the plan's `Status` to `Approved — the owner, by /kein:cancel --complete, <date>`, runs `ocs state ralplan approve <state> --waive-review '<reason>'`, applies each standing `REVISE` finding to the plan itself, records them with `fix`, and runs `close`. The receipt carries `review_waiver` with your reason, so it shows that the fix had no reviewer; this is how a lead-authored plan gets its `REVISE` findings into the text without another round. A finding the lead cannot apply without a decision you have not made stays carried. A round whose filed reports name a blocking ground is refused before anything changes. A run past `block`, whose verdicts `block` cleared, is refused and the skill names the route left: finish the revision, `revised`, then `open`, primed with `--primed` if the run is not primed yet, and with `--max-rounds <higher>` if the run stopped at its bound. A retyped command after an interruption goes on from where the waiver was recorded.

The waiver is locked by the `waiver-lock` hook, which allows `--waive-audit` or `--waive-review` in a Bash command only in a turn that you opened by typing `/kein:cancel --complete <reason>`, and spends that permission on the first call carrying either. The lock applies to the lead too. It is a speed bump and not a boundary: it matches the text of the command. See [Configuration](configuration.md#hooks) for what it does and does not stop.

It writes no file of its own, except that ralplan complete mode has the lead edit the plan's `Status` line and body. The runs it ends and closes are written by their own `abort`, `approve`, `fix` and `close` commands.

## cleanroom

`/kein:cleanroom <what to run> [claude | codex]`

Runs a Claude or Codex session that must not see this machine's existing context: a blind review, an unprimed second opinion, a prompt or skill trial, or a reproduction from given material only. The session runs in a folder of its own through [`ocs cleanroom`](cli.md#ocs-cleanroom), where inherited instructions, skills and memories do not reach it and reads outside the folder are refused. The skill covers what to put in the folder, how to start it, and the audit to run before calling a result blind.

## deliberate

`/kein:deliberate <rule to check | file or skill whose rules to check one by one>`

Checks rules one by one, each to a verdict on whether it should exist in a standing prompt or a skill. It has two modes: a rule that is about to be added, and the rules already in a prompt when they are being re-argued. Both modes handle addition and removal, and each ends in a verdict with the evidence that settled it. A whole file that looks too long, misplaced or repetitive goes to [`/kein:instructions --check`](#instructions) first, which names the rules to bring here.

It writes nothing. Someone carries the verdict out afterwards, under the standing-prompt rule that governs how a line is written. See [Contributing](../contributing.md) for when to use it.

## diagnose

`/kein:diagnose <symptom>`

Finds the root cause of something that is broken, failing, flaky or slower than it was, when neither the error text nor your last change shows the cause. It is not for a failure whose cause the error or the diff already states, and not for why something was built the way it was. It also runs when a fix did not hold, or when a verification or review failure inside a running `execute` or `fsd` task has no visible cause.

The skill is built around a feedback loop: a command that goes red only on this bug and that has already been run once. Building it is the first step, and the lead stops theorizing from the code until it exists. The remaining steps reproduce and shrink the scenario, rank three to five hypotheses with a prediction each, and instrument one variable per probe. The skill ends there, with the cause, the red reproduction and a fix brief in the report and no source changed, and the user chooses whether to fix it here, hand the brief to `/kein:execute`, or leave it; inside a running `execute` or `fsd` task the fix goes to that run instead. When no cause is established, the report carries the remaining hypotheses and the next probe instead of a fix brief. A fix made here gets a regression test that is written first and seen red before any source change. A flaky bug gets a measured reproduction rate and a repeat count for the fix, and a performance symptom gets a threshold and a noise limit before anything is changed. When no loop can be built, a script that a human runs once, or `kein:tracer` over the evidence that remains, takes its place, and otherwise the skill stops and asks. Debug output carries a unique tag, and `check-tags.sh` must find none left in the tree before the run ends. The final report must show the loop and its red output, the regression test's red output (when it ends at the diagnosis, the red of the reproduction it leaves), the cause and the hypothesis that held, the steps skipped, whether an independent review happened, and any step the lead did itself in place of a role.

It writes its scratch (throwaway scripts, harnesses, captures, the `tags` file) in a folder under `runs/diagnose/<slug>`, which it deletes as a whole once the chosen path finishes. When it fixes, it leaves a regression test in the repository's test tree. When the repository forbids adding tests, or no layer fits one, the report says so instead.

## execute

`/kein:execute [plan path or task brief] [--reviewer claude|codex] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>]`

A lead-owned loop that carries a bounded code change or an executable plan through implementation, verification, independent review, correction and a whole-change final audit. The entry gate is executability, not approval status: an approved plan, a draft plan or a bounded brief all qualify when they need no invented material decision.

For each task the lead seals the task's scope, dispatches one `kein:executor`, records the executor's fresh self-verification, then runs at least one independent reviewer chosen by risk. A `BLOCK` verdict opens a correction round and the next review is blind. `--reviewer` and `--executor claude|codex` name another vendor for a lane. `--executor lead` is not a vendor: it lets the lead implement a task itself, citing the files it read, from the task's scope or any file git tracks in the worktree, or delegate the task to `kein:executor` with `--delegated-because <reason>`, which the receipt carries, and it does not combine with `--executor codex`, since `--executor` takes one value. Review stays independent either way. `--primed` lets a new agent of the role that blocked review the corrected result again, never the earlier agent continued: it reviews the whole result, with the earlier findings and the lead's change summary (what was wrong, what changed and where) as history, never as a list of things to check, and its verdict counts. `--max-rounds` caps review rounds. The state machine is `ocs state execute`.

Each review lane files its own report with `ocs state execute file-report`, and the lead reads one line per lane, `<role> <VERDICT> critical=<n>/<b> important=<n>/<b> minor=<n>/<b>`, where `<b>` counts the findings of that severity that block. `review --roles <the roles dispatched>` takes the round's filed reports itself, so a lane's words are never retyped: `--fixed` and `--carried` refer to a finding by `<role>#<index>`, and the executor is handed the reports' paths. `reopen-lane` moves a lane's report aside so the lane can be run again. The `lane-guard` hook keeps a reviewer subagent from reading what other lanes filed; it is a speed bump with named holes, listed in the configuration reference, and a Codex lane is outside it. Reconfirm lanes and final-audit lanes return their text.

It writes run state under `runs/execute/`, where each run's filed reports are under `lane-reports/`, and the executor, or under `--executor lead` (or `--lead`) the lead for a task it took itself, changes the code under review. It does not invoke `ralplan`.

## findings

`/kein-findings:findings`

Part of the separate `kein-findings` plugin. Before the agent answers, decides or designs on a belief about how an agent runtime behaves (Claude Code, Codex, Orca, subagents, hooks, sandboxes), the skill runs `findings list` and reads only the recorded measurements that bear on the question. When none is recorded, or no findings root exists, it says nothing about findings. A finding is evidence only for the versions it names.

The skill also records a new measurement. It writes `$(findings where)/YYMMDD-<slug>.md` in the fixed format that `findings check` enforces. See the [CLI reference](cli.md#findings) for the command and [Configuration](configuration.md#environment-variables) for the findings root.

## fsd

`/kein:fsd <idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex|lead] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']` (user only)

"Full self-driving". The user takes part twice: in the interview and its approval at the front, and in the final summary at the end. Between those, the flow runs `interview`, then `ralplan`, then `execute`, adds a closeout, and asks the user nothing. A decision it cannot take safely is recorded as an assumption or a parked question and arrives in the final message.

The entry stage depends on the input: an idea starts at `interview`, approved requirements at `ralplan`, an approved plan at `execute`. The flow's state is `ocs state fsd`, and a run whose questions were answered is continued with `ocs state fsd resume`.

The flags are ralplan's and execute's own. `--reviewer`, `--primed` and `--max-rounds` are taken by both stages, `--planner` only by ralplan and `--executor` only by execute. A flag written once goes to every stage that takes it, and `--ralplan '<flags>'` or `--execute '<flags>'` gives one stage its own value, which wins over the shared flag for that stage. For example, `--reviewer codex --ralplan '--reviewer claude,codex'` gives ralplan `claude,codex` and execute `codex`. On the command line, the flags go in `start` as `--flags=<text>` or as the words after a `--` that ends its options, and giving both is refused. The flags can also be written in one `fsd-flags: <flags>` line, above the first `##` heading of the document the input names (below `Date:` in requirements, below `Status:` in a plan). The line is read whenever the input names an existing file: a requirements or plan document, or an idea written to a file. An idea given as text has no document, so its flags come from the command line only. When both sources name a flag, the command line, which is read after the document, wins one flag at a time, in this order: command-line override, command-line shared flag, document override, document shared flag. The flags are resolved once, at the start of the run, and recorded in the run state; editing the document's line afterwards changes nothing. From then on each stage's invocation carries that stage's flags. `start` refuses a name no stage takes, flags it cannot parse and a value outside what that flag takes (such as `--max-rounds 0` or `--planner claude`), and it checks values for both stages whether or not the run runs them. Whether a reviewer list makes sense, for example a ralplan list whose lanes are all `:advisory`, is left to the stage. A known flag that only a stage this run does not run would take is dropped, as is a `--<stage>` override for such a stage, and `start` prints a one-line notice on stderr. `--lead` is shorthand for `--planner lead --executor lead`, and inside `--ralplan '<flags>'` or `--execute '<flags>'` for that stage's one; it is refused beside a `--planner` or `--executor` naming another value.

The skill arms its own hooks while it runs. They sit in its `SKILL.md` frontmatter, not in `hooks.json`: a Stop hook, a PreToolUse hook on `Write|Edit|MultiEdit|NotebookEdit`, and PostToolUse hooks on `Skill` and `Bash`. They catch a stage transition that was announced but not taken and keep a turn from ending while a stage transition is owed. The Stop hook is bounded so it can never trap a session: a user turn gets at most 3 blocks, and a block that would repeat the previous one while the run's `state.json` is unchanged is let through, so the hook blocks again once the run moves. See [Configuration](configuration.md#hooks) and the off-switch for these hooks.

It writes run state under `runs/fsd/`, a retrospective that `close` moves to `retros/`, and whatever its stages write (requirements, plans, run state of the stages). Closeout also records proposed lines for `AGENTS.md` as lessons in the run state; it never edits `AGENTS.md` itself.

## generate-verify-skill

`/kein:generate-verify-skill [maintain] [<app>]` (user only)

Generates a project-local skill, `.claude/skills/verify-<app>/`, that launches the repository's app and drives it the way a user does, so that an agent in the middle of a task can see the app work. The reader of the generated skill is an agent that has not seen the conversation, so the skill holds only what that agent needs. `<app>` defaults to the app name the repository gives. Without `maintain`, the skill creates: it reads the repository, writes the skill and a map of the app's features, and drives one feature to prove the skill works. The generated skill carries copies of the helper scripts it needs, so it runs without kein on a colleague's machine or in CI.

A feature is marked proven only after the lead has listed the evidence directory, opened one artifact for each entry point that was driven, and checked the map against the evidence. Changing anything used to launch, drive, capture or clean up a proven feature drops it back to needing proof again. A side-effect check compares what the app left outside its own data directory before and after a run.

`maintain` audits an existing verify skill: it reads the feature map against the source, drives the app live, and fixes what has gone stale. It stops and points to create when no verify skill exists.

The skill does not fix a checkout that will not build or start, and it generates nothing for a repository that is only a library or a mobile app that needs a device, unless a harness to drive it already exists. Tests, CI configuration and product code are never written, and the skill and its workers do not commit. The user is told before the first write to `.claude/skills/verify-<app>/`.

It writes `.claude/skills/verify-<app>/` and an evidence location. When the target is a Git checkout, it also adds one `.gitignore` line for the evidence location if that location is not already ignored. It also writes the side-effect check's marker and list of differences, and throwaway run directories under `$TMPDIR`.

## guide

`/kein:guide [dispatch | model | prompts | skills | <skill name>]`

Answers questions about using the harness itself, from one reference per topic that it reads only when asked. `dispatch` covers handing work to another vendor's CLI: when to use `ocs ask` (one read-only question or review) and when to use `ocs team` (a supervised, write-capable worker), the flags that matter, the cautions (`ask` injects no repository instructions, a Codex worker cannot commit, stash or check out, and a worker from another vendor gets only the user-wide and project worker prompts), and how a worker's model is chosen from the role's tier. `model` adds the tier table and the evidence for choosing a model or effort by hand. `prompts` explains where the lead's and the worker's standing prompts come from, where a user-wide or project rule for a role belongs, and which prompt is in effect in a session: the plugin's base prompt (`plugin/prompts/<role>.md`), then `~/.agents/kein/prompts/<role>.md`, then `<project>/.agents/kein/prompts/<role>.md`, the last two optional, with `KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` replacing the base prompt or, set to `none`, turning off all of that role's prompts (see [Configuration](configuration.md#prompt-layers)). `skills` covers the skills only you can start, which are hidden from the model, one short entry each: what it does, when to reach for it, its arguments and what it needs. A session asked about one of them answers from that catalogue and tells you to type it.

It writes nothing.

## handoff

`/kein:handoff <what the next session will be used for>` (user only)

Summarizes the current conversation into a document that a fresh agent can continue from. It references existing specs, plans, issues, commits and diffs by path or URL instead of copying them, and redacts secrets and personal information. Any argument is taken as a description of what the next session will focus on.

It writes `handoff/YYMMDD-<slug>.md` under the state directory, so the next agent finds it whichever vendor it runs under.

## instructions

`/kein:instructions [--check [path]]`

Without `--check`, it writes a repository's agent instructions into `AGENTS.md`, with `CLAUDE.md` as the single line `@AGENTS.md`. Codex and other vendors read `AGENTS.md` directly. Claude Code reads it directly only when there is no `CLAUDE.md` or `CLAUDE.local.md` and the session supports it, so the import keeps it loaded either way. It settles the two files first (moving an existing `CLAUDE.md` into `AGENTS.md` when only that one has content, and asking the user when both do), inspects the repository before asking, asks one question at a time about what inspection could not establish, and writes the answers under the standing-prompt rule.

With `--check`, it reviews a whole instruction file against the standing-prompt rule and reports findings, each with the clause it fails and the change it would make, then a summary of what to move, reword, merge or cut. A rule whose existence is in question is handed to [`/kein:deliberate`](#deliberate) by name. It edits nothing during review. A path is reviewed only when it matches a glob of `hooks/standing-prompt-paths.txt`, the list of files the rule holds.

## interview

`/kein:interview [idea or problem to clarify]`

Turns a free-form idea into a requirements document whose material decisions are explicit. It asks at most one question per message, asks only what a repository inspection cannot answer, pressure-tests an answer only when a material decision rests on an assumption, and asks for one consolidated approval before marking the document `Approved`. It does not plan, implement or commit. After an `Approved` document its final response names the routes that fit it (`/kein:ralplan` or `/kein:plan`, `/kein:fsd`, `/kein:toss -r` or `-rx`) and says which one fits when one clearly does, but it starts none of them.

It writes an active ledger at `runs/interview/<YYMMDD-HHMMSS>-<slug>/ledger.md`, which lets any vendor resume an interrupted interview, and the requirements document at `requirements/YYMMDD-<slug>.md`, unless the target project has its own convention for requirements documents. `ocs validate interview requirements|ledger <path>` checks the two artifacts.

## onboard

`/kein:onboard [status | apply | remove] [--step python|hud|prompts|findings] [--hud-hook on|off] [--hud-segments LIST] [--prompts lead,worker]` (user only)

Sets up a machine for the harness through `scripts/onboard.sh`. It has four steps, and each is idempotent. `python` and `findings` only check. `hud` and `prompts` write only what the skill's questions, passed to `apply` as flags, ask for.

- `python` checks that a `python3` of version 3.9 or newer is on PATH, and installs nothing. The harness's Python hooks (the prompt layers, the git guard, the spawn guard, the standing-prompt guard and the background-shell watcher) fail silently without it, so a `blocked` result comes with install guidance.
- `findings` runs only when the kein-findings `findings` command is on PATH, and reports the findings root or that there is none. Without that command it prints nothing.
- `hud` puts a statusline HUD in front of Orca's and arms the plugin's already-registered `UserPromptSubmit` hook, which keeps the HUD there (the marker file `hud-enabled` is what arms it). The segments are `model`, `project`, `git`, `ctx`, `5h` and `wk`. `apply` touches the HUD only when it is given `--hud-hook`, `--hud-segments` or `--step hud`; a bare `apply` reports the HUD's state and leaves it, so declining the HUD means leaving those flags out. `--hud-hook on` arms the hook and `--hud-hook off` puts the HUD on once and leaves the marker absent, so Orca strips it at its next launch; `status` reports that state as `once`, and `off` once Orca has stripped it (`apply --step hud` then puts it on once again). `--hud-hook off` on a HUD whose hook is armed disarms the hook and leaves the HUD on once. The answer is kept in the file `hud-hook-off`, so without `--hud-hook` the last answer stands, even after Orca stripped a HUD that was on once; a HUD going in for the first time, with no answer kept, gets the hook armed. `--hud-hook on` clears the kept answer. `--hud-segments model,project,ctx,wk` selects which segments appear; the order is fixed.
- `prompts` creates empty `~/.agents/kein/prompts/lead.md` and `worker.md`, the user-wide [prompt layers](configuration.md#prompt-layers), for the roles named in `--prompts lead,worker`. A file that exists is never overwritten, and `status` reports each as `already`, `empty` (it holds only whitespace, the test the layer readers apply) or `absent`.

The skill starts with `status`, then asks, in one round, about what `status` shows is missing or what the user wants changed, and runs `apply` once with the flags the answers give. It asks whether to put the HUD in (when Orca is present), whether to arm its repair hook, which segments to show, and whether to create each prompt layer that is absent, telling the user what a layer is for and that what goes in it is theirs to write.

`remove` takes the setup out and leaves the plugin enabled. It leaves the prompt layers in place, since they are the user's text (it reports `left` only when a layer file exists). It also clears the kept hook-off answer, and takes out a HUD put on with the hook off the same way as any other. `apply` and `remove` without `--step` also delete a leftover `<config home>/rules/kein-standing-prompt.md` link from earlier versions when it points at a `prompts/standing-prompt.md`, since the standing-prompt rule is now a skill that a hook asks an agent to invoke.

It writes four places, and `~/.claude/settings.json` is never one of them. `<config home>` is `$CLAUDE_CONFIG_DIR`, else `~/.claude`.

| Location | Content |
| :--- | :--- |
| `<config home>/kein/hud.json` | the HUD segments the user chose, written only when `--hud-segments` is given |
| `<config home>/kein/onboard/` | the marker that arms the hook (absent with `--hud-hook off`), the file `hud-hook-off` that keeps that answer, the resolved plugin path, and a backup of Orca's statusline script |
| `~/.orca/agent-hooks/claude-statusline.sh` | a block prepended in front of Orca's own relay |
| `~/.agents/kein/prompts/lead.md`, `worker.md` | empty files, created only for the roles `--prompts` names |

The third file is Orca's, and Orca rewrites it at every launch. With the hook armed, the plugin's `UserPromptSubmit` hook puts the block back within one message, so the HUD appears at the next prompt after `apply`.

## paralplan

`/kein:paralplan [<requirements path | topic> ...] [--reviewer claude|codex[,...]] [--planner codex|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']` (user only)

Several `/kein:ralplan` runs from one lead. The lead stays the one judge of every run: paralplan adds a board and a gate, and no second decision-maker. The board, kept by `ocs state paralplan`, holds only what no ralplan state holds: which plans belong to it, the owner's questions and answers, the Planner handle of each plan, and each toss and merge. A run's lifecycle, phase, round, filed lanes and approval are read from its ralplan state every time `status` runs, so a run cancelled or restarted elsewhere shows on the next `status` with nothing to resynchronise. The skill is user-only because it tosses plans to write-capable sessions in new worktrees, which only you can otherwise start.

A positional argument that names an existing file is a requirements document. Any other positional argument is a topic, which the lead first writes to `requirements/YYMMDD-<slug>.md`. With no argument it resumes the live board of the checkout, reading each tossed run's lifecycle from its worktree or asking it by `orca orchestration send` instead of waiting for mail that a compaction may have lost, and with arguments while a board is live it adds them to that board. The ralplan flags apply to every run the invocation starts, and `--execute '<flags>'` is stored on the board and passed to every toss as execute's flags. There is at most one live board per checkout, and a board is not started while an fsd run of the checkout is live.

Each run starts through the ralplan skill, unchanged. The skill outranks four lines of ralplan and `/kein:plan` and no others: the plan path, in both skills, is the one `paralplan add` printed, `start` gets `--input <requirements path>` and `--no-flow` so a run cannot join an fsd run, and ralplan's and `/kein:plan`'s "Ask the user immediately" lines are replaced by recording the question with `paralplan ask` and putting it to you at the next batch. The brief the lead hands the Planner asks for a `- **scope:**` line of literal paths on each task; a plan without a readable one reaches you at the toss gate.

The lead asks you when no slot has a step the lead can take, meaning every plan waits on lanes, a Planner, a tossed run or you, and it puts every open question in one message numbered `Q<n>` and grouped by plan. With one plan this is ralplan's own rule. Each answer is recorded verbatim, and delivered to the plan's Planner (a subagent by SendMessage, a Codex Planner by `ocs team codex --resume`, the lead by editing the plan, a tossed run by `orca orchestration send`) with the instruction to write it into the plan as an owner ruling. The board marks it delivered, so a compaction loses no answer, and at worst an answer is sent twice.

An approved plan is tossed only once you have confirmed that plan in the conversation, batched with the questions, and the plan is committed first, by you or at your word, since the lead does not commit on its own. A plan git ignores needs no commit and the gate accepts it, unless the project's own instructions tell the lead to commit it. `ocs state paralplan toss` then checks that a completed ralplan run holds the plan's current text, that the plan is committed (or ignored), that `ORCA_TERMINAL_HANDLE` is set so the run can report back, and that every scope line of the plan can be read. A task scope that meets a plan still executing, whether tossed from the board or running in another worktree of the repository, is only a warning: the toss goes through and the board records the overlap. It refuses with exit 2 for the first three and exit 3 for a scope line or an execute state it cannot read, and then runs `toss --execute` and records the worktree, branch and handle. When the exit is 1 and the message says `toss.sh` launched a handle, a worker is already running without a record on the board, so the lead does not toss that plan again and drops the slot or asks you. Your words on what it could not read go in `--owner-ruling` and apply to that one toss. When a tossed run reports it is complete, the lead merges its branch into this checkout's branch, stops and asks you on a conflict, re-runs what the overlapping plans' checks cover on the merged tree when the toss recorded an overlap, then records the merge with `paralplan merged`, which refuses such a slot unless `--verified` says what was re-run and that it passed. A dropped slot's worktree no longer counts in the gate's overlap check, so the lead stops its worker before dropping it. The lead starts more than four runs in flight only when you ask.

It writes the board under `runs/paralplan/`, `requirements/YYMMDD-<slug>.md` for each topic, and whatever the runs it starts write. The commands and the gate are in `plugin/skills/paralplan/references/state-schema.md`.

## ping

`/kein:ping` (user only)

Replies with exactly one line, `kein: pong (skills-dir, loaded in place)`, to confirm that the harness is loaded in the session. The reply text is fixed in the skill. It writes nothing.

## plan

`/kein:plan <what to plan> [--planner codex|lead]`

Produces one implementation plan as a durable artifact. The lead resolves the path and bounds what Planner may touch; a fresh `kein:planner` writes the plan against the plan template; the lead validates the result against that template and reports the path. Planner may write only the plan artifact. The lead sizes the planning effort to the work and says which size it chose.

`--planner codex` runs Planner through `ocs team codex --agent planner`, because `ocs ask` is read-only and refuses a role that writes. In that case the skill also confirms that `git status` shows nothing changed but the plan. `--planner lead` dispatches nobody: the lead writes the plan itself against the template, holding itself to the Planner role.

It writes `plans/<slug>.md`, or follows the project's own convention for plan artifacts when it has one. The plan starts with `Status: Draft`.

## ralplan

`/kein:ralplan [what to plan] [--reviewer claude|codex] [--planner codex|lead] [--lead] [--primed] [--max-rounds <n>]`

`/kein:plan` under a consensus gate. Planner owns the plan prose, the lead owns the workflow state, and a fresh Architect and a fresh Critic independently decide whether the complete current plan is safe and specific enough to approve. Use it when the gate could actually return `BLOCK`, such as when the architecture is contested or a wrong plan is expensive to discover late. A gate that cannot fail only adds rounds, and `/kein:plan` alone produces the same artifact without them.

Each official round dispatches new `kein:planner`, `kein:architect` and `kein:critic` agents, with the two blind reviewers in one message so they run concurrently. `--primed` lets a lane that filed findings, `BLOCK` or `REVISE`, review the revised plan in the next round, as a new agent of the same role and never the earlier one continued: it reviews the whole plan, with the previous round's text and findings as history, and its verdict counts. The lead may add a change summary it wrote (`round-<n>-briefing.md` in the run directory): what was wrong, what changed and where, as history and never as a list of things to check. `open --primed` turns this on partway through a run. Without `--max-rounds`, about five unsuccessful rounds is a diagnostic trigger and not a limit. The skill ends with an approved plan or an explicit unapproved state, and it grants no execution authority. Under `--planner lead` no `kein:planner` is dispatched and the lead writes the plan; deferring a ground a blocking lane raised then needs that lane's agreement, and `REVISE` findings are carried rather than fixed after approval, unless you close the run with `/kein:cancel --complete <reason>`, which has the lead apply them with your waiver of their review. The state machine is `ocs state ralplan`. `--lead` is shorthand for `--planner lead`.

Each review lane files its own report with `ocs state ralplan file-report`, and the lead reads one line per lane, `<lane key> <VERDICT> findings=<n> blocking=<b>`. `block`, `approve` and `fix` take the round's filed reports themselves, so a lane's words are never retyped: `approve --deferrals` and `fix --fixed` refer to a finding by `<lane key>#<index>`, and the Planner is handed the reports' paths. `reopen-lane` moves a lane's report aside so the lane can be run again. The `lane-guard` hook keeps a reviewer subagent from reading what other lanes filed; it is a speed bump with named holes, listed in the configuration reference, and a Codex lane is outside it.

After `close`, a mechanical edit to the approved plan is recorded with `ocs state ralplan amend <state.json> --reason <text>` instead of a new run. Mechanical means it changes no decision, scope entry, task, acceptance criterion or evidence claim, a citation repointed to where the same text now lives being the usual case, and the lead decides that by reading the diff. The receipt's review hash follows the edited text, the entry `{at, reason, from, to}` joins `amendments`, and `amendments/<k>-before.md`, `<k>-after.md` and `<k>.diff` stay beside the run, so `ocs state ralplan approved` and `toss --execute` accept the edited plan and a later reader can check that the edit was as small as its reason says. It is refused for a `--planner lead` run, where the lead would be the only reader of its own edit. An edit that is not mechanical is not for `amend` and needs a new round on a new run; only the lead's reading of the diff decides which it is. A run opened to re-review a mechanical edit and aborted before any lane filed on it does not revoke the approval.

It writes `plans/<slug>.md` and run state under `runs/ralplan/`, where each run's filed reports are under `lane-reports/`, and `approved-plan.md` and `amendments/` beside a closed run. A run tossed by `/kein:toss` (its input carries a `report-to:` line above the first `##` heading, and its state no `flow`) sends one report there when it ends approved, blocked or on a question, and a `toss-then:` line makes the approved ending start execute in the same worktree (see [toss](#toss)). When a run ends approved its final response names the routes that carry the plan on (`/kein:execute`, `/kein:toss -x`, or, for a run a toss started in a new worktree, `/kein:toss -x --in <that worktree>` from the session that tossed it, once that session has read the plan) and says which one fits when one clearly does, but it starts none of them. A run that `fsd` or `paralplan` carries, or that a `toss-then:` line chains to execute, ends without these routes.

## research

`/kein:research <what to find out>`

Answers a question that needs sources outside what is already known, and leaves a cited artifact. It starts by establishing a method (which sources, in which lanes) and then runs a blind-spot audit on the results. There are three lanes, cut by what each source cannot see: what is specified (official documentation, references, papers), what happened (code, commit history, issues, the repository), and what is said (discussion, news, blogs). A next round opens only when the audit names both a blind spot and a lane that can fill it.

The lead is the only author. The documentation lane goes to `kein:document-specialist` and the audit goes to `kein:critic`; the lead runs the other lanes itself. A run that sends a lane to another vendor runs those lanes one after another.

It writes `research/<YYMMDD>-<slug>.md`, or follows the project's own convention for research documents when it has one. A generic `docs/` tree does not count as that convention.

## review

`/kein:review [...]` (user only)

Reviews something that already exists, against its spec and the repository's own rules, with every finding citing what it defeats. The argument picks the mode: nothing, a branch, a tag, a SHA, `--base`/`--head` refs, a `.patch` file, or a GitHub commit or compare URL reviews a change on two lanes, one against the spec and one against the repository's standards; `#<n>` or a pull-request URL reads someone else's pull request statically and drafts the review text; `issue <n>` checks an issue against the code at a pinned SHA; `deps [<pkg>|#<n>]` checks whether a dependency bump breaks the project's call sites; `ui [<url or route>]` reviews a rendered screen; a path audits the current state of a folder, package or repository instead of a change. The full argument hint is `[#<n> | <PR URL> | issue <n> | deps [<pkg>|#<n>] | ui [<url or route>] | <path, .patch file or branch/ref>] [--base <ref>] [--head <ref>] [--prove] [--reviewer claude|codex|claude,codex] [--run]`.

`--prove` adds an adversary that tries to break the change by running it. `--reviewer claude|codex|claude,codex` sets which vendor runs the lanes, with the same meaning as in `execute`. Code that a pull request controls is not run unless `--run` is given.

The lead resolves the target, writes a record of it with full-length SHAs, dispatches the lanes and reports each lane's result. A lane that did not run is reported as not run, never as clean, and a review with zero findings says "no findings" with its scope instead of approving. Pull-request and issue text is treated as data, not instructions.

The skill is read-only. It never fixes, commits, pushes, approves, merges, closes, or writes to GitHub. It prints the posting commands for the user to run, and prints no command that approves, requests changes, merges, closes, reopens, assigns or transfers. To fix what it finds, hand the findings to `/kein:execute`.

It changes no file the repository tracks. Drafts of a pull-request review or an issue reply, and run notes, go under `runs/review/`, and only when a draft is written. The target record, worktrees and other scratch live in a temporary folder outside the checkout that it removes at the end.

## standing-prompt

`/kein:standing-prompt`

The rule for writing any file an agent will obey: a `CLAUDE.md`, an `AGENTS.md`, a `SKILL.md`, a file under `.claude/rules/` or `prompts/`. It is a rule in the form of a skill, so that the guard can name it in a line with no path: `standing-prompt-guard.py` refuses an agent's first edit of such a file until that agent has invoked it, and the model can also load it before it starts. [`/kein:instructions`](#instructions) judges against it, and the verdicts of [`/kein:deliberate`](#deliberate) are carried out under it. A Codex worker cannot invoke it, so a brief that has one edit such a file names `skills/standing-prompt/SKILL.md`. See [Configuration](configuration.md#standing-prompt-rule).

It writes nothing.

## toss

`/kein:toss <requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [worktree name] [flags of the run]` (user only)

Starts a run on a requirements or plan document in a new Orca worktree, then stops without waiting for it. `-f`/`--fsd` (the default) runs `/kein:fsd <path>` and starts the session as `opus:medium`. `-r`/`--ralplan` runs `/kein:ralplan <path>` as `opus:medium`. `-x`/`--execute` runs `/kein:execute <path>` as `sonnet:high` and adds nothing to the command on its own; use it after the interview and the plan are done in this session, so the new session only builds. `-rx` runs ralplan and, once its plan is approved, execute in the same worktree, as described below. `-l`/`--lead` adds `--lead` to the run: the lead writes the plan (`-r`) or may implement the tasks (`-x`) itself, and under `-f` it goes in front of the document's `fsd-flags:` line. `--in <worktree>` starts `-x` in an existing worktree, which has to be a git toplevel holding the document, instead of creating one, and the document is not copied. Short flags bundle (`-rxl`); `-f` excludes `-r` and `-x`; `--in` takes `-x` only, with or without `-l`, and is refused with `-f`, `-r`, `-rx`, `--here` or `--name`; `-l` is refused when the flags of the run name a `--planner` or an `--executor`, which then take their long forms without `-l`. A bare `-x`/`--execute` is this skill's mode, not fsd's `--execute '<flags>'` stage flag; the flags of the run go in one `--flags` string, which `-rx` does not take (run `-r`, then `-x --in <worktree>`).

`--model` takes a model alias or a model id and, after a colon, an effort: `opus:high`, `sonnet:medium`, `claude-opus-5-5:high`, `opus`. Without the colon the session keeps its default effort. Under `-rx` it takes `<ralplan model>[,<execute model>]`, execute defaulting to `sonnet:high`, each part checked on its own, and a comma anywhere else is refused.

`-x` refuses a plan that a ralplan run names and has not approved, with exit 2, the refusal naming the run, before Orca is asked for anything. That covers an open run, an aborted run as the latest of them, and an approval over text the plan no longer has (a change to the `Status` line alone is not a change of text). An aborted run that no lane reviewed, which its receipt marks `unreviewed`, does not revoke an earlier approval: a re-review run opened and aborted before any lane filed leaves the plan approved, while one a lane filed on, or whose round recorded findings, still counts. A later approval of the current text passes. The runs are those `ocs state-dir runs/ralplan` finds from the shell that tosses, or under `--in` and in the chained execute those of the named worktree, and the states are read by their bytes: a run root or a state whose bytes cannot be read is refused, a state that does not parse as a JSON object is refused only when its bytes hold the plan's file name (raw or as JSON escapes it) and is otherwise skipped with a notice on stderr, and a state that parses and fails validation is refused only when it names the plan. A plan no run names passes, and an aborted receipt written before receipts carried `plan` is not seen. There is no override: run `/kein:ralplan` to approval, record a mechanical edit with `ocs state ralplan amend` (the refusal names the command), or toss with `-f`. `ocs state ralplan approved <plan.md>` is the query behind it; it changes no run state, and creates an empty run root when there is none, as `ocs state-dir` does. The routing lines `report-to:`, `fsd-flags:` and `toss-then:` above a document's first `##` heading are not part of the reviewed text, so writing one into an approved plan does not unapprove it; the same line below that heading is plan content. toss writes and removes those lines through `ocs state ralplan header-line`, which changes nothing else in the file.

It needs Orca installed and running. The whole handoff is one script, `scripts/toss.sh`, which checks Orca first, then creates the worktree with `orca worktree create` as a child of this checkout's branch (Orca's parent lineage, started from the branch's last commit), copies the document to the same repository-relative path there (an uncommitted document would otherwise be missing), and launches a Claude session with the chosen model and a one-line prompt. For `-f`, the flags for the run are written into the document as its `fsd-flags:` line before it is copied, so the copy carries them, and not into the prompt, because the launched session sees only the path; `-l` puts `--lead` in front of that line's flags, whether they came from `--flags` or from the line the document already carried. For `-r` and `-x`, they follow the command on the prompt line, behind `--lead` under `-l`. Given only an idea, `-f` first writes the idea to `requirements/YYMMDD-<slug>.md`.

The run reports back. The script writes this terminal's handle into the copy the new session reads, as a `report-to: <handle>` line above its first `##` heading, and `/kein:fsd`, `/kein:ralplan` and `/kein:execute` send their final summary to it with `ocs report-back`, which calls `orca orchestration send --to <handle> --type status`, also when a run pauses on a question; a ralplan run inside fsd leaves that to fsd. The mail reaches this session when it is idle and bound to an Orca Run, which the session's start hook does. Outside an Orca terminal there is no handle, and the script says `report-to: none`. Under `-rx` the script also writes a `toss-then: <worktree path> -x [-l] --model <execute model>` line next to it, bound to that checkout; any other toss removes a `toss-then:` line from the document the session reads. When the ralplan run ends approved, the session closes it, commits if the project's instructions have it commit, and runs `toss.sh <plan> --then <document>` as its last write in that checkout, then sends its report. `--then` takes the mode, `-l` and the model only from the line, launches execute in the plan's own checkout once the plan passes the approval gate, writes `report-to:` into the plan from the document's own line, so the execute run reports to the original caller, and removes the line only once the launch succeeded; a failed launch leaves it and names the equivalent `/kein:toss <plan> -x --in <worktree>` command. It refuses a document with no line, a line that names another checkout or that carries anything but `-x`, `-l` and `--model`, and any option on its own command line.

It reports the mode, the model, the worktree path, the agent handle and the prompt outcome. When the user asks to run in this checkout instead, it skips the worktree creation and launches with `--worktree active` (`--in` launches into the worktree it names the same way, with `--worktree path:<worktree>`); this session must then leave the checkout alone while the run lives, because a worktree holds one open run and one writer.

