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

- [state-schema.md](references/state-schema.md) before creating or resuming a run. Its "Driving the run" block is the command index, and `ocs state ralplan <command> --help` gives one command's flags.
- [plan-gate.md](references/plan-gate.md) before setting a status. The artifact's own contract arrives with the `/plan` invocation; this covers only what the gate adds to it.
- [review-contract.md](references/review-contract.md) before assembling each official review package, and for what a deferral and a primed lane's package hold.
- [lanes.md](references/lanes.md) only when the invocation names a vendor for a lane or a Planner other than `kein-legacy:planner` — `--reviewer codex`, `--reviewer claude,codex`, `--planner codex`, `--planner lead`, `--lead` — or the run's state holds `planner`, since a resumed run keeps the mode it started with.

## Workflow

Each transition builds its own state; do not hand-author one unless no command names the shape you need.

Entry and resume:

1. Resolve the task, repository, and canonical plan path before dispatch. Default the plan to `<ocs state-dir plans>/<slug>.md`; follow the project's own convention instead when it already has one for plan artifacts.
2. On resume, run `reconcile`. Treat its `required_action` as the exact next action; never infer continuity from conversation alone.
3. For a new artifact, **run the `/plan` skill**, passing `--planner` through when the invocation carries it (`/plan` takes `--planner lead`, not `--lead`, and refuse `--lead` beside a `--planner` naming another value before `/plan` runs, since `start` never receives the other vendor). It owns first-draft production, from the canonical path through Planner's dispatch boundaries, and returns a valid `Draft`. Open the run with `start` only once it has. `start` reads both hashes and the `Status` from the plan, and takes `--primed`, `--max-rounds <n>` and `--planner lead` (or `--lead`) when the invocation named them. Revisions are this workflow's own and happen when a round blocks, not by running `/plan` again.

Each round, until the plan is approved or the run ends unapproved:

4. Validate the artifact. The lead may edit only the workflow-owned `Status` line. Set it to the bare `Status: In Review`, `open` the round, and assemble one separate package per lane from the review contract.
5. Dispatch a new Architect and a new Critic (Dispatch, below). They are blind to each other, previous rounds, claimed fixes, and expected outcomes, except that a primed lane's package carries the history Dispatch points to, and each files its own report. A lane's `BLOCK` blocks approval until the ground it named is answered.
6. If a blocking ground is standing, run `block` and ask Planner to revise the same artifact, handing it the paths of the round's reports, not their text, then run `revised`. Any review-content change invalidates every prior verdict, and the round advances only when a new official lane set is dispatched. Under `--max-rounds`, a ground still standing at the last allowed round ends the run instead: set `Status: Draft`, then `block`, which records the run blocked; report the standing findings and stop unapproved.
7. Otherwise approve; a round that returned findings can still be that round. Settle each finding first:
   - A `REVISE` finding needs no round. Carry it as it stands; or `approve`, have Planner correct it in the text with the `Status` line left alone, read the diff yourself, and run `fix --fixed <lane key>#<index>`, which cannot be taken back, so a diff you would not approve goes back to Planner first; or spend a round: `block` takes a round whose findings name no ground, then revise, `revised` and `open`, primed if the run is (at the last round `--max-rounds` allows, `block` records the run blocked instead, and continuing takes `open --max-rounds <higher>`).
   - A `BLOCK` reaches approval only with a deferral against the ground it named, passed to `approve --deferrals` by `<lane key>#<index>`; the review contract's Deferral says what it holds. A lead-authored run takes its approval and fix rules from lanes.md.
   - Set `Status: Approved — <who agreed, and when>` in one line just before `approve`, and not before a `block`: `approve` refuses while the line reads anything else, and `block` refuses an Approved plan, so when `approve` refuses on another ground and you take `block`, set the line back to `Status: In Review` first.
   - Run `approve`, then `close`. What the approval stands over and its deferrals live in state and the receipt, and bounded Evidence Gates in the plan body, not in the `Status` line.

After `close`, an edit to the approved plan that changes no decision, scope entry, task, acceptance criterion or evidence claim is recorded with `amend` (state-schema.md says what counts); anything else needs a new round on a new run. Do not open a run to re-review such an edit.

When the run ends approved, end the final response with the routes that carry the plan on: `/kein-legacy:execute <plan>` in this session, `/kein-legacy:toss <plan> -x` for a fresh session in a new worktree, and, when a toss started this run in a new worktree, `/kein-legacy:toss <absolute plan path> -x --in <this worktree>` from the session that tossed it, once that session has read the plan. Where one clearly fits, say which and why in one line. This suggests the next stage and does not start it: `/kein-legacy:toss` is typed by the user, and `/kein-legacy:guide skills` says what it does. A run that fsd or paralplan carries, or that a `toss-then:` line chains to execute, leaves its next stage to that flow and ends without these routes.

When the input document carries a `toss-then:` or `report-to:` line above its first `## ` heading, a session that tossed this run is waiting on it: read [tossed-run.md](../toss/references/tossed-run.md) before `close`, and before you stop the run blocked or on a question.

## Dispatch

Dispatch `kein-legacy:planner`, `kein-legacy:architect`, and `kein-legacy:critic` with the Agent tool, one new agent per call, supplying the complete package the review contract defines for it. Never continue an existing agent for an official round: a fresh agent is what keeps a reviewer blind to earlier history. A primed run (started with `--primed`, or turned on by `open --primed`) differs only in the package of the lane that filed findings in the previous round, which the review contract's Revision and closure says how to build. Planner's first dispatch is not one of these — the `/plan` skill owns the first draft and dispatches Planner itself.

An invocation may name another vendor for a review lane, or a Planner other than `kein-legacy:planner`; lanes.md covers both. Without such a flag every lane is native.

Put the blind lanes in one message so they run concurrently.

Each lane files its own report with the command its package spells out, and its final message is the one line that command prints, which carries counts and no claim; the report's path follows from the layout in state-schema.md, and you read the findings there when step 7 settles them. A refusal that says the plan moved since the lane read it means the lane read another text than the run holds, so you dispatch it again. `reopen-lane --lane <lane key>` moves a filed report aside for a rerun, and a codex lane's or a malformed response is filed by you through the same command. Hand Planner the paths of the reports it needs and put none in a reviewer's package: `hooks/lane-guard.py` stops a reviewer's read of one only as a speed bump.

## Evidence and Decisions

Resolve a load-bearing empirical fact before approval when its result could change scope, architecture, acceptance semantics, or safety. When every expected result already maps to an approved in-scope branch, keep it as a bounded Evidence Gate; an unexpected result is a stop boundary for replanning.

Ask the user immediately only when an answer is necessary for the next approval or materially changes a review. Record useful non-blocking questions in the plan and continue.

Without `--max-rounds`, around five unsuccessful official rounds is a diagnostic trigger, not a maximum, and it re-arms rather than being spent: a decision to continue covers the next five rounds, not the rest of the run. Reassess whether the problem needs user authority, missing evidence, a bounded conditional plan, or an explicit Draft handoff. Do not manufacture approval from repetition.

When the same defect class recurs against the same contract, revisit the contract or underlying design instead of polishing the same prose again. Evidence gathering does not authorize production implementation or scope expansion.
