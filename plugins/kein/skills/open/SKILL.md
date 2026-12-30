---
name: open
description: Writes up a task and hands it to a new session. Use when the user asks to hand work to a new session or tab, wants to continue this conversation in another session, or part of the work needs a tool this session lacks. When only the result is needed, use a subagent instead.
argument-hint: "[role] [task]"
allowed-tools: Bash(kein open)
---

# Hand work to a new session

Start it with `kein open`; options are in `kein open --help`. Current roles and sessions already started:

```!
kein open
```

1. **Pick a role.** If the user didn't name one, choose by the role descriptions. No roles in the repository, or none that fits: use `general`, a session with your current settings as they are. So a tool this session lacks, `general` lacks too. If a tool is needed, add a server registered in `.agents/kein/mcp.json` with `--mcp <name>`; if it isn't registered, tell the user. If a session is already on the same work, don't start another: send it a `SendMessage`. If that session has stopped, start it again with `kein open --resume <name>`, then send.
2. **Write the task.** The new session can't see this conversation. Give the goal, done criteria, what to leave alone, and **what this conversation decided and rejected**. For anything already in documents, issues or commits, give the location instead of copying. No secrets. When it should implement all the way through, put `/kein:work` at the very start of the task, so the session begins with that procedure instead of judging whether to call it.
3. **Start it.** Pass several lines on standard input.

   ```sh
   kein open general - --name <recognisable name> <<'TASK'
   task
   TASK
   ```

4. **Tell the user the session's name, the task, the model and any warnings `kein open` printed, then end your turn.** If no tab could be opened and it printed a command, ask the user to run it in a new terminal. Don't wait or keep checking its state. The session messages you when it finishes or gets stuck.

If it will edit code at the same time as this checkout, add `--worktree <branch>`. Not needed for work that doesn't overlap, such as research or documents.

If there is an issue, put its address in the task. A GitHub issue can also be linked with `--issue <number>`.

A new worktree starts from the repository's default branch, without uncommitted files or installed dependencies. Needs what's on the current branch: add `--base <current branch>`. Needs an uncommitted document: put its content in the task.

## Continuing this conversation elsewhere

This is for handing over the work and ending this session. With uncommitted changes, start it in the same checkout with `--here`, not in a new worktree. In the task, write how far you got and what comes next; if `kein` was recording the work, include `kein status --run <name>`. Add `--no-lead` so it reports to the user instead of this session. After starting it, don't edit files in this session.
