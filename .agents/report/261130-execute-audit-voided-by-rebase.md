# A rebase or a commit voids the execute final audit even when the reviewed change is byte-for-byte the same

Date: 2026-11-30. Reporter: a Claude Code lead session in the llm-video repository (worktree `font-finder`, branch `feat/font-finder`). The owner asked for this idea to be written down; it is not a defect report for a failing command.

## Versions

- kein plugin 1.4.0 (`~/.claude/plugins/cache/kein/kein/1.4.0`, `skills/execute/scripts/state.py`), `ocs state execute`.
- Run: `--primed --executor lead`, nine tasks (five accepted, four withdrawn), one whole-change final audit.

## What happened

1. The run reached the final audit. Three audit passes ran on the uncommitted tree; the third returned PASS at whole-tree fingerprint `83e91960…` (HEAD `8dfc47c`, plus an uncommitted diff and untracked files).
2. The lead did not checkpoint that PASS into the `final_audit` phase. `state.json` still showed `final_audit: []` and `phase: regression_verifying`. **This part is the lead's own miss, not a plugin fault.**
3. The lead then committed the work in three commits and rebased 27 commits onto a `main` that had moved (the owner had agreed to "rebase first"). The pending merge gate ran afterwards.
4. `ocs state execute close` refused:
   `Completion requires a checkpointed final_audit phase; Completion requires checkpointed final audit PASS or coherent REVISE`.

Even if step 2 had been done, step 3 would have made `close` refuse for a second reason. `references/state-schema.md` says a fingerprint covers HEAD, the staged and unstaged diff, and untracked content, and that `close` "refuses if a change the fingerprint reads after the final audit". Commits and a rebase both move HEAD, so the PASS is bound to a tree that no longer exists, although the change under review did not change.

## The idea

Make the audit's binding depend on the change, not on where it sits in history.

- Bind the whole-change verdict to the content of the change: the diff from the merge-base to the working tree (for example the patch ids of the commits plus the staged, unstaged and untracked content), not the HEAD sha.
- Then committing, amending a message, squashing without content change, and rebasing onto a moved base without conflicts keep the audit valid, because the reviewed change is identical.
- Keep the verification binding stricter: a moved base means the tests have not run against the new combination, so `latest_verification` should still be refused until the gate is re-run on the new tree. The audit says the change is sound; the verification says it is sound on this base. They answer different questions, and only the second one is affected by a rebase.
- A rebase that needed conflict resolution changes the patch, so the patch ids differ and the audit is voided as today.

## Trade-off to decide

A clean rebase can still change behavior: main may have moved code the change calls. A content-bound audit would not notice that; only the re-run verification would. If that is too loose, a middle path is to keep the audit valid but have `close` print which files of the base changed since the audit and that the lead's reviewer did not read them, so the lead decides whether a fresh audit is worth it.

## Smaller related points

- The docs say "run `close` before committing", but a branch that has to be rebased onto a moved `main` before the gate cannot satisfy that order unless the rebase comes before the audit. A line in `SKILL.md` saying "rebase before the final audit, not after" would have prevented this run's problem on its own.
- When `close` refuses, the message names the missing phase but not the fingerprint comparison, so it is not obvious from the error whether a re-audit or only a checkpoint is needed.

## Addendum: there is no way to close the run once `close` refuses

The owner pointed out that a refused `close` leaves no override: they cannot close the run by hand either.

- `close` has no `--force`. Its only inputs are the state path, and the completion rules (checkpointed `final_audit` phase, a PASS or coherent REVISE bound to the current fingerprint, a standing `latest_verification`) are all checked with no escape.
- The only other way out of a nonterminal run is `ocs state execute abort <state.json> --reason <text>`. It ends the run as `aborted`, not `completed`, so a run whose work is finished and verified is recorded as aborted. It does free the worktree: `check-worktree` exits 1 while a nonterminal run holds it, and the abort receipt records no occupant.
- Leaving the run open therefore keeps the worktree occupied for any later `execute` run, and the only exits are a re-audit (cost: another independent review of an unchanged change) or an abort (cost: a misleading receipt).

Suggestion: let `close` take an explicit owner override, for example `--waive-audit "<reason>"`, that completes the run, records the waived check and the reason in the receipt (like `--reason` on `verify:changed --resume`), and still refuses a run with no accepted task. That keeps the audit meaningful by making skipping it visible, instead of making the owner choose between an unwanted re-audit and a false "aborted".

## Memo: how to make the owner override enforced, not only written

Added after the suggestion above. A `--waive-audit` flag guarded only by a sentence in a skill ("only when the user explicitly allowed it") is a prompt rule, not a guarantee. The harness has the parts to make it a mechanism; both already exist in this plugin.

- **A skill only the owner can start.** `disable-model-invocation: true` (already used by `handoff`, `fsd`, `onboard`, `ping`) means a separate `/kein:cancel` skill loads only when the user types it; the model cannot call it through the Skill tool. This must be its own skill: `execute` is model-invocable, so it cannot carry the lock.
- **A hook that locks the command.** `UserPromptSubmit` sees the user's typed prompt, which the model cannot forge. When it starts with `/kein:cancel`, it writes a one-shot token under `ocs state-dir`. A `PreToolUse(Bash)` hook, shaped like `hooks/git-guard.py`, refuses `close --waive-audit` (exit 2, reason handed back) unless a live token exists, and consumes the token when it passes the call. Without the hook, a model could type the flag in a later turn after the skill text was loaded.
- **Token expiry.** The token must expire (one turn or a few minutes), or one `/kein:cancel` leaves the override open.
- **Limits.** Hooks run only inside Claude Code. An `ocs team` worker of another vendor and the owner's own terminal have no hook; the owner's terminal use is allowed anyway, and workers do not call `close`.
- **Scope of the waiver.** Waive only the final-audit binding (the checkpointed phase and the fingerprint comparison). Keep `latest_verification` and the "at least one accepted task" rule. The receipt stays `completed` and records the waived check and the reason.

Status: idea only, not decided. The next step is `/kein:deliberate` on whether the rule should exist, then implementation (`close --waive-audit`, `plugin/skills/cancel/`, the two hook entries in `plugin/hooks/hooks.json`).
