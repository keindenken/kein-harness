# CLI

[English](../../en/reference/cli.md) | **한국어**

하네스에는 명령이 둘 있습니다. `kein` 플러그인이 켜져 있는 동안 Bash 도구의 PATH에 올려 주는 `ocs`, 그리고 `kein-findings` 플러그인이 올려 주는 `findings`입니다. 하네스 자체를 빌드하고 테스트하는 명령은 `dev/kein-dev`에 속하며 여기서는 다루지 않습니다. [기여하기](../contributing.md#개발-명령)를 참고하십시오.

## ocs

`ocs`는 단일 진입점입니다. 각 서브커맨드는 `plugin/libexec/ocs-<name>`의 실행 파일이며, 서브커맨드가 그 자체로 셸 명령이 되지 않도록 PATH 밖에 둡니다. 서브커맨드 파일의 첫 `#:` 주석 줄이 `ocs help`의 요약이 됩니다.

```sh
ocs help          # also: ocs -h, ocs --help
ocs version       # also: ocs -v, ocs --version
ocs <command> [args...]
```

`ocs help`는 찾은 파일에서 명령 목록을 만듭니다. 아래 요약은 현재 `ocs help`가 출력하는 내용을 줄여 옮긴 것입니다.

| 명령 | 요약 |
| :--- | :--- |
| [`ask`](#ocs-ask) | Ask another vendor's CLI a question as a canonical role. Advisory only. |
| [`cleanroom`](#ocs-cleanroom) | Run Claude Code or Codex in a clean room: a folder whose session sees only that folder. |
| [`doctor`](#ocs-doctor) | Report how the harness resolved itself in the current session. |
| [`home-run`](#ocs-home-run) | Bind this Orca pane to its own home Run, creating it once, so mail reaches the lead before its first lane and after every one. |
| [`report-back`](#ocs-report-back) | Send a run's result to the session that tossed it, when the input document names one in a `report-to:` line. |
| [`state`](#ocs-state) | Run a workflow's state machine. |
| [`state-dir`](#ocs-state-dir) | Print (and create) a kein state directory for the current project. |
| [`team`](#ocs-team) | Add one supervised teammate from another vendor's CLI as a canonical role. |
| [`toss`](#ocs-toss) | Hand a document to a new Orca worktree and launch a session on it, the same script `/kein:toss` runs. |
| [`validate`](#ocs-validate) | Validate a workflow artifact. |

알 수 없는 명령은 사용법 텍스트를 stderr에 출력하고 1로 종료합니다.

kein 하네스의 `bin/`이 PATH에 둘 이상 있으면 `ocs`는 실행을 거부합니다. 자신이 속한 루트와 찾은 다른 루트를 출력하고 1로 종료합니다. 이는 `--plugin-dir`로 고정한 세션을, 이미 PATH에 하네스가 있는 셸에서 시작했을 때 일어납니다. 그러면 세션의 스킬은 한 트리에서, `ocs`는 다른 트리에서 오기 때문입니다. PATH에 kein `bin/`이 없는 셸에서 세션을 시작하십시오.

### ocs ask

```sh
ocs ask <provider> [--agent <role>] [--trace] [--confine [--allow PATH]...] [--model M] [--effort E] (<task...> | --task-file <path>)
```

다른 벤더의 CLI에 정식 역할로 보내는, 조언 전용 단발 질문입니다. 응답은 stdout으로 출력됩니다. 조립되는 프롬프트는 역할 프롬프트, 사용자 전체 및 프로젝트 워커 레이어, 작업 순이며 각각 빈 줄로 구분됩니다. 리포지토리 지침은 주입하지 않습니다. 리포지토리의 관례가 질문과 관련 있는지는 호출자만 알기 때문입니다. 필요하면 작업에 넣으십시오.

| 인자 | 의미 |
| :--- | :--- |
| `<provider>` | `codex` 또는 `antigravity`. |
| `--agent <role>` | 읽기 전용 역할. 쓰기 가능 역할은 거부되고, 알 수 없는 역할은 받는 역할 목록과 함께 거부됩니다. 없으면 작업은 워커 레이어만 붙어 `deep` 티어의 모델로 갑니다. |
| `--trace` | 조립된 프롬프트, 호출, 응답, stderr를 상태 디렉터리의 `runs/ask/<YYMMDD-HHMMSS>-<role or general>/` 아래에 기록하고 `trace: <dir>`를 stderr에 출력합니다. 없으면 어디에도 쓰지 않습니다. |
| `--confine` | macOS의 Codex 전용. 레인이 읽을 수 있는 곳을 현재 디렉터리, 그 리포지토리, 그 리포지토리의 git 디렉터리로 제한합니다. 쓸 수 있는 곳은 임시 디렉터리뿐이고 명령은 네트워크를 쓰지 못합니다. 이때 Codex는 `--sandbox read-only` 대신 permission profile로 실행됩니다. `--sandbox read-only`는 쓰기만 제한하고 모든 파일을 읽을 수 있게 두기 때문입니다. `KEIN_CODEX_VANILLA` 값과 관계없이 홈의 `config.toml`, 규칙, 훅은 무시되며, 홈의 `AGENTS.md`는 그래도 닿습니다. |
| `--allow PATH` | `--confine`과 함께, 읽을 수 있는 경로를 하나 더합니다. 여러 번 줄 수 있습니다. 없는 경로나 홈 디렉터리를 포함하는 경로는 거부됩니다. |
| `--model M` | 역할의 티어가 정하는 모델을 대체합니다. |
| `--effort E` | 추론 노력을 대체합니다. Codex 기본값은 티어의 노력으로, `deep`과 `fast`는 `medium`, `standard`는 `high`이고 `--effort` 없이 `--model`만 주면 `medium`입니다. Antigravity는 모델 이름이 노력을 정하며 `--effort`는 주어졌을 때만 전달됩니다. |
| `--task-file <path>` | 작업을 파일에서 읽고, 경로가 `-`이면 stdin에서 읽습니다. 작업과 `--task-file`을 함께 주지 마십시오. |

티어와 모델의 대응표는 [에이전트](agents.md#모델-티어)에 있습니다.

Codex는 `CODEX_HOME`을 `$KEIN_CODEX_HOME`, 없으면 `~/.codex`로 고정하고, 플러그인, 앱, 메모리, 알리미, 홈이 선언한 모든 MCP 서버를 끈 채 `codex exec --ephemeral --sandbox read-only`로 실행됩니다([`KEIN_CODEX_VANILLA`](configuration.md#환경-변수) 참고).

Antigravity는 `agy -p`를 실행하는데, 이것은 자체 읽기 전용 모드가 없고 print 모드에서 편집을 기본으로 승인합니다. 그래서 `ocs ask`는 agy 자신의 상태 및 임시 디렉터리를 제외한 모든 쓰기를 거부하는 macOS seatbelt 프로파일 아래에서 실행합니다. `sandbox-exec`와 `agy`가 PATH에 있어야 하므로 macOS에서만 동작하며, 프로파일이 쓰기를 허용해 둔 `~/.gemini`, `~/Library/Caches`, `/private/var/folders` 아래 디렉터리에서는 실행을 거부합니다. 이 설정의 근거가 된 측정은 `plugin/libexec/ocs-ask`의 주석에 기록되어 있습니다.

실패하면 제공자의 상태로 종료하며, 제공자가 최종 메시지를 돌려주지 않으면 1로 종료합니다.

### ocs cleanroom

```sh
ocs cleanroom claude DIR [--allow PATH]... [--room-config] [--raw] [-- claude args...]
ocs cleanroom codex  DIR [--allow PATH]... [--no-web] [-- codex exec args...]
ocs cleanroom audit  DIR [--watch PATH]...
```

`DIR`에서 별도 세션을 시작합니다. 폴더가 없으면 만들고, git 리포지토리가 아니면 초기화합니다. 상속되는 컨텍스트(CLAUDE.md, AGENTS.md, 규칙, 스킬, 에이전트, 명령, MCP 서버, 훅, 메모리, git 상태)는 세션에 닿지 않고, `DIR` 밖의 읽기는 거부됩니다. 웹 접근은 그대로입니다.

| 인자 | 의미 |
| :--- | :--- |
| `--allow PATH` | 읽을 수 있는 경로를 하나 더합니다. 여러 번 줄 수 있습니다. `claude`에서는 파일 도구가 그곳에 쓸 수도 있습니다. |
| `--room-config` | `claude` 전용. 폴더 자신의 CLAUDE.md와 `.claude/`를 불러오고, 그 설정 파일에 쓰는 것을 거부합니다. |
| `--raw` | `claude` 전용. 감사에 쓸 API 요청 본문을 기록합니다. |
| `--no-web` | `codex` 전용. 명령의 네트워크와 웹 검색을 끕니다. |
| `--watch PATH` | `audit` 전용. 세션에 나타나면 안 되는 텍스트가 든 파일이나 디렉터리. 여러 번 줄 수 있습니다. 기본값은 폴더의 상위와 사용자의 CLAUDE.md 및 규칙입니다. |

`codex`는 macOS에서만 동작합니다. permission profile을 바꾸거나 넓히는 인자를 거부하고, Codex 홈의 `AGENTS.md`나 `AGENTS.override.md`에 내용이 있으면 시작하지 않습니다. 그것을 빼는 옵션이 없기 때문입니다. `claude`는 macOS에서만 시험했습니다.

`audit`은 `CLEAN`을 출력하고 0으로, 또는 `NOT CLEAN`을 출력하고 1로 종료합니다. 세션을 찾지 못하면 실패하므로 시작하지 못한 실행이 통과하지 않습니다. 텍스트를 비교하므로 바꿔 쓰거나 인코딩한 누출, 24자보다 짧은 누출은 보지 못합니다.

상태는 `~/.cache/cleanroom/`, 또는 `CLEANROOM_STATE` 아래에 둡니다. 각 부분을 어떻게 측정했는지는 하네스 리포지토리의 `.agents/docs/research/261201-cleanroom/`에 있습니다.

### ocs team

```sh
ocs team <provider> [--agent <role>] [--worktree new|<path>] [--branch B] [--check] [--model M] [--effort E] [--timeout S] (<task...> | --task-file <path>)
ocs team <provider> --resume <run-dir> [--model M] [--effort E] [--timeout S] (<task...> | --task-file <path>)
ocs team close <run-dir> [--discard]
```

브리지의 쓰기 가능한 절반입니다. 하네스 자체의 시작 인자를 붙인 Codex 터미널을 구성하고, 감독받는 워커로 Orca에 넘기고, Orca의 완료 신호가 올 때까지 블로킹합니다. 한 번 호출이 워커 하나입니다. 레인 여러 개를 돌리려면 호출 여러 개를 백그라운드로 보내고 각각에 `--worktree new`를 주십시오. 워크트리를 공유하는 레인은 그 안의 모든 파일을 공유하기 때문입니다.

제공자는 `codex`이며, `antigravity`는 `ocs team`이 받지 않습니다. Orca가 설치되어 실행 중이어야 합니다(`ocs doctor`가 알려 줍니다).

| 인자 | 의미 |
| :--- | :--- |
| `--agent <role>` | 읽기 전용이 아닌 역할. 읽기 전용 역할은 `ocs ask`를 안내하며 거부됩니다. 없으면 워커는 워커 레이어만 받고 `deep` 티어의 모델로 실행됩니다. |
| `--worktree new\|current\|<path>` | 워커가 쓰는 곳. 기본값 `current`(또는 `.`)는 현재 디렉터리입니다. `new`는 `orca worktree create`로 이 레인을 위한 Orca 관리 워크트리를 만들며, 이때 프로젝트의 setup 훅이 실행됩니다. 절대 경로는 기존 git 워크트리를 재사용합니다. 상대 경로는 거부됩니다. |
| `--branch B` | `--worktree new`일 때 레인의 브랜치 이름. 기본값은 Orca의 것입니다. 이름은 유효해야 하고 이미 있으면 안 됩니다. |
| `--check` | 모든 사전 조건을 실행하고, 보낼 내용을 출력하고, 워커, Orca 런, 워크트리가 만들어지기 전에 멈춥니다. `ocs state-dir`로 경로를 해석하면 디렉터리가 만들어지므로, 상태 디렉터리의 `runs/team/`과 `reports/`는 그래도 만들어집니다. `--resume` 및 `--worktree new`와 함께 쓰면 거부됩니다. |
| `--model M`, `--effort E` | 티어가 줄 모델과 노력을 대체합니다. 기본 노력은 `ocs ask`처럼 티어의 노력으로, `deep`과 `fast`는 `medium`, `standard`는 `high`이고 `--effort` 없이 `--model`만 주면 `medium`입니다. |
| `--timeout S` | 워커를 기다리는 초 단위 시간. 기본값은 3600입니다. |
| `--resume <run-dir>` | 이전 호출의 워커를 그 세션과 워크트리에서 새 작업으로 이어갑니다. 역할, 모델, 노력의 기본값은 그 호출의 것이며 역할은 바꿀 수 없습니다. `--worktree`와 `--branch`는 거부됩니다. 런 디렉터리에는 세션이 기록되어 있어야 하는데, 호출은 완료하거나 실패할 때 세션을 기록하고 타임아웃될 때는 기록하지 않습니다. 워크트리가 아직 있어야 합니다. |
| `--task-file <path>` | `ocs ask`와 같습니다. |
| `close <run-dir> [--discard]` | 이 명령이 만든 워크트리를, 그 브랜치가 만들어진 브랜치에 병합되고 커밋하지 않은 것이 없을 때 제거합니다. 레인의 보고서와 런 디렉터리는 호출자의 상태 디렉터리에 남습니다. `--discard`는 상관없이 워크트리를 제거하고, 아직 붙어 있는 워커를 멈추며, 거기 있는 것을 잃습니다. |

이 명령이 소유하는 것은 실행 환경입니다. Orca 자체의 에이전트 실행은 벤더당 전역 명령 하나만 받기 때문입니다. 모델은 역할의 티어에서 옵니다. Codex 홈은 `ocs ask`와 같이 고정됩니다. 샌드박스는 네트워크 접근이 켜진 `workspace-write`이며, 워커가 워크트리에 쓰면서 Orca에 닿아 보고할 수 있게 하는 측정된 가장 좁은 설정입니다. 여기에 워커가 보고서를 쓸 수 있도록 워크트리의 `.agents/` 디렉터리가 추가 쓰기 루트로 들어갑니다. 이 샌드박스에서 git 상태는 쓸 수 없으므로 Codex 워커는 커밋, 스태시, 체크아웃을 할 수 없으며, git은 리드에게 남습니다.

워커, Orca 런, 워크트리가 만들어지기 전에, 워크트리가 고정된 Codex 홈에 신뢰 기록이 없으면 명령은 거부합니다. 신뢰되지 않은 디렉터리는 에이전트를 프롬프트에서 멈추게 하고, 브리프가 그 프롬프트에 입력되어 버리기 때문입니다. 오류 메시지는 `config.toml`에 추가할 `[projects."<path>"]` 항목을 출력합니다. 운영자의 설정을 편집하지는 않습니다. Codex 빌드가 역할 프롬프트를 싣는 `developer_instructions` 필드를 더 이상 받지 않을 때도 거부합니다.

워커의 워크트리 상태 디렉터리 아래에 다음을 씁니다.

- `runs/team/<YYMMDD-HHMMSS>-<role or general>/`, 즉 런 디렉터리. 역할 프롬프트(`role.md`), 작업과 출력 계약(`spec.txt`), 시작 기록(`command.txt`)을 담으며, 시작 기록에는 Orca 런, 작업, 디스패치, 터미널 핸들과 Codex 세션도 들어 있습니다. 같은 초에 시작한 레인에는 숫자 접미사가 붙어 이름이 `<stamp>-<n>-<role>`이 됩니다.
- `reports/<run name>.md`, 워커가 쓰고 명령이 경로를 출력하는 보고서. 이 파일이 산출물입니다. 레인의 보고서는 남겨 둘 가치가 있는 기록이므로 임시 디렉터리인 `runs/` 아래에 두지 않습니다.

`ocs ask`와 달리 `ocs team`에는 trace 플래그가 없으며 항상 런 디렉터리를 기록합니다.

### ocs toss

```sh
ocs toss <document> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>]] [--name <name>] [--branch <name>] [--issue <number>] [--base <ref>] [--flags '<flags>'] [--here]
```

`/kein:toss` 뒤에 있는 스크립트 `scripts/toss.sh`를 인자 그대로 실행하며, 출력과 종료 상태도 그대로 돌아옵니다. 옵션과 스크립트가 하는 일은 [toss](skills.md#toss)에 있습니다. `/kein:toss`는 사용자만 시작하는 스킬이므로, 이 명령은 execute 런의 리드가 같은 스크립트에 닿는 길입니다. 작업 하나를 자기 워크트리의 자식 세션에 넘길 때 씁니다([워크플로](../guides/workflows.md#워크트리-레인)를 참고하십시오).

서브에이전트는 이 명령을 쓸 수 없습니다. 스폰 가드가 `ocs toss`, `ocs-toss`, 그리고 모든 `toss.sh`를 워커에게 거부하며, `ocs team`과 `ocs ask`를 거부하는 것과 같습니다. 워커가 세션을 띄우면 리드가 파악하는 작업 소유 지도 밖에 작업이 생기기 때문입니다. 그 파일들을 읽기만 하는 것은 계속 허용됩니다.

### ocs doctor

```sh
ocs doctor
```

현재 세션에서 하네스가 스스로를 어떻게 해석했는지 출력합니다. 플러그인 루트, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_CONFIG_DIR`, `CLAUDE_PROJECT_DIR`, 현재 디렉터리, 각 컴포넌트 디렉터리(`agents/`, `skills/`, `libexec/`, `workflows/`, `hooks/`)의 항목 수, 그리고 `orca:` 줄입니다. `orca:` 줄은 Orca에 닿을 수 있으면 `ready`, 설치되어 있지만 실행 중이 아니면 `down`(`orca open`으로 시작), 설치되어 있지 않으면 `missing`이라고 말합니다. 이어지는 `codex:` 절은 codex 로그인 방식과 ChatGPT 플랜을, 구독 기간이 끝나는 날짜 또는 끝난 날짜와 함께 보여 줍니다. codex가 마지막으로 로그인하거나 갱신할 때 저장한 토큰을 로컬에서 읽으므로, 그 갱신 시점만큼만 최신입니다. 플랜에 들어 있지 않은 codex 티어 모델은 `ocs ask`와 `ocs team`에서 "not supported when using Codex with a ChatGPT account"로 실패합니다. `toss` 같은 스킬이 이것을 가장 먼저 실행합니다.

### ocs home-run

```sh
ocs home-run [--hook]
```

이 Orca 터미널을 자신의 홈 런에 묶고(한 번만 만듭니다), 터미널로 가는 메일이 리드의 첫 레인 전에도, 모든 레인 뒤에도 리드에게 닿게 합니다. 터미널의 홈 런 기록은 리포지토리 밖의 `${XDG_STATE_HOME:-~/.local/state}/kein/orca-home/<terminal handle>`에 둡니다. 창(pane)은 리드가 있게 된 워크트리보다 오래 살기 때문입니다. Orca 밖(`ORCA_TERMINAL_HANDLE` 없음)에서는 묶을 것이 없어 0으로 종료합니다.

`--hook`은 `SessionStart` 훅이 호출하는 방식입니다. `--hook`이 있으면 아무것도 출력하지 않고, 대화형 세션(`CLAUDE_CODE_ENTRYPOINT`가 `cli`)에서만 동작하며, 묶이지 않았거나 kein 런에 남겨진 창만 다시 묶으므로, Orca 자체의 오케스트레이션 루프가 조율 중인 런에서 바인딩을 가져가지 않습니다. `ocs team`은 `--hook` 없이 이것을 호출해, 디스패치가 붙은 뒤, 레인의 완료를 확인한 뒤, 레인의 런이 만들어졌다면 종료 시에 창을 다시 묶습니다. `-h`는 사용법을 출력합니다.

### ocs report-back

```sh
ocs report-back <input document> --status <word> --body-file <file> [--slug <slug>]
```

토스된 런의 보고를 그 런을 토스한 세션에 보냅니다. 세션은 `/kein:toss`가 입력 문서의 첫 `## ` 제목 위에 써 두는 `report-to: <handle>` 줄이 가리키며, 명령은 이 줄을 `ocs state ralplan header-line --get`으로 읽습니다. `orca orchestration send --to <handle> --type status`로 보내고, 제목은 `<slug>: <status>`, 본문은 파일의 내용입니다. slug를 생략하면 문서의 파일 이름에서 `.md`를 뺀 값을 씁니다.

`report-to:` 줄이 없는 문서는 오류가 아닙니다. 기다리는 세션이 없으므로 명령은 안내 한 줄을 출력하고 아무것도 보내지 않은 채 0으로 종료합니다. 그래서 ralplan, execute, fsd가 줄이 있는지 따로 확인하지 않고 모든 런의 끝에서 이 명령을 부를 수 있습니다. 읽을 수 없는 문서나 빠진 `--status`·`--body-file`은 2로, `orca`가 없으면 1로 종료합니다.

### ocs state

```sh
ocs state <workflow> <args...>
```

워크플로의 지속적인 런 상태를 소유하는 그 워크플로의 상태 머신을 실행합니다. `plugin/skills/<workflow>/scripts/state.py`로 디스패치하며, 없으면 `no state machine for workflow '<workflow>'`를 출력하고 1로 종료합니다. 상태 머신이 있는 워크플로는 `execute`, `ralplan`, `fsd`, `paralplan`입니다. 각각의 전이 명령은 `ocs state <workflow> --help`로 확인하며, 로드될 때 이 도움말을 포함하는 스킬은 없습니다. 상태 파일은 상태 디렉터리의 `runs/<workflow>/` 아래에 있습니다.

스킬 텍스트는 스크립트를 `ocs state`와 `ocs validate`로 호출합니다. `CLAUDE_PLUGIN_ROOT`가 Bash 도구의 환경에 없어서, 스킬에 스크립트 경로를 적으면 우연히만 해석되기 때문입니다.

### ocs state-dir

```sh
ocs state-dir [<sub>]
```

프로젝트의 kein 상태 디렉터리, 또는 그 하위 디렉터리 `<sub>`(예: `ocs state-dir runs/interview`)를 출력하고 만듭니다. 기준 경로는 다음 순서로 정해집니다.

1. `$KEIN_STATE_ROOT/.agents/kein`, 명시적 고정.
2. `$CLAUDE_PROJECT_DIR/.agents/kein`, 세션 자신의 답. 현재 디렉터리보다 우선하는데, 리드가 플러그인 자신의 디렉터리로 들어가면 `git rev-parse`가 하네스 리포지토리를 가리키게 되어 작업 중인 프로젝트가 아니라 그곳에 런 원장이 쌓이기 때문입니다.
3. `<git top level>/.agents/kein`.
4. 범위에 리포지토리가 없으면 `${CLAUDE_CONFIG_DIR:-~/.claude}/kein`.

상태는 벤더의 config home이 아니라 리포지토리에 두므로, Claude에서 시작한 런을 Codex에서 이어갈 수 있고 그 반대도 됩니다. 무엇이 어디에 가는지는 [설정](configuration.md#상태-디렉터리)을 참고하십시오.

### ocs validate

```sh
ocs validate <workflow> <args...>
```

워크플로 산출물의 형식을 검사합니다. `plugin/skills/<workflow>/scripts/validate_artifacts.py`로 디스패치하며, 없으면 1로 종료합니다. 현재는 `interview`에만 있습니다.

```sh
ocs validate interview requirements <path>
ocs validate interview ledger <path>
```

## findings

`findings`는 `kein-findings` 플러그인의 유일한 명령입니다. 에이전트 런타임이 어떻게 동작하는지에 대해 기록된 측정을 찾고, 나열하고, 검사합니다.

```sh
findings where
findings list [--all]
findings check [<file>...]
```

| 서브커맨드 | 동작 |
| :--- | :--- |
| `where` | findings 루트를 출력합니다. 없으면 3으로 종료합니다. |
| `list` | finding마다 한 줄을, 탭으로 구분한 필드(파일 이름, `measured` 날짜, `status`, `claim`)로 출력합니다. `superseded` finding은 `--all`이 없으면 제외됩니다. 루트가 없으면 출력 없이 3으로 종료합니다. |
| `check [<file>...]` | 지정한 파일, 지정하지 않으면 루트의 모든 파일을 검증합니다. 문제마다 한 줄을 출력하고 문제가 있으면 1로, 루트가 없으면 3으로 종료합니다. `unrecorded`로 표시된 필드는 허용되며 stderr 안내에 개수로 집계됩니다. |

루트는 `$KEIN_FINDINGS_DIR`이 가리키는 디렉터리이고, 없으면 `~/.agents/findings`이며, 존재해야 합니다. 플러그인 밖에 있는 이유는 플러그인은 모두에게 배포되는데 finding은 한 사람의 것이기 때문입니다.

finding은 루트 바로 아래의 `YYMMDD-<slug>.md`(소문자 slug)라는 이름의 파일이며, 한 줄짜리 `key: value` 쌍으로 된 frontmatter를 가집니다.

| 키 | 규칙 |
| :--- | :--- |
| `claim` | 필수. 최대 200자. |
| `measured` | 필수. 파일 이름의 날짜와 일치하는 `YYYY-MM-DD` 날짜. |
| `versions` | 필수. 측정한 도구 버전, 또는 `unrecorded`. |
| `reproduce` | 필수. 다시 실행할 명령, 또는 `unrecorded`. |
| `status` | 필수. `current`, `superseded`, `disputed` 중 하나. |
| `superseded_by` | 선택이며, `status`가 `superseded`일 때만 정확히 필수. 루트에 있는 다른 finding을 가리켜야 합니다. |
| `project` | 선택. |

그 밖의 키는 거부되고, 루트의 하위 디렉터리와 `.md`가 아닌 파일은 거부되고, 본문이 같은 파일 둘은 거부되며, 본문에는 최상위 제목이 정확히 하나 있어야 합니다. 이 제한은 저장소에 색인이나 분류 체계가 자라지 않게 합니다. 인자 없는 `findings`는 사용법 줄을 출력하고 2로 종료하며, 알 수 없는 서브커맨드도 2로 종료합니다.
