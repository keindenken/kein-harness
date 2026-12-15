# One `guide` skill explains the harness, including the skills only the user can invoke, and interview and ralplan end by suggesting the next step

Status: Draft — direction agreed with the owner in conversation, 2026-12-15; not separately reviewed

---

## Context

- `dispatch` (738 words) and `role-prompts` (379 words) are both reference skills: how to hand work to another vendor's CLI and pick a model, and where the lead and worker prompts come from. Neither runs a workflow. The owner wants them as one guidebook skill.
- Skills with `disable-model-invocation: true` are hidden from the model entirely, description included: `cancel`, `fsd`, `generate-verify-skill`, `handoff`, `onboard`, `paralplan`, `ping`, `review`, `toss`. A user who writes "I'll `/kein:toss` this later" gets an agent with no idea what toss is. The owner considered making `toss` model-invocable; this plan keeps it user-only and gives the model the knowledge instead, since toss creates a worktree and launches a session, which the user should start.
- `interview` ends with "stops without a downstream handoff" (`SKILL.md:153`), and `ralplan` names a next command only for a tossed run. The owner wants both to end with a light suggestion of the next step, so an agent can say "this route looks right" — a suggestion, not a handoff. `fsd/SKILL.md:60` quotes both closing sentences and overrides them; that stays true.

## Tasks

### G1 — `guide` replaces `dispatch` and `role-prompts`

- New `plugin/skills/guide/SKILL.md`, model-invocable. The description names the broad category so it triggers on any question about using the harness: its commands (`ocs`), its skills (including the user-only ones), handing work to another vendor, choosing a worker's model or effort, and where role prompts and rules live.
- The body is a short index; each topic is a reference read only when asked: `references/dispatch.md` (the current `dispatch` body), `references/role-prompts.md` (the current `role-prompts` body), `references/user-skills.md` (G2). Keep argument hints useful (`[dispatch | model | prompts | skills | <skill name>]`).
- Remove `plugin/skills/dispatch/` and `plugin/skills/role-prompts/`. Update every reference: `plugin/hooks/spawn-guard.py` (`NON_DISPATCHING_SKILLS` / `DISPATCHING_SKILLS`: `guide` is non-dispatching, since reading it dispatches nothing), `plugin/libexec/lib/tiers.sh` comments, the two `findings-trigger-*` eval cases if they name these skills, `docs/en` and `docs/ko` (`reference/skills.md`, `concepts.md`, `guides/customizing.md`, `guides/cross-vendor.md`, `guides/workflows.md`), both READMEs. `.agents/docs/skills/dispatch/` moves to `.agents/docs/skills/guide/` with a note on the move.
- Check `check-spawn-guard` and any other check that lists skill names.

Completion: no reference to `kein:dispatch` or `kein:role-prompts` remains outside history; `/kein:guide` answers each topic from its reference. Verification: `grep -rn` for the old names; `dev/kein-dev check-spawn-guard`; `claude plugin validate plugin`.

### G2 — A catalogue of the user-only skills

`references/user-skills.md` in `guide`: one short entry per `disable-model-invocation` skill — what it does, when a user would reach for it, its main flags, and what it needs (for example Orca for `toss`). Generated or checked, not hand-kept: add a check (in an existing `dev/libexec` check or a new small one) that every skill with `disable-model-invocation: true` has an entry and every entry names an existing skill, so a new user-only skill cannot ship unlisted. The entries carry no flag detail beyond the skill's own argument hint, so they do not drift from the skills.

Completion: all nine skills listed; the check fails when one is removed from the catalogue (shown by mutation). Verification: the check; reading the entries against each skill's SKILL.md.

### G3 — interview and ralplan end with a suggested next step

- `interview`: the final response, after the artifact path and deferrals, names the routes that fit the requirements just approved — `/kein:ralplan` or `/kein:plan` here, `/kein:fsd` to carry it through, `/kein:toss -r` or `-rx` to hand it to a fresh session — and, where one clearly fits, says which and why in one line. It still stops; it does not start the next stage. Rephrase "stops without a downstream handoff" so it stays true and fsd's quotation of it still matches, or update fsd's quotation in the same commit.
- `ralplan`: the same for an approved plan — `/kein:execute`, `/kein:toss -x`, or `/kein:toss -x --in <worktree>` after reading the plan — replacing the tossed-run-only sentence with one general line; the tossed-run order stays as it is.
- Both point to `guide`'s user-skills catalogue for what each route does, so the closing line stays one line.
- `check-paralplan-state` pins some ralplan sentences; run it.

Completion: both skills' final responses carry the suggestion; fsd's override sentence still quotes them accurately. Verification: `check-paralplan-state`, `check-fsd-state`, `check-ralplan-state`; a read of both closing sections.

## Ordering

Runs after `261215-skill-body-cleanup.md`, which restructures the ralplan body; G3's ralplan line lands in the cleaned body.

## Out of scope

Making `toss` or any other user-only skill model-invocable.
