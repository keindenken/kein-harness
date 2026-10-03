# Model catalog

Read this when you choose a worker's model or effort by hand instead of taking the tier. Models turn over fast, so each judgement names the source it came from.

## Reading the evidence

- **[Arena agent leaderboard](https://arena.ai/leaderboard/agent)** ranks models on real agent sessions: confirmed task success, praise against complaints, steerability, bash recovery, tool-hallucination avoidance. It is kept current and carries the newest models. Its margin is about ±1 to 3 points, so the top five are one group, not an order, and the rows run at different efforts.
- **Vendor launch tables** ([Opus 5.5](https://www.anthropic.com/claude-opus-5-5), [Sonnet 5.5](https://www.anthropic.com/claude-sonnet-5-5)) put the newest models next to their competitors. The vendor picks the harness and the effort, and the footnotes show it differs between models.
- **[DeepSWE](https://deepswe.datacurve.ai/)** runs 113 original long engineering tasks through one harness (mini-swe-agent) at every effort level, so it shows where a model's curve flattens and what each point costs. It is not Claude Code or Codex CLI, its margin is ±1 to 6 points, and the 2026-09-22 board predates opus-5.5, sonnet-5.5, fable-5.1 and gpt-6.1-sol.

A ranking from one source does not carry to another: gpt-5.6-sol scores 37.3% on Terminal-Bench 4.0, below opus-5 (52.3%), yet sits level with opus-5 at max effort on DeepSWE.

## Claude

- **`opus`** (5.5): The strongest Claude model on the vendor's tables, ahead of fable-5.1 and opus-5 on every row and of gpt-6-astra on Terminal-Bench 4.0 and FrontierCode, behind it on AutomationBench and Terminal-Bench-Science; second on Arena. On DeepSWE opus-5 gained little past high effort. Take it when quality matters most.
- **`sonnet`** (5.5): Half opus-5.5's price. It beats opus-5.5 on Terminal-Bench 4.0 (70.6% against 66.4%) and trails it on FrontierCode (46.2% against 54.4%) and CursorBench (55.5% against 57.8%); third on Arena, level with astra. Take it when opus is not needed. Sonnet-5's weak DeepSWE result does not apply to it.
- **`haiku`** (4.5): An older generation, on none of the sources. Do not choose it on evidence.
- **`fable`** (5.1): No better than opus-5.5 on the evidence. The vendor's table has opus-5.5 ahead on every row, Arena has the two inside each other's margin, and on DeepSWE fable-5 sat 3 to 4 points under opus-5 at 1.5 to 1.9 times the cost. It has no tier. Name it only for a reason these numbers do not show.

## Codex

- **`gpt-6.1-sol`**: In Arena's top group (fifth). Its DeepSWE predecessor gpt-5.6-sol climbs steadily with effort and high to xhigh bought 2 points for 35% more cost, so high is the default for good reason.
- **`gpt-6-astra`**: A class above sol and in Arena's top group (fourth). It beats opus-5.5 on AutomationBench and Terminal-Bench-Science, and on DeepSWE it is flat at 73% from medium to max, so start at medium and do not pay for more. It has no tier; name it for the strongest Codex worker.
- **`gpt-5.6-terra`**: Weak below max on DeepSWE (54% at high, 70% at max) and not on the newer sources. Raise its effort, or pick another model.
- **`gpt-6-luna`**: Far below the top group on Arena (twenty-fifth). Its DeepSWE predecessor gpt-5.6-luna is the cheapest of all but falls apart on hard tasks at medium and under (11%) and needs xhigh or max (57%, 67%). Use it for light work, and never at low effort on hard tasks.
