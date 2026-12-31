# 시작하기

[English](../en/getting-started.md) | **한국어**

이 문서는 아무것도 설치하지 않은 상태에서 `kein-legacy` 하네스가 로드되고 설정된 Claude Code 세션까지 안내합니다. 다른 설치 방식, 업데이트, 제거도 다룹니다.

## 요구 사항

- Claude Code.
- PATH에 `python3` 3.9 이상. 훅과 `ocs`의 대부분이 이것으로 실행됩니다. 시작하지 못하는 훅은 아무것도 막지 않은 채 실패하므로, git 가드, 스폰 가드, 프롬프트 레이어, 상시 프롬프트 가드가 아무 알림 없이 조용해집니다. `/kein-legacy:onboard`가 확인합니다.
- Orca(선택). `/kein-legacy:toss`와 상태 표시줄 HUD에는 Orca가 설치되어 있어야 합니다. `ocs team`과, 워커의 메일이 리드에게 닿게 하는 pane 바인딩에는 Orca의 오케스트레이션도 켜져 있어야 합니다(Settings > Experimental). `ocs doctor`가 `ready`라고 보고하는 것은 Orca가 `orca status`에 응답한다는 뜻일 뿐이며, 그 설정은 확인하지 않습니다.
- Codex CLI(선택). `ocs ask codex`와 `ocs team codex`에 필요합니다. Antigravity CLI(`agy`, 선택)는 `ocs ask antigravity`에 필요하며, macOS에서만 실행됩니다.

## 설치

플러그인을 로드하는 방법은 세 가지입니다. Claude Code가 플러그인을 있는 자리에서 읽는지, 캐시로 복사하는지가 다릅니다.

| 방식 | 로드 방법 | 플러그인 수정 반영 | 용도 |
| :--- | :--- | :--- | :--- |
| 마켓플레이스 설치 | `claude plugin marketplace add`와 `claude plugin install` | 업데이트하기 전에는 보이지 않음. 플러그인이 캐시로 복사되기 때문 | 하네스 사용 |
| `~/.claude/skills/`로 심볼릭 링크 | 저장소의 `plugins/kein-legacy/` 디렉터리로 가는 심볼릭 링크 | 다음 세션에서 보임. 있는 자리에서 읽기 때문 | 하네스 개발 |
| `--plugin-dir <path>` | `claude`의 플래그 | 다음 세션에서 보이며, 그 세션 한 번에만 적용 | 다른 두 방식을 건드리지 않고 변형을 시험 |

### 마켓플레이스 설치

GitHub에서 설치하는 사람을 위한 방식입니다.

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

첫 번째 명령은 저장소의 마켓플레이스를 클론합니다. 두 번째 명령은 `plugins/kein-legacy/`만 Claude Code의 플러그인 캐시로 복사하고, 세션이 로드하는 것은 그 복사본입니다. `--scope`는 `user`, `project`, `local`을 받습니다. `user`보다 좁은 스코프가 나을 수 있는 이유는 [프로젝트별로 활성화하기](#프로젝트별로-활성화하기)를 참고하세요.

### 제자리 개발을 위한 심볼릭 링크

저장소를 클론한 뒤, 저장소 루트가 아니라 `plugins/kein-legacy/` 디렉터리를 스킬 디렉터리에 링크합니다.

```sh
ln -s <repo>/plugins/kein-legacy ~/.claude/skills/kein-legacy
```

사용자 스킬 디렉터리 아래에 `.claude-plugin/plugin.json`이 든 폴더가 있으면, 마켓플레이스나 설치 단계 없이 다음 세션에서 `kein-legacy@skills-dir`로 로드됩니다. `claude plugin list`로 확인하면 `kein-legacy@skills-dir`이 `Status: loaded`로 나와야 합니다. 제거하려면 심볼릭 링크를 지우면 되고, 다른 곳에는 등록되는 것이 없습니다.

프로젝트 자신의 `.claude/skills/` 아래 폴더는 이 방식으로 플러그인으로 발견되지 않습니다.

### 한 세션만 로드하기

```sh
claude --plugin-dir <repo>/plugins/kein-legacy
```

### 마켓플레이스 모드의 버전 함정

마켓플레이스 설치는 캐시로 복사되며, 플러그인 매니페스트의 `version` 문자열이 기준이 됩니다. 새 커밋만으로는 설치된 복사본에 반영되지 않습니다. 버전을 올리기 전까지는 캐시된 복사본이 유지됩니다. 마켓플레이스로 설치한 뒤 버전 변경 없이 새 커밋을 pull하면 옛 플러그인을 그대로 쓰게 됩니다. 자세한 내용은 [아키텍처](architecture.md)에 있습니다. 심볼릭 링크와 `--plugin-dir` 방식은 있는 자리에서 읽으므로 영향을 받지 않습니다.

## 프로젝트별로 활성화하기

발견은 전역이지만 활성화는 프로젝트별이며, Claude Code 설정 파일의 `enabledPlugins`로 합니다. 하네스는 기본적으로 꺼져 있고, 켜기로 선택한 프로젝트에서만 켜지도록 설계되어 있습니다.

모든 곳에서 켜진 플러그인은 요청한 적 없는 프로젝트에까지 닿기 때문입니다. 메인테이너가 쓰던 중에는 관련 없는 프로젝트에서 플러그인이 로드되어 있다는 이유만으로 `kein-legacy:` 서브에이전트가 디스패치된 적이 있습니다. 기본을 꺼 두면 하네스가 있을 때와 없을 때의 동작을 비교하는 대조군도 깨끗하게 유지됩니다.

심볼릭 링크 모드에서는 `~/.claude/settings.json`에서 모든 프로젝트에 대해 끄고, 원하는 프로젝트의 `.claude/settings.json`에서 켭니다.

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": false } }
```

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

마켓플레이스 모드에서는 플러그인 id가 `kein-legacy@kein`이므로 같은 키가 `"kein-legacy@kein"`입니다. 프로젝트가 `kein-legacy`를 켤 수 있는 것은 머신에 설치되어 있을 때뿐입니다.

`claude plugin install kein-legacy@kein --scope user`는 `~/.claude/settings.json`에 `"kein-legacy@kein": true`를 씁니다. 그러면 그 항목을 `false`로 바꾸고 원하는 곳에서만 켜기 전까지 하네스는 모든 프로젝트에서 켜져 있습니다. `--scope user` 대신 `--scope project`로 설치하면 설치가 한 프로젝트에 한정됩니다.

oh-my-claudecode를 함께 쓰는 프로젝트에서는 `kein-legacy`를 켜지 마세요. 두 플러그인이 같은 이름의 에이전트를 정의합니다. [커스터마이징](guides/customizing.md#oh-my-claudecode와-함께-쓰기)을 참고하세요.

## 머신 온보딩

하네스에 필요한 것 중 일부는 플러그인 안에 둘 수 없습니다. `/kein-legacy:onboard`가 그것을 설정합니다. 사용자가 직접 실행하며, 모델이 스스로 시작하지 않습니다.

```
/kein-legacy:onboard status
/kein-legacy:onboard apply
/kein-legacy:onboard remove
```

`status`는 각 단계의 상태와 이유를 출력하며 아무것도 바꾸지 않습니다. `apply`는 빠진 부분을 채우며, 멱등이므로 다시 실행해도 안전합니다. HUD는 `--hud-hook`, `--hud-segments`, `--step hud` 중 하나를 줄 때만 건드리며, 플래그 없는 `apply`는 HUD의 상태를 보고하고 그대로 둡니다. Claude는 `status`를 먼저 실행하고, `apply`가 선택 사항을 넣기 전에 묻습니다. HUD를 설치할지, 그것을 유지하는 훅을 켤지, 어떤 세그먼트를 보일지, 프롬프트 레이어 파일을 만들지입니다. 그런 다음 답을 플래그로 넘겨 `apply`를 한 번 실행합니다. `remove`는 설정을 걷어내며, [제거](#제거)에서 설명합니다. 모든 명령은 `--step python|hud|prompts|findings`를 받아 한 단계에만 작용할 수 있습니다.

네 단계는 다음과 같습니다.

| 단계 | 하는 일 |
| :--- | :--- |
| `python` | `python3` 3.9 이상이 PATH에 있는지, 없다면 무엇을 해야 하는지 보고합니다. 아무것도 설치하지 않습니다. `blocked`라고 보고하면, 고칠 때까지 git 가드, 스폰 가드, 프롬프트 레이어, 상시 프롬프트 가드가 꺼진 채로 있습니다. |
| `findings` | kein-findings의 `findings` 명령이 PATH에 있을 때 findings 루트 또는 루트가 없다는 사실을 보고합니다. 그 명령이 없으면 아무것도 출력하지 않습니다. 아무것도 만들지 않습니다. |
| `hud` | Orca 자체의 상태 표시줄 앞에 상태 표시줄을 하나 둡니다. Orca가 필요하며, Orca가 설치되어 있지 않거나 한 번도 실행된 적이 없으면 `skipped`로 보고합니다. 넣기 전에 Claude가 묻고, HUD 플래그 중 하나를 주지 않으면 `apply`는 HUD를 그대로 둡니다. |
| `prompts` | `--prompts lead,worker`로 가리킨 역할의 빈 `~/.agents/kein/prompts/lead.md`와 `worker.md`, 곧 사용자 전체 [프롬프트 레이어](reference/configuration.md#프롬프트-레이어)를 만듭니다. 이미 있는 파일은 덮어쓰지 않으며, 비어 있는 레이어는 사용자가 글을 쓸 때까지 세션에 아무것도 넘기지 않습니다. 레이어에 무엇을 넣을지는 사용자가 쓰는 것입니다. 모든 프로젝트의 모든 리드 또는 워커 프롬프트에 더해지는 글이며, 대화할 언어 같은 것입니다. |

단계는 `skipped`(전제 조건이 없음) 또는 `blocked`(무언가가 가로막고 있음)로 보고할 수 있습니다. 둘 다 재시도할 실패가 아니라, 대응해야 할 결과입니다.

`apply`는 네 곳에 쓰며 `~/.claude/settings.json`은 절대 편집하지 않습니다. HUD 세그먼트를 골랐을 때의 `~/.claude/kein/hud.json`, `~/.claude/kein/onboard/`(HUD 훅을 작동시키는 마커, 확인된 플러그인 경로, Orca 상태 표시줄 스크립트의 백업), Orca 상태 표시줄 스크립트 앞에 추가되는 블록, 그리고 요청한 프롬프트 레이어 파일을 담는 `~/.agents/kein/prompts/`입니다. `CLAUDE_CONFIG_DIR`을 설정했다면 위의 `~/.claude`는 그 디렉터리입니다.

### HUD 세그먼트

HUD는 한 줄입니다. 세그먼트는 다음과 같으며, 이 순서로 고정되어 있습니다.

| 세그먼트 | 보여 주는 것 |
| :--- | :--- |
| `model` | 모델 이름과 effort |
| `project` | 프로젝트 이름 |
| `git` | 브랜치. 프로젝트 옆에 표시됩니다 |
| `ctx` | 컨텍스트 윈도우 비율 |
| `5h` | 5시간 윈도우의 사용량과 초기화 시각 |
| `wk` | 주간 윈도우의 사용량과 초기화 시각 |

꺼져 있거나 데이터가 없는 세그먼트(예: 주간 한도가 없는 요금제)는 다른 세그먼트를 옮기지 않고 빠집니다. `/kein-legacy:onboard apply`를 실행하면 HUD를 넣는 경우 Claude가 어떤 세그먼트를 원하는지 묻습니다. 직접 고르려면 쉼표로 구분한 목록을 넘기면 되고, 선택을 바꾸려면 언제든 다시 실행합니다.

```
/kein-legacy:onboard apply --step hud --hud-segments model,project,ctx,wk
```

HUD는 즉시가 아니라 다음 프롬프트에서 나타납니다. Orca는 실행될 때마다 HUD를 제거하고, 플러그인의 훅이 메시지 한 번 안에 다시 넣어 줍니다. 훅을 거절하면(`--hud-hook off`) HUD는 한 번만 놓이고 훅을 켜는 마커는 없는 채로 남으며, Orca가 다음 실행 때 HUD를 걷어냅니다. `status`는 이 상태를 `once`로 보고합니다. 답은 남으므로 `--hud-hook`이 없으면 마지막 답이 유지되고, 처음 들어가는 HUD에는 훅이 켜집니다. 한 번만 놓였던 HUD를 Orca가 걷어낸 뒤에는 `status`가 `off`로 보고하며, `apply --step hud`가 다시 한 번만 놓습니다.

## 확인하기

```
/kein-legacy:ping
```

```sh
claude plugin list
```

`ocs`는 사용자의 터미널이 아니라 Claude의 Bash 도구 PATH에 있으므로, 세션 안에서 Claude에게 `ocs doctor`를 실행하라고 요청하세요.

`/kein-legacy:ping`은 `kein: pong (skills-dir, loaded in place)`라고 답합니다. 괄호 안은 고정된 문구이며 설치 방식과 관계없이 나타납니다. 터미널에서 실행하는 `claude plugin list`는 플러그인이 로드되었는지 보여 줍니다. `ocs doctor`는 플러그인 루트, 확인한 설정 디렉터리, 찾은 에이전트, 스킬, libexec 명령, 워크플로, 훅의 수, 그리고 `missing`(Orca를 설치하세요), `down`(`orca open`으로 시작하세요), `ready` 중 하나를 알려 주는 `orca:` 줄, 그리고 codex 로그인과 ChatGPT 플랜을 보여 주는 `codex:` 절을 출력합니다. 모든 것이 정상이어도 `CLAUDE_PLUGIN_ROOT` 줄은 unset으로 나옵니다. Bash 도구에는 그 변수가 주어지지 않기 때문입니다.

세션 안에서 Claude가 `ocs`를 찾을 수 없다고 보고하면, 그 프로젝트에서 플러그인이 켜져 있지 않은 것입니다. `ocs`가 둘 이상의 kein 하네스가 PATH에 있다고 보고하면, 다른 하네스의 `bin/`이 이미 PATH에 있는 셸에서 세션을 시작한 것입니다. 그것이 없는 셸에서 시작하세요.

## kein-findings 설치

`kein-findings`는 같은 마켓플레이스에 있는 두 번째 플러그인입니다. 모든 프로젝트에서 켜지도록 사용자 스코프로 설치합니다.

```sh
claude plugin install kein-findings@kein --scope user
```

심볼릭 링크 방식으로는 `ln -s <repo>/plugins/kein-findings ~/.claude/skills/kein-findings`에 더해 `~/.claude/settings.json`의 `enabledPlugins` 아래에 `"kein-findings@skills-dir": true`를 둡니다. 무엇을 하는지와 저장소를 마련하는 방법은 [Findings](../../../../docs/ko/findings.md)에서 설명합니다.

## 업데이트

마켓플레이스 설치의 경우입니다.

```sh
claude plugin marketplace update kein
claude plugin update kein-legacy@kein
```

그 뒤 Claude Code를 다시 시작하세요. 업데이트는 플러그인 버전이 올라가야만 적용됩니다. [버전 함정](#마켓플레이스-모드의-버전-함정)을 참고하세요. 심볼릭 링크로 연결한 체크아웃은 `git pull`만 하면 됩니다.

이전 버전의 `/kein-legacy:onboard`는 에이전트 지침 파일을 편집하는 하네스 규칙을 `~/.claude/rules/kein-standing-prompt.md`에도 링크했습니다. 이제 그 규칙은 `kein-legacy:standing-prompt` 스킬이고 훅이 에이전트가 지침 파일을 처음 편집할 때 그 스킬의 호출을 요구하므로 링크는 필요 없고, 아직 연결되어 있다면 에이전트가 지침 파일을 처음 읽을 때, 편집하지 않더라도, 규칙 전체를 로드하게 됩니다. `status`는 남은 링크를 `legacy`로 보고하고, `apply`와 `remove`는 그 링크가 `prompts/standing-prompt.md`를 가리킬 때 링크만 삭제하고 가리키던 파일은 지우지 않습니다. 그런 경로에 둔 사용자 자신의 사본도 같습니다. 다른 곳을 가리키는 링크는 사용자의 것이므로 그대로 둡니다.

## 제거

플러그인이 아직 켜져 있을 때 머신 설정부터 걷어냅니다.

```
/kein-legacy:onboard remove
```

제거는 HUD를(훅 없이 놓은 것도) 끄고 남아 있는 규칙 링크를 삭제하며, 플러그인은 켜진 채로 둡니다. `~/.claude/kein/hud.json`은 머신 설정이 아니라 세그먼트에 대한 사용자의 선택이므로 `remove` 뒤에도 남고, `~/.agents/kein/prompts/` 아래의 프롬프트 레이어 파일도 사용자의 글이므로 남습니다. 지우려면 직접 지우세요.

그다음 플러그인 자체를 제거합니다. `uninstall`의 기본값은 사용자 스코프이므로, 설치할 때 쓴 스코프를 넘기세요.

```sh
claude plugin uninstall kein-legacy@kein --scope user
claude plugin uninstall kein-findings@kein --scope user
claude plugin marketplace remove kein
```

`kein-findings`를 설치한 적이 없다면 그 줄은 빼세요. 심볼릭 링크 방식이라면 심볼릭 링크를 지웁니다. 플러그인을 제거해도 하네스가 프로젝트에 쓴 `.agents/kein/` 디렉터리는 삭제되지 않습니다. 그것은 사용자의 기록입니다.
