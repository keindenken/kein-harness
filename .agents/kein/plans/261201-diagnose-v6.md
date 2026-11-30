# diagnose v6: 경로 표, 스크립트, 참조 파일로 재구성

상태: **적용함, 오너 검토 전 (2026-12-01).** `plugin/skills/diagnose/`를 제자리에서 고쳤다. v5 본문(`261130-diagnose-draft-v5.md`의 SKILL.md 블록)이 출발점이고, 규칙은 줄이지 않았다. 옮기거나 합쳤고, 아래 표에 없는 v5 규칙은 없다.

description은 재구성 때는 한 글자도 바꾸지 않았다(HEAD와 1~5행 diff 없음). 재시험 뒤에 두 곳을 고쳤다("재시험 반영" 3). 본문은 한국어, 모델 이름 없음. v5 초안 파일과 다른 플러그인 파일은 건드리지 않았다. git은 쓰지 않았다.

오너가 sibling 스킬(review)을 검토하며 준 기준 여섯을 적용했다. 이 변경이 각각 어떻게 답했는지는 아래 "기준별 처리"에 있다.

## 구조

| 파일 | 내용 |
|---|---|
| `SKILL.md` | 경로 표, 보고 필수 여섯, 공통 규칙(가림, 임시 파일, 경계), 1~6단계의 핵심 |
| `references/loop.md` | 루프 선택지 1~10, 다듬기, 간헐, 성능, 외부 시스템, 사람이 도는 루프, 루프를 만들 수 없을 때 |
| `references/regression.md` | 층 고르기, 새 프로세스 N번, 순서, 이미 고친 뒤의 수정 전 빨강(`red-on-old.sh`), 수정을 누가 하나 |
| `references/briefs.md` | 수정 브리프, debugger, tracer, executor 브리프 서식 |
| `references/format.md` | 최종 보고 서식 |
| `references/in-run.md` | 살아 있는 execute 런, fsd |
| `scripts/red-on-old.sh` | 패치 기반 수정 전 빨강 (새) |
| `scripts/check-tags.sh` | 계측 태그 잔존 점검 (새) |
| `scripts/hitl-loop.template.sh` | 그대로 |

길이(비평 반영 후): SKILL.md 220줄 30,901바이트 → 201줄 15,016바이트. 문장마다 줄을 나눠서 줄 수는 덜 줄었다. 바이트 기준으로는 약 51% 감소. 모든 모드가 읽는 본문은 이 파일 하나이고, 경로별 reference는 해당 경로에서만 읽는다. 전체(SKILL.md, 참조 5개, 스크립트 3개)는 830줄 50,929바이트이고 이 중 스크립트가 327줄이다.

## 기준별 처리

1. **스크립트화.** 순서마다 골랐다.
   - 패치 기반 수정 전 빨강(`git diff HEAD`, `patch -R`, 테스트, `patch`, 비교): 스크립트로 만들었다(`red-on-old.sh`). 단계가 일곱이고 순서가 어긋나면 거짓 빨강이나 되돌려진 채 남는 수정으로 이어지며, 중간에 끊겼을 때의 복구(trap)는 본문 산문으로는 지킬 수 없다. 사람이 읽고 따르게 하면 매번 일부를 빠뜨린다.
   - 태그 정리 grep(저장소 안과 밖 두 변형, tags 파일 검사, 제외): 스크립트로 만들었다(`check-tags.sh`). 두 변형 선택, 빈 파일과 빈 줄 검사, tags 파일 자신의 제외, 종료 코드 해석(1이 통과)이 한 곳에 모인다.
   - 스크립트로 만들지 않은 것: 상태 폴더 위치 확인(`ocs state-dir` 한 줄), 루프 만들기(버그마다 다르다), 재현 줄이기, 새 프로세스 N번(테스트 안의 일).
   - 호출은 `sh "${CLAUDE_SKILL_DIR}/scripts/<x>.sh" …`다. 같은 방식으로 review가 `target.sh`를 부른다.
2. **다른 스킬 곁다리 설명.** 뺐다. 목록은 아래 "잘라 낸 것". 남긴 것은 누가 무엇을 하는지(경계 표 한 곳)와, 이 스킬이 다른 스킬의 규칙과 만나 어느 쪽이 이기는지(경계의 세 줄과 `in-run.md`)다.
3. **리드가 매번 다시 쓰는 것.** 수정 브리프, debugger 브리프, tracer 브리프, executor 브리프, 최종 보고 서식을 `references/briefs.md`와 `references/format.md`로 옮겼다. 리드는 `<>`만 채운다. 받는 쪽이 이 스킬을 읽지 못하므로 수정 브리프의 완료 조건 문장은 서식 안에 고정 문구로 넣었다. 서식 자체가 v5에 있던 것이고, debugger, tracer, executor 서식은 v5 산문(누구에게 무엇을 보낸다)을 필드로 옮긴 것이다. v5가 말하지 않은 필드는 더하지 않았다.
4. **경로 표.** SKILL.md 맨 위에 `| 경로 | when | action |` 표(일반, 간헐, 성능, 루프 불가, 런 안, execute로 넘김)를 두고 경로별 상세는 reference로 보냈다. 이 스킬은 모델이 부르므로 when 칸에 증상의 말투를 넣었다.
5. **짧게.** 위 길이. 여섯 항목 체크리스트는 SKILL.md에 그대로 보인다.
6. **언어, description.** 본문 한국어, description 영어. 문장마다 줄을 나눴고 하드랩은 없다. 표와 브리프 서식 안의 줄은 예외다.
7. **링크와 검증.** 아래 "시험".

## v5 → v6 위치

| v5 규칙 | v6 위치 |
|---|---|
| 도입 단락(신호가 있어야 풀린다) | SKILL.md 도입, 그대로 |
| 단계를 건너뛰면 "건너뛴 단계"에 적는다 | SKILL.md 경로 표 아래 한 줄 |
| 보고 필수 여섯과 각 항목의 대안 | SKILL.md "보고에 반드시 보여야 할 것", 그대로 |
| 길을 줄여도 되는 경우 하나와 여섯은 줄이지 않는다 | SKILL.md 같은 절, 그대로 |
| 충돌: debugger의 한 번에 가설 하나 대 3~5개 가설 | SKILL.md 경계 표 첫 줄 |
| 충돌: tracer 예외(루프 없이 증거만, 목록 전체를 주고 순위와 probe를 받음, 이 결과만으로 수정하지 않음) | SKILL.md 경계 표 tracer 줄, `loop.md` 끝, `briefs.md` tracer |
| 충돌: execute 테스트 정책(저장소 정책 먼저, 저장소가 막으면 1단계 명령으로 대신, 보고에 적음). execute의 원문 인용은 뺐다 | SKILL.md 경계 마지막 줄 |
| 충돌: 이미 살아 있는 execute 런이 이긴다 | `in-run.md` |
| 충돌: fsd(assume, question과 park, 루프 불가는 되돌릴 수 없는 결정이 아님, 사람이 도는 루프는 fsd에 없음, 운영 환경 계측 금지) | `in-run.md` fsd |
| 가림 | SKILL.md 공통 규칙, 그대로. "fsd 안에서는 위 절대로 한다"는 `in-run.md` 마지막 줄 |
| 임시 파일(slug 접미사, 해석 순서, 사용자 전역 폴더 경고, 테스트는 여기에 두지 않음) | SKILL.md 공통 규칙. 해석 순서 나열은 한 문장(저장소 밖이면 전역 폴더로 풀리니 찍힌 경로를 확인)으로 줄였다. "저장소 안에서는 상태 폴더가 작업 트리 안에 있다"는 문장은 뺐다(`regression.md`의 폴더째 복사 금지 이유에 같은 사실이 있다) |
| 1단계 도입, 싼 것부터 | SKILL.md 1단계 |
| 선택지 1~9 | `loop.md` 선택지, 그대로 |
| 선택지 7(새 프로세스 N번 루프와 5단계의 연결) | `loop.md` 선택지 7, 그대로 |
| 선택지 10(사람이 도는 루프, 복사해 고침, 결과 파일, capture_block, capture는 첫 줄, 비밀은 step) | `loop.md` 사람이 도는 루프 |
| 갈리는 출력은 명세나 사용자 말로 정한다 | `loop.md` 선택지 뒤 |
| 다듬기(빠르게, 날카롭게, 결정적으로) | `loop.md` 다듬기 |
| 시드나 시간 고정은 발견이다 | `loop.md` 다듬기 |
| 간헐(재현률 올리기, 번갈아 돌리기, 둘을 따로 적기, 3/p와 독립 가정 단서) | `loop.md` 간헐. SKILL.md 경로 표와 1단계 종료 조건에서도 3/p를 가리킨다 |
| 성능(임계값, 노이즈 한계, measurement.md) | `loop.md` 성능 |
| 외부 시스템은 공식 문서부터 | `loop.md` 외부 시스템 |
| 루프를 만들 수 없으면(시도 기록, 세 가지 요청, 가설 단계로 가지 않음) | `loop.md` 루프를 만들 수 없을 때 |
| 1단계 종료 조건 네 가지와 "이론 세우려고 코드를 읽고 있다면 멈춘다" | SKILL.md 1단계, 그대로 |
| 2단계 재현, 줄이기, 3단계로 가지 않는 조건 | SKILL.md 2단계 |
| 2단계 사람이 도는 루프로 줄이기(변형 여럿을 스크립트 하나에) | `loop.md` 사람이 도는 루프 |
| 3단계 가설 3~5개, 예측, 사용자에게 순위를 보여 주되 기다리지 않음 | SKILL.md 3단계 |
| 3단계 목록은 리드가 쥐고 debugger에게는 가설 하나만, tracer는 예외 하나 | SKILL.md 경계 표 |
| 4단계 probe는 예측 하나에 대응, 변수 하나, 디버거 우선, 경계에만 로그 | SKILL.md 4단계 |
| 4단계 태그와 `tags` 파일 | SKILL.md 4단계. 빈 파일과 빈 줄 금지는 스크립트가 검사하고 SKILL.md에도 한 줄 적었다 |
| 4단계 계측 편집은 리드나 executor, 브리프에 태그, 편집 없는 probe는 편집자 없이 | SKILL.md 경계 표, 4단계 마지막 줄, `briefs.md` executor |
| 4단계 위치 예측을 하나 더 | SKILL.md 4단계 |
| 4단계 성능은 로그가 틀린 도구, 먼저 재고 나중에 고침, 프로파일러 아래 값 | `loop.md` 성능. SKILL.md 4단계에 한 줄 |
| 4단계 정리 점검(정확한 태그만, 종료 코드 1과 빈 출력, 두 변형, tags 검사, glob 금지) | `check-tags.sh`. 종료 코드는 스크립트가 뒤집어 0이 통과다. glob 금지는 스크립트가 명령을 가지므로 없어졌다 |
| 정리를 미루면 execute의 final audit이 승인한다 | SKILL.md 4단계에 "계측이 남은 트리가 검증과 리뷰를 통과한다"로 줄였다. execute 이름은 뺐다 |
| 5단계 메커니즘 단언 먼저, 얕은 층의 거짓 확신, 맞는 층 없음은 발견 | SKILL.md 5단계 한 줄, 상세는 `regression.md` 어느 층에 쓰나 |
| 5단계 새 프로세스 N번(1−(1−p)^N, m/N, 독립 가정, 3/p와의 구분, 값 고정) | `regression.md` 새 프로세스 N번 |
| 5단계 순서 1~5 | `regression.md` 순서. 핵심 세 줄은 SKILL.md 5단계에도 있다(빨강은 별도 호출, 느슨하게 하지 않기, 간헐은 횟수만큼) |
| 5단계 수정 전 빨강 만들기(`git diff HEAD`, 테스트 파일 제외, 새 파일 이동, `patch -R`/`patch`, 캐시, 폴더째 복사 금지, 저장소 밖은 복사본, 맨 `git stash` 금지, `patch`를 쓰는 이유) | `red-on-old.sh`와 `regression.md`. 안전 속성 대응은 아래 표 |
| 5단계 기존 단언을 느슨하게 하지 않는다 | SKILL.md 5단계, `briefs.md`의 하지 말 것 |
| 5단계 성능은 같은 조건으로 둘 다 잼, 임계값 테스트가 불안정하면 회귀 테스트로 두지 않음 | `loop.md` 성능. SKILL.md 5단계에 한 줄 |
| 5단계 수정을 누가 하나(살아 있는 런, 한 곳 기준, 독립 리뷰 없음 보고, execute로 넘김). 한 곳 기준은 재시험 뒤에 없앴다("재시험 반영" 2) | `regression.md` 수정을 누가 하나, `in-run.md` |
| 5단계 execute로 넘길 때의 브리프(완료 조건, 검증 경로, 지켜야 할 것, 하지 말 것)와 TDD가 사라진다는 이유 | `briefs.md` 수정 브리프 |
| 6단계 체크리스트 일곱 | SKILL.md 6단계. 점검 명령 항목은 `check-tags.sh` 종료 코드 0으로 바꿨다 |
| 누가 하나(직접 한 단계와 대신한 역할 보고) | SKILL.md 경계 |
| 누가 하나(test-engineer, executor, qa-tester, debugger, tracer 각 역할과 debugger는 같은 이름으로 이어 보냄) | SKILL.md 경계 표, `briefs.md`. 이름으로 이어 보내기는 `briefs.md` debugger |
| 누가 하나(원인에 따라 범위가 바뀌면 1~4단계를 먼저) | SKILL.md 경계. "plan과 ralplan이 먼저 해소한다고 하는 사실이 이것이다"는 뺐다 |
| 보고 형식 | `format.md`. 계측 제거 줄만 `check-tags.sh`로 바꿨다 |

### `red-on-old.sh`가 v5의 안전 속성을 지키는 곳

| 속성 | 스크립트 |
|---|---|
| `git diff HEAD`이지 `git diff`가 아니다 | `mkdiff`가 `git diff "$BASE" -- .`를 쓰고 BASE는 필수 인자 |
| 테스트 파일은 패치에서 빠진다 | `-t`가 필수이고(없으면 사용법 오류, 종료 2) 각 경로가 `:(exclude)`로 들어간다 |
| 새 비테스트 파일은 옮겨 둔다 | `git ls-files -o --exclude-standard`에서 `-t`와 상태 폴더를 뺀 나머지를 `<DIR>/aside/`로 옮기고 돌린 뒤 되돌린다 |
| 빌드 캐시를 되돌린 뒤와 다시 적용한 뒤 모두 비운다 | `clean_caches`를 두 실행 전에 호출하고 `PYTHONDONTWRITEBYTECODE=1`. 다른 캐시는 `RED_ON_OLD_CLEAN` |
| 맨 `git stash` 금지, 상태를 바꾸는 git 금지 | `git diff`, `rev-parse`, `ls-files`만 쓴다. 되돌리기는 `patch` |
| 다시 적용한 뒤 초록과 `git diff`가 처음 패치와 같은지 | 두 번째 실행의 종료 코드와 `fix.after.patch`를 `cmp`한 `patch_identical` |
| 폴더째 복사하지 않는다 | 복사를 하지 않는다 |
| (더함) 중간에 끊겨도 수정이 되돌려진 채 남지 않는다 | `trap`이 다시 적용하고 옮긴 파일을 되돌린다 |

### `check-tags.sh`가 v5의 속성을 지키는 곳

| 속성 | 스크립트 |
|---|---|
| 정확한 태그만 찾는다 | `-nF -f <tags>` |
| 저장소 안은 `git grep --untracked`와 `:(exclude).agents/kein/runs`, 밖은 `grep -rnF`와 `--exclude-dir=.git/.agents/node_modules` | 두 분기 그대로 |
| 통과는 종료 코드 1과 빈 출력 | 검색 종료 코드 1이면 "clean"과 종료 0, 0이면 매치를 출력하고 종료 1, 그 밖은 종료 2 |
| 비어 있지 않고 빈 줄이 없는 tags | 빈 파일, 공백만 있는 줄이 있으면 검색 전에 종료 2 |
| tags 파일 자신이 걸리지 않는다 | 상태 폴더 제외에 더해 tags의 저장소 상대 경로도 제외(더한 것) |
| glob 인자를 쓰지 않는다 | 스크립트가 명령을 쥔다 |

## 잘라 낸 것

- `충돌할 때 이기는 쪽` 절의 `kein:debugger`, `execute`의 테스트 정책 원문 인용. 규칙(누가 이기는지)은 경계에 남겼고 인용문은 뺐다. 인용이 낡으면 이 스킬이 틀린 말을 하게 된다.
- "plan과 ralplan이 먼저 해소한다고 하는 사실이 이것이다". 다른 스킬 설명이고 규칙은 앞 문장이 이미 한다.
- "정리를 수정 뒤로 미루면 execute의 final audit이 계측이 남은 트리를 승인하게 된다"의 execute 이름. 이유는 남겼다.
- "저장소 안에서는 상태 폴더가 작업 트리 안에 있다". 같은 사실이 `regression.md`의 폴더째 복사 금지 이유에 있다.
- 5단계의 `git apply` 대신 `patch`를 쓰는 이유의 길이. 한 문장으로 `regression.md`에 남겼다. 짐작이라는 단서도 그대로다.
- 보고 형식 도입의 "앞의 여섯 항목이 아래 줄에 모두 들어 있다"는 `format.md` 도입에 옮겼다. 중복을 줄였다.
- 같은 규칙을 두세 곳에서 되풀이하던 것(execute로 넘길 때의 완료 조건이 5단계, 브리프, 체크리스트에 각각 있었다). 브리프 서식 한 곳에만 전문을 두고 5단계에는 핵심만 남겼다.

## 시험

환경: macOS(BSD `patch`), git 2.54. `git init`이 가드에 거절돼서 리포 main 체크아웃을 scratchpad로 `cp -R`해(`.git` 포함) 그 안에서 시험했다. 스크립트가 쓰는 git은 읽기 전용(`diff`, `ls-files`, `rev-parse`, `grep`)이라 이 복사본에서 돈다. 커밋을 만들 수 없어서 "수정"은 추적 파일(README.md)에 줄을 더한 작업 트리 변경, 새 비테스트 파일 2개(`lab/helper.txt`, `lab/sub/new.py`), 회귀 테스트 파일 `lab/test_x.sh`(untracked), `lab/__pycache__/`로 만들었다. 스테이징한 수정은 `git add`가 상태 변경이라 시험하지 못했다.

`red-on-old.sh DIR HEAD -t lab/test_x.sh -- sh lab/test_x.sh`:

| 셸 | 결과 |
|---|---|
| `sh` | 옛 코드: `files in lab: sub test_x.sh  pycache: gone`, 종료 1. 고친 코드: `files in lab: helper.txt sub test_x.sh  pycache: gone`, 종료 0. `RESULT old_exit=1 new_exit=0 patch_identical=yes`, 스크립트 종료 0. 뒤의 `git diff HEAD --stat`은 1줄 추가로 처음과 같고 untracked 목록도 같다 |
| `bash` | 위와 같다 |
| `zsh` | 처음엔 실패했다. zsh는 따옴표 없는 변수를 쪼개지 않아서 `-t` 목록이 맞지 않았고 테스트 파일이 옮겨져 옛 코드 실행이 종료 127이었다. 맨 위에 `emulate -R sh`(zsh일 때만)를 넣어 고쳤고 다시 돌려 sh와 같은 출력이 나왔다 |

그 밖:

- 테스트가 옛 코드에서도 통과하는 경우(`-- true`): `RESULT old_exit=0 new_exit=0 patch_identical=yes`, 스크립트 종료 1.
- 고친 코드에서도 빨간 경우(`-- false`): `old_exit=1 new_exit=1`, 스크립트 종료 1, 트리는 그대로.
- 옛 코드 실행 중 `kill -TERM $PPID`로 끊기: 스크립트 종료 1, 수정이 다시 적용됐고(`git diff HEAD --stat` 1줄 추가) 옮긴 파일도 제자리로 돌아왔다.
- 추적 파일 삭제가 든 수정: BSD `patch`가 되돌리지 못해("No file to patch") dry run에서 종료 2로 거절하고 트리를 건드리지 않았다. 이 한계는 스크립트 머리 주석과 `regression.md`에 적었다. 처음에는 `patch`가 대화식으로 파일 이름을 물어서 `-t`를 더했다.
- `-t` 없음: 사용법 출력, 종료 2. 없는 BASE: "BASE does not resolve to a commit", 종료 2.

`check-tags.sh <tags>`:

| 경우 | 결과 |
|---|---|
| 저장소 안, 태그가 `lab/dbg.py`에 있음 (`sh`, `bash`, `zsh` 모두) | `lab/dbg.py:1:x [DEBUG-a7f3] y`, 종료 1 |
| 태그를 지움 (세 셸 모두) | `check-tags.sh: clean`, 종료 0 |
| 빈 `tags` | 설명과 함께 종료 2 |
| 빈 줄이 있는 `tags` | 설명과 함께 종료 2 |
| 다른 `[DEBUG-zzzz]` 문자열이 파일에 이미 있음 | 걸리지 않고 종료 0 |
| 저장소 밖, 태그 없음 | clean, 종료 0 |
| 저장소 밖, `sub/b.py`에 태그 | `./sub/b.py:1:z [DEBUG-a7f3]`, 종료 1 (`sh`와 `zsh`) |
| `tags`가 상태 폴더 안(저장소 안과 밖 모두)에 있음 | 자기 자신에 걸리지 않았다 |

`claude plugin validate plugin --strict`: `✔ Validation passed`.
상대 링크: SKILL.md와 references의 `](…)` 링크를 파일 위치 기준으로 모두 열어 봤고 깨진 것이 없다(`../execute/references/measurement.md` 포함).
description: HEAD의 SKILL.md와 1~5행 diff 없음.

돌리지 못한 것:
- 이름 바꾸기와 GNU `patch`에서의 동작(바이너리와 삭제 거절은 확인했다). 스테이징한 수정과 커밋한 수정은 리드가 따로 확인했다.
- 파이썬 외 언어의 캐시 비우기(`RED_ON_OLD_CLEAN`). 이 변수를 건 실행은 해 보지 않았다.
- `check-spawn-guard`와 `dev/kein-dev`의 다른 검사. 이번 변경은 플러그인 훅과 다른 플러그인 파일을 건드리지 않았다.
- 새 구조에서 모델이 경로 표를 따라 reference를 읽는지, 보고 여섯이 지켜지는지. 시험하지 않았다. v5의 블라인드 시험 결과는 이 구조에 대한 것이 아니다.

## 비평 라운드 (kein:critic, REVISE)

v5의 규칙을 잃은 것은 없다는 판정이었고 아래를 고쳤다. 시험은 같은 scratch 복사본(main 체크아웃을 `cp -R`)에서 `sh`, `bash`, `zsh`로 다시 돌렸다.

| 지적 | 처리 | 확인 |
|---|---|---|
| BLOCK 1: `-t`가 `git ls-files -o` 출력과 모양이 달라(`tests/regress/`, `./...`, 절대 경로) 새 회귀 테스트가 옮겨져 거짓 빨강 | `-t`를 `cd` 뒤에 정규화(`./`, 겹친 `/`, 끝 `/`, 저장소 안 절대 경로 → 상대). 없는 경로와 저장소 밖 경로는 종료 2. 옮길 목록에 `-t` 경로가 있으면 거절하는 이중 점검 | 세 셸 모두 `./lab/test_x.sh`, 절대 경로, `lab//./test_x.sh`, `tests//regress//`로 `old_exit=1 new_exit=0`, `tests/regress/test_y.sh`는 옮겨지지 않았다. 처음엔 `lab//test_x.sh`가 정규화되지 않아 옛 코드가 종료 127이었고 겹친 `/` 처리를 더해 고쳤다. `nope/x`와 `/etc/hosts`는 종료 2 |
| BLOCK 2: 다시 적용이 실패하거나 KILL이면 `fix.patch`와 `aside/`가 다음 실행에 덮인다 | 되돌리기 전에 `<DIR>/IN-PROGRESS`를 쓰고 복원이 끝난 뒤에만 지운다. 시작할 때 표시 파일이나 `aside/`의 파일이 있으면 아무것도 바꾸지 않고 종료 2와 복구 순서. `on_exit`은 다시 적용이 실패해도 옮긴 파일을 되돌리고 `aside/` 위치를 출력하며 표시 파일을 남긴다. 6단계에 "그 실행이 끝나 트리가 돌아온 것을 본 뒤에 슬러그 폴더를 지운다" | 세 셸 모두: 옛 코드 실행 중 `kill -KILL $PPID`로 죽이면 종료 137, 트리는 되돌려진 채, `IN-PROGRESS`와 `aside/` 남음. 다시 돌리면 세 셸 모두 종료 2와 복구 순서. 손으로 `patch -p1 < fix.patch`와 `aside.list` 이동, 표시 파일 삭제 뒤에 다시 돌려 `old_exit=1 new_exit=0 patch_identical=yes`. 다시 적용 실패(옛 코드 실행 중 README를 덮어씀)는 세 셸 모두 종료 1, 옮긴 파일이 제자리로 돌아왔고 표시 파일이 남았다 |
| SHOULD 1: 옮기기가 `.agents/kein` 상태, `.env`까지 쓸어 간다 | `.agents/kein/` 아래는 옮기지도, 패치에 넣지도 않는다. 옮긴 목록을 실행 첫머리에 찍는다. `regression.md`가 무엇을 옮기는지(`.env` 포함)와 그 때문에 다른 이유로 빨개질 수 있다는 것을 적었다 | `.agents/kein/runs/execute/ledger.txt`는 그대로 있었다. `.env.local`은 옮겨졌다가 돌아왔고 목록에 찍혔다 |
| SHOULD 2: 범위가 추적 변경 전부인데 v5는 고친 파일만 | 범위를 `regression.md`에 적고 되돌리기 전에 `git diff --stat`을 찍는다. 파일 인자는 받지 않았다(범위를 정하는 것은 BASE와 `-t`다). `git -c diff.noprefix=false diff --no-ext-diff --no-textconv --no-color --no-renames`를 쓴다. `--numstat`의 `-`로 이진 변경을 거절하고 `--summary`의 delete, rename으로 삭제와 이름 바꾸기를 거절한다 | 실행마다 `--stat`이 첫머리에 찍혔다. README에 NUL을 붙여 이진으로 만들면 세 셸 모두 종료 2 "changes a binary file". 추적 파일 삭제(`.gitignore` 삭제)는 세 셸 모두 `--summary` 검사로 종료 2 "deletes or renames" |
| SHOULD 3: `${CLAUDE_SKILL_DIR}`은 스킬 본문에서만 치환된다 | 호출 줄을 모두 SKILL.md로 옮겼다(`check-tags.sh`는 4단계와 6단계, `red-on-old.sh`는 5단계). `regression.md`는 5단계에서 복사하라고만 한다 | `grep CLAUDE_SKILL_DIR`로 호출 줄이 SKILL.md에만 있는 것을 확인했다. 이 치환 자체는 돌리지 않았다 |
| SHOULD 4: 5단계에 "이미 고쳤으면 `red-on-old.sh`, 맨 `git stash` 금지" | 5단계에 넣었다 | |
| NIT: execute 행에 한 곳과 회귀 테스트가 줄인 재현 하나라는 기준 | 두 조건과 "그렇지 않으면 직접 고친다"를 행에 적었다 | |
| NIT: 루프 불가 행은 항상 멈추고 요청, tracer는 예외 | 그렇게 고쳤다 | |
| NIT: `check-tags.sh`의 `cd … || exit 2`, 앞뒤 공백 줄 거절, `dirname(tags)` 제외 | 모두 고쳤다. 저장소 밖에서는 폴더 제외가 이름으로만 걸리므로 tags 파일 이름의 `--exclude`를 더했다 | 공백 앞/뒤 줄은 종료 2. 저장소 안 `tmpd/tags` 옆의 `tmpd/notes.txt`에 태그가 있어도 걸리지 않았다. 없는 ROOT는 종료 2. 태그 있음/없음은 세 셸 모두 같았다 |
| NIT: 상대 DIR은 저장소 루트에서 해석 | 사용법과 `regression.md`에 적었다 | |
| NIT: `in-run.md`의 decision-policy 링크 | 상대 링크로 바꿨고 링크 점검에서 깨진 것이 없다 | |
| NIT: `ocs-state-dir` 나열을 한 문장으로 | 줄였다 | |
| NIT: check-tags가 헤더와 겹치는 문장 | 지웠다 | |

리드가 새 scratch 저장소에서 확인한 것(이 라운드의 입력): 스테이징한 수정은 스테이징된 채로 남고 `RESULT old_exit=1 new_exit=0 patch_identical=yes`, 커밋한 수정은 `BASE=HEAD~1`로 동작하고, `BASE=HEAD`를 잘못 주면 "no fix found"로 종료 2다. 나는 이 경로를 돌릴 수 없었다(`git add`와 커밋이 가드에 막힌다). 이번 변경으로 "no fix found" 메시지에 "(is BASE right?)"를 더했다.

`claude plugin validate plugin --strict`는 이 라운드 뒤에도 통과했다.

### 2라운드 (kein:critic)

1라운드 항목은 모두 해소로 판정됐고 SHOULD 하나와 NIT 셋이 남았다. 같은 scratch 복사본에서 `sh`, `bash`, `zsh`로 다시 돌렸다.

| 지적 | 처리 | 확인 |
|---|---|---|
| SHOULD: 첫 다시 적용이 실패하면 `on_exit`이 `reapply`를 또 불러, `-t` 때문에 이미 돌아온 hunk를 다시 되돌려 트리가 섞이고 `.orig`/`.rej`가 흩어진다 | 시도를 `patch` 호출 전에 소진으로 표시한다(`REVERTED=0` 먼저, 실패하면 `REAPPLY_FAILED=1`). `on_exit`은 재시도하지 않고 `REAPPLY_FAILED`면 표시 파일을 남긴다. 되돌리기와 다시 적용 모두 `-t` 대신 `-N`을 쓰고(이미 적용된 hunk를 건너뛴다), dry run도 `-N -R`이다. 복구 문구(실행 첫머리의 거절 메시지와 실패 메시지)에 부분 적용 확인, `*.rej`와 `*.orig` 지우기, `patch -N -p1 < fix.patch`를 적었다. `regression.md`의 "끊겼을 때"도 같은 순서로 고쳤다 | 고친 파일 둘(README.md, .gitignore)을 두고 테스트 명령이 옛 코드 실행 중 README.md를 덮어쓰게 했다. 세 셸 모두 종료 1, "could not re-apply" 메시지는 한 번만 나왔고 `.gitignore`의 수정은 다시 되돌려지지 않고 한 번만 적용됐으며(`git diff --stat`에 `.gitignore | 1 +`), 옮긴 파일은 모두 제자리로, 표시 파일은 남았다. `README.md.orig`와 `README.md.rej`는 실패한 파일에서만 한 번 생겼다. 정상 경로(고친 파일 둘)는 세 셸 모두 `old_exit=1 new_exit=0 patch_identical=yes` |
| NIT: 두 번째 `-t` 점검이 `is_test`를 다시 써서 발동할 수 없고 `tests/.`, `a/../tests/x.py`가 샌다 | 그 점검을 지웠다. 정규화에서 `/.` 끝을 벗기고 존재하는 경로를 `cd`와 `pwd -P`로 정규화해 `..`와 심볼릭 링크를 풀며, 저장소 밖으로 풀리면 종료 2다. 더해서 옮기기가 끝난 뒤 모든 `-t` 경로가 아직 있는지 보고 없으면 옛 코드 실행 전에 중단한다 | `tests/.`, `./tests/./regress/`, `a/../tests/regress`, `../r1/tests/regress` 모두 세 셸에서 `old_exit=1 new_exit=0`이고 `test_y.sh`는 옮겨지지 않았다. `a/../tests/regress`는 정규화 전에는 옛 코드가 종료 3(테스트 파일 없음)이었다. 이것이 두 번째 점검이 실제로 샐 수 있던 경로였고 정규화로 막았다. `../outside`는 종료 2 |
| NIT: `check-tags.sh`가 tags 폴더 전체를 제외해 잘못 둔 `src/tags`가 실제 태그를 숨기고, 저장소 밖의 `--exclude=<basename>`이 `tags`라는 이름의 파일(ctags)을 전부 건너뛴다 | 폴더 제외는 tags가 `.agents/kein/` 아래일 때만, 그 밖은 파일 하나만 제외한다. 저장소 밖에서는 `--exclude`를 없애고 출력에서 그 파일의 줄만 걸러낸다 | 저장소 안 `src/tags`만 있으면 종료 0, 옆에 `src/real.py`에 태그가 있으면 종료 1로 `src/real.py`가 찍혔다. 저장소 밖에서 `other/tags`로 점검할 때 `sub/tags`(이름이 같은 다른 파일)에 태그가 있으면 `sub/b.py`와 `sub/tags` 둘 다 찍혔다(2줄). 세 셸 모두 같다 |
| NIT: `find "$ASIDE" -type f`가 남은 심볼릭 링크를 놓친다 | `! -type d`로 바꿨다 | `aside/`에 깨진 심볼릭 링크만 있어도 세 셸 모두 시작을 거절했다. KILL 뒤 다시 돌리면 종료 2, 손으로 복구한 트리는 처음과 같았다(세 셸) |

`claude plugin validate plugin --strict` 통과.

## 재시험 반영

블라인드 재시험 8런(Opus, Sonnet × bare, explicit × 버그 C, D, 셀당 n=1)의 채점 결과를 `.agents/docs/skills/diagnose/261201-blind-retrial.md`에 기록했다. 증거가 가리킨 결함 넷을 고쳤다. 아래 어느 것도 다시 시험하지 않았다. 새 문구는 같은 fixture로 재면 답을 아는 상태가 되므로 새 fixture가 필요하다.

| 결함 | 증거 | 고친 것 | 시험 |
|---|---|---|---|
| 1. 같은 원인의 다른 자리를 훑지 않는다 | 틀린 런 하나(oe-C)가 `summary.py`를 "다른 버그 … 말씀하신 문제가 아니라서" 고치지 않았다. 2단계가 "다른 버그를 잡으면 다른 수정을 한다", 6단계가 "원래 재현이 더는 재현되지 않는다"만 물었다. bare 런은 둘 다 고쳤다 | 2단계: 원인이 다른 별개의 실패만 다른 버그이고, 같은 원인을 소비하는 자리는 다른 버그가 아니라고 적었다. 4단계: 원인이 서면 바뀐 계약의 호출자, 같은 값을 읽는 코드, 복사한 패턴을 찾아 목록을 만들고 자리마다 고치거나 이유와 보고하며 "말씀하신 문제가 아니라서"는 이유가 아니라고 적었다. 5단계: 그 자리도 회귀 테스트(메커니즘 단언 하나가 덮으면 충분). 6단계: 목록 확인 항목. `format.md`: "같은 원인의 다른 자리" 줄 | 안 함 |
| 2. 직접 고치기와 execute의 크기 기준 | explicit C 둘 모두 넘기지 않았다. se-C는 두 함수, 두 파일을 고치고 "두 줄이고 줄인 재현 하나"로 정당화했고 oe-C는 한 자리만 고쳤다 | **크기 기준을 없앴다. 리드 판단이고 오너 확인이 필요하다.** 기본은 직접 고침(리드나 executor)과 "독립 리뷰 없음" 보고. `/kein:execute`로 넘기는 것은 살아 있는 execute 런이 있을 때(런 안 행, `in-run.md`), 사용자가 요청했을 때, 수정이 버그를 넘어 동작을 바꿀 때(공개 API나 계약 변경, 마이그레이션)다. 호출자를 맞춰 고치는 것은 같은 버그의 수정이다. 경로 표의 일반 행과 execute로 넘김 행, `regression.md`의 "수정을 누가 하나"를 맞췄다. 보고 필수 5번과 `briefs.md`는 이미 맞아서 그대로다 | 안 함 |
| 3. description이 호출을 막는다 | bare 0/4 호출. 원인이 저장소의 마지막 커밋에 있었고 3/4가 처음 세 호출 안에 커밋을 읽고 바로 고쳤다 | 두 번 고쳤다(최종은 critic 반영 뒤). 최종: "neither the error text nor a change just made in this conversation (yours or the user's) shows the cause; the repository's earlier commits do not count as the cause being stated". 제외 문구는 "whose cause the error or a change made in this conversation already states". 처음 고친 "an edit you made in this session"은 사용자가 방금 한 변경이나 "내가 고친 뒤로 테스트 X가 깨졌다"류의 꺼져야 하는 후보를 다시 켤 수 있어, 대화 안의 변경(누가 했든)과 저장소 이력을 가르는 말로 바꿨다. 나머지는 그대로다. **트리거 효과는 측정하지 않았다.** 문구가 원인인지 스킬 호출 성향이 낮은 탓인지는 기록으로 가를 수 없다 | 안 함 |
| 4. 계측이 없을 때 `check-tags.sh` | 계측을 넣지 않은 explicit 4개 모두 6단계를 지킬 수 없어 `grep DEBUG`로 대신했다(스크립트는 빈 `tags`에 종료 2) | 처음에는 "건너뛰고 '계측 없음'"이라 썼으나 critic이 근거 없는 주장이라고 짚었다. 스크립트가 `tags`가 없거나 비어 있으면 변경분(`git diff HEAD`의 추가 줄, 추적되지 않는 파일. 저장소 밖에서는 ROOT 전체)에서 `[DEBUG-`를 찾아 하나도 없을 때만 "no instrumentation"과 종료 0, 있으면 종료 1과 위치를 낸다. 본문은 두 경우 모두 같은 명령을 부르게 했다. 보고의 계측 제거 줄에는 그 출력을 쓴다 | 세 셸 모두: 없는 `tags`와 빈 `tags`가 깨끗한 트리에서 종료 0, 추적 파일에 `[DEBUG-` 줄을 더하면 종료 1과 `+x [DEBUG-zz11]`, 이름에 공백이 있는 추적되지 않는 파일의 `[DEBUG-`는 종료 1과 `lab/new dbg.py:1:…`. 저장소 밖에서 깨끗하면 종료 0, `sub/b.py`에 있으면 종료 1. 저장소 밖은 새것과 옛것을 가르지 못해 있던 `[DEBUG-` 문자열에도 걸린다 |

`claude plugin validate plugin --strict` 통과, 상대 링크 이상 없음. SKILL.md는 211줄 16,463바이트가 됐다.

오너에게: 결함 2의 판정(크기 기준 삭제)은 이 스킬이 execute를 거치는 경우를 크게 줄인다. 직접 고침이 기본이 되므로 독립 리뷰가 필요한 큰 수정에서도 리뷰 없이 끝날 수 있다. 위 둘 다(크기 기준이 오독되고 우회된 증거와, 기준을 지웠을 때 리뷰가 빠지는 비용)를 같이 본 판단이 필요하다.

critic 반영(재시험 변경에 대한 REVISE: SHOULD 넷, NIT 하나):

| 지적 | 처리 |
|---|---|
| S1 description이 "내가 고친 뒤로 테스트 X가 깨졌다"를 다시 켠다 | 위 3행대로 "이 대화에서 방금 한 변경(내가 했든 사용자가 했든)"과 "저장소의 이전 커밋"을 갈랐다. 제외 문구도 맞췄다 |
| S2 수정 브리프에 같은 원인의 다른 자리가 없다 | `briefs.md`에 `같은 원인의 다른 자리: <자리 — 그 자리의 확인 명령>` 필드를 더하고 완료 조건에 "모두 고쳤거나 이유와 보고, 고친 자리마다 수정 전에 빨간 회귀 테스트(메커니즘 단언 하나가 덮으면 충분)"를 더했다 |
| S3 같은 원인 탐색의 범위 | 4단계를 다시 썼다. 범위는 바뀐 심볼, 계약, 값의 호출자와 읽는 코드, 그리고 probe나 루프가 틀렸다고 보여 준 복사본이다. 자리마다 수정 전에 그 자리의 빨강을 보고 고친다. 모양만 비슷한 자리는 고치지 않고 "의심, 확인 안 됨"으로 보고한다. 원인이 닿지 않는 코드의 복사된 패턴을 바꾸는 것은 동작 변경이므로 execute 규칙을 따른다 |
| S4 "계측 없음"에 근거가 없다 | 위 4행 |
| NIT 줄이는 경우 | 줄이는 경우 절 끝에 "같은 원인의 다른 자리 찾기(4단계)도 줄이지 않는다"를 더했다 |

`claude plugin validate plugin --strict` 통과, 상대 링크 이상 없음.

### 트리거 eval 후보 (제안, 미측정)

v5의 후보(`261130-diagnose-draft-v5.md`)에 더한다.

켜져야 하는 것:
- 원인이 저장소의 마지막 커밋에 있는 버그 보고. 예: "주간 청구서에 다음 주 월요일 근무가 들어간다. 원인을 찾아 줘." 재시험의 fixture C, D처럼 마지막 커밋이 원인이고 에러 문구가 없는 보고다. 새 fixture로 써야 한다.

꺼져야 하는 것(유지):
- "내가 고친 뒤로 테스트 X가 깨졌다." 이 대화에서 방금 한 변경이 원인을 보여 준다.

## 열린 점

v5의 열린 점(한 곳 기준, `--why-irreversible`, 본문 언어, HITL을 사용자가 어떻게 돌리나, 외부 시스템 문서 먼저, 3/p 규칙, 트리거와 모델 호출, 역할 디스패치 0, 루프 전에 읽기, 재시험 fixture)은 이 변경으로 닫히지 않았고 `261130-diagnose-draft-v5.md`와 4판에 있는 그대로다. 이 판에서 더한 것:

- **reference 읽기.** 본문이 줄어 경로별 규칙이 reference로 갔다. 모델이 경로 표를 보고 해당 reference를 실제로 여는지는 모른다. 열지 않으면 5단계의 N 규칙이나 성능 임계값이 빠진다. 5단계 본문에 핵심 세 줄과 1단계 종료 조건에 판정 기준을 남긴 것은 이 위험 때문이다. 재야 한다.
- **스크립트의 호출 경로.** `${CLAUDE_SKILL_DIR}` 치환은 오너가 plugin과 project 스킬에서 `claude -p`로 확인했다고 한 것이다. 이 변경이 그것을 다시 확인하지는 않았다. 워커 세션에서 스크립트가 도는지(실행 권한, 가드)도 시험하지 않았다. 두 스크립트에 실행 비트를 주었으나 `sh`로 부르게 썼으므로 필수는 아니다.
- **`red-on-old.sh`는 git 저장소를 요구하고 BASE를 리드가 정한다.** 이미 커밋한 수정에서 BASE를 틀리면 패치가 비거나 다른 변경을 되돌린다. 본문은 "수정 전 커밋"이라고만 적었다.
- **표 안의 한 줄에 여러 문장.** 표와 브리프 서식은 한 줄에 여러 문장이 있다. 오너의 "한 문장 한 줄"이 표에도 해당하는지 알려 주면 맞춘다.
- **ship checklist.** `plugin/hooks/spawn-guard.py`의 `DISPATCHING_SKILLS`에는 `"diagnose"`가 이미 있다(grep으로 확인). 스킬 목록 문서(`docs/*/reference/skills.md`, README)는 열어 보지 않았다.
- **작업 트리의 다른 변경.** 작업 시작 때 `git status`는 깨끗했는데 끝에는 `plugin/skills/execute/SKILL.md` 수정과 `verify-app` 아래 새 파일이 보인다. 이 변경이 한 것이 아니다.
- **다중 파일 직접 수정의 독립 리뷰.** 크기 기준을 없애면서 큰 수정도 직접 고치고 "독립 리뷰 없음"으로 끝날 수 있다. 직접 고친 뒤 `kein:code-reviewer` 한 번을 더할지는 오너가 정한다. 이 변경은 더하지 않았다.
- **같은 원인 탐색의 경계.** "모양만 비슷한 자리"와 "복사본이 틀렸다고 보여 준 자리"의 선은 내가 그은 것이고 시험하지 않았다. 너무 좁으면 같은 원인의 자리를 놓치고(oe-C), 너무 넓으면 요청 밖의 코드를 고친다. 새 fixture(같은 원인이 세 자리, 모양만 비슷한 자리 하나)로 재야 한다.
