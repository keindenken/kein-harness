---
name: dispatch
description: Use when handing work to another vendor's CLI with `ocs ask` or `ocs team`, or when choosing a worker's model or reasoning effort by hand instead of taking the role's tier.
argument-hint: "[ask | team | model]"
---

# Dispatch

`ocs ask` and `ocs team` start another vendor's CLI as a worker under a canonical role. This file covers which to use, the flags that matter, what to watch for, and how a worker's model is chosen.

## ask and team

| | `ocs ask` | `ocs team` |
| :--- | :--- | :--- |
| Use | Hand over one question or review as advice | Hand over an implementation or a change to a supervised worker |
| Roles | Read-only roles | Write-capable roles |
| Ends | Answers once and stops | Blocks until the worker finishes (default 3600 s) |
| Output | The response | A report file the worker writes; the command prints its path |

## Flags you will use

The full flag lists are in `ocs ask -h` and `ocs team -h`.

| Flag | On | Effect |
| :--- | :--- | :--- |
| `--agent <role>` | both | Sets the role. Without it the worker gets the worker prompts and no role prompt, and runs on the `deep` model |
| `--model`, `--effort` | both | Replace the model and reasoning effort the tier would give |
| `--trace` | `ask` | Records the prompt, the invocation and the response. Add it when a verdict must outlive the session; without it nothing is written anywhere. `team` always records |
| `--confine`, `--allow <path>` | `ask` codex, macOS | Limits the lane's reads to this repository plus each `--allow`. Without it a read-only lane can still read every file on the machine |
| `--worktree new` | `team` | Gives each worker its own worktree. Add it to every `team` you run at the same time, because workers sharing a worktree overwrite each other's files |
| `--check` | `team` | Checks every precondition, prints what would be sent and stops, spending nothing and writing no file. A project with no trust record in the codex home is refused before anything is created, with or without it |
| `--resume <run-dir>` | `team` | Continues a previous worker in its session and worktree with a new task. Use it to correct that worker's own result; a fresh worker would have to re-learn it |
| `close <run-dir>` | `team` | Removes a worktree whose branch is merged. `--discard` removes it regardless |

## Watch for

1. **`ocs ask` injects no repository instructions.** Only the caller knows whether a repository's conventions bear on the question, so put them in the brief.
2. **A codex worker cannot commit, stash or check out.** Git stays with the lead.
3. **A worker from another vendor gets no base worker prompt, only the user-wide and project worker prompts.** Write those two vendor-neutral.
4. **A Codex worker runs none of this plugin's hooks.** A brief that has it edit an instruction file (`AGENTS.md`, `CLAUDE.md`, a `SKILL.md`, a file under `prompts/`) names `${CLAUDE_PLUGIN_ROOT}/skills/standing-prompt/SKILL.md`, the rule text, because a hook makes a Claude agent invoke the `kein:standing-prompt` skill at its first such edit, and a Codex worker runs no such hook and cannot invoke a Claude skill.

## Model

Each role has a default tier. `ocs ask` and `ocs team` use it to pick the other vendor's model, and a Claude subagent gets its model from the same tier.

| Tier | Claude | Codex | Mostly used for |
| :--- | :--- | :--- | :--- |
| `deep` | `opus` | `gpt-6.2-sol` | Architecture, strategic analysis, review |
| `standard` | `sonnet` | `gpt-6.1-terra` | Implementation, debugging, verification |
| `fast` | `haiku` | `gpt-6-luna` | Quick lookups, simple tasks |

Codex effort, in `ocs ask` and `ocs team` alike: `medium` for `deep`, `high` for `standard`, `medium` for `fast`. A `--model` with no `--effort` runs at `medium`, because a tier's effort was chosen for that tier's model. Claude effort is in each subagent's definition: `medium` for `deep`, `high` for `standard`, `medium` for `fast`, and `high` for `analyst`, `architect`, `code-reviewer` and `critic`. The per-role overrides live in the tier source, `plugin/libexec/lib/tiers.sh`, and not in a role's frontmatter.

- fable and astra are a class above opus and sol but have no tier. A higher class and price do not guarantee better results, and by the numbers and by feel fable can come out below the same generation's opus.
- The tier is a default. Replace it with `--model` and `--effort` above, or with `model` and `effort` on the `Agent` tool for Claude. How the models compare is in [models.md](references/models.md).
