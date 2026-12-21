# Handoff: delegation under `--lead`, and friction seen in one `execute` run

Date: 2026-12-21. From: a `/kein:execute <plan> --lead --reviewer codex` run in the `llm-video` repository (worktree `remove-ocr-stages-fontfinder`). The run was still open when this was written (task-005 was being implemented), so nothing here is about its outcome.

## Why this exists

The owner asked why the lead delegated to `kein:executor` although the invocation carried `--lead`, and wanted to know whether that points at a problem in the harness design. This records the answer and what else in the run was awkward, so the owner can decide whether `lanes.md` or the commands need to change. It changes nothing in this repository.

## What the lead did

- The plan had five tasks, run one after another: C1 font finder removal, S3 teardown core, S4 CLI/server/web, the S2 gate, S5 final deletion sweep.
- The lead implemented one itself (the gate, which writes no repository code) and delegated the other four with `dispatch --delegated-because <reason>`.
- Every delegation gave the same ground: the exploration and the grep/tsc output of a wide deletion would crowd the lead's context.
- No delegation had the other ground `lanes.md` allows. The tasks never ran concurrently, because their scopes were broad directory lists and S3 to S5 build on each other.

## Reading of the design

- `lanes.md` makes `--lead` a permission and says the lead implements by default. It allows delegation for disjoint concurrent work, or when exploration or output would crowd the lead's context. The command refuses a delegation without a reason and carries the reason into the receipt, so the choice is auditable.
- So the run did what the design allows. The doubt is in the judgement: "will crowd the context" was a forecast made at dispatch, not something measured, and for a deletion-heavy task the output may be small (`git rm` plus a few edits) while the reading is the real cost. The lead applied the context ground to all four code tasks without weighing each.
- Result: a `--lead` run where the lead wrote almost nothing. The lead's own verification was real: after every executor the lead re-ran the task's verification on the same tree before `review`, as the `final` mode asks.

## Questions for the owner

- Is "context crowding" a ground a lead can claim from a forecast, or should it need something checkable (a file count, a measured size)? As written it is easy to claim and cannot be checked afterwards.
- Should a sequential run with `--lead` be able to delegate on the context ground alone, or only the concurrency ground? The first reading makes `--lead` close to a no-op for large plans.
- If the ground stays, would a per-run note (how many tasks the lead took against delegated) in the receipt help the owner judge a run? `lead_citations` and `delegated_because` already carry it per task.

## Other friction in the same run

- **A baseline-red verification path.** The plan's C1 verification named `pnpm check` and `pnpm isolation`. Both were already red before any change, because `test/engine/ocr/engine.vision.test.ts` fails on a Thai-script assertion on this macOS. The task's `verification_path` can only gain entries once dispatched, so the lead could not replace the entry. It wrote a different command into the task (the `main` vitest project, an isolation run with that one file moved aside) and covered the original entries with skipped records carrying the reason. This worked, but "skipped" is documented for entries that cannot be run, and these could be run and were red. A way to say "red at baseline, here is the evidence" would be more honest than a skip.
- **Intermediate trees that cannot be green.** The plan's three code tasks (S3, S4, S5) are one commit whose middle states fail tsc by construction (callers of deleted modules). Task-003's `pnpm isolation` entry was therefore skipped with a reason and the real check moved to the last task. The ledger has no way to express "this entry is checked by task X".
- **Scope entries that match nothing.** `dispatch` warned about a scope path that did not exist (`src/engine/media/source-cache.ts`; the file is under `videos/`). The warning is correct and harmless, but it came after the ledger was sealed, so the entry stayed.
- **`submit` takes commands outside the verification path.** The lead recorded a wrapper script as a command beside the path's entries and `review` accepted it, with the original entry covered by a skipped record. This is useful, and not documented as allowed.
- **A hook false positive.** `~/.claude/hooks/block-env.sh` blocked a Bash call whose heredoc contained the text `process.env`, reading it as a secrets file. The lead wrote the script with the Write tool instead. Source-code text inside a heredoc is a common case.
- **An executor result that disagreed with the plan.** An executor found that an unmatched `/api/...` route answers 400 in this app, not the 404 the plan states. It did not change the rule and reported it. Nothing in `execute` carries a "plan says X, code does Y" finding between a task and the final report except the executor's prose, so the lead has to remember it. A note on the task would do.

## State

Run state: `.agents/kein/runs/execute/261221-150840-remove-ocr-stages-fontfinder/state.json` in the worktree above (not committed, as the repository ignores `runs/`). Tasks 001 to 004 are accepted, task-001 is committed as `94f44e2`, and the final audit has not started.
