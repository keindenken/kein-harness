# Engaging writing from agents: marketing copy and other prose

Date: 2026-11-28. Status: **incomplete.** Round 1 was audited and its read-only corrections applied (round 1b). The audit named two blind spots with a reading lane (owner corrections, public A/B archive) and one experiment; they are left for the owner (see Open).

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

## Decomposition and assignment

The decomposition was set before any source was read, so it is an assumption.

| Unit | Lane | Who |
|---|---|---|
| U1. Craft sources by genre, English and Korean | prescribed | `kein:document-specialist` (lane A) |
| U2. Existing agent writing and marketing skills, and evidence they work | prescribed (skill files), happened (issue #229 study) | lead, reading the clones from the 2026-11-25 run and the humanizer issue |
| U3. Research on LLM prose quality, interventions, and judging | prescribed (papers) | `kein:document-specialist` (lane B) |
| U4. What practitioners report | said | `general-purpose` (lane C) |
| U5. kein's own state and the README case | happened | lead |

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

## Open

1. **Owner decisions (no lane can settle them):** whose taste the copy targets (the owner, developers, a general audience), and whether the owner will sit a short material interview for routine pieces such as release notes, or only for front-door copy.
2. **Round 2 reading lane:** tally owner corrections to agent prose from git history, reports and session logs, sorted into missing material, reader fit, tells and structure. This decides which lever a skill puts first.
3. **Round 2 reading lane, optional:** a public A/B archive (the Upworthy Research Archive) on whether specificity moves clicks.
4. **An eval in `dev/eval`:** the same brief with and without a material interview, blind pairwise, the owner as judge.
5. Whether a Korean tell scanner (`stop-slop-ko`, MIT) is worth adopting as a script, and its README's own list of what it cannot catch.
