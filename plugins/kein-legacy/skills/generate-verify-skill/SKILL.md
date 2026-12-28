---
name: generate-verify-skill
description: Use to generate a project-local `verify-<app>` skill that launches this repository's app and drives it the way a user does, proves that skill by running it once, and later to audit it with `maintain`.
argument-hint: "[maintain] [<app>]"
disable-model-invocation: true
---

# 앱 검증 스킬 생성

진지한 프로젝트에는 실제 앱을 띄우고, 사용자처럼 기능을 쓰고, 증거를 남기는 스크립트화된 방법이 있어야 한다.
이 스킬은 그것을 프로젝트 로컬 스킬 `.claude/skills/verify-<app>/`로 만들고(create), 이미 있는 것을 점검한다(maintain).
`<app>`은 인자로 받고, 없으면 저장소가 말하는 앱 이름이다.

만든 스킬을 읽는 쪽은 사람이 아니라, 작업 중간에 이 앱을 처음 보는 에이전트다.
그 에이전트는 이 대화를 보지 못하니, 스킬에는 그 에이전트가 행동하는 데 필요한 것만 있고 그 에이전트가 모르는 말은 없어야 한다.

## 모드

사용자는 모드 이름보다 "이 앱 검증 스킬 만들어 줘"처럼 말로 부른다.
when이 인자 형태와 말로 부른 형태를 함께 담는다.

| 모드 | when | action |
|---|---|---|
| create | 인자가 없거나 앱 이름만 있다. "이 앱 검증 스킬 만들어 줘", "앱을 띄워 보고 증명하는 스킬이 필요해" | 저장소를 읽고 스킬을 쓰고 기능 지도를 심고 하나를 몰아 증명한다. [create.md](references/create.md) |
| maintain `[<app>]` | `maintain`. "verify 스킬이 낡았다", "검증 스킬 점검해 줘", 앱이 크게 바뀐 뒤 | 기능 지도를 소스로 읽고 라이브로 몰아 낡음을 고친다. [maintain.md](references/maintain.md) |
| create, 대상이 git이 아니거나 커밋이 없다 | "git 없는 디렉터리인데" | `evidence-loc.sh`가 가른다. 무시 확인과 `.gitignore`는 건너뛰고, 증명 상태의 기준은 `git 아님`이나 `커밋 없음`이다. [create.md](references/create.md) 2단계 |
| create, 체크아웃이 빌드되거나 뜨지 않는다 | | 고치지 않는다. 무엇이 어떻게 실패했는지 보고하고 멈춘다. 예외는 [create.md](references/create.md) 1단계 |
| create나 maintain, `.claude/skills/` 쓰기가 거절된다 | `acceptEdits` 모드 | 다른 경로로 돌려 쓰거나 권한을 우회하지 않는다. 거절된 경로와 이유를 보고하고 멈춘다 |
| maintain, 대상 검증 스킬이 없다 | 후보가 없다 | 멈추고 create를 가리킨다. 대상을 지어내지 않는다 |
| create, 몰 수 없는 표면 | 라이브러리만 있는 저장소, 기기 연결이 필요한 모바일 앱 | 몰 하네스가 이미 있지 않으면 만들지 않는다. Launch와 Drive를 쓸 수 없다고 보고한다 |
| 실행 방법만 원한다 | "어떻게 띄우는지만 스킬로" | 이 스킬은 증명까지 만든다. 실행 방법만이면 내장 `/run-skill-generator`가 있다고 알린다 |

모드를 정했으면 그 reference를 먼저 읽는다.

## 역할과 쓰기 범위

역할은 이 절 한 곳에서만 정한다. 다른 파일은 여기를 따른다.

| 일 | 맡는 쪽 |
|---|---|
| 저장소 읽기, 관문 확인, 사용자에게 보고 | 리드. 범위가 크면 표면, 실행법, 구동법을 읽기 전용 검색 워커(Claude Code 내장 `Explore`)에게 나눠 맡긴다. 병렬로 덮는 것이 이유다 |
| 산문(스킬 본문, 기능 파일) 쓰기와 고치기, create와 maintain 모두 | 리드가 쓰거나 `kein-legacy:writer`에게 맡긴다 |
| 스크립트(launch, doctor, 드라이브, cleanup) | 리드나 `kein-legacy:executor`. writer는 스크립트를 쓰지 못한다 |
| 몰고 증거 잡기 | `kein-legacy:qa-tester`. 버전 관리되는 파일을 바꾸지 않고 결함을 고치지 않는다. 실패는 관찰로 보고하고, 고치는 일은 쓴 쪽으로 돌아간다 |

브리프 문안은 [briefs.md](references/briefs.md)에 있다.
워커를 띄운 뒤에는 워커의 완료 알림을 기다린다. `ScheduleWakeup`을 걸거나 이 스킬의 프롬프트를 다시 보내 기다리지 않는다. 그렇게 다시 불린 실행은 같은 일을 한 번 더 한다.
qa-tester는 자기가 만든 임시 산출물을 지우므로, 브리프가 증거 디렉터리를 산출물로 선언해 그 정리가 증거에 닿지 않게 한다.

- **쓰는 곳.** `.claude/skills/verify-<app>/`, 증거 위치 `<EVIDENCE>/`, 그 위치를 무시하는 `.gitignore` 한 줄(git 저장소일 때만), 바깥 쓰기 점검의 표지와 차이 목록, `$TMPDIR` 아래의 일회용 실행 디렉터리다. 테스트, CI 설정, 제품 코드는 쓰지 않는다. maintain은 검증 스킬 자신의 디렉터리만 고친다.
- **첫 쓰기 전에** 사용자에게 `.claude/skills/verify-<app>/`에 쓴다고 알린다.
- **git.** 이 스킬과 그 워커는 커밋하지 않고 만든 파일을 보고한다. 커밋은 사용자나 이 저장소의 지침이 허락할 때 리드가 한다.

## 관문

관문은 권고가 아니라 "이 조건이 안 되면 다음으로 가지 않는다"이다.

- **관문 A, 몰기 전에 읽는다.** 몰기가 기대는 지도를 그 지도를 쓴 쪽이 아닌 눈이 대조하도록, 읽기 전용 검색 워커(Claude Code 내장 `Explore`) 하나가 SKILL.md와 `features/README.md`의 명령, 선택자, 라우트, 환경 변수, 파일 경로를 소스와 대조하고, 몰 기능의 입구를 소스에서 모두 찾아 지도와 맞춘다. 증명하지 않을 기능 파일은 몰기가 기대지 않으므로 리드가 직접 같은 대조를 한다. **대조 결과가 돌아와 어긋난 곳을 고친 뒤에만 `kein-legacy:qa-tester`를 띄운다.** 그 워커가 실패하거나 빈손이면 다시 띄우거나 멈추고 보고한다. 리드가 직접 읽은 것으로 대신하지 않고, 둘을 같은 메시지에 띄우지 않는다. 동시에 띄우면 어긋난 스킬을 몰고 최종 보고가 점검보다 앞선다.
- **관문 B, 돌아온 뒤 리드가 확인한다.** `증명됨`을 적으려면 리드가 다음을 모두 했어야 한다. 하나라도 안 했으면 `증명됨`이 아니다.
  - 증거 디렉터리 `<EVIDENCE>/<기능>/<실행 id>/`를 나열해, 정리가 끝난 뒤에도 보고된 산출물이 이름 붙인 위치에 있음을 봤다.
  - 그 실행 id가 그 기능의 드라이브 단계를 마지막으로 고친 뒤에 시작됐다.
  - 드라이브한 입구마다 산출물을 하나씩 직접 열어 읽었다. 입구 증명의 범위와 같은 처리 경로의 표기는 [feature-map.md](references/feature-map.md)의 "입구 증명 범위"다.
  - 그 기능의 입구(문서와 소스의 합집합)가 모두 몰렸거나, 같은 처리 경로로 묶였거나, `Gotchas`에 이 실행에 없는 구체적 선행 조건과 함께 몰 수 없다고 적혀 있음을 지도와 증거에서 대조했다.
  - 바깥 쓰기 점검의 차이와 인스턴스 `TMPDIR`에 남은 항목 목록을 봤고, 남은 항목을 처리하거나 보고했다.

  그러면 색인을 `증명됨 ... 실행: <실행 id> 증거: <리드가 연 파일 이름>`으로 바꾼다. 진짜 대상 대신 대역에서 증명했다면(작성자의 데워진 머신도 대역이다), 대역이 해 준 설정 단계 중 진짜 대상은 해 주지 않을 것을 모두 보고한다. 그 단계는 진짜 대상에서 한 번 돌기 전까지 검증되지 않았다.
- **관문 C, 고치면 다시 몬다.** `증명됨`인 기능을 몰고, 증거를 잡고, 정리하는 데 쓰이는 것을 고쳤으면 문구만 바꿨어도 그 기능은 즉시 `재증명 필요 (<무엇을 고쳤는가>)`로 떨어진다. 입구를 `Gotchas`의 몰 수 없는 입구로 옮기는 것도 포함한다. 범위는 이렇다.
  - **모든 기능이 떨어진다.** Launch, Doctor, Cleanup, Evidence 섹션을 고쳤을 때, 그리고 `sidefx.sh`, `cleanup-guard.sh`, launch, doctor, cleanup 스크립트를 고쳤을 때.
  - **기능 파일을 고쳤으면 그 기능만** 떨어진다(`How to get to it`, `Preconditions`, `Driving it with`). Drive 섹션의 산문 한 줄만 고쳤으면 그 줄을 쓰는 기능만 떨어지고, 리드가 어느 기능인지 가려 보고에 적는다.
  - **스크립트를 고쳤으면(위 공용 스크립트가 아니면) 그 스크립트를 이름으로 든 기능 파일의 기능이 모두** 떨어진다. 리드가 `grep -l <스크립트 이름> features/*.md`의 결과를 보고에 적는다.
  - 쓰는지 모르겠으면 떨어뜨린다.

  같은 기능을 다시 몰고 관문 B를 다시 통과해야 돌아온다. 몰거나 증거를 잡거나 정리하는 데 쓰이지 않는 곳(`Sub-features`, `Gotchas`의 설명)을 고친 것은 걸리지 않는다. 떨어진 기능은 보고에 반드시 적는다.

## 바깥 쓰기 점검

앱이 자기 데이터 디렉터리 밖에 남기는 파일은 점검이 필수다.
표지는 실행마다 Launch 바로 앞에 한 번 만든다(실행 디렉터리가 먼저 있어야 한다).
정리는 이 순서다. 인스턴스를 내리고(`stop`), 차이를 내고(`after`), 그 목록을 증거 위치에 남긴 뒤, 지울 것을 지운다(`rm`). 내린 뒤에도 남아 있는 항목이 앱 결함 후보다.
`cleanup-guard.sh`는 표지가 있는데 `after` 결과가 없으면 `rm`을 거절한다.
스크립트(`sidefx.sh`)와 규칙은 [side-effects.md](references/side-effects.md)다.

## 리드 자신의 시험

이 규칙은 생성되는 스킬만이 아니라 이 스킬을 돌리는 리드와 워커에게도 같다. 생성한 스크립트를 고쳐 가며 되풀이해 돌릴 때, 임시 탐침을 던질 때, 실패한 시도를 치울 때 모두 걸린다.

- 증거 디렉터리는 `rm -rf`로도, 어떤 정리 명령으로도 지우지 않는다. 치우고 싶은 것은 일회용 실행 디렉터리와 그 안의 임시 상태다.
- 프로세스는 이름이나 패턴(`pkill -f`, `killall`)으로 죽이지 않는다. 자기가 띄운 것을 pid로 내린다. 도우미가 없거나 고장 났으면 pid를 기록한 파일에서 읽는다. `cleanup-guard.sh stop`이 그 일을 한다.
- 임시 메모(인스턴스 경로, 포트)는 `/tmp` 밑의 고정 이름 파일이 아니라 그 시험의 일회용 실행 디렉터리에 둔다. 셸 변수는 Bash 호출 사이에 살아남지 않는다.
- 되풀이할 때마다 바깥 쓰기 점검의 차이를 본다. 리드의 탐침도 임시 디렉터리에 파일을 남긴다.

## 스크립트와 템플릿

리드가 직접 부르는 스크립트는 `scripts/`에 있고, 생성되는 스킬이 자기 `scripts/`로 복사해 가는 것은 `templates/`에 있다.
생성되는 스킬은 kein이 없는 동료와 CI에서도 돌아야 하므로 `ocs`나 kein 명령을 부르지 않는다. 그래서 복사한다.

`${CLAUDE_SKILL_DIR}`는 이 SKILL.md에서만 치환된다. reference 파일을 Read로 열면 글자 그대로 온다. 그래서 스크립트 호출 줄은 모두 여기에 두고, reference는 "SKILL.md의 <스크립트> 호출 줄로"라고만 쓴다.

```sh
sh "${CLAUDE_SKILL_DIR}/scripts/evidence-loc.sh" <후보 경로>                       # 증거 위치 판정, 읽기만 한다 (create 2단계, maintain 실행 메모)
sh "${CLAUDE_SKILL_DIR}/templates/stale.sh" --mark [--exclude <증거 위치>] <증거 디렉터리>/run-start [<경로>...]   # 증명 실행이 Launch 전에 부른다. run-start와 파일 목록(run-start.files)을 남긴다
sh "${CLAUDE_SKILL_DIR}/templates/stale.sh" <증거 디렉터리>/run-start                       # maintain 사전 점검. 그 뒤 바뀌거나 생기거나 사라진 파일을 낸다. 없으면 종료 0
sh "${CLAUDE_SKILL_DIR}/scripts/evidence-loc.sh" <후보 경로> --add-ignore          # 무시되지 않으면 .gitignore에 한 줄 더하고 다시 확인한다
sh "${CLAUDE_SKILL_DIR}/templates/cleanup-guard.sh" new <app>                       # 일회용 실행 디렉터리를 만들고 .verify-run 표시를 넣고 경로를 출력한다
sh "${CLAUDE_SKILL_DIR}/templates/sidefx.sh" mark <실행 디렉터리> [<이름>]         # 바깥 쓰기 점검 표지, Launch 바로 앞에서 한 번
sh "${CLAUDE_SKILL_DIR}/templates/sidefx.sh" after <실행 디렉터리> [-m <이름>] <위치>...   # 차이, 인스턴스를 내린 뒤 지우기 앞
sh "${CLAUDE_SKILL_DIR}/templates/cleanup-guard.sh" check <실행 디렉터리> <증거 위치>     # 정리 가드. 증거 위치는 아직 없어도 된다
sh "${CLAUDE_SKILL_DIR}/templates/cleanup-guard.sh" rm <실행 디렉터리> <증거 위치> <경로>...
sh "${CLAUDE_SKILL_DIR}/templates/cleanup-guard.sh" stop <pid 파일>
# 생성되는 스킬로 복사한다 (create 3단계, maintain에서 점검이 없는 옛 스킬에 더할 때). 대상은 .claude/skills/verify-<app>/scripts/
mkdir -p .claude/skills/verify-<app>/scripts && cp "${CLAUDE_SKILL_DIR}/templates/sidefx.sh" "${CLAUDE_SKILL_DIR}/templates/cleanup-guard.sh" "${CLAUDE_SKILL_DIR}/templates/stale.sh" .claude/skills/verify-<app>/scripts/
```

`sidefx.sh`와 `cleanup-guard.sh`는 리드 자신의 시험에서도 이 호출 줄 그대로 쓴다.
복사한 스크립트는 `sh <경로>`로 부르고, 생성되는 스킬 본문의 호출 줄은 저장소 루트에서 부르는 상대 경로다.

| 파일 | 쓰임 |
|---|---|
| [create.md](references/create.md) | create 절차 |
| [skill-sections.md](references/skill-sections.md) | 생성되는 SKILL.md의 섹션별 내용 기준 |
| [feature-map.md](references/feature-map.md) | 기능 지도와 증명 상태 값 |
| [side-effects.md](references/side-effects.md) | 바깥 쓰기 점검 규칙 |
| [briefs.md](references/briefs.md) | qa-tester, 검색 워커, writer 브리프 |
| [maintain.md](references/maintain.md) | maintain 절차 |
| `templates/verify-skill.md`, `features-README.md`, `feature.md`, `create-report.md` | 복사해서 채우는 뼈대 |
