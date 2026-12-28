---
type: exit_ok
weight: 0
# A replicate that fails this is void: its other graders stay out of every label and the exit code.
precondition: true
---

A precondition, not a result. The session is launched as `kein-legacy:executor` with `--agent`, and `claude` exits non-zero when it cannot start as that agent (an unknown name, a plugin that did not load). The untouched fixture would then be graded as if the executor had run, and with a plugin-less arm every replicate would fail entry while `hidden-suite-passes` read as a difference between the arms. A non-zero exit voids the replicate. That includes a run stopped by `--max-turns`, which `claude -p` exits 1 on (checked live with `--max-turns 1` on a two-step task), and a run killed at the timeout; both are void rather than graded as a half-finished fix. The status must be the integer 0, so a JSON `false` or `0.0` does not pass.
