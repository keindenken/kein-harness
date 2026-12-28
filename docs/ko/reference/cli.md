# CLI

[English](../../en/reference/cli.md) | **한국어**

하네스에는 명령이 둘 있습니다. `kein-legacy` 플러그인이 켜져 있는 동안 Bash 도구의 PATH에 올려 주는 `ocs`, 그리고 `kein-findings` 플러그인이 올려 주는 `findings`입니다. 하네스 자체를 빌드하고 테스트하는 명령은 `dev/kein-dev`에 속하며 여기서는 다루지 않습니다. [기여하기](../contributing.md#개발-명령)를 참고하십시오.

## ocs

`ocs`는 단일 진입점입니다. 각 서브커맨드는 `plugins/kein-legacy/libexec/ocs-<name>`의 실행 파일이며, 서브커맨드가 그 자체로 셸 명령이 되지 않도록 PATH 밖에 둡니다. 서브커맨드 파일의 첫 `#:` 주석 줄이 `ocs help`의 요약이 됩니다.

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
| [`lock`](#ocs-lock) | Run a command when this machine's queue of heavy runs gives it a turn; status shows who runs and who waits. |
| [`report-back`](#ocs-report-back) | Send a run's result to the session that tossed it, when the input document names one in a `report-to:` line. |
| [`state`](#ocs-state) | Run a workflow's state machine. |
| [`state-dir`](#ocs-state-dir) | Print (and create) a kein state directory for the current project. |
| [`team`](#ocs-team) | Add one supervised teammate from another vendor's CLI as a canonical role. |
| [`toss`](#ocs-toss) | Hand a document to a new Orca worktree and launch a session on it, the same script `/kein-legacy:toss` runs. |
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

Antigravity는 `agy -p`를 실행하는데, 이것은 자체 읽기 전용 모드가 없고 print 모드에서 편집을 기본으로 승인합니다. 그래서 `ocs ask`는 agy 자신의 상태 및 임시 디렉터리를 제외한 모든 쓰기를 거부하는 macOS seatbelt 프로파일 아래에서 실행합니다. `sandbox-exec`와 `agy`가 PATH에 있어야 하므로 macOS에서만 동작하며, 프로파일이 쓰기를 허용해 둔 `~/.gemini`, `~/Library/Caches`, `/private/var/folders` 아래 디렉터리에서는 실행을 거부합니다. 이 설정의 근거가 된 측정은 `plugins/kein-legacy/libexec/ocs-ask`의 주석에 기록되어 있습니다.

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

`/kein-legacy:toss` 뒤에 있는 스크립트 `scripts/toss.sh`를 인자 그대로 실행하며, 출력과 종료 상태도 그대로 돌아옵니다. 옵션과 스크립트가 하는 일은 [toss](skills.md#toss)에 있습니다. `/kein-legacy:toss`는 사용자만 시작하는 스킬이므로, 이 명령은 execute 런의 리드가 같은 스크립트에 닿는 길입니다. 작업 하나를 자기 워크트리의 자식 세션에 넘길 때 씁니다([워크플로](../guides/workflows.md#워크트리-레인)를 참고하십시오).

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

### ocs lock

```sh
ocs lock [--label TEXT] -- <command> [args...]
ocs lock status [--json]
ocs lock release <ticket>
ocs lock --help
```

이 머신의 무거운 실행 대기열이 차례를 줄 때 `<command>`를 실행합니다. 여러 워크트리나 세션에서 시작한 테스트 스위트가 한꺼번에 돌지 않게 하려는 것입니다. 명령은 셸 없이 바로 실행되므로 파이프라인이 필요하면 `sh -c '...'`를 넘기십시오. `--label`은 `status`와 대기 안내에서 실행을 부르는 이름이며, 기본값은 명령줄입니다. 어떤 프로젝트도 이것을 호출하지 않습니다. 어떤 명령을 감쌀지는 사용자가 정하며, 보통 자신의 프롬프트 레이어에 규칙을 두어 정합니다([사용자 지정](../guides/customizing.md#여러-워크트리에서-무거운-실행-줄-세우기)).

데몬은 없습니다. 대기열은 티켓 파일의 디렉터리인 `~/.cache/kein/ocs-lock/`이고(홈은 시스템 사용자 데이터베이스가 알려 주는 홈이라서 `HOME`이나 `TMPDIR`이 바뀌어도 옮겨지지 않으며, 옮기려면 `OCS_LOCK_DIR`을 씁니다), 모든 결정은 기다리는 쪽이 파일 잠금 아래에서 내립니다. 티켓은 만들어진 순서대로 처리합니다. 기다리는 쪽은 기다린 지 1초가 지나 쥔 실행의 CPU 사용량을 말할 수 있게 되었을 때, 그리고 그 뒤 60초마다 stderr에 안내를 출력합니다. 내용은 자기 순번, 누가 쥐고 있는지, 얼마나 오래 얼마만큼의 CPU로 돌고 있는지, 아직 들어가지 못하는 이유, 그리고 빠져나갈 두 방법인 `OCS_LOCK=off`와 `ocs lock release`입니다.

**누가 들어가는가.** 가장 오래 기다린 티켓만 들어갈 수 있습니다. 쥐고 있는 실행이 없으면 바로 들어가며, 이것이 부하와 메모리를 무시하는 유일한 경우이므로 어떤 실행이든 반드시 앞으로 나아갑니다. 그렇지 않으면 다음이 모두 성립해야 합니다.

- 메모리 압박이 critical이 아니다.
- 쥐고 있는 실행이 한도보다 적다.
- 마지막 입장 이후 `OCS_LOCK_SETTLE`초가 지났다. 방금 들어간 실행이 부하 평균에 드러나는 데 1분가량 걸리기 때문입니다.
- 코어당 부하 평균이 `OCS_LOCK_LOAD_PER_CORE`보다 낮다.
- 메모리 압박이 warn이 아니다.

쥐고 있는 실행은 그 프로세스가 무엇을 하든 셉니다. 메모리 압박은 macOS에서는 커널 자신의 단계(`kern.memorystatus_vm_pressure_level`)이고, Linux에서는 `/proc/pressure/memory`입니다(`some avg10`이 `OCS_LOCK_MEM_PSI` 이상이면 warn, `full avg10`이 그 이상이면 critical). 읽을 수 없는 값은 정상으로 칩니다.

모든 기본값은 바꿀 수 있고, 한 머신을 측정해 얻은 수는 하나도 없습니다.

| 설정 | 기본값 | 숫자의 출처 |
| :--- | :--- | :--- |
| `OCS_LOCK_MAX` | 2 | 가정입니다. 무거운 테스트 실행은 러너 기본값에서 논리 코어의 절반 정도를 쓰므로 둘이면 머신이 찹니다. |
| `OCS_LOCK_LOAD_PER_CORE` | 0.75 | 부하 평균이 코어 수와 같다는 것은 모든 코어에 실행 가능한 스레드가 있다는 뜻입니다. 0.75는 방금 들어간 실행이 올라가는 몫으로 4분의 1을 남깁니다. |
| `OCS_LOCK_SETTLE` | 60초 | `load1`은 시간 상수 1분으로 감쇠합니다. |
| `OCS_LOCK_MEM_PSI` | 10 | Linux 전용입니다. 커널 문서에 임계값이 없으므로 시작값입니다. |
| `OCS_LOCK_GRACE` | 30초 | 아래 익스프레스 레인의 유예 시간입니다. |
| `OCS_LOCK_EXPRESS` | 1 | 한도를 넘어 동시에 돌 수 있는 익스프레스 실행의 수입니다. 0이면 레인을 끕니다. |
| `OCS_LOCK_EXPRESS_LOAD_PER_CORE` | 1.0 | 모든 코어에 실행 가능한 스레드가 있는 상태입니다. |
| `OCS_LOCK_GROUP_WAIT` | 10초 | 명령이 끝난 뒤 남은 프로세스를 래퍼가 기다리는 시간입니다. |
| `OCS_LOCK_STATUS_SAMPLE` | 2초 | `status`가 CPU를 재는 간격입니다. |

**가장 엄격한 쥔 쪽이 이깁니다.** 호출자마다 자기 환경에서 설정을 읽으므로, 쥐고 있는 동안에는 그 실행이 기록한 `OCS_LOCK_MAX`와 `OCS_LOCK_EXPRESS`가 모두를 묶습니다. 유효 한도는 호출자와 모든 쥔 실행 중 가장 낮은 값이고, 익스프레스 레인은 쥔 실행이 모두 허용할 때만 열립니다. 그래서 `OCS_LOCK_MAX=1 OCS_LOCK_EXPRESS=0`을 준 호출자는 그 실행이 쥐고 있는 동안 다른 호출자가 무엇을 설정했든 엄격한 배타를 얻습니다. 엄격한 배타가 머신 전체에 걸리려면 모든 호출자가 둘 다 설정해야 합니다.

**익스프레스 레인.** 들어갈 수 없는 실행이라도 다음이 모두 성립하면 익스프레스 실행으로 바로 시작합니다.

- `OCS_LOCK_EXPRESS`가 0보다 크고, 쥔 실행들이 기록한 값도 모두 0보다 크다.
- 같은 리포지토리의 같은 명령의 최근 20회 중(한 리포지토리의 모든 워크트리가 기록을 공유합니다) 깨끗한 짧은 실행이 하나 있다. 깨끗한 짧은 실행이란 `OCS_LOCK_GRACE`초 안에 종료 코드 0으로 끝났고, 시그널로 중단되지도 않았고, 시그널을 전달받지도 않은 실행입니다. 빠른 실패나 중단된 실행은 그 명령이 실제 일을 할 때 얼마나 걸리는지 말해 주지 않으므로 세지 않습니다.
- 살아 있는 익스프레스 실행이 `OCS_LOCK_EXPRESS`개보다 적다.
- 메모리 압박이 정상이다.
- 코어당 부하 평균이 `OCS_LOCK_EXPRESS_LOAD_PER_CORE`보다 낮다.

기다리는 모든 실행이 폴링할 때마다 다시 묻습니다. 유예 시간 안에 끝난 실행은 대기열에 아무 비용도 치르지 않은 것입니다. 유예 시간을 넘긴 실행은 멈추지 않습니다. 그때부터 쥔 실행으로 세고 익스프레스 슬롯을 유지하며, `status`는 이를 `express (overran)`으로 보여 줍니다. 이 레인은 할 일이 없으면 몇 초 만에 끝나는 명령을 위한 것이고, 어떤 명령이든 처음 실행은 항상 차례를 기다립니다.

레인이 틀렸을 때의 비용은 이렇습니다. 한도를 넘는 실행은 많아야 `OCS_LOCK_EXPRESS`개이고, 각각 자기 실행 시간만큼만 넘습니다. 부하 상한은 익스프레스 실행이 시작하는 시점의 부하를 묶을 뿐이므로, 틀린 실행은 쥔 실행들의 부하에 자기 부하를 더한 상태로 돌며, 시간에 민감한 테스트가 실패해 긴 작업을 다시 돌리게 될 수 있습니다. `OCS_LOCK_EXPRESS=0`이면 레인이 없어집니다.

**중첩과 끄기.** `ocs lock`으로 실행된 명령에는 자기 티켓의 경로인 `OCS_LOCK_HELD`가 붙습니다. 중첩된 `ocs lock`은 그 티켓이 살아 있거나 그 명령의 프로세스가 아직 돌고 있으면 상태가 무엇이든 티켓 없이 명령을 바로 실행하므로, 감싼 스크립트가 자기 단계를 다시 감싸도 자기 자신 뒤에서 기다리지 않습니다. 환경을 걸러 내는 도구를 위해, 호출한 프로세스가 쥔 실행의 프로세스 자손인 경우도 중첩으로 봅니다. 낡은 `OCS_LOCK_HELD`는 무시합니다. `OCS_LOCK=off`는 티켓도 출력도 없이 명령을 실행합니다.

**시그널과 종료 코드.** 명령은 자기 프로세스 그룹에서 실행됩니다. `nohup`처럼 SIGHUP을 무시한 채 시작된 래퍼는 명령에게도 SIGHUP을 무시한 채 두므로, 감싸지 않았다면 견뎠을 끊김에 실행이 끝나지 않습니다. 이 처리는 SIGHUP만 받습니다. 비대화형 셸의 백그라운드 작업처럼 시작할 때 무시되던 SIGINT나 SIGTERM은 다른 시그널과 똑같이 처리하고 전달합니다. 기다리는 동안 SIGINT, SIGTERM, SIGHUP이 오면 티켓을 지웁니다. 쥐고 있는 동안에는 첫 시그널을 그룹에 SIGINT로 전달하는데, 테스트 러너가 그 핸들러에서 정리하기 때문이며, 두 번째 시그널은 SIGKILL입니다. 래퍼는 받은 시그널 번호에 128을 더한 값으로 종료하고, 받지 않았으면 명령 자신의 상태로, 명령이 시그널 n으로 죽었으면 128+n으로 종료합니다. 125는 래퍼의 자식이 명령을 시작하기 전에 끝났다는 뜻이고, 126과 127은 명령을 실행하지 못했거나 찾지 못했다는 뜻이며, 2는 사용법 오류입니다. 슬롯은 명령의 프로세스 그룹이 비어야 풀립니다. 남겨 둔 프로세스가 `OCS_LOCK_GROUP_WAIT`보다 오래 살아 있으면 래퍼가 그 사실과 `kill -INT -<pgid>`를 알리고, 슬롯은 그 프로세스가 끝날 때까지 유지됩니다.

**표준 입력.** 래퍼의 stdin이 터미널이면 명령의 stdin은 `/dev/null`입니다. 백그라운드 프로세스 그룹의 명령이 터미널을 읽으면 멈춰서 슬롯을 쥔 채 있게 되기 때문입니다. 터미널을 물려받는 옵션은 없습니다. 대화형 테스트 세션처럼 터미널을 읽어야 하는 명령은 감싸지 않고 실행합니다. 파이프나 파일은 그대로 물려받습니다.

**대기열을 쓸 수 없을 때.** 대기열은 호의일 뿐 관문이 아닙니다. 디렉터리에 쓸 수 없거나 잠금을 잡을 수 없으면 `ocs lock`은 `queue unavailable (<reason>); running without queuing`을 출력하고 명령을 실행합니다. `~/.cache`에 쓸 수 없는 샌드박스 레인은 이렇게 대기열 없이 실행됩니다. 잠금이 30초 동안 잡혀 있을 때도 모든 호출자가 그렇게 실행됩니다. 잠금을 쥔 프로세스가 몇 밀리초짜리 잠금 구간 안에서 멈추면(그 순간의 Ctrl-Z나 SIGSTOP) 생기는 일이며, 그 프로세스가 재개되거나 종료될 때까지 `release`는 거부되고 `status`는 같은 30초를 기다린 뒤 죽은 티켓을 지우지 않고 읽을 수 있는 것만 보여 줍니다. 열린 구간에서 대기열 없이 실행하기로 한 대기자는 먼저 자기 티켓을 지우므로, 대기열 없이 도는 명령이 끝날 때까지 대기열을 붙잡지 않습니다. 구간은 좁지만 열려 있는 동안에는 머신 전체에서 대기열이 꺼집니다. `ocs`를 거치므로, PATH에 kein 하네스가 둘 있는 세션은 위에서 설명한 디스패처의 거부를 받습니다.

**`ocs lock`은 다른 어떤 잠금보다 바깥에 두십시오.** `ocs lock`이 교착 상태가 없음을 보장하는 것은 자신이 가장 바깥 잠금일 때뿐입니다. 프로젝트에 같은 자원을 위한 자체 래퍼가 있다면 `ocs lock -- <그 래퍼> -- <command>`로 실행하고 그 반대로는 하지 마십시오. 뒤집힌 순서는 교착할 수 있어 지원하지 않습니다. 프로젝트 잠금을 쥔 실행이 이 대기열에서 기다리고, 여기서 쥔 실행들은 모두 그 프로젝트 잠금을 기다리는 경우입니다. `status`에서 쥔 실행들이 오래 경과했고 최근 CPU가 거의 0이며 `possibly stuck`으로 표시되면 이 경우이며, 그중 하나에 `ocs lock release <ticket>`을 해서 풉니다. 기다리는 실행에 `OCS_LOCK=off`를 줘도 대기열을 피할 수 있습니다.

**`status`.** 프로세스가 없고 그 명령의 그룹도 빈 티켓을 먼저 지운 뒤 다음을 출력합니다. 쥔 실행과 익스프레스 실행마다 티켓 이름, 레이블, 리포지토리, pid, 경과 시간, 최근 CPU(코어 단위이며, `OCS_LOCK_STATUS_SAMPLE`초 동안 그 실행의 프로세스 그룹과 거기서 갈라진 모든 자손이 얻은 CPU 시간입니다. 그래서 테스트 러너가 자기 그룹으로 띄운 브라우저나 서버도 부모가 살아 있는 동안 셉니다), 누적 CPU 시간, 프로세스 수를 보여 줍니다. 기다리는 실행을 순서대로, 입장 이유를 쥔 수·한도·부하·코어·메모리 압박과 함께, 그리고 최근 7일에 본 명령마다 마지막 다섯 번의 소요 시간과 유예 시간을 넘겼거나 중단된 횟수를 보여 줍니다. 쥔 실행은 프로세스가 모두 멈춰 있으면 `stopped`, 최근 CPU가 0.05코어 미만이면서 그 명령에 기록된 모든 소요 시간보다 오래 돌았으면(기록이 없으면 10분) `possibly stuck`으로 표시합니다. 표시는 참고일 뿐 입장 판단은 이를 읽지 않습니다. 래퍼가 멈춘 대기자도 해제 명령과 함께 표시합니다. 멈춘 맨 앞 대기자가 뒤의 모두를 막기 때문입니다. `--json`은 같은 내용을 객체 하나로 출력합니다.

**`release <ticket>`.** `status`가 출력하는 이름이나 그 고유한 접두사로 티켓 하나를 지우며, 어떤 시그널도 보내지 않습니다. 프로세스의 pid와 그룹, 그리고 멈추려면 쓸 `kill -INT -<pgid>`를 출력합니다. 해제된 쥔 실행의 명령은 대기열 없이 계속 돌고 슬롯은 곧바로 비며, 해제된 대기자는 `ticket released by hand; running without queuing`을 출력하고 대기열 없이 명령을 실행합니다. 이름이 티켓과 하나도 또는 둘 이상 맞을 때, 자신이 속한 실행의 티켓일 때, 대기열 디렉터리를 쓸 수 없을 때는 아무것도 바꾸지 않고 1로 종료합니다.

**타임아웃과 백그라운드 실행.** 에이전트 도구의 호출 타임아웃은 실행뿐 아니라 대기열에서 기다린 시간도 포함합니다. Bash 도구의 포그라운드 타임아웃은 10분(600000 ms)이 상한이므로, 예상 대기와 실행이 둘 다 그 안에 들어갈 때만 둘을 합친 시간을 덮는 타임아웃을 주고 포그라운드에서 `ocs lock`을 실행하십시오. 그렇지 않으면 `run_in_background`로 실행하고 같은 턴 안에서 완료를 기다리십시오. 완료 알림이나 Monitor의 until 루프를 씁니다. 서브에이전트는 실행이 끝나지 않은 채 턴을 끝내면 안 됩니다. 백그라운드 호출은 곧바로 돌아오므로, 그 뒤에 턴을 끝낸 서브에이전트는 아무것도 돌려주지 못합니다.

도구 타임아웃이 감싼 실행에 무엇을 하는지는 Claude Code 2.1.353의 메인 세션에서 명시적 타임아웃 5000 ms로 관찰했습니다. Bash 도구는 호출을 백그라운드로 옮겼다고 보고했고, 래퍼는 쥐고 있든 아직 기다리든 계속 진행했습니다. 래퍼도 그 명령도 시그널을 받지 않았으며, 쥔 실행 뒤에 줄 선 실행은 쥔 실행의 프로세스가 끝날 때까지 들어가지 못했습니다. 서브에이전트의 호출이 기본값 120초를 넘겨 백그라운드로 옮겨지는 경로는 실행하지 않았습니다. 그런 서브에이전트가 결과 없이 턴을 끝낸다는 기록된 발견만 그 경우를 다룹니다.

플러그인의 백그라운드 셸 감시는 15분이 넘은 셸을 알려 주므로, 오래 줄 선 실행에는 그 알림이 뜹니다.

### ocs report-back

```sh
ocs report-back <input document> --status <word> --body-file <file> [--slug <slug>]
```

토스된 런의 보고를 그 런을 토스한 세션에 보냅니다. 세션은 `/kein-legacy:toss`가 입력 문서의 첫 `## ` 제목 위에 써 두는 `report-to: <handle>` 줄이 가리키며, 명령은 이 줄을 `ocs state ralplan header-line --get`으로 읽습니다. `orca orchestration send --to <handle> --type status`로 보내고, 제목은 `<slug>: <status>`, 본문은 파일의 내용입니다. slug를 생략하면 문서의 파일 이름에서 `.md`를 뺀 값을 씁니다.

`report-to:` 줄이 없는 문서는 오류가 아닙니다. 기다리는 세션이 없으므로 명령은 안내 한 줄을 출력하고 아무것도 보내지 않은 채 0으로 종료합니다. 그래서 ralplan, execute, fsd가 줄이 있는지 따로 확인하지 않고 모든 런의 끝에서 이 명령을 부를 수 있습니다. 읽을 수 없는 문서나 빠진 `--status`·`--body-file`은 2로, `orca`가 없으면 1로 종료합니다.

### ocs state

```sh
ocs state <workflow> <args...>
```

워크플로의 지속적인 런 상태를 소유하는 그 워크플로의 상태 머신을 실행합니다. `plugins/kein-legacy/skills/<workflow>/scripts/state.py`로 디스패치하며, 없으면 `no state machine for workflow '<workflow>'`를 출력하고 1로 종료합니다. 상태 머신이 있는 워크플로는 `execute`, `ralplan`, `fsd`, `paralplan`입니다. 각각의 전이 명령은 `ocs state <workflow> --help`로 확인하며, 로드될 때 이 도움말을 포함하는 스킬은 없습니다. 상태 파일은 상태 디렉터리의 `runs/<workflow>/` 아래에 있습니다.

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

워크플로 산출물의 형식을 검사합니다. `plugins/kein-legacy/skills/<workflow>/scripts/validate_artifacts.py`로 디스패치하며, 없으면 1로 종료합니다. 현재는 `interview`에만 있습니다.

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
