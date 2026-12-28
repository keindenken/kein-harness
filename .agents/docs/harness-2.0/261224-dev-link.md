# 개발 중인 kein을 이 컴퓨터에서 켜기

`plugins/kein/`을 배포하지 않고 실제 저장소에서 사용할 때의 절차다. 하네스를 개발하는 사람에게만 필요하므로 플러그인의 `setup` 스킬에는 넣지 않는다. 개인 설정과 저장소 설정은 오너에게 바꿀 내용을 보여 주고 확인받은 뒤 수정한다.

## 켜기

순서를 지킨다. 1을 건너뛰면 연결하는 순간 모든 저장소에서 켜진다.

1. `~/.claude/settings.json`의 `enabledPlugins`에 `"kein@skills-dir": false`를 넣는다.
2. `plugins/kein/`을 `~/.claude/skills/kein`에 심볼릭 링크로 연결한다.
3. 사용할 저장소의 **주 체크아웃**에 있는 `.claude/settings.local.json`에 `"kein@skills-dir": true`를 넣는다. 1.x를 켜 둔 저장소면 `"kein-legacy@skills-dir"`는 `false`로 한다. 둘을 함께 켜면 lead 지침이 겹친다.

주 체크아웃은 `git worktree list`의 첫 줄이다. 연결된 워크트리에 만든 `settings.local.json`은 읽히지 않고, 주 체크아웃의 설정은 모든 워크트리에 적용된다. 그래서 모든 워크트리에서 1.x로 진행 중인 런이 없어야 한다.

셸에서 `kein`을 사용하려면 `setup` 스킬의 `kein-launcher`를 복사하고 `SOURCE`에 `plugins/kein/`의 경로를 적는다.

1.x의 `prompts/`를 그대로 두면 2.0에서는 모든 파일이 lead와 팀원에게 들어간다. `lead.md`에는 `for: lead`, `worker.md`에는 `for: subagent`를 적고, `ocs`를 가리키는 줄을 확인한다. 1.x는 `for`가 있는 파일을 건너뛴다.

## 끄기

훅이 링크를 거쳐 실행된다. 링크를 먼저 지우면 PreToolUse 훅이 종료 코드 2로 끝나, kein이 켜진 모든 세션에서 Bash와 파일 수정이 막힌다.

1. 저장소에 넣은 값을 원래대로 돌린다. 파일 전체를 복원하지 않는다. 그 사이 저장된 권한이 사라진다.
2. kein으로 열린 세션을 모두 닫고 링크를 지운다.
3. 개인 설정의 `false`는 그대로 둔다.
