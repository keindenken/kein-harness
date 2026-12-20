# Prompt layers by session kind

Status: Approved — architect and critic (round 2, REVISE with no blocking finding), lead 2026-12-20

## Source

- **Requirements** (owner rulings, fixed): `.agents/kein/requirements/261217-prompt-layers-by-session.md`, sha256 `415154eb5a0afca9cff6548aae8ebeba2cc91f59856adab858e9cf398df62840`. R3.x below cites its items. The file also carries the owner's recognition ruling: a pending claim is written only into a worktree `toss.sh` itself created. Under `--here`, `--in` and `--then`, recognition rests on the handle marker and the session alias alone.
- **Repository rules** (`AGENTS.md`):
  - docs en/ko change in the same commit
  - checks live under `dev/libexec/`
  - `claude plugin validate plugin` runs without `--strict`
  - conventional commits go on `dev`
  - `/kein:standing-prompt` is loaded before editing a `SKILL.md` or a reference
- **Findings** in `/Users/kein/Documents/wiki/findings/`:
  - `260926-sessionstart-hook-sees-orca-terminal-handle`: a SessionStart hook in an Orca pane sees `ORCA_TERMINAL_HANDLE`. A child `claude -p` started in the pane inherits the same handle, so the handle names the terminal, not one Claude process.
  - `261121-orca-pane-hibernation-ends-the-claude-process`: waking a hibernated pane runs `claude --resume <id>`, which gives a new handle with the same session id. When `claude` exits, the pane drops back to a shell prompt.
- **Related plan:** independent of both execute plans. `ocs toss` (`.agents/kein/plans/261217-worktree-lanes.md`) runs the same `toss.sh`, so its children are marked too, with no change on either side.

## Scope and non-goals

In scope: R3.1–R3.4.

Out of scope:

- moving the owner's user-wide `lead.md` sections into a `lead.main.md` (R3.5)
- paralplan, whose tosses are marked through `toss.sh` without any edit to paralplan
- editing any `.gitignore`
- `/kein:onboard`. Its `status` and `remove` handle the `<role>.md` layer it installs (`plugin/skills/onboard/scripts/onboard.sh` `prompts_status` and the `remove` branch, `plugin/skills/onboard/references/removal.md`). A `<role>.*.md` file is the owner's own; onboard does not install it, so it neither reports nor leaves one.

## Evidence

**`plugin/hooks/prompt-layers.py`**

- Wired as `lead` on SessionStart and as `worker` on SubagentStart.
- Hands in, in order:
  1. the core `prompts/<role>.md`
  2. `~/.agents/kein/prompts/<role>.md`
  3. `<project>/.agents/kein/prompts/<role>.md`
- Resolves the project from `KEIN_STATE_ROOT`, then `CLAUDE_PROJECT_DIR`, then git from the input's `cwd`.
- Acts only when `CLAUDE_CODE_ENTRYPOINT=cli`.
- `main()` reads the core in its own try, then calls `layers()`, which catches per layer. An empty layer is skipped silently. An unreadable layer is reported in `systemMessage`. "No fault in one may cost the core."
- When the project is home, the user layer is read only once.
- Runs under `/usr/bin/python3` 3.9.
- Reads no frontmatter and no `<role>.*.md`.

**`plugin/libexec/lib/agent-layers.sh`** hands the same two layers to `ocs ask`/`ocs team` workers. It is sourced into callers that run under `set -eu`: `plugin/libexec/ocs-ask` (line 12, and `layers=$(agent_layers worker)` at line 167) and `plugin/libexec/ocs-team` (line 19, and line 458). Today it always returns 0.

**`dev/libexec/check-prompt-layers`** asserts that both readers print equal worker layers (`sh_layers`, line 100), and runs `ocs ask` end to end with valid layers (lines 133–139).

**`plugin/skills/toss/scripts/toss.sh`** runs under `set -eu`.

- Sets `created=1` only when it ran `orca worktree create` in this invocation. Under `--here`, `wt_path` is the document's git toplevel, and the launch targets `--worktree active`.
- Creates no worktree under `--here`, `--in` and `--then`. `--then` launches into the worktree that an earlier `-rx` invocation created.
- Has die paths between the copy and the launch: the document copy, `header_line` writes, the `--then` whitespace check. After the launch, `launch_failed` covers only an `orca` that exits non-zero or a reply with `ok: false` (`json_field`, line 215). A reply with `ok: true` and no `result.outcome.handle` or `result.launch.outcome.handle` leaves `handle` empty, and the script goes on, prints `handle: ` and exits 0 (lines 295–298). `--then` can still die when its `toss-then:` line is gone.
- Removes nothing today: the script runs no `rm`.
- Already resolves state in the target checkout rather than the caller's, for the approval check: `KEIN_STATE_ROOT="$repo" sh .../ocs-state-dir runs/ralplan` (line 202).
- After a created launch, it calls `orca terminal list --worktree path:$wt_path` to close the blank tab.
- Reads `result.prompt.outcome` from `orca agent launch`. This suggests the launch returns after the prompt is delivered, so the first SessionStart may run before `toss.sh` knows the handle. C2's gate measures this.
- Sets no trap.

**`orca agent launch --help`** (local CLI, read 2026-12-17) passes no environment to the launched agent.

## Decisions

### D1. One reader (R3.4)

- The layer logic lives in `plugin/libexec/lib/layers.py`, 3.9-compatible:
  - discovery and order
  - frontmatter
  - the key registry
  - recognition
- The hook reads the core first. It then imports `layers.py` by a path relative to itself and calls it inside one `except Exception`. Any failure there, including an import error or a missing file in a partial install, becomes one `systemMessage` notice, and the core is still printed.
- `agent-layers.sh` keeps its function name and runs `python3 "$KEIN_ROOT/libexec/lib/layers.py" <role> --vendor`.
- **Exit status.** `layers.py` exits 0 whenever it ran, with notices on stderr. `agent_layers` returns 0 even when `python3` fails or exits non-zero, and then prints one `ocs:` notice on stderr. A layer fault never aborts an `ocs ask` or `ocs team` launch.
- Rejected: a second parser in POSIX sh. It would be the drift R3.4 forbids.

### D2. Discovery, frontmatter and registry (R3.1, R3.2)

- **Order.** In each directory, user before project: `<role>.md` first, then `<role>.*.md` sorted by byte order.
- **Frontmatter.**
  - A leading UTF-8 BOM is stripped from the file, and a trailing `\r` from each line, before any line is matched.
  - A first line of exactly `---` opens a block, and a later line of exactly `---` closes it.
  - Each line between is blank, which is ignored, or `key: value`: a key of `[A-Za-z0-9_-]+`, a colon, and a value, with surrounding whitespace trimmed from both key and value. ` disable-in-toss : true` is valid.
  - The closed block and one newline after it are stripped.
- **Registry.** `KNOWN_KEYS = {"disable-in-toss": bool}`. A bool is `true` or `false`, in any case.
- **Skipped files.** Each of these skips that file alone, with one notice naming the file and the cause:
  - an unclosed block
  - a non-blank line that is not `key: value`
  - a key that appears twice
  - an unknown key
  - a bad value, including an empty one

  The hook puts notices in `systemMessage`. `ocs` prints them on stderr as `ocs: …`.
- **Vendor workers.** `--vendor` sessions are never tossed: the session that launched them is not relevant (R3.4).

### D3. Recognising a tossed session (R3.3 and the recognition ruling)

**Records** live in `<root>/.agents/kein/runs/toss/`. The directory sits outside every fingerprint. A target project's git may or may not ignore it.

- `toss.sh` resolves the directory in the checkout the launched session runs in, as `KEIN_STATE_ROOT="$wt_path" sh .../ocs-state-dir runs/toss`, following its line-202 precedent. It never uses the caller's `KEIN_STATE_ROOT` or `CLAUDE_PROJECT_DIR`.
- The hook resolves `<root>` its usual way. C2's gate requires the two to name the same directory.
- The hook uses `ORCA_TERMINAL_HANDLE` and `session_id` as file names only when they match `[A-Za-z0-9_-]+`. Otherwise it treats that key as absent.

There are three kinds of record:

- **Pending claim `pending-<nonce>`**, holding `{at}`. `toss.sh` writes it only when `created=1`, since no owner session can be in a worktree toss itself created.
- **Handle marker `<handle>`**, holding `{at, session}`. `session` is empty until a hook binds it to the session it recognised.
- **Session alias `session-<session_id>`**, holding `{at}`, written by the hook.

**Encoding.** Each record is one UTF-8 JSON object on one line: `at` is an integer of epoch seconds, and `session` is a string. Every writer writes the full content to `.tmp-<nonce>` in the same directory and then publishes it in one step:

- an exclusive create (the claim, `toss.sh`'s marker, the hook's alias) is a hard link of the temp file to the record name, which fails when the name exists (`ln` in `toss.sh`, `os.link` in the hook)
- a replacement (binding, or replacing marker `h`) is a rename (`os.replace`)

The temp file is removed afterwards. Readers ignore `.tmp-*` names. A record that is not a regular file, is empty, is not a JSON object, or lacks a field of the right type counts as absent in the table below. The hook catches that per record and gives one notice naming the file; it costs no layer.

**`toss.sh` order.**

1. It writes the claim just before `orca agent launch`, after every other die path, and sets an EXIT trap that removes the claim on every exit path.
2. A failed claim write is one `toss.sh:` notice. The launch proceeds, and the session falls back to the marker.
3. After a launch that returned a handle matching `[A-Za-z0-9_-]+`, in every mode, it writes the unbound marker with an exclusive create. This happens before any later die path, including `--then`'s. A marker that already exists (a hook took the claim first) is left as it is, silently.
4. Only then does it remove the claim, with the external `rm` found on `PATH`, so a check can shadow it.
5. A failed marker write is one `toss.sh:` notice. The exit status and the printed lines are unchanged.

**The lead hook** decides from its handle `h`, its `session_id` `s` and its `source`. The first row that matches wins:

| State | `source` | Result | Hook writes |
|---|---|---|---|
| alias `s` exists | any | tossed | marker `h` bound to `s`, replacing any marker `h` |
| marker `h` bound to `s` | any | tossed | alias `s` if missing |
| marker `h` unbound, younger than the claim bound | `startup` | tossed | bind `h` to `s`; alias `s` |
| marker `h` unbound | `clear`, `compact` | tossed | bind `h` to `s`; alias `s` |
| marker `h` bound to another session | `clear`, `compact` | tossed | alias `s` |
| marker `h`, any other case | `startup`, `resume` | not tossed | remove marker `h` |
| no marker `h`; a claim younger than the bound | `startup` | tossed | take the claim; marker `h` bound to `s`; alias `s` |
| none of the above | any | not tossed | nothing |

- **Read order.** The hook reads marker `h`, then lists the claims. When the table falls through to "none of the above", it re-reads marker `h` once and applies the table again. `toss.sh` writes the marker before it removes the claim, so a claim that vanished between the two reads leaves a marker the re-read finds.
- **The claim bound** is 120 seconds.
- **Taking a claim** means unlinking it. Only one unlink can succeed. The hook then writes marker `h` bound to `s`. If the unlink fails because `toss.sh` already removed the claim, the hook re-reads marker `h` and applies the table again.
- **What the binding gives:**
  - A later `startup` or `resume` in a marked pane whose session is neither the bound one nor aliased is the owner's own session, such as a fresh `claude` after the tossed session exited, or a `/resume` back to an owner conversation. It is not tossed, and it removes the marker, so a later `/clear` or compaction in that pane is not tossed either.
  - `/clear` and compaction under a marker that is still valid stay tossed. A hibernation wake is recognised by the alias.
  - A marker an alias wrote is bound the same way. So when the owner resumes a tossed session in their own pane, that session is tossed, and the next owner session there clears the marker.

**The worker hook** writes nothing. It counts a subagent as tossed when its `session_id` has an alias, or when marker `h` exists and is unbound or bound to that `session_id`. It never takes a claim.

**Every hook write is best-effort.** It sits inside the existing try discipline, a failure becomes one `systemMessage` notice, and it never costs the core or another layer. A failed write does not change the result in the table.

**Records left behind.** Aliases are never deleted, so one small file per tossed session accumulates in a long-lived checkout until the owner removes `.agents/kein/runs/toss/`. Markers are removed by the invalidation rows. A marker nothing invalidates stays until its worktree is removed.

## Interfaces

```text
layer files   <dir>/<role>.md, then <dir>/<role>.*.md by name; <dir> = ~/.agents/kein/prompts, then <project>/.agents/kein/prompts
frontmatter   BOM and trailing \r stripped; first line `---` opens, a later `---` closes; `key: value` lines; KNOWN_KEYS = {"disable-in-toss": bool}
toss records  <root>/.agents/kein/runs/toss/{pending-<nonce> {at} (created worktree only), <handle> {at, session}, session-<session_id> {at}}
              one-line JSON, e.g. {"at": 1797724800, "session": ""}; written to .tmp-<nonce>, published by link (exclusive) or rename (replace)
              toss.sh: <root> = KEIN_STATE_ROOT="$wt_path" ocs-state-dir runs/toss; hook: its own project resolution
skip trace    <!-- kein <role> layer skipped in tossed session: <path> -->   # in place of a disable-in-toss layer's comment and body
python3 plugin/libexec/lib/layers.py <role> [--vendor]   # prints layers as the hook appends them; notices on stderr; exit 0 whenever it ran
agent_layers <role>                                      # returns 0 always; a python3 failure is one `ocs:` notice on stderr
```

## Stories

### C1. One layer reader: extra files and frontmatter

- **scope:** `plugin/libexec/lib/layers.py`, `plugin/hooks/prompt-layers.py`, `plugin/libexec/lib/agent-layers.sh`, `dev/libexec/check-prompt-layers`, `docs/en/concepts.md`, `docs/ko/concepts.md`, `docs/en/guides/customizing.md`, `docs/ko/guides/customizing.md`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`, `plugin/skills/guide/references/role-prompts.md`, `plugin/prompts/lead.md`

**Behaviour:** D1 and D2. Everything the readers do today stays:

- the core comes first
- the user layer comes before the project layer
- each file is preceded by a `<!-- kein <role> layer: <path> -->` comment
- an empty file is silent, and an unreadable one gets a notice
- the home-directory case reads the user layer once
- nothing happens unless `CLAUDE_CODE_ENTRYPOINT=cli`
- `KEIN_*_PROMPT=none` still works

A file whose body strips to whitespace hands nothing in. No session is tossed yet, so `disable-in-toss` is validated but skips nothing.

**Prose.** Load `/kein:standing-prompt` first. These say what C1 ships, and say nothing yet about tossed sessions:

- **Docstrings** of `layers.py`, `prompt-layers.py` and `agent-layers.sh`: the extra files and their order, the frontmatter grammar, the registry, the skipped-file notices, and the exit-status rule.
- **`docs/{en,ko}/guides/customizing.md`**, "Adding rules for the lead or the worker": `<role>.*.md` files beside each `<role>.md` and their byte order, the frontmatter block and its one known key, that a file with an unknown key or a malformed block is skipped with a notice while the rest arrive, and the `*.local.md` convention with the advice to add `.agents/kein/prompts/*.local.md` to the project's `.gitignore`.
- **`docs/{en,ko}/reference/configuration.md`**, "Prompt layers": the table and its prose name `<role>.*.md` after each `<role>.md`, the frontmatter, the registry, and the unknown-key and malformed-block handling.
- **`docs/{en,ko}/concepts.md`**, the prompt-layers paragraph: the same in user terms, with the `*.local.md` convention.
- **`plugin/skills/guide/references/role-prompts.md`**: the short form.
- **`plugin/prompts/lead.md`** (the line saying a subagent gets `worker.md` and the project's `worker.md`): a subagent also gets each `worker.*.md` beside them.

**Acceptance:** new `check-prompt-layers` cases. Each is asserted for both the hook and `agent-layers.sh` unless it names one reader.

- **Order.** User `lead.md`, `lead.b.md` and `lead.a.local.md`, plus project `lead.md`, arrive in this order:
  1. user `lead.md`
  2. `lead.a.local.md`
  3. `lead.b.md`
  4. project `lead.md`
- **Stripping.** A closed block is stripped and the body arrives.
- **CRLF and BOM.** A file with CRLF line endings, and a file that opens with a UTF-8 BOM, each have their block stripped and its key validated. No `key: value` line reaches the output.
- **Not tossed.** With `disable-in-toss: true` in a session that is not tossed, the body arrives.
- **Unknown key.** `disable-in-tos: true` skips that file alone, with a notice naming the key. The core and the other layers still arrive.
- **Malformed block.** Each of these skips that file alone, with a notice:
  - an unclosed block
  - a line that is not `key: value`
  - `disable-in-toss: yes`
  - `disable-in-toss:` with an empty value
  - `disable-in-toss` given twice, even with equal values
- **Lenient lines.** A blank line inside the block, and ` disable-in-toss : true` with spaces around key and colon, are accepted: the block is stripped and the body arrives with no notice.
- **Broken module (hook).** A copy of the hook beside a `layers.py` that raises on import prints the core, plus one `systemMessage` notice, and exits 0.
- **Exit status (`agent-layers.sh`).** Under `set -eu`, `agent_layers` returns 0 with a malformed layer present. It also returns 0, with one `ocs:` notice, when `python3` on `PATH` is a stub that exits 1.
- **`ocs ask` end to end.** With an unknown-key layer and a malformed layer beside a valid one, the ask path still sends the task and the valid layer, and the notices are on stderr.
- **Equality.** The existing equality assertion between the readers still holds.
- **Python 3.9.** The cases pass under `PY=/usr/bin/python3`.

Every existing case still passes.

- **Prose.**
  - `rg -n 'disable-in-toss' docs/en/guides/customizing.md docs/ko/guides/customizing.md docs/en/reference/configuration.md docs/ko/reference/configuration.md docs/en/concepts.md docs/ko/concepts.md plugin/skills/guide/references/role-prompts.md` hits all seven files.
  - `rg -n '\*\.local\.md' docs/en/guides/customizing.md docs/ko/guides/customizing.md docs/en/concepts.md docs/ko/concepts.md` hits all four files.
  - `rg -n 'worker\.\*\.md' plugin/prompts/lead.md docs/en/reference/configuration.md docs/ko/reference/configuration.md` hits all three files.
**Verify:** `dev/kein-dev check-prompt-layers`, `dev/kein-dev check-ocs-launch` and `claude plugin validate plugin` each exit 0. `ocs ask` and `ocs team` source `agent-layers.sh`.

**Commit point:** C1 alone, code and prose together, as `feat(prompts): ...` on `dev`. It stands whatever C2's gate finds.

### C2. Recognition and `disable-in-toss`

**Gate — the keys D3 reads.**

- **Claim:**
  1. In a session started by `orca agent launch --agent claude --surface terminal`, the SessionStart and SubagentStart hooks both see `ORCA_TERMINAL_HANDLE` equal to the launch result's `result.outcome.handle`.
  2. `session_id` and `source` behave as D3 assumes:
     - both hook inputs carry `session_id`
     - a subagent's `session_id` equals its session's
     - the first SessionStart of a launched session has `source: startup`
     - after closing the pane and running `orca terminal create --command "claude --resume <id>"`, SessionStart carries the same `session_id` under a new handle
  3. The hook's resolved `<root>` and `toss.sh`'s `wt_path` name the same directory: `realpath` of `<root>/.agents/kein/runs/toss` is equal on both sides, in a created-worktree trial and in a `--here` trial. The raw strings are logged beside it.
  4. Measured, with no pass or fail:
     - whether the startup SessionStart runs before or after the launch returns, and how long after the claim is written
     - the `source`, `session_id` and handle of SessionStart after `/clear` and after compaction
     - after `/exit` in a launched pane, whether the pane keeps its handle, and what `source`, `session_id` and handle a fresh `claude` there produces
     - what an Orca restart of a launched pane produces: `source`, `session_id` and handle
- **Evidence method:**
  - **Setup.**
    - Use a worktree Orca created with `orca worktree create`, in a trusted, registered repository.
    - Give it a project `.claude/settings.json` with SessionStart and SubagentStart hooks.
    - Each hook appends this to a log outside the repository:
      - the event, `source`, `session_id`, `$ORCA_TERMINAL_HANDLE` and a timestamp
      - `$CLAUDE_PROJECT_DIR`, `$KEIN_STATE_ROOT` and the root the hook's resolution gives
  - **Trials.**
    - Run at least three trials, one of them with `--here`. In each, C2's `toss.sh` logs `wt_path` and the `realpath` of its toss directory, when it writes the claim, and when the launch returns.
    - Each prompt asks for one trivial subagent.
    - One trial sends `/clear`, then closes the pane and resumes the session.
    - One trial exits `claude` and starts a fresh `claude` in the same pane.
    - One trial restarts the launched pane from Orca.
  - **Positive control.** A trial that logs no SessionStart at all is a failed probe and is rerun. After two failed reruns, the probe moves to a user-level hook in `~/.claude/settings.json`, which is removed after the trials.
  - Record the result with `kein-findings:findings`.
- **Alternate path:**
  - If claim 1 holds and the resume part of claim 2 fails:
    - drop the alias
    - narrow the docs to "survives `/clear` and compaction, not a pane wake"
    - proceed
  - If the first SessionStart's `source` is some other single value in every trial, D3's claim row and young-unbound-marker row match that value instead of `startup`, and the matching cases use it.
  - If claim 4 shows a start later than 60 seconds after the claim, set the claim bound to twice the largest delay observed.
  - If an Orca restart produces the same `session_id` (a resume), D3 needs nothing more.
- **Unexpected result:** stop C2, record it, and mark this plan Not Ready for Execution pending a recognition replan in any of these cases. C1 stands.
  - a logged handle is empty or differs from the launch's
  - the first SessionStart's `source` varies across trials
  - the `realpath` of the hook's toss directory differs from that of `toss.sh`'s
  - an Orca restart produces `startup` with a new `session_id` under the same handle. D3 then counts the restarted session as not tossed, and the owner rules whether R3.3's "survives restart" covers it.

- **scope:** `plugin/skills/toss/scripts/toss.sh`, `plugin/libexec/lib/layers.py`, `plugin/hooks/prompt-layers.py`, `dev/libexec/check-toss`, `dev/libexec/check-prompt-layers`, `docs/en/concepts.md`, `docs/ko/concepts.md`, `docs/en/guides/customizing.md`, `docs/ko/guides/customizing.md`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`, `plugin/skills/guide/references/role-prompts.md`, `plugin/skills/toss/SKILL.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`

**Behaviour:** D3.

- `plugin/hooks/prompt-layers.py` passes `session_id` and `source` to `layers.py`.
- In a tossed session, `layers.py` skips each `lead` and `worker` layer marked `disable-in-toss: true`, and prints the skip trace from Interfaces in its place, so a transcript shows that recognition happened.
- The printed lines of `toss.sh` are unchanged, so paralplan's parser and the `lane` parser still read them.

**Prose.** Load `/kein:standing-prompt` first.

- **Docstrings** of `layers.py` and `prompt-layers.py`: what `disable-in-toss` does on each reader, the three records, their encoding, the read order and the binding, and the residuals listed in S2.
- **`docs/{en,ko}/guides/customizing.md`** and **`docs/{en,ko}/concepts.md`**: what `disable-in-toss: true` does in a tossed session and the skip trace; that resuming a tossed session counts it as tossed; that aliases accumulate under `.agents/kein/runs/toss/`.
- **`docs/{en,ko}/reference/configuration.md`**: the Prompt layers section gains the same; `.agents/kein/runs/toss/` joins the `runs/` row of the state-directory table; the `prompt-layers.py lead` hook row says it reads and writes the toss records, and the `worker` row that it reads them.
- **`plugin/skills/guide/references/role-prompts.md`**: the short form.
- **`plugin/skills/toss/SKILL.md`, plus the toss section of `docs/en/reference/skills.md` and `docs/ko/reference/skills.md`**: one clause, that the launched session's checkout gets `.agents/kein/runs/toss/` records, which `disable-in-toss` layers read.

**Acceptance:**

- **`check-toss`** gains `toss-marker` cases under the stub orca. The stub's launch records whether a `pending-*` file exists when it is called. Its post-launch `terminal list` records which records exist when it is called.
  - **`-x` into a new worktree:** the stub launch saw a claim. Afterwards an unbound marker for the stub's handle exists in `$wt_path/.agents/kein/runs/toss/` and no claim remains. Nothing is written under the caller's `KEIN_STATE_ROOT`.
  - **Marker before claim removal:** a stub `rm` shadowed on `PATH` records, for each call naming a `pending-*` file, whether the stub handle's marker exists at that moment, then removes the file. The record shows the marker existed at the removal of the claim.
  - **Real marker through the real reader:** after the `-x` case, `prompt-layers.py lead` run with `KEIN_STATE_ROOT=$wt_path`, `ORCA_TERMINAL_HANDLE` set to the stub's handle and `source: startup` counts the session as tossed and binds the marker that `toss.sh` wrote.
  - **Launch with no handle:** a stub launch that replies `ok: true` with no handle exits 0, prints the existing lines, and leaves neither a claim nor a marker.
  - **Claim already taken:** a stub launch that writes a bound marker for its own handle, as a hook would, finds that marker still bound after `toss.sh` exits.
  - **`--here`, `--in` and `--then`:** the stub saw no claim, and no claim is ever written. The marker is keyed by the stub's handle in `wt_path`, and nothing is keyed by the caller's `ORCA_TERMINAL_HANDLE`.
  - **A failed stub launch:** leaves neither a claim nor a marker.
  - **A die before the launch** (an unwritable document path under `-x`): leaves no claim.
  - **Unwritable records directory:** the stub launch succeeds, `toss.sh` exits 0, the printed lines equal the expectations, stderr carries one `toss.sh:` notice, and no claim is left.
  - **Printed lines:** equal the existing expectations.
- **`check-prompt-layers`** gains these `lead` cases. "Skipped" means the `disable-in-toss` layer's body is absent, the skip trace naming its path is present, and the other layers arrive.
  - **Unbound marker, startup.** A fresh unbound marker `h` with `ORCA_TERMINAL_HANDLE=h`, `source: startup`, `session_id: s1`: skipped. The marker is bound to `s1`, and `session-s1` is written.
  - **Bound marker, clear.** Marker `h` bound to `s1`, `source: clear`, `session_id: s2`: skipped, and `session-s2` is written.
  - **Owner's new session.** Marker `h` bound to `s1`, `source: startup`, `session_id: s9`, no alias: the layer arrives, and marker `h` is gone.
  - **Clear after that.** Then `source: clear`, `session_id: s10`, same handle: the layer arrives, and no record is written.
  - **Old unbound marker.** An unbound marker `h` older than the claim bound, with `source: startup`: the layer arrives, and the marker is gone.
  - **Resume without an alias.** Marker `h` bound to `s1`, `source: resume`, `session_id: s7`: the layer arrives, and the marker is gone.
  - **Wrong or missing marker.** A marker `g` with handle `h` leaves the layer in place, and so does having neither a marker nor an alias.
  - **Alias (the wake path).** Alias `session-s1` with `session_id: s1` and an unmarked handle `h2`: skipped, and marker `h2` is written bound to `s1`.
  - **Alias under the owner's handle, then a new session.** Alias `session-s1` with `session_id: s1`, `source: resume`, handle `h_owner`: skipped, and marker `h_owner` is bound to `s1`. Then `source: startup`, `session_id: s9`, handle `h_owner`: the layer arrives, and marker `h_owner` is gone.
  - **Clear after that.** Then `source: clear`, `session_id: s11`, handle `h_owner`: the layer arrives.
  - **Fresh claim.** A fresh claim with `source: startup` and no marker is taken. Marker `h` is written bound to the session, and the layer is skipped.
  - **Claim gone mid-take.** Taking a claim whose file is already gone, while an unbound marker `h` exists, re-reads the marker. The session is tossed, and the marker is bound.
  - **Claim gone between the reads.** The check imports `layers.py` and wraps its claim-listing function so that, when called, it removes the claim and writes an unbound marker `h` before listing. With `source: startup` and no marker at the first read, the re-read finds the marker: the session is tossed, and the marker is bound.
  - **Claim not taken.** A claim older than 120 seconds, or a claim with `source: resume`, leaves the session untossed and the claim in place.
  - **Bad records.** An empty marker `h`, a marker `h` that is not JSON, and a directory named `session-s1` with `session_id: s1` each count as absent: the layer arrives, one notice names the file, and the core and the other layers arrive.
  - **Handle not a plain name.** `ORCA_TERMINAL_HANDLE=../x` reads and writes no record by that name.
  - **Unwritable records directory.** With an unbound marker present but the toss directory unwritable, the layer is still skipped, one notice names the failed write, and the core and the other layers arrive.
- **`check-prompt-layers` `worker` cases:**
  - An alias, an unbound marker, or a marker bound to the subagent's `session_id`: skipped, and no record changes.
  - A marker bound to another session, with no alias: the layer arrives.
  - A claim alone leaves the layer in place and the claim untouched.
- **Through `agent-layers.sh`,** with a marker and an alias both present, the layer arrives.
- **Live trial,** after the cases pass. In the gate's trial repository, whose project `.claude/settings.json` runs this checkout's `plugin/hooks/prompt-layers.py lead` by absolute path:
  - Write a user-wide `~/.agents/kein/prompts/lead.sentinel.md` with `disable-in-toss: true` and a unique token. The installed release reads only `<role>.md`, so only the C2 reader can hand it in.
  - Run this checkout's `plugin/skills/toss/scripts/toss.sh` with `-x` into a created worktree.
  - The tossed session's transcript holds the skip trace naming the sentinel and not the token. A fresh `claude` in the trial repository's own checkout holds the token.
  - Remove the sentinel, and record the result with `kein-findings:findings`. A failure stops C2 like the gate's Unexpected result.
- **Prose.**
  - `rg -n 'runs/toss' docs/en/concepts.md docs/ko/concepts.md docs/en/reference/configuration.md docs/ko/reference/configuration.md plugin/skills/toss/SKILL.md docs/en/reference/skills.md docs/ko/reference/skills.md` hits all seven files.
  - `rg -n 'skipped in tossed session' docs/en/guides/customizing.md docs/ko/guides/customizing.md docs/en/reference/configuration.md docs/ko/reference/configuration.md` hits all four files.

**Verify:** `dev/kein-dev check-toss`, `dev/kein-dev check-prompt-layers`, `dev/kein-dev check-user-skills` and `claude plugin validate plugin` each exit 0, and toss's `argument-hint` is unchanged.

**Commit point:** C2, code and prose together, as `feat(prompts): ...` on `dev`, once the gate and the live trial have passed.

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

- **A layer typo applies everywhere, or aborts a worker launch.** Mitigated by D2's skip-and-report, D1's exit-status rule, and C1's cases.
- **A tossed session goes unrecognised.** Mitigated by D3's records, the write order in `toss.sh`, and the gate. The stated residual covers `--here`, `--in` and `--then`. Such a session gets every layer, as all sessions do today, and the layer comments name each file.
- **The owner's own session is counted as tossed.**
  - A claim exists only in a worktree toss created.
  - Markers are keyed by the launched handle and bound to the first session they recognise.
  - A new `startup` or `resume` in the pane that is neither bound nor aliased removes the marker.
  - S2 lists what remains.
- **Records show up in `git status`** in a target project that does not ignore `.agents/kein/runs/`. The docs name the directory.
- **Rollback.** Reverting C2 drops recognition and leaves C1's reader. Reverting C1 as well restores the two old readers; a `<role>.*.md` file is then ignored, but a `<role>.md` with frontmatter would be handed in whole, so the owner keeps frontmatter out of `<role>.md` until C1 settles. Records left under `.agents/kein/runs/toss/` are inert once the reader is reverted.

## Pre-mortem

- **S1: The two readers drift.** Caught by: C1's equality cases · Prevented by: D1's single module · Acts on: the hook imports `plugin/libexec/lib/layers.py` by a path relative to itself; `agent-layers.sh` runs it from `$KEIN_ROOT/libexec/lib/` · Residual: the `--vendor` difference, which is intended and asserted.
- **S2: The owner's session loses its `disable-in-toss` layers.** Caught by: `check-toss`'s `--here`/`--in`/`--then` no-claim cases; `check-prompt-layers`'s wrong-marker, owner's-new-session, clear-after-that, resume-without-an-alias, old-unbound-marker and alias-under-the-owner's-handle cases · Prevented by: claims written only when `created=1`; markers keyed by the launch result's handle and bound to the first session they recognise; invalidation by a foreign `startup` or `resume` · Acts on: `toss.sh`'s `created` flag and the `handle:` value it parses; marker `<handle>` and alias `session-<session_id>` under `<root>/.agents/kein/runs/toss/`; the hook's `ORCA_TERMINAL_HANDLE`, `session_id` and `source` · Residual:
  - Under `--here`, `--in` and `--then`, a launched session whose first SessionStart ran before the marker leaves it unbound. If that session exits and the owner starts a fresh `claude` in the same pane within the claim bound of the marker's write, the owner's session is counted as tossed.
  - A `/clear` or compaction in a resumed tossed session is counted as tossed, as the tossed conversation's continuation. This holds in the owner's own pane too, until the next owner session there.
  - When removing a marker fails, the session is still not tossed, and one notice names the file. A later `/clear` or compaction in that pane is tossed until the marker is removed.
  - Whatever the gate's claim 4 records for an Orca restart and for a fresh `claude` in the same pane holds as measured. A restart that is a fresh start stops C2 for an owner ruling.
- **S3: A record write failure costs a layer, the core or the toss.** Caught by: the unwritable-directory cases in `check-prompt-layers` and `check-toss`, the bad-records cases, and the broken-module case · Prevented by: best-effort writes inside the existing try discipline, records published whole by link or rename, a per-record catch that counts a bad record as absent, the hook's broad guard around the module, and `toss.sh`'s notice-only record writes · Acts on: the writes under `<root>/.agents/kein/runs/toss/`; the hook's import of `layers.py`; `toss.sh`'s claim, marker and EXIT trap · Residual: None.

## ADR

- **Decision:**
  - one shared layer module
  - `<role>.*.md` files in byte order
  - a frontmatter registry with the single key `disable-in-toss`
  - recognition by handle marker and session alias, plus a pending claim only in a worktree toss created
  - each marker bound to the session it first recognised, and removed by a later `startup` or `resume` of any other session that has no alias
- **Drivers:**
  - the readers do not drift
  - a typo is reported, not applied silently
  - the owner's session is not counted as tossed, beyond the residuals S2 names
- **Alternatives considered:**
  - A pending claim in every mode. The ruling forbids it outside a created worktree.
  - A handle marker alone. It misses the first start and every pane wake.
  - An unbound handle marker that counts every later session in the pane. Handles name a terminal, so a fresh `claude` or a `/resume` there would inherit the toss for good.
  - No marker derived from an alias. A `/clear` after a wake would then go unrecognised.
  - A second sh parser.
- **Why chosen:** each record is keyed by something only the tossed session holds, or written where only it can start. Binding ties the handle to one conversation, so the pane's next conversation starts clean.
- **Consequences:**
  - `ocs` worker layers need `python3`, which `ocs` already requires.
  - Aliases accumulate under `.agents/kein/runs/toss/` in a long-lived checkout.
- **Follow-ups:** the owner's `lead.main.md` split (R3.5). After it, read the `delegated_because` reasons in later receipts.

## Open Questions

- **Does `disable-in-toss` also skip a worker layer in a subagent of a tossed session?** D3 says yes, because the subagent belongs to the session. Otherwise the key means nothing on `worker.*.md`. Non-blocking: the answer changes one branch and the worker cases.
