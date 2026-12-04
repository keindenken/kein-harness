# `fsd`: what has closed

Items moved out of `.agents/docs/skills/fsd/open.md` once closed, kept verbatim with a note on what closed them.

## What the `fsd` SKILL.md had to say (story U5)

Closed 2026-09-19: `2d94cb8` — the skill text states each of these, and the 2026-09-23 run corrected three of its sentences against the code.

Done in 2d94cb8: the skill text states each of these, and the 2026-09-23 run corrected three of its sentences against the code.

## Left open by the 2026-09-23 run

Closed 2026-09-26: the mid-stage Stop block's golden text (`hook.py`'s `_active_no_gap_reason`, mirrored in `check-fsd-hooks`'s `_expected_active_no_gap_closing`) now says a lead may end the turn after confirming a waited-on lane is alive, rather than only naming the check; `report` in `state.py` withholds the "Answer by re-invoking /kein:fsd" invitation once the run's own lifecycle is terminal (`TERMINAL_LIFECYCLES`), proven by a parked, unanswered whole-run question surviving a structural `halt` in `check-fsd-state`'s `scenario4-guard-scope-violations`; `claude -p --resume` was measured too and does not re-arm frontmatter hooks either, the same as `-c -p` (finding `260926-claude-resume-does-not-rearm-frontmatter-hooks.md`), and neither `fsd`'s `SKILL.md` nor its references claim or depend on hooks surviving a process continuation, so nothing there needed correcting; and `closeout.md` step 4 now names all three of `halt`'s refusal cases -- lifecycle not `active`, an empty `--reason`, and close would in fact succeed -- rather than only the third, the one this step ever reaches.

Carried in that run's receipt; the run record is `.agents/docs/skills/execute/260923-audit-stopping-rule.md`.

- **A waiting lead is not told it may wait.** The mid-stage Stop block tells a lead waiting on another lane to check the lane is alive, but not that it may then end the turn for the lane's notification. Nothing stalls — `stop_hook_active` lets the second stop through — but a literal reader may poll in-turn or read a healthy wait as a reason to exit. The fix moves the block's golden text in `check-fsd-hooks`.
- **A halted run's report invites an answer nothing can accept.** When a structural refusal ends a pause attempt in `halt`, `report` still lists the recorded question with "Answer by re-invoking /kein:fsd", and `answer` then refuses a terminal state.
- **Whether `claude --resume` re-arms frontmatter hooks is unmeasured.** The 2026-09-19 probe measured only a `-c -p` continuation, where they did not fire.
- **`closeout.md` step 4 states `halt`'s refusal as one case.** `halt` is also refused on a run that is not active and on an empty reason; neither is reachable from the step as written, so this is wording.

## A hand-authored checkpoint could open a span with a made-up hash

Closed 2026-09-29: 1d21b12 — `checkpoint` now refuses any appended `agents_md` span on any transition and any move into `paused`, so a span's hash always comes from `resume` or `respan`. The same commit added `respan`, which opens a span on an active run whose AGENTS.md reached the branch from another ref, so a rebase onto an owner commit no longer ends in `halt`.

## The hooks did not see a run started in a worktree

Closed 2026-10-01 on branch `fsd`: `hook.py` now resolves the run from the payload `cwd`'s git top level first and from `CLAUDE_PROJECT_DIR` second, searching in that order and taking the first nonterminal run it finds, with `KEIN_STATE_ROOT` still pinning the state directory outright. The answers to the questions the item left open:

- The hook takes the `cwd` first and keeps `CLAUDE_PROJECT_DIR` as the fallback for a `cwd` that holds no run, rather than searching both and choosing. Where both checkouts hold a run of their own, the `cwd`'s wins. The order flips when the `cwd` is not in the same repository as `CLAUDE_PROJECT_DIR` (one git common directory, which a linked worktree shares with its checkout): an independent review found that a Bash call wandering into another repository with a live run of its own would otherwise make the hooks act on that run, the hazard `ocs-state-dir`'s header names. Where the `cwd` is in no repository or absent, what resolved by `CLAUDE_PROJECT_DIR` before still does.
- Measured on 2026-10-01, a hook process keeps `CLAUDE_PROJECT_DIR` = the launch checkout and carries the worktree as its payload `cwd` for every event an fsd hook registers: Stop, PreToolUse(Write), PostToolUse(Skill), PostToolUse(Bash), and SubagentStart besides. The EnterWorktree call's own PostToolUse still reports the launch `cwd`, since the move happens after it, and no fsd hook acts on that call. The lead's Bash, a subagent's Bash and a skill's shell injection all had no `CLAUDE_PROJECT_DIR`.
- `ocs-state-dir` and `agent-layers.sh` run where `CLAUDE_PROJECT_DIR` is unset, so they resolve the worktree and agree with where the run is written; they were not changed. `ocs-doctor` only prints the variable. `prompt-layers.py` has the same split and is a separate open item.
- `check-fsd-hooks` carries four cases, `worktree-session-hooks-see-the-run`, `worktree-session-cwd-beats-project-dir`, `worktree-session-project-dir-fallback` and `worktree-session-unrelated-repository-does-not-win`. Against the previous `hook.py` the first two fail and the third, which guards what the old order already did, passes; the fourth passes there too and fails if the repository check is removed.
- Residuals, stated rather than fixed: when the `cwd`'s root holds no run and the launch checkout holds an unrelated nonterminal run of its own, a worktree session's Stop sees that run, as it did before this change. A `cwd` that wandered into a sibling worktree of the same repository is not told apart from one that moved there on purpose, so a hook there acts on the sibling's live run. A `cwd` in an unrelated repository is searched second, so when `CLAUDE_PROJECT_DIR` holds no run, that repository's live run is the one a hook acts on, where the previous hook acted on none. The Stop guard now also turns on for any fsd run already live in a worktree: each turn end is blocked once (`stop_hook_active` lets the retry through) while a stage is entered and running, with text saying that ending the turn to wait for a lane's notification is fine. Replayed read-only on copies of the two live descvi runs, `text-canvas` (execute running) and `e3-v4` (ralplan running) both newly block their Stop and neither Write is denied; `ocs state ralplan start` on the e3-v4 copy with its hand link removed now links by the hook, where the previous hook left it unlinked.
- Not run: the skill-frontmatter registration path, since a skill's own hooks need `/kein:fsd` invoked by a person and its interview needs one; post-skill and post-bash were exercised only by the check cases and the replay, not in a live EnterWorktree session. A real session with the hooks wired through `--settings` did run Stop and PreToolUse(Write) against a run in the worktree: the previous `hook.py` allowed both, this one denied the Write and blocked the Stop.

In the 260926 slice-chain run the lead moved the flow into a linked git worktree with Claude Code's EnterWorktree, then started the fsd run there. `post-skill` did not enter `ralplan` and `post-bash` did not link the ralplan or execute runs, so the lead entered and attached every stage by hand, and the Stop hook never blocked. The same run also found that a worktree-isolated session refuses Bash commands it cannot prove stay in the worktree (pipelines, `$VAR` expansion, heredocs), so every step had to be a plain command.

It happened again on 2026-09-28 in a descvi run (`260928-210336-e3-v4-remaining`, EnterWorktree then `/kein:fsd`), and there it cost more: that lead did not attach ralplan while it was live, so once ralplan completed `attach` refused it as no longer live, `stages.ralplan.resolved_reference` stayed null, and `attach … execute` then refused too, because `_expected_execute_plan_reference` has no completed ralplan link to read the plan from. A missed link at one stage takes the next stage's link down with it.

Measured on 2026-09-28 with a headless session in a scratch repository whose `PostToolUse` and `Stop` hooks logged their environment: after EnterWorktree, the hook process's `CLAUDE_PROJECT_DIR` still names the checkout the session was launched in, while the payload's `cwd` and the hook's own working directory name the worktree. The lead's Bash has no `CLAUDE_PROJECT_DIR` at all, before or after, so `ocs state-dir` in Bash falls through to the git top level of its `cwd` and writes the run under the worktree. `hook.py`'s `_state_dir_root` and `_reference_dir` take `CLAUDE_PROJECT_DIR` first, so the hook searches the launch checkout's `runs/fsd`, finds nothing nonterminal there, and allows silently. The hook's docstring says it mirrors `ocs state-dir`, and it does line for line, but the two run with different environments, so they resolve different roots.

Third occurrence: 2026-09-29, a descvi run (`text-canvas-2-token-editor`, EnterWorktree then `/kein:fsd`). The lead ran `ocs state ralplan start` while the stage was still `pending`, the hook did not link it, and once ralplan completed `attach` refused it and the live execute run could not attach either. `attach` now accepts a completed run of this flow's own when the stage has no kept link and the run started after this fsd run did (state-schema.md, `attach`), so one missed link no longer strands the stages after it. That does not fix the hook.

Still not decided: whether the hook should take the payload `cwd`'s git top level before `CLAUDE_PROJECT_DIR` (which matches where Bash's `ocs` writes), or search both; and whether `ocs-state-dir`, `prompt-layers.py`, `agent-layers.sh` and `ocs-doctor`, which also read `CLAUDE_PROJECT_DIR`, have the same split. Landing the resolution fix also turns the Stop guard on, mid-run, for any fsd run already live in a worktree, whose unlinked stages would then read as a gap on every turn end.

**Reopen when** that fix is taken up; the probe is a scratch repository, a linked worktree, and a `--settings` file whose hooks append `$CLAUDE_PROJECT_DIR`, the payload `cwd` and `pwd` to a log.

## `attach` linked a completed ralplan run over requirements on place and time alone

Closed 2026-10-05: 4cbda04, stage 3 of the `ocs state` simplification — a ralplan run records its flow in a pointer at its own `start` and keeps it in the completed receipt, so fsd joins a completed run by that pointer, and `attach` pins the run it is given instead of choosing one by place and time. Moved verbatim from the accepted residual risks:

- `attach` links a completed ralplan run over a requirements input on place and time alone: the completed receipt keeps no `input`, so two runs completed after the flow began cannot be told apart. Only one nonterminal fsd run exists per worktree, which bounds it.

## Two accepted risks that stage 3 narrowed

Narrowed 2026-10-05: 4cbda04 and 275c468, stage 3 of the `ocs state` simplification. The original bullets, kept verbatim; `open.md` keeps the part that still holds.

- post-bash does not recognise backslash-continued commands, `$(...)` nesting, here-strings, `env`/`time` prefixes, or a start whose stdout is redirected.
- The fsd state file has no lock; a concurrent write can drop a link.

What closed the part that went: `post-bash` no longer parses a ralplan or execute start (the start branch and the stdout extraction are deleted), so only the interview ledger command is read from Bash text and a start whose stdout is redirected no longer matters. A ralplan or execute run no longer writes a link into the fsd file; `attach`, the interview segment and every other fsd write still do, so the missing lock still applies to them.

## Three stage 3 review items that stage 4 closed

Closed 2026-10-11: 844da54 and 221ed6d, stage 4 of the `ocs state` simplification. Moved verbatim from "Found in the stage 3 reviews":

- **`hook.py` cites a `docs/` path three times.** Line 2 (the module docstring), line 22 (a comment) and line 189 (the docstring of `_resolution_pairs`) name `.agents/docs/skills/fsd/260919-hook-probe.md` or `.agents/docs/skills/fsd/closed.md`, and `docs/` is not shipped (AGENTS.md, "무엇이 배포되는가"); stage 3 left them because the lines pre-date that rule. **Reopen when** `hook.py`'s prose is next edited.
- **fsd's SKILL.md files `dispatch` under 'What the hooks need from you' though no fsd hook reads it.** The second bullet of that section (`plugin/skills/fsd/SKILL.md`) says to run `ocs state execute dispatch <state> <task>`, and `hook.py` does not mention `dispatch`. **Reopen when** that section is next edited: move the instruction or name who reads it.
- **`close --help` does not mention the seam refusal.** `state.py`'s `close` help still reads 'else refuses' and does not say a false seam refuses the completed outcome. **Reopen when** the `close` help is next edited.

What closed them: 844da54 rewrote the three `hook.py` passages without a `docs/` path (`rg 'docs/' plugin/skills/fsd/scripts/hook.py` finds nothing). 221ed6d removed the `dispatch` bullet from fsd's SKILL.md, where `rg -i dispatch` now finds nothing, and gave `close --help` a description saying that a joined ralplan or execute run over a different document than the previous stage's output makes the completed outcome refuse.

## Stop 훅의 `stop_hook_active` 조기 허용이 게이트를 턴당 한 번으로 만든다 — 2026-12-01 제기, 2026-12-02 확인

Closed 2026-12-02 on branch `keindenken/fsd-stop-guard-rearm`: `mode_stop` no longer reads `stop_hook_active`. `_stop_guard_allows` keeps `stop-guard.json` beside the run's `state.json` with the latest turn's `prompt_id`, its block count, the last block's reason and the SHA-256 of `state.json` at that block. A turn gets at most 3 blocks (`STOP_BLOCK_CEILING`), and a block that would repeat the previous reason over an unchanged `state.json` is allowed, so the guard re-arms whenever the run moves and cannot loop. A missing `prompt_id`, a corrupt counter and any bookkeeping exception allow. `prompt_id` was measured as constant within a turn and new on the next prompt (finding `261202-stop-payload-prompt-id-is-constant-per-user-turn`). `check-fsd-hooks`'s `stop-guard-rearm` case and the active-no-gap case replace the two assertions that pinned the early allow.

`scripts/hook.py:397-398`은 `stop_hook_active`가 true면 다른 검사 없이 종료를 허용한다. 루프 방지가 목적인데, `hooks.md`가 이제 하네스 자체의 상한을 명시한다. 연속 8회 계속시키면 다음 차단을 무시하고 턴을 끝내며, 이 카운트는 도구를 호출할 때마다 리셋된다(`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). `stop_hook_active`가 한 번 차단된 뒤 그 턴 내내 true로 남는다면, 사용자에게 묻지 않는 fsd 런(사실상 긴 한 턴)에서 단계 중간 종료는 두 번째부터 통과한다. 2026-12-02 프로브(2.1.333)에서 한 번 차단한 뒤에는 도구 호출을 끼워도 그 턴의 모든 Stop에서 true로 남았다(findings `261202-stop-hook-active-stays-true-after-tool-calls`). 그러니 지금 훅은 턴당 한 번만 막는다. 조기 허용을 그냥 빼면, 막을 이유가 풀리지 않는 차단이 도구 호출마다 하네스 상한 카운트를 리셋해서 끝없이 돌 수 있다. 대안은 훅이 직전 차단의 사유와 fsd state 지문을 런 디렉터리에 남기고, 같은 사유가 state가 그대로인 채 다시 나오면 허용하는 것이다. 그러면 state가 움직일 때마다 게이트가 다시 무장한다.

**Reopen when** 이 수정을 집는다. `check-fsd-hooks`의 `stop-hook-active-bypass`와 active-no-gap 케이스가 지금의 조기 허용을 고정하고 있으니 같이 바뀐다.

## Stop 가드의 재무장이 fsd `state.json`만 본다 — 2026-12-02 제기

Closed 2026-12-02 by b960ef5: the Stop hook's running-stage block is removed, so no block depends on progress inside a stage run. The gap block's reason changes whenever its row changes, and the rows clear through fsd commands or child receipts that change the reason, so re-arming on the fsd `state.json` alone is enough for it. The mid-execute idle stop that the first paragraph below called narrowed, not closed, is accepted on the evidence in `261202-stop-block-false-positives.md` (1025 fsd Stop blocks over 17 sessions, 956 changed nothing, the running-stage block caught no dead lane) rather than guarded. The second paragraph carries over as its own open item, "Stop 가드의 `prompt_id` 상한이 두 세션과 백그라운드 깨움에서 풀린다" in `open.md`.

Stop 가드는 직전 차단 뒤 fsd `state.json`의 바이트가 바뀌었을 때만 같은 사유로 다시 막는다(`scripts/hook.py`의 `_stop_guard_allows`). 그런데 `execute`나 `ralplan` 단계 안의 진행은 그 단계 런의 `state.json`을 바꾸고 fsd 쪽은 건드리지 않는다. 그래서 가장 흔한 경우인 무인 execute 단계 중간 종료는 한 턴에 대략 한 번만 막히고, fsd 명령이 state를 다시 쓸 때까지 다시 무장하지 않는다. 원래 결함을 좁혔을 뿐 닫지는 않았다. 지문에 fsd state가 `flow`로 가리키는 단계 런의 `state.json`을 더하면 닫힌다. 구현한 런이 남긴 잔여 위험이다.

같은 런에 두 세션이 붙어 `prompt_id`가 번갈아 들어오면 기록이 런당 하나라 상한이 걸리지 않는다. 기록을 `prompt_id`별로 두면 막힌다. 사용자 프롬프트 없이 백그라운드 작업이 세션을 깨운 Stop의 `prompt_id`는 재지 않았는데, 어느 쪽이든 허용하거나 3회 예산을 다시 시작할 뿐이다.

**Reopen when** 무인 fsd 런이 execute 단계 중간에 두 번째로 턴을 끝낸 기록이 나오거나, Stop 가드를 다음에 고칠 때. 지문 확장은 첫 문단만으로 할 수 있다.

## The stage 3 deletion gate regex named a function that never existed — closed 2026-12-04

Closed 2026-12-04: the lesson was applied. The stage 4 plan's deletion gate is built from names that exist in the file it checks (`STAGES` and `ENTRY_VALUES`, both in the pre-stage-4 `state.py`, and `DEFAULT_PIPELINE`; `.agents/kein/plans/state-simplify-stage4.md`, line 78).

**The stage 3 deletion gate regex named a function that never existed.** It read `_ralplan_candidate_resolved_plan_reference`; the real name was `_ralplan_resolved_plan_reference` (`git show 4cbda04^:plugin/skills/fsd/scripts/state.py`, line 731), and `git log -S` finds the other in no revision, so a gate of that shape matches nothing for that function. **Reopen when** a later stage builds a deletion gate: build the pattern from names `rg` finds in the file.

## fsd states from before `resolved_reference` are not writable — closed 2026-12-04

Closed 2026-12-04 as moot: the validator requires the exact stage field set (`plugin/skills/fsd/scripts/state.py`), so a state written before `resolved_reference` existed (2026-09-23) cannot be checkpointed, but runs are temporary and no such state is left in this checkout; the accepted risk has nothing left to apply to.

Was, among the accepted risks: fsd states written before `resolved_reference` existed are no longer writable; runs are temporary.

## An old-shape pin's stored `resolved_reference` used for a non-pin child is caught by no check — closed 2026-12-04

Closed 2026-12-04: `check-fsd-flow --only flow-pin` now builds an aborted old-shape pin with a stored `resolved_reference` and a newer pointer-carrying child, and fails when `_ralplan_output` uses the stored value for a run that is not the pin.

**An old-shape pin's stored `resolved_reference` used for a non-pin child is caught by no check.** `_ralplan_output` returns the stored value only when the run is the pin (`state.py`, `_ralplan_output`), and no case builds an aborted old-shape pin with a stored reference that yields to a newer pointer child and asserts `gap`'s ralplan-completed row, the one that names execute's invocation, names the newer child's `plan.path`. **Reopen when** `_ralplan_output` or the pin's yielding rule changes, or such a state is seen; that case is the one to add.

## The corrupt-lifecycle fix has regression proof only for `status`, `gap` and a pinned `status` — closed 2026-12-04

Closed 2026-12-04: `check-fsd-state --only flow-select` now holds a paused `close` and a `resume` over a pinned execute run with a `[]` or `{}` lifecycle, and an aborted pin whose only later child has a `[]` lifecycle; each of the three mutations this item names (the raw read in `_execute_lifecycle_or_none`, the raw read in `resume`, the filter removed from the aborted-pin branch of `_joined_child`) fails its case.

**The corrupt-lifecycle fix has regression proof only for `status`, `gap` and a pinned `status`.** `_lifecycle_of` guards every reader of a child's or a pinned run's lifecycle in the fsd script (`_joined_child`, `_unflowed_children`, `_seam`, `_occupant_is_what_enter_once_adopted`, `_execute_lifecycle_or_none`, `_execute_not_done_message`, `resume`), and a scratch copy with `resume` and `_execute_lifecycle_or_none` reverted to the raw read still passed `check-fsd-state --only flow-select,flow-diagnosis`, while `close` on its paused outcome raised `TypeError: unhashable type` for a pinned or pinless execute run with lifecycle `[]` or `{}`. **Reopen when** any of those readers is next edited: add a paused-`close` and a `resume` case with a corrupt pinned execute lifecycle to `flow-select`. The same gap holds for the filter in the aborted-pin branch of `_joined_child`: dropping it stayed green on every named section, while an aborted pin with only a later corrupt-lifecycle pointer child reads that child as joined; the case to add is an aborted pin with a later `[]`-lifecycle pointer child, expecting the pin kept.
