# Vendor launch tables and the Arena agent leaderboard

Collected 2026-10-04 to cover the models DeepSWE's 2026-09-22 board does not have. The three sources measure different things and are not interchangeable; `plugin/skills/dispatch/references/models.md` says which is good for what.

## Anthropic, Claude Opus 5.5 (released 2026-09-22)

https://www.anthropic.com/claude-opus-5-5. Price per million tokens: input $4, output $20, cache reads $0.20 (Opus 5: $5, $25, $0.50).

| benchmark | Opus 5.5 | Fable 5.1 | Opus 5 | GPT-6 Astra | GPT-5.6 Sol |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Terminal-Bench 4.0 | 66.4% | 55.8% | 52.3% | 57.9% | 37.3% |
| FrontierCode v1.1 (Main) | 54.4% | 50.3% | 48.0% | 53.3% | 47.5% |
| CursorBench 4.0 | 57.8% | 51.8% | 46.6% | — | 41.7% |
| GDPval-AA v2.1 | 1846 | 1735 | 1708 | 1542 | 1588 |
| AutomationBench | 40.0% | 31.4% | 26.9% | 41.4% | 28.8% |
| Humanity's Last Exam | 67.7% | 65.6% | 63.6% | 57.2% | — |
| Terminal-Bench-Science 0.1 | 58.7% | 52.6% | 29.0% | 64.6% | 22.4% |
| OSWorld 2.1 | 81.8% | 80.7% | 74.0% | — | — |
| Chartography | 89.0% | 88.4% | 83.4% | — | — |

Footnotes on the page: Terminal-Bench 4.0 ran Opus 5.5 at xhigh effort and GPT-6 Astra at high, standard error ±2.6 points for Opus 5.5; AutomationBench is run by Zapier; Terminal-Bench-Science has a standard error of ±3.5 to 5 points and the public leaderboard differs slightly.

## Anthropic, Claude Sonnet 5.5 (released 2026-09-28)

https://www.anthropic.com/claude-sonnet-5-5. Price per million tokens: input $2, output $10, cache reads $0.20.

| benchmark | Sonnet 5.5 | Opus 5.5 | Sonnet 5 | GPT-6 Sol |
| :--- | :--- | :--- | :--- | :--- |
| Terminal-Bench 4.0 | 70.6% | 66.4% | 10.3% | — |
| FrontierCode 1.1 (Main), Sonnet 5.5 at Max | 46.2% | 54.4% | 42.4% | 49.3% |
| CursorBench 4.0 | 55.5% | 57.8% | 34.1% | — |
| GDPval-AA v2.1 | 1844 | 1846 | 1449 | — |

The page names the comparison model "GPT-6 Sol" where the Opus 5.5 page says "GPT-5.6 Sol"; which one it means is not stated. It does not mention Fable 5.1.

## Arena agent leaderboard (updated 2026-10-02)

https://arena.ai/leaderboard/agent. 2,158,478 sessions over 51 models. It ranks how well a model orchestrates tools in real agentic tasks, from confirmed task success, user praise against complaints, steerability, bash command recovery and tool-hallucination avoidance. The score is "net improvement" with a confidence margin; the setting is the one the model ran at.

| rank | model (setting) | net improvement |
| :--- | :--- | :--- |
| 1 | Claude Fable 5.1 (Max) | 14.31% ±1.90 |
| 2 | Claude Opus 5.5 (High) | 13.82% ±2.17 |
| 3 | Claude Sonnet 5.5 (Max) | 12.52% ±3.09 |
| 4 | GPT-6 Astra (Max) | 12.27% ±2.23 |
| 5 | GPT-6.1 Sol (Max) | 11.23% ±2.76 |
| 9 | Claude Opus 5 (Max) | 7.92% ±1.47 |
| 25 | GPT-6 Luna (Max) | 1.35% ±1.07 |

Rows 6 to 8 and everything else were not read. Haiku and GPT Terra were not among the rows the page summary showed, which is not the same as being absent from the board.

## What the three disagree on

- Fable 5.1 against Opus 5.5: Anthropic's table puts Opus 5.5 ahead on every row; Arena puts Fable 5.1 (Max) first and Opus 5.5 (High) second, inside each other's margin. The settings differ (Max against High), and Arena's score is built from session signals rather than a fixed task set.
- Sonnet 5.5 against Astra: Arena's 12.52% ±3.09 and 12.27% ±2.23 are a tie, not an ordering.
- GPT-5.6 Sol scores 37.3% on Terminal-Bench 4.0 in Anthropic's table, below Opus 5 (52.3%) and Fable 5.1 (55.8%); on DeepSWE the same generation sits above Opus 5 at max effort. A ranking taken from one benchmark does not carry to another.
