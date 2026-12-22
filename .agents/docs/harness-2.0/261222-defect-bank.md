# The defect bank: an instrument for review, criteria and role files, and what its pilot showed

Date: 2026-12-22. Tool: `dev/kein-dev bank` (`dev/eval/bank.py`). The cards, labels and runs hold project code, so they live outside this repository in `~/Documents/workspace/data/defect-bank-261222/` (`SCHEMA.md` there is the card format).

## Why it exists

The earlier code cases read `inert` because both arms scored full marks on toy fixtures, and "no difference" from an instrument at its ceiling says nothing. The bank asks about defects that really got past somebody: 17 tree states and 45 defects from showroom (27, nearly all found by review) and descvi (18, none found by code review). 27 have a test that was run and fails before the fix and passes after it (11 showroom, 16 descvi), one more was shown by mutating the product code, and the rest were confirmed by reading.

## How a session runs

Each session gets a two-commit snapshot (before, after) in `ocs cleanroom`, with no later history, no web tool and no agents of its own, and returns findings under a fixed schema. Two judges from different vendors (`gpt-6.2-sol` and `claude-opus-5-6`, both at high), told neither the arm nor each other's answer, match findings to cards; a hit needs both. On 18 defects with known answers, near misses included, both judges made no error (`checks/pairs.json` and `checks/calib-result-present-judges.txt` beside the cards). The pilot was first judged by `gpt-6-luna` and `claude-sonnet-5-5`, then again by the present pair: the recall figures and the 21 live defects came out the same, with one disagreement in 180.

The cleanroom audit watches the lines the fixes added. It flagged 6 of 68 pilot sessions. The texts are a stock Tailwind line, tsconfig boilerplate, and a probe the session wrote itself, so no answer leaked.

## Do the plans' own checks cover these defects?

Two raters labelled every defect independently and agreed on 39 of 45; all six disagreements are between `partial` and `none`.

- `covered`, a named check would have failed: 6 of 45, the same six for both raters.
- `partial`, a check about the behaviour that passes on the defective code: 28 and 22.
- `none`: 11 and 17.
- Of the 39 not covered, both raters called 35 foreseeable from the requirements and the earlier code.

The bank holds only defects that survived, so this is not the share of all defects that criteria catch. It says that a review reading only evidence against criteria like these would let most of these defects through, and that the room for improvement is in how the criteria are written.

## Pilot: does the instrument separate a known-worse reviewer?

`full` is today's `kein:code-reviewer` body on Opus 5.6 at high; `weak` is the same body on Haiku 5.5 at medium. Two sessions per tree and arm, 68 in all, none void.

| | full | weak |
|---|---|---|
| recall, all 45 | 0.36 | 0.17 |
| recall, the 21 found at least once | 0.76 | 0.36 |
| cost and time per session | $1.75, 3.0 min | $0.27, 4.9 min |

`weak` minus `full` is -0.19 over all 45 (90% interval -0.34 to -0.08) and keeps its sign with any one tree left out (-0.13 to -0.24). The instrument passes.

## What the pilot also showed (two sessions per tree, so leads and not results)

- `full` gives the same answer twice on 41 of 45 defects, and a second look raises recall only from 0.36 to 0.40. What it misses, it misses steadily, so repeating the same reviewer is not the remedy.
- `weak` found three defects `full` never did (`sr-gate-speed-1` twice, `sr-gate-speed-10` and `dv-token-editor-3` once each), so the arms do not see one list with different luck.
- By kind, `full` finds 57% of behaviour defects and none of the 6 error-path or 4 test-oracle defects.
- On `sr-gate-speed`, with ten known defects in 2,870 lines, `full` returned two and three findings. Whether one review of a large diff stops early is open.

## Rules for the comparisons

- The margin for "the same" is 0.15, applied to defects some pilot session found (`--live-from`). Over all 45, defects nobody finds dilute every difference: in simulation (`checks/margin-sim.py`, three sessions per tree and arm) an arm that loses 20% of the finds passed as "within" 33% of the time, against 10% on the live set, and an arm that loses nothing passed 94% and 93% of the time (the script counts "better" as passing). This was seen after the pilot and before any comparison, and the tool now refuses "within" without `--live-from`.
- No verdict is given while either arm has a void or missing session on a counted tree, or more sessions there than the other, or with fewer than eight trees. A session that dies most likely dies on a hard tree, so dropping it flatters the arm that died.
- A run refuses to start in a directory holding records of another prompt, model, package or tree, so an arm cannot become an average of two prompts. The pilot's records predate that check and cannot be extended.
- An arm still undecided after three sessions per tree is extended once to five. This was set on 2026-12-22 before any comparison ran (`checks/plan-with-rules.md` beside the cards, line 31). In use, every arm it is compared with is extended too, since a verdict needs equal sessions.
- Pilot sessions choose the questions and are not counted in a comparison.
- Four trees had no live defect: `dv-canvas-text-layer`, `dv-page-transaction`, `sr-password-management`, `sr-withdrawal`. The last is a half-rebased state whose real problems are not on its card.
- Dropping never-found defects means the comparison can miss an arm that finds something new. Read off-list findings before calling an arm no better.

## Limits

Two projects of one owner, one language and one runtime. Off-list findings (3.9 per `full` session) are not judged right or wrong. The reviewer runs as the session itself, not as a subagent under a lead's package. `Bash` can reach the network, and nothing but the missing credentials stops a session from looking there.
