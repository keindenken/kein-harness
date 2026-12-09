# 에이전트

[English](../../en/reference/agents.md) | **한국어**

하네스에는 역할이 열여섯 개 있습니다. 각 역할은 `agents/<role>.md`의 역할 라이브러리에 파일 하나씩이며, `kein-dev render-agents`가 라이브러리를 Claude 서브에이전트(`plugin/agents/<role>.md`, `kein:<role>`로 호출)와 매니페스트 `plugin/agents.json`으로 렌더합니다. 렌더가 어떻게, 왜 그렇게 동작하는지는 [아키텍처](../architecture.md#역할-라이브러리와-렌더)를 참고하십시오. 역할을 바꾸려면 [기여하기](../contributing.md#역할-바꾸기)를 참고하십시오.

각 역할 파일은 벤더 중립 frontmatter 세 필드로 시작합니다.

- `description`: 역할이 무엇을 위한 것인지, 한 문장.
- `tier`: `deep`, `standard`, `fast` 중 하나. 티어는 모델이 아니라 성능 등급을 가리키며, 각 벤더가 자기 모델로 매핑합니다([모델 티어](#모델-티어) 참고).
- `sandbox_mode`: `read-only` 또는 `workspace-write`.

## 역할

아홉 개 역할은 읽기 전용이고 일곱 개는 쓸 수 있습니다.

| 역할 | 티어 | 샌드박스 모드 | 설명 |
| :--- | :--- | :--- | :--- |
| `analyst` | deep | read-only | 계획 전에 요구사항의 빈틈과 수락 기준을 읽기 전용으로 분석합니다. |
| `architect` | deep | read-only | 아키텍처, 진단, 구현 준비도에 대해 읽기 전용으로 조언하고, 변경이 계획이 정한 경계와 인터페이스를 지키는지 리뷰합니다. |
| `code-reviewer` | deep | read-only | 정확성, 품질, 관례, 유지보수성을 읽기 전용으로 리뷰합니다. |
| `code-simplifier` | deep | workspace-write | 최근 바뀐 코드를 동작을 유지한 채 단순화합니다. |
| `critic` | deep | read-only | 계획이나 범위가 명시된 리뷰에 대한 읽기 전용 적대적 품질 게이트입니다. |
| `debugger` | standard | read-only | 근본 원인과 회귀를 읽기 전용으로 진단하고 최소 수정을 권고합니다. |
| `designer` | deep | workspace-write | 기존 제품에 기반한 UI/UX 디자인으로, 목업, 프로토타입, 컴포넌트, 토큰, 리디자인, 디자인 진단을 다루며, 무엇을 렌더했고 무엇을 렌더하지 않았는지 분명히 밝힙니다. |
| `document-specialist` | standard | read-only | 공식 문서와 버전을 고려한 레퍼런스를 읽기 전용으로 조사합니다. |
| `executor` | standard | workspace-write | 범위가 정해진 코드 구현, 수정, 새로운 자체 검증을 수행합니다. |
| `explore` | fast | read-only | 리포지토리의 파일, 심볼, 패턴, 관계를 빠르게 읽기 전용으로 검색합니다. |
| `planner` | deep | workspace-write | 위험, 순서, 증거, 검증을 담은 계획 산출물을 작성합니다. |
| `qa-tester` | standard | workspace-write | 런타임과 상호작용 동작을 검증하고, 증거를 수집하고, 정리합니다. |
| `test-engineer` | standard | workspace-write | 테스트 전략, 테스트 구현, 커버리지, 불안정한 테스트 보강을 맡습니다. |
| `tracer` | standard | read-only | 경쟁하는 가설과 다음 탐침 선택을 포함해 인과를 읽기 전용으로 추적합니다. |
| `verifier` | standard | read-only | 증거가 완료 주장을 입증하는지 읽기 전용으로 평가합니다. 파일을 바꾸지 않으므로, RED 대조처럼 변경된 트리가 필요한 증명은 쓰기 가능한 레인에서 나옵니다. |
| `writer` | standard | workspace-write | 소스 증거에서 문서와 산문을 작성하며, README, 레퍼런스 문서, 코드 주석, 변경 이력, 에이전트 지침 파일, 보고서를 다루고, 검증하지 못한 주장은 덮지 않고 보고합니다. |

티어별로는 `deep`이 일곱 개, `standard`가 여덟 개, `fast`가 한 개입니다.

## 모델 티어

티어는 역할을 실행하는 각 쪽이 모델에 매핑합니다. 세 매핑과 아래의 모든 노력 값은 파일 하나 `plugin/libexec/lib/tiers.sh`에 있습니다. `render-agents`가 Claude 절반을, `ocs ask`와 `ocs team`이 Codex 절반을, `ocs ask`만 Antigravity 절반을 읽습니다.

| 티어 | Claude | Codex | Antigravity (`ocs ask`만) |
| :--- | :--- | :--- | :--- |
| `deep` | `opus` | `gpt-6.2-sol` | `gemini-3.8-flash-high` |
| `standard` | `sonnet` | `gpt-6.1-terra` | `gemini-3.8-flash-medium` |
| `fast` | `haiku` | `gpt-6-luna` | `gemini-3.8-flash-low` |

- Antigravity 열은 브리지를 만들 때 운영자의 계정이 접근할 수 있던 Flash 모델이며, 브리지를 시험해 볼 수 있도록 골랐습니다. 그 파일의 주석은 Pro급 모델을 쓸 수 있게 되면 교체하라고 적고 있습니다. 모델 이름에 사고 수준이 들어 있으므로 세 티어는 한 모델 위에서 노력 수준으로 갈리며, `agy`는 호출자가 `--effort`를 줄 때만 이를 받습니다.
- `--agent` 없이 부른 호출에는 역할이 없고 따라서 티어도 없습니다. 그러면 `ocs ask`와 `ocs team`은 `deep` 티어의 모델을 씁니다.
- `--model`은 티어가 줄 모델을 대체하고, `--effort`는 추론 노력을 대체합니다.
- Codex 노력(`ocs ask`와 `ocs team`이 같습니다): `deep`은 `medium`, `standard`는 `high`, `fast`는 `medium`입니다. `--effort` 없이 `--model`만 주면 `medium`으로 실행하는데, 티어의 노력은 그 티어의 모델을 위해 고른 값이기 때문입니다. `--effort` 플래그나 재개된 워커에 기록된 노력이 이 기본값보다 우선합니다.
- Claude 서브에이전트는 모델을 티어에서 가져오므로, 역할의 frontmatter에는 `model: opus`, `sonnet`, `haiku`가 들어갑니다. 노력도 `effort`로 들어가는데, `deep`은 `medium`, `standard`는 `high`, `fast`는 `medium`이며 `analyst`, `architect`, `code-reviewer`, `critic`만 `high`입니다. 이 역할별 예외는 `agents/`의 역할 파일이 아니라 티어 소스에 있으며, 역할 파일에 `effort:` 줄이 있으면 `render-agents`가 거부합니다. 이 필드가 없으면 리드와 다른 모델의 서브에이전트는 리드의 수준이 아니라 그 모델의 기본값으로 실행됩니다. 리드는 `Agent` 호출 한 번에 `effort`를 넘겨 이 값을 바꿀 수 있습니다.
- 모든 Claude 역할에는 티어 소스의 `CLAUDE_AUTOCOMPACT_WINDOW`에서 온 `autoCompactWindow: 400000`도 들어갑니다. 서브에이전트는 컨텍스트가 그 토큰 수에 가까워지면 compact합니다. 이 필드는 서브에이전트가 원래 물려받을 창을 낮추기만 하고, Claude Code 2.1.296 이상이 필요하며, `--agent`로 세션 전체를 그 에이전트로 실행할 때는 효과가 없습니다. 값을 비우면 이 줄을 렌더하지 않습니다.

## Claude에서의 읽기 전용 변환

Codex는 샌드박스에서 `read-only`를 강제합니다. Claude에는 서브에이전트에 대한 같은 장치가 없으므로, 렌더러가 이 필드를 도구 제한으로 변환합니다.

| 정식 `sandbox_mode` | Claude frontmatter |
| :--- | :--- |
| `read-only` | `disallowedTools: Write, Edit, NotebookEdit` |
| `workspace-write` | 제한 없음 |

제한은 `tools:` 허용 목록이 아니라 거부 목록입니다. 제약이 "변경해서는 안 된다"이고, 허용 목록은 읽기 전용 도구가 추가될 때마다 다시 나열해야 하는데, 그것이 눈에 띄지 않게 낡아 가는 종류의 규칙이기 때문입니다.

**이 변환은 정확하지 않습니다.** 변경을 일으키는 파일 도구만 제거됩니다. 이 역할들은 진단, 테스트, 이력 조사를 실행해야 하므로 Bash는 남으며, Bash를 빼면 역할을 제한하는 것이 아니라 망가뜨리게 됩니다. 그래서 셸 수준의 읽기 전용은 Claude에서는 도구 제한이 아니라 역할의 프롬프트가 강제합니다. 읽기 전용 역할이 프롬프트를 무시하면 셸을 통해 파일을 쓸 수 있습니다.

역할과 별개로, 훅이 모든 서브에이전트의 Bash 호출에서 git 상태 변경을 거부합니다. [훅 표](configuration.md#훅)를 참고하십시오.

## 각 브리지가 받아들이는 역할

`ocs ask`와 `ocs team`은 명령이 실행될 때 `plugin/agents.json`에서 읽은 `sandbox_mode`로 역할을 나눕니다.

| 명령 | 받는 것 | 현재 역할 |
| :--- | :--- | :--- |
| `ocs ask` | `read-only` 역할 | `analyst`, `architect`, `code-reviewer`, `critic`, `debugger`, `document-specialist`, `explore`, `tracer`, `verifier` |
| `ocs team` | `read-only`가 아닌 역할 | `code-simplifier`, `designer`, `executor`, `planner`, `qa-tester`, `test-engineer`, `writer` |

쓰기 가능 역할을 단발 호출로 보내면 다른 벤더가 아무 워크플로 없이 워크트리를 편집할 수 있으므로, `ocs ask`는 그것을 거부합니다. 읽기 전용 역할을 `ocs team`으로 보내면 단발 호출이 더 싸게 하는 일에 감독받는 세션과 워크트리를 쓰게 되므로, `ocs team`은 그것을 거부하고 `ocs ask`를 안내합니다. 두 명령 모두 거부하는 역할을 받으면 자신이 받는 역할 목록을 출력합니다.

두 명령은 `--agent` 없이도 실행됩니다. 그러면 워커는 사용자 전체 및 프로젝트 워커 프롬프트 레이어만 받고 `deep` 티어의 모델로 실행됩니다. `ocs ask`는 이것을 Claude의 `general-purpose` 에이전트에 대응하는 것으로 제공합니다. 이것은 역할 파일이 아니라 부재로 존재합니다. `agents/` 아래에 파일을 두면 Claude 서브에이전트로도 렌더되어 내장 에이전트와 중복되기 때문입니다.

`--agent`가 주어지면 명령은 역할 파일의 frontmatter를 떼어내고 본문을 보냅니다. frontmatter는 역할 자체가 아니라 Claude용으로 역할을 변환한 것이기 때문입니다. Antigravity 제공자는 `ocs ask`에서만 받아들입니다. [CLI 레퍼런스](cli.md#ocs-ask)를 참고하십시오.

## oh-my-claudecode와 겹치는 이름

이 역할 이름은 oh-my-claudecode의 에이전트 이름이기도 합니다. 네임스페이스는 `kein:executor`와 `oh-my-claudecode:executor`를 구분하지만, 위임을 이끄는 프롬프트 문장에는 네임스페이스가 붙지 않으므로, 두 플러그인이 모두 켜져 있는 동안 "코드는 `executor`로 보내라" 같은 리포지토리 지침은 모호합니다. [아키텍처](../architecture.md#oh-my-claudecode와-이름-공유)를 참고하십시오.
