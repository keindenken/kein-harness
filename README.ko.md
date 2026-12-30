# kein-harness

**가벼운 Claude Code 하네스입니다.** 모델이 혼자 하면 자주 틀리는 일을 돕는 스킬, 역할을 가진 세션, 되돌릴 수 없는 실수만 막는 훅으로 이루어져 있습니다.

[English](README.md) | **한국어**

> [!NOTE]
> 베타 단계인 2.0을 설명합니다. 지침과 명령의 출력은 영어이고, 대화와 문서는 사용자의 언어로 합니다. 이전 버전은 `kein-legacy`라는 이름으로 남아 있습니다. [1.x를 쓰고 있었다면](#1x를-쓰고-있었다면)을 참고하세요.

## 설치

```sh
claude plugin marketplace add keindenken/kein-harness
claude plugin install kein@kein --scope user
```

macOS나 Linux에서 `python3` 3.9 이상이 필요합니다. Windows에서는 WSL 안에서 동작합니다. 새 세션에서 `/kein:setup`을 부르면 터미널용 `kein` 명령, 상태줄, 개인 지침, 역할, MCP 서버처럼 선택해서 갖출 것을 설정합니다. 그 밖에 꼭 해야 하는 설정은 없습니다.

## 스킬

작고 분명한 일은 평소처럼 요청하면 됩니다. 아래 상황에 맞으면 스킬을 부르거나, 말로 설명하면 Claude가 맞는 스킬을 엽니다. 순서를 강제하지 않습니다.

| 상황 | 스킬 |
| :--- | :--- |
| 무엇을 만들지 아직 흐릿하다 | `/kein:interview` |
| 만들 것은 분명하지만 한 번에 병합하기에 크다 | `/kein:plan` |
| 할 일 하나가 정해졌고 틀리면 영향이 크다 | `/kein:work` |
| 고장인데 원인이 보이지 않는다 | `/kein:diagnose` |
| 앱을 확인할 때마다 실행 방법을 새로 찾는다 | `/kein:verify` |
| 다른 세션에 맡기고 싶다 | `/kein:open` |
| `AGENTS.md`가 너무 길거나 지켜지지 않는다 | `/kein:rules` |
| 선택 항목을 설정하거나 확인하거나 지운다 | `/kein:setup` |
| 이 플러그인이 어떻게 동작하는지 궁금하다 | `/kein:guide` |

`work`는 완료 기준을 정하고, 구현하고, 기준마다 명령으로 확인한 뒤, 구현한 이유를 모르는 에이전트에게 변경 전체를 리뷰받습니다.

## 역할을 가진 세션

디자인과 백엔드는 필요한 도구와 규칙이 다릅니다. 각각을 `.agents/kein/roles/<이름>.md`에 역할로 적어 둡니다.

```markdown
---
description: 화면을 만들고 다듬는다
cwd: apps/web
write: apps/web, docs/design
mcp: figma, chrome-devtools
---

좁은 폭과 넓은 폭에서 확인하면 완료다. API는 바꾸지 않고 필요한 것을 알린다.
```

`kein open design "로그인 화면의 오류 문구 다듬기"`를 실행하면 그 폴더에서, 적어 둔 MCP 서버와 규칙만 가진 별도의 세션이 시작됩니다. [Orca](https://github.com/stablyai/orca)가 있으면 새 탭에서 열리고, 없으면 실행할 명령을 출력합니다.

여러 세션이 함께 지키는 규칙은 저장소의 `.agents/kein/prompts/`에, 모든 저장소에 적용할 규칙은 `~/.agents/kein/prompts/`에 둡니다. 파일 맨 위의 `for: lead, design`이 누가 받을지를 정합니다.

## 훅이 막는 것

- 서브에이전트가 함께 쓰는 체크아웃의 git 상태를 바꾸는 것
- 역할 세션이 `write`에 적힌 폴더 밖의 파일을 수정하는 것

실수를 막는 장치이고 보안 장치는 아닙니다.

## 함께 있는 플러그인

`kein-findings`는 Claude Code, Codex, Orca, 훅, 서브에이전트가 실제로 어떻게 동작하는지 측정한 기록을 측정한 버전과 함께 담고 있습니다. `claude plugin install kein-findings@kein --scope user`로 설치하고, 자세한 내용은 [Findings](docs/ko/guides/findings.md)에 있습니다.

## 1.x를 쓰고 있었다면

1.x의 이름도 `kein`이었기 때문에, 업데이트하면 새로 작성한 2.0으로 바뀝니다. 1.x를 계속 쓰려면 이렇게 합니다.

```sh
claude plugin uninstall kein@kein --scope user
claude plugin install kein-legacy@kein --scope user
```

스킬은 `/kein-legacy:<이름>`으로 부릅니다. [docs/](docs/README.md)의 문서는 1.x를 설명합니다.

2.0으로 옮기면 첫 세션이 1.x에서 남은 설정을 알려 주고, `/kein:setup`이 정리를 돕습니다. 동작이 달라지는 것은 지침 파일입니다. `.agents/kein/prompts/`와 `~/.agents/kein/prompts/`의 파일에 `for:`를 적습니다. 2.0은 `for:`가 없는 파일을 이름과 상관없이 lead와 모든 역할 세션에 줍니다. `lead.md`에는 `for: lead`, `worker.md`에는 `for: subagent`를 적으면 됩니다.

## 라이선스

[MIT](LICENSE)
