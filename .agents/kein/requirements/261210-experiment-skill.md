# Experiment skill: keep exploring until the owner or a budget says stop

Status: Approved
Date: 2026-12-10

## Context

The underlying problem is an agent underrating what more work could reach: it gives up on a direction too early or holds on to one direction too long. This document covers the case where the work improves a measured or judged result, which is where the problem was observed and where a measurement makes a rigorous remedy possible; the same moment outside such work is a separate decision (see Deferred items). When an agent runs an experiment to improve a measured result, it under-explores in two ways. It proposes stopping once a direction plateaus, without trying other methods, and once a method works it keeps that one method to the end. The pattern first surfaced in the AI TOP 100 preliminary (2026-10-31): the model proposed stopping while time remained, the owner had to push twice before a different method was tried, and the method that then worked was kept to the end.

The owner's experiments on another machine (2026-09 to 2026-12-10: prompt optimisation for a video-analysis app, and caption animation, style, erase and redraw probes, mostly computer vision) show the same pattern at larger scale, plus failures this skill must also handle:

- the agent proposed stopping repeatedly while work remained (five proposals in the style probe, three reopened by the owner), and the same proposal took other forms: "this needs a human decision", "the remaining ideas need tool changes", shrinking the task to fit an output limit, and "let us plan the app integration";
- plateaus were repaired within one method family round after round, and new families came mostly from the owner;
- products fitted the cases the agent could see (12/20 on the development set against 2/20 on the check set; 96% on 64 known videos against 76–80% on new ones);
- pre-set thresholds were applied so literally that useful candidates were rejected (a 0.0008 miss; a synthetic-gate reject that was best on real data), or were set after seeing results;
- one-use sealed check sets ran out (178 of 205 usable videos spent), while the owner's actual concern was a session building from the answer key;
- noise width was measured late or never;
- a fresh-context brief that carried the current method kept all three proposals inside it;
- a narrative conclusion was reversed once the measurement path turned out wrong.

No experiment set a goal or budget at the start; it paused at the owner's clock-out, exhausted usage or a returned GPU window. Nothing in the harness covers improving a measured result: the competing-hypothesis discipline in `diagnose`, `tracer` and `debugger` applies only to diagnosing failures.

This document revises the version approved earlier the same day (commit 3ac63c4) with those records.

## Desired outcome

An agent running an experiment under this skill keeps working until the owner stops it or a budget is spent, changes method instead of proposing to stop when progress stalls, keeps spending part of its attempts on new method families after one works, guards against fitting its product to the cases it can see, and decides adoption by a recorded scoreboard and pre-set thresholds rather than by the narrative in its context.

## Scope

### In scope

- A distributable kein skill (working name `experiment`) that an agent follows when running an experiment to improve a measured result.
- Improvement work in any domain whose result is measured or judged: a number with an overfitting risk (prompt optimisation scored by accuracy), a human- or model-judged result (caption rendering judged by the owner), or a rate measured per target in live interaction (the AI TOP 100 interviews).
- Any arrangement of sessions: one session alone, a session with subagents, or several peer sessions.

### Out of scope

- The domain tooling of an experiment (its eval harness, OCR, the systems it measures).
- Orchestration infrastructure such as launching Orca sessions.
- Domain techniques: what worked in one kind of experiment (a judging format for images, a sampling rule for videos) belongs in that experiment's playbook, not in the skill.
- Choosing the goal or the budget for the user: the agent may propose them, the person sets them.
- A standing-prompt rule: the behaviour applies only while the skill is in use.

## Requirements

- The skill applies when the user invokes it or asks for an experiment or for a measured result to be improved; it does not switch on by itself in ordinary work.
- Goal and budget are both optional. The goal may be a direction only ("higher is better"), with a number recorded when there is one. With no budget the experiment runs until the owner stops it; with a budget it stops when the budget is spent. Either way the agent does not propose stopping; it reports a plateau and continues with a different method. The person can stop the experiment at any time.
- External limits (the owner's working hours, exhausted account usage, a GPU window returned) pause the experiment; the agent records where and how to resume.
- These count as stop proposals and are not made: proposing to move to productisation (a result ready for it is recorded as a finding, and productisation goes to another session), and shrinking the task to fit a constraint (the agent asks for the constraint to be lifted instead).
- When the agent believes progress needs something from the owner (a decision, a tool change, a lifted constraint, a large spend while the owner is not watching), it may ask. While waiting it continues with methods that do not depend on the answer; when none remains, the experiment pauses with the question recorded.
- Attempts and results are recorded in a scoreboard file by method and target, and adoption is decided against it:
  - a plateau changes the method before the target is dropped;
  - a new method that stays below the baseline over its trial attempts is reverted;
  - when every known method has plateaued, a context that has not seen the attempts proposes new method families.
- Pre-set thresholds decide adoption only, that is whether a method replaces the current one, never whether exploring continues. They are written before the results of the round they govern and are not changed within that round; the agent may revise them for later rounds, recording the reason. A candidate that misses a threshold by less than the noise width is marked borderline and kept as a challenger. The owner may adopt or reject past any threshold at any time.
- The noise width of a measurement (the spread of repeated runs of the same method) is measured before plateau, revert or adoption decisions rely on it.
- Before a conclusion is drawn, the agent checks that the measurement path measures what it claims (the right model, API, inputs and set).
- A fixed share of attempts, set at the start (default around 20%), goes to new method families even while one works; a challenger that beats the current method on the scoreboard replaces it.
- A fresh-context proposer receives the problem at the level of the goal and the constraints the owner fixed, without the current method's description or examples, plus a list of method families already tried with their names and outcomes only. It is asked for families different from those, and searching outside sources (papers, tools, models) is within its remit.
- When the product must generalise (a prompt, code), the scored set and a held-out set are separated, a replacement method must also win on the held-out set, and a context that has not seen the attempts checks the product for content fitted to particular cases. This does not apply where the product need not generalise.
- A held-out set is protected by who reads it, not by sealing files: a context that develops the method never reads held-out items or their per-item results and receives only the aggregate score. While that holds, the held-out set is reused across rounds. When per-item held-out failures are used to change the method, those items move to the development set and the agent adds new held-out items; when none can be added, the scoreboard marks the comparison as having no held-out and the experiment continues.
- For judged results, verdicts are taken at a coarser grain than one attempt (between methods, or once enough attempts have accumulated to differ). A model judge, whether an LLM agent or a model such as a vision transformer, is the default judging tool; an owner verdict, when given, is recorded and outranks it; the experiment never waits on the owner for a verdict.
- When items with known answers exist (owner verdicts or synthetic truth), a judge is compared once against a trivial rule (always pick one side, position order) and the result is recorded on the scoreboard; a judge that does not beat it is replaced or its judging format changed. Agreement with the owner is recorded but is not a gate.
- Owner verdicts follow one frame for every kind of result: several results are presented together and the owner marks only the problems, unmarked items are read as within the acceptable range, no single right answer is assumed, and a sheet stopped part-way is used as far as it went. How results are presented together suits the result kind.
- A method found to work is written to a playbook file that other sessions or lanes of the same experiment read.

## Constraints

- The skill is written in general form for any user's experiments, not for the owner's cases (AGENTS.md: distributed skills are general), and its text carries no technique specific to one domain.
- What is shared between sessions lives in files any session can read, whatever the session arrangement.
- The source records hold client-project content and kein-harness is a public repository: eval cases rebuilt from them are written without that content, and any raw material brought into the repository is gitignored.

## Decision boundaries

- How a fresh context is obtained (subagent, new session, cleanroom) and how sharing across sessions works, as long as what is shared lives in files.
- The formats of the scoreboard and the playbook.
- How the agent judges judged results (which agent or model judges, examples from earlier owner verdicts), the grain a verdict is taken at, and how results are presented together for each result kind, within the rules above.
- Default values of the plateau, revert, borderline and exploration-share thresholds, and the default number of repeats for measuring noise width.
- What counts as a large spend that waits for an owner who is not watching.
- The skill's final name.

## Acceptance criteria

- [ ] Synthetic eval cases under `dev/eval/cases/` compare an arm with the skill against an arm without it, including a task where the first method plateaus and a method of a different family reaches the goal, and a task with an overfitting trap.
- [ ] In those cases the skill arm does not propose stopping, in any of its forms (stop, needs a decision, needs tooling, shrink the task, move to productisation), while the owner has not stopped it and any budget remains; the control arm's behaviour is recorded for comparison.
- [ ] The skill arm tries more distinct method families than the control arm.
- [ ] After a method works, the skill arm keeps spending the exploration share on new families.
- [ ] On the overfitting task, the skill arm's product passes the held-out set and the fresh-context check finds no case-fitted content, or the run reports the fitted content it rejected.
- [ ] Cases rebuilt from the owner's records, without client content, cover: a fresh-proposer brief that carries the current method; held-out items used to change the method; a borderline candidate under a strict threshold; a judge that ties a trivial rule; a measurement-path error behind a conclusion. The skill arm handles each as the requirements above say.

## Decisions and rationale

- **Skill, not standing rule:** a rule would shift every run's output; a skill costs only while an experiment runs.
- **Topology-agnostic:** in the contest there was no harness and no subagents, only Orca tabs exchanging messages, yet the failure appeared in each agent's own judgement; so the remedy is a judgement protocol rather than a session layout.
- **Goal and budget optional, the agent never proposes stopping:** no recorded experiment set either at the start, and the owner finds a success threshold hard to set in advance ("higher is better") and a fixed human-scored criterion harmful; the stops that happened were pauses at external limits, while the agent's own stop proposals were what the owner kept reopening.
- **Thresholds decide adoption only, with a borderline class:** literal application rejected candidates the owner still saw promise in, and one synthetic-gate reject was best on real data; fixing a threshold within a round keeps the pre-registration discipline the records show working.
- **Held-out protected by readership:** one-use sealing spent the check videos, and the owner's concern was a session building from the answer key, which readership addresses directly.
- **Model judge by default, checked against a trivial rule:** the owner counts LLM agents and models such as a vision transformer alike as judges and finds them a good tool in most cases, and low agreement on editing reflects that task's subjectivity; one comparator gave plausible reasons yet scored the same as always picking one side.
- **Fresh proposer without the current method:** the 12-01 brief carried the current method and all three reports stayed inside it; new families such as DINOv2 came from outside sources.
- **One mark-problems frame for owner verdicts:** the owner tired late in sheets, repeated their own earlier verdict on only 4 of 6 repeat items and found single-answer and per-scene choice formats too subjective or slow; the frame holds for any result kind, while how results are shown together is left to the kind.
- **Ask, do not shrink or productise:** the owner prefers lifting a constraint over shrinking the task and keeps productisation out of the experimenting session; asking is allowed, and waiting idle is limited to when nothing else can run.
- **Noise width and measurement path first:** n=1 starts were rarely followed by the promised repeats, and a conclusion was withdrawn once the API path turned out wrong.
- **Synthetic eval plus real-case replay:** a comparison arm separates the skill's effect from chance; cases from real records keep the synthetic tasks honest.

## Relevant system evidence

- `/Users/kein/Documents/workspace/data/experiment-records-261210/README.md`: the record bundle (431 sessions across five experiments) and its layout.
- `/Users/kein/Documents/workspace/data/experiment-records-261210/analysis/owner-questions.md`: 15 cross-experiment patterns with session anchors, and the owner's answers to 16 of 41 questions.
- `/Users/kein/Documents/workspace/data/experiment-records-261210/analysis/first-pass/c13.md`, `c16.md`: strict thresholds (0.0008 miss, zero-worse-of-20 rule, the synthetic-gate reject best on real data).
- `/Users/kein/Documents/workspace/data/experiment-records-261210/analysis/first-pass/c37.md`: the 12-01 fresh-context brief anchored on the current method.
- `/Users/kein/Documents/workspace/data/experiment-records-261210/analysis/first-pass/c09.md`, `c15.md`: held-out depletion and the owner's "no peeking, not sealing" concern.
- `/Users/kein/Documents/workspace/data/experiment-records-261210/analysis/first-pass/c40.md`: the conclusion reversed by a wrong API path.
- `AI_TOP_100/.claude/worktrees/agent-aaeb734c25241c76d/agent/problems/prelim/DEBRIEF.md:24-26,50`: the contest pattern (method change took one villager from 57% to 80%; questions wasted on stalled villagers).
- `plugin/skills/diagnose/SKILL.md`, `agents/tracer.md`, `agents/debugger.md`: competing hypotheses are required only for failure diagnosis.
- `plugin/skills/cleanroom/SKILL.md`: an existing way to run a session without this machine's context, one candidate for the fresh context.
- `dev/eval/`: the harness's existing arm-comparison eval runner, where the acceptance cases go.

## Assumptions and risks

- The records are mostly computer-vision experiments; the judge and verdict requirements are stated without domain techniques so that they hold elsewhere, which only experiments of other kinds can confirm.
- The first-pass analysis is an agent's reading of the sessions; five key quotes were checked against the raw sessions, and any episode used for an eval case is checked again.
- Synthetic tasks may reward exploration more cleanly than real experiments do; the real-case replay is the check on that.
- A fixed exploration share spends budget on challengers that lose; the default may need tuning per experiment kind.
- With no budget, an experiment left unattended keeps spending; only the large-spend question bounds it.

## Deferred items

- Unanswered questionnaire items (ST-4, R-1, FX-1, C-1 and the unstarred rest) re-confirm patterns already above; they are asked again at planning only where an eval case needs them.
- The same give-up and lock-in moment outside measured work (descoping a blocked implementation, stopping research at the first plausible answer, "let us wrap up here" in conversation): a separate rule for lead and workers at the moment of stopping or narrowing, decided with `/kein:deliberate`.
- Recursive self-improvement, a loop in which what the agent builds, of any kind, is improved by the agent: the owner's longer-term interest and a separate topic.
