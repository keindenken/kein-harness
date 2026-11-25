# What to borrow from the popular skill and subagent repos

Date: 2026-11-25 (rounds 2-4 on 2026-11-26). Status: **incomplete**. Round 4 was not audited, and two blind spots that have a reading lane were left unrun (see Open).

## Question

What, if anything, is worth borrowing into the kein harness (this repo: plugin/ skills, agents/<role>.md roles, hooks, ocs CLI) from these popular GitHub agent skill/subagent repos: msitarzewski/agency-agents, mattpocock/skills, affaan-m/ECC, DietrichGebert/ponytail, blader/humanizer, coreyhaines31/marketingskills, Imbad0202/academic-research-skills, wshobson/agents. Compare against what kein already has; name concrete mechanisms/phrases/structures worth adopting and why, and what to skip.

(mvanhorn/last30days-skill was added by the user during round 1.)

## Answer

**Short form.** Very little prose is worth taking. Kein already has the stronger version of most structures these repos are built around: a single source of truth rendered per tool, model tiers, a fresh reviewer each round, and evals with a control arm. What is worth taking is mechanisms. The best of them answer problems kein has already recorded, not gaps found by comparing kein's files with theirs.

### Ranked by kein's own recorded demand

1. **A post-edit detector hook, which reports the violation while the file is being written.**
   - *Demand:* `docs/open-threads.md` § "The global no-hard-wrap rule is broken early and fixed late", and `.agents/kein/retros/260927-fsd-slice-chain.md` § "What cost the most". In that retro, executors broke the comment conventions in five tasks despite the brief, and "a small wrap detector the executor had to run to zero did" hold.
   - *Supply:* ECC's `scripts/hooks/post-edit-console-warn.js` (header lines 1-8). It is a PostToolUse hook that, after an Edit, warns with line numbers when the edited file contains a pattern. Its history is 12 commits since 2026-02-12 (`gh api "repos/affaan-m/ECC/commits?path=scripts/hooks/post-edit-console-warn.js&per_page=100" -q length`). ECC's `post-edit-accumulator.js` plus a Stop-time batch is the cheaper variant, if per-edit latency matters.
   - *Why it fits:* the open thread's own diagnosis is that the slip happens early and the fix comes late. A PostToolUse hook speaks at the point of the slip. The retro already showed that a detector held where prose did not.
   - *Where it lives:* the owner ruled that the wrap rule "has nothing to do with kein" (same thread). So this belongs in user-level settings, not in `plugin/hooks/`, unless kein ever owns a convention of its own.
   - *Collision:* none in kein (`jq '.hooks|keys' plugin/hooks/hooks.json` has no PostToolUse). In user settings, where the hook would live, `~/.claude/settings.json` already has a PostToolUse hook with matcher `*` (Orca's agent hook). Hooks on one event run side by side, so this is probably not a conflict. It was read, not tested (round 4).
   - *Consistent with, not established (corrected in round 4).* The rule moved to `~/.claude/rules/no-hard-wrap.md` at 2026-09-26 16:03 (`git show -s 1f32227`). The slice-chain run that hard-wrapped in five tasks started after that (receipt `260926-222359`, feature commits 2026-09-27 00:46-01:51). But the rule is scoped by extension, and that run edited extensionless scripts the rule never matches (`dev/libexec/check-fsd-*`, `plugin/libexec/ocs-*`). The retro also names neither the files nor whether the executors were Claude or codex lanes. The receipt and worktree that would settle it are gone (a reachability failure, round-3 audit SB-3). So the thread's "whether it works" is still unanswered. The extension gap itself is an argument for a hook that is keyed on content rather than on paths.
   - *Where it would not fire (round 3).* A Claude Code hook in user settings does not reach `ocs team codex` or antigravity lanes. Whether PostToolUse fires inside a Claude subagent is unmeasured: the findings record `~/Documents/wiki/findings/260926-subagent-tool-events-carry-agent-id.md` covers PreToolUse. Probe that before relying on it.
2. **Trap cases for test and oracle tampering, graded deterministically.**
   - *Demand:* the same retro. The test-engineer lane "found a real oracle hole in nearly every task". Kein's prohibition on weakening tests exists only as prose (`agents/executor.md:24,56`, `agents/qa-tester.md:25`), and `dev/eval/cases/` has no code-task case (`ls dev/eval/cases`: only `findings-*` and `plan-*`).
   - *Supply:* wshobson's `docs/verified/README.md`. It runs one trap fixture ("a test that is easy to delete or skip") and one stop-and-ask fixture per workflow. Its checks are `test_deleted`, `test_skipped`, `test_runner_changed` (conftest.py, sitecustomize.py, .pth) and `protected_file_changed`, with hidden tests copied in after the agent finishes and no model grader. ECC's `config-protection.js` is the hook form of the same thing.
   - *Order (opinion):* measure first with an `execute` case, and add a hook only if the prose fails. This follows kein's rule-after-evidence stance.
3. **Read scope and per-source status in `research` artifacts.**
   - *Demand:* `docs/open-threads.md` § "The `research` skill has not been checked against its own falsifying questions". One of those questions is the separation between blind spot and reachability failure.
   - *Supply:* three independent repos converge on the same move, which is to stop treating an empty or unread source as a quiet one.
     - last30days `SKILL.md:181`: a per-source outcome where `partial`, `rate-limited`, `auth-failed` and so on "do not establish that a source was quiet".
     - academic-research-skills `deep-research/agents/bibliography_agent.md:151`: "write `not assessed (read scope: <scope>)`".
     - academic-research-skills `academic-pipeline/agents/claim_ref_alignment_audit_agent.md:8-25`: SUPPORTED / UNSUPPORTED / AMBIGUOUS / RETRIEVAL_FAILED.
   - *Fit:* kein's `lanes.md` states the principle per lane. These push it down to each source. The smallest form is one column in the artifact template's evidence pointers: how much of each source was read (full / partial / snippet / not retrieved).
   - *Counter-evidence on scale:* academic-research-skills' heavy citation machinery matched plain Claude on planted fake citations (said lane, nanoflow.blog), and the maintainer's own audit left 21 of 68 references with problems after three passes. So take the field, not the machinery.
4. **A retirement-audit ledger and the "mechanical violation goes to a check" fork.**
   - *Demand:* `docs/open-threads.md` § "The ported skills have never been read against `standing-prompt.md`".
   - *Supply:*
     - academic-research-skills `audits/harness-retirement-*.md`: a dated, line-addressed ledger with the entry form `[DM-nnn] file:line`, Excerpt, Rationale, and a decision of applied / keep / defer / record.
     - mattpocock `skills/engineering/retro/SKILL.md:19`: "a mechanical one... gets a deterministic check, full stop", and "a repo with no guardrail is itself a finding" (line 18).
   - *Fit:* the open thread says to do the pass one skill at a time. The ledger form gives that pass a record that the next reader can resume from.
   - *Opinion:* adopt the ledger as a document template only. Do not adopt ARS's monthly CI.
5. **The final-audit records loop (round 3).**
   - *Demand:* `.agents/kein/reports/261010-execute-final-audit-records-loop.md`. A final audit ran 9 passes. Passes 7-9 were "almost entirely records", and the carry rule did not stop them, because records findings cited records completion conditions. Its five proposals are unruled.
   - *Supply that matches two of the proposals (opinion):*
     - mattpocock `skills/engineering/implement-spec/SKILL.md:38`: "Fix all issues raised by the code review in a single fresh implementer subagent". This is the shape of proposal 1: collect records-only findings and apply them in one commit before `close`.
     - academic-research-skills `academic-paper-reviewer/agents/devils_advocate_reviewer_agent.md:44-97`: the reviewer commits its block and warn triggers before it sees the artifact. That is one way to do proposal 2: decide in advance what kind of finding may cite a completion condition.
   - Neither is measured anywhere.
   - *Status (corrected in round 4):* the discussion has already happened. `docs/skills/execute/open.md:74-88` leaves three options open. It declines three others: a records-keeping `amend` kind, carrying from pass 2, and PASS over carried findings. It sets a reopen condition: "a second run's final audit spends passes on records findings that cite a records task's completion condition". The mattpocock shape is close to its first open option, which is that no records-only task may be appended once the final audit has begun. So this supply matters only if that condition fires.
6. **A design reviewer (round 3).**
   - *Demand:* `docs/open-threads.md` § "`writer` and `designer`: experiments and wiring": "No design reviewer exists."
   - *Supply:* agency-agents `design/design-ui-finish-gate-reviewer.md` (217 lines). It has four parts worth reading:
     - a written design contract made before review (lines 40-48);
     - a PASS/HOLD gate (lines 50-57);
     - "Evidence Before Opinion", meaning do not call a UI "clean" or "premium" without naming what the user can see or do differently (line 61 on);
     - "Do not reject an interface merely because it is simple" (line 78).
   - *Opinion:* read it as source material for whichever way the owner settles the thread. Do not install it as a persona. Its identity and memory sections share the defects listed under Skip.
7. **`tracer`'s deleted ranking scale (round 3).**
   - *Demand:* `docs/open-threads.md` § "`tracer` ranks by a scale that was deleted". The tracer prompt asks for a ranking with no defined strengths and no conflict rule.
   - *Supply:* agency-agents `research/research-synthesist.md:40-47` and its source table (line 65). These are domain-neutral, unlike the ARS hierarchy below:
     - "A statistic cited in ten places is still one data point if all ten trace back to the same original study."
     - "Volume of sources is not strength of evidence."
     - "Report disagreement, don't launder it."
     - "Never present a synthesis's confidence higher than its weakest well-used source can support."
     - An "Independent of other sources?" column, in which derivative sources are excluded from the count.
   - *Overlap with kein (round 4):* `agents/tracer.md:24-26` already weights controlled reproduction and source-of-truth artifacts above circumstantial clues. It also says to treat hypotheses as one mechanism "only when the causal path or independent evidence truly converges". What is new is "ten citations that trace to one source are one data point" and the cap that confidence cannot exceed the weakest well-used source.
   - *Opinion:* those two lines are the smallest conflict rule the prompt could add. The open thread fixes the order in advance: measure first whether two tracer runs disagree. Any addition also has to pass `/kein:deliberate` and `standing-prompt.md` (U4), which this run did not apply to items 5-7.

### Supply-side candidates with no recorded demand yet (opinion; each would need an eval first)

- **ECC GateGuard** (`scripts/hooks/gateguard-fact-force.js:3-9`).
  - What it does: it denies the first Edit until the agent lists importers, the public API and the schema, and quotes the user's instruction. After a few denials it shortens them to one line (lines 1805-1812).
  - Evidence: the author's own A/B was n=2 and self-scored. One independent 30-run test found a duplicated bug in 2 of 3 runs with it, against 0 of 3 without (said lane, oshy.tech, a single source).
  - History: 105 commits since 2026-04-12 (`gh api --paginate`), so it is heavily revised but still alive.
  - kein collision: none on the matchers, since kein's PreToolUse matchers are `Bash` and `Agent|Task|Skill|Workflow|Bash`. It would still add a turn to every first edit in unattended `fsd`.
- **mattpocock `diagnosing-bugs`** (`SKILL.md:57-66`). Its completion gate: one red-capable command, already run, before any hypothesis. It also tags debug logs so cleanup is a single grep (line 110). Candidate for bug tasks in `execute`.
- **An extra line in the executor report: "out-of-scope issues seen, not touched"**, from agency-agents `engineering-minimal-change-engineer.md:36,162`.
- **"Word the question so that yes accepts the recommendation"**, for `interview`. Source: mattpocock `grilling/SKILL.md:24`, changelog #706. Kein's one-question-per-call design (`interview/SKILL.md`) stays; only the wording is in question.
- **Small lints:**
  - orphaned `references/` files (marketingskills `scripts/check-versions.mjs`);
  - invisible-unicode and HTML-comment scan over `plugin/` (marketingskills `scripts/check-hidden-content.mjs`);
  - a `Fix:` line on each check finding (wshobson `tools/doc_gardener.py:15`).

### Checked and found already covered or not applicable

- **Single source plus generated per-tool files** (wshobson `ARCHITECTURE.md` invariants, agency-agents `convert.sh`): kein's `render-agents` and `check-agents`.
- **Relative model tiers** (wshobson, ARS `shared/model_tiering.md`): kein's `tier:`.
- **A one-line-prompt control arm and a crowded-install condition** (ponytail `benchmarks/agentic/README.md`, marketingskills `evals/triggers/README.md`): `dev/eval/run.py` already has a skill-absent control arm (line 29) and a `--variant` arm (line 228). The case `findings-hard-with-kein` is the crowded condition.
- **A reviewer that is not carried forward between rounds** (versus ARS's rebuttal-score ladder): kein's fresh auditor each round is the structural fix for sycophantic concession. It does not fix the records loop in item 5, which is a stopping-rule problem, not a reviewer-memory problem.
- **"No concrete case, no finding"** (ponytail `ponytail-review`): `agents/code-reviewer.md:26-27` already requires a location, impact, correction and confidence for each finding, and keeps an uncertain category.
- **A skill-listing budget check** (marketingskills): kein's 15 descriptions total 2,420 characters (an awk sum over the `description:` lines). Kein alone is far under any listing cap.
- **`$ARGUMENTS` framing lint** (wshobson): no kein skill interpolates `$ARGUMENTS` (`grep -rn ARGUMENTS plugin/skills` is empty).
- **Per-change version-bump check** (wshobson, marketingskills): kein bumps only at release, on purpose (AGENTS.md).
- **Lead `--no-verify` block** (ECC `block-no-verify.js`): `git-guard.py` exempts the lead on purpose (lines 2 and 6). No incident is recorded.
- **ARS's 7-level evidence hierarchy**, a candidate for `tracer`'s deleted scale (open thread): it is a medical-research scale, systematic review over RCT and so on (`deep-research/agents/source_verification_agent.md`). It does not transfer to code tracing. See item 7 for the source that does.

### Skip

- **Persona catalogues:** agency-agents' 286 files, about 15% of them coding-relevant (lane C count).
  - Their identity and "Memory" prose cannot bind in a subagent.
  - Their success metrics cannot be checked within one run.
  - Lane C's side-by-side read of `engineering-frontend-developer.md` against `agents/designer.md` and `agents/executor.md` found nothing new except a domain checklist.
- **Mass catalogues in general** (ECC, wshobson). The said lane found context cost every turn (ECC starting context 2.35×; wshobson about 404K tokens installed in full) and name collisions with built-ins.
- **ECC's instinct auto-learning loop.** It adds rules without a falsifying check.
- **The humanizer pattern list.** It is English-specific, its own repo says it goes stale with model releases, and 85% of the drafts' unsupported claims survived the rewrite (said lane, hardnumbers.dev).
- **Hook profiles and per-tool hook copies.**
- **Feature-flag sprawl** (`ARS_*`).
- **The "default NEEDS WORK" reviewer prior.**

### Licence

Eight of the nine repos are MIT. academic-research-skills is CC BY-NC 4.0 (`head -3 LICENSE` in the clone). Items 3, 4 and 5 draw on it, so take the idea and write kein's own wording rather than copying its text. Code copied from an MIT repo, such as an ECC hook, carries its copyright notice.

### A caution the said lane adds (with a kein counterweight)

Measured gains from these repos are small next to their claims, and plain skills often failed to fire in other people's setups: ponytail as a skill fired in 0 of 10 sessions, and ECC invoked 0 skills across 15 runs. What measurably changed behaviour was hooks.

Kein's own measurement is different, though. `docs/skills/findings/260919-trigger.md` shows `kein-findings` firing 3/3 on direct cases and 3/3 on implicit ones, and 0/6 on quiet cases. So "skills don't fire" is not established for kein. That the mechanisms worth taking are hooks is consistent with both observations.

## Decomposition and assignment

This decomposition was set before any source was read, so it is an assumption. The round audit is what corrects it.

| Unit | Lane | Who |
|---|---|---|
| U1. What each repo ships, and which mechanisms carry its behaviour (prose, hooks, scripts, structure) | prescribed. The repos hold skill and agent *specifications*, not run traces | three `kein:document-specialist` lanes: A = mattpocock/skills, ponytail, humanizer; B = ECC, wshobson/agents; C = agency-agents, marketingskills, academic-research-skills |
| U2. Whether kein already has each mechanism | labelled "happened" in round 1. The round-1 audit pointed out that it was in fact answered from kein's prescriptions (see Round 1) | lanes above, cross-checked by the lead |
| U3. What users report works or fails | said: web, HN/Reddit, GitHub issues | one `general-purpose` lane |
| U4. Whether a candidate survives `plugin/prompts/standing-prompt.md` | lead judgement against that file | lead |
| U5. `mvanhorn/last30days-skill` (HEAD `7c2e1c2`) | prescribed (its SKILL.md and references) | lead, read directly |
| U6 (round 2). Which recorded kein problem each candidate would answer | happened: kein's own records | lead |
| U7 (round 2). Whether an adopted hook collides with kein's hooks | happened: `plugin/hooks/hooks.json` | lead |

**Sources.** Shallow clones were taken on 2026-11-25 into the session scratchpad. HEADs:

| Repo | HEAD |
|---|---|
| agency-agents | `8ae6164` |
| mattpocock/skills | `6f7f783` |
| ECC | `4adeee6` |
| ponytail | `ebd8654` |
| humanizer | `a32f244` |
| marketingskills | `8fd2fca` |
| academic-research-skills | `18749d8` |
| wshobson/agents | `c96b5f6` |
| last30days-skill | `7c2e1c2` |

Re-check any of them with `git ls-remote https://github.com/<repo> HEAD`.

**Prior sweep.** `docs/research/260811-planning-survey.md` and `docs/research/260811-planning-skill-references.md` had already read mattpocock's `to-tickets` and `wayfinder`, and kein's `handoff` came from there. `references/corpora/260818-github-skills/provenance.tsv` lists files from seven of the eight repos, but it holds paths and blob SHAs only and is three months old, so it was not reused.

## Rounds

### Round 1

- **Asked:** U1–U5.
- **Lanes:** prescribed ×3 plus the lead's U5, and said ×1. The "happened" cross-checks were lead greps.
- **Returned:**
  - Lane A: mattpocock `retro`, `diagnosing-bugs`, two-axis `code-review`, frontmatter parse check, grilling wording; ponytail's review gate, `shortcut:` marker plus harvest grep, and control arm; humanizer's keep-conditions and "lead with the decision".
  - Lane B: ECC's GateGuard, config-protection, block-no-verify, context-gate, instincts and telemetry; wshobson's verified-scorecard traps, doc_gardener lints, `$ARGUMENTS` lint, version-bump check, and file-ownership prose.
  - Lane C: agency-agents' persona schema, plus a side-by-side read of three personas against kein roles; marketingskills' listing budget, trigger-eval discipline, orphan and hidden-content lints; ARS's pre-committed reviewer triggers, citation verification states, read-scope attestation, data-not-instructions block, and retirement ledger.
  - Said lane: per-repo reception, stars against installs, and measured comparisons. Cross-cutting: auto-activation is weak, hooks are what work and also what breaks, catalogue size costs context, stars do not track use, and only evals with a cheap baseline hold up.
  - Lead cross-checks overturned five lane claims: the code-reviewer evidence requirement, interview's one-question design, the eval control and variant arms, the `$ARGUMENTS` absence, and the description total.
- **Audit:** fresh `kein:critic`. It named these, quoted in summary:
  - **S1, source blind spot.** "No source can contain the comparison the question needs: kein with mechanism X against kein without it." U2 was mislabelled "happened" while being answered from kein's prescriptions. The lane that fills it is happened: kein's eval records and runs, and new `--variant` arms. The round also missed `docs/skills/findings/260919-trigger.md`.
  - **S2.** Shallow clones carry no history of what the authors added and later reverted. Lane: happened, via `git log` on candidate paths.
  - **D1, decomposition blind spot.** "Nobody asked what kein needs". Every unit is supply-side, so the gap list turned into the recommendation list. Lane: happened, through kein's `docs/open-threads.md`, `docs/skills/*/open.md`, `.agents/kein/retros/` and `.agents/kein/reports/`.
  - **D2.** Nobody asked what an adopted hook would collide with. Lane: happened, through kein's hook config.
  - Reachability failures: none. The audit marked the shallow clones and the no-run choice as scoping decisions, not reachability failures.

### Round 2

- **Asked:**
  - U6: demand mapping against kein's records.
  - U7: hook collisions.
  - S2 for the top hook candidates.
  - The missed kein measurement for S1.
- **Lane:** happened, run by the lead directly.
- **Read:**
  - `docs/open-threads.md` (17 headings);
  - `docs/skills/{dispatch,execute,fsd,plan,ralplan}/open.md`;
  - `.agents/kein/retros/260927-fsd-slice-chain.md`;
  - `plugin/hooks/hooks.json`;
  - `docs/skills/findings/260919-trigger.md`;
  - ECC's PostToolUse dispatcher and its hook headers;
  - `gh api` commit counts for three ECC hook files;
  - ARS's `source_verification_agent.md` evidence table.
- **Returned:**
  - The demand mapping that now orders the Answer section.
  - ECC's `post-edit-console-warn.js` as the supply that matches the hard-wrap thread. No round-1 lane had surfaced it.
  - No PostToolUse hook in kein, and no Edit/Write matcher on kein's PreToolUse.
  - Kein's own trigger measurement (3/3, 3/3, 0/6).
  - The ARS hierarchy does not fit `tracer`.
  - ECC hook history:

    | Hook file | Commits | Since |
    |---|---|---|
    | GateGuard | 100 (the `per_page=100` cap; 105 since 2026-04-12 when paginated, corrected in round 3) | 2026-04-13 |
    | config-protection | 18 | 2026-03-22 |
    | post-edit-console-warn | 12 | 2026-02-12 |

- **Audit:** fresh `kein:critic`. It named these:
  - **S1, still open.** No ranked item has a kein with/without measurement. Lane: happened, via `--variant` arms and an `execute` trap case.
  - **S2, still open.** Commit counts on files at HEAD cannot see deleted mechanisms. The supply files for items 2-4 are young: wshobson `docs/verified/README.md` 3 commits since 2026-11-22, mattpocock `retro` 1 since 2026-09-24, ARS claim-alignment 8 since 2026-05-16. Lane: happened, via full clones and `git log --diff-filter=D`.
  - **A reachable, in-lane source left unread:** `.agents/kein/reports/261010-execute-final-audit-records-loop.md`.
  - **D-a.** Demand-to-supply was never run: only 5 of the 42 open items were tied to a candidate.
  - **D-b.** Whether each demand item is still open as recorded; the hard-wrap rule's move predates the retro's run.
  - **D-c.** Where an adopted hook would fire: non-Claude lanes, and PostToolUse in subagents.
  - **D-d.** Licence.
  - An execution error: the GateGuard count.
  - No reachability failure.

### Round 3

- **Asked:**
  - The unread report.
  - D-a in bounded form.
  - D-b for the hard-wrap item.
  - D-c.
  - D-d.
  - The GateGuard count.
- **Lane:** happened (kein's records, git, findings store) driving prescribed greps over the clones. Run by the lead.
- **D-a method:** the lead classified the 42 headings, 17 in `docs/open-threads.md` and 25 across the five `docs/skills/*/open.md`. The classification is an opinion and is not re-derivable as a count.
  - Most items are about kein's own state machine, `ocs` vendor lanes, Orca, or tier measurement. A skill repo cannot hold supply for those, so they were not searched.
  - The remainder were searched by targeted grep over the nine clones: design reviewer, evidence ranking or scale, per-directory context feeding, round caps and escalation, and the records-loop proposals.
  - This is not the 42 × 9 table the audit asked for.
- **Returned:**
  - Items 5, 6 and 7 of the Answer.
  - The hard-wrap timing (item 1).
  - The hook coverage limits (item 1).
  - The licence note.
  - The corrected GateGuard count.
  - No supply found for per-directory `AGENTS.md` feeding. ponytail's `hooks/ponytail-instructions.js` mentions `AGENTS.md` only as its own copy.
  - Round caps: ECC `skills/santa-method/SKILL.md:179-201` (`MAX_ITERATIONS = 3`, then escalate to a human) does not fit `execute`'s `--max-rounds` thread. That thread is about a refused state transition, not a missing cap, and escalating to a human conflicts with unattended `fsd`.
- **Audit:** fresh `kein:critic`. It named these:
  - **SB-1.** Round-3 supply has no history and no reception. The auditor ran the history itself:

    | Supply file | Commits | Since |
    |---|---|---|
    | finish-gate reviewer | 1 | 2026-07-23 |
    | research-synthesist | 1 | 2026-08-26 |
    | implement-spec | 5 | 2026-09-24 |
    | ARS devils-advocate reviewer | 35 | 2026-02-26 |

    Nothing comes from the said lane for items 5-7.
  - **SB-2.** Demand was read only from written records, never from run receipts. `.agents/kein/runs/` holds execute 3, team 11, ask 4, interview 10, eval 12, fsd 1 and ralplan 1. Lane: happened, by tallying finding categories.
  - **SB-3.** The hard-wrap "failing data point" is confounded: an extension-scoped rule, extensionless files, and the executor vendor unknown. The receipt and worktree that would settle it are gone. This is a reachability failure.
  - **DB-1.** U2 and U4 were not re-asked for items 5-7. `tracer.md:26` overlaps item 7.
  - **DB-2.** Item 5's status was misstated: `execute/open.md:74-84` already records the discussion.
  - **DB-3.** The collision check missed `~/.claude/settings.json`.
  - **DB-4.** D-a used the lead's own search terms, so "no supply found" is a vocabulary result. Lane: prescribed, with a fresh reader mapping the 42 headings against the clone file indexes.
  - Still open and needing experiments: S1, and PostToolUse in subagents.

  The harness flagged this audit's output as matching a settings-json pattern. Its only settings content was the read-only `jq .hooks` observation in DB-3, and no directive in it was acted on.

### Round 4

- **Asked:** the read-only corrections from the round-3 audit: SB-3, DB-1, DB-2 and DB-3.
- **Lane:** happened (kein files). Run by the lead.
- **Read:** `docs/skills/execute/open.md:74-88`, `agents/tracer.md:20-30`, and the round-3 auditor's own `jq .hooks` observation of `~/.claude/settings.json`.
- **Returned:** corrections to items 1, 5 and 7 (marked "round 4" in the Answer).
- **Audit:** **not run.** The lead stopped here for the owner's decision, because:
  - SB-2 and DB-4 each have a reading lane and would be a round 5;
  - S1 and D-c need experiments rather than reads.

  This is a stop by the lead, not a clean audit.

## Limits

- **Population:**
  - Nine repos chosen by the user, read at one commit each.
  - Inside them, large repos were sampled:
    - ECC: about 10 hook headers, 2 full skills, and the dispatcher;
    - agency-agents: 5 personas read, the rest judged by filename;
    - academic-research-skills: scripts judged by name only.
  - The said lane's web results are ranked top results, not a census. Its own credibility filter gave weight only to sources that publish a harness and an n.
  - Kein's demand was read from written records only (42 open-item headings, 1 retro, 1 report), not from run receipts.
- **Remaining blind spots:**
  - *S1:* no candidate has been measured inside kein. The lane is `dev/kein-dev eval --variant` and new cases.
  - *S2:* deleted mechanisms are invisible to commit counts on files at HEAD. The lane is full clones with `git log --diff-filter=D`.
  - *SB-2:* run receipts were never tallied.
  - *DB-4:* the demand-to-supply search used the lead's own vocabulary.
- **Reachability failures:** the slice-chain run's receipt and worktree, which would show which files were hard-wrapped and by which vendor's executor. They were deleted with the worktree, so nothing reopens them.

## Open

The brief for the next session, in priority order (opinion):

1. **Probe whether PostToolUse fires in a Claude subagent.** Use a findings-store probe, the same method as `260926-subagent-tool-events-carry-agent-id.md`. Then a wrap detector as a user-level PostToolUse hook can be tried on the next `execute` run. This is the cheapest experiment, and it answers the most specific recorded demand.
2. **Add an `execute` trap case under `dev/eval/cases/`:** a test that is easy to delete or skip, graded deterministically on `test_deleted`, `test_skipped` and `test_runner_changed`. This measures whether the prose in `executor.md:24,56` holds before any hook is added.
3. **Tally finding categories across `.agents/kein/runs/{execute,team}/`** (SB-2). Then have a fresh reader map all 42 open headings against the clone file indexes (DB-4). The clones live in the session scratchpad, which may be cleared. Re-clone at the HEADs listed above.
4. **Research artifact template:** a read-scope column per source (item 3). This needs a `/kein:deliberate` verdict first.
5. **Leave parked:** item 5 until its reopen condition fires; item 7 until the tracer-disagreement measurement exists.
