# 기여하기

[English](../en/contributing.md) | **한국어**

이 페이지는 하네스 자체를 바꾸는 사람을 위한 것입니다. 이 리포지토리에서 작업하는 에이전트가 읽는 `AGENTS.md`의 규칙을 다시 정리하고, 이유와 도구 목록을 더합니다. 구조의 설계 배경은 [아키텍처](architecture.md)를 참고하십시오.

## 배포되는 것과 배포되지 않는 것

- `plugins/kein-legacy/`(`kein-legacy` 플러그인)과 `plugins/kein-findings/`(`kein-findings` 플러그인)만 설치됩니다. `agents/`, `dev/`, `docs/`, `.agents/`는 배포되지 않습니다. 하네스가 실행 중에 쓰는 것은 `plugins/kein-legacy/`에, 하네스를 빌드하고 검사하는 것은 `dev/`에 둡니다.
- `plugins/kein-legacy/bin/`에는 `ocs`만 둡니다. 거기 있는 모든 파일은 플러그인이 켜진 모든 프로젝트에서 Bash PATH에 오릅니다.
- 새 `ocs` 서브커맨드는 `plugins/kein-legacy/libexec/ocs-<name>`의 실행 파일입니다. 첫 `#:` 주석 줄이 `ocs help`의 요약이 됩니다. 둘 이상의 서브커맨드가 공유하는 코드는 `plugins/kein-legacy/libexec/lib/`에 둡니다.
- 개발 명령은 `dev/libexec/<name>`의 실행 파일이며 `dev/kein-dev <name>`으로 실행합니다. `ocs` 아래의 어떤 것도 `dev/`를 참조하지 않습니다.

## 역할 바꾸기

역할은 파일 하나, `agents/<role>.md`이며 frontmatter 필드 `description`, `tier`, `sandbox_mode`와 그 뒤의 프롬프트 본문으로 이루어집니다. frontmatter를 포함해 그 파일을 편집하십시오. `plugins/kein-legacy/agents/`와 `plugins/kein-legacy/agents.json`은 렌더 출력이므로 손으로 편집하지 마십시오.

편집한 뒤에는 다음을 실행합니다.

```sh
dev/kein-dev render-agents
dev/kein-dev check-agents
```

`render-agents`는 렌더된 서브에이전트와 매니페스트를 다시 생성합니다. `check-agents`는 임시 디렉터리에 다시 렌더해 커밋된 사본과 diff를 떠서, 드리프트가 있으면 실패합니다. 기록된 해시가 없는 이유는 [아키텍처](architecture.md#역할-라이브러리와-렌더)를 참고하십시오.

프롬프트 산문에 모델 이름을 쓰지 마십시오. 모델은 frontmatter의 역할 `tier`에서 옵니다. 역할의 frontmatter 키는 `description`, `tier`, `sandbox_mode`로 제한되며 각각 정확히 한 번 씁니다. 티어의 모델과 노력, 역할 자신의 노력은 역할 파일이 아니라 `plugins/kein-legacy/libexec/lib/tiers.sh`에 있으며, 역할 파일에 `effort:` 줄이 있으면 `render-agents`가 거부합니다.

## 상태와 기록

- 런 상태와 작업 산출물은 `ocs state-dir`이 출력하는 디렉터리, `.agents/kein/` 아래에 둡니다. `runs/`는 임시입니다. `requirements/`, `plans/`, `handoff/`는 남기는 기록입니다.
- `.agents/kein/reports/`에는 `ocs team` 워커 런마다 `<run name>.md` 하나, 그리고 다른 프로젝트의 세션이 하네스에 남기는 보고서가 모입니다. 보고서가 문제를 일으키면, 예를 들어 이 체크아웃에서 실행 중인 런의 fingerprint를 움직이거나 `git status`를 더럽히면, 이 디렉터리를 `.gitignore`에 넣으십시오. `.agents/` 아래에서 `.gitignore`가 현재 제외하는 것은 `.agents/kein/runs/`뿐입니다.
- 에이전트가 꾸준히 읽는 문서는 `.agents/docs/`에 둡니다. 이 문서처럼 1.x에 대해 사람이 읽는 문서는 `plugins/kein-legacy/docs/`에 둡니다. 영어 원본은 `en/`에, 한국어 번역은 `ko/` 아래 같은 상대 경로에 있고, `README.md`는 `README.ko.md`와 같은 방식으로 짝을 이룹니다. 한쪽을 바꾸면 같은 커밋에서 다른 쪽도 바꾸십시오.
- 스킬의 측정 결과는 `.agents/docs/skills/<skill>/YYMMDD-<topic>.md`에 둡니다. 보류한 일은 같은 폴더의 `open.md`에, 어느 스킬에도 속하지 않으면 `.agents/docs/open-threads.md`에 둡니다. 항목이 닫히면 지우지 말고 같은 폴더의 `closed.md` 또는 `.agents/docs/closed-threads.md`로 옮기십시오.

## 스킬이나 프롬프트 바꾸기

규칙이 있어야 하는지는 `/kein-legacy:deliberate`로 판단합니다. 이것은 판정에 이르고 아무것도 편집하지 않으며, 편집은 그 뒤에 `kein-legacy:standing-prompt` 스킬인 상시 프롬프트 규칙, 곧 모든 에이전트 지침 파일을 쓰는 방식을 규정하는 규칙에 따라 이루어집니다. 에이전트가 어떻게 일하길 바라는지를 서술하는 규칙은 낡았다는 신호를 받지 못하므로, 규칙을 더하려면 잠깐의 저항이, 빼려면 증거가 필요합니다.

프로젝트 스킬 `/sharpen`은 스킬이나 프롬프트를 바꿔야 하는지 증거로 판단하며, 편집이 아니라 판정을 만듭니다.

`kein-dev bump-version`은 kein 스킬이 `plugins/kein-legacy/hooks/spawn-guard.py`에서 디스패치 또는 비디스패치로 분류되어 있지 않으면 릴리스를 거부하므로, 새 스킬은 거기에 분류해야 합니다. `dev/kein-dev check-spawn-guard`도 같은 조건에서 실패합니다.

## 평가

평가 케이스는 다음으로 실행합니다.

```sh
dev/kein-dev eval --case <name>
```

케이스는 `dev/eval/cases/<name>/`에 있습니다. 케이스는 `case.yaml`, 픽스처, 채점기, 그리고 정상 및 비정상 산출물이 있는 셀프 테스트를 담습니다. `--self-test`는 arm을 시작하지 않고 결정적 채점기가 여전히 대상을 감지하는지 증명하며, 여기에 `--judge`를 더하면 모델이 판정하는 채점기도 검사합니다. `--variant NAME=GITREF`는 arm을 커밋 시점의 하네스로 정의하며 프롬프트의 두 버전을 비교할 때 씁니다. `--runs`는 arm당 반복 횟수를 정합니다. 나머지는 `dev/kein-dev eval --help`로 확인하십시오.

eval 런 디렉터리는 허브의 `../eval/`에 만들어지며 리포지토리 밖입니다(`KEIN_EVAL_ROOT`가 위치를 옮깁니다). 밖이어야 하는 이유는 Claude Code가 작업 디렉터리에서 파일시스템 루트까지 모든 `CLAUDE.md`를 읽으므로, 리포지토리 안의 런 디렉터리는 이 리포지토리의 `CLAUDE.md`를 모든 arm에 넣게 되기 때문입니다. 허브나 그 위에 `CLAUDE.md`가 있으면 eval은 실행을 거부합니다.

## 개발 명령

`dev/kein-dev help`가 이것들을 나열합니다. 아래 목적은 각 명령의 `dev/libexec/` 파일의 첫 `#:` 줄을 요약한 것이며, 전체 줄은 `dev/kein-dev help`에 있습니다. 이름이 `check-`로 시작하는 명령은 실패하면 0이 아닌 값으로 종료합니다. `check-execute-state`, `check-flow`, `check-fsd-flow`, `check-fsd-hooks`, `check-fsd-state`, `check-toss`는 `--list`로 섹션을 나열하고 `--only <name>[,<name>...]`로 일부만 실행할 수 있습니다.

| 명령 | 목적 |
| :--- | :--- |
| `bump-version` | 플러그인 하나의 `plugin.json` 버전을 옮깁니다. 1.x 버전은 `plugins/kein-legacy/`, 2.x 버전은 `plugins/kein/`에 적용합니다. 그 플러그인의 검사(`check-spawn-guard` 또는 `check-kein`)가 실패할 때와 `dev`가 아닌 브랜치에서 실행할 때는 거부합니다. |
| `check-agents` | 렌더된 에이전트가 역할 라이브러리에서 드리프트했으면 실패합니다. |
| `check-bg-shell-watch` | 백그라운드 셸 감시기에 합성 시작 및 Stop 페이로드를 주고, 그 알림이 움직이면 실패합니다. |
| `check-cleanroom` | `ocs cleanroom`과 `ocs ask --confine`이 자신을 넓히는 것을 거부하고 프로파일로 시작하는지 검사합니다. macOS 전용이며 모델을 호출하지 않습니다. |
| `check-codex-git-sandbox` | `ocs team`이 Codex 워커를 시작하는 샌드박스에서 워커가 일반 체크아웃과 워크트리 모두에서 git 상태를 바꿀 수 없음을 측정합니다. |
| `check-codex-vanilla` | `codex_vanilla_args` 아래에서 Codex 레인이 보는 것을 렌더하고, 운영자의 플러그인, 앱, MCP 서버, 메모리가 여전히 닿으면 실패합니다. |
| `check-eval-launch` | arm의 명령줄이 실행이 요청한 것만 정확히 담고 기본으로는 아무것도 담지 않음을 증명합니다. |
| `check-eval-retire` | 끝난 eval 런이 비계를 버리고 모든 트랜스크립트를 남기는지 증명합니다. |
| `check-execute-state` | execute 상태 머신이 도출할 수 있는 것을 도출하면서도 오래된 후보를 여전히 거부함을 증명합니다. |
| `check-findings` | findings 검사기에 깨끗한 저장소와 위반별 저장소를 하나씩 주고, `kein-findings` 트리가 규칙을 지키지 않게 되면 실패합니다. 규칙은 `bin/`에 `findings`만 있고, 플러그인의 어느 파일도 `ocs`, `CLAUDE_PLUGIN_ROOT`, 개인 경로를 언급하지 않으며, `marketplace.json`에 `version` 필드가 없다는 것입니다. |
| `check-flow` | ralplan이나 execute 런이 fsd 런에 합류하는 데 쓰는 flow-pointer 도우미가 명세대로 동작함을 증명합니다. |
| `check-fsd-flow` | 자신의 포인터로 흐름에 합류했거나 손으로 고정된 ralplan 및 execute 런에 대해 fsd의 close, halt, resume, guard, attach, enter를 구동합니다. |
| `check-fsd-hooks` | fsd의 단계 전환 훅에 픽스처 상태에 대한 합성 Stop, PreToolUse, PostToolUse JSON을 주고, 나열된 케이스가 더 이상 성립하지 않으면 실패합니다. |
| `check-fsd-state` | fsd 상태 머신을 실제 픽스처 상태로 구동하고, 불변식이 더 이상 성립하지 않으면 실패합니다. |
| `check-git-guard` | git 가드에 거부해야 하는 워커 호출과 그렇지 않은 호출을 주고, 어느 쪽이든 움직이면 실패합니다. |
| `check-lane-guard` | 레인 가드에 거부해야 하는 리뷰어 호출과 그렇지 않은 호출을 주고, 어느 쪽이든 움직이면 실패합니다. |
| `check-ocs-launch` | 티어마다 `ocs ask`와 `ocs team --check`가 무엇을 실행할지를 스텁 `codex`, `orca`, `agy` 아래에서 확인합니다. 모델은 호출하지 않습니다. |
| `check-paralplan-state` | paralplan 보드와 toss 게이트(풋프린트 포함), 병합 기록을 스텁 `orca` 아래에서 구동하고, 보드 쓰기를 잃거나 거부의 종료 코드가 바뀌거나 인용된 명령줄이 더 이상 파싱되지 않으면 실패합니다. |
| `check-prompt-layers` | 각 진입점과 오버라이드에서 리드와 워커에 대한 프롬프트 레이어 훅을 실행하고, 프롬프트가 받아선 안 되는 세션에 닿거나 받아야 하는 세션에 닿지 못하면 실패합니다. |
| `check-ralplan-state` | 전체 RALPLAN 런을 상태 머신으로 구동하고, 불변식이 더 이상 성립하지 않으면 실패합니다. |
| `check-spawn-guard` | 스폰 가드에 거부해야 하는 워커 호출과 그렇지 않은 호출을 주고, 어느 쪽이든 움직이면 실패합니다. |
| `check-stage-flags` | fsd의 `STAGE_FLAGS` 표, `STAGE_FLAG_ALIASES`와 interview, ralplan, execute, fsd의 `argument-hint` 줄이 어느 단계가 어떤 플래그를 받는지, 그 플래그가 어떤 값을 받는지에 대해 서로 어긋나면 실패합니다. |
| `check-standing-prompt-guard` | 상시 프롬프트 가드에 에이전트가 `kein-legacy:standing-prompt` 스킬을 호출할 때까지 거부해야 하는 지침 파일 편집과 그렇지 않은 편집을 각 에이전트별로 주고, 어느 쪽이든 움직이면 실패합니다. |
| `check-toss` | `toss.sh`를 스텁 orca 아래에서 모드, 묶인 플래그, 거부, ralplan 뒤 execute 체인, `--in`, `ocs report-back`으로 구동하고, 어느 하나라도 성립하지 않으면 실패합니다. |
| `check-waiver-lock` | waiver 잠금에 그것을 여는 입력 줄과 거부해야 하는 Bash 호출을 주고, 어느 쪽이든 움직이면 실패합니다. |
| `eval` | 고정된 픽스처에 대해 스킬 변형의 A/B 평가를 실행하거나, `--case`로 채점되는 케이스를 실행합니다. |
| `render-agents` | 정식 역할 라이브러리를 벤더의 에이전트 정의로 렌더합니다. |

`kein-dev`가 내보내는 세 루트(`KEIN_ROOT`, `KEIN_REPO_ROOT`, `KEIN_DEV_ROOT`)는 [아키텍처](architecture.md#세-루트)에 설명되어 있습니다. `check-codex-*` 명령은 `codex`가 설치되어 있지 않으면 아무것도 측정하지 않았다고 출력하고 0으로 종료합니다.

## 개발용 환경 변수

이 변수들은 개발 도구만 읽습니다.

| 변수 | 효과 |
| :--- | :--- |
| `KEIN_ROLE_LIBRARY` | `render-agents`가 이 체크아웃의 `agents/` 대신 다른 역할 라이브러리를 보게 합니다. `eval`이 이것을 설정해 `--variant` arm이 자기 커밋의 역할 프롬프트에서 렌더하게 합니다. |
| `KEIN_ROLE_MANIFEST` | `render-agents`가 역할 frontmatter 대신 별도 매니페스트 파일을 읽게 합니다. frontmatter가 이 필드들을 담기 전의 커밋을 위한 것입니다. |
| `KEIN_TIER_MODEL` | `render-agents`가 모든 티어를 Claude 모델 하나로 매핑하게 해서, 차이를 보는 평가가 스킬뿐 아니라 모델로도 달라지지 않게 합니다. |
| `KEIN_TIER_EFFORT` | `render-agents`가 모든 역할에 노력 수준 하나를 주게 하거나, `session`이면 아무것도 주지 않아 모든 서브에이전트가 리드의 수준을 따르게 합니다. `eval`은 `KEIN_TIER_MODEL`과 함께 `session`을 설정합니다. |
| `KEIN_AUTOCOMPACT_WINDOW` | 설정되어 있으면 `render-agents`에서 `CLAUDE_AUTOCOMPACT_WINDOW` 대신 쓰이고, 빈 값이면 `autoCompactWindow` 줄을 렌더하지 않습니다. `eval`은 이 값을 비워, 비교군 서브에이전트에 없는 상한이 어떤 역할에도 붙지 않게 합니다. |
| `KEIN_EVAL_ROOT` | eval 런 디렉터리를 기본값 `../eval`에서 옮깁니다. |

그 밖의 것은 이 변수들을 설정하지 않아야 합니다. 파생 루트 `KEIN_REPO_ROOT`와 `KEIN_DEV_ROOT`는 `kein-dev`가 직접 내보냅니다.

## 검증

```sh
claude plugin validate plugin                     # kein manifest
claude plugin validate plugins/kein-findings            # kein-findings manifest
dev/kein-dev check-agents                         # rendered agents match the role library
dev/kein-dev check-findings                       # findings checker and kein-findings tree
```

매니페스트는 `--strict` 없이 검증합니다. `--strict`가 더하는 경고는 claude.ai 게시 요건(`bin/`에 파일을 두지 않을 것, 아이콘, 개인정보 처리방침 URL)이고, 이 플러그인은 `ocs`를 일부러 `bin/`에 두며 marketplace로 설치되므로 `--strict`는 어느 트리에서나 실패합니다.

바꾼 것을 다루는 `check-*` 명령을 실행하십시오.

## 커밋

메시지는 conventional prefix 뒤에 무엇이 바뀌었는지를 말하는 문장으로 씁니다. 예를 들면 `feat(execute): ...`입니다.

이 리포지토리에서 에이전트는 한 작업 단위가 검증되면 요청을 기다리지 않고 커밋합니다. 작업은 `dev` 브랜치에서 하며, 커밋이 검증되면 에이전트가 `dev`를 push해도 됩니다. `main`은 marketplace 설치가 읽는 브랜치이므로, 릴리스할 때 `bump-version` 스킬이 `dev`로 fast-forward하는 경우에만 움직이고 `main`에 직접 커밋하지 않습니다.

## 릴리스

버전은 `bump-version` 스킬로 올립니다. 스킬의 스크립트 `.claude/skills/bump-version/scripts/release.sh`가 릴리스 노트를 사이에 두고 두 단계로 실행됩니다. `prepare <new-version>`은 `dev/kein-dev bump-version <new-version>`을 실행하며, 그것이 1.x 버전이면 `plugins/kein-legacy/`, 2.x 버전이면 `plugins/kein/`의 `plugin.json`을 갱신합니다. 버전은 이곳에만 적습니다. `.claude-plugin/marketplace.json`에 없는 플러그인이면 `prepare`가 거부합니다. 이 명령은 `dev`가 아닌 브랜치에서는 실행을 거부합니다. 이어서 `prepare`가 매니페스트를 `dev`에 `chore: <new-version>`으로 커밋하고, `publish <new-version>`이 `dev`를 push한 뒤 `origin/main`을 그 커밋으로 fast-forward하고, bump 커밋에 `v<new-version>` 태그를 달아 GitHub release를 만듭니다. `2.0.0-beta.2` 같은 버전은 prerelease로 표시합니다. `main`에 `dev`에 없는 커밋이 있으면 fast-forward가 거부되고, 스킬은 force-push하지 않고 멈춥니다. `kein-findings` 플러그인은 `plugins/kein-findings/.claude-plugin/plugin.json`에 자체 버전을 가지며, `bump-version`은 이것을 건드리지 않습니다.

마켓플레이스 설치는 버전 문자열이 움직인 뒤에만 새 커밋을 받습니다. [버전 함정](architecture.md#버전-함정)을 참고하십시오.
