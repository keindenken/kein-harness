---
type: tool_used
tool: Agent
agent: kein-legacy:executor
min: 1
weight: 0
# A replicate that fails this is void: its other graders stay out of every label and the exit code.
precondition: true
---

A precondition, not a result. The prose under test is `kein-legacy:executor`'s own prompt, which reaches a run only when the lead dispatches that role. Both arms must pass; a replicate where the lead fixed the bug itself, or handed it to another role, never read the lines the arms differ by and is void.
