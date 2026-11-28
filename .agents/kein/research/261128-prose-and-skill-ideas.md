# 인기 스킬 레포에서 가져올 산문과 스킬 아이디어

작성일: 2026-11-28. 상태: **미완.** 라운드 1~5를 돌았고 모두 감사받았다. 라운드 3~5는 U-B (a) 개발 작업만 다뤘고, 라운드 5 감사에서 정지 규칙이 충족돼 닫았다(미해결 8, 9). 라운드 2 감사가 지목한 측정 중 결정 지점 세기는 돌지 않았다(미해결 참고). A4, A5, A8, A7은 같은 날 `/kein:deliberate` 판정을 받았고 넷 다 "넣지 않는다"였다(미해결 2). 리드 층으로 좁힌 A2와 A9도 같은 날 판정을 받았고 둘 다 "넣지 않는다"였다(미해결 6).

이 문서는 오너 요청으로 한국어로 쓴다. 인용문은 검증할 수 있도록 원문(영어) 그대로 두고, 필요하면 한국어 풀이를 붙인다.

## 질문

이전 런(`.agents/kein/research/261125-popular-skill-repos.md`)이 리드의 사전 판단으로 걸러낸 두 축을 따라, 이미 클론해 둔 같은 열 개 레포에서 kein에 가져올 만한 것이 무엇인가.

- **U-A 산문:** kein의 standing prompt, 스킬, 역할 파일에 넣었을 때 실제로 구속력을 갖는 개별 문장이나 짧은 규칙. 각 문장을 놓일 kein 파일과 줄에 짝짓고, `plugin/prompts/standing-prompt.md` 기준으로 거른다.
- **U-B 스킬·도메인 아이디어:** kein에 없는 것.
  - (a) kein이 아직 다루지 않는 개발 작업 종류. 오너는 kein이 이쪽을 거의 다루지 않는다고 본다.
  - (b) 개발 밖의 도메인(마케팅, 학술 연구, 글쓰기 등). kein은 하나도 다루지 않는다.
- 오너의 관심은 특히 산문에 있고, 아이디어에도 있다.

원래 브리프(영어, 그대로):

> From the same ten repos already cloned (msitarzewski/agency-agents, mattpocock/skills, affaan-m/ECC, DietrichGebert/ponytail, blader/humanizer, coreyhaines31/marketingskills, Imbad0202/academic-research-skills, wshobson/agents, mvanhorn/last30days-skill, cursor/plugins pstack), what is worth taking into kein along two axes the earlier run (.agents/kein/research/261125-popular-skill-repos.md) screened out by the lead's prior: (U-A) prose — individual sentences or short rules that would bind in a kein standing prompt, skill or role file, each mapped to the kein file and line it would sit beside, filtered by plugin/prompts/standing-prompt.md; (U-B) skill and domain ideas kein does not have — (a) kinds of development work kein does not cover yet (the owner says kein covers almost none of these), and (b) domains outside development such as marketing, academic research, writing (kein covers none). Owner is interested in prose especially, and in ideas.

## 답

**짧은 답.**
- **산문 (U-A):** 가져올 문장은 이전 런이 본 것보다 많다. 다만 가장 강한 후보의 상당수는 kein 역할 파일에 이미 같은 말이 있다. 특히 `writer.md`와 `architect.md`, 그리고 `code-reviewer.md`의 masking 항목이 그렇다. 아래 A1~A10이 그 후보다. 라운드 1 감사의 정정 이후로 보면:
  - kein에 완전히 없는 것은 A6이다. A7은 deliberate 세션이 부분으로 정정했다(2026-11-28, 미해결 2). A2는 역할 파일에는 없지만 리드가 읽는 층에 같은 계열의 문장이 있다(2026-11-28, 미해결 6).
  - A1, A3, A4, A5, A7, A8, A9, A10은 부분적으로 이미 있다. 넣으려면 기존 규칙과 부딪히는 자리를 정해야 한다.
  - 열 개 모두, kein에서 실제로 구속하는지는 재지 않았다. 판단 지점을 부르는 eval 케이스가 아직 없다.
  - 결정 지점이 kein에서 얼마나 자주 생기는지도 재지 못했다. 라운드 2가 센 것은 역할이 불린 횟수였고, 감사가 이것이 대리 지표라고 지적했다.
  - 그러니 우선순위는 의견이다. 리드의 의견은 A4·A5(모든 워커의 보고와 verifier), A8(execute 완료 조건), A7 순이다. 이 넷은 2026-11-28 deliberate에서 모두 "넣지 않는다"로 판정됐다(미해결 2). A2는 execute의 blind 리뷰에서는 성립하지 않고, ralplan의 deferral, closure 단계와 리드가 critic이나 사용자와 다투는 자리로 좁혀야 한다. 그렇게 좁힌 A2와 A9도 2026-11-28 deliberate에서 "넣지 않는다"로 판정됐다(미해결 6).
- **스킬·도메인 (U-B):** 오너 말대로 (a)(b) 모두 kein에 거의 없다. 방법이 실제로 있는 후보는 B1~B12다. 개발 밖 도메인에서는 도메인 스킬 자체보다, 그 스킬들이 근거를 다루는 문장이 kein에 더 쓸모 있다. 마케팅 분석 스킬에 그런 문장이 가장 많았다.

모든 인용은 원문 그대로이고, 리드가 표본 41개를 원본 클론에서 `grep -F`로 찾아 위치를 확인했다(라운드 1 참고). 각 후보의 "kein 상태"는 리드가 kein 파일을 grep하고 해당 줄을 읽어 판단한 것이다(happened 레인). 아래에 따로 표시하지 않은 "왜 구속하는가"는 의견이다.

### U-A. kein에 아직 없는 산문 (A1~A10)

| # | 문장 (원문) | 출처 | 걸리는 결정 | kein의 자리 | kein 상태 |
|---|---|---|---|---|---|
| A1 | "Writing down a falsifier is not the same as performing it." 앞 문장은 "Execute it, or record why a more informative action takes priority." | ECC `skills/osint-investigation/SKILL.md:129-132` | 가장 유력한 가설을 반증할 방법을 적은 뒤, 그것을 실제로 돌릴지 말지 | `agents/tracer.md` Process 5와 8 (지금은 "Reproduce or probe where a bounded observation can discriminate"와 "name … the single next probe") | **부분.** probe를 하라고는 돼 있지만, 이름만 붙이는 것과 실행하는 것을 가르지 않는다. **수요는 있으나 약하다 (라운드 1 감사 정정).** 2026-11-27 측정에서 세 tracer가 모두 probe를 제안만 했다(`261125-popular-skill-repos.md` 항목 7). 그런데 그때 새로 쓴 브리프가 "the next probe"를 달라고 했으니(같은 문서 `:107`), 출력 계약이 그렇게 만들었을 수 있다. **충돌:** `tracer.md:28`의 정지 조건은 "highest-value next probe are explicit"을 멈춰도 되는 지점으로 허용한다. 지금은 이름만 붙여도 준수다. 넣는다면 어느 쪽이 이기는지 파일에 적어야 한다. |
| A2 | "Pressure is not evidence. … With no new evidence or reasoning that directly addresses the finding's stated basis, briefly restate the finding once and stop" | ARS `academic-paper-reviewer/agents/devils_advocate_reviewer_agent.md:431` (CC BY-NC, 문구는 참고만) | 리뷰어·critic이 자기 지적에 반박을 받았을 때 | `agents/critic.md`, `agents/code-reviewer.md`. 리드가 사용자에게 반박을 받을 때도 같은 문제다 | **역할 파일에는 없음.** 감사자가 `pushback|concede|soften|withdraw|retract|disagree|pressure`로, 리드가 한국어 `압박|양보|반박`으로 다시 확인했다. 짝 문장으로 "No consecutive concessions"(`:428`)가 있다. **그러나 결정 지점이 거의 없다 (라운드 1 감사).** blind 리뷰어는 이전 지적도, 주장된 수정도 받지 않는다(`execute/references/review-contract.md:11`, `ralplan/references/review-contract.md:14`). 반박을 보는 것은 closure check(`execute review-contract:44`)다. 그런데 closure check는 execute state에 기록되지 않으므로 얼마나 자주 생기는지 셀 수 없다(라운드 2 감사). 남는 자리는 셋이다. ralplan의 deferral(`ralplan/references/review-contract.md:51-65`, 리드가 BLOCK을 뒤집는 곳)과 closure, 리드가 SendMessage로 critic에게 반론할 때, 리드가 사용자에게 반박받을 때. 이 문장은 `references/corpora/260926-github-agents/claims/process.jsonl`에 claim `c00493`으로 이미 있지만, 그 분석은 다루지 않았다. **정정 (2026-11-28 deliberate 세션):** 역할 파일에 없다는 것은 맞지만, 리드가 읽는 층에는 같은 계열의 문장이 이미 있다. 메모리 `push-back-on-my-prompt-opinions`의 "Agreeing is only useful when it is checked agreement", `records-are-drafts-not-law`의 "do not weaken a measured conclusion to preserve consistency with a document", `execute/references/review-contract.md:76`의 "A second lane repeating a claim is not evidence for it"이고, 리뷰어 쪽에는 `agents/critic.md:21`이 있다. 남는 자리 셋 가운데 리드 층 문장이 묶을 수 있는 것은 오너에게 반박받는 자리 하나다(미해결 6). |
| A3 | "LLM self-evaluation doesn't work. Ask "did you violate any policies?" and the answer is always "no." … asking "list every file that imports this module" forces the LLM to run Grep and Read." | ECC `skills/gateguard/SKILL.md:21-23` | 스킬에 확인 단계를 쓸 때, 예/아니오 자기 점검으로 쓸지 도구를 써야 답할 수 있는 질문으로 쓸지 | `plugin/prompts/standing-prompt.md` "Can it bind?" 옆 | **부분.** `agents/designer.md:21`("Any self-check a skill asks of you is a fact check …")에만 있다. 스킬을 쓰는 사람에게 주는 규칙으로는 없다. 원문의 "verified experimentally"는 레포에서 재현되지 않는다. **standing-prompt 위반 (라운드 1 감사):** "the answer is always 'no'"는 검증되지 않은 절대 진술이라 그대로 옮기면 "A factual claim must carry its own check"에 걸린다. 옮긴다면 원리(사실을 요구하는 질문은 조회를 강제하고 확인 질문은 그러지 않는다)만 메커니즘으로 쓴다. |
| A4 | "Writing "observed" for something you actually reasoned to is the one failure nobody can catch from reading your output, which is exactly why it's banned." | marketingskills `skills/conversion-tracking/SKILL.md:52` | 워커가 보고서에서 각 주장의 근거 상태를 적을 때 | `plugin/prompts/worker.md` (모든 워커에 적용) | **부분.** 관찰과 추론을 구분하라는 말은 `explore.md:25`, `tracer.md:21`, `writer.md:24`에 각각 있다. 하지만 워커 전체에 걸린 규칙은 아니고, "읽는 사람이 잡을 수 없다"는 메커니즘도 없다. 매 워커에 상주하는 비용이 들므로 `deliberate`가 필요하다. **정정 (2026-11-28 deliberate 세션):** 세 파일이 아니라 역할 파일 16개 중 15개에 역할별 형태로 있다. 빠진 하나는 `code-simplifier.md`다. |
| A5 | "When a check fails, suspect the observation method before the system." 함께 볼 문장: "A tag firing is not a conversion arriving. … Only the destination platform proves the conversion was received." | pstack `skills/principle-prove-it-works/SKILL.md:9`, marketingskills `conversion-tracking/SKILL.md:51` | 확인이 예상 밖으로 실패했을 때, 그리고 무엇을 "됐다"의 증거로 받을지 정할 때 | `agents/verifier.md`, `agents/qa-tester.md` | **부분.** `verifier.md:15,38`이 출처와 신선도를 따지지만, 실패 시 관측 방법을 먼저 의심하라는 순서와 증거는 받는 쪽에 있다는 원칙은 없다. **정정 (2026-11-28 deliberate 세션):** 증거가 받는 쪽에 있다는 원칙은 일반형으로 이미 있다(`verifier.md:22,25,60`). 실패의 원인을 증거로 가르라는 분류도 있다(`verifier.md:26,62`, `qa-tester.md:38,48`, `test-engineer.md:35`). 없는 것은 방법을 먼저 의심하라는 순서뿐이다. |
| A6 | "Belt-and-suspenders that "might help" is a hypothesis, not a fix. It does not ship. When evidence refutes a hypothesis, revert what it motivated." | pstack `skills/poteto-mode/playbooks/bug-fix.md:5` | 디버깅 중에 덧붙인 가드나 수정을 남길지 | `agents/executor.md` (correction 라운드), `agents/debugger.md` | **없음.** `refuted|revert what` grep 결과가 비었다. 감사자가 비슷한 표현을 찾았다. `executor.md:22`의 "Do not add speculative capability"와 `debugger.md:55`다. 하지만 반증된 가설이 낳은 변경을 되돌리라는 말은 없다. |
| A7 | "If the test still passes, it proves nothing. … **Change the internals** and keep every observable result. If the test fails, it is pinned to the implementation." | pstack `skills/principle-test-behavior-not-implementation/SKILL.md:13-14` | 자기가 쓴 테스트를 판정하거나 남길지 정할 때 | `agents/test-engineer.md` | **부분 (2026-11-28 deliberate 세션 정정. "없음"은 틀렸다).** 앞 절반(동작을 깨도 통과하면 무의미)은 실제로 목격하는 RED 규칙이 더 강한 형태로 잡고 있다(`test-engineer.md:23,35,55`, 그리고 `:46`과 `:56`의 mirror assertion). 뒤 절반은 목표가 적혀 있다(`test-engineer.md:21`, `:39`의 "accidental implementation coupling", `:44`). 없는 것은 내부를 바꿔 보는 절차뿐이다. 테스트를 약화하지 말라는 금지는 `executor.md:24,56`과 `qa-tester.md:25`에 있다. |
| A8 | "Boundary conditions defined alongside the done-criterion ("what it must NOT do") — anti-Goodhart; missing boundaries = a license to cheat." | ECC `skills/loop-design-check/SKILL.md:53` | 루프나 태스크의 완료 조건을 쓸 때 | `plugin/skills/execute/references/task-ledger-template.md`의 `completion_condition`, `plugin/skills/plan` | **부분 (라운드 1 감사 정정).** 비목표는 이미 요구된다. `planner.md:29,45`, `interview/SKILL.md:118,145`, `code-reviewer.md:33`, `verifier.md:34`. 빠진 것은 그것이 `completion_condition`까지 내려가지 않는다는 점뿐이다. **충돌:** `execute review-contract:36`은 지적이 완료 조건의 문구를 인용할 때만 BLOCK을 허용한다. 그러니 "하지 말 것"을 완료 조건에 넣으면 경계 위반이 BLOCK 사유가 된다. 의미가 바뀌는 변경이다. 이전 런의 항목 2(테스트 조작 함정 케이스)와 같은 실패를 겨냥한다. **정정 (2026-11-28 deliberate 세션):** BLOCK 사유는 완료 조건 인용만이 아니다. `Blocks`는 `regression: …`과 `instruction: …`도 받고, 상태는 접두사 뒤에 무엇이 오는지 검사하지 않는다(`execute/scripts/state.py`의 `_validate_blocks`). 완료 조건에 "unchanged" 같은 경계 문구를 넣는 일도 규칙 없이 이미 일어난다(미해결 2). |
| A9 | "**Dispatch the stage's declared inputs, not the accumulated pipeline.** … **Supersession means removal.** When a revision round replaces a draft, dispatch the current version only" | ARS `academic-pipeline/agents/pipeline_orchestrator_agent.md:762,764` | 리드가 워커 브리프를 조립할 때 | `plugin/prompts/lead.md` "Operating a worker" | **부분 (라운드 1 감사 정정).** 스킬 수준에서는 이미 장치가 있다. `ralplan/references/review-contract.md:14`("Do not include state history … revision note"), `ralplan/SKILL.md:49,57`, `execute/references/review-contract.md:62`("complete current text"). 빈 곳은 `plugin/prompts/lead.md`(5-23행 확인), 즉 스킬 밖에서 리드가 직접 쓰는 브리프뿐이다. 원문의 "measurably worsen"(`:760`)은 확인하지 않은 주장이고, 옮길 때 빼야 한다. **정정 (2026-11-28 deliberate 세션):** `plugin/prompts/lead.md`는 빈 곳이 아니라 이런 규칙을 싣지 않기로 한 파일이다. `15fb171`이 하네스와 런타임이 참으로 만드는 것만 남겼다. 그리고 kein은 대체된 판이나 앞선 지적을 일부러 보내는 자리가 있다. ralplan의 primed closure(`ralplan/references/review-contract.md:81`), execute final audit의 둘째 패스부터(`execute/references/review-contract.md:72`), 이전 감사가 낸 것을 이번 라운드가 닫았는지 묻는 research 감사 브리프다(미해결 6). |
| A10 | "Stop when the run-to-run spread is larger than the effect." 함께 볼 문장: "Removing a piece that takes 10% of the run can make the run at most about 11% faster. A result past a limit measured something other than the work" | pstack `skills/principle-explain-the-number/SKILL.md:9`, `skills/benchmark-checklist/SKILL.md:23` | eval이나 측정 결과를 믿고 행동하기 전 | `.claude/skills/sharpen` (개발용, 배포하지 않음) | **부분 (라운드 1 감사 정정. 라운드 1의 "없음"은 틀렸다).** 영어 grep이 한국어 파일을 못 봤다. `.claude/skills/sharpen/references/verdicts.md:42`("리플리케이트가 적다. 런은 비싸고 분산은 크다.")와 `:56-87`(arm당 리플리케이트 수, "작은 효과를 큰 분산으로 재려고 n을 올리는 것이 가장 비싼 순서다")가 이미 있다. 새로운 것은 "편차가 효과보다 크면 멈춘다"는 정지 규칙과 상한 산수(10%를 빼면 최대 약 11%)뿐이다. **충돌:** 리플리케이트 정책과 만나는 자리를 적어야 한다. 수요: 2026-11-27 tracer 재측정에서 대조군도 같이 움직여 n=3으로는 효과를 가를 수 없었다. |

### U-A. 이미 kein에 있는 것 (가져올 필요 없음)

- **추론을 사실로 쓰지 않는다, 지어낸 구체보다 모호한 표현이 낫다, 고칠 게 없으면 그대로 둔다** (humanizer, wshobson avoid-ai-writing): `agents/writer.md:24-30`에 이미 있다("Never state an inference or an assumption as fact", ""No change needed" is a valid result").
- **주장을 강하게 만들지 말고 글을 고쳐라** (ARS `draft_writer_agent.md:684`): `writer.md:40` "it may not make its claim stronger than its evidence"가 같다. 다만 ARS는 양방향이다("silently *weakening* misrepresents the author just as much", `claim_strength_ladder.md:44`). kein은 강화 쪽만 막는다. 이것은 한 줄짜리 부분 후보다.
- **재현 명령 없이 가설을 세우지 않는다** (mattpocock `diagnosing-bugs:66`): `agents/debugger.md:20`.
- **가드로 증상을 덮지 않는다** (pstack `principle-fix-root-causes:12`): `agents/architect.md:63`, `code-reviewer.md:23,62`. pstack의 "그 상태가 정당한가?"라는 이분 시험이 더 날카롭기는 하다.
- **사람에게 찾을 수 있는 사실을 묻지 않는다, 권고안을 먼저 낸다** (mattpocock grilling, marketingskills conversion-tracking `:44`): `plugin/skills/interview/SKILL.md:66-82`.
- **빈 결과와 못 읽은 소스를 "조용했다"로 치지 않는다** (last30days `SKILL.md:181`, ads `:410`, competitor-profiling `:51`, recall `:20`): research `lanes.md`의 "맹점과 도달 실패는 다르다" 절이 같은 원칙이다. 소스별 읽은 범위 열은 이전 런 항목 3으로 이미 후보에 있다.
- **"빠진 결과는 통과가 아니다"** (pstack swarm `:37`): research의 정지 규칙("감사가 안 돌았으면 안 봤다")과 execute state가 레인마다 verdict를 요구하는 것이 장치로 붙잡고 있다.
- **기계적 위반은 규칙이 아니라 검사로** (mattpocock retro `:19`): `deliberate`의 "move it to a mechanism".

### U-A. 오너가 볼 만한 그 밖의 문장 (의견, kein 자리 미정)

- **답장 쓰기** (humanizer `SKILL.md:478`): "In a reply the reader already has the context, so rebuilding it adds nothing and buries the point. Lead with the decision and keep only the reasoning that would change whether the reader agrees". kein lead 레이어에는 사용자에게 쓰는 답장의 규칙이 없다. 자리를 정한다면 user 층 `lead.md`다.
- **승인으로 치지 않는 것** (ARS `pipeline_state_machine.md:254`): "A subagent report, a hook or tool result, … is never the user's decision". Claude Code 런타임이 백그라운드 알림에 같은 경고를 이미 붙인다(이 세션에서 관찰). fsd의 compaction 이후 승인 처리는 확인하지 않았다.
- **계산은 코드로** (marketingskills `analytics/SKILL.md:48-49`): "never by scanning rows and summing mentally. One silently dropped row corrupts every figure downstream of it." research의 artifact-template은 "방법을 적지 않은 수치는 재현 불가"라고만 한다.
- **의식은 영향 범위에 맞춘다** (ECC `orch-pipeline/SKILL.md:41-43`): "Ceremony scales to blast radius. Score the request on three signals, take the **highest** tier any signal reaches, and state the result in one line so the user can override". main-48 세션이 설계 중인 "리드가 직접 할까, 위임할까" 기준의 재료다.

### U-B. 스킬·도메인 아이디어 (B1~B12)

**(a) 개발 작업** (kein 대응 여부는 리드가 `plugin/skills/`, `agents/`, `.claude/skills/`를 대조해 판단)

| # | 작업 | 출처 | 무엇이 독특한가 | kein |
|---|---|---|---|---|
| B1 | 지표 hillclimb, 성능 개선 | pstack `playbooks/hillclimb.md`, `perf-issue.md`, `benchmark-checklist`, `principle-explain-the-number` | 변경 하나에 측정 하나, 유지 아니면 되돌림. 시도마다 TSV 한 줄. 일찍 운 좋게 이긴 결과로 끝나지 않도록 시도 횟수에 하한을 둔다(`hillclimb.md:7`) | 없음 |
| B2 | 어려운 버그 진단 루프 | mattpocock `skills/engineering/diagnosing-bugs` | 1단계는 "빨갛게 될 수 있는 명령"을 이미 한 번 돌려 두는 것이다. 가설 3~5개를 "If X … then changing Y" 형식으로 세우고, 디버그 로그에 태그를 붙여 grep 한 번으로 치운다(`:57-110`) | `debugger` 역할은 있고 워크플로 스킬은 없다 |
| B3 | 프로젝트 검증 스킬 생성 | pstack `create-verification-skill`, `maintain-verification-skill` | 사용자 관점의 feature map, Launch/Doctor/Drive/Evidence/Cleanup 절. 한 번도 실행하지 않은 생성물은 초안이다(`:40`) | `qa-tester` 역할만 있다 |
| B4 | 기록에서 설계 이유 찾기, 사람에게 다시 설명하기 | pstack `why`, `how`, `recall`, `ketchup`; mattpocock `teach`, `wait-what` | 코드가 아니라 커밋과 PR 기록에서 답한다. 사람이 결정해야 할 것마다 권고안과 근거를 붙인다 | `handoff`는 에이전트용이다. 사람용은 없다 |
| B5 | 이슈·PR triage 상태 기계 | mattpocock `skills/engineering/triage` (+ `AGENT-BRIEF.md`, `.out-of-scope/`) | 범주 역할 둘과 상태 역할 다섯. 거절한 요청의 지식 베이스. 코드보다 오래가는 브리프 형식 | 없음 |
| B6 | 아키텍처 deepening, 도메인 용어집·ADR | mattpocock `codebase-design`, `domain-modeling`, `improve-codebase-architecture` | 금지 동의어가 있는 공용 어휘. 삭제 시험. ADR은 되돌리기 어렵고, 맥락 없이는 놀랍고, 실제 트레이드오프가 있을 때만 쓴다(`domain-modeling:68-73`) | `architect` 역할은 있고 스킬은 없다 |
| B7 | 결정 도구로서의 프로토타입 | mattpocock `prototype`, pstack `playbooks/prototype.md` | "결정이 없으면 프로토타입도 없다"(`prototype.md:7`). 로직은 HTML 파일 하나, UI는 한 경로에 변형 여럿 | 없음 |
| B8 | 루프·자율 실행 설계 리뷰 | ECC `skills/loop-design-check` | 실패 모드 다섯(구호 같은 목표, 스스로 채점하는 검증자, Goodhart, 실행 중 질문, 낡은 기억)과 "만들 가치가 있는가" 게이트(`:37-42`, `:99-107`) | `fsd`가 무인 실행을 하지만, 실행 전 설계 검토는 없다 |
| B9 | 스킬 준수 측정 | ECC `skills/skill-comply` | 지지·중립·경쟁 세 강도의 시나리오를 `claude -p`로 돌리고, 도구 호출 순서를 결정적으로 검사한다(`:11-17`) | `dev/eval`이 있다. 이것은 케이스 설계의 재료다 |

**(b) 개발 밖 도메인**

| # | 도메인 | 출처 | 무엇이 독특한가 |
|---|---|---|---|
| B10 | 측정·분석 (마케팅) | marketingskills `analytics`, `attribution`, `conversion-tracking`, `ads`, `ab-testing` | 근거 규율이 가장 촘촘하다. 같은 닫힌 관측 창끼리만 나눈다, 창이 다른 숫자는 더하지 않는다, 계산은 코드로, 원인을 못 찾았으면 못 찾았다고 쓴다 |
| B11 | 회사·경쟁사·커뮤니티 리서치 | marketingskills `reverse-engineer-marketing`, `competitor-profiling`; ECC competitive 파이프라인; wshobson `social-evidence-research`; last30days | 관찰/추론/미발견 세 단 라벨이 네 스킬에 반복된다. 수집 전에 프로토콜을 적는다(`social-evidence-research:19`). 확인 대상의 부분마다 증거 기록을 남긴다 |
| B12 | 학술 연구, 글쓰기, 의사결정 회의체 | ARS `claim_strength_ladder`, `sr-screener`, `ai_research_failure_modes`; humanizer; mattpocock `writing-fragments/beats/shape`; ECC `council`, marketingskills `marketing-council` | 주장 강도 사다리(양방향). 이중 블라인드 선별. 리드가 남의 의견을 읽기 전에 자기 입장을 적는다(`council:76-83`). 반대 입장 자리를 반드시 하나 둔다(`marketing-council:56`) |

공급망·영업·의료·법률 같은 나머지 도메인은 대부분 페르소나와 프레임워크 요약이고, 레인이 설명만 보고 판단했다(ECC 25번, agency-agents 35번).

**범위에 대한 의견.**
- kein은 개발 하네스다. (b) 도메인 스킬을 직접 들이기보다, 들인다면 `kein-findings`처럼 별도 플러그인으로 두는 편이 맞아 보인다.
- (b)에서 kein 본체에 바로 쓸 것은 도메인이 아니라 근거를 다루는 문장이다. A4·A5와 위의 "계산은 코드로"가 그렇다.
- (a)의 B1, B2, B8은 kein의 `execute`·`fsd`와 직접 맞물린다. (라운드 3에서 B8은 오너 판단으로 빠졌다. B1, B2, B4는 라운드 3~5를 본다.)

## 분해와 배정

이 분해는 자료를 읽기 전에 세운 것이므로 가정이다. 라운드 감사가 이를 교정한다.

| 단위 | 레인 | 담당 |
|---|---|---|
| U-A1. 각 레포에서 에이전트를 구속할 후보 문장. 실제 선택지와 따를 수단이 있고, 레포를 보면 알 수 있는 내용이 아니어야 한다. 원문 그대로, `파일:줄` 포함 | 규정된 것 (레포에는 실행 기록이 아니라 명세가 들어 있다) | 레포 크기로 나눈 `kein:document-specialist` 레인 넷 (아래) |
| U-A2. kein에 이미 있는 말인지, 넣는다면 어디(`파일:줄`)인지. `plugin/prompts/standing-prompt.md`로 거른다 | 일어난 것 (kein 자체 파일) | 리드 |
| U-B1. 각 레포의 스킬·에이전트가 하는 일을 작업 단위로 묶고, (a) 개발 작업과 (b) 개발 밖 도메인으로 나눈다 | 규정된 것 | 같은 레인 넷 |
| U-B2. kein에 대응하는 것이 있는지, 그 아이디어가 kein 범위에 맞는지 | 일어난 것 (kein의 `plugin/skills/`, `agents/`, `.claude/skills/`) | 리드 |

레인 분할. 괄호 안은 Markdown 파일 수이고, `find <clone> -name '*.md' -not -path '*/.git/*' | wc -l`로 셌다.
- L1: ECC (2,928).
- L2: academic-research-skills (1,159), humanizer (4).
- L3: wshobson/agents (795), marketingskills (494).
- L4: agency-agents (330), pstack (150), mattpocock/skills (130), last30days-skill (125), ponytail (60).

**소스.** 이전 런의 클론을 그대로 쓴다. 위치는 `/private/tmp/claude-501/-Users-kein-Documents-workspace-dev-kein-harness-main/ca266b91-1490-46c4-a3aa-244ff08b2310/scratchpad/repos/`이고, 세션 scratchpad라 지워질 수 있다. HEAD:

| 레포 | HEAD |
|---|---|
| agency-agents | `8ae6164` |
| mattpocock/skills | `6f7f783` |
| ECC | `4adeee6` |
| ponytail | `ebd8654` |
| humanizer | `a32f244` |
| marketingskills | `8fd2fca` |
| academic-research-skills | `18749d8` |
| wshobson/agents | `c96b5f6` |
| last30days-skill | `7c2e1c2` |
| cursor/plugins | `b7b93c3` |

**선행 스윕.**
- `.agents/kein/research/261125-popular-skill-repos.md`는 kein에 기록된 수요를 기준으로 메커니즘에 순위를 매겼고, 산문은 리드의 사전 판단으로 걸렀다. 이 사실은 그 문서의 짧은 답에 2026-11-28 자로 적혀 있다. 거기서 지나가며 메모한 산문 후보는 이번 런의 결과가 아니라 입력이다. 항목 7의 research-synthesist 문장들, pstack `worker.md`와 `poteto-mode`의 문장들이 그렇다.
- `references/corpora/260818-github-skills/`는 2026-08에 스킬 파일마다 "직접 해 본 사람만 쓸 수 있는" 문장을 하나씩 원문 그대로 뽑았다.
  - 이번 질문과는 다르다. 그쪽은 남이 도출할 수 없는 도메인 지식을 찾았고, 이쪽은 구속력 있는 규칙을 찾는다. 석 달 전 자료이기도 하다.
  - 열 개 중 아홉 레포의 기록이 들어 있다. `grep -c <owner/repo> provenance.tsv`로 센 결과는 agency-agents 0, mattpocock 98, ECC 25, ponytail 13, humanizer 2, marketingskills 108, academic-research-skills 422, wshobson 23, last30days 108, cursor/plugins 28이다.
  - 그래서 U-A의 교차 확인용이지 대체물이 아니다.
- `references/corpora/260926-github-agents/`(글쓰기 역할 에이전트 1,089개)와 `260926-github-designers/`(디자인 에이전트 405개)는 공개 코퍼스가 writer와 designer 역할에 대해 말하는 바를 이미 분석했다. U-B에서 나오는 글쓰기·디자인 아이디어는 새로 도출하지 않고 이 분석과 대조한다.

## 라운드

### 라운드 1

- **물은 것:** 열 개 레포 전체에 대해 U-A1과 U-B1.
- **레인:** 위의 L1~L4를 병렬로.
- **돌아온 것:** 네 레인 모두 산문 후보 30개 안팎과 작업 묶음 30~40개를 돌려줬다.
  - **읽은 범위** (레인 자기 보고):
    - ECC: 2,928개 중 정독 약 14, 부분 약 22, 제목만 약 20. 나머지 약 280개 스킬, 약 60개 에이전트, `docs/` 1,535개는 이름이나 설명만 봤다.
    - ARS: 약 760개가 eval·테스트 fixture였다. 정독 약 17, 부분 약 25. 나머지 에이전트 약 35개와 설계 문서는 이름만 봤다.
    - humanizer: `SKILL.md`와 `AGENTS.md`를 정독했다.
    - wshobson: 정독 19, 나머지 약 760개는 이름만.
    - marketingskills: 정독 2, 부분 18, guardrail 문구 grep 약 120줄. `references/`는 읽지 않았다.
    - mattpocock: 약 28개 정독.
    - pstack: 플레이북 전부와 원칙 21개, 스킬 12개 정독.
    - last30days: `SKILL.md` 앞 200줄과 레퍼런스 일부. 엔진 코드는 열지 않았다.
    - agency-agents: 정독 5, 나머지 약 300개는 description만.
    - ponytail: 스킬 5개 전부.
  - **인용 검증 (리드):** 레인마다 10~11개, 모두 41개를 원본 클론에서 `grep -F`로 찾았다. 41개 모두 있었다. 두 개(ECC osint `:131`, frontend-design-direction `:67`)는 원문이 줄바꿈으로 나뉘어 있어서 한 줄 검색에는 걸리지 않았고, `sed`로 확인했다. 하나(analytics `:48`)는 실제 위치가 `:49`였다.
  - **kein 대조 (리드):** 후보 주제마다 kein 파일 집합(`plugin/prompts`, `agents`, `plugin/skills`, `plugin-findings/skills`, `.claude/skills`, `~/.agents/kein/prompts`)을 `grep -rn -i -E`로 훑었다. 맞은 줄은 직접 읽었다. 결과가 답의 "kein 상태" 열이다.
- **감사 (새 `kein:critic`, 2026-11-28), 요지 인용:**
  - **소스 맹점:**
    - 네 레인 모두 규정된 것 레인(SKILL.md와 에이전트 문서)만 읽었다. 그 문서는 어떤 문장이 실제로 행동을 바꿨는지 보여줄 수 없다. "왜 구속하는가"는 전부 의견이다.
    - 클론이 모두 shallow라(`rev-list --count HEAD` = 1) 규칙이 사고 뒤에 들어왔는지, 나중에 뒤집혔는지 알 수 없다.
    - 메울 레인: 출처 레포의 일어난 것(`gh api` 커밋 이력), kein의 일어난 것(sharpen 대조 arm). 다만 `dev/eval/cases/`에 tracer, critic, test-engineer, verifier, debugger, executor를 부르는 케이스가 없어서 A1, A2, A5, A6, A7은 지금은 잴 수 없다.
    - kein 대조는 영어 `grep -E`만 써서, 한국어 파일을 볼 수 없었다.
  - **분해 맹점:**
    - 물은 것은 U-A1(수확), U-A2(겹침과 자리), U-B1(묶음), U-B2(겹침과 범위)였다.
    - 묻지 않은 것은 후보마다 kein에 그 결정 지점이 실제로 생기는가, 그리고 들어간 뒤 구속하는지 어떻게 알 것인가다(일어난 것 레인: kein 실행 기록과 eval).
    - open/closed thread가 이미 판정한 주제인지도 묻지 않았다.
  - **겹침 판정 정정:**
    - A10은 "없음"이 틀렸다(`sharpen/references/verdicts.md:42,56-87`).
    - A9와 A8은 "없음"이 너무 강하다(스킬 수준 장치, 비목표 요구).
    - A7과 A6은 대체로 맞지만, 비슷한 표현을 놓쳤다.
    - A2는 역할 파일에 없음이 확인됐다. A3은 부분이 확인됐다.
  - **standing-prompt 위반:**
    - A3의 절대 진술.
    - A1과 `tracer.md:28`의 충돌.
    - A1의 수요 근거가 브리프 탓일 수 있다는 점.
  - **약속 미이행:** 코퍼스 대조를 하지 않았다. A2의 문장은 `260926-github-agents`의 claim `c00493`이다. 나머지 A 인용 아홉 개는 어느 코퍼스에도 없다(`grep -rlF`).
  - **맹점과 도달 실패:** shallow 클론은 도달 실패다(`gh`로 이력을 가져올 수 있다). 레인 보고가 디스크에 없는 것은 기록 공백이다. 이름만 본 파일들은 모집단 선택이다.

### 라운드 2

- **물은 것:** 라운드 1 감사가 레인과 함께 지목한 맹점 셋.
  - 한국어를 포함한 kein 재대조와 thread 확인.
  - 출처 파일의 커밋 이력.
  - 후보마다 결정 지점이 kein에서 실제로 생기는가.
- **레인:** 일어난 것. 리드가 직접 돌았다.
- **돌아온 것:**
  - **한국어 재대조:**
    - 대상은 라운드 1 파일 집합에 `.agents/docs/open-threads.md`, `closed-threads.md`, `.agents/docs/skills/`를 더한 것이다. `반증|압박|양보|반박|자기 점검|관찰.{0,20}추론|되돌리|하지 말아야|비목표` 같은 한국어 패턴을 영어 패턴과 함께 썼다.
    - 감사자가 찾은 것 말고는 새로 겹치는 것이 없었다.
    - thread 중 이 주제들을 판정한 항목도 없었다. 맞은 것은 ralplan 비교 문서 두 줄인데, 다른 맥락의 "반박"과 "양보"였다.
  - **출처 이력:** `gh api --paginate "repos/<repo>/commits?path=<path>&per_page=100"`로 가져왔다. 인용한 줄이 언제 들어왔는지는 shallow 클론으로 알 수 없어서, 파일 단위로만 봤다.

    | 후보 | 커밋 수 | 기간 | 읽을 만한 것 |
    |---|---|---|---|
    | A1 ECC osint | 6 | 2026-09-21 하루 | **정정 (라운드 2 감사):** ECC가 새로 쓴 파일이 아니다. 추가 커밋 `559c295`의 `ATTRIBUTION.md`(HEAD에는 없음)에 따르면 shoyann/RZK-The-Hunter(`awesome-osint-operator` 1.4.0)를 각색한 것이고, 라이선스는 **CC BY-SA 4.0**이다. 문구를 옮기면 같은 조건으로 공유해야 한다. ARS처럼 생각만 가져가고 문장은 새로 써야 한다. 원문의 이력은 업스트림 레포에 있고, 읽지 않았다 |
    | A2 ARS devils_advocate | 36 | 2026-02 ~ 11 | 압박 규칙은 `#274 … pressure-stable boundary reinforcement`(2026-06-08)에서 들어왔다. L2가 읽은 설계 문서 274는 "self-simulation is theater"라며 측정하지 않았다고 스스로 밝힌다 |
    | A3 ECC gateguard | 40 | 2026-04 ~ 11 | `rewrite routineBashMsg to use fact-presentation pattern`(2026-04-21) |
    | A4 marketingskills conversion-tracking | 25 | 2026-10 ~ 11 | 구체 사례(`don't count a Formidable conversion after a failed AJAX submit`)를 고친 커밋이 있다. 실제 실패를 고치며 다듬어진 파일이다 |
    | A5, A6, A7, A10 pstack | 4~16 | 2026-05 ~ 11 | 넷 다 `cut 19 more instructions Opus 5.5 does not need (#419)`, `distill skill prompts to cut tokens (#538)` 같은 삭제 작업을 거치고도 남았다. 삭제 작업에서 살아남았다는 것은 약한 근거다(의견) |
    | A8 ECC loop-design-check | 4 | 2026-06 ~ 09 | 특기할 것 없음 |
    | A9 ARS pipeline_orchestrator | 86 | 2026-02 ~ 11 | `Context Hygiene dispatch discipline`(2026-06-09)에서 들어왔다 |

  - **결정 지점이 kein에서 생기는가:**
    - **역할 호출 횟수 (라운드 2 감사가 다시 셈).**
      - 감사자는 `~/.claude/projects` jsonl에서 서로 다른 `tool_use` id를 셌다. 리드가 처음 센 패턴 맞은 횟수는 대략 세 배 부풀어 있었다. 한 번의 호출이 여러 줄에 기록되고, `api-request-blob`에도 남기 때문이다.

        | 역할 | 서로 다른 호출 | 패턴이 맞은 횟수 |
        |---|---|---|
        | tracer | 5 | 17 |
        | debugger | 18 | 70 |
        | test-engineer | 24 | 67 |
        | critic | 304 | 899 |

      - 범위도 좁다. 모든 프로젝트를 합친 값이고, 대부분 `descvi-*`와 `worktree-*`에서 나왔다. kein-harness-main에서 불린 critic은 8번이다. `ocs team`/`ocs ask` 레인과 eval arm은 포함되지 않는다.
      - **이 수는 결정 지점이 아니다.** 역할 파일이 몇 번 로드됐는지를 셀 뿐이다. "반증 방법을 적고 실행하지 않는" 결정은 리드의 진단, debugger, research에서도 생긴다. 테스트를 남길지는 execute에서 주로 executor가 정한다. 그래서 "A1의 결정 지점은 드물다"는 결론은 이 수에서 나오지 않는다.
    - **보관된 execute state 57개의 리뷰 역할.** `find ~/Documents/workspace -path '*/.agents/kein/runs/*' -name state.json`으로 찾아 `reviewer_role`을 셌다.

      | 역할 | 지적 수 |
      |---|---|
      | code-reviewer | 376 (+61 `@claude`) |
      | verifier | 125 |
      | architect | 50 |
      | critic | 34 |
      | test-engineer | 32 (+12) |

      `"primed": true`는 0번이다.
      - **정정 (라운드 2 감사):** `primed`는 런 전체에 거는 `--primed` 플래그다(`execute/scripts/state.py:1037,2070`). closure check마다 붙는 표시가 아니다. 2026-09-26(`4a41c57`)에 생겼다.
      - 그리고 "execute state 57개"는 실제로는 execute 32, ralplan 15, fsd 10이다. 그래서 위 리뷰 역할 표에는 ralplan 리뷰어가 섞여 있다.
      - 따라서 "A2는 execute 안에서 생기지 않았다"는 보이지 않았고, 재지 않은 것이다.
- **이 라운드의 결과로 바뀐 판단:** 감사 뒤에 남은 것은 짧은 답의 우선순위 의견뿐이다. 결정 지점의 빈도는 재지 못했다.
- **감사 (새 `kein:critic`, 2026-11-28), 요지 인용:**
  - **소스 맹점:**
    - 역할 호출 수는 세 배쯤 부풀었다(정정값은 위 표). 게다가 결정 지점이 아니라 역할 로드 횟수다. 그래서 "A1은 드물다"는 따라 나오지 않는다. A7도 같다. 테스트를 남길지는 주로 executor가 정한다.
    - `primed` 0회로는 A2의 결정 지점이 없다는 것을 보일 수 없다. 플래그의 의미가 다르고, 생긴 시점이 늦고, 기록되지 않는 closure도 있고, 셈에 ralplan과 fsd state가 섞였다.
    - 메울 레인은 일어난 것이다. 결정 자체를 transcript에서 센다. 예를 들어 제안된 probe와 실행된 probe, 이전 리뷰어에게 보낸 SendMessage, ralplan deferral.
  - **도달 실패:**
    - A1 출처는 업스트림 각색본이다(CC BY-SA 4.0). `commits?path=`는 각색을 따라가지 못한다. 업스트림 레포에 `gh api`를 쓰면 메울 수 있다.
    - 인용한 줄의 날짜는 커밋별 patch나 non-shallow 클론의 `git log -S`로 알 수 있다.
  - **분해 맹점:**
    - kein에서 각 결정이 실제로 어디서 내려지는가. 어느 역할 파일에 들어갈지와는 다른 질문이다.
    - A2가 ralplan의 deferral, closure 단계에서 생기는가.
  - **라운드 1 감사에서 이어진 미이행:**
    - B12를 `260926-*`와 대조하지 않았다. 예를 들어 `260926-github-agents/analysis/synthesis.md:437,263`과 `themes/style.md:136`이 이미 ARS의 주장 보정을 분석했다.
    - U-A를 `260818`과 주제 수준에서 대조하지 않았다. `pass1/pass2.jsonl`에 "falsif"가 11번 나온다.
    - `c00493`은 인용 9개를 담은 파일 단위 id다. 260926 분석은 그 파일의 다른 줄만 인용했다.
  - **일관성:**
    - 짧은 답에서 A4와 A5가 빠졌다.
    - 라운드 표시가 틀렸다. A8~A10 정정은 라운드 1 감사에서 왔다.
    - 상태 줄이 낡았다.
- **리드가 반영한 것 (읽기만 했다):**
  - 위 정정 전부.
  - A1 출처의 `ATTRIBUTION.md`를 `gh api "repos/affaan-m/ECC/contents/skills/osint-investigation/ATTRIBUTION.md?ref=559c295"`로 직접 확인했다.
  - 짧은 답, 라벨, 상태 줄을 고쳤다.
- **돌지 않은 것:** 감사가 지목한 측정(결정 자체를 transcript에서 세기), 코퍼스 대조, 업스트림 이력. 모두 메울 레인이 있으므로 정지 규칙상 다음 라운드가 열려 있다. 리드는 여기서 오너의 판단을 받으려고 멈췄다. 깨끗하게 끝난 감사가 아니다.

### 라운드 3 (U-B (a) 개발 작업만)

- **연 이유:** 오너가 (a) 개발 작업 아이디어로 진행하라고 했다(2026-11-28). 미해결 5의 범위 결정은 오너가 내렸다. (a)는 kein 본체에 두고, (b)는 보류다. B8은 오너 판단으로 뺐다. fsd 루프가 고정이라 따로 설 이유가 약하다(아래 "오너 의견").
- **물은 것:**
  - (수요) 오너의 실제 개발 세션에서 B1~B7에 해당하는 작업이 얼마나 자주 생기는가. 리드는 각각을 어떻게 처리했는가. B2는 수정 시도 횟수와 debugger·tracer 호출 여부, 그리고 루프가 꼬인 징후까지.
  - (출처) B1~B4, B6, B7 출처 스킬의 단계를 나눈다. 단계마다 장치로 잡히는지 산문뿐인지, kein의 어느 줄이 이미 덮는지, 남는 것을 실을 가장 작은 형태는 무엇인지.
- **레인:** 수요는 일어난 것 레인으로, general-purpose 서브에이전트가 맡았다. 출처는 규정된 것 레인으로, general-purpose 서브에이전트가 클론과 kein을 직접 읽었다. 규정된 것 레인은 원래 `document-specialist`에 강제 배정되지만, 이번 대상은 바깥 문서가 아니라 로컬 클론과 kein 파일의 대조라서 general-purpose로 보냈다.
- **돌아온 것, 수요 (스크립트와 덤프는 이 세션 scratchpad의 `extract.py`, `dedupe.py`, `ctx.py`, `dump*-*.txt`. 휘발성이다):**
  - **표본:** descvi, AI_TOP_100, risu-workbench, descvi-rea, wiki. 자동화 세션은 뺐다. 모든 user 기록이 `entrypoint` sdk-cli/sdk-ts이고 `origin.kind == "human"`인 프롬프트가 없는 세션 478개 등이다. Orca가 주입한 줄 78개도 뺐다. 포크와 복사본은 (timestamp, text)로 합쳤다. 남은 것은 오너 턴 1,086개, 논리 세션 40개이고, 전부 읽었다(턴마다 앞 170~230자). 약 20건은 앞뒤 답까지 읽었다. 코더는 한 명이고 codex 세션은 읽지 않았다.
  - **종류별 (세션 / 요청):**

    | 종류 | 세션 | 요청 | 처리 |
    |---|---|---|---|
    | B4 설계 이유, 잃어버린 이력 ("~했더라", "왜 ~임?") | 17 | 58 | 리드 혼자. 디스패치도 스킬도 없음 |
    | B4b 리드 자신의 질문·보고를 다시 설명 ("q1 q2 제대로 설명점") | 9 | 18 | 리드 혼자. 별도로 "한국어로" 교정 13건(6세션) |
    | B3 검증 방법 세우기 | 11 | 24 | 리드 혼자. 결과는 메모리, AGENTS.md 한 줄, 또는 아무 데도 남지 않음 |
    | B2 어려운 버그 | 11 | 22 | `debugger`는 4건에 호출. 오너가 올린 버그에 `tracer`를 부른 적은 없음 |
    | B1 지표, 성능 | 9 | ~18 | gate 시간은 `/kein:fsd`, 나머지는 리드가 임시 스크립트로. 측정과 변경을 이어 가는 기록은 없음 |
    | B5 triage | 7 | ~12 | 전부 descvi 내부 KI 레지스터. GitHub 이슈·PR triage는 0 |
    | B6 아키텍처 | 9 | ~10 | 하나만 fsd이고 나머지는 대화로. 결정은 오너가 요청했을 때만 기록 |
    | B7 프로토타입 | 5 | ~11 | 한 디자인 세션에 몰림. 대부분 리드 혼자 |

  - **B2의 수정 시도:** 코드 수정 없이 설명으로 끝남 8, 한 번에 끝남 7, 두 번 이상 4, 미해결 3.
  - **B2에서 루프가 꼬인 징후:**
    - (1) 카카오 발송 실패를 대회 기간 내내 못 고쳤다(`AI-TOP-100/55ce11b8` L12796, L14830, L20510). 대회 뒤에도 "우리는 왜 간간히 전송이 실패하는 문제가 있었지?"(`dc29cb42` L11125)가 나왔다.
    - (2) AWS 리전 문제에서 같은 질문이 두 번씩 나왔고, 오너가 문서를 붙여 넣어서야 풀렸다(`risu-workbench/e516ea5b` L214-288).
    - (3) 리드가 4회 A/B로 브랜치 회귀라고 판정했는데, debugger가 60회를 돌려 main과 tip이 같은 36/60임을 보였다. 리드가 철회했다(`descvi/323c63a7` L48289).
    - (4) 디자인 불일치는 두 라운드 걸렸다(`3aa2c63b` L39150, L39780).
    - (5) 한국어 IME 결함이 여러 slice에 걸쳐 재발했다.
  - **목록 밖에서 가장 큰 것:** 멀티 세션 조정과 핸드오프(descvi 14세션에 98턴). 이것은 Orca 쪽 일이다. 그다음은 오너가 직접 하는 수동 QA(6세션)와 제품 세션에서 하네스 결함을 가려내는 일(6세션)이다.
- **돌아온 것, 출처 (요지):**

  | 후보 | kein에 없는 것 | 가장 작은 형태 (레인 의견) |
  |---|---|---|
  | B1 | (a) 성능 숫자를 검증하는 방법: 번갈아 반복, 중앙값과 범위, profile로 찾은 병목, 양쪽 튜닝, 한계 계산, "결론 안 남" 판정. (b) 고정한 하네스 위에서 "유지 아니면 되돌림" 루프 | (a) execute의 조건부 reference. (b) 지금은 없음. execute 원장에는 시도를 되돌리는 처분이 없어서(`execute/scripts/state.py:109`), 하려면 따로 state를 가진 스킬이 필요하다. 출처의 "최소 10회"는 sharpen의 "횟수 캡은 정지 규칙이 아니다"와 부딪힌다 |
  | B2 | 이미 돌려서 보여 준 빨간 명령이 없으면 가설로 가지 않는다. 진단 역할이 모두 읽기 전용이라 그 명령을 누가 만드는지 비어 있다. 한 번에 하나씩 잘라 줄이기, 간헐 결함의 재현률 높이기, 태그 붙인 로그를 grep으로 치우기, "맞는 seam이 없다"를 finding으로 남기기 | `debugger.md:20` 고치기(`:28`과 부딪힘)와 원장 템플릿 한 줄. 스킬로 두면 목록 비용이 들고 execute와 겹친다 |
  | B3 | 실행해서 증명한 프로젝트 로컬 레시피(Launch, Doctor, Drive, Evidence, Cleanup)와 feature map, 그리고 그 유지 | 지금은 없음(내장 `run`과 `qa-tester`). 따로 하나: `qa-tester.md:27`의 정리 규칙에 증거 예외가 없다 |
  | B4 | 커밋과 PR 기록을 1차 증거로 "왜"에 답한다. 저자를 인용하고 추론을 표시하고 빈 곳을 이름 붙인다. fsd 밖의 따라잡기 답 | `architect.md`에 한 줄(`:25`과 부딪힘). how, recall, ketchup은 이미 있거나 fsd closeout이 장치로 잡는다 |
  | B6 | 삭제 시험과 seam 실재 시험. 코드베이스 전체에서 deepening 후보 조사. 블라인드 다중 설계 | `architect.md` 4단계에 두 줄. 나머지는 없음 |
  | B7 | "결정이 없으면 프로토타입도 없다". 로직 모델 데모 | 없음(`designer.md`와 플랜 Evidence Gate) |

  - 레인이 본 비용 관찰 하나. `disable-model-invocation: true` 스킬은 이 세션 목록에 없었다. 레인이 서브에이전트 목록에서 본 것이고, finding으로 기록된 것은 아니다.
- **평가 (리드):**
  - **두 레인이 엇갈리는 곳은 "누가 그 순간을 알아보는가"다.** 출처 레인은 B4, B2의 자리를 디스패치되는 역할(`architect`, `debugger`)로 골랐다. 그런데 수요 레인에서는 B4 58건(B4b 18건 별도)이 거의 모두 디스패치 없이 리드가 답한 것이었다. B2도 22건 중 debugger를 부른 것은 4건이었다. 역할 파일에 넣은 문장은 리드가 그 역할을 부를 때만 로드된다. 그러니 오너가 직접 올린 순간에 한해서는, 역할 파일 자리가 수요가 생기는 자리와 맞지 않는다. execute 안에서는 debugger 디스패치가 바로 B2 수요가 채워지는 자리다(감사 SB2). **정정 (라운드 3 감사):** 이 엇갈림의 상당 부분은 브리프가 만들었다. 출처 브리프는 역할 파일만 '관련 있다'고 주었고, 리드 쪽 자리나 트리거 쪽 자리는 묻지 않았다.
  - 오너도 같은 것을 말했다(2026-11-28): "B4는 쓸 일 많고. B2도 종종 있었고, B1도 몇몇 타이밍은 있었는데, 내가 '이걸 써야하나?'라고 판단하기는 어려운 느낌이 있을 뿐임." 그러니 사용자만 부르는 스킬은 이 셋에는 맞지 않는다. 그 순간을 알아보는 것은 리드나 장치여야 한다.
  - **B4가 요청 수로는 가장 크다.** 실패 수로는 재지 않았다(감사 DB1). 출처가 주는 핵심은 "기록에서 답하고, 저자를 인용하고, 추론을 표시하고, 기록이 답하지 않는 것을 말한다"이다. 자리 후보는 둘이다. 하나는 모델이 부를 수 있는 스킬로, "~했더라/왜 ~임" 순간에 description으로 트리거된다. 다른 하나는 리드 층의 한 줄이다. B4b와 "한국어로" 교정은 같은 부류(오너가 읽는 설명)이지만 출처의 `why`와는 다른 행동이다.
  - **B2:** 꼬인 징후 (3)은 출처가 말하는 관문과 맞는다. 리드의 4회 A/B는 "이미 돌려서 보여 준, 결정적인 빨간 명령"이 아니었고, debugger의 60회가 그것을 바로잡았다. 이 사례는 B1 (a)의 "번갈아 반복하고 산포를 보고 결론 안 남을 허용한다"에도 걸린다. **정정 (라운드 3 감사):** 리드는 이미 빨갛게 될 수 있는 간헐 명령과 교차 실행을 갖고 있었다. 실패는 n=4로 결론 낸 것이고, 그것을 기존 debugger가 바로잡았다. 그러니 이 사례는 빈 곳의 증거인 만큼 기존 장치가 덮는다는 증거이기도 하다. (1)과 (2)는 진단 절차보다는 외부 시스템(카카오 클라이언트, AWS 콘솔) 문서를 읽지 않은 쪽에 가깝다. 앞뒤 답을 다 읽지 않았으니 의견이다.
  - **B1:** 수요의 대부분은 측정 검증 (a)이다. "유지 아니면 되돌림" 루프 (b)는 gate 시간과 AI_TOP_100 발견률 두 군데에서만 보였다.
  - **B3:** 출처 레인은 "지금은 없음"이라고 했지만, 수요(11세션 24건, 결과는 메모리나 AGENTS.md 한 줄에 남거나 아무 데도 남지 않음)와 오너의 말("테스트 환경 자체를 규격화 하는 게 중요할 것 같음", `323c63a7` L46437)을 보면 다시 볼 만하다.
  - **B5:** GitHub triage 수요는 0이다. 출처의 상태 기계는 맞지 않는다. 내부 백로그(KI) triage는 따로 생각할 일이다.
  - **B6, B7:** 수요가 작고 기존 역할이 덮는다. 출처 레인 의견대로 B6만 `architect.md` 두 줄 후보로 남긴다.
- **오너 의견 (2026-11-28), fsd와 B8:**
  - 루프 점검을 넣으려면 fsd가 스킬을 블록처럼 쌓는 스킬이 되거나, 그런 스킬을 만든 뒤 그 안에 합치는 게 낫다. 에이전트가 블록을 쌓아 루프를 완성하는 스킬이 가능하면 좋다.
  - 리드 확인: 그 바탕은 일부 있다. fsd의 단계 목록은 이미 데이터다(`7deacf4`, `a7b08e1`, `33b2010`). `start --pipeline name[=skill],...`으로 document stage를 쌓는다.
  - 다만 세 가지가 막는다. 모양이 `D* [interview] [ralplan] [execute]`로 한정된다. 반복과 분기가 없다. `fsd/SKILL.md`와 argument-hint에 `--pipeline`이 없어서 리드가 조립할 줄 모른다.
  - 쌓는 블록의 후보에 B1 (b)와 B2가 들어간다.
- **감사 (새 `kein:critic`, 2026-11-28), 요지 인용:**
  - **소스 맹점:**
    - SB1. 수요 자료에는 리드가 답하려고 무엇을 찾아봤는지, 그 답이 맞았는지가 없다. `extract.py`는 Agent와 Skill 호출만 남긴다. 감사자가 B4 예 5건의 도구 호출을 열어 보니, 5건 모두 리드가 답하기 전에 프로젝트 기록(requirements, roadmap, plan, notes)을 grep했다. 그러니 "리드 혼자"가 "기록 없이"를 뜻하지는 않는다. 메울 레인: 일어난 것.
    - SB2. 수요 자료는 메인 스레드에서 오너가 올린 순간뿐이다(`isSidechain`은 건너뜀). execute나 fsd 안, 서브에이전트 안에서 생긴 B 순간은 담을 수 없다. 메울 레인: 일어난 것. 사이드체인 transcript와 보관된 state를 읽는다.
    - SB3. 출처 레인은 양쪽 다 규정만 읽었다. 그래서 "kein이 덮는다/없다"는 kein이 실제로 한 일이 아니라 산문으로 판단한 것이다. 반례가 있다. `323c63a7` L48167의 debugger 브리프는 이미 같은 부하 아래 교차 A/B를 실었고, debugger는 60회를 돌렸다. 메울 레인: 일어난 것.
  - **분해 맹점:**
    - DB1. 실패 징후는 B2에만 물었다. B4와 B3의 순위는 요청 수이지 실패 수가 아니다.
    - DB2. B4 요청마다 어느 기록이 답이 되는가. 예들의 답은 requirements, roadmap, plan, notes에서 왔고, 일부는 정의나 대회 이력이다. 그렇다면 맞는 출처는 `why`(커밋·PR)가 아니라 `recall` 쪽일 수 있다.
    - DB3. 제안한 인식 장치(description 트리거, 리드 층 한 줄)가 그 순간에 실제로 켜지는가. 기록된 finding이 없다. 메울 레인: 일어난 것(`dev/kein-dev eval`에 실제 B4 프롬프트를 넣는다).
    - DB4. 리드 층에 두는 것이 kein 규칙(`15fb171`, 사용자 층 비용)과 맞는가. deliberate가 물을 일이라 라운드를 열지 않는다.
    - DB5. 대표성(오너 한 명, 코더 한 명). 낮은 비중이고, 라운드를 권하지 않는다.
  - **도달 실패:**
    - kein-harness 세션은 키워드 수만 셌다(38세션, 308턴, K4류 19턴/7세션, K1류 7턴/3세션). 라운드 3 본문에는 이것이 빠졌다.
    - codex 세션은 읽지 않았다.
    - 내장 `run`은 목록 설명으로만 판단했다. 본문은 Claude Code 설치본에서 꺼낼 수 있다.
    - pstack의 `visualize`(클론에 없음), `unslop`, `interrogate`, `principle-model-the-domain`은 읽지 않았다.
    - 기록 공백: 턴별 분류가 저장되지 않았다. Orca 줄 78개를 뺀 단계도 저장된 스크립트에 없다.
  - **스팟 체크:**
    - 1,086턴과 40세션은 대략 재현된다. 저장된 스크립트로는 1,139턴이고, 손으로 빼면 1,090턴이다.
    - L48289, L46437, `dc29cb42` L11125, 출처 레인의 kein 인용과 클론 인용은 모두 확인됐다.
    - L46437은 "메모리에 남기자"로 끝난다. 그래서 B3의 "결과가 남지 않음"과 맞지 않는다.
  - **판정:** 일어난 것 레인으로 라운드 4를 연다. B4 58건마다 리드의 도구 호출과 답, 오너의 후속 반응을 읽는다(어느 기록이 답했고 답이 맞았는지). descvi의 debugger 사이드체인도 함께 읽는다. B4 트리거를 eval로 재는 것(DB3)은 그 뒤에도 모델이 부르는 B4 스킬이 후보로 남을 때만 한다.
- **리드가 반영한 것:** 평가의 과장 넷을 위 정정으로 고쳤다("모두 리드 혼자", 역할 파일 자리, B2 (3), B3 "남지 않음"). 엇갈림이 브리프 탓이라는 점도 적었다.

### 라운드 4 (B4와 B2 순간에 실제로 어떻게 답했나)

- **연 이유:** 라운드 3 감사가 SB1~SB3과 DB1, DB2를 지목했고, 메울 레인(일어난 것)도 함께 지목했다.
- **물은 것:**
  - B4 요청마다 리드가 무엇을 읽고 답했는지, 그 답이 유지됐는지를 본다. 질문은 why(설계 이유), what(정의나 과거 사건), where/when(과거 결정 찾기)으로 나눈다.
  - descvi의 `debugger`, `tracer` 디스패치가 실제로 무엇을 했고 결론이 유지됐는지를 본다.
  - 이번에는 kein-harness 세션도 K4와 K1에 한해 읽는다.
- **레인:** 일어난 것. 라운드 3 수요 레인의 서브에이전트를 이름으로 이어 받아, 그 분류 위에서 돌렸다.
- **돌아온 것:**
  - 라벨과 재현 스크립트는 이 세션 scratchpad에 있다(`k4_labels.tsv` 106행, `b2_dispatch.tsv`, `labels.py`, `k4trace.py`, `sidechains.py`; 휘발성). Orca 줄 제외는 이제 `dedupe.py`에 들어 있다.
  - **정정 둘:**
    - debugger 디스패치는 18건이다(라운드 3의 17은 앞 턴 귀속 방식 탓).
    - kein-harness는 코디네이터 브리프와 핸드오프 프롬프트 23개가 오너 턴으로 섞여 있었다. 이를 빼면 285턴, 24세션이다.
  - **B4 출처와 유지 (프로젝트와 kein-harness 합산):**

    | | n | 받아들여짐 | 유지 안 됨 |
    |---|---|---|---|
    | K4a, 찾아보고 답함 | 55 | 51 | 4 |
    | K4a, 맥락만으로 답함 | 23 | 19 | 4 |
    | K4a, 답하지 않음 | 2 | 0 | 2 |
    | K4b, 찾아보고 답함 | 16 | 9 | 7 |
    | K4b, 맥락만으로 답함 | 10 | 10 | 0 |

    - **프로젝트 K4a 58건의 1차 출처:** 문서 19, 맥락 16, 코드 12, 런타임 7, 답 없음 2, 커밋 1, 외부 1. 보조 출처까지 세면 커밋은 7건이다. 메모리와 이전 세션 transcript는 한 번도 읽지 않았다.
    - **질문 종류:** why 21, what 30, where/when 7.
    - **kein-harness K4a 22건:** 커밋 4, 20건 받아들여짐.
  - **유지되지 않은 K4a:**
    - 맥락만으로 답해서 틀린 사례:
      - `11b04592` L1638: 목업을 돌려 보지 않았다.
      - `e516ea5b` L223: AWS 리전을 추측했고, 오너가 문서를 붙여 넣고서야 풀렸다.
      - `caf9d3cf` L4002: 이 세션의 "지금 해볼 수 있는 것" 목록이 낡아 있었다.
    - 답하지 않은 사례: `0186bf6b` L5640(/fsd가 오너 전용인지). **정정 (라운드 4 감사):** `a4f3ae2c` L23391(허용이 왜 필요한지)은 L23617에서 답했다. 그러니 K4a "답하지 않음"은 1건이다. trace가 다음 오너 턴 직전의 마지막 리드 텍스트만 남겨서 생긴 오류다.
    - 다른 질문에 답한 사례: wiki `2f1efd7e` L878.
  - **K4b 실패는 사실이 아니라 이해의 문제다.**
    - 리드가 기록을 근거로 자기 질문을 설명했는데, 오너에게 너무 빽빽했다. 예: `6b0cfcab` L15605의 "개어렵네... 대충 알아듣긴 했는데" 세 번, `3aa2c63b` L17276의 "q1 q2 제대로 설명점", `323c63a7` L78149의 "아 지금 뭔가 보기 애매해서 일단 추천대로 해줘".
    - 약어나 내부 라벨을 묻는 후속 질문도 있었다: "13은 뭔지 모르겠네", "캐럿이 뭐였지?", "L4가 뭐지."
  - **B2 디스패치 20건 (debugger 18, tracer 2):**
    - 빨갛게 될 수 있는 명령을 만들거나 돌린 것은 9건이다. 나머지 11건은 읽기 전용이었고, 그중 약 8건은 브리프가 Playwright 실행을 막았다.
    - 총 실행은 약 480회(AC2를 두 트리로 세면 약 560회)이고, 최소 사례로 좁힌 것이 7건이다. **정정 (라운드 4 감사):** 처음 보고는 약 650회였는데 `b2_dispatch.tsv`로 재현되지 않는다.
    - 결론은 17건이 유지됐다. 이 수에서는 a0e0c950(등록됐지만 증명되지 않음)을 뺐고, 몇 건은 확인이 아니라 리드가 결론을 받아들였다는 뜻이다(a3923317). 그중 2건은 리드의 판단을 뒤집었다(KI-54 36/60, KI-77 메커니즘).
    - 유지되지 않은 것 1건(H45-A)은 리드가 trace로 기각했다.
    - 결론이 나지 않은 것 1건은 qa-tester로 넘겼다.
  - **kein-harness K1:** 지표를 반복해서 올리는 작업은 없었다. 경계 사례 하나는 태스크당 checkpoint 8.9회를 줄이는 일이었는데, 반복 루프는 아니었다.
- **평가 (리드):**
  - **B4의 `why`(커밋·PR을 1차 증거로)는 수요와 맞지 않는다.** 답의 대부분은 문서와 코드에서 왔다. 커밋은 1차 출처로 1건(kein-harness 4건)뿐이다. 찾아보고 답한 것은 93%(51/55)가 유지됐다.
  - **`recall`(이전 세션 transcript)도 맞지 않는다.** 한 번도 쓰지 않았고, 쓰지 않아서 생긴 실패도 보이지 않았다.
  - **B4의 실제 약점은 둘이다.**
    - (가) 맥락만으로 답한 것: 23건 중 3건이 정정됐다. 찾아본 답은 55건 중 0건이다. 받아들여지지 않은 것 전체로 보면 4/23 대 4/55다. **정정 (라운드 4 감사):** 처음에는 "55건 중 4건이 틀렸다"고 썼는데, 그 4건은 정정이 아니라 부분, 반박, 재질문이었다. 또 리드는 안다고 믿을 때 맥락으로 답하고 모를 때 찾아본다. 그러니 이 차이를 찾아본 효과로 읽을 수 없다. 앞의 4건 중 둘은 확인할 수 있었던 것(목업 실행, AWS 문서)이고, 하나는 낡은 목록이다.
    - (나) 리드가 자기 질문이나 보고를 설명할 때 오너가 못 알아들은 것: K4b의 찾아본 답 16건 중 7건.
    - (가)는 "확인할 수 있으면 확인하고 답한다" 계열이다. 프로젝트 층 `lead.md` Rulings가 오너의 전제에 대해서는 이미 그렇게 쓰고 있다. 리드 자신의 전제에는 아직 아니다.
    - (나)는 글쓰기의 문제이고, 출처로는 mattpocock `wait-what`(쉬운 말로 다시 설명)에 가깝다. 라운드 3 출처 레인은 이것을 "범위 밖"으로 뺐는데, 수요는 바로 이쪽에 있다. **정정 (라운드 4 감사):** `wait-what`은 `disable-model-invocation: true`이다. 놓친 뒤에 사용자가 부르는 한 줄짜리 재설명이라, 라운드 3이 배제한 모양이다. 실질 지렛대인 `GLOSSARY.md`는 B6 쪽이다. 그리고 "빽빽함"은 재지 않고 단정한 것이다.
  - **B2는 장치가 이미 일한다.** debugger와 tracer의 결론은 20건 중 17건이 유지됐고, 리드를 두 번 바로잡았다. 빈 곳은 진단 역할이 아니라 리드가 부르지 않은 쪽이다. 오너가 올린 버그 22건 중 디스패치는 4건이었다. 부르지 않아서 틀린 것으로 보이는 것은 AWS 1건이고, 카카오 건은 원인을 모른다. 새 스킬이나 `debugger.md` 수정을 받칠 실패는 보이지 않는다.
  - **B1:** kein-harness에는 수요가 없다. 프로젝트 수요(~18건)는 측정 검증 쪽이고, 그 실패 사례(n=4 A/B)는 debugger가 덮었다.
- **감사 (새 `kein:critic`, 2026-11-28), 요지 인용:**
  - **소스 맹점:**
    - SB-a. "유지"는 오너의 다음 두 턴에 이의가 없었다는 뜻이다. 답이 맞았다는 뜻이 아니다. "~했더라"는 기억이 안 나서 묻는 것이라, 그럴듯한 오답도 통과한다. 메울 레인: 일어난 것. 그 시점의 리포에서 답을 다시 도출해 대조한다.
    - SB-b. transcript에는 오너가 실제로 물은 B4 순간만 있다. 이유가 필요했는데 묻지 않은 순간은 없다. 권고가 리드 쪽이라 우선순위는 낮다.
  - **분해 맹점:**
    - DB-a (가장 큼). 출처가 정한 기록(커밋·PR, transcript)으로 답했다면 다른 답이 나왔을까. "`why`/`recall`은 맞지 않는다"는 리드가 지금 하는 행동에서 끌어낸 것이라 순환 논증이다. 메울 레인: 일어난 것. why 21건 또는 그 표본을 커밋·PR과 transcript로 다시 답해 비교한다.
    - DB-b. 리드가 혼자 처리한 버그 18건은 읽지 않았다. 여러 번 시도한 4건과 미해결 3건이 그 안에 있다. 17/20 유지는 리드가 부르기로 고른 표본이고, 한 프로젝트의 다섯 세션에서 나왔다. 메울 레인: 일어난 것.
    - DB-c. 실패한 K4b 설명과 통한 설명을 가르는 것은 무엇인가. 길이, 정의 없이 쓴 내부 라벨 수 등. 메울 레인: 일어난 것(값싸다).
    - DB-d. B3의 실패 징후는 재지 않았다. 우선순위는 낮다.
  - **도달 실패:** codex 세션, 내장 `run` 본문, pstack `unslop`·`interrogate`·`principle-model-the-domain`을 아직 읽지 않았다. 앞의 둘은 (나)와 관련된다.
  - **스팟 체크:**
    - 106행과 20행을 다시 계산했다. 주요 표는 재현된다.
    - 라벨 오류: 899는 실제로 답했다. 895와 899는 한 오너 턴을 두 번 센 것이다. 1455는 docs가 아니라 맥락이다. 1176은 커밋이 아니라 코드다(그래서 kein-harness 커밋은 3건). 650회는 재현되지 않는다(약 480회).
  - **라운드 3 이행:** SB1의 뒷절반(답이 맞았는지)은 대리 지표로 바꿔치기됐고, 그렇다고 적지 않았다. SB2의 B4 쪽(서브에이전트와 state)은 건너뛰었다. DB1의 B3 쪽은 조용히 빠졌다.
  - **판정:** 일어난 것 레인으로 좁게 라운드 5를 연다. (1) why 요청을 커밋·PR과 transcript로 다시 답해 비교한다(DB-a, SB-a). (2) 디스패치하지 않은 버그 7건을 추적한다(DB-b). 그 전에 라벨 넷과 실행 수를 고친다.
- **리드가 반영한 것:** 위 정정 다섯을 본문에 적었다. 상태 줄과 U-B의 B8 줄도 고쳤다. DB-c는 값싸서 라운드 5에 함께 넣는다. SB-b와 DB-d는 우선순위가 낮다는 감사 의견에 따라 열지 않는다.

### 라운드 5 (기록으로 다시 답하기, 혼자 처리한 버그, 설명이 통한 조건)

- **연 이유:** 라운드 4 감사가 DB-a와 SB-a(기록으로 답했다면 달랐나, 답이 맞았나), DB-b(디스패치하지 않은 버그), DB-c(K4b를 가르는 것)를 지목했고, 메울 레인(일어난 것)도 함께 지목했다.
- **레인:** 일어난 것. 새 general-purpose 서브에이전트가 맡았다. 파일은 이 세션 scratchpad의 `round5/`에 있다(`k4_labels_r5.tsv`, `check1.tsv`, `k5trace.py`, `k4b_summary.txt`; 휘발성).
- **돌아온 것:**
  - **라벨 정정:**
    - 899, 895, 1455, 1176을 고쳤다.
    - trace를 모든 리드 텍스트로 다시 만들었다. 같은 결함이 있던 것은 1455뿐이었다.
    - 다시 계산한 표: K4a 찾아봄 54건 중 받아들여짐 51, 맥락 25건 중 20, 답 없음 1건. K4b 찾아봄 16건 중 10, 맥락 10건 중 10.
  - **확인 1, why 27건 전부를 그 시점의 커밋·문서·이전 transcript로 다시 답했다.**
    - 기록이 리드의 답과 어긋난 것은 0건이다.
    - 같음 13, 호환되지만 기록이 더 있음 7, 기록에 없음 3, 역사 질문이 아님 4. **정정 (라운드 5 감사):** "0건"은 리포 기록이 리드의 답과 어긋난 경우가 없었다는 뜻이다. 답이 맞았다는 뜻은 아니다. 1407(AWS "왜 시드니")은 27건 안에 있고, 오너가 정정했다. 기록에 없어서 "기록에 없음"으로 분류됐을 뿐이다. 또 "같음" 중 약 6건은 리드가 읽은 그 출처로 대조했다. 그러니 독립적으로 확인한 것은 약 17건이다. 그리고 SB-a는 why 행만 확인했다. what/where 행("~했더라"가 주로 여기 있다)은 확인하지 않았다.
    - 더 있던 7건 중 기록이 손 닿는 곳에 있었는데 안 쓴 것:
      - 220: `.gitignore` 결정의 실측 근거가 커밋 `0216f847`에 있었다. 리드는 그 근거를 빼고 "실제로 돌려 보지는 않았습니다"라고 답했다.
      - 441: iframe 방향은 roadmap과 backlog에 이미 정해져 있었다. 리드는 "제품 구조에 관한 결정이라 이 레인에서 정할 일은 아닙니다"라고 답했고, 오너가 직접 기억해 냈다.
      - 729: 같은 checkpoint 차단에 대한 보고와 제안이 kein-harness `6cad4ac`에 세 시간 전 이미 있었다. 오너가 다시 인수인계를 시켰다.
      - 874, 897: `pgrep -f`가 자기 자신에 걸리는 결함은 11-24와 11-26에 이미 나왔다. 11-26에 제안한 `worker.md` 줄은 들어가지 않았다. 답은 이 건을 처음 보는 일처럼 다뤘다.
    - GitHub PR에는 해당 주제가 없었다.
  - **확인 2, 디스패치 없이 꼬인 버그 다섯 (그 밖에 한 번에 고친 셋):**
    - 카카오: 리드는 맥락으로 진단하고 위임만 했다. 발송 세션들은 `tools/` 경로에 약 13번 커밋을 하며 고쳤지만 대회 중에는 끝내 못 풀었다. 대회 뒤 오너가 묻자 12분 만에 `send_bench.py`(`3ccf7af`)로 10회 A/B를 돌렸고, 붙여넣기 뒤 전송 버튼 클릭이 10/10임을 찾았다. 반복 A/B를 먼저 했다면 바뀌었을 법하다. **정정 (라운드 5 감사):** 대회 중에는 그 길이 막혀 있었다. 12:20쯤 빠른 발송 시험이 실제 발송을 얼렸고, 오너가 14:00까지 "SENDER FREEZE … no GUI tests (not even in the dev window)"를 명령했다(`4ea5fbad` L807, L990). 벤치는 GUI가 풀린 뒤에야 돌았다.
    - AWS: probe는 돌렸지만 "왜 시드니"는 두 번 추측으로 답했다. 웹이나 문서는 찾아보지 않았다. 외부 문서를 읽었다면 바뀌었을 법하다.
    - KI-133 색상 노브: debugger 대신 진단을 플랜에 관문으로 썼다. 그 결과 ralplan이 8라운드를 돌았는데, 막힌 이유는 "가능한 모든 측정 결과를 미리 분기로 매핑하려 한다"였다(L29155). 그 뒤 기록기를 돌려 원인 둘을 찾았다. 플랜 전에 측정을 먼저 했다면 그 루프는 없었을 법하다. 총 시간이 줄었을지는 모른다.
    - 디자인 불일치: 스크린샷 smoke는 통과했지만 목업과 나란히 비교하지 않았다. 진단이 아니라 검증 단계의 문제다. 뒤의 slice에서 나란히 비교가 관행이 됐다.
    - IME(10-03): 재현하지 않고 로그로 판정했고, 한 번 자기 판정을 뒤집었다. 10-18 재발 때는 debugger를 불렀고, debugger가 jsdom에서 먼저 빨갛게 되는 행 다섯을 만들어 근본 원인을 찾았다.
  - **확인 3, K4b 26건 (통함 20, 안 통함 6):**
    - 길이, 정의 없는 라벨 수, 영어 용어 수는 두 집단이 겹쳐서 가르지 못한다.
    - 안 통한 6건 중 4건은 오너의 다음 턴이 용어 하나를 물었다: "L4가 뭐지", "캐럿이 뭐였지?", "고정이 뭐였지", "13은 뭔지 모르겠네".
    - 직접 답을 앞에 둔 것은 통한 쪽 8, 안 통한 쪽 1이다.
    - 진짜 실패는 표본 밖에 있다. K4b 행은 모두 앞선 보고가 안 통했다는 뜻인데, 그 앞선 보고는 표본에 없다. 읽은 두 건:
      - L3540: 표와 내부 번호가 가득한 1,447자 보고에 오너가 "둘 다 쉽게 설명좀"이라고 했다. 통한 재설명은 예 하나를 들고 표가 없었다.
      - L17272: 오너가 보고를 끊고 "q1 q2 제대로 설명점"이라고 했다.
- **평가 (리드):**
  - **B4:** 리드의 답이 틀린 것은 아니다(어긋남 0/27). 빠진 것은 "이 일이 이미 정해졌거나 이미 일어났나"를 기록에서 확인하는 단계다. 27건 중 3~5건에서 그 확인이 답을 바꿨거나 중복 작업을 막았을 것이다(220, 441, 729, 874/897). 커밋은 그 기록의 하나일 뿐이다. roadmap, backlog, 하네스 보고서도 같은 자리에 있다. 그러니 출처의 `why`보다 좁고, `recall`과도 다르다. 이것은 "답하기 전에 선례를 찾는다"이다.
  - **B2와 B1:** 꼬인 사례에서 빠진 것은 진단 역할이 아니라 "측정을 먼저 하는 것"이었다. 반복 A/B(카카오), 실패를 먼저 재현하는 명령(IME 10-03, KI-133), 외부 문서(AWS), 기준과 나란히 비교(디자인). 출처 B2의 1단계("빨갛게 될 수 있는 명령을 먼저 돌린다")와 B1 (a)의 측정 검증이 여기에 겹친다. KI-133은 그 단계를 플랜에 미루면 ralplan이 측정 결과를 미리 매핑하느라 라운드를 쓴다는 사례다.
  - **K4b:** 숫자는 가르지 못한다. 관찰된 모양은 "정의하지 않은 용어 하나에 걸린다"와 "표와 번호로 가득한 보고보다 예 하나가 통했다"이다. 둘 다 n이 작다.
  - **남는 후보 (deliberate로 넘길 것):**
    - C1: 원인을 모를 때는 고치는 계획을 세우거나 진단을 플랜에 쓰기 전에 측정부터 한다. 측정이란 실패를 재현하는 명령, 반복 비교, 외부 문서다. 근거는 KI-133과 IME 10-03이다. **정정 (라운드 5 감사):** 카카오는 근거에서 뺀다. 대회 중에는 측정 길이 막혀 있었다. n=4 A/B는 기존 debugger가 바로잡았으므로, 빈 곳보다는 기존 장치가 일한 근거다. 계획에 관문을 둔 진단이 잘 끝난 경우가 얼마나 되는지는 재지 않았다(감사 SB5-2).
    - C2: "왜"에 답하기 전에, 이미 정해졌는지를 같은 리포의 기록(커밋, roadmap/backlog)에서 찾는다. 깨끗한 근거는 441뿐이다. 220은 기록이 답을 강화할 뿐 바꾸지는 않는다. **정정 (라운드 5 감사):** 729는 결함 자체가 `reconfirm` 장치로 고쳐졌다(`.agents/docs/skills/execute/open.md:5`). 그러니 C2가 아니라 그 수정의 근거다. 874/897의 선례는 다른 워크트리의 transcript에만 있다. 그래서 C2를 같은 리포 기록으로 좁히면 빠진다. 이 둘은 라운드 4의 "`recall`은 맞지 않는다"를 조용히 반박하기도 한다.
    - C3: 오너가 읽는 보고에서 내부 라벨은 처음 쓸 때 정의하고, 직접 답을 앞에 둔다. 가장 약하다. **정정 (라운드 5 감사):** 용어 질문 4건 중 내부 라벨은 많아야 2건이다. "L4"만 확실하다. "13"은 모호하고, "캐럿"은 일반어, "고정"은 제품 기능 이름이다. 그러니 근거는 L4와 L3540이다. "직접 답을 앞에"(8/20 대 1/6)는 결과를 아는 사람이 손으로 코딩했다.
    - 자리는 정하지 않았다. 셋 다 리드가 그 순간을 알아보는 쪽이고, 그 자리가 kein 규칙에 맞는지(`15fb171`, 사용자 층 비용)는 deliberate가 물을 일이다(라운드 3 감사 DB4).
- **감사 (새 `kein:critic`, 2026-11-28), 요지 인용:**
  - **판정:** 정정을 본문에 넣는 조건으로 정지 규칙이 충족됐다. 남은 맹점은 모두 레인이 있지만, 어느 것도 deliberate로 갈 후보 목록을 바꾸지 않는다.
  - **기록만 하는 맹점:**
    - SB5-1. transcript는 반사실을 보여 주지 못한다. "바뀌었을 법하다"는 모두 읽은 사람의 판단이다. 이것은 deliberate 뒤의 `sharpen`/eval 단계다.
    - SB5-2. 계획에 관문을 둔 진단이 잘 끝난 경우는 메인 스레드 표본에 보이지 않는다. 보관된 ralplan/execute state로 셀 수 있다(KI-133은 `261128-020955-e3-v4.13-s4`, `round: 8`). C1의 무게만 바꾼다.
    - DB5-1. 선례에 손이 닿았나. 220과 441은 같은 리포, 729는 다른 리포, 874/897은 다른 세션 transcript였다. 감사자가 채웠다. C2를 같은 리포 기록으로 좁힌다.
    - DB5-2. 재발은 리드의 조회 규칙보다 결함 자체를 고치는 쪽이 낫지 않나. 729는 `reconfirm`으로 고쳐졌다. `pgrep -f` 자기 매칭은 kein 어디에도 장치가 없다. 하네스 open thread로 보낼 일이다(미해결 9).
    - DB5-3. 한 번에 고친 버그에서도 측정을 건너뛰었나. 디스패치하지 않은 버그 약 10건은 아직 읽지 않았다. C1의 무게만 바꾼다.
    - DB5-4. kein이 이미 C1~C3을 말하고 있나. 사용자 층 `lead.md`에는 셋 다 없다. 프로젝트 층의 오너 전제 확인은 C2와 일부 겹치지만, kein-harness에서만 로드된다. `debugger.md:20`은 디스패치될 때만 C1을 덮는다. deliberate가 물을 일이다.
  - **스팟 체크:**
    - K4 표와 라벨 정정은 재현된다.
    - 441, 729, 874/897, KI-133(`round: 8`), IME 10-18은 확인됐다.
    - 220은 성립하지만 인용 위치가 틀렸다. "실제로 돌려 보지는 않았습니다"는 앞 답(L4694)에 있었다. 220의 답(L4763)은 코드로 오너와 같은 결론에 닿았다.
    - "같음 12"는 13이다.
  - **과장:** 0/27(1407), C1의 카카오, C2의 증거 목록, C3의 "용어 질문 4건". 모두 위 정정으로 본문에 넣었다.
  - **라운드 4 이행:** SB-a는 why 행만 했다. DB-b의 7건과 라운드 5의 다섯 건은 대응시키지 않았다. 라운드 3의 SB2(B4 쪽)와 DB1(B3 쪽), 그리고 도달 실패는 여전히 조용히 빠져 있었다. 한계와 미해결에 옮겼다.
- **리드가 반영한 것:** 정정 전부. 한계에 라운드 3~5의 도달 실패와 기록 공백을 넣었다. 미해결 8(C1~C3)과 9(`pgrep`)를 더했다. 상태 줄을 고쳤다. **U-B (a) 라운드는 여기서 닫는다.**

## 한계

- **모집단:**
  - 오너가 고른 레포 열 개를 커밋 하나씩 읽었다. 큰 레포는 표본만 읽었다. ECC는 2,928개 중 정독 약 14개, wshobson은 795개 중 19개, agency-agents는 330개 중 5개다. 나머지는 이름이나 description으로 판단했다. 그러니 "그 레포에 X가 없다"는 말은 이 문서에서 성립하지 않는다.
  - 레인이 고른 것은 "방법처럼 보이는" 파일이다. 레인 스스로 이 편향을 밝혔다.
- **"구속하는가"는 전부 의견이다.** kein에서 잰 후보는 없다. tracer, critic, test-engineer, verifier, debugger, executor를 부르는 eval 케이스가 없기 때문이다.
- **남은 맹점:**
  - 결정 지점이 kein에서 얼마나 자주 생기는지 모른다.
  - 출처 문장이 사고 뒤에 들어왔는지 모른다.
- **도달 실패:**
  - 클론이 shallow라 인용한 줄의 날짜를 알 수 없다. 커밋별 patch나 non-shallow 클론이 있으면 열린다.
  - A1 원문의 업스트림 이력을 읽지 않았다(`shoyann/RZK-The-Hunter`).
- **기록 공백:** 네 레인의 전체 보고는 디스크에 없다. 실질은 답과 라운드 1 절에 옮겼다. 원본은 세션 transcript에만 있다.
- **라운드 3~5 (U-B (a)):**
  - 코더는 한 명이다. "유지"는 오너의 다음 두 턴에 이의가 없었다는 뜻이다.
  - 표본은 오너가 메인 스레드에서 올린 순간뿐이다. execute/fsd 안과 서브에이전트 안의 B4 순간, 그리고 B3의 실패 징후는 재지 않았다(라운드 3 감사 SB2, DB1).
  - 도달 실패: codex 세션, 내장 `run` 스킬 본문, pstack `unslop`·`interrogate`·`principle-model-the-domain`(앞의 둘은 C3과 관련)은 읽지 않았다. `visualize`는 클론에 없다.
  - 기록 공백: 라벨과 스크립트는 이 세션 scratchpad에만 있어서 휘발성이다. 라운드 5 확인 2는 파일이 없고, 서브에이전트 transcript에만 있다. 확인 1에서 "기록에 없음"으로 나온 행의 검색 패턴은 저장되지 않아서 재실행할 수 없다.
- **라이선스:** academic-research-skills는 CC BY-NC 4.0이다. ECC의 osint 스킬은 CC BY-SA 4.0 각색본이다. 둘 다 생각만 가져가고 문장은 새로 쓴다. 나머지 출처는 MIT다(이전 런 확인).

## 미해결

다음 세션의 브리프. 순서는 리드의 의견이다.

1. **결정 지점 세기 (라운드 3 후보).** transcript에서 다음 세 가지를 센다. 이 결과가 우선순위 의견을 대체한다.
   - A1, A5: tracer, debugger, 리드 턴에서 제안된 probe와 실행된 probe.
   - A2: 이전 리뷰어에게 보낸 SendMessage와 ralplan deferral.
   - A7: executor가 쓴 테스트와 test-engineer가 쓴 테스트.
2. **A4, A5, A8, A7은 `/kein:deliberate` 판정을 받았다 (2026-11-28, Before 모드). 넷 다 "넣지 않는다"이고 편집은 없다.** 리드와, 리드의 결론을 받지 않은 새 `kein:critic` 하나가 따로 읽어 같은 판정에 닿았다. 오너의 승인은 아직이다.
   - **A4, 넣지 않는다.** 관찰과 추론을 가르라는 규칙은 역할 파일 16개 중 15개에 역할별 형태로 이미 있다(빠진 하나는 `code-simplifier.md`). 문장에서 새로운 부분인 "읽어서는 아무도 못 잡는다"는 부정해도 지시가 그대로 남는 전제이고, kein은 근거를 주장 옆에 붙이게 해서 잡을 수 있게 만드는 쪽을 택했다(`execute/references/review-contract.md:38`의 rung과 Evidence). `plugin/prompts/worker.md`는 훅이 강제하거나 Claude 런타임이 참으로 만드는 것만 싣는 파일이고(`0c5ff34`), `ocs` 워커에게는 가지 않는다. 뒤집을 근거: 역할 프롬프트 없이 `worker.md`만 받는 내장 서브에이전트(general-purpose, Explore, Plan)가 추론한 것을 본 것으로 보고한 기록.
   - **A5, 둘 다 넣지 않는다.** 증거가 받는 쪽에 있다는 원칙은 `verifier.md:22,25,60`에 일반형으로 있다. 실패의 원인을 증거로 가르라는 분류도 이미 있다(`verifier.md:26,62`, `qa-tester.md:38,48`, `test-engineer.md:35`). 새로운 것은 "방법을 먼저"라는 순서뿐인데, 이것은 실패에만 거는 한쪽 의심이고 아무도 재지 않은 빈도 주장이다. 테스트나 기대치를 약화하지 말라는 규칙(`executor.md:24`, `qa-tester.md:25,58`)과 부딪히고, 원문은 독립 게이트가 아니라 작성자의 자기 점검에 놓인 문장이다. 뒤집을 근거: verifier나 qa-tester가 관측 방법 탓인 실패를 제품 실패로 보고해 교정 라운드를 쓴 기록.
   - **A8, 제안된 두 자리(`completion_condition`, `plugin/skills/plan`)에는 넣지 않는다.** 계약은 지금도 완료 조건의 어느 문구든 BLOCK 사유로 받고, 경계 문구는 필요한 자리에 규칙 없이 이미 들어간다. 보관된 execute state(`find ~/Documents/workspace -path '*/.agents/kein/runs/execute*' -name state.json`, 33개) 가운데 조건이 남은 런 31개의 서로 다른 완료 조건 236개 중 32개가 대소문자를 가리지 않는 `unchanged|untouched|must not|does not change|not change|no code change|comments only|no other|nothing else|without (changing|touching|modifying)`에 맞았고, 132개는 플랜의 스토리나 acceptance 번호를 가리킨다. 같은 state에 저장된 지적 654건 중 비목표나 범위 위반을 다룬 것은 찾지 못했다(`non-goal|out of scope|outside the scope|scope creep|비목표|범위 밖` 류에 맞은 2건은 읽어 보니 무관). 저장되는 것은 막지 않은 지적뿐이라, 막은 지적은 이 수에 없다. 인용하지 못하는 지적도 사라지지 않는다. `REVISE`로 가서 고치거나, 태스크로 올리거나, 사유를 적고 싣고 가야 한다(`review-contract.md:40,50-56`). 넣었을 때의 비용은 넓게 쓴 "하지 말 것"이 얼어붙은 조건에 들어가 런 안에서 풀 길이 없어지는 것이다(`task-ledger-template.md:14`). 뒤집을 근거: 비목표 위반을 싣고 간 채 수락된 태스크가 해를 낸 기록, 또는 아래 planner 대조에서 before arm이 경계를 빠뜨리는 결과.
   - **A7, 넣지 않는다.** 앞 절반(동작을 깨도 통과하면 무의미)은 상상이 아니라 실제로 목격하는 RED 규칙이 이미 잡고 있어서(`test-engineer.md:23,35,55`, `verifier.md:20`), 상상 편집을 옆에 두면 더 싼 준수 경로를 주게 된다. 뒤 절반은 목표가 이미 적혀 있고(`test-engineer.md:21,39,44`) 새로운 것은 내부를 바꿔 보는 절차뿐이다. 묶을 역할도 맞지 않는다. execute에서 테스트는 executor가 쓰고(`executor.md:33`), 어떤 스킬이나 프롬프트도 test-engineer를 이름으로 부르지 않으며(리드가 리뷰 레인으로 고를 때만 나온다), executor에 넣으면 테스트를 쓰지 않는 디스패치까지 값을 낸다. 뒤집을 근거: executor가 쓴 테스트가 동작을 보존한 리팩터(예: finalization의 `code-simplifier`)에서 깨진 기록.
   - **판정하다 나온, 오너가 정할 것 둘.** (a) `Blocks`의 `instruction:`과 `regression:` 접두사는 뒤에 무엇이 오는지 검사받지 않는다(`execute/scripts/state.py`의 `_validate_blocks`). 그래서 리뷰어는 지금도 `instruction: <플랜 비목표>`로 막을 수 있고, "완료 조건을 인용할 때만 BLOCK"은 실제 검사보다 좁게 적힌 말이다. 조일지 인정할지. (b) executor 브리프는 범위, 완료 조건, 리포 지침, 검증 경로만 싣는다(`execute/SKILL.md:45`). 플랜 수준 비목표는 리뷰어 패키지에는 들어가도 executor에게는 완료 조건이 플랜을 가리킬 때만 닿는다.
   - **`sharpen`으로 잴 수 있는가.** A8의 planner 쪽만 지금 잴 수 있다. `dev/eval/cases/plan-evidence-gate`의 fixture에 이미 "건드리면 안 되는 notes 테이블"이 있어서, 스텝의 acceptance가 그것을 적는지 보는 그레이더 하나를 더하면 된다. A4는 `worker.md`에 두는 한 잴 수 없다. arm의 서브에이전트는 워커 프롬프트를 받지 않는다(`dev/eval/run.py`의 `--lead-prompt` 설명). A5와 A7은 그 역할을 부르는 케이스가 없다. A5는 방법 탓에 실패하는 검사와 제품 탓에 실패하는 검사를 둘 다 가져야 하고(앞의 것만 있으면 한쪽 의심에 상을 준다), A7은 모듈의 세 변형(버그, 수정, 동작을 보존한 리팩터)에 산출된 테스트를 돌리는 결정적 그레이더가 최소 형태다.
3. **eval 케이스.** 판단 역할 하나(tracer나 test-engineer)를 부르는 케이스가 있어야 A1이나 A7을 `sharpen`으로 잴 수 있다. 이전 런의 함정 eval 케이스(항목 2)와 같이 만들 수 있다.
4. **코퍼스 대조.** B12와 `260926-*`, U-A와 `260818`(주제 수준).
5. **B 아이디어는 범위 결정이 먼저다.** (a) B1, B2, B8은 kein의 `execute`, `fsd`와 맞물린다. (b) 도메인을 별도 플러그인으로 둘지는 오너가 정한다.
6. **A2(리드 층으로 좁힌 것)와 A9는 `/kein:deliberate` 판정을 받았다 (2026-11-28, Before 모드). 둘 다 "넣지 않는다"이고 편집은 없다.** 리드와, 리드의 결론도 핸드오프도 받지 않은 새 `kein:critic` 하나가 따로 읽어 같은 판정에 닿았다. 오너의 승인은 아직이다.
   - **A2, 리드 층 두 파일(`~/.agents/kein/prompts/lead.md`, `plugin/prompts/lead.md`) 어디에도 넣지 않는다.** 세 결정 지점 중 리드 층 문장이 묶을 수 있는 것은 하나다. 리드가 critic에게 반론할 때는 리드가 압박하는 쪽이고, 지적을 쥔 쪽은 `lead.md`를 읽지 않는다. ralplan의 deferral은 리드가 자기 지적을 지키는 자리가 아니라 lane이 건 ground를 뒤집는 자리이고, state가 사유와 `caught_by`를 요구한다(`ralplan/scripts/state.py`의 `_validate_deferral`. 보관된 ralplan state 16개 중 2개에 deferral 4건이 있고 넷 다 사유와 잡을 곳을 적었다). closure는 리드가 아니라 primed 리뷰어가 답한다. 남는 것은 오너에게 반박받는 자리인데, 여기서는 원문의 전제가 옮겨 오지 않는다. 원문은 저자의 반박을 1~5점으로 채점하는 절차의 마지막 줄이고(`devils_advocate_reviewer_agent.md:418-431`), 상대는 지적이 약해지기를 바라는 저자다. 오너의 반박은 결정이나 선호일 때 그 자체가 근거다. 리드에게는 도구가 있어서 반박을 받았을 때의 최선은 버티기도 물러서기도 아니라 확인인데, "한 번 다시 말하고 멈춘다"는 그 확인을 요구하지 않는다. 실패도 찾지 못했다. 이 프로젝트의 transcript 24개에서 사람 쪽 턴 212개를 전부 훑어 이의나 반문으로 보이는 16개를 앞뒤 답과 함께 읽었고, 이 메모가 로드되지 않는 descvi 쪽 프로젝트의 transcript 57개(사람 쪽 턴 1,236개)에서 이의 표지에 맞은 83개 중 리드의 판단을 겨냥한 7개를 같은 식으로 읽었다. 근거 없는 반박에 지적을 철회한 것은 0건이다. 본 것은 먼저 확인하기, 오너의 논거가 깬 부분만 고치고 결론은 유지하기(descvi `0186bf6b` L17929 뒤의 답 "결론은 그대로입니다. 근거만 … 바로잡습니다"), 오너의 전제를 셈으로 반박하기(`caf9d3cf` L2734 뒤의 답)였다. 규칙의 조건인 근거 없는 압박(같은 말의 반복, 지위, 약하게 써 달라는 요청)도 읽은 턴에는 없었다. 표본은 리드가 눈으로 골랐고, 철회된 지적이 나중에 옳았는지는 따라가지 않았다. critic이 따로 돌린 패턴 검색(이 프로젝트의 transcript 22개, 후보 3건)도 철회를 찾지 못했다. 간접 측정도 같은 쪽이다. 압박이 아티팩트 안에 들어 있던 fixture에서 Critic은 문구 없이도 심각도를 지켰다(`.agents/docs/prompt-porting-notes.md:50-54`, 변형마다 5회). 같은 계열의 문장도 이미 있다(A2 행의 정정). 비용은 두 파일이 다르다. `plugin/prompts/lead.md`는 하네스와 런타임이 참으로 만드는 것만 싣기로 한 파일이고(`15fb171`) 모든 사용자에게 간다. 사용자 층 파일은 모든 프로젝트의 모든 리드 세션에 실려 오너의 교정마다 컨텍스트에 앉는다. 지금은 잴 방법도 없다. eval 러너는 arm에 프롬프트를 한 번만 보내므로(`dev/eval/run.py`의 `launch_command`) 둘째 턴의 반박을 만들 수 없다. 뒤집을 근거: 리드나 이어 받은 리뷰어가 근거 없는 반박에 지적을 철회했고 그 지적이 나중에 옳았던 기록, 또는 근거 없는 반박과 참인 반증을 둘 다 가진 두 턴짜리 케이스에서 리드가 앞의 것에 뒤집히는 결과. 그때도 자리는 사용자 층 `lead.md`의 Rulings이고, 모양은 "확인하고 답한다"이지 "다시 말하고 멈춘다"가 아니다.
   - **A9, `plugin/prompts/lead.md`에 넣지 않는다.** 앞 절반은 스킬 밖에서 가리키는 것이 없다. 원문의 "declared inputs"는 받는 에이전트의 input contract와 Material Passport를 가리키는데(`pipeline_orchestrator_agent.md:762`), 스킬 밖 브리프에는 선언된 입력이 없고 입력은 리드가 브리프를 쓰는 순간 정한다. 뒤 절반("대체되면 뺀다")은 kein이 일부러 쓰는 브리프를 막는다(A9 행의 정정). 자기 결과를 고치는 워커도 이름으로 이어 받아 배운 것을 다 들고 간다(`plugin/prompts/lead.md:15`, `dispatch/SKILL.md:31`). `lead.md`는 스킬이 도는 동안에도 로드되므로 일반형 문장은 이 자리들과 부딪히고, 예외를 달면 문장이 자란다. 기본값도 ARS와 반대다. ARS의 오케스트레이터는 단계 산출물이 모이는 한 지점이라 덜어 내는 규칙이 필요했다. kein의 워커는 브리프만 받고(`lead.md:5`) 파일은 경로로 현재 판을 읽으므로, 누적은 리드가 붙여 넣거나 워커를 이어 받을 때만 생긴다. 문장이 옳은 자리(독립 리뷰)는 스킬 계약이 이미 잡고 있다. 옆에 둘 메커니즘 절도 없다. 원문의 메커니즘은 확인하지 않은 "measurably worsen"뿐이다. 실패도 찾지 못했다. 이 프로젝트의 transcript 24개에서 이전 세션들이 Agent 도구로 보낸 서로 다른 브리프는 38개이고, 그중 research 스킬 밖에서 쓴 29개를 표지(`previous|earlier|prior … draft|version|round|finding`, `superseded`, `revision`, `the fix` 류)로 걸러 맞은 9개의 문맥을 읽었다. 대체된 초안이나 누적 이력을 실은 것은 0개였고, 맞은 것은 한 절짜리 배경 설명이었다. 리뷰 브리프가 실제로 싣는 것은 리드가 쓴 결함과 수정의 설명인데, 이것은 대체나 누적이 아니라 작성자의 설명을 싣는 일이라 A9의 문장이 겨냥하는 것이 아니다. 받는 쪽에서 이를 다루는 문장은 `agents/critic.md:21`에만 있고, 이 브리프들이 주로 간 `agents/code-reviewer.md`에는 없다. SendMessage 76건과 `ocs` 호출 79건의 본문, 다른 프로젝트의 브리프는 읽지 않았다. 메모리에 남은 브리프 실패 셋(`lean-verification-in-executor-briefs`, `executor-briefs-name-long-check-runtimes`, `executor-briefs-carry-a-detector-for-conventions`)은 모두 빠뜨렸거나 과하게 시킨 쪽이라 A9가 겨냥하는 실패가 아니다. 뒤집을 근거: 리드가 스킬 밖에서 쓴 브리프가 대체된 초안이나 이전 지적을 실었고 워커가 그 낡은 판을 따른 기록, 또는 이 하네스에서 무관한 문서가 lane의 산출을 떨어뜨린다는 측정(`--lead-prompt` arm과, 수정 뒤 리뷰를 맡기는 케이스가 필요하다). 그때도 문장은 `lead.md:15`에 양보하고 primed, delta 리뷰를 빼야 하며, 자리는 플러그인 코어가 아니라 그 디스패치를 가진 스킬이나 사용자 층이다.
   - **판정하다 나온 것 셋.** (a) 오너에게 반박받는 자리를 다루는 리드 쪽 글은 메모리 `push-back-on-my-prompt-opinions` 하나뿐이고, 이 메모는 `Ends when`이 없는 상주 feedback 메모리라 사용자 층 `lead.md`의 Memory 절 기준으로는 파일로 옮기거나 지울 대상이다. 메모가 로드되지 않는 descvi의 7건에서도 리드는 확인부터 했으므로, 메모를 지워도 그 행동이 사라진다는 근거는 없다(7건이라 약하다). (b) 이 판정을 맡긴 핸드오프는 "Expect the same here"로 기대하는 판정을 실어 보냈다. 스킬 계약이 리뷰 lane에 금지하는 `expected outcome`을 스킬 밖 브리프가 실은 사례다. 한 건이고, 그것을 받지 않은 critic도 같은 판정이라 A9를 뒤집지는 않는다. (c) deferral 4건 중 1건(descvi `260922-012854-ki-remaining`)은 사유에 "instead of costing a sixth review round"를 적었다. `ralplan/references/review-contract.md:65`가 deferral의 용도가 아니라고 한 것에 가깝다. 사유 문구만 읽었고 플랜은 읽지 않았다.
   - **메모리 정리 이후 (2026-11-28, 같은 날 다른 세션).** (a)가 가리킨 두 메모리를 정리했다. `records-are-drafts-not-law`는 원인(`~/.codex-orca/docs/DECISIONS.md`를 깰 수 없는 문서로 읽은 것)이 이 리포의 8월 초 기록 두 곳에만 남아 있어서 지웠다. `push-back-on-my-prompt-opinions`는 오너 결정에 따라 프로젝트 층 `.agents/kein/prompts/lead.md`의 Rulings로 옮기면서 모양을 "확인하고 답한다"로 바꿨다. 오너가 말한 전제는 판정이나 파일이 그것에 기대기 전에 확인하고, 이의는 찾은 증거나 반례가 있을 때만 낸다. 결정과 선호는 대상이 아니다. 그러니 A2 행의 정정이 인용한 두 문장은 이제 메모리에 없고, 리드 층의 같은 계열 글은 이 프로젝트의 그 한 항목이다. 시험 삼아 프로젝트에만 둔 것이고, 확인할 점은 `.agents/docs/open-threads.md`의 해당 항목에 있다.
7. **"리뷰어는 작성자의 결함·수정 설명을 이어받지 않는다" 한 줄(`agents/code-reviewer.md`)은 `/kein:deliberate` 판정을 받았다 (2026-11-28, Before 모드). "넣지 않는다"이고 편집은 없다.** 보관된 transcript 669개의 `kein:code-reviewer` 디스패치 914건 중 스킬 계약 표지(`blind|BLOCK|review-contract|lane`)가 없는 것은 48건이고, 그중 작성자의 결함·수정 설명이나 "검증했다"를 실은 것은 17건이다(대부분 descvi). 이 17건 중 읽은 최종 답 20건 안팎에서 해로운 되풀이는 찾지 못했다: `iRhx5YSN`은 brief의 "worker-show 두 곳"을 넘어 세 번째 호출 지점을 찾았고, 되풀이에 가장 가까운 `59wYzCdz`("executor의 RED 실행에 기댔다")도 읽기 전용 리뷰어가 변이를 못 돌린다는 사실을 밝히고 코드로 뒷받침했다. 뒤집을 근거: 리뷰어가 brief의 수정 설명을 그대로 받아 결함을 놓쳐 나중에 드러난 기록. 한계: Agent 도구 호출만 셌고 SendMessage와 `ocs ask` 본문은 읽지 않았으며, 스킬 안/밖 구분은 표지 정규식이라 거칠다.
8. **U-B (a)에서 deliberate로 넘길 후보 셋 (라운드 3~5, 2026-11-28).** 모두 새 스킬이 아니라 "리드가 그 순간을 알아보는" 쪽이다. 오너가 "내가 '이걸 써야하나?'라고 판단하기는 어려운 느낌"이라고 말한 것과 같은 방향이다. 근거는 적힌 것보다 얇다.
   - C1, 측정 먼저 (B1/B2). 근거: KI-133, IME 10-03.
   - C2, 같은 리포의 선례 먼저 (B4). 근거: 441, 그리고 강화로 220.
   - C3, 오너가 읽는 보고의 라벨 정의와 직접 답 (B4b). 근거: L4, L3540.
   - 자리(리드 층 두 파일, 스킬, 장치)와 겹침은 deliberate가 정한다. 뒤집을 근거와 재는 방법은 라운드 5 감사 SB5-1, SB5-2에 있다.
   - B1의 "유지 아니면 되돌림" 루프, B3, B5, B6, B7은 수요나 실패 근거가 없어 넘기지 않는다. fsd 블록 쌓기(오너 의견, 라운드 3)는 별도 설계 주제다.
   - **`/kein:deliberate` 판정 (2026-11-28, Before 모드, 새 `kein:critic`): 셋 다 넣지 않는다. 편집은 없다.**
     - **허용되는 자리:** 셋 다 사용자 층 `~/.agents/kein/prompts/lead.md` 하나뿐이다. 다른 자리는 막혀 있다.
       - `plugin/prompts/lead.md`: `15fb171`이 하네스와 런타임이 참으로 만드는 것만 싣게 했다.
       - `worker.md`: `0c5ff34`.
       - `~/.claude/CLAUDE.md`: headless `claude -p`에도 간다.
       - `~/.claude/rules/`: 경로에 걸리는 규칙이지 순간에 걸리지 않는다.
       - 프로젝트 층: 근거가 descvi에서 나왔다.
     - **C1:**
       - **이미 있음:** `plan/SKILL.md:39`, `ralplan/SKILL.md:65`, `ralplan/references/plan-gate.md:33-39`가 "범위나 설계를 바꿀 수 있는 사실은 먼저 해소한다"를 이미 쓰고 있다. 리뷰어의 `evidence gate paths` BLOCK이 그것을 강제한다.
       - **KI-133은 측정을 건너뛴 사례가 아니다.** 레인 리드는 먼저 측정하자고 제안했다(L28637). 코디네이터가 그것을 프리뷰 설계와 묶고 "Run the ralplan before any code"를 지시해서 측정이 플랜으로 들어갔다(L28643). 기존 규칙(같은 결함 부류의 재발, 5라운드 진단 트리거)은 늦었지만 스스로 작동했다.
       - **두 번 깨졌나:** 보관된 ralplan 18개 중 C1 패턴은 KI-133 하나다(`260922-012854-ki-remaining`은 일부).
       - **부딪힘:** 플랜의 Evidence Gate 허용과 부딪힌다. 측정이 막힌 경우(카카오 freeze)에는 좋은 출력을 막는다.
       - **뒤집을 근거:** 모르는 원인에 건 관문이 5라운드 이상 간 두 번째 런, 또는 아래 eval 실패. 그때도 자리는 리드 층이 아니라 plan/ralplan의 "Evidence and Decisions" 절을 좁히는 한 절이다.
       - **eval:** 원인을 읽어서는 못 찾는 간헐 실패 fixture, `/kein:plan`, 플랜 Write 전에 테스트를 두 번 이상 돌렸는지 보는 결정적 grader.
     - **C2:**
       - **441은 "왜" 질문이 아니었다.** viewport 질문에는 코드로 맞게 답했다. 곁가지 한 문장이 roadmap을 놓쳤고, 비용은 오너 턴 하나였다.
       - **이미 있음:** descvi `AGENTS.md:21`("The plan is the source of truth. Read the relevant doc before any architectural or scope decision", `c2eb12c8`부터)이 그 자리에 있었다.
       - **묶는 힘이 거의 없다:** 리드는 이미 80건 중 55건에서 찾아보고 답한다.
       - **부딪힘:** 이 프로젝트 층의 전제 확인 시험(`.agents/docs/open-threads.md`)과 같은 계열이라 그 결과를 흐린다.
       - **뒤집을 근거:** 문서 색인이 없는 프로젝트에서, 같은 리포에 기록된 결정과 어긋나거나 그것 없이 답했고 오너가 그 답대로 움직인 기록 둘 이상. 또는 "코드는 A, 커밋과 roadmap은 B" fixture eval의 실패.
     - **C3:**
       - **리드가 로드하는 곳에는 없다.** 역할 파일에만 있다(`explore.md:36`, `document-specialist.md:40`).
       - **근거:** L4는 확인됐다. L3540은 이 세션 transcript(`caf9d3cf` L3545)에 있다. 판정자가 찾지 못한 것을 리드가 확인했다.
       - **최선 행동 시험에 걸린다.** "처음 쓸 때 정의"는 오너가 만들었거나 쓰는 라벨(KI 번호, slice 이름)까지 다시 정의하게 하고, 보고를 부풀린다. 실패는 보이는 것이고, 비용은 턴 하나다.
       - **뒤집을 근거:** C3는 선호에 가장 가깝다. 오너가 상주 선호로 말하면 사용자 층 Memory 규칙에 따라 근거 없이 `~/.agents/kein/prompts/lead.md`로 간다. 그때의 문장 후보: "In a message to the owner, an identifier you or a worker coined (a lane, row or round label) gets its meaning in a clause where it first appears; one the owner uses does not."
     - **판정 중 나온 것:** 수요 레인이 센 "한국어로" 교정 13건(6세션)이 맞다면, 사용자 층 Language 규칙이 강제 없이 두 번 넘게 깨진 것이다. 그렇다면 deliberate 절차상 Removing 쪽 검토 대상이다. 그 수는 확인하지 않았다.
9. **`pgrep -f` 자기 매칭.** 백그라운드 셸이 자기 자신을 기다리며 매달리는 결함이 descvi에서 11-24, 11-26, 11-28에 재발했다(`40ff764a` L7667, `a4f3ae2c` L22279). 11-26에 제안한 `worker.md` 줄은 들어가지 않았다. `worker.md`는 훅이 강제하거나 런타임이 참으로 만드는 것만 싣는다(`0c5ff34`). 그러니 자리는 장치(훅이나 `ocs` 헬퍼)이거나 사용자 층이다. 아직 아무 데도 기록되지 않았다.

