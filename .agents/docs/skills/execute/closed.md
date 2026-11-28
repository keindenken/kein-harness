# `execute`: what has closed

Items moved out of `.agents/docs/skills/execute/open.md` once closed, kept verbatim with a note on what closed them.

## A dispatched worker sometimes invokes `/kein:execute` itself

Closed 2026-09-26: `plugin/hooks/spawn-guard.py`, a PreToolUse hook, refuses a subagent's `Agent`/`Task` call for any type but a lookup role, its `Skill` call for the kein skills that dispatch workers, `Workflow`, and `ocs team`/`ocs ask`; the lead prompt's prose rule was removed with it. `disallowedTools: Skill` in role frontmatter was not used because it blocks every skill, including the reference skills roles such as `designer` load, and does not reach built-in subagent types. Left uncovered, by design or by reach: `SendMessage` to a worker that already exists (also how siblings coordinate), anything a worker on another vendor does, since no Claude hook runs there; and a worker starting an agent through another CLI (`claude -p`, `codex exec`, `orca`), which nothing in a worker's context suggests and which a measurement probe legitimately runs. A kein skill is refused unless `spawn-guard.py` lists it as non-dispatching, and `kein-dev bump-version` refuses to release while a skill sits in neither list.

Seen rarely, reported by the owner 2026-09-26: a subagent `execute` spawned — `executor` or another lane — called the `execute` skill on its own task and started putting its own work through review. The lead prompt's "workers do not spawn writers" says in its own words that nothing in the harness enforces it; the brief is the only place it exists, and a worker's skill listing still shows `kein:execute`, whose description ("a bounded code change … carried through implementation, verification, independent review") matches the task the worker was just handed.

No trace of an occurrence has been archived, so neither the frequency nor what in the brief preceded it is known. Candidates to weigh with `/kein:deliberate` once one is captured: a line in `execute`'s worker brief, a role-level refusal in `agents/*.md`, or a mechanism — a `PreToolUse` hook on `Skill` that refuses `kein:execute` (and the other orchestrating skills) outside the lead session. The hook is the only one that does not rely on the worker reading a sentence, which is the failure being described.

## One worktree admits one run, and that was never a bar to parallelism

Closed 2026-09-26: recorded as an explanatory record rather than open work — the section's own last line already says nothing here needs changing.

The sentence this section was written about is gone from `SKILL.md`, and so is the last prose that described the ledger as serial: 2da9b80 made disjoint scopes concurrent, and the 2026-09-23 run removed "Then advance serially." along with it. What the prose used to say badly, the mechanism says exactly, and the mechanism is what remains.

The rule that survives is about runs, not tasks: taking tasks out of *one* run's ledger and scattering them across worktrees is what nothing supports. N briefs producing N runs in N worktrees was always the shape it permitted.

The prose is one half of a mechanism. `scripts/state.py` takes an exclusive `flock` on `<tmp>/kein-execute-<uid>/<sha256 of the canonical worktree>.lock`, and `canonical_worktree()` computes that key from `git rev-parse --show-toplevel` — the worktree's own root. It also computes `--git-common-dir` and does **not** use it for the lock. So two worktrees of one repository take two different locks and their runs do not exclude each other.

That is the deliberate opposite of how Codex resolves project trust, which does follow the common dir and so makes a linked worktree inherit the main one. Two path-derived keys in the same neighbourhood, resolved on purpose to different things.

`worktree_fingerprint()` is the other half: HEAD plus staged, unstaged and untracked content, so a run notices the tree moving underneath it. Splitting lanes across worktrees makes that check stronger rather than weaker, because nothing else is writing in the tree it fingerprints.

**Nothing here needs changing.** It is recorded because the rule was read the wrong way round during the worktree work of 2026-08-19 and stated as a blocker, and because the next reader will parse the sentence the same way.

## Its reason is not in this repository

Closed 2026-09-26: recorded as an explanatory record rather than open work — it explains why the lock is named as it is and finds nothing to change here.

`04206fa` ported the loop wholesale from the Codex side on 2026-08-04, and the lock predates that: it arrived named `codex-orca-execute-<uid>` and was renamed to `kein-execute-<uid>` on both sides at once, because a rename on one side only "would silently break exclusion between the two vendors."

So the invariant the lock actually protects is **cross-vendor**: a Claude `execute` run and a Codex `execute` run must not both hold the same worktree. That is why it is a harness invariant rather than a Codex detail, and why the name is load-bearing in a way no test asserts.

If the rule is ever revisited, the argument for it is on the Codex side, from before this repository existed. Nothing here ever recorded why the ledger had to be serial *within* a run, as opposed to why a worktree admits only one run -- which is why the serial reading went, and the per-worktree one stayed.

## Left open by the 2026-09-23 run

Closed 2026-09-26: the future-time guard and `reviewer_role` normalisation by 4a41c57 (R7.1, R7.2); `check-execute-state`'s runtime by 1297143 (283 s to about 46 s).

Carried in that run's receipt; the run record is `260923-audit-stopping-rule.md`.

- **No guard against a future time.** `observed_at` and `reviewed_at` accept any timezone-aware value, and that run's ledger carries invented future stamps because nothing refused them. Reopen when adding the guard: refuse a time later than the checkpoint's own clock read.
- **`reviewer_role` is matched as an exact string.** The final-audit coherence rule, and acceptance's before it, compares roles verbatim, and runs on disk already spell them both `kein:critic` and `critic`. A PASS under the other spelling passes silently over its own role's carried findings — the relabel the rule exists to stop. Normalise the role before comparing, or validate it against `plugin/agents.json`.
- **`check-execute-state` outlasts a tool call.** At about four and a half minutes it cannot finish inside one call, so a lane briefed to run it backgrounds it and returns early. Either the suite gets faster or briefs keep naming its runtime and leaving the full run to the lead.


## A codex worker could be resumed rather than respawned — raised 2026-09-24

Closed 2026-09-26: eeda04d (R5) — `ocs team codex --resume <run-dir>` continues the worker a previous invocation ran, in its session and its tree, with a completion channel of its own; `--keep` is removed and a `--worktree new` tree now stays until its task is accepted or abandoned.

For a native worker the lead already chooses: continue the subagent that did the investigation, or dispatch a fresh one, and step 5 names that choice for a correction ("choose the original or a fresh Executor"). A codex worker from `ocs team` gets no choice: the invocation ends, the terminal is closed, and a correction to its own work is a new worker that has to re-learn the tree.

The owner's point is that it need not be. `ocs team` launches the interactive `codex` TUI (the `launch=` line in `plugin/libexec/ocs-team`), not `codex exec --ephemeral` as `ocs ask` does, so the session is written under the pinned `CODEX_HOME` like any other — the owner has confirmed it survives — and `codex resume` can reach it. So the lead could get the same continue-or-fresh choice for a codex Executor.

What it would take, found by reading and not tried:

- **Nothing records the session id.** `ocs team` writes `spec.txt` and `command.txt` to its run directory, but no session or rollout reference, so there is nothing to resume by. Capturing it is the first piece.
- **`--keep` is not the answer, and resume should replace it.** It leaves the worker terminal open after completion, but nothing ever closes it afterwards, and in practice the lead rarely sends a kept worker anything. Closing on completion and reopening with `codex resume` only when a follow-up is actually wanted is cheaper and leaves nothing standing — the owner's call is that this beats `--keep` outright.
- **Completion is per invocation.** Each `ocs team` call creates one Orca run and task and reads completion from that dispatch and its report file. A resumed session needs a new task to report into, or it finishes with nobody reading it.
- **The worktree has to outlive the first invocation.** A `--worktree new` lane's tree is removed by `ocs team close`, and a resume into a removed tree is meaningless.
- **Only for writers.** Review lanes stay fresh by construction, and `ocs ask`'s `--ephemeral` is what gives them that; this is about `ocs team`'s Executor.
- **Still unverified:** that `codex resume` on a session started with `developer_instructions`, a pinned `CODEX_HOME` and the per-launch `-c` overrides comes back with the same role layer, model, effort and sandbox, or whether those have to be passed again. Measure before building on it, and record the answer with `/kein-findings:findings`.

## A task's acceptance has to precede every commit, and the skill never says so — closed 2026-10-04

`SKILL.md` and the references say nothing about when to commit relative to `checkpoint`. The order matters because every task's `scope_fingerprint` carries HEAD (`references/state-schema.md`): a commit made before the acceptance moves HEAD, and the acceptance is refused with "Review verdict fingerprint does not match". Three descvi runs lost work to it. 2026-09-03: a lead chained accept, commit and dispatch in one shell command with `checkpoint | tail -1`; the pipe hid the refusal, so the commit and a codex worker went ahead, and restoring the reviewed tree cost an aborted worker and a `reset --mixed`. 2026-09-12 (`260912-143033-ki-batch`, task-006): a helper the lead had written printed the refusal and exited 0, and the `git commit` and `git push` after it ran anyway. 2026-09-30 (`260929-092539-text-canvas-3-canvas-entry`): three tasks were reviewed in parallel, committing the first moved HEAD for the other two, and the second's acceptance was refused; the recovery was `git reset --soft HEAD~1`, an unstage of that commit's files, accept, then commit.

`state.py` already does its part: a refused checkpoint prints to stderr and `main` returns 1. What fails is the caller, through a pipe or a script that carries on after a nonzero status.

Options, not yet decided: one sentence in the Task Loop of `SKILL.md` ("accept every task whose review is out before committing any of them, and gate the next step on `checkpoint`'s exit status"); or make the refusal name its likely cause ("HEAD moved since the review") instead of only the mismatch.

**Reopen when** a run again loses a round to an acceptance refused after a commit, or the Task Loop in `SKILL.md` is next edited.

Closed 2026-10-04: the first option was taken. The end of Task Loop step 7 in `plugin/skills/execute/SKILL.md` now says to commit only when no task sits between capturing its fingerprint and being accepted, and to read `checkpoint`'s own exit status before the next step. The line is drawn at the fingerprint capture rather than at "review is out", because a task whose review lane is still running has already captured its fingerprint at the old HEAD and is refused the same way. The second option, a refusal that names HEAD as the likely cause, was not taken; `Review verdict fingerprint does not match` is still all `state.py` prints.

## A verifier reproduces a RED control by changing the tree its sibling lanes are reading — closed 2026-10-04

`SKILL.md` lets complementary read-only lanes run concurrently. `agents/verifier.md` is read-only and says not to modify the work being verified, but the question a lead puts to it, whether a test can go RED against its defect, is answered by mutating a tracked file, running the test and restoring it. Neither the definition nor the skill says where that mutation happens. 2026-09-04 (descvi view-focus run, task-006 round 2): a verifier and a code-reviewer ran together on one worktree, and the reviewer recorded four distinct contents of one source file in three minutes and three suite runs failing on two different assertions, then caveated every measurement in that window. The restores were byte-identical, so the fingerprint reconciled afterwards; the reviewer's evidence did not. `verifier.md` already carried its read-only wording on that date (added 2026-08-04, a6b46a5), so the wording was there and did not settle where a mutation may happen.

Options, not yet decided: a line in `agents/verifier.md` that a RED control is reproduced on a copy of the tree (`git worktree add` into a scratch directory, or `cp -R` of the package), never in the shared one; a line in `SKILL.md` that a lane which mutates runs alone; or leave it to the lead's brief. The first removes the cause for every lead, the second keeps the cause and orders around it.

**Reopen when** `agents/verifier.md` is next changed, or a reviewer again reports a file changing under it.

Closed 2026-10-04: none of the three options. A verifier that reproduces a RED control on a copy still goes around its boundary: `disallowedTools` removes `Write`, `Edit` and `NotebookEdit`, and a `cp -R` followed by `sed` through `Bash` reaches the same effect; under `ocs ask` the codex sandbox is `read-only`, so the copy would work on one vendor and not the other. `agents/verifier.md` now says a control that has to change a file to run is not a safe check, copy and scratch directory included, and that the verifier reports the proof as unavailable and names what a writer lane would have to run. The `description` tells the lead the same, so the lead sees it in the agent catalog: a proof that needs a changed tree comes from a writer lane.

## No `review` command — closed 2026-11-22

Closed 2026-11-22 on branch `keindenken/state-simplify`: 9b277b6 added `ocs state execute review <state.json> <task-id> --lanes <json file> [--verification <json file>] [--next <text>]`, a7028f8 made `SKILL.md` and its schema tell a lead to use it, and 630fe91 pinned its refusals, its accepting, correcting and blocked routes and per-role supersession in `check-execute-state`. It takes each lane's verdict word as returned, never defaults `fresh` or `independent`, binds the verdicts to the fingerprint `submit` recorded rather than `"auto"`, and lands the task in `accepted`, `correcting`, or the blocked checkpoint at the `--max-rounds` bound. What it settled about earlier rounds' non-blocking findings is a per-role rule, and that reading of the review contract is open in `open.md`.

**No `review` command.** Recording every lane's verdict and findings for a round, and landing the task in `accepted` or `correcting` by the existing coherence rules, is still a hand-written checkpoint. A design must take each lane's verdict word as returned and let the coherence check judge it, never default `fresh` or `independent` for a round above 0, bind verdict fingerprints to the verification recorded at `submit` rather than `"auto"`, and settle what happens to earlier rounds' non-blocking findings (replacing them breaks the review contract, keeping them makes a fresh lane's `PASS` incoherent).

## The lead reads the clock before every checkpoint: the verdicts `review` records — closed 2026-11-22

Closed 2026-11-22 for the part `review` now stamps: it reads the clock once at the start of the command and writes that as `reviewed_at` on every verdict it records and as `observed_at` on a `--verification` it records, so the lead runs no `date -u` for them. `reviewed_at` stays an upper bound, the time the lead recorded the round and not the time the lane judged. The hand-written part stays open in `open.md`.

Every verification entry carries `observed_at` and every verdict `reviewed_at`, and `checkpoint` fills fingerprints and the revision from `"auto"` but not these two times. After the 260923 run's ledger carried invented round-minute and future times, the lead of the 260926 slice-chain run ran `date -u` before every checkpoint instead: dozens of calls in one run, noticed and questioned by the user. The value is still only an upper bound for `reviewed_at`, which should be when the lane judged, not when the lead recorded it. Closed earlier, 2026-10-04: `ocs state execute submit` records the lead's verification run and stamps `observed_at` itself, and `abort` and `close` stamp `aborted_at` and `completed_at`.

## Stage 2 of the `ocs state` simplification, `review`, is planned and parked — closed 2026-11-22

Closed 2026-11-22 on branch `keindenken/state-simplify`: stage 2 landed `ocs state execute review` (9b277b6, a7028f8, 630fe91), so the plan is no longer parked. The decisions the second critic round left open were settled as follows. Same-role lanes in one round: `review` refuses two lanes of one normalized role before writing, naming the role, and the plan states it as a deliberate departure, since the validator would judge them coherent; `review-input` pins it with `kein:critic` and `critic` as one role and `critic@claude` and `critic@codex` as two. A standing finding from an earlier round that cannot be dispositioned `fixed`: kept as a documented dead end, with `review` warning when an `important` or `critical` finding lacks `carried_because`, the schema saying to write it in the round that first returns the finding, and the remaining cases listed in `open.md`. Per-role supersession narrowing the review contract: settled as a rule, a role whose lane ran again fresh and independent replaces its own findings and blocking findings drop on acceptance, with the count over archived runs located and found incomplete, which is open in `open.md`. The hand-written `reviewing -> reviewing` verification refresh: folded into `review --verification`, and the verdicts bind to the fingerprint `submit` recorded. Size: the schema cap was set at 7680 bytes and the check split into `review-input` and `review-routes`. The run blocked at the `--max-rounds` bound stays open in `open.md`.

## Stage 2 of the `ocs state` simplification, `review`, is planned and parked

The draft is `.agents/kein/plans/state-simplify-stage2.md`: `ocs state execute review <state> <task-id> --lanes <file> [--verification <file>]`, one lanes file of what the reviewers returned plus `fresh` and `independent` per lane, filling the task id, round, `reviewed_at` and the fingerprint `submit` recorded, and landing the task in `accepted`, `correcting`, or a blocked checkpoint at the `--max-rounds` bound. It was parked on 2026-10-05 in favour of the fsd stages (3 and 4), after two critic rounds (BLOCK, then REVISE). Its value is removing the typed fields and the per-lead wrapper scripts; it does not lower the checkpoint count, which sits in BLOCK rounds (7 for one BLOCK) and the final audit. Decisions the second round left open:

- **Same-role lanes in one round:** the plan refuses them, but the validator would judge them coherent, so the refusal is a precondition the validator lacks; either drop it and let the validator judge, or state it as a deliberate departure with a merge rule.
- **A run blocked at the `--max-rounds` bound cannot be cleared by a hand-written checkpoint** (the task is `reviewing` at the bound with an open BLOCK, and `reviewing -> correcting` is refused there); a lead deletes the findings or aborts, so the lifecycle refusal's wording cannot say "clear it by hand".
- **A standing finding from an earlier round cannot be dispositioned `fixed`,** because the lanes file only carries this round's findings; a role that was not re-run keeps a finding the correction already fixed, and an important one without `carried_because` is a dead end.
- **Per-role supersession narrows the review contract's "a finding cannot be answered by deleting it from the list"**, and a blind PASS erases a finding that carried an explicit `carried_because`; the count over archived runs that would settle it was never located.
- **A hand-written `reviewing -> reviewing` verification refresh** moves `latest_verification[0]`, so the premise that verdicts bind to what `submit` recorded fails silently.
- **Size:** the schema cap needs about 8.2 KB, not 7.5 KB, and `review-routes` should split in two.

**Reopen when** a measured run shows leads still writing acceptance wrappers after `submit` and `close`, or the owner asks for it.

## The legacy commands are not deleted

Closed 2026-11-22 on branch `keindenken/state-simplify`: stage 2 of the `ocs state` simplification deleted `ocs state execute split-check` and `ocs state ralplan validate-state`, each now refused by argparse as an invalid choice. The evidence was that no `legacy:` report exists on disk in `.agents/kein/reports/` and no shipped skill, script or library calls either command; `dispatch` and `reconcile` hold the same refusals under their own sections in `check-execute-state` and `check-ralplan-state`. The two edges the bullet listed went with the commands: the invalid-choice error no longer lists a hidden name, and the notice table and the usage-metavar override are gone. What deletion does not change: the owner's user-wide lead layer, `~/.agents/kein/prompts/lead.md`, which is not shipped, still tells a lead to report a `legacy:` line, and no command prints one any more.

The bullet as it stood:

- **The legacy commands are not deleted.** Delete them once the real-use evidence is in: a `legacy:` line a lead reports (the owner's user-wide lead layer, `~/.agents/kein/prompts/lead.md`, which is not shipped, says to send it to the harness session, or to leave a file in `.agents/kein/reports/`) shows a command is still used. Two edges stay by design: an invalid-choice error still lists the hidden names (argparse builds it from `choices`; only the usage metavar was replaced), and the notice prints after a successful parse, so `split-check --help` and a bare `split-check` print none.

## The post-amend re-confirmation is hand-written

Closed 2026-11-28 on branch `feat/execute-reconfirm`: `ocs state execute reconfirm <state> --lanes <file>` records a re-confirmation from a lanes file. Each entry is `{task_id, role, verdict, fresh, independent, input_sha256, findings}`. The command refuses an entry whose `input_sha256` differs from the state's current input hash and stamps `reviewed_at` itself; a PASS or a non-blocking REVISE confirms and a BLOCK or a blocking finding returns the task to `correcting`. The evidence was two descvi runs (e3-v4.13, e3-v4.10) that recorded a re-confirmation by hand checkpoint, which Claude Code's auto-mode classifier denied as "Undermining Oversight", and an owner report of the same in other worktrees. Staleness is read from content, not time, because a clock the command stamps would leave the rule refusing a verdict older than the amendment unable to fire; that rule stays for the hand-written route. The hash binds the verdict to a plan version only when the lane reports the hash of the file it read, so SKILL.md says the lead hands the lane the hash and the lane echoes it.

Not done and still open: `reconfirm` at the `--max-rounds` bound leaves the `blocked` write to a hand-written checkpoint, and a correction from the `simplifying` or `regression_verifying` phase is refused by the validator, so an `amend` there followed by a non-confirming lane needs one too. The final-audit checkpoint is still hand-written, which is the `audit` entry in the open list.

**Reopen when** a lead is refused a correct re-confirmation by `reconfirm`, or writes the `blocked` checkpoint for the bound by hand.

