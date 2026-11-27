# kein-harness

Claude Code 플러그인 하네스입니다. 아이디어에서 감사를 마친 변경까지 작업을 끌고 가는 스킬, 역할별 서브에이전트, 다른 벤더 CLI와의 브리지로 이루어집니다.

[English](README.md) | **한국어**

## 무엇인가

`kein`은 Claude Code 플러그인입니다. Claude Code 세션에 슬래시 명령으로 실행되는 스킬 14개(`/kein:interview`, `/kein:plan`, `/kein:ralplan`, `/kein:execute`, `/kein:fsd` 등), 역할 서브에이전트 16개(`kein:executor`, `kein:critic`, `kein:architect` 등), 훅 여러 개, 명령줄 도구 `ocs` 하나를 더해 줍니다.

스킬은 리드와 워커를 기준으로 짜여 있습니다. 리드는 사용자의 메인 세션입니다. 사용자와 대화하고, git을 소유하고, 누가 무엇을 검증할지 정합니다. 워커는 리드가 보내는 모든 에이전트로, Claude 서브에이전트일 수도 있고 다른 벤더 CLI의 세션일 수도 있습니다. 하네스는 리드와 워커에게 서로 다른 상시 프롬프트를 주므로, 한쪽을 위한 규칙이 다른 쪽에 닿지 않습니다.

`ocs`는 다른 벤더로 가는 브리지입니다. `ocs ask`는 Codex나 Antigravity에 읽기 전용 역할로 질문을 던지고, `ocs team`은 Orca를 통해 감독되는 쓰기 가능 Codex 워커를 실행합니다. 별도의 두 번째 플러그인 `kein-findings`는 에이전트 런타임의 동작을 측정한 기록을 보관해, 세션이 어떤 믿음에 기대기 전에 먼저 찾아볼 수 있게 합니다.

## 기능

- 인터뷰, 계획, 실행: `/kein:interview`는 막연한 아이디어를 승인된 요구사항으로 바꾸고, `/kein:plan`과 `/kein:ralplan`은 구현 계획을 쓰며(RALPLAN은 독립된 아키텍트와 크리틱 게이트를 더합니다), `/kein:execute`는 계획을 구현, 리뷰, 수정, 최종 감사까지 끌고 갑니다.
- 무인 end-to-end 실행: `/kein:fsd`는 사용자가 인터뷰를 승인한 뒤 세 단계를 이어서 실행하며 최종 요약 전까지 아무것도 묻지 않고, `/kein:fsd-handoff`는 그 실행을 새 Orca 워크트리에서 시작합니다.
- 역할 서브에이전트 16개: 읽기 전용 역할 9개(분석, 리뷰, 추적, 검색)와 쓰기 가능 역할 7개(구현, 계획, 테스트, 문서, 디자인)이며, 각각 `deep`, `standard`, `fast` 모델 티어 중 하나에 속합니다.
- 레이어로 쌓는 리드와 워커 프롬프트: 플러그인 코어, 사용자 전역 레이어, 프로젝트 레이어 순입니다.
- 크로스 벤더 워커: `ocs ask`와 `ocs team`은 같은 역할 정의로 Codex(`ask`는 Antigravity도)에 일을 넘깁니다.
- 가드 훅: 서브에이전트는 git 상태를 바꾸거나 자기 워커를 시작할 수 없고, 오래 떠 있는 백그라운드 셸은 사용자에게 보고됩니다.
- 저장소 안의 프로젝트 상태: 요구사항, 계획, 핸드오프, 보고서가 `.agents/kein/` 아래에 쓰이므로, 같은 저장소에서 일하는 다른 벤더가 이어받을 수 있습니다.
- Orca 안에서 쓰는 선택 기능인 상태 표시줄 HUD이며, `/kein:onboard`로 설정합니다.
- 리서치, 프롬프트 위생, 핸드오프 스킬: `/kein:research`, `/kein:deliberate`, `/kein:instructions`, `/kein:role-prompts`, `/kein:handoff`.

## 요구 사항

- Claude Code.
- PATH에 `python3` 3.9 이상. 훅과 `ocs`의 대부분이 이것으로 실행되며, 시작하지 못하는 훅은 아무 알림 없이 실패합니다. `/kein:onboard`가 확인합니다.
- Orca(선택). `/kein:fsd-handoff`와 상태 표시줄 HUD에는 Orca가 설치되어 있어야 합니다. `ocs team`과, 워커가 리드에게 메일을 보낼 수 있게 하는 pane 바인딩에는 Orca의 오케스트레이션도 켜져 있어야 합니다(Settings > Experimental).
- Codex CLI(선택). `ocs ask codex`와 `ocs team codex`에 필요합니다.
- Antigravity CLI(`agy`, 선택). `ocs ask antigravity`에 필요하며, macOS에서만 실행됩니다.

## 빠른 시작

이 저장소가 게시하는 마켓플레이스에서 설치합니다.

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

사용자 스코프로 설치하면 여는 모든 프로젝트에서 플러그인이 켜지고, 원하지 않는 곳에서는 직접 꺼야 합니다([시작하기](docs/ko/getting-started.md#프로젝트별로-활성화하기) 참고). 프로젝트에서 새 Claude Code 세션을 시작해 머신 설정을 실행한 뒤, 하네스가 로드되었는지 확인합니다.

```
/kein:onboard status
/kein:onboard apply
/kein:ping
```

```sh
claude plugin list
```

그다음 세션 안에서 Claude에게 `ocs doctor`를 실행하라고 요청합니다. `ocs`는 사용자의 터미널이 아니라 Claude의 Bash 도구 PATH에 있습니다.

`/kein:ping`은 `kein: pong (skills-dir, loaded in place)`라고 답합니다. 괄호 안은 고정된 문구이며 설치 방식과 관계없이 나타납니다. `claude plugin list`는 플러그인이 로드되었는지 보여 줍니다. `ocs doctor`는 확인한 플러그인 루트, 찾은 구성 요소 수, Orca가 `missing`, `down`, `ready` 중 무엇인지를 출력합니다. 모든 것이 정상이어도 `CLAUDE_PLUGIN_ROOT` 줄은 unset으로 나옵니다. Bash 도구에는 그 변수가 주어지지 않기 때문입니다.

하네스는 켜기로 선택한 프로젝트에서만 켜지도록 설계되어 있습니다. [시작하기](docs/ko/getting-started.md)에서 프로젝트별 활성화, 다른 설치 방식, 마켓플레이스 설치의 버전 함정, 업데이트와 제거를 다룹니다.

## 대표적인 흐름

무엇이든 만들기 전에 사용자와 함께 다듬어야 하는 작업의 경우입니다.

```
/kein:interview "add a --json flag to the export command"
/kein:ralplan
/kein:execute
```

인터뷰는 한 번에 질문 하나씩 던지고, 승인된 요구사항을 `.agents/kein/requirements/`에 씁니다. RALPLAN은 계획을 `.agents/kein/plans/`에 쓰고 독립된 아키텍트와 크리틱에게 리뷰를 맡깁니다. 실행은 계획을 작업 단위로 처리하며, 독립 리뷰와 최종 감사가 따릅니다.

맡겨 두고 나중에 결과만 읽고 싶은 작업의 경우입니다.

```
/kein:fsd "add a --json flag to the export command"
```

사용자는 인터뷰와 그 승인에 참여하고, 그 뒤 `fsd`가 질문 없이 계획과 실행을 진행해 무엇을 했는지, 안전하게 결정하지 못한 것이 무엇인지를 요약하며 끝납니다. [워크플로](docs/ko/guides/workflows.md)에서 스킬을 하나씩 살펴봅니다.

## 문서

아래 문서는 `docs/ko/`에 있고, 영어판은 `docs/en/`에 같은 파일 이름으로 있습니다. [docs/README.md](docs/README.md)에 둘 다 나열되어 있습니다.

| 문서 | 다루는 내용 |
| :--- | :--- |
| [시작하기](docs/ko/getting-started.md) | 설치 방식, 프로젝트별 활성화, 온보딩, 확인, 업데이트, 제거 |
| [개념](docs/ko/concepts.md) | 리드와 워커, 프롬프트 레이어, 역할과 티어, 상태 디렉터리, 훅, 레인 |
| [워크플로](docs/ko/guides/workflows.md) | 인터뷰에서 execute와 fsd까지, 스킬을 함께 쓰는 방법 |
| [크로스 벤더 워커](docs/ko/guides/cross-vendor.md) | `ocs ask`와 `ocs team`, Codex와 Antigravity 레인 |
| [커스터마이징](docs/ko/guides/customizing.md) | 프롬프트 레이어, 프로젝트별 활성화, oh-my-claudecode와의 공존, HUD, 훅, 환경 변수 |
| [Findings](docs/ko/guides/findings.md) | `kein-findings` 플러그인과 그 저장소 |
| [스킬 레퍼런스](docs/ko/reference/skills.md) | 모든 스킬과 인자, 스킬이 쓰는 것 |
| [에이전트 레퍼런스](docs/ko/reference/agents.md) | 모든 역할과 티어, 쓰기 가능 여부 |
| [CLI 레퍼런스](docs/ko/reference/cli.md) | `ocs` 서브커맨드와 플래그 |
| [설정 레퍼런스](docs/ko/reference/configuration.md) | 환경 변수, 파일, 설정 |
| [아키텍처](docs/ko/architecture.md) | 플러그인의 구성과 로딩 방식, 그 이유 |
| [기여하기](docs/ko/contributing.md) | 하네스 자체를 작업하는 방법 |

## 저장소 구조

```
plugin/            the kein plugin: skills, hooks, prompts, ocs, the rendered agents
plugin-findings/   the kein-findings plugin
agents/            the role library, the source that plugin/agents/ is rendered from
dev/               commands for building and checking the harness (kein-dev), not installed
docs/              these documents
.claude-plugin/    the marketplace manifest
.agents/           this repository's own state and reference notes for agents
AGENTS.md          instructions for agents working in this repository
```

`plugin/`과 `plugin-findings/`만 설치됩니다. 이 구분은 [아키텍처](docs/ko/architecture.md)에서 설명합니다.

## 기여하기

역할, 스킬, 프롬프트를 바꾸기 전에 [기여하기](docs/ko/contributing.md)를 읽으세요. 역할은 `plugin/agents/`가 아니라 `agents/`에서 고친 뒤 다시 렌더합니다.

## 라이선스

[MIT](LICENSE)
