---
name: guide
description: kein2 플러그인 자체의 사용법, 설정, 동작에 답한다. 어떤 스킬을 쓸지, 지침이나 역할을 어디에 둘지, kw가 무엇을 하는지, 이 플러그인의 훅이 왜 막았는지 물을 때 사용한다.
argument-hint: "[질문]"
---

# kein2 사용법

**이 글만 보고 답하지 않는다.** 아래에서 관련된 파일을 찾아 읽고, 사용자의 저장소와 설정의 지금 상태를 확인한 뒤 답한다. 없는 기능이면 없다고 말하고 가능한 방법을 알려 준다. 플러그인 폴더는 `${CLAUDE_PLUGIN_ROOT}`다.

| 알고 싶은 것 | 읽을 곳 |
|---|---|
| 지금 무엇이 설정되어 있는지 | `kw doctor`, `kw open`, `kw status` |
| `kw`의 명령과 옵션 | `kw --help`, `kw <명령> --help`, 동작은 `bin/kw` |
| 스킬이 하는 일과 언제 쓰는지 | `skills/<이름>/SKILL.md` |
| 세션이 받는 지침과 이어 붙는 순서, 언제 다시 들어가는지 | `hooks/prompts.py`, `prompts/` |
| 역할과 역할용 MCP의 형식 | `skills/setup/role.md`, 세션을 띄우고 되살리는 동작은 `lib/opening.py` |
| 서브에이전트의 git이나 파일 수정이 막히는 조건과 끄는 방법 | `hooks/git_guard.py`, `hooks/write_guard.py` |
| 설치, 개인 설정, 지우기와 남는 파일 | `skills/setup/SKILL.md` |

기록은 저장소마다 `$(git rev-parse --git-common-dir)/kein2/`에 있고 커밋되지 않는다.

무엇을 쓸지 물으면 하려는 일에 맞는 것 하나를 먼저 권한다. 작고 분명한 일은 스킬 없이 그냥 요청하면 된다. 무엇을 만들지 모호하면 `interview`, 여러 이슈로 나눌 일이면 `plan`, 정해진 일 하나를 끝까지 할 때는 `work`다.
