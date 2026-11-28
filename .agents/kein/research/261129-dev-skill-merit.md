# 개발 작업 스킬 후보 일곱의 장점 평가

작성일: 2026-11-29. 오너가 중립 평가를 요청했다. 기준은 `AGENTS.md`의 "스킬과 프롬프트 개선" 절(`7299c50`)이다. 스킬은 그것이 열어 주는 작업과 방법의 질로 판단하고, 과거에 쓰였는지는 근거로 삼지 않으며, 일반 kein 사용자 기준으로 본다.

## 방법

- 서로 다른 벤더의 평가자 둘이 같은 패키지를 받아 따로 돌았다.
  - Claude general-purpose 서브에이전트.
  - codex `ocs ask`, 읽기 전용, `gpt-6-luna`, effort high. trace는 `.agents/kein/runs/ask/261129-004227-general`에 있다.
- 패키지에는 이전 판정, 수요 수, 리서치 라운드를 넣지 않았다. 과거 사용이 평가를 끌어당기지 않게 하려는 것이다. Claude 평가자는 `7299c50`이 가리키는 리서치를 일부러 읽지 않았다고 밝혔다.
- 패키지는 이 세션 scratchpad의 `merit-eval-package.md`에 있다(휘발성).
- 후보마다 받은 것: 열어 주는 작업, 단계별 방법의 질과 출처 자체의 약점, kein과의 겹침과 충돌(`file:line`), 호출 방식과 비용, 같은 강도의 찬성과 반대, 장점 등급. diagnose와 explain은 한국어 초안 2판(`.agents/kein/plans/261128-diagnose-explain-skill-drafts.md`, `1b2157a`)의 결함도 받았다.
- codex의 deep 티어(`gpt-6.2-sol`)와 standard 티어(`gpt-6.1-terra`)는 이 계정에서 "not supported when using Codex with a ChatGPT account"로 실패했다. 그래서 `--model gpt-6-luna`로 돌렸다.

## 결과

| 후보 | 열어 주는 작업 | 호출 방식 | Claude | codex |
|---|---|---|---|---|
| diagnose | 이 버그에서만 빨갛게 되는 명령을 먼저 만들고, 줄이고, 가설을 세우고, 계측하고, 맞는 층에 회귀 테스트를 남기는 진단 | 둘 다: 모델 호출, 좁은 트리거, eval 필요 | **high** | **high** |
| 검증 스킬 | 실행해서 증명한 프로젝트 로컬 레시피와 feature map. 내장 `run`이 그것을 찾아 쓴다 | 둘 다: 사용자 호출. 생성된 프로젝트 스킬은 그 프로젝트에서 모델 호출 | **high** | **high** |
| hillclimb | 고정한 하네스 위에서 "유지 아니면 되돌림" 루프와 시도별 기록, 그리고 측정한 숫자의 검증 | 루프는 사용자 호출. 숫자 검증 체크리스트는 reference로 두자는 의견(Claude) | medium (체크리스트만 보면 high) | medium |
| prototype | 결정 하나를 위해 만들고 버리는 로직·UI·실험 프로토타입 | Claude: 로직·실험 갈래만 모델 호출. codex: 사용자 호출 | medium | **high** |
| explain | 커밋, PR, 결정 문서에서 인용해 답하는 why/what-was | Claude: 모델 호출을 주장할 수 있음(미측정). codex: 사용자 호출 | medium | medium |
| architecture | git 변경 빈도로 범위를 잡은 deepening 조사, 삭제 시험, design-it-twice, glossary와 ADR 관문 | 둘 다: 사용자 호출 | medium-low | medium |
| triage | 이슈·PR 상태 기계, 기각한 요청의 지식 베이스, 오래가는 브리프 | 둘 다: 사용자 호출 | low (메인테이너에게는 low-medium) | medium |

### 두 평가자가 같은 곳

- **diagnose와 검증 스킬이 맨 위다.**
  - diagnose: 가장 흔한 디버깅 실패(가설로 바로 뛰기)를 확인 가능한 관문 하나("이미 돌려 본, 빨갛게 될 수 있는 명령")로 막는다. kein의 debugger, tracer, test-engineer는 각 단계를 갖고 있지만, 그것을 순서로 묶는 리드 수준의 절차가 없다.
  - 검증 스킬: 한 번 만들면 그 프로젝트의 이후 모든 세션이 "실행 중인 앱에서 재현했다"(`execute/references/review-contract.md:42`의 5단)는 증거를 쓸 수 있다. 만들 때 끝까지 한 번 돌려 보는 단계가 산출물을 정직하게 유지한다. 사용자 호출이라 목록 비용이 없다.
- **hillclimb는 루프보다 숫자 검증이 값지다.** 루프는 execute의 리뷰 모델과 "git은 리드가 쥔다"는 규칙 사이를 지나는 경로를 새로 설계해야 한다. 출처의 "최소 시도 횟수"는 목표를 이미 넘은 뒤에도 시도를 강요한다. 또 여러 시도에 걸쳐 노이즈로 생긴 이득이 쌓여도, 마지막에 원래 기준선과 다시 재는 단계가 없다.
- **explain은 방법은 건전하지만 짧다.** 별도 스킬로 둘지는 트리거가 실제로 켜지는지에 달렸고, 그것은 재지 않았다.
- **triage는 외부 이슈 트래픽이 있는 저장소에서만 값이 크다.** 의존성(트래커 설정, 라벨, 다른 스킬 둘)과 유지비가 가장 크다.

### 갈린 곳

- **prototype (codex high, Claude medium):** Claude는 UI 갈래가 `agents/designer.md:9,30,31,36`과 겹치므로 고유한 값은 로직·실험 갈래뿐이라고 봤다. codex는 사용자가 구체적인 대안에 직접 반응하게 해 주는 점을 결정적으로 봤다. 두 쪽 모두 이 스킬이 plan/ralplan의 "load-bearing empirical fact를 먼저 해소한다"(`plan/SKILL.md:39`, `ralplan/SKILL.md:65`)의 "어떻게"를 채운다고 봤다.
- **architecture (Claude medium-low, codex medium):** Claude는 조사 자체가 확인할 수 없는 의견이라고 봤다. 그래서 삭제 시험, 의존성 범주, design-it-twice, ADR 관문만 architect와 planner의 reference로 두자고 했다. 출처의 "어댑터 둘이면 실재하는 seam"은 테스트용 가짜까지 둘로 세서 기준 구실을 못 한다고도 지적했다.
- **explain의 호출 방식:** codex는 "왜"라는 흔한 말에 걸리는 트리거를 경계해 사용자 호출을 권했다. Claude는 사용자 호출로 두면 이 스킬을 모르는 사람에게는 거의 켜지지 않는다는 점을 들어, 모델 호출을 주장할 수 있다고 했다.

## 초안 2판의 결함 (두 평가자의 지적을 합침)

### diagnose

1. **루프 선택지 10과 끝나는 조건이 모순된다.** 선택지 10은 "사람이 눌러야만 하는 경우"인데, 끝나는 조건은 "사람 없이 돌릴 수 있다"를 요구한다. 출처에서는 HITL 스크립트가 이 둘을 이어 준다. 초안은 그 스크립트를 뺐다(Claude).
2. **`agents/debugger.md:23`과의 충돌을 정하지 않았다.** debugger는 "Form one testable hypothesis at a time"인데, 초안은 3단계에서 가설 3~5개를 요구하면서 반복 검증을 debugger에게 보낸다. 어느 쪽이 이기는지 적어야 한다(Claude).
3. **4단계 계측(태그 붙인 디버그 출력 넣고 빼기)의 담당자가 없다.** 이것은 파일 편집인데, debugger는 읽기 전용이다(Claude).
4. **`/kein:execute`로 넘길 때 "테스트 먼저"가 사라진다.** execute는 입력이 요구하지 않으면 TDD를 강제하지 않는다(`execute/SKILL.md:46`). 그러니 브리프에 요구로 실어야 한다(Claude). 진단이 끝나고 execute가 맡는 경계도 분명하지 않다(codex).
5. **fsd와 충돌한다.** 루프를 만들 수 없을 때 "사용자에게 요청한다"는 fsd의 "승인 뒤 묻지 않는다"(`fsd/SKILL.md:48-50`)와 부딪힌다. fsd 안에서는 질문이나 blocker로 기록해야 한다(codex).
6. **결정적 판정과 간헐 버그의 기준이 섞여 있다.** "매번 같은 판정"과 "고정된 높은 재현률"은 다른 기준이다. 결정적인 버그에만 앞의 것을 요구한다고 적어야 한다(codex).
7. **성능 경로에 임계값과 노이즈 규칙이 없다.** 1단계의 관문은 빨강/초록 이분법이다(Claude). 이 빈자리는 hillclimb의 숫자 검증이 채울 자리다.
8. **출처에서 빠진 것이 둘 있다.** 하나는 "재현하고 **그리고** 줄이기 전에는 다음으로 가지 않는다"는 관문이다. 다른 하나는 가린 출력만으로 부족하면 말하고 요청하라는 대비책이다(Claude).
9. **임시 하네스의 위치가 묶이지 않았다.** `ocs state-dir`로 정할 수 있다(`agents/designer.md:20`). 커밋 메시지는 리드가 쓴다(`lead.md:3`)(Claude).

### explain

1. **명령이 틀렸다.** `gh pr list --search <sha>`는 기본이 열린 PR만 찾는다. 그래서 `--state merged`나 `--state all`이 필요하다(Claude가 `gh pr list --help`로 확인). `gh pr view`에는 PR 번호 인자가 빠졌다.
2. **인라인 리뷰 코멘트가 빠졌다.** `gh pr view --comments`는 인라인 리뷰 코멘트를 보여 주지 않을 수 있다. 그것은 `gh api repos/{owner}/{repo}/pulls/<n>/comments`로 가져온다. 다만 Claude도 기억에 기댄 말이라 확인하지 않았다.
3. **이전 세션 기록에 범위 규칙이 없다.** 출처 `recall`의 "다른 프로젝트의 transcript는 요청 없이 읽지 않는다"(`P/recall/SKILL.md:18`)가 빠졌다(두 평가자).
4. **"지금 어떻게 동작하나"와 "왜"가 섞인 질문의 권한을 정하지 않았다.** 과거 결정은 기록이, 지금 동작은 코드가 이긴다고 적어야 한다(codex). diagnose와의 경계도 없다. 지금 실패하는 것은 diagnose, 그 이력은 explain이다(Claude).
5. **멈춤 규칙이 출처와 어긋난다.** "범위를 넓히지 않는다"는 출처 `why`의 "기록이 얇으면 다른 출처도 본다"와 부딪힌다. 예를 들어 상위 라이브러리의 changelog 같은 출처를 막게 된다(Claude).
6. **squash 병합을 다루지 않았다.** squash 병합 리포에서는 이유가 PR 본문에 있다. 그런데 초안의 순서(커밋 다음 PR)는 한 줄짜리 squash 메시지에서 멈추기 쉽다(Claude).
7. **"누가 하나"가 없다.** 긴 `git show`와 PR 읽기가 리드 컨텍스트에 쌓인다. `kein:explore` 같은 읽기 전용 레인에 맡길 수 있다(Claude).
8. **"코드는 지금 무엇을 하는지만 말한다"는 과장이다.** 주석, 이름, 테스트가 의도를 담을 수 있다(codex).

### 둘 다

- **호출 방식을 정하지 않은 채 열어 두었다**(codex). 머지 전에 정하고 트리거를 좁혀야 한다.
- **본문 언어.** 배포 스킬은 대부분 영어가 원문이다. `research`만 한국어 선례다. 오너가 정할 일이다(Claude).

## 리드의 정리 (의견)

두 평가가 같은 쪽을 가리킨 것을 먼저 본다.

1. **diagnose는 초안 결함을 고쳐 넣는다.** 모델 호출로 두고, 트리거는 좁히고, eval로 잰다.
2. **검증 스킬은 새로 초안을 쓴다.** 사용자 호출로 둔다.
3. **hillclimb는 숫자 검증 체크리스트를 reference로 먼저 둔다.** diagnose의 성능 경로와 execute의 검증이 그것을 가리킨다. 루프는 git과 execute를 지나는 경로를 설계한 뒤에 본다.

갈린 셋은 오너가 정할 일이다.
- **prototype:** 로직·실험 갈래만 둘지, UI까지 둘지.
- **architecture:** 조사 스킬로 둘지, 일부를 reference로만 둘지.
- **explain:** 누가 부르게 할지.

triage는 두 평가 모두 가장 아래였다.
