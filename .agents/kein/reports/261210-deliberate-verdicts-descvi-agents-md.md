# deliberate verdicts on three descvi AGENTS.md rules, with the evidence each one used

Date: 2026-12-10. Reporter: a Claude Code session in the descvi repository (the owner's idea-develop session, main checkout `/Users/kein/Documents/workspace/dev/descvi/descvi`). The owner asked for a record of the wording and the reasons. This file holds no assessment of the verdicts.

## Versions

- kein plugin 1.7.3, loaded from `/Users/kein/Documents/workspace/dev/kein-harness/main/plugin` (`skills/deliberate/SKILL.md`).
- Model: Claude Opus 5.5 (`claude-opus-5-5`).

## Setting

The session was reviewing descvi's `AGENTS.md` as a whole file. A pass with `/kein:instructions --check` had left three findings marked "whether the rule should exist", which the skill routes to `/kein:deliberate`. The session ran `/kein:deliberate` in its Removing mode with these arguments:

> AGENTS.md rules: (a) invariant 3 "Page-state is first-class"; (b) "Transitional cutover pattern"; (c) "Deleting a test needs one of exactly three reasons"

The rule texts, as they stood in descvi `AGENTS.md` at `47a87796`:

- (a) "**Page-state is first-class.** The ScreenGraph + intent + the state matrix (status × component visibility, 2-axis) are the spine."
- (b) "**Transitional cutover pattern.** Ship readers first behind dual-read helpers, migrate the artifact LAST, then drop the transitional path — no half-migrated commit, no broken-runtime window."
- (c) "**Deleting a test needs one of exactly three reasons, named in the commit: the code it covered is gone, the assertion could not go RED, or its claim moved to another test that goes RED.** The third names that test in the commit, and that test is shown RED under the mutation the deleted one caught before the deletion lands; […] Anything else is coverage loss wearing a cleanup label."

## Commands run

All were run in the descvi main checkout.

1. Origin and amendments: `git log -S"<rule text>" -- AGENTS.md CLAUDE.md` and `git log -G"<rule text>" -- AGENTS.md CLAUDE.md`.
   - (a): added `b7cbb704` (2026-07-12), 2 matching commits.
   - (b): added `c2eb12c8` (2026-07-12), 3 matching commits.
   - (c): added `9df93e95` (2026-08-04, "three rules phase-23 produced"), 3 matching commits.
2. Consumers of (c):
   - `git grep -l -i -E "permitted reason|three reasons|(FIRST|SECOND|THIRD) permitted|claim moved to another test"`, excluding `AGENTS.md` and archives: 20 files.
   - `git log --since=2026-11-01 --format=%B | grep -c -i -E "could not go RED|code it covered is gone|claim moved|permitted reason"`: 44 commit messages.
3. Consumers of (b): `git grep -l -i -E "transitional cutover|dual-read"`, excluding `AGENTS.md` and archives.
   - Files found: the E6 plan and requirements, the sub-screen storage requirements, the oid-identity requirements, one research doc, one test file.
   - In the last two months, one commit message names the rule.
4. Consumers of (a): `git grep -l -i -E "invariant 3|page-state is first|state matrix"`, excluding `AGENTS.md` and archives. Found: `PORTING.md`, the iframe-preview plan and spike, the every-page and E6 requirements, and two overlay test files.
5. Duplicates in the loaded prompt layers: a grep of the user-wide and project lead/worker prompts and `~/.claude/CLAUDE.md` found no restatement of (a), (b) or (c).

## Verdicts and reasons, as given to the owner

**(a) Keep.**
- Reason: two requirements docs cite the line as a constraint.
  - `261202-every-page-in-design-view.md`: "E1 keeps it: a (가) screen's state axes come from `screenMeta`".
  - `261209-e6-pages-without-markup.md`: "State axes stay first-class where `screenMeta` declares them".
- The iframe-preview plan treats the state matrix as behaviour that must keep working.
- It is a product decision the code does not show, and it costs one line.
- An earlier finding in the same session had said no decision depending on it could be found. That finding was withdrawn once the consumers were searched.

**(b) Narrow the boundary.**
- Reason: the owner's E6 ruling R4 contradicts the prescribed sequence (readers first behind dual-read, the artifact last). R4 says "no backward compatibility; descvi is unreleased", and the corpus, readers and writers change in one change, with no dual-read.
- The E6 plan already cites the rule for its "no half-migrated commit" clause alone: "No dual read. Slice B removes the authored markup, every reader of it and every writer of it in one change (R4, AGENTS.md § Transitional cutover pattern)".
- The sub-screen storage work (`261130-sub-screen-storage.md` U11) followed the full sequence. Both uses occurred.
- Proposed wording, which the owner approved:

  > No commit leaves readers and an artifact out of step: move them together in one change, or, when they must land separately, ship the readers first behind a dual-read, migrate the artifact last, then drop the dual-read.

**(c) Keep, in `AGENTS.md`, unconditional.**
- Reason: this is the most-consumed of the three, with 20 non-archive files and 44 commit messages since 2026-11-01 naming its reasons. No gate checks test deletions. A violation loses coverage silently.
- Moving it to a `.claude/rules/` file with test-path `paths:` was considered and rejected. A path rule loads when Claude reads a matching file. A whole test file deleted with `git rm` during a cleanup, without being read, would not load it, and that is the case the rule exists for.

No ablation run was made. The session reported that all three verdicts were settled by the commands above, so the planned with/without-the-line experiment (2 conditions × 3 runs per rule) was not needed.

## What the owner decided

The owner approved (b) and asked for this record. (a) and (c) were left unchanged.
