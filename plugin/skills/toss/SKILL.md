---
name: toss
description: Toss a requirements or plan document to a fresh Claude session in a new Orca worktree, which runs /kein:fsd, /kein:ralplan or /kein:execute on it, or ralplan and then execute.
argument-hint: "<requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [worktree name] [flags of the run]"
disable-model-invocation: true
---

Start a run on the given document in a new Orca worktree, then stop. This is a full handoff: report where it went and do not wait for the run.

| Flag | The session runs | Its model | Use when |
|---|---|---|---|
| `-f`, `--fsd` (default) | `/kein:fsd <path>` | `opus:medium` | the run should also interview and plan, or the document is an idea, requirements or a plan |
| `-r`, `--ralplan` | `/kein:ralplan <path>` | `opus:medium` | the requirements are approved and the plan should be written and reviewed in a fresh session |
| `-x`, `--execute` | `/kein:execute <path>` | `sonnet:high` | the plan is approved and the new session only builds |
| `-rx` | ralplan, then on approval execute in the same worktree | `opus:medium`, then `sonnet:high` | the requirements are approved and nobody needs to read the plan between planning and building |
| `-l`, `--lead` | adds `--lead` to the run: the lead plans it (`-r`) or implements it (`-x`) | unchanged | the run should be the lead's own, not a dispatched planner or executor |
| `--in <worktree>` | `-x` in that existing worktree, with no new one | `sonnet:high` | `-r` wrote the plan there and you have read it |

- Short flags bundle (`-rxl`); `-f` excludes `-r` and `-x`; `--in` goes with `-x` (and `-l`) alone, not with `-f`, `-r`, `--here` or `--name`; `-l` excludes `--planner` and `--executor` in the flags of the run, which then take the long forms without `-l`. fsd's own stage flags (`--ralplan '<flags>'`, `--execute '<flags>'`) are not these mode flags: a bare `--execute` is the mode, and the flags of the run go in one `--flags '<flags>'` string, which `-rx` does not take.
- `--model <model>[:<effort>]` overrides the model; under `-rx` it takes `<ralplan model>,<execute model>`. The model is an alias (`opus`, `sonnet`) or a model id (`claude-opus-5-5`); the effort after the colon is `low`, `medium`, `high`, `xhigh` or `max`. Examples: `opus:high`, `sonnet:medium`, `opus:high,sonnet:medium`.

1. **The document carries the brief.** Anything the new session should know beyond the document goes into the document itself, not into the prompt. If the user gave only an idea, `-f` writes it to `$(ocs state-dir requirements)/YYMMDD-<slug>.md` first. `-x` skips the interview and the planning only after they have happened, so run `/kein:interview` and `/kein:plan` (or `/kein:ralplan`) here until the plan is approved, and toss the plan. `/kein:ralplan --lead` is the planning route that keeps this session's interview context, and `-r` then, after reading the plan, `-x --in <worktree>` is the route that reads it first.
2. **Run the script once.** It does everything else:

   ```sh
   sh "${CLAUDE_SKILL_DIR}/scripts/toss.sh" <document> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--name <worktree name>] [--flags '<flags of the run>'] [--here]
   ```

   It checks Orca (`missing`, `down` or `ready`, the same words as `ocs doctor`), puts the flags and the `report-to: <this terminal's handle>` line where the run reads them, creates the worktree as a child of this checkout's branch (under `--in` it uses the named one), copies the document to the same repository-relative path there (not under `--in`), launches Claude with the model and a one-line prompt, and closes the blank shell tab Orca opens with a new worktree. It writes small records under `.agents/kein/runs/toss/` in the launched session's checkout (this one under `--here`), which the prompt-layers hook reads to skip layers marked `disable-in-toss`; they are run state under `runs/`, not for commits. For `-f` the flags become the document's one `fsd-flags:` line, and `-l` puts `--lead` in front of them; for `-r` and `-x` they follow the command on the prompt line. Under `-rx` it also writes a `toss-then:` line, which the ralplan session's last step uses to start execute in the same worktree, reporting to this session. `--name` defaults to the document's file name; pass the user's worktree name.
3. **Report** the lines it prints: `mode`, `model`, `worktree`, `handle`, `prompt`, `document`, `report-to`. Then stop. The launched run sends its result back to this session by `orca orchestration send --to <report-to handle>`, and the mail reaches this session when it is idle and bound to a Run, which its SessionStart hook does. When `report-to` says `none`, this shell is not an Orca terminal and nothing will come back; tell the user.

`-x` is refused, with exit 2 and before Orca is asked for anything, when a ralplan run names the plan and the plan is not approved: a run still open, an aborted run as the latest of them, or an approval over text the plan no longer has. An aborted run that no lane reviewed (`unreviewed` on its receipt) does not revoke an earlier approval of the current text, so a re-review run opened and aborted before any lane filed leaves the plan approved. A later approval of the current text passes. The refusal names the run. The runs are those `ocs state-dir runs/ralplan` finds from this shell, and under `--in` those of the named worktree; the states are read by their bytes: a run root or a state whose bytes cannot be read is refused, a state whose bytes do not parse as a JSON object is refused only when it holds the plan's file name (raw or as JSON escapes it) and is otherwise skipped with a notice on stderr, and a state that parses and fails validation is refused only when it names the plan. A plan no ralplan run names passes, and so does an aborted receipt written before receipts carried `plan`, which is not seen. There is no override: run ralplan on the plan to approval, record a mechanical edit with `ocs state ralplan amend <run>/state.json --reason <text>` (the refusal for an edited plan prints the command), or toss it with `-f`.

If the script exits non-zero, tell the user its message and stop. On `missing` or `down` it names the next step (install Orca, or `orca open`). If it fails after creating the worktree, the message names the worktree it left behind. If the user asks to run it in this checkout instead, add `--here`: a worktree holds one open run and one writer, so this session must not touch the checkout while that run lives.
