# A mechanical edit to an approved plan, recorded on its closed ralplan run: `ocs state ralplan amend`, and an aborted run no lane reviewed no longer revokes an approval

Status: Approved — the lead (Claude Opus 5.5), over architect@claude and critic@claude REVISE at round 1, 2026-12-06

## Outcome

Requirement: the owner, 2026-12-06 (quoted in the brief that commissioned this plan), plus the coordinator's addition the same day about an aborted re-review run. This is a focused feature on the ralplan state machine, its docs and its check.

- `ocs state ralplan amend <state.json> --reason <text> [--before <file>]` records an edit made to a plan after its run was approved and closed. It appends `{at, reason, from, to}` to an `amendments` list on the completed receipt, moves the receipt's `plan` hashes to the edited text, and leaves the text before, the text after and a unified diff beside the run. `approved`, and through it `toss.sh --execute`, then passes the edited plan with no change to its own comparison.
- An `abort` of a run that no lane reviewed and no round recorded writes `unreviewed: true` on its receipt. `approved` does not let such a receipt displace an earlier completed one. So a lead who opens a re-review run for a mechanical edit and aborts it before any lane files is no longer locked out, and the skills say to `amend` instead of opening that run at all.
- The ralplan skill, its references, the toss skill and `docs/{en,ko}/reference/skills.md` say when amend is right, when it is not, and who judges.

Non-goals:

- No change to `fix`, to the review rounds, or to what a completed receipt means for a plan with no amendment.
- No amend on an aborted receipt or a live run; no change of the plan's path.
- No edit to anything `.agents/kein/plans/parallel-ralplan.md` creates (`plugin/skills/paralplan/`, `dev/libexec/check-paralplan-state`), except the bounded changes T1's paralplan gates allow: one call routed through `decisive_receipt` with its case, and reviewed-abort fixtures.

## Evidence

Verified on `dev` at `a4ae9e3`:

- `plugin/skills/ralplan/scripts/state.py`:
  - `COMPLETED_OPTIONAL` holds `primed`, `fixes`, `round`, `flow`, `planner` (line 100).
  - `_validate_fixes(fixes, current)` requires the last fix to end at `plan.review_sha256` (lines 457-486).
  - `_approved_digest` returns `fixes[0].from` or `plan.review_sha256`, and the receipt's `approvals` must be on that hash (lines 489-495, 582-587). A fix moves `plan.review_sha256` itself; the verdicts stay on the first `from`.
  - `validate_transition` refuses any transition out of a terminal state (`"Terminal state cannot transition"`).
  - `_commit` re-hashes the plan for a completed receipt and runs `validate_plan` on it.
  - `fix` refuses `planner: lead` (line 1253). `block` is the only writer of `round-<n>-plan.md` and `round-<n>-findings.json` (lines 1157-1161). `close` (`complete`, lines 1281-1299) saves no text.
  - `abort` writes `plan: {path, review_sha256}` (lines 1302-1319).
  - `approved` (lines 1334-1382) takes the latest terminal receipt by stamp, an aborted receipt winning a tie. It compares `latest["plan"]["review_sha256"]` with the plan's current review hash. On a mismatch it says `... the plan's text has changed since its approval: run ralplan again, or toss with --fsd`.
- `plugin/skills/execute/scripts/state.py`: `amend` (line 2489) refuses a terminal state and a blank reason, and refuses `Input is unchanged; nothing to amend`. It appends `{at, reason, from, to}`. `_validate_amendments` (line 1103) chains each `from` to the previous `to`, and the last `to` must equal the current hash. `plugin/skills/execute/references/state-schema.md` line 72 documents it.
- `plugin/skills/toss/scripts/toss.sh` line 70 calls `state.py approved` and dies with `run ralplan on it to approval, or toss it with --fsd`.
- `dev/libexec/check-ralplan-state` has no `--only` sections. Its "approved plans" section builds runs with `ap_run <name> <plan> active|completed|aborted`. `aborted` is `start` then `abort`, so under this plan every such receipt is unreviewed. The help surface is pinned by `want_names` and the two heredoc tables at lines 214-270.
- `.agents/kein/plans/parallel-ralplan.md`:
  - T1 moves the scan in `approved` into `plan_runs(plan_path, run_root)`, which returns the matching payloads, a refusal or none, and notices (its D9). T1 keeps `ralplan --help` and the `approved` help rows unchanged, and rewrites the "state that cannot be read" clause in `plugin/skills/toss/SKILL.md` and `docs/{en,ko}/reference/skills.md`.
  - Its D6 step 2 (paralplan `toss`) requires "the latest terminal receipt is `completed`, and its `plan.review_sha256` equals the plan's current review hash".
- `plugin/skills/fsd/scripts/state.py` reads ralplan receipts by lifecycle and imports ralplan's validator. It does not compare `review_sha256`.

## Decisions

**A1 — Receipt shape.** A completed receipt may carry `amendments`, a non-empty list of exactly `{at, reason, from, to}`. `at` is a timezone-aware stamp, `reason` a non-blank string, and `from` and `to` two different valid review hashes. Like `fixes`, an amendment moves `plan.review_sha256` (and `plan.artifact_sha256`) to the edited text. The chain reads as one line from what the lanes read to what is on disk:

```
approvals' hash == fixes[0].from → … → fixes[-1].to == amendments[0].from → … → amendments[-1].to == plan.review_sha256
```

- With no fixes, `amendments[0].from` is the approvals' hash. `_approved_digest` becomes `fixes[0].from`, else `amendments[0].from`, else `plan.review_sha256`.
- `_validate_fixes` is passed `amendments[0].from` as its end when amendments exist.
- A new `_validate_amendments(amendments, current)` mirrors execute's: exact field set, chain, last `to` equal to `plan.review_sha256`.
- `amendments` is refused on a nonterminal state, and on a receipt whose `planner` is `lead` ("a lead-authored plan carries no amendments").
- `validate_transition` allows exactly one transition out of `completed`: into `completed`, with every key equal except `plan.artifact_sha256`, `plan.review_sha256` and `amendments`. `amendments` grows by exactly one entry, whose `from` is the previous `plan.review_sha256` and whose `to` is the candidate's. Everything else stays `Terminal state cannot transition`.
- `_commit` holds that transition to its evidence on every route, `amend` and `checkpoint` alike, the way A5 holds `unreviewed`. It calls one helper, `_amendment_evidence_errors(destination, previous, candidate)`, and refuses the commit when that helper returns anything. With k the new entry's 1-based index, the helper requires:
  - `<run dir>/amendments/<k>-before.md` and `<k>-after.md` exist, and their review hashes equal the entry's `from` and `to`;
  - `<k>.diff` exists;
  - the plan's `Status` reads `Approved` (A3);
  - the receipt is decisive for its plan (A4's last refusal but one).
  The `amend` command writes the files first and then commits through the same `_commit`, so it has no check of its own that `checkpoint` skips. A recorded amendment therefore always has its texts and diff beside the run.

Why move `plan.review_sha256` rather than keep it and teach `approved` to read `amendments[-1].to`: `approved` already compares `plan.review_sha256`, and so does parallel-ralplan's paralplan `toss` step 2. Moving the hash makes both accept an amended plan with no edit to either. It also gives `plan.review_sha256` one meaning, "the text this receipt vouches for", which `fixes` already gave it. Rejected: a separate `amendments`-aware comparison. Every reader of the receipt would need it, and one of those readers belongs to the other plan.

**A2 — Where the "before" text comes from.** From now on `close` writes the artifact as it stands to `<run dir>/approved-plan.md` before committing the receipt; its review hash is the receipt's `plan.review_sha256`. `amend` takes the before text as follows:

- An explicit `--before <file>` is used first, and only that file. Its review hash must equal the receipt's current `plan.review_sha256`. A mismatch is refused, naming both hashes, and the saved copies are not consulted in its place.
- Without `--before`, the saved copies are tried in order: `<run dir>/amendments/<k-1>-after.md` when amendments exist, then `<run dir>/approved-plan.md`. A copy that is missing, or whose review hash is not the receipt's current `plan.review_sha256`, is skipped. `approved-plan.md` hashes to `amendments[0].from`, so after the first amendment it never matches.
- When no saved copy matches, the refusal names `--before`. It says the approved text is usually recoverable with `git show <commit>:<plan path>`, or from the latest `amendments/<k>-after.md`.

Any file is acceptable for `--before` because the hash, not the source, is the check. `approve` saves nothing: a `fix` may still move the text before `close`, and `close` is where the receipt's hash is fixed.

`amend` writes `<run dir>/amendments/<k>-before.md`, `<k>-after.md` and `<k>.diff` (`difflib.unified_diff` of the two full texts, labels `<run_id>@<from[:12]>` and `<run_id>@<to[:12]>`), k counting from 1, then commits the receipt. It prints the diff's path and its `+<added> -<removed>` line counts on one stdout line. A commit that fails leaves the files, and the retry overwrites them, since k is the same. The receipt does not list these paths, because the layout fixes them.

**A3 — The Status line.** `amend` does not touch it and requires it to read `Approved`. The review hash excludes that line, so a Status-only change is "plan unchanged" and is refused. Three reasons:

- The line answers whether a gate is running over the artifact, and an amended plan is under the same approval.
- `plan-gate.md` forbids the body from narrating its own drafts.
- The record of the edit lives in the receipt and the run directory.

A plan whose Status reads `Draft` or `In Review` is refused. Such a line has two possible causes, and the line alone cannot tell them apart:

- The approval was withdrawn.
- A re-review run left it there. `start` requires the artifact to read `Draft` and `open` requires `In Review`, and an aborted run leaves the file as it was (A5).

So the lead, not `amend`, settles which one it is. After an unreviewed abort, A5's selection keeps the earlier approval standing. The lead then restores the Status line to the one the approval wrote, which `<run dir>/approved-plan.md` holds, before `amend` or toss. A Status-only change does not move the review hash, so restoring the line is not an edit to record.

The refusal says this. It names the line in the decisive receipt's `approved-plan.md` and says to set it back when every later run on the plan is an unreviewed abort, and otherwise that the approval no longer stands.

Rejected: letting `amend` accept `Draft` or `In Review` when the only later runs are unreviewed aborts. The plan would then execute under a Status line that says no gate approved it, and the next reader of the file would get the wrong answer to the one question the line exists to answer.

**A4 — Refusals, each exit 1 with one line and the receipt's bytes unchanged:**

- the state is not a completed receipt: live (name `fix` or a new round), aborted, or unreadable or invalid;
- `planner` is `lead`, with the same reason `fix` gives: the author would be the only reader of its own edit;
- `--reason` blank after stripping;
- the receipt's `plan.path` is not a file;
- the plan's `Status` is not `Approved` (A3; the refusal names the line to restore);
- the review hash equals `plan.review_sha256` ("plan unchanged; nothing to amend");
- the receipt is not the run that decides the plan: `plan_runs` over the receipt's run root (the state path's grandparent) returns a refusal, a nonterminal run on the plan, or a decisive receipt (A5) with another `run_id`. The line names that run;
- no saved copy matches and no `--before` was given, or a `--before` whose hash is not the approved one (A2).

The Status, decisive-run and audit-file checks live in `_amendment_evidence_errors` (A1), so `checkpoint` meets the same refusals.

**A5 — An aborted run that no lane reviewed.** `abort` adds `unreviewed: true` to the receipt exactly when all of these hold:

- every verdict is `null`, `findings` is empty and `closure` is empty;
- the run directory holds no `round-*-findings.json`;
- the run's lane-reports directory holds no file at all, superseded ones included.

The receipt carries the key only when true. `_commit` holds every route to an aborted receipt that carries the flag, `abort` and `checkpoint` alike, to the same evidence. `validate_transition` checks the previous state's verdicts, findings and closure, and `_commit` checks the run directory. So the flag cannot be written by hand over a run that was reviewed.

`approved`'s selection (factored as `decisive_receipt(matches)` and used by `approved` and `amend`):

- Take the latest terminal receipt by stamp, ties to `aborted` as today, among receipts that are not unreviewed aborts.
- If there are none, take the latest unreviewed abort, which refuses as today, so a plan whose only runs are aborted stays refused.

Why this over the alternatives the coordinator named:

- An `abort --supersedes-nothing` flag would be the lead's word with nothing under it, no different from moving the run directory away.
- "Amend is the only route" leaves the live case stuck, because the aborted run would still be the latest and `amend` refuses a receipt that is not decisive.

The flag is derived from evidence only the state machine sees. It cannot hide a reviewer's objection: a run any lane filed on, or any round recorded findings for, still supersedes. The skills still say not to open a re-review run for a mechanical edit (A6).

A receipt aborted before this change carries no flag and still supersedes. That is the safe direction, and its recovery is unchanged.

An unreviewed abort leaves the plan's Status line at `Draft`, or at `In Review` if a round was opened, because `start` and `open` require those words and `abort` does not touch the file. `approved` does not read the Status line, so it passes once the earlier approval decides. Restoring the line is the lead's step (A3, A6).

**A6 — What the skills tell the lead.** In `plugin/skills/ralplan/SKILL.md`, after step 7, a short "After close" paragraph says:

- An edit to an approved plan after `close` is recorded with `amend` when it is mechanical: it changes no decision, scope entry, task, acceptance criterion or evidence claim. A citation repointed to where the same text now lives, a fixed link or a typo qualifies.
- Anything else, a scope path included, needs a new round on a new run.
- The lead judges, reading the diff before `amend`, and only on a run whose plan it did not write. Under `--planner lead`, every post-close edit is a new round.
- The reason says what moved and why. The stored diff lets anyone check later that the edit was as small as its reason says.
- Do not open a ralplan run to re-review a mechanical edit. If one was opened and aborted before any lane filed, the earlier approval still stands (A5). Set the Status line back to the one in that approval's `approved-plan.md`, then `amend`.

`plugin/skills/toss/SKILL.md` and the `approved` refusal line name `amend` as the route for a mechanical edit.

## Tasks

Order: T1, then T2. T2 builds on T1's `decisive_receipt` and its check fixtures.

### T1 — An aborted run no lane reviewed does not revoke an earlier approval

- **id:** `T1`
- **title:** an aborted run no lane reviewed does not revoke an earlier approval
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `dev/libexec/check-ralplan-state`, `plugin/skills/ralplan/references/state-schema.md`, `plugin/skills/toss/SKILL.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`

**Gate — parallel-ralplan's `plan_runs` is on dev.**

- Claim: `.agents/kein/plans/parallel-ralplan.md` T1 has landed on `dev`, and `approved` is built on `plan_runs`.
- Evidence method: on `dev`, `grep -n "def plan_runs" plugin/skills/ralplan/scripts/state.py` prints one line, and the body of `approved` calls `plan_runs`.
- Alternate path: if `plan_runs` is absent, stop before any edit and report that this plan waits on parallel-ralplan T1. Do not build on today's `approved`.
- Unexpected result: `plan_runs` exists, but it does not return the matching payloads with their `run_id` and `lifecycle`, or `approved` does not use it. Stop and return the plan for replanning of A4 and A5's use of it.

**Gate — paralplan's toss approval step follows the same selection.**

- Claim: paralplan's `toss` decides approval through ralplan's `approved` (or `decisive_receipt`), so A5 reaches it without an edit.
- Evidence method: on `dev`, check whether `plugin/skills/paralplan/scripts/state.py` exists. If it does, read the function behind D6 step 2 of `.agents/kein/plans/parallel-ralplan.md` and note whether it calls `approved`, or picks "the latest terminal receipt" from `plan_runs` itself.
- Alternate paths:
  - It calls `approved`: nothing more is needed.
  - It picks the receipt itself: add `plugin/skills/paralplan/scripts/state.py` and `dev/libexec/check-paralplan-state` to T1's scope for exactly two changes. Its selection becomes one call to `decisive_receipt`. One `check-paralplan-state` case runs the owner's scenario (completed, then an unreviewed abort) and shows `toss` passing step 2. It fails before the change.
  - The file is absent (paralplan's T3 has not landed): add `.agents/docs/open-threads.md` to T1's scope, with one entry saying that paralplan's toss approval step must use `decisive_receipt` and why. Add one sentence to the toss text T1 edits in `docs/{en,ko}/reference/skills.md` saying the same until it does.
- Unexpected result: the step exists but reads neither `plan_runs` nor `approved`. Stop and report.

**Gate — paralplan's own check over an unreviewed abort.**

- Claim: no case in `dev/libexec/check-paralplan-state`, if that file exists on `dev`, depends on an unreviewed aborted run superseding an earlier completed one. This gate cannot see a divergence between paralplan's `status` and `toss`; the gate above covers that.
- Evidence method: after T1's code change, run `dev/kein-dev check-paralplan-state`.
- Alternate path: exit 0, or the file is absent, and T1 needs nothing more. If the only failures are cases whose aborted fixture follows a completed run with no lane filed, add `dev/libexec/check-paralplan-state` to T1's scope. Change only those fixtures, filing one lane report before the abort, so they stay reviewed aborts. Name the cases in the commit message.
- Unexpected result: any other failure. Stop and report it; do not edit `plugin/skills/paralplan/`.

Completion condition:

- `abort` writes `unreviewed: true` under A5's conditions and never otherwise. `ABORTED_OPTIONAL` gains `unreviewed`, valid only as `true`. `_commit` and `validate_transition` refuse the flag over a run that was reviewed, by either route.
- `decisive_receipt` implements A5's selection, and `approved` uses it. Every other `approved` line, and its help row, is unchanged.
- `state-schema.md` documents `unreviewed` beside the aborted receipt and the selection rule beside the `approved` command line. `toss/SKILL.md` and the toss section of both `skills.md` files say that an aborted run no lane reviewed does not revoke an earlier approval.

Verification path: `dev/kein-dev check-ralplan-state` exits 0, then `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-state` exit 0. Both import ralplan's validator and build aborted receipts.

Pins that move in "approved plans":

- "an aborted receipt later than a completed one, ids sorting the other way" (`x-second`), "... the same way" (`q-second`) and the tie case (`t-zzz`) are built with `ap_run ... aborted`, which is now unreviewed. Each would pass, so `ap_run` gains a final `aborted-filed`: `open`, one `file-report` PASS, then `abort`. These three cases use it and keep exit 1 naming the aborted run. This proves the stamp ordering still holds for a reviewed abort.
- "the only run is aborted" (`zq-abt`) and the toss case "A plan whose only run is aborted" stay on unreviewed aborts and keep exit 1. This is the "no completed receipt before it" half of A5.

New cases. Each is marked RED (it fails against the `dev` commit the first gate observed) or unchanged half (it passes there too and pins behaviour the change must keep). A refusal case asserts the exact error text it targets, so it cannot pass on an older, unrelated refusal:

1. RED, the coordinator's case. `ap_run` completed, `sleep 1`, `start` a second run on the same plan, `abort` it without opening a round. The plan file reads `Status: Draft` after the abort; the case asserts that line, since `start` required it. The receipt carries `unreviewed: true`, and `approved` exits 0 with empty stderr. Before the change: exit 1 "is aborted".
2. RED. The same with the body edited before the second run. `approved` exits 1 with "text has changed", naming the completed run, not the aborted one.
3. Unchanged half. Reviewed aborts keep superseding. Each of the following, aborted after a completed run, gives exit 1 naming the aborted run, and its receipt has no `unreviewed` key:
   - one lane filed;
   - a filed report then `reopen-lane`, leaving only a superseded file;
   - `block --findings` with nothing filed.
4. RED for the acceptance half. Forgery refused. A hand candidate that adds `unreviewed: true` to the receipt of case 3's first run, checkpointed over its pre-abort state, is refused, and the file keeps its bytes. The same candidate over a run with nothing filed and no findings is accepted, which proves `checkpoint` is held to the evidence rather than forbidden.
5. Refusal half of case 1's acceptance. `unreviewed: false`, or `"yes"`, on a hand aborted receipt is refused by `validate_state` with "`unreviewed` is present only as true". Before the change the field-set error refuses it instead, so the case asserts the new text rather than only a refusal. The forgery in case 4 asserts its own text too: "`unreviewed` needs a run no lane reviewed" (the executor may word it, but the case pins the wording it chooses).
6. RED. toss. An approved plan followed by an unreviewed aborted run reaches the orca stub (exit 1, Orca advice), with the plan reading `Status: Draft` as case 1 left it. That shows toss reads no Status line. Followed by a reviewed aborted run (`aborted-filed`), it exits 2 naming that run with no orca call.

Doc check:

- `grep -n "unreviewed" plugin/skills/ralplan/references/state-schema.md plugin/skills/toss/SKILL.md docs/en/reference/skills.md docs/ko/reference/skills.md` prints at least one line per file.
- `git diff --stat` touches no path outside this task's scope, except the paths a gate's alternate path adds.

Rationale: the coordinator's live case, and the selection T2's `amend` needs in order to know which receipt is decisive.

### T2 — `ocs state ralplan amend`: a recorded mechanical edit on a closed run

- **id:** `T2`
- **title:** `ocs state ralplan amend`: a recorded mechanical edit on a closed run
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `plugin/skills/toss/scripts/toss.sh`, `dev/libexec/check-ralplan-state`, `plugin/skills/ralplan/SKILL.md`, `plugin/skills/ralplan/references/state-schema.md`, `plugin/skills/ralplan/references/plan-gate.md`, `plugin/skills/ralplan/references/lanes.md`, `plugin/skills/toss/SKILL.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`

Completion condition:

- `amend` exists as A1 to A4 state, with this help row and usage:
  - row: `amend|after close, record a mechanical edit to the approved plan with its reason, the text before and after, and their diff`
  - usage: `[-h] --reason REASON [--before BEFORE] destination`
  - `--reason` help: `what moved and why; the lead read the diff and it changes no decision, scope, task, acceptance or evidence`
  - `--before` help: `the approved text, when the run directory holds none; checked against the receipt's review hash`
- `close` writes `approved-plan.md` (A2).
- `approved`'s hash-mismatch line keeps its prefix `... the plan's text has changed since its approval:`. It continues: `a mechanical edit is recorded with ocs state ralplan amend <run root>/<run_id>/state.json --reason <text>; any other edit needs ralplan again, or toss with --fsd`.
- `toss.sh`'s die line reads `run ralplan on it to approval, amend a mechanical edit, or toss it with --fsd`.
- Docs:
  - `SKILL.md` carries A6's paragraph.
  - `state-schema.md` gains the `amend` command line, the `amendments` receipt field and its chain, the `approved-plan.md` and `amendments/` layout, and `--before`.
  - `plan-gate.md`'s `Approved` bullet and "Two hashes" add `amend` beside `fix` as the other recorded move of the review hash, after close.
  - `lanes.md`'s "`fix` under this mode" also refuses `amend`, for the same reason.
  - `toss/SKILL.md` and both `skills.md` (ralplan and toss sections) name `amend` as the route for a mechanical edit. Korean in the same commit.
- A6's paragraph and its "do not open a re-review run" line have had a `/kein:deliberate` verdict, and the wording follows it.

Verification path: `dev/kein-dev check-ralplan-state`, `dev/kein-dev check-fsd-flow`, `dev/kein-dev check-fsd-state` and `dev/kein-dev check-lane-guard` exit 0. `claude plugin validate plugin` exits 0. Then `dev/kein-dev check-paralplan-state` exits 0, if that file exists.

Pins that move: `want_names` gains `amend`, and the two help heredocs gain the row, usage and two argument lines above. The `approved` row is unchanged.

New cases, in a `--- amend ---` block after "approved plans", reusing `ap_run` and `fr_plan`. Every case that runs `amend` is RED against T1's commit, where `amend` is an invalid choice (exit 2). Case 7's hand receipts and checkpoints do not run `amend`. T1's validator already refuses them on its field-set check, so each asserts the new error text it targets, and is RED only on that text.

1. Happy path, and what it must prove:
   - `ap_run` completed leaves `approved-plan.md`, whose review hash equals the receipt's.
   - Repoint one body line and run `amend --reason "repoint citation"`: exit 0.
   - The receipt has `amendments == [{at, reason, from: <old>, to: <new>}]`, and `plan.review_sha256` and `plan.artifact_sha256` equal the file's.
   - `amendments/1-before.md` and `1-after.md` hash to `from` and `to`, and `1.diff` holds the removed and the added line.
   - `approved` exits 0 with empty stderr. `reconcile` reports it valid.
2. A second edit and `amend` chain: `amendments[1].from == amendments[0].to`, and the before text comes from `1-after.md`.
3. Composition with `fix`. A run approved over a `REVISE`, fixed, closed and then amended validates. Its approvals stay on `fixes[0].from`, and `approved` exits 0.
4. Refusals (A4). Each exits 1 with the named word on stderr, leaves the receipt byte-identical (`cmp`) and creates no `amendments/` entry:
   - an aborted receipt and an active state (`completed receipt`);
   - a `--planner lead` run closed and edited (`lead`);
   - `--reason "  "` (`reason`);
   - the plan file removed (its path);
   - Status set to `Draft` with a body edit (`Approved`, and the refusal names `approved-plan.md`);
   - a Status-only edit (`unchanged`);
   - an older completed receipt beside a newer completed one (names the newer `run_id`);
   - a completed receipt beside a live run on the same plan (names the live run).
5. Before text (A2's precedence):
   - With `approved-plan.md` deleted, `amend` without `--before` is refused naming `--before`.
   - `--before` of a different text is refused, naming both hashes, even while a matching saved copy exists.
   - `--before` of the saved copy is accepted.
   - Two amends, then `1-after.md` and `2-after.md` deleted, then a third edit. `amend` without `--before` skips the missing copies, finds that `approved-plan.md` does not match, and is refused naming `--before`. `amend --before <a copy of the text at amendments[1].to>` then succeeds, and `amendments[2].from` equals `amendments[1].to`.
6. The coordinator's case closes. Start from T1 case 1's state: a completed receipt, then an unreviewed abort, with the plan reading `Status: Draft`.
   - Edit one body line and run `amend` on the completed receipt: refused (A3), the stderr naming `approved-plan.md`, and the receipt byte-identical.
   - Restore the Status line to the one in that run's `approved-plan.md` and run `amend` again: exit 0.
   - `approved` exits 0, and the aborted receipt is unchanged.
7. Validator. Hand receipts, each refused by `reconcile` (valid false) and by `approved` naming the state, with the error text in parentheses asserted:
   - `amendments: []` ("`amendments` is present only when an amendment was recorded");
   - an entry with an extra key ("must use the exact amendment field set");
   - a blank reason ("requires a non-empty reason");
   - a broken chain, `from` not the previous `to` ("does not continue from the previous amendment");
   - a last `to` not equal to `plan.review_sha256` ("The last amendment must end at the plan's current review hash");
   - `amendments` on a `planner: lead` receipt ("a lead-authored plan carries no amendments");
   - `amendments` on an active state (the existing "exact resumable field set" error; unchanged half).

   The executor may word these texts differently, but each case pins the wording `state.py` uses.

   Checkpoint route (A1):
   - A `checkpoint` that appends a valid amendment and also changes `findings` is refused with `Terminal state cannot transition`.
   - A `checkpoint` that appends only a valid amendment, with the plan edited and no `amendments/` files, is refused naming the missing `1-before.md`, and the receipt stays byte-identical.
   - The same candidate, with `1-before.md`, `1-after.md` and `1.diff` written by hand and hashing correctly, is accepted.
   - The same candidate with `1-after.md` holding another text is refused naming the hash.
8. toss. An approved plan with a body edit exits 2, and stderr holds `amend`. After `amend` it reaches the orca stub (exit 1, Orca advice).

Doc check:

- `grep -n "amend" plugin/skills/ralplan/SKILL.md plugin/skills/ralplan/references/state-schema.md plugin/skills/ralplan/references/plan-gate.md plugin/skills/ralplan/references/lanes.md plugin/skills/toss/SKILL.md docs/en/reference/skills.md docs/ko/reference/skills.md` prints at least one line per file.
- `grep -n "run ralplan again, or toss with --fsd\"" plugin/skills/ralplan/scripts/state.py` prints nothing; it prints line 1381 against `a4ae9e3`.
- `grep -nE 'opus|sonnet|haiku|claude-' plugin/skills/ralplan/SKILL.md` prints nothing new.

Rationale: the owner's requirement. The docs are in the task whose behaviour they describe.

## Risks

- **An amend hides a substantive edit.** Mitigation: the lead judges only plans it did not write. The receipt records the reason. `_commit` refuses any amendment, by `amend` or `checkpoint`, whose before and after texts and diff are not beside the run with matching hashes (A1, T2 case 7). A6 names what is not mechanical. Residual: a lead who misjudges is caught only by a later reader of the diff.
- **The unreviewed flag lets a lead escape a review.** Mitigation: the flag is derived from verdicts, findings, closure and files on disk, and checked on every route to an aborted receipt (T1 cases 3 and 4). Residual: a lane that saw the text but never filed, a Codex lane whose output the lead read and did not file, leaves no trace. That run counts as unreviewed. Filing is already the skill's rule for every lane.
- **Concurrent plan drift.** parallel-ralplan's T1 rewrites the same function and the same doc paragraphs. Mitigation: T1's first gate, and building on `plan_runs` rather than today's `approved`.
- **paralplan's `toss` disagrees with `approved` on an unreviewed abort.** Its `status` would then call the plan approved while its `toss` refuses it. Mitigation: T1's paralplan gate reads the landed toss step. If the step picks the receipt itself, T1 routes it through `decisive_receipt` with a failing-first case. If the step has not landed, T1 records the requirement in `.agents/docs/open-threads.md` and the toss docs.
- **Rollback.** The old validator refuses any receipt carrying `amendments` or `unreviewed`. `approved` returns at the first invalid state that names the plan, before it looks at any other run, so another ralplan run would not clear the refusal. Before or with a revert, every such receipt under each run root must be rewritten to the old shape, or its run directory moved out of the run root:
  - On a completed receipt, drop `amendments` and set `plan.review_sha256` back to `amendments[0].from`. Set `plan.artifact_sha256` to the hash of `approved-plan.md`, or of `amendments/1-before.md` when that is the text at `amendments[0].from`. The plan file itself then no longer matches, and the plan needs a new round or a revert of its text.
  - On an aborted receipt, drop `unreviewed`. It then supersedes again, as it did before T1.

  fsd imports the same validator (`plugin/skills/fsd/scripts/state.py`), so an unconverted receipt joined to an fsd run also reads as invalid there.

## Open Questions

- **Should `fix` also save its before and after texts?** A fix is reviewed only by the lead's reading of a diff, like an amend, and today leaves no text behind. Doing so would make every post-approval move auditable the same way. It is outside the owner's requirement.
