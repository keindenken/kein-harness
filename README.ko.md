# kein-harness

**에이전트가 근거를 보이게 만드는 Claude Code 하네스입니다.** 리뷰 지적에도, 프롬프트에 더하는 규칙에도, 런타임이 어떻게 동작한다는 믿음에도 근거를 요구합니다.

[English](README.md) | **한국어**

> [!NOTE]
> **이 문서와 `docs/`는 1.x를 설명합니다. 1.x의 이름은 이제 `kein-legacy`입니다.** 뒤를 잇는 2.0이 `kein`이라는 이름을 쓰고 [`plugins/kein/`](plugins/kein/)에 있습니다. 2.0은 더 가볍고, 문서는 아직 없습니다.

에이전트 하네스는 대개 더하면서 자랍니다. 페르소나를 더하고, 규칙을 더하고, 당부를 더합니다. kein은 반대로 갑니다. 적은 수의 스킬과 역할을, 근거 없는 주장을 거부하는 장치로 묶었습니다. 그래서 변경을 맡겨 두고 자리를 비워도, 돌아온 결과를 믿을 수 있습니다.

## 무엇이 다른가

**리뷰 지적은 무엇을 깨뜨리는지 인용해야만 작업을 막습니다.** `/kein-legacy:execute`에서 리뷰어가 태스크를 막으려면, 그 지적이 깨뜨리는 완료 조건의 문구를 그대로 인용해야 하고, 런의 상태가 그 문구가 정말 있는지 검사합니다. 수락 여부를 정하는 것은 심각도가 아닙니다. 태스크 밖의 치명적인 버그는 이 태스크를 붙잡는 대신 별도 태스크가 되고, 사소해도 완료 조건을 깨뜨리면 막습니다.

**`--review task`에서는 모든 수정이 새로운 눈을 거칩니다.** 막힌 라운드 뒤의 수정을 이전 시도를 보지 않은, 새로 띄운 독립 리뷰어가 검토합니다. `--primed`가 아니면 막았던 리뷰어가 수정을 확인할 수는 있어도 승인할 수는 없습니다. 기본값인 `--review final`은 태스크마다 리드가 직접 다시 실행한 검증으로 수락하고, 변경 전체를 최종 감사에서 리뷰합니다.

**고치지 않은 것은 이유와 함께 남습니다.** 런이 고치지 않기로 한 지적은 그 이유와 함께 receipt에 남습니다. 아래는 kein이 이 저장소에서 실제로 돌린 런의 기록입니다.

원문은 영어이고, 아래는 번역입니다.

```json
{
  "claim": "런 기록에 검증과 리뷰 시각이 미래로 찍혀 있다. 시계를 읽은 값이 아니라 리드가 분 단위로 적어 넣은 값이다 ...",
  "evidence": "최종 감사 3회차가 기록의 observed_at과 reviewed_at을 시계와 대조했다 ...",
  "carried_because": "고쳐 쓰려면 해당 태스크를 하나하나 다시 열어야 한다 ... 코드는 하나도 바뀌지 않는데 태스크마다 리뷰 라운드를 새로 돌리는 셈이고, 얻는 것은 더 정확한 기록뿐 제품에는 아무것도 없다. 대신 이렇게 이어서 남기는 것이 receipt가 시각을 정직하게 기록하는 방법이다.",
  "blocks": null
}
```

**규칙은 자리를 증명해야 들어옵니다.** 상시 프롬프트나 스킬에 제안된 규칙과 이미 적힌 규칙을 하나씩, `/kein-legacy:deliberate`가 묻습니다. 누가 그 결과물을 쓰는지, 그 규칙이 어떤 좋은 출력을 막는지, 무엇이 그 규칙을 작동하게 하는지, 어떻게 끌 수 있는지. 이미 적혀 있는데 계속 어겨지는 규칙이라면, 산문을 더하는 대신 훅이나 검사로 고치도록 이끕니다.

**런타임에 대한 믿음은 기억하지 않고 찾아봅니다.** 함께 쓰는 플러그인 `kein-findings`는 Claude Code, Codex, Orca, 훅, 서브에이전트가 실제로 어떻게 동작하는지 측정한 기록을 보관합니다. 기록마다 측정한 버전과 다시 재현하는 명령이 붙어 있습니다. 세션은 어떤 믿음 위에 설계하기 전에 먼저 찾아봅니다.

**처음에 묻고, 끝에 알립니다.** `/kein-legacy:fsd`는 인터뷰하고 승인을 기다린 뒤, 더 묻지 않고 계획과 실행을 진행합니다. 마지막 메시지에 안전하게 내리지 못한 결정을 모두 적습니다.

**워커는 리드를 건너뛸 수 없습니다.** 서브에이전트가 git 상태를 바꾸거나, 읽기 전용 조회를 넘어 자기 워커를 띄우려 하면 훅이 거부합니다. git을 소유하고 누가 무엇을 검증할지 정하는 것은 리드, 즉 사용자의 메인 세션입니다.

## 누구를 위한 것인가

빨리보다 제대로 끝내고 싶은 작업에 맞습니다. 맡겨 두고 나중에 결과를 읽을 변경, 무언가를 만들기 전에 반박을 받아 보고 싶은 계획, 에이전트 지침을 짧고 참되게 유지하고 싶은 저장소가 그렇습니다.

한 줄짜리 수정에는 과하고, 페르소나 카탈로그도 아닙니다. 리뷰와 감사에 토큰을 일부러 씁니다. 두 번째 의견보다 속도가 중요하다면 일반 Claude Code 세션이 더 맞을 수 있습니다.

## 빠른 시작

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein-legacy@kein --scope user
```

그다음 새 Claude Code 세션에서:

```
/kein-legacy:onboard apply
```

설치가 됐는지는 그 세션에서 Claude에게 `ocs doctor`를 실행해 달라고 하면 확인할 수 있습니다. `ocs`는 터미널이 아니라 Claude의 Bash 도구 PATH에 올라가 있습니다. 사용자 스코프로 설치하면 프로젝트별로 끄기 전까지 모든 곳에서 플러그인이 켜집니다. [시작하기](docs/ko/getting-started.md)에서 프로젝트별 활성화, 다른 설치 방식, 설치 확인, 업데이트와 제거를 다룹니다.

Claude Code와 `python3` 3.9 이상이 필요합니다. Orca, Codex CLI, Antigravity CLI는 선택 사항이고, 각각이 여는 기능은 [시작하기](docs/ko/getting-started.md#요구-사항)에 있습니다.

## 대표적인 흐름

먼저 함께 다듬고, 그다음 만듭니다.

```
/kein-legacy:interview "export 명령에 --json 플래그 추가"
/kein-legacy:ralplan
/kein-legacy:execute
```

인터뷰는 한 번에 한 질문씩 묻고, 승인된 요구 사항을 `.agents/kein/requirements/`에 씁니다. `ralplan`은 계획을 쓰고 독립된 architect와 critic에게 검토받습니다. `execute`는 계획을 태스크 단위로 진행하며 각 태스크를 리드가 다시 실행한 검증으로 수락하고 끝에서 변경 전체를 최종 감사합니다. 태스크마다 독립 리뷰와, 막힌 라운드 뒤의 블라인드 재리뷰를 거치게 하려면 `--review task`를 씁니다.

아니면 맡겨 두고 결과를 나중에 읽습니다.

```
/kein-legacy:fsd "export 명령에 --json 플래그 추가"
```

런이 결정한 모든 것은 저장소의 `.agents/kein/` 아래에 남습니다. 그래서 다른 세션이나, `ocs ask`와 `ocs team`을 거친 다른 벤더의 에이전트가 이어받을 수 있습니다.

## 들어 있는 것

- **스킬**: 작업 자체를 위한 것(`interview`, `plan`, `ralplan`, `execute`, `fsd`, `paralplan`, `toss`, `cancel`), 근거와 프롬프트 관리를 위한 것(`research`, `diagnose`, `review`, `deliberate`, `instructions`, `standing-prompt`, `handoff`), 설정과 다른 벤더를 위한 것(`onboard`, `guide`, `cleanroom`, `generate-verify-skill`).
- **역할 서브에이전트 15개**: 읽기 전용 8개(분석, 리뷰, 추적, 문서 조사)와 쓰기 가능 7개(구현, 계획, 테스트, 문서, 디자인). 각각 `deep`, `standard`, `fast` 모델 티어 중 하나에서 돕니다.
- **레이어로 쌓은 프롬프트**: 리드와 워커는 서로 다른 상시 프롬프트를 받고, 각각 플러그인 코어, 사용자 전역 레이어, 프로젝트 레이어로 쌓입니다.
- **`ocs`**, 다른 벤더와의 브리지: `ocs ask`는 Codex나 Antigravity에 읽기 전용 역할로 질문하고, `ocs team`은 Orca를 통해 감독받는 쓰기 가능 Codex 워커를 돌립니다.
- **훅**: 리드의 소유권을 지키고, 너무 오래 돌고 있는 백그라운드 셸을 알려 줍니다.
- Orca 안에서 쓰는 선택 사항 statusline HUD.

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
| [기여하기](docs/ko/contributing.md) | 하네스 자체를 작업하는 방법, 어떤 디렉터리가 설치되는지 |

## 라이선스

[MIT](LICENSE)
