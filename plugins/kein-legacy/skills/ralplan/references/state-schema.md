# RALPLAN State Schema

## Nonterminal state

Active, blocked, and interrupted state uses exactly these top-level fields:

```json
{
  "schema_version": 1,
  "workflow": "ralplan",
  "run_id": "260802-120000-boundary",
  "lifecycle": "active",
  "working_directory": "/absolute/target",
  "repository": "/absolute/repository",
  "input": {
    "reference": "/absolute/requirements.md",
    "summary": "Implement the bounded boundary behavior.",
    "sha256": "<64 lowercase hex characters>"
  },
  "plan": {
    "path": "/absolute/target/.agents/kein/plans/boundary.md",
    "artifact_sha256": "<exact file hash>",
    "review_sha256": "<hash excluding the Status line and the routing lines>",
    "status": "Draft"
  },
  "phase": "drafted",
  "round": 0,
  "verdicts": {"architect@claude": null, "critic@claude": null},
  "findings": [],
  "closure": [],
  "next_action": "dispatch round 1 fresh reviewers"
}
```

`primed`, `max_rounds`, `planner` (set by the start flags), `primed_from` (written by `open --primed`), `review_waiver` (written by `approve --waive-review`), `fixes` (written by `fix`) and `flow` are present only when used. `review_waiver` is `{reason}`, the owner's waiver of the review of the fix that follows the approval; it is written once, opening the next round drops it, `checkpoint` cannot write it, a hook opens the flag only in a turn the owner started with `/kein-legacy:cancel --complete`, and under `planner: "lead"` it is what lets `fix` run. `open --primed` turns priming on from the round it opens, never on round 1 and never off, and records that round as `primed_from`; a run started `--primed` has none. Both are carried into the completed receipt. `planner` is present only as `lead`, fixed for the run and carried into the completed receipt; `--planner codex` is not recorded.

`start` records the current directory as `working_directory` and `repository` unless `--working-directory` or `--repository` is given; neither can change afterwards. It stores `plan.path` absolute.

`flow` is `{run, stage, input}`, written by `start` when a nonterminal fsd run for the worktree sits in the `fsd` directory beside the run root: its run id, `"ralplan"`, and `--input` as an absolute path or null. `--flow <fsd state.json>` names the run instead and `--no-flow` joins none. Every receipt keeps it.

`--input` names the file `reconcile` re-hashes on resume and fsd's seam compares (without it, `records no input`). Name a file that already held the requirements: one written for the run shows only that the lead's own text did not change, and no lane reviews the lead.

Each key of `verdicts` is a lane, `<role>@<vendor>`, with `:advisory` appended for a lane that reports without gating approval: `architect@claude`, `critic@codex:advisory`.

A finding has `lane` (a roster key), `claim`, `evidence`, `impact`, `required_correction` and `blocking`, which is `null` or one of `scope`, `architecture`, `acceptance semantics`, `safety`, `evidence gate paths`. A finding that names a ground refuses approval unless the lead defers it with `deferral`, exactly `reason` and `caught_by`. In a lead-authored run (`planner` is `lead`), the deferral of a blocking lane's finding also carries `agreed_by`, exactly `lane` (the finding's own) and `answer` (that lane's non-empty one-line agreement), while an advisory lane's deferral does not. A closure entry has `lane`, `finding`, `disposition` (one of `CLOSED`, `PARTIAL`, `NOT CLOSED`, `REWORDED-ONLY`) and `evidence`. A `--findings` or `--closure` file is a JSON array of these.

Allowed nonterminal phases are `initializing`, `drafting`, `drafted`, `reviewing`, `revising`, `gathering_evidence`, `blocked`, and `interrupted`. Use the closest current activity; put the operationally exact continuation in `next_action`.

## Driving the run

```sh
ocs state ralplan validate-plan <plan.md>       # the artifact's shape alone
ocs state ralplan reconcile <state.json>         # recompute the hashes on disk and print the exact next action, as one JSON line
ocs state ralplan checkpoint <state.json> <candidate.json>  # promote a hand-authored state for a shape no command writes
ocs state ralplan start   --run-root <run-root> --slug <slug> --plan <path> --summary <text> --lanes architect@claude,critic@claude [--input <path>] [--primed] [--max-rounds <n>] [--planner lead | --lead] [--flow <fsd state.json> | --no-flow]
ocs state ralplan open    <state.json> [--lanes <roster>] [--max-rounds <higher>] [--primed] # the next official round; a blocking role may change vendor here
ocs state ralplan file-report  <state.json> --lane <lane key> [--file <path>]  # a review lane files its report; prints one summary line
ocs state ralplan reopen-lane  <state.json> --lane <lane key>                  # move that lane's report aside so it can file again
ocs state ralplan block   <state.json> [--findings <file>]  # the round's consolidated findings; omitted, the round's filed reports
ocs state ralplan revised <state.json> [--closure <file>] # Planner's revision landed; clears the findings, and the closure unless --closure is given
ocs state ralplan approve <state.json> [--findings <file> | --deferrals <file>] [--verdict <lane>=<verdict>] [--waive-review <reason>] # every blocking lane answered this hash and the plan's Status reads Approved; the last flag only in a turn the owner opened with /kein-legacy:cancel --complete
ocs state ralplan fix     <state.json> (--findings <file> | --fixed <lane key>#<index> [--fixed ...])  # after approval: REVISE findings corrected in the text, no new round
ocs state ralplan close   <state.json>                    # compact to the receipt
ocs state ralplan abort   <state.json> --reason <text>
ocs state ralplan amend   <state.json> --reason <text> [--before <file>]  # after close: a mechanical edit to the approved plan, recorded with its texts and diff
ocs state ralplan header-line <plan.md> <key> [<value>] [--get]  # write, replace or delete a routing line (report-to, fsd-flags, toss-then) above the first `## ` heading without moving the review hash; --get prints it
ocs state ralplan approved <plan.md> [--run-root <run-root>]  # exit 0 when the plan's latest run approved its current text or no run names the plan, else exit 1 with one line naming the run that stands in the way; changes no run state
```

`header-line` is the one writer of the routing lines toss puts above a document's first `## ` heading (`report-to:`, `fsd-flags:`, `toss-then:`): they route a run and are not plan content, so `review_text` leaves each whole line out of `review_sha256` wherever it stands above that heading, and a line of those keys below it stays hashed. A write replaces the key's first line in place and deletes any further ones, or inserts `<key>: <value>` directly after the header's last non-blank line, touching no blank line, so the review hash does not move; no value deletes the key's lines, and `--get` prints the first line's value (empty when there is none) and writes nothing. A document with no `## ` heading is all header. `ocs report-back <document> --status <word> --body-file <file>` reads the `report-to:` line with `--get` and sends the report there, and sends nothing, exiting 0, when the document has none.

`approved` reads each `state.json` under the run root by its bytes. A run root or a state whose bytes cannot be read is refused; a state whose bytes do not parse as a JSON object is refused only when they hold the plan's file name (raw or as JSON escapes it) and is otherwise skipped with a notice on stderr, `<state> cannot be parsed and does not mention <file name>; skipped`; a state that parses and fails validation is refused only when it names the plan.

`approved` rules on the plan by one receipt, the latest terminal one by its own stamp, an aborted receipt winning a tie, and it must be `completed` at the plan's current review hash. An aborted receipt that carries `unreviewed` is passed over while any other terminal receipt exists: no lane read that run, so an earlier approval stands. When every terminal receipt is such an abort, the latest of them decides and refuses as an aborted run does. One function, `decisive_receipt`, makes that choice, and `approved` and `ocs state paralplan` both call it.

`<run-root>` is the output of `ocs state-dir runs/ralplan`. `start` mints `<run-root>/<YYMMDD-HHMMSS>-<slug>/state.json` and prints that path; every later command takes it, and a lead that lost it finds it in that directory. The round is the state's own count, advanced by `open`; both hashes and `Status` are read from the plan, never supplied.

`--next <text>` overrides `next_action` on every command above but `close` and `abort`.

The run directory also holds files that are not state. `block` writes `round-<n>-plan.md` and `round-<n>-findings.json` for the round it blocked, and the lead may write `round-<n>-briefing.md` beside them: a change summary for a primed lane, per finding of round `n` what was wrong, what changed and where, handed over as history with the other two and never worded as what to check (`review-contract.md`, Revision and closure). It is the lead's file, so no command writes, reads or validates it, and a run without it is not incomplete.

## Filed reports

A review lane files its report with `file-report`, which validates it with the checks `block` and `approve` run, writes it to `<run dir>/lane-reports/round-<N>/<lane key>.json` (the key encoded as one path component, `%3A` for `:`), and prints one line, `<lane key> <VERDICT> findings=<n> blocking=<b>`. It reads `state.json` to check the phase, the roster and the review hash, and writes nothing to it. The input is exactly one JSON object, or text holding exactly one fenced `json` block, which is how a Codex response arrives:

```json
{"verdict": "PASS|REVISE|BLOCK", "plan_sha256": "<review hash from the package>",
 "findings": [{"claim": "", "evidence": "", "impact": "", "required_correction": "", "blocking": null}],
 "uncertainty": ["<string>"]}
```

The command fills each finding's `lane`. It refuses a report that is not in the `reviewing` phase, a lane outside the roster, a `plan_sha256` other than the state's current review hash, a `deferral` in a finding, any finding the validators refuse, a verdict that disagrees with its findings, and a second report for the same lane and round. `reopen-lane` renames the current report to `<name>.superseded-<k>.json`, and a superseded file is read by nothing.

A round whose directory holds a current report is a filed round. `block` and `approve` then take its reports, in roster order, with `lane` on each finding: every blocking lane must have filed, each report must carry this round's review hash, and `--findings` is refused. `approve --deferrals` is `[{"finding": "<lane key>#<index>", "reason": "", "caught_by": ""}]`, with `agreed_by` `{lane, answer}` exactly where a deferral needs it, and the index counts from 0 within that lane's findings. `fix --fixed <lane key>#<index>` refers to the approving round's reports the same way. A round with nothing filed takes `--findings`, and a bare `approve` there records `PASS` for every blocking lane.

`approve` reads `Status` from the plan and refuses, before writing anything, when it does not read `Approved`, naming the fix: set `Status: Approved — ...` first. `reconcile` therefore never offers the receipt over a plan that is not Approved, since only `approve` and `fix` write that next action. A second `approve` on the same round and review hash restates the approval until a `fix` is recorded, replacing the verdicts and the findings together. `--verdict <lane>=<verdict>` overrides one lane and is the only way to record an advisory lane, which is otherwise left unset.

`revised` rewrites `closure` on every call, and an approved state refuses any closure entry but `CLOSED`, so a non-`CLOSED` one is cleared by setting `Status` back to `In Review` and running `revised` without `--closure`, then `open` for a fresh round before approving again. `fix --findings` (or `--fixed`) takes the `REVISE` entries exactly as `approve` recorded them, with no ground and no deferral. `fix` is refused on a run whose `planner` is `lead`, and a lead-mode state or receipt carrying `fixes` is invalid: a lead-authored plan carries no fixes, so its `REVISE` findings stand as `approve` recorded them.

`amend` follows `close`, on the receipt that decides the plan, with the plan's `Status` still reading `Approved`. It moves the receipt's `plan.review_sha256` and `plan.artifact_sha256` to the text on disk and appends `{at, reason, from, to}` to `amendments`, a list that is present only when an amendment was recorded. The chain reads from what the lanes read to what is on disk: the approvals' hash, then `fixes[0].from` to `fixes[-1].to`, then `amendments[0].from` to `amendments[-1].to`, which is `plan.review_sha256`. `amend` writes `<run dir>/amendments/<k>-before.md`, `<k>-after.md` and `<k>.diff` for the k-th entry and prints the diff's path and its `+<added> -<removed>` counts. `close` writes `<run dir>/approved-plan.md`, the text the receipt vouches for, and that is the before text of the first `amend`; the later ones read the previous `<k-1>-after.md`. A copy that is missing, or whose review hash is not the receipt's current one, is skipped, and `--before <file>` supplies the text instead and is then the only source, checked against the same hash. The Status line is not an amendment: the review hash leaves it out, so `amend` refuses a Status-only change. It also refuses an aborted or live run, a `planner: lead` run, a blank reason, a receipt that does not decide the plan, and a Status other than `Approved`. A `checkpoint` that appends an amendment is held to the same evidence, files and standing as `amend`, and no other transition leaves a terminal receipt.

What counts as an amendment is an edit that changes no decision, scope entry, task, acceptance criterion or evidence claim, once the lead has read its diff. A citation repointed to where the same text now lives is one; a scope path is not, because the toss and execute gates read it. `fix` is the correction before `close` and `amend` the one after. A run is not opened to re-review such an edit: `start` requires the `Status` line to read `Draft`, so opening one means setting it there, and `abort` leaves it there. An aborted run no lane filed on leaves the earlier approval standing, so set the `Status` line back to the one in that approval's `approved-plan.md`, and `amend` too if the text also changed.

`close` compacts an approved run to a `completed` receipt (plan hashes, `approvals`, the findings the plan stands over, `round`, and `fixes`/`primed`/`primed_from`/`planner`/`review_waiver` when present); `abort` compacts to an `aborted` receipt, which carries `plan`, exactly `path` and `review_sha256` copied from the state it compacts (`flow` too when present), and `unreviewed: true` when no lane reviewed the run: every verdict is null and `findings` and `closure` are empty in the state, the run directory holds no `round-<n>-findings.json`, and its `lane-reports/` holds no file at all, a superseded one included. `abort` derives the flag from that evidence, and `checkpoint` is refused the flag when the state it replaces or the run directory shows a review; a hand `checkpoint` that first clears the recorded verdicts of an approval with nothing filed is the lead's own act and is not caught. The key is present only as `true`. `file-report` and every route to an aborted receipt hold an `flock` on the run directory while they read the state and write, so a lane that read the live state cannot link its report after `abort` found the run unreviewed. A receipt aborted before `unreviewed` existed has none and still supersedes an earlier approval. A receipt written before `plan` was added has none, and `approved` does not see it. Neither is hand-written, and a receipt takes no further transition, except that a completed one takes `amend`.

`checkpoint <state.json> <candidate.json>` promotes a hand-authored state for a shape no command writes (`interrupted`, `gathering_evidence`). It leaves the candidate file behind, so delete it once it succeeds.

`validate-plan <plan.md>` checks the artifact's shape alone. `reconcile <state.json>` recomputes the plan and input hashes against the files on disk and returns the exact next action; run it before every resume and after compaction.
