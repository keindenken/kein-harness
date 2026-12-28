# 크로스 벤더 워커

[English](../../en/guides/cross-vendor.md) | **한국어**

`ocs` 명령을 쓰면 Claude Code 세션이 일을 다른 벤더의 CLI에 워커로 넘길 수 있고, 이때 자체 서브에이전트가 쓰는 것과 같은 역할 정의가 적용됩니다. 명령은 두 가지입니다. 읽기 전용 질문을 위한 `ocs ask`와, 감독되는 쓰기 가능 워커를 위한 `ocs team`입니다. 이 가이드는 둘, 이를 설명하는 스킬, 스킬의 레인을 다른 벤더로 옮기는 플래그를 다룹니다. 모든 플래그는 [CLI 레퍼런스](../reference/cli.md)를 참고하세요.

플러그인이 켜져 있으면 `ocs`는 항상 Bash 도구의 PATH에 있습니다. 다른 벤더의 워커는 Claude의 설정을 읽지 않습니다. 역할 프롬프트, 사용자의 워커 레이어, 사용자가 준 작업만 받고, 그 밖에는 아무것도 받지 않습니다.

## ask와 team 중 고르기

| | `ocs ask` | `ocs team` |
| :--- | :--- | :--- |
| 쓰는 때 | 조언으로 답이나 리뷰 하나를 받을 때 | 구현이나 변경을 넘길 때 |
| 역할 | 읽기 전용 역할 8개 | 쓰기 가능 역할 7개 |
| 벤더 | `codex`, `antigravity` | `codex` |
| 종료 | 한 번 답하고 끝남 | 워커가 끝날 때까지 블록됨(기본 3600초) |
| 출력 | 응답을 그대로 출력 | 워커가 쓰는 보고서 파일. 명령이 그 경로를 출력 |

`/kein-legacy:guide` 스킬(`/kein-legacy:guide dispatch`와 `/kein-legacy:guide model`)은 이 선택, 플래그, 함정을 세션 앞에 보여 줍니다.

`--agent`가 없으면 두 명령 모두 사용자의 워커 레이어와 작업만 벤더의 일반 에이전트에게, `deep` 티어의 모델로 보냅니다.

## ocs ask

```sh
ocs ask codex --agent critic "Review .agents/kein/plans/export-json.md against its requirements"
ocs ask antigravity --agent critic --task-file brief.md
```

보내는 프롬프트는 역할 프롬프트, 사용자 전역 워커 레이어와 프로젝트 워커 레이어, 작업 순이며, 각각 빈 줄로 구분됩니다. 여기서 두 가지가 따라 나옵니다.

- 저장소 지침은 주입하지 않습니다. 저장소의 관례가 질문과 관련 있는지 명령은 알 수 없지만 사용자는 알 수 있으므로, 브리프에 넣으세요.
- 쓰기 가능 역할은 가능한 역할 목록과 함께 거부됩니다. 워크트리를 편집할 수 있는 단발 호출은 주변에 워크플로가 없기 때문입니다.

긴 브리프는 셸 인자가 아니라 문서입니다. `--task-file <path>`는 파일에서, `--task-file -`는 표준 입력에서 읽습니다.

`--model`과 `--effort`는 역할의 티어가 주는 모델과 effort를 대체합니다. 기본적으로 Codex는 `deep`과 `fast`에서 `medium` effort로, `standard`에서 `high`로 실행되며, `ocs ask`와 `ocs team`이 같습니다. `--effort` 없이 `--model`만 주면 `medium`으로 실행되는데, 티어의 effort는 그 티어의 모델을 위해 고른 값이기 때문입니다.

### Codex

`ocs ask codex`는 `codex exec`를 현재 디렉터리에서, 읽기 전용 샌드박스를 쓰는 임시 세션으로 실행합니다. 홈은 상속된 것이 아니라 사용자의 일반 Codex 홈(`~/.codex` 또는 `KEIN_CODEX_HOME`)에 고정해 실행하는데, 단발 조언 호출이 튜닝된 리드 설정을 가져와서는 안 되기 때문입니다. 또한 홈의 플러그인, 앱, `config.toml`이 선언한 모든 MCP 서버, 메모리, 알리미를 끕니다. 홈을 있는 그대로 두고 시작하려면 `KEIN_CODEX_VANILLA=off`를 설정하세요. 그래도 두 가지는 워커에 닿습니다. 홈의 `hooks.json`과 `AGENTS.md`이며, `AGENTS.md`는 저장소의 것과 병합됩니다.

읽기 전용 샌드박스는 읽기가 아니라 쓰기를 제한하므로, 레인은 사용자가 읽을 수 있는 파일을 모두 읽을 수 있습니다. macOS에서 `--confine`은 읽기를 저장소로 제한하고, `--allow <path>`는 경로를 하나 더합니다. 저장소의 컨텍스트도 보면 안 되는 세션에는 `/kein-legacy:cleanroom`을 쓰세요.

### Antigravity

`ocs ask antigravity`는 `agy -p`를 실행합니다. `agy`에는 자체 읽기 전용 모드가 없고, print 모드에서는 기본적으로 파일 편집과 셸 쓰기를 승인합니다. 그래서 `ocs ask`는 `agy`의 자체 상태 디렉터리와 임시 디렉터리를 제외한 모든 쓰기를 거부하는 macOS seatbelt 프로파일 아래에서 실행하고, `agy` 자체의 터미널 샌드박스는 끕니다(중첩된 샌드박스는 모든 명령을 실패시킵니다). 따라서 다음과 같습니다.

- `sandbox-exec`와 `agy`가 PATH에 있어야 하므로 macOS에서만 실행됩니다.
- 쓰기 가능한 루트(`~/.gemini`, `~/Library/Caches`, `/private/var/folders`) 안에 있는 디렉터리에서는 실행을 거부합니다.
- 모델 이름에 사고 수준이 들어 있으므로, `agy`는 사용자가 `--effort`를 넘긴 경우에만 그것을 받습니다.

`ocs team`은 `antigravity`를 받지 않습니다.

### --trace로 레인 기록하기

`--trace`는 조립된 프롬프트, 정확한 명령, 응답, stderr를 stderr에 출력되는 디렉터리인 `.agents/kein/runs/ask/<YYMMDD-HHMMSS>-<role>/` 아래에 씁니다. 이것이 없으면 아무것도 어디에도 쓰이지 않습니다. 판정이 세션보다 오래 남아야 할 때마다 붙이세요. 계획과 실행 스킬이 모든 크로스 벤더 리뷰 레인에 이것을 요구하는 것도 그 때문입니다.

## ocs team

```sh
ocs team codex --agent executor --worktree new --task-file brief.md
```

`ocs team`은 하네스의 실행 인자로 Codex 터미널을 구성하고, 이를 감독되는 워커로 Orca에 넘기고, Orca가 완료를 보고할 때까지 블록됩니다. 런, 작업, 복구는 Orca가 소유합니다. 환경은 명령이 소유합니다. 모델은 역할의 티어에서 오고, Codex 홈은 고정되며, 샌드박스는 워크트리에 쓸 수 있고 보고를 위해 Orca에 닿을 수도 있는 가장 좁은 것입니다.

Orca가 설치되어 실행 중이고 오케스트레이션이 켜져 있어야 합니다(Settings > Experimental). `ocs doctor`는 `missing`, `down`, `ready`를 보고하지만 `ready`는 Orca가 `orca status`에 응답한다는 뜻일 뿐이고 오케스트레이션 설정은 확인하지 않습니다. 그 설정이 꺼져 있으면 `ocs team`은 그것을 짚는 메시지와 함께 실패합니다.

쓰기 전에 알아 둘 것은 다음과 같습니다.

- **신뢰.** Codex는 각 홈에 프로젝트별 신뢰 기록을 둡니다. 고정된 홈에 워크트리의 기록이 없으면 `ocs team`은 거부합니다. 워커가 신뢰 프롬프트에서 멈춰 브리프를 읽지 못하기 때문입니다. 어느 경로에서든 아무것도 만들기 전에 거부합니다. `--worktree new`에서는 Orca가 워크트리를 만들기 전에 레인이 갈라져 나올 메인 워크트리의 기록을 점검하므로, 거부해도 남는 것이 없습니다. 거부 메시지는 홈의 `config.toml`에 추가할 `[projects."<path>"] trust_level = "trusted"` 항목을 출력합니다. 링크된 워크트리는 메인 워크트리의 기록을 상속합니다.
- **워크트리.** `--worktree`는 워커가 쓰는 위치를 정하며, 기본값은 현재 워크트리입니다. 한 워크트리에서 동시에 시작한 워커들은 그 안의 모든 파일을 공유하므로, `--worktree new`로 각자 자기 워크트리를 주세요. 이것은 Orca가 관리하는 워크트리를 만들고(프로젝트의 setup 훅도 실행합니다) `--branch <name>`이 그 브랜치 이름을 정합니다. 절대 경로는 기존 워크트리를 재사용합니다. `git worktree add`로 직접 만든 워크트리는 워커를 둘 수 없습니다. Orca는 자신이 아는 워크트리만 지정할 수 있기 때문입니다.
- **git 없음.** Codex 워커는 commit, stash, checkout을 할 수 없습니다. 변경은 그 브랜치에 커밋되지 않은 채 남고, 리드가 검증하고 커밋합니다.
- **보고서.** 워커는 보고서를 `.agents/kein/reports/<run_name>.md`에 쓰고 명령이 그 경로를 출력합니다. 그 파일이 산출물입니다. 명세, 실행 환경, Orca 핸들이 든 런 자체의 디렉터리는 `.agents/kein/runs/team/` 아래에 있으며, 요청하지 않아도 쓰입니다.
- **여러 레인.** 호출 하나가 워커 하나이며, 블록됩니다. 여럿을 실행하려면 호출 여럿을 백그라운드로 돌리되 각각 `--worktree new`를 쓰세요.
- **Effort.** `ocs team`은 티어별 effort가 `ocs ask`와 같습니다. `deep`과 `fast`는 `medium`, `standard`는 `high`이고, `--effort` 없이 `--model`만 주면 `medium`입니다.
- **업데이트 프롬프트.** 명령은 시작 시 Codex의 업데이트 확인을 끕니다. Orca는 업데이트 확인이 떠 있는 터미널에는 붙기를 거부하기 때문입니다.

다른 형태는 다음과 같습니다.

```sh
ocs team codex --agent executor --check --task-file brief.md
ocs team codex --resume <run-dir> --task-file correction.md
ocs team close <run-dir>
```

- `--check`는 모든 전제 조건을 확인하고, 보낼 내용을 출력하고, 멈춥니다. 아무것도 소비되지 않고 워커도 만들어지지 않습니다. 다만 호출마다 만들어지는 것이 아닌 `runs/team/`과 `reports/` 디렉터리는 만듭니다.
- `--resume <run-dir>`은 이전 워커를 같은 세션과 워크트리에서 새 작업으로 이어 갑니다. 그 워커 자신의 결과를 고칠 때 쓰세요. 새 워커라면 그것을 처음부터 다시 익혀야 합니다.
- `close <run-dir>`은 명령이 만든 워크트리를, 그 브랜치가 머지되고 커밋되지 않은 것이 없을 때 제거합니다. `--discard`는 상관없이 제거하고, 아직 붙어 있는 워커를 멈추며, 거기 있는 것을 잃습니다. 보고서와 런 디렉터리는 남습니다.

### 고정된 Codex 홈

두 명령 모두 자격 증명이 알려진 곳에서 오도록 `CODEX_HOME`을 고정합니다. `KEIN_CODEX_HOME`은 기본값 `~/.codex`를 덮어씁니다. 레인이 평소 홈이 담고 있는 것(설치된 플러그인의 스킬, `AGENTS.md`, 메모리)을 읽으면 안 될 때는 그 레인 전용 홈을 가리키게 하고, 먼저 그 홈에 자격 증명을 주세요. 벤더의 인증은 그 홈이 있는 곳에 있기 때문입니다.

`dev/kein-dev check-codex-vanilla`는 저장소의 체크아웃에서, 격리 가운데 플러그인, 앱, MCP 부분을 사용자의 로컬 Codex에 대해 다시 확인합니다.

## 티어와 모델

각 역할의 티어는 Claude 서브에이전트의 모델을 고르듯 다른 벤더의 모델도 고릅니다.

| 티어 | Claude | Codex | Antigravity(`ask`만) |
| :--- | :--- | :--- | :--- |
| `deep` | `opus` | `gpt-6.2-sol` | `gemini-3.8-flash-high` |
| `standard` | `sonnet` | `gpt-6.1-terra` | `gemini-3.8-flash-medium` |
| `fast` | `haiku` | `gpt-6-luna` | `gemini-3.8-flash-low` |

이 이름들과 위의 effort는 이 버전의 하네스 스크립트가 쓰는 것이며, 파일 하나 `plugins/kein-legacy/libexec/lib/tiers.sh`에 있습니다. Claude 서브에이전트는 `deep`이 `medium`, `standard`가 `high`, `fast`가 `medium`으로 실행되고, `analyst`, `architect`, `code-reviewer`, `critic`은 `high`로 실행됩니다. 이 역할별 예외도 역할의 frontmatter가 아니라 그 파일에 있습니다. 한 번의 호출에서 바꾸려면 `--model`과 `--effort`를 쓰세요.

## 스킬의 레인을 다른 벤더로 옮기기

일부 스킬은 레인을 이 명령들로 라우팅하는 플래그를 받습니다.

| 플래그 | 스킬 | 효과 |
| :--- | :--- | :--- |
| `--reviewer claude` | `ralplan`, `execute` | 아무것도 넘기지 않은 것과 같은 네이티브 레인 |
| `--reviewer codex` | `ralplan`, `execute` | 리뷰 레인이 네이티브 레인 대신 `ocs ask`를 통해 Codex로 실행됨 |
| `--reviewer claude,codex` | `ralplan`, `execute` | 각 리뷰 역할이 두 벤더에서 모두 실행되고, 모든 레인이 block할 수 있음 |
| `--reviewer claude,codex:advisory` | `ralplan` | Codex 레인은 보고만 하고 block할 수 없음 |
| `--planner codex` | `plan`, `ralplan` | 플래너가 `ocs team`을 통해 Codex로 실행되고, 수정은 같은 워커를 재개함 |
| `--executor codex` | `execute` | 라운드의 구현이 `ocs team`을 통해 Codex로 실행됨 |

쓸 때 중요한 세부 사항은 다음과 같습니다.

- 모든 벤더 리뷰 레인은 `--trace`와 `--task-file`로 실행됩니다.
- `ralplan` 라운드에서 Codex 리뷰 레인의 보고서는 리드가 제출합니다. 패키지는 보고서 JSON을 답 전체로 달라고 요청하고, 리드는 `--trace`로 레인을 돌려 stdout을 버린 뒤, stderr의 `trace:` 줄에서 디렉터리를 알아내 `<trace dir>/response.txt`를 `file-report --file`로 제출합니다. 다른 런의 응답은 그 런의 계획 해시를 담고 있어 낡은 것으로 거부됩니다. 같은 역할의 Codex 레인 둘이 같은 초에 끝나면 trace 디렉터리를 공유하기 때문에 이 점이 중요합니다. Claude 훅은 Codex 레인에 닿지 않으므로 lane-guard 훅은 그 레인이 다른 레인의 보고서를 보지 못하게 하지 못합니다.
- 쓰기 가능 역할은 `--reviewer`가 무엇을 지정하든 네이티브로 실행됩니다. `ocs ask`가 거부하기 때문입니다.
- `execute` 라운드에서도 Codex 리뷰 레인의 보고서는 리드가 같은 방식으로 제출합니다. `ocs state execute file-report <state.json> <task-id> --role <role> --file <response.txt>`로 제출하며, 다른 런의 응답은 그 런의 워크트리 지문을 담고 있어 낡은 것으로 거부됩니다.
- codex executor는 자기 워크트리에서 가장 잘 작동합니다. `--worktree new --branch <type>/<slug>`를 쓰세요. 변경은 그 브랜치에 커밋되지 않은 채 남아 리드가 검증하고 커밋하며, 작업이 승인될 때까지 트리는 남습니다. 수정은 그 안에서 워커를 재개하기 때문입니다.
- 브리지는 역할 프롬프트, 워커 레이어, 작업만 보내므로, 리드가 보내는 모든 패키지에 저장소의 지침을 넣어야 합니다.
- `--executor lead`(줄여서 `--lead`)는 벤더가 아닙니다. 리드가 작업을 위임하지 않고 직접 구현할 수 있게 합니다. `--executor`는 값을 하나만 받으므로 `--executor codex`와는 함께 쓸 수 없습니다. 스킬 레퍼런스의 `execute` 항목에 설명되어 있습니다.
- `--planner lead`(줄여서 `--lead`)는 벤더가 아닙니다. 리드가 계획을 직접 씁니다. 스킬 레퍼런스의 `ralplan` 항목에 설명되어 있습니다. `--planner`에서 다른 벤더는 Codex뿐이며, 다른 값은 거부됩니다.
