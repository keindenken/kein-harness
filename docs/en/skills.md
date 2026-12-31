# Skills

**English** | [한국어](../ko/skills.md)

Each skill covers a part of the work where a model working alone tends to go wrong. This page helps you choose one and shows how they fit together on a larger job.

Call a skill by name, such as `/kein:work`, or describe the situation and let Claude pick. Only `/kein:setup` has to be typed. No skill requires another to have run first, and you can skip or change a step at any time.

## Choose by situation

| Situation | Skill | What you have at the end |
| :--- | :--- | :--- |
| What to build is still vague | [`interview`](../../plugins/kein/skills/interview/SKILL.md) | A requirements document that keeps decisions apart from assumptions |
| It is clear, but too big to merge at once | [`plan`](../../plugins/kein/skills/plan/SKILL.md) | The decisions, and a few pieces that can each be merged alone |
| One change where a mistake would cost a lot | [`work`](../../plugins/kein/skills/work/SKILL.md) | A change ready to merge, checked and reviewed |
| Something is broken or fails now and then, and the cause is not visible | [`diagnose`](../../plugins/kein/skills/diagnose/SKILL.md) | A command that reproduces it, the confirmed cause, and the fix |
| Every check of the app starts with finding out how to run it | [`verify`](../../plugins/kein/skills/verify/SKILL.md) | A skill in your repository that runs and checks the app |
| Another session should take this | [`open`](../../plugins/kein/skills/open/SKILL.md) | A new session that has the task |
| `AGENTS.md` is too long, or is not followed | [`rules`](../../plugins/kein/skills/rules/SKILL.md) | Fewer rules, each kept for a stated reason |
| Set up, check or remove the optional parts | [`setup`](../../plugins/kein/skills/setup/SKILL.md) | The parts you chose |
| How does this plugin work? | [`guide`](../../plugins/kein/skills/guide/SKILL.md) | An answer about your own setup |

The links lead to the exact procedures. They are short and written for the agent, and they are the place to look when you want to know what a skill does step by step.

## When no skill is needed

Renaming a label, fixing a typo or answering a question needs none of these. `work` in particular spends time and money on a review, which a one-line edit seldom repays. If Claude opens it for something small, tell it to make the change directly.

## A larger job from start to finish

Suppose you want customers to be able to share a report with people outside the company.

**1. Interview.** You have a wish, not a specification.

```text
/kein:interview Customers should be able to share reports with outsiders
```

Claude asks about the last time someone needed this and follows up on your answers. It then walks through real use to find what is still undecided, such as what an expired link shows. You approve a document that lists decisions and assumptions separately, because an assumption that looks like a decision gets built without question.

**2. Plan.** The job is clear now, but it touches storage, permissions and two screens.

```text
/kein:plan .agents/kein/requirements/261231-share-reports.md
```

Claude settles the choices that are hard to undo and splits the job into pieces that each work from end to end. The first might be a link that opens one report and never expires. An agent that has not seen your conversation checks the plan against the code, and then you confirm it.

**3. Work, once per piece.**

```text
/kein:work .agents/kein/plans/261231-share-reports-open-link.md
```

If your repository uses issues, the first two skills can create them, and `work` takes an issue number.

Start wherever things are still open. If the requirements are already written, begin with `plan`; if the piece is already small, begin with `work`.

## What work does with a review

`work` hands the reviewer the goal, the done criteria and the change, but not the reasons behind the implementation. A reviewer who is told why the code looks the way it does tends to read it that way.

Findings are treated as claims to check. Each one ends as:

- **fixed**, with the affected checks run again
- **dismissed**, because it is not true or not worth fixing, with the reason
- **deferred**, because it is true but belongs to another change

A review cannot start while a check is failing. A failure that has nothing to do with the change can be set aside with a reason, which stays in the record. Starting `work` does not give Claude permission to push or merge; that follows your repository's rules.

## Models

The agents that review a change for `work` and a plan for `plan` run on Opus at medium effort. The agent that implements a part in parallel runs on Sonnet at high effort. The skills themselves use the model of your session. A session started with `kein open` uses its role's model, or Claude Code's default.
