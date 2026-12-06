# /kein:deliberate verdicts for the two rules paralplan adds over ralplan's text

Date: 2026-12-06. Spec: `.agents/kein/plans/parallel-ralplan.md` D5 and D6. The owner had already ruled that a toss waits for confirmation and that the skill is named paralplan. The deliverable asked of `/kein:deliberate` was a verdict per rule and the wording constraints the skill text follows. Neither rule removes anything, so none of the four removal moves applies.

## Rule 1: the batch point — add

With several runs in flight, the lead records every owner question on the board and puts them to the owner together when no slot can advance, in place of ralplan's and `/plan`'s "Ask the user immediately" lines.

- It forbids only asking the moment one slot is blocked. When the blocked slot is the only one that can move, the behaviour is the same as asking now, so the best behaviour is not blocked.
- The consumer is the owner, who gets one message per batch instead of one per run.
- It overlaps the two quoted lines but does not duplicate them: it is one override that quotes them and settles precedence.
- With one slot the result equals ralplan's rule, so no off-switch is needed. The skill is user-only, so it costs nothing in other runs.
- Wording constraints the skill follows: the condition is that no slot can advance, never a time or a count of questions; the skill says the rule replaces the two quoted lines and gives no rationale paragraph; one mechanical clause only, that the answer's durable home is the plan and the board is transient.

## Rule 2: toss after confirmation — add

An approved plan is tossed with `ocs state paralplan toss` only after the owner confirms it in the conversation, batched with the questions.

- A toss launches a write-capable session in a new worktree, which is outward-facing and hard to reverse. The command would pass its gates without a confirmation, so only prose can hold the rule; a `--confirmed` flag would be self-declared and is not built.
- The best behaviour is not blocked: the confirmation rides in the question batch, so it adds no message.
- The confirmation must not spread to another toss, as `--owner-ruling` applies to one toss only.
- Wording constraints the skill follows: the confirmation is per slot and must be in the conversation; the rule is not written as "never", because an owner who says in so many words to toss plans as they are approved has confirmed those slots in advance; one rule line and one mechanical clause, no rationale paragraph.
