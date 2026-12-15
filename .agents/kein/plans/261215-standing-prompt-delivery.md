# The standing-prompt rule reaches an agent when it edits an instruction file, by hook, not on every read; instructions reviews a whole file and deliberate checks rules one by one

Status: Draft — direction agreed with the owner in conversation, 2026-12-15; not separately reviewed

---

## Context

**Delivery.** `plugin/prompts/standing-prompt.md` (969 words) reaches agents through `~/.claude/rules/kein-standing-prompt.md`, a symlink `/kein:onboard` makes because a plugin cannot ship rules. Claude Code injects a `paths:`-scoped rule once per agent, on the first Read of a matching file (`findings`: `260926-path-scoped-rules-reach-subagents-once.md`, claude-code 2.1.282; a Write of a new file was not measured). Two costs follow:

- Reading an `AGENTS.md`, `CLAUDE.md` or `SKILL.md` only to consult it loads the whole rule. The owner does not want that.
- The rule arrives once, as a `<system-reminder>` headed "Contents of …", without the "These instructions OVERRIDE …" framing CLAUDE.md gets. In a long session it sits far back by the time an edit happens. The owner has seen the rule's guidance (provenance stays out of the file) broken in a skill edit.

The owner's ruling: the rule leaves `rules/`. What replaces it is a short "if you are about to edit this, read that file first", delivered at the edit, by hook. A hook also reaches subagents (their PreToolUse events fire: `261205-plugin-subagent-pretooluse-payload.md`), which a lead-prompt line would not.

**Boundary between `instructions` and `deliberate`.** Asked to shorten an `AGENTS.md` that looks too long, the owner could not tell which skill to run and named both. Ruling: `/kein:instructions --check` is the whole-file review, a summary of what in the file is misplaced, misworded, duplicated or a candidate to cut; `/kein:deliberate` checks rules one by one, each to a verdict. Describe deliberate as a per-rule check, not "before adding a rule", since "a rule" reads as a single one.

## Tasks

### S1 — Edit-time hook for instruction files

- A PreToolUse hook in the plugin on `Write|Edit|MultiEdit` whose target matches the `paths:` globs in `standing-prompt.md`'s own frontmatter (the single source of the globs; no copy in the hook).
- It refuses the edit, once per agent (key on `session_id` plus `agent_id` when present), until that agent has read `standing-prompt.md`. A PostToolUse hook on `Read` records the read when the file read is `standing-prompt.md` (resolve symlinks). The refusal reason is one short line: the file to read, by absolute path under `${CLAUDE_PLUGIN_ROOT}`, and that the edit may be retried after. Choose and document where the per-agent marker lives (the session's state dir or a temp dir), and that it is cleaned up or harmless when left.
- Off-switch: an environment variable (for example `KEIN_STANDING_PROMPT_GUARD=0`) documented in `docs/*/reference/configuration.md`.
- Codex workers (`ocs team`) do not run Claude hooks; say in `docs` that a brief editing instruction files for a codex worker names `standing-prompt.md`.
- A check under `dev/libexec` (new, or an existing hook check) covers: a matching edit refused before the read, allowed after; a non-matching edit untouched; a subagent keyed separately from the lead; the off-switch.

Completion: in a live session, Reading `AGENTS.md` injects nothing, and the first Edit of it is refused with the pointer, then allowed after the read. Verification: the new check; one live probe recorded under `findings` (method as in the 260926 finding), including whether a Write of a new `SKILL.md` is caught.

### S2 — The rules link is retired

- `onboard`: drop the `rules` step from `apply`. `status` reports a leftover `kein-standing-prompt.md` link as legacy, and `remove` (and `apply`) delete it when it points at a kein `standing-prompt.md`. Update `onboard/SKILL.md`, `scripts/onboard.sh`, its argument hint, and any onboard check.
- `standing-prompt.md` keeps its `paths:` frontmatter, now read by the hook; say so in one line at the top of the file so nobody deletes it as dead.
- `instructions/SKILL.md:9` says the rule "loads once, on the first file it matches"; reword for the hook. `deliberate/SKILL.md:9` names "the `standing-prompt` rule"; keep the name, drop any implication that it is a rules/ file.
- Docs en/ko: `getting-started.md` (the rules row and the uninstall notes), `concepts.md`, `reference/configuration.md`, and anywhere else `kein-standing-prompt` or "rules link" appears.

Completion: `grep -rn kein-standing-prompt` finds only the legacy-removal code and its docs. Verification: onboard's check, if any; a run of `onboard status` and `onboard apply` on a machine that has the old link (this one), showing it removed.

### S3 — `instructions` and `deliberate` descriptions and openings

- `instructions` description: authoring an `AGENTS.md`, or with `--check` a whole-file review that summarises what to move, reword, merge or cut, and hands the rules whose existence is in question to `/kein:deliberate` by name.
- `deliberate` description: checks rules one by one — each rule proposed for a prompt or skill, or each rule already in one — to a verdict on whether it should exist; writes nothing. Drop "before adding a rule", which reads as a single rule.
- Each body's opening line says the other's job in one clause, so a user who invoked the wrong one is told which to run. "My AGENTS.md is too long" maps to `instructions --check` first, then `deliberate` on the rules it names.

Completion: both descriptions read as above; no sentence in either says the other's job is its own. Verification: a read of both; the `findings-trigger-*` eval cases still pass if they touch these skills.

## Out of scope

- Shortening `standing-prompt.md` itself. It is read only at edit time after S1, so its length costs only then.
- Changing how projects' own `.claude/rules/` files load.
