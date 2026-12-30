---
name: verify
description: Creates a repository skill `verify-<app>` that says how to run the app, use it as a user would and keep evidence, or fixes one that is out of date. Use when the user asks to create or fix such a skill, or agrees to a suggestion to make one. Not for checking the current change.
argument-hint: "[app name]"
---

# Make a skill that checks the app

Create `.claude/skills/verify-<app>/`. Its reader is an agent in the middle of other work, seeing this app for the first time. It should save working out how to run the app every time, and stop agents calling work done without looking at the screen.

If one exists, don't create another. Run it as written and fix only what is wrong.

## 1. Find out

Use existing E2E tests or run scripts if there are any. These often go wrong:

- **Ready signal:** a health check can succeed before the app can serve requests. Judge by one real feature responding.
- **Isolation:** don't touch the app or data the user has running. Use another port and an empty data folder. If two copies can't run at once, write that, and have the reader stop checking and tell the user when it's already running, not shut it down.
- **Entrance:** a feature can behave differently through screen, API and command. Check through the one users really use, and write any differences.
- **What it leaves outside:** files in temporary or home folders, processes still running, open ports. Include them in the cleanup.
- **Login and seed data:** no secrets; write which environment variable they're read from.

If the app won't start, correct the run command and preparation, but not the app's code. If it still won't start, report what failed and stop.

## 2. Write

`SKILL.md` holds commands that run as written.

- **Start:** command, ready signal, time it takes
- **Use:** the tool, and for each feature what the user does and what should appear. Start with the three or four features checked most often
- **Evidence:** where to save screenshots or output. A folder git ignores, or a temporary folder if there is none
- **Clean up:** commands that stop only what it started
- **Pitfalls:** only ones that really happened

Long commands, or ones where order matters: put them in a script under `scripts/`. `description` says when to use it, e.g. "Use when a screen or API behaviour in this repository changed, before saying it's done."

If the feature list grows long, split it into `features/<feature>.md`. Mark features you haven't run.

## 3. Prove it

What you wrote is a draft until it has been run.

1. Give a new agent only the skill's path and one feature to check, and have it run to the end. An agent that doesn't know this conversation must manage it.
2. Fix where it got stuck or guessed, and run the fixed parts again.
3. Open the evidence files yourself and see that the claimed result is really there.
4. **Check that it catches a failure.** In a temporary copy, break the feature on purpose, run the same way and see it fail. If it passes, the check is wrong.
5. Check that no processes or temporary files remain and that the user's app and data are untouched.

Report features proven, features not yet run, and what can't be checked, with reasons.
