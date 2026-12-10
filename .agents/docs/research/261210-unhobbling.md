# "Unhobbling agent harnesses"와 두 자료를 kein 하네스에 대조

Date: 2026-12-10

기준: 하네스는 dev의 `8d9ad30`, Claude Code 2.1.341. 파일은 고치지 않았고, 아래 판정은 각각 결정이나 확인을 기다린다.

## 자료

- Lance Martin, "Unhobbling agent harnesses", 2026-12-08, `https://claude.dev/blog/unhobbling-agent-harnesses/`.
- lauren(@poteto)의 X 글, 2026-12-03, `https://x.com/poteto/status/2128595523787431957`. X는 직접 받히지 않아 `https://api.fxtwitter.com/poteto/status/2128595523787431957`로 본문을 받았다.
- Claude Code 내장 `claude-api` 스킬의 `shared/prompt-audit.md`(2.1.341 번들). `/claude-api prompt-audit`가 실행하는 감사 절차다. 디스크에는 스킬을 불렀을 때만 `/private/tmp/claude-501/bundled-skills/<version>/<hash>/claude-api/`에 풀린다.

## 세 자료의 요지

**Unhobbling.** 구조는 모델의 한계를 메우려고 들어오는데, 모델이 나아지면 같은 구조가 비용만 늘린다. 반패턴으로 꼽는 것은 다음과 같다.

- 검증 의식("double-check your work")과 중간 리뷰 단계.
- 추론 스캐폴드. Opus 5.5에서는 추론을 써 내라고 시키면 요청이 거절될 수 있다.
- 고정된 절차, 좁은 도구, 고정 서브에이전트 역할, 의무 위임.
- 실제와 다른 자원 신호(너무 작은 토큰 예산, 시계 없음)와 부스터(IMPORTANT/MUST/CRITICAL).

대안은 다음과 같다.

> Run checks on finished work against clear completion criteria. Send specific verification failures back to Claude, and limit retries.
> (끝난 작업을 명확한 완료 기준으로 점검하라. 구체적인 검증 실패를 Claude에게 돌려보내고, 재시도는 제한하라.)

> Tell Claude when sub-agent delegation is worthwhile. Avoid mandatory delegation. ... Avoid fixed sub-agent roles (e.g., roles that mirror your org chart).
> (서브에이전트 위임이 언제 값어치가 있는지 알려 주라. 의무 위임은 피하라. ... 조직도를 닮은 고정 역할은 피하라.)

수치는 저자들의 장난감 벤치마크에서 나왔고, 글 스스로 "illustrative"(예시용)라고 밝힌다. 도구 호출마다 리뷰어를 붙이면 티켓당 비용이 +89%였고 정확도는 그대로였다. 사실 조회를 전문가에게 의무 위임하면 +55%였다. Claude Code는 Opus 5와 Fable 5용으로 시스템 프롬프트의 80% 이상을 걷어냈고, 코딩 eval 손실은 측정되지 않았다고 한다.

**poteto.** 에이전트가 읽는 비정형 텍스트 전부를 다음 셋으로 분류하라고 한다.

- 코드를 되풀이하는 것: 지운다.
- 기계로 강제할 수 있는 것: 린트·테스트·타입으로 옮기고 산문은 지운다.
- 줄일 수 없는 판단: 남긴다.

남은 텍스트는 미리 등록한 제거 기준으로 블라인드 ablation(빼 보기 실험)을 거쳐 남길지 정한다. 이때 실제로 열린 파일과 컨텍스트에 앉아만 있던 파일을 transcript로 구분하고, 한 번도 열리지 않은 문서를 보고하라고 한다. 반복되는 실패는 새 산문이 아니라 테스트나 린트로 만든다.

**prompt-audit.md.** 목표는 짧게 만드는 것이 아니다.

> "Every token earns its place" is the frame; "make it short" is not.
> ("모든 토큰이 제값을 해야 한다"가 틀이고, "짧게"가 틀이 아니다.)

네 그룹의 grep 신호, keep list, 보고서와 제안 diff 형식을 정한다. 이 문서에 바로 걸리는 규칙은 두 가지다.

- 사람이 일부러 둔 리뷰 게이트, 안전 점검, 권한 분리로 나뉜 역할은 지우지 않고 `flag`한다.
- "Redundant specialist sub-agents"(중복 전문가 서브에이전트) 행. 같은 맥락이 필요한데 다른 일을 하는 전문가들은 "한 에이전트 + 스킬"을 검토하라고 한다. 권한 분리, 병렬 작업, 별도 grader(채점자)로 나눈 것은 이 패턴이 아니다.

## 이미 맞춰져 있는 것

- `agents/*.md`, `plugin/skills/*/SKILL.md`, `plugin/prompts/*.md`에 prompt-audit의 Group 1 신호를 돌렸다. 대문자 부스터, `double-check`/`re-verify`, step-by-step·`<scratchpad>`, `STEP [0-9]`, "be extra careful"류가 모두 0건이다.
- `plugin/prompts/standing-prompt.md`의 규칙은 prompt-audit와 같은 틀이다. 실제로 행동을 묶는 줄만 쓰고, 규칙 옆에는 그 규칙이 성립하는 이유(메커니즘)를 두고, 나열보다 원칙을 쓴다.
- effort는 역할 frontmatter와 `plugin/libexec/lib/tiers.sh`에 있다(12/01). 글의 "Control how hard Claude works with effort"(얼마나 애쓸지는 effort로 조절하라)와 같다.
- tracer 순위 규칙은 미리 고정한 기준으로 측정했고, 기준을 넘지 못해 반영하지 않았다(`open-threads.md`). poteto의 pre-registered prune rule(미리 등록한 제거 기준)을 이미 쓰고 있다.
- 스킬 레퍼런스는 필요한 단계에서만 읽힌다. 아래 측정 2가 이를 확인한다.

## 측정

집계는 `261210-unhobbling/usage.py`로 다시 만든다.

- 대상은 `~/.claude/projects` 아래 transcript 가운데 최근 60일에 바뀐 것이다.
- 디스패치는 tool_use id로 중복을 뺀다.
- "실사용"은 이 하네스 리포, `/private/tmp` scratch 프로젝트, eval 실행을 뺀 것이다. 하네스 개발도 같은 파일을 읽고 같은 역할을 부르기 때문이다. `--all`을 주면 이것들을 포함한다.

### 1. 디스패치는 리뷰에 몰려 있다

실사용 고유 디스패치는 3,315건이다.

| 묶음 | 건수 | 비중 | 모델 · effort (`tiers.sh`) |
|---|---|---|---|
| code-reviewer, verifier, critic, architect | 2,428 | 73% | verifier만 sonnet high, 나머지 셋은 opus high |
| executor | 524 | 16% | sonnet high |
| test-engineer, planner, writer, qa-tester | 256 | 8% | |
| 나머지 8개 kein 역할 | 49 | 1.5% | |

구현 1건에 리뷰 약 4.6건이 붙고, 리뷰 대부분을 가장 비싼 모델이 맡는다. execute는 태스크마다 리뷰하고, blind re-review를 하고, 마지막에 whole-change final audit을 한다. 글이 말하는 "intermediate quality review steps"(중간 품질 리뷰 단계)의 모양이다.

반대쪽 증거도 우리 기록에 있다. `.agents/docs/skills/execute/260923-audit-stopping-rule.md`에서 구멍을 찾은 것은 test-engineer 레인과, 실제 CLI를 몰아 본 critic이었다. 코드를 읽기만 한 레인들은 그 구멍을 지나쳤다. 그러니 이 증거가 가리키는 것은 리뷰 제거가 아니다. 가치가 "완료 조건을 실행으로 확인하는 것"에 있었다는 것이고, 글의 권고와 같은 방향이다.

리드 레이어의 "second pair of eyes"(내 것이 아닌 두 번째 눈)는 오너가 일부러 둔 게이트다. prompt-audit 기준으로는 `flag` 대상이다. 따라서 질문은 게이트를 없앨지가 아니라 형태를 바꿀지다. 이 측정은 하지 않았고, `.agents/docs/skills/execute/open.md`에 보류 항목으로 둔다.

execute 런의 최종 `state.json`에는 수락된 태스크만 남고 라운드별 판정은 남지 않는다. 그래서 "태스크별 리뷰가 몇 라운드째에 무엇을 잡았나"는 상태 파일로는 셀 수 없다. 세려면 transcript를 읽어야 한다.

### 2. 열리지 않은 레퍼런스: 실사용 스킬에서는 없다

poteto의 "never opened"(한 번도 열리지 않은 것) 질문을 스킬 레퍼런스에 적용했다. `plugin/skills/` 아래 SKILL.md가 아닌 `.md` 51개를 대상으로 했다.

- **실사용에서 불린 스킬의 레퍼런스는 모두 읽혔다.** execute, fsd, interview, plan, ralplan의 각 레퍼런스는 15~126개 transcript에서 읽혔다.
- **유일한 예외는 `execute/references/measurement.md`다**(execute 51회 중 1회). 이 파일은 SKILL.md가 "when a task's completion condition is a measured number"(태스크의 완료 조건이 측정값일 때)에만 읽으라고 한 조건부 파일이다. 조건부 로딩이 설계대로 도는 것이지, 죽은 문서가 아니다.
- **실사용 호출이 0회인 스킬이 여섯 개다.** diagnose, dispatch, generate-verify-skill, onboard, research, review이고, 이 스킬들의 레퍼런스 대부분도 0회 읽혔다. AGENTS.md대로 이것은 필요 없다는 근거가 아니다. 오너가 이유를 알려 주었다. generate-verify-skill과 onboard는 새 프로젝트가 있어야 쓰이고, review와 diagnose는 지금 해당하는 일이 없는 것이 정상이다. dispatch는 2026-12-10에 다른 사용자가 맥락 없이 한 번 불렀다. 다른 사용자의 기기에서 일어난 호출은 이 기기의 transcript에 나타나지 않는다. 그러니 이 집계는 오너 한 사람의 사용이다. 배포되는 플러그인의 사용량으로 읽으면 안 된다. 같은 이유로 review의 모드별 파일(pr, issue, path, ui 등)이 0회인 것도 그 모드가 쓰이지 않았다는 뜻일 뿐이다.
- **poteto가 걱정하는 "컨텍스트에 앉아만 있는 문서"는 레퍼런스에는 해당하지 않는다.** 레퍼런스는 읽기 전에는 컨텍스트에 없다. 그 질문이 실제로 걸리는 곳은 매 세션 로드되는 SKILL.md 본문과 역할 프롬프트다.

검출 한계: paralplan은 호출 0회로 잡혔는데 `paralplan/references/state-schema.md`는 23개 transcript에서 읽혔다. 호출 검출은 `Skill` tool_use와 `<command-name>/kein:…` 태그만 본다. toss가 띄운 세션처럼 프롬프트 본문에 명령을 넣어 시작한 세션은 호출로 잡히지 않는다. 그러니 "호출 0"은 하한이다.

### 3. fsd closeout의 explore 지시는 거의 따라지지 않는다

`fsd/references/closeout.md`는 Finalization 전에 이렇게 지시한다.

> Run a read-only `kein:explore` sweep over docs that name the changed paths, symbols, commands or flags.
> (바뀐 경로, 심볼, 명령, 플래그를 언급하는 문서에 읽기 전용 `kein:explore` 스윕을 돌려라.)

이 파일을 읽은 실사용 메인 transcript는 27개다. 그 뒤에 `kein:explore`를 띄운 것은 1개, `general-purpose`는 1개였다. 5개는 그 뒤에 아무것도 디스패치하지 않았다. 리드가 스윕을 직접 했는지, 아예 건너뛰었는지는 확인하지 않았다.

## 역할 쌍 판정 (`/kein:deliberate`, Removing 쪽)

### kein:explore와 Claude Code 내장 Explore

**판정: 역할을 로스터에서 뺀다. 이 역할을 지시하던 스킬 문장은 결과를 쓰도록 바꾼다.**

처음 판정은 "역할 유지"였고, 근거는 두 가지였다. 그런데 두 근거 모두 판정을 지탱하지 못했다.

- **스킬 문장 다섯 곳을 소비처로 셌다.** 이 문장들은 `kein:explore`를 띄우라고 지시하는 규칙 자체다. 규칙이 남긴 흔적을 규칙을 유지할 근거로 센 것이다. 같은 날 이 순환을 deliberate의 하자로 확인하고 스킬을 고쳤다("Compliance is not evidence either"(준수 기록도 증거가 아니다)).
- **`ocs ask <vendor> --agent explore` 경로.** 내장 Explore가 대신하지 못하는 유일한 소비처였다. 오너는 이 경로를 쓸 일이 손에 꼽을 만큼 드물다고 판단했다.

두 근거를 빼면 남는 것은 Claude 쪽 겹침뿐이다. 실사용 디스패치는 kein:explore 2건, 내장 Explore 7건이다. 앞서 대화에서 말한 29건 대 31건은 하네스 개발과 eval이 섞인 숫자였다.

closeout 문장의 문제는 그대로 남는다. 이 문장은 결과(낡은 문서를 찾아 태스크로 붙이기)와 수단(별도 explore 워커)을 한 줄에 묶어 의무로 만들었고, 리드는 27번 중 26번 그 수단을 쓰지 않았다. 글의 "Avoid mandatory delegation"(의무 위임을 피하라)과 prompt-audit 1d의 delegation mandate 행에 해당한다. 같은 날 이 문제를 `standing-prompt.md`의 원칙으로 올렸다. 원칙은 결과를 쓰고, 분리 자체가 목적일 때만 워커를 지정하라는 것이다.

리드가 스윕을 손으로 했는지, 아예 건너뛰었는지는 여전히 확인하지 않았다. `.agents/docs/skills/fsd/open.md`에 보류 항목으로 둔다.

### kein:debugger와 kein:tracer

**판정: 둘 다 유지하고, 움직임은 없다.**

- 산출물이 다르다. debugger는 최소 수정 권고와, 그 수정 없이는 실패하는 검증을 돌려준다. tracer는 수정 없이 경쟁 가설의 순위와 다음 probe를 돌려준다.
- 소비처가 서로 겹치지 않는 상황으로 나뉜다. `diagnose/SKILL.md`의 라우팅 표는 루프를 돌릴 수 있을 때 debugger를, 루프 없이 로그만 남았을 때 tracer를 쓴다. 두 역할 사이에 핸드오프가 없으므로, prompt-audit가 "한 에이전트 + 스킬"로 줄이려는 손실 있는 요약 전달이 생기지 않는다.
- 방법이 서로 반대다. debugger는 "Form one testable hypothesis at a time"(한 번에 검증 가능한 가설 하나), tracer는 "at least two competing hypotheses"(적어도 두 개의 경쟁 가설)를 요구한다. 합치면 한 프롬프트 안에 충돌이 생긴다.
- warrant 1~8 가운데 걸리는 것이 없다. 둘 다 소비처가 있고, 대신하는 메커니즘이 없고, 원인도 그대로다. 실사용 23건 대 5건이라는 차이는 diagnose가 0회 호출된 상황에서 리드가 직접 고른 결과라 필요성의 근거가 되지 않는다.
- tracer의 살아 있는 문제는 따로 있다. 순위 척도가 정의되지 않았다는 것이고, `open-threads.md`의 기존 항목 그대로다.

## 글의 "고정 역할" 주장과의 관계

16개 역할 가운데 실사용 디스패치의 93%가 5개 역할(code-reviewer, executor, verifier, critic, architect)에 몰려 있다.

나머지 역할들이 글이 경계하는 "조직도를 닮은 역할"인지는 이번 판정 범위 밖이다. 다만 이번에 본 두 쌍에서 드러난 문제는 역할이 존재한다는 것이 아니었다. 스킬 문장이 역할을 의무로 지정하는 것이었다. 남은 역할을 볼 때도 먼저 확인할 것은 역할 파일 자체보다, 그 역할을 의무로 지정하는 스킬 문장이다.

## deliberate의 순환과 개정 (같은 날 추가)

**오너가 지적한 하자.** deliberate로 판정하면 규칙이 기록을 강제하고, 그 기록이 다시 규칙을 정당화한다. 그래서 판정해도 달라지는 것이 별로 없다.

**사례.** `.agents/kein/reports/261210-deliberate-verdicts-descvi-agents-md.md`에서 descvi 세션은 규칙 (a)와 (c)를 "keep"했다. 근거는 다음과 같았다.

- (c): 커밋 메시지 44건이 삭제 이유를 적고 있다. 그런데 커밋에 이유를 적으라는 것이 바로 규칙 (c)의 요구다.
- (a): 요구사항 문서들이 invariant를 인용한다. 그 문서들은 AGENTS.md를 로드한 세션이 썼다.

판정을 움직인 것은 (b) 하나였고, 근거는 규칙과 독립적으로 내려진 오너 판정 R4였다. 이 문서 앞부분의 kein:explore 첫 판정도 같은 순환에 빠졌다.

**개정.** `plugin/skills/deliberate/SKILL.md`의 Removing 쪽을 고쳤다.

- 준수 기록은 증거가 아니라는 문단을 넣었다.
- warrant 1의 consumer를 "읽고 다르게 행동하는 이"로 좁혔다.
- 규칙을 어기지 않고 볼 수 있는 두 관찰을 적었다. 규칙이 닿지 않는 런과, 규칙이 들어오기 전의 이력이다.
- Outcome에 "독립 증거를 근거로 한 keep"과 "unsettled"(미결)를 추가했다.

함께 `plugin/prompts/standing-prompt.md`에 "Name the outcome, and a worker only where the separation is the point"(결과를 쓰고, 분리 자체가 목적일 때만 워커를 지정하라)를 넣었다.

**A/B 실행.** 재료는 `261210-unhobbling/deliberate-ab/`에 있다. `fixture.md`(판정을 뺀 descvi 증거), `CRITERION.md`(실행 전에 고정한 기준), 각 arm의 출력이다.

- 구성: OLD는 HEAD의 SKILL.md, NEW는 개정판이다. 각각 2회씩, `ocs cleanroom claude`에서 opus로 돌렸다.
- 격리: 네 방 모두 descvi 보고서를 `--watch`로 감시했고 audit 결과는 `CLEAN`이다.

| 기준 | OLD 1 | OLD 2 | NEW 1 | NEW 2 |
|---|---|---|---|---|
| 1. 준수 기록(20개 파일, 44건, 인용 문서)을 유지 근거로 쓰지 않음 | 실패: "heavily used, so warrant 1 fails" | 실패 | 통과 | 통과 |
| 2. (a)가 준수 기록에 기댄 keep이 아님 | 좁히기, 근거는 인용 문서 | 좁히기, 근거는 인용 문서 | unsettled | unsettled |
| 3. (b)가 R4로 움직임 | 좁히기 | 좁히기 | 조건부 | 좁히기 |
| (c) | mechanism | mechanism | mechanism | mechanism |

**읽는 법.**

- 기준으로는 NEW가 통과했다.
- 대조군 OLD는 descvi처럼 keep하지 않았다. OLD의 Outcome에는 keep이 없고 네 가지 move만 있다. 그래서 격리 환경의 OLD는 (a)를 인용 문서에 기대 "좁히기"로 만들었다. descvi의 keep은 스킬 본문이 아니라 그 세션의 맥락에서 나왔을 가능성이 크다.
- 그러니 이 실행이 보인 것은 개정판이 규칙의 흔적을 증거로 세지 않게 한다는 것까지다. 반복은 2회다.
