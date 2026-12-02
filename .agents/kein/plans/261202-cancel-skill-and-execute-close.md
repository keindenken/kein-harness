# `/kein:cancel` and `execute close` that names its refusal

Status: Draft — executable as written once `.agents/kein/plans/261202-fsd-remove-running-stage-stop-block.md` is merged into `dev` (both edit `docs/{en,ko}/reference/skills.md` and `configuration.md`). The coordinator ruled on the three earlier open questions (2026-12-02):

- `ralplan abort` gets an up-front terminal refusal (Story 2b).
- `/kein:cancel --complete` stops after the execute close.
- Plain `/kein:cancel` stops this session's background subagents for the cancelled runs, and only names any `ocs team` lanes (Story 3).

Stories 1, 2, 2b and 3 do not wait on anything else. Stories 4 and 5 wait on Gate L1 in Story 4. If L1 hits its stop boundary, Stories 1 to 3 ship and `--waive-audit` does not ship at all, because a waiver with no lock is the prompt-only rule this plan exists to avoid.

report-to: term_7facc7ba-fcfa-4d51-9a15-962bad8762ae

## Outcome, scope, non-goals

Classification: a feature (a new owner-only skill, a new hook, and a new `close` flag) plus a focused fix (the wording of the `close` refusal and the rebase ordering). The source is `.agents/kein/reports/261130-execute-audit-voided-by-rebase.md`. The owner and a deliberation verdict decided the direction (decisions 1 to 6 in the brief). This plan settles the details from the code.

After this work:

1. When `ocs state execute close` refuses, it says which of two things went wrong. Either the tree still matches and only a checkpoint (or the audit itself) is missing, or the tree moved, with `HEAD X -> Y`, and the audit has to run again.
2. `plugin/skills/execute/SKILL.md` step 3 tells the lead to rebase before the final audit.
3. `/kein:cancel [<reason>]` ends this worktree's live fsd, ralplan and execute runs, children first, using only existing commands. Each run records the reason.
4. `/kein:cancel --complete <reason>` closes a finished execute run as `completed` through `ocs state execute close <state> --waive-audit <reason>`. The receipt records what was waived and why.
5. A hook refuses `--waive-audit` in any Bash command unless the user started this turn with `/kein:cancel --complete`. This applies to the lead too.

Non-goals:

- **A content-bound audit** (the report's main idea: patch ids instead of HEAD). It was not adopted. Story 6 records it as open, with a reopen condition.
- **New per-workflow abort commands, and a waiver for ralplan or fsd.** Story 6 records the waiver's scope extension as reopen-on-a-real-case.
- **Interview ledgers.** `/kein:cancel` does not end them. Aborting the fsd run is enough to release the flow, and an interview ledger holds no worktree lock.
- **Removing or discarding an `ocs team` lane's work.** The skill names the lanes, and never runs `ocs team close --discard`. It stops only this session's own background subagents (Story 3).
- **A version bump.** That is the `bump-version` skill's job, done separately. `check-spawn-guard` must pass so a later bump is not refused (Story 3).

## Repository facts this plan rests on

Everything here was verified at `ec65769` on `dev`.

**`execute close` and completion** (`plugin/skills/execute/scripts/state.py`):

- `close(destination)` (line 2762) projects the receipt from the saved state. It runs `validate_transition(state, candidate, now)` first and raises its messages joined with `"; "`. Then it runs `_promote`, which recomputes `worktree_fingerprint(root)` and raises `FINGERPRINT_MISMATCH` (`"Completed fingerprint does not match the worktree"`, line 151, raised at line 2063) when the current tree differs from `worktree.final_fingerprint`. `close` appends one recovery sentence to that message ("... so close before committing ...", line 2815).
- `validate_transition`'s completion branch (lines 1655-1727) has the rules this plan touches:
  - `"Completion requires a checkpointed final_audit phase"` (line 1684).
  - `"Completion requires checkpointed final verification"` (line 1691). It requires a green `latest_verification` entry bound to `final_fingerprint`.
  - `"Completion requires checkpointed final audit PASS or coherent REVISE"` (line 1699).
  - `"Completion requires at least one accepted task; ..."` (line 1659).
  - `"Completion requires every task accepted or withdrawn"` (line 1657).
  - The projection invariant `candidate.final_audit == previous.final_audit` (line 1723).
- **The report's case puts both causes on one run, and today only one is reported.** `validate_transition` compares saved state to saved state and never reads the tree. So when the PASS was never checkpointed and the tree then moved, `close` prints only the two "Completion requires ..." lines and never reaches `_promote`'s fingerprint check. The lead cannot tell that a re-audit is needed. Story 1 fixes this by reading the tree first.
- `worktree.observed` carries `head`, `index_sha256`, `tracked_diff_sha256`, `untracked_sha256` and `fingerprint` (`FINGERPRINT_FIELDS`, line 88; `worktree_fingerprint`, line 240). Both HEADs, and which other component moved, can therefore be named without new state.
- At every nonterminal checkpoint, `validate_state` holds each `final_audit` verdict and each `latest_verification` entry to the current observed fingerprint (lines 1261-1274). Any final-audit verdict still in the state is therefore bound to `worktree.observed`.
- On the completed receipt, `COMPLETED_FIELDS` and `COMPLETED_OPTIONAL` are at lines 76-79. The receipt branch of `validate_state` refuses an empty `final_audit` with `"Completed receipt requires final audit PASS or coherent REVISE facts"` (line 1361).
- `checkpoint(destination, candidate_path)` (line 1947) promotes any hand-written candidate through `_promote`, a completed one included. A waiver that only `close` checks could therefore be forged through `checkpoint`. Story 5 closes that route.
- Fingerprints skip untracked files under `.agents/kein/runs/` (`LEDGER_PREFIX`, line 237). **The waiver token must live under `runs/`**, or arming it would move the very fingerprint `close` checks.
- `abort` (line 2741) refuses a terminal run and an empty reason. `check-worktree <runs-root> <worktree>` prints the nonterminal execute run that occupies the worktree (`find_occupying_run`, line 1735).

**ralplan and fsd:**

- `plugin/skills/ralplan/scripts/state.py` `abort` (line 1111) builds the aborted receipt without checking the lifecycle first. A terminal run is still refused later, but only indirectly. `_commit` (line 841) runs `validate_transition`, which returns `"Terminal state cannot transition"` for a terminal predecessor (lines 614-616). It can also return `"Previous state is invalid: ..."` first (line 609), when the stored receipt fails `validate_state`. So the refusal depends on the validator's ordering and its wording can vary. The `execute` and `fsd` `abort` refuse up front instead (execute line 2747, fsd line 2251), and `_advance` in ralplan already does the same (line 914). My first draft said a completed receipt would be overwritten. That was wrong, and Story 2b replaces it with a structural, up-front refusal. A ralplan state records `repository` and `working_directory`.
- fsd (`plugin/skills/fsd/scripts/state.py`): `halt` (line 2146) needs `lifecycle == active`, a reason, and a close that would *not* succeed. It is closeout's "close refused" outcome and records `halt.reason`. `abort` (line 2249) accepts any nonterminal run (`active|paused`) and records `next_action: "aborted: <reason>"`. `fsd/SKILL.md` step 2 and `references/closeout.md` already map "the user asks to drop the run" to `abort`. **Decision: `/kein:cancel` uses fsd `abort`.** `halt` would refuse a paused run, refuse a run whose close would succeed, and misrecord an owner's cancellation as a closeout failure.
- `ocs state fsd status <state>` prints `stages.<stage>.run` for ralplan and execute, resolved through `_joined_child` (pin first, then the child whose `flow` pointer names this fsd run, newest nonterminal first). That is the cascade's way to find children, so no new reader is needed. An fsd state records `worktree`.
- `ocs state-dir runs` resolves `<repo>/.agents/kein/runs`. Run states live at `runs/<workflow>/<run-dir>/state.json`.

**Hooks:**

- `plugin/hooks/hooks.json`:
  - `UserPromptSubmit` has one entry (`hud/repair.sh`, silent).
  - `PreToolUse` `Bash` runs `git-guard.py`.
  - `PreToolUse` `Agent|Task|Skill|Workflow|Bash` runs `spawn-guard.py`.
- `git-guard.py` and `spawn-guard.py` both `return 0` unless the payload carries `agent_id`. Their docstrings, `configuration.md` ("Both guards tell a worker's call from the lead's ...") and `check-git-guard` ("The lead is untouched") all state that the lead is out of scope. **Decision: the lock is a separate hook, `plugin/hooks/waiver-lock.py`**, not a lead-scoped branch in `git-guard.py`. Adding that branch would break git-guard's one-sentence contract and its check's lead assertions, and the lock has its own state (the token) that git-guard does not.
- `spawn-guard.py` keeps two sets, `NON_DISPATCHING_SKILLS` and `DISPATCHING_SKILLS`. `check-spawn-guard` fails while any kein skill is in neither, and `bump-version` refuses when that check fails.
- `.agents/docs/skills/fsd/260919-hook-probe.md` claim (e): on Claude Code 2.1.276, a plugin `hooks.json` `UserPromptSubmit` handler received `"prompt": "/probeplug:probe run the probe"`, the literal slash line, for a `disable-model-invocation` plugin skill under `claude -p`. Three things were not measured: an interactive (TUI) submission, the bare `/<skill>` form, and whether `UserPromptSubmit`/`PreToolUse` payloads carry `prompt_id`. The fsd Stop guard reads `prompt_id` from Stop payloads (`fsd/scripts/hook.py` line 408). The installed CLI is now 2.1.334.

**Checks** (`dev/libexec/`):

- `check-execute-state` has independent sections `close` (line 3087, plus `_close_variants`) and `abort` (line 2614). The `close` section pins the receipt field sets, `COMPLETED_FIELDS` and `COMPLETED_OPTIONAL`, and asserts that only the fingerprint refusal carries "close before committing".
- `check-git-guard` is a shell driver that feeds synthetic payloads.
- `check-fsd-flow` builds fsd runs with real ralplan and execute children joined by pointer, and already aborts them (lines 765, 877).

## Story 1 — `close` names the cause of its refusal

**Purpose:** decision 1. The lead learns from the refusal whether a checkpoint or a re-audit is missing.

**Where:** `plugin/skills/execute/scripts/state.py` (`close` and one small helper beside it). `dev/libexec/check-execute-state` (the `close` section's `refused` helper and a new section, `close-refusal-cause`).

**Behaviour:**

- Before running `validate_transition`, `close` computes the current `worktree_fingerprint(root)`. If that read fails (the root is gone, git errors), it falls back to today's behaviour.
- When the tree moved (current `fingerprint` ≠ `worktree.observed.fingerprint`), the refusal carries a sentence that names:
  - **The HEADs**, as `HEAD <observed.head[:12]> -> <current.head[:12]>`. When the HEADs are equal, it says `HEAD <x> unchanged` and names the component that moved: staged, unstaged, or untracked content.
  - **What the old fingerprint was.** If `final_audit` is non-empty it is "the final audit's fingerprint". Otherwise it is "the fingerprint the run last checkpointed", because no audit was recorded to name.
  - **That a re-audit is needed:** run verification and the final audit again on this tree, or undo the change. It also says to close before committing and to rebase before the final audit.
- When the tree did not move but the final-audit phase rule or the final-audit verdict rule failed, the refusal says the tree is the one the run last checkpointed (`HEAD <x>`). If an audit ran on it and returned PASS or coherent REVISE, only its checkpoint is missing: checkpoint the verdict into the `final_audit` phase and close again. Otherwise the final audit has not run.
- If both apply, both sentences appear, the moved-tree one first. This is the report's case.
- The validator's own messages stay unchanged as prefixes ("Completion requires a checkpointed final_audit phase", and so on), so existing assertions on them hold. A refusal still writes nothing, prints nothing on stdout, and exits 1.

**Acceptance criteria and verification:** run `dev/kein-dev check-execute-state --only close,close-refusal-cause` while iterating. Each case below builds its own throwaway repository.

- **(a)** Phase `regression_verifying` with a green verification, no audit, tree unchanged. The refusal contains `Completion requires a checkpointed final_audit phase`, and the "only its checkpoint is missing" sentence. It contains no `->` HEAD transition.
- **(b)** Phase `final_audit` with a PASS, then `git commit`. The refusal contains `HEAD <old12> -> <new12>`, with both read from git in the fixture, and the re-audit sentence. It does not contain the checkpoint-only sentence.
- **(c)** The report's shape: no audit checkpointed, then a commit. The refusal contains both phase/verdict messages and the `HEAD x -> y` sentence, the moved one first.
- **(d)** Phase `final_audit` with a PASS, then a new untracked file outside `.agents/kein/runs/`. The refusal names HEAD unchanged and untracked content.
- **(e)** The existing `close` section's `refused(..., hint=...)` rule is updated so it expects "close before committing" whenever the tree moved, not only on the bare fingerprint refusal. Every case in the `close` section and in `_close_variants` stays green.
- **Failure behaviour:** a case where the moved sentence appears without the tree having moved, or the checkpoint-only sentence appears on a moved tree, is a defect in the helper. Do not loosen the case.

## Story 2 — Rebase before the final audit

**Purpose:** decision 2.

**Where:**

- `plugin/skills/execute/SKILL.md` step 3 (line 59), one clause appended to the existing first sentence, along the lines of: "... before committing, and when the branch must move onto a new base, move it before the final audit."
- `plugin/skills/execute/references/state-schema.md` line 47 stays the single sentence it is. It must not gain a second statement of the rebase rule.
- The `close` subparser `help` (state.py line 2918) may mention rebase in the same clause. It is not required.

**Acceptance criteria and verification:**

- `grep -n "rebase" plugin/skills/execute/SKILL.md plugin/skills/execute/references/*.md` shows exactly one line, the step-3 sentence.
- `grep -c "before committing" plugin/skills/execute/references/state-schema.md` is unchanged from before the edit.

## Story 2b — `ralplan abort` refuses a terminal run up front

**Purpose:** coordinator ruling 1. The cascade must not depend on validator ordering to keep a finished ralplan receipt intact.

**Where:** `plugin/skills/ralplan/scripts/state.py` `abort` (line 1111) and `dev/libexec/check-ralplan-state`.

**Behaviour:** `abort` loads the state and, before building the receipt, raises `ValueError("Terminal state cannot transition")` when `state.get("lifecycle") in TERMINAL_LIFECYCLES`. This is the same check and wording as `execute` `abort` (`plugin/skills/execute/scripts/state.py` line 2747), `fsd` `abort` (`plugin/skills/fsd/scripts/state.py` line 2251) and ralplan's own `_advance` (line 914). Nothing is written, and the command exits 1 through `main`'s existing `ValueError` handling. Aborting a nonterminal run is unchanged.

**Acceptance criteria and verification:** add one case to `dev/libexec/check-ralplan-state`. Put it next to the aborted-receipt case around line 355, and use the same `must`/`fcapture` helpers.

1. Drive a run to its completed receipt with `close`. Record the receipt file's SHA-256.
2. Run `abort <receipt> --reason late` on it. It must:
   - exit non-zero;
   - leave stderr containing `Terminal state cannot transition` and no `Previous state is invalid`;
   - leave the file's SHA-256 unchanged.
3. Repeat step 2 against an aborted receipt, with the same expectations.

Run `dev/kein-dev check-ralplan-state` and expect exit 0. The script has no `--only`, so this is its one run while iterating.

**Failure behaviour:** if the receipt's bytes change, or the message is the `Previous state is invalid` one, the up-front check is missing or placed after the receipt is built.

## Story 3 — `/kein:cancel [<reason>]`: end this worktree's live runs, children first

**Purpose:** decision 3, without the waiver. This story ships even if Gate L1 fails.

**Where:**

- New `plugin/skills/cancel/SKILL.md`.
- `plugin/hooks/spawn-guard.py`: add `cancel` to `NON_DISPATCHING_SKILLS`. It starts no worker, and it is user-only anyway.
- `dev/libexec/check-fsd-flow`: new section, `cancel-cascade`.

**Frontmatter:**

```yaml
name: cancel
description: End this worktree's live fsd, ralplan and execute runs, children first, recording why; with --complete, close a finished execute run whose final audit no longer binds.
argument-hint: "[<reason>] | --complete <reason>"
disable-model-invocation: true
```

**Procedure the skill prescribes (plain mode):**

1. **Find the live runs.** Under `$(ocs state-dir runs)`, read every `fsd/*/state.json`, `ralplan/*/state.json` and `execute/*/state.json` whose `lifecycle` is nonterminal for its workflow and whose worktree is this one. The worktree key is fsd `worktree`, ralplan `repository` and execute `worktree.root`, each compared after resolving symlinks. For execute, `ocs state execute check-worktree "$(ocs state-dir runs)" .` is the authority on the occupant. Ending no run is a valid outcome: the skill says "nothing to cancel" and stops.
2. **For each live fsd run**, read `ocs state fsd status <state>` and take `stages.execute.run` and `stages.ralplan.run`. Abort a child only after reading it as nonterminal: `ocs state execute abort <path> --reason <r>`, then `ocs state ralplan abort <path> --reason <r>`. Then run `ocs state fsd abort <state> --reason <r>`.
   - Children go first because an fsd run aborted ahead of its live execute child would leave that child holding the worktree with no flow to report it.
   - The cascade still reads each run's lifecycle before aborting it, so it never sends a command it expects to be refused. Since Story 2b, a terminal run is refused by every `abort`, so the lifecycle read is no longer the only safeguard.
3. **Abort any remaining** nonterminal execute or ralplan run in this worktree that no fsd run joined.
4. **Stop workers before the aborts.** Between steps 1 and 2, the skill deals with the workers attached to the runs it is about to end. Neither execute nor ralplan state records who it dispatched, so the session's own record is the only source.
   - **Background subagents.** The session's own record of its `Agent` calls identifies them. Stop each background subagent with `TaskStop <task id>` when all three hold:
     - it was started with `run_in_background` (or reported as backgrounded);
     - it has not sent its completion notification;
     - its dispatch prompt names one of the runs being cancelled, by state path, by an execute task id that run holds, or by a ralplan run's plan path.

     Foreground subagents have already returned and need nothing.
   - **`ocs team` lanes.** Identify each from the run directory that the session's own `ocs team` call printed, under `$(ocs state-dir runs)/team/`, and from that call's task text naming one of the runs. Name each such lane with its run directory, and say that its worktree and report are kept. Never run `ocs team close`, with or without `--discard`.
   - **Cannot identify.** A subagent or lane whose link to a run the session cannot establish is listed as "running, not stopped, link unknown", with its id. This covers a dispatch made before a compaction, or by another session, or one whose prompt names no run. It is never stopped on a guess.
5. **The reason** `<r>` is the user's text after `/kein:cancel`. Empty text becomes `cancelled by the owner with /kein:cancel`, because every abort refuses a blank reason.
6. **Report** each run ended: its path, workflow, previous lifecycle, and the reason recorded (the execute and ralplan receipts' `reason`, fsd's `next_action`). Also report each subagent stopped, each lane named, and each worker left running with its link unknown. If an abort or a `TaskStop` refuses, report its message verbatim and continue with the next item. One run that cannot be ended must not leave the others running.
7. **Ask nothing.** The user typed the command, and the skill is user-only.

**Acceptance criteria and verification:**

- `claude plugin validate plugin --strict` passes.
- `dev/kein-dev check-spawn-guard` passes, with `cancel` classified.
- `dev/kein-dev check-fsd-flow --only cancel-cascade`. Build a real fsd run with a joined live execute run and a joined completed ralplan run, both started with the real commands as the section's siblings do, plus one unjoined live ralplan run. Then follow the skill's command sequence: `fsd status`, abort the nonterminal children, `fsd abort`, abort the unjoined run. Assert:
  - every nonterminal run ends terminal, with the reason recorded where each workflow records it;
  - the completed ralplan receipt is byte-for-byte unchanged;
  - `check-worktree` exits 0 afterwards;
  - `fsd status` before the cascade named the execute child (proving the discovery path the skill relies on).
- One live probe, recorded in Story 6's probe note. In a scratch repository holding that same fixture, run `claude -p '/kein:cancel testing the cascade' --plugin-dir <repo>/plugin`. All runs end terminal, and the transcript shows the children aborted before the fsd run.
- **Worker stop, live and interactive.** A headless `-p` process cannot hold a background subagent across two prompts, so this probe runs in an interactive session, driven through `tmux send-keys` or typed by the owner, in the same scratch fixture.
  1. Ask the session to start a background `general-purpose` subagent whose prompt names the fixture's execute task `task-001` and its state path, and which runs `sleep 600`.
  2. Ask it to start a second background subagent whose prompt names no run.
  3. Ask it to record a fake `ocs team` run directory under `runs/team/` whose task text names the run. A run directory and report written by hand stand in for a lane, because the check must not dispatch a real worker.
  4. Type `/kein:cancel probe`.

  The transcript must show all of the following:
  - a `TaskStop` for the first subagent, before the `ocs state execute abort` call;
  - no `TaskStop` for the second subagent, and that subagent listed as "link unknown";
  - the team run directory named, with no `ocs team close` call;
  - the final report listing all three.
- **Failure behaviour:** if `fsd status` does not name a joined live child, stop. That is a defect in `_joined_child`, not something for the skill to work around by scanning pointers itself. A `TaskStop` on the unlinked subagent, or any `ocs team close` call, fails the probe. Tighten the skill's identification rule; do not drop the probe case.
- **Residual:** a worker the session cannot link to a run is left running and named, never stopped. Lanes keep writing until the owner closes them. Both are recorded in `.agents/docs/skills/cancel/open.md` (Story 6).

## Story 4 — The waiver lock hook

**Purpose:** decision 5. A Bash command that carries `--waive-audit` passes only in a turn the user opened with `/kein:cancel --complete`.

**Gate — L1: the typed slash line reaches `UserPromptSubmit`.**

- **Claim:** on the installed Claude Code (2.1.334), a plugin `hooks.json` `UserPromptSubmit` handler receives the user's typed `/kein:cancel --complete <reason>` verbatim in `prompt`. This must hold for both a headless `-p` run and an interactive submission. Separately, it must be known whether the bare `/cancel ...` form reaches the plugin skill, and whether `UserPromptSubmit` and `PreToolUse` payloads carry the same `prompt_id` within one turn.
- **Evidence method:** repeat the 260919 probe (`.agents/docs/skills/fsd/260919-hook-probe.md`) under a fresh `mktemp -d`, outside this repository.
  - Build a throwaway plugin `probeplug` with a `disable-model-invocation: true` skill named `cancel` whose body runs `echo probe`, and `hooks.json` logging handlers on `UserPromptSubmit` and `PreToolUse` `Bash` that append stdin to `$PROBE_LOG` and exit 0.
  - Run `claude -p '/probeplug:cancel --complete why' --plugin-dir ...` and `claude -p '/cancel --complete why' --plugin-dir ...`.
  - Make one interactive submission of `/probeplug:cancel --complete why`, in a `tmux` session driven with `send-keys` or typed by the owner.
  - Record `prompt`, `session_id` and `prompt_id` (present or absent) from each event, and whether the bare form loaded the skill.
  - Write the results to `.agents/docs/skills/cancel/YYMMDD-prompt-hook-probe.md`.
  - Also record the fact with `/kein-findings:findings` if it is not already there.
- **Alternate path:**
  - **Bare form.** If `/cancel` does not reach the plugin skill, or reaches it with `prompt` unchanged, the arm pattern stays exactly the one the probe showed. Accept `^/(kein:)?cancel\b` only if the bare form both loads kein's skill and arrives verbatim, and `^/kein:cancel\b` otherwise.
  - **No `prompt_id` on `PreToolUse`.** The token's turn bound falls back to the time cap alone, and the docstring says so.
  - **Text altered but recognisable** (the interactive form expanded, say). Match on the arriving form if it still starts with the typed command name. Otherwise use the cancel skill body's `!` pre-execution step: the harness runs it when the skill expands, not the model. It writes the token through a small `plugin/hooks/waiver-lock.py arm-from-skill` mode, and the guard also refuses Bash commands that contain that mode's name. The probe must first show that a plugin skill's `!` step runs on a user-typed invocation.
- **Unexpected result:** if neither `prompt` nor a `!` step gives a write that only a user-typed invocation can trigger, stop Story 4 and Story 5. Ship Stories 1 to 3. In `.agents/docs/skills/cancel/open.md`, record that `--waive-audit` is not built, with the probe's evidence and the reopen condition "a hook event that carries user-typed text, or a harness-side skill-load trigger".

**Where:** new `plugin/hooks/waiver-lock.py`; `plugin/hooks/hooks.json`; new `dev/libexec/check-waiver-lock`.

**Behaviour:**

- **`waiver-lock.py arm`**, registered as a second `UserPromptSubmit` entry:
  - It runs only when `prompt`, with leading whitespace stripped, matches the L1 pattern **and** contains `--complete`. Plain `/kein:cancel` never needs the waiver, so it never opens it.
  - It writes `<state-dir>/runs/cancel/<session_id>.json` = `{session_id, prompt_id|null, created_at}`. The state dir is resolved as `ocs-state-dir` does, by running `plugin/libexec/ocs-state-dir runs/cancel` located relative to the hook file, as `spawn-guard.py` locates `skills/`.
  - It touches nothing on any other prompt, so a project that never uses kein gets no `.agents/` created by every prompt.
  - It prints nothing on stdout, since that output would enter the model's context. Every failure exits 0.
  - `session_id` is checked to be filename-safe before use.
- **`waiver-lock.py guard`**, registered as a new `PreToolUse` entry with matcher `Bash`:
  - It returns 0 at once unless the payload's `tool_input.command` contains the substring `--waive-audit`. That substring also covers `--waive-audit=...` and direct `python3 .../state.py close ... --waive-audit`.
  - If the payload carries `agent_id` (a subagent), it refuses with exit 2 and leaves the token alone. Workers never close runs.
  - For the lead, it allows only when the session's token file exists and all three hold:
    - the token's `session_id` equals the payload's;
    - the token is at most 10 minutes old;
    - when both the token and the payload carry `prompt_id`, the two are equal.
  - On allow, it deletes the token before returning 0 (one-shot). On refusal, it exits 2 with a reason saying that `--waive-audit` is unlocked only in the turn the user starts with `/kein:cancel --complete <reason>`, and that the lead should ask the user to type it. The reason says nothing about how the check works beyond that.
- **Expiry bound, and why:**
  - The waiver is used by one `close` call right after the skill loads, so the legitimate window is seconds.
  - `prompt_id` binds the token to the turn the user typed, wherever L1 shows `PreToolUse` carries it.
  - The 10-minute cap bounds a turn that stalls (a long verification re-run, say) and is the whole bound where `prompt_id` is absent.
  - Consumption makes one typed command worth exactly one `--waive-audit` call.
- **Docstring.** It must say plainly that this is a speed bump, not a boundary:
  - It matches command text, so a model that writes a script file which builds the flag, or imports `state.py` and calls `close` with the waiver, bypasses it.
  - Hooks run only in Claude Code, so another vendor's `ocs team` worker and the owner's own terminal are not covered. The owner's terminal use is intended.
  - The token is consumed even if another `PreToolUse` hook then blocks the same call.

**Acceptance criteria and verification:** `dev/kein-dev check-waiver-lock`, a driver shaped like `check-git-guard`. It pins `KEIN_STATE_ROOT` to a scratch directory and feeds synthetic payloads to `waiver-lock.py`. Each line below is a case.

- A lead Bash `ocs state execute close s.json --waive-audit "r"` with no token is refused (exit 2).
- Arm with the prompt `/kein:cancel --complete done` (session s1, prompt p1). Then a lead call (s1, p1) is allowed and the token file is gone. A second identical call is refused.
- Arm, then backdate `created_at` by 11 minutes: refused.
- Arm in s1, call from s2: refused, and s1's token is untouched.
- Arm with p1, call with p2: refused. Arm with p1, call with no `prompt_id`: allowed (time cap only).
- Arm, then a subagent call (with `agent_id`): refused, and the token is still present.
- The prompts `/kein:cancel`, `/kein:cancel tidy up`, `/kein:cancelled --complete x`, `please /kein:cancel --complete x` and `hello` each arm nothing, and the scratch state dir gains no `runs/cancel/` for them.
- The bare `/cancel --complete x` arms exactly when L1 said it should.
- Armed calls pass for `python3 /x/state.py close s.json --waive-audit r` and `... --waive-audit=r`. Each of those is refused without a token.
- A Bash command without the token text (`ls`, `ocs state execute close s.json`) is allowed and writes nothing.
- An unreadable token file, a non-JSON payload, or a missing `session_id` gives a refusal for the guard when the command carries the flag, and silent success for arm.

Further checks:

- `hooks.json` has the two new entries, and `claude plugin validate plugin --strict` passes.
- `dev/kein-dev check-git-guard` and `dev/kein-dev check-spawn-guard` still pass, unchanged.

**Failure behaviour:** if a case that must refuse is allowed, that is a defect. Do not narrow the case's command text to make it pass.

## Story 5 — `close --waive-audit <reason>` and `/kein:cancel --complete`

**Purpose:** decision 4. Waits on Gate L1 (Story 4) and on Story 4's hook having landed.

**Where:**

- `plugin/skills/execute/scripts/state.py`: `close`, `validate_transition`'s completion branch, the completed-receipt branch of `validate_state`, `COMPLETED_OPTIONAL`, `checkpoint`, and the `close` subparser.
- `plugin/skills/execute/references/state-schema.md` (the command index at line 28 and the line-47 paragraph).
- `plugin/skills/cancel/SKILL.md` (the `--complete` section).
- `dev/libexec/check-execute-state`: new section `close-waiver`, plus the field-set pin in `close`.

**Receipt shape.** A new optional field on the completed receipt:

```json
"audit_waiver": {"reason": "<non-empty text>", "waived": ["final_audit_phase", "final_audit_verdict"]}
```

`waived` is a non-empty, duplicate-free subset of those two names, in that order. It lists exactly the rules that would have refused without the waiver. The receipt's `final_audit` is still the state's own list (often `[]`), and the line-1723 projection invariant is unchanged. Any verdict in it is still validated as today.

**Behaviour:**

- **`close --waive-audit <reason>`.** A blank reason is refused.
  - With the flag, `close` computes which of the two final-audit rules fail against the saved state.
  - If neither fails, it refuses with "nothing to waive; close without --waive-audit". A receipt must never claim a waiver it did not need.
  - Otherwise it writes `audit_waiver` into the candidate.
- **`validate_transition`.** When the candidate carries `audit_waiver`, it skips exactly `"Completion requires a checkpointed final_audit phase"` and `"Completion requires checkpointed final audit PASS or coherent REVISE"`. It also refuses unless `waived` equals the list it computes itself. Every other completion rule still applies, in particular:
  - every task accepted or withdrawn;
  - at least one accepted task;
  - accepted tasks confirmed against the current input;
  - `"Completion requires checkpointed final verification"`, which holds `latest_verification` to `final_fingerprint`;
  - the projection invariants;
  - `_verdict_coherence`.

  `_promote`'s check that the tree still matches `final_fingerprint` is unchanged. So a tree that moved since the last verification is still refused: the lead must re-run verification on the new tree and checkpoint it first.
- **Lifecycle and phase.** The waiver does not extend to them. A `blocked` or `interrupted` run is refused as it is today. A run in phase `task`, `simplifying` or `regression_verifying` with every task done and a standing verification may close with the waiver. The implementer confirms which existing rule, if any, would refuse a `regression_verifying -> completed` candidate, and relaxes only the final-audit-phase rule.
- **Completed-receipt validation.** An empty `final_audit` is accepted only when `audit_waiver` is present. The `audit_waiver` shape is validated as above.
- **`checkpoint`.** It refuses a candidate that carries `audit_waiver`, with "a waiver is written only by close --waive-audit". Otherwise the hook could be bypassed with no flag text at all.
- **Summary line.** `close`'s stderr summary gains `, final audit waived` when it applies.
- **`state-schema.md`.**
  - The index line becomes `ocs state execute close <state.json> [--waive-audit <reason>]`.
  - The line-47 paragraph gains one sentence: the flag completes a run whose final-audit checkpoint or binding is missing; it keeps every other completion rule; it records `audit_waiver`; and a hook allows it only in a turn the user opened with `/kein:cancel --complete`.
  - The rebase rule is not added here (Story 2).
- **`cancel/SKILL.md` `--complete <reason>`.** A reason is required: if none was given, say so and stop.
  1. Find the execute run with `check-worktree`. It must be exactly one.
  2. Run plain `ocs state execute close <state>` first. If it succeeds, report that and stop: no waiver was needed.
  3. If its refusal (Story 1's wording) names anything besides the two final-audit rules, report it verbatim and stop without using the waiver. That covers a moved tree, a stale verification and an unaccepted task. Name the recovery: re-run verification on the current tree and checkpoint it, then retype `/kein:cancel --complete`.
  4. Otherwise run `ocs state execute close <state> --waive-audit "<reason>"` and report the receipt path and the `waived` list.
  5. Do not touch a joined fsd run. Report its status and that its closeout follows normally.

**Acceptance criteria and verification:** `dev/kein-dev check-execute-state --only close,close-waiver`. Fixtures are built with the real commands in throwaway repos.

- **Waived completion.** Phase `regression_verifying`, a green `latest_verification` at the current tree, no audit, and one accepted task. `close --waive-audit "rebased onto moved main"` exits 0. The receipt has `lifecycle: completed`, `audit_waiver == {"reason": "rebased onto moved main", "waived": ["final_audit_phase", "final_audit_verdict"]}` and `final_audit == []`, and `validate` on the receipt exits 0.
- **No verification.** The same, with `latest_verification` empty, is refused with `Completion requires checkpointed final verification`.
- **Nothing accepted.** Every task withdrawn: refused with `Completion requires at least one accepted task`.
- **A task not done.** One task still `pending`: refused with `Completion requires every task accepted or withdrawn`.
- **Tree moved after verification**, even with the waiver: refused with the fingerprint refusal and the Story 1 HEAD sentence.
- **Nothing to waive.** Phase `final_audit` with a PASS at the current tree, plus `--waive-audit r`: refused. The same run without the flag completes, and its receipt has no `audit_waiver`.
- **Bad reasons and forgery.** Blank and whitespace-only reasons are refused. A hand-written `checkpoint` of a completed candidate carrying `audit_waiver` is refused.
- **Receipt validation.** A receipt with `final_audit: []` and no `audit_waiver` fails `validate`. A receipt with `waived: ["something_else"]`, or an empty `waived`, fails `validate`.
- **The `close` field-set pin** now expects `audit_waiver` in `COMPLETED_OPTIONAL`.
- **Live probe**, recorded in the Story 6 probe note. In a scratch repo with a run in the waived-completion shape, a `claude -p '/kein:cancel --complete testing' --plugin-dir <repo>/plugin` session completes the run with `audit_waiver`. A second `claude -p 'run ocs state execute close <state> --waive-audit x'` on a fresh run is refused by the hook. If the headless permission mode in use blocks the Bash call first, the probe instead runs `waiver-lock.py` through Story 4's driver.

**Failure behaviour:** a waived receipt that lacks `latest_verification` bound to the final fingerprint means the waiver over-reached. Revert the rule change rather than adjust the fixture.

## Story 6 — Documentation and records

**Where.** English and Korean change in the same commit. Each docs page is edited on top of the merged fsd plan's text.

- **`docs/en/reference/skills.md` + `docs/ko/reference/skills.md`:**
  - a summary-table row for `cancel`: `/kein:cancel`, `[<reason>] | --complete <reason>`, user only, writes nothing but the runs' own state;
  - a `## cancel` section (placed alphabetically, before `cleanroom`) covering the cascade, the reason, `--complete` and the lock.
- **`docs/en/reference/configuration.md` + `docs/ko/reference/configuration.md`:**
  - **Hooks table:** two rows, `UserPromptSubmit` → `hooks/waiver-lock.py arm` and `PreToolUse` `Bash` → `hooks/waiver-lock.py guard`.
  - **The "Both guards ..." paragraph:** becomes "The git and spawn guards ...", with a sentence saying the waiver lock applies to the lead and is a speed bump.
  - **State-directory table:** the `runs/` row gains `runs/cancel/`.
- **`docs/en/concepts.md` + `docs/ko/concepts.md`:** the list of user-typed skills (line 35) gains `/kein:cancel`.
- **`docs/en/guides/workflows.md` + `docs/ko/guides/workflows.md`:** the "which skill" table gains a row: "a run you want to stop, or a finished run `close` will not complete" → `/kein:cancel`.
- **`docs/en/contributing.md` + `docs/ko/contributing.md`:** the check table gains a `check-waiver-lock` row, worded from its `#:` line.
- **`README.md` + `README.ko.md`:** the skills list (line 79 / line 81) gains `cancel`.
- **`.agents/docs/skills/execute/open.md`:** two entries.
  - "The final-audit waiver covers `execute` only." Reopen when a real ralplan or fsd run needs the same exit.
  - "The audit binds to HEAD, not to the change's content" (the report's idea and its trade-off). Reopen when a second run loses an audit to a clean rebase after this plan's ordering clause.
- **`.agents/docs/skills/cancel/`:**
  - `YYMMDD-prompt-hook-probe.md`: L1's evidence, plus the Story 3 and Story 5 live probes.
  - `open.md`: the lock's residuals: script bypass, other vendors, a token consumed by a call another hook blocks, and the 10-minute cap where `prompt_id` is absent. Also the worker-stop residuals: a background subagent the session cannot link to a run (after a compaction, from another session, or with a prompt naming no run) is left running, and `ocs team` lanes are named but never closed. Reopen when an execute or ralplan state records its dispatched lanes.

**Acceptance criteria and verification:**

- `grep -l "kein:cancel" docs/en/reference/skills.md docs/ko/reference/skills.md docs/en/concepts.md docs/ko/concepts.md docs/en/guides/workflows.md docs/ko/guides/workflows.md` lists all six.
- `grep -l "waiver-lock" docs/en/reference/configuration.md docs/ko/reference/configuration.md docs/en/contributing.md docs/ko/contributing.md` lists all four.
- Each ko file's new rows match its en counterpart's position.
- No `docs/` page names a model.

## Final verification, once, at the end

The full run of every check after all stories land:

```sh
dev/kein-dev check-execute-state
dev/kein-dev check-fsd-flow
dev/kein-dev check-waiver-lock
dev/kein-dev check-git-guard
dev/kein-dev check-spawn-guard
dev/kein-dev check-fsd-hooks
dev/kein-dev check-fsd-state
dev/kein-dev check-ralplan-state
dev/kein-dev check-flow
claude plugin validate plugin --strict
claude plugin validate plugin-findings --strict
```

Every command must exit 0.

While iterating, run only the touched sections with `--only`, per `AGENTS.md`. Commit on `dev` after each story verifies, with conventional prefixes: `fix(execute)` for 1 and 2, `fix(ralplan)` for 2b, `feat(cancel)` for 3 and 5, `feat(hooks)` for 4, `docs` for 6. Story 6's doc rows for a story can ride in that story's commit, as long as the en and ko pair stays together.

**Developer friction to expect:** once Story 4's hook is live in a session (hooks load at session start), any Bash command containing `--waive-audit` is refused, a `grep -- --waive-audit` included. Search for `waive_audit` or `waive-audit` instead. `check-waiver-lock` feeds the hook through stdin, and `check-execute-state` calls `state.py` through `subprocess`, so neither goes through the Bash tool's text.

## Risks

- **A waived receipt reads as audited.** Mitigation: `audit_waiver` is a required, validated field whenever the audit is missing. `_close_summary` says "final audit waived", and `checkpoint` cannot forge one (Story 5).
- **The token moves an execute fingerprint.** Mitigation: the token lives under `runs/`, which `LEDGER_PREFIX` excludes. Story 4's driver uses `KEIN_STATE_ROOT`, and the Story 5 live probe closes a run in the same worktree that holds a token.
- **The cascade touches a finished ralplan run.** Mitigation, in two layers:
  - Story 2b makes `ralplan abort` refuse a terminal run before building anything, and `check-ralplan-state` proves the receipt bytes stay unchanged.
  - The skill also reads the lifecycle first, and `cancel-cascade` asserts that the completed receipt is unchanged.
- **The skill stops the wrong worker.** Mitigation: a worker is stopped only when its dispatch prompt names one of the cancelled runs, and an unlinked worker is named but not stopped. The Story 3 interactive probe checks both directions. Team lanes are never closed, so no work is deleted.
- **The concurrent fsd plan conflicts on docs.** Mitigation: this plan runs after that plan is merged.

## Open Questions

- None. The three questions from the first draft were ruled on by the coordinator on 2026-12-02: the ralplan terminal refusal is Story 2b, `--complete` stops after the execute close (Story 5, unchanged), and worker stopping is in Story 3.
