# Concepts

**English** | [한국어](../ko/concepts.md)

This page explains the ideas the harness is built on, so that the skills, commands and files make sense. It stays conceptual; the tables of every skill, role, flag and variable are in the reference pages.

## Lead and worker

The **lead** is your main Claude Code session. It owns the conversation with you, all git operations, and the decision of who verifies what.

A **worker** is any agent the lead dispatches: a Claude subagent, or a session of another vendor's CLI started through `ocs`. A **brief** is the text the lead sends a worker, and it is all the worker has. A vendor CLI reads its own configuration and not Claude's, so whatever a worker must know is in its brief or does not reach it.

Messages between the two land at the receiving agent's next tool round. A worker's final message is what reaches the lead; text it prints along the way does not.

## Prompt layers

The lead and the workers each get a standing prompt, assembled from the plugin's core and up to two layers, each a directory's `<role>.md` and `<role>.*.md` files, joined in this order:

| Order | File | Purpose |
| :--- | :--- | :--- |
| 1 | `prompts/lead.md` or `prompts/worker.md` in the plugin | The core that ships with the harness |
| 2 | `~/.agents/kein/prompts/<role>.md`, then `<role>.*.md` | Your rules for every project |
| 3 | `<project>/.agents/kein/prompts/<role>.md`, then `<role>.*.md` | Rules for one project |

`<role>` is `lead` or `worker`. Layers 2 and 3 are optional and skipped when absent. They live under `.agents/` rather than `.claude/` because their text is vendor-neutral and another vendor's harness can read the same files. Each directory may also hold `<role>.*.md` files, which follow `<role>.md` in byte order of their names; a name ending in `.local.md` is the convention for a private one, which you keep out of git with `.agents/kein/prompts/*.local.md` in `.gitignore`. A file may open with a frontmatter block, whose one known key is `disable-in-toss` (in a session `/kein-legacy:toss` started, the layer is skipped and the comment `<!-- kein <role> layer skipped in tossed session: <path> -->` takes its place, for a worker layer in its subagents too; resuming that session keeps it counted as tossed, and the session is recognised from records under `.agents/kein/runs/toss/`, one small alias file piling up there for each tossed session); a file with an unknown key or a malformed block is skipped with a notice and the rest still arrive.

Why two prompts: `CLAUDE.md` and `AGENTS.md` are read by the lead and its workers alike, so content only the lead needs reaches the workers too. The layers let content for the lead be read by the lead alone and content for a worker by workers alone.

The `SessionStart` hook delivers the lead prompt and the `SubagentStart` hook delivers the worker prompt. They apply to interactive sessions and their subagents. A headless `claude -p` run gets none. A worker of another vendor, started by `ocs ask` or `ocs team`, receives your user-wide and project worker layers but not the plugin's core, which is written about the Claude runtime, so write those two layers without Claude-specific wording.

The environment variables `KEIN_LEAD_PROMPT` and `KEIN_WORKER_PROMPT` replace a role's core file with another file, or turn all of that role's prompts off when set to `none`. [Customizing](guides/customizing.md) shows how to add a layer; the `/kein-legacy:guide prompts` skill tells a session which prompt is in effect.

## Skills and agents

A **skill** is a flow the lead follows, started as `/kein-legacy:<name>` or picked up by the model when its description matches. A skill runs in the lead's own session. Some skills, such as `/kein-legacy:cancel`, `/kein-legacy:fsd`, `/kein-legacy:paralplan`, `/kein-legacy:toss`, `/kein-legacy:generate-verify-skill`, `/kein-legacy:handoff`, `/kein-legacy:onboard`, `/kein-legacy:ping` and `/kein-legacy:review`, are never started by the model on its own; you type them.

An **agent** (a role) is a subagent definition with a fixed job, reached as `kein-legacy:<role>`: `kein-legacy:executor`, `kein-legacy:critic` and so on. Skills dispatch agents. For example, `/kein-legacy:execute` dispatches an executor to implement a task and separate reviewers to check it, and `/kein-legacy:ralplan` dispatches a planner, then an architect and a critic to review the plan.

The role library has 15 roles. Each role is written once, in `agents/<role>.md` in the repository, and rendered into the plugin for Claude. The same role text is what `ocs` hands to another vendor, with Claude's frontmatter stripped.

## Roles, tiers and what a role may write

Every role has a `tier`, which says how capable a model it needs. The tier is a vendor-neutral name; each vendor maps it to a model.

| Tier | Meaning | Claude |
| :--- | :--- | :--- |
| `deep` | Architecture, strategic analysis, review | `opus` |
| `standard` | Implementation, debugging, verification | `sonnet` |
| `fast` | Quick lookups and simple tasks | `haiku` |

Every role is also either read-only or write-capable. There are eight read-only roles (`analyst`, `architect`, `code-reviewer`, `critic`, `debugger`, `document-specialist`, `tracer`, `verifier`) and seven write-capable ones (`code-simplifier`, `designer`, `executor`, `planner`, `qa-tester`, `test-engineer`, `writer`).

For a Claude subagent, read-only means the Write, Edit and NotebookEdit tools are removed. Bash stays, because these roles must run diagnostics, tests and history inspection, so keeping a read-only role from changing files through the shell is a matter of its prompt and not enforced by a tool. For a vendor worker, `ocs ask codex` runs Codex in its read-only sandbox, and `ocs ask antigravity` wraps `agy` in a macOS seatbelt profile that denies writes, since `agy` has no read-only mode of its own. [Agents reference](reference/agents.md) lists every role.

On the Claude side the tier also sets a default reasoning effort: `medium` for `deep`, `high` for `standard`, `medium` for `fast`. A role that reviews or hunts for gaps (`analyst`, `architect`, `code-reviewer`, `critic`) runs at `high` instead, through a per-role override in the tier source, `plugins/kein-legacy/libexec/lib/tiers.sh`, and not in the role's frontmatter. The Codex side sets an effort per tier too, the same in `ocs ask` and `ocs team`: `medium` for `deep`, `high` for `standard`, `medium` for `fast`, and `medium` when `--model` comes with no `--effort`.

Model names are not written into role prompts. They come from the tier, so a model change is a configuration change.

## The state directory

The harness writes what it produces under `.agents/kein/` in the project, resolved by `ocs state-dir`. It sits in the repository rather than in a vendor's config directory so that a run started from Claude can be resumed from Codex, and the reverse.

| Subdirectory | Holds | Kept? |
| :--- | :--- | :--- |
| `runs/` | Run state: interview ledgers, ralplan, execute, fsd and paralplan state, `ocs ask --trace` records, `ocs team` run directories | Transient. Worth adding to the project's `.gitignore` |
| `requirements/` | Approved requirements documents from `/kein-legacy:interview` | Yes |
| `plans/` | Implementation plans from `/kein-legacy:plan` and `/kein-legacy:ralplan` | Yes |
| `handoff/` | Documents from `/kein-legacy:handoff` | Yes |
| `retros/` | The retrospective each completed `/kein-legacy:fsd` run leaves. A paused run keeps it in its run directory until the run completes | Yes |
| `reports/` | One `<run_name>.md` per `ocs team` worker run, written by the worker | Yes |

`/kein-legacy:research` also writes its cited artifacts under `.agents/kein/research/`.

`ocs state-dir` picks the root in this order: `KEIN_STATE_ROOT` if set, else the session's project directory, else the git repository's top level, else `~/.claude/kein` when there is no repository. Resolving a path creates the directory, so `.agents/kein/` subdirectories can appear when a skill loads or a command runs, and the Orca pane binding keeps a small record under `~/.local/state/kein/` (or `XDG_STATE_HOME`).

## Hooks

The plugin's hooks run in the background and mostly guard against specific failures. In user terms:

- **Prompt delivery.** At session start the lead prompt is put in place, and when a subagent starts, the worker prompt is. Only interactive sessions get them.
- **Git guard.** A subagent's Bash call that would change git state (commit, stash, checkout, branch changes and the like) is refused, while reading commands pass. Git belongs to the lead, because, for example, the stash stack is shared by every worktree of a repository. Your own session is not affected.
- **Spawn guard.** A subagent cannot start workers of its own: it cannot dispatch an agent other than a read-only lookup (`Explore`, `kein-legacy:document-specialist`, `claude-code-guide`), run a kein skill that dispatches, use `Workflow`, or run `ocs team` or `ocs ask`. The lead keeps the map of who owns which file, and a worker's own sub-workers are invisible on it.
- **Standing-prompt guard.** The first time an agent, the lead or a subagent, edits an instruction file (`AGENTS.md`, `CLAUDE.md`, a `SKILL.md`, a file under `prompts/`), the edit is refused with one line naming the `kein-legacy:standing-prompt` skill, the rule for writing such files. Invoke it and retry, and the agent is not asked again. `KEIN_STANDING_PROMPT_GUARD=0` turns it off; see [Standing-prompt rule](reference/configuration.md#standing-prompt-rule).
- **Background shell watch.** When a background shell has run longer than `KEIN_BG_WATCH_MIN` minutes (default 15), you are told at the next stop, and again at double its age. It ignores subagents and `ocs team` and `ocs ask` lanes, which the lead is waiting on on purpose.
- **Orca pane binding.** At the start or resume of a session inside an Orca pane, the pane is bound to its own home run so that mail from workers reaches the lead. It needs Orca's orchestration turned on (Settings > Experimental). Outside Orca this does nothing.
- **HUD repair.** After each prompt, keeps the statusline in place when the `hud` step of `/kein-legacy:onboard` armed the hook (not with `--hud-hook off`).
- **Waiver lock.** The flags that let `close` complete an execute run without its final audit (`--waive-audit`) and let a ralplan approval waive the review of the fix after it (`--waive-review`) are refused in any Bash command unless you opened the turn by typing `/kein-legacy:cancel --complete <reason>`, and one typed line unlocks one call. It applies to the lead too, and it is a speed bump, not a boundary; see [Configuration](reference/configuration.md#hooks).
- **fsd hooks.** Only while `/kein-legacy:fsd` runs: they catch a stage transition that was announced but not taken and stop a turn from ending while that transition is owed. They do nothing while a `hooks-off` file exists; see [Customizing](guides/customizing.md#turning-off-the-fsd-hooks).

## Lanes and vendors

A **lane** is one worker doing one job in a flow: a reviewer, a planner, an implementer. By default every lane is a Claude subagent. Some skills accept a flag that moves a lane to another vendor, for example `--reviewer codex` or `--executor codex`, which runs it through `ocs ask` or `ocs team`. A review lane run by another vendor errs differently from a Claude lane, so a second opinion from it adds information.

Two commands start a vendor lane. `ocs ask` is read-only and advisory: one question, one answer. `ocs team` is write-capable and supervised, and needs Orca with orchestration turned on: Orca owns the run and the harness composes the worker's environment. [Cross-vendor workers](guides/cross-vendor.md) covers both.
