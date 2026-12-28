# 역할 파일

`.agents/kein/roles/<역할>.md`에 작성한다. 모든 항목은 생략할 수 있고, 경로는 `cwd`를 정했어도 저장소 루트 기준으로 적는다.

```markdown
---
description: 화면과 사용 흐름을 만들고 다듬는다
cwd: apps/web
write: apps/web, docs/design
mcp: chrome-devtools
---

화면을 좁은 폭과 넓은 폭에서 확인하면 완료다. API를 바꿔야 하면 직접 고치지 않고 필요한 내용을 알린다.
```

```markdown
---
description: 서버와 API를 구현하고 고친다
write: services, packages
mcp: postgres
model: opus
effort: medium
worktree: yes
---

바꾼 동작의 테스트를 함께 고치고, PR로 병합한다.
```

| 항목 | 뜻 | 생략하면 |
|---|---|---|
| `description` | lead가 역할을 고를 때 보는 설명 | 빈 설명 |
| `cwd` | 세션이 시작하는 폴더 | 저장소 루트 |
| `write` | 수정할 수 있는 경로. `*`와 `**`를 사용할 수 있다 | 제한하지 않음 |
| `mcp` | `.agents/kein/mcp.json`에 등록한 서버. 여기에 적지 않은 개인 설정과 플러그인의 서버도 빠진다 | 연결하지 않음 |
| `skills` | 평소에 꺼 둔 스킬이 있을 때, 그 가운데 이 역할에서 켤 것. `~/.claude/skills`와 저장소의 `.claude/skills`에 있는 이름만 된다 | 지금 설정 그대로 |
| `model`, `effort` | 이 역할의 모델과 effort | Claude Code의 기본값 |
| `worktree` | `yes`이면 띄울 때 `--worktree <브랜치>`나 `--here`를 적어야 한다 | `no` |

`write`는 파일 수정 도구의 실수를 막는다. Bash로 쓰는 것까지 막지 않는다.

본문에는 도구, 폴더, 테스트, git 가운데 이 역할만의 것을 적는다. 다른 역할이나 lead와 함께 지키는 규칙은 `.agents/kein/prompts/`의 한 파일에 두고 `for: lead, develop`처럼 받을 세션을 적는다. 일을 잘하는 방법은 적지 않는다.
