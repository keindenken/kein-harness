# kein-harness

Claude Code용 `kein` 하네스를 만드는 리포다. 사람이 읽을 소개와 빠른 시작은 README.md(영어)와 README.ko.md에, 설치 방법·가이드·레퍼런스·설계 이유는 `docs/en/`과 `docs/ko/`에 있고, 이 파일에는 여기서 작업할 때 지켜야 하는 것만 둔다.

## 무엇이 배포되는가

- `plugin/`(kein)과 `plugin-findings/`(kein-findings)만 설치된다. `agents/`, `dev/`, `docs/`, `.agents/`는 배포되지 않는다. 하네스가 실행 중에 쓰는 것은 `plugin/` 안에, 하네스를 만들고 검사하는 도구는 `dev/`에 둔다.
- `plugin2/`(kein2)는 하네스 2.0의 첫 판이고 아직 배포하지 않는다. `plugin/`의 코드를 가져오지 않으며, 역할은 `agents/`에서 렌더하지 않고 `plugin2/agents/`에서 직접 고친다. 필요한 기능은 넣고 필요 없는 기능은 빼며, 분량의 한도는 두지 않는다. 규칙을 넣을 때는 지우는 조건을 계획 문서에 함께 적는다. `kw open`이 띄운 세션은 `member`, 나머지 세션은 `lead`, 서브에이전트는 `subagent` 프롬프트를 받는다. 1.x의 `worker.md`와 뜻이 다르므로 그 이름은 사용하지 않는다. 근거는 `.agents/docs/harness-2.0/`, 계획은 `.agents/kein/plans/261223-harness-2-*.md`에 있다.
- `plugin/bin/`에는 `ocs` 하나만 둔다. 여기 있는 파일은 플러그인이 켜진 모든 프로젝트에서 Bash PATH에 올라간다. 서브커맨드는 `plugin/libexec/ocs-<name>`으로 만들고, 첫 `#:` 주석 줄이 `ocs help`의 요약이 된다.
- 개발용 명령은 `dev/libexec/<name>`에 두고 `dev/kein-dev <name>`으로 부른다. `ocs`에서 `dev/`를 참조하지 않는다.

## 에이전트 역할

- 역할은 frontmatter까지 `agents/<role>.md` 한 파일에서 고친다. `plugin/agents/`와 `plugin/agents.json`은 렌더 결과이므로 직접 고치지 않는다.
- 고친 뒤에는 `dev/kein-dev render-agents`로 다시 렌더하고 `dev/kein-dev check-agents`로 드리프트가 없는지 확인한다.
- 프롬프트 산문에 모델 이름을 쓰지 않는다. 모델은 frontmatter의 `tier`가 정한다.
- 티어가 가리키는 모델과 effort, 역할별 effort는 역할 파일이 아니라 `plugin/libexec/lib/tiers.sh`에 있다.

## 상태와 기록

- 런 상태와 작업 산출물은 `ocs state-dir`이 가리키는 `.agents/kein/` 아래에 둔다. `runs/`는 임시이고, `requirements/`, `plans/`, `handoff/`는 남기는 기록이다.
- `.agents/kein/reports/`에는 `ocs team`이 워커 런마다 남기는 `<run_name>.md`와, 다른 프로젝트의 세션이 하네스에 남기는 `YYMMDD-<slug>.md` 보고서가 하나씩 쌓인다. 보고서가 문제를 일으키면(이 체크아웃에서 실행 중인 런의 fingerprint가 움직이거나 `git status`가 더러워지면) 이 디렉터리를 `.gitignore`에 넣는다.
- 에이전트가 꾸준히 읽는 문서는 `.agents/docs/`에 두고, 루트 `docs/`는 사람이 읽을 문서만 둔다. 영어 원문은 `docs/en/`에, 한국어 번역은 같은 상대 경로로 `docs/ko/`에 두고, 한쪽을 고치면 다른 쪽도 같은 커밋에서 고친다. README.md와 README.ko.md도 같다. 스킬별 측정 결과는 `.agents/docs/skills/<skill>/YYMMDD-<주제>.md`, 보류한 일은 같은 폴더의 `open.md`, 스킬에 묶이지 않는 보류 건은 `.agents/docs/open-threads.md`에 둔다. 보류 항목이 닫히면 지우지 않고 같은 폴더의 `closed.md`, 또는 `.agents/docs/closed-threads.md`로 옮긴다.

## 스킬과 프롬프트 개선

- 규칙을 더하거나 뺄지는 `/kein:deliberate`로 판단한다. 이 스킬은 편집은 하지 않는다.
- 새 스킬이나 기능을 들일지는 그것이 열어 주는 작업과 방법의 질로 판단한다. 과거 transcript에 그런 작업이 없었다는 것은 필요 없다는 근거가 되지 못한다. 사용자가 모르는 기능은 기록에 나타날 수 없기 때문이다. 과거 기록은 겹침과 충돌을 찾는 데 쓴다. 배포되는 스킬은 오너 한 사람의 사례가 아니라 일반형으로 쓴다.
- eval은 `dev/kein-dev eval --case <name>`으로 돌리고, 케이스는 `dev/eval/cases/`에 있다.
- eval 실행 디렉터리는 허브의 `../eval/`에 생긴다. 리포 밖이어야 이 파일이 arm에 들어가지 않기 때문이다. 허브나 그 상위에 CLAUDE.md가 생기면 eval이 실행을 거부한다.

## 명령

```sh
ocs help                                         # 에이전트가 작업 중에 쓰는 CLI
dev/kein-dev help                                # 하네스 개발용 명령
claude plugin validate plugin                    # 플러그인 매니페스트 검사
claude plugin validate plugin-findings           # kein-findings 매니페스트 검사
dev/kein-dev check-findings                      # findings 검사기와 kein-findings 트리 검사
dev/kein-dev check-kw                            # plugin2의 kw 명령과 훅 검사
```

매니페스트 검사에는 `--strict`를 붙이지 않는다. `--strict`가 경고를 오류로 올리는데, 그 경고는 claude.ai 게시 요건(`bin/`의 파일, 아이콘, 개인정보 처리방침 URL)이고 이 플러그인은 `ocs`를 일부러 `bin/`에 두므로 어느 트리에서나 실패한다. `ocs`가 `bin/`을 떠나면 다시 붙인다.

`dev/libexec/`의 검사를 고치는 동안에는 고친 섹션만 `--only`로 돌리고, 전체 실행은 끝에 한 번만 한다. 섹션마다 전체를 RED와 GREEN으로 돌리면 한 라운드가 전체 실행 수십 번이 된다. mutation으로 RED를 증명하는 것은 리뷰가 BLOCK으로 지목한 케이스만 하고, `KEIN_ROOT=<scratch copy>/plugin python3 dev/libexec/<check> --only <section>`으로 직접 부른다. `dev/kein-dev`는 `KEIN_ROOT`를 덮어쓰므로 그것으로 돌린 mutation은 진짜 플러그인을 검사한다.

버전을 올릴 때는 `bump-version` 스킬로 `plugin/.claude-plugin/plugin.json`과 `.claude-plugin/marketplace.json`을 함께 올린다.

## 커밋

`feat(execute): ...`처럼 conventional prefix 뒤에 무엇이 달라졌는지를 문장으로 쓴다.

커밋은 요청을 기다리지 않는다. 한 작업 단위가 검증까지 끝나면 에이전트가 판단해 커밋하고, 이 리포에서는 이 줄이 "요청이 있을 때만 커밋한다"는 기본 지침보다 우선한다. 커밋은 `dev` 브랜치에 쌓고, 검증된 커밋이 있는 dev는 push해도 된다. `main`은 사용자가 marketplace로 설치하는 브랜치라서 `bump-version` 스킬이 릴리스 때 dev를 fast-forward로 올리는 것 말고는 움직이지 않는다. 그러니 main에 커밋하지 않고, main이 체크아웃된 곳에서 작업을 받았으면 dev 체크아웃으로 옮겨서 한다.
