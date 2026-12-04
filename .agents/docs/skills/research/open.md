# `research`: what is still open

## The skill converges on one direction where parallel divergent attempts would find more

Raised by the owner on 2026-11-29, not yet worked on. The skill runs one decomposition at a time: lanes in a round share one framing, and the next round opens only when an audit names a blind spot and a lane to fill it (`plugin/skills/research/SKILL.md` § 정지 규칙). Rounds 3-5 of `.agents/kein/research/261128-prose-and-skill-ideas.md` showed the cost. Every lane measured demand from past transcripts, every audit corrected that framing from inside it, and three rounds passed before the owner pointed out that past usage cannot show a capability nobody knows about (`7299c50`).

The owner's counter-model comes from a high scorer at AI TOP 100. That participant attached one agent to each chat and attacked the problem with many methods at once. When one worked they propagated it, and when one did not they switched quickly. The owner names fixation on one direction as the cause of their own elimination there. The owner also says token cost is not the constraint here. Orca and a Chrome browser are available, and the owner will connect other tools on request, so lanes that read only files or the web are a choice the skill makes, not a limit of the environment.

This is also why the skill body is still Korean. Unfinished shipped skills stay in Korean, and this one is not finished.

**What a redesign would have to answer:**
- How the skill opens several framings or methods in parallel from the start, not only several sources under one framing.
- How it propagates what worked across lanes and drops what did not, without waiting for a round boundary.
- How it uses the tools at hand (a browser, Orca workers, other vendors, measurement) as lanes.
- What replaces the audit-gated stop rule when divergence is the default.

**Reopen when** the owner asks to work on the research skill.

## The `research` skill has not been checked against its own falsifying questions

`.agents/kein/research/` now holds seven artifacts, from `260919-llm-wiki-design.md` (2026-09-19) to `261129-review-kinds.md`, but whether any run answered the memo's falsifying questions — separating a blind spot from a reachability failure, whether the round section is enough to resume from, and whether all three lanes fired — has not been checked.
