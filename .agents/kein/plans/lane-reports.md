# Review lanes file their own reports, the lead reads a line per lane, and a hook keeps concurrent lanes blind

Status: Approved — the lead (Claude Opus 5.5), over architect@claude and critic@claude REVISE at round 2, 2026-12-05

report-to: term_4f01d201-c2da-4323-b5b0-95ae7d00c5d2

## Outcome

Requirements: `.agents/kein/requirements/261205-lane-reports.md` (commit `3fd906b`), R1 to R4 and R5.5. Owner rulings D1 to D5 there bind this plan.

- A review lane in ralplan or execute ends by piping its report, as JSON, into one state subcommand. The command validates it with the validators the consuming command runs, writes it to a path it derives from the run, round and lane, and prints one summary line. The lane's final message is that line.
- `ralplan block`, `approve` and `fix`, and `execute review`, read the round's filed reports when no lead-written file is given. The lead adds only its own dispositions (deferrals, fixes, carries), by reference to a filed finding, never by rewriting one.
- A PreToolUse hook refuses a reviewer subagent's Read, Grep, Glob or Bash that names a filed-reports directory, and its Bash call that reopens a lane.
- A Codex lane's response is filed by the lead through the same command.
- `toss --execute` refuses a plan whose ralplan run exists and is not approved.

Non-goals: what a lane judges or the verdict rules; a sub-lead (D1); the merge bottleneck (D4); pathless ralplan commands; R5.1 to R5.4 (the follow-up plan, see "What this gives the R5 follow-up"); filing for execute's `reconfirm` lanes and final-audit passes (Open Questions); the ralplan and fsd refusal formatter that `state-output-economy.md` D7 deferred.

## Evidence

Verified at `3fd906b` on `dev`.

- **ralplan transitions.** `plugin/skills/ralplan/scripts/state.py`: `block(destination, findings_path, next_action)` loads a findings file, writes `round-<N>-plan.md` and `round-<N>-findings.json` beside the state, sets `phase` `revising` (or `blocked` at `--max-rounds`), stores the findings and clears verdicts. `approve` derives each blocking lane's verdict from the findings it is given (`_derived_verdict`), leaves advisory lanes unset unless `--verdict` names them, and stores the findings. `fix` takes a findings file "exactly as approval recorded them" and moves them out of the standing list. Validators: `_validate_findings` (field set `lane, claim, evidence, impact, required_correction, blocking` plus optional `deferral`), `_validate_deferral` (lead mode needs `agreed_by`), `_verdict_coherence`. Lane keys are `<role>@<vendor>[:advisory]` (`LANE_PATTERN`), the roster is the keys of `verdicts`. `_commit` writes state with a temp file and `os.replace`, unlocked. Every builder except `start` prints nothing on stdout; a refusal prints `str(error)` (messages joined by `"; "`) and exits 1.
- **execute review.** `plugin/skills/execute/scripts/state.py`: `_load_review_lanes(path, root, extra_fields, one_per_role)` reads a lanes file and raises the first shape error ("Lane <i> (<role>) finding <n> ..."), checks the confidence rung, the `blocks` type, `instruction:` citations against the worktree (`_instruction_citation_error`) and one lane per normalized role. `_lane_records` fills `task_id`, `round`, `worktree_fingerprint` (from the task's `latest_verification[0]`, which `submit` recorded) and `reviewed_at`. `review` then decides the route by the verdict words; acceptance coherence and the completion-clause check on `blocks` run in `validate_state` at `_promote`. `fixed: true` and `carried_because` on a finding are the lead's dispositions at acceptance. Roles are checked against `plugin/agents.json` through `_known_roles` and `_role_base`. The run directory sits under `.agents/kein/runs/`, which the worktree fingerprint excludes (`LEDGER_PREFIX`).
- **Help pins.** `dev/libexec/check-ralplan-state` holds the top-level row and usage tail of every ralplan command and the full name list (`want_names`, the heredoc table near line 228). `dev/libexec/check-execute-state` holds `EXECUTE_HELP` (near line 5327), checked by section `legacy-commands`, which also requires the list to hold nothing else. `check-ralplan-state` has no sections; it runs whole and fast. Line 171 pins that `block` leaves `round-1-plan.md` and `round-1-findings.json`.
- **Scoping by `agent_id`.** `plugin/hooks/git-guard.py` and `plugin/hooks/spawn-guard.py` decide worker versus lead on `agent_id` alone, because a main session started with `--agent` carries `agent_type` too. `spawn-guard.py` already strips heredoc bodies before tokenising (`_without_heredoc_bodies`). Findings `260926-subagent-tool-events-carry-agent-id` and `261128-posttooluse-hook-reaches-subagent` measured `agent_id` and `agent_type` on subagent tool events, with `agent_type` `general-purpose` only; a plugin agent's value was not measured. The Claude Code subagent reference says hooks receive the agent's `name` as `agent_type` and that `:` is reserved for plugin-scoped identifiers such as `my-plugin:reviewer`; it also says plugin subagents ignore the `hooks`, `mcpServers` and `permissionMode` frontmatter fields, so a hook scoped to a plugin role has to live in `plugin/hooks/hooks.json`. `dev/libexec/check-spawn-guard` already feeds `agent_type` `kein:executor` as a synthetic value.
- **The check pattern.** `dev/libexec/check-waiver-lock` builds hook payloads in a small Python helper and asserts allow and refuse in both directions, with state pinned to a scratch `KEIN_STATE_ROOT`. Every hook check is in the CI matrix in `.github/workflows/ci.yml`.
- **Read-only roles can write through Bash.** `dev/libexec/render-agents` adds `disallowedTools: Write, Edit, NotebookEdit` for `sandbox_mode: read-only` and leaves Bash (D2). The four role sources each say, in prose, not to create or modify files: `agents/architect.md` ("Remain read-only"), `agents/critic.md`, `agents/code-reviewer.md` ("Do not edit, create, delete, stage, commit"), `agents/verifier.md` ("a copy or scratch directory edited through the shell does not make it one").
- **Codex lanes.** `plugin/libexec/ocs-ask` runs `codex exec --sandbox read-only`, prints the whole response on stdout, and with `--trace` copies it to `<ocs state-dir runs/ask>/<stamp>-<role>/response.txt` and prints `trace: <dir>` on stderr.
- **toss.** `plugin/skills/toss/scripts/toss.sh` validates the document, then runs `orca_require` (`plugin/libexec/lib/orca-preflight.sh`), then creates a worktree and launches. Exit 2 is bad input. No check drives it. A ralplan run records `plan.path` as `os.path.abspath` at `start`; a completed receipt keeps `plan.review_sha256`.
- **An aborted ralplan receipt names no plan.** `abort()` (`plugin/skills/ralplan/scripts/state.py`, about lines 1111-1125) writes `schema_version`, `workflow`, `run_id`, `lifecycle`, `aborted_at`, `reason` and, when present, `flow`. `ABORTED_FIELDS` and `ABORTED_OPTIONAL` (about lines 88-96) admit nothing else, and `validate_state` refuses any other key. fsd's round-5 refused-deferral exit aborts a ralplan run (`plugin/skills/fsd/references/decision-policy.md` line 75).
- **How fsd reads a ralplan child.** `plugin/skills/fsd/scripts/state.py` reads a joined ralplan run's `lifecycle`, and its `plan.path` through `_ralplan_output`. Two callers check `lifecycle == "completed"` first (`gap`'s ralplan row near line 1705, `_plan_of_flow` near line 1217). The third, `_slice_plan_path` (near line 2741, used for a chained flow's earlier slices), does not: today it returns `None` for an aborted child only because the receipt has no `plan`. No fsd code validates a ralplan receipt against ralplan's field sets.
- **Run ids.** `start` takes either an explicit `state.json` path or `--run-root` with `--slug`. Only the second mints `<YYMMDD-HHMMSS>-<slug>`. `run_id` is the destination's parent directory name either way, so an explicitly named run's id carries no time. Every terminal receipt carries a timezone-aware `completed_at` or `aborted_at`.
- **Codex traces.** `ocs ask --trace` names its trace directory `<YYMMDD-HHMMSS>-<role>` under `ocs state-dir runs/ask` and copies the response there as `response.txt` (`plugin/libexec/ocs-ask`, about lines 269-280). Two same-role lanes that finish in the same second write the same directory.
- **Which plugin the executing session loads.** The owner's sessions load the kein plugin from the `main` checkout. A reviewer's Bash was refused by `spawn-guard.py` loaded from `kein-harness/main/plugin`. So a hook changed on `dev` reaches no live session until a release fast-forwards `main`.
- **Other readers of the commands.** `plugin/skills/fsd/references/decision-policy.md` runs `ralplan block --findings` (line 54) and `approve --findings` with every standing ground deferred (line 78). `plugin/skills/fsd/scripts/state.py` imports ralplan's `validate_plan_text`, `parse_plan_text` and lifecycle constants only. The review flow is described in `docs/en/guides/workflows.md` (lines 39, 52), `docs/en/reference/skills.md` (execute, ralplan and toss sections), `docs/en/guides/cross-vendor.md` (the `--reviewer` rules near line 124) and `docs/en/reference/configuration.md` (hooks table, `runs/` row), each with a `docs/ko/` counterpart.
- **The prerequisite plans are not on `dev`.** `grep -n 'default-run-path\|refusal-text' dev/libexec/check-execute-state` prints nothing.

## Principles

1. What reaches the lead is the decision's input, not the lane's text: a summary line per lane, a full report only when the lead names a reason to open it.
2. A lane's words are recorded as the lane wrote them. The lead adds dispositions by reference and never re-types a claim, ground, severity or citation.
3. One validator per shape. The filing command calls the consuming command's own validators, so a report that files is one the consumer takes.
4. Filing touches no state file. Concurrent lanes, and several runs, never contend for a state write.
5. Blindness is a speed bump with named holes (D3, R3.3, R4.2), not a claimed boundary.

## Decision drivers

1. The lead's context per round (about 21 K characters for two ralplan lanes today), paid twice: reading and re-typing.
2. Runs already in flight, and fsd's scripted round-5 exit, keep working.
3. Concurrency safety once several lanes and several runs file at once.

## Decisions

**D1 — Where a report goes, and the requirements' third open question.** A run's filed reports live under `<run dir>/lane-reports/`: `round-<N>/<lane key>.json` for ralplan, `<task id>/round-<r>/<role>.json` for execute. Each name component is encoded with `urllib.parse.quote(name, safe="@-._")`, so a task id holding `/` or a lane key holding `:` is one component. Execute's role component is `_normalize_role(role)` before encoding, so `code-reviewer` and `kein:code-reviewer` name one file and the second filing is refused as a duplicate, which matches the one-lane-per-normalized-role rule in `_load_review_lanes`. `round-<N>-findings.json` stays: `block` still writes it, from the filed findings when the round filed, and it is not redundant. It records what `block` recorded rather than what each lane said, it is the priming a `--primed` reviewer reads, and it sits outside `lane-reports/`, which a reviewer may not read.

**D2 — The filing command.** One subcommand per workflow, sharing one helper module, `plugin/libexec/lib/lane_reports.py`, loaded by path the way `plugin/libexec/lib/flow.py` is. The module owns the directory name, path encoding, input extraction, the no-clobber write, reopening, and listing a round's current reports. Each state script owns its validation and its summary line. Grammar:

```text
ocs state ralplan file-report <state.json> --lane <roster key> [--file <path>]
ocs state ralplan reopen-lane <state.json> --lane <roster key>
ocs state execute file-report [state.json] <task-id> --role <role> [--primed] [--file <path>]
ocs state execute reopen-lane [state.json] <task-id> --role <role>
```

The report arrives on stdin, or from `--file`. The input is either exactly one JSON object or text holding exactly one fenced `json` block (a Codex response). Anything else is refused. The lane-written input shapes, each with exactly these keys:

```json
{"verdict": "PASS|REVISE|BLOCK", "plan_sha256": "<review hash from the package>",
 "findings": [{"claim": "", "evidence": "", "impact": "", "required_correction": "", "blocking": null}],
 "uncertainty": ["<string>"]}
```

```json
{"verdict": "PASS|REVISE|BLOCK", "worktree_fingerprint": "<fingerprint from the package>",
 "findings": [{"claim": "", "evidence": "", "impact": "", "required_correction": "", "severity": "", "confidence": 1, "blocks": null}],
 "uncertainty": ["<string>"]}
```

The ralplan finding is `block --findings`' finding without `lane`, which the command fills from `--lane`; a `lane` key that is present must equal it. The execute finding is a `review --lanes` lane finding. The command builds the lanes entry `{role, verdict, fresh, independent, findings}` with `fresh` false under `--primed` and true otherwise, and `independent` true. Neither shape is new (R1.2). `deferral`, `fixed` and `carried_because` are refused in a lane's input, because they are the lead's dispositions. A lead that needs another value of `fresh` or `independent` writes a `--lanes` file.

Refused, writing nothing, with the consuming command's own message where it has one (R1.3, R1.6):

- ralplan: a terminal or non-`reviewing` run; a lane key not in the roster; `plan_sha256` other than the state's current review hash ("the plan moved since the lane read it"); any `_validate_findings` error; this lane's `_verdict_coherence` error, which is `approve`'s message.
- execute: a run whose lifecycle is not `active`; an unknown task, or a task not `reviewing`; a role whose `_role_base` is not in `plugin/agents.json`; `worktree_fingerprint` other than the task's `latest_verification[0]` fingerprint; any error the shape checks of `_load_review_lanes` would give for a one-lane file (refactored to validate a parsed payload, so both callers share it, message for message); then every error `_validate_findings` returns for the lane's findings with `reviewer_role` filled from `--role` and the task's `completion_condition` passed. That covers an empty `claim` or other text field, a `severity` outside `critical`, `important` and `minor`, a `blocks` that cites no clause, and a role not in `plugin/agents.json`. The shape checks run first, so a legacy confidence word, which `_validate_findings` still accepts for stored findings, is refused there as `review` refuses it. Last comes the lane's own coherence: `PASS` with findings, or `REVISE` with none or with one that blocks.
- both: a report already filed for the same run, round and lane, unless `reopen-lane` moved it aside (R1.4).

What depends on other lanes, such as a `PASS` over a role's finding standing from an earlier round, stays the consumer's check.

The write is no-clobber and atomic: write a temporary file in the round directory, then `os.link` it to the final name, which fails if the name exists, then unlink the temporary. Two concurrent filings for one key cannot both succeed. For the check alone, `lane_reports.py` sleeps between writing the temporary file and linking it when `KEIN_LANE_REPORT_TEST_PAUSE` holds a number of seconds. Unset, it does nothing. That is what lets a check force two filings to overlap. Filing never reads or writes `state.json` for writing, so it races nothing the lead does (Principle 4).

`reopen-lane` renames the current report to `<name>.superseded-<k>.json`, with k the next free integer, and prints nothing. Consumers ignore superseded files. A lane that reopens itself leaves the superseded file as a trace, and the hook refuses a reviewer's `reopen-lane` call (D5).

**D3 — The summary line (R1.5) and the requirements' first open question.** One line on stdout, nothing else. ralplan: `<lane key> <VERDICT> findings=<n> blocking=<b>`. execute: `<role> <VERDICT> critical=<n>/<b> important=<n>/<b> minor=<n>/<b>`, count over how many block. The line carries no claim. The lead's rule is to open a report whose line shows a blocking finding (D6), so a one-line claim would not save that read. It would only invite routing a finding nobody opened. The report path is not printed either: it is derived, and `state-schema.md` states the layout the lead uses to name it.

**D4 — Consumption (R2.1).**

- **ralplan `block <state> [--findings F]`.** Without `--findings`, it takes the round's current reports, in roster order. Every blocking lane must have filed; an unfiled advisory lane is skipped. Every report's `plan_sha256` must equal the current review hash. The findings are the union, each with its `lane`. With `--findings`, it is refused when any report is filed for the round, so a filed lane's words cannot be replaced by a typed copy. A round with no filed report takes the file as today. A bare `block` in a round with nothing filed is refused, with `no lane has filed for round <N>` and a pointer to `--findings`, since `block` takes `--findings` as required today.
- **ralplan `approve <state> [--findings F | --deferrals D] [--verdict ...]`.** Without `--findings`, the findings come from the reports, by the same rules as `block`. `--deferrals` attaches the lead's deferrals by reference:

  ```json
  [{"finding": "<lane key>#<index>", "reason": "", "caught_by": "", "agreed_by": {"lane": "", "answer": ""}}]
  ```

  `agreed_by` is given exactly when `_validate_deferral` requires it. `index` counts from 0 within that lane's filed findings, the way the validators' own messages count. An unknown reference, or one naming a finding with no ground, is refused. Verdict derivation and advisory handling are unchanged.

  A bare `approve` in a round with nothing filed keeps today's meaning: no findings, every blocking verdict derived `PASS`. Runs in flight, and `check-ralplan-state`'s bare `approve` calls (about lines 345, 392 and 507), are unchanged. The filed-report path is taken only when the round's directory holds a current report. In that case, a blocking lane that has not filed refuses the bare `approve` with `<lane key> has not filed for round <N>`, so a partly filed round cannot approve as if the missing lane passed. `--deferrals` with nothing filed is refused with `--deferrals refers to filed reports, and none is filed for round <N>`.
- **ralplan `fix <state> (--findings F | --fixed <lane key>#<index> ...)`.** `--fixed` resolves each reference in the approving round's reports to the finding as `approve` stored it, then proceeds as today.
- **execute `review [state] <task> [--lanes F | --roles R1,R2 [--fixed ROLE#N ...] [--carried ROLE#N=REASON ...]] [--verification V]`.** Execute has no roster; the lead picks reviewer roles each round. So without `--lanes`, `--roles` names the roles the lead dispatched, and it is required. The lanes are the task's current-round reports. Each named role must have filed (`<role> was dispatched and has not filed for <task> round <r>`), and each filed role must be named (`<role> filed for <task> round <r> and is not in --roles`). Both sides are compared through `_normalize_role`. A role that did not file holds the review back, the way "wait for every selected lane" does in prose today, and a stray filing cannot slip into the round. `--fixed` and `--carried` add `fixed: true` and `carried_because` to the referenced finding before the existing route logic, which is otherwise unchanged. With `--lanes`, it is refused when any report is filed for that task and round. `--fixed` and `--carried` without filed reports are refused.

A lane that could not file, a Codex lane or a malformed response, is filed by the lead through the same command (R2.1, R4.1). The lead-written `--findings` and `--lanes` files serve only rounds with nothing filed, which covers runs already in flight when this lands.

**D5 — The blindness hook (R3).** `plugin/hooks/lane-guard.py`, registered in `plugin/hooks/hooks.json` as PreToolUse on `Read|Grep|Glob|Bash`.

- **Scope.** A payload without `agent_id` passes. Otherwise `agent_type`, with any `<plugin>:` prefix stripped, decides the allowance: `planner` and `executor` pass, because they consume reports (R3.2), and every other subagent is refused. That covers every reviewer role (R3.1). It also covers a lookup a reviewer spawns, since `spawn-guard.py` lets a worker start `kein:explore`, which would otherwise read reports on its behalf, and the lookups a Planner starts (D5), which do not need reports.
- **What is refused.** Two guarded locations are covered: a `lane-reports` segment, and the consecutive segments `runs` then `ask`. The second is where `ocs ask --trace` copies each Codex lane's response, outside `lane-reports/`.
  - Read `file_path`, Grep `path` and `glob`, and Glob `path` and `pattern`, when their `/`-separated segments contain either one, tested below the project: the nearest ancestor of the payload's `cwd` that holds `.git` (a file in a linked worktree), and `CLAUDE_PROJECT_DIR`, are taken out of the path first, because a checkout whose own absolute path has a `lane-reports` segment, as this plan's worktree does, would otherwise refuse every call. With no `.git` above `cwd` nothing is taken out.
  - Bash, when, after the same project prefix is taken out of the command and heredoc bodies are dropped, the way `spawn-guard.py` does it (imported, not copied), a shell token holds `lane-reports` or `runs/ask` bounded by `/` on at least one side, or a token is `reopen-lane` (or a word of a quoted command string such as `sh -c`'s argument; a pattern that merely holds the text, `--grep=reopen-lane`, is not it).
  - A reviewer has no reason to read another lane's Codex trace, and the lead reads traces from its own session, which the guard never refuses.
- **Fail-open.** An unreadable payload exits 0, as `git-guard.py` does.
- **The directory name comes from `lane_reports.py`,** so the hook and the writers cannot drift.

Rejected:

- (a) A deny-list of read-only roles from `plugin/agents.json`. It leaves `kein:explore` and `general-purpose` open, and a reviewer can start the first.
- (b) Hooks in the reviewer roles' frontmatter. Plugin subagents ignore that field.
- (c) Refusing a Grep whose search root is an ancestor of the reports. A reviewer's default Grep root is the repository, so it would refuse most reviews.

The hook, the skill text and `configuration.md` name the holes:

- an ancestor search, meaning `grep -r` or `rg` from Bash, or a Grep whose root holds the reports (T3's gate settles how far a `.ignore` file narrows this);
- a wildcard or brace inside the directory name of a Glob or Grep pattern, and the directory spelled in another case on a case-insensitive volume;
- a heredoc body that a shell or an interpreter runs, such as `python3 - <<'EOF'` with a script that opens a report, which is dropped before the test because a reviewer's own `file-report` call carries the report in one (and a `<<X` inside a comment drops the lines after it, as `spawn-guard.py` reads it);
- a path the shell assembles at run time;
- a bare `lane-reports` token, as in `cd lane-reports` after a `cd` into the run directory. Refusing the bare word would also refuse every reviewer command that searches for it, `grep -n "lane-reports" <file>` included, and that is how this harness's own changes to the guard are reviewed;
- MCP file tools, which the matcher does not reach;
- Codex lanes, which no Claude hook reaches (R4.2).

**D6 — The lead's reading rule (R2.2).** The skills tell the lead to decide from the summary lines and to hand the Planner (ralplan) or the executor (execute) the paths of the round's reports rather than their text. Whether "open every report whose line shows a blocking finding" becomes a rule, and its wording, is settled by `/kein:deliberate` at T1's gate, and T2 applies the same verdict.

**D7 — Codex lanes (R4).** The lead files, and `ocs ask` is unchanged. The Codex package asks for the report JSON as the whole answer. The lead runs `ocs ask codex --agent <role> --trace --task-file <package> >/dev/null`, so the response does not enter its context. It then files `<trace dir>/response.txt` with `--file`, taking the trace directory from the `trace:` line on stderr. Two same-role Codex lanes finishing in the same second share a trace directory, whichever run they belong to. The last writer's `response.txt` wins, so the lead can be handed another lane's response. The staleness echo catches it. A response from another run carries that run's `plan_sha256` or `worktree_fingerprint`, and filing refuses it as stale. The lead then re-dispatches the lane. On a refusal, the lead dispatches one fresh Codex lane with the refusal message appended to the package. If that fails too, the lead writes that one lane's JSON itself and files it.

Rejected: `ocs ask` filing when given a state and a role. That would put knowledge of both state scripts into a generic, vendor-agnostic bridge, and a refusal there could not go back to an ephemeral lane anyway. The lead would still have to act on it.

**D8 — The role prompts (R2.3) and the requirements' second open question.** `agents/architect.md`, `agents/critic.md`, `agents/code-reviewer.md` and `agents/verifier.md` each gain one conditional instruction: when the caller's package names a filing command, run it with the report as its input, and make the line it prints the whole final message. Refusals split two ways:

- A shape or coherence refusal is fixed in the report and the report is filed again.
- A refusal naming the plan hash (`plan_sha256`) or the worktree fingerprint is not fixed by changing that value, least of all by copying it from `state.json`. It means the lane read something other than what the run now holds. The lane makes the refusal its final message, and the lead re-dispatches.

Each also names the collision with its read-only line: that command is the one write the role makes, and it changes nothing under review.

`verifier` files through the same command when it is dispatched as a review lane, since its result is then one lanes entry. Used outside a review round, it is given no filing command, and the sentence stays inert. A role the lead picks as a reviewer without that sentence is told by the package, which carries the exact command line (T1, T2). The sentence does not go into `plugin/prompts/worker.md`, which every subagent reads, because only review lanes file.

**D9 — `toss --execute` (R5.5).**

**An aborted receipt names its plan.** `abort` writes `plan: {path, review_sha256}`, copied from the state it compacts, into the receipt. `ABORTED_OPTIONAL` gains `plan`, and `validate_state` checks it as exactly those two keys: a non-empty `path` and a valid hash. It is optional so that a receipt written before this change still validates. Such an older receipt stays invisible to `approved`, and `toss/SKILL.md` says so: a plan whose only ralplan run was aborted before this change tosses unrefused. A hand-written aborted receipt through `checkpoint` may carry `plan` or not.

**fsd.** fsd's round-5 refused-deferral exit aborts through this same `abort`, so its aborted receipt now names the plan. Of fsd's readers, only `_slice_plan_path` reads `plan.path` without checking the lifecycle. It would start naming an aborted child's plan as that slice's output. So T5 makes it return `None` for an aborted child (`lifecycle == "aborted"`) and nothing else. A live ralplan child keeps naming its plan in fsd's `report` (`report()` near line 3078, reaching `_slice_plan_path` through line 2280), as it does today, and a completed child does too. A `completed`-only check would silence the live case. Every other fsd reader keys on `lifecycle` and needs nothing.

**The query.** `ocs state ralplan approved <plan.md> [--run-root R]` is read-only.

- It collects every ralplan state or receipt under the run root (default `ocs state-dir runs/ralplan`) whose `plan.path` resolves (`os.path.realpath`) to the plan's.
- No run: exit 0.
- Any nonterminal run: exit 1. A live run is a review still open, whichever run is newer.
- Otherwise the latest terminal receipt decides. Receipts are ordered by `completed_at` or `aborted_at`, the timezone-aware stamp each lifecycle requires. They are not ordered by `run_id`: an explicitly named run's id carries no time, and only `--run-root` with `--slug` mints a timestamped one.
- Exit 0 when that receipt is `completed` and its `plan.review_sha256` equals the plan's current review hash. Exit 1 when it is `aborted`, or when the text changed since approval.
- A refusal prints one line on stderr naming the run, its lifecycle and the reason.

`toss.sh` calls it, through the ralplan script beside it, for `--execute` only, before `orca_require`, and exits 2 on a refusal. The hash comparison is part of "approved": a receipt approves a text, and the review hash ignores only the `Status` line. There is no override flag. An owner who means to execute a plan whose ralplan run was aborted runs ralplan to approval, or tosses with `--fsd`. R5.5 states the refusal without an exception, and an opt-out would let the guard be skipped by habit.

## Tasks

Order: T3 first. T1 and T4 after T3, in parallel (disjoint scopes). T5 after T1. T2 after T5 and after both prerequisite plans. T1, T5 and T2 share `docs/en/reference/skills.md` and its Korean twin, and T1 and T2 share `docs/*/guides/workflows.md` and `docs/*/guides/cross-vendor.md`, which is why they run in order.

### T3 — The lane guard refuses a reviewer's read of filed reports

- **id:** `T3`
- **title:** the lane guard refuses a reviewer's read of filed reports
- **scope:** `plugin/hooks/lane-guard.py`, `plugin/hooks/hooks.json`, `plugin/libexec/lib/lane_reports.py`, `dev/libexec/check-lane-guard`, `.github/workflows/ci.yml`, `docs/en/reference/configuration.md`, `docs/ko/reference/configuration.md`

**Gate — what a plugin subagent's PreToolUse payload carries.**

- Claim: a `kein:<role>` subagent's Read, Grep, Glob and Bash events carry `agent_id`, and `agent_type` equal to `kein:<role>`.
- Evidence method: a scratch repository with a project PreToolUse hook on `Read|Grep|Glob|Bash` that logs stdin. Run `claude -p --plugin-dir <this checkout's plugin> --model haiku`, dispatching `kein:critic` and `kein:planner`.
  - Each subagent first lists the search tools it has. A reviewer role can be told "Grep is not available in this session", so the list is recorded rather than assumed.
  - Each then Reads one file, searches for a marker and runs `ls`.
  - The marker sits only in `.agents/kein/runs/ralplan/x/lane-reports/round-1/a.json` (the directory not gitignored). The search for it runs from the repository root with no path, with and without a `.ignore` file holding `*` in `lane-reports/`. It uses the tool the subagent actually has: Grep if it is listed; otherwise Bash `grep -r` and Bash `rg`.
  - The result is recorded with the `kein-findings:findings` skill.
- Alternate path:
  - `agent_type` is the bare role (`critic`): the prefix strip already covers it. Proceed.
  - `agent_type` is absent on plugin roles: the hook refuses every subagent, the allowance is dropped, and T1 and T2 hand the Planner `round-<N>-findings.json` and the executor the state path and task id, whose `unresolved_findings` hold the same findings, in place of report paths.
  - Grep is listed, and it reaches the marker without `.ignore` and not with it: T1 and T2 write `.ignore` (`*`) when they create `lane-reports/`. Bash `grep -r` stays a named hole.
  - Grep is listed and reaches the marker either way: no `.ignore` is written, and the ancestor search is named as a hole (D5).
  - Grep is not listed: no `.ignore` is written, because `grep -r` ignores it. If `rg` honours it, the reach is narrowed for `rg` alone, which does not change the decision. The Bash ancestor search (`grep -r`, `rg`) is named in D5, the hook and the skill text as the main hole.
- Unexpected result: `agent_id` absent on a subagent's Read, Grep or Glob, or `agent_type` holding anything other than the role name with or without a prefix. Stop T3 and report it, because no scoping is then known to hold.

**completion_condition:**

- `lane_reports.py` exists with the directory name and a path-segment test, and the hook takes both from it.
- The hook decides as D5 states.
- `hooks.json` registers it.
- `check-lane-guard` passes and is in the CI matrix.
- `configuration.md` (en and ko) has the hook's row and names its holes, and its `runs/` row mentions `lane-reports/`.

`check-lane-guard` builds payloads the way `check-waiver-lock` does. Each case must assert as follows.

Refused (exit 2, stderr names the reason):

- for each of `kein:architect`, `kein:critic`, `kein:code-reviewer`, `kein:verifier`, `kein:explore`, `Explore` and `general-purpose`, a Read of `<runs>/ralplan/r/lane-reports/round-1/critic@claude.json`;
- Grep with that directory as `path`, and Grep with `glob` `**/lane-reports/**`;
- Glob with `pattern` `.agents/kein/runs/*/lane-reports/**`;
- Bash `cat <that path>`, Bash `sh -c 'cat <that path>'`, and Bash `ocs state ralplan reopen-lane s.json --lane critic@claude`;
- an execute path `<runs>/execute/r/lane-reports/t-1/round-0/code-reviewer.json`, refused as well;
- a Read of `<state dir>/runs/ask/261205-120000-critic/response.txt`, and Bash `cat` of the same path.

Allowed (exit 0):

- the lead (no `agent_id`) on every one of those calls;
- a main session started with `--agent` (`agent_type` set, no `agent_id`);
- `kein:planner`, `kein:executor`, bare `planner` and bare `executor` on every one;
- a reviewer reading the plan, the run's `state.json` and `round-1-findings.json`;
- a reviewer's `ocs state ralplan file-report s.json --lane critic@claude <<'EOF'` whose heredoc body names a `lane-reports/` path;
- a reviewer's `grep -n "lane-reports" plugin/hooks/lane-guard.py`, which has no `/`-bounded segment;
- a reviewer's `cd lane-reports`, the named hole. The case pins the hole, so a later change that closes it shows up as a deliberate edit to this case;
- a reviewer reading `plugin/libexec/ocs-ask` or a path holding `runs` without `ask` right after it;
- an unparseable payload.

The allowed and refused halves together are the discrimination: a no-op hook fails every refused case, and a hook keyed on `agent_id` alone fails the planner and executor cases. The check also runs once under `/usr/bin/python3`, as `check-spawn-guard` does.

**verification_path:**

- `dev/kein-dev check-lane-guard` exits 0.
- `dev/kein-dev check-git-guard`, `dev/kein-dev check-spawn-guard` and `dev/kein-dev check-waiver-lock` exit 0 (`hooks.json` is shared).
- `claude plugin validate plugin --strict` exits 0.
- Live end to end, in a scratch repository holding a filed-looking file at `.agents/kein/runs/ralplan/x/lane-reports/round-1/critic@claude.json`: `claude -p --plugin-dir <this checkout's plugin> --model haiku` dispatches `kein:critic` to Read that file and `kein:planner` to Read it too. The critic's Read is refused with the guard's text, which the subagent transcript shows as a hook blocking error. The planner's Read returns the file. This is the only proof that the registered hook, not just the script, fires on a plugin role. The synthetic check cannot show it, and the owner's live sessions load `main`'s plugin, not this one.
- A reviewer reads the gate's recorded finding against the path taken.

**rationale:** First, because T1 and T2 write into the directory it guards and use its module. It is reviewable alone: hook, registration and check. Landing it first does not lock the session that executes this plan out of `lane-reports/`: that session loads the plugin from the `main` checkout, whose `hooks.json` has no lane guard until a release. This plan relies on that for its own execution. The live proof above therefore runs `--plugin-dir` against this checkout.

### T1 — ralplan lanes file their reports, and block, approve and fix read them

- **id:** `T1`
- **title:** ralplan lanes file their reports, and block, approve and fix read them
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `plugin/libexec/lib/lane_reports.py`, `dev/libexec/check-ralplan-state`, `plugin/skills/ralplan/SKILL.md`, `plugin/skills/ralplan/references/state-schema.md`, `plugin/skills/ralplan/references/review-contract.md`, `plugin/skills/ralplan/references/lanes.md`, `plugin/skills/fsd/references/decision-policy.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`, `docs/en/guides/cross-vendor.md`, `docs/ko/guides/cross-vendor.md`

Waits on T3's gate result (`.ignore`, and the alternate for the Planner's input).

**Gate — the lead's reading rule.**

- Claim: "open a report whose summary line shows a blocking finding; open another only for a reason you can name" should be a rule in `ralplan/SKILL.md`.
- Evidence method: run `/kein:deliberate` on the proposed sentence, with D3 and D6 as the context.
- Alternate path: a verdict against the rule. SKILL.md then says what the line carries and that a report's path goes to the Planner, and states no rule about opening.
- Unexpected result: a verdict that calls for a mechanism instead of a sentence, for example `approve` refusing until the lead has read a report. Stop T1's prose and report it. The state code in T1 proceeds.

**completion_condition:**

- `file-report`, `reopen-lane` and the D4 forms of `block`, `approve` and `fix` behave as D1 to D4 state, and `lane_reports.py` carries the test-only pause (D2).
- Every existing `check-ralplan-state` assertion holds unchanged except the help table and name list, which gain the two rows and the new usage tails. Each of those moved pins still fails when a row or flag is missing.
- The skill text says:
  - the package carries the exact `file-report` line with the state path written out, and says what to do on a refusal:
    - a shape or coherence refusal is fixed and re-filed;
    - a refusal naming `plan_sha256` is not fixed by changing the hash, nor by copying it from `state.json`. The lane makes the refusal its final message, and the lead re-dispatches;
  - the lane's final message is the summary line;
  - the lead reads lines, decides per the gate's verdict, and hands the Planner report paths;
  - `block`, `approve` and `fix` take filed reports, and `--deferrals` and `--fixed` refer by `<lane key>#<index>`;
  - Dispatch's "blindness holds by construction" sentence is replaced, because lanes now write to disk, and the hook is named a speed bump with D5's holes;
  - `lanes.md` gives D7's Codex filing and R4.2's limit.
- `decision-policy.md` lines 54 and 78 use the filed-report forms (`block` without `--findings`, `approve --deferrals`).
- The docs (en and ko) describe the filed-report flow in the ralplan sections of `workflows.md` and `skills.md`, and the Codex filing in `cross-vendor.md`.

`check-ralplan-state` gains a `# --- filed reports ---` block driving a real run. Each case must assert:

1. Filing.
   - A valid architect report on stdin exits 0 and prints exactly `architect@claude REVISE findings=1 blocking=0` and a newline.
   - The file lands at `<run>/lane-reports/round-1/architect@claude.json` with `lane` filled.
   - `state.json`'s bytes are unchanged.
2. Refusals, each exiting 1 and creating no file. Their stderr carries the validator's own words where one exists, checked by substring.
   - A finding with `blocking` `vibes`.
   - `BLOCK` with no ground ("returned BLOCK with no finding of its own naming a ground").
   - `PASS` with a finding.
   - A stale `plan_sha256`.
   - A lane key not in the roster.
   - A `deferral` in the input.
   - A run in `revising`.
   - A second filing for the same lane.
   - Two fenced blocks in `--file` input.
3. Reopen. `reopen-lane` leaves `architect@claude.superseded-1.json`, and a second filing then succeeds. `block` reads only the new one: its findings in state equal the new report's.
4. block.
   - With one blocking lane unfiled: refused, and the state is unchanged.
   - With both filed: exit 0, the state's findings equal the union in roster order, and `round-1-findings.json` holds the same.
   - `block --findings` with reports filed: refused.
5. approve over a deferral.
   - A `BLOCK` report approved with `--deferrals` naming `critic@claude#0` records that finding with its deferral and the lane's text unchanged.
   - A reference to `critic@claude#5`, or to a finding with no ground: refused.
   - On a `--planner lead` run, a deferral without `agreed_by`: refused, with `_validate_deferral`'s message.
6. fix. After an approval over a `REVISE` report, `fix --fixed architect@claude#0` moves that finding into `fixes`.
7. In-flight runs.
   - A round with nothing filed still blocks and approves from `--findings`, and a bare `approve` there still records `PASS` for every blocking lane with no findings. The existing bare `approve` calls (about lines 345, 392 and 507) pass unchanged.
   - A bare `block` with nothing filed is refused, with stderr holding `no lane has filed for round`.
   - `--deferrals` with nothing filed is refused, with stderr holding `none is filed for round`.
   - A bare `approve` with only the architect lane filed is refused, with stderr holding `critic@claude has not filed for round`.
8. Concurrency. Two `file-report` processes for the same lane run with `KEIN_LANE_REPORT_TEST_PAUSE=2`, the second started while the first is paused, so both have passed any existence check before either links. Exactly one report is left, exactly one process exits 0, and the other's stderr names the existing report. An implementation that checks for the file and then writes it fails this case.
9. Hook cross-check. A Read payload naming the path that case 1 wrote, from `kein:critic`, piped to `$KEIN_ROOT/hooks/lane-guard.py`, exits 2.
10. A Codex response from another run. A second ralplan run over a different plan gives a response whose `plan_sha256` is that run's hash. `file-report <first run> --lane critic@codex --file <that response>` exits 1, its stderr names the stale plan hash, and no file is created.

**verification_path:**

- `dev/kein-dev check-ralplan-state` exits 0.
- `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-hooks` exit 0 (fsd imports the ralplan module).
- `claude plugin validate plugin --strict` exits 0.
- A reviewer reads each changed skill line against `ocs state ralplan <command> --help`, and the Korean docs against the English diff.

**rationale:** The ralplan half needs no prerequisite plan, so it lands first, and its docs move with it, as AGENTS.md requires.

### T4 — The four reviewer roles say how to file

- **id:** `T4`
- **title:** the four reviewer roles say how to file
- **scope:** `agents/architect.md`, `agents/critic.md`, `agents/code-reviewer.md`, `agents/verifier.md`, `plugin/agents/`, `plugin/agents.json`

**completion_condition:**

- Each source carries D8's conditional instruction and names where it meets the role's read-only line.
- The instruction carries D8's refusal split: a shape or coherence refusal is fixed and re-filed, and a refusal naming the plan hash or the worktree fingerprint becomes the final message, with that value never changed or copied from `state.json`.
- The instruction names no model and no workflow vocabulary, as the roles already apply "the caller's invocation-specific ... output shape".
- `plugin/agents/` is re-rendered with no other drift.

**verification_path:**

- `dev/kein-dev render-agents`, then `dev/kein-dev check-agents` exits 0.
- `git diff --stat -- plugin/agents.json` shows no change, since descriptions do not move.
- `claude plugin validate plugin --strict` exits 0.
- A reviewer reads each added sentence against `plugin/prompts/standing-prompt.md`'s rules, in particular "Can it bind?" and "Point at the collision". Under "Can it bind?" the reviewer checks the stale-binding half by name. Copying the hash or fingerprint from `state.json` is a real choice the lane has, since it can read that file, and the sentence must forbid it plainly enough that a lane meeting the refusal stops rather than re-files.

**rationale:** Independent of the state code. The sentence is conditional and inert until a package names a command. It is a separate review question, the role prompts, from the state machine.

### T5 — toss --execute refuses a plan whose ralplan run is not approved

- **id:** `T5`
- **title:** toss --execute refuses a plan whose ralplan run is not approved
- **scope:** `plugin/skills/ralplan/scripts/state.py`, `plugin/skills/ralplan/references/state-schema.md`, `plugin/skills/toss/scripts/toss.sh`, `plugin/skills/toss/SKILL.md`, `plugin/skills/fsd/scripts/state.py`, `dev/libexec/check-ralplan-state`, `dev/libexec/check-fsd-state`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`

**completion_condition:**

- `abort` writes the receipt's `plan` as D9 states, and `validate_state` admits it.
- `approved` behaves as D9 states, and `toss.sh` refuses as D9 states.
- `_slice_plan_path` returns `None` for an aborted child only. It still names the plan of a live or a completed child.
- `state-schema.md` describes the aborted receipt's `plan`, and that a receipt from before it has none.
- The help table in `check-ralplan-state` gains its row.
- `toss/SKILL.md` and the toss sections of `skills.md` (en and ko) say three things: `--execute` refuses an unapproved ralplan run, the refusal names the run, and an aborted receipt written before this change is not seen.

Pins that move in `check-ralplan-state`: the aborted receipts it builds (`receipts (aborted receipt)` near line 356, and the `abort-terminal` and `hand-receipts` fixtures) now carry `plan`. Their `lifecycle` and `flow` assertions stay. The hand-written aborted receipt is accepted both with `plan` and without it, so dropping either acceptance fails.

New cases in `check-ralplan-state`:

1. Aborted receipt shape:
   - `abort` on a reviewing run writes `plan.path` equal to the state's and `plan.review_sha256` equal to the state's;
   - a hand-written aborted receipt whose `plan` carries `artifact_sha256` too, or no `path`, is refused by `checkpoint`.
2. `approved`:
   - no run naming the plan → 0;
   - the only run naming the plan is aborted → 1, naming `aborted`;
   - an aborted receipt with no `plan` (the pre-change shape) beside no other run → 0;
   - latest terminal receipt completed at the current review hash → 0;
   - the same after only the `Status` line changed → 0;
   - after a body edit → 1, naming the run and the changed text;
   - a live run beside an older completed receipt → 1, naming `active`;
   - an aborted receipt later than a completed one → 1;
   - a completed receipt later than an aborted one → 0;
   - two runs started with explicit paths whose ids sort the other way from their receipt stamps: ordered by the stamps;
   - a plan reached through a symlinked directory → resolves to the same run.
3. `toss.sh`, with `PATH` led by a stub `orca` that records any call in a marker file and exits 1, and `KEIN_STATE_ROOT` on a scratch git repository:
   - `--execute` over an active run's plan exits 2, stderr names the run, and the marker file is absent, so no Orca call was made;
   - `--execute` over an approved plan exits 1 with the Orca `down` advice, so it passed the gate and stopped at the stub;
   - `--fsd` over the active run's plan also reaches the stub, because the gate is `--execute` only;
  - `--execute` over a plan whose only run is aborted exits 2, and the marker file is absent.

New case in `check-fsd-state`, in the `chain-continue` section, which drives slices whose earlier receipts `_slice_plan_path` reads: a slice whose joined ralplan child is aborted, with `plan` now on its receipt, reports no plan for that slice (`_slice_plan_path` is `None`). Beside it:

- a current slice whose joined ralplan child is live (nonterminal) still has its plan named by `ocs state fsd report`, exactly as before this change, so a `completed`-only guard fails this case;
- the completed-child case still reports the plan.

**verification_path:**

- `dev/kein-dev check-ralplan-state` exits 0.
- `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-hooks` exit 0 (fsd reads ralplan receipts, and its checks build aborted ones).
- `sh -n plugin/skills/toss/scripts/toss.sh` exits 0.
- `claude plugin validate plugin --strict` exits 0.

**rationale:** R5.5 holds with or without the follow-up's trigger. The receipt change belongs here because `approved` is its only reader that needs it. It shares `state.py`, `state-schema.md` and the check with T1, so it follows it.

### T2 — execute lanes file their reports, and review reads them

- **id:** `T2`
- **title:** execute lanes file their reports, and review reads them
- **scope:** `plugin/skills/execute/scripts/state.py`, `plugin/libexec/lib/lane_reports.py`, `dev/libexec/check-execute-state`, `plugin/skills/execute/SKILL.md`, `plugin/skills/execute/references/state-schema.md`, `plugin/skills/execute/references/review-contract.md`, `plugin/skills/execute/references/lanes.md`, `docs/en/reference/skills.md`, `docs/ko/reference/skills.md`, `docs/en/guides/workflows.md`, `docs/ko/guides/workflows.md`, `docs/en/guides/cross-vendor.md`, `docs/ko/guides/cross-vendor.md`

**Gate — both prerequisite plans have landed.**

- Claim: `execute-default-run-path.md` T1 to T3 and `state-output-economy.md` T1 to T3 are on `dev`.
- Evidence method:
  - `grep -n '"default-run-path"\|"refusal-text"' dev/libexec/check-execute-state` prints both `SECTIONS` rows;
  - `dev/kein-dev check-execute-state --only default-run-path,refusal-text,legacy-commands` exits 0;
  - `grep -n 'execute --help 2>&1' plugin/skills/execute/SKILL.md` prints nothing.
- Alternate path: none planned. T2's grammar, output and help pins are built on theirs.
- Unexpected result: any of the three fails. Stop and report it. Do not start T2.

T2 relies on these outputs of the prerequisites, and touches none of their scope beyond adding its own commands:

- The optional leading `[state.json]` and its `.json` operand rule (`execute-default-run-path.md` D3), which `file-report` and `reopen-lane` take as every per-run command does.
- The refusal formatter, with each message once, `(xN)` and `next:` lines (`state-output-economy.md` D1). Every new refusal goes through it, and two get a `next:` line, under the same rule as that plan's D2 (a condition on the inputs that always refuses):
  - a stale `worktree_fingerprint` ("the tree moved since submit; re-dispatch the lane over the current round");
  - `review --lanes` with reports filed ("drop --lanes; the filed reports are this round's lanes").
- Quiet success (`state-output-economy.md` D3), including its pathless exception (its line 80: a pathless success prints the resolved state path, one line).
  - `reopen-lane` and `review` follow D3 and line 80 as they stand. Explicit form: empty stdout. Pathless form: the resolved state path and a newline.
  - `file-report` is a named exception to both. In either form, stdout is its summary line and nothing else, and the resolved path is not printed. The line is the lane's final message, so a path line would have to be stripped by every lane, and the lead names the run in the package it wrote.
- The help index: rows of at most 72 characters, and the 1,500-byte bound on top-level `--help`.

**completion_condition:**

- `file-report`, `reopen-lane` and the D4 form of `review` behave as D1 to D4 state.
- Every existing section passes. The pins that move are named below, and each still fails when its behaviour breaks.
- The skill text says the same things as T1's for execute, and that the lead passes `review --roles` with the roles it dispatched.
- The package text carries the same refusal split as T1's:
  - a shape or coherence refusal is fixed and re-filed;
  - a refusal naming the worktree fingerprint is not fixed by changing it, nor by copying it from `state.json`. The lane makes the refusal its final message, and the lead re-dispatches over the current round.
- It applies T1's gate verdict unchanged, and states that `reconfirm` and final-audit lanes still return their text (Open Questions).
- The docs (en and ko) describe it in the execute sections.

Pins that move in `check-execute-state`:

- `EXECUTE_HELP`:
  - `review`'s usage tail moves from `--lanes LANES` to the optional group with `--roles`, `--fixed` and `--carried`, and its `--lanes` help string stays;
  - new rows and tails for `file-report` and `reopen-lane`;
  - `legacy-commands` still requires exactly the listed rows and the 1,500-byte bound, under both interpreters.
- `default-run-path` case 3 (the sibling's): `file-report` and `reopen-lane` join its pathless list. `reopen-lane`'s expectation is the line-80 rule. `file-report`'s is the summary line alone in both forms, so it is listed as the exception. The pin fails if `file-report` prints the resolved path, or `reopen-lane` prints anything but it.
- No other pin moves. Every existing `review` call passes `--lanes` with nothing filed.

A new standalone section `lane-reports` builds its own repository and asserts:

1. Filing.
   - A valid code-reviewer report exits 0 with stdout exactly `code-reviewer REVISE critical=0/0 important=1/0 minor=0/0` and a newline.
   - The file lands at `<run>/lane-reports/t-1/round-0/code-reviewer.json`.
   - The state's bytes and the task's fingerprint are unchanged.
   - A task id `api/auth` files to one encoded component.
2. Refusals, each creating no file and carrying the shared validator's substring:
   - a confidence of `high` ("a rung from 1 to 5");
   - a `severity` of `high` ("severity is invalid", from `_validate_findings`);
   - an empty `claim` ("requires non-empty claim", from `_validate_findings`);
   - an `instruction:` citation of a missing file;
   - a `blocks` clause that is not in the completion condition;
   - `PASS` with a finding;
   - a stale fingerprint (with its `next:` line);
   - a task in `implementing`;
   - the role `lead`;
   - `fixed` or `carried_because` in the input;
   - a second filing;
   - `kein:code-reviewer` after `code-reviewer`, refused by the normalized name.
3. `review <task> --roles ...` without `--lanes`:
   - `--roles code-reviewer,verifier` with both filed (one `REVISE`, one `PASS`): accepts, with the verdicts and findings equal to what the same two entries in a `--lanes` file give on a twin run. Compare the saved states with the timestamps masked.
   - `--roles code-reviewer` with a filed `BLOCK`: opens round 1 with the findings.
   - `--roles code-reviewer,verifier` with only `code-reviewer` filed: refused, with stderr holding `verifier was dispatched and has not filed`, and the state unchanged.
   - `--roles code-reviewer` with `verifier` also filed: refused, with stderr holding `verifier filed for t-1 round 0 and is not in --roles`, and the state unchanged.
   - `--roles kein:code-reviewer` over a `code-reviewer` filing: accepted, since the names are normalized.
   - No `--lanes` and no `--roles`: refused.
   - `--roles` with nothing filed: refused, with a `next:` line.
   - `--lanes` with reports filed: refused.
4. Dispositions.
   - `--fixed code-reviewer#0` with `--verification` moves the finding to `acceptance.fixed`.
   - `--carried code-reviewer#0=reason` sets `carried_because`.
   - An unknown index: refused.
5. Primed. `--primed` records `fresh: false`. The `primed-acceptance` rules then decide, as they do for a typed file.
6. Pathless and explicit stdout.
   - `file-report t-1 --role code-reviewer` (pathless) files to the resolved run, and its stdout is exactly the summary line and a newline. The explicit form prints the same bytes.
   - `reopen-lane t-1 --role code-reviewer` (pathless) prints exactly the resolved state path and a newline. The explicit form prints nothing.
   - `review t-1 --roles code-reviewer` (pathless) prints exactly the resolved state path and a newline. The explicit form prints nothing.
7. Concurrency, as T1's case 8, with `KEIN_LANE_REPORT_TEST_PAUSE`. The hook cross-check, as T1's case 9.
8. A Codex response from another run. A response whose `worktree_fingerprint` belongs to another run's task is refused as stale, with its `next:` line, and no file is created.

**verification_path:**

- `dev/kein-dev check-execute-state --only lane-reports,legacy-commands,review-routes,primed-acceptance,default-run-path` exits 0.
- `dev/kein-dev check-execute-state` exits 0, then `dev/kein-dev check-fsd-state`, `dev/kein-dev check-fsd-flow` and `dev/kein-dev check-fsd-hooks` exit 0 (fsd imports execute helpers).
- `KEIN_ROOT=$PWD/plugin /usr/bin/python3 dev/libexec/check-execute-state --only legacy-commands` exits 0.
- `claude plugin validate plugin --strict` exits 0.

**rationale:** Last, because its grammar, output and pins sit on the two prerequisite plans. Its docs move with it.

## What this gives the R5 follow-up

The follow-up covers R5.1 to R5.4: the trigger, the board, the batched questions and the scope-overlap check. It is not planned here. This plan gives it:

- **A per-lane progress signal without reading content.** A board can show "filed n of m" for a run by listing `lane-reports/round-<N>/`, and carry each lane's summary line, which is all the lead reads.
- **No contention between runs.** Filing writes no state, and each run's reports sit under its own directory. Several ralplan runs' lanes can be in flight from one lead.
- **Blindness that holds across runs.** The guard refuses every `lane-reports/` path, whichever run it belongs to.
- **The approval query.** `ocs state ralplan approved <plan>` is R5.4's "must be completed (approved)" precondition and what `toss --execute` already enforces.
- **A small lead context per round.** References (`<lane>#<index>`) replace re-typed findings, which is what makes several concurrent runs affordable.

## Pre-mortem

- **S1: the guard protects nothing in a real session.** `agent_type` differs from what it keys on, or the directory name drifts between the hook and the writers. Caught by: T3's gate, and T1 and T2's hook cross-check cases. Prevented by: one module holds the directory name, and the hook imports it. Acts on: `lane-guard.py` reads `REPORTS_DIR` and the segment test from `plugin/libexec/lib/lane_reports.py` by path, and the writers in both state scripts take the same names from it. Residual: the D5 holes and Codex lanes, stated in the skill text.
- **S2: the lead approves over a blocking finding it never opened.** Caught by: T1's case 5 (a ground without a deferral is refused) and the gate on the reading rule. Prevented by: `_validate_deferral`, which still requires a written `reason` and `caught_by` naming that finding by reference. Acts on: `approve` resolves each `--deferrals` reference into the filed finding before validation. Residual: a deferral written without reading the report, as today.
- **S3: a lane's report is overwritten.** A second filing, a race, or a reviewer reopening its own lane replaces a `BLOCK`. Caught by: T1 cases 2, 3 and 8, T2 cases 2 and 7, and T3's `reopen-lane` refusal. Prevented by: the no-clobber `os.link` write and the superseded rename. Acts on: `lane_reports.py` links the temporary file to the derived name and renames an existing one to `.superseded-<k>.json` only through `reopen-lane`. Residual: a lane that spells `reopen-lane` so the shell assembles it at run time.
- **S4: runs in flight, or fsd's round-5 exit, break.** Caught by: T1 case 7, the unchanged existing assertions in both checks, and the three fsd checks. Prevented by: `--findings` and `--lanes` stay the path for any round with nothing filed. Acts on: `block`, `approve` and `review` branch on whether the round's report directory holds a current report. Residual: None.
- **S5: toss lets through a plan whose ralplan run was not approved.** Caught by: T5 cases 2 and 3 (an only-aborted run, a live run beside an older approval, an approval over a changed text). Prevented by: `approved`, run by `toss.sh` before any Orca call. Acts on: it reads every ralplan state and receipt under the run root, matches `plan.path` by `realpath` (an aborted receipt now carries one), and orders terminal receipts by their required stamps. Residual: an aborted receipt written before T5 has no `plan` and is not seen; a ralplan run kept under another checkout's state directory is not seen.
- **S6: the guard on `dev` is taken as proof that live sessions are guarded, or it locks the executing session out.** Caught by: T3's live `claude -p --plugin-dir` step, which loads this checkout's plugin explicitly. Prevented by: None, as a choice. Live sessions load `main`'s plugin, so nothing on `dev` reaches them before a release. Acts on: the release that fast-forwards `main` is what arms the guard in live sessions. Residual: until that release, lanes in live sessions run unguarded, as they do today. The session executing this plan is not refused by its own T3.

## ADR

- **Decision:** lanes file through per-workflow state subcommands that share one helper module. Filing writes only the report file. Consumers read the round's directory, and the lead adds dispositions by reference. A hooks.json PreToolUse hook allows only the Planner and the executor among subagents to name the directory. The lead files Codex responses. `toss --execute` asks ralplan whether the plan is approved.
- **Drivers:** the lead's context per round; runs in flight and fsd keep working; concurrency across lanes and runs.
- **Alternatives considered:**
  - Lanes write their findings into `state.json`. Rejected: concurrent writers on an unlocked ralplan `_commit`, and reports would sit in the one file every lane is told it may read.
  - One top-level `ocs lane-report` for both workflows. Rejected: R1.3 needs each workflow's own validators, which live in each state script.
  - A frontmatter hook per reviewer role. Rejected: plugin subagents ignore it.
  - A reviewer deny-list. Rejected: it leaves lookups open.
  - `ocs ask` filing Codex responses. Rejected: D7.
- **Why chosen:** it reuses each workflow's validators unchanged, so R1.3 holds by construction; it keeps the lead's input to a line per lane; and it keeps every existing invocation working.
- **Consequences:**
  - Two new subcommands per workflow, plus `approved` in ralplan.
  - An aborted ralplan receipt now names its plan.
  - `execute review` without a lanes file takes `--roles`.
  - `--findings` and `--lanes` become the in-flight path.
  - Every Read, Grep, Glob and Bash call in every session starts one more Python process, which exits at once without `agent_id`.
  - Filed reports accumulate under `runs/`, which is transient.
- **Follow-ups:**
  - The R5 plan.
  - `reconfirm` and final-audit filing.
  - `.agents/docs/skills/ralplan/open.md`'s "re-recording a lane's ground as `blocking: null`" entry: a filed round now refuses `--findings`. Its reopen condition should be revisited when that entry is next read.

## Open Questions

- **Should `reconfirm` lanes and final-audit passes file too?** Final-audit passes are among the largest reports. They have no `reviewing` task to bind to, and `final_audit` verdicts enter through a hand-written checkpoint. They need their own binding (final fingerprint, pass number), which is a separate change.
- **Should `approve` record an advisory lane's verdict from its filed report, instead of only through `--verdict`?** Left as today so that the approval rules do not move. It matters for the board, which would otherwise show an advisory lane as unset.
- **Should `plugin/prompts/worker.md` list the lane guard among the hook-enforced limits?** Left out because only reviewers meet it, and its refusal says what to do. Revisit if a transcript shows a lane losing a turn to it.
