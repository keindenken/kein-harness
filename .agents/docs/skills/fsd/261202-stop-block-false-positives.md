# fsd Stop blocks: how often they were false positives (2026-12-02)

## Method

Every `stop_hook_summary` record under `~/.claude/projects/*/*.jsonl` whose `hookErrors` holds a string starting `fsd:` was taken as one fsd Stop block. Records were deduplicated on (timestamp, reason), since one descvi session is stored under two project paths. For each block, the lead's activity was read up to the next Stop or the next user-typed message, and classified:

- **checked-and-stopped**: only liveness checks (`ListAgents`, `ps`/`pgrep`, `cat`/`tail`, `orca orchestration check`), then the turn ended again.
- **text-only-stopped**: no tool call; a status line, then the turn ended again.
- **continued-work**: at least one working call (`Agent`, `Write`, `Edit`, `SendMessage`, `Skill`, or any other Bash).

The 69 continued-work cases were then read by hand.

## Result

1025 unique blocks in 17 sessions, 2026-10-12 to 2026-12-01; all were from descvi-family repositories.

| Block | checked-and-stopped | text-only-stopped | continued-work |
|---|---|---|---|
| running stage, no gap | 709 | 247 | 55 |
| gap | 0 | 0 | 14 |

- **956 of 1025 (93%) changed nothing.** The lead confirmed that a lane was alive and ended the turn again.
- **No dead lane was caught.** That incident was the running-stage block's reason for existing. In the stopped cases, no next message reports a lane found dead.
- **The 14 gap blocks were all followed by real state work**, such as entering the stage or closing out. That block earns its place.
- **The 55 running-stage blocks with continued work split three ways:**
  - Roughly half started independent work in parallel, such as another task, a review, or a final-audit pass, while one lane was still running.
  - Roughly a third were work done only to satisfy the hook: status re-reports, early retrospective drafts, or messages telling a worker not to touch the tree.
  - A few were harmful:
    - The lead paused or closed the fsd run on an open question, only to get past the hook.
    - At least one lead started a background `orca orchestration check` loop to wait for a peer's reply. The Orca orchestration guide forbids this: a script's `check` takes the mail, so Orca has nothing to wake the lead with.
- **After the background-lane exemption (6688210, released in v1.4.0 on 2026-11-28), 33 blocks remain.** They are waits that the exemption does not cover:
  - a gate or test shell running in the background (13)
  - a reply from a peer or lead session, such as a mutex or a go (11)
  - a Playwright or gate lock (6)
  - other (3)

## Reading

The gap block is a true positive. The running-stage block has not caught the failure it was written for in this data set. Its residual hits are legitimate waits that `background_tasks` cannot name: peer mail, locks, and long gate shells.

## Decision

The owner decided on this evidence to remove the running-stage block and its `background_tasks` lane exemption, keeping the gap block and the bounded guard. The removal landed in b960ef5; the plan is `.agents/kein/plans/261202-fsd-remove-running-stage-stop-block.md`. The measurement above is not edited.
