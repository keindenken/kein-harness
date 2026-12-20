# ocs lock: a machine-wide queue for heavy runs

## Problem

One Mac runs heavy local verification from several checkouts at once: parallel worktrees that `/kein:paralplan`, `/kein:toss` and (soon) execute's worktree lanes launch, plus other projects' own sessions. On 2026-12-20 the load average reached 68-131 and timing-sensitive e2e rows failed under it; the same rows passed when run one after another at a load under 8.

Today only one project (descvi) coordinates, with its own in-repo lock (`/tmp/descvi-playwright.lock`, taken by `mkdir`, waiters polling every 500 ms, no queue). Other projects do not see it.

## Outcome

`ocs lock -- <command> [args...]` waits for its turn in one queue shared by every checkout and session of this user on this machine, then runs the command and exits as it does. `ocs lock status` shows who runs, who waits, the current limit and why, and recent durations.

## Requirements

1. **No project code.** A project does not commit anything that calls or names `ocs lock`. Whether runs on a machine go through it is a machine concern, set by the user's uncommitted layers (`~/.agents/kein/prompts/lead.md`, a project's gitignored `lead.*.md`). `ocs lock` knows nothing of any one project.
2. **A real queue.** First come, first served by ticket, not whoever polls first. A holder or waiter whose process is gone is cleared by whoever waits behind it, without a manual clear command; a reused pid must not keep a dead ticket alive.
3. **Nesting.** A command run inside a holder does not queue again behind itself.
4. **Load-aware admission.** The number of runs admitted at once moves with the machine's load (CPU and memory pressure, or load average against the core count), not fixed at one. No resident daemon: whoever waits decides by reading the load.
5. **Short runs are not held behind long ones.** A run that will finish in seconds should not wait out a 16-minute run. **This is the open question the plan must settle:** how `ocs lock` tells a run that does nothing (e.g. descvi's `test:e2e:changed` with no specs selected, 93 of 167 December runs, seconds each) from the same command with work (mapped: median 11.5 min; whole: median 15.7 min), without project code. Candidates to weigh, not decided: duration history per command and checkout; a caller-given probe or dry-run command; starting the run at once and stopping it (SIGSTOP the process group) if it outlives a grace window until its turn comes, against the risk to timers, ports and memory a stopped run holds. A wrong admission must cost bounded harm.
6. **Descvi's own lock can be retired later.** Descvi is not changed now. The plan states what `ocs lock` must provide so descvi-lead can later remove `scripts/lib/machine-lock.mjs` and its callers without losing a guarantee they give today (nested detection, a lock held only over the heavy part of a run, a holder label), or names the guarantee `ocs lock` will not give and why. Until then the two locks are independent and must not deadlock when one run is inside the other.
7. **An off-switch.** An environment variable runs the command without queuing.
8. **Signals.** On SIGINT, SIGTERM or SIGHUP the wrapper passes the signal to the command's process group, removes its ticket and exits; a killed holder does not leave the queue stuck.
9. **General form.** The skill, `ocs help` and docs describe it for anyone running parallel worktrees, not for this machine. Docs in `docs/en` and `docs/ko`.

## Prior art

- `keindenken/llm-video` (private): `scripts/verify/queue.ts`, a daemonless ticket queue (one ticket file per holder or waiter, numbered under a mutex, liveness by pid plus process start time, `HEAVY_QUEUE_HELD` for nesting, `HEAVY_QUEUE=off`); `src/engine/broker/` (`broker.ts`, `samplers.ts`), a daemon with per-key FIFO queues whose limit moves with CPU utilization and macOS memory pressure. A copy of those files is at `.agents/kein/runs/llmv-prior-art/` (gitignored run state; `gh api repos/keindenken/llm-video/contents/<path>` fetches them again).
- descvi: `scripts/lib/machine-lock.mjs`, `scripts/with-lock.mjs`, `scripts/gates.mjs` (`LOCK_FREE_RUNS`: only 20 register and doc-check node scripts run outside the lock; typecheck, lint, vitest and build take it), run receipts under `<git common dir>/descvi-receipts/`.

## Out of scope

- Changing descvi, or any other project's repository.
- CI.
- Scheduling across machines.
