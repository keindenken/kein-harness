# Open threads

Work that is parked rather than finished, with enough context to pick it up cold. Skill-specific items live beside the skill: `.agents/docs/skills/plan/open.md`, `.agents/docs/skills/ralplan/open.md`, `.agents/docs/skills/execute/open.md`, `.agents/docs/skills/fsd/open.md`, `.agents/docs/skills/cancel/open.md`, `.agents/docs/skills/guide/open.md` and `.agents/docs/skills/research/open.md` are the ones that exist. Closed items move to `.agents/docs/closed-threads.md`, or to a `closed.md` beside the skill's own `open.md`.

The phase-46 comparison — the two kickoff traces, the two finished plans, the seven-round run ledger, and the five threads they produced about the plan artifact — has moved to `.agents/docs/skills/ralplan/260826-phase-46-comparison.md`, in Korean, because it is one investigation rather than five parked items and the working discussion around it is Korean. Entry cost, the artifact carrying its own review history, the lead authoring its own requirements, and the Evidence Gate validator are all there.

## descvi can retire machine-lock.mjs — raised 2026-12-20

`ocs lock` (plan `.agents/kein/plans/261220-ocs-lock.md`, D8) is built so that descvi's own machine lock can go. Nothing in descvi changed; this entry holds what the later work needs.

What descvi-lead would do:

1. Have the user's layer wrap descvi's heavy commands with `ocs lock`, outermost.
2. Remove `machine-lock.mjs`, `with-lock.mjs`, `lock-clear.mjs` and the `runUnderMachineLock` calls. Once descvi's lock is gone the inverted lock order no longer exists for descvi.
3. Choose `OCS_LOCK_EXPRESS=0` if strict exclusion is needed, together with `OCS_LOCK_MAX=1`, on every caller.
4. Accept row 3's residual below, or adopt `--probe` once it exists (a plan follow-up: an optional `ocs lock --probe '<cmd>'` that admits at once when the probe says there is no work).

What `ocs lock` does not give, until descvi retires its lock:

- **D8 row 3.** descvi takes its lock after selection and only when a selected step is heavy. `ocs lock` wraps the whole command, so a heavy run's light prefix (selection, a few seconds) counts against the queue, and a no-work run of a command with no clean short run in its history waits its turn. The exact boundary needs descvi's own selector, which `ocs lock` must not know.
- **The inverted order is unsupported.** `pnpm with-lock -- ocs lock -- <cmd>` can deadlock: the run holding descvi's lock waits in the `ocs lock` queue while every `ocs lock` holder waits for descvi's lock. descvi's `AGENTS.md` tells its agents to run Playwright started outside the entry points as `pnpm with-lock -- <command>`, so an agent that also follows a user-layer rule to wrap heavy runs can compose either order. The docs steer toward `ocs lock` outermost; recovery is `ocs lock status`, then `ocs lock release <ticket>`.

**Reopen when** the user decides to retire descvi's lock, or an agent reports a stuck queue in the inverted order.

## Flow cleanup across execute, toss and fsd — raised 2026-12-20

execute now runs three ways: alone, as a parent that delegates lanes (`references/lanes.md`, read only under `--executor lead`), and as a child a toss launched. The worktree-lanes plan adds execute → toss on top of toss → execute, and a request from another project asked toss to carry a PR-and-merge procedure. The owner judged that execute is turning into a hybrid and that putting the PR procedure into toss would mix a third concern into the transport layer.

- Decide, after the review-final and worktree-lanes plans land, whether to separate what each of the three reads (reference files per role) or split a skill out. A skill toss launches does not need model invocation, since `/kein:execute` heads the launched prompt and runs under `disable-model-invocation` too. Read fsd's stages in the same pass, since fsd drives the same skills.
- Repository shipping procedures (push, PR, rebase, CI, merge) stay in the repository's own skill, outside the harness. What the harness owes is that a tossed run is told which skill is its last step. The owner prefers that this be attached automatically rather than through a long flag such as `--finish <skill>`.
- Everything after `/kein:execute` on the launched prompt line reaches execute as its arguments. Before attaching a goal there, check what execute does with free text in its arguments and whether its argument handling should change; the alternative is a header line the toss writes and `toss/references/tossed-run.md` reads, as `report-to:` and `toss-then:` already work.

Reopen when: the review-final and worktree-lanes runs are merged, or a tossed run is wanted to ship its own PR.

## The ported skills have never been read against the `standing-prompt` skill

Every skill except `plan` arrived from `~/.codex-orca` rather than being written here, and the rules for editing a standing prompt were written afterwards. `plugin/hooks/standing-prompt-paths.txt` lists `**/SKILL.md` and `**/prompts/**/*.md`, so the edit-time guard already holds these files to the rule, `plugin/skills/standing-prompt/SKILL.md`; nothing has been read against it.

Its eight rules are not stylistic. Four of them delete text rather than reword it: a line that binds nothing, a restatement of what the repository already shows, an enumeration where a principle would cover the unforeseen case, and a number that is neither regenerable nor version-anchored. A fifth moves text out — provenance belongs in the commit that makes the change, not beside the rule.

Two findings from 2026-08-19 are what makes this worth a pass rather than a habit. `execute`'s serial-ledger sentence was read as forbidding the thing it permits, which is a "point at the collision" failure — the sentence carries a permission and a prohibition in one line and settles neither. And `ralplan` required a `Status reason` naming why approval is absent while its own review contract forbade a fresh lane from receiving exactly that, which is a collision between two files that nothing named.

Do it as a pass over one skill at a time with the rules open, not as a sweep. The measurement programme exists to catch what a rewrite breaks, and `plan` is the only skill it currently covers.

## `tracer` ranks by a scale that was deleted

`agents/tracer.md` step 4 says to "label provenance and rank evidence strength", and step 7 to "reject, down-rank, retain, or merge explanations only as the evidence warrants". Neither the prompt nor anything in the skill tree says what the strengths are or how a conflict between two of them resolves. `prompt-porting-notes.md` records what happened: a six-tier evidence-strength scale and its conflict rule were removed in normalization, and the instructions that consumed them were not.

Not unexecutable — a model asked to rank will rank. Undefined, which is worse in a specific way: two tracers reach different orderings from the same evidence and neither is wrong, so the ranking cannot be argued with. That is the failure the scale existed to prevent, and it leaves no trace in any single run.

Unlike `plan`'s pre-mortem, this one has no in-repo home. There is no `tracer` skill — the role is a prompt and nothing else — so a scale cannot be added beside it the way the pre-mortem's shape went into `plan-template.md`. Either the scale returns to the canonical prompt, or the two instructions stop naming a ranking they cannot define. That is a decision about canonical, which is the same per-vendor-wording question the closed extraction thread left unresolved (`.agents/docs/closed-threads.md`).

It is the sharpest of the four siblings `prompt-porting-notes.md` lists under "Where the reduction went too far", now that the pre-mortem has turned out to work without its rubric. Worth taking before the other two, and worth measuring first: whether two tracer runs on one question actually disagree about ordering is a cheap thing to find out and would settle whether this costs anything in practice.

Deferred to a measurement round (`.agents/kein/requirements/260926-open-items.md`), with the rule fixed in advance: run tracer several times on one question; if the rankings disagree, restore a defined strength scale with its conflict rule; otherwise leave the prompt as is.

Measured on 2026-11-27: the rankings disagree. Three `kein:tracer` runs on one question (why `findings-hard-unrecorded` timed out in L1-L3 and not in L4-L5) agree on the top two explanations and reverse three pairs below them. Two of the three also ordered their list against their own stated confidences. The table is in `.agents/kein/research/261125-popular-skill-repos.md` item 7. So the rule above now says to act, and the measurement narrows what acting means. Every reversed pair sat on the same kind of evidence, archive reads with nothing run. A scale that ranks by the kind of evidence, such as pstack's action ladder (item 10 there; later added to `execute`'s review contract as a label only, not to `tracer`), ties them. What is needed is a rule that orders hypotheses checked the same way, or the other option above: tell the tracer to report such hypotheses as tied, and stop naming a ranking.

Drafted and measured on 2026-11-27, and not merged. The draft of `agents/tracer.md` placed each hypothesis on an action rung (a clue or say-so; pointed at the line or record; walked the mechanism against the record; ran a probe; reproduced it under control), ranked by rung, reported same-rung hypotheses as tied with the probe that would lift one, and stated extra assumptions and missing predictions against a hypothesis instead of ranking on them. `sharpen` returned UNRUN for want of a tracer eval case; `deliberate` returned add, as a rewrite of the weighting and down-rank lines. The remeasurement, three replicates on the same question with the criterion fixed in advance, failed it. No pair was ordered both ways, but the tie appeared in one report of three, one report ordered two same-rung hypotheses by stated confidence, and one tied hypotheses it had labelled on different rungs. A control on the previous prompt under the same rebuilt brief disagreed less than the first measurement, so three runs cannot credit the rule with the missing reversals. The owner ruled on 2026-11-27 that a rule which failed its pre-fixed criterion does not land, so `agents/tracer.md` is unchanged and this thread stays open. Item 7 of the research artifact keeps the table, the method and the drafted wording verbatim. Stated percentages carry an order the draft did not govern, and whether confidence should be stated per rung rather than per hypothesis needs its own verdicts. What would reopen it: a `tracer` eval case with a deterministic grader that reads rung labels and stated confidences, run at more than three replicates.

## The lead prompt can now be an arm's, and one run has used it

`kein-dev eval --lead-prompt <path>` appends a standing lead prompt to every arm, which is what a launcher does in real use. It defaults to `none`, so nothing about a run without it changed; the manifest records which side a run was on. One run has used it: `dev/eval/cases/code-blocked-rates/case.yaml` (line 16) runs both arms with `--lead-prompt plugin/prompts/lead.md`, and its result was recorded on 261128 (0b5c223).

Two measurements it makes possible, neither taken:

`where-justification-lives.md` closes on "No `ocs eval` comparison of `kickoff.md` vs `lead.md` exists" — the rewrite that cut 56% of the words was never measured against the prompt it replaced. Both files exist. This is the flag that would run it.

And the plainer one: whether any of the plan-quality results move when the lead is not bare. Apart from `code-blocked-rates`, which is a code-fix case, every number in the programme was produced under a lead with no standing prompt at all, which is not the configuration anyone actually works in.

Two things to expect when turning it on, both recorded in `resolve_lead_prompt`. `plugin/prompts/lead.md` is now only the core; the owner's Korean-language rule moved to the user layer `~/.agents/kein/prompts/lead.md`, so a run meant to reproduce the owner's lead needs a file that concatenates the two — and that language rule then lands on a headless `claude -p`. Against the built-in `with-skill`/`without-skill` pair it also hands the control arm instructions naming `ocs ask` and `ocs team`, which are on PATH only through the plugin that arm does not have. Neither applies to a `--variant` pair, which is the cleaner place to take the first reading. A third: the lead prompt now leaves `SendMessage` loading to the worker prompt, which reaches only an interactive session's subagents, so an arm's workers never get it.

## A default eval run's plugin copy could now be dropped

Now that the manifest records the harness commit (closed 2026-09-26, `.agents/docs/closed-threads.md`, "A default eval run does not record which harness it ran"), the copy itself — ~800K for a default run, ~1.4M for a `--variant` one — is no longer the only record of what ran. Not urgent; worth doing next time the manifest shape is touched.

## Seven notes from the old wiki bear on how the harness is written, and none has been weighed

The findings drain of 2026-09-19 (`~/Documents/wiki` commit `639dd30`, plan `.agents/kein/plans/findings-wiki.md` S4) kept only measurements of runtime behaviour. Seven items were not that, but each argues for a change to a rule or a skill here, so they are listed for `/kein:deliberate` rather than kept in the findings store:

- `~/Documents/wiki_deprecated/_raw/note/260802-consensus-round-lessons.md`, `260803-parallel-verification-lane-operation.md`, `260804-lead-prescriptions-and-truncated-populations.md`, `260805-attribution-by-capability-and-neighbouring-claims.md`, `260806-a-red-gate-in-a-world-that-cannot-happen.md`: lessons from running verification lanes on descvi. Much of this already shaped `plugin/prompts/` and the execute and ralplan skills through the 260810 prompt revision; what has not been checked is which of it did not land.
- `~/Documents/wiki_deprecated/_raw/note/260809-rewriting-standing-agent-prompts-on-measurement.md`: the test for whether an instruction is worth its tokens. `plugin/skills/standing-prompt/SKILL.md` is its descendant; whether anything was lost in the move is unchecked.
- `260819-Building Docs for Agents, Not Humans Inside OpenWiki.md`, in `~/Documents/wiki` snapshot `28e2385` under `_raw/`: how to write repository docs for an agent reader, which is what the `instructions` skill does to AGENTS.md.

## An Orca-launched interactive Claude worker would get the lead prompt

An interactive Claude worker that Orca orchestration launches in its own pane would run under `CLAUDE_CODE_ENTRYPOINT=cli`, same as any other interactive session, and would get the lead prompt from `plugin/hooks/prompt-layers.py`, and not the worker prompt, which only SubagentStart delivers. `ocs team` starts Codex, so it launches no such worker. `toss` does launch an interactive Claude session this way (`orca agent launch --agent claude` in `plugin/skills/toss/scripts/toss.sh`), but that session is a lead running `/kein:fsd` or `/kein:execute`, so the lead prompt is the right one for it. What tells an Orca-launched Claude worker apart is unmeasured.

## `writer` and `designer`: experiments and wiring

Raised 2026-09-23 as two roles meant to consult other material and produce the single best version from it, not to generate from scratch. `writer` now exists (`agents/writer.md`, rendered to `plugin/agents/writer.md`): a general writer whose expected main use is code documentation, not a prompt-writing specialist. Prompt-writing rules stayed out of the role body; they live in the `kein:standing-prompt` skill (`plugin/skills/standing-prompt/SKILL.md`), which the standing-prompt guard hook makes an agent, a subagent included, invoke before its first edit of a matching file. The design's evidence is `references/corpora/260926-github-agents/` — read its README and `analysis/synthesis.md` Q6 for the list of experiments E1–E12 — which shows what popular authors write, not what works; no part of the role is measured.

Open:

- Which experiments to run first, since no eval case exists for `writer` yet: E2 (is the standing-prompt rule followed by a writer, including after compaction, when the guard's per-agent marker stays set while the rule may have left the context; the guard holding a lead's and a general-purpose subagent's first Edit of a matching file was measured 2026-12-15, `~/.agents/findings/261215-pretooluse-hook-gates-instruction-file-edits-per-agent.md`, and with the skill as the way to clear it a `kein:writer` and a `kein:executor` subagent and a first-call Write of a new `SKILL.md` were measured the same day, `~/.agents/findings/261215-skill-invocation-clears-instruction-file-edit-guard-per-agent.md`), E4 (edit mode: preserve-by-default vs. cut), E7 (missing input: stop and ask vs. assume and disclose), E8 (writer or eval runs the mechanical checks) — the four the role's own choices hinge on.
- The globs in `plugin/hooks/standing-prompt-paths.txt` do not match role files such as `agents/*.md` or `.claude/agents/**`, so the edit-time guard does not fire when a writer edits a role prompt. Whether to widen them is undecided.
- Cross-vendor dispatch (`ocs team`/`ocs ask` with `--agent writer`) sends only the role body, and Claude hooks such as the standing-prompt guard do not run on the other vendor, so the brief must name the rule file. Only the guide skill's dispatch reference covers it, as an instruction to the lead (`plugin/skills/guide/references/dispatch.md:34`); nothing does it automatically.
- Whether `execute` should route documentation tasks to `writer` instead of handing everything to `executor` is undecided.
- The owner's original wish — synthesising the single best version from several drafts or outside examples — is covered in the role only as "outside material shapes wording and structure, never facts". Whether a dedicated synthesis mode is needed is untested (E9).

`designer` now exists too (`agents/designer.md`), grounded in `references/corpora/260926-github-designers/` (`analysis/synthesis.md` Q6 lists evals 1–13). Its output form is set by the brief, taste comes from project rules or a design skill the brief names, it renders and reads what it made where a renderer exists and labels everything else not verified, and it reports facts rather than quality verdicts. Open:

- The evals its distinctive choices hinge on: 1 (does it follow the no-render rule), 3 (does a loaded taste skill override the product's design system), 7 (skill self-critique in the designer versus a separate reviewer), 9 (an ambiguous brief with nobody to ask), and 12, which is cheap and settles runtime beliefs several readings rest on (MCP tools reaching a subagent, reading a PNG back).
- No design reviewer exists. The role refuses to approve its own work and leaves the pick among variants to the brief, so a verdict currently falls to the lead or the owner. Whether `critic` can carry design review, or a reviewer role is needed, is undecided.
- The harness ships no design skill, so craft comes only from what the project or the session already has. Whether to ship one (Anthropic's `frontend-design` is the corpus's best base) is undecided.
- With claude-in-chrome as the session's browser, exercising controls runs in the owner's signed-in Chrome, and permission prompts could stall an unattended run. Unmeasured.

## Per-directory `AGENTS.md` for subagents

oh-my-claudecode had a skill (probably `deepinit`) that writes an `AGENTS.md` into subdirectories such as `src/`, plus a hook that feeds them to the agent. The idea, raised 2026-09-23, is that these would help subagents most.

What is known: Claude Code loads a subdirectory's `CLAUDE.md` on its own but not an `AGENTS.md`. The owner has confirmed that Codex does not load a subdirectory's `AGENTS.md` automatically either. So these files are read only if something feeds them in: a hook on the Claude side, and the lane package on the `ocs team` side, since the harness puts no hook on a vendor lane.

Open: how omc's hook chose the file and when it fired (the source is worth reading before designing anything); whether generated per-directory docs stay accurate or become one more thing to keep up to date; and whether this belongs in the `instructions` skill, which already writes the root `AGENTS.md`.


## The global no-hard-wrap rule is broken early and fixed late

Reported by the owner 2026-09-26 from recent descvi `execute` traces, where the executors were Claude native subagents: comments get written hard-wrapped while the code is being written, and near the end of the task the executor notices and unwraps them — the work is done twice. The rule sits in `~/.claude/CLAUDE.md` and is not ambiguous. Whether the late fix is self-noticed or prompted by a reviewer has not been looked at, and why it is noticed only at the end is unknown.

The owner's plan is to move it to a user-level path-scoped rule in `~/.claude/rules/` (not the plugin — it has nothing to do with kein), in the directory where the retired `kein-standing-prompt.md` link used to sit. Two reasons. The rule only matters for source code — `.ts`, `.tsx`, `.py` and the like, which an editor soft-wraps anyway — and hard-wrap there hurts on a narrow screen and, the owner suspects, costs an agent reading the file; in an extensionless script such as `plugin/bin/ocs` it matters little, and outside source editing it is dead text in every session. And a rule injected beside the first source file read should draw more attention than a line that is always in `CLAUDE.md`, at the point where the slip actually happens — early, while writing.

What is established: user-level path-scoped rules reach Claude subagents, injected once on the subagent's own first Read of a matching file (`~/Documents/wiki/findings/260926-path-scoped-rules-reach-subagents-once.md`). An executor edits existing files only after reading them, so it would get the rule before its first edit; a lane that only creates new source files without reading one would not.

Moved 2026-09-26: `~/.claude/rules/no-hard-wrap.md`, `paths:` listing common source extensions plus `**/*.md` (the old line covered documents too), and the line removed from `~/.claude/CLAUDE.md`. A probe session confirmed one `nested_memory` injection in the main session and one in a subagent, each on its own read of a source file.

Evidence from the run just before the move, the 2026-09-26 fsd slice-chain `execute` run: executors hard-wrapped comments, and wrote plan labels ("D9", "U2", "row N") and history ("used to", "now") into them, in five of seven tasks although every brief forbade it in prose; each cost a review finding and often a correction round. Once the brief named a scratch detector (a `wrapcheck.py` over `git diff -U0`, and a grep of the added lines for plan labels) whose count the executor had to report as 0 in its final message, the wraps stopped. So a detector the brief requires is the fallback if the path-scoped rule does not hold, and it is the only one of the two that covers plan labels.

Still open: whether it works — compare comment rewrites in descvi executor transcripts before and after the move. Whether `paths:` accepts brace expansion (`**/*.{ts,tsx,py}`) is unmeasured, which is why the file lists extensions one per line.

A detector hook was added 2026-11-28, user-level and outside kein, in `~/.claude/settings.json` as `hooks.PostToolUse`, matcher `Edit|MultiEdit|Write`, beside Orca's `*` entry.
- **What it does.** The script is `~/.claude/hooks/no-hard-wrap-check.py`, stdlib Python, with `--file`, `--commit` and `--diff` modes for checking by hand. It checks only the lines an edit added. On a hit it returns `decision: block`, and the reason names the file and lines the agent just wrote.
- **Why it names the lines.**
  - With a generic message, a subagent fixed the wrap in only 2 of 6 runs; it declined as outside its task (`~/Documents/wiki/findings/261128-posttooluse-hook-reaches-subagent.md`).
  - With the line-naming message, 8 of 8 haiku subagent runs fixed it on the next write.
- **Measured by the build session.**
  - On wraps that history later unwrapped, it caught 1,285 of 1,398 pairs (91.9%): comments 95.1%, unindented Markdown 91.8%.
  - Clean `agents/*.md`, `plugin/skills/*/SKILL.md` and `docs/en` gave 0 flags.
  - Random samples of flagged past lines were 50 of 50 true in kein-harness and 50 of 50 in descvi.
  - Thresholds: the first line is 60 columns or more for a lowercase continuation, 70 or more otherwise, and at most 120. Wide characters count 2.
  - The full report and scripts were in that session's scratchpad and may be gone. Re-derive with the CLI modes.
- **What it does not reach.**
  - Files written through Bash (heredoc, `sed`).
  - codex and antigravity lanes.
  - Wraps inside list items, lines ending in a period, and wraps shorter than 60 columns.
  - Only haiku was tried live.
- **Still open:** whether wraps in executor output drop in real runs now that the rule and the detector are both live.

## `ocs team codex` failed to start a worker twice in one descvi session, then worked — raised 2026-09-29

In a descvi `text-canvas` session (launched in the descvi checkout, moved into a worktree with EnterWorktree) `ocs team codex --agent executor` failed twice on 2026-09-29 (~09:27 and ~09:30), then worked on the retry the next day with the same package and flags. The first failure's `worker-start.json` reads `state=failed, stage=agent_readiness, lastError=timeout` after about three minutes, on a reused terminal; `ocs team` took the returned dispatch id as attached and reported "failed after 0s". The second attempt left no `worker-start.json`, and its terminal sat idle on codex's welcome screen with the brief unsent until the session ended.

What is established: the misreport (0d600e2 now stops on `failed`/`outcome_unknown`, names the state and stage, and leaves the terminal open). What is not: the cause. Not reproduced from the harness pane with the same role, model (`gpt-5.6-terra`), effort, a 6.4 KB brief, a target worktree other than the pane's, or codex 0.158.0 (auto-updated 2026-09-29 07:51, before both failures). The remaining difference is the session's launch checkout plus EnterWorktree, and Orca's app state at the time (it restarted afterwards, so no live state was left to read).

**Reopen when** a lane fails again with the new message; the terminal it leaves open and `worker-start.json` are the evidence.

Related: the same session's fsd hooks also missed its worktree run (`.agents/docs/skills/fsd/closed.md`, "The hooks did not see a run started in a worktree"), which points at the same launch-checkout versus worktree split.

## `ocs ask` traces and the SessionStart home-run are not covered by the `ocs team` lane fixes — raised 2026-09-29

Left open by bdf2030, which serialized the Orca binding for parallel `ocs team` lanes from one pane and made their run directories unique.

- **`ocs ask` trace names.** `ocs-ask` names its trace directory `runs/ask/<YYMMDD-HHMMSS>-<role>` and creates it with `mkdir -p`, so two calls with the same role finishing in the same second share one directory and overwrite each other's `prompt.txt`, `command.txt`, `response.txt` and `stderr.txt`. The answer itself goes to stdout, so only the trace is lost. Not observed in a real run. `ocs team` claims its name with `mkdir` and takes a numeric suffix on a collision; `ocs ask` would take the same.
- **SessionStart `ocs home-run --hook` takes no lock.** The `ocs team` binding lock (`~/.local/state/kein/orca-bind/<terminal handle>`) does not cover it. It matters only when a new or resumed `claude` starts in a pane while one of its lanes is inside the few-second locked stretch, which needs lanes that outlive their session. A cheap fix is for `--hook` to try the lock once without waiting and skip when it is held, since a held lock means a lane will return the pane home itself. Not observed.

**Reopen when** either shows up: a lost `runs/ask` trace, or a lane fenced right after a session start in the same pane.

## `ocs team codex --resume` of a large session delivered no brief — raised 2026-10-01

In the descvi `text-canvas` worktree, `--resume` of run `261001-002014-executor` (a 2.4 MB codex session, 329 events, whose first dispatch ended `worker_report outcome=failed` after 480 s) started a dispatch that stayed `ready` with `turn_start=unsupported`. The session file was not written after the resume, so no turn was taken; the lead stopped the lane by hand after four minutes and started a fresh worker. The terminal was closed before its screen could be read. The lead later found the resumed worker's own terminal still alive, and its screen ended with `Fork created. You can continue here.`, a weekly-usage-limit warning, and an empty prompt: the brief had not landed and left no draft, so the composer-draft nudge had nothing to press. Which of the two notices, if either, took the typed input is not established.

Not reproduced: resuming a fresh small session from the harness pane worked, including a resumed task that ran past 90 s, and `turn_start=unsupported` also appears there, so it does not tell the two apart. The likeliest cause is the resumed TUI still loading a long history when the brief was typed, so the input was lost, but nothing measured supports it over another. `ocs team`'s existing composer-draft nudge presses Enter only when Orca reports a draft in the composer.

`ocs team` now warns once after 90 s when a resumed worker's session file has not been written since launch, and saves the worker's screen to `stalled-screen.txt` in the run directory. **Reopen when** that warning appears: the terminal it leaves open holds the screen, and `orca terminal read --terminal <handle> --screen` says what the resumed TUI was showing.

## `ocs team antigravity` is measured part way — raised 2026-11-18

`ocs ask antigravity` landed in c529468. `ocs team` still takes only `codex`, and a write-capable lane through `agy` (Antigravity CLI 1.5.11) needs a different answer at each point where `ocs-team` leans on Codex. Measured so far:

- **Orca attachment.** Orca 1.4.262 lists `antigravity` as a TUI agent id (`orca agent launch --agent antigravity`, with `--model`). Whether `worker-start --terminal` attaches a dispatch to an `agy` TUI that `ocs team` launched itself has not been tried.
- **Role injection.** `agy` has no `developer_instructions` field. A custom agent file with `mainAgent: true` does the same job: its body reached the model as instructions, and its `tools` list was the model's tool set, both in `-p`. The file was read from `<workspace>/.agents/agents/` and from `~/.gemini/config/agents/`, so a lane can write `~/.gemini/config/agents/kein-<run>.md` and launch with `--agent kein-<run>` without touching the worker's tree. The file then has to be removed when the lane closes. An omitted `tools` gets only a small read-only default set, so the list has to be written out.
- **Not measured.** How an unattended worker gets write and command approval: `--mode accept-edits` approves edits but not commands, `auto` runs commands in agy's terminal sandbox, and whether that sandbox lets the worker reach Orca to report is unknown. Also session identification for `--resume` (`--conversation <id>`, with conversations under `~/.gemini/antigravity-cli/conversations`), the trust prompt (`trustedWorkspaces` in `~/.gemini/antigravity-cli/settings.json`), and the idle signal Orca uses to tell a worker is done.

**Next step** is one end-to-end lane in a scratch repository, with the approval mode chosen first, since it decides how far the worker can write.

## `ocs team close` checks only the named run's dispatch, not a later resume in the same tree — raised 2026-11-21

A lane resumed with `--resume` leaves one run directory per invocation in the same worktree. `ocs team close` reads the dispatch from the run directory it is given, so closing an earlier one passes the live-dispatch guard while a later resume may still be working there. Since dc05249, `--discard` then removes the tree under that worker and closes the earlier, already-finished terminal rather than the live one. This predates dc05249; before it, a plain close of a merged lane had the same gap. The occupancy roster in `ocs-team` (the loop over sibling `command.txt` files with the same `cwd=`) already finds such workers and could be reused by close.

**Reopen when** a resumed lane is closed by its first run directory, or a worker is found running in a tree that close removed.

## Reaching a hibernated Orca pane needs a guarded `ocs wake`, and raw `orca terminal close` is open to every agent — raised 2026-11-21

Measured in `findings/261121-orca-pane-hibernation-ends-the-claude-process.md` (orca 1.4.266, claude-code 2.1.330). Orca's pane hibernation ends the Claude process. While a pane sleeps, SendMessage, `orca terminal send` and `orca terminal switch` all fail. `orca orchestration send` mail is kept and nudged in only when someone clicks the pane. A sleeping session can be woken without a click: `orca terminal close` on the hibernated handle, then `orca terminal create --worktree path:<dir> --command "claude --resume <session id>"`. After that SendMessage reached it, the old tab disappeared from Orca's window, and only one process held the session.

Doing that by hand is easy to get wrong:

- `orca terminal close` checks no ownership. Any agent with the CLI can close any pane by handle, from any directory, including a live one mid-turn. Closing an already-closed handle also answers `ok`, so a wrong close gives no signal.
- If the hibernated pane is left open, clicking it later starts a second `claude --resume` on the same session.
- `claude --resume <id>` looks for the transcript under the directory it starts in. It is not measured whether it finds a session started elsewhere, or where a session that moved with EnterWorktree has to be resumed. Orca records the pane where it was first opened.

Two candidate pieces, neither built:

1. `ocs wake <session name>`. It takes a session name, never a handle, and acts only when the session's pane is hibernated (`connected: false`, `exitCause: operator_close`) and no live claude process holds the session id. It closes that pane and resumes the session in its recorded directory.
2. A hook in the `git-guard`/`spawn-guard` style that blocks an agent's raw `orca terminal close` on a connected pane. `ocs team` and `ocs team close` close the terminals they launched, so they have to be exempt.

**Next step** is `/kein:deliberate` on whether the hook is worth its exemptions, then a measurement of `claude --resume` from a directory other than the session's own.

## Windows is not a supported platform, and what stands in the way is known only from reading — raised 2026-11-27

The owner wants Windows to work eventually. Nothing has been run there; what follows is from reading `plugin/`, and `onboard` prints "not supported yet" on a Git Bash, MSYS or Cygwin shell for that reason.

- Every script is POSIX `sh` (`dash -n` passes on all of them), so they need Git Bash or WSL; a bare `cmd` or PowerShell has no `sh`, and the hook commands in `plugin/hooks/hooks.json` start with `sh` or `python3`. The interpreter is named `python` or `py` on a stock Windows install, not `python3`.
- `fcntl` is used for locking in `ocs team` and in execute's `state.py`; it does not exist on Windows.
- `ocs ask antigravity` needs `sandbox-exec`, which is macOS only; `ocs team` leans on codex's own sandbox, whose behaviour off macOS was not checked.
- Orca's own statusline and hook scripts have `.cmd` branches, so the HUD wrapper (`plugin/hud/wrapper-block.sh`, a `sh` block prepended to Orca's `sh` script) would need its own Windows path.

Linux is closer but equally unrun: no macOS-only command was found outside `ocs ask antigravity`. Reopen with a run of the `dev/kein-dev check-*` set on each platform before changing code.

## Source defects the 2026-11-28 docs review surfaced

Two reviewers read the new `docs/en/` against the code and found these outside the docs. The docs now describe the code as it is, so fixing any of them means updating the matching page in `docs/en/` and `docs/ko/` in the same commit.

- `/kein:ping` answers `kein: pong (skills-dir, loaded in place)` in every install mode, which is false for a marketplace install.
- Stale text: `onboard.sh`'s Python-step guard list still omits bg-shell-watch; `ocs-team`'s comment at line 195 says five write-capable roles (`plugin/agents.json` now has seven; `ocs-ask`'s nine read-only still holds); `dev/libexec/check-findings`'s `#:` line says the kein-findings tree is held to two files.

## Splitting kein into a core plugin and a `kein-dev` plugin, and a writing skill — raised 2026-11-28

The owner wants an interview on two scoped changes before any plan. Nothing is decided yet; this records the inputs gathered so far.

- **Rename and split.**
  - The current plugin would become a development-centred plugin, working name `kein-dev`.
  - `dev/kein-dev` would become `dev/cmd`, which frees the name and is small: three `AGENTS.md` lines plus script paths.
  - The CLI `ocs` would become `kein`, shared by every plugin of the family, with each plugin carrying its own subcommands. The CLI was not renamed before because it would collide with the plugin name.
  - The size today: `kein:<skill|role>` appears 256 times in 28 files and `ocs` 791 times in 60 files under `plugin agents dev .claude` (`git grep -o`). Dated records under `.agents/docs` hold 215 more `ocs`, which stay as written.
  - Facts from the docs (fetched 2026-11-28), on which the shape depends:
    - A plugin may declare `dependencies` (`https://code.claude.com/docs/en/plugins/dependencies.md`). Install pulls a missing dependency in.
    - Which of two enabled plugins' same-named `bin/` executables runs is not documented, and no variable locates plugin directories from Bash. A probe is handed off in `.agents/kein/handoff/261128-plugin-skills-and-bin-probes.md`.
  - The research session's opinion: a core `kein` plugin owns `bin/kein` and the shared commands (`team`, `ask`, `state-dir`). The others declare `dependencies: ["kein"]` and ship their subcommands under `libexec/`. Whether core can find another plugin's `libexec/` is unsettled.
- **Writing skill.**
  - Writing rules for documents outside a repository (design documents, specs) would go into a skill that the lead loads. Today `writer` is scoped to repository documents, and the owner found the lead better at writing outside it.
  - To keep one source, `agents/writer.md` could preload the same skill through the subagent `skills:` frontmatter field. Per `https://code.claude.com/docs/en/sub-agents.md`, that field injects the full skill content at startup. Whether it works for a plugin agent and a namespaced name is the other probe in the same handoff.
  - `ocs` lanes do not read Claude frontmatter, so they would need `render-agents` to inline the skill.
  - Inputs: `.agents/kein/research/261128-prose-and-skill-ideas.md` (humanizer and avoid-ai-writing lines) and `references/corpora/260926-github-agents/analysis/synthesis.md`.

Probe findings landed 2026-11-28 (`~/Documents/wiki/findings/`):
- `261128-plugin-agent-skills-preload.md`: a plugin subagent's `skills:` preloads a plugin skill, by namespaced or bare name. So the writer skill can be preloaded into `agents/writer.md`.
- `261128-plugin-bin-same-name-order.md`: with two `--plugin-dir` plugins shipping the same `bin/` name, the first flag's bin wins. So two plugins each shipping `bin/kein` is order-dependent, and a single core owner of `bin/kein` avoids it. Marketplace-installed order was not measured.

The owner ruled (2026-11-28) that the rename and core split happen together with adding the next plugin, not as a change on its own.

**Reopen when** a second plugin of the family (a domain plugin) is started, or the writer skill is taken up.

## The Critic prompt-length comparison has never been run, and how to score it — raised 2026-08-11

`.agents/docs/project/prompt-edit-rules/prompt-revision.md:90` records that the comparison of omc's 3,047-word `agents/critic.md` against kein's 1,115-word Critic was never run, so count-based dilution is unsupported in both directions. It is also the first benchmark shape `.agents/kein/requirements/260810-skill-measurement-program.md` specifies: one review lane, pinned input.

The owner's constraint on scoring, which matters more than the arms: the same prompt run twice points at different defects, so scoring which defect was found, or what severity it was given, measures the model rather than the prompt. Score the reported content itself. The owner saw this repeatedly running codex in parallel, and it is why the UNPRIMED instruction survived.

**Reopen when** a measurement of prompt length or rule count is planned, or a review-lane eval case is written.

## The premise-check ruling is on trial in this project's lead layer — raised 2026-11-28

`.agents/kein/prompts/lead.md` now asks the lead to check a premise the owner states before a ruling or a file rests on it, and to object only with evidence or a counter-case. It replaced a feedback memory that asked the lead to push back on the owner's prompt opinions. The owner wants less agreement bias, but earlier wordings that asked for pushback produced pointless objections. So it sits in this project only, as a trial, before any move to the user layer. The A2 record in `.agents/kein/research/261128-prose-and-skill-ideas.md` (open item 6) is the related verdict.

What to read for: in this project's lead transcripts after 2026-11-28, objections that cite no evidence or counter-case, or the owner calling one pointless, count against it. A premise that was taken unchecked into a file and later found false also counts against it. A check that changed what was written counts for it.

**Reopen when** the owner calls an objection pointless, a falsified premise is found in a file written after this date, or the owner asks to move it to the user layer or cut it.

## The spawn guard's flagging still misses dispatch forms that a shell runs — raised 2026-12-05

The adversarial gate of the allow-list change (task-005 of `tier-source-and-small-fixes`) found these commands that run `ocs ask`, `ocs team` or `ocs cleanroom` and that `_ocs_dispatches` never flags, so they never reach the allow-list and exit 0 for a worker. All of them predate that change; none is a way past the allow-list. The first four are forms an honest worker could write, the rest are adversarial.

- A heredoc fed to a shell: `bash <<'EOF'` with `ocs ask codex x` in the body. `_without_heredoc_bodies` drops the body that the shell runs.
- `echo ask codex | xargs ocs`: the subcommand comes from stdin, and the flag needs the next word to be a literal `team`, `ask` or `cleanroom`.
- Names compared case-sensitively on a case-insensitive volume: `OCS ask codex x`, `plugin/libexec/OCS-ASK codex`.
- Spelling of the subcommand or the script: `ocs $'ask' codex`, `ocs {ask,} codex`, `c=ask; ocs $c codex`, `plugin/libexec/ocs-as? codex`, `plugin/libexec/ocs-[a]sk codex`, and a backslash-newline inside the name.
- An unquoted backtick substitution, `` `ocs ask codex hi` `` and ``x=`ocs ask codex hi` ``: the lexer does not split on a backtick, so the word is `` `ocs ``. Treating a backtick as a word break closes it.
- A double-quoted substitution the span scan pairs wrongly, because it matches `"` over the raw text and ignores single quotes and escapes: `echo '"' "$(ocs ask codex x)"` and `echo "\"$(ocs ask codex x)"`.
- A mid-word `#` followed by an apostrophe later in the command: `echo a#;ocs team x # it's`. The comment-free reading hits the unterminated quote and falls back to `split()`, which finds nothing. Splitting the fallback on `;&|()<>` or one quote-aware pass that drops a comment only where a word starts would close it.
- A heredoc start the regex misreads, so the following line is dropped: `# <<EOF`, an escaped quote before `<<EOF`, `cat <<E"O"F`.
- `sh -c -- 'ocs ask codex'` (the `--` is read as the command string) and three nested `sh -c` levels, where the recursion stops at depth 2 and passes.
- Interpreters and encoded text: `python3 -c 'import os; os.system(...)'`, `printf '\157cs ask codex' | sh`. No text scan closes this class.

Fixes the lane suggested: compare with `casefold()`, flag `ocs` as the last word after `xargs` and any bare `ocs` whose next word is not literal, keep a heredoc body when its command is a shell or `source`, parse a heredoc terminator with quote removal, strip backslash-newline before tokenizing, skip `--` after `-c`, refuse once the recursion depth is exceeded, and match glob or brace tokens against the three names with `fnmatch`. The guard is a speed bump for a worker that is not trying to evade it and not a containment boundary, which the docstring should say plainly once any of this lands.

## fsd prints what the lead already has, and nobody has audited its callers — raised 2026-12-05

`state-output-economy` cut `ocs state execute`'s output to what the lead acts on, and `ralplan-output-economy` did the same for `ocs state ralplan` (see `closed-threads.md`). fsd (`plugin/skills/fsd/scripts/state.py`) has the same costs and was left alone: about ten path echoes, five `"; "` joins, and a 2.5 KB `--help`. It has its own `main`, its own joins and its own path prints.

fsd's stdout is read far more widely than execute's: `continue` prints the successor's path and `start` the minted one, and `check-fsd-state` and `check-fsd-hooks` parse both. Quieting fsd needs its own audit of every caller first, the way execute's and ralplan's were (a repository search for each reader, then each pin).

The share-or-copy question for the refusal formatter is settled: the formatter lives in `plugin/libexec/lib/refusal.py`, which execute and ralplan both load by path, so fsd loads the same module rather than importing another state script or copying it.

**Reopen when** an owner or a measured transcript names fsd output cost, or the next time its script's `main` is edited.

## best-practices 개정판 대조에서 나온 후속 작업 — 2026-12-01 제기

2026-10월 말에 전면 재작성된 Claude Code best-practices를 하네스와 대조했다. 결과는 `.agents/docs/research/261201-best-practices-update.md`에 있다. 항목 1은 닫혀 `closed-threads.md`로 옮겼다. 번호는 그 문서의 항목 번호다. fsd Stop 훅 건(항목 6)도 닫혀 `.agents/docs/skills/fsd/closed.md`로 옮겼다.

- 근거가 확정돼 결정만 남은 것:
  - 3: 이 리포에 `.claude/settings.json`이 없다. 렌더 결과에 대한 deny, 렌더 자동화 훅, main 커밋 거절이 후보다.
- 프로브나 측정이 먼저인 것:
  - 5: 가드 훅에 `onFailure: "block"`을 붙일지, 그리고 strict validate가 받아주는지.
  - 8: eval의 `--max-budget-usd` 백스톱.
- 지켜볼 것: 2. `--bare`가 `-p`의 기본값이 되면 eval arm이 OAuth와 플러그인 훅을 잃는다.
- 판정이 필요한 것: 9. 역할 라이브러리를 서브에이전트의 네 가지 이득(병렬, 출력 격리, 안 본 리뷰어, 도구 제한)으로 다시 보는 일. `/kein:deliberate`의 몫이다.

**Reopen when** 위 항목 중 하나를 집는다. 집은 항목은 그 결과와 함께 `closed-threads.md`로 옮기고, 여기에는 남은 번호만 둔다.

## toss's blank-tab cleanup is unmeasured beside a setup hook — raised 2026-12-08

`plugin/skills/toss/scripts/toss.sh` closes a tab in the new worktree only when it is not the agent's own, carries no `agentIdentity`, and is titled `Terminal <n>` or the worktree's basename. The basename case was added after a live toss showed Orca titling the blank tab that way, and the 2026-12-08 toss of `ralplan-output-economy` confirmed it: only the agent's tab was left. In a repository with an Orca setup hook (an install), the setup tab's title was never measured: if Orca titles it with the worktree's name too, toss closes a running install.

**Reopen when** the next live toss leaves a blank tab open, or before tossing into a repository that has a setup hook: read `orca terminal list --worktree path:<wt> --json` right after `orca worktree create` there and check the setup tab's title.
