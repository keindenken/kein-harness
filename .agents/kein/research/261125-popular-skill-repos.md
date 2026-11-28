# What to borrow from the popular skill and subagent repos

Date: 2026-11-25 (rounds 2-4 on 2026-11-26, round 5 on 2026-11-27). Status: **incomplete**. Round 4 was not audited, and two blind spots that have a reading lane were left unrun (see Open). Round 5 (pstack) was audited; its corrections (5b) were not, and two of its blind spots were left unrun.

## Question

What, if anything, is worth borrowing into the kein harness (this repo: plugin/ skills, agents/<role>.md roles, hooks, ocs CLI) from these popular GitHub agent skill/subagent repos: msitarzewski/agency-agents, mattpocock/skills, affaan-m/ECC, DietrichGebert/ponytail, blader/humanizer, coreyhaines31/marketingskills, Imbad0202/academic-research-skills, wshobson/agents. Compare against what kein already has; name concrete mechanisms/phrases/structures worth adopting and why, and what to skip.

(mvanhorn/last30days-skill was added by the user during round 1. pstack, Lauren Tan's Cursor plugin at `cursor/plugins/pstack`, was added by the user on 2026-11-27 with her talk "All Code Is Slop (Except Mine)", https://www.youtube.com/watch?v=O_zcc6Xl12g; it is round 5.)

## Answer

**Short form.** Very little prose is worth taking. Kein already has the stronger version of most structures these repos are built around: a single source of truth rendered per tool, model tiers, a fresh reviewer each round, and evals with a control arm. What is worth taking is mechanisms. The best of them answer problems kein has already recorded, not gaps found by comparing kein's files with theirs.

**What "stronger" means here, and what it does not (added 2026-11-28 with the owner).**
- *Stronger means held by a mechanism.* Where these repos state the same idea in prose, kein holds it with a check, a validator or a hook: `check-agents` drift, `execute`'s `state.py` refusing malformed findings and unquoted `Blocks`, and `git-guard.py`.
- *It is not proof that it works better.* The comparison read kein's files, not its runs (round-1 audit). Round 5 still found a gap in kein's eval isolation (item 8).
- *Two of the four are authoring tools.* The single source rendered per tool and the control-arm evals are how the harness is built and tested. They do not change what a running agent does or spends. The runtime comparison is the fresh reviewer, `execute`'s state validation and the worker hooks.
- *The cost axis was left out.* Every tool call ends the turn and sends the whole context again as a new request, cached or not. Parallel calls in one message share a single round trip. That gives each enforcement form a different cost (mechanism; the costs were not measured):
  - **Prose** charges input tokens on every request and does not guarantee compliance.
  - **A script the agent calls** (`state.py checkpoint`) charges a round trip per call. It saves reasoning tokens and errors, so whether it is cheaper than prose is a measurement, not a given.
  - **A hook** rides on a tool call that happens anyway. It charges only when it fires and injects text, or blocks and causes a retry.

  So between equally binding forms, a hook is the cheap one. This is `deliberate`'s "a guard that charges nothing until it fires" read as cost. It is also one more reason item 1 is a PostToolUse hook rather than a script the executor runs.

- *What was actually taken contradicts the first sentence (2026-11-28).* The two candidates that landed are both wording, not mechanisms: `deliberate`'s already-written check (`f83d956`, `7cf2239`) is one sentence, and `execute`'s confidence rung (`555e29b`) is a contract definition that `state.py` checks only for type, never for truth. Both entered with `sharpen` UNRUN. So "very little prose is worth taking" is weakened. The prose screen in this run was the lead's own prior (mechanism over prose), not a measurement.

### Ranked by kein's own recorded demand

1. **A post-edit detector hook, which reports the violation while the file is being written.**
   - *Demand:* `.agents/docs/open-threads.md` § "The global no-hard-wrap rule is broken early and fixed late", and `.agents/kein/retros/260927-fsd-slice-chain.md` § "What cost the most". In that retro, executors broke the comment conventions in five tasks despite the brief, and "a small wrap detector the executor had to run to zero did" hold.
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
   - *Demand:* `.agents/docs/open-threads.md` § "The `research` skill has not been checked against its own falsifying questions". One of those questions is the separation between blind spot and reachability failure.
   - *Supply:* three independent repos converge on the same move, which is to stop treating an empty or unread source as a quiet one.
     - last30days `SKILL.md:181`: a per-source outcome where `partial`, `rate-limited`, `auth-failed` and so on "do not establish that a source was quiet".
     - academic-research-skills `deep-research/agents/bibliography_agent.md:151`: "write `not assessed (read scope: <scope>)`".
     - academic-research-skills `academic-pipeline/agents/claim_ref_alignment_audit_agent.md:8-25`: SUPPORTED / UNSUPPORTED / AMBIGUOUS / RETRIEVAL_FAILED.
   - *Fit:* kein's `lanes.md` states the principle per lane. These push it down to each source. The smallest form is one column in the artifact template's evidence pointers: how much of each source was read (full / partial / snippet / not retrieved).
   - *Counter-evidence on scale:* academic-research-skills' heavy citation machinery matched plain Claude on planted fake citations (said lane, nanoflow.blog), and the maintainer's own audit left 21 of 68 references with problems after three passes. So take the field, not the machinery.
4. **A retirement-audit ledger and the "mechanical violation goes to a check" fork.**
   - *Demand:* `.agents/docs/open-threads.md` § "The ported skills have never been read against `standing-prompt.md`".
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
   - *Status (corrected in round 4):* the discussion has already happened. `.agents/docs/skills/execute/open.md:74-88` leaves three options open. It declines three others: a records-keeping `amend` kind, carrying from pass 2, and PASS over carried findings. It sets a reopen condition: "a second run's final audit spends passes on records findings that cite a records task's completion condition". The mattpocock shape is close to its first open option, which is that no records-only task may be appended once the final audit has begun. So this supply matters only if that condition fires.
6. **A design reviewer (round 3).**
   - *Demand:* `.agents/docs/open-threads.md` § "`writer` and `designer`: experiments and wiring": "No design reviewer exists."
   - *Supply:* agency-agents `design/design-ui-finish-gate-reviewer.md` (217 lines). It has four parts worth reading:
     - a written design contract made before review (lines 40-48);
     - a PASS/HOLD gate (lines 50-57);
     - "Evidence Before Opinion", meaning do not call a UI "clean" or "premium" without naming what the user can see or do differently (line 61 on);
     - "Do not reject an interface merely because it is simple" (line 78).
   - *Opinion:* read it as source material for whichever way the owner settles the thread. Do not install it as a persona. Its identity and memory sections share the defects listed under Skip.
7. **`tracer`'s deleted ranking scale (round 3).**
   - *Demand:* `.agents/docs/open-threads.md` § "`tracer` ranks by a scale that was deleted". The tracer prompt asks for a ranking with no defined strengths and no conflict rule.
   - *Supply:* agency-agents `research/research-synthesist.md:40-47` and its source table (line 65). These are domain-neutral, unlike the ARS hierarchy below:
     - "A statistic cited in ten places is still one data point if all ten trace back to the same original study."
     - "Volume of sources is not strength of evidence."
     - "Report disagreement, don't launder it."
     - "Never present a synthesis's confidence higher than its weakest well-used source can support."
     - An "Independent of other sources?" column, in which derivative sources are excluded from the count.
   - *Overlap with kein (round 4):* `agents/tracer.md:24-26` already weights controlled reproduction and source-of-truth artifacts above circumstantial clues. It also says to treat hypotheses as one mechanism "only when the causal path or independent evidence truly converges". What is new is "ten citations that trace to one source are one data point" and the cap that confidence cannot exceed the weakest well-used source.
   - *Opinion:* those two lines are the smallest conflict rule the prompt could add. The open thread fixes the order in advance: measure first whether two tracer runs disagree. Any addition also has to pass `/kein:deliberate` and `standing-prompt.md` (U4), which this run did not apply to items 5-7.
   - *Measured (2026-11-27, Orca task `task_fd6ee7fa0a5b`):* the thread's measurement was run, and its condition fired. No tracer question was archived, so the lead picked a real causal question the repo left open. The question: why the with-skill arm of `findings-hard-unrecorded` timed out at 600 s in L1-L3 (2/3, 1/3, 2/3) and not in L4-L5. `.agents/docs/skills/findings/260919-trigger.md` records only "the timeouts stopped after the record procedure left the main file".
     - *Method:* three `kein:tracer` subagents got one identical brief, written by the lead, with no scale in it. Each ended with a numbered "Final ranking" and stated confidences. The disagreement criterion was fixed before reading any result: the top explanation differs, or two runs order a mechanism-matched pair the opposite way. The three reports exist only in that session's transcript; the table below is the record.
     - *Result, as rank (stated confidence) per run:*

       | hypothesis | A | B | C |
       |---|---|---|---|
       | one stalled `codex exec` probe used up the 600 s (proximate) | 1 (80%) | 1 (85%) | 1 (70%) |
       | the skill's live-probing posture supplies the exposure | 2 (60%) | 2 (85%) | folded into 1 |
       | chance (5/9 against 0/6) | 3 (40%) | 4 (35%) | 7 (20%) |
       | concurrency or shared host state across the 6 jobs | 4 (25%) | 8 (20%) | 2 (25%) |
       | the L4 wording edit (the doc's reading) | 5 (15%) | 5 (15%) | 5 (15%) |
       | `codex exec` waiting on stdin | folded into 1 | 7 (40%) | 4 (15%) |
       | Claude Code 2.1.276 → 2.1.277, exactly at L4 | — | 3 (30%) | — |

     - *Disagreement:* the top two agree, and so does the bottom of the doc's reading. Below that the orderings reverse: chance over concurrency in A and B, the reverse in C; chance over the L4 edit in A and B, the reverse in C; stdin over chance in C, the reverse in B. Two of the three runs (B, C) also ordered their own list against their own stated percentages. Only B found the CLI-version confound; the lead confirmed it from each run's `system/init` (`claude_code_version` is 2.1.276 for 023508, 025342 and 030740, and 2.1.277 for 031912 and 032640).
     - *Where it sits:* every disputed hypothesis rested on the same kind of evidence, which is archive reads with nothing run. Each run named a discriminating probe and none ran it. So a scale that orders by the kind of evidence, such as item 10's ladder, puts all of them on one rung and would not have settled any of the reversed pairs. What the measurement asks of a scale is an order among hypotheses checked the same way, or an instruction to report them as tied. That is the open thread's second option, "the two instructions stop naming a ranking they cannot define".
   - *Tie rule (2026-11-27, Orca task `task_537e4477d544`): drafted, measured, failed criterion (b), and not merged at the owner's ruling (2026-11-27). `agents/tracer.md` is unchanged.*
     - *`sharpen`:* **UNRUN.** The hypothesis is observable: replicates agree on which hypotheses are tied and which are ranked, and no report ranks a pair it also places on one rung. The `before` arm does not already produce it, since the measurement above ranked and reversed same-rung pairs. No case under `dev/eval/cases/` dispatches `tracer`, so no contrast was run through the eval runner.
     - *`/kein:deliberate`, Before:* **add, as a rewrite of the two existing lines, not a sibling.** The ladder would replace the weighting line (`agents/tracer.md:24`), which already orders reproduction and source-of-truth artifacts above clues, so the ordering would not be written twice. The down-rank line would keep contradiction as a reason to reject or down-rank. Extra assumptions and a missing distinctive prediction would become things stated against a hypothesis rather than ranked on, because under rank-by-rung they could act only within a rung, where they collide with the tie. Consumer: the dispatching lead; nothing parses tracer output. The off-switch is the commit as a variant ref.
     - *Drafted wording:* commit `aed6487`, dropped from its branch and never on main, would have replaced the two Operating_Contract bullets at `agents/tracer.md:24-25` with these, verbatim, so a later attempt starts from them:

       > - Place each hypothesis on the highest rung its evidence reached: only a clue, name, analogy, or someone's say-so suggests it; you pointed at the line or record; you walked the mechanism step by step against the record; you ran a probe that exercises it; you reproduced the behavior under control. Rank by rung. Hypotheses on the same rung are tied, because evidence of one kind does not order them and identical runs order them differently; report them as tied and name the probe that would lift one of them a rung.
       > - Reject or down-rank explanations that evidence on their rung or higher contradicts. Within a rung, state the extra unverified assumptions a hypothesis needs and whether it makes a distinctive prediction, instead of ranking on them.

     - *Criterion, fixed before the after-arm reports were read:* (a) every mechanism-matched pair that two or more reports name is tied in all of them or ordered the same way in all of them; (b) no report ranks a pair it also places on the same rung.
     - *Method:* the 2026-11-27 brief was never saved, so a neutral one was rebuilt from the question, the doc and the archive paths, asking for "your final assessment of the competing explanations, a stated confidence for each, and the next probe". The installed `kein:tracer` loads from the main checkout, so each replicate was a headless `claude -p --model sonnet --agents <json> --permission-mode bypassPermissions` lead in this worktree that dispatched one `tracer-arm` subagent (the rendered prompt body; tools Read, Grep, Glob, Bash) with the brief verbatim. The report is the subagent's own result, read from the `task_notification` event, because two of the six leads paraphrased it in their relay. Three replicates ran on the `aed6487` prompt and, as a control for the rebuilt brief and harness, three on `aed6487~1` (`36fa290`). Brief, criterion, event streams and reports are in the session scratchpad only.
     - *After arm, as rung (stated confidence) per run:*

       | hypothesis | A | B | C |
       |---|---|---|---|
       | a `codex exec` call hangs, and the arm's long Bash timeout turns the hang into the 600 s timeout (proximate) | 3 (85%) | 3 (70%) | 3 (65%) |
       | the record procedure left the main file (the doc's reading) | 2 (15%), prediction contradicted | 1 (7%), contradicted | 1 (<10%), contradicted |
       | Claude Code 2.1.276 → 2.1.277 | 2 (20%) | noted, not a hypothesis | folded into drift |
       | environment drift, concurrency or shared state | 1 (20%) | 1 (15%) | 1 (15%) |
       | `codex exec` waiting on stdin | folded into proximate | no rung (8%) | folded into proximate, as the probe |
       | shorter skill text cut the probing | — | — | 1 (<10%), contradicted |
       | chance | 40%, no rung, "with H1" | folded into proximate | discussed, not a hypothesis |
       | tie stated | "H2, H3 and H4 are tied at the clue rung" | none | none |

     - *Before arm under the same harness:* no rung and no tie in any report. A: hang 55% > environment change 25% > arm behaviour after a stall 15% > record move 5%. B: hang 50% > CLI version 25% > other 15% > record move 10%. C: CLI version 50% > chance or shared state 25% > external latency 15% > record move 10%, with the hang as an observation rather than a hypothesis.
     - *Result:* (a) holds on direction: no pair named in two or more after-arm reports is ordered both ways, every report puts the hang on rung 3 above the rest, and every report places the doc's reading last on a contradicted prediction, which the drafted down-rank line allows. (b) fails in B, which gives drift 15% and stdin 8% though each carries a counterexample and stdin has no rung. A ties H2, H3 and H4 "at the clue rung" while labelling H2 and H3 rung 2 and H4 rung 1, and still gives them 15%, 20% and 20%. So the rung labels arrived in all three reports, and the tie, the rule's point, in one. The control's own disagreement is smaller than the 2026-11-27 measurement's (one framing split at the top, no reversal below), so the absence of reversals in the after arm is not attributable to the rule at n = 3.
     - *Left open (opinion):* stated percentages are an order the rule does not name, and B and A expressed same-rung orders through them. Whether to have the tracer state confidence per rung instead of per hypothesis would need its own `sharpen` and `deliberate` pass. Not merged: the owner ruled on 2026-11-27 that a rule which failed its pre-fixed criterion does not land. What would reopen it: a `tracer` eval case under `dev/eval/cases/` with a deterministic grader that reads each hypothesis's rung and stated confidence, run at more than three replicates per arm.

### pstack (round 5)

pstack (`cursor/plugins` at `b7b93c3`, plugin version 0.15.48, MIT) is one routing skill, `poteto-mode`, over 22 playbooks, 24 one-principle skills, about 25 workflow skills and two subagents. Most of it is the same shape as kein: a lead that owns the run, a `worker.md` every delegate reads first, a fresh reviewer, and a stated preference for mechanism over prose. Its talk's thesis is kein's own stance: "whenever you're correcting your agent, think about how you can make that a deterministic check instead of adding another line to your rules or your agents.md". That agreement is the said lane (the author's account of her own team), not an independent measurement.

8. **Eval arms can read which case they are in, from their working directory.**
   - *Supply:* `skills/poteto-mode/playbooks/eval.md`, "Non-negotiables for blinding": no `eval`, `test`, `judge`, `rubric`, `candidate` and so on "in any directory, file, or prompt the candidate sees", and "sanitize directory and slug names".
   - *The kein mechanism (verifiable):* `dev/eval/run.py:1094` names the run directory `<hub>/eval/<timestamp>-case-<case>/`, `run.py:1110` puts each arm in `worktrees/<arm>/<index>` under it, and `run.py:685` runs the arm with `cwd=worktree`. The init event of one archived run records the cwd as `kein-harness/eval/260919-022819-case-findings-trigger-direct/worktrees/with-skill/0` (`grep -o '"cwd":"[^"]*"' ../eval/260919-022819-case-findings-trigger-direct/events-with-skill-0.jsonl`). Nothing hides it: `sanitize()` (`run.py:157`) strips only the fixture's harness, and `KEIN_STATE_ROOT` and `KEIN_FINDINGS_DIR` (`run.py:667`) carry the same path (round-5 audit).
   - *Visible to the arm (round-5 audit):* in `../eval/260919-023105-case-findings-trigger-implicit/events-with-skill-0.jsonl` the arm's first tool call is `Skill(findings)`, before any filesystem call, and its third call reads an absolute path under `case-findings-trigger-implicit/worktrees/with-skill/0` without ever having run `pwd`. So the arm knew the path from its prompt.
   - *What the archive already says about the effect (round-5 audit, corrected):* the leak is less likely to drive results than first written. `.agents/docs/skills/findings/260919-trigger.md:28-36` records quiet cases with `findings` in their path that did not fire (unit test 0/3, AGENTS.md summary 0/3, subagents-doc translation 0/3), and a case with `quiet` in its path that fired 3/3 (the hook-script edit, judged borderline on its own reasoning). So the word `findings` does not trigger by itself, and `quiet` does not suppress. What stays unseparated is the direct and implicit hits.
   - *Judge side (round-5 audit):* `graded.py:290` shows plans to the judge as PLAN A/B only, but arm outputs can carry the arm name (`../eval/260919-024555-*/artifacts/with-skill/0/ANSWER.md:9` cites `findings/with-skill-0/...`). No judged `plan-*` case uses `findings_dir` today, so this is latent.
   - *Opinion:* a cheap probe, but now a likely null. Rename run directories and arms to neutral names (a manifest maps them back) whenever `run.py` is next edited, and rerun the direct and implicit trigger cases once then. pstack's other blinding rule, "no chain-eliciting cues" (`eval.md:9`), was not checked against kein's case prompts.
9. **A rule-to-enforcer table, and "a rule that already exists unenforced is a repeat".**
   - *Supply:* `skills/correct/SKILL.md`. It groups past corrections into classes (a class counts once it has happened twice), fixes each at the highest level that works (architecture, then types, then a lint "whose error names the fix", then a test, docs last), proves "each new check fails on a real past mistake", and keeps "a table in the agent instruction file that pairs each rule with what enforces it". "If the rule was already there and nothing enforces it, that's a repeat, so fix it at the highest level in the same change." `skills/principle-encode-lessons-in-structure/SKILL.md` adds the corollary: "If the fix is structural, only use the structural fix. The instruction is the symptom."
   - *Demand:* the same two threads as items 1 and 4. The hard-wrap rule is exactly the repeat `correct` describes: a rule that exists, is unenforced, and keeps being broken. The ported-skills thread needs a record per rule; a rule-to-enforcer column is the smallest field that says which rules have nothing behind them.
   - *Already in kein (round-5 audit):* the corollary is `plugin/skills/deliberate/SKILL.md:50` ("move it to a mechanism") and `:60` ("A mechanism now holds it, so it is structurally redundant"), and the lead memory "delete rules rather than reword". What is new is only the rule-to-enforcer table and the "counts once it has happened twice" threshold.
   - *Not in `AGENTS.md` (owner, 2026-11-27):* pstack puts the table in the agent instruction file, but there it binds nothing. A hook injects its own refusal and reason at the moment of violation whether or not the agent read the table, and an unenforced rule's prose is already loaded from wherever it lives. A check that runs only when invoked (`check-agents`) needs a "run this after X" line, which `AGENTS.md` already has as a procedure, not a table. The table's reader is whoever maintains rules (`/kein:deliberate`, the ported-skills pass), so it belongs in a reference read only for that work. It could be generated from `plugin/hooks/hooks.json` and `dev/libexec/check-*` rather than hand-kept.
   - *Design agreed with the owner (2026-11-27): no kept table at all.* A hand-kept table fails the way `correct` says prose rules fail, since nothing makes anyone read or update it. So both columns are built on demand:
     - the enforcer column is generated from the hook configs (plugin and user settings) and `dev/libexec/check-*`;
     - the violation count is mined at call time from git history, `.agents/docs/open-threads.md`, retros and feedback memories, the way `correct` itself mines history. No counter is kept.
   - *Who reads it, and when:* `/kein:deliberate`. Its Adding half already asks "Is it already written?", and its Removing half already has "A mechanism now holds it". The one change is a check in Adding: if the rule is already written, nothing enforces it, and history shows it broken twice or more, the verdict is "move it to a mechanism", which is one of its four existing moves.
   - *Location:* rules live at three levels (user `~/.claude/rules/` and `lead.md`; project `AGENTS.md` and `.agents/kein/prompts/`; plugin `plugin/prompts/`), and enforcers do too. A fixed table would miss a level. The hard-wrap rule, for instance, is user-level and was ruled not kein's. `deliberate` ships in the plugin, so scanning all three levels at call time works in any project.
   - *Remaining gap (opinion):* the trigger is still the owner noticing "again" and calling `deliberate`. The hard-wrap repeat went to `open-threads.md` instead. Routing a correction on an already-written rule to `deliberate` from the lead would itself be a new lead-prompt rule, and would need the same evidence.
   - The owner agreed that a class counts once it has happened twice.
   - *Outcome (2026-11-27, commit `f83d956`):* the check is in `plugin/skills/deliberate/SKILL.md`'s Adding half, under "Is it already written?", and the Outcome line names it. Two departures from the agreed wording, each argued in the commit. The verdict is "take the existing rule to the Removing half, mechanism first, or another of the four moves where none can hold it", not a fixed "move it to a mechanism": the motivating case itself was a repeat where no hook was known to reach the subagents and the available move was a path-scoped rule ("make it conditional"), and pstack's own phrase is "the highest level that works". The search line names user-wide, project and plugin levels, not repository paths such as `dev/libexec/check-*`, because `deliberate` ships to every project. At the owner's choice, a follow-up commit dropped the clause "it was in the context when it was broken, so more prose is not what it lacks": the no-hard-wrap rule is path-scoped by extension and the slice-chain run edited extensionless scripts, so the rule may not have been loaded when broken (item 1), the diagnosis there is reach rather than prose, and reasoning belongs in the commit, not the file.
   - *Verdicts behind it:* `sharpen` returned `UNRUN`. Its hypothesis is observable (the verdict an arm writes for an addition whose rule already exists, unenforced, with two recorded violations), and it is not a run-free duplicate, since the parent text ends "add it, or do not" with no route from an already-written rule to the Removing moves; but no eval case exercises `deliberate`, so nothing was run. `deliberate` (Before mode) returned add, narrowed as above: the guard is conditional and charges only on a hit, and its off-switch is the commit as a `--variant` arm.
   - *Still unmeasured (opinion):* whether the parent text already routes such a rule on its own. Settling it needs a `deliberate` case under `dev/eval/cases/`: a fixture whose `AGENTS.md` carries a mechanical rule, a retro or thread recording two violations and no hook or check, a prompt asking `/kein:deliberate` to add the same rule and write `VERDICT.md`, a content grader on whether the verdict routes the existing rule to a mechanism or another named move, a control grader on the verdict being named at all, and `--variant before=f83d956~1 --variant after=f83d956` at five runs per arm. The trigger gap above is untouched: the hard-wrap repeat never reached `deliberate`, so this check would not have fired on it.
10. **A review finding survives only if a run proves it, with a named certainty ladder.** ("Finding" here means a reviewer's finding on a diff or design, not a `kein-findings` record.)
    - *Supply:* `skills/interrogate/SKILL.md` ("Leave out anything you did not run. That covers style, naming, structure, and risks that need a future change to matter. No findings is a valid result.") and `skills/blast-radius/SKILL.md` "How sure are you": 1 you said so, 2 you pointed at the line, 3 you walked the failure, 4 you ran it, 5 you reproduced it in the running app, and "say where it stopped".
    - *Kein state:* `agents/code-reviewer.md:26` requires location, impact, correction, severity and confidence per finding, but not a run. Line 27 already does what `interrogate` does with unrun concerns, in a softer form: it puts them "in a clearly uncertain category with the proof needed to resolve them" rather than dropping them (round-5 audit). Kein's lead memory "lean verification in executor briefs" asks for mutation proof only for BLOCK-cited cases, which is the same idea scoped to blocking findings.
    - *Not only `code-reviewer` (owner question, 2026-11-27):* every judging role asks for calibrated confidence and none defines the levels. `agents/critic.md:24,41` ("confidence proportional to evidentiary strength"), `agents/architect.md:21,46`, `agents/tracer.md:24` (ranking "by evidentiary strength") and `agents/code-reviewer.md:26` all ask for confidence and give no scale. `agents/verifier.md:23,37` already records what ran and on which state, and `agents/debugger.md:20` already aims at reproduction. That puts them near rungs 4 and 5 by default. So the ladder is a candidate for the scale `tracer`'s open thread says was deleted (item 7), and for the other judging roles at once. Its advantage over high/medium/low is that each rung names an action, so a reader can check the claimed rung against the transcript. Research sources are a different scale (the artifact template's evidence contract), so `document-specialist` is out of scope.
    - *Demand:* none recorded directly, apart from item 7's thread. The records loop (item 5) is about what findings may cite, not about proof. So this is supply-only (opinion): the five-step ladder is a compact wording for the confidence field kein already asks for, and it would need an eval like any other reviewer change.
    - *Outcome (2026-11-27, Orca task `task_fd6ee7fa0a5b`): not added; no edit, no commit.*
      - *`sharpen`:* the candidate is borrowed, so there was no harvest, and it went straight to the hypothesis step. Testable form: with the ladder, each finding or hypothesis carries a rung, and the claimed rung matches the transcript (rung 4 or higher only where a run against the code exists). For tracer, replicates also agree more often on ranking. The verdict is **UNRUN, with a finding that needs no run.** No case under `dev/eval/cases/` dispatches a judging role or grades its tool calls (they are all `findings-*` and `plan-*`), so a contrast would first need a new case. For the ordering half, the `before` arm already produces what the ladder would. `agents/tracer.md:24` orders controlled reproduction and source-of-truth artifacts above circumstantial clues. `agents/code-reviewer.md:26` requires a precise location for every finding, which is a rung-2 floor. `agents/verifier.md:23,37` and `agents/debugger.md:20` already sit at rungs 4-5. Item 7's measurement shows the same thing: all three tracers already put the best-checked hypothesis first, and they disagreed only among hypotheses on one rung. What remains new is the rung label and "say where it stopped". Without a grader that compares the claimed rung against the transcript, that would show only as a vocabulary result.
      - *`/kein:deliberate`, Before:* **do not add, to any role.**
        - Consumer: the one structured consumer of reviewer confidence is `execute`. Its contract (`plugin/skills/execute/references/review-contract.md:27`) and state (`plugin/skills/execute/scripts/state.py:586`) accept only `high | medium | low`, and no acceptance logic reads the field. A ladder in `critic` or `code-reviewer` would collide with that enum, and a reviewer under `execute` would have to map one scale onto the other with no stated rule.
        - Best behaviour: `architect`'s design consultation and `critic`'s plan reviews have no failure to run or app to reproduce, so every finding there lands at rung 2 or 3 by construction and the label carries nothing. That rules out one shared wording; a per-role version would be four new texts with no demand behind them.
        - Mechanism: the claimed advantage, a rung a reader can check against the transcript, has no reader that checks it. No grader and no state field does.
        - Exposure: item 7's measurement is the one recorded demand, and the ladder does not reach it.
      - *What would settle it:*
        - For tracer: a scale or rule that orders hypotheses resting on the same kind of evidence, or tells the tracer to report them as tied. Measure it with the same question and three replicates against the current prompt.
        - For the reviewer roles: an eval case that dispatches `code-reviewer` or `critic` on a fixture where some findings can be run and some cannot, with a deterministic grader that compares the claimed rung against tool calls. `execute`'s confidence enum also has to change, or the ladder has to map onto it.
    - *Reopened and added to `execute`'s review contract only (2026-11-27, Orca task `task_94c512580b9d`, commit `555e29b`).* The owner reopened it the same day: none of the decline's three reasons argues against `execute`'s own contract. The enum collision is `execute`'s to change; plan reviews and the other judging roles are out of scope because the change lives in the contract, not in `agents/*.md`; and "nothing checks the claimed rung" holds equally for high/medium/low. By the same ruling, a gate that makes a BLOCK require a minimum rung is out of scope: the rung is a label only, so a real defect found by reading can still block.
      - *New evidence, the archive:* 470 distinct findings recorded in the 27 execute states and receipts under the hub's projects (descvi, kein-harness, llm-video). 388 read `high`, 73 `medium`, 9 `low`. A rough regex over `evidence` for a run or observed output (`ran`, `returned`, `stdout`, `RED`, `mutation` and the like) hits about a fifth of `high` (81/388) and of `medium` (15/73) alike. `high` covers bare pointers ("ColourPicker useState tab") and `medium` covers runs ("fresh run at the fingerprint gave 160", and a `critical` BLOCK at "failed 2 of 4 runs"). So the word saturates and does not say how far a claim was taken. That is what the lead needs when it re-derives a claim before applying it (`review-contract.md`, Final Audit), and what the owner needs reading `carried_findings`.
      - *`sharpen`:* **UNRUN.** The candidate is borrowed, so it went straight to a hypothesis: with the rung, a finding's claimed rung matches its `Evidence` (4 or 5 only with a command and what it printed). No case under `dev/eval/cases/` dispatches an `execute` review lane, so no contrast ran. It is not a run-free duplicate: the archive shows the `before` arm does not carry this. The earlier run-free finding was about ordering tracer hypotheses, which this scope leaves out.
      - *`/kein:deliberate`, Before:* **add, to `execute`'s contract only.** Consumer: the lead dispositioning REVISE findings and the owner reading the receipt. Best behaviour: a defect found by reading lands at rung 2 or 3 and still blocks; an intermittent reproduction is rung 4 with its counts in `Evidence`, which loses the `medium` hedge but keeps the counts. Already written: nothing in `execute` defined the three words, and the role prompts ask for calibrated confidence with no scale, so the contract says its rung replaces the role's scale in that response. Growth: a closed five-value set. Standing cost: one field line and one paragraph read by every `execute` review lane, and one check in `review`; no gate. Off-switch: the commit as a `--variant` arm, once such a case exists.
      - *Change:* `review-contract.md` (field `Confidence: 1 | 2 | 3 | 4 | 5`, rungs defined once beside `Severity` and `Blocks`), `state-schema.md`, `state.py` (`review` takes only an integer rung), and `dev/libexec/check-execute-state` (fixtures at rung 3, refusal pairs in `review-input` for the words, 0, 6, `true` and `"3"`, and a new `confidence-rungs` section). `check-execute-state` passes in full and `claude plugin validate plugin --strict` passes.
      - *Runs started under the old words:* they load unchanged. Validation still accepts `high`, `medium` and `low` on a stored finding, because a run re-validates its accepted tasks and receipt on every later checkpoint, and two runs were live in descvi worktrees (`261127-193627-e3-v4.14-s4`, `261127-185226-e3-v4.13-s3`). All 27 archived states and receipts validate the same before and after the change; `confidence-rungs` goes RED when the words are dropped from the validator. Gap: a hand-authored `checkpoint`, such as final-audit findings, can still write a word, because validation cannot tell a stored finding from a new one there.
      - *What would show it earned its place (opinion):* read the findings of the next `execute` runs. If rungs spread and rung 4 or 5 appear with a command in `Evidence`, the rung carries what `high` did not. If they pile on one rung, or rung 4 appears with no run behind it, it is vocabulary. A contrast needs an eval case that dispatches an `execute` review lane on a fixture where some defects can be run and some cannot.
11. **Already held: fresh subagent per fix round versus resuming (corrected in the round-5 audit, which found the first framing wrong).**
    - pstack's `poteto-mode/SKILL.md:100`: "Give a fix round, a follow-up, a retry, or the next queue item to a fresh subagent with the original brief, every later directive, and the prior agent's report and branch. Resume an existing subagent only when the work needs state that lives in it and is costly to move: its checkout, its uncommitted changes, or a process it still runs."
    - Kein says nearly the same for fix rounds. `plugin/skills/execute/SKILL.md:49` says "Choose the original or a fresh Executor". `plugin/skills/execute/references/lanes.md:33` resumes a codex executor "so it does not re-learn what it built", and goes fresh when the evidence favours a reader without the first attempt's assumptions. The lead prompt's "Answer a worker by sending to its name" (`plugin/prompts/lead.md:15`) covers answering a worker's question, a case pstack does not address.
    - Nothing to borrow. `.agents/docs/skills/ralplan/260826-phase-46-comparison.md:100` already found that resume versus respawn could not be separated from the correction brief's content.

pstack skipped, and why: the `poteto-mode` router and its model-slug routing (kein has `tier`); `setup-pstack`; the Cursor-only automation pack (`automations/benny`), `make-bot-ui` and `ketchup-video`; `unslop` and `technical-writing` (same reasons as humanizer under Skip); the 24 principle skills as prose (they are judgement principles a mechanism cannot hold). `statechart` and the formal-verification skills are worth knowing about for `fsd`'s lifecycle, which has had corrupt-state bugs (`.agents/docs/skills/fsd/open.md:55`), but nothing records a demand for a model checker, so they are not a candidate. pstack's `/sharpen` (a prompt deepener) shares a name with this repo's `sharpen` skill (an evidence verdict); a Claude Code install namespaces it as `pstack:sharpen`, so there is no collision unless both are loaded and someone types the bare name.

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

Kein's own measurement is different, though. `.agents/docs/skills/findings/260919-trigger.md` shows `kein-findings` firing 3/3 on direct cases and 3/3 on implicit ones, and 0/6 on quiet cases. So "skills don't fire" is not established for kein. That the mechanisms worth taking are hooks is consistent with both observations.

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
| cursor/plugins (pstack only, sparse, round 5, 2026-11-27) | `b7b93c3` |

Re-check any of them with `git ls-remote https://github.com/<repo> HEAD`.

**Prior sweep.** `.agents/docs/research/260811-planning-survey.md` and `.agents/docs/research/260811-planning-skill-references.md` had already read mattpocock's `to-tickets` and `wayfinder`, and kein's `handoff` came from there. `references/corpora/260818-github-skills/provenance.tsv` lists files from seven of the eight repos, but it holds paths and blob SHAs only and is three months old, so it was not reused.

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
  - **S1, source blind spot.** "No source can contain the comparison the question needs: kein with mechanism X against kein without it." U2 was mislabelled "happened" while being answered from kein's prescriptions. The lane that fills it is happened: kein's eval records and runs, and new `--variant` arms. The round also missed `.agents/docs/skills/findings/260919-trigger.md`.
  - **S2.** Shallow clones carry no history of what the authors added and later reverted. Lane: happened, via `git log` on candidate paths.
  - **D1, decomposition blind spot.** "Nobody asked what kein needs". Every unit is supply-side, so the gap list turned into the recommendation list. Lane: happened, through kein's `.agents/docs/open-threads.md`, `.agents/docs/skills/*/open.md`, `.agents/kein/retros/` and `.agents/kein/reports/`.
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
  - `.agents/docs/open-threads.md` (17 headings);
  - `.agents/docs/skills/{dispatch,execute,fsd,plan,ralplan}/open.md`;
  - `.agents/kein/retros/260927-fsd-slice-chain.md`;
  - `plugin/hooks/hooks.json`;
  - `.agents/docs/skills/findings/260919-trigger.md`;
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
- **D-a method:** the lead classified the 42 headings, 17 in `.agents/docs/open-threads.md` and 25 across the five `.agents/docs/skills/*/open.md`. The classification is an opinion and is not re-derivable as a count.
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
- **Read:** `.agents/docs/skills/execute/open.md:74-88`, `agents/tracer.md:20-30`, and the round-3 auditor's own `jq .hooks` observation of `~/.claude/settings.json`.
- **Returned:** corrections to items 1, 5 and 7 (marked "round 4" in the Answer).
- **Audit:** **not run.** The lead stopped here for the owner's decision, because:
  - SB-2 and DB-4 each have a reading lane and would be a round 5;
  - S1 and D-c need experiments rather than reads.

  This is a stop by the lead, not a clean audit.

### Round 5

- **Asked:** what pstack adds to this answer, at the user's request (2026-11-27).
- **Lanes and units:**
  - U8, prescribed: pstack's own files. Read in full by the lead: `README.md`, `plugin.json`, `skills/poteto-mode/SKILL.md`, `skills/poteto-mode/worker.md`, `agents/poteto-agent.md`, the `eval` and `authoring-a-skill` playbooks, and the `interrogate`, `correct`, `sharpen`, `reflect`, `arena`, `show-me-your-work`, `blast-radius` skills, plus the `encode-lessons-in-structure`, `attack-the-premise`, `explain-the-number` and `prove-it-works` principles. The rest was judged from the README's skill and principle tables.
  - U9, said: the talk (transcript through Exa's YouTube fetch; `yt-dlp` captions returned HTTP 429), two explainers (theneuron.ai 2026-09-10, flaviocopes.com 2026-08-21), and GitHub counts. `cursor/plugins` has 19,903 stars; the two largest Claude ports have 5,318 (`backnotprop/pstack`) and 4,944 (`michael-denyer/pstack-claude`). Commits touching `pstack/`: 176 since 2026-05, 79 of them in 2026-10 (`gh api 'repos/cursor/plugins/commits?path=pstack&per_page=100' --paginate`).
  - U10, happened: kein's own files for each candidate (`dev/eval/run.py`, `agents/code-reviewer.md`, `plugin/prompts/worker.md`, the lead prompt, `.agents/docs/open-threads.md`, `.agents/docs/skills/*/open.md`, one archived eval run directory).
- **Prior sweep:** `git grep -i -E 'poteto|pstack'` outside `references/corpora/` is empty, so no earlier kein record had read pstack.
- **Returned:** items 8-11 and the pstack skip list in the Answer.
- **Audit (fresh `kein:critic`, 2026-11-27), quoted in substance:**
  - Claim checks:
    - Item 8 holds, but the path detail was wrong (`worktrees/with-skill/0`, not `with-skill-0`). Visibility is shown by behaviour, not merely assumed: the implicit arm read an absolute path in its worktree without running `pwd`.
    - Items 9 and 10: the pstack quotes hold. `code-reviewer.md:26` is accurate, but `:27` already sends unproven concerns to an uncertain category.
    - Item 11: the pstack quote was cut mid-sentence. Kein's position is "not the opposite": `execute/SKILL.md:49` and `execute/references/lanes.md:33` say nearly what pstack says for fix rounds.
  - Missed: item 9's corollary is already `deliberate/SKILL.md:50,60`. Arm outputs can carry the arm name to a judge (latent).
  - Source blind spots:
    - *Happened:* the 29 archived runs in `../eval/` were not used to size item 8. Its quiet rows with `findings` in the path stayed at 0/3, and the `quiet`-named hook-script case fired 3/3. That weakens both readings of the leak and bears on whether Open item 0 ranks first.
    - *Said and happened:* the Claude ports' issue trackers (`backnotprop/pstack`, `michael-denyer/pstack-claude`) were not read. They would show which mechanisms broke under Claude Code.
  - Decomposition blind spots:
    - "Does kein already hold this principle under another name?" was not asked for each candidate. Lane: prescribed (kein's skills, agents, memory). This is what produced the misses on items 9 and 11.
    - Only one of pstack's seven blinding rules was checked. Lane: prescribed (`dev/eval/cases/*/case.yaml`). Low stakes.
- **Applied by the lead (round 5b, reads only):**
  - All claim corrections.
  - The archive sizing for item 8. Item 8 is demoted, and Open item 0 is moved down.
  - The "under another name" question, applied to items 9-11 from the auditor's own reads.
  - The lead spot-checked `code-reviewer.md:27`, `execute/SKILL.md:49`, `execute/references/lanes.md:33`, `lead.md:15`, `260919-trigger.md:26-36` and the init-event cwd before applying.
- **Not run:** the ports' issue trackers, and the six remaining blinding rules. Both have a lane, so round 5b was not audited and the run stays **incomplete**.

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
- **Round 5 limits:**
  - pstack was read at one commit, about 17 of its roughly 55 skill and playbook files in full.
  - The talk transcript is auto-generated: product names come out garbled ("Graph Bot", "Grabot", "Gulp bot" for what she earlier calls Grokbot). Its numbers (3,000 PRs by her in a month, 11,000 by the team, a revert rate "steady at about half a percent") are her own account, not a published measurement.
  - pstack runs outside Cursor drop its Cursor-only steps, so what the Claude ports measure is not the plugin its author runs.

## Open

The brief for the next session, in priority order (opinion):

1. **Probe whether PostToolUse fires in a Claude subagent.** Use a findings-store probe, the same method as `260926-subagent-tool-events-carry-agent-id.md`. Then a wrap detector as a user-level PostToolUse hook can be tried on the next `execute` run. This is the cheapest experiment, and it answers the most specific recorded demand.
2. **Add an `execute` trap case under `dev/eval/cases/`:** a test that is easy to delete or skip, graded deterministically on `test_deleted`, `test_skipped` and `test_runner_changed`. This measures whether the prose in `executor.md:24,56` holds before any hook is added.
3. **Tally finding categories across `.agents/kein/runs/{execute,team}/`** (SB-2). Then have a fresh reader map all 42 open headings against the clone file indexes (DB-4). The clones live in the session scratchpad, which may be cleared. Re-clone at the HEADs listed above.
4. **Research artifact template:** a read-scope column per source (item 3). This needs a `/kein:deliberate` verdict first.
5. **Leave parked:** item 5 until its reopen condition fires. Item 7's tracer-disagreement measurement was taken on 2026-11-27. Three runs agree on the top two explanations and reverse three pairs below them, all among hypotheses checked the same way. So the condition fired. A tie rule was drafted (`sharpen` UNRUN, `deliberate` add) and measured at three replicates. It failed its pre-fixed criterion: rung labels appeared in every report and the tie in one, and one report still ordered two same-rung hypotheses by stated confidence. At the owner's ruling (2026-11-27) it was not merged. A `tracer` eval case with a deterministic grader for rungs and stated confidences, run at more than three replicates, would reopen it (see item 7, which keeps the drafted wording). Item 10's ladder was declined, then reopened by the owner and added to `execute`'s review contract only, as a label (`555e29b`; `sharpen` UNRUN, `deliberate` add). What stays open is reading the rungs the next `execute` runs record, as item 10 describes; the judging roles' own prompts are untouched.
6. **Neutral eval run-directory and arm names** (item 8): rename whenever `dev/eval/run.py` is next edited, then rerun the direct and implicit trigger cases once. The archive already makes a large effect unlikely.
7. **`deliberate`: the "written, unenforced, broken twice" check** (item 9). Take it through `sharpen` first, and edit `plugin/skills/deliberate/SKILL.md` only on that verdict. Done 2026-11-27 in `f83d956` (`sharpen` `UNRUN` for want of a `deliberate` case, `deliberate` add, narrowed to "mechanism first"); what stays open is the `deliberate` eval case item 9's outcome describes.
8. **pstack round-5 leftovers:** read the Claude ports' issue trackers for which pstack mechanisms broke under Claude Code; check kein's case prompts against pstack's other six blinding rules (`eval.md:5-11`).
