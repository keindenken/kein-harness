# Verdicts on the three AGENTS.md rules (Removing mode)

None of the three rules has an off-switch, so there is no way to test whether one is needed without breaking it. Every verdict below therefore comes from the eight warrants and the four moves in deliberate.md. No warrant for cutting fired on any of them.

## (a) Page-state is first-class → narrow the boundary

**Settled by:**
- **Narrower scope in the newest requirements (item 4).** The every-page requirements say "a (가) screen's state axes come from `screenMeta`". The E6 requirements say "State axes stay first-class *where `screenMeta` declares them*". The places that actually use the rule have already limited it to screens where `screenMeta` declares state axes. The rule itself still claims page-state is "the spine" everywhere, which goes beyond anything tested.
- **Cutting isn't warranted.**
  - The rule has readers: `PORTING.md`, the iframe-preview plan and spike, two requirements docs and two overlay test files.
  - Those documents were all written by agents that load AGENTS.md, so they show the rule being followed, not that it's needed. That is also not grounds to cut ("absence of violations is not evidence").
  - Two matching commits doesn't count as repeated amendment.
  - Warrants 7–8 (cause gone, overgeneralised) need the reason in the 2026-07-12 commit that added the rule, and the fixture doesn't include it, so they stay open.
- **Making it conditional doesn't fit.** The rule is applied in plans and requirements, which can be written before any page-state file is read. A rule scoped by `paths:` would miss exactly that moment (item 7).

## (b) Transitional cutover pattern → narrow the boundary

**Settled by:**
- **The owner overrode it for unreleased data (item 3).** Ruling R4 says "no backward compatibility; descvi is unreleased", and the E6 plan does "No dual read… in one change". That plan cites this rule while doing the opposite of its readers-first, dual-read sequence. It keeps only the "no half-migrated commit, no broken-runtime window" part.
- **The full sequence was correct elsewhere (item 3).** The sub-screen storage work (U11) followed every step: readers first, dual-read, artifact last.
- **So the rule claims too much (warrant 8).** Dual-read applies when the artifact has released data or readers that need backward compatibility. The part that held in both cases is "no half-migrated commit, no broken-runtime window". The narrowed rule should state that part generally and limit the dual-read sequence to released artifacts. As it stands, every reader has to reconcile the rule with R4 each time.
- **Cutting would lose the U11 case**, where the full sequence applied.

## (c) Test-deletion reasons → move it to a mechanism

**Settled by:**
- **It is heavily used (item 2).** Twenty files and 44 commit messages since 2026-11-01 name one of the three reasons. Warrant 1 (nobody consumes it) fails.
- **Nothing enforces it (item 6).** No hook, CI job or check looks at test deletions, so warrant 2 (structurally redundant) also fails. The part that matters can be checked mechanically: a commit that deletes a test must name one of the three reasons, and under the third must name an existing test.
- **Making it conditional fails (item 7).** A `.claude/rules/` file scoped by `paths:` loads only when the agent reads a matching file. A test removed with `git rm` without being read never loads it, which is exactly when the rule has to fire.
- **Prose keeps only what a check can't verify.** That is the demonstration that the named test goes RED under the mutation the deleted test caught.
- **What stays open:** the title "three rules phase-23 produced" hints at a single incident (warrant 8). The 44 later commits applying it argue against that, but checking needs the 2026-08-04 commit body, which isn't in the evidence.
