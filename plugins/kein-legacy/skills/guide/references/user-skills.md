# User-only skills

These skills are hidden from the model by `disable-model-invocation: true`, so a user must type them as `/kein-legacy:<name>`.
An agent that is asked about one answers from this catalogue and tells the user to type it, and does not start it.
Each entry's arguments line quotes the skill's own `argument-hint` and nothing more, so the skill's SKILL.md stays the one place that says what a flag does.

## cancel

What it does: ends this worktree's live fsd, ralplan and execute runs, children first, and records why; in its completion form it instead closes a run that the owner waives, either a finished one or a live ralplan run whose standing REVISE findings the lead has applied, and records the waiver.
Reach for it when: a run should stop now, or a run is finished but its audit or review can no longer pass and you accept that.
Arguments: `[<reason>] | --complete <reason>`
Needs: `ocs` on PATH and a live run in this worktree; with none it says `nothing to cancel`.

## fsd

What it does: carries an idea, approved requirements or an approved plan through interview, ralplan and execute to an audited change, asking nothing after the interview's approval; every decision it could not take safely arrives in its final message.
Reach for it when: you want to take part once at the front and once at the end and let the stages run in between.
Arguments: `<idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex|lead] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>] [--review final|task] [--ralplan '<flags>'] [--execute '<flags>']`
Needs: `ocs` on PATH; a new run needs no other open fsd run in the worktree, and typing `/kein-legacy:fsd` while one is open resumes or continues it; the Codex CLI only when you ask for codex.

## generate-verify-skill

What it does: writes a project-local `verify-<app>` skill that launches this repository's app and drives it the way a user does, proves it by running it once, and can later audit it.
Reach for it when: a repository has an app that agents should be able to start and exercise as evidence for a change, or when its verify skill has gone stale.
Arguments: `[maintain] [<app>]`
Needs: an app in the checkout that builds and starts, and permission to write under `.claude/skills/`; it reports and stops when either is missing.

## handoff

What it does: compacts the current conversation into a handoff document under the repository's state directory for another agent to pick up.
Reach for it when: you are ending a session and a fresh agent, of either vendor, should continue the work.
Arguments: `What will the next session be used for?`
Needs: `ocs` on PATH to find the handoff directory; nothing else.

## onboard

What it does: sets up a machine for this harness, reports what of that setup is in place, or takes it back out. It checks Python and the findings root without asking, and asks before putting in the Orca statusline HUD, its repair hook and the user-wide lead and worker prompt layers (created empty).
Reach for it when: you installed the harness on a new machine, want to know what is set up, or want the HUD changed or removed.
Arguments: `[status | apply | remove] [--step python|hud|prompts|findings] [--hud-hook on|off] [--hud-segments LIST] [--prompts lead,worker]`
Needs: `python3` 3.9 or newer on PATH, and Orca for the HUD step.

## paralplan

What it does: keeps several ralplan runs in flight from one lead, puts their questions to you together, and tosses each approved plan to execute.
Reach for it when: several requirements documents or topics each need an approved plan and you want one lead to move them all.
Arguments: `[<requirements path | topic> ...] [--reviewer claude|codex[,...]] [--planner codex|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']`
Needs: `ocs` on PATH and Orca, because each approved plan is tossed to a new worktree; no live fsd run in the worktree, and the Codex CLI only when you ask for codex.

## ping

What it does: replies with one line to confirm the kein harness is loaded in this session.
Reach for it when: you want to know whether kein is active.
Arguments: none; the skill has no argument hint.
Needs: nothing.

## review

What it does: reviews an existing change, pull request, issue, dependency bump, rendered UI or part of the codebase against its spec and the repository's own rules, with every finding citing what it defeats; it reviews and drafts only and never fixes, commits, approves, merges, closes or writes to GitHub.
Reach for it when: you want an independent read of work that already exists, yours or someone else's.
Arguments: `[#<n> | <PR URL> | issue <n> | deps [<pkg>|#<n>] | ui [<url or route>] | <path, .patch file or branch/ref>] [--base <ref>] [--head <ref>] [--prove] [--reviewer claude|codex|claude,codex] [--run]`
Needs: a repository and `ocs` on PATH; the `gh` CLI for pull requests and issues; the Codex CLI only when you ask for codex.

## toss

What it does: hands a requirements or plan document to a fresh Claude session in a new Orca worktree, which runs fsd, ralplan or execute on it, or ralplan and then execute, and then stops without waiting.
Reach for it when: a document is ready and the next stage should run in its own worktree and session while this one moves on.
Arguments: `<requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--branch <name>] [--issue <number>] [--base <ref>] [worktree name] [flags of the run]`
Needs: Orca installed and running, which the script checks as `missing`, `down` or `ready`; an Orca terminal for the run's result to come back to this session.
A lead run's own worktree lane reaches the same script as `ocs toss`, which a subagent is refused.
