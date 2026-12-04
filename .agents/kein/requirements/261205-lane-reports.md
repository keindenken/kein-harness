# Review lanes file their own reports; the lead reads a line per lane, and several ralplan runs can share one lead

Status: Draft
Date: 2026-12-05

## Context

A review lane's whole response comes back to the lead as its final message, and the lead then transcribes it into the file a state command takes: `ocs state ralplan block --findings` and `approve --findings` for ralplan, `ocs state execute review --lanes` for execute. Measured over local session transcripts since 2026-11-01 (characters of the message the lead received):

| Role | Reports | Median | p90 |
| --- | --- | --- | --- |
| architect | 211 | 11,176 | 15,150 |
| critic | 252 | 10,290 | 14,330 |
| code-reviewer | 781 | 9,839 | 12,956 |
| verifier | 317 | 6,997 | 11,678 |
| planner | 193 | 6,690 | 9,128 |

One ralplan round with an Architect and a Critic puts about 21 K characters into the lead, and a plan takes two or three rounds. The lead pays for each report twice: once reading it, once writing its findings back out as JSON.

The owner wants to run several ralplan runs from one lead (the checkout the owner talks in), and toss each approved plan to its own worktree with `/kein:toss --execute`. The ralplan state already allows it: each run has its own directory and state path, nothing binds a ralplan run to a worktree, and no hook continues a ralplan run. What stops it from scaling is the lead's context, which the table above fills.

## Owner rulings so far

- **D1. No supervising sub-lead.** A subagent that runs a whole ralplan on the lead's behalf would not know the owner's conversation, and `--planner lead` exists so that the lead that holds the interview writes the plan. The lead stays the one judge of every run; the cost is cut by the shape of what reaches it, not by adding a layer.
- **D2. A reviewer may write, through one exit.** A Claude reviewer's read-only rule is already prose-enforced only: `dev/libexec/render-agents` removes Write, Edit and NotebookEdit and leaves Bash, so a lane can write a file today. The lane does not get a free write; it gets one command that writes its report to the right place in the right shape.
- **D3. Blindness between concurrent lanes is held by a subagent-scoped hook,** the way `plugin/hooks/git-guard.py` scopes its refusal to tool events that carry `agent_id`. A reviewer lane is refused a read of another lane's report; the lead and the Planner are not.
- **D4. Results are merged into `dev` as they arrive.** Merging is the bottleneck whatever else is done, so the plan does not try to remove it.
- **D5. Nested spawning works.** The owner observed a Planner subagent launch two `kein:explore` lanes (and `260808-subagent-capabilities-without-agent-teams` recorded the same). Nothing here relies on it beyond what the roles already do.

## Desired outcome

- A review lane ends by filing its report through one command. The command validates the report, writes it under the run directory at a path derived from the run, round and role, and prints one summary line. The lane's final message is that line.
- The lead decides from the summary lines. It opens a full report only when its summary shows a blocking finding, or when it has another reason it can name.
- The lead no longer transcribes findings: the state commands that take findings or lanes read the filed reports.
- A reviewer lane cannot read another lane's report of the same run through Read, Grep or Glob, and is refused on a Bash command that names one.
- After that, one lead can keep several ralplan runs in flight, see them on one board, put their owner questions to the owner together, and toss each approved plan.

## Requirements

### R1. The filing command

- R1.1 One command per workflow, under the existing state scripts (for example `ocs state ralplan file-report <state> --role <role>` and `ocs state execute file-report <state> <task-id> --role <role>`), reads the lane's report as JSON on stdin or from `--file`. Name and grammar are the plan's call, and so is whether the two share one implementation.
- R1.2 The report shape is the one the consuming command already takes: for execute, one `review --lanes` entry (`{role, verdict, fresh, independent, findings}`, findings as in `state-schema.md`); for ralplan, the lane's verdict and its findings as `block --findings` and `approve --findings` take them. No new finding shape.
- R1.3 It validates at write time with the same validators the consuming command runs, and refuses a malformed report with the message that command would have given. The lane fixes it there, not the lead later.
- R1.4 It writes to a path it derives: run directory, round, role. A lane never names the path. A second filing for the same run, round and role is refused unless the lead opened a re-run for that role.
- R1.5 It prints one line: role, verdict, and per severity the count of findings and how many block. Nothing else on stdout.
- R1.6 It refuses when the state is terminal, the round is not open, or the role is not a lane of that round.

### R2. The lead reads summaries and consumes filed reports

- R2.1 `block`, `approve` and `fix` (ralplan) and `review` (execute) take the filed reports of the round in place of a lead-written file. The lead-written file stays accepted, for a lane that could not file (R4) and for runs already in flight.
- R2.2 The ralplan and execute skills tell the lead to read the summary lines, open a full report when its line shows a blocking finding, and hand the Planner or executor the report's path rather than its text. Whether "open every blocking report" is a rule, and its wording, goes through `/kein:deliberate`.
- R2.3 The lane role prompts (`agents/<role>.md`, rendered) say how to file and that the final message is the summary line. Roles that file: architect, critic, code-reviewer, verifier, and any role a review package names.

### R3. Blindness hook

- R3.1 A PreToolUse hook, scoped like `git-guard.py` to tool events with `agent_id`, refuses a reviewer-role subagent's Read, Grep or Glob whose path is under a run's filed-reports directory, and its Bash call when the command text names that directory.
- R3.2 The lead (no `agent_id`) and the Planner and executor roles are not refused: they consume the reports.
- R3.3 The hook is a speed bump, as `waiver-lock.py` says of itself, and the skill text says so; it does not claim to stop a determined lane.
- R3.4 A check feeds the hook synthetic payloads in the style of `dev/libexec/check-waiver-lock`: refused for each reviewer role on each tool, allowed for the lead, the Planner and the executor, and allowed for a reviewer reading anything else under the run.

### R4. Codex lanes

- R4.1 A lane run through `ocs ask` cannot write (read-only sandbox). `ocs ask` already keeps the response at `<run dir>/response.txt`. The lead files it with the same command (R1), which validates it the same way; or `ocs ask` files it itself when given the state and role. The plan picks one.
- R4.2 A Codex lane can read another lane's filed report: the sandbox does not deny reads, and the hook does not reach it. The plan states this limit, and the skill text says so.

### R5. Several ralplan runs from one lead (after R1 to R4)

- R5.1 A trigger to start and manage several ralplan runs together: a skill or a flag, the plan's call. The owner leans towards a separate skill, since `ralplan/SKILL.md` loads on every single run and fan-out spans ralplan, toss and merge.
- R5.2 A board: one file listing each run's plan path, state path, phase, round, open owner questions, and toss handle once tossed. The lead reads the board rather than each state, and resumes from it after compaction.
- R5.3 Owner questions from several runs go to the owner together, and each answer goes back to the run (and its Planner, by name) it belongs to.
- R5.4 Before an approved plan is tossed: its ralplan run must be `completed` (approved), and its task scopes are compared with the scopes of plans still executing. An overlap is put to the owner, not resolved by the harness; what to do with one is the owner's call each time.
- R5.5 `toss --execute` itself refuses a plan whose ralplan run exists and is not approved. This holds with or without the R5.1 trigger.

## Non-goals

- Changing what a lane judges or the verdict rules. This is about where a report goes and who reads it.
- A sub-lead per ralplan run (D1).
- Removing the merge bottleneck (D4).
- Pathless ralplan commands. When they come, they cannot resolve "the one live run in the worktree" the way `execute-default-run-path.md` does for execute, because several live ralplan runs in one checkout is the intended use here.

## Constraints

- Python 3.9, standard library, as the state scripts already are.
- `agents/<role>.md` is the source; render with `dev/kein-dev render-agents` and check with `check-agents`.
- `.agents/kein/plans/execute-default-run-path.md` and `.agents/kein/plans/state-output-economy.md` change `plugin/skills/execute/scripts/state.py` first; this work lands after them and uses their output conventions (one short line on success, refusals once each with a next step).
- Docs in `docs/en` and `docs/ko` that describe the review flow move in the same commit.

## Open questions

- Whether the summary line should carry each blocking finding's one-line claim, so the lead can route without opening the file at all. Longer line, fewer reads.
- Whether `verifier` files through the same command, since its output is a completion judgement, not a lanes entry.
- Where filed reports go relative to the existing `round-N-plan.md` and `round-N-findings.json` that ralplan `block` writes, and whether `round-N-findings.json` becomes redundant.
