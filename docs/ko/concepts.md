# 개념

[English](../en/concepts.md) | **한국어**

이 문서는 하네스의 바탕이 되는 개념을 설명해, 스킬, 명령, 파일이 이해되도록 합니다. 개념 설명에 머물며, 모든 스킬, 역할, 플래그, 변수의 표는 레퍼런스 문서에 있습니다.

## 리드와 워커

**리드**는 사용자의 메인 Claude Code 세션입니다. 사용자와의 대화, 모든 git 작업, 누가 무엇을 검증할지에 대한 결정을 맡습니다.

**워커**는 리드가 보내는 모든 에이전트입니다. Claude 서브에이전트일 수도 있고, `ocs`로 시작한 다른 벤더 CLI의 세션일 수도 있습니다. **브리프**는 리드가 워커에게 보내는 글이며, 워커가 가진 것은 그것이 전부입니다. 벤더 CLI는 Claude의 설정이 아니라 자기 설정을 읽으므로, 워커가 알아야 하는 것은 브리프에 있거나 아니면 닿지 않습니다.

둘 사이의 메시지는 받는 쪽 에이전트의 다음 도구 라운드에 도착합니다. 리드에게 닿는 것은 워커의 마지막 메시지이며, 워커가 도중에 출력한 텍스트는 닿지 않습니다.

## 프롬프트 레이어

리드와 워커는 각각 상시 프롬프트를 받으며, 플러그인의 코어와 최대 두 레이어(각 디렉터리의 `<role>.md`와 `<role>.*.md` 파일)를 다음 순서로 이어 붙여 만듭니다.

| 순서 | 파일 | 용도 |
| :--- | :--- | :--- |
| 1 | 플러그인의 `prompts/lead.md` 또는 `prompts/worker.md` | 하네스와 함께 배포되는 코어 |
| 2 | `~/.agents/kein/prompts/<role>.md`, 이어서 `<role>.*.md` | 모든 프로젝트에 적용되는 사용자의 규칙 |
| 3 | `<project>/.agents/kein/prompts/<role>.md`, 이어서 `<role>.*.md` | 한 프로젝트의 규칙 |

`<role>`은 `lead` 또는 `worker`입니다. 2번과 3번 레이어는 선택이며 없으면 건너뜁니다. 텍스트가 벤더 중립적이고 다른 벤더의 하네스도 같은 파일을 읽을 수 있으므로, 이 파일들은 `.claude/`가 아니라 `.agents/` 아래에 있습니다. 각 디렉터리에는 `<role>.*.md` 파일도 둘 수 있으며, 이 파일들은 `<role>.md` 뒤에 파일 이름의 바이트 순서로 이어집니다. `.local.md`로 끝나는 이름은 개인용 파일을 위한 관례이고, `.gitignore`에 `.agents/kein/prompts/*.local.md`를 넣어 git에서 뺍니다. 파일은 프론트매터 블록으로 시작할 수 있으며 알려진 키는 `disable-in-toss` 하나입니다(`/kein-legacy:toss`가 시작한 세션에서는 그 레이어를 건너뛰고 `<!-- kein <role> layer skipped in tossed session: <path> -->` 주석이 그 자리를 차지하며, 워커 레이어는 그 서브에이전트에서도 마찬가지입니다. 그 세션을 resume해도 계속 토스된 세션으로 세며, 세션은 `.agents/kein/runs/toss/` 아래 기록으로 알아보고 토스된 세션마다 작은 alias 파일이 하나씩 쌓입니다). 모르는 키나 잘못된 블록이 있는 파일은 알림과 함께 건너뛰고 나머지는 그대로 도착합니다.

프롬프트가 둘인 이유는 이렇습니다. `CLAUDE.md`와 `AGENTS.md`는 리드와 워커가 똑같이 읽으므로, 리드에게만 필요한 내용도 워커에게 닿습니다. 레이어를 쓰면 리드용 내용은 리드만, 워커용 내용은 워커만 읽게 할 수 있습니다.

`SessionStart` 훅이 리드 프롬프트를, `SubagentStart` 훅이 워커 프롬프트를 전달합니다. 이것들은 대화형 세션과 그 서브에이전트에 적용됩니다. 헤드리스 `claude -p` 실행은 아무것도 받지 못합니다. `ocs ask`나 `ocs team`으로 시작한 다른 벤더의 워커는 사용자 전역 워커 레이어와 프로젝트 워커 레이어는 받지만 플러그인의 코어는 받지 않습니다. 코어는 Claude 런타임을 기준으로 쓰였기 때문이므로, 이 두 레이어는 Claude에 한정된 표현 없이 쓰세요.

환경 변수 `KEIN_LEAD_PROMPT`와 `KEIN_WORKER_PROMPT`는 역할의 코어 파일을 다른 파일로 바꾸거나, `none`으로 두면 그 역할의 모든 프롬프트를 끕니다. 레이어를 추가하는 방법은 [커스터마이징](guides/customizing.md)에 있고, 어떤 프롬프트가 적용 중인지는 `/kein-legacy:guide prompts` 스킬이 세션에 알려 줍니다.

## 스킬과 에이전트

**스킬**은 리드가 따르는 흐름입니다. `/kein-legacy:<name>`으로 시작하거나, 설명이 맞으면 모델이 골라서 시작합니다. 스킬은 리드 자신의 세션에서 실행됩니다. `/kein-legacy:cancel`, `/kein-legacy:fsd`, `/kein-legacy:paralplan`, `/kein-legacy:toss`, `/kein-legacy:generate-verify-skill`, `/kein-legacy:handoff`, `/kein-legacy:onboard`, `/kein-legacy:ping`, `/kein-legacy:review` 같은 일부 스킬은 모델이 스스로 시작하지 않으며, 사용자가 입력해야 합니다.

**에이전트**(역할)는 고정된 일을 맡는 서브에이전트 정의이며, `kein-legacy:<role>`로 부릅니다. `kein-legacy:executor`, `kein-legacy:critic` 등입니다. 스킬이 에이전트를 디스패치합니다. 예를 들어 `/kein-legacy:execute`는 작업을 구현할 executor와 그것을 점검할 별도 리뷰어를 디스패치하고, `/kein-legacy:ralplan`은 플래너를 디스패치한 뒤 계획을 리뷰할 아키텍트와 크리틱을 디스패치합니다.

역할 라이브러리에는 역할이 15개 있습니다. 각 역할은 저장소의 `agents/<role>.md`에 한 번만 쓰이고, Claude용으로 플러그인에 렌더됩니다. `ocs`가 다른 벤더에 넘기는 것도 같은 역할 텍스트이며, Claude용 frontmatter만 벗겨 낸 것입니다.

## 역할, 티어, 역할이 쓸 수 있는 것

모든 역할에는 `tier`가 있으며, 어느 정도의 모델이 필요한지를 나타냅니다. 티어는 벤더 중립적인 이름이고, 벤더마다 이를 모델에 대응시킵니다.

| 티어 | 의미 | Claude |
| :--- | :--- | :--- |
| `deep` | 아키텍처, 전략적 분석, 리뷰 | `opus` |
| `standard` | 구현, 디버깅, 검증 | `sonnet` |
| `fast` | 빠른 조회와 단순한 작업 | `haiku` |

모든 역할은 읽기 전용이거나 쓰기 가능합니다. 읽기 전용 역할은 8개(`analyst`, `architect`, `code-reviewer`, `critic`, `debugger`, `document-specialist`, `tracer`, `verifier`), 쓰기 가능 역할은 7개(`code-simplifier`, `designer`, `executor`, `planner`, `qa-tester`, `test-engineer`, `writer`)입니다.

Claude 서브에이전트에서 읽기 전용이란 Write, Edit, NotebookEdit 도구가 제거된다는 뜻입니다. Bash는 남는데, 이 역할들이 진단, 테스트, 히스토리 조회를 실행해야 하기 때문입니다. 그래서 읽기 전용 역할이 셸로 파일을 바꾸지 못하게 하는 것은 도구가 강제하는 것이 아니라 프롬프트의 몫입니다. 벤더 워커의 경우, `ocs ask codex`는 Codex를 읽기 전용 샌드박스에서 실행하고, `ocs ask antigravity`는 `agy`에 자체 읽기 전용 모드가 없으므로 쓰기를 거부하는 macOS seatbelt 프로파일로 `agy`를 감쌉니다. 모든 역할의 목록은 [에이전트 레퍼런스](reference/agents.md)에 있습니다.

Claude 쪽에서는 티어가 기본 추론 노력도 정합니다. `deep`은 `medium`, `standard`는 `high`, `fast`는 `medium`입니다. 검토하거나 빈틈을 찾는 역할(`analyst`, `architect`, `code-reviewer`, `critic`)은 대신 `high`로 실행되는데, 이것은 역할의 frontmatter가 아니라 티어 소스 `plugins/kein-legacy/libexec/lib/tiers.sh`의 역할별 예외입니다. Codex 쪽도 티어마다 노력이 있고 `ocs ask`와 `ocs team`이 같습니다. `deep`은 `medium`, `standard`는 `high`, `fast`는 `medium`이며, `--effort` 없이 `--model`만 주면 `medium`입니다.

모델 이름은 역할 프롬프트에 쓰지 않습니다. 모델은 티어에서 정해지므로, 모델을 바꾸는 일은 설정을 바꾸는 일입니다.

## 상태 디렉터리

하네스는 산출물을 프로젝트의 `.agents/kein/` 아래에 쓰며, 그 위치는 `ocs state-dir`이 확인합니다. 벤더의 설정 디렉터리가 아니라 저장소 안에 두는 것은, Claude에서 시작한 런을 Codex에서 이어받을 수 있고 그 반대도 가능하게 하기 위해서입니다.

| 하위 디렉터리 | 담는 것 | 보관 여부 |
| :--- | :--- | :--- |
| `runs/` | 런 상태: 인터뷰 장부, ralplan, execute, fsd, paralplan 상태, `ocs ask --trace` 기록, `ocs team` 런 디렉터리 | 임시. 프로젝트의 `.gitignore`에 추가할 만함 |
| `requirements/` | `/kein-legacy:interview`가 만든 승인된 요구사항 문서 | 예 |
| `plans/` | `/kein-legacy:plan`과 `/kein-legacy:ralplan`이 만든 구현 계획 | 예 |
| `handoff/` | `/kein-legacy:handoff`가 만든 문서 | 예 |
| `retros/` | 완료된 `/kein-legacy:fsd` 런마다 남는 회고. 일시 중지된 런은 완료될 때까지 이를 런 디렉터리에 둠 | 예 |
| `reports/` | `ocs team` 워커 런마다 워커가 쓰는 `<run_name>.md` 하나 | 예 |

`/kein-legacy:research`도 인용이 달린 산출물을 `.agents/kein/research/` 아래에 씁니다.

`ocs state-dir`은 루트를 다음 순서로 고릅니다. `KEIN_STATE_ROOT`가 설정되어 있으면 그것, 아니면 세션의 프로젝트 디렉터리, 아니면 git 저장소의 최상위, 저장소가 없으면 `~/.claude/kein`입니다. 경로를 확인하면 디렉터리가 만들어지므로, 스킬이 로드되거나 명령이 실행될 때 `.agents/kein/` 하위 디렉터리가 생길 수 있고, Orca pane 바인딩은 `~/.local/state/kein/`(또는 `XDG_STATE_HOME`) 아래에 작은 기록을 남깁니다.

## 훅

플러그인의 훅은 백그라운드에서 실행되며, 대부분 특정한 실패를 막는 가드입니다. 사용자 관점에서 보면 다음과 같습니다.

- **프롬프트 전달.** 세션이 시작될 때 리드 프롬프트가, 서브에이전트가 시작될 때 워커 프롬프트가 자리를 잡습니다. 대화형 세션만 받습니다.
- **git 가드.** git 상태를 바꾸는 서브에이전트의 Bash 호출(commit, stash, checkout, 브랜치 변경 등)은 거부되고, 읽기 명령은 통과합니다. git은 리드의 몫입니다. 예를 들어 stash 스택은 저장소의 모든 워크트리가 공유하기 때문입니다. 사용자 자신의 세션은 영향을 받지 않습니다.
- **스폰 가드.** 서브에이전트는 자기 워커를 시작할 수 없습니다. 읽기 전용 조회(`Explore`, `kein-legacy:document-specialist`, `claude-code-guide`)가 아닌 에이전트를 디스패치하거나, 디스패치하는 kein 스킬을 실행하거나, `Workflow`를 쓰거나, `ocs team`이나 `ocs ask`를 실행할 수 없습니다. 어느 파일을 누가 소유하는지의 지도는 리드가 갖고 있고, 워커가 데리고 있는 하위 워커는 그 지도에 보이지 않기 때문입니다.
- **상시 프롬프트 가드.** 에이전트(리드든 서브에이전트든)가 지침 파일(`AGENTS.md`, `CLAUDE.md`, `SKILL.md`, `prompts/` 아래 파일)을 처음 편집하려 하면, 그런 파일을 쓰는 규칙인 `kein-legacy:standing-prompt` 스킬을 가리키는 한 줄과 함께 편집이 거부됩니다. 스킬을 호출하고 다시 시도하면 되고, 그 에이전트는 다시 요청받지 않습니다. `KEIN_STANDING_PROMPT_GUARD=0`으로 끕니다. [상시 프롬프트 규칙](reference/configuration.md#상시-프롬프트-규칙)을 보십시오.
- **백그라운드 셸 감시.** 백그라운드 셸이 `KEIN_BG_WATCH_MIN`분(기본값 15)보다 오래 실행되면 다음 Stop 때 알려 주고, 그 두 배가 되었을 때 다시 알려 줍니다. 리드가 일부러 기다리는 서브에이전트와 `ocs team`, `ocs ask` 레인은 무시합니다.
- **Orca pane 바인딩.** Orca pane 안에서 세션이 시작되거나 재개될 때, 워커의 메일이 리드에게 닿도록 pane을 자기 홈 런에 바인딩합니다. Orca의 오케스트레이션이 켜져 있어야 합니다(Settings > Experimental). Orca 밖에서는 아무것도 하지 않습니다.
- **HUD 복구.** 프롬프트마다, `/kein-legacy:onboard`의 `hud` 단계가 훅을 켰을 때(`--hud-hook off`가 아닐 때) 상태 표시줄을 제자리에 유지합니다.
- **waiver 잠금.** `close`가 execute 런을 최종 감사 없이 완료시키게 하는 플래그(`--waive-audit`)와 ralplan 승인이 그 뒤의 수정에 대한 리뷰를 면제하게 하는 플래그(`--waive-review`)는, `/kein-legacy:cancel --complete <reason>`을 직접 입력해 턴을 열지 않는 한 모든 Bash 명령에서 거부되며, 입력한 줄 하나가 호출 한 번을 엽니다. 리드에게도 적용되고, 경계가 아니라 속도 방지턱입니다. [설정](reference/configuration.md#훅)을 참고하십시오.
- **fsd 훅.** `/kein-legacy:fsd`가 실행되는 동안에만 작동합니다. 알리고서 실행하지 않은 단계 전환을 잡아내고, 그 전환이 남아 있는 동안 턴이 끝나지 않게 막습니다. `hooks-off` 파일이 있으면 아무것도 하지 않습니다. [커스터마이징](guides/customizing.md#fsd-훅-끄기)을 참고하세요.

## 레인과 벤더

**레인**은 흐름 안에서 워커 하나가 일 하나를 맡는 것입니다. 리뷰어, 플래너, 구현자가 그 예입니다. 기본적으로 모든 레인은 Claude 서브에이전트입니다. 일부 스킬은 레인을 다른 벤더로 옮기는 플래그를 받으며, 예를 들어 `--reviewer codex`나 `--executor codex`는 그 레인을 `ocs ask`나 `ocs team`으로 실행합니다. 다른 벤더가 실행하는 리뷰 레인은 Claude 레인과 다른 방식으로 틀리므로, 그 레인의 두 번째 의견은 정보를 더해 줍니다.

벤더 레인을 시작하는 명령은 두 가지입니다. `ocs ask`는 읽기 전용이며 조언용입니다. 질문 하나에 답 하나입니다. `ocs team`은 쓰기 가능하고 감독되며, 오케스트레이션이 켜진 Orca가 필요합니다. 런은 Orca가 소유하고 워커의 환경은 하네스가 구성합니다. 둘 다 [크로스 벤더 워커](guides/cross-vendor.md)에서 다룹니다.
