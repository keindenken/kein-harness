---
name: plan
description: For large work where what's wanted is clear but merging it in one go is hard, settles the approach and splits it into issues or documents that can be checked and merged separately. Call before answering with a plan when several decisions are hard to undo, the work must become several issues, or only a plan was asked for. Not for taking a single issue through implementation; `kein:work` settles that itself.
argument-hint: "[requirements document, issue or task]"
---

# Decide and split large work

No hard-to-undo decisions and nothing to split: answer in the conversation, no document or review.

The result is one parent document with the decisions, plus a few pieces of work ready to start. Don't implement.

If the goal or done criteria are vague, don't fill them in with a plan. Ask the user, or suggest `kein:interview`.

## 1. Decide

Take only decisions where the choice changes the result. For each, write:

- what you chose, what you rejected, and why
- what you would have to observe to change it

If checking a fact could change a decision, don't guess: run something now that shows it. If reading can't tell, build a small version in a temporary folder, then delete it. A decision that is hard to undo and that evidence can't settle goes to the user.

## 2. Split

- **Each piece works end to end.** Don't split by layer (screen, API, storage). Even if narrow, each should run all the way through so it can be checked and merged alone. If owning teams or deployment order force a split by layer, write the reason.
- **Most uncertain first.** Work that would change the whole plan if it turned out wrong comes early.
- **Set an order only where one piece can't start until another is done.** Say the rest can run in parallel.
- **A change that would break everything at once takes three steps:** add the new form beside the old, move the code that uses it over bit by bit, delete the old form last.
- **Don't detail distant work.** For what earlier work will change, write only goal and order; settle details when it starts.

No natural place to split: don't force it. Keep it as one and write why.

## 3. Write

The parent document or issue has the goal, decisions, list and order of the pieces, and what won't be done. Each piece ready to start has:

- **Goal:** what will be different
- **Done means:** the few things that decide whether it's finished, with the command or screen that checks them. Don't list every defect you can think of; that doesn't replace review after implementation and buries the main criteria
- **Leave alone**, and work that must finish first

Leave out implementation order and lines to edit; those are better decided from the code at the time. Give a path only when the location itself is a decision.

Write it where the repository keeps plans, else in `.agents/kein/plans/`. One file per piece ready to start: `kein:work` implements everything in the file it is given at once.

## 4. Get it reviewed

Give a new `kein:plan-reviewer` only the locations of the document, requirements and repository. Don't add your reasons or worries.

Check findings against the code; fix them, or write why not.

One review by default. Once more if a finding that must be fixed before implementation changed the approach. If the approach still wavers after that, don't keep reviewing: it is too big to settle at once, or something is left for the user to decide. Split it smaller or ask.

## 5. Get it confirmed

Show the user the decisions and the pieces, and get confirmation. If the repository works by issues, create them after that; without the permission or tool, give text the user can paste. Issues created before review may have someone starting on a plan that will change.

Name what to start first as `kein:work <file or issue>`.
