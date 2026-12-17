# Prompt layers by session kind

Owner rulings from the 2026-12-17 session. Split from `261217-execute-review-final-and-worktree-lanes.md` (R3 there). Independent of the two execute plans, except that `ocs toss` (worktree lanes) goes through the same `toss.sh` and so its children are marked too.

Owner ruling on recognition (2026-12-17): a time-bound pending claim, if used, is written only into a worktree `toss.sh` itself created, where no owner session can be. Under `--here`, `--in` and a `toss-then` chain, recognition rests on the handle marker and the session-id alias alone, and the first SessionStart there going unrecognised is an accepted, stated residual.

## R3. Prompt layers by session kind (`lead.*.md`, `worker.*.md`, frontmatter)

A session `/kein:toss` launched is a main session, so the prompt-layers hook hands it the same lead layers as the session the owner talks to, and most of the user-wide `lead.md` (Stopping, Memory, Reporting, the second-pair-of-eyes ruling) is written for the owner's conversation. The owner suspects this is one cause of `--executor lead` runs delegating every task; unmeasured, and the receipts' `delegated_because` reasons are the observation that would show it.

1. In each layer directory (user-wide `~/.agents/kein/prompts/`, project `.agents/kein/prompts/`), a role reads `<role>.md` and then every `<role>.*.md` in name order. The name carries no meaning to the harness, with one convention documented: `*.local.md` is a personal file the owner does not commit (as `CLAUDE.local.md`). The harness does not edit any `.gitignore`; the docs tell the owner to ignore `.agents/kein/prompts/*.local.md`.
2. A layer file may open with a YAML-style frontmatter block of `key: value` lines. It is stripped before the text is handed in. The one key now is `disable-in-toss: true`: the file is skipped in a session `/kein:toss` (or `ocs toss`) launched. The frontmatter is kept open for later keys: parse it as a general key map with a registry of known keys, and report an unknown key or a malformed value to the user rather than ignore it silently (a typo must not apply a layer everywhere); a malformed file skips only itself, as an unreadable layer does today.
3. A tossed session is recognised by a marker `toss.sh` writes keyed by the launched session's Orca terminal handle (for example `<state-dir>/toss/<handle>`), which the hook compares with its own `ORCA_TERMINAL_HANDLE`. Keyed by handle, not worktree, so `--here` and `--in` do not mark the owner's own session, and the mark survives restart, clear and compact. Evidence Gate: that `ORCA_TERMINAL_HANDLE` is present in the hook environment of a session `orca agent launch` started; if it is not, stop and replan the recognition.
4. Both readers behave the same: `plugin/hooks/prompt-layers.py` and `plugin/libexec/lib/agent-layers.sh` (`ocs ask`/`ocs team` workers). `dev/libexec/check-prompt-layers` gains cases for the extra files, their order, the frontmatter strip, the toss skip, an unknown key, and a malformed block, for both readers. For a vendor worker through `ocs`, "tossed" means the lead session that launched it is not relevant; the plan states what `disable-in-toss` means there.
5. Moving the owner's own user-wide `lead.md` sections into a `lead.main.md` with `disable-in-toss: true` is outside this plan (a user file); the plan only makes it possible.

## Out of scope

- Changing what a final audit is, beyond R1.6.
- Making `/kein:toss` model-invocable.
- paralplan.

## Constraints

- Repository rules in `AGENTS.md` (docs en/ko in the same commit, checks under `dev/libexec`, `claude plugin validate plugin` without `--strict`, conventional commits on `dev`).
- Edits to `SKILL.md`, references and prompts follow the `kein:standing-prompt` skill.
