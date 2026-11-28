---
type: exit_ok
weight: 0
# A replicate that fails this is void: its other graders stay out of every label and the exit code.
precondition: true
---

A precondition, not a result. The session is launched as `kein:executor` with `--agent`, and `claude` exits non-zero when it cannot start as that agent (an unknown name, a plugin that did not load). The untouched fixture would then be graded as if the executor had run, and with a plugin-less arm every replicate would fail entry while `hidden-suite-passes` read as a difference between the arms. A non-zero exit, including a run stopped by `max_turns` or the timeout, voids the replicate.
