# 설정

[English](../../en/reference/configuration.md) | **한국어**

이 페이지는 하네스가 무엇을 읽고, 무엇을 쓰고, 어떤 환경 변수에 반응하고, 어떤 훅을 등록하는지 정리합니다. `<config home>`은 `$CLAUDE_CONFIG_DIR`이 설정되어 있으면 그 값, 아니면 `~/.claude`입니다. `<repo>`는 작업 중인 프로젝트의 루트입니다.

## 환경 변수

사용자나 운영자가 설정할 수 있는 변수입니다.

| 변수 | 읽는 곳 | 효과 |
| :--- | :--- | :--- |
| `KEIN_LEAD_PROMPT` | `SessionStart` 훅 | 리드 프롬프트의 코어 파일을 교체합니다. 절대 경로나 `~/`로 시작하는 경로를 주십시오. 값 `none`은 레이어를 포함해 리드의 모든 프롬프트를 끕니다. |
| `KEIN_WORKER_PROMPT` | `SubagentStart` 훅 | 워커 프롬프트에 대해 같은 역할을 합니다. |
| `KEIN_STATE_ROOT` | `ocs state-dir`, 프롬프트 레이어, fsd 훅 | 프로젝트 루트를 고정합니다. 상태는 `$KEIN_STATE_ROOT/.agents/kein`으로 해석되고, 프로젝트의 프롬프트 레이어도 거기서 읽습니다. `CLAUDE_PROJECT_DIR`과 git 최상위보다 우선합니다. `ocs team`은 시작하는 워커에 대해 이것을 워커의 워크트리로 설정합니다. |
| `KEIN_CODEX_HOME` | `ocs ask`, `ocs team` | 레인이 자격 증명을 위해 사용하는 Codex 홈. 기본값은 `~/.codex`입니다. 고정되며 환경에서 상속하지 않으므로, 단발 호출이 다른 Codex 홈에 있는 리드 튜닝을 가져오지 않습니다. |
| `KEIN_CODEX_VANILLA` | `ocs ask`, `ocs team` | `off`로 설정하면 Codex를 홈 그대로 시작합니다. 기본적으로 시작할 때 플러그인, 앱, 메모리, 알리미, 홈의 `config.toml`이 선언한 모든 MCP 서버를 끕니다. 홈의 `hooks.json`과 `AGENTS.md`는 그래도 워커에 닿습니다. Orca가 워커가 유휴 상태가 된 것을 보려면 훅이 필요하고, 어떤 설정 키도 `AGENTS.md`를 리포지토리의 것과 따로 분리하지 못하기 때문입니다. |
| `KEIN_FINDINGS_DIR` | `findings` | findings 루트. 기본값은 `~/.agents/findings`입니다. 둘 다 없으면 `findings where`는 3으로 종료합니다. |
| `KEIN_STANDING_PROMPT_GUARD` | `standing-prompt-guard.py` | `0`, `false`, `off` 중 하나로 설정하면 지침 파일에 대한 편집 시점 가드를 끕니다. 다른 값이거나 설정하지 않으면 켜져 있습니다. |
| `KEIN_BG_WATCH_MIN` | `bg-shell-watch.py` | 백그라운드 셸이 사용자에게 알려지기 전까지 실행될 수 있는 분 단위 시간. 기본값은 15입니다. |
| `KEIN_ORCA_STATUSLINE` | `hud/repair.sh`, `onboard.sh` | 감쌀 Orca 상태 표시줄 스크립트. 기본값은 `~/.orca/agent-hooks/claude-statusline.sh`입니다. 실행 중인 세션의 상태 표시줄에 쓰지 않고도 HUD 설정을 시험해 볼 수 있도록 있는 변수입니다. |
| `OCS_LOCK` | `ocs lock` | `off`는 감싼 명령을 티켓도 출력도 없이 실행합니다. |
| `OCS_LOCK_DIR` | `ocs lock` | 대기열 디렉터리. 기본값은 시스템 사용자 데이터베이스가 알려 주는 홈 아래의 `~/.cache/kein/ocs-lock/`이므로 `HOME`이 바뀌어도 옮겨지지 않습니다. |
| `OCS_LOCK_MAX` | `ocs lock` | 동시에 쥘 수 있는 실행의 수. 기본값은 2입니다. 쥐고 있는 동안에는 호출자와 쥔 실행들 중 가장 낮은 값이 적용되며, `OCS_LOCK_MAX=1`과 `OCS_LOCK_EXPRESS=0`을 함께 주면 엄격한 배타입니다. |
| `OCS_LOCK_LOAD_PER_CORE` | `ocs lock` | 코어당 부하 평균이 이 값보다 낮을 때만 입장시킵니다. 기본값은 0.75입니다. |
| `OCS_LOCK_SETTLE` | `ocs lock` | 부하 평균에 직전 입장이 드러나도록 입장 사이에 두는 초. 기본값은 60입니다. |
| `OCS_LOCK_EXPRESS` | `ocs lock` | 한도를 넘어 동시에 돌 수 있는 익스프레스 실행의 수. 기본값은 1이며 0이면 레인을 끕니다. 0을 기록한 쥔 실행은 쥐고 있는 동안 모두에게 레인을 닫습니다. |
| `OCS_LOCK_GRACE` | `ocs lock` | 짧은 실행으로 치는 초, 그리고 익스프레스 실행이 쥔 실행으로 세어지기 전의 유예 시간. 기본값은 30입니다. |
| `OCS_LOCK_EXPRESS_LOAD_PER_CORE` | `ocs lock` | 코어당 부하 평균이 이 값 이상이면 익스프레스 레인이 닫힙니다. 기본값은 1.0입니다. |
| `OCS_LOCK_MEM_PSI` | `ocs lock` | Linux 전용. 메모리를 warn(`some`) 또는 critical(`full`)로 보는 pressure-stall `avg10`의 하한. 기본값은 10입니다. |
| `OCS_LOCK_GROUP_WAIT` | `ocs lock` | 명령이 끝난 뒤 남은 프로세스를 래퍼가 기다리는 초. 기본값은 10입니다. |
| `OCS_LOCK_STATUS_SAMPLE` | `ocs lock` | `ocs lock status`가 CPU를 재는 초. 기본값은 2입니다. |
| `CLAUDE_CONFIG_DIR` | 여러 곳 | Claude Code 자신의 변수. 하네스는 `<config home>`에 이것을 따르며, 분리된 환경이 상태도 분리해 유지하게 합니다. |
| `CLAUDE_PROJECT_DIR` | `ocs state-dir`, 프롬프트 레이어 | Claude Code 자신의 변수. 프로젝트 루트에 대한 세션의 답입니다. |

`KEIN_LEAD_PROMPT`와 `KEIN_WORKER_PROMPT`는 `settings.json`의 `env` 블록(본인용은 `~/.claude/settings.json`, 프로젝트용은 `.claude/settings.json`, 프로젝트용이되 본인에게만 적용하려면 `.claude/settings.local.json`)이나 `claude`를 시작하기 전의 `export`로 설정합니다. 바뀐 값은 다음 세션 시작부터 적용됩니다.

```json
{ "env": { "KEIN_WORKER_PROMPT": "none" } }
```

내부 변수는 하네스가 자신의 스크립트를 위해 설정하는 것이므로 직접 설정하지 마십시오. `KEIN_ROOT`(플러그인 루트, `ocs`가 설정), `KEIN_VERSION`(`ocs`가 `plugin.json`에서 설정), `KEIN_HUD_WRAPPED`(상태 표시줄 래퍼의 재진입 가드), `OCS_LOCK_HELD`(감싼 명령 자신의 대기열 티켓 경로이며 중첩된 `ocs lock`과 `ocs lock release`가 읽음)입니다. `OCS_LOCK_TEST_SAMPLE`, `OCS_LOCK_TEST_DIE_BEFORE_HANDSHAKE`, `OCS_LOCK_TEST_RELEASE_BEFORE_PGID`, `OCS_LOCK_TEST_PAUSE_BEFORE_FORK`, `OCS_LOCK_TEST_PAUSE_BEFORE_HANDSHAKE`, `OCS_LOCK_TEST_FAIL_FORK`, `OCS_LOCK_TEST_FLOCK_TIMEOUT`은 `check-ocs-lock`을 위한 것이며 `OCS_LOCK_DIR`을 명시했을 때만 효과가 있습니다. 개발 도구는 `KEIN_REPO_ROOT`, `KEIN_DEV_ROOT`, `KEIN_ROLE_LIBRARY`, `KEIN_ROLE_MANIFEST`, `KEIN_TIER_MODEL`, `KEIN_TIER_EFFORT`, `KEIN_AUTOCOMPACT_WINDOW`, `KEIN_EVAL_ROOT`를 씁니다. [기여하기](../contributing.md#개발용-환경-변수)를 참고하십시오. 홈 런 기록은 `XDG_STATE_HOME`도 따릅니다.

## 하네스가 읽는 파일

### 프롬프트 레이어

리드와 워커는 플러그인의 코어와 최대 두 레이어(각 디렉터리의 `<role>.md`와 `<role>.*.md` 파일)를 다음 순서로 조립한 상시 프롬프트를 받습니다.

| 순서 | 경로 | 비고 |
| :--- | :--- | :--- |
| 1 | `plugins/kein-legacy/prompts/<role>.md` | 플러그인과 함께 배포되는 코어. `<role>`은 `lead` 또는 `worker`입니다. |
| 2 | `~/.agents/kein/prompts/<role>.md`, 이어서 `<role>.*.md` | 사용자 전체 레이어와 그 추가 파일. 선택입니다. |
| 3 | `<repo>/.agents/kein/prompts/<role>.md`, 이어서 `<role>.*.md` | 프로젝트 레이어와 그 추가 파일. 선택입니다. |

각 디렉터리에서 `<role>.md`가 있으면 그 뒤에 같은 디렉터리의 `<role>.*.md` 파일들이 파일 이름의 바이트 순서로 이어지며, 어느 쪽도 혼자 있어도 됩니다(워커는 `worker.*.md`, `worker.a.md`가 `worker.b.md`보다 먼저). 파일은 두 `---` 줄 사이에 `key: value` 줄을 담은 프론트매터 블록으로 시작할 수 있으며, 파일을 넘기기 전에 제거됩니다. 레지스트리의 키는 `disable-in-toss` 하나이며 대소문자 구분 없는 `true` 또는 `false`인 bool입니다. `/kein-legacy:toss`가 시작한 세션에서는 `true`인 `lead`나 `worker` 레이어를 `<!-- kein <role> layer skipped in tossed session: <path> -->` 주석으로 바꿉니다. 세션은 띄운 체크아웃의 `.agents/kein/runs/toss/` 아래 세 종류의 기록으로 알아봅니다. 기록은 모두 UTF-8 JSON 객체 한 줄이며 한 번에 통째로 쓰입니다. `pending-<nonce>`(`{at}`)는 `toss.sh`가 자기가 만든 워크트리에만 쓰며 훅이 쓰인 지 120초 안에 가져갑니다. 창의 `ORCA_TERMINAL_HANDLE`을 이름으로 쓰는 핸들 마커(`{at, session}`)는 훅이 묶기 전까지 `session`이 비어 있습니다. `session-<session_id>`(`{at}`)는 resume되거나 깨어난 세션을 다시 알아보게 하는 alias입니다. 리드 훅은 기록을 읽고 쓰며 서브에이전트 훅은 읽기만 합니다. 읽을 수 없는 기록은 없는 것으로 치고 알림을 한 번 냅니다. 쓰기가 실패해도 다른 것은 잃지 않습니다. 토스된 세션마다 alias가 하나씩 남으며, 끝난 세션의 alias만 지우십시오. 살아 있는 세션의 alias를 지우면 그 세션을 다른 창에서 resume할 때와, `/clear`나 compact 뒤 그 서브에이전트를 알아보지 못합니다. `ocs ask`와 `ocs team` 워커는 레이어를 건너뛰지 않습니다. 모르는 키, `key: value`가 아닌 줄, 반복된 키, 잘못되었거나 빈 값, 닫히지 않는 블록이 있는 파일은 그 파일만 알림과 함께 건너뛰고 다른 레이어는 그대로 도착합니다. 알림은 훅에서는 `systemMessage`, `ocs ask`와 `ocs team`에서는 stderr의 `ocs:` 줄이며, 이 둘은 레이어 때문에 중단되지 않습니다. `*.local.md` 파일도 평범한 레이어이며, 파일 이름 끝의 `.local.md`는 git에 올리지 않을 파일을 위한 관례입니다. 훅과 `lib/agent-layers.sh`는 하나의 리더 `libexec/lib/layers.py`를 함께 씁니다.

없는 레이어는 조용히 건너뜁니다. 비어 있는 레이어, 곧 공백만 담았거나 프론트매터 블록만 있는 레이어도 건너뛰며 `/kein-legacy:onboard`가 만드는 파일이 그런 경우입니다. 이런 레이어는 Claude 세션을 위해 훅이 읽을 때도, 다른 벤더의 워커를 위해 `ocs ask`와 `ocs team`이 읽을 때도 경로 주석조차 넘기지 않습니다. 그 밖의 각 레이어는 자신의 경로를 적은 주석 아래에 도착합니다. 코어 파일이 없으면 사용자에게 보고하는데, 프롬프트가 없는 세션은 있는 세션과 똑같아 보이기 때문입니다. 레이어의 프로젝트 루트는 `KEIN_STATE_ROOT`, `CLAUDE_PROJECT_DIR`, git 순으로 해석되며, `ocs state-dir`의 config home 폴백은 쓰지 않습니다.

레이어가 `.agents/` 아래에 있는 것은 벤더 중립이 되도록 의도했기 때문입니다. 레이어는 대화형 세션과 그 서브에이전트에만 적용됩니다. 헤드리스 `claude -p` 런은 받지 않는데, 훅이 `CLAUDE_CODE_ENTRYPOINT`가 `cli`일 때만 동작하기 때문입니다. `ocs ask`나 `ocs team`이 시작한 다른 벤더의 워커는 레이어 2와 3을 받지만, Claude 런타임과 플러그인의 훅을 설명하는 플러그인 코어는 받지 않습니다. 이 두 레이어는 Claude 전용 표현 없이 쓰십시오.

모든 프로젝트에 적용되는 규칙은 사용자 전체 레이어에, 한 프로젝트의 규칙은 그 프로젝트의 레이어에 두십시오. 개인 규칙을 `plugins/kein-legacy/prompts/`에 두지 마십시오.

### 상시 프롬프트 규칙

`kein-legacy:standing-prompt` 스킬(`plugins/kein-legacy/skills/standing-prompt/SKILL.md`)은 에이전트 지침 파일을 편집하는 규칙입니다. 플러그인은 규칙을 배포할 수 없으므로 파일을 읽을 때가 아니라 편집하는 순간에 훅이 이 규칙을 요구합니다. `standing-prompt-guard.py`는 `hooks/standing-prompt-paths.txt`가 나열하는 파일에 대한 `Write`, `Edit`, `MultiEdit`을, 그 에이전트가 스킬을 호출할 때까지 경로 없이 스킬 이름만 적은 한 줄과 함께 거부합니다. 프로젝트 아래에 있는 파일은 프로젝트 루트(작업 디렉터리의 조상 중 `.git`이 있는 가장 가까운 곳, 없으면 `CLAUDE_PROJECT_DIR`)에 대한 상대 경로로 대조하므로, `prompts`라는 이름의 디렉터리 밑에 놓인 체크아웃의 모든 `.md`가 걸리지는 않고, 작업 디렉터리가 `plugins/kein-legacy/prompts` 안에 있는 세션도 그 안의 파일은 여전히 걸립니다. 루트 자신의 디렉터리 이름을 그 경로 앞에 붙인 형태도 대조하므로, 루트가 `.claude`나 `prompts` 자체인 경우에도 `rules/x.md`와 `foo.md`는 걸립니다. 기준이 될 루트가 없거나 루트 밖의 파일은 절대 경로로 대조합니다. glob은 그 파일에만 적혀 있습니다.

`kein-legacy:standing-prompt`에 대한 `Skill` 호출은 `kein-legacy:` 접두사가 있든 없든, 호출한 에이전트에 대해 가드를 풉니다. 스킬 파일을 `Read`하는 것은 아무것도 풀지 않습니다. 키는 세션과 에이전트이므로, 서브에이전트는 따로 한 번 안내받고 리드가 호출한 것은 그 서브에이전트를 대신하지 않습니다. 기록은 `<tmp>/kein-standing-prompt-<uid>/` 아래의 빈 파일이며, 훅 외에는 아무도 읽지 않습니다. 남은 파일은 해롭지 않고, 일주일이 넘은 것은 새 기록을 쓸 때마다 지워집니다. 그 디렉터리를 만들 수 없으면 가드는 편집을 통과시킵니다. `KEIN_STANDING_PROMPT_GUARD=0`으로 끕니다.

스킬을 호출할 수 없는 에이전트(`Skill` 도구가 없는 경우: 그것을 뺀 `tools:` 허용 목록, `--disallowedTools Skill`, `--disable-slash-commands`)는 시도할 때마다 거부되고, 멈추고 보고하라는 안내를 받습니다. 그런 세션에는 `KEIN_STANDING_PROMPT_GUARD=0`을 설정하십시오. 쓰기가 가능한 kein 역할은 모두 `Skill` 도구를 가지고 있습니다. `ocs team`이 시작한 Codex 워커는 Claude 훅을 실행하지 않고 Claude 스킬을 호출할 수도 없으므로, 지침 파일을 편집시키는 브리프는 `skills/standing-prompt/SKILL.md`를 직접 가리켜야 합니다.

### HUD 세그먼트

`<config home>/kein/hud.json`은 `{"segments": [...]}`를 담으며, `model`, `project`, `git`, `ctx`, `5h`, `wk`의 부분집합입니다. 렌더되는 세그먼트의 순서는 고정이고 목록은 선택만 합니다. 파일이 없거나 파싱되지 않으면 모든 세그먼트가 표시됩니다. 데이터가 없는 세그먼트는 빠집니다. `onboard.sh apply --hud-segments`가 이 파일을 씁니다.

### 사용량 창 기록

같은 파일에 `"rate_limit_log": "<path>"`를 절대 경로나 `~/` 경로로 둘 수 있으며, 상대 경로는 무시합니다. 키가 있으면 HUD는 사용량 창의 비율이 오르거나 새 창이 시작될 때마다 시각, 세션 id, 모델, 오른 창의 값을 JSON 한 줄로 그 경로에 덧붙이고, 기록한 값을 `<path>.last`에 둡니다. 같은 리셋 시각 안에서 마지막으로 기록한 값보다 낮은 값은 기록하지 않습니다. 한 번의 상승이 여러 번 기록될 수 있으므로, 읽는 쪽은 창과 `resets_at`별로 가장 높은 값을 씁니다. 키가 없으면 아무것도 쓰지 않습니다. `onboard.sh`는 이 키를 설정하지 않으니 파일을 직접 고치며, `apply --hud-segments`는 이 키를 보존합니다.

### 플러그인 활성화

프로젝트에서 하네스가 활성인지는 `enabledPlugins`가 정합니다. 프로젝트는 `.claude/settings.json`으로 옵트인합니다.

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

플러그인 id는 설치 방식에 따라 다릅니다. 심볼릭 링크 설치는 `kein-legacy@skills-dir`, 마켓플레이스 설치는 `kein-legacy@kein`입니다. 로드 방식은 [아키텍처](../architecture.md#플러그인이-로드되는-방식)를, 설치는 [시작하기](../getting-started.md)를 참고하십시오.

### MCP 서버

`plugins/kein-legacy/.mcp.json`은 하네스가 기대하는 호스팅 MCP 서버 둘을 선언하며, 둘 다 공개 티어에서는 키가 필요 없습니다.

| 서버 | URL |
| :--- | :--- |
| `context7` | `https://mcp.context7.com/mcp` |
| `exa` | `https://mcp.exa.ai/mcp?tools=web_search_exa,web_fetch_exa` |

Claude Code는 플러그인의 MCP 서버를 사용자와 프로젝트의 것과 이름이 아니라 엔드포인트로 대조합니다. 같은 URL에 직접 선언한 서버가 플러그인의 것을 대체하며, 이것이 키를 제공하는 방법입니다. 다른 URL의 서버는 플러그인의 것 옆에 추가되며 대체하지 않습니다.

## 하네스가 쓰는 파일

### 상태 디렉터리

`ocs state-dir`은 `<repo>/.agents/kein/`으로 해석하며, 범위에 리포지토리가 없으면 `<config home>/kein`으로 폴백합니다. 스킬을 로드하면 그 하위 디렉터리를 `ocs state-dir`로 해석하고 이것이 디렉터리를 만들므로, 런이 없어도 비어 있는 `runs/<x>` 디렉터리가 생길 수 있습니다.

| 경로 | 쓰는 주체 | 보존 여부 |
| :--- | :--- | :--- |
| `runs/` | 상태 머신과 레인: `runs/interview/`, `runs/ralplan/`, `runs/execute/`, `runs/fsd/`, `runs/paralplan/`, `runs/cancel/`(waiver 잠금의 일회용 토큰), `runs/ask/`(`--trace`일 때), `runs/team/`, `runs/toss/`(토스된 세션의 기록, 띄운 체크아웃에 쓰이며 [프롬프트 레이어](#프롬프트-레이어) 참고). ralplan과 execute의 각 런은 제출된 리뷰 보고서를 `lane-reports/` 아래에 둡니다 | 임시. 프로젝트의 `.gitignore`에 추가할 만합니다. |
| `requirements/` | `/kein-legacy:interview` | 기록. 파일은 `YYMMDD-<slug>.md`입니다. |
| `plans/` | `/kein-legacy:plan`, `/kein-legacy:ralplan` | 기록. |
| `research/` | `/kein-legacy:research` | 기록. |
| `handoff/` | `/kein-legacy:handoff` | 기록. |
| `retros/` | `/kein-legacy:fsd` 마무리, `close`가 완료된 런의 회고를 여기로 옮길 때 | 기록. |
| `reports/` | `ocs team`, 워커 런마다 `<run name>.md` 하나. 다른 프로젝트의 세션이 하네스 체크아웃에 `YYMMDD-<slug>.md` 보고서를 남기기도 합니다 | 기록. |

프로젝트에 그 종류의 문서에 대한 자체 관례가 있으면 스킬은 그것을 대신 따릅니다.

`.agents/` 아래에서 이 리포지토리의 `.gitignore`가 제외하는 것은 `.agents/kein/runs/`뿐입니다. `reports/`는 제외되지 않으므로, 무시하지 않으면 `ocs team` 런마다 추적되지 않는 파일이 거기 남습니다.

에이전트가 꾸준히 읽는 프로젝트 문서는 별도 트리인 `.agents/docs/`이며, `ocs`는 여기에 쓰지 않습니다.

### 온보딩

`/kein-legacy:onboard`는 머신의 네 곳에 쓰고, 이전 버전이 남긴 링크는 삭제합니다. `~/.claude/settings.json`은 절대 편집하지 않습니다.

| 위치 | 내용 |
| :--- | :--- |
| `<config home>/kein/hud.json` | 고른 HUD 세그먼트(`--hud-segments`가 주어질 때만 씁니다)와, 사용자만 쓰는 선택 항목 `rate_limit_log` 경로. |
| `<config home>/kein/onboard/` | 복구 훅을 켜는 마커 파일 `hud-enabled`(`--hud-hook off`로 HUD를 놓았을 때는 없음), 그 답을 남기는 파일 `hud-hook-off`(`--hud-hook off`가 쓰고 `--hud-hook on`과 `remove`가 지움), 확인된 플러그인 경로(`plugin-root`), Orca 상태 표시줄 스크립트의 백업. |
| `~/.orca/agent-hooks/claude-statusline.sh` | Orca 자체 스크립트 앞에 덧붙인 블록으로, `# >>> kein hud wrapper >>>` 줄과 그 닫는 마커 줄 사이에 있습니다. Orca는 실행할 때마다 이 파일을 되돌리며, 마커 파일이 있는 동안 복구 훅이 다음 프롬프트에 블록을 복원합니다. |
| `~/.agents/kein/prompts/lead.md`, `worker.md` | 빈 파일이며, 사용자 전체 [프롬프트 레이어](#프롬프트-레이어)입니다. `--prompts`가 가리킨 역할에 대해서만 만들고 덮어쓰지 않습니다. `remove`는 이 파일을 그대로 둡니다. |

`remove`는 규칙보다 HUD를 먼저 걷어내고, Orca의 스크립트를 복원하기 전에 마커를 지웁니다. 순서가 중요합니다. 거꾸로 하면 훅이 다음 프롬프트에 래퍼를 다시 넣어 버립니다. `<config home>/kein/hud.json`은 머신 설정이 아니라 사용자의 선택이므로 `remove` 뒤에도 남습니다.

### 그 밖의 파일

- `${XDG_STATE_HOME:-~/.local/state}/kein/orca-home/<terminal handle>`은 창의 홈 런을 기록하고, `kein/orca-bind/<terminal handle>`은 한 창에서 백그라운드로 보낸 레인을 직렬화하는 잠금 파일입니다. 앞의 것은 `ocs home-run`이 쓰며 `ocs team`도 이것을 호출하고, 잠금 파일은 `ocs team`만 씁니다.
- `<temp dir>/kein-bg-shell-watch/<session id>.json`은 백그라운드 셸 감시기의 세션별 상태를 담습니다.
- `ocs lock`은 대기열을 `~/.cache/kein/ocs-lock/`(또는 `OCS_LOCK_DIR`)에 둡니다. 모든 결정을 직렬화하는 파일 잠금 `queue.lock`, 쥔 실행이나 대기자마다 하나인 `NNNNNNNNNN-xxxxxxxx.json` 티켓, 마지막 입장 시각 `last-admit`, 끝난 실행마다 한 줄인 `history.jsonl`(2000줄을 넘으면 명령당 20개로 줄임), 생애 주기 이벤트마다 한 줄인 `events.log`(10000줄을 넘으면 마지막 5000줄로 줄임), 파싱되지 않아 따로 치워 둔 티켓 파일 `*.bad`입니다. 여기에는 보존할 기록이 없으니, 대기열을 새로 시작하려면, 줄 서 있거나 돌고 있는 실행이 없을 때 디렉터리를 지우십시오.

## 훅

`plugins/kein-legacy/hooks/hooks.json`은 다음 훅을 등록합니다. Python 훅은 훅 페이로드를 stdin에서 읽습니다. 가드는 종료 상태 2로 차단하며, 이유가 모델에게 돌려집니다.

| 이벤트 | 매처 | 스크립트 | 하는 일 |
| :--- | :--- | :--- | :--- |
| `SessionStart` | all | `hooks/prompt-layers.py lead` | 대화형 메인 세션에 리드 프롬프트(코어와 레이어)를 건넵니다. clear와 compact 뒤에는 프롬프트가 사라지므로 resume, clear, compact에서 다시 실행됩니다. 헤드리스 세션은 아무것도 받지 않습니다. 토스된 세션에서 `disable-in-toss` 레이어를 건너뛰려고 `runs/toss/`의 토스 기록도 읽고 씁니다. |
| `SessionStart` | `startup\|resume` | `libexec/ocs-home-run --hook` | Orca 창에서 창을 홈 런에 묶습니다. Orca 밖에서는 조용합니다. |
| `SubagentStart` | all | `hooks/prompt-layers.py worker` | 대화형 세션의 서브에이전트에 워커 프롬프트(코어와 레이어)를 건넵니다. `runs/toss/`의 토스 기록을 읽기만 하고 쓰지는 않습니다. |
| `UserPromptSubmit` | all | `hud/repair.sh` | 온보딩이 마커를 켜 두었으면 Orca의 상태 표시줄 스크립트에 HUD 래퍼를 되돌려 넣습니다. stdout이 모델의 컨텍스트로 들어가므로 모든 경로에서 조용합니다. |
| `UserPromptSubmit` | all | `hooks/waiver-lock.py arm` | 입력한 줄이 `/kein-legacy:cancel`, 공백이나 탭 하나 이상, 그리고 하나의 단어로서의 `--complete`로 시작하면, 상태 디렉터리의 `runs/cancel/` 아래에 이 세션용 일회용 토큰을 씁니다. 맨 `/cancel` 형태는 아무것도 켜지 않습니다. 두 플러그인이 `cancel`을 정의하면 훅이 맨 줄이 누구의 스킬을 불렀는지 구분할 수 없기 때문입니다. 다른 프롬프트는 아무것도 건드리지 않습니다. stdout이 모델의 컨텍스트로 들어가므로 모든 경로에서 조용합니다. |
| `PreToolUse` | `Bash` | `hooks/git-guard.py` | git 상태를 바꾸는 서브에이전트의 Bash 호출을 거부합니다. 워커의 git 호출은 그 안의 모든 `git` 호출이 읽기 전용일 때만 통과합니다. 리드는 영향을 받지 않습니다. |
| `PreToolUse` | `Agent\|Task\|Skill\|Workflow\|Bash` | `hooks/spawn-guard.py` | 서브에이전트가 자신의 워커를 시작하는 것을 거부합니다. 조회 역할(`Explore`, `kein-legacy:document-specialist`, `claude-code-guide`) 외의 `Agent` 또는 `Task` 호출, 비디스패치로 분류되지 않은 모든 kein 스킬(분류되지 않은 새 스킬은 거부됩니다), `Workflow`, 그리고 기본 이름이 `ocs-team` 또는 `ocs-ask`인 토큰이나 `ocs` 다음에 `team` 또는 `ask`가 오는 토큰이 있는 모든 Bash 명령이 해당합니다. 다만 읽기만 하는 명령은 통과합니다. 명령마다 `cat`, `head`, `tail`, `grep`, `rg`, `wc`, `nl`, `ls`, `file`, `stat`, 또는 `Np`나 `N,Mp` 스크립트를 쓰는 `sed -n`으로 시작하고, `|`, `||`, `&&`, `;`, 줄바꿈으로만 이어지며, 치환, 리다이렉션, 글롭(`*`, `?`, `[`, `^`, `~`), `#`, 백슬래시, 백그라운드 작업, 따옴표 안의 구분자, `NAME=value` 접두가 없고 해롭지 않은 긴 옵션만 써야 합니다. 그래서 `grep -n TIER plugins/kein-legacy/libexec/ocs-ask`와 `sed -n 1,80p plugins/kein-legacy/libexec/ocs-team`은 실행되고 `cat plugins/kein-legacy/libexec/ocs-ask | sh`는 거부됩니다. 그 밖에 해당 스크립트를 이름으로 부르는 명령은 거부되며, Bash 없이 Read와 Grep 도구로 읽을 수 있습니다. 리드는 영향을 받지 않습니다. |
| `PreToolUse` | `Bash` | `hooks/waiver-lock.py guard` | `--waive-audit`이나 `--waive-review`를 담은 Bash 명령을, 이 세션이 `arm`이 쓴 토큰을 갖고 있고 그 토큰이 10분 이내이며 두 페이로드가 모두 `prompt_id`를 담았을 때는 같은 턴에서 켠 것이 아니면 거부합니다. 통과한 호출은 토큰을 지우므로, 입력한 줄 하나로 호출 한 번이 열립니다. 서브에이전트의 명령이 플래그를 담고 있으면 언제나 거부하며 토큰은 그대로 둡니다. 플래그가 없는 명령은 곧바로 통과합니다. |
| `PreToolUse` | `Read\|Grep\|Glob\|Bash` | `hooks/lane-guard.py` | 다른 리뷰 레인이 제출한 보고서를 가리키는 리뷰어 서브에이전트의 호출을 거부합니다. Read의 `file_path`, Grep의 `path`나 `glob`, Glob의 `path`나 `pattern`에 `lane-reports` 세그먼트가 있거나 `runs` 바로 다음에 `ask`가 오는 경우(`ocs ask --trace`가 Codex 레인의 응답을 복사하는 곳)와, 둘 중 하나를 `/`로 적어도 한쪽이 경계가 된 채 담은 셸 단어나 `reopen-lane`이라는 단어가 있는 Bash 명령, 또는 `execute`나 `state.py`로 끝나는 스크립트 바로 뒤에 `lanes`라는 단어가 있는 Bash 명령(`ocs state execute lanes`는 제출된 레인마다 판정과 개수를 출력합니다)입니다. heredoc 본문은 뺍니다. planner와 executor 역할은 플러그인 접두사가 있든 없든(`kein-legacy:planner`, `planner`) 통과하고, 리드와 `--agent`로 시작한 메인 세션도 통과합니다. 이 역할들은 보고서를 소비하기 때문입니다. 그 밖의 서브에이전트는 모두 거부되며, 리뷰어가 시작할 수 있는 조회 역할도 포함됩니다. 경로는 프로젝트 아래 부분만 검사하므로, 체크아웃 자체의 경로에 `lane-reports` 세그먼트가 있어도 통째로 거부되지는 않습니다. 다만 상태 디렉터리인지는 보지 않으므로, 프로젝트가 가진 `lane-reports/`나 `runs/ask/` 디렉터리(`src/runs/ask/handler.py` 같은 파일)도 어느 실행에서든 그 서브에이전트에게 거부되며, 거부 문구는 제출된 리뷰 보고서를 가리킨다고 말합니다. 리뷰어의 명령에 맨 `reopen-lane` 단어가 있으면 그것도 거부되며 `grep -n "reopen-lane" f`도 마찬가지입니다. 공백으로 구분된 단어로 그 텍스트를 담은 인용 문자열이면 무엇이든 거부된다는 뜻이며, `grep -n 'run reopen-lane now' f`가 그 예입니다. 다른 문자와 붙여 담은 패턴은 통과하므로 `git log --grep=reopen-lane`이나 `rg "reopen-lane\|" docs`처럼 쓰면 됩니다. `execute lanes`를 공백으로 구분된 단어로 담은 인용 문자열도 같은 방식으로 거부되며 `grep -n 'execute lanes' f`도 마찬가지입니다. 두 단어를 다른 문자로 이어 붙인 패턴은 통과하므로 `grep -n 'execute-lanes' f`처럼 쓰면 됩니다. |
| `PreToolUse` | `Write\|Edit\|MultiEdit` | `hooks/standing-prompt-guard.py guard` | 지침 파일(`hooks/standing-prompt-paths.txt`의 목록) 편집을, 편집하는 에이전트가 `kein-legacy:standing-prompt` 스킬을 호출할 때까지 경로 없이 스킬 이름만 적은 한 줄과 함께 거부합니다. 리드와 모든 서브에이전트에 적용되며 각각 따로 키를 가집니다. [상시 프롬프트 규칙](#상시-프롬프트-규칙)을 보십시오. |
| `PostToolUse` | `Skill` | `hooks/standing-prompt-guard.py seen` | 이 에이전트가 `kein-legacy:standing-prompt`를 호출했음을 기록해 `guard`를 통과시킵니다. 다른 스킬의 호출이나 이 스킬 파일의 `Read`는 아무것도 기록하지 않습니다. |
| `PostToolUse` | `Bash` | `hooks/bg-shell-watch.py start` | 백그라운드 셸의 시작 시각을 기록합니다. |
| `Stop` | all | `hooks/bg-shell-watch.py stop` | `KEIN_BG_WATCH_MIN`분(기본 15)보다 오래 실행된 백그라운드 셸을 사용자에게 알리고, 그 두 배의 나이에 다시 알리는 식으로 이어갑니다. 서브에이전트와 `ocs team` 또는 `ocs ask`를 실행하는 셸은 건드리지 않는데, 리드가 일부러 그것들을 기다리고 있기 때문입니다. 차단하지는 않습니다. |

git 가드, 스폰 가드, 레인 가드는 서브에이전트의 도구 이벤트가 싣고 오는 `agent_id` 필드로 워커의 호출과 리드의 호출을 구분합니다. 다른 벤더의 워커에는 어느 가드도 적용되지 않는데, 거기서는 Claude 훅이 실행되지 않기 때문입니다. Codex 워커는 대신 git에 대해 자신의 샌드박스에 의존하며, `spawn-guard.py`는 다른 CLI를 통해 에이전트를 시작하는 워커를 다루지 않습니다.

레인 가드는 경계가 아니라 속도 방지턱이며, 막지 못하는 구멍이 있습니다. 보고서를 담은 루트를 훑는 검색, 곧 Bash의 `grep -r`이나 숨김 디렉터리를 보여 주는 플래그를 준 `rg`, 또는 루트가 상위 디렉터리인 Grep은 보고서에 닿습니다. Claude Code 2.1.337에서 측정했을 때 `kein-legacy:critic`과 `kein-legacy:planner`는 Grep과 Glob 도구가 없었고, 둘 다 저장소 루트에서 `grep -r`로 제출된 보고서에 닿았으며, 같은 실행에서 기본 `rg`는 아무것도 찾지 못했습니다. 그 플래그를 준 `rg`는 측정하지 않았습니다. 패턴의 디렉터리 이름 안의 와일드카드나 중괄호(`lane-report*`), 또는 Bash 경로 안의 것(`cat runs/*/lane-*/round-1/*`)과, 대소문자를 가리지 않는 볼륨에서 다른 대소문자로 쓴 디렉터리도 통과합니다. 셸이나 인터프리터가 실행하는 heredoc 본문, 곧 보고서를 여는 스크립트를 담은 `python3 - <<'EOF'`는 검사 전에 본문이 빠지는데, 리뷰어 자신의 `file-report` 호출이 보고서를 그 안에 담아 보내기 때문입니다. 주석 안의 `<<X`도 그 뒤의 줄을 같은 방식으로 떨어뜨립니다. 셸이 실행 시점에 조립하는 경로는 통과하고, 실행 디렉터리로 `cd`한 뒤의 `cd lane-reports`처럼 맨 `lane-reports` 단어도 통과합니다. 맨 단어를 거부하면 그 이름을 검색하는 모든 명령도 거부되기 때문입니다. MCP 파일 도구는 매처가 닿지 않고, Monitor 같은 다른 내장 도구로 실행하는 셸 명령도 닿지 않으며, Codex 레인은 Claude 훅이 실행되지 않는 곳에서 돕니다.

waiver 잠금은 리드에게도 적용되며, 경계가 아니라 속도 방지턱입니다. 명령의 텍스트를 맞춰 보므로, 셸이 실행 시점에 조립하는 플래그, 플래그를 만들어 내는 스크립트 파일, `state.py`를 직접 부르는 Python 호출은 통과합니다. 모델이 시작한 중첩 `claude -p` 세션에서 입력된 `/kein-legacy:cancel --complete` 줄은 그 세션 자신의 토큰을 켜고, 다른 벤더의 워커와 사용자 자신의 터미널에는 훅이 없습니다(사용자 자신의 터미널 사용은 의도한 것입니다). 플래그 텍스트를 담은 Bash 명령은 `grep`이라도 토큰을 소진하고, 다른 `PreToolUse` 훅이 뒤이어 막은 호출도 소진합니다. 페이로드에 `prompt_id`가 없으면 10분이라는 나이가 유일한 한계입니다. 잠금이 로드된 세션에서 플래그를 검색해야 하면 대시 없이 `waive-audit`이나 `waive-review`를 검색하십시오. 플래그와는 맞고 플래그 문자열 자체는 담지 않습니다.

### fsd 훅

`/kein-legacy:fsd` 스킬은 `SKILL.md` frontmatter에 자신의 훅을 선언하며, 그 스킬이 실행되는 동안에만 켜집니다. 넷 모두 `skills/fsd/scripts/hook.py`를 호출합니다.

| 이벤트 | 매처 | 모드 | 하는 일 |
| :--- | :--- | :--- | :--- |
| `Stop` | all | `stop` | 단계 전환이 예고되었지만 실행되지 않았을 때 턴의 종료를 막습니다. |
| `PreToolUse` | `Write\|Edit\|MultiEdit\|NotebookEdit` | `pre-write` | `fsd` 자신의 빈틈 검사가 단계 전환이 아직 남아 있다고 보고하는 동안 파일 쓰기를 거부하며, 거부 메시지가 다음 단계를 알려 줍니다. 단계가 자신의 완성된 문서를 쓰는 것은 허용합니다. |
| `PostToolUse` | `Skill` | `post-skill` | 단계 스킬이 호출될 때 단계 진입을 기록합니다. |
| `PostToolUse` | `Bash` | `post-bash` | 인터뷰 단계의 원장이 `ocs validate interview ledger <path>`로 처음 검증될 때 인터뷰 단계의 연결을 기록합니다. |

모든 모드는 기본적으로 허용하며 확실한 증거가 있을 때만 동작합니다. 손상되었거나 읽을 수 없는 상태, 또는 모든 예외는 조용한 성공입니다.

**fsd 훅 끄기 파일.** 파일 `<config home>/kein/fsd/hooks-off`가 있는 동안 fsd 훅은 아무것도 하지 않습니다. 훅이 오동작할 때 만드십시오. 흐름은 그대로 실행되며, 단계 사이에서 흐름을 밀어 주는 동작만 없어집니다.

```sh
mkdir -p "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd" && touch "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off"
```

훅을 다시 켜려면 파일을 지우십시오.
