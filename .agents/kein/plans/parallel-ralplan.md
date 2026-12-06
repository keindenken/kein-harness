# Several ralplan runs from one lead: the paralplan skill, its board, batched owner questions, and the toss gate

Status: Approved — the lead (Claude Opus 5.5), over architect@claude and critic@claude REVISE at round 1, 2026-12-06

## Outcome

Requirements: `.agents/kein/requirements/261205-lane-reports.md`, R5.1 to R5.4 (R5.5 shipped with `.agents/kein/plans/lane-reports.md`). Owner rulings D1 to D5 there bind this plan; D1 (no supervising sub-lead, the lead stays the one judge of every run) and D4 (results merged into `dev` as they arrive) shape every decision below.

- The owner types `/kein:paralplan <requirements path | topic> ...` in the checkout they talk in. The lead opens one board for that checkout, starts one ralplan run per document through the ralplan skill unchanged, and keeps all of them in flight.
- One command family, `ocs state paralplan`, owns the board. The board holds only what no ralplan state holds: which plans belong to the board, owner questions and their answers, the Planner handle per run, and each toss and merge. Everything a ralplan state already says (lifecycle, phase, round, filed lanes, approval) is read from that state each time the board is shown, never copied.
- Owner questions from every run are recorded on the board as they arise, put to the owner together when the lead would otherwise wait, and each answer is routed back to its run's Planner and marked delivered, so a compaction or a new session does not lose or repeat one.
- `ocs state paralplan toss <slug>` tosses an approved plan with `toss.sh --execute` only when its latest ralplan run is a completed receipt over the current text, the plan is committed, and its task scopes meet no path of a plan still executing, whether tossed by this paralplan or executing in another worktree of the repository. An overlap, an unreadable scope or an unreadable execute ledger stops the toss and goes to the owner; the owner's ruling is recorded with that one toss.
- `ocs state ralplan approved` no longer refuses every plan because one unrelated `state.json` under the run root cannot be parsed.

Non-goals: a sub-lead per run (D1); removing the merge bottleneck (D4) or automating merges; changing `ralplan/SKILL.md`, the verdict rules or lane filing; scope comparison against uncommitted work in the lead's own checkout; filing for execute's `reconfirm` and final-audit lanes (carried from `lane-reports.md`); `/kein:cancel` learning about the board.

## Evidence

Verified at `88ac9f5` on `dev`.

- **Where ralplan stands today.** `plugin/skills/ralplan/SKILL.md` is 9,915 bytes and embeds `ocs state ralplan --help` (1,627 bytes) at load; `plugin/skills/plan/SKILL.md` is 3,657 bytes and is loaded by ralplan's step 3. ralplan's Overview says it "grants no execution authority, and the only skill it runs is `/plan`", and its Evidence section says "Ask the user immediately only when an answer is necessary for the next approval". Conditional detail already lives in references read on a flag (`references/lanes.md`, "Read this only when the invocation names a vendor ...").
- **The draft precedes the run state.** ralplan step 3 runs `/plan` first and checkpoints "only once it has" a valid Draft; `start` calls `_commit`, which runs `validate_plan` on the plan path (`plugin/skills/ralplan/scripts/state.py`, `_commit`). A Planner's blocking question on the first draft therefore arises before any ralplan state exists, inside `/plan`, whose own Evidence and Decisions section says "Ask the user immediately only when an answer materially changes the plan" (`plugin/skills/plan/SKILL.md`).
- **ralplan state has no slot for a board pointer.** `NONTERMINAL_FIELDS`, `NONTERMINAL_OPTIONAL`, `COMPLETED_OPTIONAL` and `ABORTED_OPTIONAL` admit no such key, and `validate_state` refuses unknown keys. `start` stores `plan.path` as `os.path.abspath(plan)`; every receipt since `lane-reports.md` T5 keeps `plan.path` (completed: with both hashes; aborted: `path` and `review_sha256`).
- **The approval query.** `approved(plan_path, run_root)` in `plugin/skills/ralplan/scripts/state.py` scans `<run root>/*/state.json`, matches `plan.path` by `os.path.realpath`, refuses on any nonterminal match, and otherwise lets the latest terminal receipt decide. It returns `None` both when the latest receipt approved the current text and when no run names the plan. For any `state.json` that raises `OSError` or `ValueError` on read, or parses to a non-object, it returns a refusal before looking at whether that state names the plan: this is the carried finding. `json.dump` in `_commit` uses the default `ensure_ascii=True`, so a non-ASCII plan path is stored as `\uXXXX` escapes. `_commit` writes through a temporary file and `os.replace`, so a torn write by the state machine itself is not the cause of an unparsable state; a hand edit or disk damage is.
- **Its pins.** `dev/libexec/check-ralplan-state`, section "approved plans" (from about line 930): "a state that is not JSON" (`printf 'not json'`) and "a state that is a JSON list" (`[]`) each expect exit 1 naming the state; "a state that cannot be read" (`chmod 000`) expects exit 1; `ap_expect` fails an approved plan that printed anything on stderr (about line 959). Help rows for `approved` are pinned at about lines 240 and 273. `plugin/skills/toss/SKILL.md` and the toss section of `docs/en/reference/skills.md` (and `docs/ko/`) say "a run root or a run state that cannot be read is refused too".
- **toss.** `plugin/skills/toss/SKILL.md` carries `disable-model-invocation: true`, so the model cannot start `/kein:toss`; the work is all in `plugin/skills/toss/scripts/toss.sh`, which runs `approved` for `--execute` before `orca_require`, creates the worktree with `--base-branch` set to this checkout's branch, copies the document ("The new worktree starts from this branch's last commit, so a document that is uncommitted here is missing from it"), writes `report-to: $ORCA_TERMINAL_HANDLE` on the copy, launches, and prints `mode`, `model`, `worktree`, `handle`, `prompt`, `document`, `report-to`. Exit 2 is bad input or an unapproved plan; exit 1 is Orca missing or down, or a later step failing (the message names a worktree left behind). `orca_state` in `plugin/libexec/lib/orca-preflight.sh` calls `orca status --json`, so an `orca` stub on `PATH` can drive the whole script; `check-ralplan-state` section 3 already does so for the refusal paths.
- **How a tossed run reports back.** `plugin/skills/execute/SKILL.md` Finalization step 3: with a `report-to:` line, the run sends its report once by `orca orchestration send --to <handle>` on completion, "and do the same when the run stops on a question". Findings `260925-orca-messaging-between-peer-claude-sessions` (mail nudged in only when the receiving pane is bound to a Run and idle) and `261121-orca-pane-hibernation-ends-the-claude-process` (mail is kept while a pane sleeps and nudged in on wake).
- **Scopes.** Execute's ledger task carries `scope`, a list of literal paths or directories (`plugin/skills/execute/references/task-ledger-template.md`). `_scope_entry_problem` refuses glob characters and prose; `_scopes_collide` treats a directory as everything under it and `.` as the whole tree (`plugin/skills/execute/scripts/state.py`, about lines 383-421). A plan's tasks are prose: of 37 plans under `.agents/kein/plans/`, 11 carry labelled scope lines, written either as `- **scope:** \`a\`, \`b\`` (`lane-reports.md`) or `Scope: \`a\`, \`b\`.` (`fsd-stage-flags.md`). No parser for them exists. An execute run's live ledger sits at `<worktree>/.agents/kein/runs/execute/*/state.json`; once the run closes, the completed receipt has no `tasks` key and its `accepted_tasks` carry only `id`, `title`, `completion_condition` and `carried_findings` (`COMPLETED_FIELDS` and `ACCEPTED_TASK_FIELDS` in `plugin/skills/execute/scripts/state.py`), so no scope survives completion in state (`plugin/libexec/ocs-state-dir` resolves `.agents/kein` under the git top level), and `.gitignore` excludes `.agents/kein/runs/` while `plans/` is tracked here; a project that installs kein may ignore `.agents/` wholesale, and `git status --porcelain` prints nothing for an ignored path. `git worktree list --porcelain` lists every worktree of the repository with its branch, without Orca.
- **Cross-skill imports by path.** `plugin/skills/fsd/scripts/state.py` imports ralplan's `validate_plan_text`, `parse_plan_text` and lifecycle constants; ralplan's `state.py` loads `plugin/libexec/lib/flow.py` and `lane_reports.py` with `importlib.util.spec_from_file_location`. Importing ralplan's script has no side effect beyond loading those two modules (`main()` is guarded).
- **`ocs state <workflow>`** runs `plugin/skills/<workflow>/scripts/state.py` (`plugin/libexec/ocs-state`), so a new skill with that script gets its command family with no change to `ocs`. `docs/en/reference/cli.md` (about line 144) lists the workflows that have one: `execute`, `ralplan`, `fsd`.
- **Flow auto-join.** `resolve_flow` in `plugin/libexec/lib/flow.py` joins a ralplan `start` to the one nonterminal fsd run of the same worktree unless `--no-flow` is passed.
- **Guards a new skill meets.** `plugin/hooks/spawn-guard.py` keeps `NON_DISPATCHING_SKILLS` and `DISPATCHING_SKILLS`, and `dev/libexec/check-spawn-guard` (about line 246) fails when a kein skill is in neither. `plugin/hooks/lane-guard.py` refuses reviewer subagents paths with a `lane-reports` segment or `runs/ask`; `runs/paralplan/` is neither.
- **Cancel.** `plugin/skills/cancel/SKILL.md` ends every live fsd, ralplan and execute run of the worktree, reading `runs/{fsd,ralplan,execute}/*/state.json`; it does not read any other workflow.
- **Planner continuity.** The Agent tool continues a finished agent by ID or name with SendMessage within the session that started it; `260808-subagent-capabilities-without-agent-teams` records the peer roster as a start-time snapshot. Nothing carries an agent across a new lead session. A codex Planner is resumed by run directory (`ocs team codex --resume <run-dir>`, `plugin/skills/ralplan/references/lanes.md`), which does survive it.
- **Measured lane sizes** (requirements, Context table): architect median 11,176 characters, critic 10,290, planner 6,690; before filed reports one ralplan round put about 21 K characters into the lead.
- **argparse and `--help`.** A subparser given `toss x --owner-rulings go --help` exits 0, because the help action runs before unrecognised arguments are reported; without `--help` the same line exits 2. A `--help` run proves only that the subcommand exists.
- **Checks in CI.** `.github/workflows/ci.yml` lists each `check-*` in its matrix; the latest commit (`88ac9f5`) validates manifests with `claude plugin validate plugin`, without `--strict`.

## Principles

1. The lead stays the one judge of every run (D1). paralplan adds a ledger and a gate, never a decision-maker.
2. One fact, one home. The board stores what nothing else stores; anything a ralplan state says is derived from it at read time.
3. Every state change on the board is a command, so a compaction or a new session resumes from the file, not from the transcript.
4. The harness detects an overlap and the owner rules on it, each time (R5.4).
5. Reuse each existing gate unchanged: ralplan's skill and approval query, toss's script, execute's scope semantics.

## Decision drivers

1. The lead's context per run, which bounds how many runs one lead can hold.
2. Resumability after compaction and after the lead's session ends, with several runs and their questions in flight.
3. Not letting a second, executing plan write over a first that has not merged.

## Decisions

**D1 — A separate skill, `/kein:paralplan`, not a flag on ralplan.** Options considered:

- (a) A `--paralplan` flag on ralplan with its text in a reference read only under that flag, the `lanes.md` pattern. It keeps ralplan's per-run load nearly unchanged, so the cost argument alone does not decide it. It fails on three other counts. ralplan states that it grants no execution authority and runs only `/plan`, and paralplan tosses and records merges. One ralplan invocation names one run, and paralplan drives several and outlives each. The paralplan launches write-capable sessions in new worktrees, which today only the owner can start (`toss` and `fsd` are `disable-model-invocation: true`), while ralplan is model-invocable, and a flag cannot change that.
- (b) A separate user-only skill that chains ralplan and toss and owns its own state machine. The precedent is fsd, a separate skill that chains `interview`, `ralplan` and `execute` and overrides named lines of them. `ocs state paralplan` comes for free from `plugin/libexec/ocs-state`.

Chosen: (b). The name `paralplan` is the owner's ruling (2026-12-06): several ralplan runs in parallel. Whatever the name, it must not collide with a Claude Code feature, which is why `batch` and `fleet` were rejected (`/batch`, FleetView).

Invocation, `disable-model-invocation: true`:

```text
/kein:paralplan [<requirements path | "topic"> ...] [--reviewer claude|codex[,...]] [--planner codex|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']
```

- Each positional argument that names an existing file is a requirements document. Any other positional argument is a topic: the lead writes it to `$(ocs state-dir requirements)/YYMMDD-<slug>.md` first, as `toss --fsd` does with an idea, so every run has an `--input` that `reconcile` can re-hash.
- The ralplan flags apply to every run started by this invocation. `--execute '<flags>'` is stored on the board and passed to every toss as toss's `--flags`.
- With no positional argument, the skill resumes the live board of this checkout. With arguments while a board is live, it adds the documents to that board.

**D2 — Each run starts through the ralplan skill, unchanged.** For each slot, the lead invokes `/kein:ralplan <requirements path> <flags>`. ralplan then runs `/plan` and every round as it does for a single run. Rejected: a paralplan-owned condensed copy of ralplan's procedure. That would be a second text to keep true, and drift between the two is a correctness risk, not a cost. The paralplan overrides exactly four things, which `paralplan/SKILL.md` names the way `fsd/SKILL.md` names the lines of each stage it outranks:

- the plan path is the one `paralplan add` printed;
- `start` gets `--input <requirements path>` and `--no-flow`, so a run cannot auto-join an fsd run (`resolve_flow`);
- ralplan's "Ask the user immediately only when an answer is necessary for the next approval" becomes "record it with `paralplan ask` and put it to the owner at the next batch" (D5);
- `/plan`'s "Ask the user immediately only when an answer materially changes the plan" becomes the same, because the first draft, where a Planner's blocking question most often arises, is written inside `/plan` before any ralplan state exists.

The ralplan skill text is loaded once per run start, at about 15 K characters with `/plan` (D8).

**D3 — The board.** It lives at `<ocs state-dir runs/paralplan>/<YYMMDD-HHMMSS>-<slug>/state.json`, minted like every other run. There is at most one nonterminal board per checkout: `start` refuses while one exists for this checkout and names it, and every other command, given no board path, resolves that one board. That is what makes the pathless form safe here. It also refuses while a nonterminal fsd run belongs to this checkout, because fsd owns its worktree and asks nothing.

Shape, every key required unless marked:

```json
{
  "schema_version": 1,
  "workflow": "paralplan",
  "run_id": "261206-101500-sprint",
  "lifecycle": "active",
  "worktree": "/abs/checkout",
  "execute_flags": null,
  "slots": [{
    "slug": "boundary",
    "plan": "/abs/checkout/.agents/kein/plans/boundary.md",
    "input": {"reference": "/abs/checkout/.agents/kein/requirements/261206-boundary.md", "summary": null},
    "planner": null,
    "toss": null,
    "merged": null,
    "dropped": null
  }],
  "questions": []
}
```

- `lifecycle`: `active`, then `closed` with `closed_at`.
- `planner`: null or `{"kind": "agent" | "codex" | "lead", "handle": <agent id or name | run dir | null>}`.
- `toss`: null or `{"worktree", "branch", "base_commit", "handle", "review_sha256", "scopes", "owner_ruling", "tossed_at"}`. `scopes` is a list of literal entries and `owner_ruling` is null or the owner's words.
- `merged`: null or `{"commit", "at"}`.
- `dropped`: null or `{"reason", "at"}`.
- A question is `{"id": "Q<n>", "slug", "text", "asked_at", "answer", "answered_at", "delivered_at"}`. The last three are null until set.

What the board does not hold is the point. A slot is joined to its ralplan runs by `plan` alone, the same `realpath` match `approved` uses (D9's `plan_runs`). A ralplan state's lifecycle, phase, round, filed lanes and approval are read from the state each time. So `/kein:cancel` aborting the runs, a run restarted on the same plan, or a hand checkpoint all show on the next `status` with nothing to resynchronise. Rejected: a `paralplan` pointer inside the ralplan state, the `flow` pattern. It would change ralplan's schema and validators, a pointer can only be written at `start`, and the first draft precedes `start`, so the slot has to exist before the pointer anyway.

Commands. `[board]` is optional and resolves as above. Every write goes through `_commit`-style validation, a temporary file and `os.replace`, and prints at most one line:

```text
ocs state paralplan start --slug <slug> [--execute-flags '<flags>']            # prints the board path
ocs state paralplan add [board] <slug> --plan <path> (--input <req.md> | --summary <text>)
ocs state paralplan planner [board] <slug> (--agent <id or name> | --codex <run dir> | --lead)
ocs state paralplan ask [board] <slug> --text <question>                       # prints Q<n>
ocs state paralplan answer [board] <Q<n>> --text <the owner's answer>
ocs state paralplan deliver [board] <slug>                                     # marks that slot's answered questions delivered
ocs state paralplan questions [board]                                          # open, then answered-undelivered, grouped by slug
ocs state paralplan status [board]                                             # one line per slot, then unattached runs, then what waits on the owner
ocs state paralplan toss [board] <slug> [--owner-ruling <text>] [--model <model>[:<effort>]]
ocs state paralplan merged [board] <slug> [--commit <sha>]
ocs state paralplan drop [board] <slug> --reason <text>
ocs state paralplan close [board]
```

`status` prints one line per slot: `<slug> <stage> <detail> run=<ralplan state path relative to the checkout | none>`. The stage is the first of these that holds:

- `dropped`, `merged`;
- `question` when an unanswered question names the slot, and `answered` when an answer is not yet delivered, whether or not the slot is tossed; a tossed slot's detail then carries `tossed handle=<handle>`, so the delivery route is in the line;
- `tossed`;
- otherwise the slot's ralplan state: `drafting` with no run, then `reviewing r<N> filed <k>/<m>` (from `lane-reports/round-<N>/` through `lane_reports.current_reports`), `revising r<N>`, `approved` (latest receipt completed and `approved` returns none), `stale-approval`, `aborted`, `blocked`, `unreadable <reason>`.

After the slots come `unattached: <run id> <plan>` lines, one per live ralplan run under the run root whose `working_directory` resolves to this checkout and whose plan matches no slot, then one line `owner: Q3 Q5 | toss: boundary` naming what waits on the owner, and last one line `lead: Q4 (boundary, tossed)` naming every answered question not yet delivered, which is what waits on the lead. This output is what the lead reads after compaction. `paralplan/SKILL.md`'s "At entry" embeds it, so a re-typed `/kein:paralplan` resumes with it in view.

`close` refuses while any slot is neither merged nor dropped. `drop` takes any slot not merged, including a tossed one, which then stops counting as executing.

**D4 — Questions and their way back (R5.3).**

1. A question arises from a Planner's report (Blocking Open Questions), from the lead's own reading of a round, or from a tossed run's mail. The lead records it with `paralplan ask <slug> --text`, and the slot's stage becomes `question`. The lead does not advance that slot's ralplan run (no `open`, no Planner dispatch) while its question is open. Other slots go on.
2. When every slot the lead could advance is waiting, on lanes, a Planner or the owner, the lead runs `paralplan questions` and puts every open question to the owner in one message, numbered by `Q<n>` and grouped by plan. Plans ready to toss (D6) and overlap rulings go in the same message, because an approved plan is tossed only after the owner confirms it (D6).
3. Each answer is recorded verbatim with `paralplan answer Q<n> --text`. An unanswered question stays open and is asked again at the next batch.
4. Delivery, by the slot's `planner` record:
   - `agent`: SendMessage to the recorded id or name with the slot's answered questions and the instruction to record each as an owner ruling in the plan and revise. If SendMessage cannot reach it, which is the case after the lead's session ended, the lead dispatches a fresh `kein:planner` with the plan path, the requirements path, the answers and the same instruction, then records the new handle with `paralplan planner`.
   - `codex`: `ocs team codex --resume <run dir> --task-file <brief>`, which survives sessions.
   - `lead`: the lead edits the plan itself.
   - A tossed slot: `orca orchestration send --to <toss.handle>` with the answer.

   Then the lead runs `paralplan deliver <slug>`. `deliver` is what makes delivery idempotent across a compaction: `status` shows `answered` until it has run.
5. The answer's durable home is the plan, where the Planner writes it as an owner ruling, so the next official round's blind lanes review it. The board is transient (`runs/`).

The handle a name cannot carry across sessions is replaced, not repaired: the board says which kind of Planner a slot has, and the fallback for `agent` is fixed above.

**D5 — The batch point replaces "ask immediately".** The lead asks the owner when it would otherwise wait, and not before. With one slot, this is ralplan's rule unchanged. With several, it costs the asking slot only the time until the others also wait, which is bounded by one lane round. The owner then sees one message per batch instead of one per run.

**D6 — The toss gate (R5.4).** An approved plan is tossed after the owner confirms it, batched with the owner questions (D4 step 2); this is the owner's ruling (2026-12-06). The reasons it was proposed:

- Toss launches a write-capable session in a new worktree, which today only the owner can start.
- An overlap ruling already needs the owner, so a toss confirmation adds no extra message.

Automatic tossing would save one owner round-trip per plan, at the cost of a launch the owner did not see. The lead runs `paralplan toss` only for a slot the owner confirmed in the conversation; the command is the same either way, so the ruling lives in `paralplan/SKILL.md` alone.

`paralplan toss <slug>` runs these steps in order and stops at the first refusal. It writes the board only after toss succeeds.

1. The slot is not dropped, merged or tossed. `ORCA_TERMINAL_HANDLE` is set, since without `report-to` nothing comes back and the merge step never learns the run ended (exit 2).
2. Approval. Among `plan_runs(plan)` (D9) there is at least one run, none is nonterminal, the latest terminal receipt is `completed`, and its `plan.review_sha256` equals the plan's current review hash. This is `approved`'s rule plus "a run exists", because `approved` passes a plan no run names and R5.4 requires a completed run (exit 2, naming the run or "no ralplan run names this plan").
3. The plan is committed, or ignored. `git ls-files --error-unmatch -- <plan>` succeeding means tracked, and then `git status --porcelain -- <plan>` must print nothing; a tracked plan with changes, or an untracked plan that `git check-ignore -q` does not report ignored, exits 2 with "commit the approved plan first". toss.sh starts the worktree from the branch's last commit, so a committed plan is what makes the worktree and a later merge carry the same approved text, and the base commit recorded below covers it. An ignored plan is accepted: in a project that ignores `.agents/`, refusing it would refuse every toss, and toss.sh copies the document into the worktree, while the board's `review_sha256` records which text was tossed. Such a plan is never part of a merge, so it cannot conflict there.
4. Scopes. Every task scope line of the plan is parsed (D7). If a scope line yields no entry, or the plan has no scope line, the gate stops with exit 3 and names the task, unless `--owner-ruling` is given.
5. Overlap. The scopes are compared, with execute's `_scopes_collide`, against the footprint of everything executing. Two kinds count:
   - An executing slot: `toss` set, `merged` and `dropped` null.
   - An outside worktree: a worktree in `git worktree list --porcelain`, other than this checkout and any slot's `toss.worktree`, that holds a nonterminal execute run, or a completed execute receipt while its branch has commits not reachable from this checkout's `HEAD`. This covers a plan the owner tossed with `/kein:toss` directly and an fsd run that reached its execute stage. An fsd run still interviewing or planning in another worktree holds no execute run and is not executing.

   A footprint is the union of:
   - for a slot, its `toss.scopes`;
   - the `scope` of every task in every live execute `state.json` under `<worktree>/.agents/kein/runs/execute/`;
   - `git diff --name-only <base>...<branch>`, where `<base>` is the slot's `base_commit` or, for an outside worktree, `git merge-base HEAD <branch>`;
   - the paths `git -C <worktree> status --porcelain` reports.

   The branch diff is what survives completion: a closed execute receipt keeps no scope, so a task the run appended, once committed, is still compared through the files it changed while the slot waits for its merge. It also narrows the out-of-scope-write residual to writes not yet committed or reported by `git status`.

   An execute state under such a worktree that cannot be read, or a branch or worktree git cannot answer for, stops the gate with exit 3 naming it, as an unreadable scope does, because nothing shows it does not hold an overlapping scope (the rule D9 applies to ralplan states).

   Any collision stops the gate with exit 3, printing one line per collision, `<slug> <task> <entry> meets <other slug or worktree path> <entry>`, unless `--owner-ruling` is given. The ruling is the owner's words for this toss and is stored on it. It does not carry to another toss.

   Rejected: comparing only this board's tosses. R5.4 says "plans still executing", and a toss the owner makes by hand while a paralplan board is live would then surface only as a merge conflict, or not at all when the overlap merges cleanly. The repository's worktree list is cheap and needs no Orca, unlike the Orca worktree list rejected below.
6. Toss. Run `plugin/skills/toss/scripts/toss.sh <plan> --execute --name <slug> [--flags <execute_flags>] [--model ...]` and pass its stderr through. A non-zero exit leaves the board unchanged and returns toss's exit code. toss's own message names a worktree it left behind.
7. Record. Take `worktree` and `handle` from toss's stdout, `branch` from `git -C <worktree> branch --show-current`, `base_commit` from this checkout's `HEAD` before the toss, `review_sha256` and `scopes` from the plan, `tossed_at` now. Print one line: `<slug> tossed worktree=<path> handle=<handle>`.

"Still executing" is read from the board. Rejected sources:

- toss's report-to mail: it arrives as conversation text, is lost on compaction, says the run ended rather than that it merged, and is absent outside Orca.
- Orca's worktree list: a worktree outlives its merge until someone removes it, it carries no scopes, and Orca must be up to answer. `git worktree list` is used instead for worktrees outside the board, with the execute state and branch ancestry deciding whether each is executing.

A slot leaves "executing" through `merged` or `drop`. An outside worktree leaves it when its execute run is terminal and its branch is reachable from `HEAD`.

`paralplan merged <slug> [--commit <sha>]` checks that the slot's `branch` exists, its tip differs from `base_commit` (the run committed something), and the tip is an ancestor of this checkout's `HEAD` (`git merge-base --is-ancestor`). For a squash merge, `--commit` names the commit that carries it. That commit must be on `HEAD`'s history and must not be the slot's `base_commit` or an ancestor of it (`git merge-base --is-ancestor <commit> <base_commit>` must fail), so a stale or mistyped SHA from before the toss cannot take an executing slot out of the overlap set. Commit dates are not compared, since they can be set freely. It records `{commit, at}`.

The merge itself stays the lead's, as D4 of the requirements says. When the mail reports a completed run, the lead merges the branch into this checkout's branch. If the merge conflicts, it stops and puts the conflict to the owner. Then it runs `paralplan merged`. `paralplan/SKILL.md` states that order and nothing more about merging.

**D7 — Reading a plan's scopes.** A scope line is a line whose text, after an optional list marker (`-`, `*`) and optional `**` emphasis, starts with `scope` (any case) followed by `:`, with the colon inside or outside the emphasis. Its entries are the backtick spans on that line. Each entry must pass execute's `_scope_entry_problem`. An entry that fails it makes the line unreadable, never silently dropped. The task named in messages is the nearest preceding `###` heading. Rejected: requiring a machine block (a fenced `json` task list) in plans. Every existing plan would fail it, and the Planner role's artifact contract asks for paths in prose. Instead, the paralplan's planning brief (`paralplan/SKILL.md`, passed through ralplan to `/plan`) asks for `- **scope:**` lines with backticked literal paths, which this repository's recent plans already use. A plan that does not follow it reaches the owner through step 4 rather than tossing unchecked.

**D8 — Lead context and how many runs.** Every number here is an estimate from the sizes in Evidence. None is measured on a paralplan run.

| Per run | Characters into the lead |
| --- | --- |
| ralplan and `/plan` skill text at start | about 15 K |
| Planner's draft report | about 7 K (planner median) |
| Per round: two packages written, two summary lines, state output | about 7 K |
| Per blocking round: one opened report, a correction brief, the Planner's revision report | about 18 K |
| Toss line, the run's mail, merge output | about 5 K |

At 2.5 rounds with 1.5 of them blocking, that is about 70 K characters per run, roughly 18 K tokens at an assumed 4 characters per token. Before filed reports the same run cost about 52 K characters of lane reports read, plus their findings retyped. The design expects one lead to hold 3 to 4 runs in flight between compactions, also an estimate. It sets no hard limit, because the board and each run's `reconcile` make a compaction a resume rather than a loss. The binding limit is the merge (D4) and the owner's attention per batch, not the lead's window. `paralplan/SKILL.md` says to start more than 4 only when the owner asks. The first live paralplan runs are the measurement. Open Questions asks whether to record it.

**D9 — `approved` and an unreadable state (the carried finding).** The scan in `approved` moves into one function, `plan_runs(plan_path, run_root)`. It returns the matching payloads, a refusal or none, and notices. Both `approved` and paralplan use it. For each `<run root>/<entry>/state.json`:

- Missing, or `entry` not a directory: skipped, as today.
- The bytes cannot be read (`OSError`, such as permission denied): refused, as today. Nothing can show that this state does not name the plan, so it might. The message names the state and says the plan cannot be ruled approved.
- The bytes are read but do not parse as a JSON object: the state might name the plan exactly when its bytes contain the plan's file name, as `basename(abspath(plan))` or `basename(realpath(plan))`, either raw in UTF-8 or as `json.dumps` would escape it with `ensure_ascii=True`.
  - If it contains one of them, the result is refused, with one line naming the state and saying it cannot be parsed and may name this plan.
  - Otherwise the state is skipped. A notice is printed on stderr, `<state> cannot be parsed and does not mention <file name>; skipped`, and the result does not change.
- A parsed object that names the plan and fails `validate_state`: refused, as today. One that does not name the plan: skipped, as today.

The run root itself cannot be listed: refused, as today. So an unrelated corrupt state no longer blocks every toss, and a corrupt state that may be this plan's still does. Matching on the file name refuses a corrupt state of another plan with the same file name. That is the safe direction, and the message says which state to repair. The exit-0-with-notice case is new, and toss.sh passes its stderr through unchanged.

## Tasks

Order: T1, then T2, then T3, then T4. T2 and T3 build on T1's `plan_runs`. T3 extends the script and check T2 creates. T4 writes the skill and docs over the finished commands.

### T1 — `approved` no longer refused by an unreadable state that does not name the plan

- **id:** `T1`
- **title:** `approved` no longer refused by an unreadable state that does not name the plan
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `plugin/skills/ralplan/references/state-schema.md`, `plugin/skills/toss/SKILL.md`, `dev/libexec/check-ralplan-state`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`

Completion condition:

- `plan_runs` exists as D9 states, and `approved` is built on it with D9's per-state rules.
- `ralplan --help` and the `approved` help rows are unchanged.
- `toss/SKILL.md` ("a run root or a run state that cannot be read is refused too") and the toss section of `skills.md` (en: "a run root or state it cannot read is refused too"; ko: "읽을 수 없는 run root나 상태도 거부합니다") replace that clause with D9's three cases: unreadable bytes refused, an unparsable state refused only when it holds the plan's file name and otherwise skipped with a notice, an invalid state refused only when it names the plan.
- `state-schema.md`, whose `approved` line says nothing about unreadable states today, gains one sentence after the command block stating the same three cases.

Verification path: `dev/kein-dev check-ralplan-state` exits 0. Pins that move in its "approved plans" section:

- "a state that is not JSON" (`not json`, no plan name): now exit 0, stderr holds `skipped` and the state path.
- "a state that is a JSON list" (`[]`): now exit 0 with the same notice.
- `ap_expect`'s "an approved plan printed on stderr" rule allows exactly that notice line for these two cases and still fails any other stderr on exit 0.

New cases, each of which must fail against `88ac9f5`'s `approved` or prove the unchanged half:

1. A corrupt state whose bytes hold the plan's file name (`{"plan": {"path": "<abs plan>"` truncated) gives exit 1, naming the state and "may name this plan".
2. A plan whose file name is non-ASCII (a Korean name), with a corrupt state holding that name only in its `\uXXXX` form, gives exit 1.
3. A corrupt state that holds another plan's name, beside an approved receipt for this plan, gives exit 0 with the notice.
4. The same corrupt state beside a live run on this plan gives exit 1 naming the live run, so the skip does not hide a real refusal.
5. The existing `chmod 000` state still gives exit 1 (unchanged half).
6. `toss.sh --execute` over an approved plan with an unrelated corrupt state under the run root reaches the orca stub (exit 1 with the Orca advice), and its stderr carries the notice.
7. Bad case: a JSON-object state on another plan that fails validation stays skipped, exit 0, no notice.

Doc check, both directions:

- `grep -n "state that cannot be read is refused" plugin/skills/toss/SKILL.md`, `grep -n "state it cannot read is refused" docs/en/reference/skills.md` and `grep -n "읽을 수 없는 run root나 상태도 거부" docs/ko/reference/skills.md` each print nothing; each prints a line against `88ac9f5`, which is the RED.
- `grep -n "file name"` prints at least one line in `plugin/skills/toss/SKILL.md`, `docs/en/reference/skills.md` and `plugin/skills/ralplan/references/state-schema.md`, and `grep -n "파일 이름" docs/ko/reference/skills.md` prints at least one line, so the new D9 wording is present and not merely the old one absent.

Rationale: the carried finding, and the scan T2 and T3 reuse.

### T2 — The paralplan board: slots, Planner handles, questions, status

- **id:** `T2`
- **title:** the paralplan board: slots, Planner handles, questions, status
- **scope:** `plugin/skills/paralplan/scripts/state.py`, `plugin/skills/paralplan/references/state-schema.md`, `dev/libexec/check-paralplan-state`, `.github/workflows/ci.yml`

Completion condition:

- `ocs state paralplan` implements `start`, `add`, `planner`, `ask`, `answer`, `deliver`, `questions`, `status`, `drop` and `close` with the shape, refusals and output of D3 and D4.
- `validate_state` refuses any other key, a duplicate slug, a question naming an unknown slug, an answer or delivery out of order (`delivered_at` without `answer`), and any write to a `closed` board.
- `status` derives every ralplan field through ralplan's `plan_runs`, `approved` and `lane_reports.current_reports`, imported by path, and stores none of them.
- `check-paralplan-state` is in the CI matrix.

Verification path: `dev/kein-dev check-paralplan-state` exits 0 on a scratch `KEIN_STATE_ROOT` with a scratch git repository, driving real ralplan runs through `ocs state ralplan`. It must show:

1. `start` twice for one checkout: the second is refused, naming the first. `start` beside a nonterminal fsd run of the checkout is refused. A board of another checkout under the same root does not block, and the pathless form does not resolve it.
2. A slot with no ralplan run shows `drafting run=none`. After `ralplan start`, `open` and one `file-report`, it shows `reviewing r1 filed 1/2` with the board file byte-identical before and after `status`, which proves nothing ralplan-side was written to it. After `abort` it shows `aborted`. After a fresh run on the same plan is approved and closed, it shows `approved`. After the plan body changes, it shows `stale-approval`.
3. A live ralplan run on an unlisted plan in this checkout prints an `unattached:` line, and one in another checkout does not.
4. `ask` prints `Q1`, and the slot shows `question` and stays so until `answer`. After `answer` it shows `answered`. After `deliver` it returns to its ralplan stage. A second `deliver` with nothing answered is refused. `answer` on an unknown `Q<n>` is refused. `questions` lists open ones before answered-undelivered ones, grouped by slug.
5. `planner --agent`, `--codex` and `--lead` each record their kind. A second `planner` replaces the first.
6. `close` with a slot neither merged nor dropped is refused, naming it. After `drop`, `close` passes, and any later write is refused.
7. Bad cases for the "one home" principle: a hand-written board carrying `phase` or `round` on a slot is refused by `validate_state`, and a board whose slot plan matches a ralplan state the scan cannot read shows `unreadable` with T1's reason instead of a traceback.

Rationale: the board and the question channel, separable from the gate a reviewer may judge apart.

### T3 — The toss gate and the merge record

- **id:** `T3`
- **title:** the toss gate and the merge record
- **scope:** `plugin/skills/paralplan/scripts/state.py`, `plugin/skills/paralplan/references/state-schema.md`, `dev/libexec/check-paralplan-state`

Completion condition:

- `paralplan toss` runs D6's seven steps in order with D6's exit codes (2 for approval, commit or handle; 3 for overlap, an unreadable scope, or an unreadable execute ledger, branch or worktree in the executing set; toss.sh's own otherwise).
- D7's parser reads scope lines and uses execute's `_scope_entry_problem` and `_scopes_collide`, imported by path.
- `paralplan merged` and the executing set, slots and outside worktrees with their footprints, behave as D6 states.
- `status` orders `question` and `answered` above `tossed` and prints the `lead:` line, as D3 states.
- The board is written only after toss.sh succeeds.

Verification path: `dev/kein-dev check-paralplan-state` exits 0, adding these cases. Its `orca` stub answers `status`, `worktree create` (creating a real `git worktree` and returning its id and path) and `agent launch` (returning a handle), and records each call.

1. Approval, each refused with exit 2 and no `orca` call:
   - no ralplan run names the plan;
   - a live run;
   - a latest aborted receipt;
   - an approval over a changed body;
   - an approved plan that is tracked with uncommitted changes;
   - an approved plan that is untracked and not ignored (`git ls-files --error-unmatch` fails, `git check-ignore` does not report it);
   - `ORCA_TERMINAL_HANDLE` unset.

   The other side: an approved plan under a directory the scratch repository's `.gitignore` ignores passes step 3 and tosses, with `review_sha256` recorded, which proves `git status --porcelain` alone was not the test.
2. An approved, committed plan with readable scopes and no executing slot tosses. The board records the worktree, branch, `base_commit`, handle, scopes and `review_sha256`, and the line printed names worktree and handle.
3. A second plan whose `- **scope:**` entry `plugin/x/` meets the first's `plugin/x/y.py` exits 3, prints `<slug> <task> plugin/x/ meets <first slug> plugin/x/y.py`, and makes no `orca` call. The same with `--owner-ruling 'go'` tosses and stores `owner_ruling: "go"`. A third overlapping plan without a ruling exits 3 again, which proves the ruling does not carry.
4. Disjoint scopes (`plugin/x/` and `plugin/xy.py`) toss with no ruling. `.` overlaps everything.
5. Footprints of an executing slot:
   - A task appended to the first slot's live execute ledger in its worktree (a hand-written `state.json` under `<worktree>/.agents/kein/runs/execute/`) with scope `docs/a.md` makes a plan scoped `docs/` exit 3.
   - The completed window: the first slot's worktree holds a completed execute receipt (no `tasks` key) and a commit on its branch that adds `docs/b.md`, outside its `toss.scopes`. A plan scoped `docs/` still exits 3, naming `docs/b.md`; this case fails if the footprint is only `toss.scopes` and the ledger.
   - An uncommitted file `docs/c.md` in that worktree makes a plan scoped `docs/c.md` exit 3.
   - An unparsable `state.json` under that worktree's `runs/execute/` makes any toss exit 3 naming the file, and the same with `--owner-ruling` tosses.
6. Parsing:
   - `Scope: \`a\`, \`b\`.` and `- **scope:** \`a\`` both read.
   - A scope line with a glob (`\`src/*.py\``) or with no backtick span exits 3 naming the task.
   - A plan with no scope line exits 3.
7. After a merge of the first worktree's branch into the scratch checkout, `merged` records it and the second plan's overlap is gone (it tosses without a ruling). `merged` on a branch with no commit beyond `base_commit`, or not an ancestor of `HEAD`, is refused. `--commit <sha>` not in `HEAD`'s history is refused. `--commit <base_commit>`, and `--commit` naming an ancestor of `base_commit`, are refused and leave the slot executing (the next overlapping toss still exits 3). `drop` on a tossed slot also removes it from the executing set.
8. toss.sh failing after `worktree create` (stub `agent launch` exits 1) leaves the board unchanged and passes toss's exit code and its "worktree left" message through.
9. An outside worktree, created with `git worktree add` and on no slot, holding a nonterminal execute run whose task scope is `lib/` makes a plan scoped `lib/z.py` exit 3, naming that worktree's path. After its run is closed and its branch merged into the scratch checkout, the same plan tosses without a ruling. An outside worktree holding only a nonterminal fsd state and no execute run does not count. The scratch checkout itself is never compared with itself.
10. A tossed slot gets `ask` and then `answer`. `status` shows the slot as `answered` with `tossed handle=<handle>` in its detail and a `lead:` line naming the question, and shows both until `deliver` runs; then the slot shows `tossed` and the `lead:` line is gone. Before `answer`, the slot shows `question`, not `tossed`.

Rationale: R5.4, the part a reviewer may reject apart from the board.

### T4 — The `/kein:paralplan` skill and its documentation

- **id:** `T4`
- **title:** the `/kein:paralplan` skill and its documentation
- **scope:** `plugin/skills/paralplan/SKILL.md`, `plugin/hooks/spawn-guard.py`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`, `docs/en/reference/cli.md`, `docs/ko/reference/cli.md`, `docs/en/concepts.md`, `docs/ko/concepts.md`, `README.md`, `README.ko.md`

Completion condition:

- `paralplan/SKILL.md`:
  - carries `disable-model-invocation: true`, D1's argument hint, and an "At entry" block embedding `ocs state-dir runs/paralplan` and `ocs state paralplan status 2>&1`;
  - says how each run starts (D2) and names the four things it overrides, ralplan's and `/plan`'s "Ask the user immediately" lines among them, each quoted so the precedence is unambiguous;
  - says what the planning brief asks for scopes (D7), the batch point and the delivery routes (D4, D5), the toss and merge order (D6), toss only after the owner confirms (D6), and after-compaction and new-session resume from `status`;
  - names no model.
- `paralplan` is in `DISPATCHING_SKILLS` in `spawn-guard.py`.
- The en and ko docs gain the skills-table row and section, a workflows section, `runs/paralplan/` in the state-directory table (configuration.md and concepts.md), `paralplan` in cli.md's list of workflows with a state machine, and `/kein:paralplan` in the user-only lists of concepts.md and both READMEs.
- The two rules the skill adds over ralplan's text, the batch point (D5) and toss-after-confirmation, have each had a `/kein:deliberate` verdict, and the skill's wording follows it.

Verification path:

- `dev/kein-dev check-spawn-guard` exits 0. Before `spawn-guard.py` changes it fails with `paralplan` named as unclassified, which is the RED for this check.
- `claude plugin validate plugin` exits 0.
- `dev/kein-dev check-agents` exits 0, unchanged.
- `grep -n 'paralplan' docs/en/reference/skills.md docs/ko/reference/skills.md docs/en/guides/workflows.md docs/ko/guides/workflows.md docs/en/reference/configuration.md docs/ko/reference/configuration.md docs/en/reference/cli.md docs/ko/reference/cli.md docs/en/concepts.md docs/ko/concepts.md README.md README.ko.md` prints at least one line per file.
- Every command line quoted in `paralplan/SKILL.md` parses with the script's own parser and no `--help`: `paralplan/scripts/state.py` exposes the parser its `main` uses as `build_parser()`, and `check-paralplan-state` extracts each fenced `ocs state paralplan` line, replaces each `<placeholder>` with a fixed sample value (a slug, a path, `Q1`, a 40-hex SHA), drops optional brackets by taking every bracketed option, splits alternatives in parentheses into one line each, and calls `build_parser().parse_args(words)` in-process, which exits 2 on an unknown option where `--help` would exit 0.
- `grep -nE 'opus|sonnet|haiku|claude-' plugin/skills/paralplan/SKILL.md` prints nothing.
- Bad cases, each run against a scratch copy of `paralplan/SKILL.md`: a line naming a paralplan command the script lacks fails that loop, and a line with a misspelled option on a real command (`toss <slug> --owner-rulings go`) fails it too.

Rationale: the trigger (R5.1), written last over commands that exist, with docs in the same task as the behaviour.

## Pre-mortem

- **S1: the board and a ralplan state disagree, and the lead acts on the board.** Caught by: T2 cases 2 and 7. Prevented by: the board has no field for anything a ralplan state holds, and `validate_state` refuses one. Acts on: `status` reads each slot's runs through `plan_runs` on every call, matched by `realpath` of the slot's `plan`. Residual: a ralplan run started on a different plan path than the slot's is not joined; it shows as `unattached`, and the skill tells the lead to fix the slot or the run.
- **S2: an answer is lost or delivered twice across a compaction or a new session.** Caught by: T2 case 4 and T3 case 10. Prevented by: `answered` and `delivered_at` are separate, and `status` shows `answered` above `tossed`, with the `lead:` line, until `deliver` runs. Acts on: the board's `questions` entries for that slug. Residual: an answer the lead delivered but did not mark is delivered again, which is a repeated message, not a lost ruling.
- **S3: a second plan executes over a first that has not merged.** Caught by: T3 cases 3, 4, 5, 7 and 9. Prevented by: the overlap step over each footprint, and `merged --commit` refusing a commit at or before `base_commit`. Acts on: every slot with `toss` set and neither `merged` nor `dropped`, and every other worktree in `git worktree list --porcelain` holding a nonterminal execute run or an unmerged completed one; for each, `toss.scopes` where it has them, `<worktree>/.agents/kein/runs/execute/*/state.json`, the branch diff from its base and `git status` in the worktree. Residual: work in the lead's own checkout is not compared; a write the executing run has not yet made is not seen until it is on disk.
- **S4: a plan without readable scopes tosses unchecked.** Caught by: T3 case 6. Prevented by: exit 3 without `--owner-ruling`. Acts on: D7's scope lines in the plan file. Residual: a plan whose scope lines are readable but incomplete, missing a task's real file, is compared as written; execute's own `dispatch` checks its ledger only within that run.
- **S5: a corrupt state hides a refusal, or still blocks unrelated plans.** Caught by: T1 cases 1 to 4 and 7. Prevented by: D9's file-name test, raw and escaped. Acts on: the bytes of each unparsable `state.json` under the run root. Residual: a corrupt state whose damage fell on the plan path itself is skipped with a notice; a state whose bytes cannot be read still refuses every plan, and its message names the file to repair.
- **S6: results never come back, so nothing merges.** Caught by: T3 case 1 (`ORCA_TERMINAL_HANDLE` unset). Prevented by: refusing to toss without a handle. Acts on: the environment of the `paralplan toss` call. Residual: mail waits while the lead's pane is busy or asleep (findings 260925 and 261121); `status` shows `tossed` until the lead merges, and the owner can ask for status at any time.

## ADR

- **Decision:** a user-only `/kein:paralplan` skill that starts each run through the unchanged ralplan skill, a board under `runs/paralplan/` owned by `ocs state paralplan` that stores only membership, Planner handles, questions, tosses and merges and derives everything else from the ralplan states, a toss gate that adds "a completed run exists", "the plan is committed or ignored" and a scope-overlap check against every executing worktree of the repository to toss's own approval refusal, and an `approved` scan that refuses an unparsable state only when it may name the plan.
- **Drivers:** lead context per run; resumability across compaction and sessions; no second plan executing over an unmerged first.
- **Alternatives considered:**
  - A `--paralplan` flag on ralplan. Rejected: D1.
  - A condensed ralplan procedure inside paralplan. Rejected: D2.
  - A `paralplan` pointer in each ralplan state. Rejected: D3.
  - "Still executing" from report-to mail or Orca's worktree list. Rejected: D6.
  - "Still executing" limited to this board's tosses. Rejected: D6 step 5.
  - A machine-readable task block required in plans. Rejected: D7.
  - Auto-toss on approval. Rejected by the owner's ruling: D6.
  - A supervising sub-lead per run. Excluded by D1 of the requirements.
- **Why chosen:** it adds one state machine and one gate and changes no existing skill's text. Every fact keeps one home. The owner keeps every overlap and every toss decision.
- **Consequences:**
  - A new workflow under `ocs state`.
  - `approved` may exit 0 with a notice on stderr.
  - Approved plans are committed before they are tossed, unless the project ignores them.
  - A toss reads every worktree of the repository, so a stale worktree holding an unmerged completed execute run asks the owner for a ruling until it is merged or removed.
  - `paralplan` imports ralplan's and execute's state scripts by path, so their function names `plan_runs`, `approved`, `_scope_entry_problem` and `_scopes_collide` become a contract `check-paralplan-state` exercises.
  - `/kein:cancel` aborts a paralplan's ralplan runs but leaves the board, which then shows them `aborted` until dropped.
- **Follow-ups:**
  - Measure D8's estimates on the first paralplan runs.
  - Decide whether `/kein:cancel` should drop or close a live board.
  - Revisit whether execute's ledger should be seeded from the plan's scope lines, which would make D7's parser a shared contract.

## Open Questions

- **Should paralplan record per-run lead cost, so D8's estimates become measurements?** Without it, the "3 to 4 runs" expectation stays an estimate. Recording needs a token source the board does not have today.
