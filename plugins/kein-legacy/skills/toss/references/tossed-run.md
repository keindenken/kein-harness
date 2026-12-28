# A tossed run

Read this before `close`, and before stopping the run blocked or on a question, when the run's input document carries a `toss-then:` or a `report-to:` line above its first `## ` heading. `/kein-legacy:toss` writes both: `toss-then:` says the run was tossed as a chain, and `report-to:` says which session is waiting on it.

A ralplan run whose state has `flow` is inside fsd and leaves the report to fsd's closeout, which calls the same `ocs report-back`; it skips this file.

## `toss-then:` — a chain

A ralplan run tossed as a chain, when it ends approved, goes in this order:

1. `ocs state ralplan close`.
2. The commit, if the project's instructions have the session commit.
3. `sh <toss skill directory>/scripts/toss.sh <plan> --then <input document>`, as the session's last write in this checkout, because it starts execute in the same worktree. The toss skill directory is the parent of the `references/` directory you read this file from: `${CLAUDE_SKILL_DIR}` is not substituted in a reference file, so write the absolute path.
4. The report below, carrying the lines `toss.sh` printed or its refusal.

## `report-to:` — a session is waiting

When the run ends, send one report: ralplan approved or blocked, execute completed or blocked, fsd completed, paused or halted. A run that stops on a question reports the same way, since nobody else is watching its session. A chain's ralplan run reports as well.

Write the report to a file outside the repository and run

```sh
ocs report-back <input document> --status <word> --body-file <file>
```

The command reads the `report-to:` line and sends nothing, exiting 0, when the document has none, so call it unconditionally. The status word is the run's outcome as named above; the subject carries it after the document's slug.

The body is the final report the run gives its own user, and it names the worktree path and, for ralplan, the plan's absolute path. When a ralplan run ends approved and you did not run `toss.sh --then`, the report gives the command that starts execute, `/kein-legacy:toss <absolute plan path> -x --in <worktree>`, in place of the routes in ralplan's closing paragraph, which address the user of the run's own session.
