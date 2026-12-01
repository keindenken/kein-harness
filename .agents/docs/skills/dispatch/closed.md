# `dispatch`: closed

## Whether Claude can set a subagent's reasoning effort — closed 2026-12-01

It can. A plugin subagent's frontmatter `effort` applies, also on a model other than the lead's, and with no field a subagent on another model runs at that model's own default rather than the lead's level (finding `261201-plugin-subagent-effort-field-applies`, Claude Code 2.1.333). The render now gives every role an `effort`: `deep` medium, `standard` high, `fast` medium, with `analyst`, `architect`, `code-reviewer` and `critic` at high in their own frontmatter, from the curves in `261201-claude-5-5-effort-curves.md`.
