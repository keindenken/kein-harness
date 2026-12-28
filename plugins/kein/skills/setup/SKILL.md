---
name: setup
description: kein을 설치한 뒤 필요한 것을 갖춘다. 셸에서 kein 실행하기, 상태줄, 문서 조회와 웹 검색 MCP, 모든 저장소에 적용할 개인 지침, 저장소의 역할을 설정하거나, 1.x에서 남은 설정을 정리하거나, 상태를 확인하거나, 지운다.
argument-hint: "[status | remove]"
disable-model-invocation: true
allowed-tools: Bash(kein doctor), Bash(echo *)
---

# kein 설정하기

모두 선택 사항이다. 플러그인은 설치하면 바로 동작한다. 아래 상태를 사용자에게 보여 주고, 없는 것 가운데 무엇을 할지 한 번에 묻는다. `status`이면 확인만 한다.

홈 폴더와 저장소의 파일은 바꿀 내용을 보여 주고 승인받은 뒤에 수정한다. 이미 있는 파일은 덮어쓰지 않는다.

```!
kein doctor || echo "kein을 실행하지 못했다. python3 3.9 이상이 필요하다."
```

`python3`이 3.9보다 낮으면 훅과 `kein`이 동작하지 않으므로 먼저 해결할 방법을 알린다.

## 1.x에서 옮기기

위 상태에 `1.x에서 남은 것`이 있으면 다른 설정보다 먼저 정리할지 묻는다. 찾은 것과 할 일을 한 번에 보여 주고 승인받는다. 다른 저장소에서 1.x(`kein-legacy`)를 계속 쓴다고 하면 저장소의 파일만 정리한다.

- **개인 지침과 저장소 지침의 `lead.md`, `worker.md`:** 맨 위에 머리말을 넣는다. `lead.md`는 `for: lead`, `worker.md`는 `for: subagent`다. 1.x에서 worker는 서브에이전트였다. 내용에서 `ocs`나 1.x의 스킬(`execute`, `ralplan` 등)을 가리키는 줄은 2.0에 없으므로, 지우거나 바꿀 안을 보여 준다. 1.x는 `for`가 있는 파일을 읽지 않는다.
- **상태줄:** `~/.claude/kein/onboard/`를 먼저 지우고 `~/.claude/kein/hud.json`을 지운다. Orca의 `claude-statusline.sh`에 블록이 있으면 `# >>> kein hud wrapper`부터 `# <<< kein hud wrapper end`까지의 줄만 뺀다. 나머지는 Orca의 것이다. 상태줄을 계속 쓰고 싶으면 아래 "상태줄"로 켠다.
- **규칙 링크:** 링크만 지운다. 가리키는 파일은 건드리지 않는다.

`~/.claude/kein/`의 다른 파일은 1.x가 남긴 작업 기록일 수 있다. 무엇이 있는지 보여 주고 따로 확인받는다. 저장소의 `AGENTS.md`와 역할 파일에 `ocs`나 1.x의 스킬 이름이 있는지도 찾아 알린다.

끝나면 `kein doctor`를 다시 실행해 남은 것이 없는지 확인한다.

## 셸에서 kein 실행하기

Claude Code 안에서는 이미 실행된다. 사용자가 터미널에서 직접 `kein open`을 입력하고 싶을 때만 필요하다.

[scripts/kein-launcher](scripts/kein-launcher)를 PATH에 있는 개인 폴더(`~/.local/bin` 등)에 `kein`으로 복사한다. 플러그인 안의 `kein`을 직접 링크하지 않는다. 업데이트하면 폴더가 바뀌어 끊어진다. marketplace로 설치하지 않았으면 복사한 파일의 `SOURCE`에 플러그인 폴더의 실제 경로를 적는다.

PATH에 개인 폴더가 없으면 하나를 추가하는 안을 보여 준다. `kein`이라는 다른 명령이 이미 있으면 덮어쓰지 않고 알린다.

## 상태줄

모델과 effort, 폴더와 브랜치, 컨텍스트, 5시간과 주간 사용량을 터미널의 상태줄에 보여 줄 수 있다. 기본은 꺼져 있다. 이미 쓰는 상태줄이 있으면 지우지 않고 그 위에 한 줄을 더한다. 터미널 앱이 `statusLine` 설정을 가져가는 환경에서도 보인다.

켜려면 `/config`에서 kein의 "상태줄"을 켜라고 알리거나, 승인받고 `~/.claude/settings.json`의 `pluginConfigs`에 넣는다. 열쇠는 `claude plugin list`에 나온 플러그인의 전체 이름이다.

```json
{ "pluginConfigs": { "kein@<marketplace>": { "options": { "hud": true } } } }
```

사용량의 변화를 남기고 싶어 하면 `usage_log`에 파일 경로를 적는다. 오를 때마다 JSON 한 줄이 추가된다. Claude Code가 플러그인의 모듈을 지원하지 않는 버전이면 둘 다 아무 일도 하지 않는다.

## 문서 조회와 웹 검색 MCP

플러그인은 MCP 서버를 넣지 않는다. 다음 두 서버는 코드 작업에서 자주 쓰이므로, 무엇인지 설명하고 설치할지 묻는다. `claude mcp list`에 이미 있거나 같은 일을 하는 서버가 있으면 묻지 않는다.

- **context7:** 라이브러리와 프레임워크의 최신 문서를 찾는다. 모델이 배운 뒤에 바뀐 API를 다룰 때 쓸모 있다.
- **exa:** 웹을 검색하고 페이지의 본문을 읽는다. Claude Code의 기본 웹 검색으로 충분하면 필요 없다.

둘 다 외부 서비스라 검색어가 그 회사로 전송되고, 많이 쓰면 계정이나 요금이 필요할 수 있다고 알린다. 사용자가 고른 것만 등록한다.

```sh
claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp
claude mcp add --scope user --transport http exa "https://mcp.exa.ai/mcp?tools=web_search_exa,web_fetch_exa"
```

역할 세션에는 개인 설정의 서버가 연결되지 않는다. 필요한 역할이 있으면 아래의 `mcp.json`에도 등록한다.

## 개인 지침

`~/.agents/kein/prompts/`의 파일은 모든 저장소에서 플러그인의 지침 뒤에 추가된다. `claude -p`처럼 스크립트가 읽는 세션에는 들어가지 않는다. 저장소의 `.agents/kein/prompts/`에 두면 그 저장소에만 적용된다. 파일 이름은 내용에 맞게 자유롭게 정하고, 받을 세션을 머리말의 `for`에 적는다.

```markdown
---
for: lead, member
---
존댓말로 답한다.
```

| `for`에 적는 말 | 받는 세션 |
|---|---|
| `lead` | 사용자가 직접 연 세션 |
| `member` | `kein open`으로 띄운 모든 세션 |
| 역할 이름 | 그 역할로 띄운 세션 |
| `subagent` | 모든 서브에이전트 |

`for`를 생략하면 lead와 모든 팀원이 받는다. 여럿이 받는 규칙을 파일마다 복사하지 않는다.

대화할 언어, 보고 방식, 커밋 습관처럼 어느 저장소에서나 같은 것을 사용자에게 묻고, 답한 것만 적는다. 대화 방식은 lead와 팀원이 모두 받아야 하므로 `for`를 생략한다. 넣을 것이 없으면 만들지 않는다.

## 저장소의 역할

디자인과 개발처럼 도구, 폴더, 테스트, git 방법이 다른 일을 한 저장소에서 할 때만 필요하다.

1. `.agents/kein/roles/<역할>.md`를 만든다. 두 개 정도로 시작한다. 형식은 [role.md](role.md)에 있다.
2. 역할에 나눠 줄 MCP 서버를 `.agents/kein/mcp.json`에 등록한다. `.mcp.json`과 같은 형식이고, 비밀 값은 `${환경변수}`로 적는다. 역할 세션에는 여기에 등록하고 역할에 적은 서버만 연결된다. 루트 `.mcp.json`, 개인 설정, 플러그인의 서버는 연결되지 않는다.
3. 루트 `CLAUDE.md`가 `@`로 다른 파일을 가져오면, 하위 폴더에서 시작한 역할 세션이 처음 한 번 승인 창에서 멈춘다고 알린다.
4. `kein open <역할> --here --print`로 의도한 폴더, MCP, 스킬이 나오는지 확인한다.

루트 지침의 규칙을 역할로 나눠 옮기는 일은 `kein:rules`로 한다.

## 서브에이전트의 git

서브에이전트가 공유하는 작업 트리에서 커밋, 되돌리기 같은 git 명령을 실행하면 훅이 막는다. 커밋까지 맡는 에이전트를 사용하는 저장소면 `.claude/settings.json`의 `env`에 `"KEIN_GIT_GUARD": "off"`를 넣어 끌 수 있다고 알린다. 이 파일은 저장소를 쓰는 모두에게 적용되고, 되돌리기 같은 명령도 함께 풀린다.

## 지우기

`remove`이면 이 스킬로 만들 수 있는 것을 찾아 보여 주고, 사용자가 고른 것만 지운다.

- **`kein`:** 파일에 `kein launcher`라고 적힌 것만 지운다.
- **상태줄:** `pluginConfigs`에서 이 플러그인의 항목을 지운다. `usage_log`로 남긴 파일은 사용자의 기록이므로 따로 확인받는다.
- **context7, exa:** `claude mcp remove --scope user <이름>`으로 지운다. 이 스킬이 아니라 사용자가 등록했을 수 있으므로 확인받는다.
- **개인 지침, 역할, `mcp.json`:** 사용자가 작성한 내용이므로 내용을 보여 주고 따로 확인받는다.
- **`KEIN_GIT_GUARD`:** 설정의 `env`에 넣었으면 그 줄만 지운다.
- **작업 기록:** 저장소마다 `$(git rev-parse --git-common-dir)/kein/`에 있다. 띄운 세션의 할 일과 검증 기록이 들어 있다.

플러그인 자체는 사용자가 `/plugin`에서 지운다. 열린 세션에서는 훅이 실패할 수 있으므로, 지운 뒤 세션을 새로 열라고 알린다.
