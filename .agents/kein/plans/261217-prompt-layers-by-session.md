# Prompt layers by session kind

Status: Draft — C1 can be executed now. C2 waits on its gate: an Orca probe of the hook environment. If the probe gives an unexpected result, recognition has to be replanned, as R3.3 directs.

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-prompt-layers-by-session.md`, sha256 `415154eb5a0afca9cff6548aae8ebeba2cc91f59856adab858e9cf398df62840`. R3.x below cites its items. The file also carries the owner's recognition ruling: a pending claim is written only into a worktree `toss.sh` itself created. Under `--here`, `--in` and `--then`, recognition rests on the handle marker and the session alias alone.
- **Repository rules** (`AGENTS.md`):
  - docs en/ko change in the same commit
  - checks live under `dev/libexec/`
  - `claude plugin validate plugin` runs without `--strict`
  - conventional commits go on `dev`
  - `/kein:standing-prompt` is loaded before editing a `SKILL.md` or a reference
- **Findings** in `/Users/kein/Documents/wiki/findings/`:
  - `260926-sessionstart-hook-sees-orca-terminal-handle`: a SessionStart hook in an Orca pane sees `ORCA_TERMINAL_HANDLE`.
  - `261121-orca-pane-hibernation-ends-the-claude-process`: waking a hibernated pane runs `claude --resume <id>`, which gives a new handle with the same session id.
- **Related plan:** independent of both execute plans. `ocs toss` (`.agents/kein/plans/261217-worktree-lanes.md`) runs the same `toss.sh`, so its children are marked too, with no change on either side.

## Scope and non-goals

In scope: R3.1–R3.4.

Out of scope:

- moving the owner's user-wide `lead.md` sections into a `lead.main.md` (R3.5)
- paralplan, whose tosses are marked through `toss.sh` without any edit to paralplan
- editing any `.gitignore`

## Evidence

**`plugin/hooks/prompt-layers.py`**

- Wired as `lead` on SessionStart and as `worker` on SubagentStart.
- Hands in, in order:
  1. the core `prompts/<role>.md`
  2. `~/.agents/kein/prompts/<role>.md`
  3. `<project>/.agents/kein/prompts/<role>.md`
- Resolves the project from `KEIN_STATE_ROOT`, then `CLAUDE_PROJECT_DIR`, then git from the input's `cwd`.
- Acts only when `CLAUDE_CODE_ENTRYPOINT=cli`.
- An empty layer is skipped silently. An unreadable layer is reported in `systemMessage`. "No fault in one may cost the core."
- When the project is home, the user layer is read only once.
- Runs under `/usr/bin/python3` 3.9.
- Reads no frontmatter and no `<role>.*.md`.

**`plugin/libexec/lib/agent-layers.sh`** hands the same two layers to `ocs ask`/`ocs team` workers.

**`dev/libexec/check-prompt-layers`** asserts that both readers print equal worker layers.

**`plugin/skills/toss/scripts/toss.sh`**

- Sets `created=1` only when it ran `orca worktree create` in this invocation.
- Creates no worktree under `--here`, `--in` and `--then`. `--then` launches into the worktree that an earlier `-rx` invocation created.
- Reads `result.prompt.outcome` from `orca agent launch`. This suggests the launch returns after the prompt is delivered, so the first SessionStart may run before `toss.sh` knows the handle. C2's gate measures this.

**`orca agent launch --help`** (local CLI, read 2026-12-17) passes no environment to the launched agent.

## Decisions

### D1. One reader (R3.4)

- The layer logic lives in `plugin/libexec/lib/layers.py`, 3.9-compatible:
  - discovery and order
  - frontmatter
  - the key registry
  - recognition
- The hook imports it by path.
- `agent-layers.sh` keeps its function name and runs `python3 "$KEIN_ROOT/libexec/lib/layers.py" <role> --vendor`.
- Rejected: a second parser in POSIX sh. It would be the drift R3.4 forbids.

### D2. Discovery, frontmatter and registry (R3.1, R3.2)

- **Order.** In each directory, user before project: `<role>.md` first, then `<role>.*.md` sorted by byte order.
- **Frontmatter.**
  - A first line of exactly `---` opens a block, and a later line of exactly `---` closes it.
  - The lines between are `key: value`.
  - The closed block and one newline after it are stripped.
- **Registry.** `KNOWN_KEYS = {"disable-in-toss": bool}`. A bool is `true` or `false`, in any case.
- **Skipped files.** Each of these skips that file alone, with one notice naming the file and the cause:
  - an unclosed block
  - a line that is not `key: value`
  - an unknown key
  - a bad value

  The hook puts notices in `systemMessage`. `ocs` prints them on stderr as `ocs: …`.
- **Vendor workers.** `--vendor` sessions are never tossed: the session that launched them is not relevant (R3.4).

### D3. Recognising a tossed session (R3.3 and the recognition ruling)

**Records** live in `<project root>/.agents/kein/runs/toss/`, resolved the hook's way. The directory sits outside every fingerprint. A target project's git may or may not ignore it. There are three kinds:

- **Pending claim `pending-<nonce>`**, holding `{at}`.
  - `toss.sh` writes it before the launch, and only when `created=1`. No owner session can be in a worktree that toss itself created.
  - Once the launch returns, `toss.sh` removes it, whatever the outcome. If the hook already renamed it, that is fine.
- **Handle marker `<handle>`.**
  - `toss.sh` writes it after every launch that returned a handle matching `[A-Za-z0-9_-]+`, in every mode.
  - A failed write is a notice and never fails the toss.
- **Session alias `session-<session_id>`**, written by the hook.

**The lead hook counts a session as tossed** if any of these holds:

1. its `session_id` has an alias
2. its `ORCA_TERMINAL_HANDLE` has a marker
3. `source` is `startup` and a pending claim younger than 120 seconds exists, which the hook takes by renaming it to `<handle>`

When the hook counts a session as tossed, it writes whichever of the alias and the marker is missing. So:

- `/clear` and compaction are recognised by the handle.
- A hibernation wake is recognised by the alias.

**The worker hook** reads only the alias and the marker, and never takes a claim.

**Every hook write is best-effort.** It sits inside the existing try discipline, a failure becomes one `systemMessage` notice, and it never costs the core or another layer.

**Residual (accepted by the ruling).** Under `--here`, `--in` and `--then`, a first SessionStart that runs before the launch returns is not recognised. That session gets every layer until a later SessionStart under the same handle, after `/clear` or compaction, finds the marker. If the pane hibernates before that, the new handle has neither marker nor alias, and the session stays unrecognised.

## Interfaces

```text
layer files   <dir>/<role>.md, then <dir>/<role>.*.md by name; <dir> = ~/.agents/kein/prompts, then <project>/.agents/kein/prompts
frontmatter   first line `---` opens, a later `---` closes; `key: value` lines; KNOWN_KEYS = {"disable-in-toss": bool}
toss records  <project root>/.agents/kein/runs/toss/{pending-<nonce> (created worktree only), <handle>, session-<session_id>}
python3 plugin/libexec/lib/layers.py <role> [--vendor]   # prints layers as the hook appends them; notices on stderr
```

## Stories

### C1. One layer reader: extra files and frontmatter

**Where:**

- `plugin/libexec/lib/layers.py` (new)
- `plugin/hooks/prompt-layers.py`
- `plugin/libexec/lib/agent-layers.sh`
- `dev/libexec/check-prompt-layers`

**Behaviour:** D1 and D2. Everything the readers do today stays:

- the core comes first
- the user layer comes before the project layer
- each file is preceded by a `<!-- kein <role> layer: <path> -->` comment
- an empty file is silent, and an unreadable one gets a notice
- the home-directory case reads the user layer once
- nothing happens unless `CLAUDE_CODE_ENTRYPOINT=cli`
- `KEIN_*_PROMPT=none` still works

A file whose body strips to whitespace hands nothing in. No session is tossed yet, so `disable-in-toss` is validated but skips nothing.

**Acceptance:** new `check-prompt-layers` cases. Each is asserted for both the hook and `agent-layers.sh`.

- **Order.** User `lead.md`, `lead.b.md` and `lead.a.local.md`, plus project `lead.md`, arrive in this order:
  1. user `lead.md`
  2. `lead.a.local.md`
  3. `lead.b.md`
  4. project `lead.md`
- **Stripping.** A closed block is stripped and the body arrives.
- **Not tossed.** With `disable-in-toss: true` in a session that is not tossed, the body arrives.
- **Unknown key.** `disable-in-tos: true` skips that file alone, with a notice naming the key. The core and the other layers still arrive.
- **Malformed block.** Each of these skips that file alone, with a notice:
  - an unclosed block
  - a line that is not `key: value`
  - `disable-in-toss: yes`
- **Equality.** The existing equality assertion between the readers still holds.
- **Python 3.9.** The cases pass under `PY=/usr/bin/python3`.

Every existing case still passes.

**Verify:** `dev/kein-dev check-prompt-layers` and `dev/kein-dev check-ocs-launch` each exit 0. `ocs ask` and `ocs team` source `agent-layers.sh`.

**Commit point:** `feat(prompts): ...` on `dev`.

### C2. Recognition and `disable-in-toss`

**Gate — the keys D3 reads.**

- **Claim:**
  1. In a session started by `orca agent launch --agent claude --surface terminal`, the SessionStart and SubagentStart hooks both see `ORCA_TERMINAL_HANDLE` equal to the launch result's `result.outcome.handle`.
  2. `session_id` behaves as D3 assumes:
     - both hook inputs carry it
     - a subagent's `session_id` equals its session's
     - after closing the pane and running `orca terminal create --command "claude --resume <id>"`, SessionStart carries the same `session_id` under a new handle
  3. Measured, with no pass or fail: whether the startup SessionStart runs before or after the launch returns, and how long after the claim is written.
- **Evidence method:**
  - **Setup.**
    - Use a worktree Orca created with `orca worktree create`, in a trusted, registered repository.
    - Give it a project `.claude/settings.json` with SessionStart and SubagentStart hooks.
    - Each hook appends the event, `source`, `session_id`, `$ORCA_TERMINAL_HANDLE` and a timestamp to a log outside the repository.
  - **Trials.**
    - Run at least three trials. In each, C2's `toss.sh` logs when it writes the claim and when the launch returns.
    - Each prompt asks for one trivial subagent.
    - One trial sends `/clear`, then closes the pane and resumes the session.
  - **Positive control.** A trial that logs no SessionStart at all is a failed probe and is rerun.
  - Record the result with `kein-findings:findings`.
- **Alternate path:**
  - If claim 1 holds and claim 2 fails:
    - drop the alias
    - narrow the docs to "survives `/clear` and compaction, not a pane wake"
    - proceed
  - If claim 3 shows a start later than 60 seconds after the claim, set the claim age bound to twice the largest delay observed.
- **Unexpected result:** stop C2 if a logged handle is empty or differs from the launch's. Record it, and mark this plan Not Ready for Execution pending a recognition replan. C1 stands.

**Where:**

- `plugin/skills/toss/scripts/toss.sh`
- `plugin/libexec/lib/layers.py`
- `plugin/hooks/prompt-layers.py`, which passes `session_id` and `source`
- `dev/libexec/check-toss`
- `dev/libexec/check-prompt-layers`

**Behaviour:** D3.

- In a tossed session, `layers.py` skips each `lead` and `worker` layer marked `disable-in-toss: true`.
- The printed lines of `toss.sh` are unchanged, so paralplan's parser and the `lane` parser still read them.
- The harness never deletes a marker or an alias. They go away when their worktree is removed.

**Acceptance:**

- **`check-toss`** gains `toss-marker` cases under the stub orca, whose launch records whether a `pending-*` file exists when it is called:
  - **`-x` into a new worktree:** the stub saw a claim. Afterwards the handle marker exists there and no claim remains.
  - **`--here`, `--in` and `--then`:** the stub saw no claim, and no claim is ever written. The marker is keyed by the stub's handle, and nothing is keyed by the caller's `ORCA_TERMINAL_HANDLE`.
  - **A failed stub launch:** leaves neither a claim nor a marker.
  - **Printed lines:** equal the existing expectations.
- **`check-prompt-layers`** gains these `lead` cases:
  - **Marker.** A marker `h` with `ORCA_TERMINAL_HANDLE=h` skips a `disable-in-toss` layer, the other layers arrive, and `session-<id>` is written.
  - **Wrong or missing marker.** A marker `g` with handle `h` leaves the layer in place, and so does having neither a marker nor an alias.
  - **Alias (the wake path).** Alias `session-s1` with `session_id: s1` and an unmarked handle `h2`: the layer is skipped and marker `h2` is written.
  - **Fresh claim.** A fresh claim with `source: startup` is renamed to `h`, and the layer is skipped.
  - **Claim not taken.** A claim older than 120 seconds, or a claim with `source: resume`, leaves the session untossed and the claim in place.
  - **Unwritable records directory.** With a marker present but the toss directory unwritable, the layer is still skipped, one notice names the failed write, and the core and the other layers arrive.
- **`check-prompt-layers` `worker` cases:**
  - A marker or an alias skips the layer.
  - A claim alone leaves the layer in place and the claim untouched.
- **Through `agent-layers.sh`,** with a marker and an alias both present, the layer arrives.

**Verify:** `dev/kein-dev check-toss` and `dev/kein-dev check-prompt-layers` each exit 0.

### C3. Prose

Load `/kein:standing-prompt` first.

- **Docstrings** of `layers.py`, `prompt-layers.py` and `agent-layers.sh` cover:
  - the extra files and their order
  - the frontmatter and its registry
  - what `disable-in-toss` does on each reader
  - the three records
  - the residual under `--here`, `--in` and `--then`
- **`docs/en/concepts.md` and `docs/ko/concepts.md`,** the prompt-layers paragraph, say the same in user terms. They also document the `*.local.md` convention, and advise adding `.agents/kein/prompts/*.local.md` to the project's `.gitignore`.
- **`plugin/skills/guide/references/role-prompts.md`** carries the short form.
- **`plugin/skills/toss/SKILL.md`, plus the toss section of `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`,** gain one clause: the launched session's checkout gets `.agents/kein/runs/toss/` records, which `disable-in-toss` layers read.

**Acceptance:**

- `rg -n 'disable-in-toss' docs/en docs/ko plugin/skills/guide/references/role-prompts.md` hits both `concepts.md` files and `role-prompts.md`.
- `rg -n '\*\.local\.md' docs/en/concepts.md docs/ko/concepts.md` hits both files.

**Verify:** `claude plugin validate plugin` and `dev/kein-dev check-user-skills` each exit 0, and toss's `argument-hint` is unchanged.

**Commit point:** C2 and C3 together, as `feat(prompts): ...`, once the gate has passed.

## Final verification

Each of these exits 0:

```sh
dev/kein-dev check-prompt-layers
dev/kein-dev check-ocs-launch
dev/kein-dev check-toss
dev/kein-dev check-paralplan-state
dev/kein-dev check-user-skills
claude plugin validate plugin
```

## Risks and rollback

- **A layer typo applies everywhere.** Mitigated by D2's skip-and-report and C1's cases.
- **A tossed session goes unrecognised.** Mitigated by D3's records and the gate. The stated residual covers `--here`, `--in` and `--then`. Such a session gets every layer, as all sessions do today, and the layer comments name each file.
- **The owner's own session is counted as tossed.**
  - A claim exists only in a worktree toss created.
  - Markers are keyed by the launched handle.
  - Aliases are written only for a session already counted.
- **Records show up in `git status`** in a target project that does not ignore `.agents/kein/runs/`. The docs name the directory.
- **Rollback.** Reverting C restores the two old readers. A layer file that has frontmatter would then be handed in whole, so the owner holds off on `lead.*.md` files until C settles.

## Pre-mortem

- **S1: The two readers drift.** Caught by: C1's equality cases · Prevented by: D1's single module · Acts on: the hook imports `plugin/libexec/lib/layers.py` by a path relative to itself; `agent-layers.sh` runs it from `$KEIN_ROOT/libexec/lib/` · Residual: the `--vendor` difference, which is intended and asserted.
- **S2: The owner's session loses its `disable-in-toss` layers.** Caught by: `check-toss`'s `--here`/`--in`/`--then` no-claim cases and `check-prompt-layers`'s wrong-marker case · Prevented by: claims written only when `created=1`; markers keyed by the launch result's handle · Acts on: `toss.sh`'s `created` flag and the `handle:` value it parses; the hook's `ORCA_TERMINAL_HANDLE` and `session_id` · Residual: None.
- **S3: A hook write failure costs a layer or the core.** Caught by: the unwritable-directory case · Prevented by: best-effort writes inside the existing try discipline · Acts on: the writes under `<project root>/.agents/kein/runs/toss/` · Residual: None.

## ADR

- **Decision:**
  - one shared layer module
  - `<role>.*.md` files in byte order
  - a frontmatter registry with the single key `disable-in-toss`
  - recognition by handle marker and session alias, plus a pending claim only in a worktree toss created
- **Drivers:**
  - the readers do not drift
  - a typo is reported, not applied silently
  - the owner's session is never counted as tossed
- **Alternatives considered:**
  - A pending claim in every mode. The ruling forbids it outside a created worktree.
  - A handle marker alone. It misses the first start and every pane wake.
  - A second sh parser.
- **Why chosen:** each record is keyed by something only the tossed session holds, or written where only it can start.
- **Consequences:** `ocs` worker layers need `python3`, which `ocs` already requires.
- **Follow-ups:** the owner's `lead.main.md` split (R3.5). After it, read the `delegated_because` reasons in later receipts.

## Open Questions

- **Does `disable-in-toss` also skip a worker layer in a subagent of a tossed session?** D3 says yes, because the subagent belongs to the session. Otherwise the key means nothing on `worker.*.md`. Non-blocking: the answer changes one branch and two cases.
