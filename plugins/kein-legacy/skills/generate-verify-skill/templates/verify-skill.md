---
name: verify-<app>
description: <한 줄로. 앱 이름, 표면, 이 스킬이 앱을 띄우고 모는 스킬이라는 것, 언제 부르는지. 여러 줄 블록(`>-`, `|`)을 쓰지 않는다.>
---

# <app> 검증

이 스킬이 낡았으면(Launch나 Drive가 이 앱과 맞지 않으면) kein 플러그인이 있는 환경에서 `/kein-legacy:generate-verify-skill maintain`으로 새로 고친다.

기능 지도는 [features/README.md](features/README.md)다. 몰기 전에 색인을 읽고 맞는 기능 파일을 레시피로 쓴다.

## Launch

<검증용으로 앱을 띄우는 명령. 이 인스턴스만의 포트, 데이터 디렉터리, 인스턴스 안으로 돌린 TMPDIR. 준비됨을 아는 법. 종료. 작성자 머신에서 이미 있던 전제.>

호출은 저장소 루트에서 하고, 아래 세 줄은 한 Bash 호출 안에서 이 순서로 돌린다. 셸 변수는 다음 호출에 남지 않으니 출력된 경로를 이후 호출에 그대로 쓴다.

```sh
RUN=$(sh .claude/skills/verify-<app>/scripts/cleanup-guard.sh new <app>)
sh .claude/skills/verify-<app>/scripts/sidefx.sh mark "$RUN"
sh .claude/skills/verify-<app>/scripts/launch.sh "$RUN"
```

`launch.sh`는 실행 디렉터리를 받아 쓰고 만들지 않는다. 인스턴스의 `TMPDIR`은 `"$RUN/tmp"`, 상태 파일과 pid 파일은 `"$RUN"` 바로 아래에 둔다. launch는 `RUN` 경로를 출력한다.

## Doctor

<읽기 전용 점검 하나의 명령과 기대 출력. 뭔가 이상할 때마다 먼저 돌린다.>

## Drive

<이 저장소의 실제 선택자와 명령으로 쓴 하네스 레시피.>

## Evidence

증거 위치: `<EVIDENCE>/<기능>/<실행 id>/` (<무시되는 경로다 | git이 아님>). Cleanup은 여기를 건드리지 않는다.

증명 기준: <실제 사용자 경로, 동작과 결과 상태, 부작용, 모의와 dry-run의 관찰.>

증명 실행은 증거 디렉터리를 만든 직후, Launch 전에 저장소 최상위에서 부른다: `sh .claude/skills/verify-<app>/scripts/stale.sh --mark <EVIDENCE>/<기능>/<실행 id>/run-start . .claude/skills/verify-<app>`. 이 호출이 `run-start`와 파일 목록을 남긴다.

바깥 쓰기 점검은 드라이브 뒤, 인스턴스를 내린 뒤, 파일을 지우기 앞에서 낸다. 점검 위치: <소스에서 찾은 위치 목록>, 하네스 셸의 `$TMPDIR`, 인스턴스의 `TMPDIR`.

```sh
sh .claude/skills/verify-<app>/scripts/sidefx.sh after <실행 디렉터리> <위치>...
```

차이 목록을 증거 위치에 복사해 둔다. 인스턴스가 떠 있을 때 남아 있던 항목은 지우기 전에 목록으로 남긴다.

## Cleanup

순서는 (1) 인스턴스 내리기, (2) `sidefx.sh after`와 목록 보존, (3) 지우기다. 내린 뒤에도 남은 항목이 앱 결함 후보다.

```sh
RUN='<Launch가 출력한 실행 디렉터리>'
sh .claude/skills/verify-<app>/scripts/cleanup-guard.sh stop "$RUN/pids"
sh .claude/skills/verify-<app>/scripts/sidefx.sh after "$RUN" <위치>...
sh .claude/skills/verify-<app>/scripts/cleanup-guard.sh rm "$RUN" <증거 위치> <지울 경로>...
```

<`cleanup.sh`가 위 세 단계를 묶는다면 그것을 부르는 한 줄. 증거 위치는 아직 없어도 된다. 증거는 지우지 않는다.>

## Helpers

모든 호출은 저장소 루트에서 `sh <경로>`로 부른다. 스크립트가 다른 스크립트를 부를 때는 `"$(dirname "$0")/<이름>"`을 쓴다.

- `scripts/launch.sh <실행 디렉터리>`, `scripts/doctor.sh`, <그 밖의 스크립트>: <호출 방법과 출력>
- `scripts/sidefx.sh`: `mark <실행 디렉터리> [<이름>]`, `after <실행 디렉터리> [-m <이름>] <위치>...`. 차이는 `<실행 디렉터리>/sidefx-after-<이름>.txt`에도 쓴다.
- `scripts/stale.sh`: `--mark <run-start 경로> [<경로>...]`(증명 실행이 Launch 전에), `<run-start 경로>`(바뀐 파일, `new:`, `deleted:`를 낸다).
- `scripts/cleanup-guard.sh`: `new <app>`, `check <실행 디렉터리> <증거 위치>`, `rm <실행 디렉터리> <증거 위치> <경로>...`, `stop <pid 파일>`. `.verify-run` 표시가 없는 디렉터리와 `$HOME`, `$TMPDIR`, 저장소 최상위, 현재 디렉터리를 품은 디렉터리는 지우지 않는다. 표지가 있는데 `after` 결과가 없으면 `rm`을 거절한다.
