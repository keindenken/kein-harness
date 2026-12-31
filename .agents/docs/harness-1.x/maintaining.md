# 1.x를 고칠 때 지킬 것

`plugins/kein-legacy/`, `plugins/kein-findings/`, `agents/`와 이를 검사하는 `dev/libexec/`를 고칠 때 읽는다. 2.0(`plugins/kein/`)에는 해당하지 않는다. 2026-12-24에 루트 `AGENTS.md`에서 옮겼다.

## 배포와 명령

- `plugins/kein-legacy/`와 `plugins/kein-findings/`(kein-findings)만 설치된다. 1.x의 문서는 `plugins/kein-legacy/docs/`에 있다. `agents/`, `dev/`, `docs/`, `.agents/`는 배포되지 않는다. 하네스가 실행 중에 쓰는 것은 `plugins/kein-legacy/` 안에, 하네스를 만들고 검사하는 도구는 `dev/`에 둔다.
- `plugins/kein-legacy/bin/`에는 `ocs` 하나만 둔다. 여기 있는 파일은 플러그인이 켜진 모든 프로젝트에서 Bash PATH에 올라간다. 서브커맨드는 `plugins/kein-legacy/libexec/ocs-<name>`으로 만들고, 첫 `#:` 주석 줄이 `ocs help`의 요약이 된다.
- 개발용 명령은 `dev/libexec/<name>`에 두고 `dev/kein-dev <name>`으로 부른다. `ocs`에서 `dev/`를 참조하지 않는다.

## 에이전트 역할

- 역할은 frontmatter까지 `agents/<role>.md` 한 파일에서 고친다. `plugins/kein-legacy/agents/`와 `plugins/kein-legacy/agents.json`은 렌더 결과이므로 직접 고치지 않는다.
- 고친 뒤에는 `dev/kein-dev render-agents`로 다시 렌더하고 `dev/kein-dev check-agents`로 드리프트가 없는지 확인한다.
- 프롬프트 산문에 모델 이름을 쓰지 않는다. 모델은 frontmatter의 `tier`가 정한다.
- 티어가 가리키는 모델과 effort, 역할별 effort는 역할 파일이 아니라 `plugins/kein-legacy/libexec/lib/tiers.sh`에 있다.

## 런과 보고서

- 런 상태와 작업 산출물은 `ocs state-dir`이 가리키는 `.agents/kein/` 아래에 둔다. `runs/`는 임시이고, `requirements/`, `plans/`, `handoff/`는 남기는 기록이다.
- `.agents/kein/reports/`에는 `ocs team`이 워커 런마다 남기는 `<run_name>.md`와, 다른 프로젝트의 세션이 하네스에 남기는 `YYMMDD-<slug>.md` 보고서가 하나씩 쌓인다. 보고서가 문제를 일으키면(이 체크아웃에서 실행 중인 런의 fingerprint가 움직이거나 `git status`가 더러워지면) 이 디렉터리를 `.gitignore`에 넣는다.

## 스킬 개선

- 규칙을 더하거나 뺄지는 `/kein-legacy:deliberate`로 판단한다. 이 스킬은 편집은 하지 않는다.
- eval은 `dev/kein-dev eval --case <name>`으로 돌리고, 케이스는 `dev/eval/cases/`에 있다.
- eval 실행 디렉터리는 허브의 `../eval/`에 생긴다. 리포 밖이어야 이 파일이 arm에 들어가지 않기 때문이다. 허브나 그 상위에 CLAUDE.md가 생기면 eval이 실행을 거부한다.

## 명령

```sh
ocs help                                         # 에이전트가 작업 중에 쓰는 CLI
dev/kein-dev help                                # 하네스 개발용 명령
claude plugin validate plugin                    # 플러그인 매니페스트 검사
claude plugin validate plugins/kein-findings           # kein-findings 매니페스트 검사
dev/kein-dev check-findings                      # findings 검사기와 kein-findings 트리 검사
dev/kein-dev check-kein                            # plugin2의 kein 명령과 훅 검사
```

매니페스트 검사에는 `--strict`를 붙이지 않는다. `--strict`가 경고를 오류로 올리는데, 그 경고는 claude.ai 게시 요건(`bin/`의 파일, 아이콘, 개인정보 처리방침 URL)이고 이 플러그인은 `ocs`를 일부러 `bin/`에 두므로 어느 트리에서나 실패한다. `ocs`가 `bin/`을 떠나면 다시 붙인다.

CI는 1.x의 `check-*`를 돌리지 않는다. 1.x를 고쳤으면 고친 곳에 해당하는 검사를 직접 돌린다. `check-execute-state`는 Ubuntu에서 실패하고 macOS에서 통과하는 상태로 남아 있다.

`dev/libexec/`의 검사를 고치는 동안에는 고친 섹션만 `--only`로 돌리고, 전체 실행은 끝에 한 번만 한다. 섹션마다 전체를 RED와 GREEN으로 돌리면 한 라운드가 전체 실행 수십 번이 된다. mutation으로 RED를 증명하는 것은 리뷰가 BLOCK으로 지목한 케이스만 하고, `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/<check> --only <section>`으로 직접 부른다. `dev/kein-dev`는 `KEIN_ROOT`를 덮어쓰므로 그것으로 돌린 mutation은 진짜 플러그인을 검사한다.

버전을 올릴 때는 `bump-version` 스킬로 `plugins/kein-legacy/.claude-plugin/plugin.json`을 올린다. 1.x 버전을 주면 `plugins/kein-legacy/`에 적용된다.
