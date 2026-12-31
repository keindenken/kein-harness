# 아키텍처

[English](../en/architecture.md) | **한국어**

이 페이지는 리포지토리가 어떻게 구성되어 있고 왜 그런지 설명합니다. 하네스를 바꾸는 사람, 또는 하네스가 왜 그렇게 동작하는지 알고 싶은 사람을 위한 것입니다. 설치는 [시작하기](getting-started.md)를, 하네스가 제공하는 명령, 파일, 훅은 [레퍼런스](reference/cli.md)를 참고하십시오.

## 리포지토리 구조

```
.agents/kein/          run state and work products, resolved by `ocs state-dir`
.agents/docs/          reference documentation the agents keep reading
agents/                the role library, SOURCE. One file per role: a vendor-neutral
                       frontmatter (`description`, `tier`, `sandbox_mode`), then the body
dev/                   tools that build and check the harness (`kein-dev`); never shipped
docs/                  documentation people read about 2.0 and kein-findings; this page and
                       the other 1.x pages are in plugins/kein-legacy/docs/
README.md
.claude-plugin/
  marketplace.json     the marketplace, at the root because that is the only place
                       `plugin marketplace add` looks. Its entries point at folders
                       under `./plugins/`, and an install copies one directory.
plugins/kein-findings/ the second plugin, kein-findings: one skill and one command
                       (`findings`), enabled at user scope. See "Findings" below.
plugins/kein-legacy/   everything Claude Code loads. The symlink points HERE,
                       not at the repository root.
  .mcp.json            two hosted MCP servers the harness expects, context7 and
                       exa, both keyless at their public tier
  .claude-plugin/
    plugin.json        manifest. `name` is the only required field; component
                       paths are omitted on purpose so the default directories
                       below are auto-discovered and the manifest never drifts
                       as components are added
  agents/              subagent markdown files, rendered      -> kein-legacy:<name>
  skills/              <name>/SKILL.md                        -> /kein-legacy:<name>
                       standing-prompt/ is the rule for editing agent instructions
  workflows/           workflow scripts; the directory exists and is empty today
  hooks/hooks.json     the hook registrations, and the scripts they run
  prompts/             lead.md and worker.md, the cores of the standing prompts
  hud/                 the statusline renderer, the block that puts it in front
                       of Orca's, and the repair the hook runs
  bin/                 ON the Bash tool's PATH while enabled. `ocs` only.
  libexec/             ocs subcommands, OFF PATH. `ocs-<name>` -> `ocs <name>`
    lib/               sourceable shell and Python shared by more than one subcommand
  agents.json          the role library's manifest, rendered alongside
```

훅 등록은 [설정 레퍼런스](reference/configuration.md#훅)에, 스킬은 [스킬 레퍼런스](reference/skills.md)에 나열되어 있습니다.

### `plugins/kein-legacy/`이 소스 루트인 이유

`plugins/kein-legacy/`이 소스 루트이고 그 위의 모든 것은 배포되지 않습니다. 이렇게 나눈 이유는 플러그인 폴더가 통째로 로드되기 때문입니다. 리포지토리 루트를 플러그인으로 쓰면 `README.md`와 `.agents/` 상태 트리 전체가 Claude Code가 로드하는 대상에 들어갔습니다.

산출물은 `plugins/kein-legacy/` 안이 아니라 여전히 리포지토리 루트에 쌓입니다. `ocs state-dir`은 세션의 프로젝트 디렉터리나 `git rev-parse --show-toplevel`로 해석하므로 플러그인이 어디에 있든 영향을 받지 않기 때문입니다.

### 역할 라이브러리와 렌더

`agents/`의 역할 라이브러리가 소스이며 역할마다 파일 하나입니다. `plugins/kein-legacy/agents/`는 `kein-dev render-agents`가 이것을 Claude의 frontmatter로 만든 결과로, `tier`는 `model:`과 `effort:`가 되고(티어 소스 `plugins/kein-legacy/libexec/lib/tiers.sh`에 그 역할의 항목이 있으면 티어의 `effort`보다 우선합니다) `read-only`인 `sandbox_mode`는 `disallowedTools:`가 됩니다. 렌더 결과가 아니라 라이브러리를 편집하십시오.

다른 벤더를 위한 두 번째 렌더 사본은 없습니다. `ocs ask`와 `ocs team`은 디스패치할 때 frontmatter를 떼어내고 본문을 넘깁니다. 그 블록은 역할 자체가 아니라 Claude용으로 역할을 변환한 것이고, 둘이 함께 있던 동안 두 본문은 바이트 단위로 같았기 때문입니다. frontmatter가 변환된 원래의 사실은 frontmatter에서 복원할 수 없으므로, 렌더는 그것을 `plugins/kein-legacy/agents.json`에도 씁니다. `ocs`는 쓰기 가능 역할을 단발 호출로 보내는 것을 거부하기 위해 여기서 `sandbox_mode`를, 모델을 고르기 위해 `tier`를 읽습니다.

따라서 드리프트는 질문 하나입니다. `plugins/kein-legacy/agents/`가 렌더러가 만드는 것과 여전히 같은가? `kein-dev check-agents`는 임시 디렉터리에 다시 렌더해 diff를 떠서 답합니다. 어디에도 해시는 기록하지 않습니다. 예전에는 기록했고, `ocs ask`와 `ocs team`은 추론에 비용을 쓰기 전에 그것을 확인했습니다. 라이브러리가 리포지토리 밖의 Codex 홈에 있었고, 그 홈이 없는 머신은 다시 렌더할 방법이 없었기 때문입니다. 해시는 소스에 닿을 수 없을 때 "움직였는가"에 답합니다. 이제 소스는 리포지토리 안에 있고, 다시 렌더하면 무엇이 어디로 움직였는지 알려 줍니다.

### 상시 프롬프트 규칙이 훅이 호출을 요구하는 스킬인 이유

플러그인은 규칙을 배포할 수 없습니다. 규칙은 플러그인 컴포넌트가 아니기 때문입니다. 에이전트 지침 파일을 편집하는 규칙은 예전에 `prompts/standing-prompt.md` 파일이었고 `/kein-legacy:onboard`가 config home에 만든 링크로 에이전트에게 닿았는데, 이 방식은 에이전트가 `AGENTS.md`, `CLAUDE.md`, `SKILL.md`를 읽기만 해도 규칙 전체를 로드했고, 한 번만 로드되므로 긴 세션에서는 그 규칙이 적용될 편집에서 멀리 떨어져 있었습니다. 이제 규칙은 `kein-legacy:standing-prompt` 스킬이고, `PreToolUse` 훅이 그런 파일의 첫 편집을 에이전트가 그 스킬을 호출할 때까지 거부하므로, 규칙은 편집 시점에 리드와 각 서브에이전트에게 따로 도착합니다. 거부 문구는 경로 없이 스킬 이름만 적는데, 파일 경로는 설치 방식과 버전에 따라 다르기 때문입니다. 훅이 붙잡는 파일의 목록은 `hooks/standing-prompt-paths.txt`입니다.

### Findings: 사용자 스코프의 두 번째 플러그인

`kein-findings`는 같은 마켓플레이스의 `plugins/kein-findings/`에서 배포됩니다. 스킬 하나 `kein-findings:findings`와 Bash PATH의 명령 하나 `findings`(`where`, `list`, `check`)를 담습니다. 이 스킬은 에이전트가 에이전트 런타임의 동작에 대한 믿음에 기대려 할 때 작동하며, 기록된 측정을 주장 하나당 한 줄로 나열하고 질문과 관련된 것만 읽습니다.

별도 플러그인인 이유는 활성화 범위가 다르기 때문입니다. `kein-legacy`는 프로젝트별로 켜고 oh-my-claudecode와 함께 켜지 않지만, Claude Code나 Codex가 어떻게 동작하는지에 대한 측정은 어느 프로젝트에서든 필요합니다. 그래서 어디서나 켜져 있습니다.

finding 자체는 플러그인에 들어 있지 않습니다. 플러그인은 모두에게 배포되는데 finding은 한 사람의 것이기 때문입니다. findings 루트가 없는 머신에서는 `findings where`가 3으로 종료하고 `findings list`는 비어 있으며, 스킬은 이것으로 아무 말도 하지 않아야 함을 압니다. 저장소는 고정 frontmatter를 가진 평평한 디렉터리이고 `findings check`가 그 밖의 것을 거부하며, 이것이 저장소에 색인이나 분류 체계가 자라지 않게 합니다. 저장소를 git에 두면 스킬이 기록한 것을 커밋할 수 있습니다. 형식은 [CLI 레퍼런스](reference/cli.md#findings)에 있고, 스킬의 description이 얼마나 잘 작동하는지는 `.agents/docs/skills/findings/`에서 측정합니다.

## 플러그인이 로드되는 방식

로드 모드는 세 가지입니다. 개발 중에 중요한 한 축에서 갈립니다. Claude Code가 플러그인을 제자리에서 읽는가, 캐시로 복사하는가입니다.

| 모드 | 로드 | 수정이 바로 반영되는가 | 범위 |
| :--- | :--- | :--- | :--- |
| **skills-dir** | `~/.claude/skills/kein-legacy`의 심볼릭 링크 | 예, 제자리에서 | 전역으로 발견되고 프로젝트별로 활성화 |
| `--plugin-dir <path>` | CLI 플래그 | 예, 제자리에서 | 한 세션 |
| 마켓플레이스 설치 | `plugin marketplace add` + `install` | 아니요, 캐시로 복사됨 | 모든 세션 |

### skills-dir

심볼릭 링크는 `plugins/kein-legacy/` 디렉터리를 가리킵니다.

```sh
ln -s <repo>/plugins/kein-legacy ~/.claude/skills/kein-legacy
```

스킬 디렉터리 아래에서 `.claude-plugin/plugin.json`을 가진 폴더는 다음 세션에 `<name>@skills-dir`로 로드되며, 마켓플레이스도 설치 단계도 필요 없고, 플러그인 캐시로 복사되지 않고 제자리에서 발견됩니다. 심볼릭 링크는 이 규칙을 만족시키면서 리포지토리를 있던 자리에 둡니다. `claude plugin list`는 이것을 `kein-legacy@skills-dir`, `Status: loaded`로 보여 줍니다. 제거하려면 심볼릭 링크를 지우십시오. 다른 어디에도 등록되는 것이 없습니다.

`--plugin-dir`은 심볼릭 링크된 사본을 건드리지 않고 변형 하나를 한 세션에 로드할 때 유용합니다.

### 마켓플레이스

다른 머신에서는 GitHub 주소로 동작하는 방법이 마켓플레이스 경로입니다.

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

첫 명령은 리포지토리 전체를 `~/.claude/plugins/marketplaces/kein` 아래에 클론합니다. 두 번째 명령은 `plugins/kein-legacy/`만 캐시로 복사하며, 이것이 그 세션에서 `CLAUDE_PLUGIN_ROOT`가 가리키는 트리입니다. 새 커밋은 `claude plugin marketplace update kein` 다음에 `claude plugin update kein-legacy@kein`을 거쳐 그 머신에 닿으며, 버전이 움직인 뒤에만 그렇습니다(다음 절 참고). main이 반영되는 대로 따라가야 하는 머신은 대신 심볼릭 링크를 쓰십시오.

### 버전 함정

마켓플레이스 설치는 캐시로 복사되며 버전 문자열로 게이트됩니다. `plugin.json`에 `version`이 설정되어 있으면 새 커밋만으로는 설치한 사용자에게 닿지 않습니다. 버전을 올릴 때까지 캐시된 사본이 유지됩니다. 이 필드는 제자리에서 로드하는 skills-dir에는 영향이 없습니다. 하네스를 활발히 개발하면서 마켓플레이스로 배포한다면, 매번 버전을 올리거나 필드를 빼서 git 커밋 SHA가 쓰이게 하십시오. 이 리포지토리는 필드를 유지하고 `bump-version` 스킬로 올립니다. [기여하기](contributing.md#릴리스)를 참고하십시오.

### 탐색과 활성화

탐색과 활성화는 별개의 레이어이며, 두 번째만 프로젝트별입니다.

탐색은 전역이고 프로젝트 수준의 대응물이 없습니다. 사용자 스킬 디렉터리 아래의 폴더가 등록됩니다. 같은 폴더를 프로젝트의 `.claude/skills/` 아래에 두면 플러그인으로 발견되지 않습니다. 이는 측정한 것입니다. `<project>/.claude/skills/probe/.claude-plugin/plugin.json`에 심어 둔 프로브 플러그인은 `claude plugin list`에 나타나지 않았습니다.

프로젝트마다 달라지는 곳은 `enabledPlugins`를 통한 활성화입니다. 권장 설정은 뒤집은 기본값입니다. `~/.claude/settings.json`에 `"kein-legacy@skills-dir": false`를 두어 하네스를 어디서나 끄고, 원하는 프로젝트가 각자 옵트인하게 합니다. 이것은 모든 머신에 있는 것이 아니라 설정상의 선택입니다. 예를 들어 `--scope user` 마켓플레이스 설치는 거기에 `"kein-legacy@kein": true`를 씁니다. 이 리포지토리는 체크아웃마다 커밋하지 않는 `.claude/settings.local.json`으로 옵트인합니다. 클론하는 모든 사람에게 하네스를 켜려는 프로젝트는 같은 항목을 커밋되는 `.claude/settings.json`에 둡니다.

```json
{ "enabledPlugins": { "kein-legacy@skills-dir": true } }
```

옵트인은 한 줄이므로, 다른 프로젝트도 같은 방식으로 하네스를 쓸 수 있습니다.

옵트아웃보다 옵트인을 택한 이유는, 전역으로 살아 있는 하네스가 요청하지 않은 프로젝트에까지 닿기 때문입니다. 플러그인이 로드되어 있다는 이유만으로 관련 없는 프로젝트 안에서 `kein-legacy:` 서브에이전트가 디스패치된 적이 있습니다. 기본이 꺼짐이면 스킬이 없는 대조군 arm도 가능해지는데, 항상 로드되는 플러그인은 이를 조용히 오염시킵니다.

매니페스트를 검증하려면 다음을 실행합니다.

```sh
claude plugin validate plugin
claude plugin validate plugins/kein-findings
```

## 브리지 CLI

`plugins/kein-legacy/bin/ocs`는 PATH의 단일 진입점입니다. 서브커맨드는 `plugins/kein-legacy/libexec/ocs-<name>`의 실행 파일이며, 각각의 첫 `#:` 주석 줄이 `ocs help`의 요약이 됩니다. 서브커맨드를 `bin/` 밖에 두는 것은 모든 서브커맨드가 그 자체로 셸 명령이 되는 것을 막기 위해서입니다. `bin/`의 모든 파일은 플러그인이 켜진 곳 어디서나 Bash PATH에 오르기 때문입니다.

하네스를 빌드하고 게이트하는 명령은 대신 `dev/libexec/<name>`에서 `dev/kein-dev`로 실행합니다. 명령을 쓰는 주체에 따라 나눈 것입니다. `ocs help`는 에이전트가 작업 중에 읽는 화면이고 `render-agents`는 생성된 산출물을 덮어쓰므로, 작업을 하는 에이전트가 그것들을 볼 이유가 없습니다.

`dev/` 트리 전체가 `plugins/kein-legacy/` 밖에 있는 것은 플러그인 폴더가 통째로 설치되고, `plugins/kein-legacy/bin/` 아래의 것은 플러그인이 켜진 곳 어디서나 셸 명령이 되기 때문입니다. 그러면 유지보수 명령이 다른 경로로 모든 에이전트 앞에 다시 나타납니다. `ocs` 아래의 어떤 것도 `dev/`에 손대지 않으며, 역할 라이브러리도 필요로 하지 않습니다. 디스패치는 함께 배포된 렌더를 읽습니다.

### 세 루트

`kein-dev`는 루트 세 개를 내보냅니다.

- `KEIN_ROOT`는 이 명령들이 읽고 쓰는 플러그인입니다.
- `KEIN_REPO_ROOT`는 배포되지 않는 것, 이 명령들이 렌더하는 원본인 역할 라이브러리를 포함한 것을 담습니다.
- `KEIN_DEV_ROOT`는 `dev/` 자체이며, 서브커맨드가 플러그인과 함께 복사되었다고 가정하지 않고 형제에 닿는 방법입니다. `eval`은 임의의 오래된 커밋으로 변형 arm을 만드는데, 그 커밋의 `plugins/kein-legacy/`에는 개발 도구가 전혀 없습니다.

`kein-dev`에는 `CLAUDE_PLUGIN_ROOT` 폴백이 없습니다. 설치된 플러그인에서가 아니라 클론에서 실행되기 때문입니다.

### 상태가 가는 곳

`ocs state-dir [<sub>]`는 `<repo>/.agents/kein/<sub>`로 해석하며, 범위에 리포지토리가 없으면 config home으로 폴백합니다. 해석 순서는 [CLI 레퍼런스](reference/cli.md#ocs-state-dir)에, 구성은 [설정 레퍼런스](reference/configuration.md#상태-디렉터리)에 있습니다.

상태는 벤더의 config home이 아니라 리포지토리에 있습니다. Claude에서 시작한 런은 Codex에서 이어갈 수 있어야 하기 때문입니다. `~/.claude` 아래에 놓인 원장은 하네스의 절반에게 보이지 않습니다. 별도의 `.kein/`이 아니라 `.agents/` 아래에 있는 것은, 그곳이 이미 프로젝트와 홈 양쪽 수준에서 벤더 중립 네임스페이스이기 때문입니다. `.agents/docs/` 아래에 두지 않는 것은 그 트리가 레퍼런스 문서를 위한 것이고 작업 세션의 출력을 위한 것이 아니기 때문입니다.

하네스는 쓰기를 작은 집합으로 유지합니다. 스킬을 로드하면 상태 디렉터리가 해석되어 `ocs state-dir`을 통해 `runs/<x>`가 만들어지고, `ocs team`은 자신의 런 디렉터리와 보고서를 만들고, `ocs home-run`은 창의 홈 런을 리포지토리 밖에 기록합니다. `runs/`는 임시이므로 프로젝트의 `.gitignore`에 추가할 만합니다. `requirements/`, `plans/`, `handoff/` 같은 산출물은 기록이므로 남겨 둘 만합니다. `retros/`에는 완료된 `/kein-legacy:fsd` 런마다 남는 회고가 있습니다.

## 다른 벤더에 묻기

`ocs ask`와 `ocs team`은 다른 벤더의 CLI로 가는 하나의 브리지의 두 절반입니다. 플래그는 [CLI 레퍼런스](reference/cli.md#ocs-ask)에 있으며, 이 절은 그 형태의 이유를 설명합니다.

### ask: 조언 전용, 읽기 전용

`ask`는 정확히 역할 프롬프트, 빈 줄, 작업을 조립하며, 사용자 전체 및 프로젝트 워커 레이어가 있으면 그 사이에 넣습니다. 리포지토리 지침은 주입하지 않습니다. 리포지토리의 관례가 주어진 질문과 관련 있는지는 `ask`가 알 수 없고 호출자가 알 수 있으므로, 호출자가 브리프에 넣습니다.

읽기 전용 역할만 쓸 수 있습니다. 쓰기 가능 역할을 단발 호출로 보내면 원격 벤더가 아무 워크플로 없이 워크트리를 편집할 수 있기 때문입니다.

Antigravity 제공자는 `agy -p`를 실행하는데, 이것은 자체 읽기 전용 모드가 없고 기본적으로 print 모드에서 파일 편집과 셸 쓰기를 승인합니다. `plugins/kein-legacy/libexec/ocs-ask`에 기록된 측정에서, plan 모드는 답이 아니라 구현 계획을 돌려주었고, 파일 도구에 건 거부 규칙은 `touch`를 막지 못했습니다. 파일 규칙은 셸에 닿지 않기 때문입니다. 그래서 `ocs ask`는 agy 자신의 상태와 임시를 제외한 모든 쓰기를 거부하는 macOS seatbelt 프로파일 아래에서, agy 자체의 터미널 샌드박스는 끄고(중첩된 seatbelt는 모든 명령을 실패시킵니다) 파일 도구의 쓰기는 규칙으로 거부해 실행합니다. 이것이 Antigravity에 `sandbox-exec`가 필요하고, macOS에서만 실행되며, 프로파일의 쓰기 가능 루트 안에 있는 작업 공간을 거부하는 이유입니다. `ocs team`은 Antigravity를 받지 않습니다.

### team: 감독받는 쓰기 가능 팀원

`team`은 `ask`가 거부하는 쓰기 가능 역할을 정확히 다룹니다. 하네스 자체의 시작 인자를 실은 벤더 터미널을 구성하고, 감독받는 워커로 Orca에 넘기고, Orca의 완료 신호가 올 때까지 블로킹합니다. 런, 작업, 디스패치, 완료, 복구는 Orca가 소유하며 그중 어느 것도 다시 구현하지 않습니다.

이 명령이 소유하는 것은 실행 환경입니다. Orca 자체의 에이전트 실행은 벤더당 전역 명령 하나만 받으므로 레인마다 바꿀 수 없기 때문입니다. 모델은 역할의 티어에서 오고, 벤더 홈은 고정된 바닐라 홈이며, 샌드박스는 워크트리에 쓰면서 Orca에 닿아 보고할 수 있는 가장 좁은 설정입니다. 워커, Orca 런, 워크트리가 만들어지기 전에, 워크트리가 그 홈에 신뢰 기록이 없으면 거부합니다. 신뢰되지 않은 디렉터리는 에이전트를 프롬프트에서 멈추게 하고 브리프가 그 프롬프트에 입력되어 버리기 때문입니다. `--worktree new`에서는 레인이 갈라져 나올 메인 워크트리를 점검하므로, 거부해도 워크트리가 남지 않습니다.

워커는 보고서를 파일에 쓰고 명령은 그 경로를 출력합니다. 그 파일이 산출물입니다. 이 시작 경로에는 트랜스크립트 훅이 없으므로, 워커가 일부러 쓴 보고서가 도구가 긁어 모았을 보고서를 대신합니다.

한 번 호출이 워커 하나이며 블로킹합니다. 레인 여러 개는 호출 여러 개를 백그라운드로 보내서 얻으며, 기록된 런 디렉터리 덕분에 아무도 기다리지 않을 때도 잃는 것이 없습니다.

`--worktree`는 워커가 쓰는 곳을 정하며 기본값은 현재 디렉터리입니다. 워크트리 하나를 공유하는 백그라운드 레인은 그 안의 모든 파일을 공유하므로, 일부러 충돌시키려는 것이 아니라면 각 레인에 `--worktree new`가 필요합니다. 이것은 `orca worktree create`로 Orca 관리 워크트리를 만들며, 이때 프로젝트의 setup 훅이 실행되므로 워커는 의존성이 없는 트리에 떨어지지 않고 게이트를 실행할 수 있습니다. 절대 경로는 대신 기존 워크트리를 재사용합니다. 런 디렉터리는 워커를 따라갑니다. `workspace-write`는 그것이 담고 있는 트리로 범위가 정해지며, 그 트리 밖의 보고서 경로는 워커가 쓸 수 없기 때문입니다.

### 고정된 벤더 홈

제공자는 `CODEX_HOME`을 운영자의 일반 Codex 홈으로 고정해 실행하며 상속하지 않습니다. 단발 조언 호출이 다른 Codex 홈의 리드 튜닝을 가져오지 않게 하기 위해서입니다. `KEIN_CODEX_HOME`이 이를 덮어씁니다. 그 홈은 자격 증명을 위해 고정되는데 그 밖에도 많은 것을 담고 있으므로, 두 브리지 모두 `codex_vanilla_args`(`plugins/kein-legacy/libexec/lib/vendor-home.sh`)로 시작합니다. 플러그인, 앱, 홈이 선언한 모든 MCP 서버, 메모리, 알리미가 꺼지며, 각각에 대한 측정은 그곳의 주석에 기록되어 있습니다. 그래도 두 가지는 워커에 닿습니다. Orca가 워커의 유휴 상태를 보는 데 필요한 홈의 `hooks.json`, 그리고 어떤 설정 키도 리포지토리의 것과 분리하지 못하는 홈의 `AGENTS.md`입니다. `KEIN_CODEX_VANILLA=off`는 홈 그대로 시작합니다. `dev/kein-dev check-codex-vanilla`는 플러그인, 앱, MCP 부분을 로컬 Codex에 대해 다시 검사합니다.

### 레인 기록

`ocs ask`의 `--trace`는 조립된 프롬프트, 호출, 응답을 상태 디렉터리의 `runs/ask/` 아래에 씁니다. `ask`에서는 이것이 유일한 영속화입니다. 이것 없이는 어디에도 쓰지 않기 때문입니다. 그래서 `ralplan`과 `execute` 스킬은 모든 크로스 벤더 레인에 이것을 요구합니다. 트레이스가 있어야 그 레인의 판정을 나중에 복구할 수 있습니다. 디버그 플래그가 아니라, 판정이 세션보다 오래 남아야 하는 곳마다 필수인 것으로 취급하십시오.

`ocs team`에는 그런 플래그가 없습니다. 누가 요청했는지와 상관없이 런 디렉터리를 만들고 역할 프롬프트를 복사하므로, 사양, 시작 환경, Orca 핸들까지 기록하는 한계 비용은 작은 파일 몇 개입니다. 거기에 담긴 것은 레인이 실제로 어떤 홈, 모델, 샌드박스를 받았는지에 대한 유일한 기록이며, 플래그를 기억하는 데 의존하는 기록은 바로 그 논거가 지적하는 실패입니다. 그 논거는 `execute` 스킬의 레인 레퍼런스에 있으며, 거기서는 리드가 벤더 Executor의 벤더, 모델, 홈을 기록해야 한다는 요구를 뺐습니다. `ocs team`이 이미 그것들을 메커니즘으로 기록하므로, 잊을 수 있는 리드를 통하지 않기 때문입니다. 자료는 레인이 성공한 뒤가 아니라 각 조각이 알려지는 대로 쓰이므로, 일찍 죽은 레인도 그때까지 얻은 것을 남깁니다.

브리지의 원래 요구사항은 [ask 브리지 요구사항](../../../../.agents/kein/requirements/260803-kein-ask-bridge.md)에 있습니다.

## Claude 서브에이전트

`kein-dev render-agents`는 각 역할을 정식 이름의 서브에이전트로 바꾸므로, 나머지와 함께 `kein-legacy:critic`과 `kein-legacy:executor`가 존재합니다. 역할 frontmatter의 `sandbox_mode`가 도구 제한이 됩니다. `read-only`는 `disallowedTools: Write, Edit, NotebookEdit`이 되고, `workspace-write`는 제한이 없습니다. 전체 표는 [에이전트 레퍼런스](reference/agents.md#claude에서의-읽기-전용-변환)에 있습니다.

제한은 `tools:` 허용 목록이 아니라 거부 목록입니다. 제약이 "변경해서는 안 된다"이고, 허용 목록은 읽기 전용 도구가 추가될 때마다 다시 나열해야 하는데, 그것이 조용히 낡아 가는 종류의 규칙이기 때문입니다.

**이 변환은 정확하지 않습니다.** Codex는 샌드박스에서 읽기 전용을 강제합니다. Claude에는 서브에이전트에 대한 같은 장치가 없으므로 변경을 일으키는 도구만 제거됩니다. 이 역할들은 진단, 테스트, 이력 조사를 실행해야 하므로 Bash는 남으며, 그것을 빼면 역할을 제한하는 것이 아니라 망가뜨리게 됩니다. 그래서 셸 수준의 읽기 전용은 Claude에서 도구가 아니라 프롬프트가 강제합니다.

### 모델 라우팅

역할의 frontmatter는 벤더 중립 `tier`를 담고, 각 렌더러가 이것을 자신의 라인업에 매핑합니다. 매핑 표는 [에이전트 레퍼런스](reference/agents.md#모델-티어)에 있고, 매핑 자체는 `render-agents`, `ocs ask`, `ocs team`이 모두 읽는 파일 하나 `plugins/kein-legacy/libexec/lib/tiers.sh`입니다. 티어는 새로 판단한 것이 아니라 oh-my-claudecode 4.15.7의 역할별 모델 선택을 따릅니다.

라우팅은 런타임 모델, 노력, 샌드박스가 프롬프트와 별도로 설정되는 설정에 있습니다. 모델은 프롬프트 산문 안에 이름으로 나오지 않으므로 역할 프롬프트는 모델을 명시하지 않습니다.

Codex 쪽에는 Claude 쪽에 없는 주름이 있습니다. Codex의 모델은 `deep`, `standard`, `fast`에 대해 각각 `low`, `low`, `medium` 추론 노력을 기본으로 하므로, 노력을 명시적으로 설정하지 않으면 `deep`과 `standard`가 `fast`보다 낮은 상태로 도착합니다. 그래서 `ocs ask`와 `ocs team`은 모든 티어에 노력을 명시합니다. `deep`은 `medium`, `standard`는 `high`, `fast`는 `medium`이고, `--effort` 없이 `--model`만 주면 `medium`인데, 티어의 노력은 그 티어의 모델을 위해 고른 값이기 때문입니다. `deep`이 `medium`인 것은 그 모델의 출시 글이 어려운 작업에서 더 적은 출력 토큰으로 더 나은 결과를 보고하기 때문입니다. `standard`가 `high`인 것은 그 모델의 이전 세대가 DeepSWE에서 `medium`에서 점수의 큰 부분을 잃었기 때문입니다. `fast`가 `medium`인 것은 그 티어가 가벼운 작업을 위한 것이기 때문입니다. Claude 쪽은 대신 렌더에서 노력을 정합니다. 리드와 다른 모델의 서브에이전트는 리드의 수준이 아니라 그 모델의 기본값으로 실행되므로, 모든 역할이 노력을 하나씩 가집니다. 기본값은 5.5 세대 출시 표의 곡선을 따랐습니다. Opus는 FrontierCode에서 `medium`이 최고점이고, Sonnet은 `medium`에서 `high`로 가는 구간이 FrontierCode와 CursorBench에서 가장 크게 오르고 다른 벤치에서도 크게 오릅니다. 검토하거나 빈틈을 찾는 역할은 티어와 무관하게 같은 파일의 `CLAUDE_ROLE_EFFORT`로 `high`에서 실행됩니다.

### oh-my-claudecode와 이름 공유

이 이름들은 oh-my-claudecode의 에이전트 이름이기도 합니다. 네임스페이스는 `kein-legacy:executor`와 `oh-my-claudecode:executor`를 구분하지만 위임을 이끄는 프롬프트 문장에는 네임스페이스가 붙지 않습니다. "코드는 `executor`로 보내라"고 적은 리포지토리 지침은 두 플러그인이 모두 켜져 있는 동안 모호합니다. 프로젝트별로 그 프로젝트의 `.claude/settings.json`에 있는 `enabledPlugins`로 둘을 분리해 두고, 네임스페이스에 의존하지 마십시오.
