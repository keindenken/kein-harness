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

## 재시험 반영

Larder fixture 블라인드 재시험(채점과 비용 분해는 `.agents/docs/skills/generate-verify-skill/261201-blind-retrial.md`)에서 함정 여섯이 모두 처리됐고 관문 셋이 지켜졌다. 문제는 maintain 비용이었다($11.97, 디스패치 32). 아래는 관문을 느슨하게 하지 않고 비용만 줄이려는 수정이다. 수정 뒤에는 다시 돌려 보지 않았다.

1. **maintain의 조기 종료.** `references/maintain.md` 1단계에 사전 점검을 더했다. `증명됨`이고 인용한 증거 파일이 모두 있는 기능은, 앱 소스 루트와 검증 스킬 디렉터리에 가장 오래된 인용 증거보다 새로 바뀐 파일이 없고 증명 상태의 `<기준>`이 지금 HEAD와 같으면 몰지 않고 `clean`으로 덮는다. 증명 상태 값은 그대로 두고, 몰지 않았다고 보고에 적는다. 모두 덮이면 소스 웨이브와 라이브 패스를 건너뛴다. 하나라도 덮이지 않았으면 그 기능만 이후 단계를 밟고, 증거가 없거나 바뀐 것이 있으면 라이브 패스는 그대로 필수다(4단계 문구도 "사전 점검으로 덮이지 않은 기능에는 … 필수"로 맞췄다). 비교는 새 스크립트 `scripts/stale.sh <증거 파일> <경로>...`가 한다(새로 바뀐 파일을 출력하고 없으면 종료 0, 있으면 1). 시험: 신선하면 0, 앱 소스 파일이나 스킬 파일이 증거보다 새로우면 그 경로를 내고 1, `node_modules`, `.agents`, `.claude`는 훑지 않음, 증거 파일이 없으면 2. sh, bash, zsh 같다. 한계(체크아웃과 복사가 시각을 새롭게 해 몰게 되는 쪽으로 틀림, 지워진 파일은 못 봄)는 스크립트 머리와 maintain.md에 적었다. `clean`의 정의는 "이번에 소스와 라이브로 봤거나 사전 점검으로 이전 증거가 유효하다고 확인한 것"으로 넓혔다.
2. **재호출.** SKILL.md 역할 절에 한 줄: 워커를 띄운 뒤에는 완료 알림을 기다리고, `ScheduleWakeup`을 걸거나 이 스킬의 프롬프트를 다시 보내 기다리지 않는다. 그렇게 다시 불리면 같은 일을 한 번 더 한다.
3. **소스 웨이브 규모.** maintain.md 2단계와 briefs.md를 "기능마다 하나"에서 "소스 모듈마다 하나(단일 파일 앱이면 하나), 그리고 SKILL.md와 지도 README 담당 하나"로 바꿨다. 모듈 담당은 그 모듈을 건드리는 덮이지 않은 기능을 모두 맡아 기능마다 한 벌의 요약을 돌려준다. 소스 웨이브 관문은 "덮이지 않은 모든 기능에 요약이 돌아왔다"로 맞췄다.
4. **qa-tester 수와 관문 C.**
   - 템플릿(`features-README.md`, `feature.md`)과 skill-sections.md Drive에 "id와 이름은 화면이나 응답에서 읽고 고정하지 않는다. 기능마다 필요한 데이터는 그 기능이 만든다"를 넣고, README에 "묶음" 절(한 인스턴스에서 이어서 몰 수 있는 기능들)을 더했다. maintain 3단계는 그런 레시피를 한 묶음으로 하고, README가 기능마다 새 인스턴스를 요구하면 그 이유가 고정 값 때문인지 보고 레시피를 고쳐 묶게 한다.
   - SKILL.md 관문 C의 범위를 그 기능의 레시피가 쓰는 줄이나 스크립트로 좁혔다. Launch, Doctor, Cleanup 섹션과 그 스크립트, `sidefx.sh`, `cleanup-guard.sh`처럼 모든 기능이 함께 쓰는 것을 고치면 증명된 기능이 모두 떨어진다. Drive나 Evidence의 한 줄만 고쳤으면 그 줄을 쓰는 기능만 떨어지고, 리드가 어느 기능인지 가려 보고에 적으며, 쓰는지 모르면 떨어뜨린다. 관문 B는 손대지 않았다.

새 호출 줄(`stale.sh`)은 SKILL.md "스크립트와 템플릿"에 있다. `claude plugin validate plugin --strict`는 통과했다.

### 재시험 반영, critic 라운드

사전 점검과 그 밖의 재시험 수정에 대한 critic의 REVISE(BLOCK 1, SHOULD 3)를 반영했다. 위 1~4번 중 달라진 곳만 적는다.

- **B1 BLOCK, 사전 점검이 깨진 기능을 `clean`으로 덮을 수 있던 문제.** 수정 시각 비교만으로는 `build`나 `target`이라는 이름의 하위 디렉터리 편집, 지운 파일, 링크를 통한 모듈 편집, 루트 락 파일(경로를 `src`만 줬을 때), 의존성 재설치, `cp -p` 복원, 런타임 변화, 증명 실행 중의 편집을 놓쳤다.
  - 커밋이 있는 저장소는 내용으로 본다. `<기준>`이 지금 HEAD와 같고, 증명이 깨끗한 트리에서 이루어졌고(기준에 `(깨끗하지 않음)` 표시가 없고, feature-map.md에 그 표기를 정했다), `git status --porcelain --untracked-files=all -- . ':(exclude).agents/kein'`이 비어야 한다. `stale.sh`는 커밋이 없는 저장소와 저장소가 아닌 대상에만 쓴다.
  - `stale.sh`를 다시 썼다. 인자는 `RUN_START_FILE [PATH...]`이고 PATH를 생략하면 저장소 최상위다. 각 PATH의 최상위에 있는 `.git`, `.agents`, `.claude`, `node_modules`, `__pycache__`, `dist`, `build`, `target`, `.venv`, `.cache`, `.next`만 건너뛴다. 디렉터리도 새로우면 출력하므로 지운 파일은 부모로 나온다. 링크를 따라간다(`find -L`).
  - 기준 시각은 가장 오래된 증거 파일이 아니라 증명 실행이 Launch 전에 증거 디렉터리에 만든 `run-start`다. 브리프(create 증명, maintain 묶음, 스모크)와 skill-sections.md Evidence, 생성되는 스킬 뼈대에 `touch`를 넣었다. `run-start`가 없는 옛 증명은 덮지 않는다.
  - 라이브 스모크를 필수로 넣었다. 사전 점검으로 덮은 기능이 있으면 qa-tester 하나가 Launch, Doctor, Cleanup과 덮인 기능 중 가장 값싼 하나를 몬다. 라이브 패스가 도는 실행에서는 그 패스가 스모크를 겸한다. 실패하면 덮은 것을 하나도 인정하지 않고 모두 단계를 밟는다. 브리프는 briefs.md "qa-tester: 스모크".
  - 표기: `clean (사전 점검으로 N개 몰지 않음, 라이브 스모크 통과)`. 맨 `clean`은 이번 실행이 모두 직접 봤다는 뜻이다.
  - 다시 돌린 재현(스크래치, sh, bash, zsh 모두 같음): `src/build/handler.py` 편집 → 종료 1과 경로 출력. 지운 `src/main.py` → `./src`가 나오고 1. 링크된 모듈(`src/linked` → `lib/real`)의 `util.py` 편집, PATH를 `src`로 줬을 때 → `src/linked/util.py`가 나오고 1. 루트 `package-lock.json` 편집, PATH 생략 → 나오고 1. 아무것도 안 바꾸면 0, 최상위 `node_modules` 편집은 건너뛰어 0, 스킬 디렉터리를 따로 주면 그 편집이 나온다.
  - 못 보는 것은 사전 점검 본문에 적었다(의존성 재설치, 런타임·환경 변화, 증명 실행 중의 수정). 스모크가 그 일부를 받는다.
- **S2 관문 C.** 좁힘을 기능 파일 편집이나 Drive의 산문 한 줄에만 허용한다. 스크립트를 고치면 그 스크립트를 이름으로 든 기능 파일의 기능이 모두 떨어지고, 리드가 `grep -l <스크립트 이름> features/*.md` 결과를 보고에 적는다. Evidence 섹션을 모든 기능이 떨어지는 목록으로 옮겼다. 쓰는지 모르면 떨어뜨린다. 관문 B는 그대로다.
- **S3 묶음.** features-README 뼈대의 "묶음"과 skill-sections.md Drive에 "기능이 만드는 데이터 이름에 실행 id와 기능 id를 넣고 관찰은 그 이름으로 거른다. 빈 상태, 개수, 없음을 보는 단계가 있는 기능은 묶지 않거나 그 단계 앞에서 기준선을 다시 만든다"를 넣었다. maintain 3단계의 묶음 조건에도 "그런 단계가 없을 때"를 더했다. maintain 묶음 브리프는 기능마다 `sidefx.sh mark "$RUN" <기능>`과 `after "$RUN" -m <기능> <위치>...`로 기능별 바깥 쓰기 차이를 따로 보고하게 한다.
- **S4 모듈 담당 explore.** 브리프에 "입구 탐색은 맡은 모듈 밖까지 저장소 전체를 grep한다"를 넣었고, maintain 3단계에 "한 기능에 요약이 여럿이면 리드가 입구 대조를 합집합으로 맞춘다"를 넣었다.

`claude plugin validate plugin --strict`는 통과했다. 이 수정들도 다시 돌려 보지 않았다.

critic 2차 확인(ACCEPT, SHOULD 1과 NIT 2)의 반영:

- **N1.** maintain 1단계 스모크 문단에 "스모크의 기능 드라이브가 실패해도 사전 점검으로 덮은 것을 하나도 인정하지 않는다"를 넣었다(Launch, Doctor, Cleanup 실패와 같은 취급).
- **N2.** 커밋이 있는 저장소의 점검은 저장소 최상위에서 `git -C "$(git rev-parse --show-toplevel)" status --porcelain --untracked-files=all -- . ':(exclude).agents/kein'`로 부른다. `.claude/`가 무시되면 git이 검증 스킬의 손 편집을 보지 못하므로, 커밋이 있는 저장소에서도 검증 스킬 디렉터리는 `stale.sh <run-start> .claude/skills/verify-<app>`로 따로 본다.
- **N3.** `stale.sh`가 깊이와 관계없이 `__pycache__` 디렉터리와 `*.pyc`를 건너뛴다(최상위 건너뛰기 목록에서는 `__pycache__`를 뺐다). 바이트코드가 처음 쓰여서 새로워진 디렉터리도, 그 안에서 새로운 것이 `__pycache__`나 `.pyc`뿐이면 출력하지 않는다. 같은 디렉터리에서 파일을 지운 것은 이 경우 보이지 않는다(스크립트 머리에 적었다). 재시험(sh, zsh): 새 `__pycache__`(심볼릭 링크로 닿는 모듈 안의 것 포함)만 생긴 경우 종료 0, `src/build` 편집, 지운 파일, 링크된 모듈 편집(PATH=`src`), 루트 락 파일 편집은 모두 종료 1. 처음 구현은 링크 경로를 `find`가 따라가지 못해 링크된 `src/linked`가 출력됐고, `find -H`로 고쳤다. `claude plugin validate plugin --strict` 통과.

lead 점검(파이썬 앱의 `__pycache__`)에서 나온 결함의 반영:

- **문제.** 디렉터리 수정 시각으로는 "바이트코드가 쓰였다"와 "파일이 지워졌다"를 가를 수 없어서, 이미 `__pycache__`가 있는 `pkg/`에서 증명 실행 중 새 `.pyc`가 쓰인 뒤 `pkg/b.py`를 지워도 `./pkg`가 출력되지 않았다. 앞 라운드의 "바이트코드로만 새로워진 디렉터리는 뺀다" 휴리스틱이 그 원인이었고 뺐다.
- **수정.** 디렉터리 목록 논리를 없애고 매니페스트로 바꿨다. `stale.sh`를 `scripts/`에서 `templates/`로 옮겼다(증명 실행이 생성된 스킬 안에서 `--mark`를 불러야 하므로 kein 없이 돌아야 한다). 복사 줄과 호출 줄은 SKILL.md에 있다.
  - `stale.sh --mark [--exclude DIR]... RUN_START [PATH...]`가 `run-start`를 `touch`하고 `run-start.files`에 루트 목록과 같은 건너뛰기 규칙을 적용한 정렬된 파일 목록을 쓴다(`__pycache__`와 `*.pyc`는 깊이와 무관하게 제외). 증거 위치가 `.agents/`나 `.claude/` 밖이면 `--exclude`로 뺀다.
  - `stale.sh RUN_START`는 목록의 루트를 읽어 다시 훑고, `run-start`보다 새로운 파일, `new: <경로>`(목록에 없던 경로), `deleted: <경로>`(목록에 있었는데 사라진 경로)를 낸다. 매니페스트가 없으면 종료 2다. 같은 디렉터리(저장소 최상위)에서 부른다.
  - 브리프 셋(create 증명, maintain 묶음, 스모크), skill-sections.md, 뼈대, maintain.md 사전 점검을 `touch` 대신 이 한 번의 호출로 맞췄다. 증명 실행은 `. .claude/skills/verify-<app>`를 경로로 넘긴다. 커밋이 있는 저장소에서도 같은 호출을 하고, 점검은 검증 스킬 디렉터리에만 쓴다.
- **재시험(sh, zsh 같음).** 변경 없음: 0. 새 `.pyc`만 쓰이고 기존 `.pyc`가 덮어써짐: 0. 기존 `__pycache__`가 있는 `pkg/b.py` 삭제: `deleted: ./pkg/b.py`, 1. 새 파일: `new: ./pkg/c.py`, 1. `src/build` 편집: 1. 링크된 모듈 편집: `lib/real/util.py`와 `src/linked/util.py`, 1. 루트 락 파일 편집: 1. 제외한 `out/` 아래에 증거를 쓰면 0. 목록 없이 점검: 2. 못 보는 것: 같은 이름으로 옛 수정 시각을 복원한 파일(내용이 다를 수 있다).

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
- **(닫힘, 재시험 완료) v3 ship checklist의 블라인드 재시험.** 위 "재시험 반영" 참조. 아래 수정들을 다시 돌려 보는 재시험은 남았다. 옛 문장: **v3 ship checklist의 블라인드 재시험.** 같은 Larder fixture로 create, 새 세션, maintain을 돌리는 일은 아직 하지 않았다. 이 재구성은 규칙을 옮기고 스크립트로 묶은 것이라, 재시험이 스크립트 호출을 리드가 실제로 따르는지도 보게 해야 한다.
- **쓰는 사람의 분담은 닫혔지만(결정 4), 스크립트를 writer가 못 쓴다는 문장**은 v3의 "writer는 스크립트를 쓰지 못한다"를 그대로 옮긴 것이다. writer 역할 파일에서 그것을 다시 확인하지 않았다.

## 재확인 라운드 (2026-12-01)

`kein:critic` 재확인은 ACCEPT였고, 남은 네 건을 반영했다. N1: `templates/verify-skill.md`의 Cleanup 블록이 `RUN='<Launch가 출력한 실행 디렉터리>'`로 시작한다(셸 변수가 다음 호출에 남지 않아 `$RUN`이 비던 것). N2: `killed:` 예외를 그 pid를 이름이나 내용에 담은 잠금·pid 파일로 좁혔다(`side-effects.md`, `skill-sections.md`). N3: `evidence-loc.sh`가 `.agents/` 예외와 빌드 디렉터리 패턴을 저장소 최상위 기준 상대 경로로 맞춘다(`/build/` 아래 체크아웃에서 메모 위치가 거부되던 것). N4: `cleanup-guard.sh new`가 `TMPDIR` 끝의 `/`를 떼어 `//`가 나지 않는다. 세 스크립트 모두 `sh -n`, `bash -n`, `zsh -n`을 통과했고 N3, N4는 sh, bash, zsh에서 한 케이스씩 돌렸다.
