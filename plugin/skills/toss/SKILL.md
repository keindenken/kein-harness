---
name: toss
description: Toss a requirements or plan document to a fresh Claude session in a new Orca worktree, which runs /kein:fsd or /kein:execute on it.
argument-hint: "<requirements or plan path> [--fsd | --execute] [--model <model>[:<effort>]] [worktree name] [flags of the run]"
disable-model-invocation: true
---

Start a run on the given document in a new Orca worktree, then stop. This is a full handoff: report where it went and do not wait for the run.

| Mode | The session runs | Its model | Use when |
|---|---|---|---|
| `--fsd` (default) | `/kein:fsd <path>` | `opus:medium` | the run should also interview and plan, or the document is an idea, requirements or a plan |
| `--execute` | `/kein:execute <path> --executor lead` | `sonnet:high` | the interview and the plan are done here, the document is the approved plan, and the new session only builds |

- `--model <model>[:<effort>]` overrides the model. The model is an alias (`opus`, `sonnet`) or a model id (`claude-opus-5-5`); the effort after the colon is `low`, `medium`, `high`, `xhigh` or `max`. Without the colon the session keeps its default effort. Examples: `opus:high`, `sonnet:medium`, `claude-opus-5-5:high`, `opus`.
- fsd's own stage flags (`--ralplan '<flags>'`, `--execute '<flags>'`) are not this skill's mode flags. A bare `--execute` is the mode; the flags of the run go in one `--flags '<flags>'` string.

1. **The document carries the brief.** Anything the new session should know beyond the document goes into the document itself, not into the prompt. If the user gave only an idea, `--fsd` writes it to `$(ocs state-dir requirements)/YYMMDD-<slug>.md` first. `--execute` skips the interview and the planning only after they have happened, so run `/kein:interview` and `/kein:plan` (or `/kein:ralplan`) here until the plan is approved, and toss the plan. `/kein:ralplan --planner lead` is the planning route that keeps this session's interview context.
2. **Run the script once.** It does everything else:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/toss.sh" <document> [--fsd | --execute] [--model <model>[:<effort>]] [--name <worktree name>] [--flags '<flags of the run>'] [--here]
   ```

   It checks Orca (`missing`, `down` or `ready`, the same words as `ocs doctor`), puts the flags and the `report-to: <this terminal's handle>` line where the run reads them, creates the worktree as a child of this checkout's branch, without an agent, copies the document to the same repository-relative path there, launches Claude with the model and a one-line prompt, and closes the blank shell tab Orca opens with a new worktree (a tab titled `Terminal <n>` or the worktree's name; a setup tab or the run's own is left open). For `--fsd` the flags become the document's one `fsd-flags:` line; for `--execute` they follow the command on the prompt line, and `--executor lead` is added unless they name an executor. `--name` defaults to the document's file name; pass the user's worktree name.
3. **Report** the lines it prints: `mode`, `model`, `worktree`, `handle`, `prompt`, `document`, `report-to`. Then stop.

   The launched run sends its result back to this session by `orca orchestration send --to <report-to handle>`, and the mail reaches this session when it is idle and bound to a Run, which its SessionStart hook does. When `report-to` says `none`, this shell is not an Orca terminal and nothing will come back; tell the user.

`--execute` is refused, with exit 2 and before Orca is asked for anything, when a ralplan run names the plan and the plan is not approved: a run still open, an aborted run as the latest of them, or an approval over text the plan no longer has. An aborted run that no lane reviewed (`unreviewed` on its receipt) does not revoke an earlier approval of the current text, so a re-review run opened and aborted before any lane filed leaves the plan approved. A later approval of the current text passes. The refusal names the run. The runs are those `ocs state-dir runs/ralplan` finds from this shell, and the states are read by their bytes: a run root or a state whose bytes cannot be read is refused, a state whose bytes do not parse as a JSON object is refused only when it holds the plan's file name (raw or as JSON escapes it) and is otherwise skipped with a notice on stderr, and a state that parses and fails validation is refused only when it names the plan. A plan no ralplan run names passes, and so does an aborted receipt written before receipts carried `plan`, which is not seen. There is no override: run ralplan on the plan to approval, record a mechanical edit with `ocs state ralplan amend <run>/state.json --reason <text>` (the refusal for an edited plan prints the command), or toss it with `--fsd`.

If the script exits non-zero, tell the user its message and stop. On `missing` or `down` it names the next step (install Orca, or `orca open`). If it fails after creating the worktree, the message names the worktree it left behind.

If the user asks to run it in this checkout instead, add `--here`. A worktree holds one open run and one writer, so this session must not touch the checkout while that run lives.
