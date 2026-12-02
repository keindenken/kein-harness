# Remove the fsd Stop hook's running-stage block

Status: Draft — executable as written; the approach is the owner's decision, and the two judgement calls the plan makes itself (removing closeout.md's "Bringing the run to rest" section, and splitting the open Stop-guard residual) are argued in place and listed under Open Questions in case the owner wants the other answer.

report-to: term_7facc7ba-fcfa-4d51-9a15-962bad8762ae

## Outcome, scope, non-goals

Classification: focused removal in one hook mode, with its checks and prose.

Requirement (owner): the fsd Stop hook keeps exactly one block, the gap block. The second block — an `active` run, `gap()` reporting no gap, and a running stage that is neither `interview` nor an interactive document stage — goes, together with the `background_tasks` lane exemption that exists only to relax it, and everything else that exists only for it.

Evidence for the decision: `.agents/docs/skills/fsd/261202-stop-block-false-positives.md` — 1025 fsd Stop blocks over 17 sessions; 956 changed nothing; the running-stage block caught no dead lane; a few pushed leads into harmful acts (pausing or closing a run on a question to get past the hook, a background `orca orchestration check` loop); the 14 gap blocks all led to real state work.

After the change, an `active` run with no gap allows Stop whatever stage is entered.

Unchanged, byte for byte in behaviour: the gap block (`_gap_action`, the `<state>` substitution), the bounded guard (`_stop_guard_allows`, `_block_stop_bounded`, `STOP_BLOCK_CEILING`, `STOP_GUARD_FILE` / `stop-guard.json`, the per-`prompt_id` count and the `state.json` SHA-256 re-arm), `pre-write`, `post-skill`, `post-bash`, the off-switch, and every fail-open path.

Non-goals:

- The `interactive` field on document stages stays in `state.py`, the schema and `start --interactive`: it still defines "the last interactive stage" that `SKILL.md`'s "After the last interactive stage, ask nothing" and `references/decision-policy.md` read. Only its Stop-hook meaning goes.
- `plugin/hooks/bg-shell-watch.py` keeps its own lane test (it imports nothing from `hook.py`); only one parenthetical in its docstring changes.
- The kein-findings record `261122-stop-hook-payload-lists-running-background-tasks` is a runtime fact and stays.
- Historical plans and requirements under `.agents/kein/plans/`, `.agents/kein/requirements/`, `.agents/kein/retros/`, and `.agents/docs/skills/execute/` that mention `_active_no_gap_reason` or the rest procedure are records and are not edited.
- No version bump (release is the `bump-version` skill's job, separately).

## Repository facts this plan rests on

`plugin/skills/fsd/scripts/hook.py` (562 lines at `ea0e3ed`):

| Symbol | Used by | Fate |
|---|---|---|
| `_active_no_gap_reason` | `mode_stop` second block only | delete |
| `_running_stage` | `mode_stop` second block only | delete |
| `_is_interactive_document` | `mode_stop` second block only | delete |
| `_lane_still_running` | `mode_stop` second block only | delete |
| `_is_lane_command`, `_has_control_token`, `_REDIRECT_TOKENS` | `_lane_still_running` only | delete |
| `_looks_shell_substituted`, `_chain_segments` (and the heredoc/assignment helpers under it) | also `mode_post_bash` / `_matched_segments` | keep |
| `_document_stage_for_skill`, `_completed_document`, `_is_same_file` | `post-skill`, `pre-write` | keep |
| `_gap_action`, `_stop_guard_allows`, `_block_stop_bounded`, `_block_stop`, `STOP_BLOCK_CEILING`, `STOP_GUARD_FILE` | gap block | keep |
| imports (`hashlib`, `re`, `shlex`, `Path`, typing names) | all still used by kept code | keep; re-check with a lint pass after deletion |

Prose in `hook.py` that describes the removed block: the module docstring's second paragraph (from "`stop` alone also blocks on one further condition" through "lifted when the payload's `background_tasks` … (`_lane_still_running`)", and "Both Stop blocks are bounded"), `mode_stop`'s first comment ("Every block below"), and the two comments after the gap block (lines 453 and 455).

`dev/libexec/check-fsd-hooks` (3058 lines) is the only check that imports or drives `hook.py` (`grep -rln "hook.py\|mode_stop\|_running_stage" dev/libexec` returns only it). `check-fsd-state` and `check-fsd-flow` do not assert either Stop block or pin any prose this plan changes; they are run as regression only. What in `check-fsd-hooks` depends on the removed block:

- Helpers: `assert_new_no_gap_reason_property` (line 361), `_expected_active_no_gap_reason` (line 467), `CLOSEOUT_MD` (line 20, used only by those and by `rest-procedure-in-closeout`), the `hook_module` import inside `_section_stop_background_tasks` (the file's only import of `hook.py`), and `assert_diagnosis_names` (line 456), whose four callers (lines 800, 822, 845, 1750) exist only to make a forbidden-substring check on the removed reason non-vacuous.
- Sections built only for the removed block: `stop-background-tasks`, `pipeline-running-stage`, `rest-procedure-in-closeout`.
- Sections that assert the removed block along the way (each `assert_new_no_gap_reason_property` call, each exact comparison against `_expected_active_no_gap_reason`, and each `assert_stop_blocks(..., "<stage> is the stage running")`): `execute-blocked-parked` (625), `postskill-ralplan-forms` (801), `live-running-stages` (823, 846), `closeout-path-end-to-end` (1125), `active-no-gap-block` (1772–1787, 1840, 1887, plus the all-`skipped` `None`-running fixture at 1891 and the off-switch fixture at 1150), `chain-hooks` (2188), `pipeline-stop` via `_pipeline_stop_to_rest` (2420) and at 2452, 2472, 2515, `document-postskill` (2620), `document-stop` (2707, 2712, 2743, 2748, and the interview-by-name and two-document fixtures).
- `stop-guard-rearm` drives only the gap block (`gap_text = "invoke /kein:interview"`), so the guard's whole contract stays proven without the removed block.
- The final success line in `main()` (line 3054) describes the removed block, the lane exemption, and the rest procedure.

Prose elsewhere:

- `plugin/skills/fsd/SKILL.md` line 29: "keep a turn from ending while the run is still live — only an interactive stage … and the still-running check also lets a turn end while a background subagent or `ocs team`/`ocs ask` lane is running … a gap still blocks."
- `plugin/skills/fsd/references/closeout.md` "## Bringing the run to rest" (line 41 to end): its first paragraph describes the removed block; the rest is the pause/end procedure the block's reason pointed at. Nothing else points to it: `SKILL.md` sends the lead to closeout.md only "when `execute`'s last plan task is accepted", and "After `execute` ends" steps 1–5 already carry closeout, close, respan, halt and the halt-says-close-would-succeed loop. Plan `.agents/kein/plans/260926-fsd-slice-chain.md` D10 created the section as the block reason's pointer target.
- `plugin/skills/fsd/scripts/state.py` line 3007, the `--interactive` help: "so a turn may end while it runs".
- `plugin/hooks/bg-shell-watch.py` line 6: "(the same line `fsd`'s stop hook draws)".
- `docs/en/reference/configuration.md` and `docs/ko/reference/configuration.md` line 142 (the `Stop` row); `docs/en/reference/skills.md` and `docs/ko/reference/skills.md` line 95; `docs/en/concepts.md` and `docs/ko/concepts.md` line 86; `docs/en/guides/customizing.md` and `docs/ko/guides/customizing.md` line 64 — each says the hooks keep a turn from ending while the run is live or while a non-interactive stage runs.
- `.agents/docs/skills/fsd/open.md` item "Stop 가드의 재무장이 fsd `state.json`만 본다 — 2026-12-02 제기" (line 92): paragraph 1 is the mid-execute re-arm residual; paragraph 2 is the two-sessions-alternating-`prompt_id` and background-wakeup-`prompt_id` residuals.

## Step 1 — Remove the block from `hook.py` and rewrite `check-fsd-hooks` to the one-block contract

Purpose: the code change and the checks that prove it, landing together.

Affected: `plugin/skills/fsd/scripts/hook.py`, `dev/libexec/check-fsd-hooks`.

Required behaviour in `hook.py`:

- `mode_stop` is: off-switch / no run / unreadable state → allow; `gap()` → if `_gap_action` returns an action, `_block_stop_bounded(payload, state_path, action)`; otherwise allow. No other condition reads `lifecycle`, `stages`, `pipeline` or `background_tasks`.
- The seven symbols marked "delete" above are gone; nothing kept references them.
- The module docstring's second paragraph says `stop` blocks only on a `gap()` row, that this block is bounded by `_stop_guard_allows` (keep the existing sentence on `prompt_id`, `STOP_BLOCK_CEILING`, the unchanged-`state.json` repeat, and why `stop_hook_active` is not read), and that a run with no gap allows Stop whatever stage is entered. `mode_stop`'s comment speaks of the one block, not "every block below". No comment or docstring in the file mentions a running stage, an interactive stage exemption, `background_tasks`, a lane, or `closeout.md`.

Required behaviour in `check-fsd-hooks`:

- Delete `assert_new_no_gap_reason_property`, `_expected_active_no_gap_reason`, `CLOSEOUT_MD`, `assert_diagnosis_names` and its four calls, and the sections `stop-background-tasks`, `pipeline-running-stage`, `rest-procedure-in-closeout` (functions and `SECTIONS` entries).
- Every remaining call that asserted the removed block becomes an `assert_stop_allows` over the same fixture at the same point, with its label saying the run is active with no gap and Stop allows (for example, `"row5 post-resume, execute still blocked, no gap -- Stop allows"`). This applies at `execute-blocked-parked`, `postskill-ralplan-forms`, `live-running-stages` (execute and ralplan fixtures), `closeout-path-end-to-end` (after `closeout` is entered), `chain-hooks` (slice 2 execute running), `_pipeline_stop_to_rest` (after `closeout` is entered), `pipeline-stop` (2452, 2472, 2515), `document-postskill` (2620), and `document-stop` (the non-interactive branches at 2707 and 2712, which then match the interactive ones; keep the `interactive in (False, True)` loop because it still proves the Approved/Aborted rows block regardless of the flag).
- Rename section `active-no-gap-block` to `active-no-gap-allows` (function and `SECTIONS` entry; no other file references the name outside historical plans). Its first fixture (repository path with a space, `execute` entered, nothing linked) asserts Stop allows on a payload with `stop_hook_active: false`, again with `stop_hook_active: true`, and that `stop-guard.json` does not exist beside `state.json` afterwards — the last proves a no-gap Stop never reaches the guard. Drop that section's off-switch fixture (an allow over an allow proves nothing), the `running-linked` fixture and the all-`skipped` `None`-running fixture (both exist only for `_running_stage`), and the `pause-exit` fixture's first block assertion (its `assert_stop_allows` after `close` stays only if the executor keeps the fixture; `paused-lifecycle` already proves a paused run allows, so deleting the whole fixture is also acceptable). Keep the `halted`, `aborted`, `halt-guard`, `halt-fixable` and `halt-end` fixtures; they test terminal-lifecycle allow and `close`/`halt` refusals that closeout.md step 4 still relies on.
- In `document-stop`, delete the interview-by-name fixture and the "only the running one decides" two-document fixtures (they exist only for the interactive exemption); keep the malformed-state fixtures.
- Rewrite every `# Case:` header and inline comment that described the removed block so it states what the section now proves; no header, comment, label or message in the file says "stage running", "background_tasks", "lane", "rest procedure" or "Bringing the run to rest".
- Rewrite the final success line in `main()` to drop the running-stage block, the lane exemption, the rest procedure, the "naming execute as the stage running" clause and "pre-write … is never touched by the active-no-gap block"; it says instead that an active run with no gap allows Stop whatever stage is entered, interactive or not. The gap-row, guard, off-switch, stdin, pre-write, post-skill, chain, worktree and document clauses stay.

The assertion that carries the requirement, in `active-no-gap-allows`:

```python
assert_stop_allows("active-no-gap: execute entered, nothing linked, no gap", work)
assert_stop_allows("active-no-gap: the same with stop_hook_active set", work, stop_hook_active=True)
if (state_path.parent / "stop-guard.json").exists():
    failures.append("active-no-gap: a no-gap Stop wrote the guard's counter")
```

Dependencies: none.

Acceptance criteria:

1. `grep -nE "_active_no_gap_reason|_running_stage|_is_interactive_document|_lane_still_running|_is_lane_command|_has_control_token|_REDIRECT_TOKENS|background_tasks|stage running|Bringing the run to rest" plugin/skills/fsd/scripts/hook.py dev/libexec/check-fsd-hooks` prints nothing.
2. `python3 -m pyflakes plugin/skills/fsd/scripts/hook.py` (or, if pyflakes is absent, `python3 -m py_compile` plus a grep that every remaining `import` name is used) reports no unused import or undefined name.
3. `dev/kein-dev check-fsd-hooks --list` shows `active-no-gap-allows` and none of `active-no-gap-block`, `stop-background-tasks`, `pipeline-running-stage`, `rest-procedure-in-closeout`.
4. `dev/kein-dev check-fsd-hooks` exits 0 and prints the rewritten success line.
5. `stop-guard-rearm`, `stop-off-switch`, `entry-stage-pending`, `interview-completed-approved`, `ralplan-completed`, `interview-aborted`, `chain-hooks`, `stage-flags-stop-reason` and the `worktree-session-*` sections are unchanged in what they assert (diff shows no edits to their bodies beyond comment text), so the gap block and the guard are proven exactly as before.

**Gate — RED proof that the new allow assertions bite.**

- Claim: the rewritten `active-no-gap-allows` and `live-running-stages` sections would fail against the pre-change `hook.py`, so they are not vacuous.
- Evidence method: export the pre-change plugin tree to the scratchpad with `git archive ea0e3ed plugin | tar -x -C <scratch>`, then run the rewritten check directly against it: `KEIN_ROOT=<scratch>/plugin python3 dev/libexec/check-fsd-hooks --only active-no-gap-allows,live-running-stages` (not through `dev/kein-dev`, which overwrites `KEIN_ROOT`). Expected: exit 1, with failures naming "stop hook did not allow" for the execute and ralplan fixtures. Then the same command with `KEIN_ROOT=plugin` (the changed tree) exits 0.
- Alternate path: if the old tree fails for a reason other than the old block (for example the rewritten section calls a helper the old tree lacks), narrow the RED run to the one assertion block by running only `active-no-gap-allows` and read its failure text; it must still name "did not allow".
- Unexpected result: the old tree passes the rewritten sections. Stop: the allow assertions are not reaching a no-gap active run, and the fixtures must be fixed before anything else lands.

While iterating, run only the sections being edited with `--only`; the full `check-fsd-hooks` run happens once, at acceptance criterion 4.

Rollback: the step is one commit's worth of change in two files; `git revert` restores the block and its checks together.

## Step 2 — Prose that described the block

Purpose: no shipped prompt, reference or human doc still tells a lead or user that fsd keeps a turn from ending mid-stage or exempts background lanes.

Affected: `plugin/skills/fsd/SKILL.md`, `plugin/skills/fsd/references/closeout.md`, `plugin/skills/fsd/scripts/state.py` (help string only), `plugin/hooks/bg-shell-watch.py` (docstring only), and the en/ko pairs `docs/{en,ko}/reference/configuration.md`, `docs/{en,ko}/reference/skills.md`, `docs/{en,ko}/concepts.md`, `docs/{en,ko}/guides/customizing.md`.

Required behaviour:

- `SKILL.md` line 29: the hooks catch a stage transition that was announced but not taken, and keep a turn from ending while that transition is owed. The interactive-stage exemption and the still-running/lane sentence go. The rest of the paragraph (the pointer join, the interview linked by a hook) stays.
- `closeout.md`: delete the whole "## Bringing the run to rest" section. Reasoning: its first paragraph describes the removed block, and its procedure existed as that block's pointer target (D10 of `260926-fsd-slice-chain.md`); nothing else points to it, and "After `execute` ends" steps 1–4 already hold closeout, close, respan, halt and the halt-says-close-would-succeed loop. The evidence names "pause or close the run on a question to get past the hook" as one of the harmful acts this section enabled. If the owner wants a mid-run stop procedure kept as general guidance, see Open Questions.
- `state.py` `--interactive` help: "comma-separated document stages whose skill talks with the user (the interview is interactive by name)" — drop "so a turn may end while it runs". No check pins this string (`grep -rn "a turn may end" dev/libexec` finds only the comment that Step 1 rewrites).
- `bg-shell-watch.py` docstring: drop "(the same line `fsd`'s stop hook draws)"; the sentence still says why subagents and `ocs team`/`ocs ask` shells are left alone.
- `configuration.md` `Stop` row, en and ko: blocks the end of a turn when a stage transition was announced but not taken; the non-interactive-stage clause and the lane sentence go.
- `skills.md` line 95, `concepts.md` line 86, `customizing.md` line 64, en and ko: "keep a turn from ending while the run is (still) live" becomes "keep a turn from ending while a stage transition is owed" (or the equivalent short wording); the bounded-guard sentence in `skills.md` stays.
- Each en/ko pair changes in the same commit, with the same meaning.

Dependencies: Step 1 (the prose must describe the code as it is after Step 1).

Acceptance criteria:

1. `grep -rnE "still-running|non-interactive stage|비대화형 단계|Bringing the run to rest|the same line .fsd.s stop hook|a turn may end while it runs" plugin docs README.md README.ko.md` prints nothing. (Plain "still running" is not in the pattern: `state.py`'s `gap`/`status` docstrings at lines 1726 and 1786 use it correctly for gap semantics and stay.)
2. `grep -rnE "while the run is (still )?live|살아 있는 동안 턴" docs plugin` prints nothing.
3. `git diff --stat` shows each changed file under `docs/en/` paired with the same relative path under `docs/ko/`.
4. `claude plugin validate plugin --strict` passes.
5. `dev/kein-dev check-bg-shell-watch` exits 0 (docstring-only change, run as a guard against a stray edit).

## Step 3 — Records in `.agents/docs/skills/fsd/`

Purpose: the open residual that exists because of the removed block is closed with its reason, and what still applies to the gap block alone stays open.

Affected: `.agents/docs/skills/fsd/open.md`, `.agents/docs/skills/fsd/closed.md`, optionally `.agents/docs/skills/fsd/261202-stop-block-false-positives.md`.

Required behaviour:

- Move the item "Stop 가드의 재무장이 fsd `state.json`만 본다 — 2026-12-02 제기" verbatim from `open.md` to the end of `closed.md`, under its own heading, with a `Closed 2026-12-02` line before the verbatim text: the running-stage block is removed (cite the commit), so no block depends on progress inside a stage run; the gap block's reason changes whenever its row changes, and the rows clear through fsd commands or child receipts that change the reason, so re-arming on the fsd `state.json` alone is enough for it; and the mid-execute idle stop that paragraph 1 called narrowed-not-closed is now accepted by the owner on the evidence in `261202-stop-block-false-positives.md` rather than guarded. Say that paragraph 2 carries over as a new open item.
- Add a new `open.md` item, in Korean to match the item it came from, holding paragraph 2's two residuals scoped to the gap block: two sessions on one run alternating `prompt_id` defeat the per-turn ceiling because the record is per run (fix: key the record by `prompt_id`); the `prompt_id` of a Stop woken by a background task with no user prompt is unmeasured, and either answer only allows or restarts the 3-block budget. Note that with only the gap block left (14 blocks in the measured data, all followed by real work) both are lower-stakes than when the item was raised. Its **Reopen when**: a gap block is seen repeating past the ceiling in one session, two sessions are seen attached to one fsd run, or the Stop guard is next changed.
- Optional: append one line to `261202-stop-block-false-positives.md` recording the decision and the commit that removed the block. The measurement itself is not edited.

Dependencies: Step 1 (the commit to cite).

Acceptance criteria:

1. `grep -n "재무장이 fsd" .agents/docs/skills/fsd/open.md` prints nothing, and the same grep on `closed.md` finds the moved heading followed by a `Closed 2026-12-02` line.
2. `open.md` holds a new item naming `prompt_id`, the per-run record, the background wakeup, and a **Reopen when** line.

## Verification, end to end

Run once, after all three steps, from the repository root:

```sh
dev/kein-dev check-fsd-hooks
dev/kein-dev check-fsd-state
dev/kein-dev check-fsd-flow
dev/kein-dev check-bg-shell-watch
claude plugin validate plugin --strict
```

All exit 0. `check-fsd-state` and `check-fsd-flow` are regression only: neither drives `hook.py`, and a failure there means an unintended edit to `state.py` beyond the `--interactive` help string, which stops the sequence until that edit is found. The Step 1 gate's RED run is the mutation proof; no further mutation run is needed, because the remaining gap-block and guard assertions are unchanged and were already proven before this change.

Commit split suggestion (the lead decides): Step 1 as `fix(fsd): ...`, Steps 2–3 as `docs(fsd): ...`, or all three in one commit; en/ko pairs must not be split across commits.

## Risks

- **A stray reference to a deleted helper survives in a comment or a check message.** Caught by Step 1 criterion 1 and Step 2 criteria 1–2. Prevented by deleting the helpers rather than stubbing them, so any live call would also fail `check-fsd-hooks` with a `NameError`.
- **The rewritten allow assertions are vacuous** (the fixture never reaches an active no-gap run). Caught by the Step 1 gate's RED run against the old tree.
- **A kept section silently loses gap-block or guard coverage** while being edited. Caught by Step 1 criterion 5 (those sections' bodies are not edited) and by the full run.
- **Deleting "Bringing the run to rest" removes guidance a lead still wants** when it judges mid-stage that a run should stop. Mitigation: closeout.md's "After `execute` ends" still carries close, halt and respan, and `SKILL.md`'s ask-nothing rule routes decisions through questions and closeout; the alternative is in Open Questions.
- **The real-world failure the block was written for (a lead ending a turn on a dead lane) returns.** Accepted by the owner on the evidence (no dead lane caught in 1025 blocks); recorded in `closed.md` by Step 3 so a recurrence has a trail.

## Open Questions

- Should closeout.md keep a trimmed "Bringing the run to rest" (the pause/end procedure without the paragraph about the hook) as general guidance for a lead that decides mid-stage to stop? The plan deletes it because nothing points to it and the evidence ties it to harmful pauses; keeping it would need a pointer from `SKILL.md` to be reachable, and the deleted `rest-procedure-in-closeout` check section would come back to pin it.
- Should the two `prompt_id` residuals become a separate open item (the plan's choice) or stay inside the closed item as "not closed by this change"? The repo rule moves closed items whole, so the plan splits them; the owner may prefer a single record.
