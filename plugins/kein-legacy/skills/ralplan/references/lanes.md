# RALPLAN Cross-Vendor Lanes and Other Planners

Read this only when the invocation names a vendor for a lane or a Planner other than `kein-legacy:planner`, or the run's state holds `planner`.
A run without such a flag uses the native lanes described in the skill body and needs nothing here.

## Roster

`--reviewer <vendors>` takes a comma-separated vendor list and defaults to `claude`. It applies to both review roles at once, Architect and Critic, the same way `execute` applies it to whichever reviewer roles a round selects.

| Flag | Effect |
| :--- | :--- |
| `--reviewer claude` | the native lanes, identical to passing nothing |
| `--reviewer codex` | both native lanes are replaced |
| `--reviewer claude,codex` | each role runs in both vendors, all four lanes blocking |
| `--reviewer claude,codex:advisory` | the codex lanes report but cannot block |

A vendor suffixed `:advisory` records a verdict and contributes findings without gating approval.
Every unsuffixed lane blocks, which is the rule the skill body already states for the native pair.

`--planner codex` belongs to the `/plan` skill, and this skill passes it through.
The first draft comes from the codex Planner `/plan` starts with `ocs team`, and every revision resumes that same worker, so it revises the plan it wrote instead of re-reading it cold: `ocs team codex --resume <run-dir> --task-file <the correction brief>`, where `<run-dir>` is the directory the last Planner invocation printed. After a compaction or a resume, that is the newest `runs/team/*-planner` under this tree's `ocs state-dir` whose `command.txt` carries a `session=` line.
`ocs ask` cannot serve Planner: it runs the vendor read-only and refuses a role that writes.
`codex` is the only other vendor, and `lead` is not a vendor but a mode, set out under "The lead as Planner" below; refuse any other `--planner` value and say so rather than silently planning natively.

## Mechanism

```sh
ocs ask codex --agent <role> --trace --task-file <the lane package>
```

Write the package to a file and name it. A review package is a document — the first measured cross-vendor round wrote 646 lines and a wrapper script to get it through `argv`, which is what `--task-file` replaces. `-` reads standard input.

The mechanism is not a choice to make.
`ocs ask` runs the vendor in a read-only sandbox and refuses a write-capable role for `--agent`; Architect and Critic are both read-only, so every review lane here goes through it.

`ocs ask` pins the vendor home to `KEIN_CODEX_HOME`, and without it the operator's own `~/.codex`, so a lane reads the skills that home's plugins publish, its `AGENTS.md` and its memories along with its role prompt.

`--trace` is required rather than optional.
It writes the prompt, the exact command, the response, and stderr under `ocs state-dir runs/ask`, and that is what makes the lane's verdict recoverable after the fact.

## What the package carries that the native lane's does not

`ocs ask` assembles the role prompt and the user's and project's worker layers (`.agents/kein/prompts/worker.md`), and nothing else.
It does not inject repository instructions, by design: it cannot know whether a repository's conventions bear on a given question, and the caller can.

So a codex lane's package is the official package from the review contract plus the repository instructions a native lane receives from its own environment.
Do not restate the role prompt; `ask` already supplies it.
Everything else in the review contract applies unchanged, including the review-content plan hash and the response shape, except the filing command and the summary-line final message, which a codex package leaves out and replaces with a request for the report JSON as the whole answer (see "Filing a codex lane's report" below).

## Filing a codex lane's report

The package asks for the report JSON as the whole answer. Run `ocs ask codex --agent <role> --trace --task-file <package> >/dev/null`, so the response does not enter your context, then file `<trace dir>/response.txt` with `ocs state ralplan file-report <state.json> --lane <lane key> --file <that file>`, taking the trace directory from the `trace:` line on stderr. Two same-role codex lanes that finish in the same second share a trace directory, whichever run they belong to, and the last `response.txt` wins, so you can be handed another lane's response. That response carries the other run's `plan_sha256`, and `file-report` refuses it as stale; run the lane again. On any other refusal, dispatch one fresh codex lane with the refusal message appended to the package. If that fails too, write that one lane's JSON yourself and file it.

No Claude hook reaches a codex lane, so `hooks/lane-guard.py` does not keep it blind of the other lanes' reports. The only protection is that nothing in its package names the reports; its read-only sandbox blocks writes and does not stop a read.

## Freshness and concurrency

A codex lane is structurally fresh.
`ocs ask` runs `codex exec --ephemeral`, so there is no session to continue and no history to clear, and the blindness requirement is met without the lead doing anything to secure it.

Start a codex lane first and the native lanes alongside it.
A codex lane that fails is moved, not restarted: `open --lanes` at the next round puts the role on another vendor and the run keeps its rounds.
`--trace` puts a codex verdict on disk whether or not the lead is waiting when it lands, so the two kinds of lane overlap without either being waited on.

## Recording

Key each verdict by lane rather than by role — `architect@claude`, `critic@codex`.
One role with two vendors produces two verdicts against one review hash.

An advisory verdict is stored and its findings are consolidated for Planner like any other.
It is excluded from the approval decision and from nothing else.

A nonzero exit from `ocs ask` is not a lane result.
A blocking lane that failed to run has not passed, so the round is incomplete until it runs.
An unavailable advisory lane is reported and nothing more: a lane that cannot block by returning `BLOCK` must not be able to block by failing either.

## The lead as Planner

`--planner lead`, or its shorthand `--lead`, makes the lead the Planner: `/plan --planner lead` has the lead write the first draft, `start --planner lead` records the mode as `planner: "lead"` in the run's state, and every revision is the lead's own, so no `kein-legacy:planner` is dispatched.
The Architect and Critic lanes stay fresh and blind, and `--primed`, `--max-rounds` and `--reviewer` mean what they always do.

Here this section outranks the rules that assume Planner is someone else:

- `SKILL.md` step 4's limit that the lead edits only `Status`: the lead also writes the plan body, and a body edit moves the review hash like any revision.
- Step 6's "ask Planner to revise" and Dispatch's `kein-legacy:planner`: the lead revises the same artifact itself.
- Step 7's deferral, which the lead alone may not agree, and its post-approval `fix`, below.
- `review-contract.md`'s "corrected in the text after approval and recorded as a fix" for a `REVISE` finding, and its "a deferral is the lead overruling the ground the lane named", which here needs the lane's agreement.

**Asking a blocking lane to agree.**
Only a blocking lane's ground needs it: an advisory lane's verdict does not gate approval and the lane exists to inform, so its deferral stays the `reason` and `caught_by` the lead writes alone.
Before `approve`, resume each blocking lane whose ground you mean to defer and send it the finding as the lane wrote it, the deferral's `reason` and `caught_by`, and the unchanged plan path and review hash.
A native lane is resumed with `SendMessage`; this is not an official round, so Dispatch's "never continue an existing agent" does not apply.
The lane answers `AGREE` or `DISAGREE` with one line of reason.
A `DISAGREE` leaves the ground standing, and step 6 answers it; at `fsd`'s round-5 exit the decision policy's refused-deferral end does.
Replace the lane with a fresh agent of the same lane key (`<role>@<vendor>`), given the same material, when resuming is not possible: the lane is a codex lane, which `ocs ask` runs `--ephemeral` and cannot continue; `SendMessage` refuses the agent; or you no longer hold the agent's id after a compaction or a resume.
Only an `AGREE` is recorded, as `agreed_by` `{lane, answer}` on the entry in `approve --deferrals`: `lane` is the finding's own lane key and `answer` the lane's one line.
The state refuses a blocking lane's deferral without an `agreed_by` that names that lane and carries an answer.
That you asked is not something it can see.

**`fix` under this mode.**
A `REVISE` finding is carried as it stands and `fix` is refused: the author would be the only reader of its own fix, so the finding goes to execution on the receipt instead. The owner can lift this for one run by typing `/kein-legacy:cancel --complete <reason>`, which records `review_waiver` with `approve --waive-review`; `fix` is then allowed, and the receipt says the fix had no reader. `amend` is refused for the same reason, and an edit after `close` needs a new round on a new run.
