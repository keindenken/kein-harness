# 초안 4판: `diagnose`(버그 점검) 스킬

상태: **초안 (2026-11-29), 오너 검토와 트리거 eval 전.** 3판(`.agents/kein/plans/261129-diagnose-draft-v3.md`) 끝의 리뷰(`kein:critic`)와 시험 실행의 지적을 모두 다뤘다. 3판의 아홉 수정(2판 결함 대조)은 3판 파일에 있고 이 판에서 되돌리지 않았다. explain은 이 파일에 없다.

출처와 라이선스:
- mattpocock `skills/engineering/diagnosing-bugs/SKILL.md`와 `scripts/hitl-loop.template.sh`. MIT, Copyright (c) 2026 Matt Pocock.
- 성능 경로가 가리키는 측정 참조는 `plugin/skills/execute/references/measurement.md`로 옮겨 가는 중이다. 초안은 `261129-measurement-reference-draft.md`에 있고, 그 출처(pstack, MIT, Copyright (c) 2026 Lauren Tan)와 라이선스는 그 파일에 적혀 있다.

문장은 새로 썼고, HITL 스크립트는 출처 템플릿을 고쳐 썼다(고친 곳은 아래 스크립트 블록 앞에 적었다). 본문은 한국어, description은 kein 관례대로 영어다. 아래 두 블록이 각각 `plugin/skills/diagnose/SKILL.md`와 `plugin/skills/diagnose/scripts/hitl-loop.template.sh`가 될 본문이다.

## 3판 지적에 대한 처리

"리뷰 n"은 3판의 `kein:critic` 절의 번호이고 "시험 n"은 시험 실행의 "텍스트가 실패한 곳" 번호다. 본문 위치는 아래 SKILL.md 블록의 절 이름이다.

| 지적 | 이 판에서 | 본문 위치 |
|---|---|---|
| 리뷰 서문(아홉 수정 중 2, 4, 5, 6번이 부분 성립) | 2번은 리뷰 6과 시험 1로, 4번은 리뷰 2, 13으로, 5번은 리뷰 11, 12로, 6번은 리뷰 3으로 이어서 닫았다. 각 번호에서 처리 | 각 항목 |
| 리뷰 1 (HITL 스크립트가 쓰기 실패에도 "Saved", 종료 코드 0) | 받아들였다. 첫 단계 전에 `: > "$out" \|\| exit 1`, 모든 쓰기에 `\|\| exit 1`. 마지막에 한꺼번에 쓰던 것을 캡처할 때마다 덧붙이는 것으로 바꿨다. macOS bash 3.2로 쓰기 실패 두 경우(경로 없음, 실행 중 디렉터리 삭제) 모두 종료 코드 1, "Saved" 없음을 확인했다 | 스크립트 블록 |
| 리뷰 2 (살아 있는 execute 런) | 받아들였다. 런이 있으면 새 execute를 시작하지 않고, 수정은 그 런의 교정 라운드나 덧붙인 태스크로 보낸다 | 충돌할 때 이기는 쪽, 5단계 |
| 리뷰 3 (간헐 버그의 초록 판정) | 받아들였다. 1단계에서 고친 뒤 확인 횟수를 약 3/p로 정해 적고, 그 횟수 모두 통과해야 초록이다. 독립 시행이라는 가정을 함께 적었다 | 1단계 간헐 버그, 끝나는 조건 |
| 리뷰 4 (spawn-guard 분류, 워커용 줄) | 분류는 받아들여 ship checklist에 넣었다. 워커가 이 스킬을 부르면 보고하라는 줄은 받아들이지 않았다. 분류하면 훅이 `Skill` 호출을 거절해서 본문이 워커에게 로드되지 않으므로 그 줄은 읽히지 않는다. 훅이 없는 경로(다른 벤더 워커)를 위해서는 시험 1의 문장을 넣었다 | ship checklist, 누가 하나 |
| 리뷰 5 (HITL로는 줄일 수 없음) | 받아들였다. 변형 시나리오를 한 스크립트에 담거나, 줄이지 못한 채 3단계로 가고 보고에 적는다. 고친 뒤에도 사용자에게 같은 스크립트를 한 번 더 돌려 달라고 요청한다 | 2단계, 5단계, 보고 형식 |
| 리뷰 6 (tracer와의 충돌) | 받아들였다. "루프 없이 가설 금지"에 예외를 하나 명시했다(남은 증거만 있을 때의 tracer). tracer에게는 순위 목록 전체를 주고, 결과는 확정이 아니라 순위와 다음 probe이며 수정으로 가지 않는다고 적었다 | 충돌할 때 이기는 쪽, 1단계 루프를 만들 수 없을 때, 3단계 |
| 리뷰 7 (계측 정리 시점) | 받아들였다. `[DEBUG-` 줄은 4단계 끝, 원인이 선 직후에 지우고 grep으로 확인한다. 그래서 execute의 final audit 전에 이미 없다 | 4단계, 6단계 |
| 리뷰 8 (트리거가 넓음) | 받아들였다. description을 "오류도 방금 한 변경도 원인을 보여 주지 않을 때"로 좁히고 near-miss 부정 케이스 셋과 에이전트 내부 양성 케이스 하나를 eval 후보에 더했다. 측정은 안 했다 | frontmatter, 트리거 eval 후보 |
| 리뷰 9 (여러 줄 붙여넣기가 사용자 셸로 샘) | 받아들였다. `capture_block`을 더해 `.`만 있는 줄이나 입력 끝까지 읽는다. 단일 행 `capture`가 첫 줄만 읽는 이유를 스크립트와 선택지 10에 적었다. 여러 줄을 파이프로 넣어 값이 한 블록으로 쓰이는 것, 끝 줄바꿈 없는 입력도 읽히는 것을 확인했다 | 스크립트 블록, 1단계 선택지 10 |
| 리뷰 10 (하네스 위치와 테스트 러너) | 받아들였다. 버릴 스크립트와 캡처만 `runs/diagnose/<slug>`에 두고, 테스트는 테스트 트리에 둔다. 6단계에서 지우거나 회귀 테스트로 올린다 | 임시 파일, 6단계 |
| 리뷰 11 (fsd 경로가 decision-policy와 다름) | 받아들였다. 질문을 남기고 그 일에 기대는 태스크만 park하고, 아무것도 진행할 수 없을 때만 closeout으로 간다. "루프를 못 만든다"는 되돌릴 수 없는 결정이 아니라고 적었다. 질문의 `--why-irreversible` 인자(필수)에 무엇을 쓸지는 확인하지 못했다(열린 점) | 충돌할 때 이기는 쪽 |
| 리뷰 12 (fsd에는 선택지 10이 없음) | 받아들였다. 돌려 줄 사용자가 없으므로 루프를 만들 수 없는 경우로 다룬다 | 충돌할 때 이기는 쪽 |
| 리뷰 13, 시험 5 (한 줄 수정과 execute의 모순) | 받아들였다. 기준을 적었다. 살아 있는 execute 런이 있으면 그 런, 없고 수정이 한 곳이며 회귀 테스트가 줄인 재현 하나로 끝나면 리드나 executor가 직접, 그 밖이면 `/kein:execute`. "한 곳"이라는 선은 내가 정한 것이라 오너가 정할 일이다 | 5단계, 열린 점 |
| 리뷰 14 ("1~3단계"는 "1~4단계") | 받아들였다 | 누가 하나 |
| 리뷰 15 (기준선 재측정 문구) | 받아들였다. "원래 상태와 수정 후를 지금 같은 조건으로 둘 다 잰다" | 5단계 |
| 리뷰 16 (131행의 fsd 절) | 받아들였다. 3단계에서 뺐다. 보여 주는 일은 fsd 안에서 건너뛴다고 충돌 절에 한 줄로 적었다 | 충돌할 때 이기는 쪽, 3단계 |
| 리뷰 17 (묶이지 않는 줄 셋) | 174행("워커는 커밋하지 않는다")과 84행("끈질기고 창의적으로")은 뺐다. 60행("건너뛰려면 이유를 적는다")은 보고 형식에 "건너뛴 단계" 자리를 만들어 묶었다 | 도입, 1단계, 6단계, 보고 형식 |
| 리뷰 18 (역할 브리프) | 받아들였다. 다음 가설은 같은 debugger에게 이름으로 보내고, debugger는 읽기 전용이므로 결과는 최종 메시지로 받는다 | 누가 하나 |
| 리뷰 19 (GLOSSARY/ADR 줄을 뺀 것 기록) | 아래 "출처에서 뺀 것"에 기록했다 | 이 파일 |
| 시험 1 (디스패치할 수 없을 때) | 받아들였다. 디스패치를 못 하는 세션은 그 단계를 직접 하고 어느 역할을 대신했는지 보고에 적는다. 사용자에게 보여 준다는 말이 워커에게 뜻이 없는 점은 3단계의 "사용자가 대화에 있으면"으로 처리했다 | 누가 하나, 3단계 |
| 시험 2 (간헐·비결정 버그 안내) | 다섯 점 모두 받아들였다. 정답을 모를 때의 루프(새 프로세스 N번, 출력이 둘 이상이면 빨강), 재현률 두 가지 기록, 시드나 시간을 고정해 증상이 사라지면 발견, 출력이 갈릴 때 정답 근거 정하기, 무작위성의 원천을 안에서 돌리는 회귀 테스트 | 1단계 선택지 7과 간헐 버그, 5단계 |
| 시험 3 (임시 파일 위치) | 받아들였다. 진단마다 `runs/diagnose/<slug>`를 쓰고 6단계에서 통째로 지운다. 저장소 밖에서 사용자 전역 폴더로 풀리고 다른 프로젝트와 공유되는 점은 시험 실행이 본 것이고 이번에 다시 확인하지 않았다. 저장소 안에서는 이 저장소에서 `.agents/kein/runs/diagnose`로 풀리고 `.agents/kein/runs/`가 `.gitignore`에 있는 것을 확인했다 | 임시 파일, 6단계 |
| 시험 4 (위치를 찾는 probe) | 받아들였다. 맞은 가설이 위치를 말하지 않으면 위치에 대한 예측을 하나 세워 probe한다 | 4단계 |
| 시험 하네스 관찰: spawn-guard 허용 목록에 `kein:debugger`, `kein:tracer`가 없음 | 이 스킬은 리드가 이끌고 debugger와 tracer는 리드가 디스패치하므로 본문에는 영향이 없다. 허용 목록을 넓힐지는 훅의 일이라 ship checklist에 질문으로 적었다 | ship checklist |
| 시험 하네스 관찰: git-guard가 scratch의 `git init`을 막음 | 이 스킬의 문제가 아니다. 선택지 8(bisect)을 실제로 돌려 보지 못했다는 것을 "확인한 것과 못 한 것"에 적었다 | 확인한 것과 못 한 것 |

## 출처에서 뺀 것

- 출처의 "GLOSSARY.md가 있으면 읽고 해당 영역의 ADR을 확인하라"는 줄을 뺐다. 그 파일명과 ADR 관행은 출처 저장소의 것이고 kein 사용자의 저장소에 있다는 보장이 없다. 저장소의 AGENTS.md와 문서는 에이전트가 어차피 읽으므로 이 줄이 따로 더하는 것이 없다고 판단했다. 이 판단은 측정한 것이 아니다.
- 출처의 "Skip phases only when explicitly justified"는 보고 형식의 "건너뛴 단계" 자리로 바꿨다.

## ship checklist

이 스킬을 싣는 변경에 함께 들어가야 하는 것이다. 이 초안에서는 아무것도 고치지 않았다.

- `plugin/hooks/spawn-guard.py`의 `DISPATCHING_SKILLS`에 `"diagnose"`를 더한다. 이 스킬은 `kein:debugger`, `kein:tracer`, `kein:executor`를 디스패치하고 `/kein:execute`로 넘기므로 `NON_DISPATCHING_SKILLS`가 아니다. 분류하지 않으면 `dev/libexec/check-spawn-guard`가 실패하고 훅 설명에 따르면 `kein-dev bump-version`도 릴리스를 거부한다. 이 검사는 이 판에서 돌리지 않았다.
- 새 파일은 `plugin/skills/diagnose/SKILL.md`와 `plugin/skills/diagnose/scripts/hitl-loop.template.sh`다. 스크립트는 복사해 `bash`로 돌리게 되어 있어 실행 비트는 필수가 아니다.
- 본문이 가리키는 `plugin/skills/execute/references/measurement.md`가 같은 변경이나 그 전에 들어와 있어야 한다. SKILL.md에서의 상대 경로는 `../execute/references/measurement.md`다. 지금 이 경로에는 파일이 없다.
- 스킬 목록을 적은 문서에 한 줄을 더한다. `docs/en/reference/skills.md`와 `docs/ko/reference/skills.md`, 그리고 스킬을 나열하는 README.md와 README.ko.md가 있으면 같은 커밋에서 함께 고친다(`AGENTS.md`의 영어·한국어 규칙). 이 파일들이 스킬을 어떻게 나열하는지는 열어 보지 않았다.
- 허용 목록 질문(오너 몫): 워커가 검증을 맡기는 절차를 따를 수 있도록 `LOOKUP_TYPES`에 `kein:debugger`와 `kein:tracer`를 넣을지. 둘은 읽기 전용이지만 훅은 읽기 전용 여부가 아니라 이름 목록으로 가른다. 넣지 않으면 이 스킬은 리드 전용이다.
- 머지 전에 `dev/kein-dev eval`로 트리거를 잰다.

## 열린 점

- **한 곳 기준.** 5단계의 "리드나 executor가 직접 고치는" 경계(수정이 한 곳이고 회귀 테스트가 줄인 재현 하나로 끝남)는 내가 정한 것이다. execute의 "bounded code change"와 어떻게 갈리는지는 오너가 정할 일이다.
- **`ocs state fsd question`의 `--why-irreversible`.** 이 인자는 필수다(`--help`로 확인). "루프를 못 만든다"는 되돌릴 수 없는 결정이 아니므로 무엇을 써야 하는지는 decision-policy의 "execute blocked for any other reason is a question with `--parks 'whole run'`"를 따르는 것으로 썼고, 그 인자에 실제로 무엇을 쓰는지는 돌려 보지 않았다.
- **호출 방식.** 모델 호출, 좁은 트리거로 썼다. 머지 전에 `dev/kein-dev eval`로 재야 한다. 아래 후보는 제안일 뿐 측정한 것이 아니다.
- **본문 언어.** 한국어다. 배포 스킬 대부분은 영어가 원문이고 `research`만 한국어 선례라서 오너가 정할 일이다.
- **HITL 스크립트를 사용자가 어떻게 돌리나.** 사용자의 터미널에서 도는 것으로 썼다. 사용자가 세션 안에서 돌리는 경로(리드의 Bash 도구가 입력을 받는지)는 확인하지 못했다.
- **외부 시스템 문서를 먼저 읽는다**는 문장(1단계)은 2판에서 온 것이고 출처에 없다. 출처에 있는 방법만 둔다는 기준이면 뺀다.
- **약 3/p 규칙.** 독립 시행을 가정한 근사다. 시행들이 서로 영향을 주는 버그(공유 캐시, 상태)에는 맞지 않는다. 본문에 그 단서를 적었다.

## 트리거 eval 후보 (제안, 미측정)

켜져야 하는 것:
- "배포 후 주문 내보내기가 가끔 빈 파일을 만든다. 원인을 찾아 줘."
- "이 쿼리가 어제보다 세 배 느려졌다. 왜지?"
- "고쳤다고 했는데 같은 오류가 다시 난다."
- (에이전트 내부) execute 런 안에서 검증 명령이 실패하는데 diff에는 원인이 보이지 않을 때.

꺼져야 하는 것:
- "`TypeError: x is undefined at foo.ts:12`가 났다. 12번 줄을 봐 줘." (오류가 원인을 이미 말한다)
- "이 임계값은 왜 이 값이 됐나?" (현재 실패가 아니라 이력)
- "이 함수가 지금 무엇을 하는지 설명해 줘."
- "내가 고친 뒤로 테스트 X가 깨졌다." (방금 한 변경이 원인을 보여 준다)
- "`cannot find module 'y'`가 난다." (오류가 원인을 말한다)
- "lint가 실패한다." (출력이 원인을 말한다)

## `diagnose` — SKILL.md

```markdown
---
name: diagnose
description: Use when something is broken, failing, flaky, or slower than it was and neither the error text nor your last change shows the cause — before naming a cause, writing a fix, or planning one. Also when a fix did not hold, or when a verification or review failure in a running task has no visible cause. Not for a failure whose cause the error or the diff already states (a test broken by your own edit, a missing module, a lint failure), and not for why something was built the way it was.
argument-hint: "<symptom>"
---

# 버그 점검

어려운 버그는 원인을 짐작하는 데서가 아니라, 그 버그에서만 빨갛게 되는 신호를 손에 쥐는 데서 풀린다. 신호가 있으면 가설 검증, 이분 탐색, 계측이 모두 그 신호를 소비하는 기계적인 일이 된다. 신호가 없으면 코드를 오래 읽어도 그럴듯한 원인과 실제 원인을 구별할 수 없다.

단계를 건너뛰었다면 어느 단계를 왜 건너뛰었는지 보고 형식의 "건너뛴 단계"에 적는다.

## 충돌할 때 이기는 쪽

이 스킬은 kein의 다른 규칙과 만나는 곳이 다섯 군데 있다. 각각 어느 쪽이 이기는지 여기서 정한다.

- **`kein:debugger`의 "Form one testable hypothesis at a time"과 3~5개 가설.** debugger의 규칙이 이긴다. 가설 목록과 순위는 리드가 쥐고, debugger에게는 한 번에 가설 하나와 그 예측, 돌릴 명령만 브리프로 보낸다.
- **루프 없이는 가설을 세우지 않는다는 규칙과 `kein:tracer`.** 예외는 하나다. 루프를 만들 수 없고 남은 증거(로그, 기록)만 있을 때, tracer에게 경쟁 가설을 가리게 하는 일이다. 이때는 순위를 매긴 목록 전체를 주고, 돌려받는 것은 순위와 다음 probe로 취급한다. 원인 확정이 아니고, 이 결과만으로 수정하지 않는다.
- **`execute`의 테스트 정책("Apply repository testing policy first, then explicit input RED, test-first, or TDD requirements. If both are silent, Execute does not require strict TDD").** 순서는 저장소의 테스트 정책, 그다음 이 스킬이 브리프에 싣는 요구다. 저장소가 테스트 추가를 막으면 저장소가 이기고, 이 스킬의 "테스트 먼저"는 1단계의 명령으로 대신한다. 그 사실은 보고에 적는다.
- **이미 살아 있는 `execute` 런.** 검증 실패나 리뷰의 BLOCK 때문에 이 스킬을 켠 경우가 대표적이다. 그 런이 이긴다. 새 execute를 시작하지 않고, 5단계의 수정은 그 런의 교정 라운드나 그 런에 덧붙이는 태스크로 보낸다. 진단 결과(원인, 줄인 재현, 1단계의 명령)는 그 교정 브리프의 입력이다.
- **`fsd`의 "승인 뒤 묻지 않는다".** fsd가 이긴다. 이 스킬이 "사용자에게 요청한다", "사용자에게 보여 준다"고 하는 곳은 fsd 안에서 하지 않는다. 보여 주는 것은 건너뛰고, 요청은 아래대로 한다.
  - 가정으로 진행해도 되는 결정은 `ocs state fsd assume`으로 기록한다.
  - 되돌릴 수 없는 결정은 `ocs state fsd question`으로 질문을 남기고 그에 기대는 태스크만 park한다(`ocs state execute park`). 나머지는 계속 진행한다.
  - 루프를 만들 수 없는 것은 되돌릴 수 없는 결정이 아니다. 그 증상에 기대는 태스크만 질문과 함께 park하고, 진행할 수 있는 것이 하나도 없을 때만 closeout으로 간다.
  - 선택지 10(사람이 눌러야 하는 루프)은 fsd 안에 없다. 돌려 줄 사용자가 없으므로 루프를 만들 수 없는 경우로 다룬다.
  - 운영 환경에 임시 계측을 넣는 것은 바깥에 보이는 행동이므로 하지 않고 질문으로 남긴다(`plugin/skills/fsd/references/decision-policy.md`의 "Reversible or not" 4번).

## 가림

이 스킬은 명령, 출력, 캡처를 보여 준다. 보여 주기 전에 비밀값은 모두 `<REDACTED>`로 가린다. 자격 증명은 환경 변수에 두고 루프가 그것을 읽게 해서, 보여 주는 쪽에 값이 나오지 않게 한다. 캡처한 파일에는 인증 헤더가 들어 있을 수 있으니 신호가 있는 줄만 인용한다.

가린 출력으로 진단이 안 되면 그렇다고 말하고 사용자에게 요청한다. fsd 안에서는 위 절대로 한다.

## 임시 파일

진단마다 `ocs state-dir runs/diagnose/<slug>` 아래에 폴더를 하나 쓴다. `<slug>`는 증상을 줄인 이름이다. 버릴 스크립트, 하네스, 캡처, HITL 결과 파일이 여기에 간다. 6단계에서 폴더를 통째로 지운다.

테스트는 여기에 두지 않는다. 테스트 러너는 대개 이 폴더 아래의 테스트를 찾지 못한다. 재현과 회귀 테스트는 저장소의 테스트 트리에 두고, 6단계에서 지우거나 회귀 테스트로 올린다.

## 1. 피드백 루프를 만든다

이 단계가 스킬의 대부분이다. 버그의 코드 경로를 실제로 지나가고, 사용자가 말한 그 증상을 확인하는 명령 하나를 만든다. 싼 것부터 시도한다.

1. 버그에 닿는 층의 실패하는 테스트(단위, 통합, e2e).
2. 실행 중인 서버에 보내는 HTTP 스크립트.
3. 고정 입력을 준 CLI 실행과 알려진 정상 출력의 diff.
4. UI를 몰고 DOM, 콘솔, 네트워크를 확인하는 헤드리스 브라우저 스크립트.
5. 실제로 잡은 요청, 페이로드, 이벤트 로그를 저장해 두고 그 코드 경로에 다시 넣는 재생.
6. 의존성을 흉내 낸 최소 하네스로 그 경로를 함수 호출 하나로 부르기.
7. "가끔 틀린 출력"이면 무작위 입력을 수없이 돌리는 속성·퍼즈 루프. 정답을 모르면 같은 입력을 새 프로세스로 N번 돌려 출력이 둘 이상으로 갈리면 빨강으로 본다. 프로세스마다 달라지는 값(문자열 해시, 시각, 순회 순서)이 원인인 버그는 한 프로세스 안에서 반복해서는 보이지 않는다.
8. 두 상태(커밋, 데이터, 버전) 사이에서 생긴 버그면 `git bisect run`이 부를 수 있는 판정 스크립트.
9. 같은 입력을 옛 버전과 새 버전(또는 두 설정)에 넣고 출력 비교.
10. 마지막으로, 사람이 눌러야만 하는 경우. 사람에게 줄 단계를 `scripts/hitl-loop.template.sh`로 고정한다. 복사해서 단계를 고치고, 결과 파일 경로(`ocs state-dir runs/diagnose/<slug>` 아래)를 인자로 줘서 사용자가 자기 터미널에서 돌리게 한다. 스크립트가 캡처 값을 그 파일에 남기면 리드가 읽는다. 한 줄이 아닌 값(붙여넣는 오류 메시지, 로그)은 `capture_block`으로 받는다. `capture`는 첫 줄만 읽어서 나머지가 사용자의 셸로 들어간다. 로그인처럼 비밀이 드는 단계는 `step`으로 두고 캡처하지 않는다.

출력이 둘 이상으로 갈릴 때 어느 쪽이 맞는지는 명세나 사용자의 말로 정한다. 정하지 못하면 그 사실을 보고에 적는다.

루프가 생기면 다듬는다. 더 빠르게(준비 단계 캐시, 무관한 초기화 생략, 범위 좁히기), 더 날카롭게("죽지 않았다"가 아니라 그 증상을 확인), 더 결정적으로(시간 고정, 난수 시드, 파일 시스템과 네트워크 격리). 30초 걸리는 흔들리는 루프는 없는 것과 거의 같고, 2초에 결정적인 루프는 디버깅의 무기다.

시드나 시간을 고정하는 것은 원인을 숨길 수 있다. 고정했더니 증상이 사라지면 그것은 다듬기가 아니라 발견이다. 고정한 값이 원인 후보이므로 3단계로 가져가고, 루프는 고정하지 않은 쪽으로 돌린다.

**간헐 버그**에서는 깨끗한 재현보다 재현률을 올리는 것이 목표다. 트리거를 반복하고, 병렬로 돌리고, 부하를 주고, 타이밍 창을 좁히고, 지연을 넣는다. 두 상태를 비교할 때는 번갈아 돌린다. 재현률이 낮으면 디버깅할 수 없으니 쓸 만해질 때까지 올린다.

- 재현률은 둘을 따로 적는다. 시도 하나가 실패하는 비율과, 명령 한 번이 빨강을 내는 비율(명령이 안에서 시도를 여러 번 한다면)이다.
- 초록의 기준도 여기서 정한다. 고치기 전 시도의 재현률이 p이면, 고친 뒤 약 3/p번 시도해서 실패가 하나도 없을 때 초록으로 본다(대략 95% 신뢰, 시도가 서로 독립이라는 가정 아래). 시도가 서로 영향을 주는 버그에는 이 횟수가 맞지 않으니 그때는 그 사실을 적고 횟수를 더 잡는다. 이 횟수를 1단계에서 적어 두고 5단계에서 쓴다.

**성능 증상**(느려졌다, 메모리가 는다)에서는 빨강/초록이 임계값 판정이다. 돌리기 전에 임계값(이 값을 넘으면 "버그")과 노이즈 한계(이 폭 안의 차이는 같은 값)를 적는다. 측정이 그 임계값 위에서 노이즈 밖으로 벗어날 때만 빨갛다. 측정 방법과 점검은 [../execute/references/measurement.md](../execute/references/measurement.md)를 따르고, 여기서 되풀이하지 않는다.

**외부 시스템**(클라우드, 서드파티 API, 다른 앱)이 증상에 얽혀 있으면 그 시스템의 공식 문서부터 읽는다. 그 시스템이 어떻게 동작하는지 추측으로 채우지 않는다.

**루프를 만들 수 없으면** 멈추고 그렇다고 말한다. 무엇을 시도했는지 적는다. 그리고 사용자에게 다음 중 하나를 요청한다. 재현되는 환경에 대한 접근, 가린 캡처(HAR, 로그, 덤프, 타임스탬프가 있는 화면 녹화), 또는 임시 계측을 넣을 허락. 루프 없이 가설 단계로 가지 않는다. 예외는 "충돌할 때 이기는 쪽"의 tracer 하나다. fsd 안에서는 거기 적은 대로 한다.

**이 단계가 끝나는 조건**은 명령 하나를 이미 한 번 이상 돌려서 호출과 출력(가린 것)을 보여 주고, 아래를 모두 만족하는 것이다.

- **빨강이 가능하다.** 이 버그의 코드 경로를 지나고 사용자가 말한 증상 그대로를 확인해서, 이 버그에서 빨갛게 되고 고쳐지면 초록이 된다. "오류 없이 돈다"는 아니다.
- **판정이 안정적이다.** 버그의 성격에 따라 기준이 다르다.
  - 결정적 버그: 돌릴 때마다 같은 판정이다.
  - 간헐 버그: 재현률을 숫자로 적어 고정하고, 그 재현률이 디버깅에 쓸 만하다. 고친 뒤에 쓸 확인 횟수(약 3/p)를 정해 적었다. 매번 같은 판정을 요구하지 않는다.
  - 성능 증상: 임계값과 노이즈 한계를 적었고, 반복 측정의 판정이 같다.
- **빠르다.** 몇 초 안에 끝난다. 그보다 오래 걸리면 왜 못 줄였는지를 적는다.
- **누가 돌리는지가 정해져 있다.** 사람 없이 돌릴 수 있다. 또는 선택지 10만 가능했다면, 사용자가 한 번 돌리고 결과 파일을 남기는 스크립트이고 그렇다는 사실을 보고에 적는다. 이 경우 루프는 빠르지도 반복 가능하지도 않으므로 다음 단계의 확인 횟수가 줄어든다는 것도 적는다.

이 명령이 생기기 전에 원인 이론을 세우려고 코드를 읽고 있다면 멈춘다.

## 2. 재현하고 줄인다

루프를 돌려 빨갛게 되는 것을 본다. 그것이 사용자가 말한 증상인지, 근처의 다른 실패가 아닌지 확인한다. 다른 버그를 잡으면 다른 수정을 한다. 여러 번 돌려 재현되는지 보고(간헐이면 쓸 만한 재현률로), 증상(오류 메시지, 틀린 출력, 느린 시간)을 정확히 잡아 둔다.

그다음 시나리오를 줄인다. 입력, 호출자, 설정, 데이터, 단계를 하나씩 빼고 매번 루프를 다시 돌린다. 빼도 빨갛게 남는 것은 버린다. 남은 요소 하나하나가 빠지면 초록이 될 때 끝난다. 줄인 재현은 가설 공간을 좁히고, 5단계의 회귀 테스트가 된다.

사람이 한 번 돌리는 루프(선택지 10)로는 요소를 하나씩 빼며 반복할 수 없다. 요소를 하나씩 뺀 변형 시나리오 여럿을 스크립트 하나에 담아 사용자가 한 번에 돌리게 하고 변형마다 결과를 캡처한다. 그렇게도 못 하면 줄이지 못한 채 3단계로 가고, 보고의 "줄인 재현"에 줄이지 못했다고 적는다.

재현하고 줄이기 전에는 3단계로 가지 않는다. 둘 다 끝나야 한다. 줄이지 못하는 위 경우만 예외다.

## 3. 가설을 세운다

검증하기 전에 가설을 3~5개 세우고 순위를 매긴다. 하나만 세우면 처음 떠오른 그럴듯한 생각에 묶인다. 각 가설에는 예측을 붙인다. "X가 원인이라면 Y를 바꾸면 버그가 사라지고, Z를 바꾸면 심해진다." 예측을 쓸 수 없는 가설은 버리거나 다듬는다.

사용자가 대화에 있으면 순위를 매긴 목록을 보여 준다. 사용자는 "3번 쪽을 어제 배포했다"처럼 순위를 바로 바꿀 정보를 갖고 있을 때가 많다. 답을 기다리며 멈추지는 않고, 답이 없으면 자신의 순위로 진행한다.

목록과 순위는 리드가 쥔다. debugger에게 검증을 맡길 때는 가설 하나와 그 예측만 보낸다. tracer에게 맡기는 경우는 "충돌할 때 이기는 쪽"의 예외 하나뿐이고, 그때는 목록 전체를 보낸다.

## 4. 계측한다

probe는 각각 3단계의 예측 하나에 대응해야 한다. 한 번에 변수 하나만 바꾼다. 디버거나 REPL을 쓸 수 있으면 그것이 로그 열 줄보다 낫다. 로그를 쓴다면 가설을 가르는 경계에만 찍는다. 전부 찍고 grep하지 않는다.

디버그 출력에는 `[DEBUG-<4자>]`처럼 고유한 태그를 붙인다. 끝날 때 grep 한 번으로 모두 지울 수 있다.

소스에 출력을 넣고 빼는 것은 파일 편집이고 debugger와 tracer는 읽기 전용이다. 편집은 리드가 하거나 `kein:executor`에게 맡긴다. 브리프에 태그를 실어, 넣은 줄을 찾을 수 있게 한다. 편집이 없는 probe(디버거 세션, REPL, 이미 있는 로그 수준 조정)는 편집자 없이 쓴다.

맞은 가설이 버그의 위치를 말하지 않으면(예: "프로세스마다 순서가 다르다"는 원인이지만 어느 코드인지는 아니다), 위치에 대한 예측을 하나 더 세우고 그것을 probe한다.

성능 증상에서는 로그가 대개 틀린 도구다. 1단계에서 정한 측정을 기준으로 먼저 세우고(타이밍 하네스, 프로파일러, 쿼리 플랜) 이분 탐색한다. 먼저 재고 나중에 고친다. 측정을 프로파일러나 트레이서 아래서 하면 값이 달라지니 한계를 찾는 일과 보고할 측정을 나눈다. 이 구분은 [../execute/references/measurement.md](../execute/references/measurement.md)에 있다.

**원인이 서면 이 단계가 끝나기 전에** `[DEBUG-` 줄을 모두 지우고 작업 트리 전체를 grep해서 남은 것이 없는지 확인한다. 정리를 수정 뒤로 미루면 execute의 final audit이 계측이 남은 트리를 승인하게 된다.

## 5. 고치고 회귀 테스트를 남긴다

고치기 전에 회귀 테스트를 쓴다. 단 버그가 실제로 생기는 모양 그대로를 시험할 수 있는 층이 있을 때만 쓴다. 너무 얕은 층의 테스트는 거짓 확신을 준다. 그런 층이 없다면 그것 자체가 발견이다. 구조가 이 버그를 묶어 두지 못하게 막고 있다는 뜻이니, 보고에 적는다.

무작위성이나 프로세스마다 달라지는 값이 원인인 버그의 회귀 테스트는 고치기 전에 돌릴 때마다 빨갛게 나와야 한다. 그러려면 그 원천을 테스트 안에서 돌려야 한다(예: 새 프로세스를 여러 번 띄운다). 한 프로세스 안에서만 도는 단위 테스트는 일부만 빨갛고, 그것은 맞는 층이 아니다.

층이 있으면 다음 순서로 한다.
1. 줄인 재현을 그 층의 실패하는 테스트로 만든다.
2. 실패를 본다. 코드나 fixture를 바꿔서 억지로 빨갛게 만들었다면, 그 변경이 실제로 들어갔는지 원본과 diff로 확인한다.
3. 고친다.
4. 통과를 본다.
5. 줄이기 전의 원래 시나리오로 1단계의 루프를 다시 돌린다. 간헐 버그면 1단계에서 정한 횟수만큼 돌려 실패가 없어야 초록이다. 선택지 10의 루프였다면 사용자에게 같은 스크립트를 한 번 더 돌려 달라고 명시적으로 요청한다.

성능 증상에서는 원래 상태와 수정 후를 지금 같은 조건으로 둘 다 잰다. 중간 단계의 이득이 쌓인 숫자와 옛 측정값을 새 값과 견주지 않는다. 방법은 [../execute/references/measurement.md](../execute/references/measurement.md)에 있다. 임계값 테스트가 노이즈 한계 안에서 안정적이지 않으면 회귀 테스트로 두지 않고, 측정 명령이 증거이고 맞는 층이 없다고 적는다.

**수정을 누가 하나.** 먼저 살아 있는 execute 런이 있는지 본다(`ocs state-dir runs/execute`). 있으면 그 런의 교정 라운드나 덧붙인 태스크로 보내고 새 execute를 시작하지 않는다. 없으면 수정의 크기로 가른다.

- 수정이 한 곳(한 함수나 한 설정)이고 회귀 테스트가 줄인 재현 하나로 끝나면, 리드나 `kein:executor`가 직접 고친다. 이 경우 독립 리뷰가 없으므로 보고에 그렇게 적는다.
- 그 밖이면 `/kein:execute`로 넘긴다. 진단은 1~4단계가 끝나 원인과 증명이 선 곳에서 끝나고, 5단계의 수정, 검증, 리뷰는 execute가 맡는다.

어느 쪽이든 아래 순서와 요구는 같다. execute는 입력이 요구하지 않으면 TDD를 강제하지 않으므로, 넘길 때 입력에 싣지 않으면 "테스트 먼저"가 넘어가며 사라진다.
- 완료 조건: 줄인 재현에서 만든 회귀 테스트가 고치기 전에 실패하고 고친 뒤에 통과한다. 맞는 층이 없으면 그 사실을 완료 조건에 적는다.
- 검증 경로: 1단계의 명령.
- 지켜야 할 것: 원래 시나리오로 그 명령을 다시 돌려 초록을 본다.
- 하지 말 것: `[DEBUG-` 줄을 다시 넣지 않는다.

## 6. 정리한다

끝났다고 말하기 전에 아래를 모두 확인한다. 리드가 확인한다.
- 원래 재현이 더는 재현되지 않는다.
- 회귀 테스트가 통과한다. 층이 없었다면 그 사실이 적혀 있다.
- `[DEBUG-` 태그가 grep에 남아 있지 않다(작업 트리 전체).
- `runs/diagnose/<slug>` 폴더를 통째로 지웠다. 테스트 트리에 둔 재현 테스트는 지웠거나 회귀 테스트로 올렸다.
- 성능 증상이면 고친 결과를 원래 상태와 같은 조건으로 재서 적었다.
- 맞았던 가설을 보고에 적었다. 다음에 이 버그를 볼 사람이 그것부터 배울 수 있게, 커밋 메시지를 쓰는 리드가 그 가설을 메시지에 넣는다.

## 누가 하나

이 절차는 리드가 이끈다. 디스패치를 못 하는 세션(역할을 시작할 수 없는 워커)이 이 절차를 따르게 되면, 역할에 맡기는 단계를 직접 하고 어느 역할을 대신했는지 보고에 적는다.

- **1~2단계에 새 테스트나 하네스 파일이 필요하면** 리드가 직접 쓰거나 `kein:test-engineer`(테스트 모양의 루프), `kein:executor`(스크립트, 하네스)에게 맡긴다. 브리프에 증상과 끝나는 조건을 싣는다. 버릴 파일은 `runs/diagnose/<slug>`, 테스트는 테스트 트리에 둔다.
- **실행 중인 앱을 몰아야 하는 루프나 probe는** `kein:qa-tester`가 운전하고 증거를 남긴다.
- **이미 있는 명령을 반복해 돌리며 원인을 가리는 일은** `kein:debugger`에게 맡긴다. 이 역할은 파일을 바꾸지 않는다. 한 번에 가설 하나를 보내고, 결과는 최종 메시지로 받는다(읽기 전용이라 파일을 쓰지 않는다). 다음 가설은 새로 띄우지 않고 같은 debugger에게 이름으로 보내서, 앞에서 읽은 것을 이어 쓰게 한다.
- **루프를 만들 수 없고 남은 증거(로그, 기록)만으로 경쟁 가설을 가려야 하면** `kein:tracer`에게 맡긴다. 순위 목록 전체를 보내고, 결과는 순위와 다음 probe로 받는다.
- **4단계의 계측 편집은** 리드나 `kein:executor`가 한다.
- **5단계의 수정은** 위 "수정을 누가 하나"의 기준을 따른다.
- **원인에 따라 범위나 설계가 바뀌면** 플랜을 쓰기 전에 1~4단계를 끝낸다. plan과 ralplan이 "먼저 해소한다"고 하는 사실이 이것이다.

## 보고 형식

    증상: <사용자가 본 것>
    루프: `<명령>` — n회 중 m회 실패   (또는: 만들 수 없음 — 시도한 것 / 필요한 것)
    루프의 종류: 사람 없이 / 사용자가 한 번 돌림(선택지 10) / 성능 임계값
    재현률(간헐이면): 시도 하나 <p>, 명령 한 번 <q>, 고친 뒤 확인 횟수 <약 3/p>
    줄인 재현: <남은 요소>   (또는: 줄이지 못함 — 이유)
    원인: <원인> — 근거 <probe 결과, 파일:줄>   (또는: 결론 안 남 — 남은 가설과 다음 probe)
    회귀 테스트: <파일:테스트>   (또는: 맞는 층 없음 — 이유)
    성능이면: 임계값, 노이즈 한계, 원래 상태와 수정 후 값(같은 조건으로 잰 것)
    계측 제거: [DEBUG- grep 결과
    건너뛴 단계: <단계 — 이유>   (없으면 없음)
    맞았던 가설(커밋 메시지용): <한 줄>
    확인 안 된 것: <있으면>
```

## `diagnose` — scripts/hitl-loop.template.sh

출처 템플릿에서 고친 곳은 넷이다. 첫째, 에이전트가 스크립트를 돌린다는 가정을 뺐다. 사용자가 자기 터미널에서 돌리고, 값은 결과 파일 인자에 남긴다. 둘째, 출처에서는 `capture`가 값을 터미널에 다시 찍어 에이전트가 읽었는데, 파일로 바꾸었다. 셋째, 여러 줄 값을 받는 `capture_block`을 더했다. 넷째, 결과 파일을 쓸 수 없으면 첫 단계 전에, 쓰는 도중 실패하면 그 자리에서 종료 코드 1로 끝나게 했다.

```bash
#!/usr/bin/env bash
# Human-in-the-loop reproduction loop.
# Copy this file, edit the steps below, and have the user run it in their own terminal.
#
# Usage:
#   bash hitl-loop.sh <result-file>
#
# <result-file> is a path under the directory `ocs state-dir runs/diagnose` prints. Each
# capture is appended to it as it is entered, and the lead reads that file afterwards.
# Single-line values are written as KEY=VALUE; multi-line values as a KEY<<END_KEY block.
#
# Three helpers:
#   step "<instruction>"           -> show instruction, wait for Enter
#   capture VAR "<question>"       -> show question, read ONE line into VAR
#   capture_block VAR "<question>" -> read many lines (a pasted error, a log excerpt) up to a
#                                     line holding only "." or end of input
#
# `capture` and `capture_block` are for observations. Sign-in and anything secret is a `step`:
# the user does it and nothing is recorded. A pasted multi-line value goes to `capture_block`,
# because `capture` stops at the first line and the rest would be typed into the user's shell.

set -euo pipefail

out="${1:?usage: bash hitl-loop.sh <result-file>}"
# Fail before the first step when the result file cannot be written. Bash 3.2 (macOS) does not
# stop on a failed redirection inside a function under `set -e`, so every write ends in `|| exit 1`.
: > "$out" || exit 1

step() {
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _
}

capture() {
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
  printf '%s=%s\n' "$var" "$answer" >> "$out" || exit 1
}

capture_block() {
  local var="$1" question="$2" line text=""
  printf '\n>>> %s\n    (finish with a line holding only a period)\n' "$question"
  while IFS= read -r line || [ -n "$line" ]; do
    [ "$line" = "." ] && break
    text="${text}${line}"$'\n'
  done
  printf -v "$var" '%s' "$text"
  printf '%s<<END_%s\n%sEND_%s\n' "$var" "$var" "$text" "$var" >> "$out" || exit 1
}

# --- edit below ---------------------------------------------------------

step "Open the app at http://localhost:3000 and sign in."

capture ERRORED "Click the 'Export' button. Did it throw an error? (y/n)"

capture_block ERROR_MSG "Paste the error message (or type 'none'):"

# --- edit above ---------------------------------------------------------

printf '\nSaved to %s\n' "$out"
```

## 확인한 것과 못 한 것

- 확인: 위 스크립트를 macOS의 `/bin/bash`(3.2.57)에서 입력 `\ny\nline one\nline two\n.\n`을 파이프로 넣어 돌려, 결과 파일에 `ERRORED=y`와 `ERROR_MSG<<END_ERROR_MSG` 블록(두 줄)이 쓰이고 종료 코드 0인 것을 보았다. 끝 줄바꿈 없는 입력(`boom`)도 블록에 들어갔다. 인자 없이 돌리면 usage 메시지와 종료 코드 1이었다. 경로가 없는 결과 파일이면 첫 단계 전에 실패하고 종료 코드 1이었다. 첫 캡처 뒤에 결과 폴더를 지우는 방식으로 쓰기 도중 실패를 만들면 "Saved"가 찍히지 않고 종료 코드 1이었다. `bash -n`은 통과했다. 시험은 `/private/tmp/claude-501/-Users-kein-Documents-workspace-dev-kein-harness-main/caf9d3cf-698d-4b84-bc18-8265ea3a2dfd/scratchpad/hitl/`에서 했고, 위 블록은 그 시험에 쓴 `hitl-loop.sh`와 같다.
- 확인: `plugin/hooks/spawn-guard.py`의 `DISPATCHING_SKILLS`, `LOOKUP_TYPES`, 분류하지 않은 kein 스킬이 `dev/libexec/check-spawn-guard`에 걸린다는 것(훅 주석과 그 스크립트의 메시지)을 열어 보았다. `agents/debugger.md`의 "Form one testable hypothesis at a time", `agents/tracer.md`가 경쟁 가설을 유지한다는 것, `plugin/skills/execute/SKILL.md`의 테스트 정책 줄과 살아 있는 런 처리(Entry 1, Task Loop 5와 8), `plugin/skills/fsd/SKILL.md`의 "After the last interactive stage, ask nothing", `decision-policy.md`의 "Reversible or not" 4번과 park 절을 열어 인용을 대조했다. `ocs state-dir runs/diagnose`가 이 저장소에서 `.agents/kein/runs/diagnose`를 가리키고 `.agents/kein/runs/`가 `.gitignore`에 걸리는 것, `ocs state fsd question`과 `ocs state execute`의 `--help` 인자도 확인했다.
- 못 함: SKILL.md를 실제로 로드해 트리거를 재 보는 eval. `ocs state fsd assume`·`question`을 이 스킬의 문장대로 돌려 보는 일. `claude plugin validate`, `dev/kein-dev check-spawn-guard`. 사용자가 세션 안에서 HITL 스크립트를 돌리는 경로. `kein:qa-tester`가 헤드리스 브라우저 루프를 운전할 도구가 세션에 있는지(역할 설명만 근거). 선택지 8(`git bisect run`)은 시험 실행에서 git-guard가 scratch의 `git init`을 막아 돌려 보지 못했다. 시험 실행이 돌린 것 이외에 성능 경로, 외부 문서, fsd 경로는 돌려 보지 않았다.
- 못 함: `../execute/references/measurement.md`는 아직 없는 파일이다. 측정 참조가 이 경로에 들어오기 전에는 성능 경로가 없는 파일을 가리킨다.
- 못 함: "약 3/p회" 규칙은 표준 근사(rule of three)를 리뷰가 제시한 대로 옮겼고, 이 판에서 따로 계산하거나 돌려 보지 않았다.
