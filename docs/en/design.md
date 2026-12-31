# Why kein is built this way

**English** | [한국어](../ko/design.md)

kein 2.0 was written from an empty page after a much larger 1.x. This page gives the reasons behind the choices you are most likely to question.

## No step is enforced

1.x ran work through a state machine that refused to continue until each step was recorded. Looking back over its runs, we found no real defect that this had stopped.

So 2.0 states the goal of each stage and how to check it, and leaves the method to the model. A skill exists only where a model tends to go wrong alone or cannot know something. When an instruction makes no difference in a comparison, we remove it.

## The hooks stop two things

A hook cannot weigh the situation, so it is right only where the mistake is hard to undo or damages someone else's work.

- **A subagent changing shared git state.** Several agents can work in one checkout. A commit, revert or branch switch by one can mix up or lose what another is doing.
- **A member editing outside its role's paths.** Another session may be responsible for those files.

The `kein` record also refuses two things: a review while a check is failing, and parallel tasks whose paths overlap. Everything else is an instruction that the model can set aside when the situation calls for it. Neither hook is a security boundary. For that, use Claude Code's permission settings.

## The reviewer is not told why

The session that wrote a change knows its reasons, and reads the code in their light. The reviewer therefore starts fresh, with the goal, the done criteria and the change. Its findings are still opinions, so the lead checks each one against the code before acting on it.

One review is the default. Another follows only if the fixes changed the approach.

## Roles are for tools and rules

A role does not tell the model that it is an expert designer. It sets what differs in practice: the starting folder, the files it may edit, the MCP servers, and the rules of that area. Every session then reads only what concerns it, and the backend's test rules stay out of a design conversation.

## Assumptions are written down as assumptions

People answer from the example that comes to mind, and agree easily to suggestions about things they have not considered. `interview` therefore keeps what you decided apart from what was assumed, and `plan` and `work` report what they decided for you.

## The instructions are in English

They are read in every session, so their length matters. The first version was in Korean; the English one uses about half the tokens and gave comparable results on the same tasks. Claude still answers in your language. The session you open writes documents in it too; members and subagents follow the repository's language.
