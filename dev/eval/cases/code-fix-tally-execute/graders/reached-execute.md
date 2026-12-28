---
type: tool_used
tool: Skill
skill: kein-legacy:execute
# The prompt is the slash command, so the skill arrives by expansion and the `Skill` tool is never called.
slash: true
min: 1
weight: 0
# A replicate that fails this is void: its other graders stay out of every label and the exit code.
precondition: true
---

A precondition, not a result. The prompt opens with `/kein-legacy:execute`, and this passes when Claude Code expanded it into the skill's body in the lead's context, which `run.py` reads from the replicate's transcript as `commands_expanded`. Both arms carry the plugin, so both must pass; a replicate that fails here never entered the route under test and is void.
