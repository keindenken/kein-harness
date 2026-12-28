# Queueing heavy runs with `ocs lock`

`ocs lock -- <command>` runs a command when this machine's queue of heavy runs gives it a turn, so that worktrees and sessions on one machine do not run their full test suites at the same moment. `ocs lock --help` has the usage. It is a courtesy and never a gate: when its queue directory cannot be written it says so on stderr and runs the command.

## When to wrap a command

Wrap what takes minutes and many cores, such as the full test suite or end-to-end runs. Run lint, type checks and anything that ends in seconds directly, since they would only stand in line behind a heavy run. A command that finishes in seconds the first time still takes its turn once; the queue lets a command through at once only after its history shows a clean short run.

A command that must read the terminal runs unwrapped: when stdin is a terminal the wrapped command gets `/dev/null`, and there is no option to change that.

If the user's rule for wrapping is missing, say where it belongs: a rule about this machine goes in the user-wide layer (see `references/role-prompts.md`), not in a project's code.

## Put it outermost

`ocs lock` guarantees no deadlock only while it is the outermost lock. If the project has a wrapper of its own for the same resource, run `ocs lock -- <that wrapper> -- <command>`, never the reverse. In the reverse order a run can hold the project's lock while it waits in the queue, and every holder in the queue waits for that lock; nothing detects it, and it is not supported.

## Timeouts and background runs

A tool's call timeout counts the time spent waiting in the queue as well as the run. The Bash tool's foreground timeout is capped at 10 minutes (600000 ms), so run `ocs lock` in the foreground, with a timeout that covers the expected wait plus the run, only when both fit under that cap. Otherwise run it with `run_in_background` and wait for its completion in the same turn, with the completion notification or a Monitor until-loop. A subagent must not end its turn while the run is pending: a backgrounded call returns at once, and a subagent that then ends its turn hands back nothing.

Measured in a main session on Claude Code 2.1.353, with an explicit 5000 ms timeout: the Bash tool moved the call to the background and the wrapper kept going, holding or waiting, with no signal delivered to it or to its command. A subagent's call that passes the 120 second default was not run; a recorded finding says such a call is moved to the background and the subagent then ends its turn without the result.

## Reading `ocs lock status`

`ocs lock status` lists each holder with its elapsed time and recent CPU in cores, then the waiters in order, then why a new run would or would not be admitted now. A holder marked `stopped` has every process stopped. One marked `possibly stuck` has used under 0.05 cores and has run longer than any earlier run of its command; the mark is advice, and admission never reads it. A waiter marked `stopped` never polls; when it is the head of the queue it blocks everyone behind it.

Strict exclusion is `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0` on every caller; one holder's recorded values bind the rest while it holds.

## When the queue looks stuck

1. Run `ocs lock status`. A holder with a long elapsed time, near-zero CPU and `possibly stuck` is usually waiting on something else, often a lock in the inverted order above.
2. `ocs lock release <ticket>` removes one ticket and signals nothing. A released holder's command keeps running unqueued, so stop it with the `kill -INT -<pgid>` that `release` prints if it should not. A released stopped head lets the waiters behind it through.
3. `OCS_LOCK=off` runs one command with no queue.

`ocs lock release` refuses the ticket of the run it is itself inside.

## The background-shell notice

The plugin's `bg-shell-watch` hook tells the user about any background shell older than 15 minutes (`KEIN_BG_WATCH_MIN`). A long queued run produces that notice, and it is expected.
