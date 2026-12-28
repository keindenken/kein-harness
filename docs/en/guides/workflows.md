# Workflows

**English** | [한국어](../../ko/guides/workflows.md)

This guide shows how the skills fit together. The skills are slash commands in a Claude Code session where the plugin is enabled. For every argument and output of each skill, see the [skills reference](../reference/skills.md).

The main line is three stages, each of which can be used alone:

```
interview  ->  plan or ralplan  ->  execute
requirements      a plan            a reviewed change
```

Each stage leaves a file under `.agents/kein/` in your project, and the next stage reads it. See [Concepts](../concepts.md#the-state-directory) for the directory.

## Interview: from an idea to requirements

```
/kein-legacy:interview "add a --json flag to the export command"
```

Use it when an idea is vague, conflicting or missing its boundaries. It reads the repository first, then asks one question at a time, always the one whose answer would most change the result. It does not plan or implement. When enough is settled it shows one consolidated summary and asks for your explicit approval, then writes the requirements document to `.agents/kein/requirements/YYMMDD-<slug>.md` and stops. A draft that could not be approved is written as a blocked draft instead. The interview's working ledger is in `.agents/kein/runs/interview/`, so an interrupted interview can be resumed.

## Plan: one plan, written by a planner

```
/kein-legacy:plan "export --json flag, per .agents/kein/requirements/260101-export-json.md"
```

`/kein-legacy:plan` dispatches a planner that writes one implementation plan to `.agents/kein/plans/<slug>.md`, and the lead checks it against the plan template. Use it when the approach is mostly settled. The plan is written as a `Draft`. `--planner codex` has Codex write it instead (see [Cross-vendor workers](cross-vendor.md)), and `--planner lead` has the lead write it itself.

## Ralplan: a plan that has been challenged

```
/kein-legacy:ralplan "export --json flag"
/kein-legacy:ralplan --reviewer claude,codex --max-rounds 3
```

RALPLAN is `/kein-legacy:plan` under a consensus gate. After the plan is drafted, a fresh architect and a fresh critic each review the whole plan without seeing each other or earlier rounds. A `BLOCK` from either sends the plan back to the planner for revision, and fresh reviewers look again. It ends with an approved plan or an explicit unapproved state, and it grants no authority to execute.

Use it where the gate could really return `BLOCK`: the architecture is contested, an independent reader would plausibly disagree, or a wrong plan is expensive to discover late. For a plan nobody is likely to block, `/kein-legacy:plan` alone produces the same artifact without the review rounds. `--max-rounds <n>` bounds the rounds; `--primed` lets a new agent of the role of a reviewer that raised findings, `BLOCK` or `REVISE`, review the revised plan in the next round, never the earlier agent continued: it reviews the whole plan with the previous round as history, and its verdict counts. The lead may tell it what was changed and how, in a summary written as history; it is never told what to check, because its verdict covers the whole plan.

Each reviewer files its own report to disk and the lead reads one summary line per reviewer (`architect@claude REVISE findings=2 blocking=0`), which carries counts and no claim. The report's path follows from the run's layout; `block`, `approve` and `fix` consume the filed reports directly, and the planner is handed their paths. The reviewers cannot read one another's reports: a hook refuses it, as a speed bump rather than a lock (see [Configuration](../reference/configuration.md)).

## Execute: from a plan to a reviewed change

```
/kein-legacy:execute .agents/kein/plans/export-json.md
/kein-legacy:execute "rename the config key `foo` to `bar` in src/" --max-rounds 2
```

Execute takes a plan or a bounded task brief. It does not need the plan to be approved; it needs the plan to be executable, meaning the outcome, scope, order and verification need no decision it would have to invent. If a decision is missing, it stops and asks the one question that would unblock it.

For each task, an executor implements it and records its own fresh verification. By default (`--review final`) the lead then runs the task's verification again and accepts the task on that run, and a reviewer is optional, for a risky task. With `--review task`, at least one independent reviewer judges each task instead, a `BLOCK` opens a correction round, and a different, blind reviewer looks at the corrected result. After all tasks pass, an optional behavior-preserving simplification pass runs and then final reviewers audit the whole change, which is the review a default run has. The result is a short receipt of accepted tasks, changed locations, final evidence and residual risk. It does not create another report by default.

Each reviewer files its own report to disk and the lead reads one summary line per reviewer (`code-reviewer REVISE critical=0/0 important=1/0 minor=0/0`), which carries counts and no claim. The report's path follows from the run's layout; `review --roles` consumes the filed reports directly, and the executor is handed their paths. The reviewers cannot read one another's reports: a hook refuses it, as a speed bump rather than a lock (see [Configuration](../reference/configuration.md)).

`--reviewer claude|codex` and `--executor claude|codex` move lanes to Codex; `--executor lead` (or `--lead`) lets the lead implement a task itself, citing the files it read, from the task's scope or any file git tracks in the worktree, or delegate it to `kein-legacy:executor` with `--delegated-because <reason>` when another task with a disjoint scope is being written beside it, and does not combine with `--executor codex`; `--review final|task` picks where the review sits and is fixed when the run starts: `final`, the default, accepts each task on the lead's own re-run and reviews the whole change in the final audit, and `task` reviews every task as described above. `--max-rounds <n>` bounds the blocked passes of the final audit; under `--review task` it caps correction rounds instead, and a task that reaches the cap with a `BLOCK` still open is reported to you rather than accepted.

### Worktree lanes

A lead run (`--executor lead`) can hand one task to a child session in a worktree of its own, which pays when the slice runs concurrently with the lead's own work and is large enough to outweigh a whole child run. The flow has three steps.

1. **Setup.** Write a lane plan under the run's `lanes/` directory with `final-audit: parent`, the task's scope, completion condition and verification path, and the instruction to commit only the scope paths and never push or merge the branch. Commit whatever the child must start from. `ocs state execute dispatch <task> --delegated-because <reason> --lane-plan <path>` records the intent and prints the `ocs toss` command, which passes the run's `--review` on to the child; after the toss, `ocs state execute lane <task> --toss-output <file>` records the launch. The lead then ends its turn, because Orca delivers the child's report to an idle session only.
2. **Waiting.** `ocs state execute reconcile` lists each lane's child run, its lifecycle and the next step, read from disk and git. A hibernated lead gets the child's report only when it is woken: click its pane, or close it and run `orca terminal create --command "claude --resume <id>"`.
3. **Merge.** Once the child has completed, the lead merges its branch one lane at a time, runs the task's whole verification path on the merged tree, submits it, and accepts. A lane is never accepted with its branch unmerged unless the lead records `lane <task> --stopped`; its worktree and branch are removed only when the branch is merged, holds nothing beyond where it started, or its stop recorded `--discard`.

The child's own run closes without final-audit lanes, since its audit is the lead's; the lead's final audit reads the whole merged change. `ocs toss` runs the same script as `/kein-legacy:toss`, and a subagent is refused it. The step-by-step rules are in the execute skill's `lanes.md`.

## fsd: the whole flow, unattended

```
/kein-legacy:fsd "add a --json flag to the export command"
/kein-legacy:fsd .agents/kein/requirements/260101-export-json.md
/kein-legacy:fsd .agents/kein/plans/export-json.md
/kein-legacy:fsd .agents/kein/plans/export-json.md --executor lead --max-rounds 3 --execute '--review task --primed'
```

`/kein-legacy:fsd` ("full self driving") runs interview, then ralplan, then execute, then a closeout. You take part at two points: the interview and its approval at the front, and the final summary at the end. Between them it asks nothing. A decision it would have asked about is taken as a recorded assumption, or parked as a question, and both appear in the final message and in a retrospective. The retrospective moves to `.agents/kein/retros/` when the run completes; a paused run keeps it in its run directory.

The argument decides where it starts: an idea starts at the interview, approved requirements start at ralplan, and an approved plan starts at execute. Earlier stages are skipped, not repeated.

Flags after the argument are ralplan's and execute's own (`--reviewer`, `--planner`, `--executor`, `--primed`, `--max-rounds`, `--review`). A flag written once goes to every stage that takes it, and `--ralplan '<flags>'` or `--execute '<flags>'` gives one stage its own value. They are fixed when the run starts. A flag no stage takes, or a value outside what that flag takes (such as `--max-rounds 0` or `--planner claude`), stops the run at the start instead of after the interview. The flags can also be written in an `fsd-flags:` line of the document the input names (requirements, a plan, or an idea written to a file); the command line wins where both name a flag. See [fsd in the reference](../reference/skills.md#fsd) for the precedence.

Only you can start `/kein-legacy:fsd`; the model does not invoke it on its own. If a run ends paused on a question, answer in the same session and it resumes. If a hook misfires, see [Customizing](customizing.md#turning-off-the-fsd-hooks).

## toss: a run in a fresh worktree

```
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md export-json
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md -rx
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md -r
/kein-legacy:toss .agents/kein/plans/export-json.md -x --model sonnet:medium
/kein-legacy:toss <worktree>/.agents/kein/plans/export-json.md -x --in <worktree>
```

`/kein-legacy:toss <requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--branch <name>] [--issue <number>] [--base <ref>] [worktree name] [flags of the run]` creates a new Orca worktree as a child of this checkout's branch (`--base <ref>` starts it from another ref, `--branch` names its branch and `--issue` links a GitHub issue), copies the document there, starts a Claude session in it, reports where it went, and stops. You do not wait for the run, and this session must not touch that worktree while the run lives. The document has to carry the whole brief, because the new session sees only that document.

`-f` (`--fsd`, the default) starts `/kein-legacy:fsd <path>` on `opus:medium`. `-r` (`--ralplan`) starts `/kein-legacy:ralplan <path>` on `opus:medium`. `-x` (`--execute`) starts `/kein-legacy:execute <path>` on `sonnet:high`, for when the interview and the plan are already done here and the new session only builds. `-rx` runs ralplan and then, once its plan is approved, execute in the same worktree, and the execute run reports to this session. `-l` (`--lead`) adds `--lead` to the run, so the lead writes the plan itself (`-r`) or may implement the tasks itself (`-x`) instead of dispatching a planner or an executor. `-x --in <worktree>` starts the execute run in an existing worktree instead of a new one, with the plan named by its path inside that worktree (`<worktree>` is the `worktree:` line the `-r` toss printed), for the route of `-r`, then reading the plan, then `-x --in`. Short flags bundle (`-rxl`), and `-f` excludes `-r` and `-x`. `--model` names the model and, after a colon, the effort (`opus:high`, `sonnet:medium`); under `-rx` it takes up to two, `opus:high,sonnet:medium`, ralplan's and then execute's, and execute keeps `sonnet:high` when only one is given.

To give the run flags, add them after the worktree name. For `--fsd` the launched session sees only the path, so they are written into the document, before it is copied, as an `fsd-flags: <flags>` line above its first `##` heading, and the run's start reads them there. One line can go into documents whose runs start at different stages: a flag that only a stage its run does not run would take is dropped with a notice rather than refused. For `-r` and `-x` they follow the command on the prompt line, and `-rx` takes none, since ralplan and execute do not take the same flags. `-l` puts `--lead` in front of the `fsd-flags:` line under `-f` and in the prompt under `-r` and `-x`, and is refused when the flags name a `--planner` or an `--executor`.

The run reports back to this session: when it finishes, or pauses on a question, it mails its summary to this terminal with `ocs report-back`, which calls `orca orchestration send`, and the mail reaches this session when it is idle. Inside Orca only; elsewhere the script prints `report-to: none` and nothing comes back. Under `-rx` the ralplan session ends by starting the execute run through `toss.sh --then`, which reads a `toss-then:` line the toss wrote into the document, so the execute run reports to this session and not to the ralplan one.

It needs Orca installed and running; it launches the session with `orca agent launch` and does not need Orca's orchestration setting. `ocs doctor` tells you whether Orca is `ready`. If you give `-f` only an idea, it first writes it into a requirements file.

## paralplan: several plans at once

```
/kein-legacy:paralplan .agents/kein/requirements/260101-export-json.md .agents/kein/requirements/260101-import-csv.md
/kein-legacy:paralplan "retry policy for the uploader" --reviewer claude,codex --execute '--review task --primed'
```

`/kein-legacy:paralplan` runs several `/kein-legacy:ralplan` runs from one lead, so independent documents are planned at the same time instead of one after another. A positional argument that names a file is a requirements document, and any other positional argument is a topic that the lead writes to `.agents/kein/requirements/` first. Each run starts through the ralplan skill unchanged, so a run is judged exactly as a single `/kein-legacy:ralplan` run is, and the lead is still the one judge of every one of them. The ralplan flags apply to every run, and `--execute '<flags>'` is kept on the board and given to every toss as execute's flags.

The board, which `ocs state paralplan` keeps under `.agents/kein/runs/paralplan/`, holds only what no ralplan run holds: which plans belong to it, your questions and answers, each plan's Planner handle, and each toss and merge. Everything else, such as a run's phase, round and approval, is read from the ralplan runs each time `ocs state paralplan status` runs. After a compaction or in a new session, typing `/kein-legacy:paralplan` with no argument resumes the board from that output.

While a plan's question is open the lead does not advance that plan, and the other plans go on. When the lead has no step it can take on any plan, meaning each waits on reviewers, a planner, a tossed run or you, the lead puts every open question to you in one message, numbered `Q<n>` and grouped by plan, together with the approved plans that are ready to toss. Each answer is recorded as you gave it and sent to that plan's planner with the instruction to write it into the plan as an owner ruling.

An approved plan is tossed only once you have confirmed that plan. `ocs state paralplan toss` then refuses a plan that no completed ralplan run approved in its current text or that is not committed, and refuses (exit 3) a plan whose scope line or execute state it cannot read. A plan whose task scopes meet a plan that is still executing, in this board or in another worktree of the repository, is tossed with a warning and the overlap is recorded. The scopes come from `- **scope:**` lines of literal paths that the lead asks the planner to write on each task. What you say about what could not be read goes with that one toss. When a tossed run reports it is complete, the lead merges its branch into this checkout's branch and records it with `ocs state paralplan merged`, which asks the second of two overlapping slots to merge (or any slot that overlapped a worktree outside the board) for `--verified`, what the lead re-ran on the merged tree; on a merge conflict it stops and asks you. See [paralplan in the reference](../reference/skills.md#paralplan).

Only you can start `/kein-legacy:paralplan`, and the lead starts more than four runs in flight only when you ask.

## handoff: pass the conversation to another agent

```
/kein-legacy:handoff "the next session will fix the failing export test"
```

`/kein-legacy:handoff` writes a summary of the current conversation to `.agents/kein/handoff/YYMMDD-<slug>.md`, so a fresh agent from any vendor can continue. It refers to specs, plans, issues and commits by path instead of copying them, and redacts secrets. Only you can start it.

## research: a question answered from sources

```
/kein-legacy:research "how does Orca deliver mail between panes"
```

Use it for a question you cannot answer from what you already know, where the answer should survive as a cited artifact. It is not for planning, and not for a question the repository alone can settle. It starts by sweeping existing research for an answer, plans which sources to ask, investigates in parallel lanes, evaluates the results against each other, and has a fresh critic audit the blind spots. A further round opens only when that audit names both a blind spot and a lane that can fill it. The artifact is written under `.agents/kein/research/`.

## Keeping prompts healthy

Three skills help when you maintain the instructions that agents read.

```
/kein-legacy:deliberate "add a rule: always run the formatter before committing"
/kein-legacy:instructions
/kein-legacy:instructions --check AGENTS.md
/kein-legacy:guide prompts
```

- `/kein-legacy:deliberate <rule to check | file or skill whose rules to check one by one>` checks rules one by one, each to a verdict on whether it should exist, with what settled it, and never edits a file. A whole file that looks too long goes to `/kein-legacy:instructions --check` first.
- `/kein-legacy:instructions` writes a repository's agent instructions into `AGENTS.md`, with `CLAUDE.md` reduced to the single line `@AGENTS.md` so every vendor reads one file. It inspects the repository first and asks only about what it could not establish. With `--check [path]` it reviews a whole instruction file against the harness's standing-prompt rule (the `kein-legacy:standing-prompt` skill), reports findings and a summary of what to move, reword, merge or cut, and names the rules to take to `/kein-legacy:deliberate`, without editing anything.
- `/kein-legacy:guide prompts` tells you where the lead's and worker's prompts come from and where a rule for a role belongs.

## Choosing a path

| You have | Use |
| :--- | :--- |
| A vague idea and you want to shape it | `/kein-legacy:interview` |
| Requirements, and the approach is clear | `/kein-legacy:plan`, then `/kein-legacy:execute` |
| Requirements, and the approach is contested or costly to get wrong | `/kein-legacy:ralplan`, then `/kein-legacy:execute` |
| A small, bounded change | `/kein-legacy:execute "<brief>"` |
| An idea you want built while you are away | `/kein-legacy:fsd` |
| Several documents that each need an approved plan at the same time | `/kein-legacy:paralplan` |
| A document to build in an isolated worktree | `/kein-legacy:toss` |
| Work to continue in a new session or another vendor's agent | `/kein-legacy:handoff` |
| A question that needs outside sources | `/kein-legacy:research` |
| Something broken, failing or slow, and the cause is not visible | `/kein-legacy:diagnose "<symptom>"` |
| An existing change, pull request, issue, dependency bump, rendered screen or part of the codebase to review | `/kein-legacy:review` |
| A session that must not see this machine's existing context | `/kein-legacy:cleanroom` |
| The app launched and driven the way a user does, as a project skill agents can use | `/kein-legacy:generate-verify-skill` |
| A run you want to stop, or a finished run `close` will not complete | `/kein-legacy:cancel` |
