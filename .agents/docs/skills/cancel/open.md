# `cancel`: what is still open

`/kein:cancel` ended a worktree's live runs and closed a finished `execute` run through `close --waive-audit`, behind the lock in `plugin/hooks/waiver-lock.py`. The evidence for what was measured is in `261202-prompt-hook-probe.md` beside this file. What follows is what that work left open and the risks it accepted instead of closing.

## The waiver lock is a text match, and a speed bump

The lock allows `--waive-audit` in a Bash command only in a turn the user opened with a typed `/kein:cancel --complete ...` line. Its own docstring states that it is not a boundary, and these are the paths that go around it or spend its token wrongly:

- **Script bypass.** It matches the command's text. A flag that the shell assembles at run time (a line continuation, quoting inside the flag, a variable), a script file that builds the flag, and a Python call that imports `state.py` and calls `close` with the waiver all pass it.
- **A nested session.** A typed `/kein:cancel --complete` line in a nested `claude -p` session that the model starts arms that session's own token the way a user's line does.
- **Other vendors.** Hooks run only in Claude Code, so an `ocs team` worker of another vendor has no lock, and neither does the owner's own terminal. The terminal use is intended.
- **A token spent wrongly.** The token is deleted by the first Bash command that carries the flag text, so a `grep` for it consumes it, and a call that another `PreToolUse` hook then blocks has already consumed it. The turn then needs the line typed again.
- **The 10-minute cap.** The token is bound to the turn through `prompt_id`, which the probe found on both the `UserPromptSubmit` and the `PreToolUse` payload, equal within a turn, on Claude Code 2.1.334. Where either payload carries no `prompt_id`, the 10-minute age is the only bound. Whether a real session ever omits it was not measured.
- **The abbreviation.** `--waive` is refused rather than resolved to `--waive-audit`, because `close`'s parser sets `allow_abbrev=False`, and `check-execute-state`'s `close-waiver` section pins it. It was not run through the hook live.

These were accepted because the lock exists to stop a lead from reaching the waiver by habit and to make it cost the owner one typed line, and a model set on bypassing it is outside what a text match can stop. The plan's own header says a waiver with no lock is the prompt-only rule it exists to avoid.

**Reopen when** a lead is seen reaching `--waive-audit` outside a typed turn, Claude Code exposes a signal on the `PreToolUse` payload that the turn came from a typed line, or a session is found whose payloads carry no `prompt_id`.

## `check-waiver-lock` is not in CI

`dev/libexec/check-waiver-lock` feeds the lock synthetic hook input, but `.github/workflows/ci.yml` lists its checks one by one and does not list it, while `check-git-guard` and `check-spawn-guard` are listed. A change that breaks the lock would pass CI. Adding it was outside the documentation task that wrote this record.

**Reopen when** `.github/workflows/ci.yml` is next edited, or a change to the lock lands without `check-waiver-lock` having run in CI. The item is done once the check is in the matrix.

## Worker stopping is limited by what the run records

Plain `/kein:cancel` stops a worker only when this session's own record links it to a cancelled run, because neither `execute` nor `ralplan` state records who was dispatched.

- A background subagent that the session cannot link to a run (the dispatch came before a compaction, from another session, or with a prompt that names no run) is left running, and the report lists it as `running, not stopped, link unknown`. The probe lists its second subagent by description, not by the task id the skill asks for.
- `ocs team` lanes are named with their run directory and never closed, so their worktrees and reports stay. The skill never runs `ocs team close`, with or without `--discard`.
- The cancelled run's own children are ended, but a lane that was dispatched for it keeps running until someone stops it.

**Reopen when** an `execute` or `ralplan` state records its dispatched lanes, since the skill could then stop them from the state instead of from its own memory of the session.

## The lane-naming path was not exercised live

The Story 3 worker-stop probe (B2) gave one partial result. The plan's stand-in for an `ocs team` lane was a hand-written directory under `runs/team/` with a `task.md` naming the execute task. The skill requires that a lane be identified by the run directory that this session's own `ocs team` call printed, so it named the directory, ran no close, and said it was not a lane. Both rules held, and the plan's stand-in could not satisfy the first, so the path that lists a real lane was exercised only through that disclaimer. The probe note left open whether the plan's bullet or the skill's rule should change, and the skill still carries the rule.

**Reopen when** a real `ocs team` lane is available to a cancel probe. A foreground subagent, a dispatch before a compaction and a worker of another session were not exercised either.

## What the probe leaves unverifiable

- **The transcripts are gone.** The B1, B2 and Story 5 transcripts went with the scratch directory, so the ordered tool-call claims (the `TaskStop` before the execute abort, the execute abort before the fsd abort, no `ocs team` call) rest on the note alone. A rerun would have to keep the stripped tool-call lines.
- **The real hook was first inferred from a probe plugin.** Gate L1 logged the typed line through a throwaway plugin, `probeplug`, not through a hook on `kein`, so that `/kein:cancel --complete ...` arrives verbatim was an inference. The Story 5 probes then ran the real hook headless: P1 passed a waiver call after a typed line and P2 refused the same flag outside one. What no run covered is the real hook in the interactive TUI, a command picked from the slash menu instead of typed, a prompt with leading whitespace or several lines, and a resumed session.
- **Bare `/cancel` with two plugins.** The load-order result was measured headless only.

**Reopen when** the lock or the arm pattern is next changed, which is the time to rerun these and keep the transcripts.

## A receipt that the shape check lets through

The receipt validator accepts, by shape alone, a completed receipt whose `final_audit` is empty and whose `audit_waiver.waived` omits `final_audit_verdict`, because an empty `final_audit` needs only that an `audit_waiver` be present and well formed. The check that `waived` names exactly the rules the saved state fails runs separately, at the completion transition. `close` cannot produce that receipt, since it fills `waived` with the rules that fail, and `checkpoint` refuses a candidate that carries `audit_waiver`. So the shape is reachable only by writing the state file by hand. A check that ties an empty `final_audit` to a `waived` list holding `final_audit_verdict` would close it, and it was left out as optional.

**Reopen when** a receipt is found with that shape, or the receipt validator is next changed.
