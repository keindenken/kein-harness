---
name: rules
description: Writes, edits or shortens rule files agents read (AGENTS.md, CLAUDE.md, SKILL.md, prompts and roles in `.agents/kein/`). Use before editing such a file, when deciding whether a rule goes in or out, or when a file feels too long or isn't followed. Not while another skill's procedure is creating the file.
argument-hint: "[file or rule] [what to add | shorten]"
---

# Working on agents' rules

A rule nobody needs any more is still followed, so it looks useful. **Decide by taking it out and seeing whether anything changes.**

First find out who reads the file and who decides on it. If several people use it, or another company's agent reads it too, don't delete on your own: make a PR or proposal with the change and its grounds. Say that test results hold only for the model tested.

## Where it goes

| Content | Place |
|---|---|
| Must be stopped, and a machine can check it | hook, permission settings, linter, CI |
| What nobody may do, and an overview of the repository | root `AGENTS.md` |
| Facts about one folder's code | that folder's `AGENTS.md` |
| Rules for work with its own tools, folders, tests or git habits | `.agents/kein/roles/<role>.md` |
| Rules shared by a kind of session or several roles | a file in `.agents/kein/prompts/`, with the sessions that get it in its `for` header, e.g. `for: lead, develop` |
| Procedure for something done now and then | skill |

Keep each thing in one place. Personal taste goes in `~/.agents/kein/prompts/`, not the repository.

## Writing

- **In files that are always read, write only what reading the code can't tell.** An agent sees folder layout, frameworks and common commands by itself. A skill, read only when needed, may hold commands to run as written. Write invisible reasons, pitfalls you've hit, conventions only people know.
- **Leave out what the model does anyway:** "check carefully", "run the tests".
- **Write the action to take.** If a rule only forbids, add what to do instead.
- **Add a clause of reason.** It lets the reader judge cases you didn't foresee, and delete the rule when the reason is gone. The story behind it goes in the commit message.
- **Write the principle, don't pile up cases.** For a new case, see whether an existing sentence can be changed before adding one.
- **Look for clashes with other rules.** Where they clash, write which one wins.

## Deciding whether to add

Don't make a rule from a mistake that happened once. Add it if the mistake repeats, or if even one would do harm that can't be undone. The user's own preferences and decisions go in without asking for grounds.

When adding, think of **what you would have to see to delete it**. If nothing comes to mind, lean towards leaving it out. If the repository's commit style allows, put that in the commit message.

## Shortening

Sort every rule into one of these.

1. **Delete now.** Obvious at a glance in the repository, untrue, already stopped by a hook or CI, duplicated elsewhere, or its cause is gone. Check that the commands and paths it names exist.
2. **Move.** Only some sessions need it.
3. **Keep.** The user's preferences and decisions, and what prevents harm that can't be undone.
4. **Test.** Everything else. That it seems needed, or is being followed, is no ground for keeping it.

Show the user the sorted list with grounds. For rules to test, propose tasks and number of runs, and start only after they agree. If they'd rather not test, the user decides whether to delete or keep.

### How to test

1. Pick real tasks likely to go wrong without the rule (not ones that touch deployment, databases or outside services), and decide **before running** what counts as failure: a worse result, not whether the rule was followed. Hide which side a result came from when grading.
2. Make two copies with `git clone` and remove `origin`. Copying the folder of a worktree would change branches in the original repository. Carry over uncommitted rules. Delete the rule on one side only. Several rules: delete them all at once, and split only if the result got worse.
3. Run the same task on both sides at least three times, each in a new session: `env -u KEIN_MEMBER -u ORCA_TERMINAL_HANDLE claude -p "<task>" --model <usual model>`, with the permissions the task needs.
4. Check that the rule was really read: ask the session that has it about its content. Claude Code doesn't read `CLAUDE.md` in a session's temporary folder, so copy elsewhere. Prompts in `.agents/kein/` reach `claude -p` only with kein on and `KEIN_PROMPTS=1`.
5. Both sides finished the task with the same result: delete. If the task itself wasn't finished, nothing was tested. If the side with the rule fails in the way you defined too, the rule doesn't work: move it to a hook or rewrite it.

Even if the side without the rule never failed, the task may have been easy. When deleting, say what would have to reappear to bring it back. If the situation is too rare to test, delete when the harm can be undone and keep when it can't.

## Confirming

Show the change and edit only what is approved. If the user already said exactly what to change, edit right away.
