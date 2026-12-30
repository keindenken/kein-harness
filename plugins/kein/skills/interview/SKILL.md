---
name: interview
description: When what to build is vague, talks with the user to settle the goal, scope and done criteria, and leaves them in a document or issue. Call before planning or implementing when the user hasn't worked out what they want, requests contradict each other, or several decisions remain that only the user can make. Not when a question or two settles it or the code has the answer.
argument-hint: "[idea or problem]"
---

# Interview

This isn't taking down what the user already knows. It is finding what they haven't said, haven't thought about, or remember wrongly. People tend to answer from whatever example comes to mind, and to accept a suggestion as is when they haven't thought about the question.

Don't implement during the interview. If the original request included implementation, continue after the document is approved; if only an interview was asked for, end with the document.

## Start

Don't ask for facts you can look up. Do ask about contradictions you find in code and documents.

Make the first question open-ended, about a real scene: what happened the last time they hit this problem, how they deal with it now. For something new they've never lived through, ask who will use it first, and when.

Keep a draft at `.agents/kein/requirements/YYMMDD-<title>.md` and write things down as they come up; it survives the conversation being summarised. If the repository has a set place, use that.

## Asking

- **Build the next question from the answer you just heard.** Don't just work through the questions you had at the start. A new word, an exception or a hesitation in the answer: ask about that first.
- **Ask about motive, flow and exceptions open-endedly.** Offer choices only when the fork is clear and you can say what differs on each side.
- **Recommend only with grounds.** Where the answer is the user's experience or taste, a recommendation gets you agreement instead of their thinking. If they keep picking your recommendation, switch to open questions or concrete scenes.
- **One topic at a time.**
- **Hard to answer in words: show.** For screens and flows, have them pick from two or three simple drafts that clearly differ.

## Handling answers

Don't turn answers straight into requirements. First tell what kind of answer it is.

| Answer | What to do |
|---|---|
| Decision: clearly chosen or stated | Write it as is, with the reason if given. If it contradicts an earlier answer, show both side by side and ask again |
| Example: "something like this, say" | Don't turn the example into a rule. Offer one similar but different case and ask how far the same thing holds |
| Memory: "I think it used to work that way" | Check in code, history or records. If it differs, show what you found. Can't check: write it as an assumption |
| Feeling: a wish without specifics | Not decided. If they hesitate or agree weakly when you turn it into a number or feature, it still isn't a decision. Keep it as an assumption |

## Finishing

Running out of questions isn't the end. Using only what was settled, walk through real use in writing from start to finish and show the user: one ordinary scene, one that fails or hits an exception. Any point where the settled decisions don't tell you what happens next is a missing decision. Ask about it.

When the scenes hold to the end, ask last: "If we built exactly this and you didn't like it, what would be the reason?"

If the user wants to stop, write what's left as assumptions and finish.

## The document

- Goal and reason
- Scenes of use
- What was decided, and why
- Done criteria: checkable by command or on screen, failure behaviour included
- What won't be done
- **Assumptions:** unchecked memories, feelings, things you decided for them, each with how to check it

**Assumptions live only under assumptions.** If a number or behaviour from one is also needed under decisions or done criteria, mark it `(assumption)` there. Under what won't be done, put only what the user chose to leave out. Whoever implements it reads an unmarked assumption as the user's decision.

Show the whole document and get approval. Point out separately any assumption that would change the result a lot if wrong. If the repository works by issues, create the issue after approval; without the permission or tool, give text the user can paste.

Next: `kein:plan` if it needs splitting into several issues, otherwise `kein:work`.
