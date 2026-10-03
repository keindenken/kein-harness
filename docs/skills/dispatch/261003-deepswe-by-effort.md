# DeepSWE by reasoning effort

Source: https://deepswe.datacurve.ai/ (leaderboard last updated 2026-09-22, copied 2026-10-03). Harness: mini-swe-agent for every model. 113 tasks, four runs per configuration; the margin after `±` is the leaderboard's own.

Columns are pass@1, average cost per task, output tokens per task, and steps per task. Effort levels are the ones the leaderboard lists; a model with no row at a level was not run there.

| model | effort | pass@1 | avg cost | out tok | steps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| gpt-6-astra | xhigh | 74%±3% | $4.43 | 30k | 29 |
| claude-opus-5 | max | 74%±4% | $11.84 | 118k | 99 |
| gpt-6-astra | high | 73%±3% | $3.92 | 27k | 27 |
| gpt-6-astra | max | 73%±1% | $7.50 | 61k | 28 |
| claude-opus-5 | xhigh | 73%±3% | $9.07 | 92k | 89 |
| claude-opus-5 | high | 73%±2% | $6.08 | 64k | 73 |
| gpt-6-astra | medium | 73%±3% | $3.08 | 20k | 26 |
| gpt-5.6-sol | max | 73%±3% | $6.46 | 60k | 61 |
| gpt-5.6-sol | xhigh | 71%±1% | $3.60 | 41k | 44 |
| claude-fable-5 | xhigh | 70%±3% | $13.41 | 80k | 68 |
| claude-fable-5 | max | 70%±4% | $21.63 | 119k | 88 |
| gpt-5.6-terra | max | 70%±3% | $3.96 | 72k | 76 |
| gpt-5.6-sol | high | 69%±1% | $2.66 | 28k | 37 |
| claude-opus-5 | medium | 69%±1% | $3.29 | 37k | 52 |
| claude-fable-5 | high | 69%±1% | $9.18 | 57k | 59 |
| gpt-5.6-luna | max | 67%±4% | $0.61 | 73k | 102 |
| gpt-6-astra | low | 67%±1% | $1.60 | 11k | 20 |
| claude-fable-5 | medium | 65%±4% | $6.09 | 40k | 48 |
| gpt-5.6-sol | medium | 61%±2% | $1.42 | 18k | 31 |
| gpt-5.6-terra | xhigh | 60%±2% | $1.70 | 40k | 43 |
| claude-fable-5 | low | 60%±3% | $3.76 | 25k | 38 |
| claude-opus-5 | low | 58%±2% | $1.66 | 20k | 36 |
| gpt-5.6-luna | xhigh | 57%±2% | $0.31 | 45k | 71 |
| claude-sonnet-5 | max | 54%±4% | $26.40 | 214k | 268 |
| gpt-5.6-terra | high | 54%±4% | $0.91 | 22k | 34 |
| claude-sonnet-5 | xhigh | 50%±3% | $11.89 | 121k | 186 |
| claude-sonnet-5 | high | 48%±5% | $7.43 | 87k | 147 |
| gpt-5.6-sol | low | 45%±2% | $0.82 | 11k | 23 |
| gpt-5.6-luna | high | 44%±3% | $0.16 | 26k | 49 |
| claude-sonnet-5 | medium | 40%±3% | $4.08 | 57k | 108 |
| gpt-5.6-terra | medium | 35%±3% | $0.47 | 12k | 25 |
| claude-sonnet-5 | low | 31%±1% | $2.19 | 36k | 77 |
| gpt-5.6-terra | low | 24%±1% | $0.34 | 8.6k | 21 |
| gpt-5.6-luna | medium | 11%±1% | $0.04 | 8.2k | 24 |
| gpt-5.6-luna | low | 2%±1% | $0.01 | 3.1k | 12 |

## What it does not say

- It measures how well a model solves long engineering tasks. It does not measure speed, and output tokens and steps are not a proxy for it: they scale with how hard a task is for the model, so a hard task's counts say nothing about an easy one's.
- The models the harness runs under `ocs` are `gpt-6.1-sol` and `gpt-6-luna`, which are not in the leaderboard; the 5.6 rows are the nearest generation. The Claude rows are the 5 generation, not 5.5, and `fable` is 5, not 5.1. Haiku is not in it.
