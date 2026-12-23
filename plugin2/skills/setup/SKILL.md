---
name: setup
description: 이 컴퓨터와 저장소에서 kein2를 사용할 수 있게 설정하거나, 설정 상태를 확인하거나, 되돌린다.
argument-hint: "[status | remove]"
disable-model-invocation: true
---

# kein2 설정하기

상태를 먼저 확인해 보여 주고, 없는 것만 설정한다. **개인 설정, 셸 파일, 저장소의 파일은 바꿀 내용을 보여 주고 승인받은 뒤에 수정한다.** `status`이면 확인만 한다.

kein2가 꺼진 저장소에는 이 스킬도 없다. 처음 설정하거나 새 저장소에서 켤 때는 `claude --plugin-dir <플러그인>`으로 연 세션에서 실행한다. 설정을 마치면 사용자에게도 이 방법을 알린다.

`<플러그인>`은 `${CLAUDE_PLUGIN_ROOT}`의 실제 경로다. 버전이 바뀔 때마다 경로가 달라지는 캐시 폴더에 있으면 연결하지 않고 사용자에게 알린다.

수정하는 항목마다 원래 값을 `~/.claude/kein2-setup.json`에 남긴다. 없던 항목은 `null`로 적는다. 되돌릴 때 이 값만 사용한다. 파일 전체를 복원하면 그 사이에 저장된 다른 설정이 사라진다.

## 컴퓨터

순서대로 한다. 1을 건너뛰면 연결하는 순간 모든 저장소에서 켜진다.

1. `~/.claude/settings.json`의 `enabledPlugins`에 `"kein2@skills-dir": false`를 넣는다.
2. `<플러그인>`을 `~/.claude/skills/kein2`에 심볼릭 링크로 연결한다.
3. 셸에서 `kw`를 실행할 수 있게 한다. 이미 PATH에 있는 `~/.local/bin` 같은 개인 폴더에 `<플러그인>/bin/kw`를 링크한다. 그런 폴더가 없을 때만 셸 설정 파일에 PATH를 추가한다. 같은 이름의 다른 명령이 있으면 덮어쓰지 않고 알린다.
4. `~/.agents/kein/prompts/`의 개인 규칙을 확인한다.
   - `lead.md`는 2.0도 읽는다. `ocs`처럼 1.x에만 있는 것을 가리키는 줄을 알린다.
   - 띄운 세션은 `lead.md`를 읽지 않는다. 사용자와 대화하는 언어처럼 그 세션에도 필요한 규칙을 `member.md`에 두는 안을 보여 준다.
   - 1.x의 `worker.md`는 읽지 않는다. 필요한 내용을 `subagent.md`로 복사하는 안을 보여 준다.

## 저장소

1. **주 체크아웃의** `.claude/settings.local.json`을 수정한다. `git worktree list`의 첫 줄이 주 체크아웃이다. 다른 워크트리에 만든 파일은 읽히지 않고, 주 체크아웃의 설정은 모든 워크트리에 적용된다. 그래서 모든 워크트리에서 1.x로 진행 중인 일이 없는지 먼저 확인한다.
2. `enabledPlugins`에 `"kein2@skills-dir": true`와 `"kein@skills-dir": false`를 넣는다. 둘을 함께 켜면 훅과 지침이 두 번 들어간다. 이 파일을 git이 무시하지 않으면 `.git/info/exclude`에 추가한다.
3. 도구나 규칙이 다른 일이 있으면 `.agents/kein/roles/`에 역할을 만든다. 두 개 정도로 시작한다. 형식은 [role.md](role.md)에 있다.
4. 역할에 나눠 줄 MCP 서버를 `.agents/kein/mcp.json`에 등록한다. `.mcp.json`과 같은 형식이고, 비밀 값은 `${환경변수}`로 적는다. 역할 세션에는 여기에 등록하고 역할에 적은 서버만 연결된다. 루트 `.mcp.json`, 개인 설정, 플러그인의 서버는 역할 세션에 연결되지 않고, 루트 `.mcp.json`에서 지운 서버는 lead도 사용할 수 없다. 무엇을 옮길지 사용자와 정한다.
5. 루트 `CLAUDE.md`가 다른 파일을 가져오면 하위 폴더에서 시작한 세션이 승인 창에서 멈춘다. `@AGENTS.md` 한 줄뿐이면 지우는 안을 보여 준다. Claude Code 2.1.277부터, 작업 폴더와 그 위에 `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`가 하나도 없을 때만 `AGENTS.md`를 직접 읽는다. 조건을 확인하고, 지운 뒤 새 세션에서 `/memory`로 읽히는지 본다. 읽히지 않으면 파일을 되돌린다.

`AGENTS.md`의 규칙을 역할로 옮기는 일은 `kein2:rules`로 한다.

## 확인하기

- 이 저장소에서 `claude plugin list`에 kein2가 켜져 있고 1.x가 꺼져 있는지, 다른 저장소에서는 kein2가 꺼져 있는지 본다.
- `kw open`이 역할을 보여 주는지, `kw open <역할> --here --print`에 의도한 MCP와 스킬이 나오는지 본다.
- 사용자에게 새 세션을 열어 달라고 한다. 이미 열린 세션에는 일부만 적용될 수 있다.

## 되돌리기

순서를 지킨다. 훅이 링크를 거쳐 실행되므로, 링크를 먼저 지우면 kein2가 켜진 모든 세션에서 Bash와 파일 수정이 막힌다.

1. 저장소의 `enabledPlugins`를 기록해 둔 원래 값으로 돌린다. 컴퓨터에서도 지울 때는 kein2를 켠 모든 저장소에서 한다.
2. 컴퓨터에서도 지울 때는 kein2로 열린 다른 세션을 닫아 달라고 하고, 두 링크를 지우는 명령을 사용자에게 알려 준다. 이 세션도 kein2로 열려 있으면 직접 지우지 않는다.
3. 개인 설정의 `"kein2@skills-dir": false`는 그대로 둔다.

`roles/`, `mcp.json`, 개인 규칙은 사용자의 것이므로 지우지 않는다.
