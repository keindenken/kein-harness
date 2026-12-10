# execute와 ralplan의 리뷰는 필요한 일을 했나: 전수조사 1회차

Date: 2026-12-11

기준: 하네스 dev, Claude Code 2.1.341. 대상은 2026-08 이후 이 기기의 실사용 transcript다. 하네스 개발 세션과 eval 세션은 뺐다. 파일은 고치지 않았다.

## 질문과 방법

**질문.** execute와 ralplan의 리뷰 레인이, 다른 어떤 단계도 하지 않았을 일을 했는가. `.agents/docs/research/261210-unhobbling.md`의 측정 1에서 리뷰 계열이 실사용 디스패치의 73%를 차지한다는 것이 나왔고, 그 비용이 어디서 값을 하는지 보려는 것이다. 오너는 이 질문을 주기적으로 확인할 사안으로 정했다.

**방법.** `dev/kein-dev review-census`로 뽑고, 덩어리마다 sonnet 에이전트 하나가 분류한 뒤, 코드로 집계했다.

1. `extract`가 transcript를 런 단위 타임라인으로 바꾼다. 각 리뷰 레인에는 다음이 담긴다.
   - 리뷰어가 `ocs state … file-report`로 제출한 JSON 전체
   - 마지막 메시지
   - 실행한 프로그램 목록
   - 그 뒤의 worker 보고, 리드의 상태 명령, 수정 요청
2. 덩어리 55개를 sonnet 에이전트 55개가 `dev/review-census/brief.md`를 따라 분류했다. 에이전트는 지적마다 다음 필드만 기록했다.
   - `severity`
   - `prior`: 이 배치 이전에 이미 나온 지적인가
   - `outcome`: fixed / carried / disputed / dropped / unclear
   - `substance`
   - `method`: ran / read
3. 라벨은 `tally`가 이 필드에서 계산했다. 에이전트가 라벨을 쓰지 않으므로 덩어리 사이에 같은 규칙이 적용된다.

데이터는 `/Users/kein/Documents/workspace/data/review-census-261210-v3/`에 있다. 프로젝트 내용이 들어 있어 리포 밖에 둔다. 집계 출력은 같은 폴더의 `tally.txt`다.

**규모.** 세션 41개, 리뷰가 있는 런 142개(execute 92, ralplan 54), 리뷰 레인 2,287개를 2,287개 모두 분류했다.

**이 회차까지 걸린 것.** 추출기는 리뷰를 세 번 받았다. 1회차 분류(51개 에이전트)는 두 가지 문제로 폐기했다.

- 추출 결함으로 최근 리뷰의 지적 내용이 비어 있었다.
- "리드가 수용했다"를 판정 기준으로 썼는데, ralplan의 `block`이 라운드 보고를 통째로 넘기는 구조라서 이 기준이 거의 자동으로 성립했다.

## 결과

**"잡았다"(caught)의 정의.** 그 레인이 처음 낸 blocking/major 지적이고(`prior` false), 이후 산출물이 실제로 바뀐 것(`outcome` fixed)이다.

| 단계 | 레인 | caught 레인 | 레인당 새 major 수정 | clean | carried 레인 |
|---|---|---|---|---|---|
| execute task-review | 734 | 392 (53%) | 0.88 | 92 (13%) | 31 |
| execute re-review | 449 | 197 (44%) | 0.70 | 44 | 27 |
| execute final-audit | 432 | 149 (34%) | 0.49 | 44 | 63 |
| execute reconfirm | 225 | 17 (8%) | 0.10 | 130 (58%) | 13 |
| ralplan round 1 | 105 | 103 (98%) | 5.44 | 0 | 0 |
| ralplan round 2 | 91 | 91 (100%) | 4.64 | 0 | 0 |
| ralplan round 3 | 61 | 61 (100%) | 3.44 | 0 | 0 |
| ralplan round 4 | 43 | 43 (100%) | 3.58 | 0 | 0 |
| ralplan round 5+ | 69 | 56 (81%) | 3.00 | 4 | 8 |

ralplan 54개 런의 라운드 수 분포는 다음과 같다.

| 라운드 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| 런 수 | 8 | 15 | 9 | 2 | 14 | 1 | 2 | 2 | 1 |

**major 지적의 결말.** 새 blocking/major 지적 2,953개 가운데 fixed가 2,820개(95%), carried가 110개다. disputed는 5개, dropped는 9개에 그친다. 리드가 리뷰어의 major 지적을 반박하는 일은 거의 없다.

**무엇을 잡았나(execute).**

- task-review는 test-oracle 200개, behavior 168개, evidence 146개를 잡았다.
- re-review는 behavior 108개, test-oracle 98개, evidence 63개를 잡았다.
- final-audit은 behavior 50개, evidence 48개, process 46개를 잡았다. 앞의 두 겹이 지나간 뒤에도 동작 결함과 완료 증거 문제가 남아 있다는 뜻이다.

**무엇을 잡았나(ralplan).** 모든 라운드에서 plan-logic이 절반을 넘고 test-oracle이 그다음이다.

**실행해서 찾았나, 읽어서 찾았나.** execute에서 잡은 major 가운데 리뷰어가 프로그램을 실행해 찾은 비중은 다음과 같다.

| 단계 | 실행으로 찾은 비중 |
|---|---|
| task-review | 37% |
| re-review | 47% |
| final-audit | 33% |

수정을 확인하는 re-review에서 실행의 몫이 가장 크다. ralplan은 대부분 읽어서 찾는다.

**역할별 caught 비율.**

| 역할 | caught 비율 | 비고 |
|---|---|---|
| architect | 76% | |
| critic | 70% | |
| code-reviewer | 46% | |
| verifier | 25% | clean이 39%로 가장 높다 |

## 읽는 법

1. **execute의 태스크별 리뷰는 할 일을 한다.** 첫 리뷰 레인의 절반이 고쳐질 major 결함을 새로 찾는다. 그 결함은 동작, 테스트 오라클, 완료 증거에 걸쳐 있다. 수정 뒤 re-review도 44%가 다시 새 major를 찾는다. 수정이 한 번에 끝나지 않는 일이 흔하다는 뜻이다.
2. **final audit도 앞 단계가 지운 것만 다시 보는 게 아니다.** 두 겹을 지나온 뒤에도 레인의 34%가 새 major를 찾는다. 지금 데이터로는 태스크별 리뷰와 final audit 가운데 하나가 다른 하나를 대신한다는 근거가 나오지 않는다. 다만 이것은 두 단계가 다 있는 상태에서 각자 무엇을 찾았는지만 보여 준다. 한쪽을 뺐을 때 다른 쪽이 그것까지 잡았을지는 이 조사가 판정하지 않았다.
3. **reconfirm은 거의 아무것도 찾지 않는다.** 레인의 58%가 clean이고 caught는 8%다. 레인당 새 major 수정은 0.10개로 다른 단계보다 한 자릿수 낮다. execute에서 가장 먼저 줄여 볼 후보다. 예를 들어 amend가 수락된 태스크의 완료 조건을 건드릴 때만 돌게 할 수 있다.
4. **verifier도 수확이 적다.** 39%가 clean이고 25%만 caught다. 같은 단계의 code-reviewer(46%)보다 낮다.
5. **ralplan의 플랜 리뷰는 수렴하지 않는다.** 레인당 새 major 지적이 라운드 1의 5.4개에서 라운드 3에 3.4개까지 줄지만, 그 뒤로는 3개 안팎에 머문다. 5라운드 이상 간 런이 20개다. 런을 끝낸 것은 지적이 바닥나서가 아니라 상한과 오너였다. 다만 둘 중 어느 쪽인지는 이 데이터로 가릴 수 없다.
   - 후반 라운드의 지적이 실제 결함이고 플랜이 그만큼 복잡하거나 수정이 새 문제를 만든다.
   - 읽는 리뷰는 어떤 플랜에서든 지적을 만들어 낸다.

## 이 숫자가 말하지 않는 것

- **caught는 "리뷰가 변경을 만들었다"이지 "그 변경이 실제 결함을 막았다"가 아니다.** 리드는 major 지적을 거의 반박하지 않는다(disputed 5개). 그래서 지적이 맞았는지는 리드의 수용으로 걸러지지 않는다. 이 조사는 지적의 타당성을 판정하지 않았다. 이를 결론 낼 관찰은 오너가 표본을 직접 보는 것이다. 후반 ralplan 라운드, final audit, reconfirm에서 caught 지적을 20개쯤 골라 실제 결함인지 판정하면 된다.
- **ralplan의 fixed는 대부분 planner의 "반영했다" 보고에 기댄다.** 분류 에이전트들이 그렇게 적었다. planner 보고가 지적별로 반영을 확인하지 않으면 fixed는 부풀어 있을 수 있다.
- **이 기기 한 사람, 주로 descvi 한 프로젝트의 사용이다.** 배포된 플러그인의 다른 사용자는 보이지 않는다.
- **분류는 sonnet 한 번이다.** 이전 파일럿에서 haiku와 sonnet의 라벨 일치는 67%였다(구 스키마 기준). 이번 스키마로 같은 덩어리를 두 번 분류해 일치도를 잰 적은 없다.
- **잘린 텍스트가 있다.** 리뷰 본문은 16,000자, worker 보고는 3,000자, 수정 요청은 1,500자에서 잘렸다. 결말을 볼 수 없는 지적은 unclear로 갔다. 그래서 fixed는 실제보다 낮게 잡혔을 수 있다.
- **v3 추출 이후 리뷰가 찾은 결함이 있다.**
  - hand-back 뒤의 잡담이 보고를 덮어써서 worker 보고 47개를 잃었다. 이것도 fixed 쪽 근거를 줄인다.
  - heredoc으로 만든 제출 파일 7개를 잃었다.
  - 가짜 cross-vendor 레인 2개, 중복 2개, 여러 태스크가 한 레인으로 합쳐진 경우 3개가 있다.

  모두 합쳐 레인의 1% 미만이다. 도구는 다음 회차를 위해 고쳤다.

## 다음 단계 후보

- **오너 표본 판정.** 이 조사의 결론을 가장 크게 바꿀 수 있는 관찰이다. 비용은 오너의 시간이다.
- **reconfirm을 조건부로.** 근거는 위 3번이다. execute 스킬 변경이므로 `/kein:deliberate`와 리뷰를 거친다.
- **ralplan 수렴 확인.** 후반 라운드의 지적이 직전 수정이 만든 것인지, 처음부터 있던 것인지 런 몇 개에서 따라가 본다.

## 다시 돌리는 법

```sh
dev/kein-dev review-census extract --out <새 빈 폴더> --since <YYYY-MM-DD> --chunk-kb 900
dev/kein-dev review-census briefs <폴더>
# 덩어리마다 에이전트 하나: "Follow the brief in <폴더>/briefs/cNN.md exactly."
#   sonnet 기준, 동시 20개 상한 안에서 순서대로 띄운다.
dev/kein-dev review-census tally <폴더>
```

1회차 규모는 sonnet 55개, 덩어리당 약 6분이었다. `--since`로 지난 회차 이후의 세션만 뽑으면 그만큼 줄어든다. 다만 `--since`는 파일 수정 시각으로 거르므로, 나중에 이어 쓴 오래된 세션은 그 세션의 옛 런까지 함께 들어온다.
