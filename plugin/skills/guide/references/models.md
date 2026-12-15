# Model catalog

Read this when you choose a worker's model or effort by hand instead of taking the tier. Models turn over fast, so each judgement names the source it came from.

## Reading the evidence

- **[Arena agent leaderboard](https://arena.ai/leaderboard/agent)** ranks models on real agent sessions: confirmed task success, praise against complaints, steerability, bash recovery, tool-hallucination avoidance. It is kept current and carries the newest models. Its margin is about ±1 to 3 points, so the top five are one group, not an order, and the rows run at different efforts.
- **Vendor launch tables** ([Opus 5.5](https://www.anthropic.com/claude-opus-5-5), [Sonnet 5.5](https://www.anthropic.com/claude-sonnet-5-5)) put the newest models next to their competitors. The vendor picks the harness and the effort, and the footnotes show it differs between models. The Sonnet 5.5 page also charts both 5.5 models at every effort level, which is the only effort curve the 5.5 generation has.
- **[DeepSWE](https://deepswe.datacurve.ai/)** runs 113 original long engineering tasks through one harness (mini-swe-agent) at every effort level, so it shows where a model's curve flattens and what each point costs. It is not Claude Code or Codex CLI, its margin is ±1 to 6 points, and the 2026-09-22 board predates opus-5.5, sonnet-5.5, fable-5.1 and gpt-6.1-sol.

A ranking from one source does not carry to another: gpt-5.6-sol scores 37.3% on Terminal-Bench 4.0, below opus-5 (52.3%), yet sits level with opus-5 at max effort on DeepSWE.

## Claude

- **`opus`** (5.5): The strongest Claude model on the vendor's tables, ahead of fable-5.1 and opus-5 on every row and of gpt-6-astra on Terminal-Bench 4.0 and FrontierCode, behind it on AutomationBench and Terminal-Bench-Science; second on Arena. On DeepSWE opus-5 gained little past high effort, and on the 5.5 launch curves opus-5.5 peaks at medium on FrontierCode while high adds 3.5 to 6.6 points elsewhere for about 1.35 times the cost. Take it when quality matters most; raise it to high for work that reviews or hunts for gaps.
- **`sonnet`** (5.5): Half opus-5.5's price. It beats opus-5.5 on Terminal-Bench 4.0 (70.6% against 66.4%) and trails it on FrontierCode (46.2% against 54.4%) and CursorBench (55.5% against 57.8%); third on Arena, level with astra. Take it when opus is not needed. Sonnet-5's weak DeepSWE result does not apply to it. Medium to high is its largest step on FrontierCode and CursorBench and a large one on every launch curve; past high only Terminal-Bench keeps climbing, and opus at medium usually buys more for less, Terminal-Bench aside.
- **`haiku`** (5.5): The alias runs Haiku 5.5 as of Claude Code 2.1.333. It is on none of the sources. Do not choose it on evidence.
- **`fable`** (5.1): No better than opus-5.5 on the evidence. The vendor's table has opus-5.5 ahead on every row, Arena has the two inside each other's margin, and on DeepSWE fable-5 sat 3 to 4 points under opus-5 at 1.5 to 1.9 times the cost. It has no tier. Name it only for a reason these numbers do not show.

## Codex

Sol and astra moved to 6.2 on 2026-11-17 ([launch post](https://openai.com/index/introducing-gpt-6-2-astra-sol)); the Arena and launch-table judgements below were made on the earlier versions and have not been re-read since. Terra is 6.1, which is what `ocs` runs.

- **`gpt-6.2-sol`** (`deep`): Its predecessor gpt-6.1-sol was in Arena's top group (fifth), and the launch post reports 6.2 a few points above it at the same price. Its DeepSWE predecessor gpt-5.6-sol climbs steadily with effort and high to xhigh bought 2 points for 35% more cost. The tier runs it at medium: the launch post reports better results on hard tasks with fewer output tokens and gives no per-effort curve for sol.
- **`gpt-6.2-astra`**: A class above sol. Its predecessor gpt-6-astra was in Arena's top group (fourth), and the launch post reports 6.2 several points above it at a lower price. gpt-6-astra beats opus-5.5 on AutomationBench and Terminal-Bench-Science, and on DeepSWE gpt-6-astra is flat at 73% from medium to max, so start at medium and do not pay for more until 6.2 is measured. It has no tier; name it for the strongest Codex worker.
- **`gpt-6.1-terra`** (`standard`): On none of the sources. Its DeepSWE predecessor gpt-5.6-terra was weak below max (54% at high, 70% at max); whether 6.1 still is has not been measured. The tier already runs it at high; raise it further for hard work, or pick another model.
- **`gpt-6-luna`**: Far below the top group on Arena (twenty-fifth). Its DeepSWE predecessor gpt-5.6-luna is the cheapest of all but falls apart on hard tasks at medium and under (11%) and needs xhigh or max (57%, 67%). Use it for light work, and never at low effort on hard tasks.
