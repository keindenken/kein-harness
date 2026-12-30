---
name: diagnose
description: Use when the cause of a breakage, an intermittent failure or a slowdown isn't visible from the error message or the change just made. Start before naming a cause or fixing anything. Also for a problem that came back after a fix. Not for a failure whose cause is already clear.
argument-hint: "[symptom]"
---

# Find the cause

Before guessing causes, build **one command that fails only when this bug is present**. With it, the rest is checking; without it, a plausible cause can't be told from the real one.

Production is down: first propose a way to limit the damage, such as a rollback. That isn't finding the cause; report it separately.

## 1. Build the failing command

Make a command that checks the symptom exactly as the user described it, and see it really fail. Use whatever is quickest: a test, a replayed request, a browser script, a throwaway program. "Runs without errors" is not a check.

- **Fails sometimes:** raise the reproduction rate with repetition, parallel runs, fixed time and order, and write the rate as a number. At rate p, count it fixed after about 3/p passes in a row. If the behaviour varies per process, use a new process each run.
- **Got slower:** measure first; set the time that counts as passing and the measurement error.
- **Can't build one:** write what you tried, and ask the user for an environment that reproduces it or for records. If logs or a dump alone prove the cause, go on with that and say you didn't reproduce it.

Then remove inputs, settings and steps one at a time, down to the smallest case that still fails.

## 2. Confirm the cause

List several possible causes, each with "if this is it, changing X does Y". If the first one is confirmed as predicted, the others needn't be checked.

Give debugging logs a unique mark used only this time; when done, search for it and delete them all. Mask secrets in any output you show.

**Cause confirmed: look for other places it reaches.** Uses of the same function, contract or value, and copied code. A place you have seen fail is the same bug even if the user didn't mention it. Note separately places that only look alike and weren't seen to fail.

Asked only for the cause: stop here and report.

## 3. Fix

Already inside `kein:work`: fix it there. Otherwise start `kein:work` first only if the fix is costly to get wrong or changes several places. Either way:

- **Decide what to do about other places with the same cause.** A plain bug: fix them together. Reporting instead of fixing may be better when a fix would change results users know and rely on, when results already sent out need correcting, or when another piece of work owns that path. Report it either way.
- **Before editing the source**, write a regression test and see it fail. It must exercise the call path where the bug really happens. No such place: don't force a test; report that.
- Already fixed it: check out the old code in a temporary folder or separate worktree, add the new test, see it fail. Avoid `git stash`; worktrees of one repository share it.
- After the fix, check again in the original situation, before you narrowed it down.

If `kein` is recording the work, run **the same command** with `kein check` before and after the fix. A different command leaves the earlier failure open, and the review can't start.

## Report

The command that shows the symptom and its result; the cause and how you confirmed it; what you fixed, including other places with the same cause; whether the regression test failed before the fix.
