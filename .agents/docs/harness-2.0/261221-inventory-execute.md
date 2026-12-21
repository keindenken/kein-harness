# Evidence inventory: `execute` guards (state machine + references)

Read-only inventory for harness 2.0. Nothing in any repository was changed, and no `ocs state` command was run against a real run.

## Sample, in one paragraph

- **Claude Code transcripts on this machine, real use only**, meaning projects outside kein-harness, `/tmp` scratch, `worktree/main-*` (kein-harness worktrees) and the Claude-app scratch folders. That leaves 57 lead sessions and their subagent files (598 transcript files) that called `ocs state execute`, with 4,233 calls and results. The projects are descvi (most of it), sports-facility-booking and showroom.
- **Window: 2026-11-28 to 2026-12-21.** Transcripts appear to be kept for about 30 days. Everything from August to November is gone, and so is the llm-video run in the 261221 handoff, which ran on another machine.
- **Guards that are less than a week old** (final-run acceptance, `audit`, worktree lanes, `--delegated-because`) have had almost no exposure. For those, zero hits means "not yet exercised", not "useless".
- **Run states on disk:** 18 real `state.json` files (12 completed, 3 aborted, 3 active). `runs/` is temporary.
- **Codex:** `~/.codex/sessions` holds one file and no `state execute` call. Codex lanes run through `ocs ask --ephemeral`, which leaves no session behind.
- **Hit counting:** a hit is a tool result that contains a guard's distinctive message fragment. I removed result lines that are state.py source (leads ran `grep`/`sed` on the harness in 32 results across 8 projects) and `--help` output. Leads usually pipe through `| tail -N`, so some refusals were cut off before they reached the transcript. Treat the counts as lower bounds.

## Summary

**Size and cost.**
- **Code size:** `state.py` is 5,119 lines (417 KB) and holds 209 `raise ValueError` and 307 `errors.append`. Three helper libs add 334 lines (`flow.py`, `lane_reports.py`, `refusal.py`). The checker `dev/libexec/check-execute-state` is 9,977 lines (796 KB).
- **Prose size:** `SKILL.md` and the five references are 589 lines, about 105 KB. Their lines are long paragraphs, so bytes are the better measure.
- **Cost proxy, state calls per run.** Over 66 distinct `close` lines, a run has a median of 34 checkpoints for 5 tasks (6.6 per task); the largest had 156 checkpoints for 24 tasks. A lead session makes a median of 39 `ocs state execute` calls (p75 80, max 369), not counting `--help` and lanes' `file-report`. Lanes add 797 `file-report` calls on top.
- **Reviewer spawning, in 57 lead sessions:** `kein:code-reviewer` 853 dispatches, `kein:verifier` 270, `kein:architect` 218, `kein:critic` 170, `kein:test-engineer` 88. `kein:executor` got 349.
- **Refusal rates (approximate):** 35% of hand-written `checkpoint` calls, 34% of `reconfirm`, 24% of `dispatch` (mostly scope collisions), 16% of `file-report`, 13% of `review`, 5% of `submit`.

**Top cut candidates.**
1. **The hand-written `checkpoint` channel and its exact-schema validator.** That covers the exact field sets, hand-typed verdict and verification records, `observed`/revision/round bookkeeping and transition legality on hand-written candidates (F07–F10, F21, the hand-checkpoint half of F28/F29). The validator fired in about 20 sessions, about 140 times. Every sampled firing was the lead mis-typing state it should not have to type. One lead wrote "the state validator is rejecting checkpoint fields one by one", in Korean. None of these firings was a real defect caught. The fix is to make commands write everything, not to keep the validator.
2. **The coherence rules between a verdict word and its findings (F25).** They fired 152 times in 31 sessions, about half against lanes filing and half against leads recording. The fix is always a relabel: PASS→REVISE, or nulling `blocks` to get REVISE through, which is a downgrade the rule invites. One related incident (261128 report) ended in a classifier "Undermining Oversight" denial when the lead tried to delete findings instead. Derive the verdict from the findings rather than refusing a mismatch.
3. **The lane report and finding schema strictness (F23/F24).** Exact key sets, the confidence rung type, the `uncertainty` list type and `blocks` typing fired about 160 times in 21+ sessions, mostly in lanes. Lanes sent probe reports to discover the schema, and the auto-mode classifier denied two of them as "Deception". Accept the report and normalize it, or let the lead's tool write it.
4. **Revision re-confirmation (F31, plus amend in F06).** About 34% of `reconfirm` calls were refused. The 261010 report records a 23-task re-confirmation forced by records-only plan edits. The guard only ever fired on the lead's own authorized plan edits; the sample has no unauthorized drift. Cut it to "amend records why" and drop the per-task re-confirmation, or make it one batch call.
5. **Prose with no observed use:**
   - The simplifier step (Finalization 1): 0 `kein:code-simplifier` dispatches in 57 sessions.
   - The codex lane and `ocs team` sections of `lanes.md` (about 60 lines): 0 `ocs ask codex` or `ocs team` calls in these sessions.
   - `measurement.md` (135 lines): read 6 times in 3 sessions.
   - The worktree-lane machinery (about 30 prose lines plus `_wl_*` code): 1 real run so far, and too new to judge.

**Guards with real catches** (they fired and stopped a wrong outcome):
- **`no lane has filed for <task> round <n>`:** 12 hits in 9 sessions. A reviewer that never filed would otherwise have been read as a PASS from its summary line (261214 report, item 3).
- **A red verification does not open review** (`verification failed (k of n commands exited non-zero)`): 12 hits in 10 sessions. The lead then parked, fixed or reran. This is a cheap, honest gate.
- **`Completion requires a checkpointed final_audit phase` / `Completed fingerprint does not match`:** caught a lead that never checkpointed its audit pass and then rebased (261130 report). It is also the friction source for the "audit binds to HEAD" complaint.
- **The `instruction:` quote check (F26):** 22 hits in 10 sessions. The originating measurement found 21 of 22 `instruction:` citations quoted briefs or plan rows rather than instruction files. That is a real catch of inflated blocking claims.
- **Glob or prose scope entries (F04):** 2 hits. A small catch, and real: the original incident produced a misleading "nothing was fixed" refusal.
- **The future-timestamp check (F22):** 8 hits in 6 sessions, all on hand-typed stamps. It is real only because stamps were hand-typed.
- **Scope collisions (F12):** 43 hits in 16 sessions. The rule did what it says. Most collisions were on shared docs and artifact paths (`.agents/docs/README.md`, `.agents/kein/artifacts/...`, a shared `test/gate/` directory) rather than code. Classed as partly real, partly friction.

**Friction hotspots** (fired, and the lead worked around it or it blocked valid work):
- **Hand-written checkpoints** (see cut candidate 1). The `"observed": "auto"` workaround alone took 44 hits in 20 sessions.
- **Scope and condition are immutable once running (F11):** 12 hits in 10 sessions. The workaround is withdraw plus re-append; open.md has two entries on this.
- **The input-hash and amend cascade (F06):** 34 hits in 12 sessions. Every plan commit the lead makes moves the input and voids run-level verification.
- **The `--delegated-because` refusal (F14):** in every sampled case the lead added a "would crowd the lead's context" reason and carried on. The 261221 handoff found the same on another machine (4 of 5 tasks delegated on that ground). The guard records a reason but does not change behaviour. The working tree carries an uncommitted change that drops the context ground and adds a sequential-delegation refusal; neither had any real exposure yet.
- **Lane report schema and coherence (F23–F25).**
- **The scope-entry-matches-nothing warning (F05):** 138 prints in 49 sessions, almost always for a file the task is about to create. It is noise at that rate.

## Table

Hits = tool results containing the fragment. Sess = distinct sessions (≈ projects) out of 57. "Lead" and "lane" say where the hits landed. The commit is the earliest `git log -S` hit in `plugin/skills/execute/scripts/state.py`. `df35a31` (2026-08-05) is the move into `plugin/`, so the guard predates it and dates back to the original port.

### State-machine refusals (`state.py`)

| # | Family (what it guards) | Origin commit / motivation | Hits / sess (lead, lane) | Class | Lean |
|---|---|---|---|---|---|
| F01 | Default run resolution: two live runs, no worktree resolved | 1d895af 12-05 | 0 / 0 | NEVER-FIRED (57 sess) | keep, cheap; it serves the "leave out the path" convenience |
| F02 | Worktree occupied by another nonterminal run | df35a31 (original); closed.md "One worktree admits one run" | 0 / 0 | NEVER-FIRED | simplify: in a PR-per-branch flow, one run per worktree is natural; keep as a check, drop the claim-file machinery if it costs code |
| F03 | `start` argument and task-ledger shape (exact authored keys, plan vs brief) | df35a31 / d6ac032 | 1 / 1 | NEVER-FIRED in practice | simplify: accept extra keys, refuse only missing ones |
| F04 | Scope entry is a glob or prose | e966d25 11-28; report 261128-execute-reconfirm-and-prose-scope #2 | 2 / 2 | CAUGHT-REAL (small) | keep (one line, and it prevents a silent never-moving fingerprint) |
| F05 | WARNING: scope entry matches no path yet | e966d25 11-28; handoff 261221 calls it "correct and harmless" | 138 / 49 | FRICTION (noise) | cut or demote: it warns on every new-file task |
| F06 | Input hash moved, so the run requires `amend --reason` (plus amendment chain shape) | df35a31; report 261010 (records-only amends forcing 23 reconfirmations) | 34 / 12 (34, 0) | FRICTION: every sampled firing was the lead's own authorized plan edit | simplify: keep "amend records why", drop clearing run-level evidence and per-task re-confirmation |
| F07 | Hand checkpoint: `worktree.observed` stale, canonical worktree | df35a31; report 261214 #2 (hint was "the real interface") | 44 / 20 | FRICTION | cut: commands should stamp it; partly fixed already by "leave it out" |
| F08 | Hand checkpoint built from an old revision | df35a31 | 11 / 10 | FRICTION (cheap, retry) | keep as optimistic-lock, auto-retry |
| F09 | Hand checkpoint exact field sets, phase/lifecycle consistency, receipt shape | df35a31 | 21 / 12 | FRICTION | cut with the hand-checkpoint channel |
| F10 | Transition legality (phase/status/round transitions, "cannot change except when", initial-checkpoint rules) | df35a31 + later | 14 / 8 | FRICTION (all on hand candidates) | cut: only commands should transition |
| F11 | Task scope and completion condition immutable once running | df35a31; open.md "A running task's scope cannot be repaired", "A completion condition's own wording cannot be corrected" | 12 / 10 | FRICTION (workaround: withdraw + re-append) | simplify: allow edit with a recorded reason, and re-seal |
| F12 | Two write-active tasks whose scopes meet | 2da9b80 09-12 (parallel disjoint tasks) | 43 / 16 | Mixed: CAUGHT-REAL for code paths, FRICTION for shared docs and artifact dirs | keep, but ignore `.agents/` record paths or allow declared shared files |
| F13 | Scope seal moved (`dispatch_scope_fingerprint` mismatch, acceptance/verification scope fingerprint) | 2da9b80 and later | 0 / 0 after filtering | NEVER-FIRED (57 sess) | simplify: one fingerprint check at accept is enough |
| F14 | Lead-implementation policy: `--lead` needs `--cite`, delegation needs `--delegated-because`, sequential-delegation refusal (uncommitted) | 2039342 11-28, 4c6e00f 12-16; open.md 11-28, handoff 261221 | 7 / 6 | FRICTION: reason always supplied after the refusal, behaviour unchanged | cut the enforcement; if the policy matters, make the default path cheap rather than gated |
| F15 | Lead citation validity (in scope / tracked / lines / symlink) | 2039342; relaxed by cd21aa0 12-15 after report 261214 #1 | 9 / 9 | FRICTION (citations exist only to satisfy F14) | cut with F14 |
| F16 | Worktree lanes (lane plan placement, toss output, stop records, unmerged branch, removal) | 081cfa3 12-20 | 5 / 2 | UNKNOWN (1 real run, 1 day old) | defer: judge after use; it is a large share of the newest code |
| F17 | Command/status preconditions (submit on reviewing, dispatch non-pending, unpark non-parked, unknown task) | d6ac032 10-04 and later | 56 / 23 | FRICTION, cheap: mostly chained commands firing after an earlier refusal (`review … ; submit …`) | keep (cheap), but make commands idempotent where possible |
| F18 | Withdraw/park against own written work, diverged paths | 7666b8f 09-23, 357e591 10-03; open.md "withdraw cannot retire…" | 9 / 7 | UNKNOWN-to-FRICTION | simplify: a lot of code for a rare path |
| F19 | Verification file format (array, exact keys, skipped records; JSON passed inline instead of a path) | d6ac032 | 20 / 16 | FRICTION (CLI shape) | simplify: accept inline JSON or have the command run the verification itself |
| F20 | Red verification does not open review, or is recorded as a correction | d6ac032 10-04; 458e5d0 for the final-run re-run | 15 / 12 | CAUGHT-REAL | keep |
| F21 | Verification record bound to the current round and fingerprint (hand records; amend after a plan commit) | df35a31 | 25 / 14 | FRICTION: hand-written records, and plan commits moving HEAD | simplify: commands stamp; exclude plan/record paths from the fingerprint |
| F22 | Timestamps later than the checkpoint's clock / timezone-aware | 4a41c57 09-26; closed.md "No guard against a future time" (invented future stamps) | 8 / 6 | CAUGHT-REAL, only because stamps are hand-typed | cut once commands write every stamp |
| F23 | Lane `file-report` schema (exact keys, uncertainty list, verdict enum, no disposition keys) | c499274 12-05 | 76 / 12 (4, 72) | FRICTION; lanes probed the schema and were classifier-denied as "Deception" | simplify: normalize, and refuse only what cannot be read |
| F24 | Lanes-file and finding schema (exact finding keys, confidence rung int, blocks typing, one result per role, `role#idx`) | 555e29b 11-27 (rung), 9b277b6 11-21 | 84 / 21 (36, 48) | FRICTION | simplify (as F23) |
| F25 | Verdict/finding coherence (PASS over own finding, REVISE over blocking, REVISE without finding, BLOCK without citing finding) | 2c85a33 09-03; reports 261010 #4, 261128 #1–3 | 152 / 31 (77, 75) | FRICTION; sometimes perverse (a lane nulled `blocks` to file REVISE) | cut the refusal: derive the verdict from the findings |
| F26 | `blocks` must quote the completion condition, or an instruction file verbatim | 2c85a33 09-03, 08b373c 11-28; closed.md "instruction: … 1 of 22 found" | 22 / 10 (10, 12) | CAUGHT-REAL (stops brief-citing blocks) | keep the idea, simplify (fuzzy match, warn) |
| F27 | Important/critical carried finding needs `carried_because` (+ review-time warning) | 2c85a33 09-03, c9e1e42 09-09; warning 9b277b6 11-21 | refusal 18 / 9; warning 52 / 29 | FRICTION-lite (one line added); data: 18 of 29 carried task findings have a reason | simplify: keep the receipt field, drop the refusal |
| F28 | `fixed` disposition rules (fixed must move the tree, no fixing a citing finding, no fixed in a BLOCK round or audit) | c9e1e42 09-09; report 261128-prose-scope #2 (misleading refusal) | 20 / 10 | FRICTION (mostly hand checkpoints) | simplify |
| F29a | `no lane has filed` | c499274 12-05; report 261214 #3 | 12 / 9 | CAUGHT-REAL | keep |
| F29b | Accept needs a fresh independent PASS/REVISE at the round and fingerprint; `Review verdict …` record checks | 2c85a33 / df35a31 | 12 / 6 plus 40 / 15 `Review verdict` | FRICTION (hand-typed verdicts) | keep the fresh-review requirement only where review is mandatory; cut the hand-record checks |
| F29c | `blocking roles still missing` (final run) | 458e5d0 12-20 | 0 / 0 | UNKNOWN (too new) | defer |
| F30 | Final-run acceptance re-run coverage (name every submitted command, cover the path, stamped later) | 458e5d0 12-20 | 3 / 2 | UNKNOWN (too new) | defer; watch the friction it already showed in the handoff (baseline-red entries forced into `skipped`) |
| F31 | Revision re-confirmation after amend (per-task, fresh lane or re-run; completion blocked until all confirmed) | 4a41c57 09-26; report 261128 #1 (hand-written, classifier denied); report 261010 | about 11 / 5 refusals; `reconfirm` about 34% refused | FRICTION | cut or batch (see F06) |
| F32 | `--max-rounds` bound | 4a41c57 09-26 | bound reached 4 / 2; 3 of 18 runs set it | UNKNOWN | simplify: rarely used, with two open.md dead ends |
| F33 | `audit` open/record preconditions (tree moved since the final verification, wrong phase, blocking finding in a pass) | a54446f 12-13 | 1 / 1 | NEVER-FIRED (new) | keep the "tree moved" check, which is cheap and real |
| F34 | Completion (`close`): checkpointed final audit, fingerprint match, projections, waiver | df35a31; 965e805 12-02 waiver from report 261130 | 10 / 9 | Mixed: CAUGHT-REAL (unrecorded audit) and FRICTION (HEAD binding voided by commit/rebase); waiver used in 0 of 18 states | simplify: bind the audit to the change content (report 261130), drop the projection-equality checks |
| F35 | Command needs an active lifecycle | 9b277b6 | 2 / 2 | NEVER-FIRED in practice | keep (one line) |
| F36 | Terminal state cannot transition | df35a31 | 0 in leads (3 lane `file-report`s on a closed run) | NEVER-FIRED | keep (one line) |
| F37 | Notices: "superseded by a later lane", "dropped, a blocking finding of an accepted task" | 9b277b6 11-21; report 261128 #2 (a carried finding lost on supersession) | 103 / 35 | n/a (informational) | simplify: per-role supersession is what loses findings |
| F38 | External: auto-mode classifier denials on state calls | not harness | 15 / 9 | denials included "Undermining Oversight" (editing verification and verdict records), "Deception" (lane probe reports) | evidence that hand-editing state reads as tampering, which argues for cut candidate 1 |

### Prose rules (`SKILL.md`, references)

| # | Rule | Origin | Evidence | Class | Lean |
|---|---|---|---|---|---|
| P1 | Executability gate: block and ask one question when material decisions are missing | original | not measurable from transcripts | UNKNOWN | keep (one line) |
| P2 | `dispatch` seals the scope before anything writes | original | enforced by F13, never fired | UNKNOWN | keep only as command behaviour |
| P3 | Commit only when no task sits between `submit` and acceptance | closed.md 2026-10-04 incident | not measurable; the incident was real | UNKNOWN | cut if the audit binds to change content (F34) |
| P4 | Read exit status, since a pipe hides it | SKILL.md Task Loop 7 | violated routinely: leads pipe state calls into `tail`, and some read `$?` of the pipe (e.g. "exit 0" printed after a scope-collision refusal) | FRICTION / not followed | cut the prose; make refusals unmistakable on stdout or have commands not need piping |
| P5 | Blind re-review package: no earlier findings; `lane-guard.py` speed bump | original; closed.md 10-04 | hook fired 1 / 1 in sample (it also fired on this inventory's own grep) | UNKNOWN | keep for task mode only |
| P6 | `--review task`: at least one independent reviewer per round; select by risk | original | 1,600+ reviewer dispatches in 57 sessions | n/a (cost driver) | 2.0 default should be `final` (already is since 12-20); 13 of 18 states are still task mode |
| P7 | Final-audit stopping rule (carry new findings from pass 3) | 260923-audit-stopping-rule.md | report 261010: 9 passes, the rule did not stop the records loop | FRICTION / ineffective | replace with a hard pass budget plus a records-only class |
| P8 | Rebase before the final audit; nothing lands before the audit passes | report 261130 | 0 `audit_waiver` in 18 states | CAUGHT-REAL origin | keep, shorter |
| P9 | Lead implements; delegate only for disjoint concurrent work, with a reason | open.md 11-28, closed 12-16, handoff 261221 | 18 lead-cited vs 16 delegated tasks in 9 lead runs; the reason was supplied after every refusal | FRICTION (judgement not changed) | rethink: in 2.0, small changes need no executor at all |
| P10 | Worktree-lane procedure (about 30 lines) | 081cfa3 12-20 | 1 real run | UNKNOWN | defer |
| P11 | Codex lanes and `ocs team` writer (about 60 lines) | 260919 report and earlier | 0 `ocs ask codex` / `ocs team` calls in 57 sessions on this machine; one run on another machine used `--reviewer codex` (handoff 261221) | NEVER-FIRED here | move to a separate reference loaded only by the flag (it already is), then trim |
| P12 | `measurement.md` (135 lines) | 260831 comparison | read 6 times in 3 sessions | UNKNOWN (rare) | keep as an opt-in reference |
| P13 | Simplifier pass before the final audit | original | 0 `kein:code-simplifier` dispatches in 57 sessions | NEVER-FIRED | cut from the default flow |
| P14 | Promote/carry/fix disposition prose; final-audit history prose | 09-03 to 12-15 | covered by F25–F28 (friction) | FRICTION | shrink with F25 |
| P15 | Hand-checkpoint how-to (`"auto"` sentinels, what no command writes) | state-schema.md | F07–F10 friction; 35% of hand checkpoints refused | FRICTION | cut once commands cover every transition |

## Method notes and what I could not check

- **Pipeline.** Scripts in `/private/tmp/claude-501/s/428061747694/scratchpad/inv/`:
  - `extract.py` pulls every Bash `tool_use` with `state execute` and its `tool_result` from the real-use transcripts into `calls.jsonl`.
  - `frag.py` generated one fragment per guard line from the source.
  - `fam.py` counts the families with regexes.
  - `ctx.py <fragment> N` prints what the lead did next after a hit.
  - `states.py` reads run states.
  - Per-line hit counts are in `hits.json`, per-family counts and one example path each in `fam.json`.
- **Classification.** Each class comes from reading 2–4 contexts per family, not every hit. CAUGHT-REAL vs FRICTION is my judgement from what the lead did next.
- **Undercounting:**
  - Leads truncate output (`| tail -1`), so refusals can be cut before they reach the transcript.
  - Messages reworded since the transcript would be missed. A sweep for unmatched refusal-like lines found few.
  - Refusal rates per command use a heuristic word match and can be off by several points.
- **Overcounting.** Some results combine several state commands in one Bash call, so one failure can show up as several families (refusal cascades).
- **Session identity.** "Sessions" ≈ projects, because nearly every worktree had one lead session.
- **Gaps:**
  - Transcripts from before 2026-11-28, and runs on the other machine (the llm-video run in handoff 261221), are not in the sample.
  - `.agents/kein/reports/` holds 9 execute-related reports from other projects, all read. I found no report describing a guard that caught a real defect in code under review: the catches above are all process catches (a missing filing, a red run, an unrecorded audit).
- **Not checked:**
  - The checker (`check-execute-state`) section by section, to price each family in test code.
  - Whether any guard prevented a bad merge downstream. Run states show what was recorded, not what would have happened without the guard.
- **Working-tree changes.** `state.py` has uncommitted changes in this checkout (+20/−4: the sequential-delegation refusal and the narrowed delegation ground), and so do `lanes.md`, `state-schema.md` and `check-execute-state`. The table describes the working tree, so F14's sequential refusal is new and has no exposure.
