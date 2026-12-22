# What changes a review's recall: role text, criteria, effort and review mode, measured on the defect bank

Date: 2026-12-23. Instrument and rules: `261222-defect-bank.md`. Tools: `dev/kein-dev bank`, `dev/kein-dev criteria`. Runs, checks and their outputs are in `~/Documents/workspace/data/defect-bank-261222/` (`runs/`, `checks/`). Reviewer sessions ran on `claude-opus-5-6`. The cleanroom audit flagged 30 of 195, 30 of 255 and 4 of 84 sessions; the texts are stock Tailwind and tsconfig lines and fragments that also stand in the code before the fix or in an installed dependency, and no answer leaked. Findings were matched to cards by `gpt-6.2-sol` and `claude-opus-5-6`, both at high, and a hit needs both. No session was void in any run below.

The short answer: a reviewer with a 60-word prompt at medium effort stays within the margin of the 442-word one at high effort, for less money and time. Having the reviewer choose breaking inputs and run them is promising and undecided. Twelve more checks written by one planner before the code exists fully cover about a tenth of the defects a plan had missed.

## Role text does not carry the reviewer

Thirteen trees, 21 defects some pilot session had found, five sessions per tree and arm (195). At three sessions the one-line arm was undecided (-0.05, -0.15 to +0.04), so all three arms were extended once to five, by the rule set beforehand in `261222-defect-bank.md`.

| Prompt | Words | Recall | Against full (90% interval) | Verdict at 0.15 |
|---|---|---|---|---|
| full `code-reviewer` body | 969 | 0.69 | | |
| Role and Operating_Contract | 442 | 0.67 | -0.02 (-0.08 to +0.03) | within |
| one line | 17 | 0.64 | -0.05 (-0.13 to +0.02) | within |

Cost and time were the same. "Within" means not worse by more than 0.15; a drop of about 0.05 for the one-line prompt remains possible. Only `code-reviewer` was measured.

## Checks added before the code exists cover little

Fourteen trees with a plan, three sessions per tree and arm (84), and 30 defects, in twelve of the trees, that the plan's own checks did not cover. Each session ran the `planner` role at medium effort, saw the code before the change and the approved plan, and added at most twelve checks; every session used all twelve. The plan text is the one in the tree at review time, and for `dv-batch-edit` it had gained dated notes during the work.

| Instruction | Newly covered |
|---|---|
| "improve the acceptance checks" | 0.09 |
| name the breaking input, the failure paths and an assertion that can fail | 0.11 |

Aimed minus vague is +0.02 (-0.02 to +0.09), so the wording is not worth adding to `plan`. The judges can say `covered`: when a check written from the defect's own card was mixed in, both did so for 29 of 30. They are strict on looser wording, keeping 4 of the 6 plan checks both raters had called covered. Many added checks came near: under the vague instruction at least one judge said `partial` or better in 75 of 90 calls. So one planner's twelve extra checks fully covered about a tenth of these defects, although both raters had called 29 of the 30 foreseeable; what more checks, more effort or another round would cover was not measured.

## Effort and review mode

Seventeen trees, 45 defects, three sessions per tree and arm (255). Each arm but `brief` changes one thing in the `contract` prompt. `brief` is the reviewer 2.0 would ship and changes two at once; it was added after the other four were read, because no arm had combined a short prompt with medium effort.

| Arm | Recall, all 45 | Against contract | Cost, time |
|---|---|---|---|
| contract, high | 0.33 | | $1.81, 3.4 min |
| contract, medium | 0.32 | within the margin on the 21 live defects (-0.02, -0.09 to +0.03) | $1.38, 2.2 min |
| brief, medium (60 words) | 0.33 | +0.01 (-0.04 to +0.06) | $1.39, 2.1 min |
| prove: choose breaking inputs and run them | 0.40 | +0.07 (-0.01 to +0.15), undecided | $2.03, 4.4 min |
| lens: only failure paths and tests that cannot fail | 0.40 | +0.07 (+0.01 to +0.14), better | $1.86, 4.4 min |

On the 21 live defects, the set the margin was fixed for:

| Arm | Recall, live 21 | Against contract (0.67) |
|---|---|---|
| medium | 0.65 | -0.02 (-0.09 to +0.03), within |
| brief | 0.70 | +0.03 (-0.09 to +0.13), within |
| prove | 0.75 | +0.08 (-0.08 to +0.19), within |
| lens | 0.63 | -0.03 (-0.12 to +0.02), within |

`lens` is better only over all 45, and `prove` leads on both sets without the interval clearing zero. Most of the gains are in defects of disputed weight. After the runs, opus and sol each rated every defect: would someone maintaining this want it fixed before the merge?

| Recall | both would hold (20) | only one would (20) |
|---|---|---|
| contract | 0.67 | 0.07 |
| medium | 0.65 | 0.07 |
| brief | 0.63 (-0.12 to +0.04 against contract) | 0.12 |
| prove | 0.67 | 0.22 |
| lens | 0.58 (-0.17 to -0.03 against contract) | 0.22 |

The other five defects neither rater would hold; `lens` finds 0.40 of them and `contract` none. On the first group `prove` minus `contract` is +0.00 with an interval of -0.12 to +0.10, so a difference either way is not excluded. On the 38 defects sol would hold, `prove` reaches 0.46 against 0.39. Two `contract` sessions together reach 0.72 on the first group and `prove` plus `lens` 0.70. This split was chosen after seeing the results, and one of its two raters is the model that did the reviewing, so it is a lead and not a result. Four defects both would hold were found by none of the twelve sessions of the first four arms, all in descvi's editor and canvas code.

## The reviewers' other findings are true

A hundred findings that match no card, 25 per arm, were checked one at a time in the reviewed tree by an opus session that did not know the arm: 69 real, 31 true but minor, none wrong. It called ten card findings true and the same ten wrong when shown the tree after the fix. `gpt-6.2-sol` checked 48 of the hundred and called none wrong. Several of the hundred describe the same defect. These trees still hold far more defects than the cards list, and a session reports about five of them. Real findings per session are close across arms (about 3.2 for contract, 2.8 medium, 3.5 prove, 3.0 lens); `lens` reports more, and more of it is minor.

## Limits

One owner's two TypeScript projects. Recall counts only listed defects, which are defects that got past somebody. The severity ratings are two models' opinions and sol holds a merge far more readily than opus (38 against 22 of 45), and for two defects sol could not settle the question. Reviewers ran as the session itself, not under a lead.
