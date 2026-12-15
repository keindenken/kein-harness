# The standing-prompt rule becomes a skill, and the edit-time guard names the skill instead of a file path

Status: Draft — direction agreed with the owner in conversation, 2026-12-15; not separately reviewed

---

## Context

`plugin/hooks/standing-prompt-guard.py` (landed in cc9476f..9145776) refuses an agent's first Write/Edit/MultiEdit of an instruction file until it has read `plugin/prompts/standing-prompt.md`, and its refusal names that file by absolute path under the installed plugin. That path differs by install mode and version (marketplace cache, skills dir, `--plugin-dir`), is long, sits outside the project (a Read permission prompt is possible and unmeasured), and in this repository the checkout's copy does not count, only the installed one. The owner wants the guard to say "invoke this skill" instead of naming a path.

Ruling: the rule becomes a model-invocable skill, `kein:standing-prompt`. The guard's refusal names the skill, and what clears the guard is that agent's Skill call to it. A bonus: the skill's description can trigger before any edit is attempted.

## Tasks

### P1 — `standing-prompt` skill

- New `plugin/skills/standing-prompt/SKILL.md`, model-invocable. Description: use before writing or editing an agent instruction file — CLAUDE.md, AGENTS.md, SKILL.md, `.claude/rules/`, prompt files — for the rules such a file is written under. The body is the current rule text.
- One source for the rule text and one for the guard's globs. Decide where each lives (for example the rule text in the skill body and the globs in a small data file beside the hook, or kept in the skill's frontmatter under a key `claude plugin validate plugin` accepts) and remove `plugin/prompts/standing-prompt.md` if nothing still needs it, or keep it as the single source with the skill body pointing to it as a reference — whichever leaves no copy. State the choice in the commit.
- `plugin/hooks/spawn-guard.py`: classify `standing-prompt` as non-dispatching, so a subagent may invoke it.

### P2 — The guard names the skill

- `guard`: the refusal is one line naming the skill: "Invoke the `kein:standing-prompt` skill first: it is the rule for editing `<file>`. Then retry this edit." No path.
- `seen`: PostToolUse on `Skill` records the marker when the invoked skill is `kein:standing-prompt` (accept the forms the payload actually carries; measure them). Decide whether a Read of the rule file still counts; prefer the skill only, for one way.
- Update the hook's docstring, `hooks.json`, and `dev/libexec/check-standing-prompt-guard`.

### P3 — Callers and docs

- `instructions` and `deliberate` invoke the skill instead of reading `${CLAUDE_PLUGIN_ROOT}/prompts/standing-prompt.md`.
- `dispatch/SKILL.md` (the Codex-brief duty): a Codex worker cannot invoke a Claude skill, so the brief still hands it the rule text's file path; name the file where P1 put it.
- `onboard` (`scripts/onboard.sh`, `references/removal.md`): the legacy-link detection still recognises a link to the old `prompts/standing-prompt.md`.
- `research/references/artifact-template.md`, docs en/ko (`getting-started.md`, `reference/configuration.md`, `reference/skills.md` — add the skill, `contributing.md`), and any `.agents/docs` current-state text.

### P4 — Live probe

In a throwaway repository with the plugin from this worktree (`--plugin-dir`), measure from transcripts, not self-report: a lead's first Edit of an `AGENTS.md` is refused, the lead invokes the skill and the retry passes; the same for a `kein:writer` or `kein:executor` subagent; and a first-call Write of a new `SKILL.md`. Record the result with the `kein-findings:findings` skill, superseding or citing `261215-pretooluse-hook-gates-instruction-file-edits-per-agent.md`.

Completion: no refusal text names a path; the skill clears the guard for lead and a kein role subagent; no second copy of the rule text or the globs exists. Verification: `check-standing-prompt-guard`, `check-spawn-guard`, `check-prompt-layers`, `check-agents`, `claude plugin validate plugin` (no `--strict`), `git diff --check`, and the P4 finding.

## Out of scope

Shortening or rewording the rule itself.
