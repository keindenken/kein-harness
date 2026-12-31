---
paths:
  - plugins/kein-legacy/libexec/lib/tiers.sh
---

# Prose that restates the tier source

When you change a value in this file, change every page below that restates it in the same commit. No check compares prose with this file, so this list is the only way to find them.

- `plugins/kein-legacy/skills/guide/references/dispatch.md` restates the Claude and Codex model of each tier, the tier a call with no role runs at, the Codex effort of each tier, the effort of an explicit `--model`, the Claude effort of each tier and the per-role overrides.
- `plugins/kein-legacy/skills/guide/references/models.md` restates the tier of `gpt-6.2-sol` and `gpt-6.1-terra` and the effort the tier runs each of them at.
- `plugins/kein-legacy/docs/{en,ko}/guides/cross-vendor.md` restates the tier table of Claude, Codex and Antigravity models, the tier a call with no role runs at, the Codex effort of each tier, the effort of an explicit `--model`, the Claude effort of each tier and the per-role overrides.
- `plugins/kein-legacy/docs/{en,ko}/reference/agents.md` restates the same tier table, the tier a call with no role runs at, the Codex effort of each tier, the effort of an explicit `--model`, the Claude effort of each tier, the per-role overrides, the Claude auto-compact window and the Antigravity note.
- `plugins/kein-legacy/docs/{en,ko}/reference/cli.md` restates the tier a call with no role runs at in the `--agent` rows, and the Codex effort of each tier and the effort of an explicit `--model` in the `--effort` and `--model` rows of `ocs ask` and `ocs team`.
- `plugins/kein-legacy/docs/{en,ko}/concepts.md` restates the Claude model of each tier, the Claude effort of each tier, the per-role overrides, the Codex effort of each tier and the effort of an explicit `--model`.
- `plugins/kein-legacy/docs/{en,ko}/architecture.md` restates the Codex effort of each tier with the reason for each, the effort of an explicit `--model`, the Claude effort of each tier and the per-role overrides.
- `.agents/docs/skills/guide/open.md` restates the model that `fast` and `standard` map to.

In `plugins/kein-legacy/docs/`, `ko/` changes with `en/` in the same commit, so a value never differs between the two languages.

Dated records (`.agents/docs/research/`, `.agents/docs/skills/guide/closed.md`) state what was true on their date and stay as written.
