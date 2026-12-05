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
/kein:interview "add a --json flag to the export command"
```

Use it when an idea is vague, conflicting or missing its boundaries. It reads the repository first, then asks one question at a time, always the one whose answer would most change the result. It does not plan or implement. When enough is settled it shows one consolidated summary and asks for your explicit approval, then writes the requirements document to `.agents/kein/requirements/YYMMDD-<slug>.md` and stops. A draft that could not be approved is written as a blocked draft instead. The interview's working ledger is in `.agents/kein/runs/interview/`, so an interrupted interview can be resumed.

## Plan: one plan, written by a planner

```
/kein:plan "export --json flag, per .agents/kein/requirements/260101-export-json.md"
```

`/kein:plan` dispatches a planner that writes one implementation plan to `.agents/kein/plans/<slug>.md`, and the lead checks it against the plan template. Use it when the approach is mostly settled. The plan is written as a `Draft`. `--planner codex` has Codex write it instead (see [Cross-vendor workers](cross-vendor.md)), and `--planner lead` has the lead write it itself.

## Ralplan: a plan that has been challenged

```
/kein:ralplan "export --json flag"
/kein:ralplan --reviewer claude,codex --max-rounds 3
```

RALPLAN is `/kein:plan` under a consensus gate. After the plan is drafted, a fresh architect and a fresh critic each review the whole plan without seeing each other or earlier rounds. A `BLOCK` from either sends the plan back to the planner for revision, and fresh reviewers look again. It ends with an approved plan or an explicit unapproved state, and it grants no authority to execute.

Use it where the gate could really return `BLOCK`: the architecture is contested, an independent reader would plausibly disagree, or a wrong plan is expensive to discover late. For a plan nobody is likely to block, `/kein:plan` alone produces the same artifact without the review rounds. `--max-rounds <n>` bounds the rounds; `--primed` lets the reviewer who raised a block check its own correction.

Each reviewer files its own report to disk and the lead reads one summary line per reviewer (`architect@claude REVISE findings=2 blocking=0`), which carries counts and no claim. The report's path follows from the run's layout; `block`, `approve` and `fix` consume the filed reports directly, and the planner is handed their paths. The reviewers cannot read one another's reports: a hook refuses it, as a speed bump rather than a lock (see [Configuration](../reference/configuration.md)).

## Execute: from a plan to a reviewed change

```
/kein:execute .agents/kein/plans/export-json.md
/kein:execute "rename the config key `foo` to `bar` in src/" --max-rounds 2
```

Execute takes a plan or a bounded task brief. It does not need the plan to be approved; it needs the plan to be executable, meaning the outcome, scope, order and verification need no decision it would have to invent. If a decision is missing, it stops and asks the one question that would unblock it.

For each task, an executor implements it and records its own fresh verification, then at least one independent reviewer judges the result. A `BLOCK` opens a correction round, and a different, blind reviewer looks at the corrected result. After all tasks pass, an optional behavior-preserving simplification pass runs and then final reviewers audit the whole change. The result is a short receipt of accepted tasks, changed locations, final evidence and residual risk. It does not create another report by default.

Each reviewer files its own report to disk and the lead reads one summary line per reviewer (`code-reviewer REVISE critical=0/0 important=1/0 minor=0/0`), which carries counts and no claim. The report's path follows from the run's layout; `review --roles` consumes the filed reports directly, and the executor is handed their paths. The reviewers cannot read one another's reports: a hook refuses it, as a speed bump rather than a lock (see [Configuration](../reference/configuration.md)).

`--reviewer claude|codex` and `--executor claude|codex` move lanes to Codex; `--executor lead` lets the lead implement a task itself, citing files in the task's scope that it read, or delegate it to `kein:executor`, and does not combine with `--executor codex`; `--max-rounds <n>` caps correction rounds, and a task that reaches the cap with a `BLOCK` still open is reported to you rather than accepted.

## fsd: the whole flow, unattended

```
/kein:fsd "add a --json flag to the export command"
/kein:fsd .agents/kein/requirements/260101-export-json.md
/kein:fsd .agents/kein/plans/export-json.md
/kein:fsd .agents/kein/plans/export-json.md --executor lead --max-rounds 3 --execute '--primed'
```

`/kein:fsd` ("full self driving") runs interview, then ralplan, then execute, then a closeout. You take part at two points: the interview and its approval at the front, and the final summary at the end. Between them it asks nothing. A decision it would have asked about is taken as a recorded assumption, or parked as a question, and both appear in the final message and in a retrospective. The retrospective moves to `.agents/kein/retros/` when the run completes; a paused run keeps it in its run directory.

The argument decides where it starts: an idea starts at the interview, approved requirements start at ralplan, and an approved plan starts at execute. Earlier stages are skipped, not repeated.

Flags after the argument are ralplan's and execute's own (`--reviewer`, `--planner`, `--executor`, `--primed`, `--max-rounds`). A flag written once goes to every stage that takes it, and `--ralplan '<flags>'` or `--execute '<flags>'` gives one stage its own value. They are fixed when the run starts. A flag no stage takes, or a value outside what that flag takes (such as `--max-rounds 0` or `--planner claude`), stops the run at the start instead of after the interview. The flags can also be written in an `fsd-flags:` line of the document the input names (requirements, a plan, or an idea written to a file); the command line wins where both name a flag. See [fsd in the reference](../reference/skills.md#fsd) for the precedence.

Only you can start `/kein:fsd`; the model does not invoke it on its own. If a run ends paused on a question, answer in the same session and it resumes. If a hook misfires, see [Customizing](customizing.md#turning-off-the-fsd-hooks).

## toss: a run in a fresh worktree

```
/kein:toss .agents/kein/requirements/260101-export-json.md export-json
/kein:toss .agents/kein/plans/export-json.md --execute --model sonnet:medium
```

`/kein:toss <requirements or plan path> [--fsd | --execute] [--model <model>[:<effort>]] [worktree name] [flags of the run]` creates a new Orca worktree as a child of this checkout's branch, copies the document there, starts a Claude session in it, reports where it went, and stops. You do not wait for the run, and this session must not touch that worktree while the run lives. The document has to carry the whole brief, because the new session sees only that document.

`--fsd` (the default) starts `/kein:fsd <path>` on `opus:medium`. `--execute` starts `/kein:execute <path> --executor lead` on `sonnet:high`, for when the interview and the plan are already done here and the new session only builds. `--model` names the model and, after a colon, the effort (`opus:high`, `sonnet:medium`).

To give the run flags, add them after the worktree name. For `--fsd` the launched session sees only the path, so they are written into the document, before it is copied, as an `fsd-flags: <flags>` line above its first `##` heading, and the run's start reads them there. One line can go into documents whose runs start at different stages: a flag that only a stage its run does not run would take is dropped with a notice rather than refused. For `--execute` they follow the command on the prompt line.

The run reports back to this session: when it finishes, or pauses on a question, it mails its summary to this terminal with `orca orchestration send`, and the mail reaches this session when it is idle. Inside Orca only; elsewhere the script prints `report-to: none` and nothing comes back.

It needs Orca installed and running; it launches the session with `orca agent launch` and does not need Orca's orchestration setting. `ocs doctor` tells you whether Orca is `ready`. If you give `--fsd` only an idea, it first writes it into a requirements file.

## handoff: pass the conversation to another agent

```
/kein:handoff "the next session will fix the failing export test"
```

`/kein:handoff` writes a summary of the current conversation to `.agents/kein/handoff/YYMMDD-<slug>.md`, so a fresh agent from any vendor can continue. It refers to specs, plans, issues and commits by path instead of copying them, and redacts secrets. Only you can start it.

## research: a question answered from sources

```
/kein:research "how does Orca deliver mail between panes"
```

Use it for a question you cannot answer from what you already know, where the answer should survive as a cited artifact. It is not for planning, and not for a question the repository alone can settle. It starts by sweeping existing research for an answer, plans which sources to ask, investigates in parallel lanes, evaluates the results against each other, and has a fresh critic audit the blind spots. A further round opens only when that audit names both a blind spot and a lane that can fill it. The artifact is written under `.agents/kein/research/`.

## Keeping prompts healthy

Three skills help when you maintain the instructions that agents read.

```
/kein:deliberate "add a rule: always run the formatter before committing"
/kein:instructions
/kein:instructions --check AGENTS.md
/kein:role-prompts worker
```

- `/kein:deliberate <rule to add | file or skill to audit>` decides whether a rule should exist. It returns a verdict and what settled it, and never edits a file.
- `/kein:instructions` writes a repository's agent instructions into `AGENTS.md`, with `CLAUDE.md` reduced to the single line `@AGENTS.md` so every vendor reads one file. It inspects the repository first and asks only about what it could not establish. With `--check [path]` it reviews an instruction file against the harness's standing-prompt rule and reports findings without editing anything.
- `/kein:role-prompts [lead | worker]` tells you where the lead's and worker's prompts come from and where a rule for a role belongs.

## Choosing a path

| You have | Use |
| :--- | :--- |
| A vague idea and you want to shape it | `/kein:interview` |
| Requirements, and the approach is clear | `/kein:plan`, then `/kein:execute` |
| Requirements, and the approach is contested or costly to get wrong | `/kein:ralplan`, then `/kein:execute` |
| A small, bounded change | `/kein:execute "<brief>"` |
| An idea you want built while you are away | `/kein:fsd` |
| A document to build in an isolated worktree | `/kein:toss` |
| Work to continue in a new session or another vendor's agent | `/kein:handoff` |
| A question that needs outside sources | `/kein:research` |
| Something broken, failing or slow, and the cause is not visible | `/kein:diagnose "<symptom>"` |
| An existing change, pull request, issue, dependency bump, rendered screen or part of the codebase to review | `/kein:review` |
| A session that must not see this machine's existing context | `/kein:cleanroom` |
| The app launched and driven the way a user does, as a project skill agents can use | `/kein:generate-verify-skill` |
| A run you want to stop, or a finished run `close` will not complete | `/kein:cancel` |
