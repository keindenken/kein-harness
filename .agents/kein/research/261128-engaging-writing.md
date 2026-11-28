# Engaging writing from agents: marketing copy and other prose

Date: 2026-11-28. Status: **incomplete.** Round 1 was audited and its read-only corrections applied (round 1b). Round 2 (genre methods) was added at the owner's redirection, and round 3 measured this repository's agent-written prose; both were audited and corrected. The audit named two blind spots with a reading lane (owner corrections, public A/B archive) and one experiment; they are left for the owner (see Open).

## Question

As briefed:

> How can agents write marketing copy and other prose (READMEs, landing pages, release notes, docs, posts; Korean and English) that is genuinely engaging rather than flat or slop-like? Find (1) what craft sources say makes such writing work, (2) what existing agent skills/prompts for writing and marketing do and whether any evidence shows they improve output, (3) how "taste" in writing can be evaluated for agent output, and (4) what this implies for a kein writing/marketing skill or the writer role.

The owner added during the run that kein's `writer` role is focused on writing about the codebase (`agents/writer.md:10`: "Code documentation is the usual case").

## Answer

**Short form (a hypothesis, not a measured result; corrected in round 1b).** The working hypothesis is that the flavour of good copy comes mostly from material the model does not have: the specific fact, the customer's own words, the author's voice, the reader's situation. Craft advice and practitioner self-reports point that way. No source measured it on the same brief with and without such material, so it stays a hypothesis until kein's own eval runs (Open). Getting the material and letting a reader with taste choose among candidates follow from it; a set of rules comes last. A rule-based rewrite pass was preferred over raw output in the one blind test found, while a different kind of tell grew under it. The evaluation that matters is a named reader's pairwise preference, and for marketing, a live outcome. LLM judges are a coarse filter, not taste. Which reader's taste is the target is the owner's decision, because expert and general readers disagree (§5).

### 1. Raw material from the person (hypothesis: the main lever)

- **Craft (prescribed).** The canon's engagement levers are specificity and concreteness, and both need facts:
  - Hopkins, *Scientific Advertising* ch. 7: "Platitudes and generalities roll off the human understanding like water from a duck", and "a man who makes a specific claim is either telling the truth or a lie" (lane A read a reproduced edition).
  - Heath & Heath, *Made to Stick*: concrete, credible, testable ideas (publisher sample on loc.gov).
  - 강원국, 『대통령의 글쓰기』, quoting Roh Moo-hyun: "단 한 줄로 표현할 수 있는 주제가 생각나지 않으면, 그 글은 써서는 안 되네" (secondary source, dailytw.kr; the book was not opened).
- **Practitioners (said).** Interviewing or dictating before drafting is reported by 4 independent practitioners. Feeding whole past samples rather than a summarised "style description" is reported by 6. Glossaries and fact sheets for technical text are reported by 3, with before/after examples.
  - Otso Karvinen, otsokarvinen.fi, Nov 2026: a draft written first and filled in with his answers afterwards "sounded like somebody else was writing". Reversing the order fixed it.
  - Ian Brodie, unsnooze.ianbrodie.com, 2024-07-26 (lead opened it): summarising your style for the model "just doesn't work", like shrinking an image and blowing it back up. With 15 full newsletters in context, drafts were "50%-90% usable" (self-reported).
  - Daangn engineering (Medium, May 2026): "write as if a PM reads it" left release notes "거의 그대로" (almost unchanged). A term-conversion glossary is what changed them.
- **Research (prescribed).**
  - Preference tuning narrows output. In Padmakumar & He, ICLR 2024, arXiv 2309.05196 (ID and abstract confirmed in round 1b), it was InstructGPT, not base GPT-3, that reduced content diversity. Zhang et al., arXiv 2510.01171, attribute mode collapse to "typicality bias in preference data".
  - Wenger & Kenett, arXiv 2501.19361 (abstract read in round 1b, truncated before the prompt result; the "helped only slightly" detail is lane B's snippet): LLM responses are much more similar to each other than human responses are. This shows instructions are weak; it does not show what works.
  - Chakrabarty, Ginsburg & Dhillon, arXiv 2510.13939v5 abstract (lead and auditor read it): three frontier models emulating 50 authors by "in-context prompting" were "strongly disfavored by MFA readers" for quality (OR=0.13) against MFA-trained writers imitating the same authors. Fine-tuning on each author's complete works reversed that (OR=1.87). The abstract attributes the reversal to fine-tuning removing "detectable AI quirks that penalize in-context outputs" (flagged by detectors 3% against 97%).
  - What this does and does not show (round 1b): the abstract does not say what was in the in-context prompt, so it does not show that samples failed. Fine-tuning is a model-side change kein cannot make, not material in context. It does suggest that tells drive expert dispreference, which bears on §2.
  - So in-context instructions and samples did not reach expert-level voice. More material moved further than more instruction.
- **Existing skills (prescribed; the lead read the clones).**
  - mattpocock's `writing-fragments` interviews the author "relentlessly" to collect fragments before any structure exists.
  - `writing-shape` and `writing-beats` then have the author pick among 2-3 openings.
  - marketingskills `copywriting` (v2.3.6) diagnoses the input first, as blank, real voice present, or point edit. It says: "Most bad AI copy comes from imposing the model's taste on a marketer who already made good choices."
- **Local case (happened, n=1, judged by the lead).** In this session's README rewrite (commit `0c18100`), the lead's opinion is that the strongest addition was a real carried finding quoted from an execute receipt. The owner's three corrections were about reader fit, not missing material: an unexplained jab, `/kein:ping` in the quick start, and English examples left in the Korean page. Whether a rule could have caught them is the lead's opinion (probably not the first two; a language check could catch the third). This case points at the reader as much as at material.

### 2. Subtractive rules: preferred in the one test, and they trade one tell for another

- **The one blind measurement of a rule-based pass.** A third-party study of `humanizer`, blader/humanizer issue #229 (`gh api repos/blader/humanizer/issues/229`), found:
  - **its main result:** the rewrite pass was preferred over raw output 16/16 in blind pairwise judging. A rule-based pass does make drafts better to read, on this evidence;
  - secondary measures from the same study: the pass took "AI vocabulary" tells from 70 to 0 and typography tells from 60 to 0;
  - it raised "uniform beat rate" from 60 to 101 and "aphoristic closers" from 38 to 61;
  - the author's reading: "uniform good shape is itself a tell".
  - The judges were all language models from one family, and only 77 of 144 planned trials ran.
- **Practitioners.**
  - WonderX, blog.wonderx.co.kr, 2026-11-09 (lead opened it): a Korean tell scanner (`stop-slop-ko`) passed a document whose cover title still read as AI-written. "PASS는 규칙에 안 걸렸다는 뜻이다. 사람이 쓴 글이라는 뜻은 아니다" (PASS means no rule was tripped, not that a person wrote it).
  - Thoughtworks with Sam Paech, Aug 2026: telling a model not to write a word can make it more likely.
  - r/copywriting: "the more writing guidelines... the more it sounds like total slop" (assertion).
- **Research.** Paech et al., *Antislop*, arXiv 2510.15061 abstract (lead read it): some patterns appear "over 1,000x more frequently in LLM output than human text". Token banning "becomes unusable at just 2,000" patterns. The working fixes are a backtracking sampler and token-level fine-tuning, which are model-side, not prompt-side.
- **Tension with §1 (round 1b).** Chakrabarty et al. suggest tells drive expert dispreference, and #229 shows removing lexical tells is preferred. So removing tells helps; it is not sufficient, and rhythm-level tells remain.
- **What this means (opinion).** A tell list is worth keeping as a **scanner the author runs**, and the scanner's own README should say it cannot judge tone. It is not worth keeping as prose in the drafting prompt. This is kein's mechanism-over-prose stance applied to writing. Korean has measurable tells of its own: spacing, commas and POS diversity (KatFishNet, arXiv 2503.00032; ID resolved, abstract not read), and em dashes and mid-dots in GeekNews readers' reports. Those belong in a Korean scanner.

### 3. Several candidates, then a choice

- **Evidence.**
  - Verbalized Sampling, arXiv 2510.01171 abstract: asking for several responses with probabilities raised creative-writing diversity 1.6-2.1x over direct prompting, and "more capable models benefit more". That is diversity, not quality.
  - The `copywriting` skill drafts "two or three candidates" per unit, keeps the best, fixes its worst flaw and locks it ("decompose and lock").
  - mattpocock's skills offer 2-3 openings for the author to pick.
  - 4 practitioners report many variants with a human picking. AL B. Goldin: "The first answer is the most average one."
- **The counter-pressure.** In Ju & Aral, arXiv 2503.18238 (11,024 ads, about 5M impressions on X), human-AI teams wrote higher-quality text and their text raised CTR. Delegation to the AI also "was positively associated with diversity collapse, creating homogeneous outputs of higher average quality". Selection among one model's candidates does not escape that.

### 4. Checkable craft rules by genre (prescribed; lane A, quotes per source)

These are rules a draft can be checked against, so they can be gates or lint rather than taste.

| Genre | Rule | Source |
|---|---|---|
| Marketing | Each claim carries a number, a named process or a countable fact | Hopkins ch. 7 |
| Marketing | Every line: can the reader picture it; can it be true or false; could a competitor write it unchanged (swap test) | marketingskills `copywriting` "three-question gate" |
| Marketing | The opening matches the reader's awareness of the problem and the product | Schwartz, *Breakthrough Advertising* ch. 2 (secondary summaries only) |
| README | What it does, why it is useful, how to start, where to get help, who maintains it | GitHub Docs, "About READMEs" |
| README | A usage example with its expected output | makeareadme.com |
| Release notes | Items open with "You can now…", "You can no longer…", "You must change…" | UK GDS, "Writing release notes" |
| Release notes | Breaking changes, deprecations and removals are always listed | Keep a Changelog 1.1.0 |
| Release notes | "if there isn't a measured number, don't invent one" | Steve Arrants, Substack 2026 (blog) |
| Docs | One page, one mode: tutorial, how-to, reference or explanation | Diátaxis |
| Korean prose | One meaning per sentence; cut what can go without loss; read it aloud and fix where it tangles; avoid 피동, 번역투 and "~의" chains | 유시민, 『유시민의 글쓰기 특강』; 이오덕, 『우리글 바로쓰기』 (both secondary only) |

Where the sources disagree (lane A):
- brevity against completeness: GitLab caps a release-note item at 125 words; makeareadme says "too long is better than too short";
- vividness against accuracy: Heath's emotion and surprise against Hopkins' "true or a lie" and Write the Docs' "incorrect documentation is worse than missing".

kein's `writer` contract already takes the accuracy side ("it may not make its claim stronger than its evidence", `agents/writer.md`). The `copywriting` skill's rule is the bridge: a declined claim names "exactly what evidence would unlock" it.

### 5. Evaluating taste

- **LLM judges agree with people only partly.**
  - LitBench, arXiv 2507.00769 abstract: the best zero-shot judge (Claude-3.7-Sonnet) reached 73% agreement with human preferences on Reddit stories; trained reward models reached 78%.
  - Tutone et al., arXiv 2608.23705: LLM judge scores differ significantly from human scores (lane B, snippet only).
  - Judges respond to authorship labels: Popov, arXiv 2611.01829 (snippet only).
- **Readers disagree with each other.** Chakrabarty et al. (above): for in-context AI prose, MFA readers disfavoured it for quality (OR=0.13) while general readers favoured it (OR=1.82). So "is it good" has no answer until the reader is named.
- **Consequence not drawn in round 1 (audit).** If the copy's reader is a general reader, flatness as an expert hears it may not be the problem; the general readers in that study preferred the AI prose. That most marketing readers are general readers is the lead's opinion. Whose taste is the target (the owner's, a developer audience's, a general audience's) is the owner's decision, not a lane's.
- **Live outcomes are scarce and mixed.**
  - VWO, 2023 (a vendor): 3 AI wins, 1 human win, 3 ties, 9 inconclusive out of 18 tests.
  - i-boss, 2023, Korean, GPT-3.5 era: human text ads had 2-3x the CTR; AI was slightly ahead on banners.
  - One anonymous r/GrowthHacking post: about 2% to about 3.5% signup after a rewrite from customer interviews, confounded.
  - None of these is strong enough to build on.
- **What this means (opinion).** In kein's terms: blind pairwise comparison, order swapped, authorship hidden, the reader named in the rubric; an LLM judge only to filter gross failures; the owner, or a live test, as the ground truth. kein's eval already blinds plans as PLAN A/B (`dev/eval/graded.py:411`).

### 6. What this implies for kein (opinion throughout)

- **Keep `writer`'s accuracy contract; it can draft, but it cannot interview or choose (corrected in round 1b).** Every engaging-copy source above eventually hits the persuasion-against-accuracy tension, and `writer` is the side kein already holds. The material-gathering step and the choosing step need the owner. A Claude subagent has no tool to ask the user a question (runtime observation in round 1: `AskUserQuestion` was not among the auditor subagent's tools; `plugin/prompts/worker.md` only says a worker's final message reaches the lead). So the lead interviews and shows the owner the candidates. `writer` can still draft from the material the lead passes in its brief, which `agents/writer.md` already treats as "the source for decisions, intentions and their reasons".
- **A skill run by the lead, with `writer` as one of its drafters.** Stages, each tied to a finding above:
  1. **Material interview** (§1). Get the facts, numbers, quotes, the reader and their awareness, and voice samples, kept whole. kein's `interview` skill already runs one-question-at-a-time interviews and could be its model.
  2. **Genre mode and checkable rules** (§4).
  3. **Candidates per unit, the owner picks** (§3). Or blind pairwise when the owner delegates.
  4. **Mechanical scan** (§2): a script for tells (Korean and English) and genre checks. Its output is a list to look at, not a pass.
  5. **Accuracy pass by `writer`**: claims supportable, declined claims named with what would unlock them.
- **What not to build:** a long "avoid these phrases" prompt (§2); a style description in place of samples (§1, Brodie); an LLM-judge quality score presented as taste (§5).
- **None of this is measured in kein.** The first eval would be a pairwise blind comparison: the same brief written with and without the material interview, judged by the owner. That fits `dev/eval`'s graded cases.

### 7. Genre field guide (round 2)

The owner redirected the run on 2026-11-28: there are many forms of writing, each with its own method, and finding those methods is worth more than tallying corrections in a repository whose prose is mostly agent-written. Three `kein:document-specialist` lanes covered developer, marketing and business genres. The evidence quality differs sharply by lane, so each table says what was opened.

**Cross-genre mechanism.** Diátaxis (https://diataxis.fr/, sub-pages opened in round 2): in documentation the commonest failure is mixing modes, so switching mode means switching the reader and what the page may contain. Extending that to marketing and business genres is the lead's inference (round 2b). Conclusion-first is shared by almost every genre in all three lanes: Minto's "answer first" [secondary], 두괄식, NN/g's inverted pyramid (opened), and GDS release notes (opened, round 1).

**Developer-facing (lane D; most rules read from the source).**

| Genre | Reader leaves able to | Checkable core | Taste lives in | Source (opened) |
|---|---|---|---|---|
| README | say what it is, install it, run the smallest example, find help | the five GitHub items; specific description; numbered install steps; an example with expected output | the lead sentence; what to leave out | GitHub "About READMEs"; makeareadme.com |
| Release notes / changelog | tell whether a release touches them and what to do | newest first; ISO dates; Added/Changed/Deprecated/Removed/Fixed/Security; "action required" flagged; no refactor-only entries | what counts as user-visible; how loudly to flag a break | Keep a Changelog 1.1.0; Kubernetes and GitLab guides (tense conflict: past vs imperative; pick one) |
| Tutorial | have done something that works | visible result early and often; minimal explanation; no alternatives; expected output | pacing of the first win | diataxis.fr/tutorials |
| How-to | finish their own task | title "How to …"; one action per step; goal before action; forks allowed | which steps a competent reader skips | diataxis.fr/how-to-guides; Google style "procedures" |
| Reference (API/CLI) | find the exact fact | structure mirrors the product; same fields in the same order; neutral; CLI "lead with examples" | edge cases without drifting into advice | diataxis.fr/reference; clig.dev |
| Explanation / design rationale | reason about the design | bounded topic; alternatives considered; opinions stated openly | the boundary; candour | diataxis.fr/explanation |
| RFC / design doc | approve or object, and later find why | problem before solution; non-empty Drawbacks and Alternatives; unresolved questions | honesty of Drawbacks | Rust RFC template; PEP 12 |
| PR description | review with context | first line says specifically what is done, imperative; body: problem, approach, shortcomings | how much context a future reader needs | Google eng-practices CL descriptions; Linux submitting-patches |
| Commit message | see what changed and why from the log | Beams' seven rules; Conventional Commits | whether the why earns a paragraph | cbea.ms/git-commit; conventionalcommits.org |
| Error message / CLI microcopy | recover mid-task | names the specific problem and a next step; no raw codes by default; near the source | tone | NN/g error-message guidelines; clig.dev |
| Postmortem | see what happened and that fixes have owners | blameless wording; every action item has an owner and a tracker; one timezone; impact quantified | depth of root cause; honest "what went well" | Google SRE book, postmortem culture and example |
| Launch announcement (dev tool) | know what it is for and the first command | no primary guide found; the structure is lane D's inference | the opening claim; honesty about limits | none |
| Engineering blog post | (mostly taste) | no primary guide found | the story, the surprise, candour about failure | none (the Toss pages read are about documentation, round 2b) |

**Marketing and public (lane M; only four sources opened: NN/g "How Users Read on the Web", Mailchimp Content Style Guide newsletter page, Google Ads responsive search ads help, one Brunch table of contents. Everything else lane M reported is recalled and is not cited here.)**

| Genre | Verified rule | Source |
|---|---|---|
| Any web copy | users scan (79% "always scanned"); concise, scannable and objective text each raised usability, all three together +124%; inverted pyramid; descriptive subheadings; "avoid marketing hype" | NN/g (1990s-era tests; scanning behaviour, not per-genre percentages) |
| Email newsletter | "Keep your subject line descriptive"; "Tell—don't sell—what's inside"; "Put the most important information first"; limit links | Mailchimp (vendor) |
| Search ads | headlines up to 30 characters, descriptions up to 90; Korean counts double, so about 15 characters; each line must make sense alone or combined; at least one keyword in the headlines | Google Ads Help (vendor) |
| 보도자료 | a book's chapter order (주제목, 부제목, 본문, 리드문, 인용문, 첨부), which is **not** the order of a release's parts; a real release leads with the 리드문 (round 2b) | Brunch table of contents only |

Landing and 상세페이지, product descriptions, launch posts, marketing and cold email, social posts and 카드뉴스, general-audience blog posts, case studies and social ads have **no verified source in this run**. Lane M's structures for them are leads to check. Its legal points ("(광고)" in Korean marketing email subjects under 정보통신망법 제50조, 표시광고법 on "최고/1위" claims) are recalled, not verified; the statutes are public on law.go.kr. These were not opened, not blocked: the record names no failed fetch (round 2b). Some of these genres (상세페이지, 카드뉴스, cold email) may have no prescribed source at all, with the method living only in practice.

**Business and organisational (lane B; read: Amazon's 2017 shareholder letter and "insider look" page, digital.gov plain language overview, GOV.UK writing-guidelines index; the rest search summaries or background).**

- **Verified.**
  - Amazon: "We don't do PowerPoint (or any other slide-oriented) presentations"; memos are "narratively structured"; meetings open with silent reading; the PR/FAQ's press release gives "the highlights of the customer experience" and its FAQ "should be five pages or less". Lane B's fetch tool paraphrases, so re-check the exact wording before quoting it elsewhere.
  - Plain language: "written for its specific audience" (Plain Writing Act of 2010, via digital.gov).
- **Korean conventions (search summaries, not opened).**
  - 보고서 defaults to 개조식 (noun-ending hierarchical bullets), 두괄식, and a 현황-문제점-대책 flow.
  - 기획서 has a near-mandatory 기대효과 section.
  - 공문 is fixed by regulation: 두문/본문/결문, "붙임" with no colon, "끝", and item symbols in the order 1. 가. 1) 가) (1) (가) ① ㉮.
  - Register (합쇼체 against 해요체) is a brand decision English does not have.
- **The sharpest cross-language contrast.** Amazon's narrative memo is the deliberate opposite of the Korean 개조식 default. Both put the conclusion first.

**Korean technical writing (read by the lead in round 2).** Toss's 『개발자를 위한 글쓰기 기본기』 (github.com/toss/technical-writing, 1,164 stars; README.md: "licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License", confirmed in round 2b. kein is distributed, so take the ideas and write kein's own examples; copying the Do/Don't pairs would carry NonCommercial and ShareAlike terms):
- It sorts documents into four types, 학습 중심, 문제 해결, 참조 and 설명, the same split as Diátaxis (`docs/type/index.md`, read by the round-2 auditor). That page also says "이 분류가 항상 정답은 아니에요… 결합해서 사용할 수도 있고": genres combine.
- It gives checkable rules with Do/Don't pairs.
  - From `docs/sentence/natural-kor-expression.mdx`: "'수행하다', '실행하다', '진행하다' 같은 단어는 문장에서 빼도 의미가 잘 전달돼요", for example "로그 파일을 삭제하는 작업을 수행합니다" becomes "로그 파일을 삭제합니다". It also says to turn English-style nominalisations back into verbs.
  - From `docs/architecture/value-first-cost-later.mdx`: put the value to the reader before the features.
- Its `docs/tutorial/review-prompt.mdx` ships step-by-step GPT prompts and says to use "스텝별 봇" rather than one prompt with everything. It adds "프롬프트를 활용한 결과가 완벽하지는 않아요. 참고용으로 사용하세요."

Kakao Developers' documentation style guide (lane D and the round-2 auditor, opened) is the other Korean primary source. It also bans 하십시오 and 하시기 바랍니다, and its first-mention parenthesis rule covers 외래어 and 약어. **The two Korean primary sources disagree on register:** Toss writes in 해요체, Kakao requires 합쇼체. Register is a per-project decision, not a rule. Kakao's rules:
- 합쇼체;
- "하세요" avoided;
- 개조식 in lists and tables;
- the English term in parentheses on first mention only.

**Owner-reported tells (owner, 2026-11-28; not counted).**
- "쓴다" used where it could mean either 사용한다 or 작성한다. A polysemy tell that sits one level deeper than punctuation.
- Em dashes, which the owner sees less often since the 5.5 models.

The owner's guess that the watermark caused the drop is not supported. Anthropic's description (https://www.anthropic.com/news/claude-text-watermark, 2026-08-14) says the watermark changes only the source of randomness in low-stakes token choices, "it isn't that the model will now always be biased toward overcast or grey", and that internal testing saw no impact on content or readability. The lead's inference (the post does not say this): a mechanism that only swaps the source of randomness would not systematically suppress one punctuation mark, so a training or style change is the likelier cause. Unchecked: the post says future models carry the watermark and older ones get it later, and nobody checked whether the models the owner saw are watermarked at all (round 2b).

**What the genre map adds to §6 (opinion; narrowed in round 2b).** The tables show that genres differ in reader, structure and rules; they do not show that naming the genre first helps an agent. In §6's stage order the genre is identified with the material interview, since the genre decides which material to ask for. Hybrids are normal (Toss's own note above), so a skill picks a primary genre and borrows. The checkable column is a source of **lint candidates**, and only its mechanical cells: ISO dates, newest-first order, the commit-subject length, one action per step. Cells such as "specific description", "blameless wording" or "honest Drawbacks" are judgements, and §2's rule holds: a scan's output is a list to look at, not a pass. For developer genres the prescriptions are solid, but nothing has checked them against real examples or against what agents actually get wrong. For marketing and Korean business genres the sources were mostly not opened.

### 8. What agents actually get wrong, measured on this repository (round 3)

A `general-purpose` lane checked this repository's agent-written prose against the developer checklists in §7: all 578 commits (557 carry a Co-Authored-By Claude trailer), the v1.4.0 release body (the only release), the README before (`5fc4b5f`) and after (`0c18100`) the 2026-11-28 rewrite, four `docs/en` pages (one per Diátaxis mode), and 98 stderr message groups from `plugin/bin/ocs`, `plugin/libexec/ocs-*` and `plugin/libexec/lib/*.sh`. The scripts and outputs are in that session's scratchpad (`genre-check/`), which may be cleared. The counts below are the lane's.

**Formatting conventions are already followed, under this project's instructions; a checklist adds nothing there.** These texts were written with `AGENTS.md`, the `bump-version` skill and the user's rules in context, so §8 cannot separate model defaults from instructed behaviour (round-3 audit).

| Rule | Result |
|---|---|
| Conventional `type(scope): description` | 553/578 (the 25 failures are 19 merges, two `.` subjects, four Korean subjects) |
| Blank line before the body | 564/564 multi-line messages |
| No trailing period | 575/578 |
| Errors go to stderr | 87/87 |
| Errors name the specific problem | effectively all |
| Release notes grouped by change type | yes (Added, Changed, plus a non-standard Internal) |
| README says what it is and how to start | yes, both versions |

**Where a mechanical rule "fails", a project or user rule overrides it.**
- Subjects within 50 characters: 33/578. Within 72: 149/578. The median is 94 characters.
- Imperative mood: 88 imperative against 287 declarative.
- These follow `AGENTS.md`'s "a sentence saying what changed" (added in `a40e484`). The drift started before that rule: the first 115 commits had 53 imperative subjects to 17 declarative, the next 115 had 11 to 74 (the auditor's own verb list gave 60 and 10). That the rule recorded an existing habit is an inference: git does not show the owner's prompts, user-level instructions or memory at the time, any of which could have driven the drift.
- Body lines over 72 characters (340/443) follow the user's no-hard-wrap rule.
- A Beams checklist would conflict with both rules rather than fix anything.

**Structural rules are half followed.** (Whether a checklist would move them is a prediction; see the opinion paragraph.)
- CLI errors that give a next step: 39/87.
- Help text on request: `ocs ask -h`, `ocs team -h` and `ocs team close -h` print usage to stderr. clig.dev wants stdout.
- Breaking changes flagged in v1.4.0: 0/2. A new refusal sits under Changed with no required action. Another bullet's required action is its last sentence.
- Release notes list refactor-only Internal items.
- In the how-to (`docs/en/guides/workflows.md`), every skill section's heading states the goal, which passes Diátaxis's title rule. What the lane counted (0/9) is narrower: the "Use it when" sentence comes after the command block (corrected in the round-3 audit).
- Reference entries in `docs/en/reference/cli.md`: argument tables in 2/7, exit status in 4/7.
- Diátaxis modes are mixed on every page read. `getting-started.md` calls itself a tutorial but offers three install modes and explains reasons.
- The README rewrite gained "why" and a licence, and dropped the expected-output example (`/kein:ping`'s answer, `ocs doctor`'s output) at the owner's direction. It has no "where to get help" in either version.

**The largest failures are about the reader, and no checklist catches them (lane's judgement, examples verified by the lead where marked).**
- **Coinages from inside the repository reach readers who were never in it.**
  - Release notes: "sealed scope", "lanes file", "literal scope fingerprint", "verdict-coherence refusal".
  - README: "completion condition", "receipt", "the lead"; "fsd" is never expanded.
  - Commit subjects: "C1", "lead-side candidates".
  - CLI messages: "fenced by worker-stop".
- **A next step that exists but cannot be followed.** `plugin/libexec/ocs-ask:121` and `ocs-team:187` say to run `kein-dev render-agents`, and `kein-dev` lives in `dev/`, which is not installed. The lead verified both lines. Both fire only when `plugin/agents.json` is missing, and that file is tracked and shipped, so an installed user reaches them only on a broken install. The likelier reader is a contributor in a checkout, where `kein-dev` is not on PATH either (round-3 audit, medium confidence).
- **A stale fact.** `docs/en/architecture.md:119` and its Korean twin said this repository opts in through `.claude/settings.json`, which `8b649a5` deleted the same day. The lead verified it and fixed both in `d791b27`.
- **Subjects that carry a research conclusion instead of naming the change.** 106 commits have a subject over 100 characters and no body. Examples: `0bf8b24` (323 characters), `fb18fe4`.
- **A positioning claim with no evidence** in the README ("Most agent harnesses grow by adding…"), on a page whose headline is about demanding evidence. The README rewrite was made at the owner's direction, so its items are not attributable to agents alone.

**What this means (opinion).**
- A genre card is worth having only for its structural items: next step, breaking change flagged, goal before action, same fields per entry, one mode per page. The formatting items models already follow.
- The failures that matter most need a reader, not a rule. The check that would catch them is a read by the text's intended reader with zero context: a newcomer for the README, an installed user for CLI messages, an upgrading user for release notes.
- This agrees with §5 and §6. The reader has to be named, and a zero-context read is a stage of its own, separate from the mechanical scan.
- A short structural checklist would probably move the half-followed items; that is a prediction, untested.
- kein's `writer` already has a step for it: "Reread the file as written, as its reader would, and fix any sentence that only makes sense to someone who saw the work" (`agents/writer.md`, Process 6). It is prose. Who wrote each text examined here (the lead, an executor, `writer`, or the owner dictating) is not established. Git cannot show it, and session transcripts were not read.

### 9. New directions: methods from outside the first ten repositories (round 4)

The owner redirected the run again on 2026-11-29. Rounds 1-3 had bent inward, toward this repository's own records. The owner was looking for new directions, not for ways to improve past behaviour, and lanes were to switch routes quickly instead of giving up. Four outward lanes ran in parallel, each briefed to try at least three routes before calling a source unread:
- **G1:** agent writing skills outside the ten repositories;
- **G2:** writing products;
- **N1:** UX writing and journalism;
- **N2:** the working processes of master copywriters, storytellers and speechwriters, English and Korean.

All four reached primary sources that rounds 1-2 could not, including:
- Schwartz's 1993 lecture transcript;
- Sugarman's handbook on archive.org;
- Toss's first UX writer's own article;
- NPR's headline process;
- the SKILL.md files and scripts of about twenty repositories.

The repositories were pulled as `gh api` tarballs, because kein's git-guard refused `git clone` into the scratchpad. Each method below is followed by the lanes that reached it independently. Lane quotes are their reading; the lead has not re-opened every source.

**1. Find the one-line point before drafting, and have a human pick it.**
- Ogilvy: a written problem statement, approved by the client before any copy exists (letter "I am a lousy copywriter", *Ogilvy on Advertising* ch. 2; N2).
- Jack Hart's theme statement: one sentence, subject + transitive verb + object (N1; secondary).
- Roy Peter Clark tool #40, "Draft a mission statement for your work" (N1).
- GOV.UK's user-need statement with acceptance criteria (N1, primary).
- Roh Moo-hyun via 강원국 (round 1).
- Agent form (opinion): the agent drafts 3-5 candidate statements and the owner picks one. This is the cheapest place to put a human.

**2. Material comes from the person, kept separate from voice.**
- Products:
  - Spiral (Every): an interviewer agent asks for concrete stories, then hands the **whole** interview, not a summary, to a separate writer agent. One model doing both "just really didn't work" (G2, founder podcast).
  - Sudowrite's Braindump "can't be generated"; it is the human-only seed (G2, docs).
- Skills: sergebulaev/linkedin-skills `linkedin-interviewer` (6,266★, MIT) keeps `voice-profile.md` and `story-bank.md` apart. It presses each soft answer once ("by how much, measured how?") and leaves an empty slot empty: "an invented [number] is a retraction" (G1).
- Masters:
  - Schwartz assembles copy from a typed "vocabulary" of verbatim quotes from the source and from the person who started the project: "so much of your copy is already written for you" (N2, primary transcript).
  - 이유미's 필타: a searchable file of collected sentences (N2).
  - 정철: "생각은 떠오르는 게 아니라 찾는 것" (N2).
- This turns §1's hypothesis into concrete steps. It is still unmeasured.

**3. Voice from the person's own cases, measured against their own baseline.**
- Toss's first UX writer collected screens that felt like "이건 우리 톤이야" and derived the voice from them. She found a voice chart too abstract to decide anything with (toss.tech/article/1st_uxwriter; N1).
- elvisun/newsjack `voice-extractor` (1,735★, MIT) builds a `voice.yaml` of stylometric measures from 5-20 samples, each with a tolerance band, and re-measures drafts against it.
  - An em dash is a tell only relative to this author.
  - It refuses samples that are more than 30% AI-edited (G1).
- byungjunjang/slop-rewrite (Korean, MIT) validates its guide against a control sample: an AI draft must fail at least 5 hard rules (G1).
- Spiral moved from "hundreds of descriptive statements" about a style to "quintessential phrases from the source material" (G2).
- An arXiv study (2509.14543) found more examples barely helped, and choosing exemplars by topical similarity *reduced* authorship fidelity (G2; not opened by the lead).

**4. Volume from distinct generators, then a human or a real signal selects.**
- Ogilvy: 20 headlines; Rolls-Royce, 25 (N2).
- Upworthy: 25 per piece, about 4 tested (N2, N1).
- NPR Planet Money: 40-50 candidates, an emoji vote, then a 3-5 poll, then an editorial backstop (N1, primary).
- newsjack `headline-generator`: facts → 2-4 "charges" → a 15-25 line sprint → 3-5 keepers (G1).
- Spiral: three drafts, each labelled by angle (G2).
- 정철's association list and 아니오 놀이, 유병욱's flipping of a competitor's pattern (N2).
- **Evidence:** Hagar & Diakopoulos, *Digital Journalism*, 141,000 headline A/B tests on 293 sites. Winners gained 20%+ clickthrough, but "no single feature of a headline's writing style makes much of a difference", and repeat tests flipped about a quarter of the time (N1, via Nieman Lab).
- So the lesson is test each candidate, not mine rules from tests.

**5. A cold reader that locates where the text fails, and does not rewrite.**
- Shubhamsaboo/awesome-llm-apps `first-reader` (Apache-2.0; G1):
  - personas with a patience budget;
  - a skim gate;
  - passages served one at a time by a local server, so the reader cannot look ahead and must log a -2..+2 "needle" before the next unlocks;
  - the quit point treated as the most informative signal;
  - a next-day recall quiz judged against the intended gist;
  - a costly/free signal ledger that runs after the reads.
  - mizchi/explainer forks it with CJK support and with/without evals.
- Saunders' P/N meter and "the *where* is the most important part" (N2, primary).
- Grammarly Reader Reactions: a named reader's takeaways and confusion (G2).
- GOV.UK's highlighter test, the 5-second test and the cloze test (N1).
- anthropics/skills `doc-coauthoring`'s "Reader Claude" in a fresh subagent (G1).
- This matches round 3's finding that the largest failures need a zero-context reader. Whether an agent reader's reactions track a human reader's is unproven.

**6. Owner corrections become rules with detectors.**
- slop-rewrite `taste-builder` (Korean, MIT; G1):
  - publishes the output as a commentable claude.ai artifact;
  - the owner marks sentences [고침]/[싫]/[좋]/[규칙];
  - comments feed a case ledger, and rules are promoted, demoted or held as same-direction cases pile up;
  - each rule carries a detector type, so the next draft is checked by a script;
  - taste text in the prompt is capped at 1,500 characters.
- A Korean team's Claude Code UX-writing skill considers a correction for promotion to a rule after three recurrences (N1).
- EveryInc/ascii-factory turns what the user says after each use into yes/no checks, and ships a new skill version only if it passes more of them (G1).
- This matches the "broken twice" check that landed in `deliberate` (`36fa290`). kein's own runtime can publish commentable artifacts, which is the surface taste-builder depends on.

**7. Guard against overcompletion: engaging must not become invented.**
- EveryInc/compound-writing `cw-ai-check` (no licence declared) diffs a draft against its notes on 11 checks, including:
  - unsupported connective tissue;
  - epistemic inflation (an observation turned into intent);
  - causal closure;
  - framework compliance;
  - over-resolved endings.
- devswha/patina (MIT) re-checks semantic anchors (claim, polarity, cause, quantity, negation) after a rewrite, and has Korean translationese hints (G1).
- This is the bridge to `writer`'s accuracy contract.

**8. Single-purpose passes with reasons, accepted only on improvement.**
- Lex: one directive per check, and each flag carries its reason (G2).
- Hemingway charges no credit if the rewrite does not lower the grade (G2).
- Podmajersky's four editing phases, Purposeful → Concise → Conversational → Clear, done in place (N1, preview).
- Toss splits concision into sentence, screen and cross-screen scopes (N1).
- Clark: "Cut big, then small". Tenore Tarpley keeps an outtakes file instead of deleting (N1).
- Clark's ladder of abstraction: tag each sentence as concrete, middle or abstract, and move every "dead middle" sentence down or up. This is the most direct remedy for marketing-speak, and an agent can run it alone (N1).

**9. Evaluation pitfalls found on the way (G1).**
- newsjack's blind, counterbalanced cross-vendor judge picked slot A in 69% of decisive calls. Only verdicts that hold in both orders count.
- seocombat/llm-council-measured (about 750 runs, small and not writing-specific): a multi-vendor council tied a single model given equal compute, and self-critique beat foreign critics.

**Licence and provenance cautions.**
- compound-writing and the retieedra library's Marketing-OS declare no licence.
- anthropics/skills `doc-coauthoring` has no LICENSE in its folder.
- An Anthropic `setup-writing-style` skill was found only in a leak repository. It is unverified and carries no reuse rights, so it is read for method only.
- Toss's technical-writing guide is CC BY-NC-SA.
- The MIT and Apache repositories above can be adapted with attribution.

**What round 4 adds to §6 (opinion).** The stage list in §6 holds, and round 4 supplies a method for each stage, mostly from practice:
1. one-line point, owner picks (§9.1);
2. material interview into a story bank, separate from voice (§9.2);
3. voice from the owner's own sorted cases and baseline (§9.3);
4. many candidates from distinct generators, owner picks (§9.4);
5. a no-lookahead cold reader that marks where it fails (§9.5);
6. single-purpose passes, including the abstraction ladder and an overcompletion diff, with an outtakes file (§9.7-8);
7. owner corrections on a commentable artifact feeding a rule ledger with detectors (§9.6).

None of it is measured in kein. The blind six-way test in §10 is the first local evidence.

### 10. The six-way blind test (round 4, happened)

**Setup.**
- One brief: a Korean GeekNews "Show GN" post introducing kein, 600-1,200 characters.
- One fact sheet, written by the lead from the README and docs.
- Six methods, each run by a separate agent that could not see the others:
  - A: a plain request;
  - B: kein's `writer` as it is;
  - C: marketingskills `copywriting`'s process;
  - D: verbalized sampling of angles, three drafts, select, then a humanizer pass;
  - E: Korean craft rules (Toss's sentence guides, 유시민, Roh's one-line theme, avoiding "쓰다");
  - F: the owner's voice, from samples.
- The posts were shuffled with a fixed seed into blind numbers 1-6. Mapping: 1=B, 2=E, 3=F, 4=C, 5=D, 6=A.
- The files are in this session's scratchpad (`writing-exp/`), which may be cleared.

**The owner's verdict (2026-11-29).**
- **No single winner. The channel decides.** For a README, 2 (E, Korean craft rules) is closest. For a Medium post, 5 (D, angles then select) fits. "Every one has strengths, and every one has clear problems, so judging is hard."
- **3 (F) sounded like the owner's chat, not their writing.**
  - The owner's published writing has a different voice. Examples: "카부장이 왜 이럴까?" (medium.com/@saedal, 2025-10-01) and "e스포츠는 스포츠인가" (brunch.co.kr/@penguinmarch/17, 2021-08-04, by kein). The lead read both.
  - That voice is a plain declarative "~다" register. It uses question headings ("왜 그랬을까?", "스포츠는 무엇인가?") and builds from definitions. It also admits uncertainty openly ("내 기억에 의존하여 사실과 다른 점이 있을 수 있다").
  - The voice also differs by community.
- **"9월 23일에 왜 이리 다들 꽂혀 있는지"** (why everyone fixated on 23 September). The fact sheet's only concrete story was the 2026-09-23 carried finding, with a quote. Four of the six posts used it, and D opened with it.

**What this shows (lead's reading; one owner, one brief, n=1 per method).**
- **Material set the ceiling more than method did.**
  - F failed on its samples, not its method: the lead gave chat messages as voice samples.
  - Four posts converged on the one vivid story the lead had picked. Shared material homogenises output (§3, Ju & Aral). The story was chosen because it impressed the lead, and nobody asked whether a reader would care.
  - This is §9.2's point in practice. The story bank should hold several stories from the owner, and voice samples should be filed per channel and audience (§9.3).
- **The channel has to be fixed before judging.** The brief named GeekNews, but the owner judged against README and Medium, and different methods won for each. §5's "name the reader" applies to the channel too.
- **Picking one of six throws information away.** Each post had a clear strength and a clear problem. Per-sentence marks ([좋]/[싫]/[고침]/[규칙], §9.6) would capture what a single pick cannot.
- **Methods C, B and A drew no comment either way.**

**Next experiment (proposed to the owner).**
- One fixed channel (Medium).
- Voice samples from the owner's published posts.
- Two or three stories supplied by the owner instead of chosen by the lead.
- Three methods: E, D, and D with the new samples.
- Results shown as a commentable artifact for per-sentence marks.

### 11. The second blind test: Medium, the owner's material and published voice (round 4, happened)

**Setup.**
- Channel fixed to Medium, as the author's own essay.
- Material: the owner's six rough points (prompts are not written carelessly; AGENTS.md is a cost; lead and subagent content are separated; hard reviews with a fresh reviewer each round; Codex or cross-vendor reviewers; scripts so steps are not skipped). The owner said adapting them would likely be judged better than copying them.
- Reference facts without the 2026-09-23 story.
- Voice samples: the owner's two published posts (excerpts).
- Four methods, run blind to each other:
  - **P:** Korean craft rules, with the theme line and the heading structure designed first.
  - **Q:** verbalized sampling of angles, three drafts, select, humanizer.
  - **R:** Q plus the owner's published voice.
  - **S:** the full round-4 pipeline: theme statement, reader-question order, Schwartz vocabulary, ladder of abstraction, overcompletion diff, cut big then small.
- Shown as a claude.ai artifact (https://claude.ai/artifact/Gf3NEfKaooP4Poau32wU8y), shuffled. Mapping: 가=Q, 나=R, 다=P, 라=S.

**The owner's verdict (2026-11-29).**
- Ranking: **다(P) > 가(Q) = 라(S) > 나(R)**.
- 다: "제일 낫다" (the best).
- 가: the structure of individual sentences disappointed.
- 라: "시도는 보이는데 … 다듬어지지 않은 듯" (the attempts show, but it feels unpolished). The question headings and the examples were noted.
- 나: "걍 내 글 그대로 가져다 써서 할 말이 없어" (it just took my own writing as it was).
- The owner did not leave per-sentence comments: "문장 하나하나 짚고 가기에는 내 집중력이 낮아서 못했다" (my concentration was too low to go through it sentence by sentence).

**Two machine predictions, made before the verdict and blind to the mapping.**
- **Stylometric distance** to the owner's published voice, in the spirit of `voice-extractor`: 29 measures with tolerance bands. Closest first: 나 (2 of 29 measures out of band) < 라 < 다 < 가. The same order held in all 54 band settings. Scripts and outputs are in the scratchpad (`stylometry/`).
- **Simulated cold-reader panel**, first-reader protocol via mizchi/explainer: one sympathetic and one skeptical persona, passages served with no lookahead.
  - The sympathetic reader's needle sums: 가 10, 나 10, 라 9, 다 8.
  - The skeptical reader finished only 가.
  - The `[NEED]` placeholders were visible to the readers, and all three of the skeptic's quits happened at or right after one.
  - Logs are in `reader-panel/`.

**What this shows (lead's reading; one owner, n=1 per method, two experiments so far).**
- **Korean craft rules with the structure designed first won both times.** E in §10 was the owner's README pick; P is first here. This is the most consistent signal in the run, and still a signal rather than a finding.
- **Closeness to the owner's voice did not win: it came last.**
  - The draft closest to the owner's samples also stayed closest to the owner's material wording. The owner judged it as their own text handed back.
  - This revises §1 and §9.2-3. Material should come from the person, but a draft has to do work on it: reorder, sharpen, rewrite. Reproducing the person's phrasing or voice is not the goal for this owner.
- **A longer pipeline did not beat a short craft method.** S ran every round-4 stage and read as "attempts visible, not polished".
- **Neither machine signal predicted the owner's first choice.**
  - Stylometry ranked the owner's last pick first.
  - The sympathetic reader scored the owner's first pick lowest.
  - The sim-reader lane predicted this before the verdict: simulated readers recover little of one person's specific judgement (Park et al. arXiv 2411.10109; Ahn et al. arXiv 2608.29455; LOLA arXiv 2406.02611 near chance on Upworthy headlines).
  - What the panel did catch were gross, shared failures:
    - visible `[NEED]` placeholders;
    - the Codex/`ocs`/Orca passage, skimmed in all four drafts;
    - a hedged compliance claim, flagged by the sympathetic reader in all four;
    - the unanswered objection that prompt caching discounts a standing prompt;
    - the jargon "R&R".
  - So the panel and the stylometry are filters for gross failures, not judges of taste.
- **Per-sentence commenting did not fit this owner.** Four long drafts at once was too much. The one-line verdict per draft carried the most information. The feedback format a skill asks for should be short and pairwise.

**The panel's material findings, regardless of method.**
- Every reader who reached the review rule (BLOCK only by quoting a clause of the completion condition, a fresh reviewer each round) scored it +2. It was the recalled peak in 6 of 6 recalls that got that far. It is the material's strongest point.
- The cross-vendor passage was the weakest in every draft.

## Decomposition and assignment

The decomposition was set before any source was read, so it is an assumption.

| Unit | Lane | Who |
|---|---|---|
| U1. Craft sources by genre, English and Korean | prescribed | `kein:document-specialist` (lane A) |
| U2. Existing agent writing and marketing skills, and evidence they work | prescribed (skill files), happened (issue #229 study) | lead, reading the clones from the 2026-11-25 run and the humanizer issue |
| U3. Research on LLM prose quality, interventions, and judging | prescribed (papers) | `kein:document-specialist` (lane B) |
| U4. What practitioners report | said | `general-purpose` (lane C) |
| U5. kein's own state and the README case | happened | lead |
| U6 (round 2). Developer-facing genres: reader, structure, checkable rules, taste, Korean | prescribed | `kein:document-specialist` (lane D) |
| U7 (round 2). Marketing and public genres, same five questions | prescribed | `kein:document-specialist` (lane M) |
| U8 (round 2). Business and organisational genres, same five questions, with Korean conventions | prescribed | `kein:document-specialist` (lane B); the lead read the Toss guide |
| U9 (round 3). Which genre rules this repository's agent-written prose follows or breaks | happened | `general-purpose` lane; the lead verified three findings |
| U10 (round 4). Agent writing skills outside the first ten repositories | prescribed (skill files and scripts) | `general-purpose` lane G1 |
| U11 (round 4). Writing products and their mechanisms | prescribed (product docs), said (founder talks) | `general-purpose` lane G2 |
| U12 (round 4). UX writing and journalism methods | prescribed | `general-purpose` lane N1 |
| U13 (round 4). Master copywriters', storytellers' and speechwriters' processes | prescribed (books, transcripts), said (interviews) | `general-purpose` lane N2 |
| U14 (round 4). The same brief written six ways, judged blind by the owner | happened (an experiment) | six writer agents; the owner judges |

**Prior sweep.** `.agents/kein/research/261128-prose-and-skill-ideas.md` had read `humanizer` and part of marketingskills (2 full, 18 partial) for prose rules and listed B10-B12 as domain ideas. It did not ask what makes writing engaging. `references/corpora/260926-github-agents/analysis/synthesis.md` covers what 1,089 popular writing-role prompts *say* (99 marketing-copy records), not what works. So U2 asks only about evidence and the `copywriting`/`writing-*` mechanics. The corpus's note c00708 ("skip-the-guide ... skim-the-guide ... Both produce vanilla-model-default voice") agrees with §2.

## Rounds

### Round 1

- **Asked:** U1-U5 above.
- **Lanes and what came back:**
  - **Lane A (craft).** Hopkins and the Heath sample were read as text. Schwartz and the three Korean books were read only through secondary pages, so their quotes are those pages' wording. Lane A found no authoritative craft source for launch announcements or social posts.
  - **Lane B (papers).** Most items were search-snippet level. The lead resolved 13 arXiv IDs through the arXiv API and confirmed titles and authors: 2604.14111, 2410.02428, 2608.23705, 2510.01171, 2503.18238, 2611.01829, 2410.16107, 2503.00032, 2510.13939, 2510.15061, 2501.19361, 2508.01930, 2507.00769. The lead read the abstracts of five: 2510.13939, 2507.00769, 2510.15061, 2510.01171, 2503.18238.
    - Correction: lane B gave Chakrabarty et al. as "82.7% of experts preferred human". The v5 abstract reports odds ratios instead, and the 82.7% figure belongs to another version. This artifact uses v5.
    - Lane B found no study of prompt-only style instructions, "avoid" lists, few-shot exemplars or draft-then-select on prose quality, and none for Korean writing quality.
  - **Lane C (said).** About 30 practitioner sources, with vendors excluded from the counts. The lead opened two (WonderX, Brodie) and the quotes matched.
  - **U2 (lead).** marketingskills `copywriting` `evals/evals.json` asserts process compliance ("Checks for product-marketing.md", sections present), not output quality. pstack `unslop` and `technical-writing` are rule lists with no measurement. Issue #229 is the only measured result found for any of these skills.
- **Audit (fresh `kein:critic`, 2026-11-28), quoted in substance:**
  - Source blind spots:
    - No source measures the recommended intervention (same model and brief, with and without material from the person, judged blind). Only the happened lane fills it: the eval in Open. Until then §1 is a hypothesis.
    - No count of what the owner actually corrects. Only one case was read, and its corrections were about the reader. Lane: happened (git history, reports and session logs of owner edits to agent prose, sorted into missing material, reader fit, tells and structure).
    - Live general-reader outcomes are thin. Lane: happened (a public A/B archive such as the Upworthy Research Archive, to test whether specificity moves clicks).
    - Nothing was measured on current models; only kein's own eval can fill that.
    - The Korean books, Schwartz, Gutenberg Hopkins and paper full texts are reachability failures, correctly recorded.
  - Decomposition blind spots:
    - How material gets from the owner to whoever drafts, given how kein runs. Lane: happened (runtime behaviour, kein-findings).
    - Whether flatness is the problem for the copy's reader at all (general readers favoured in-context AI prose, OR=1.82). Lane: happened (live outcomes); whose taste is the target is the owner's decision.
    - Whether the owner will sit an interview for every release note. No lane; ask the owner.
  - Claim checks:
    - "A subagent cannot talk to the owner" was miscited to `worker.md` and overstated: it rules out `writer` interviewing and choosing, not drafting from material.
    - Chakrabarty et al.: the abstract does not show samples were in context; the comparison is with MFA writers imitating; fine-tuning is model-side; the 3% against 97% detector result suggests tells drive expert dispreference.
    - "Material is the main lever" is over-weighted and should be marked as a hypothesis.
    - §2 under-weighted #229's main result (preferred 16/16).
    - Padmakumar & He was not among the resolved IDs; Wenger & Kenett and KatFishNet abstracts were not read.
    - Three unmarked opinions in §1 and §5.
    - `dev/eval/graded.py:411` and the reading of `agents/writer.md` hold.
- **Applied by the lead (round 1b, reads only):** all claim corrections above; §1 and the short form marked as hypothesis; §2 led by the 16/16 result; the general-reader consequence added to §5; §6 narrowed so `writer` drafts and the lead interviews and chooses; Padmakumar & He's ID and abstract confirmed (arXiv API), and Wenger & Kenett's abstract read. Round 1b was not audited.
- **Not run:** the owner-corrections tally and the A/B archive (both have a reading lane), and the eval (an experiment). Left for the owner.

### Round 2

- **Asked:** U6-U8, after the owner redirected the run to genre methods; the round-1 audit's correction-tally lane was dropped because this repository holds little owner-edited prose (owner, 2026-11-28).
- **What came back:**
  - lane D read nearly every rule from its source;
  - lane M opened four sources and recalled the rest;
  - lane B opened four and took the rest from search summaries or background;
  - the lead read the Toss repository's tree and three of its pages through `gh api repos/toss/technical-writing/contents/<path>`, and Anthropic's watermark post.
- **Audit (fresh `kein:critic`, 2026-11-28), quoted in substance:**
  - Source blind spots:
    - Every round-2 unit is in the prescribed lane. Nothing checks whether well-regarded real examples follow the rules, so the "lint" claim could flag good writing. Lane: happened (count real READMEs, release notes and 보도자료, e.g. from korea.kr, against each checklist).
    - Nothing shows which genre rules agents actually break. This repository holds plenty of agent-written commits, PR text, READMEs and release notes. Checking those needs no owner edits. Lane: happened.
    - Some marketing genres (상세페이지, 카드뉴스, cold email) may have no prescribed source at all. Lanes: happened (real pages) and said (practitioners, vendors counted separately).
  - Reachability: lane M's recalled items and lane B's search summaries were not fetched, not blocked. The 공문 rules and 정보통신망법 are public on law.go.kr. §7 overstated "could not open". Limits had no round-2 entries.
  - Decomposition blind spots:
    - How an agent tells which genre a request is, and what to do with hybrids. Lanes: prescribed (Toss's decision tree, the Diátaxis compass) and happened (whether kein briefs name a genre).
    - Whether a genre card changes agent output at all, given models already know Keep a Changelog and Conventional Commits. Lane: happened (an eval with and without the card).
    - Which genres kein actually writes and how often, which sets the build order. Lane: happened.
  - Checks:
    - The engineering-blog attribution to Toss was unsupported.
    - The 보도자료 row read a table of contents as a document order.
    - Diátaxis's "commonest failure" was extended beyond documentation without a source.
    - Toss's licence is confirmed CC BY-NC-SA 4.0.
    - Toss (해요체) and Kakao (합쇼체) disagree on register.
    - The watermark paragraph's distribution sentence was unmarked inference, and whether the owner's models are watermarked is unchecked.
    - "Genre switch before anything else" contradicted §6. "Ready-made lint" overstated, since many cells are judgements.
- **Applied by the lead (round 2b, reads only):** all the checks above, after confirming the Toss licence from `README.md`. §7's closing paragraph narrowed. Round 2b was not audited.
- **Not run:** the three happened-lane blind spots and the said lane for marketing genres. Left for the owner (Open).

### Round 3

- **Asked:** U9, the round-2 audit's first happened-lane blind spot, at the owner's go-ahead.
- **Lane:** happened (this repository's commits, release, README versions, docs pages and CLI messages).
- **Returned:** §8.
  - The lead verified three findings: the stale `architecture.md:119` (fixed in `d791b27`), and `kein-dev` in `ocs-ask:121` and `ocs-team:187`.
  - The lane also reported a hook false positive: kein's spawn-guard refused read-only `sed` and `grep` calls whose arguments contained the paths `libexec/ocs-ask` and `libexec/ocs-team`.
  - The harness flagged the lane's report as matching a settings-json pattern. Its only settings content was the `.claude/settings.json` finding above, and nothing in it was acted on as an instruction.
- **Audit (fresh `kein:critic`, 2026-11-29), quoted in substance:**
  - Spot-checks:
    - Commit counts reproduce. There are now 580 commits; the two new ones fall in the ">100 characters, no body" group.
    - The imperative/declarative drift reproduces in direction.
    - "0/2 breaking flagged" reproduces.
    - workflows.md's 0/9 holds only if headings are ignored: every heading states the goal.
    - The CLI 39/87 could not be reproduced without the lane's scratch grouping, and is not contradicted.
    - The `kein-dev` lines fire only on a missing `agents.json`.
  - Source blind spots:
    - (a) Git cannot show which instructions were in context, or who wrote which sentence. That affects the drift inference, the README attribution, and "written mostly by the lead and executors". Lane: happened (session transcripts).
    - (b) There is no baseline from well-regarded human-written examples, so it is unknown whether 39/87 or 0/2 is bad. Lane: happened (Open 5b).
    - (c) There is no counterfactual. Past output cannot show a checklist would change it.
    - Reachability: none; the spawn-guard false positive slowed reads but blocked nothing.
  - Decomposition blind spots:
    - (i) Were the broken rules ever in the writer's context? Present-and-ignored calls for a different fix than absent. Lane: happened (transcripts plus the prompt files at each commit).
    - (ii) Does a checklist change output? Lane: an experiment in `dev/eval`.
    - (iii) Open 5a's PR text and 5c's genre frequency were dropped without a note.
  - "What this means":
    - "The formatting items models already follow" overreaches, because compliance happened under instructions.
    - "A short checklist would move them" is a prediction outside the opinion paragraph.
    - Attributing the README items to agents is not established.
- **Applied by the lead (round 3b, reads only):**
  - every correction above;
  - a note on PR text: `gh pr list --state all` returns nothing, so this repository has no PR descriptions to check;
  - a note on genre frequency (Open 5c): not run.
- Round 3b was not audited.
- **Stopped here for the owner:** the remaining blind spots need session transcripts (happened), external exemplars (happened) or an eval (experiment).

## Limits

- **Population.**
  - Lane A chose its canon and did not search Ogilvy, Sugarman, Zinsser or Strunk.
  - Lane B's searches were ranked results, and WritingBench and EQ-Bench were missed.
  - Lane C's results were ranked web results, vendor-heavy, mostly assertions, and found almost no controlled before/after.
  - Skills: the ten clones already on disk plus their issue trackers for `humanizer` only.
- **Model generations.**
  - The strongest results (Chakrabarty et al., LitBench, Antislop, Verbalized Sampling) are on 2025 models.
  - Padmakumar & He and i-boss are on 2022-2023 models.
  - Nothing here was measured on the models kein runs today.
- **Reachability failures.**
  - The Gutenberg Hopkins text returned HTTP 503.
  - heathbrothers.com returned 404.
  - The Korean books and Schwartz need library or e-book access.
  - Most paper full texts were not opened. `https://arxiv.org/pdf/<id>` would open them.

- **Round 2 population.** The genre list was chosen by the lead before reading, so a genre missing from it (for example grant applications, job posts, speeches, UX onboarding flows) was never asked about. Lane D read nearly every rule from source, but the record does not name its exceptions. Lane M opened four sources and lane B four. The Toss repository was read in four pages of 26.
- **Round 2 reachability.** Nothing was blocked. Lane M's and lane B's gaps were fetch effort, and the statutes are on law.go.kr.

## Open

1. **Owner decisions (no lane can settle them):** whose taste the copy targets (the owner, developers, a general audience), and whether the owner will sit a short material interview for routine pieces such as release notes, or only for front-door copy.
2. **Round 2 reading lane:** tally owner corrections to agent prose from git history, reports and session logs, sorted into missing material, reader fit, tells and structure. This decides which lever a skill puts first.
3. **Round 2 reading lane, optional:** a public A/B archive (the Upworthy Research Archive) on whether specificity moves clicks.
4. **An eval in `dev/eval`:** the same brief with and without a material interview, blind pairwise, the owner as judge.
5. **Round 3 happened lanes (from the round-2 audit):** (a) check this repository's agent-written commits, PR text, READMEs and `release-notes-1.4.0*.md` against the developer checklists, to see which rules agents actually break; (b) check well-regarded real examples (READMEs, release notes, korea.kr 보도자료) against the same checklists, to see whether the rules flag good writing; (c) count which genres kein writes and how often, to set a build order.
6. **Genre detection and hybrids:** read Toss's `docs/type/` decision pages and the Diátaxis compass (prescribed).
7. **Marketing genres with no prescribed source:** real pages (happened) and practitioners (said) for 상세페이지, 카드뉴스 and cold email; the statutes on law.go.kr for the legal lines.
8. Whether a Korean tell scanner (`stop-slop-ko`, MIT) is worth adopting as a script, and its README's own list of what it cannot catch.
