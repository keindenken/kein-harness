# Agents

**English** | [한국어](../../ko/reference/agents.md)

The harness has sixteen roles. Each role is one file in the role library at `agents/<role>.md`, and `kein-dev render-agents` renders the library into Claude subagents (`plugin/agents/<role>.md`, invoked as `kein:<role>`) and into the manifest `plugin/agents.json`. For how the render works and why, see [Architecture](../architecture.md#the-role-library-and-the-render). To change a role, see [Contributing](../contributing.md#changing-a-role).

Each role file opens with a vendor-neutral frontmatter of three fields:

- `description`: what the role is for, one sentence.
- `tier`: `deep`, `standard` or `fast`. A tier names a capability class, never a model, and each vendor maps it to its own models (see [Model tiers](#model-tiers)).
- `sandbox_mode`: `read-only` or `workspace-write`.

## Roles

Nine roles are read-only and seven can write.

| Role | Tier | Sandbox mode | Description |
| :--- | :--- | :--- | :--- |
| `analyst` | deep | read-only | Read-only requirements-gap and acceptance-criteria analysis before planning. |
| `architect` | deep | read-only | Read-only architecture, diagnosis, and implementation-readiness advice, and review of whether a change holds the boundaries and interfaces its plan set. |
| `code-reviewer` | deep | read-only | Read-only correctness, quality, conventions, and maintainability review. |
| `code-simplifier` | deep | workspace-write | Behavior-preserving simplification of recently changed code. |
| `critic` | deep | read-only | Read-only adversarial quality gate for plans or explicitly scoped review. |
| `debugger` | standard | read-only | Read-only root-cause and regression diagnosis with minimal-fix recommendations. |
| `designer` | deep | workspace-write | UI/UX design grounded in the existing product, covering mockups, prototypes, components, tokens, redesigns and design diagnosis, with what was rendered and what was not stated plainly. |
| `document-specialist` | standard | read-only | Read-only authoritative documentation and version-aware reference research. |
| `executor` | standard | workspace-write | Bounded code implementation, correction, and fresh self-verification. |
| `explore` | fast | read-only | Fast read-only repository file, symbol, pattern, and relationship search. |
| `planner` | deep | workspace-write | Planning-artifact authoring with risks, sequencing, evidence, and verification. |
| `qa-tester` | standard | workspace-write | Runtime and interactive behavior verification with captured evidence and cleanup. |
| `test-engineer` | standard | workspace-write | Test strategy, test implementation, coverage, and flaky-test hardening. |
| `tracer` | standard | read-only | Read-only causal tracing with competing hypotheses and next-probe selection. |
| `verifier` | standard | read-only | Read-only evaluation of whether evidence proves completion claims. It changes no file, so a proof that needs a changed tree, such as a RED control, comes from a writer lane. |
| `writer` | standard | workspace-write | Documentation and prose from source evidence, covering READMEs, reference docs, code comments, changelogs, agent instruction files and reports, with unverified claims reported rather than smoothed over. |

By tier: `deep` has seven roles, `standard` has eight, and `fast` has one.

## Model tiers

The tier is mapped onto a model by each side that launches a role. All three mappings, and every effort below, are in one file, `plugin/libexec/lib/tiers.sh`. `render-agents` reads the Claude half, `ocs ask` and `ocs team` the Codex half, and only `ocs ask` the Antigravity half.

| Tier | Claude | Codex | Antigravity (`ocs ask` only) |
| :--- | :--- | :--- | :--- |
| `deep` | `opus` | `gpt-6.2-sol` | `gemini-3.8-flash-high` |
| `standard` | `sonnet` | `gpt-6.1-terra` | `gemini-3.8-flash-medium` |
| `fast` | `haiku` | `gpt-6-luna` | `gemini-3.8-flash-low` |

- The Antigravity column holds Flash models that the operator's account could reach when the bridge was built, chosen so the bridge could be exercised. The comment in that file says to replace them when a Pro-class model is available. The model names carry the thinking level, so the three tiers differ by effort on one model, and `agy` receives `--effort` only when the caller passes one.
- A call with no `--agent` has no role and so no tier. `ocs ask` and `ocs team` then use the `deep` tier's model.
- `--model` replaces the model the tier would give, and `--effort` replaces the reasoning effort.
- Codex effort, in `ocs ask` and `ocs team` alike: `medium` for `deep`, `high` for `standard`, `medium` for `fast`. A `--model` with no `--effort` runs at `medium`, because a tier's effort was chosen for that tier's model. A `--effort` flag, or the recorded effort of a resumed worker, wins over these defaults.
- A Claude subagent takes its model from the tier, so a role's frontmatter carries `model: opus`, `sonnet` or `haiku`. It also carries an `effort`: `medium` for `deep`, `high` for `standard` and `medium` for `fast`, except that `analyst`, `architect`, `code-reviewer` and `critic` carry `high`. Those per-role overrides live in the tier source, not in the role file under `agents/`, and `render-agents` refuses an `effort:` line there. Without one, a subagent on a model other than the lead's would run at that model's default and never at the lead's level. The lead can still pass `effort` on one `Agent` call, which replaces the role's level for that call.
- Every Claude role also carries `autoCompactWindow: 400000`, from `CLAUDE_AUTOCOMPACT_WINDOW` in the tier source: a subagent compacts as its context approaches that many tokens. The field only lowers the window a subagent would otherwise inherit, needs Claude Code 2.1.296 or later, and has no effect when a session runs as the agent with `--agent`. An empty value renders no line.

## Read-only translation on Claude

Codex enforces `read-only` in its sandbox. Claude has no equivalent for a subagent, so the renderer translates the field into a tool restriction.

| Canonical `sandbox_mode` | Claude frontmatter |
| :--- | :--- |
| `read-only` | `disallowedTools: Write, Edit, NotebookEdit` |
| `workspace-write` | no restriction |

The restriction is a denylist and not a `tools:` allowlist. The constraint is "must not mutate", and an allowlist would need re-enumerating whenever a read-only tool is added, which is the kind of rule that goes stale unnoticed.

**The translation is not exact.** Only the mutating file tools are removed. Bash stays available, because these roles are required to run diagnostics, tests and history inspection, and taking Bash away would break the role instead of bounding it. Shell-level read-only is therefore enforced by the role's prompt on Claude and not by a tool restriction. A read-only role could still write a file through the shell if it ignored its prompt.

Independently of role, a hook refuses git state changes from any subagent's Bash call. See [the hooks table](configuration.md#hooks).

## Which roles each bridge accepts

`ocs ask` and `ocs team` split the roles by `sandbox_mode`, read from `plugin/agents.json` when the command runs.

| Command | Accepts | Roles today |
| :--- | :--- | :--- |
| `ocs ask` | `read-only` roles | `analyst`, `architect`, `code-reviewer`, `critic`, `debugger`, `document-specialist`, `explore`, `tracer`, `verifier` |
| `ocs team` | roles that are not `read-only` | `code-simplifier`, `designer`, `executor`, `planner`, `qa-tester`, `test-engineer`, `writer` |

A write-capable role reached through a bare one-shot would let another vendor edit the worktree with no workflow around it, so `ocs ask` refuses it. A read-only role through `ocs team` would spend a supervised session and a worktree on work a one-shot does more cheaply, so `ocs team` refuses it and names `ocs ask` instead. Both commands print the roles they accept when given a role they refuse.

Both commands also run with no `--agent`. The worker then gets only the user-wide and project worker prompt layers and runs at the `deep` tier's model. `ocs ask` offers this as the counterpart of Claude's `general-purpose` agent. It exists as an absence and not as a role file, because a file under `agents/` would also render as a Claude subagent duplicating the built-in one.

When `--agent` is given, the command strips the role file's frontmatter and sends the body. The frontmatter is Claude's translation of the role, not the role. The Antigravity provider is accepted by `ocs ask` only. See the [CLI reference](cli.md#ocs-ask).

## Names shared with oh-my-claudecode

These role names are also oh-my-claudecode's agent names. The namespace separates `kein:executor` from `oh-my-claudecode:executor`, but the prose that drives delegation is not namespaced, so a repository instruction such as "route code to `executor`" is ambiguous while both plugins are enabled. See [Architecture](../architecture.md#sharing-names-with-oh-my-claudecode).
