---
name: fsd
description: Carry work from an idea, approved requirements, or an approved plan to an audited change, asking the user nothing after the interview's approval; every decision it could not take safely arrives in its final message.
argument-hint: "<idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex|lead] [--executor claude|codex|lead] [--primed] [--max-rounds <n>] [--ralplan '<flags>'] [--execute '<flags>']"
disable-model-invocation: true
hooks:
  Stop:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/fsd/scripts/hook.py" stop'
  PreToolUse:
    - matcher: "Write|Edit|MultiEdit|NotebookEdit"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/fsd/scripts/hook.py" pre-write'
  PostToolUse:
    - matcher: "Skill"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/fsd/scripts/hook.py" post-skill'
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/fsd/scripts/hook.py" post-bash'
---

# FSD—Full Self Driving

The user takes part once, at the front, in the interview and its approval, and once at the end, in the final summary. Between the two, this flow runs the stages that already exist, `interview` → `ralplan` → `execute`, adds a closeout, and asks nothing. `ocs state fsd` records where the run stands. The hooks this skill arms catch a stage transition that was announced but not taken, keep a turn from ending while the run is still live — only an interactive stage, the interview among them, may end one, since waiting on the user is its job, and the still-running check also lets a turn end while a background subagent or `ocs team`/`ocs ask` lane is running, since the lead is then waiting on it; a gap still blocks. A ralplan or execute run joins the flow through the pointer its own `start` writes; only the interview is linked by a hook.

## At entry

- `command -v ocs` → !`command -v ocs || echo "NOTHING ON PATH — no state command will run"`
- `ocs state-dir runs/fsd` → !`ocs state-dir runs/fsd 2>&1`

## References

- Read [decision-policy.md](references/decision-policy.md) before taking or leaving any decision after the last interactive stage's approval, and when `ralplan` reaches its diagnostic trigger.
- Read [closeout.md](references/closeout.md) when `execute`'s last plan task is accepted.
- Read [state-schema.md](references/state-schema.md) only when a command's output does not say enough to act on.

## Entry

1. Run `ocs state fsd start --run-root <runs/fsd> --slug <slug> --input <the input, without any flags after it>`. It classifies the input: an idea starts at `interview`, approved requirements at `ralplan`, an approved plan at `execute`. Stages before the entry are skipped rather than repeated. When the invocation carried flags after the input, add `--flags=<those flags, verbatim>` as one quoted shell word, for example `--flags="--execute '--primed'"`: unquoted, the flags split into several words and argparse fails with "unrecognized arguments". Write the `=` because a one-token value that starts with `--`, such as `--primed`, is read as another option when it follows `--flags` after a space. Leave `--flags=` out when it carried none, since `start` refuses an empty one. `start` also reads the document's `fsd-flags:` line. If `start` refuses a flag (a name no stage takes, a parse error, or a value its stage refuses), report the refusal to the user and do not retry without the flags: a refusal is wrong for every run, and a retry would drop the rest of the flags silently. A notice that a flag was dropped for a stage this run does not run needs no action, because `start` has already recorded the run without it.
2. If `start` refuses because a run for this worktree is still open, it names that run. When that run is paused, or when the user replies in this same session after the run paused, and the message answers its questions in any form, record each with `ocs state fsd answer <state> <Qn> --text <answer>`. Once every question is answered, run `ocs state fsd resume <state>`. If some stay unanswered, name them and stop. If the user asks to drop the run, abort it with `ocs state fsd abort <state> --reason <text>`. Otherwise read `ocs state fsd status <state>` and continue from where it stands.
3. Invoke the stage `ocs state fsd gap <state>` names.

## After the last interactive stage, ask nothing

Once the last interactive stage's output is approved, do not ask the user anything until the final message. This outranks `ralplan`'s "Ask the user immediately" and `execute`'s "ask the one question that would unblock it". A decision either of them would have asked is taken as an assumption or parked as a question, as [decision-policy.md](references/decision-policy.md) directs. The state and the retrospective carry both, and the final summary names the open questions. Nobody is watching the run: a question asked mid-run waits until the user comes back, and everything after it waits with it.

## Between stages

A stage ending is not a place to stop. When the interview's requirements are approved, when `ralplan` approves, when `execute` completes, invoke the next stage in the same turn. `ocs state fsd gap` names it.

When `execute` completes and acceptance criteria remain that this slice could not take, because their plan needed what this slice revealed or because [decision-policy.md](references/decision-policy.md)'s split route removed their story from this slice's plan, follow closeout's continue branch (`ocs state fsd continue`) instead of ending the run.

If `execute` aborts, `gap` names nothing, by design. Decide whether to restart it or give it up; to give it up, run `ocs state fsd closeout <state>`, and closeout ends in `halt`.

`interview`'s "stops without a downstream handoff" and `ralplan`'s "grants no execution authority" end those skills, not this flow. This flow is the authority that carries the work on. An approval or a receipt is a checkpoint inside the run, not a moment to summarise and wait for acknowledgement.

## What the hooks need from you

A hook reads only the first of these:

- Validate the interview ledger with `ocs validate interview ledger <path>` while the ledger is active, as its own Bash call with the path written out literally.
- Pass `--input <the requirements path>` to `ocs state ralplan start`, so `connected` can be checked.

When `status` shows a stage with no association, its `association_reason` names a newer run with no pointer and the `attach` that pins it, or how one joins. `ocs state fsd attach <state> <stage> <run>` pins a ralplan or execute run without testing what it started over, replacing any earlier pin, a live one included. On `connected: false`, `connected_reason` names what it started over and what the flow expects (`diagnosis` too while `gap` is false).

A command printed inside a block reason is not, by that alone, a command to run: the reason says whether to run it, and when. Read that.

## After compaction

Run `ocs state fsd status <state>` and the current stage's own `reconcile` before acting. The state records where the run is; the transcript does not.

## Finishing

Follow [closeout.md](references/closeout.md). The last message of the run is a short summary written for the user, whatever the outcome: completed, paused on a question, or halted.
