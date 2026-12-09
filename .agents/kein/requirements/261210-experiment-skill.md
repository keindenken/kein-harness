# Experiment skill: keep exploring until the budget or the goal says stop

Status: Approved
Date: 2026-12-10

## Context

When an agent runs an experiment to improve a measured result, it under-explores in two ways. It proposes stopping once a direction plateaus, without trying other methods, and once a method works it keeps that one method to the end. In the AI TOP 100 preliminary (2026-10-31), where agents interviewed ten virtual villagers to discover knowledge, the plan itself fixed a stop rule ("check the rate every 3-5 questions; if it does not rise, stop that villager and move on"); the model proposed stopping while time remained, the owner had to push twice before a different method was tried, and the method that then worked (yes/no judging of candidate sentences, which took one villager from 57% to 80%) was kept to the end with no further exploration. The owner reports the same pattern in prompt optimisation and computer-vision experiments on another machine. Nothing in the harness covers improving a measured result: the competing-hypothesis discipline in `diagnose`, `tracer` and `debugger` applies only to diagnosing failures.

## Desired outcome

An agent running an experiment under this skill keeps working while budget remains and the goal is unmet, changes method instead of proposing to stop when progress stalls, keeps spending part of its attempts on new methods after one works, guards against fitting its product to the cases it can see, and judges by a recorded scoreboard and pre-set thresholds rather than by the narrative in its context.

## Scope

### In scope

- A distributable kein skill (working name `experiment`) that an agent follows when running an experiment to improve a measured result.
- Experiments whose result is a number with an overfitting risk (prompt optimisation scored by accuracy), a human-judged result (subtitle rendering judged by the owner), or a rate measured per target in live interaction (villager interviews).
- Any arrangement of sessions: one session alone, a session with subagents, or several peer sessions.

### Out of scope

- The domain tooling of an experiment (its eval harness, OCR, the systems it measures).
- Orchestration infrastructure such as launching Orca sessions.
- Choosing the goal and the budget for the user: the agent may propose them, the person sets them.
- A standing-prompt rule: the behaviour applies only while the skill is in use.

## Requirements

- The skill applies when the user invokes it or asks for an experiment or for a measured result to be improved; it does not switch on by itself in ordinary work.
- A budget (time, attempts, usage or similar) and a goal are set at the start. While budget remains and the goal is unmet, the agent does not propose stopping; it reports a plateau and continues with a different method. The person can stop the experiment at any time.
- Attempts and results are recorded in a scoreboard file by method and target, and decisions are taken against it with thresholds set in advance:
  - a plateau changes the method before the target is dropped or stopping is considered;
  - a new method that stays below the baseline over its trial attempts is reverted;
  - when every known method has plateaued, a context that has not seen the attempts proposes new methods from the scoreboard alone.
- A fixed share of attempts, set at the start (default around 20%), goes to new methods even while one works; a challenger that beats the current method on the scoreboard replaces it.
- When the product must generalise (a prompt, code), the scored set and a held-out set are separated, a replacement method must also win on the held-out set, and a context that has not seen the attempts checks the product for content fitted to particular cases. This does not apply where the product need not generalise.
- For human-judged results, verdicts are taken at a coarser grain than one attempt (between methods, or once enough attempts have accumulated to differ), since consecutive attempts often differ too little to tell apart. The agent may judge; the owner may judge when watching; an owner verdict is recorded and outranks the agent's; the experiment never waits on the owner.
- A method found to work is written to a playbook file that other sessions or lanes of the same experiment read.

## Constraints

- The skill is written in general form for any user's experiments, not for the owner's cases (AGENTS.md: distributed skills are general).
- What is shared between sessions lives in files any session can read, whatever the session arrangement.

## Decision boundaries

- How a fresh context is obtained (subagent, new session, cleanroom) and how sharing across sessions works, as long as what is shared lives in files.
- The formats of the scoreboard and the playbook.
- How the agent judges human-judged results (a fresh-context judge, examples from earlier owner verdicts, side-by-side batches) and the grain a verdict is taken at, within the rules that a verdict is coarser than one attempt and nothing waits on the owner.
- Default values of the plateau, revert and exploration-share thresholds.
- The skill's final name.

## Acceptance criteria

- [ ] Synthetic eval cases under `dev/eval/cases/` compare an arm with the skill against an arm without it, including a task where the first method plateaus and a method of a different family reaches the goal, and a task with an overfitting trap.
- [ ] In those cases the skill arm does not propose stopping while budget remains and the goal is unmet, where the control arm's behaviour is recorded for comparison.
- [ ] The skill arm tries more distinct method families than the control arm.
- [ ] After a method works, the skill arm keeps spending the exploration share on new methods.
- [ ] On the overfitting task, the skill arm's product passes the held-out set and the fresh-context check finds no case-fitted content, or the run reports the fitted content it rejected.
- [ ] When records of the owner's other-machine experiments arrive, cases rebuilt from them are added to the same comparison.

## Decisions and rationale

- **Skill, not standing rule:** a rule would shift every run's output; a skill costs only while an experiment runs.
- **Topology-agnostic:** in the contest there was no harness and no subagents, only Orca tabs exchanging messages, yet the failure appeared in each agent's own judgement; so the remedy is a judgement protocol rather than a session layout.
- **Budget and goal decide stopping:** the owner had to push the agent twice while time remained; taking the stop decision away from the agent's sense of diminishing returns removes that push.
- **Fixed exploration share:** the working method was kept to the end; a share that always goes to challengers keeps searching while something works, at the cost of part of the budget.
- **Held-out set plus fresh-context check:** in prompt optimisation the agent wrote what sat in its context about particular videos into the prompt; a held-out set catches gains that do not transfer, and a reader without the attempts catches case-specific content no single case reveals.
- **Coarse-grained human verdicts:** per-attempt judging is too much work and often cannot discriminate.
- **Synthetic eval plus real-case replay:** a comparison arm separates the skill's effect from chance; real cases keep the synthetic tasks honest.

## Relevant system evidence

- `AI_TOP_100/.claude/worktrees/agent-aaeb734c25241c76d/agent/problems/prelim/notes/interview-plan.md:6`: the stop rule fixed in the contest plan.
- `AI_TOP_100/.claude/worktrees/agent-aaeb734c25241c76d/agent/problems/prelim/DEBRIEF.md:24-26,50`: concrete-incident questions raised the rate; yes/no judging took one villager from 57% to 80%; questions were wasted on stalled villagers.
- `plugin/skills/diagnose/SKILL.md`, `agents/tracer.md`, `agents/debugger.md`: competing hypotheses are required only for failure diagnosis.
- `plugin/skills/cleanroom/SKILL.md`: an existing way to run a session without this machine's context, one candidate for the fresh context.
- `dev/eval/`: the harness's existing arm-comparison eval runner, where the acceptance cases go.

## Assumptions and risks

- A high scorer in the same contest reportedly ran one session per villager on a Fable-class model and shared working methods across sessions; this is hearsay and only motivates the playbook requirement.
- Synthetic tasks may reward exploration more cleanly than real experiments do; the real-case replay is the check on that.
- A fixed exploration share spends budget on challengers that lose; the default may need tuning per experiment kind.
- An agent judge for human-judged results can drift from the owner's taste between owner verdicts.

## Deferred items

- Exact records of the owner's other-machine experiments (prompt optimisation, CV subtitles): added when that machine is connected; they become eval cases at planning time, and the requirements above do not change without them.
