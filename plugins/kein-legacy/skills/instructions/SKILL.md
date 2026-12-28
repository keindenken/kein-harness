---
name: instructions
description: Use to write a repository's agent instructions into AGENTS.md, or with --check to review a whole instruction file and summarise what in it to move, reword, merge or cut, handing the rules whose existence is in question to /kein-legacy:deliberate by name. Review edits nothing.
argument-hint: "[--check [path]]"
---

# A repository's agent instructions

A review works on a whole instruction file. Whether one rule in it should exist is `/kein-legacy:deliberate`'s question, so a file that looks too long goes through `--check` first, which names the rules to take there.

Without `--check` this authors; with it, it reviews. Both judge against the `kein-legacy:standing-prompt` skill, so invoke it and read it whole before either: a hook asks for it only at an agent's first edit of an instruction file, and a review edits none.

The content lives in AGENTS.md, and CLAUDE.md is the single line `@AGENTS.md`. Codex and other vendors read AGENTS.md directly; Claude Code reads it directly only when no CLAUDE.md or CLAUDE.local.md sits in the working directory or above and the session supports it, so the import keeps it loaded either way, and one file serves every agent working in the repository.

## Authoring

**1. Settle the two files at the repository root.** CLAUDE.md here means `CLAUDE.md` or `.claude/CLAUDE.md`, since Claude Code loads either: a `.claude/CLAUDE.md` with content is moved like a root one, and the anchor is always the root CLAUDE.md, because an import resolves against the file that holds it. A CLAUDE.md whose only non-blank line is `@AGENTS.md` counts as empty.

| State | Action |
| :--- | :--- |
| neither has content | AGENTS.md is written from step 3; CLAUDE.md becomes the anchor |
| only CLAUDE.md has content | `git mv CLAUDE.md AGENTS.md` (plain `mv` when untracked), then write the anchor as a new CLAUDE.md |
| only AGENTS.md has content | write the anchor; AGENTS.md is extended in place |
| both have content | change neither; report what each holds and ask the user which governs |

The move changes no byte of the moved text. Whatever in it deserves changing becomes a review finding in the report, because moving and judging in one pass leaves no point where the user saw the text before it changed.

**2. Inspect before asking.** Read what an agent in this repository would find on its own: README, manifests and their scripts, CI configuration, existing docs, recent history. This rules questions out; nothing found here is written into AGENTS.md, since the agent will find it the same way.

**3. Ask one question at a time about what inspection could not establish** — the gotcha, the constraint whose reason is invisible, the convention that lives only in someone's head, which of two conflicting sources governs. Stop when the next answer would not change what an agent does. Ending with nothing to ask, and AGENTS.md short or empty, is a result, not a failure.

**4. Write the answers into AGENTS.md** under the standing-prompt rule, leaving existing lines as they are. Keep the file's language; a new file takes the user's. An answer that is a rule with no exceptions stays in AGENTS.md even where that rule would send it to configuration, because AGENTS.md reaches every vendor and a hook or deny rule binds Claude Code alone; the report names it as a candidate for `.claude/settings.json`, which this skill does not write.

**5. Report** what was moved, created, and added. When content was moved, run the review below over the moved text and include its findings, unapplied.

## Review (`--check`)

With no path, the targets are AGENTS.md and CLAUDE.md at the repository root. With a path, review it only if it matches a glob of `${CLAUDE_PLUGIN_ROOT}/hooks/standing-prompt-paths.txt`, the list of files the standing-prompt rule holds; otherwise say so and stop, because the rule was written for those files and holding other text to it produces findings nobody should act on.

Read each target whole. For every line that fails the rule, report where it is, the clause it fails (by the clause's bold lead), why it fails, and the change you would make, deletion included. A finding that the repository already shows something must name where it shows it. Paths and commands the target names are checked for existence too, since a dead one is a mechanical failure no reading catches. No findings is a valid result.

Where the question is whether a rule should exist at all rather than how it is written, the finding names `/kein-legacy:deliberate` instead of proposing an edit; that decision is not this skill's. A cut is a line that fails the writing rule because the reader gains nothing from it, such as one derivable from the repository; a misplaced line is a move and a duplicated one a merge, not a cut. A hand-off is a rule that passes the writing rule but whose worth is disputed.

End with a summary of the file by what each finding asks: lines to move (to configuration, a skill, a reference, or the commit message for a line's provenance), to reword, to merge with another line, to cut, and the rules handed to `/kein-legacy:deliberate`. A reader deciding what to do with the file reads this and not the list.

Edit nothing during review. The user approves findings afterwards and the edit follows then, so every change is read by someone before it lands.
