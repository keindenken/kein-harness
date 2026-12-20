# ocs lock: a machine-wide queue for heavy runs

Status: Approved — architect and critic REVISE at round 4, owner ruled Q3 (a), 2026-12-20

**Where this plan stands.**

- All four stories can be executed.
- **R6 is narrowed by owner ruling (Q3, option a, 2026-12-20).** R6 says the two locks must not deadlock "when one run is inside the other". This plan guarantees no deadlock only while `ocs lock` is the outermost lock. It states the inverted order (another lock outside, `ocs lock` inside) as unsupported, recoverable by hand with `ocs lock release`. **That narrows the requirements' wording**, and the owner has accepted the narrowing.
- One empirical gate inside B1, **G1**, records what a Claude Code Bash-tool timeout does to a wrapped run. It decides only the docs' wording about that. Only a queue-correctness violation stops work, and G1 defines that violation as a check it can see.
- The owner resolved Q1 and Q2 at their defaults: signals are forwarded as SIGINT, and sandboxed lanes fail open.

## Source

- **Requirements:** `.agents/kein/requirements/261220-ocs-lock.md`, sha256 `b583fe3db7ddc5f944223074f6752bfca40cba75042fde6c8488775aa70580d2`. R1–R9 below cite its numbered items.
- **Repository rules:** `AGENTS.md`.
  - Only `plugin/` ships.
  - A subcommand is `plugin/libexec/ocs-<name>`, and its first `#:` line is its `ocs help` summary.
  - Checks live in `dev/libexec/<name>` and run through `dev/kein-dev <name>`.
  - `docs/en` and `docs/ko` change in the same commit.
  - Load `/kein:standing-prompt` before editing a skill reference.
  - Run `claude plugin validate plugin` without `--strict`.
- **Prior art, read for this plan:**
  - `.agents/kein/runs/llmv-prior-art/queue.ts`: the daemonless ticket queue.
  - `.agents/kein/runs/llmv-prior-art/broker.ts` and `samplers.ts`: the adaptive-limit broker.
  - descvi, read-only: `../../descvi/descvi/scripts/lib/machine-lock.mjs`, `scripts/gates.mjs`, `scripts/e2e-select.mjs`, `scripts/with-lock.mjs`, `playwright.config.ts`, and the receipts under the descvi checkout's `.git/descvi-receipts/2026-12/`. These paths are outside this repository and appear here only as evidence, never as scope.
- **Findings:**
  - `~/.agents/findings/260923-auto-backgrounded-bash-ends-subagent-turn.md`: a subagent's foreground Bash call past the 120 s default is moved to the background, and the subagent ends its turn without the result. Versions unrecorded.

## Scope and non-goals

In scope: R1–R9, with R6 narrowed as Q3 states. That means a new `ocs lock` subcommand, its dev check, its docs in both languages, and a guide-skill reference.

Non-goals:

- changing descvi or any other repository (requirements, Out of scope)
- CI
- scheduling across machines
- writing any rule into the user's `~/.agents/kein/prompts/lead.md`. The docs show the rule, and the user adds it. R1 makes this a machine concern of the user's.
- a `--probe` flag (see ADR Follow-ups)
- detecting or breaking a deadlock in the inverted lock order automatically (Q3)
- commands that read the terminal. Heavy verification runs do not. The child runs in a background process group of the wrapper's session, so a terminal read would stop it, and handing it the terminal's foreground (`tcsetpgrp`) would move Ctrl-C away from the wrapper and add a restore duty on every exit path. That is not worth its risk. Terminal stdin becomes `/dev/null` (D6), and a command that must read the terminal runs unwrapped.
- bumping the plugin version (the `bump-version` skill does that at release)

## Evidence

Facts verified in the repository or on disk. A line marked *(inference)* is a planning inference.

- **Wiring and runtime.**
  - `plugin/bin/ocs` lists every executable `libexec/ocs-*` and prints its first `#:` line as the summary (`list_commands`), so a new file appears in `ocs help` with no other wiring.
  - `plugin/libexec/ocs-cleanroom` is a `#!/usr/bin/env python3` precedent for a Python subcommand.
  - `/usr/bin/python3` is 3.9.6, so the script must run on 3.9: no `match` statement, no `X | Y` type unions, and no `Popen(process_group=)`, which arrived in 3.11.
- **`subprocess.Popen` cannot carry a handshake in `preexec_fn`.** In 3.9's `subprocess.py`, `_execute_child` (about lines 1773–1780) blocks reading its CLOEXEC error pipe until the child has exec'd or failed. A `preexec_fn` that waits for the parent therefore deadlocks with it. Two reviewers confirmed this: one reproduced the hang, and one measured that `preexec_fn` runs before `close_fds`, so the parent's pipe ends are still open in the child, and an fd in `pass_fds` survives into the exec'd command. D6 therefore uses `os.fork` and `os.execvpe` directly.
- **A process in a background group of its session is stopped by SIGTTIN when it reads the terminal.** Two reviewers measured this with `/usr/bin/python3` 3.9.6 under the `pty` module: a child that called `os.setpgrp()` and read fd 0 was stopped by signal 21. The same child after `os.setsid()` read its input. descvi's inherit-stdin path works because Node's `detached: true` calls `setsid`. This is why the plan drops a terminal-stdin option (Scope).
- **Python state an exec'd child must not inherit.** Python sets SIGPIPE and SIGXFSZ to ignored at startup, and `Popen(restore_signals=True)` resets them in the child. Ignored dispositions survive exec. A hand-written fork must therefore reset them itself.
- **Dev checks.** `dev/kein-dev` runs any executable in `dev/libexec/` by name, with no registry. Its check precedents (`dev/libexec/check-cleanroom`, `check-ocs-launch`) build a temp directory, stub external commands and count failures.
- **How a check reaches a worktree's plugin.**
  - The bare `ocs` on this machine resolves to the main checkout's plugin, through `~/.claude/skills/kein/bin/ocs`, which has no `ocs-lock` until release.
  - `plugin/bin/ocs` (lines 17–40) exits 1 without running the subcommand whenever another kein harness's `bin/` is on PATH. A reviewer ran the worktree's dispatcher from a session of this repository and got exactly that refusal.
  - The repository's checks therefore never go through the dispatcher on the session's PATH. `dev/libexec/check-ocs-launch` (line 34) and `check-cleanroom` (line 16) export a PATH of `$T/bin:/usr/bin:/bin:<python3's dir>`. They call `$KEIN_ROOT/libexec/ocs-<name>` directly, with `KEIN_ROOT` taken from the environment that `dev/kein-dev` sets, or from a scratch copy for a mutation. `check-toss` reads `KEIN_ROOT` the same way.
  - This plan's check, G1 and the smoke test follow that precedent (B1, G1, Final verification).
- **The Bash tool caps a foreground call at 600000 ms** (its own contract). That is shorter than the mapped and whole e2e runs in the receipts below (medians 728 s and 973 s) before any wait is added.
- **`HOME` moves.** The harness changes `HOME` for the lanes it launches (`KEIN_CODEX_HOME` and the cleanroom vendor homes in `docs/en/reference/configuration.md`). llmv's queue puts its directory under the home "as the system's user database has it, so neither `TMPDIR` nor `HOME` moves it" (`queue.ts`, `queueDir`).
- **`ps -o lstart=` follows the caller's locale and time zone.**
  - For one process it prints `Sun Dec 20 20:52:40 2026` under `LC_ALL=C`, a Korean date under `ko_KR.UTF-8`, and `Sun Dec 20 11:52:40 2026` under `TZ=UTC`.
  - llmv pins `LC_ALL=C` and `TZ=UTC` for every `ps` call (`queue.ts:55`).
  - `LC_ALL=C TZ=UTC ps -o pid=,pgid=,stat=,time=,lstart=` prints `46427 46427 Ss 0:00.02 Sun Dec 20 11:57:01 2026`. Adding `ppid=` before `lstart=` gives every field D1 and D7 need from one call, with `lstart` last because it contains spaces.
- **Playwright runs its heaviest processes outside the caller's process group.**
  - In descvi's installed Playwright 1.60, playwright-core's `launchProcess` spawns with `detached: process.platform !== 'win32'`, "a leader of a new process group" (`lib/coreBundle.js` about lines 8601–8608). Browser launch and the test runner's `webServer` both go through it.
  - The same code sits at `lib/server/utils/processLauncher.js:108-111` in another installed copy on this machine.
  - descvi's `playwright.config.ts` runs two `vite` webServers.
  - Consequences: a process-group signal or a group-empty wait does not cover browsers or webServers. Playwright stops them itself from its SIGINT handler. Any group-based view of a holder's CPU misses them, unless it also follows parent pids.
- **llmv queue.ts behaviour:**
  - one JSON ticket per holder or waiter, numbered one past the highest under a mutex, and the lowest live ticket holds
  - liveness is `kill(pid,0)` plus a pinned `ps -o stat=,lstart=`, with a zombie or a different start time counting as dead
  - `HEAVY_QUEUE_HELD` holds the ticket path for nesting, and `HEAVY_QUEUE=off` turns it off
  - tickets are written through a temp file and `rename`
  - polls every 500 ms and reports every 60 s
  - limit is fixed at 1
- **llmv broker behaviour:** a daemon. It steps its limit down on memory pressure or high utilisation and up when utilisation is low and the key is saturated. Memory pressure comes from `sysctl -n kern.memorystatus_vm_pressure_level` (1/2/4), and non-darwin counts as normal (`samplers.ts`).
- **descvi machine-lock.mjs behaviour:**
  - The lock is the `mkdir` of `/tmp/descvi-playwright.lock`, with an owner line `label pid token worktree at`.
  - Waiters poll in-process every 500 ms (`fs.mkdirSync` plus a timer sleep) with no timeout. `acquire` is `for (;;)`, leaving only on a stale holder. A note is printed every 30 s.
  - The child is spawned `detached`, with stdin `ignore` unless `--ui` or `--debug` is passed (about line 230), and carries `DESCVI_MACHINE_LOCK_HOLDER=<holder pid>`.
  - The first SIGINT, SIGTERM or SIGHUP is forwarded to the group as SIGINT, because "Playwright stops its webServers only from its SIGINT handler" (`scripts/e2e-run.mjs` header).
  - The lock is released only once the child has exited and its group is empty, and only if the owner line still carries this run's token.
  - A child killed by a non-graceful signal keeps the lock.
  - A dead holder is reported with exit 75 and never removed by a run. Only `pnpm lock:clear` removes it.
  - Off when `GITHUB_ACTIONS=true` or `DESCVI_MACHINE_LOCK=off`, and `DESCVI_MACHINE_LOCK_PATH` exists for tests.
- **The inverted order is a likely composition.** descvi's `AGENTS.md:67` tells its agents to run Playwright started outside the entry points as `pnpm with-lock -- <command>`. An agent that also obeys a user-layer rule to wrap heavy runs in `ocs lock` can compose either order. The inverted order is therefore something the docs must actively steer away from, not a rare hand-typed one.
- **descvi takes its lock after selection, and only when a selected step is heavy.**
  - In `gates.mjs`, `planEntryGuard` is followed by `needsMachineLock`, and `LOCK_FREE_RUNS` lists 20 audit scripts.
  - In `e2e-select.mjs`, `needsLock: result.mode !== 'none'` sits at about line 1213, and `--list` and `--selftest` take no lock.
  - This is the "held only over the heavy part" guarantee of R6.
- **Receipts:** 380 receipt JSON files sit under the descvi checkout's `.git/descvi-receipts/2026-12/`, one directory per worktree. The critic recounted 381, one added since. Durations computed from startedAt and endedAt, grouped by label and `selection.mode`:

  | Group | Runs | Min | Median | Max |
  | :--- | ---: | ---: | ---: | ---: |
  | `e2e-changed` with mode `none` | 93 | 1 s | 1 s | 12 s |
  | `e2e-changed` with mode `mapped` | 55 | 33 s | 728 s | 1694 s |
  | `e2e-changed` with mode `whole` | 33 | 766 s | 973 s | 1819 s |
  | `gates-changed` | 199 | 3 s | 212 s | 691 s |

  The same command (`pnpm test:e2e:changed`) is bimodal: 93 of 181 runs take seconds and 88 take minutes. Nothing in the argv tells the two apart. The requirements give 167 December runs. The difference is the receipts added since they were written, and it does not change any decision.
- **This machine** reports `sysctl -n hw.logicalcpu` = 10. The requirements' incident (load 68–131 failing, under 8 passing) is therefore 6.8–13.1 per core failing and under 0.8 per core passing. These numbers are evidence that the per-core rule in D4 is the right shape. They are not where its default comes from.
- **Docs and the guide skill.**
  - The guide skill (`plugin/skills/guide/SKILL.md`) routes questions about `ocs` commands through a table of references, one row each.
  - `docs/en/reference/cli.md` has a command table, plus one `### ocs <name>` section per command.
  - `docs/en/reference/configuration.md` has an environment-variable table and a "Files the harness writes" section.
  - `docs/en/guides/customizing.md` documents the user-wide layer `~/.agents/kein/prompts/lead.md` and project `lead.*.md` / `*.local.md` layers.
  - The en and ko files have translated headings with the same levels in the same order (verified for `customizing.md`).
- *(inference)* Playwright's default worker count is half the logical cores. A heavy test run therefore occupies about half the machine at its defaults, so two such runs fill it. This is the source of D4's default `max`.

## Principles

1. **The queue is a courtesy, never a gate.** When `ocs lock` cannot write its queue, the command still runs, with a stderr line saying why. A failure of the lock never fails the verification it wraps.
2. **No project names, no machine numbers.** Every default is one of three things: a rule over core count, the OS's own pressure classification, or a configurable value whose source is stated. Nothing in `plugin/` names descvi or this machine.
3. **Whoever waits decides, and the decision is a pure function.** Admission is computed from the ticket files, one load sample and the settings. That function is the unit under test.
4. **Bounded wrongness over perfect prediction.** A guess about how long a run will take may be wrong. The plan bounds what a wrong guess costs instead of trying to make the guess right.
5. **`ocs lock` is the outermost lock.** That is the boundary within which it guarantees no deadlock (D8). Outside that boundary it makes a stuck holder visible and removable by hand (D7). It does not guess at what a holder is doing (Q3).

## Decision drivers

1. **R5 without project code.** A seconds-long run must not wait out a long run, and the wrapper sees only argv, cwd, time and the process table.
2. **Safety of every wait.** A wrong admission must cost bounded harm. No admission past rule 1 happens under memory pressure, and none happens with the cores saturated (`load1 / cores >= 1.0`). Regular admission also waits for the stricter `load_per_core`, and the express lane does not (D5, with its cost). A stuck holder must be visible and removable without editing files by hand.
3. **Retirability of descvi's lock (R6)** without losing a guarantee descvi relies on, or naming the one that is lost.

## Decisions

### D1. Where the queue lives, how tickets are numbered, and how liveness is read (R2)

**Directory.** The queue directory is `<home>/.cache/kein/ocs-lock/`, where `<home>` comes from `pwd.getpwuid(os.getuid()).pw_dir`, not from `$HOME`, which the harness changes for lanes. `OCS_LOCK_DIR` overrides it. The override exists for the dev check.

**Ticket name and filter.**

- One ticket per holder or waiter, named `%010d-<8 hex>.json`.
- Readers list only names matching `^[0-9]{10}-[0-9a-f]{8}\.json$`, so `.tmp`, `.bad` and foreign files are never read as tickets.
- Ticket writes go through `<name>.tmp` and `os.replace`, so a file under a final name is never half-written.
- A final-name file that fails to parse is therefore not in flight: it is the residue of a crash or a foreign writer. Any reader renames it to `<name>.bad`, prints one stderr line, and goes on queuing.
- `.tmp` files whose mtime is more than an hour old are removed under the flock. An hour is far longer than the write-and-rename step, which takes milliseconds.
- Fail-open (D3) is kept only for an unwritable directory or a failed flock.

**Numbering mutex.** Numbering happens under `fcntl.flock(LOCK_EX)` on `<dir>/queue.lock`. flock is released by the kernel when its holder dies, so unlike llmv's pid-lock it cannot go stale. The same flock guards every admission write (D4), every express decision (D5), every `release` and every dead-ticket removal by `status` (D7).

**Ticket rewrites.** A ticket is rewritten after creation only under the flock, and only when its file still exists. This covers admission, express start, overran, and D6's `pgid`/`childStarted` write. A wrapper that finds its file gone at a rewrite treats its ticket as released by hand (D7) and does not recreate it. So a release that lands between admission and the `pgid` write is never undone.

**Ticket schema.** This fixes the decision, and field names are binding:

```json
{"v": 1, "pid": 0, "started": 0,
 "argv": ["..."], "label": "text", "cwd": "/abs", "repo": "/abs git common dir or cwd",
 "key": "sha256 hex of repo + NUL + argv joined by NUL",
 "state": "waiting | held | express",
 "queuedAt": 0.0, "heldAt": null, "expressAt": null,
 "pgid": null, "childStarted": null,
 "max": 2, "express": 1, "grace": 30}
```

- `started` and `childStarted` are whole epoch seconds, parsed from `lstart` read under the pinned environment below.
- `max`, `express` and `grace` are the creating caller's `OCS_LOCK_MAX`, `OCS_LOCK_EXPRESS` and `OCS_LOCK_GRACE`. They are recorded so that a holder's settings bind every other caller while it holds (D4 "Settings across callers").

**Versions.** Several installed copies of the plugin (main, dev, a Codex home) share the directory. A later schema version must keep `pid`, `started`, `state`, `pgid` and `childStarted` with these meanings. A reader treats a ticket whose `v` it does not know by those five fields alone. If they are missing, it treats the ticket as alive and holding, which is the conservative reading, and prints a note. `ocs lock release` (D7) removes such a ticket if it is wrong.

**Pinned `ps`.**

- Every `ps` call runs with `LC_ALL=C` and `TZ=UTC` in its environment, whatever the caller's locale or zone.
- Each poll makes one call, `ps -A -o pid=,ppid=,pgid=,stat=,time=,lstart=`, and every liveness, group and CPU figure of that poll is read from it.
- `lstart` is parsed with `time.strptime(..., "%a %b %d %H:%M:%S %Y")` and `calendar.timegm`, giving epoch seconds.
- **An `lstart` that does not parse**, which can only happen if the pin is lost, is `null`: in the poll table, and in a ticket's `started` or `childStarted` when the wrapper reads its own. The wrapper prints one stderr note, `ocs lock: cannot read process start time; pid reuse is not detected for this ticket`. A `null` start time on either side of a comparison counts as alive. A lost pin can therefore stop pid-reuse detection, but it never clears a live ticket.

**Liveness of a ticket.** A ticket is alive when its `pid` appears in the poll's table with a state not starting with `Z`, and with an epoch `lstart` equal to `started`. A null `started`, or a `ps` failure for that poll, counts as alive, matching llmv. A reused pid has a different `lstart`, so it no longer keeps a dead ticket.

**Orphan group.** A ticket whose process is dead but whose `pgid` is set still holds while its group is the original group and has members. The group is the original when either:

- no live process has `pid == pgid` (the leader is gone; a pgid cannot be reallocated while any member lives, so the remaining members are the original group), or
- the process with `pid == pgid` has epoch `lstart == childStarted`.

A pgid reused by an unrelated new leader fails both tests, and the ticket is cleared. D6's group-empty wait uses the same test.

**Clearing, and who does it.** A dead ticket with no original group is removed under the flock by two kinds of reader:

- every waiter, at each poll
- every `ocs lock status` call (D7)

The promise is this: **with a waiter present, a dead ticket whose original group is gone stops blocking that waiter within two polls (2 s at the 1 s poll).** With no waiter present, nothing is blocked. The ticket stays until the next waiter or the next `status`, and either removes it before reading anything else. A live ticket is removed only by its own wrapper, or by hand with `ocs lock release` (D7).

### D2. Nesting (R3)

- The wrapper exports `OCS_LOCK_HELD=<absolute ticket path>` to the command.
- A nested `ocs lock` runs the command directly, with no ticket, when that path exists and its ticket **is alive by D1, or dead with an original group that has members, whatever its state**: `held`, or `express` (D5), inside or past its grace window.
  - The second case matters after a wrapper is SIGKILLed. Its command runs on in the original group, and a nested `ocs lock` inside it is a member of that group. If the nested call queued, it would wait behind its own group, which cannot empty while the nested call is in it: a deadlock at `OCS_LOCK_MAX=1`.
- **Without the variable.** Tooling that filters the environment (strict env modes, `env -i`, containerised steps) can drop `OCS_LOCK_HELD`. As a second test, a call is also nested when its own pid falls inside some live or orphaned ticket's `holder_tree` (its original group plus `ppid` descendants) in the poll's `ps` table. Such a call is a descendant of that ticket's command, so queuing behind it could only deadlock. `OCS_LOCK_HELD` stays the first test, and it is what `release` uses for its self-refusal.
- A stale `OCS_LOCK_HELD`, whose ticket is missing, or dead with no original group, is ignored. If the second test does not apply either, the run queues normally.
- Nested calls resolve `ocs` from the command's own PATH, like any command. The dispatcher's refusal when two kein harnesses are on PATH (Evidence) applies to them as to every `ocs` command. It reports a mis-launched session, and `ocs lock` does not work around it.

### D3. Off-switch and failure (R7, Principle 1)

- `OCS_LOCK=off` execs the command with no ticket and no output.
- **Fail-open.** If the queue directory cannot be created or written (a read-only sandbox, a full disk), or the flock cannot be taken, the wrapper prints one stderr line, `ocs lock: queue unavailable (<reason>); running without queuing`, and runs the command.
- An unparsable ticket does not trigger fail-open. D1 sets it aside.

### D4. Load-aware admission (R4)

**Who is admitted.** Only the head may be admitted: the lowest-numbered live ticket in state `waiting`. Under the flock, the head admits itself when `admit(sample, holders, settings, now, last_admit)` returns true.

**Holders.** The holders are:

- every live ticket in state `held`
- every `express` ticket past its grace window (D5)
- every dead ticket with an original group (D1)

A holder counts whatever its processes are doing. This plan has no idle judgement (Q3).

**The rule.** `admit` decides in this order:

1. No holders → admit (`empty`). This guarantees progress under any load.
2. Memory pressure critical → refuse (`memory critical`).
3. Holders `>= effective max` → refuse (`at max`).
4. `now - lastAdmitAt < settle` → refuse (`settling`).
5. `load1 / cores >= load_per_core` → refuse (`load`).
6. Memory pressure warn → refuse (`memory warn`).
7. Otherwise admit (`room`).

No rule admits past the load and memory signals except rule 1, and rule 1 applies only when nothing holds. `last_admit` is a float kept in `<dir>/last-admit`, written under the flock on every admission, and passed to `admit` by the caller, which keeps `admit` pure. The reason word is what `status` and the wait notes print as "why".

**Settings across callers: the strictest holder wins.** Every caller reads its settings from its own environment, and R1 gives no machine-wide config. A holder's own recorded values therefore bind everyone while it holds:

- **effective max** = the minimum of the head's `OCS_LOCK_MAX` and every holder's recorded `max`
- **express** is open only when the head's `OCS_LOCK_EXPRESS > 0`, every holder's recorded `express > 0`, and fewer live express tickets exist than the minimum of those values (D5)
- an express ticket turns into a holder after **its own recorded `grace`**, not after the reader's
- `load_per_core`, `settle` and `OCS_LOCK_MEM_PSI` are the head's own. They only decide when the head goes, and they cannot let anyone else in.
- **A head whose effective express is 0 also counts every live express ticket inside its grace window as a holder.** Otherwise rule 1 could admit a strict head beside a default caller's express run that later overruns.

So a caller that sets `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0` gets strict exclusion for as long as its run holds, whatever other callers set. Strict exclusion is machine-wide only if every caller sets it. The docs say so (B4).

**Signals:**

- `load1` comes from `os.getloadavg()[0]`.
- `cores` comes from `os.cpu_count()`, the logical cores.
- Memory pressure on darwin comes from `sysctl -n kern.memorystatus_vm_pressure_level`, where 2 means warn and 4 means critical: the OS's own classification, not ours.
- Memory pressure on Linux comes from `/proc/pressure/memory`. `some avg10 >= OCS_LOCK_MEM_PSI` counts as warn, and `full avg10 >= OCS_LOCK_MEM_PSI` as critical.
- Anything unreadable counts as normal.

**Defaults.** All are configurable, each with the source of its number:

| Setting | Default | Source |
| :--- | :--- | :--- |
| `OCS_LOCK_MAX` | 2 | A heavy test run at its runners' defaults uses about half the logical cores (see the Playwright inference in Evidence), so two fill the machine. Strict exclusion is `OCS_LOCK_MAX=1` together with `OCS_LOCK_EXPRESS=0`, binding while the caller that set it holds ("Settings across callers"). |
| `OCS_LOCK_LOAD_PER_CORE` | 0.75 | A load average equal to the core count means every core has a runnable thread. Below 1.0 per core some cores sit idle, and 0.75 keeps a quarter of that headroom for the ramp of the run just admitted. |
| `OCS_LOCK_SETTLE` | 60 s | `load1` is an exponentially damped average with a one-minute time constant, so a newly admitted run shows in it after about a minute. Admitting again sooner reads a load that does not yet include the last admission. |
| `OCS_LOCK_MEM_PSI` | 10 | A configurable default for Linux only. The PSI kernel docs give no threshold, so this is a starting value and the docs say so. |

The poll interval is 1 s. It is latency only, and correctness does not depend on it.

**Testing seam.** `OCS_LOCK_TEST_SAMPLE="<load1> <cores> <mem 1|2|4>"` replaces the load and memory sampler. It is honoured only when `OCS_LOCK_DIR` is also set, so a stray variable cannot change real admission.

### D5. Short runs: provisional start with a grace window, no stop (R5)

The chosen mechanism is the **express lane**.

**When it starts.** A run that cannot be admitted by D4 starts its command immediately anyway, as an `express` ticket, when all of these hold:

- `OCS_LOCK_EXPRESS > 0`. The value 0 turns the lane off.
- Its `key` has, among its last 20 history entries, at least one **clean short run**: `durationS <= OCS_LOCK_GRACE` (default 30 s; see below), `exit == 0`, `signal == null` and `forwarded == false`.
  - An interrupted run is excluded: one Ctrl-C a few seconds into a heavy command says nothing about how long that command takes.
  - A fast non-zero exit is excluded too: an early type error or configuration failure says nothing about how long the command takes when it does its work.
  - Only a fast success is evidence of a no-work mode.
- Fewer live `express` tickets exist machine-wide than the express value (default 1), taken as D4 "Settings across callers" says.
- Memory pressure is normal.
- The cores are not saturated: `load1 / cores < OCS_LOCK_EXPRESS_LOAD_PER_CORE` (default 1.0). A load average equal to the core count is the definition of every core having a runnable thread. Above it, a run that turns out heavy would run inside the overload. Between D4's `load_per_core` (0.75) and 1.0 the lane is open while regular admission is not. That band is where the lane earns its keep.

**When the check runs.** Every waiting ticket, head or not, re-runs `express_eligible` under the flock at each poll, not only when it is first queued. A second no-work run that found the slot taken therefore starts as soon as the slot frees, or as soon as load drops back into the band. The change from `waiting` to `express` is a ticket rewrite under D1's rules. **An express start does not write `last-admit`.** A run that ends within its grace window adds no lasting load, and one that overruns becomes a holder that the next regular admission already waits for.

**Within the grace window.** If the command ends within the grace window, it has cost the queue nothing and never counted as a holder.

**After the grace window.** If it outlives the window, it is not stopped:

- From then on it is a holder in D4, so the next admission waits for it as for any holder.
- It keeps its express slot until it ends, so at most `OCS_LOCK_EXPRESS` runs are ever over the limit.
- `status` shows it as `express (overran)`.
- Its history entry records `overran: true`.

**Key and history.**

- The key is the git common directory (`git rev-parse --git-common-dir`, absolute; or the cwd realpath outside git) plus argv. Every worktree of one repository therefore shares a history. Paralplan and toss create fresh worktrees, so a key per checkout would almost always be empty.
- History is `<dir>/history.jsonl`, appended under the flock when a run ends, with fields `key`, `label`, `repo`, `argv`, `heldAt` or `expressAt`, `durationS`, `exit`, `signal` (the name of the signal the child died of, or null), `forwarded` (whether the wrapper forwarded a signal), `express`, `overran`, `released` (whether its ticket was released by hand).
- When the file passes 2000 lines it is rewritten to the last 20 entries per key, also under the flock.
- A key with no clean short run is not eligible. The first run of a command takes its turn.

**Where the grace window comes from.** The default of 30 s is about 2.5 times the longest no-work run in the descvi evidence (12 s across 93 runs). It is also the upper bound on how long a wrong admission goes undetected, which is why it is configurable rather than larger.

**What a wrong admission costs, and its bound.** A wrong admission is an express run that turns out long. It costs:

- *Machine load:* at most `OCS_LOCK_EXPRESS` runs above the limit D4 would have allowed, for no longer than the overrunning run's own duration, and in practice only until the holders it overlaps finish. After the grace window it is a holder, so nothing new is admitted on top of it unless D4 allows.
- *Its own result:* a wrongly expressed heavy run (about half the express starts of a bimodal key, on the receipt evidence) runs on a machine busier than D4 would have admitted it to. Timing-sensitive rows can fail there, and the agent re-runs a job of up to its full duration. The saturation ceiling bounds the load **at which an express run starts** (under 1.0 per core). It is never stopped afterwards, so a wrong one then runs at the holders' load plus its own: about two heavy runs, on the receipt evidence that one heavy run keeps this machine near 0.8 per core. That is still far below the requirements' incident. `OCS_LOCK_EXPRESS=0` removes it.
- *Fairness:* it jumped ahead of the waiters queued before it. At most `OCS_LOCK_EXPRESS` runs can do this at once.
- *Not:* a stopped process, a broken timer, a held port while frozen, a deadlock with an inner lock, or a repeated run.
- While descvi keeps its own lock, an overrunning descvi e2e run blocks inside descvi's lock rather than on the CPU. The worst case becomes concrete only after descvi retires its lock, and `OCS_LOCK_EXPRESS=0` removes it entirely.

**Alternatives weighed for R5** (see the ADR for the summary):

- **A. Predict from duration history and admit predicted-short runs.** Rejected as a predictor. The evidence shows one argv split about 51% seconds and 49% minutes, so any threshold on history is wrong about half the time, and a predicted-short run that is wrong has no bound on its own. It is kept only as D5's eligibility filter, where it narrows the lane to commands that sometimes finish fast and clean.
- **B. Caller-given probe or dry run** (`ocs lock --probe '<cmd>' -- <cmd>`). Exact when it exists. But the user's layer has to know, per command, a probe that agrees with the real run's selection. Most commands have no such mode. The selection would run twice, and a probe that drifts from the real selector silently admits heavy work. Deferred as a Follow-up, an optional precision layer on top of D5, not a replacement.
- **C. Start at once and SIGSTOP the process group when it outlives the grace window, then SIGCONT on its turn.** Rejected on four counts:
  - *Timers.* Node and Playwright timers run on a monotonic clock that keeps advancing while a process is stopped. On SIGCONT, test, webServer and navigation timeouts fire at once, which reproduces the timing failures the requirements started from.
  - *Ports and memory.* A stopped dev server keeps its port bound and its memory resident, so the run it waits behind can collide with it.
  - *Group coverage.* Playwright's browsers and webServers run in their own groups (Evidence), so a group stop misses them.
  - *Deadlock.* A stopped run that already holds an inner project lock, such as descvi's today, blocks the very holder it waits behind.
- **D. Start at once and kill-and-requeue on overrun.** Rejected. It wastes the work done in the grace window. It breaks commands with side effects at exit: descvi's `record-run.mjs` writes a receipt when its child ends. And it needs every wrapped command to be idempotent, which `ocs lock` cannot know.
- **E. The express lane (chosen).** The grace window from C without the stop, gated by A's history and capped by a slot count.

### D6. Spawning, signals and exit status (R8)

**Spawn by `os.fork` and `os.execvpe`, with a handshake.** `subprocess.Popen` cannot be used here (Evidence). The wrapper does this:

1. It creates a pipe with `os.pipe()`. Both ends are non-inheritable by default (PEP 446), so neither survives an exec.
2. It calls `os.fork()`. **In the child**, in this order:
   1. Reset SIGINT, SIGTERM, SIGHUP, SIGPIPE and SIGXFSZ to `SIG_DFL`. This is the first act, so the wrapper's Python handlers never run inside the child. A signal forwarded during the handshake, or a terminal Ctrl-C before `setpgrp`, ends the child by that signal before exec. The exit-status rule already covers this: 128 plus the signal the wrapper received.
   2. `os.setpgrp()`.
   3. Close the write end.
   4. Read one byte from the read end, then close the read end.
   5. If the byte is not `g` (EOF, because the wrapper died), `os._exit(125)` without running anything.
   6. When D6 "Stdin" says so, `dup2` an opened `/dev/null` onto fd 0.
   7. `os.execvpe(argv[0], argv, env)`, with `OCS_LOCK_HELD` in `env`.
   8. If exec raises, write `ocs lock: cannot run <argv0>: <error>` to fd 2 and `os._exit` with 127 (not found) or 126 (any other error).
3. **In the parent:**
   1. Close the read end.
   2. Read the child's `lstart` from a pinned `ps -o lstart= -p <child pid>`. The child exists and is blocked on the read.
   3. Under the flock, and only if the ticket file still exists (D1 "Ticket rewrites"), write `pgid = child pid` and `childStarted = that lstart in epoch seconds` through the tmp file and rename. If the file is gone (released by hand), the wrapper still lets the child run: it goes on to the next step and logs `released before start`.
   4. Write `g` and close the write end.
   5. Wait for the child with `os.waitpid`.

Why this holds:

- The child closes its copy of the write end before reading. So when the parent dies before writing `g`, the kernel closes the last write end and the child sees EOF.
- The read end is closed before exec, and both ends are non-inheritable besides. So the command sees only fds 0–2 from the wrapper.
- A wrapper SIGKILLed before the ticket write leaves a child that exits 125 without running anything. Once the command runs, the ticket names its group.

**Stdin.** When the wrapper's stdin is a terminal, the child's stdin is `/dev/null`. A command in a background process group that read the terminal would be stopped by SIGTTIN and hold its slot while stopped. There is no option to inherit the terminal (Scope), so a command that must read the terminal runs unwrapped. Non-terminal stdin, such as a pipe or a file, is always inherited, and stdout and stderr are always inherited. A holder group whose members are all in state `T`, stopped by some other cause, is shown as `stopped` in `status` and in wait notes. It still counts as a holder, and `ocs lock release` (D7) frees its slot.

**While waiting.** On SIGINT, SIGTERM or SIGHUP the wrapper removes its ticket, logs the event and exits with status 128 plus the number of the signal it received.

**While held or express:**

- The first SIGINT, SIGTERM or SIGHUP is forwarded to the child's group as **SIGINT**. This is descvi's rule: test runners clean up from their SIGINT handler, and Playwright stops its out-of-group browsers and webServers from that handler (Evidence). Because the child is not in the terminal's foreground group, a terminal Ctrl-C reaches the group only through this one forward, which avoids the double SIGINT llmv guards against.
- A second signal sends SIGKILL to the group.
- **After the child exits**, the wrapper waits for the original group to empty for at most `OCS_LOCK_GROUP_WAIT` seconds. The default is 10 s, a configurable default: long enough for a runner's children to finish their own exit cleanup in the common case, short enough that the caller is not held hostage by a member the command left behind, such as a server started with `&`.
  - If the group empties within the window, the wrapper appends its history entry (every D5 field) and removes its ticket. If the ticket was released by hand, the remove is a no-op, and history records `released: true`.
  - If members remain at the end of the window, the wrapper appends its history entry and prints one stderr line naming the remaining members and `kill -INT -<pgid>`. It **leaves its ticket in place** and exits with the status the rule below gives. D1's orphan-group rule then holds the slot until the group empties, and the next waiter or `status` clears the ticket.
  - The tradeoff: the second-signal SIGKILL escalation no longer covers members that outlive the window, because the wrapper is gone.

**Exit status, one rule:**

- If the wrapper received a signal (while waiting, or forwarded while holding), it exits 128 plus the number of **the signal it received**, whatever the child did.
- Otherwise it exits with the child's own status, or with 128 plus n when the child died of signal n.

**SIGKILL of the wrapper.** Nothing runs in the wrapper. The orphan-group rule in D1 keeps the slot held while the original group has members. The next waiter clears the ticket once the group is empty. Unlike descvi, there is no manual clear step for the dead-wrapper case. Unlike llmv, the next run does not start beside a still-running orphan. If the orphan is stuck, `status` shows it and `release` frees its slot.

Forwarding as SIGINT for every command is the owner's ruling on Q1.

### D7. CLI surface, `status` and `release`

```text
ocs lock [--label TEXT] -- <command> [args...]
ocs lock status [--json]
ocs lock release <ticket>
ocs lock --help
```

**Running a command.**

- **The command.** It is exec'd from argv with no shell. A user who wants a pipeline passes `sh -c '...'`.
- **The label** defaults to the argv joined by spaces.
- **Wait notes.** At the first wait, and every 60 s after, one stderr line gives:
  - the position in the queue
  - the holder's label, cwd and pid
  - how long it has held, and its recent CPU (below)
  - whether it is stopped
  - whether the head waiter is stopped, with its ticket and `ocs lock release <ticket>`
  - the limit reason
  - `OCS_LOCK=off runs without queuing`, and `ocs lock release <ticket> frees a stuck holder's slot`
- **Event log.** Each wrapper appends one line per lifecycle event to `<dir>/events.log`, under the flock: queued, admitted with reason, express, overran, signal received with its name, forwarded, released by hand (with the releaser's pid), and ended. The file is trimmed to its last 5000 lines when it passes 10000. `status` reads it for recent activity, and gate G1 reads it for the signal a wrapper received.

**`status`.** First, under the flock, it removes dead tickets with no original group (D1 "Clearing") and sets aside unparsable ones. If the directory is not writable it skips this and says so. Then it takes two pinned `ps` samples, `OCS_LOCK_STATUS_SAMPLE` seconds apart (default 2 s). The figure is for display only, and two seconds is long enough to tell a working run from a sleeping one. It prints:

- **Each holder and express run:**
  - the ticket name, label, repo and pid
  - **elapsed time** since `heldAt` or `expressAt`
  - **recent CPU**: the CPU time gained between the two samples, divided by the interval, in cores. It is summed over the holder's original group and every process descended from those members by `ppid`, so Playwright's detached browsers and webServers count while their parents live.
  - total CPU time over the same set, and the member count
  - whether it is stopped (all members in `T`) or overran
- each waiter in order, with how long it has waited. A waiter whose wrapper is in state `T` (stopped, for example by Ctrl-Z) is marked `stopped`, with `ocs lock release <ticket>` named next to it. A stopped head never polls, so while it stays the head nothing behind it is admitted.
- the current admission reason from D4, with holders, `max`, load1, cores, load per core and memory pressure
- for each key seen in the last 7 days, the last five durations, and how many overran or were interrupted

A holder with a long elapsed time and near-zero recent CPU is what a stuck holder looks like, including one blocked in an inverted lock order. `status` labels such a holder `possibly stuck`: recent CPU below 0.05 cores **and** elapsed time longer than every duration in its key's history (or 10 minutes when the key has none). The label is advisory: nothing in admission reads it.

`status --json` prints the same as one object, for the check.

**`release <ticket>`.** This removes one named ticket by hand. `<ticket>` is the name `status` prints, or its unique numeric prefix.

It **refuses**, with exit 1 and the reason on stderr, when:

- the argument matches no ticket, or more than one
- the ticket is the caller's own enclosing ticket (`OCS_LOCK_HELD`), which would let a nested run free its parent's slot
- the queue directory is unavailable

What it **does**, under the flock:

- It removes the ticket file and appends `released by hand` to `events.log`, with the ticket's label and the releaser's pid.
- It prints the ticket's label, pid and pgid, followed by `the process was not signalled; to stop it: kill -INT -<pgid>`.

What it **does to the process**: nothing. It sends no signal.

- A released holder's command runs on, unqueued, and its slot is free at once.
- When that holder ends, its wrapper finds its ticket gone, appends history with `released: true`, and exits as D6 says.
- A released waiter notices at its next poll that its ticket is gone. It prints `ocs lock: ticket released by hand; running without queuing` and runs its command unqueued. Releasing a waiter is a way to let it skip the queue, and Principle 1 says a lost ticket never fails the run.

Exit 0 means the ticket was removed. Exit 2 is a usage error.

**The `#:` summary:** `Run a command when this machine's queue of heavy runs gives it a turn; status shows who runs and who waits.`

### D8. descvi's guarantees and what `ocs lock` gives (R6)

| # | Guarantee descvi's lock gives today | Where | `ocs lock` | Note |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Heavy runs of all checkouts are mutually exclusive | `acquire` (`mkdir`) | Provided as a load-aware limit. Strict exclusion with `OCS_LOCK_MAX=1` **and** `OCS_LOCK_EXPRESS=0` | Admitting more than one under low load is R4's intent. A strict holder's recorded settings bind every caller while it holds, so no rule admits a second run beside it (D4 "Settings across callers"). A run started by a non-strict caller while no strict run holds is admitted by that caller's own settings, so strict exclusion is machine-wide only if every caller sets it |
| 2 | Nested detection: a run inside the holder does not wait for itself | `HOLDER_ENV` / `lockDecision` → `nested` | Provided | D2, `OCS_LOCK_HELD` |
| 3 | The lock is held only over the heavy part: taken after selection, and not at all for an empty or lock-free selection | `gates.mjs` `needsMachineLock`, `e2e-select.mjs` `needsLock` | **Partly provided** | The express lane (D5) lets a no-work run skip the wait whenever its key has a clean short run in history. Not provided: the ticket covers a heavy run's light prefix (selection, a few seconds), and a no-work run of a key without such history waits its turn. The exact boundary needs the project's own selector, which R1 forbids `ocs lock` to know. `--probe` (Follow-up) would close most of the gap without project code |
| 4 | Holder label | owner line `label pid token worktree at` | Provided | Ticket `label`, `pid`, `cwd`, `repo`, `heldAt`, shown in wait notes and `status` |
| 5 | The command runs in its own process group, and the first graceful signal is forwarded to it as SIGINT | `runUnderMachineLock` `onSignal` | Provided | D6. The second signal is SIGKILL to the group, where descvi only reports |
| 6 | Release only after the child exited and its group emptied | `groupAlive` loop | Provided | The slot is released only after the group empties. The wrapper itself waits at most `OCS_LOCK_GROUP_WAIT` (D6), and D1's orphan-group rule holds the slot after that. Like descvi's, the group covers neither Playwright's detached browsers nor its webServers, which Playwright stops itself on SIGINT |
| 7 | A child killed by a non-graceful signal keeps the lock (descendants unaccounted) | `keptReport` | Provided differently | The ticket is held while the original group has members (D1). A group that has emptied releases at once, with no manual step |
| 8 | Only this run's lock is ever removed (token check) | `release` | Provided | Each run removes only its own ticket file. `ocs lock release` removes another's only when a person names it |
| 9 | A dead holder is never auto-removed: exit 75 and `pnpm lock:clear` | `acquire` → `stale` | **Deliberately not provided** | R2 requires automatic clearing. `ocs lock` replaces the manual step with pinned pid plus start time plus the original-group check, which covers the case descvi's refusal protects (descendants still running). `ocs lock release` remains for a live but stuck holder |
| 10 | Off in CI and by a switch | `GITHUB_ACTIONS`, `DESCVI_MACHINE_LOCK=off` | Provided | `OCS_LOCK=off`. In CI, by construction: no project code calls `ocs lock` (R1), and CI has no user layer |
| 11 | A test-only lock path | `DESCVI_MACHINE_LOCK_PATH` | Provided | `OCS_LOCK_DIR` |
| 12 | The detached child cannot be stopped by reading the terminal: stdin is closed unless `--ui`/`--debug` | `with-lock.mjs`, `machine-lock.mjs` spawn | Provided | D6: terminal stdin becomes `/dev/null`. There is no inherit option: descvi's `--ui`/`--debug` path, an interactive Playwright session, runs unwrapped. A stopped group is shown in `status`, and `release` frees its slot |

**Coexistence until retirement: what is guaranteed, and what is not.**

- **`ocs lock` outside, descvi's lock inside.** This is the supported order, and the docs and the example rule require it. No deadlock can occur in it. Every run waits first in the `ocs lock` queue, which never waits on descvi's lock, and then in descvi's lock, which never waits on the `ocs lock` queue. There is no cycle.
- **descvi's lock outside, `ocs lock` inside**, as in `pnpm with-lock -- ocs lock -- <cmd>`. **Unsupported.** It can deadlock:
  - run A holds descvi's lock and waits in the `ocs lock` queue
  - every `ocs lock` holder waits in descvi's lock behind A
  - D4 refuses A `at max`

  **This contradicts R6's wording** ("must not deadlock when one run is inside the other"). The plan narrows R6 to the supported order, by the owner's ruling (Q3).

  What the plan provides for the inverted case:
  - `status` shows the holders with long elapsed time, near-zero recent CPU and the `possibly stuck` label.
  - The wait note names `ocs lock release`.
  - Releasing one holder's ticket lets A in, without signalling anything.
  - `OCS_LOCK=off` on A's command avoids the queue entirely.

  The docs name the outermost rule in every place they show `ocs lock` together with a project's own lock wrapper.

**What descvi-lead would do later** (recorded, not done here):

1. Have the user's layer wrap descvi's heavy commands with `ocs lock`, outermost.
2. Remove `machine-lock.mjs`, `with-lock.mjs`, `lock-clear.mjs` and the `runUnderMachineLock` calls. Once descvi's lock is gone, the inverted order no longer exists for descvi.
3. Choose `OCS_LOCK_EXPRESS=0` if strict exclusion is needed.
4. Accept row 3's residual, or adopt `--probe` once it exists.

The record goes to `.agents/docs/open-threads.md` (B4).

## Interfaces

- **Environment variables:** `OCS_LOCK` (off), `OCS_LOCK_DIR`, `OCS_LOCK_HELD` (set by the wrapper and read by nested runs and by `release`), `OCS_LOCK_MAX`, `OCS_LOCK_LOAD_PER_CORE`, `OCS_LOCK_SETTLE`, `OCS_LOCK_GRACE`, `OCS_LOCK_EXPRESS` (0 turns the lane off), `OCS_LOCK_EXPRESS_LOAD_PER_CORE`, `OCS_LOCK_MEM_PSI`, `OCS_LOCK_GROUP_WAIT`, `OCS_LOCK_STATUS_SAMPLE`, and the test-only `OCS_LOCK_TEST_SAMPLE`, `OCS_LOCK_TEST_DIE_BEFORE_HANDSHAKE` and `OCS_LOCK_TEST_RELEASE_BEFORE_PGID`. All test-only variables are honoured only with `OCS_LOCK_DIR` set. These names are binding across all stories.
- **Files under the queue directory:** `queue.lock`, `last-admit`, `history.jsonl`, `events.log`, tickets `NNNNNNNNNN-xxxxxxxx.json`, and set-aside `*.bad`.
- **Pure functions the check imports by loading `plugin/libexec/ocs-lock` with `importlib.machinery.SourceFileLoader`:**
  - `admit(sample, holders, settings, now, last_admit) -> (bool, reason)`. Each holder carries its recorded `max` and `express`.
  - `express_eligible(key, history, live_tickets, sample, settings) -> bool`. `live_tickets` carry their recorded `express`.
  - `alive(ticket, ps_table) -> bool`
  - `original_group(ticket, ps_table) -> list of pids`
  - `holder_tree(ticket, ps_table) -> list of pids` (the original group plus `ppid` descendants)
  - `recent_cpu(tree_before, tree_after, ps_before, ps_after, seconds) -> cores`
  - `parse_ps(text) -> ps_table`, where `lstart` becomes epoch seconds
- **Exit status of a run:**
  - 128 plus the received signal's number, after a signal while waiting or holding
  - otherwise the command's own status, or 128 plus n for a child that died of signal n
  - 125 for a child whose wrapper died before the handshake
  - 126 or 127 for a command that could not be exec'd
  - 2 for a usage error (no command after `--`, an unknown option)
- **Exit status of `release`:** 0 removed, 1 refused, 2 usage error.

## Stories

### B1. The queue: tickets, liveness, nesting, off-switch, spawn, signals and history entries (R2, R3, R7, R8)

- **scope:** `plugin/libexec/ocs-lock`, `dev/libexec/check-ocs-lock`

**What.**

- Create `plugin/libexec/ocs-lock` (Python 3.9, executable, with the D7 `#:` line). It implements D1, D2, D3, D6 and D7's run path, including the event log. It also appends a history entry with every D5 field when a run ends (D6). B3 adds the reading side: eligibility, trimming and the status history columns.
- In this story admission is D4 reduced to rule 1, plus a fixed effective max: no holders, or fewer holders than the effective max, with no load test. B2 replaces this with the full `admit`.
- Create `dev/libexec/check-ocs-lock` (Python, executable, with a `#:` line), after the precedent in Evidence ("How a check reaches a worktree's plugin"):
  - It resolves the plugin from `KEIN_ROOT`, which `dev/kein-dev` sets to the worktree's `plugin/`, or which a scratch-copy mutation sets by hand.
  - It calls `$KEIN_ROOT/libexec/ocs-lock` directly.
  - It runs every case with `PATH=$KEIN_ROOT/bin:/usr/bin:/bin:<python3's dir>`, so a nested `ocs` inside a command resolves to the same plugin, and no other harness's `bin/` is on PATH to trigger the dispatcher's refusal.
  - It uses a temp `OCS_LOCK_DIR`, stub commands and no network.

**Acceptance.** The check proves each of these, observably:

1. **Starts at all.** `ocs-lock -- sh -c 'echo ran > $F'` with an empty queue exits 0 within 3 s, and `$F` holds `ran`. A spawn that deadlocks fails here first.
2. **FIFO.** With `OCS_LOCK_MAX=1`, a holder `sleep`s. Three waiters start one after another, each only after the previous one's `queued` line appears in `events.log`, and each appends its name to a file when it runs. The file's order matches the waiters' ticket numbers: `w1 w2 w3`. Cases 3, 9, 11 and 15 sequence their processes the same way, by the `queued` line, never by a fixed delay.
3. **Dead ticket.** A ticket naming a pid that does not exist is removed, and the waiter behind it runs within 2 s (D1's promise).
4. **Reused pid.** A ticket naming the check's own live pid with a different `started` is removed, and the waiter runs.
5. **Pinned ps** (round-1 architect BLOCK on locale and zone):
   - **5a, time zone.** The holder runs under `LC_ALL=C TZ=Asia/Seoul`, and the waiter under `LC_ALL=C TZ=UTC`. The waiter waits until the holder ends, and the holder's ticket is never removed while it runs.
   - **5b, locale.** A holder started under `LC_ALL=ko_KR.UTF-8` writes a ticket whose `started` is a non-null integer within 2 s of the epoch time at which the check started it, and prints no "cannot read process start time" note.
6. **Nesting.**
   - With `OCS_LOCK_MAX=1` and an outside holder present, `ocs lock -- true` run from inside an admitted holder exits 0 and creates no second ticket.
   - A stale `OCS_LOCK_HELD`, naming a missing file, queues normally.
   - **Inside an orphaned group:** after case 11's SIGKILL, a nested `ocs lock -- true` started from inside the orphaned group exits 0 with no ticket, at `OCS_LOCK_MAX=1`. Case 11's child runs a stub that starts the nested call once a marker file appears.
7. **Off-switch.** `OCS_LOCK=off ocs-lock -- true` exits 0 immediately while a holder is at max, and creates no ticket.
8. **Exit status.**
   - `ocs-lock -- sh -c 'exit 7'` exits 7.
   - A child that kills itself with SIGTERM gives 143.
   - `ocs-lock -- /nonexistent` gives 127.
9. **Signal while waiting.** SIGTERM to a waiting wrapper removes its ticket. The wrapper exits 143, and the queue behind it moves.
10. **Signal while held.** SIGTERM goes to a holding wrapper whose stub traps INT, writes a marker and exits 0. Then:
    - The marker exists, so SIGINT reached the group.
    - The ticket is removed after the group empties.
    - The wrapper exits 143: 128 plus the SIGTERM it received, whatever the stub's own status.
    - `events.log` has `signal SIGTERM` and `forwarded SIGINT`.
11. **SIGKILLed wrapper.** SIGKILL goes to a holding wrapper whose child runs `sleep 3`. The next waiter stays out until that sleep ends, then is admitted within 2 s. This is the orphan-group rule.
12. **Reused pgid.** A dead ticket whose `pgid` names a live process with a `childStarted` different from that process's `lstart` is cleared.
13. **Handshake on wrapper death** (round-2 critic BLOCK on the spawn). With `OCS_LOCK_TEST_DIE_BEFORE_HANDSHAKE=1`, the wrapper SIGKILLs itself after `fork` and before the ticket write. Within 3 s:
    - the child has exited with 125: the check finds no process with the child's pid, which the wrapper's stderr names
    - the command's marker file is never written
14. **No leaked fds, default signals.** `ocs-lock -- sh -c 'for fd in 3 4 5 6 7 8 9; do (: <&$fd) 2>/dev/null && echo open $fd; done; trap'` prints no `open` line. Its `trap` output does not list `PIPE` or `XFSZ` as ignored.
15. **Junk files.** A non-JSON file under a valid ticket name, a stale `.tmp` and a foreign `notes.txt` are all present. The junk ticket is renamed to `.bad`, FIFO (case 2) still holds, and no run goes unqueued.
16. **Release before the `pgid` write.** With a test hook that removes the ticket between admission and the `pgid` write (`OCS_LOCK_TEST_RELEASE_BEFORE_PGID=1`, honoured only with `OCS_LOCK_DIR`), the ticket is not recreated, the command still runs, and `events.log` has `released before start`.
17. **Fail-open.** With `OCS_LOCK_DIR` pointing at a read-only directory, the command runs, exits as it does, and stderr carries `queue unavailable`.
18. **Terminal stdin.** Under a pty from Python's `pty` module, `ocs-lock -- sh -c 'read x; echo got:$x'` ends within 3 s and prints `got:`. Its stdin is `/dev/null`, so it is never stopped. An unknown option such as `--stdin` exits 2.
19. **History entry.** After cases 1, 8 and 10, `history.jsonl` has one entry per run, with `key`, `durationS`, `exit`, `signal`, `forwarded`, `express: false`, `overran: false` and `released: false`. Case 10's entry has `forwarded: true`.
20. **Help.** `$KEIN_ROOT/bin/ocs help`, run under the case PATH, lists `lock` with the D7 summary.
21. **Bounded group wait.** With `OCS_LOCK_GROUP_WAIT=2` and `OCS_LOCK_MAX=1`, a command that starts `sleep 5 &` in its group and exits 0 makes the wrapper exit 0 within 3 s, naming the remaining member and `kill -INT -<pgid>` on stderr. A waiter started after it stays out until the sleep ends, then is admitted within 2 s.
22. **Nesting without the variable.** Inside an admitted holder at `OCS_LOCK_MAX=1`, `env -u OCS_LOCK_HELD ocs lock -- true` exits 0 and creates no ticket.

**Verification.**

- `dev/kein-dev check-ocs-lock` exits 0 and prints its pass count.
- Mutation RED proofs only for cases a review named BLOCK (AGENTS.md), each run as `KEIN_ROOT=<scratch>/plugin python3 dev/libexec/check-ocs-lock --only <section>`:
  - **Case 5a** (round-1 architect, locale and zone): drop the `TZ` pin. The waiter must remove the live holder's ticket, so 5a fails.
  - **Case 5b** (same finding): drop the `LC_ALL` pin. `started` becomes `null` with the note, so 5b fails.
  - **Case 13** (round-2 critic, spawn): remove the child's close of the write end. Case 13 must fail by timeout.
- If a RED proof passes, the check does not test what it claims. Stop and fix the check before B2.
- Failure behaviour: any red case blocks B2, because B2 and B3 build on the ticket loop.

**Gate — G1 Bash-tool timeout.**

- **Claim:** we know what a Claude Code Bash-tool timeout does to an `ocs lock` call, well enough to describe it in the docs, and the queue stays correct whatever it does.
- **What G1 decides, and what it checks.**
  - **It decides only doc wording:** which sentences the docs carry about a tool timeout and backgrounding. The docs state what was observed. No observation of this kind stops work.
  - **It checks one thing that can stop work: queue correctness**, as defined below.
- **Setup.** From a Claude Code session in this worktree:
  - `WT` is the worktree.
  - `OCS_LOCK_DIR` and `M` are scratch paths.
  - Every call is `KEIN_ROOT=$WT/plugin PATH=$WT/plugin/bin:/usr/bin:/bin $WT/plugin/libexec/ocs-lock ...`, the check's precedent, so the dispatcher's refusal cannot intervene.
  - The command under test is `sh -c 'echo started >> $M; trap "echo INT >> $M; exit 130" INT; trap "echo TERM >> $M; exit 143" TERM; trap "echo HUP >> $M; exit 129" HUP; sleep 600'`.
- **Runs.** Each run is one Bash-tool call with `timeout` 5000 ms:
  1. **Holding:** the queue is empty when the call starts.
  2. **Waiting:** an outside holder, `ocs-lock -- sleep 120` with `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0`, is started first from a separate shell outside the tool call. The call itself carries the same two settings.
- **Record**, for each run and with no expected values:
  - what the Bash result said
  - `$M`
  - the run's `events.log` lines
  - whether the wrapper pid (from `queued`) and every process of its original group are alive afterwards (one pinned `ps`), noted at the end of the call and again 10 s later
  - `status --json` before any further step
  - the context: main session or subagent, an explicit timeout (5000 ms here), and `claude --version`

  If `queued` is missing, or (holding run) `started` is missing from `$M`, the call never ran as intended. Fix the call and repeat. This is a setup error, not a result.
- **Doc wording from the record.** Every sentence G1 adds is stated under its context: "observed in <main session or subagent>, with an explicit timeout, on Claude Code <version>: …". G1 runs only the explicit-timeout path. The default-timeout path (a subagent's call past the 120 s default being moved to the background) is covered only by the cited finding and by the timeout-and-background rule, and the docs say so.
  - If the Bash result reports the call as backgrounded, or the wrapper is alive after the call, the docs say that a timeout moves the call to the background and the run goes on.
  - If the wrapper is dead and some process of the original group is still alive 10 s later, the docs say that a timeout can leave the command running unqueued until it ends, that `ocs lock status` shows it, and how to stop it (`kill -INT -<pgid>`).
  - If `events.log` shows a signal received, the docs name that signal and say the command also gets SIGINT from the wrapper. If `$M` shows the command received a signal directly as well, the docs say the tool signals the whole process tree.
  - If none of these was observed (everything dead, nothing logged), the docs say a timeout ends the call and its command, and the queue clears itself.
  - When the two runs differ, the docs state each under its condition ("while it waits … / while it runs …").
  - In every case the docs carry the timeout-and-background rule (B4).
- **Queue correctness, the only stop.**
  1. Right after each run's record, start a waiter, `ocs-lock -- true` with `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0`. For the waiting run, first let the outside holder finish or kill it.
  2. Correct: while any process of the run's original group is alive, the waiter waits. Once the wrapper is dead and the group is empty, the waiter is admitted within 2 s (D1's promise).
  3. A violation is either of:
     - the waiter is admitted while the run's group still has members
     - the waiter is still blocked by the run's ticket more than 2 s after the wrapper died and the group emptied
  4. A violation stops work before B2, to be diagnosed with `/kein:diagnose`. Nothing else in G1 stops work.

### B2. Load-aware admission, settings across callers, `status` and `release` (R4, R6 as narrowed)

- **scope:** `plugin/libexec/ocs-lock`, `dev/libexec/check-ocs-lock`

**What.**

- Replace B1's fixed admission with D4 in full: `admit` with its seven rules and its `last_admit` argument, the effective max from holders' recorded settings, the samplers for darwin and Linux, `last-admit`, the defaults, and the `OCS_LOCK_TEST_SAMPLE` seam.
- Add `ocs lock status [--json]` as D7 says, including its dead-ticket clearing: elapsed time, recent CPU over the holder tree, stopped and `possibly stuck` labels, waiters, and the admission reason with its numbers. The history columns wait for B3.
- Add `ocs lock release <ticket>` as D7 says.

**Acceptance.**

1. **Table test of `admit`.** Each of the seven rules decides at least one row, with the reason word asserted. The core of the assertion is:

   ```python
   assert admit(S(load1=9, cores=10, mem=1), [H(max=2)], cfg(max=2, settle=0), now, last_admit=0) == (False, "load")
   assert admit(S(load1=9, cores=10, mem=4), [], cfg(), now, last_admit=0) == (True, "empty")
   assert admit(S(load1=1, cores=10, mem=4), [H(max=2)], cfg(max=2, settle=0), now, last_admit=0) == (False, "memory critical")
   assert admit(S(load1=1, cores=10, mem=1), [H(max=2)], cfg(max=2, settle=60), now, last_admit=now - 5) == (False, "settling")
   assert admit(S(load1=1, cores=10, mem=1), [H(max=1)], cfg(max=2, settle=0), now, last_admit=0) == (False, "at max")
   ```

   The last row asserts that a holder's recorded `max` binds the head. No row admits with at least one holder under memory critical, load at or above the limit, or memory warn.
2. **Integration under seams.**
   - With `OCS_LOCK_TEST_SAMPLE="1 10 1"`, `OCS_LOCK_SETTLE=0` and `OCS_LOCK_MAX=2`, a second run starts while the first holds.
   - With `"9 10 1"` it waits until the first ends.
   - With `"1 10 1"` and `OCS_LOCK_SETTLE=30`, a second run started within 1 s of the first's admission waits, and `status --json` reports `"reason": "settling"`.
3. **A strict holder binds a default caller.** A holder started with `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0` holds, at seam `"1 10 1"` and settle 0. A second caller with default settings waits with reason `at max`, and is admitted once the strict holder ends.
4. **Status figures.**
   - `status --json`, while a CPU-busy run holds and one waits, reports for the holder an `elapsedS` > 0 and a `recentCpu` >= 0.5 cores.
   - It reports `holders: 1`, `max`, `load1`, `cores`, `loadPerCore`, `memory`, `reason`, and a `waiting` array of length 1.
   - A `sleep` holder reports `recentCpu` < 0.05.
5. **Detached descendants count.** A holder runs a script whose child starts a CPU-busy grandchild in a new session (`os.setsid()`, then a 5 s busy loop). While the grandchild runs, the holder reports a `recentCpu` >= 0.5 cores, through the `ppid` tree.
6. **Stopped and possibly stuck.**
   - A holder whose child is stopped with `kill -STOP` shows `stopped: true`.
   - A `sleep` holder whose key has history entries all shorter than its elapsed time shows `possiblyStuck: true`. With `OCS_LOCK_MAX=1` the waiter behind it still waits, because the label is advisory.
7. **`status` clears with no waiter present.** A ticket naming a dead pid with no original group, and no waiter in the queue, is gone after one `status` call. That call's output does not list it.
8. **Release in the inverted order.** Settings: `OCS_LOCK_MAX=1`, `OCS_LOCK_EXPRESS=0`, seam `"1 10 1"`, `OCS_LOCK_SETTLE=0`.
   - Holder B is `ocs-lock -- sh -c 'until mkdir $L; do sleep 0.5; done; rmdir $L; echo B-done > $FB'`.
   - Run A first does `mkdir $L`, then runs `ocs-lock -- sh -c 'echo A-ran > $FA'`, then removes `$L`.
   - A waits for 5 s without being admitted: the deadlock exists, as D8 says.
   - `ocs-lock release <B's ticket>` exits 0 and prints B's pgid and the `kill -INT` hint.
   - A is then admitted within 3 s. B is not signalled: `$FB` reads `B-done` after A removes `$L`, and B's history entry has `released: true`.
9. **Release refusals.**
   - An unknown name exits 1.
   - An ambiguous prefix exits 1.
   - Releasing the ticket in the caller's own `OCS_LOCK_HELD` exits 1 and leaves the ticket in place.
10. **Released waiter.** Releasing a waiting ticket makes that waiter print `ticket released by hand` and run its command unqueued.
11. **Stopped head waiter.** With no holders, a head waiter is stopped with SIGSTOP, and a second waiter queues behind it. `status --json` marks the head `stopped`, and the second waiter's note names the head's ticket and `ocs lock release`. Releasing the head admits the second waiter within 2 s.
12. **No machine numbers.** Every numeric constant in `admit`, `express_eligible` and the defaults table of `plugin/libexec/ocs-lock` is one of D4's, D5's or D7's configurable defaults, and none is this machine's core count or incident load. A reviewer checks this against Principle 2. The check itself asserts that the defaults equal D4's and D5's tables.

**Verification.**

- `dev/kein-dev check-ocs-lock --only admission`, then `--only status`, then the whole check.
- One mutation RED proof, for the case round-2's architect BLOCK named (admission past memory with a holder present): on a scratch copy, insert ahead of rule 2 a rule that admits whenever holders are below the effective max. The `memory critical` row must fail.
- Failure behaviour:
  - If case 8's A is admitted before the release, some rule is bypassing the effective max. Stop.
  - If B is signalled by the release, D7 is broken. Stop.
  - If the darwin sampler cannot read `kern.memorystatus_vm_pressure_level` here (`sysctl` absent from the sandbox), it must count as normal (D4), and a row covers the unreadable case. A sampler that raises is a defect, and B3 waits for it.

### B3. The express lane: eligibility, trimming and the status history (R5)

- **scope:** `plugin/libexec/ocs-lock`, `dev/libexec/check-ocs-lock`

**What.**

- Implement D5's reading and deciding side on the history entries B1 writes:
  - `express_eligible` with the clean-short-run rule, the effective express value from holders' recorded settings, and the saturation ceiling
  - the express start
  - the overran transition after the ticket's own recorded `grace` (a holder from then on)
  - the slot cap, and `OCS_LOCK_EXPRESS=0` as off
  - trimming
- Add history to `status`: the last five durations per key, and how many overran or were interrupted.

**Acceptance.**

1. **Eligible short run.** History has one clean entry for key K (`durationS: 2, exit: 0, signal: null, forwarded: false`). A holder holds at `OCS_LOCK_MAX=1`, with the load seam at `"8 10 1"`: above `load_per_core`, below saturation. `ocs-lock -- sh -c 'exit 0'` with argv matching K exits within 2 s, while the holder still holds. Its history entry has `express: true, overran: false`.
2. **No history waits.** The same command with no history waits for the holder.
3. **Interrupted or failed short runs do not count.** Each of these waits for the holder:
   - K's only short entry has `forwarded: true` and `exit: 130`.
   - K's only short entry has `signal: "SIGTERM"`.
   - K's only short entry has `exit: 1`.
4. **Saturation closes the lane.** The case 1 command with the seam at `"10 10 1"` waits for the holder.
5. **Lane off, and a strict holder closes it.**
   - The case 1 command with `OCS_LOCK_EXPRESS=0` waits.
   - With default settings, but behind a holder whose recorded `express` is 0, it also waits.
6. **Overrun, by the ticket's own grace.** An eligible express run of a 3 s loop, started with `OCS_LOCK_GRACE=1`, is observed by a `status` caller whose own `OCS_LOCK_GRACE` is 30. It:
   - shows in `status --json` as `state: "express", overran: true` after 1 s
   - makes holders 2
   - is not stopped: its marker file is written after the loop
   - records `overran: true`
7. **Slot cap and re-check.** At `OCS_LOCK_MAX=1` with the seam at `"8 10 1"` and `OCS_LOCK_EXPRESS=1`, two eligible 2 s commands start together behind a holder. The second waits while the first express ticket lives, then starts as express within about 2 s of the first ending, while the holder still holds.
8. **Memory closes the lane.** With the seam at mem 2 an eligible command waits.
9. **Shared key across worktrees.** Two `git worktree`s of one temp repository produce the same `key` for the same argv. A different repository produces a different key.
10. **Trimming.** A `history.jsonl` of 2001 lines is rewritten to at most 20 entries per key after the next run ends.
11. **Nesting inside an express run.** A nested `ocs lock`, started within the express run's grace window, creates no ticket (D2).
12. **A strict head behind an express run in grace.** A default caller's eligible run starts as express behind holder H. H ends while that run is inside its grace window. A strict head (`OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0`) then waits with reason `at max` until the express run ends, instead of being admitted under rule 1.

**Verification.**

- `dev/kein-dev check-ocs-lock --only express`, then the whole check.
- No mutation RED proof: no review named a B3 case BLOCK (AGENTS.md).
- Failure behaviour: if case 6 shows the express run stopped or killed, D5's no-stop guarantee is broken. Stop.

### B4. Docs, guide reference, and the retirement record (R6 as narrowed, R9)

- **scope:** `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`, `docs/en/guides/customizing.md`, `docs/ko/guides/customizing.md`, `plugin/skills/guide/SKILL.md`, `plugin/skills/guide/references/lock.md`, `.agents/docs/open-threads.md`

**What.** Load `/kein:standing-prompt` before editing the guide skill and its reference. Every text is written for anyone running parallel worktrees or sessions on one machine. None names descvi, this machine or its numbers.

**The timeout-and-background rule.** This text appears, adapted to each place, in the `cli.md` section, the `customizing.md` example rule and `references/lock.md`:

- An agent tool's call timeout covers the time spent waiting in the queue as well as the run.
- The Bash tool's foreground timeout is capped at 10 minutes (600000 ms). Run `ocs lock` in the foreground, with a timeout that covers the expected wait plus the run, only when both fit under that cap.
- Otherwise run it with `run_in_background` and wait for its completion **in the same turn**, using the completion notification or a Monitor until-loop.
- A subagent must not end its turn while the run is pending. A backgrounded call returns at once, and a subagent that then ends its turn hands back nothing.

**Per file:**

- **`cli.md` (en and ko):**
  - Add a `lock` row to the command table, using the D7 summary.
  - Add a `### ocs lock` section covering:
    - usage and FIFO
    - the load rule with its defaults and their sources
    - settings across callers ("the strictest holder wins"), and that strict exclusion (`OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0`) is machine-wide only if every caller sets it
    - the express lane: what counts as a clean short run, the saturation ceiling (it bounds the load at which an express run starts, and a wrong one then runs at the holders' load plus its own), what an overrun costs (to the machine and to the run itself), and `OCS_LOCK_EXPRESS=0`
    - nesting and the off-switch
    - signals (forwarded as SIGINT) and the exit status rule
    - stdin (`/dev/null` from a terminal; commands that read the terminal run unwrapped)
    - fail-open, and the dispatcher's refusal when two harnesses are on PATH
    - **the outermost rule**: `ocs lock` goes outside any lock wrapper a project has. The inverted order can deadlock and is unsupported, and the section says how to recognise it in `status` and recover with `release`.
    - `status` (elapsed time, recent CPU, stopped, possibly stuck, dead-ticket clearing)
    - `release` (what it refuses, and that it signals nothing)
    - the timeout-and-background rule
    - G1's observed timeout behaviour
- **`configuration.md` (en and ko):** add every `OCS_LOCK*` variable to the environment table, and the queue directory with its files to "Files the harness writes".
- **`customizing.md` (en and ko):**
  - Add a section, "Queueing heavy runs across worktrees", with an example rule for `~/.agents/kein/prompts/lead.md` or a project's gitignored `lead.*.local.md`. The example: "run the full test suite and end-to-end tests through `ocs lock -- <command>`, as the outermost wrapper (outside any lock wrapper the project has). In the foreground with a timeout only when the wait plus the run fit under 10 minutes, otherwise in the background, waiting for it in the same turn. Lint and type checks run directly."
  - Say why the rule belongs in a layer and not in project code (R1).
- **The guide skill:**
  - Add a `lock` row to the table in `plugin/skills/guide/SKILL.md` pointing at `references/lock.md`.
  - `references/lock.md` answers:
    - when to wrap a command
    - the outermost rule
    - the timeout-and-background rule
    - how to read `ocs lock status`
    - what to do when the queue looks stuck: read `status`, then `release` or `kill -INT -<pgid>`
    - that the plugin's `bg-shell-watch` hook tells the user about any background shell older than 15 minutes, and that this notice is expected for a long queued run. The plan keeps the notice rather than exempting `ocs lock` in that hook's `LANE` pattern: the hook's scope stays as it is, and a run waiting that long is worth the user's knowing.
- **`.agents/docs/open-threads.md`:** add one entry, "descvi can retire machine-lock.mjs". It points to this plan's D8 and lists the four later steps, row 3's residual, and the inverted-order limitation until retirement.

**Acceptance.**

1. Each en file and its ko counterpart have the same heading levels in the same order, outside code fences.
2. `grep -rniE 'descvi|hw\.logicalcpu' docs/en docs/ko plugin/skills/guide` finds nothing new from this story.
3. Every default named in `cli.md` matches D4/D5/D7. The reviewer checks this against `plugin/libexec/ocs-lock`.
4. `ocs-lock --help` and `cli.md` agree on usage, `release` included, and neither offers a terminal-stdin option.
5. The timeout-and-background rule (with the 10-minute cap and the same-turn wait) and the outermost rule each appear in both `cli.md` files, both `customizing.md` example rules, and `references/lock.md`.
6. G1's doc wording is present in both `cli.md` files.

**Verification.**

- `claude plugin validate plugin` (no `--strict`) passes.
- `dev/kein-dev check-user-skills` passes. It is unaffected, and running it proves the guide edit did not break its catalogue.
- For each pair, `cli.md`, `configuration.md` and `customizing.md`, the heading-level sequences are equal:

  ```sh
  lv() { awk '/^```/{f=!f;next} !f && /^#+ /{match($0,/^#+/); print RLENGTH}' "$1"; }
  diff <(lv docs/en/reference/cli.md) <(lv docs/ko/reference/cli.md)
  ```

  The output is empty. Headings are translated, so the check compares levels and order, not text, and it skips `#` lines inside fenced code.
- Failure behaviour: a mismatch is fixed in this story. Nothing is committed with one language ahead.

## Final verification

1. `dev/kein-dev check-ocs-lock` passes in full, once.
2. `claude plugin validate plugin` passes.
3. **A manual two-checkout smoke** from two shells, with real load and no seam, in two worktrees of this repository.
   - Each shell sets `KEIN_ROOT=<its worktree>/plugin` and `PATH=$KEIN_ROOT/bin:/usr/bin:/bin`, then calls `$KEIN_ROOT/libexec/ocs-lock`.
   - shell 1: `ocs-lock -- sh -c 'end=$(($(date +%s)+90)); while [ $(date +%s) -lt $end ]; do :; done'`, a 90 s CPU-busy loop
   - shell 2: `ocs-lock status`, then `ocs-lock -- true`

   Expected:
   - `status` names the holder with its elapsed time, a recent CPU near one core, and a reason word.
   - The second run either starts within one settle (low load) or waits with a note naming the holder.
   - On a second try of `true`, after one clean completed run gives it history, it starts at once by the express lane unless the cores are saturated.
4. `git status` shows changes only within the union of the four stories' scope lines, apart from this run's own records: `.agents/kein/plans/261220-ocs-lock.md` and `.agents/kein/requirements/261220-ocs-lock.md`.

## Risks and rollback

| Risk | Mitigation or decision |
| :--- | :--- |
| A queue bug blocks every wrapped run on the machine | Fail-open (D3), the `OCS_LOCK=off` switch, progress when nothing holds (D4 rule 1), and `release`. Rollback is removing the rule from the user's layer: no project depends on `ocs lock` (R1). |
| The inverted lock order deadlocks | Unsupported by ruling (Q3). Mitigated by the outermost rule in every doc and example rule, the `possibly stuck` label in `status`, the release hint in wait notes, and `release`. Residual: until someone acts, the runs involved wait. |
| `ps` is slow with many tickets, making polls heavy | One pinned `ps -A` per poll serves every liveness and group test, instead of one `ps` per ticket. `status` takes two. |
| The load average lags, so two waiters are admitted into a load spike | `OCS_LOCK_SETTLE` (60 s) and the flock-serialised head-only admission. |
| An express run overruns and adds load, or fails its own timing rows on a busy machine | It is capped at `OCS_LOCK_EXPRESS` (1), closed under memory pressure and at saturation (`load1 / cores >= 1.0`), eligible only on clean short history, closed while a strict holder holds, and a holder after its own grace window. The ceiling bounds the load at which it starts. A wrong one then runs at the holders' load plus its own. `OCS_LOCK_EXPRESS=0` removes it. The residual is accepted and documented (D5 cost bound). |
| The hand-written fork leaks wrapper state into the command | The child resets signal dispositions and closes the handshake fds before exec. B1 acceptance 14 asserts both. |
| pid reuse within the same second as the recorded `lstart` | `lstart` has one-second resolution. Reuse of the same pid within one second of a dead process's start is accepted as negligible, as in llmv. |
| A sandboxed lane (Codex read-only, a Claude Bash sandbox) cannot write `~/.cache` | Fail-open runs it unqueued, with a line on stderr saying so. Open Question Q2. |
| Agents' Bash calls time out or are moved to the background while waiting | The docs' timeout-or-background rule (B4), and G1's outcome decides what a timeout does to the run. |

## Pre-mortem

- **S1: A dead wrapper's ticket keeps the machine queue stuck.** Caught by: B1 acceptance 3, 4, 5, 11 and 12, and gate G1 · Prevented by: pinned liveness by pid plus epoch `lstart`, and the original-group test (D1) · Acts on: ticket files in the queue directory, which every waiter reads on each poll. A waiter removes a ticket when its pid is dead or reused and no original group remains, judged from one `ps -A` under `LC_ALL=C TZ=UTC` · Residual: a pid reused within the same second as the dead process's recorded start.
- **S2: The express lane lets heavy runs pile up and recreates the load incident.** Caught by: B3 acceptance 3–8 and 12 · Prevented by: the clean-short-run filter, the slot cap, the memory close, the saturation ceiling, the off value and holders' recorded `express`, and a holder after its own recorded grace (D5) · Acts on: `history.jsonl` entries for the ticket's key, plus the `state`/`expressAt`/`express`/`grace` fields of live tickets, counted under the flock at each express or admission decision · Residual: at most `OCS_LOCK_EXPRESS` runs over the limit, each for at most its own duration, started at a load under 1.0 per core and then running at the holders' load plus its own.
- **S3: A signal or a SIGKILL leaves the command running while the ticket is gone, so the next run starts beside it.** Caught by: B1 acceptance 1, 10, 11 and 13 · Prevented by: the fork handshake, and removing the ticket only after the group empties (D6), plus the orphan-group rule when the wrapper itself dies · Acts on: the child's process group, by `pgid` and `childStarted` written to the ticket before the child may exec, and checked with one pinned `ps` per poll · Residual: Playwright's detached browsers and webServers, which no group test sees and which Playwright stops itself on SIGINT, the same as under descvi today.
- **S4: An inverted lock order freezes several worktrees' runs.** Caught by: B2 acceptance 8 (the deadlock exists and `release` ends it) and B4 acceptance 5 (the outermost rule is in every doc) · Prevented by: None automatically. The plan narrows R6 to the supported order (Q3) · Acts on: no mechanism; recovery is `ocs lock release`, which removes the named ticket file under the flock and signals nothing · Residual: the runs wait until a person or agent reads `status` and acts. This contradicts R6's wording until the owner confirms Q3.

## ADR

- **Decision.** Build `ocs lock` as a daemonless ticket queue under a per-user cache directory, with:
  - flock-serialised numbering and admission
  - liveness by pid plus epoch start time from a `ps` pinned to `LC_ALL=C TZ=UTC`
  - an original-group rule for orphaned commands
  - a spawn by `os.fork` and `os.execvpe` whose handshake writes the group into the ticket before the command runs
  - load-aware admission by `load1 / cores` and the OS's memory-pressure level, behind a settle interval, with no path past those signals while anything holds
  - settings across callers where the strictest holder's recorded `max` and `express` bind everyone while it holds
  - an express lane for commands whose history shows clean short runs: start at once, past `load_per_core` but never under memory pressure or at saturation, and become a holder past its own grace window, never stopped
  - terminal stdin replaced by `/dev/null`, with no option to inherit it
  - `status` that makes a stuck holder visible (elapsed time, recent CPU over the `ppid` tree) and `release` that frees a named slot without signalling

  No deadlock is guaranteed while `ocs lock` is the outermost lock. The inverted order is unsupported (Q3).
- **Drivers.** R5 without project code; safety of every wait (bounded wrong admissions, no bypass of load and memory, stuck holders visible and removable); retirability of descvi's lock.
- **Alternatives considered.**
  - The llmv broker as a daemon: rejected by R4 (no resident daemon).
  - descvi's `mkdir` lock with polling: rejected by R2 (no FIFO, manual stale clearing).
  - For the inverted-order deadlock:
    - **An idle-holder rule that admits past load, memory and max when every holder has done no work for a window.** Rejected. Activity read from the holder's process group misses the work Playwright does in detached groups, and work a client delegates to a daemon (docker, gradle, bazel). Such a holder looks idle while the machine is saturated, and the rule would admit about one more run per minute under any load. Its new-pid trigger also kept shell-loop lock waiters permanently active, so it did not break the cycles it claimed to.
    - **A narrowed idle rule** (Q3 option b) and **a maximum wait that runs the waiter unqueued** (Q3 option c): not chosen. The owner ruled for option (a).
    - **Detecting descvi's holder marker:** rejected by R1.
  - For terminal stdin:
    - An inherit option with `setsid` for the child: it works, but the command loses its controlling terminal, so it cannot open `/dev/tty`, which defeats the point of reading the terminal.
    - An inherit option with `tcsetpgrp`: terminal Ctrl-C then reaches the child group directly and never the wrapper, so the forward and exit-status rules split in two, and every exit path must restore the foreground.
    - Rejected in favour of `/dev/null`: heavy verification runs do not read the terminal.
  - For settings across callers: each caller's own settings only. Rejected, because a strict caller would then not be strict while a default caller's run joined it.
  - For the spawn:
    - `subprocess.Popen` with a handshake in `preexec_fn`: rejected because it deadlocks (Evidence).
    - A shell trampoline that reads fd 3 and execs: viable, but it adds a `sh` exec per run and an fd to close inside shell quoting. The direct fork is the same handshake with fewer moving parts.
  - For R5:
    - History prediction alone: wrong about half the time on the evidence.
    - A caller probe: needs per-command knowledge, runs the selection twice, and can drift. Deferred.
    - SIGSTOP after the grace window: timers, ports, group escape, deadlock with inner locks.
    - Kill and requeue: side effects, waste.
- **Why chosen.**
  - The outermost-lock boundary is the one R1 allows `ocs lock` to own. Inside it, ordering alone rules out deadlock, with no heuristic that could admit into a saturated machine.
  - Outside it, visibility plus a manual release costs one person's action instead of a guess that can be wrong in the dangerous direction.
  - The express lane is the only R5 option whose worst case can be stated as a number: `OCS_LOCK_EXPRESS` extra runs, each for at most its own duration.
- **Consequences.**
  - R6 is narrowed to the supported order, by the owner's ruling on Q3.
  - The first run of a new command always queues.
  - A heavy run's light prefix counts against the queue (D8 row 3).
  - Stale tickets clear themselves, which descvi deliberately did not do (D8 row 9). A live but stuck holder needs `release`.
  - Signals reach the command as SIGINT, and the wrapper's exit status reports the signal it received.
  - A command that must read the terminal runs unwrapped.
  - Strict exclusion holds while a strict caller's run holds, and is machine-wide only if every caller sets it.
- **Follow-ups.**
  - An optional `--probe '<cmd>'` that admits at once when the probe exits with a "no work" status. It would close D8 row 3 for commands that have a dry-run mode.
  - descvi's retirement (open-threads entry from B4).
  - Revisit the `OCS_LOCK_MAX` and `OCS_LOCK_LOAD_PER_CORE` defaults after a month of `status` history from more than one machine.

## Open Questions

None open. The owner resolved all three on 2026-12-20:

- **Q1, resolved at the default: forward signals as SIGINT.** R8 says the wrapper "passes the signal". D6 forwards the first one as SIGINT, because that is what test runners clean up on and what descvi does. Forwarding SIGTERM as SIGTERM would have been truer to R8's wording but would lose Playwright's webServer cleanup. The exit status rule reports the signal the wrapper received either way.
- **Q2, resolved at the default: fail-open for sandboxed lanes.** A Codex lane in a read-only sandbox cannot write `~/.cache/kein/ocs-lock/`, so under D3 its heavy runs go unqueued, with a stderr line. The alternatives (telling such lanes to leave heavy verification to the lead, or moving the queue under a path their sandboxes allow) were not taken.
- **Q3, resolved as option (a): how R6's no-deadlock requirement is met.**
  - **The ruling, which this plan implements.** No deadlock is guaranteed while `ocs lock` is the outermost lock. The inverted order is unsupported. `status` makes a stuck holder visible, and `release` frees it by hand.
  - **This narrows R6's wording**, "must not deadlock when one run is inside the other", which covers both orders. The plan does not claim otherwise, and the owner accepted the narrowing.
  - Not chosen, recorded for a later revisit:
    - **(b) A narrowed idle rule.** Idle holders leave the `max` count, but load and memory are never bypassed. Activity is read over the holder's descendants by `ppid`, from CPU time only, with no new-pid trigger. It breaks a cycle whose holders sleep in-process, once external load is under the threshold, and still misses work delegated to a daemon.
    - **(c) `OCS_LOCK_MAX_WAIT`.** After this many seconds a waiter runs unqueued, with a stderr warning naming the holders. It breaks every cycle, but also releases legitimate long queues into the load after that bound.
