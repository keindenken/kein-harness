---
name: ralplan
description: Use when an implementation plan needs evidence-grounded architecture and quality consensus before it is trusted for execution.
argument-hint: "[what to plan] [--reviewer claude|codex] [--planner codex|lead] [--lead] [--primed] [--max-rounds <n>]"
---

# RALPLAN

## Overview

RALPLAN is the `/plan` skill under a consensus gate. Planner owns plan prose; the lead owns workflow state; a fresh Architect and fresh Critic independently decide whether the complete current plan is safe and specific enough to approve.

Use it when that gate could actually return `BLOCK` — the architecture is contested, an independent reader would plausibly disagree, or a wrong plan is expensive to discover later. A gate that cannot fail is ceremony, and its rounds are the expensive part; `/plan` alone produces the same artifact without them.

This skill ends with an approved plan or an explicit unapproved state. It grants no execution authority, and the only skill it runs is `/plan`.

## At entry

Read from this working directory when the skill loaded; `ocs state-dir` answers relative to it.

- `command -v ocs` → !`command -v ocs || echo "NOTHING ON PATH — no transition command will run"`
- `ocs state-dir plans` → !`ocs state-dir plans 2>&1`
- `ocs state-dir runs/ralplan` → !`ocs state-dir runs/ralplan 2>&1`

## Required Files

Read each before the point its line names:

- [state-schema.md](references/state-schema.md) before creating or resuming a run. Its "Driving the run" block is the command index, with each command's operands, and `ocs state ralplan <command> --help` gives one command's flags.
- [plan-gate.md](references/plan-gate.md) before setting a status or computing a hash. The artifact's own contract arrives with the `/plan` invocation; this covers only what the gate adds to it.
- [review-contract.md](references/review-contract.md) before assembling each official review package.
- [lanes.md](references/lanes.md) only when the invocation names a vendor for a lane or a Planner other than `kein:planner` — `--reviewer codex`, `--reviewer claude,codex`, `--planner codex`, `--planner lead`, `--lead` — or the run's state holds `planner`, since a resumed run keeps the mode it started with.

## Workflow

Each transition builds its own state; do not hand-author one unless no command names the shape you need.

Entry and resume:

1. Resolve the task, repository, and canonical plan path before dispatch. Default the plan to `<ocs state-dir plans>/<slug>.md`; follow the project's own convention instead when it already has one for plan artifacts.
2. On resume, run `reconcile`. Treat its `required_action` as the exact next action; never infer continuity from conversation alone.
3. For a new artifact, **run the `/plan` skill**, passing `--planner` through when the invocation carries it. It owns first-draft production, from the canonical path through Planner's dispatch boundaries, and returns a valid `Draft`. Compute both hashes and checkpoint only once it has. Revisions are this workflow's own and happen when a round blocks, not by running `/plan` again.

Each round, until the plan is approved or the run ends unapproved:

4. Validate the artifact. The lead may edit only the workflow-owned `Status` line. Set it to the bare `Status: In Review`, open the round, and assemble one separate package per lane from the review contract.
5. Dispatch a fresh Architect and fresh Critic under their native read-only boundaries. They are blind to each other, previous rounds, claimed fixes, and expected outcomes; on a primed run a lane that filed findings in the previous round may be primed instead (below). Each receives the plan's path and the same review-content plan hash, and files its own report with the command the package spells out (see Dispatch). A lane's `BLOCK` blocks approval until the ground it named is answered.
6. If a blocking ground is standing, run `block` and ask Planner to revise the same artifact, handing it the paths of the round's reports, not their text. `block` takes the round's filed reports itself, so you never retype a lane's words. Checkpoint when the round resolves, not when a lane returns. Any review-content change invalidates every prior verdict. Advance the round only when a new official lane set is dispatched. Under `--max-rounds`, a ground still standing at the last allowed round ends the run instead: set `Status: Draft`, then `block`, which records the run blocked; report the standing findings and stop unapproved.
7. Otherwise approve, and a round that returned findings can still be that round. Set `Status: Approved — <who agreed, and when>` in one line just before `approve` and not before a `block`: `approve` refuses while the plan's `Status` line reads anything else and writes nothing, and `block` refuses a plan that reads Approved, so when `approve` refuses on another ground and you take `block`, set the line back to `Status: In Review` first. A `REVISE` finding needs no round to reach approval: carry it as it stands; or, choosing to spend a round, revise it before approval by running `block` over the round, which takes a round whose findings name no ground, and taking the revision through a new round as step 6 does, primed if the run is (at the last round `--max-rounds` allows, `block` records the run blocked instead, and continuing takes `open --max-rounds <higher>`); or, after `approve`, have Planner correct it in the text, leaving the `Status` line alone, read the diff yourself, and then record it with `fix --fixed <lane key>#<index>`. A recorded fix cannot be taken back, so a diff you would not approve goes back to Planner before `fix`, not after. A `BLOCK` reaches approval only with a deferral recorded against the ground it named, passed to `approve --deferrals` by `<lane key>#<index>`, whose `caught_by` names what surfaces the ground instead. The receipt carries it and the plan text does not, because writing it into the plan would move the review hash the approval stands over. A blocking lane's deferral is agreed by someone other than the plan's author — you, while `kein:planner` or a codex Planner writes the plan, and the lane that raised the ground, when you write it — and a lead-authored plan's `REVISE` findings are carried rather than fixed after approval, unless the owner types `/kein:cancel --complete <reason>`, which approves with `--waive-review` and has you apply them and record the fix with no reviewer. What the approval stands over and its deferrals live in state and the receipt, and bounded Evidence Gates in the plan body, not in the `Status` line. Checkpoint the Approved state, then compact it to the completed receipt.

After `close`, an edit to the approved plan that changes no decision, scope entry, task, acceptance criterion or evidence claim is recorded with `ocs state ralplan amend <state.json> --reason <what moved and why>`, once you have read its diff. A citation repointed to where the same text now lives is one; a scope path is not, because the toss and execute gates read it. Anything else needs a new round on a new run. `fix` is the correction before `close` and `amend` the one after. Do not open a run to re-review such an edit: `start` requires the `Status` line to read `Draft`, so opening one means setting it there, and `abort` leaves it there. An aborted run no lane filed on leaves the earlier approval standing, so set the `Status` line back to the one in that approval's `approved-plan.md`, and `amend` too if the text also changed.

A run whose state has no `flow` (inside fsd, fsd reports) and whose input document carries a `toss-then:` line above its first `## ` heading was tossed as a chain, and when it ends approved the order is fixed: `close`; then the commit, if the project's instructions have the session commit; then `sh "${CLAUDE_SKILL_DIR}/../toss/scripts/toss.sh" <plan> --then <input document>` as the session's last write in this checkout, since it starts execute in the same worktree; then the send below, carrying the lines `toss.sh` printed or its refusal. A run with no `flow` whose input carries a `report-to: <handle>` line above that heading, a chain's included, is waited on by the session that tossed it: when it ends approved, blocked or on a question, send one report with `orca orchestration send --to <handle> --type status --subject '<slug>: <approved|blocked>' --body '<the report>'`, naming the plan's absolute path and the worktree, and, when you did not run `toss.sh --then`, the command to run next: `/kein:toss <absolute plan path> -x --in <worktree>`.

Fresh official reviewers are mandatory after every review-content revision, except on a primed run (started with `--primed`, or primed from a round opened with `open --primed`): there a lane that filed findings in the previous round, `BLOCK` or `REVISE`, may review the revised plan, and its verdict counts. It reviews the complete current plan as any official lane does; the `round-<n>-plan.md` and `round-<n>-findings.json` that `block` left beside the run reach it as history, not as the limit of what it reads, because its verdict binds to the whole review hash. The lead may add a change summary it wrote, per earlier finding what was wrong, what changed and where, as `round-<n>-briefing.md` beside them (`n` is the round whose findings it answers; state neither requires nor validates it). It is history too: it states what happened, never what to check, and the package still asks for a review of the complete current plan. A lane that filed nothing that round still gets a fresh lane, and a fresh lane gets neither the summary nor the round files.

## Dispatch

Dispatch `kein:planner`, `kein:architect`, and `kein:critic` with the Agent tool, one new agent per call, supplying the complete package the review contract defines for it. Never continue an existing agent for an official round: a fresh agent is what keeps a reviewer blind to earlier history. A primed run is the one exception, and only for a lane that filed findings in the previous round; its package adds the round files and, if you wrote one, `round-<n>-briefing.md` as history, still asking for a review of the complete current plan. Planner's first dispatch is not one of these — the `/plan` skill owns the first draft and dispatches Planner itself.

An invocation may name another vendor for a review lane, or a Planner other than `kein:planner` (`--planner codex`, `--planner lead`), whose revisions then resume the codex worker that wrote the draft, or are written by the lead, instead of going to a dispatched `kein:planner`. `--lead` is `--planner lead`: pass the long form to `/plan` and `start`, and refuse `--lead` beside a `--planner` naming another value. Without such a flag every lane is native, and the rest of this section is the whole story.

Put the blind lanes in one message so they run concurrently.

Each lane files its own report. The package carries the exact line, with the state path written out:

```sh
ocs state ralplan file-report <state.json> --lane <lane key> <<'EOF'
<the report JSON>
EOF
```

The report goes in as a quoted heredoc, or with `--file <path>`. A report piped from a quoted string is tested by the guard like any command, and one that names `reopen-lane` or a reports path in its text is refused.

The lane's final message is the one line it prints, `<lane key> <VERDICT> findings=<n> blocking=<b>`, and nothing else. The line carries counts and no claim, and the report's path follows from the layout in `state-schema.md`. A refusal that names a shape or a coherence error is fixed in the report and the report is filed again. A refusal that says the plan moved since the lane read it is not fixed by changing the hash or by copying it from `state.json`: the lane read another text than the run now holds, so it makes the refusal its final message and you dispatch the lane again. `reopen-lane --lane <lane key>` moves a filed report aside when the lane is to be run again; a lane that cannot file, a codex lane or a malformed response, is filed by you through the same command.

Lanes now write to disk, so blindness between them rests on `hooks/lane-guard.py` and on the lead's care: the hook refuses a reviewer subagent's Read, Grep, Glob or Bash call that names a filed report, and it is a speed bump with named holes, listed in the hook's own docstring: an ancestor search, a wildcard or another case in the directory name, in a Bash path as well as a pattern, a path the shell assembles at run time, a bare `lane-reports` word, a heredoc body a shell or interpreter runs, MCP file tools, a shell command run through another built-in tool such as Monitor, and a Codex lane. Hand Planner the paths of the reports it needs; Planner and executor are the roles it lets through.

## Evidence and Decisions

Resolve a load-bearing empirical fact before approval when its result could change scope, architecture, acceptance semantics, or safety. When every expected result already maps to an approved in-scope branch, keep it as a bounded Evidence Gate; an unexpected result is a stop boundary for replanning.

Ask the user immediately only when an answer is necessary for the next approval or materially changes a review. Record useful non-blocking questions in the plan and continue.

Without `--max-rounds`, around five unsuccessful official rounds is a diagnostic trigger, not a maximum, and it re-arms rather than being spent: a decision to continue covers the next five rounds, not the rest of the run. Reassess whether the problem needs user authority, missing evidence, a bounded conditional plan, or an explicit Draft handoff. Do not manufacture approval from repetition.

When the same defect class recurs against the same contract, revisit the contract or underlying design instead of polishing the same prose again. Evidence gathering does not authorize production implementation or scope expansion.
