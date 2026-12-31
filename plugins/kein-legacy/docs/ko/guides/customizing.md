# 커스터마이징

[English](../../en/guides/customizing.md) | **한국어**

이 가이드는 사용자가 동작하는 설치본에 가하는 변경을 다룹니다. 리드와 워커를 위한 자기만의 규칙 추가, 하네스를 실행할 프로젝트 선택, oh-my-claudecode와 분리하기, HUD 변경, fsd 훅 끄기, 여러 워크트리에서 무거운 실행 줄 세우기, 환경 변수 설정입니다. 변수와 파일의 전체 목록은 [설정 레퍼런스](../reference/configuration.md)에 있습니다.

## 리드나 워커를 위한 규칙 추가하기

리드와 워커의 상시 프롬프트는 각각 플러그인 코어와 사용자가 소유하는 선택 파일 둘로 만들어집니다. 프롬프트가 둘인 이유는 [개념](../concepts.md#프롬프트-레이어)을 참고하세요.

| 규칙이 적용되는 곳 | 파일 |
| :--- | :--- |
| 모든 프로젝트, 리드용 | `~/.agents/kein/prompts/lead.md` |
| 모든 프로젝트, 워커용 | `~/.agents/kein/prompts/worker.md` |
| 한 프로젝트, 리드용 | `<project>/.agents/kein/prompts/lead.md` |
| 한 프로젝트, 워커용 | `<project>/.agents/kein/prompts/worker.md` |

파일을 만들고 규칙을 평문으로 쓰세요. 워커 레이어는 다음 서브에이전트 시작부터 적용됩니다. 리드 레이어는 다음 세션 시작, `/clear`, 컴팩션, 재개부터 적용됩니다. 파일은 플러그인의 코어 뒤에, 사용자 전역이 먼저고 프로젝트가 그다음으로 이어 붙습니다. 없는 파일은 메시지 없이 건너뜁니다. 각 레이어는 자기 경로를 적은 주석 아래에 도착하므로, 규칙이 어디서 왔는지 알 수 있습니다.

`<role>.md`와 별개로 `lead.rust.md`처럼 `<role>.*.md` 꼴의 파일을 둘 수 있으며, 둘 중 어느 쪽도 선택이라 한쪽만 있어도 됩니다. 한 디렉터리 안에서는 `<role>.md`가 있으면 먼저 오고 나머지는 파일 이름의 바이트 순서로 이어지므로 `lead.a.md`가 `lead.b.md`보다 먼저 도착하며, 사용자 전역 디렉터리가 프로젝트 디렉터리보다 앞서는 것은 그대로입니다. `.local.md`로 끝나는 파일도 읽는 쪽은 다른 파일과 똑같이 다룹니다. 파일 이름 끝의 `.local.md`는 자기만 쓰는 파일이라는 관례일 뿐이므로, 그런 파일을 저장소에 올리지 않으려면 프로젝트의 `.gitignore`에 `.agents/kein/prompts/*.local.md`를 추가하세요.

레이어 파일은 맨 앞에 프론트매터 블록을 둘 수 있습니다. `---`만 있는 줄, `key: value` 줄들(빈 줄은 괜찮습니다), 다시 `---` 줄입니다. 블록은 파일을 넘기기 전에 제거됩니다. 알려진 키는 `disable-in-toss` 하나이고 `true` 또는 `false`를 받습니다. `/kein-legacy:toss`가 시작한 세션과 그 세션의 서브에이전트에서는 `disable-in-toss: true`로 표시한 레이어를 넘기지 않고, 그 자리에 `<!-- kein lead layer skipped in tossed session: <path> -->` 주석(서브에이전트는 `worker`)을 남깁니다. 그래서 트랜스크립트에 하네스가 그 세션을 알아봤다는 흔적이 남습니다. 세션은 띄운 체크아웃의 `.agents/kein/runs/toss/` 아래에 `toss.sh`와 훅이 남기는 작은 기록으로 알아봅니다. 토스된 세션을 resume하면 계속 토스된 세션으로 세고, 그 세션을 띄운 Orca 창에서 clear하거나 compact해도 마찬가지입니다. 토스된 세션마다 작은 alias 파일이 하나씩 남으며, 끝난 세션의 alias만 지우십시오. 살아 있는 세션의 alias를 지우면 그 세션을 다른 창에서 resume할 때와, `/clear`나 compact 뒤 그 서브에이전트를 알아보지 못합니다. `ocs ask`와 `ocs team`이 띄우는 워커는 레이어를 건너뛰지 않습니다. 하네스가 모르는 키, `key: value`가 아닌 줄, 반복된 키, 키가 거부하는 값, 닫히지 않는 블록이 있는 파일은 그 파일만 건너뛰며, 파일 이름을 적은 알림이 나옵니다. Claude 세션에서는 시스템 메시지로, `ocs ask`와 `ocs team`에서는 stderr로 나옵니다. 다른 레이어는 그대로 도착하므로 한 파일의 오타가 모든 세션에 규칙을 켜거나 코어를 잃게 하지 않습니다.

개인 규칙을 플러그인 자체의 `prompts/` 디렉터리에 넣지 마세요. 그곳은 플러그인과 함께 배포되는 기본 프롬프트입니다.

이 파일들, 특히 워커 파일은 Claude에 한정된 표현 없이 쓰세요. `ocs ask`나 `ocs team`으로 시작한 다른 벤더의 워커는 두 워커 레이어는 받지만 플러그인의 코어는 받지 않습니다.

이 레이어들은 대화형 세션과 그 서브에이전트에만 적용됩니다. 헤드리스 `claude -p` 실행은 아무것도 받지 못합니다.

어떤 프롬프트가 적용 중인지 보거나 규칙이 어디에 속하는지 물으려면 `/kein-legacy:guide prompts`를 실행하세요. 제안했거나 이미 적힌 규칙이 아예 존재해야 하는지는 `/kein-legacy:deliberate "<rule>"`로 확인합니다. 규칙을 하나씩 따집니다.

역할의 코어 파일을 자기 파일로 바꾸거나 역할의 프롬프트를 통째로 끄려면 다음과 같이 합니다.

```json
{ "env": { "KEIN_WORKER_PROMPT": "none" } }
```

`KEIN_LEAD_PROMPT`와 `KEIN_WORKER_PROMPT`는 절대 경로, `~/`로 시작하는 경로, 또는 `none`을 받습니다. `none`이면 그 역할의 레이어도 꺼집니다. 지정한 코어 파일이 없으면 조용히 건너뛰지 않고 사용자에게 보고됩니다.

## 프로젝트에서 하네스 켜기

하네스는 기본적으로 꺼져 있고, 원하는 프로젝트마다 켜도록 설계되어 있습니다. 프로젝트의 `.claude/settings.json`에, 사용자만 쓰려면 `.claude/settings.local.json`에 다음을 추가하세요.

```json
{ "enabledPlugins": { "kein-legacy@kein": true } }
```

심볼릭 링크로 설치한 개발용 설치본의 id는 `kein-legacy@skills-dir`입니다. 다른 모든 곳에서 끄는 사용자 수준 설정과 그 기본값을 쓰는 이유는 [시작하기](../getting-started.md#프로젝트별로-활성화하기)에서 설명합니다.

## oh-my-claudecode와 함께 쓰기

oh-my-claudecode(omc)는 `executor`처럼 이 하네스와 같은 이름의 에이전트를 정의합니다. 플러그인 네임스페이스가 `kein-legacy:executor`와 `oh-my-claudecode:executor`를 구분해 주지만, 위임을 이끄는 산문에는 네임스페이스가 붙지 않습니다. "코드는 `executor`로 보내라"라고 쓴 저장소 지침은 두 플러그인이 모두 켜져 있으면 모호합니다.

그러니 프로젝트별로 둘을 떼어 놓으세요. 각 프로젝트에서 그 프로젝트의 `.claude/settings.json`에 둘 중 하나만 켜고 다른 하나는 꺼 두며, 네임스페이스에 기대지 마세요.

## HUD 바꾸기

HUD 세그먼트는 `model`, `project`, `git`, `ctx`, `5h`, `wk`입니다. 원하는 목록으로 hud 단계의 `apply`를 다시 실행하면 되고, 다른 것은 건드리지 않습니다.

```
/kein-legacy:onboard apply --step hud --hud-segments model,project,ctx
```

선택은 `~/.claude/kein/hud.json`에 저장됩니다(`CLAUDE_CONFIG_DIR`을 설정했다면 그 아래). `/kein-legacy:onboard status`는 현재 선택을 출력합니다. 세그먼트의 순서는 고정이며 목록은 고르기만 합니다. `git`은 `project` 옆에 표시되고, `project`가 꺼져 있으면 혼자 표시됩니다. `hud.json`이 없으면 모든 세그먼트가 표시됩니다. HUD를 걷어내려면 `/kein-legacy:onboard remove --step hud`를 실행하세요. 단계는 [시작하기](../getting-started.md#머신-온보딩)를 참고하세요.

## fsd 훅 끄기

`/kein-legacy:fsd`는 실행되는 동안 훅을 작동시킵니다. 훅은 알리고서 실행하지 않은 단계 전환을 잡아내고, 그 전환이 남아 있는 동안 턴이 끝나지 않게 막습니다. 하나가 오작동하면 빈 파일을 만드세요.

```sh
mkdir -p "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd" && touch "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off"
```

`${CLAUDE_CONFIG_DIR:-$HOME/.claude}/kein/fsd/hooks-off`가 있는 동안 fsd 훅은 아무것도 하지 않습니다. 흐름은 계속 실행되지만 단계 사이의 푸시는 없습니다. 파일을 지우면 다시 켜집니다.

이 파일은 fsd의 훅만 다룹니다. 백그라운드 셸 감시는 `KEIN_BG_WATCH_MIN`으로 조정할 수 있습니다.

## 여러 워크트리에서 무거운 실행 줄 세우기

여러 워크트리나 세션이 한 머신에서 같은 순간에 전체 테스트 스위트나 end-to-end 테스트를 돌리면, 서로 느리게 만들어 시간에 민감한 테스트가 실패하게 됩니다. `ocs lock`([CLI 레퍼런스](../reference/cli.md#ocs-lock))은 그런 실행을 고정된 개수가 아니라 머신의 부하에 따라 줄 세우고, 그동안 몇 초 만에 끝나 온 명령은 바로 시작하게 합니다.

어떤 명령이 무거운지는 사용자가 정하며, 그것은 프로젝트의 코드가 아니라 사용자 자신의 레이어에 두는 규칙입니다. 어떤 프로젝트도 `ocs lock`에 의존하지 않으므로 규칙은 언제든 빼도 다른 것은 바뀌지 않습니다. 모든 프로젝트에 적용하려면 `~/.agents/kein/prompts/lead.md`에, 한 프로젝트에만 적용하려면 git에 올리지 않는 그 프로젝트의 `.agents/kein/prompts/lead.local.md`에 두십시오. 워커가 직접 테스트를 돌린다면 같은 규칙이 `worker` 레이어에도 필요합니다. 예시입니다.

```text
Run the full test suite and the end-to-end tests through `ocs lock -- <command>`, as the outermost wrapper, outside any lock wrapper the project has. Run it in the foreground, with a timeout that covers the wait plus the run, only when both fit under 10 minutes. Otherwise run it in the background and wait for it in the same turn. Lint and type checks run directly.
```

규칙이 레이어에 있어야 하는 이유는 대기열이 어느 한 리포지토리가 아니라 이 머신에 대한 것이기 때문입니다. 리포지토리 자신의 코드는 다른 워크트리나 다른 프로젝트가 무엇을 돌리고 있는지 알 수 없습니다. 규칙에서 명령의 선택 말고 중요한 부분이 둘 있습니다. 가장 바깥에 두라는 부분은 `ocs lock`이 프로젝트에 이미 있는 잠금과 교착하지 않게 합니다. 포그라운드와 백그라운드를 가르는 부분은 도구의 타임아웃이 대기열에서 기다린 시간도 센다는 데서 나오며, 이유는 [CLI 레퍼런스](../reference/cli.md#ocs-lock)에 있습니다. 한 명령에 `OCS_LOCK=off`를 주면 대기열을 건너뜁니다.

## 설정할 수 있는 환경 변수

설정 파일의 `env` 블록(어디서나 사용자에게 적용되는 `~/.claude/settings.json`, 프로젝트용 `.claude/settings.json`, 프로젝트 안에서 사용자에게만 적용되는 `.claude/settings.local.json`)이나 `claude`를 시작하기 전의 `export`로 설정합니다.

| 변수 | 효과 |
| :--- | :--- |
| `KEIN_LEAD_PROMPT`, `KEIN_WORKER_PROMPT` | 역할의 코어 프롬프트를 파일로 바꾸거나, `none`으로 그 역할의 프롬프트를 끔 |
| `KEIN_BG_WATCH_MIN` | 백그라운드 셸이 알림을 받기 전까지 실행될 수 있는 분. 기본값 15 |
| `KEIN_STATE_ROOT` | `.agents/kein/`을 프로젝트가 아니라 이 디렉터리 아래에 둠 |
| `KEIN_CODEX_HOME` | `ocs ask`와 `ocs team`이 고정하는 Codex 홈. 기본값 `~/.codex` |
| `KEIN_CODEX_VANILLA` | `off`는 플러그인, 앱, MCP 서버, 메모리, 알리미를 끄지 않고 Codex를 홈 그대로 실행 |
| `KEIN_FINDINGS_DIR` | `kein-findings` 플러그인이 저장소를 읽는 위치. 기본값 `~/.agents/findings` |
| `OCS_LOCK`, `OCS_LOCK_*` | `ocs lock`을 한 명령에 대해 끄거나 한도를 조정함. 목록은 [설정 레퍼런스](../reference/configuration.md#환경-변수)에 있음 |
| `CLAUDE_CONFIG_DIR` | Claude Code 자신의 변수. 하네스는 설정 홈 파일에 대해 이것을 따름 |

## 호스팅되는 MCP 서버

플러그인은 호스팅되는 MCP 서버 `context7`과 `exa`를 선언하며, 둘 다 공개 티어에서는 키가 필요 없습니다. Claude Code는 플러그인의 MCP 서버를 이름이 아니라 엔드포인트로 사용자의 것과 대응시킵니다. 같은 URL의 사용자 또는 프로젝트 서버가 플러그인의 것을 대체하며, 이것이 키를 제공하는 방법입니다. URL이 다르면 플러그인의 것 옆에 추가됩니다.
