# Session recognition live trial: a tossed session skips a `disable-in-toss` layer, a fresh one does not

Run 2026-12-20 on claude-code 2.1.353 and orca 1.4.314, for story C2 of `.agents/kein/plans/261217-prompt-layers-by-session.md`. The recorded finding is `/Users/kein/Documents/wiki/findings/261220-tossed-session-skips-disable-in-toss-layer.md`.

## Setup

- A throwaway git repository outside this checkout, registered in Orca, with a committed `.claude/settings.json` whose SessionStart hook runs this checkout's `plugin/hooks/prompt-layers.py lead` by absolute path, and a one-line plan `.agents/kein/plans/trial.md` (`Status: Approved`, "Do nothing").
- A user-wide `~/.agents/kein/prompts/lead.sentinel.md` holding `disable-in-toss: true` and the body `TRIAL TOKEN SENTINEL-<epoch>-<random>`. The installed release reads only `<role>.md`, so only this checkout's reader can hand the file in.

## Tossed session

`sh <this checkout>/plugin/skills/toss/scripts/toss.sh -x .agents/kein/plans/trial.md`, run from the trial repository, created a worktree and launched Claude into it (handle `term_f194…`).

- Its transcript holds three SessionStart injections of the lead core and layers. Each carries `<!-- kein lead layer skipped in tossed session: /Users/kein/.agents/kein/prompts/lead.sentinel.md -->` and the token occurs nowhere in the file (0 hits).
- `<worktree>/.agents/kein/runs/toss/` held the handle marker `term_f194…` bound to the session (`{"at": …, "session": "54b9bac1-…"}`), and the alias `session-54b9bac1-…`. No `pending-*` claim was left.

## Fresh session in the trial repository's own checkout

`orca agent launch --agent claude --worktree path:<trial repository> --surface terminal --model haiku` produced a session whose transcript holds the layer header `kein lead layer: …/lead.sentinel.md` and the token in every injection, with no skip trace. No `.agents/kein/runs/toss/` directory was created there.

## Cleanup

The sentinel was removed (`test ! -e ~/.agents/kein/prompts/lead.sentinel.md` holds), both trial terminals were closed, the trial worktree was removed with `orca worktree rm`, and the trial repository was hidden in Orca (`orca repo` has no remove). The scratch repository stays under the session's scratchpad.

## Limits

- One toss, one fresh session. The Orca restart case stays unmeasured (see `261220-session-recognition-gate.md` and `open.md`).
- The tossed session was closed right after its SessionStart hooks ran; the trial says nothing about a subagent's worker layer in a real tossed run (the worker rule is covered by `check-prompt-layers`).
