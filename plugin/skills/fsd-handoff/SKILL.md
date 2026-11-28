---
name: fsd-handoff
description: Hand a requirements or plan document to a fresh Claude session in a new Orca worktree and start /kein:fsd there.
argument-hint: "<requirements or plan path> [worktree name] [fsd flags]"
disable-model-invocation: true
---

Start `/kein:fsd` on the given document in a new Orca worktree, then stop. This is a full handoff: report where it went and do not wait for the run. Resolve the Orca executable as the `orca-cli` skill says.

This needs Orca installed and running. Run `ocs doctor` first: its `orca:` line says `missing` (install it), `down` (start it with `orca open`) or `ready`, and on anything but `ready` tell the user which and stop.

1. **The document carries the brief.** Anything the new session should know beyond the document goes into the document itself, not into the prompt. If the user gave only an idea, write it to `$(ocs state-dir requirements)/YYMMDD-<slug>.md` first. If the user gave fsd flags, write them into the document as one `fsd-flags: <flags>` line above its first `##` heading, before step 3 copies it. The launched session sees only the path, and `start` reads that line. The line replaces any `fsd-flags:` line the document already carries, because `start` refuses a document with two.
2. **Create the worktree without an agent:** `orca worktree create --name <slug> --no-parent --json`, and keep the returned `id`. Name it from the second argument, or from the document's slug.
3. **Make the document exist there.** The new worktree branches from the repository's base, so a document that is uncommitted here, or committed only on this branch, is missing from it. Copy it to the same repository-relative path in the new worktree.
4. **Launch with a one-line prompt:** `orca agent launch --agent claude --surface terminal --worktree id:<id> --prompt "/kein:fsd <repository-relative path>" --json`. The prompt must stay one short line: a long or multi-line prompt reaches the session as pasted text, the CLI then does not run the command, and fsd cannot be invoked by the model, so the session improvises instead of running fsd.
5. **Report** the worktree path, the agent handle from `result.launch.outcome.handle`, and `prompt.outcome`. Then stop.

If the user asks to run it in this checkout instead, skip steps 2–3 and launch with `--worktree active`. A worktree holds one open fsd run and one writer, so this session must not touch the checkout while that run lives.
