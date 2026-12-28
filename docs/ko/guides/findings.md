# Findings

[English](../../en/guides/findings.md) | **한국어**

`kein-findings`는 `kein-legacy`와 같은 마켓플레이스에 게시되는 두 번째 플러그인입니다. 에이전트가 런타임(Claude Code, Codex, Orca, 서브에이전트, 스킬, 훅, 샌드박스, 헤드리스 실행)의 동작에 대한 믿음에 기대어 답하거나 설계하기 전에, 이미 측정된 것을 찾아볼 수 있게 하고, 새 측정을 기록할 수 있게 합니다.

finding은 실행해서 관찰한 것이며, 다음 세션이 다시 알아내지 않아도 되도록 보관한 것입니다. 선호, 정정, 진행 중인 작업의 상태는 finding이 아닙니다.

## 구성

플러그인에는 스킬 `kein-findings:findings` 하나와 Bash PATH의 명령 `findings` 하나가 있습니다. 스킬은 에이전트가 런타임에 대한 믿음에 기대려 할 때 작동합니다. 기록된 측정을 한 줄에 주장 하나씩 나열하고, 질문과 관련 있는 파일만 읽습니다. finding이 답을 형성하면 에이전트는 파일과 그것이 측정된 버전을 밝히고, 눈앞의 런타임이 그 버전과 다르면 그 주장을 확인되지 않은 것으로 취급합니다.

finding 자체는 플러그인 안에 없습니다. 플러그인은 모두에게 배포되지만, finding은 한 사람의 측정이기 때문입니다.

## 설치와 활성화

모든 프로젝트에서 켜지도록 사용자 스코프로 설치하세요. 프로젝트별로 켜는 `kein-legacy`와 다른 점입니다. Claude Code나 Codex의 동작에 대한 측정은 어디서나 필요하기 때문입니다.

```sh
claude plugin install kein-findings@kein --scope user
```

대신 심볼릭 링크 방식을 쓴다면, 클론에서 `plugins/kein-findings/`를 링크하고 `~/.claude/settings.json`에서 켭니다.

```sh
ln -s <repo>/plugins/kein-findings ~/.claude/skills/kein-findings
```

```json
{ "enabledPlugins": { "kein-findings@skills-dir": true } }
```

## 저장소

저장소는 Markdown 파일이 든 평평한 디렉터리입니다. 위치는 `KEIN_FINDINGS_DIR`이 설정되어 있으면 그것이고, 아니면 `~/.agents/findings`입니다. 둘 다 없으면 `findings where`는 상태 3으로 종료하고, `findings list`는 아무것도 출력하지 않으며, 스킬은 아무 말도 하지 않으므로, 저장소 없이 플러그인을 설치해도 해가 없습니다.

저장소를 시작하려면 다음과 같이 합니다.

```sh
mkdir -p ~/.agents/findings
```

저장소를 버전 관리되는 디렉터리에 두면 스킬이 기록한 것을 커밋할 수 있습니다. `KEIN_FINDINGS_DIR`을 저장소 안의 디렉터리로 설정하거나, `~/.agents/findings`를 그곳으로 심볼릭 링크하세요.

## 명령

```sh
findings where
findings list
findings list --all
findings check
findings check 261101-example.md
```

- `findings where`는 저장소의 경로를 출력합니다.
- `findings list`는 finding마다 한 줄을 탭으로 구분해 출력합니다. 파일 이름, 측정한 날짜, 상태, 주장입니다. `--all`을 주지 않으면 superseded finding은 빠집니다.
- `findings check [<file>...]`는 저장소 전체 또는 지정한 파일을 검증하고, 문제마다 출력하며, 하나라도 있으면 1로 종료합니다. 0으로 종료할 때까지 실행하세요.

## 파일 형식

파일 이름은 `YYMMDD-<slug>.md`이고, slug는 소문자 영문자, 숫자, 하이픈으로 이루어집니다. frontmatter에는 정확히 아래 키가 있으며, 각각 한 줄입니다.

| 키 | 의미 |
| :--- | :--- |
| `claim` | 무엇을 측정했는지, 최대 200자의 한 문장 |
| `measured` | 날짜 `YYYY-MM-DD`. 파일 이름의 날짜와 일치해야 함 |
| `versions` | 측정한 도구 버전, 또는 `unrecorded` |
| `reproduce` | 다시 실행하는 명령, 또는 `unrecorded` |
| `status` | `current`, `superseded`, `disputed` |
| `superseded_by` | 선택. 이 finding을 대체하는 finding의 파일 이름. `status`가 `superseded`일 때는 필수이고, 그때만 허용됨 |
| `project` | 선택. finding이 나온 저장소 |

다른 키는 거부됩니다. 본문에는 최상위 제목이 정확히 하나 있어야 합니다. `findings check`는 하위 디렉터리, `.md`가 아닌 파일, 본문이 같은 파일 둘도 거부합니다. 이 엄격함이 저장소에 색인이나 분류 체계가 자라나지 않게 합니다.

```markdown
---
claim: <what was measured, one sentence>
measured: 2026-11-01
versions: claude-code 2.1.300
reproduce: <the command to rerun>
status: current
---
# <title>

<what was asked, what was run, what came back>
```

## finding 기록하기

에이전트에게 기록하라고 요청하거나, 세션이 방금 무언가를 측정했을 때 스킬이 하게 하세요. 스킬의 절차는 다음과 같습니다.

1. `findings where`가 경로를 돌려주는지 확인합니다. 상태 3으로 종료하면 저장소가 없는 것이며, 에이전트는 저장소를 만들지 않고 사용자에게 알립니다.
2. 위 형식으로 `<store>/YYMMDD-<slug>.md`를 씁니다.
3. `findings check <file>`을 0으로 종료할 때까지 실행합니다.
4. 저장소가 버전 관리되는 작업 트리 안에 있으면 새 파일을 거기서 커밋하고 경로를 보고합니다.

새 finding이 옛 것을 뒤집으면, 옛 파일은 `status: superseded`로 바뀌고 `superseded_by`가 새 파일을 가리킵니다. finding은 삭제하지 않습니다. `disputed`는 두 측정이 서로 어긋나는 주장을 표시합니다.
