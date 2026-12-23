# 역할 파일

`.agents/kein/roles/<역할>.md`에 작성한다. 모든 항목은 생략할 수 있고, 경로는 `cwd`를 정했어도 저장소 루트 기준으로 적는다.

```markdown
---
description: 화면 시안과 프로토타입을 만든다
cwd: apps/web
write: apps/web/src/proto, docs/design
mcp: figma, chrome-devtools
skills: design-*
model: opus
effort: medium
worktree: no
---

테스트를 작성하지 않는다. 브라우저에서 화면을 확인하면 완료다.
한 단위가 끝나면 수정한 파일만 골라 지금 브랜치에 커밋한다.
```

| 항목 | 뜻 | 생략하면 |
|---|---|---|
| `description` | lead가 역할을 고를 때 보는 설명 | 빈 설명 |
| `cwd` | 세션이 시작하는 폴더 | 저장소 루트 |
| `write` | 수정할 수 있는 경로. `*`와 `**`를 사용할 수 있다 | 제한하지 않음 |
| `mcp` | `.agents/kein/mcp.json`에 등록한 서버. 여기에 적지 않은 개인 설정과 플러그인의 서버도 빠진다 | 연결하지 않음 |
| `skills` | 전역에서 꺼 둔 스킬 가운데 켤 것. `~/.claude/skills`와 저장소의 `.claude/skills`에 있는 이름만 된다 | 지금 설정 그대로 |
| `model`, `effort` | 이 역할의 모델과 effort | Claude Code의 기본값 |
| `worktree` | `yes`이면 띄울 때 `--worktree <브랜치>`나 `--here`를 적어야 한다 | `no` |

`write`는 파일 수정 도구의 실수를 막는다. Bash로 쓰는 것까지 막지 않는다.

본문에는 도구, 폴더, 테스트, git 가운데 다른 역할과 다른 것만 적는다. 일을 잘하는 방법은 적지 않는다.
