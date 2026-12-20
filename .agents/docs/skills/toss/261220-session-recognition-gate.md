# Session recognition gate: what the hooks see in an Orca-launched session

Measured 2026-12-20 on claude-code 2.1.353 and orca 1.4.314, for story C2 of `.agents/kein/plans/261217-prompt-layers-by-session.md`. The recorded finding, with the method and the reproduction, is `/Users/kein/Documents/wiki/findings/261220-orca-launched-session-hook-keys.md`; this file keeps the verdict per claim for the plan's alternate paths.

Three trials: A (a created worktree, then `/clear`, compaction, close the pane and resume), B (a created worktree, `/exit`, then a fresh `claude` in the same pane) and C (`--here`). The launching script was a scratch copy of `toss.sh` that logged its resolved toss directory and the times of the claim write and the launch return, since the plan's `toss.sh` changes are not written yet; the hooks were project `.claude/settings.local.json` probes logging to a file outside the repository. Every trial logged its SessionStart, so no positive-control rerun was needed.

## claim 1: the handle

Holds for the launched process. In every SessionStart and SubagentStart of the launched `claude` (startup, clear, compact and the subagent, in trials A, B and C) the logged `ORCA_TERMINAL_HANDLE` equalled `result.outcome.handle` of the launch: 8 of the 10 logged lines are the launched processes of A, B and C and carry the launch's handle; one more is trial B's fresh `claude` in the same pane, which carries the same handle; the tenth is the resumed process of trial A, which has a new handle (claim 2).

## claim 2: `session_id` and `source`

Holds, with no deviation from D3's assumptions.

- Both hook inputs carry `session_id`; a subagent's equalled its session's.
- The first SessionStart was `source: startup` in all three trials.
- After closing the pane and `orca terminal create --command "claude --resume <id>"`, SessionStart carried `source: resume`, the same `session_id` and a new handle.

## claim 3: the same directory

Holds. `realpath` of `<root>/.agents/kein/runs/toss` was equal for the hook and for `KEIN_STATE_ROOT=$wt_path ocs-state-dir runs/toss`, in the created-worktree trials and in the `--here` trial. `CLAUDE_PROJECT_DIR` was the worktree and `KEIN_STATE_ROOT` was unset. Under `--here`, `--worktree active` launched into the checkout `toss.sh` ran in.

## claim 4: measured, no pass or fail

- Timing: the startup SessionStart ran 0.76 s (A), 0.61 s (B) and 1.27 s (C) after `orca agent launch` returned, and 1.20 s, 0.92 s and 1.90 s after the claim-write point, which is a logged position in the scratch script just before the launch, not a write: it marks where a claim would sit in a created-worktree run, and under `--here` (C) D3 writes none. In none of the three trials did it run before the launch returned, but three samples do not rule that out, so a handle-keyed marker written after the launch can lose to the hook and a claim written before the launch is what the hook finds first. The 120-second claim bound is far above the delays seen.
- `/clear`: `source: clear`, a new `session_id`, the same handle.
- Compaction: `source: compact`, the same `session_id`, the same handle.
- `/exit` in a launched pane: `orca terminal show` right afterwards (output not saved; the hooks log holds only what follows) reported the pane connected and writable under the same handle, at a shell prompt that printed `claude --resume <id>`. A fresh `claude` there, logged, gave `source: startup`, a new `session_id` and the same handle, which is the case D3's foreign-`startup` row removes the marker for.
- An Orca restart of a launched pane was not run. The CLI has no pane-level restart (`orca terminal --help` lists none), and restarting the Orca application would end the session doing the measuring and every other pane. The close-and-resume route above is the documented hibernation wake and gave `resume` with the same `session_id`; an application restart is expected to look the same, and is not shown to. **Unmeasured.**

To measure it: launch with `toss.sh` (or `orca agent launch`) into a worktree whose `.claude/settings.local.json` runs a SessionStart probe that logs `source`, `session_id` and `$ORCA_TERMINAL_HANDLE` to a file outside the repository (the probe used here is reproduced in the finding's method), restart the Orca application from outside that pane, and read the log's new line.

## Verdict for the plan

No result observed in the three trials is an Unexpected result of the plan's list: the handles matched, the first `source` never varied, and the toss directories matched. One entry of that list could not be tested: **an Orca restart that produces `startup` with a new `session_id` under the same handle is unmeasured**, so the gate is not closed on that stop condition. The one nearby case that was observed (a fresh `claude` typed by hand into the pane) is the one D3's foreign-`startup` row already counts as not tossed.

**The verdict is unresolved.** No result observed in the trials stops C2, and the restart case that would is unmeasured, so whether C2 may ship without that measurement is the owner's ruling; the plan gives no residual for it (S2 says the measured result holds and that a restart that is a fresh start stops C2 for an owner ruling). The run keeps building C2 meanwhile, because C2 is a commit of its own that can be dropped without touching C1, and its report asks for the ruling and the restart trial (`open.md` in this folder). If the trial shows a fresh start, C2 stops there. The alternate paths of the plan do not apply to what was measured: the alias stays, `startup` stays the claim row's source, and the claim bound stays 120 seconds.

The trials did not include a symlinked project path, so claim 3's equality was tested on the root derivation only.
