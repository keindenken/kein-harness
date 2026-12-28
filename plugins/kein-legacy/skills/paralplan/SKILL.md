---
name: paralplan
description: Use when several requirements documents or topics each need a plan approved through ralplan and one lead should keep all of those runs in flight, put their questions to the owner together, and toss each approved plan to execute.
argument-hint: "[<requirements path | topic> ...] [--reviewer claude|codex[,...]] [--planner codex|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']"
disable-model-invocation: true
---

# PARALPLAN

Several `ralplan` runs from one lead. The lead stays the one judge of every run: it opens each round, reads each verdict and decides each approval, as it does for a single run, and paralplan adds a board and a gate and no second decision-maker. The board, kept by `ocs state paralplan`, holds only what no ralplan state holds: which plans belong to it, the owner's questions and answers, the Planner handle of each plan, and each toss and merge. A run's lifecycle, phase, round, filed lanes and approval are read from its ralplan state every time `status` runs, never copied.

## At entry

Read from this working directory when the skill loaded; `ocs state-dir` answers relative to it.

- `command -v ocs` → !`command -v ocs || echo "NOTHING ON PATH — no state command will run"`
- `ocs state-dir runs/paralplan` → !`ocs state-dir runs/paralplan 2>&1`
- `ocs state paralplan status 2>&1` → !`ocs state paralplan status 2>&1 || true`

A `/kein-legacy:paralplan` typed again after a compaction, or in a new session, resumes from that `status` output and not from the transcript. Each slot's line names its stage and the ralplan state it was read from, `owner:` names what waits on the owner and `lead:` names the answers not yet delivered. Resume each slot's ralplan run with that skill's own `reconcile`. For each `tossed` slot, read the lifecycle in `<toss.worktree>/.agents/kein/runs/execute/*/state.json`, or ask the run by `orca orchestration send --to <handle>`, and do not wait for mail that a compaction or a new session may have lost. The run's `report-to` is the terminal that tossed it. A slot shown as `drafting` with `run=none` has no ralplan state yet, so `reconcile` has nothing to read: if its recorded Planner is still reachable (SendMessage for `agent`, the run directory for `codex`), wait for it or resume it, and otherwise check the plan file and then run `/plan` again. Never dispatch a second Planner while the recorded one may still be writing. When the `status` output is a refusal because no board is live, there is nothing to resume: the invocation's arguments start one, and with no argument and no board, ask the owner what to plan.

Read [state-schema.md](references/state-schema.md) only when a command's output does not say enough to act on.

## What was asked

- A positional argument that names an existing file is a requirements document.
- Any other positional argument is a topic: write it to `$(ocs state-dir requirements)/YYMMDD-<slug>.md` first, so every run has a requirements path that `reconcile` can hash.
- With no positional argument, resume the live board.
- With arguments while a board is live, add them to that board.
- The ralplan flags (`--reviewer`, `--planner`, `--primed`, `--max-rounds`) apply to every run this invocation starts.
- `--execute '<flags>'` is stored on the board and passed to every toss as execute's flags.

## Commands

```sh
ocs state paralplan start    --slug <slug> [--execute-flags='<flags>']          # prints the board path
ocs state paralplan add      [board] <slug> --plan <path> (--input <req.md> | --summary <text>)  # prints the plan's absolute path
ocs state paralplan planner  [board] <slug> (--agent <id or name> | --codex <run dir> | --lead)
ocs state paralplan ask      [board] <slug> --text <question>                   # prints Q<n>
ocs state paralplan answer   [board] <Q<n>> --text <the owner's answer>
ocs state paralplan deliver  [board] <slug>
ocs state paralplan questions [board]
ocs state paralplan status   [board]
ocs state paralplan toss     [board] <slug> [--owner-ruling <text>] [--model <model>[:<effort>]]
ocs state paralplan merged   [board] <slug> [--commit <sha>] [--verified <text>]
ocs state paralplan drop     [board] <slug> --reason <text>
ocs state paralplan close    [board]
```

`[board]` is left out: a command resolves the one live board of this checkout. Write a value that starts with `--` after an `=`, as `--execute-flags='--primed'`, because argparse reads it after a space as another option. `start` also refuses while an fsd run of this checkout is live.

## Starting a run

0. With no live board, run `ocs state paralplan start --slug <slug> [--execute-flags='<flags>']`, passing the invocation's `--execute` flags. The stored flags cannot change afterwards, so an `--execute` given while a board is live is not applied: tell the owner.

Then for each document, in this order:

1. Pick the slug and the plan path, `$(ocs state-dir plans)/<slug>.md`, and run `ocs state paralplan add <slug> --plan <path> --input <requirements path>`. It prints the plan's absolute path.
2. Invoke `/kein-legacy:ralplan <requirements path> <flags>` through the ralplan skill, unchanged: it runs `/plan` and every round as it does for a single run. This skill outranks four lines of ralplan and the `/plan` it runs, and only these four.
3. When a Planner is dispatched, record how to reach it with `ocs state paralplan planner <slug>` (`--agent` with the agent's id or name, `--codex` with the run directory, or `--lead`), and again whenever the handle changes.

## What this skill outranks

- ralplan's "Default the plan to `<ocs state-dir plans>/<slug>.md`; follow the project's own convention instead when it already has one for plan artifacts." is replaced by the plan path that `paralplan add` printed, which is also the path `/plan` receives: it outranks the plan-path default of both skills.
- ralplan's "Open the run with `start` only once it has." gets `--input <requirements path>` and `--no-flow` on its `start`, so that a run cannot join an fsd run of this worktree.
- ralplan's "Ask the user immediately only when an answer is necessary for the next approval or materially changes a review." is replaced by: record it with `paralplan ask` and put it to the owner at the next batch.
- `/plan`'s "Ask the user immediately only when an answer materially changes the plan." is replaced by the same, because a Planner's blocking question on a first draft arises inside `/plan`, before any ralplan state exists.

A run started on another plan path than its slot's shows in `status` as `unattached`, and a slot's plan path cannot change: drop the slot and add that run's plan under a new slug, or abort the run and restart it on the slot's path.

## The planning brief

The brief the lead hands the Planner, which ralplan passes to `/plan`, asks that each task carry one line of the form ``- **scope:** `plugins/kein-legacy/x.py`, `docs/` ``, the literal paths the task may change, each in backticks. A directory covers everything under it, and a glob or prose is not a path. The toss gate reads these lines to compare plans, and a plan without one, or with one it cannot read, reaches the owner at the toss gate.

## Questions and the batch point

A question arises from a Planner's report (Blocking Open Questions), from the lead's own reading of a round, or from a tossed run's mail. Record it with `ocs state paralplan ask <slug> --text <question>`. While a slot has an open question, do not advance its ralplan run, with no `open` and no Planner dispatch; the other slots go on.

Ask the owner when no slot has a step the lead can take: nothing is left to move, because every slot waits on lanes, a Planner, a tossed run or the owner. It is never a time or a count of questions. This replaces the two "Ask the user immediately" lines quoted above, and with one slot the result is the same as ralplan's rule. Run `ocs state paralplan questions` and put every open question in one message, numbered by `Q<n>` and grouped by plan, together with each approved plan ready to toss and each overlap ruling the gate asked for. Record each answer verbatim with `ocs state paralplan answer Q<n> --text <the owner's answer>`. An unanswered question stays open and is asked again at the next batch. The answer's durable home is the plan, where the Planner writes it as an owner ruling; the board is transient.

Deliver an answer by the slot's recorded Planner, then run `ocs state paralplan deliver <slug>`, which is what keeps delivery from repeating after a compaction (`status` shows `answered` until it has run):

- `agent`: SendMessage to the recorded id or name with the slot's answered questions and the instruction to record each as an owner ruling in the plan and revise. When SendMessage cannot reach it, which is the case after the lead's session ended, dispatch a fresh `kein-legacy:planner` with the plan path, the requirements path, the answers and the same instruction, and record the new handle with `paralplan planner`.
- `codex`: `ocs team codex --resume <run dir> --task-file <brief>`.
- `lead`: edit the plan yourself.
- A tossed slot: `orca orchestration send --to <handle>`, the handle `status` prints on its line, with the answer.

## Toss and merge

An approved plan is tossed only for a slot the owner confirmed in the conversation, batched with the questions, and the confirmation names that the plan is committed first: the owner commits it or says to commit it, and the lead does not commit on its own. A plan git ignores needs no commit and the gate accepts it, unless the project's own instructions tell the lead to commit it. The confirmation is per slot and must be in the conversation: it does not carry from one slot's toss to another's, as `--owner-ruling` applies to one toss only. The one exception is an owner who said in so many words to toss plans as they are approved, who has confirmed those slots in advance. The command would pass its gates without one, so this rests on the lead alone, because tossing launches a write-capable session in a new worktree, which only the owner can otherwise start.

After the owner confirms, run `ocs state paralplan toss <slug>`, with `--model` only when the owner names one. It stops at the first refusal and writes the board only after the toss succeeds:

- Exit 2: the slot is dropped, merged or tossed already; `ORCA_TERMINAL_HANDLE` is unset (without it nothing reports back, so tell the owner); no completed ralplan run holds the plan's current text; the plan is not committed; or `toss.sh` refused its own input, such as a bad `--model`. The message names which.
- Exit 3: a scope line or an execute state cannot be read, so whether the plan overlaps one still executing is unknown. Each line of the refusal names what could not be read. Put it to the owner. Their words go in `--owner-ruling <text>` and apply to that one toss. A ruling over a missing or unreadable scope line records the slot's scopes as `.`, the whole tree, so that slot meets every later plan until it is merged or dropped ([state-schema.md](references/state-schema.md)).
- Exit 0 with `warning:` lines on stderr: the plan's scope meets a plan still executing, whether tossed from this board or running in another worktree of the repository. The toss went through and the slot's `toss.overlaps` holds each line with the slot or worktree it met. Tell the owner which plans overlap when you report the toss, and expect a merge to need `--verified` (below). `--owner-ruling` is not needed for it.
- Exit 1 is either a refusal of the command itself, whose message names what is wrong, or `toss.sh`'s own failure, whose message names a worktree left behind; the board is unchanged either way. When the message says `toss.sh` launched a handle in a worktree, a worker is already running and the board has no record of it: do not toss that slot again, drop it or ask the owner ([state-schema.md](references/state-schema.md)).

When the mail reports a completed run, merge its branch into this checkout's branch. `status` prints only the handle of a tossed slot, so read the branch with `git -C <worktree> branch --show-current`, the worktree being the slot's `toss.worktree` in the board's `state.json` (the path `ocs state-dir runs/paralplan` names). On a conflict, stop and ask the owner. Then run `ocs state paralplan merged <slug>`, with `--commit <sha>` for a squash merge, naming the commit that carries it. Of two overlapping slots, the one that merges second owes the re-run, whichever was tossed second, because only then does the merged tree hold both plans: so before `merged` re-run on the merged tree what the two plans' checks cover, and pass `--verified <what you re-ran and that it passed>`. `merged` refuses without it a slot whose overlap names a slot already merged, or that an already merged slot's overlap names, and a slot that overlapped a worktree outside this board, which never merges here and so always owes it; it stores the text on the slot. The slot that merges first, a slot with no overlaps and one whose partner was dropped need none. `drop <slug> --reason <text>` takes a slot off the board, tossed or not, unless it merged, and a dropped slot stops counting as executing. Stop the slot's worker first, because a dropped slot's worktree no longer counts in the toss gate's overlap check, so a live run there is invisible to it. `close` is refused while a slot is neither merged nor dropped.

Start more than 4 runs in flight only when the owner asks. The binding limits are the merge and the owner's attention at each batch.
