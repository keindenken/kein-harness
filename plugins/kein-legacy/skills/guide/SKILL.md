---
name: guide
description: Use when a question is about using the kein harness itself, such as its `ocs` commands, its skills including the ones only the user can start (`/kein-legacy:toss`, `/kein-legacy:fsd`, `/kein-legacy:review` and the rest the model cannot invoke), handing work to another vendor's CLI with `ocs ask` or `ocs team`, choosing a worker's model or reasoning effort, where the lead's and the worker's standing prompts and rules live, or queueing heavy test runs with `ocs lock`.
argument-hint: "[dispatch | model | prompts | lock | skills | <skill name>]"
---

# Guide

This skill answers questions about the harness from its references. Read the one the question needs and no other.

`ocs help` lists the commands a session can run, and `ocs <command> --help` gives one command's flags.

| Argument | Read | Answers |
| :--- | :--- | :--- |
| `dispatch` | [references/dispatch.md](references/dispatch.md) | Which of `ocs ask` and `ocs team` to use, the flags that matter, what to watch for, and how a worker's model is chosen from its role's tier |
| `model` | [references/dispatch.md](references/dispatch.md), then [references/models.md](references/models.md) | The tier of each model and the effort it runs at, then the evidence for choosing a model by hand instead of taking the tier |
| `prompts` | [references/role-prompts.md](references/role-prompts.md) | Where the lead's and the worker's standing prompts come from, where a user-wide or project rule for a role belongs, and which prompt is in effect |
| `lock` | [references/lock.md](references/lock.md) | When to wrap a command in `ocs lock`, why it goes outermost, how its timeout and background rule works, how to read `ocs lock status`, and what to do when the queue looks stuck |
| `skills`, or the name of a skill only the user can start | [references/user-skills.md](references/user-skills.md) | What each skill does that only the user can start, when to reach for it, its arguments and what it needs |

A skill name that file has no entry for belongs to a skill you can start, and its own SKILL.md answers the question.

A skill marked `disable-model-invocation` is hidden from you, description included, and the Skill tool does not start it. When the user mentions one, answer from `references/user-skills.md` and tell them to type it themselves. Do not run its work in its place, and do not suggest it as something you can start.
