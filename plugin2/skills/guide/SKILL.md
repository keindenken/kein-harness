---
name: guide
description: kein2 자체의 사용법에 답한다. 어떤 스킬을 언제 쓰는지, 하는 일에 따라 MCP나 규칙을 다르게 주는 방법, 개인 지침을 두는 곳, kw가 하는 일, 서브에이전트의 커밋이나 파일 수정이 막히는 이유를 물을 때 사용한다.
argument-hint: "[질문]"
---

# kein2 사용법

아래로 답할 수 없으면 플러그인의 파일을 읽고 답한다. 플러그인 폴더는 `${CLAUDE_PLUGIN_ROOT}`이고, `kw`의 옵션은 `kw --help`와 `kw <명령> --help`, 지금 설정 상태는 `kw doctor`에 나온다.

## 하려는 일에 맞는 것

| 하려는 일 | 사용할 것 |
|---|---|
| 작고 분명한 수정 | 그냥 요청한다 |
| 무엇을 만들지 아직 모호하다 | `/kein2:interview` |
| 여러 이슈로 나눌 큰 일, 계획만 필요한 일 | `/kein2:plan` |
| 이슈나 계획 하나를 구현, 검증, 리뷰까지 | `/kein2:work` |
| 원인을 모르는 고장, 간헐적인 실패, 느려짐 | `/kein2:diagnose` |
| 앱을 띄워 확인하는 방법을 저장소에 남기기 | `/kein2:verify` |
| 다른 세션에 맡기거나 이어 가게 하기 | `/kein2:open` |
| 어떤 일을 할 때만 특정 MCP, 스킬, 규칙을 쓰기 | 역할을 만들고 `kw open <역할>`로 띄운다. 역할에 적은 MCP만 연결되고 나머지는 빠진다 |
| 에이전트의 규칙 파일을 쓰거나 줄이기 | `/kein2:rules` |
| 셸의 `kw`, 개인 지침, 역할 설정 | `/kein2:setup`. 사용자만 시작할 수 있다 |

보통은 이름을 부르지 않아도 요청에 맞는 스킬을 사용한다.

## 파일의 위치

- **지침:** 플러그인의 `prompts/`, 개인의 `~/.agents/kein/prompts/`, 저장소의 `.agents/kein/prompts/` 순서로 이어 붙는다. `lead.md`는 사용자가 연 세션, `member.md`는 `kw open`으로 띄운 세션, `subagent.md`는 서브에이전트가 읽는다. 바꾼 내용은 새 세션, `/clear`, compaction 뒤에 적용된다.
- **역할:** 저장소의 `.agents/kein/roles/<역할>.md`. 형식은 플러그인의 `skills/setup/role.md`에 있다. 역할에 줄 MCP 서버는 `.agents/kein/mcp.json`에 등록한다.
- **문서:** 요구사항은 `.agents/kein/requirements/`, 계획은 `.agents/kein/plans/`. 저장소에 정한 곳이 있으면 그곳을 쓴다.
- **기록:** `$(git rev-parse --git-common-dir)/kein2/`. 작업마다 검증과 리뷰의 기록이 있고, `members/`에 띄운 세션, `refusals.jsonl`에 막은 일이 있다. 커밋되지 않는다.

## 막혔을 때

- **서브에이전트의 git이 막힘:** 함께 쓰는 작업 트리를 망가뜨릴 수 있는 명령만 막는다. 끄려면 `KEIN2_GIT_GUARD=off`를 설정의 `env`에 넣는다.
- **파일 수정이 막힘:** 역할의 `write`에 없는 경로다. 역할 파일을 고치고 `kw open --resume <이름>`으로 다시 띄우면 적용된다. 시작 폴더(`cwd`)를 바꾼 것만은 새로 띄워야 적용된다.
- **`kw review`가 막힘:** 실패했거나 끝나지 않은 검증이 있거나, 비교할 변경이 없다. 출력에 해결 방법이 나온다.
- **되살아난 세션에 도구가 없음:** MCP와 스킬은 띄울 때만 정해진다. `kw open --resume <이름>`으로 다시 띄운다.
