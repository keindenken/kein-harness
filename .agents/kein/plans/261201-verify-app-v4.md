# verify-app v4: generate-verify-skill로 재구성

상태: **2026-12-01 구현됨, 작업 트리에 있고 커밋하지 않았다.** v3(`261130-verify-app-draft-v3.md`, 그 파일은 그대로 둔다)의 본문을 `plugin/skills/`에 그대로 들였던 것을, 오너의 review 스킬 검토 기준에 맞춰 다시 짰다. 동작을 바꾸는 규칙은 하나도 느슨하게 하지 않았다(아래 "v3 → v4 위치"). 이름은 오너 결정으로 `verify-app`에서 `generate-verify-skill`로 바뀌었다. 생성되는 스킬은 `verify-<app>` 그대로다.

## 오너 결정 (2026-12-01)

1. 이 스킬의 이름을 `generate-verify-skill`로 바꾼다. 디렉터리를 `mv`로 옮겼고(git 아님), `name:`과 모든 자기 참조(`/kein:generate-verify-skill`, 생성되는 스킬의 "낡았으면 … maintain" 문장, maintain의 실행 메모 디렉터리 `runs/generate-verify-skill/`)를 바꿨다. `plugin/hooks/spawn-guard.py`의 `DISPATCHING_SKILLS`는 리드가 바꾼다(아직 `verify-app`이 들어 있다).
2. `.gitignore`: "한 줄을 더하고, `check-ignore`로 다시 확인하고, 보고한다"로 확정. 열린 점에서 뺐다.
3. 깨진 체크아웃: 고치지 않고 보고하고 멈춘다. 확정.
4. 산문을 누가 쓰나: "리드가 쓰거나 `kein:writer`에게 맡긴다". maintain도 같게 맞췄다. 두 본문이 다르던 문제(v3의 D6)가 닫혔다.
5. qa-tester의 증거 예외: 역할 파일을 고치지 않고 브리프 문장만 둔다. 첫 실제 증명에서 qa-tester가 증거를 지우지 않았는지 확인하는 일은 열린 점에 남긴다.
6. 입구 증명 범위를 좁힌 리드 판단(주 입구 전체, 나머지는 대표 동작 하나, 같은 처리 경로는 하나만)을 승인했다. "오너 검토" 표시를 뗐다.
7. 내장 `/run-skill-generator`와의 이름 문제: 위 1번으로 정리됐다. 생성되는 스킬은 `verify-<app>`이고, 경계 표(내장 생성기와의 차이)는 v3 계획 문서에 그대로 있다. 스킬 본문에서는 비교 문단을 빼고 "실행 방법만 원하면 내장 생성기를 알린다"는 한 줄만 남겼다.

## 구조

```text
plugin/skills/generate-verify-skill/
  SKILL.md                      모드 표, 역할과 쓰기 범위, 관문 A/B/C, 바깥 쓰기 점검, 리드 자신의 시험
  references/
    create.md                   create 절차 1~6
    maintain.md                 maintain 절차
    skill-sections.md           생성되는 SKILL.md의 섹션별 내용 기준
    feature-map.md              기능 지도, 증명 상태 값, 증명 규칙
    side-effects.md             바깥 쓰기 점검 규칙
    briefs.md                   qa-tester, explore, writer 브리프 블록
    feature-map-example/        다른 워커가 복원함(이 작업은 만들지 않았다). 이동 뒤 경로에서 3 파일이 있음을 확인했다
  scripts/
    evidence-loc.sh             증거 위치 판정 (리드가 부른다)
  templates/
    sidefx.sh                   바깥 쓰기 점검 (생성되는 스킬로 복사, 리드도 부른다)
    cleanup-guard.sh            정리 가드 (생성되는 스킬로 복사)
    verify-skill.md             생성되는 SKILL.md 뼈대
    features-README.md          기능 지도 색인 뼈대
    feature.md                  기능 파일 뼈대
    create-report.md            create 결과 형식
```

줄 수와 바이트(이전은 v3 본문, 이후는 이 작업의 결과):

| 파일 | 이전 줄 | 이전 바이트 | 이후 줄 | 이후 바이트 |
|---|---|---|---|---|
| SKILL.md | 176 | 32791 | 102 | 10547 |
| references/maintain.md | 71 | 14147 | 78 | 11336 |
| 새 references 5개(create, skill-sections, feature-map, side-effects, briefs) | | | 248 | 28,… 아래 합계 |
| templates/*.md 4개 | | | 134 | 6908 |
| scripts, templates의 `.sh` 3개 | | | 223 | |

md 합계(SKILL, references 6개, templates 4개)는 56,891바이트로, v3의 두 파일 합계 46,938바이트보다 길다. 늘어난 것은 복사해 쓰는 것으로 옮겨진 부분(브리프 블록, 결과 형식, 지도와 생성 스킬의 뼈대)과 스크립트 호출 설명이다. 매번 리드가 읽는 SKILL.md 자체는 32.8KB에서 10.5KB로 줄었고, 모드별 상세는 그 모드가 열 때만 읽는다. 줄 수는 "한 문장 한 줄"로 바뀌어 일부 늘었다.

## 스크립트와 템플릿 선택

| 대상 | 선택 | 이유 |
|---|---|---|
| 증거 위치 판정 | `scripts/evidence-loc.sh`, 리드가 `sh "${CLAUDE_SKILL_DIR}/scripts/..."`로 부른다 | create 때 리드만 쓰고 생성되는 스킬은 쓰지 않는다. `git check-ignore` 종료 코드 0/1/128, git 상태 셋, 제외 디렉터리, `.gitignore` 추가 뒤 재확인과 실패 시 원복을 한 곳에 묶었다. 기본은 읽기만 하고 `--add-ignore`를 줘야 쓴다 |
| 바깥 쓰기 점검 | `templates/sidefx.sh`, 생성되는 스킬의 `scripts/`로 복사 | 생성되는 스킬은 kein 없는 동료와 CI에서도 돌아야 하므로 kein 경로를 부를 수 없다. 리드 자신의 시험은 템플릿을 그대로 `${CLAUDE_SKILL_DIR}/templates/sidefx.sh`로 부른다 |
| 정리 가드 | `templates/cleanup-guard.sh`, 같은 방식 | 같은 이유. `new`(실행 디렉터리와 `.verify-run` 표시), `check`(표시 없음과 `$HOME` 등 거절, 표지가 있는데 `after` 결과가 없으면 거절, 증거가 실행 디렉터리 안이면 거절), `rm`(실행 디렉터리 안의 것만, 증거와 겹치면 거절), `stop`(pid 파일의 pid만) |
| 브리프, 결과 형식, 뼈대 | 파일로 두고 리드가 복사 | 매번 산문으로 다시 만들지 않게 했다 |

`${CLAUDE_SKILL_DIR}`는 SKILL.md로 읽힌 내용에서만 치환되고 Read로 연 reference에서는 글자 그대로 온다(코디네이터가 전한 진단 리뷰의 발견). 그래서 스크립트 호출 줄과 템플릿 복사 줄은 모두 SKILL.md "스크립트와 템플릿"에 두고, reference는 "SKILL.md의 <스크립트> 호출 줄로"라고만 쓴다. 복사 줄은 스크래치에서 직접 돌려 두 파일이 대상에 복사됨을 확인했다.

launch, doctor, 드라이브, cleanup 스크립트는 앱마다 다르므로 번들하지 않고, 리드나 executor가 쓴다. 호출 줄은 뼈대에 있다.

## v3 → v4 위치

v3 SKILL.md의 규칙.

| v3 규칙 | v4 위치 |
|---|---|
| 목적, 독자는 대화를 보지 못하는 에이전트 | SKILL.md 도입 |
| `maintain` 인자면 maintain.md | SKILL.md 모드 표 |
| 내장 `/run-skill-generator`와의 비교 문단과 "실행 방법만이면 권한다" | 비교 문단은 잘랐다(다른 도구에 대한 곁말, 경계 표는 v3 계획 문서에 있다). 권고 한 줄만 모드 표의 "실행 방법만 원한다" 행 |
| 권한: acceptEdits가 쓰기를 거절한 관찰, 우회하지 않고 보고하고 멈춤 | 모드 표의 쓰기 거절 행. "한 headless 시험에서 관찰했다"는 단서는 모드 표에서 뺐고 열린 점에 둔다 |
| 첫 쓰기 전에 경로를 알린다 | SKILL.md 역할과 쓰기 범위 |
| 누가 하나: 읽기, 산문, 스크립트, 증명 실행, 쓰는 범위 | SKILL.md 역할표와 쓰기 범위. 산문은 결정 4로 통일 |
| qa-tester는 지우므로 브리프가 증거를 산출물로 선언 | SKILL.md 역할 절, briefs.md |
| 리드 자신의 시험 네 규칙 | SKILL.md 같은 이름 절. 프로세스 정리는 `cleanup-guard.sh stop`을 가리킨다 |
| 1단계 표면과 입구(합집합, 몰 수 없는 이유 기준, 주 입구, 입구별 차이) | create.md 1단계 |
| 1단계 실행, 구동, 관찰, 바깥 쓰기, 격리 | create.md 1단계 |
| 깨진 체크아웃은 보고하고 멈춤, 무관한 빠진 자산 예외 | create.md 1단계 끝, 모드 표 |
| 2단계 증거 위치: fingerprint 이유, 후보 선택, 제외 디렉터리 | create.md 2단계, 제외 목록은 `evidence-loc.sh` |
| git 상태 셋, `check-ignore` 0/1/128, 줄 추가와 재확인과 원복, 커밋 안 함 | `evidence-loc.sh`와 create.md 2단계 |
| 저장소가 아니면 무시 확인과 `.gitignore`를 쓰지 않고 보고, 나중 init 경고 | `evidence-loc.sh`의 reason, create.md 2단계, create-report.md 8번 |
| 정한 경로를 Evidence에 글자 그대로, 생성 스킬은 kein 명령을 부르지 않음 | create.md 2단계 3, SKILL.md 스크립트와 템플릿 |
| frontmatter 규칙(한 줄 description, name, 모델 호출, `run`의 grep) | skill-sections.md frontmatter, 뼈대 |
| 본문 첫머리 낡음 문장 | 뼈대, skill-sections.md |
| Launch 규칙 전부 | skill-sections.md Launch. 표지 호출은 뼈대에도 있다 |
| Doctor, Drive | skill-sections.md |
| Evidence 기준(실사용자 경로, 부작용, dry-run 관찰, 자격 증명 제거) | skill-sections.md Evidence |
| 바깥 쓰기 점검(대상, 표지 시점, find -H, 한계, 홈 루트, glob 금지, after는 Cleanup 전, 읽는 법, 지우기) | side-effects.md와 `sidefx.sh`. 홈 루트 거절과 실행 디렉터리 제외는 스크립트가 지킨다. 순서는 `cleanup-guard.sh check`가 강제한다 |
| Cleanup(건너뛰지 않음, 표지 없으면 after 생략, 증거 불삭제, 확실한 것만 삭제) | skill-sections.md Cleanup, `cleanup-guard.sh rm` |
| Helpers(실행 가능, 상태는 파일, 고정 이름 금지, 도우미 하나) | skill-sections.md Helpers, 뼈대 |
| 몰 수 없는 표면은 하네스를 만들지 않음 | 모드 표 |
| 3단계 지도 구성, 예시 링크와 풀리지 않을 때의 처리 | feature-map.md |
| 증명 상태 넷과 `<기준>` | feature-map.md 증명 상태 |
| 기능 파일 모양(H1, 문단, H2 넷, 입구별 차이, 같은 처리 경로, 몰 수 없는 입구) | feature-map.md, templates/feature.md |
| 시드 선행 조건 없으면 실패 보고, `증명됨` 조건 | feature-map.md 증명 규칙 |
| 관문 A | SKILL.md 관문 A, briefs.md |
| 하나를 몬다, 입구 범위, 증거 경로 | create.md 5단계, feature-map.md 증명 규칙 |
| qa-tester 브리프 네 항목 | briefs.md "qa-tester: 증명 실행" |
| 실패는 관찰, 고치고 cleanup 후 재시도 | create.md 5단계 3 |
| 관문 B, 대역 문단 | SKILL.md 관문 B |
| 관문 C | SKILL.md 관문 C, create.md 5단계 4 |
| 결과 형식 | templates/create-report.md |
| 5단계 maintain 안내 | create.md 6단계 |
| 충돌: qa-tester | SKILL.md 역할 절 |
| 충돌: execute 리뷰 계약의 확신 단계 5 | 잘랐다. 다른 스킬에 대한 곁말이고 이 스킬의 행동을 바꾸지 않는다 |
| 충돌: git은 커밋하지 않음 | SKILL.md 역할과 쓰기 범위 |

v3 maintain.md의 규칙.

| v3 규칙 | v4 위치 |
|---|---|
| 도입, 기능 단위의 엄밀함 | maintain.md 도입 |
| "리드 자신의 시험이 그대로 걸린다" | maintain.md 도입의 SKILL.md 참조로 합쳤다 |
| 결과 clean, changed, blocked | maintain.md 결과. "커밋은 허락할 때 리드가 한다"는 SKILL.md git 줄로 옮겼다 |
| 수정 범위, 의도 출처 분류 | maintain.md 수정 범위. 누가 고치나는 결정 4로 SKILL.md 역할표 |
| 두 관문 | maintain.md 관문(소스 웨이브), SKILL.md 관문 B와 C |
| 0 대상 찾기 | maintain.md 0, 모드 표 |
| 1 색인 정리 | 1 |
| 2 소스 웨이브와 반환 모양 | 2, briefs.md |
| 3 조정(합치기, 표본, 최근 변경, 묶음) | 3 |
| 4 라이브 패스(묶음 단위, 입구 범위, 세 규칙, 리드의 확인, 고치지 않고 끝까지, 낡은 doctor 실패, verified-unreachable) | 4, briefs.md의 qa-tester 묶음 브리프 |
| 바깥 쓰기 점검이 없는 옛 스킬은 하네스 공백 | 4와 `templates/` 복사로 구체화 |
| 5 분류, 재증명 | 5 |
| 6 증명 상태 쓰기, 낼지 멈출지 | 6 |
| 실행 메모 위치 판정 | 실행 메모. 판정 3에 `evidence-loc.sh`를 쓴다. 디렉터리 이름을 `runs/generate-verify-skill/`로 바꿨고, "답이 안인지는 경로를 보고 가른다"와 `CLAUDE_PROJECT_DIR`이 설정된 비-git 프로젝트에 빈 디렉터리가 남을 수 있다는 부연은 줄였다(만든다는 사실만 남겼다) |

## 시험 출력

`git init`은 hook이 거절했다(저장소 상태를 바꾸는 호출). 그래서 스크래치에 `.git/HEAD`와 `config`를 손으로 만든 "커밋 없는 저장소", 그리고 실제 저장소의 객체를 `alternates`로 빌려 HEAD가 커밋을 가리키게 한 "커밋 있는 저장소"를 만들어 시험했다. 진짜 `git init`으로 만든 저장소에서는 확인하지 못했다. 다음은 모두 스크래치에서 `sh`, `bash`, `zsh`로 돌린 결과다. macOS에서 `/tmp`는 `private/tmp`로 가는 링크다(`ls -ld /tmp`로 확인).

`evidence-loc.sh`:

- git 아님: `git=none verdict=ok`, 세 셸 모두 같다. 종료 0.
- 커밋 없음, 읽기만: `git=no-commit ignored=no verdict=stop`, 종료 2.
- 커밋 없음, `--add-ignore`: `added=yes verdict=ok`, `.gitignore`에 `/.agents/kein/verify/app/`가 생겼다. 다시 부르면 `ignored=yes added=no`.
- 하위 디렉터리에서 호출, 끝에 개행이 없는 `.gitignore`: 개행을 채우고 `/sub/.agents/verify/app/`를 더했다(zsh).
- 저장소 밖 절대 경로: `check-ignore`가 128을 내 `ignored=unknown verdict=stop`, `.gitignore`는 변하지 않았다.
- 제외 디렉터리(`dist/ev`): `verdict=stop`.
- 더한 뒤에도 무시되지 않는 경우(하위 `.gitignore`의 `!ev`): `verdict=stop`, 더한 줄이 원복됐다. `.gitignore`가 원래 없었으면 파일이 사라진다.

`sidefx.sh`:

- 표지, 새 파일(깊이 1, 2), 인스턴스 TMPDIR의 잠금 파일, 없는 위치, 실행 디렉터리를 품은 위치로 `after`: 새 파일과 `sub/deep`과 `app.lock`이 나오고, 없는 위치는 `(absent)`, 실행 디렉터리 안의 파일과 표지는 빠진다. 세 셸 같다.
- 심볼릭 링크 위치: `-H`가 든 스크립트는 3개 항목을 냈고, `-H` 없이 같은 `find`는 0줄이었다.
- `$HOME`을 위치로: 종료 2, "name the subpath". 표지 없이 `after`: 종료 3.
- 표지 직후(대기 없이) 만든 파일도 잡혔다(APFS). 다른 파일 시스템에서의 시각 해상도는 확인하지 못했다.
- 변경이 없으면 `(none)`. 처음 구현은 빈 줄을 항목으로 셌고, 시험에서 잡아 고쳤다.

`cleanup-guard.sh`:

- `check`: 표지가 없으면 0. 표지는 있고 `after` 결과가 없으면 4(`rm`도 같은 이유로 거절되고 실행 디렉터리가 그대로다). `after` 뒤에는 0. 증거가 실행 디렉터리 안이면 5.
- `rm`: 실행 디렉터리 밖(`other`), 증거 디렉터리, `..`이 든 경로는 6으로 거절되고 아무것도 지워지지 않았다. 실행 디렉터리 자체는 지워지고 증거는 남았다.
- `stop`: 한 pid는 TERM으로, 다른 하나(TERM을 무시하는 스크립트)는 5초 뒤 KILL로 내려갔고 같은 시각의 무관한 `sleep`은 살아 있었다. 세 셸 모두.
- 시험 중 잡은 결함 둘: zsh는 일치하는 것이 없는 glob에서 죽고(`find`로 바꿨다), 따옴표 없는 변수를 단어로 쪼개지 않아 `stop`이 pid를 못 죽였다(줄 단위 읽기로 바꿨다).

`claude plugin validate plugin --strict`: `Validation passed`(이름 변경 뒤).

링크 점검: `.md`의 상대 링크를 훑어 깨진 것 둘이 나왔고 둘 다 뼈대 안의 링크다(`./<기능>.md`, `features/README.md`는 생성되는 스킬 안에서 풀린다). 그 밖에는 모두 풀린다. `references/feature-map-example/`은 이동 뒤 경로에 세 파일이 있었다.

## 리뷰 반영 (kein:critic, REVISE 후)

스크래치에서 `sh`, `bash`, `zsh`로 다시 돌린 결과를 항목별로 적는다.

1. **BLOCK, 인스턴스 TMPDIR이 실행 디렉터리 안에 있으면 차이가 비던 문제.** `sidefx.sh`가 실행 디렉터리 아래를 통째로 뺐다. 이제 실행 디렉터리 자체와 그 바로 아래의 파일(표지, 목록, 상태 파일, pid 파일)만 빼고, 더 깊은 항목은 앱의 것으로 보고한다. 인스턴스 TMPDIR은 `<실행 디렉터리>/tmp`, 상태와 pid 파일은 실행 디렉터리 바로 아래라는 규칙을 skill-sections.md와 뼈대에 적었다. 시험: `RUN/tmp/app.partial`이 `app.partial`로 나오고 `RUN/state.env`는 빠진다. 하네스 `$TMPDIR`을 위치로 줘도 실행 디렉터리를 품은 쪽은 `(none)`이다. 세 셸 같다.
2. **순서를 `stop` → `after` → `rm`으로.** side-effects.md의 순서와 읽는 법, skill-sections.md의 Cleanup, 뼈대의 Cleanup, SKILL.md의 바깥 쓰기 점검 절을 고쳤다. "내린 뒤에도 남은 항목이 앱 결함 후보"가 기준이다. `stop`이 KILL한 pid마다 `killed: <pid>`를 출력하고, 그 pid의 잠금 파일은 결함 증거에서 뺀다(TERM을 무시하는 스크립트로 확인).
3. **`rm`이 `$HOME`이나 공용 디렉터리를 지울 수 있던 문제.** `cleanup-guard.sh new <app>`이 `mktemp -d`로 실행 디렉터리를 만들고 `.verify-run` 표시를 넣는다. `check`와 `rm`은 표시가 없으면 거절하고(종료 7), `/`, `$HOME`, `$TMPDIR`, 저장소 최상위, 현재 디렉터리를 품은 디렉터리도 거절한다. `inside()`는 `/`를 따로 다룬다. 시험: 표시 없는 디렉터리, `/`, 표시를 넣은 가짜 HOME, 표시를 넣은 `$TMPDIR`, 현재 디렉터리를 품은 디렉터리가 모두 거절됐다.
4. **증거 위치가 아직 없을 때 `check`가 실패하던 문제.** 가까운 기존 상위 디렉터리를 풀어서 쓰는 쪽을 골랐다(증거 디렉터리를 미리 만들지 않는다). 없는 경로 `ev/feat/new1`로 `check`가 0, 이후 `rm`이 돌고 증거는 그대로다. 이른 실패에서도 Cleanup이 건너뛰어지지 않는다.
5. **실행 디렉터리가 표지보다 먼저 있어야 하는 문제.** 뼈대에 한 Bash 호출 안의 세 줄(`RUN=$(… new <app>)`, `sidefx.sh mark "$RUN"`, `launch.sh "$RUN"`)을 넣었다. launch는 실행 디렉터리를 받아 쓰고 만들지 않는다.
6. **maintain의 qa-tester 브리프.** 증거 배치(`<EVIDENCE>/<기능>/<실행 id>/` 입구마다), 같은 처리 경로의 하나만 몰기, 읽기 전용 기능의 대표 조회를 브리프 안에 직접 넣었다.
7. **NIT 묶음.** `stop`은 pid 0과 1과 자기 셸을 건너뛴다(pid 파일에 0과 1을 넣고 셸이 살아 있음을 확인). 사용법 오류의 종료 코드는 세 스크립트 모두 64이고 `evidence-loc.sh`의 stop(2)과 구분된다. `evidence-loc.sh`는 저장소 판정을 제외 디렉터리 검사보다 먼저 한다(`dist/ev`가 `git=repo`로 나온다). `.agents/` 아래 후보는 제외 디렉터리 검사를 건너뛴다(`.agents/kein/verify/build`가 ok). 추가하는 `.gitignore` 줄은 `[ ] * ? \`를 이스케이프한다(`v[1]/x*` → `/v\[1\]/x\*/`, 추가 뒤 무시됨).
8. **NIT, 호출 방식.** 생성되는 호출은 저장소 루트 기준 상대 경로이고, 스크립트는 형제를 `"$(dirname "$0")/<이름>"`으로 부른다고 skill-sections.md, 뼈대, SKILL.md에 적었다. "실행 가능" 문구는 "`sh <경로>`로 부르는 호출 줄이 본문에 보인다"로 바꿨다(템플릿은 644 그대로).
9. **NIT, 정리.** 이 문서의 낡은 `spawn-guard` 열린 점을 뺐다. 입구 증명 범위의 전문은 feature-map.md "입구 증명 범위" 한 곳에 두고 SKILL.md 관문 B, create.md, maintain.md는 그곳을 가리킨다(브리프는 인라인으로 유지). side-effects.md의 "한계"는 실행할 수 있는 한 줄로 줄였고, `-H` 이유는 `sidefx.sh` 머리 주석에 있다.

`claude plugin validate plugin --strict`는 변경 뒤에도 통과했다.

## 열린 점

오너 결정이 필요하거나 확인이 남은 것만 적는다. v3의 열린 점 중 결정 1~7이 닫은 것은 뺐다.

- **스킬 이름 변경의 바깥 영향.** 스킬 목록이 있는 문서(`README.md`, `README.ko.md`, `docs/en|ko/concepts.md`, `reference/skills.md`, `guides/workflows.md`, `guides/customizing.md`)에 이름을 더하는 일은 v3 ship checklist 그대로 남았고, 이 작업은 건드리지 않았다. 이전 계획 문서들의 옛 이름은 당시 기록이라 그대로 둔다. (`spawn-guard.py`는 리드가 바꿨다.)
- **qa-tester의 증거 예외(결정 5).** 브리프 문장만 둔다. 첫 실제 증명에서 qa-tester가 증거를 지우지 않았는지 확인한다. 지웠다면 역할 파일에 예외를 두는 문제가 다시 열린다.
- **`acceptEdits` 거절이 headless에만 해당하는가.** 관찰은 headless `claude -p` 한 번이다. 대화형에서 같은지는 모른다.
- **입구 증명 범위(결정 6).** 승인됐다. 다만 대표 동작 하나가 그 입구의 다른 차이를 놓칠 수 있다는 한계와, 실행이 얼마나 길어지는지는 재지 않았다.
- **바깥 쓰기 점검의 범위.** 소스에서 찾은 위치, `$TMPDIR`, 인스턴스 `TMPDIR`을 깊이 2까지 본다. 지워진 항목과 소스에 없는 경로는 놓친다. 넓힐지는 정하지 않았다.
- **생성되는 스킬의 낡음 안내가 내장 `run`의 선택을 바꾸는가.** 재지 않았다.
- **진짜 저장소에서의 시험.** 리드가 실제로 만든 저장소에서 `evidence-loc.sh`를 확인했다: 커밋 없음에서 읽기만 하면 stop(종료 2), `--add-ignore`면 added와 ok. 커밋 있음에서 이미 무시되는 경로는 ok, 새 경로를 더하면 ok. 내 시험은 손으로 만든 저장소였다. 이 항목은 닫혔다.
- **번들 스크립트가 일반 프로젝트에서 도는가.** 세 셸과 macOS에서만 돌렸다. 다른 OS의 `find`, `mktemp`, `touch`는 시험하지 않았다. 템플릿은 파일 모드 644라서 `sh <경로>`로만 부르게 했다.
- **v3 ship checklist의 블라인드 재시험.** 같은 Larder fixture로 create, 새 세션, maintain을 돌리는 일은 아직 하지 않았다. 이 재구성은 규칙을 옮기고 스크립트로 묶은 것이라, 재시험이 스크립트 호출을 리드가 실제로 따르는지도 보게 해야 한다.
- **쓰는 사람의 분담은 닫혔지만(결정 4), 스크립트를 writer가 못 쓴다는 문장**은 v3의 "writer는 스크립트를 쓰지 못한다"를 그대로 옮긴 것이다. writer 역할 파일에서 그것을 다시 확인하지 않았다.

## 재확인 라운드 (2026-12-01)

`kein:critic` 재확인은 ACCEPT였고, 남은 네 건을 반영했다. N1: `templates/verify-skill.md`의 Cleanup 블록이 `RUN='<Launch가 출력한 실행 디렉터리>'`로 시작한다(셸 변수가 다음 호출에 남지 않아 `$RUN`이 비던 것). N2: `killed:` 예외를 그 pid를 이름이나 내용에 담은 잠금·pid 파일로 좁혔다(`side-effects.md`, `skill-sections.md`). N3: `evidence-loc.sh`가 `.agents/` 예외와 빌드 디렉터리 패턴을 저장소 최상위 기준 상대 경로로 맞춘다(`/build/` 아래 체크아웃에서 메모 위치가 거부되던 것). N4: `cleanup-guard.sh new`가 `TMPDIR` 끝의 `/`를 떼어 `//`가 나지 않는다. 세 스크립트 모두 `sh -n`, `bash -n`, `zsh -n`을 통과했고 N3, N4는 sh, bash, zsh에서 한 케이스씩 돌렸다.
