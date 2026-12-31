# kein-harness

**가벼운 Claude Code 하네스입니다.** 모델이 혼자 하면 자주 틀리는 일을 돕고, 세션에 역할별 도구와 규칙을 주고, 두 가지 사고를 막습니다.

변경이 틀렸을 때 영향이 크거나, 일이 너무 크거나 흐릿해서 시작하기 어렵거나, 한 저장소에 서로 다른 도구가 필요한 일이 있을 때 사용하세요. 작은 수정에는 Claude Code만으로 충분합니다.

[English](README.md) | **한국어**

> [!NOTE]
> 베타 단계인 2.0을 설명합니다. 지침과 명령의 출력은 영어이고, 대화는 사용자의 언어로 합니다. 이전 버전을 사용했다면 [1.x를 쓰고 있었다면](#1x를-쓰고-있었다면)을 확인하세요.

## 설치

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

macOS나 Linux에서 `python3` 3.9 이상이 필요합니다. Windows에서는 WSL 안에서 동작합니다. 새 세션을 열면 바로 사용할 수 있습니다. 상태줄이나 개인 지침 같은 선택 항목은 `/kein:setup`으로 설정합니다.

## 실제로 쓰는 모습

전액 환불만 되는 작은 쇼핑몰 코드에 한 가지를 요청해 보겠습니다. 아래 예시는 영어로 실행한 것이고, 한국어로 요청하면 한국어로 답합니다.

```text
/kein:work Let support staff refund part of an order. Several partial refunds on one order should be possible.
```

상담 직원이 주문 금액의 일부를 환불할 수 있게 하고, 한 주문을 여러 번 나누어 환불할 수 있어야 한다는 요청입니다. Claude는 먼저 완료 기준을 정하고, 구현하고, 검사를 실행한 뒤, 대화를 보지 않은 리뷰어에게 변경을 넘깁니다. 그동안 남긴 기록을 `kein status`가 이렇게 출력합니다.

```text
# partial-refunds

Support staff can refund part of a paid order, several times, up to its total

Done when
- Several partial refunds on one order are each recorded; the order becomes refunded once they reach the total
- A refund that is zero, negative, not whole cents, or above what is left raises RefundError and leaves the order unchanged
- revenue() counts a partly refunded order as its total minus its refunds

Do not touch
- Full refunds, the unpaid-order error, the order dict shape and the existing status values

## Checks
- passed: python3 -m unittest (0.0s)

## Review
- reviews submitted: 1
```

요청에는 매출 이야기가 없었습니다. 그대로 두었다면 일부를 환불한 주문도 매출에 전액으로 잡혔을 텐데, 세 번째 완료 기준이 이를 막았습니다. Claude의 보고에는 사용자 대신 정한 것과, 환불한 사람을 기록하는 일처럼 이번에 넣지 않은 것도 나옵니다.

## 스킬

작고 분명한 일은 평소처럼 요청하면 됩니다. 아래 상황에 맞으면 스킬을 부르거나 상황을 말로 설명하세요. 순서를 강제하지 않습니다.

| 상황 | 스킬 | 끝나면 남는 것 |
| :--- | :--- | :--- |
| 무엇을 만들지 아직 흐릿하다 | `/kein:interview` | 결정과 가정을 나누어 적은 요구사항 |
| 만들 것은 분명하지만 한 번에 병합하기에 크다 | `/kein:plan` | 결정한 내용과, 따로 병합할 수 있는 작업들 |
| 변경 하나인데 틀리면 영향이 크다 | `/kein:work` | 확인과 리뷰를 거친 변경 |
| 고장이거나 가끔 실패하는데 원인이 보이지 않는다 | `/kein:diagnose` | 재현 방법, 원인, 수정 |
| 앱을 확인할 때마다 실행 방법을 새로 찾는다 | `/kein:verify` | 앱을 실행하고 확인하는 스킬 |
| 다른 세션에 맡기고 싶다 | `/kein:open` | 할 일을 받은 새 세션 |
| `AGENTS.md`가 너무 길거나 지켜지지 않는다 | `/kein:rules` | 이유가 있는 규칙만 남은 파일 |

선택 항목은 `/kein:setup`으로 관리하고, 플러그인에 대해 궁금한 것은 `/kein:guide`에 물어보면 됩니다. 큰 일을 인터뷰부터 끝까지 진행하는 예시는 [스킬](docs/ko/skills.md)에 있습니다.

## 역할을 가진 세션

디자인과 백엔드는 필요한 도구와 규칙이 다릅니다. 각각을 `.agents/kein/roles/design.md` 같은 파일에 적습니다.

```markdown
---
description: 화면을 만들고 다듬는다
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

좁은 폭과 넓은 폭에서 확인하면 완료다. API는 변경하지 않고 필요한 것을 알린다.
```

`mcp`에 적은 서버는 `.agents/kein/mcp.json`에 등록해야 합니다([방법](docs/ko/sessions-and-roles.md#mcp-서버-등록하기)). 필요 없으면 이 줄을 뺍니다. 그다음 Claude에게 "디자인 세션에 맡겨 줘"라고 하면, 적어 둔 MCP 서버만 연결하고 이 규칙을 더한 별도의 세션이 그 폴더에서 시작됩니다. [Orca](https://github.com/stablyai/orca)가 있으면 새 탭에서 열리고, 없으면 실행할 명령을 알려 줍니다. 자세한 내용은 [세션과 역할](docs/ko/sessions-and-roles.md)에 있습니다.

## 훅이 막는 것

- 서브에이전트가 커밋, 되돌리기, 브랜치 전환처럼 이 저장소의 git 상태를 변경하는 것
- 역할 세션이 `write`에 적힌 폴더 밖에 있는 저장소 파일을 편집 도구로 수정하는 것

실수를 막는 장치이고 보안 장치는 아닙니다.

## 문서

- [시작하기](docs/ko/getting-started.md): 설치, 첫 작업, 업데이트, 제거
- [스킬](docs/ko/skills.md): 언제 무엇을 사용할지
- [세션과 역할](docs/ko/sessions-and-roles.md): 일마다 도구와 규칙 나누기
- [레퍼런스](docs/ko/reference.md): 필드, 명령, 설정, 파일
- [설계](docs/ko/design.md): 이렇게 만든 이유
- [Findings](docs/ko/findings.md): 에이전트 런타임이 실제로 어떻게 동작하는지 기록하는 별도 플러그인 `kein-findings`

## 1.x를 쓰고 있었다면

1.x의 이름도 `kein`이었기 때문에, 업데이트하면 새로 작성한 2.0으로 바뀝니다. 2.0의 첫 세션이 1.x에서 남은 설정을 알려 주고, `/kein:setup`이 정리를 돕습니다. 지침 파일을 누가 받을지는 이제 `for:` 줄이 정합니다. 적는 방법과 1.x를 `kein-legacy`로 계속 사용하는 방법은 [1.x에서 옮기기](docs/ko/getting-started.md#1x에서-옮기기)에 있습니다.

## 라이선스

[MIT](LICENSE)
