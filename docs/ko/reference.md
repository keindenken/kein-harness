# 레퍼런스

[English](../en/reference.md) | **한국어**

역할 파일의 필드, `kein` 명령, 설정, kein이 읽고 쓰는 파일을 정리했습니다.

## 역할 파일

역할은 `.agents/kein/roles/<이름>.md` 파일입니다. `---` 줄 사이에 머리말을 적고, 그 아래에 이 역할의 지침을 적습니다. `lead`, `member`, `subagent`는 역할 이름으로 사용할 수 없습니다. 모든 필드는 생략할 수 있고, 목록에 없는 필드는 오류가 됩니다. 경로는 `cwd`를 적었어도 저장소 루트를 기준으로 합니다. 값이 여럿이면 쉼표로 구분합니다.

| 필드 | 의미 | 생략하면 |
| :--- | :--- | :--- |
| `description` | lead가 역할을 선택할 때 읽는 설명 | 비어 있음 |
| `cwd` | 세션이 시작하는 폴더 | 저장소 루트 |
| `write` | 편집 도구로 수정할 수 있는 경로. `*`와 `**`를 사용할 수 있음 | 제한 없음 |
| `mcp` | `.agents/kein/mcp.json`에 등록된 서버. 다른 서버는 연결되지 않음 | 없음 |
| `skills` | 평소에는 꺼 두고 이 역할에서만 켤 스킬. `~/.claude/skills`와 저장소의 `.claude/skills`에 있는 것만 가능 | 지금 설정 |
| `model`, `effort` | 이 역할의 모델과 effort | Claude Code의 기본값 |
| `worktree` | `yes`이면 역할을 시작할 때 `--worktree <브랜치>`나 `--here`가 필요함 | `no` |

## 지침 파일

`~/.agents/kein/prompts/`와 `.agents/kein/prompts/`의 Markdown 파일입니다. 머리말에는 `for` 하나만 적을 수 있고, 값은 `lead`, `member`, `subagent`, 역할 이름입니다. `for`가 없으면 lead와 모든 member가 받습니다.

세션은 플러그인의 지침, 개인 파일, 저장소의 파일, member이면 역할의 본문을 이 순서로 받습니다. `/clear` 뒤와 대화가 요약된 뒤에도 다시 받습니다.

## kein 명령

Claude Code의 Bash에서 바로 실행됩니다. 사용자의 터미널에서는 `/kein:setup`으로 추가할 수 있습니다. 모든 옵션은 `kein <명령> --help`로 확인합니다.

직접 실행하면 유용한 명령은 세 가지입니다.

| 명령 | 하는 일 |
| :--- | :--- |
| `kein open [역할] [할 일]` | 세션을 시작함. 인자가 없으면 역할과 시작한 세션을 출력함 |
| `kein status` | 이 작업 트리에서 하는 일의 목표, 검사, 리뷰를 요약함. PR 본문으로 사용할 수 있음 |
| `kein doctor` | 설정된 것, 누가 어떤 지침을 받는지, 1.x에서 남은 것을 출력함. 역할은 목록만 출력하고, 내용은 `kein open <역할> --print`로 확인함 |

`kein open`의 옵션입니다.

| 옵션 | 의미 |
| :--- | :--- |
| `--name <이름>` | 세션과 탭의 이름 |
| `--worktree <브랜치>` | 이 브랜치의 작업 트리에서 시작함. 없으면 만듦 |
| `--base <브랜치>` | 새 작업 트리를 이 브랜치에서 시작함 |
| `--here` | 역할이 작업 트리를 요구해도 지금 체크아웃에서 시작함 |
| `--in <폴더>` | 역할의 `cwd` 대신 이 폴더에서 시작함. `cwd` 안의 `write` 경로도 함께 옮겨짐 |
| `--issue <번호>` | 새 작업 트리에 GitHub 이슈를 연결함. Orca가 있어야 함 |
| `--mcp`, `--skills` | 이번에만 서버나 스킬을 추가함 |
| `--model`, `--effort` | 이번에만 사용할 모델과 effort |
| `--no-lead` | 이 세션을 시작시킨 lead가 아니라 사용자에게 보고함 |
| `--print` | 시작하지 않고 설정만 출력함 |
| `--resume [이름]` | 시작했던 세션을 역할의 설정으로 이어 감. 이름이 없으면 목록을 출력함 |
| `--forget <이름>` | 멈춘 세션을 목록에서 지움. 대화는 Claude Code에 남음 |

나머지는 `work`가 기록을 남길 때 사용합니다.

| 명령 | 기록하는 것 |
| :--- | :--- |
| `kein start` | 목표, 완료 기준, 건드리지 않을 것 |
| `kein task` | 동시에 진행하는 작업과 그 경로 |
| `kein check -- <명령>` | 명령과 통과 여부. 잘못 입력한 명령이나 무관한 실패는 `kein check --set-aside <이유> -- <명령>`으로 제외함 |
| `kein review` | 리뷰의 시작. 아직 통과하지 못한 검사가 있으면 거절함 |
| `kein file` | 리뷰어의 지적 |
| `kein settle` | 지적 하나를 어떻게 처리했는지 |

## 플러그인 설정

`/config`에서 변경하거나 `~/.claude/settings.json`의 `pluginConfigs`에 적습니다.

```json
{ "pluginConfigs": { "kein@kein": { "options": { "hud": true, "usage_log": "~/claude-usage.jsonl" } } } }
```

| 옵션 | 의미 | 기본값 |
| :--- | :--- | :--- |
| `hud` | 상태줄을 표시함. 기존 상태줄이 있으면 그 위에 한 줄을 추가함 | `false` |
| `usage_log` | 5시간 또는 주간 사용량이 오를 때마다 이 파일에 JSON 한 줄을 추가함. 절대 경로나 `~/`로 시작하는 경로만 사용할 수 있음 | 비어 있음: 기록하지 않음 |

## 환경 변수

Claude Code 설정의 `env`나, Claude Code를 실행하는 셸에서 설정합니다.

| 변수 | 효과 |
| :--- | :--- |
| `KEIN_GIT_GUARD=off` | 서브에이전트가 공유 상태를 변경하는 git 명령을 실행할 수 있음. 되돌리는 명령도 포함됨 |
| `KEIN_PROMPTS=1` | 원래 지침을 받지 않는 `claude -p`에도 지침을 넣음. 지침을 시험할 때 사용함 |

## 훅이 막는 것

| 훅 | 막는 것 | 막지 않는 것 |
| :--- | :--- | :--- |
| git 훅 | 서브에이전트가 다른 작업 트리를 포함해 이 저장소에서 실행하는 `commit`, `merge`, `rebase`, `push`, `checkout`, `reset`, `clean`, `stash` 같은 명령 | 조회, `add`, 전환하지 않고 브랜치 만들기, lead와 member의 모든 명령 |
| 쓰기 훅 | member가 역할의 `write` 경로 밖의 파일을 편집 도구로 수정하는 것 | Bash로 파일을 쓰는 것, 이 저장소 밖의 파일 |

두 훅의 메시지는 `Blocked by the kein hook`으로 시작합니다. 이 문구가 없으면 Claude Code의 권한 설정이나 저장소의 git 훅을 확인하세요.

## 파일

| 경로 | 내용 | 커밋할지 |
| :--- | :--- | :--- |
| `.agents/kein/roles/` | 역할 | 커밋함 |
| `.agents/kein/prompts/` | 이 저장소의 지침 | 커밋함 |
| `.agents/kein/mcp.json` | 역할이 사용할 MCP 서버 | 커밋함. 비밀 값은 `${환경_변수}`로 적음 |
| `.agents/kein/requirements/`, `.agents/kein/plans/` | `interview`와 `plan`이 만든 문서. 저장소에 정해진 위치가 있으면 그곳을 사용함 | 선택 |
| `~/.agents/kein/prompts/` | 개인 지침 | 저장소 밖에 있음 |
| `$(git rev-parse --git-common-dir)/kein/` | 작업, 막은 동작, 시작한 세션의 기록 | 커밋되지 않음. `.git` 안에 있음 |
