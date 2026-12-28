# Execute Cross-Vendor Lanes

Read this only when the invocation names a vendor for a lane, `--executor lead` or its shorthand `--lead`, or the run's state holds `executor`, since a resumed run keeps the permission it started with.
A run without such a flag uses the native lanes described in the skill body and needs nothing here.

## Roster

`--reviewer <vendors>` takes a comma-separated vendor list and defaults to `claude`. `--executor` takes one of `claude`, `codex` or `lead`, and defaults to `claude`, so `lead` never combines with `codex`.

| Flag | Effect |
| :--- | :--- |
| `--reviewer claude` | native lanes, identical to passing nothing |
| `--reviewer codex` | each selected reviewer role runs as codex instead |
| `--reviewer claude,codex` | each selected reviewer role runs in both, both blocking |
| `--executor codex` | the round's Executor runs as codex |
| `--executor lead`, `--lead` | the lead implements a task itself or delegates it to a native `kein-legacy:executor` |

`--reviewer` names vendors rather than roles, which is where this differs from RALPLAN. RALPLAN has a fixed Architect and Critic to name; here the reviewer roles are chosen per round from the evidence question, so the roster applies to whichever roles that selection produces.

Every lane blocks.

`--executor` takes one value: the flag settles which vendor implements, or that the lead may, and says nothing about how many tasks are under way. The command refuses a second worker only when it would carry the same package a live worker in this worktree already holds, reading the dispatch each prior lane recorded and asking whether it has settled. A live worker on a different package is not refused: the command prints a note saying so, and the lane proceeds, since whether two scopes meet is the ledger's question.

## The lead as implementer

Under `--executor lead` this section outranks `SKILL.md` Task Loop steps 1 and 3, which dispatch a `kein-legacy:executor` and capture its self-verification.
For a task the lead implemented it also outranks, under `--review task`, step 5's choice of Executor and the review contract's fresh `kein-legacy:executor` verification after correction, and the lead's `submit` of the verification path counts as that verification. Under `--review final` the lead's re-run of the path accepts the task and a reviewer is optional.
The flag is a permission, not a mandate: per task the lead implements it or delegates it, and a delegated task goes to one native `kein-legacy:executor`.
The lead implements a task, and delegates it only when its scope is disjoint from other work that runs at the same time: a delegate first re-gathers context the lead already holds, so delegation pays only through concurrency. A forecast that a task would crowd the lead's context is not a ground, since every large task can claim it and nothing can check it afterwards.
A delegation is dispatched with `--delegated-because <reason>`, naming what runs beside it, and the reason is stored on the task and carried into the receipt; `dispatch` without `--lead` refuses on a lead run until it has one, and refuses a delegation unless the dispatch names two or more tasks or another task is being written (`implementing` or `correcting`), such as the lead's own task dispatched first. A task that is only pending, or waiting in `verifying` or `reviewing`, does not count: a lead could then delegate every task of a disjoint plan one at a time.

The lead takes a task, before writing anything in its scope, with `ocs state execute dispatch <task-id> --lead --cite <path[:line]>...`, citing by repository-relative path files it read: files in the task's scope, or any file git tracks in the worktree, since a citation records what the lead read and not what it changes.
A refusal about whether the run allows lead dispatch means the task is delegated: a run not started with `--executor lead`. A task whose scope is only new files can still be taken by the lead, which cites the tracked files it read around them.
A refusal about how the command was written is corrected and retried: flag pairing, task count, an empty, duplicated or misspelt value, a line on a symlink, a path that is a directory, untracked or missing.

The lead's self-verification is running the task's verification path and recording it with `submit`, as an Executor's is.

A delegated task's correction stays with an Executor, the original or a fresh native one, because the citation check runs at dispatch only and a correction the lead writes into a delegated task would carry no record.
A lead-implemented task's correction is the lead's or a fresh native Executor's.

When the lead fixes a `REVISE` finding on its own task, this collides with the `fixed` disposition, where the lead reads the fixing diff: the author reads its own fix.
No rule follows, because the final audit re-reads the whole change.

### A worktree lane

A worktree lane hands one delegated task to a child session in a worktree of its own, which runs its own `execute` on a lane plan. It pays only for a slice whose concurrency outweighs a whole child run's cost; in-worktree `kein-legacy:executor` delegation stays the default. It needs `--executor lead`, an Orca terminal (`ORCA_TERMINAL_HANDLE`) for the child's report to reach, and a run that is not itself a lane: lanes do not nest.

- **The lane plan** is `<run dir>/lanes/<task>.md`, which carries:
  - `final-audit: parent` and the `report-to:` line `toss.sh` adds, above its first `## ` heading;
  - the task's scope, completion condition and verification path, and the repository instructions;
  - the child's closing steps: commit only the scope paths, never `.agents/kein/runs/`, before `ocs report-back`, and never push or merge this branch.

  Commit what the child must start from, because it starts from the last commit.
- **Launching.**
  1. A lane goes out beside a task already being written, normally the lead's own dispatched with `--lead` first, since `dispatch` refuses a delegation with nothing beside it. `dispatch <task> --delegated-because <reason> --lane-plan <path>` records `worktree_lane {plan, plan_sha256}` and prints the toss command, which passes this run's `--review` to the child and writes `<run dir>/lanes/<task>.toss` only when the toss succeeded.
  2. When `.toss` already exists, run `lane <task> --toss-output <file>` on it instead of tossing again; otherwise run the printed command first. `lane` records `worktree`, `branch`, `base_commit`, `handle` and `tossed_at`, and refuses a toss that reports to `none`.
  3. Carry on with your own task, and end the turn when it is done or blocked: Orca delivers `report-to` mail only to an idle session.
  4. A toss that failed leaves an empty `.toss` or a `.toss.part`; take `reconcile`'s failed-toss action, which names the worktree of this dispatch and not an earlier one still present.
- **Waiting.** Run `reconcile` at every start or resume of a run holding lanes and on every nudge: its `lanes` list gives each lane's child run, lifecycle and `required_action`, read from disk and git and never from a transcript. When the child is `active` or `unstarted`, look for its `handle` with `orca terminal list --json`. A hibernated parent gets the mail only when woken: click the pane, or close it and run `orca terminal create --command "claude --resume <id>"`. When the terminal is gone, open one in the child's worktree (`worktree` in `reconcile`'s lane entry) and resume the child's session there with `claude --resume`, choosing it from the list that shows; the lane records the handle and no session id. If the session cannot be told apart, abort its run with `ocs state execute abort <child state.json> --reason <text>`, salvage what it committed, and `lane --stopped`. An `unstarted` child has no run to abort: when its branch holds no commit beyond `base_commit`, remove the worktree under the removal rule, after which the lane reads `missing` and takes `lane --stopped`. A child alive but stuck shows nothing here; the owner reads its pane.
- **A completed child,** once its report arrived or its handle is gone:
  1. When `git log <base_commit>..<branch>` is empty, stage the scope paths in the child's worktree and commit them on the lane branch.
  2. Take `reconcile`'s action: a branch changing paths outside the scope is stopped and parked with those paths named.
  3. Merge with a merge commit or a fast-forward, never a squash or a rebase, because the branch test asks whether the branch's tip is in HEAD and a squashed lane reads unmerged for good. Never merge while another task sits between `submit` and acceptance. When a merge moved HEAD under a reviewing task, run `git reset --merge ORIG_HEAD` before any other write, accept that task, then merge again.
  4. A conflict inside the scope is resolved by the lead, the one exception to the rule that a delegated task's correction stays with an Executor, and the task then accepts only with `--verification`. A conflict outside the scope gets `git merge --abort`, `lane --stopped`, then `park` with the question.
  5. Run the task's whole verification path on the merged tree and `submit` it.
  6. Accept. Under `--review final`, `review <task>` alone takes `submit`'s run, and `--verification` carries a skipped record for an entry that cannot be run; under `--review task`, one fresh reviewer reads the merged slice. When the round opens a correction instead, record `lane --stopped` and correct as for any delegated task.
  7. Remove the lane under the removal rule below. `orca worktree rm` refuses a tree with uncommitted tracked changes, which were never merged: pass `--force` only once nothing in them is wanted.
- **The lane exemption.** A launched lane that is not stopped is accepted at round 0 on the lead's own `submit`, as a lead-implemented task is, only with its branch merged (the tip is not in `base_commit` and is in HEAD) and the child run `completed`; with the child in any other state the acceptance takes `--verification`, the verification path run on the merged tree. In both review modes no lane is accepted with its branch unmerged unless the lead recorded `lane --stopped`, and a stopped lane's acceptance takes `--verification`.
- **A blocked or aborted child.** Answer it; or merge what it committed, or record that the work is dropped with `lane --stopped --discard`. After `lane --stopped`, remove the lane under the removal rule and either `park` the task or hand the rest to a native `kein-legacy:executor`. `park` of a launched lane is refused until it is stopped.
- **The removal rule.** A lane's worktree and branch are removed only when the branch is merged, holds no commit beyond `base_commit`, or the stop recorded `--discard`, and only after the child's state is copied to `<run dir>/lanes/<task>.receipt.json`. A child whose run is not `completed` may still have its session open in the worktree, so abort that run first. A reviewing lane keeps both. `unpark` and `withdraw` refuse while a launched lane's worktree or branch is present.
- **The final-audit package** names each copied `<run dir>/lanes/<task>.receipt.json`, so the auditors see what each child carried.
- **The child side.** A run holding `audit_by: parent` opens its audit with `audit --verification` and closes without lanes: its final audit is the parent's, so a merge into the parent's run branch is not landing. It commits only its scope paths, per its project's instructions, never pushes or merges its branch whatever those instructions allow, and reports back as `tossed-run.md` says. If it aborts, its receipt keeps the plan as `input_reference`, which is how the parent finds it.
- **Abort.** Aborting a run cancels it and stops no child, so before aborting a run with live lanes, stop each child and remove it under the removal rule. The aborted receipt, and stderr, name every launched lane not discarded as `{task_id, worktree, branch, handle}` with its `stopped` record.

The shapes: `worktree_lane` on a task is `{plan, plan_sha256}`, then the launch fields all or none, then `stopped {at, reason, child_lifecycle, branch_tip[, discard]}`, and `audit_by` on the run is `parent`.

## The write-capable lane

```sh
ocs team codex --agent executor --task-file <the task package>
```

This lane needs Orca installed and running, and `ocs team` refuses with the cause (`missing` or `down`) when it is not; `ocs doctor` reports the same state beforehand.

Run it with `--check` first: it answers whether the preconditions hold and whether a worker already holds the worktree, and spends nothing, creating no worktree, no Orca run and no worker. `ocs team --help` carries the rest of the flags.

A task that runs beside others in its own worktree takes `--worktree new --branch <type>/<slug>`, not a worktree the lead made with `git worktree add`: Orca addresses terminals by worktrees it knows, so a tree it did not create cannot host a vendor worker. A codex worker cannot commit, so its changes stay uncommitted on that branch; the lead verifies and commits them there. The tree stays until the task is accepted or abandoned, because a correction round resumes the worker in it; then merge the branch into the one the lane was created from and run `ocs team close <run-dir>` with any run directory the lane printed; `close` keeps every run directory and report the tree holds, one per invocation when the worker was resumed. `close` refuses while anything is uncommitted or unmerged, because removing the tree deletes its branch, and it moves the lane's report and record into the lead's state directory first. `--discard` removes the tree regardless.

A correction to a codex Executor's own work is `ocs team codex --resume <run-dir> --task-file <the correction brief>`: the same worker, in its session and its tree, so it does not re-learn what it built. `<run-dir>` is the directory the invocation being continued printed, and a resumed invocation prints its own, which the next correction resumes in turn. A fresh worker instead is `--worktree <that tree's path>`, when the evidence favours a reader without the first attempt's assumptions.

`ocs team` is the write-capable counterpart to `ocs ask`: it composes a vendor terminal, hands it to Orca as a supervised worker, and blocks until Orca's own completion signal arrives. Orca owns the dispatch lifecycle and recovery; the command owns the execution environment, which is the part Orca cannot vary per lane.

The command is what enforces the environment, so there is nothing here for the lead to arrange. It resolves the model from the role's tier, pins the vendor home, sets a sandbox that can both write in the worktree and report completion, and refuses before creating anything if the project is untrusted in that home.

The home it pins is `KEIN_CODEX_HOME`, and without it the operator's own `~/.codex` — so a worker reads what that home carries: the skills its installed plugins publish into the prompt, its `AGENTS.md`, and its memories. Point `KEIN_CODEX_HOME` at a home of this run's own when a lane must not read those, and give that home credentials first: the vendor's auth lives where its home does.

Two things do fall to the lead. The task package must carry the repository instructions, for the same reason a review lane's does — the bridge assembles the role prompt and the worker layers and nothing else. Which files those are is the repository's to settle, and it settles it by putting them where the vendor's own runtime looks: a rule kept only in a file that vendor never opens has to be carried by hand into every package, which makes it a rule the lead is remembering rather than one the repository holds. And the worker's report arrives as a file whose path the command prints; treat that file as the Executor's self-verification evidence, exactly as you would a native Executor's returned account, and hold it to the same standard. Self-verification is still not approval.

A vendor Executor is otherwise an ordinary Executor. It takes one task, its scope, completion condition, repository instructions, and verification path; under `--review task` its work is reviewed by the round's reviewer lanes, and under `final` the lead's re-run accepts it and a reviewer is optional; and a `BLOCK` returns to a correction round in the usual way. A correction may go to a fresh vendor Executor or a native one, whichever the evidence favours.

## Mechanism

```sh
ocs ask codex --agent <role> --trace --task-file <the lane package>
```

Write the package to a file and name it; `-` reads standard input. A review package is a document rather than a shell word.

The mechanism is not a choice to make. `ocs ask` runs the vendor in a read-only sandbox and refuses a write-capable role for `--agent`, so a lane whose role is write-capable runs natively whatever the roster says. It resolves the model from the role's tier so a lane does not inherit the operator's own default.

`--trace` is required rather than optional. It writes the prompt, the exact command, the response, and stderr under `ocs state-dir runs/ask`, and that is what makes the lane's verdict recoverable after the fact.

## What the package carries that the native lane's does not

`ocs ask` assembles the role prompt and the user's and project's worker layers (`.agents/kein/prompts/worker.md`), and nothing else. It does not inject repository instructions, by design: it cannot know whether a repository's conventions bear on a given question, and the caller can.

So a codex lane's package is the review-contract package plus the repository instructions a native lane receives from its own environment — which the contract already requires for a final audit and which every round needs here. Quoting them or naming the file that holds them both work, since the lane runs with the worktree as its working directory. Do not restate the role prompt; `ask` already supplies it.

Everything else in the review contract applies unchanged, including the task, round, and fingerprint binding and the response shape, except the filing command and the summary-line final message, which a codex package leaves out and replaces with a request for the report JSON as the whole answer (see "Filing a codex lane's report" below).

## Filing a codex lane's report

The package asks for the report JSON as the whole answer. Run `ocs ask codex --agent <role> --trace --task-file <package> >/dev/null`, so the response does not enter your context, then file `<trace dir>/response.txt` with `ocs state execute file-report <state.json> <task-id> --role <role> --file <that file>`, taking the trace directory from the `trace:` line on stderr. Two same-role codex lanes that finish in the same second share a trace directory, whichever run they belong to, and the last `response.txt` wins, so you can be handed another lane's response. That response carries the other run's `worktree_fingerprint`, and `file-report` refuses it as stale; run the lane again. On any other refusal, dispatch one fresh codex lane with the refusal message appended to the package. If that fails too, write that one lane's JSON yourself and file it.

No Claude hook reaches a codex lane, so `hooks/lane-guard.py` does not keep it blind of the other lanes' reports. The only protection is that nothing in its package names the reports; its read-only sandbox blocks writes and does not stop a read.

## Freshness and concurrency

A codex lane is structurally fresh. `ocs ask` runs `codex exec --ephemeral`, so there is no session to continue and no history to clear. Its `fresh` and `independent` facts are true by construction rather than by the lead's care, and a previous codex lane cannot be continued; a closure check is a new agent of the role there too.

Start the codex lanes first and the native lanes alongside them. `--trace` puts a codex verdict on disk whether or not the lead is waiting when it lands, so the two kinds of lane overlap without either being waited on.

## Recording

A verdict's `reviewer_role` becomes `<role>@<vendor>` — `code-reviewer@claude`, `critic@codex`. Findings carry the same identifier as the verdict they came from. No schema change is needed: verdicts are already a list and the role is already free text. Nothing in the workflow reads the vendor half, and it is worth the two characters only because a native lane leaves no trace of its own: the ledger is the sole record of which vendor judged.

Three things about the lead as implementer are recorded and carried into the receipt: the run's permission (`executor`), because `dispatch --lead` reads it, that the lead took the task at dispatch (`lead_citations`), and why a task was delegated (`delegated_because`), because their reader is whoever later judges whether the lead's choice to implement held; a correction written by a fresh Executor is not recorded against `lead_citations`.

The Executor's vendor is not recorded, and putting it in the state would be a fact with no reader. `reconcile` resolves continuation without it, acceptance judges the worktree rather than its author, and a correction round may switch vendors either way. `ocs team` already holds the vendor, the model, and the home, written by the mechanism instead of by a lead who can forget — which is how the first observed run recorded none of it. The worktree fingerprint binds verification to the round: a vendor Executor wrote to the same canonical worktree.

A nonzero exit from `ocs ask` or `ocs team` is not a lane result. A lane that failed to run has not passed, so the round is incomplete until it runs, and this one is the lead's to hold rather than the state's: verdicts are a list rather than a roster, so a lane that never reported leaves nothing behind to notice. A vendor Executor that exits nonzero has not implemented the task, whatever the worktree looks like: re-read the fingerprint before deciding what happened.
