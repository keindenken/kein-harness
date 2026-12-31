# 시작하기

[English](../en/getting-started.md) | **한국어**

kein을 설치하고 변경 하나를 끝내는 방법을 설명합니다. 업데이트, 1.x에서 옮기기, 제거도 다룹니다.

## 필요한 것

- Claude Code
- `python3` 3.9 이상
- macOS 또는 Linux. Windows에서는 WSL 안에서 사용합니다.
- git 저장소. 새 세션을 시작하고 작업을 기록할 때 필요합니다.

에이전트의 터미널 탭과 작업 트리를 관리하는 앱인 [Orca](https://github.com/stablyai/orca)는 없어도 됩니다. 있으면 새 세션이 별도의 탭에서 열리고, 없으면 다른 터미널에서 실행할 명령을 출력합니다.

## 설치

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

`--scope user`는 모든 저장소에서 플러그인을 켭니다. 저장소 하나에서만 사용하려면 그 저장소에서 두 번째 명령을 다른 스코프로 실행합니다. `--scope project`는 팀이 공유하는 설정에 기록하고, `--scope local`은 내 컴퓨터에만 기록합니다. 팀과 함께 사용하려면 첫 번째 명령도 `--scope project`로 실행해, 플러그인을 받을 위치가 공유 설정에 남게 합니다.

설치할 때 아직 설정하지 않은 옵션이 있다는 안내가 나올 수 있습니다. 둘 다 설정하지 않아도 됩니다.

Claude Code 세션을 새로 열면 다음 줄이 나옵니다.

```text
kein: Applied lead instructions.
```

지침 파일이 있으면 그 이름이 괄호 안에 나옵니다.

## 변경 하나 끝내기

작고 분명한 일은 평소처럼 요청합니다. 틀렸을 때 영향이 큰 일에는 `work`를 사용합니다.

```text
/kein:work 상담 직원이 주문 금액의 일부를 환불할 수 있게 해 줘
```

Claude는 완료 기준을 정하고, 구현하고, 기준마다 명령을 실행해 확인합니다. 그다음 대화를 보지 않은 에이전트가 변경 전체를 리뷰합니다. Claude는 지적마다 코드에서 사실인지 확인해, 수정하거나 수정하지 않는 이유를 기록하고 결과를 보고합니다.

기록은 언제든 Claude에게 `kein status`를 실행해 달라고 하면 볼 수 있습니다. 목표, 확인한 명령과 결과, 리뷰 지적을 어떻게 처리했는지가 나옵니다.

스킬 이름을 외울 필요는 없습니다. 상황을 설명하면 Claude가 맞는 스킬을 엽니다. 선택하는 방법은 [스킬](skills.md)에 있습니다.

## 선택 항목 설정하기

```text
/kein:setup
```

지금 갖춰진 것을 보여 주고, 무엇을 설정할지 묻고, 변경할 내용을 먼저 보여 준 뒤 수정합니다.

| 항목 | 얻는 것 |
| :--- | :--- |
| 터미널의 `kein` | `kein open`을 직접 실행할 수 있습니다. Claude Code 안에서는 설정하지 않아도 동작합니다. |
| 상태줄 | 모델, 폴더와 브랜치, 컨텍스트, 5시간과 주간 사용량 |
| 개인 지침 | 보고하는 방식처럼 모든 저장소에 적용할 규칙 |
| 역할 | 도구와 규칙이 따로 있는 세션. [세션과 역할](sessions-and-roles.md)에서 설명합니다. |
| MCP 서버 | 라이브러리 문서를 찾는 context7, 웹을 검색하는 exa. 둘 다 외부 서비스이고 검색어가 전달됩니다. |

`/kein:setup status`는 확인만 합니다. 이상한 점이 있으면 이것부터 실행하세요.

## 업데이트

```sh
claude plugin marketplace update kein
claude plugin update kein@kein --scope user
```

설치할 때와 같은 스코프를 적고, 실행한 뒤 세션을 새로 엽니다.

## 1.x에서 옮기기

1.x의 이름도 `kein`이었기 때문에 업데이트하면 2.0이 설치됩니다. 두 버전은 코드를 공유하지 않으며, 1.x의 스킬 대부분과 `ocs` 명령은 2.0에 없습니다.

2.0의 첫 세션이 1.x에서 남은 설정을 알려 줍니다. `/kein:setup`을 입력하면 정리할 방법을 제안합니다.

동작이 달라지는 것은 지침 파일입니다. 1.x에서는 파일 이름이 누가 읽을지를 정했습니다. 2.0에서는 `for:` 줄이 정하고, 이 줄이 없는 파일은 lead와 모든 member가 받습니다. `lead.md`의 맨 위에 다음을 적습니다.

```markdown
---
for: lead
---
```

`worker.md`에는 `for: subagent`를 적습니다. `lead.local.md`나 `worker.rust.md` 같은 추가 파일도 똑같이 수정합니다. `~/.agents/kein/prompts/`와 저장소의 `.agents/kein/prompts/`에 모두 해당합니다. 1.x 머리말(`disable-in-toss`)이 있는 파일은 그 머리말을 교체합니다. 2.0은 모르는 필드가 있는 파일을 읽지 않습니다. 모든 파일과 받는 세션은 `kein doctor`로 확인합니다.

1.x를 계속 사용하려면 다음을 실행합니다.

```sh
claude plugin marketplace update kein
claude plugin uninstall kein@kein --scope user
claude plugin install kein-legacy@kein --scope user
```

스킬은 `/kein-legacy:<이름>`으로 부르고, [1.x의 문서](../../plugins/kein-legacy/docs/README.md)는 플러그인과 함께 있습니다. 한 저장소에서는 둘 중 하나만 켜 두세요. 이미 `for:` 머리말을 넣었다면 지우세요. 1.x는 이 머리말이 있는 파일을 읽지 않습니다.

## 제거

선택 항목을 설정했다면 `/kein:setup remove`를 먼저 실행합니다. 찾은 것을 보여 주고, 선택한 것만 지웁니다. 그다음 플러그인을 제거합니다.

```sh
claude plugin uninstall kein@kein --scope user
```

설치할 때와 같은 스코프를 적습니다. 이미 열려 있던 세션은 제거한 훅을 계속 실행하려고 할 수 있으므로, 세션을 새로 여세요.

직접 작성한 파일은 남습니다. `.agents/kein/`의 역할과 지침, `~/.agents/kein/`의 개인 지침, `.git/kein/`의 기록이며, 필요 없으면 직접 지웁니다. `claude plugin marketplace remove kein`은 마켓플레이스 등록을 지웁니다. `kein-legacy`와 `kein-findings`도 이 마켓플레이스에서 설치합니다.
