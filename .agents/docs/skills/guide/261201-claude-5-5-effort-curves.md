# Claude 5.5 by reasoning effort, from the Sonnet 5.5 launch page

Source: https://www.anthropic.com/claude-sonnet-5-5, read 2026-12-01. The "Accuracy vs. cost" charts are drawn from CSV embedded in the page's HTML (`series,x,y,label` rows), so the numbers below are the chart's own, not read off a picture. x is cost per task in USD at API prices, y is the score. The vendor chose the harness and published no margin. FrontierCode ran in Claude Code: its footnote blames Sonnet's drop at max on the code-review skill splitting work across many subagents, which timed out or edited beyond the task twice in the cases examined.

Columns are low / medium / high / xhigh / max.

| benchmark | model | score | cost per task |
| :--- | :--- | :--- | :--- |
| FrontierCode v1.1 main | Opus 5.5 | 47.3 / 54.6 / 54.0 / 51.4 / 54.4 | 0.40 / 0.80 / 1.09 / 2.25 / 6.19 |
| FrontierCode v1.1 main | Sonnet 5.5 | 29.3 / 36.5 / 49.4 / 52.1 / 46.2 | 0.19 / 0.24 / 0.42 / 1.59 / 20.78 |
| Terminal-Bench 4.0 | Opus 5.5 | 38.5 / 57.6 / 64.2 / 66.4 / 64.8 | 1.29 / 2.94 / 3.88 / 7.35 / 11.24 |
| Terminal-Bench 4.0 | Sonnet 5.5 | 20.0 / 28.8 / 43.0 / 61.5 / 70.6 | 0.76 / 0.83 / 1.94 / 5.30 / 12.54 |
| CursorBench 4.0 | Opus 5.5 | 43.7 / 52.5 / 56.0 / 56.0 / 57.8 | 1.17 / 2.91 / 3.97 / 6.98 / 13.43 |
| CursorBench 4.0 | Sonnet 5.5 | 35.8 / 39.2 / 47.8 / 53.1 / 55.5 | 0.50 / 0.70 / 1.67 / 3.88 / 9.67 |
| AA-Briefcase v1.1 (Elo) | Opus 5.5 | 1285 / 1642 / 1705 / 1780 / 1822 | 1.15 / 4.40 / 6.27 / 12.27 / 21.05 |
| AA-Briefcase v1.1 (Elo) | Sonnet 5.5 | 1264 / 1461 / 1634 / 1746 / 1811 | 0.87 / 1.64 / 3.95 / 9.63 / 29.19 |

The same charts carry Sonnet 5 and GPT-6 Sol (GPT-5.6 Sol on Terminal-Bench and CursorBench); they are in the page and not copied here.

## What it says

- Opus 5.5 peaks at medium on FrontierCode, the benchmark closest to "would this change be merged". Elsewhere high adds 3.5 to 6.6 points, or 63 Elo, for 1.3 to 1.4 times the cost.
- Medium to high is Sonnet 5.5's largest step on FrontierCode (12.9) and CursorBench (8.6), and a large one on Terminal-Bench (14.2, behind high to xhigh's 18.5) and AA-Briefcase (173 Elo, behind low to medium's 197), for 1.8 to 2.4 times the cost. Past high, FrontierCode gains 2.7 points for 3.8 times the cost while Terminal-Bench keeps climbing (18.5 points for 2.7 times).
- Sonnet at xhigh is mostly a worse buy than Opus at medium: FrontierCode 52.1 at $1.59 against 54.6 at $0.80, CursorBench 53.1 at $3.88 against 52.5 at $2.91. Terminal-Bench is the exception (61.5 at $5.30 against 57.6 at $2.94).

## What it does not say

- Cost is API price per task. A subscription spends usage limits, which weigh models differently.
- One run per point as far as the page shows, with no margin, so the 0.6-point gap between Opus medium and high on FrontierCode is not an ordering.
- Nothing about Haiku 5.5, which the `haiku` alias runs as of Claude Code 2.1.333.
