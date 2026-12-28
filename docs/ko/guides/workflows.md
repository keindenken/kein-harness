# 워크플로

[English](../../en/guides/workflows.md) | **한국어**

이 가이드는 스킬들이 어떻게 맞물리는지 보여 줍니다. 스킬은 플러그인이 켜진 Claude Code 세션에서 쓰는 슬래시 명령입니다. 각 스킬의 모든 인자와 출력은 [스킬 레퍼런스](../reference/skills.md)를 참고하세요.

큰 흐름은 세 단계이며, 각 단계는 따로 써도 됩니다.

```
interview  ->  plan or ralplan  ->  execute
requirements      a plan            a reviewed change
```

각 단계는 프로젝트의 `.agents/kein/` 아래에 파일을 남기고, 다음 단계가 그것을 읽습니다. 디렉터리에 대해서는 [개념](../concepts.md#상태-디렉터리)을 참고하세요.

## 인터뷰: 아이디어에서 요구사항으로

```
/kein-legacy:interview "add a --json flag to the export command"
```

아이디어가 막연하거나, 상충하거나, 경계가 빠져 있을 때 씁니다. 먼저 저장소를 읽고, 한 번에 질문 하나씩 던지며, 항상 답에 따라 결과가 가장 크게 달라지는 질문을 고릅니다. 계획하거나 구현하지 않습니다. 충분히 정리되면 통합된 요약을 한 번 보여 주고 사용자의 명시적 승인을 구한 뒤, 요구사항 문서를 `.agents/kein/requirements/YYMMDD-<slug>.md`에 쓰고 멈춥니다. 승인받지 못한 초안은 대신 blocked 초안으로 쓰입니다. 인터뷰의 작업 장부는 `.agents/kein/runs/interview/`에 있으므로, 중단된 인터뷰는 재개할 수 있습니다.

## 계획: 플래너가 쓰는 계획 하나

```
/kein-legacy:plan "export --json flag, per .agents/kein/requirements/260101-export-json.md"
```

`/kein-legacy:plan`은 구현 계획 하나를 `.agents/kein/plans/<slug>.md`에 쓰는 플래너를 디스패치하고, 리드가 그 계획을 계획 템플릿에 맞춰 점검합니다. 접근 방식이 대부분 정해졌을 때 쓰세요. 계획은 `Draft`로 쓰입니다. `--planner codex`를 쓰면 Codex가 대신 쓰고([크로스 벤더 워커](cross-vendor.md) 참고), `--planner lead`를 쓰면 리드가 직접 씁니다.

## Ralplan: 검증을 거친 계획

```
/kein-legacy:ralplan "export --json flag"
/kein-legacy:ralplan --reviewer claude,codex --max-rounds 3
```

RALPLAN은 합의 게이트를 거치는 `/kein-legacy:plan`입니다. 계획 초안이 나오면, 새 아키텍트와 새 크리틱이 서로도 이전 라운드도 보지 않은 채 각자 계획 전체를 리뷰합니다. 둘 중 하나라도 `BLOCK`을 내면 계획은 수정을 위해 플래너에게 돌아가고, 새 리뷰어들이 다시 봅니다. 승인된 계획 또는 명시적인 미승인 상태로 끝나며, 실행할 권한은 부여하지 않습니다.

게이트가 실제로 `BLOCK`을 낼 수 있는 곳에 쓰세요. 아키텍처에 이견이 있거나, 독립된 독자가 동의하지 않을 것 같거나, 틀린 계획을 늦게 발견하면 비용이 큰 경우입니다. 아무도 막을 것 같지 않은 계획이라면 `/kein-legacy:plan`만으로 리뷰 라운드 없이 같은 산출물을 얻습니다. `--max-rounds <n>`은 라운드 수를 제한하고, `--primed`는 발견(`BLOCK`이든 `REVISE`든)을 낸 리뷰어의 역할을 맡은 새 에이전트(이전 에이전트를 이어 쓰지 않습니다)가 다음 라운드에서 수정된 계획을 검토하게 합니다. 그 리뷰어는 이전 라운드를 이력으로 받고 계획 전체를 검토하며, 그 판정은 공식 판정으로 셉니다. 리드는 무엇을 어떻게 바꿨는지를 이력 형태의 요약으로 알려 줄 수 있지만, 판정이 계획 전체를 덮으므로 무엇을 확인하라고는 말하지 않습니다.

각 리뷰어는 자기 보고서를 디스크에 직접 제출하고, 리드는 리뷰어마다 요약 한 줄(`architect@claude REVISE findings=2 blocking=0`)만 읽습니다. 이 줄에는 건수만 있고 주장은 없습니다. 보고서의 경로는 런의 배치에서 나옵니다. `block`, `approve`, `fix`는 제출된 보고서를 직접 가져가고, 플래너에게는 그 경로를 넘깁니다. 리뷰어는 서로의 보고서를 읽을 수 없습니다. 훅이 막으며, 잠금이 아니라 속도 방지턱입니다([설정](../reference/configuration.md) 참고).

## Execute: 계획에서 리뷰를 거친 변경으로

```
/kein-legacy:execute .agents/kein/plans/export-json.md
/kein-legacy:execute "rename the config key `foo` to `bar` in src/" --max-rounds 2
```

Execute는 계획 또는 범위가 정해진 작업 브리프를 받습니다. 계획이 승인되어 있을 필요는 없고, 실행할 수 있어야 합니다. 즉 결과, 범위, 순서, 검증에서 execute가 지어내야 하는 결정이 없어야 합니다. 결정이 빠져 있으면 멈추고, 그것을 풀어 줄 질문 하나만 묻습니다.

작업마다 executor가 구현하고 자신의 새 검증을 기록합니다. 기본값(`--review final`)에서는 그다음 리드가 작업의 검증을 다시 실행해 그 실행으로 작업을 수락하며, 리뷰어는 위험한 작업에 선택으로 씁니다. `--review task`에서는 대신 독립된 리뷰어가 작업마다 최소 한 명 결과를 판단하고, `BLOCK`이 나오면 수정 라운드가 열리며, 다른 블라인드 리뷰어가 수정된 결과를 봅니다. 모든 작업이 통과하면, 동작을 보존하는 단순화 패스가 선택적으로 실행되고, 이어서 최종 리뷰어들이 변경 전체를 감사하는데, 기본 런에서는 이 감사가 리뷰입니다. 결과는 승인된 작업, 바뀐 위치, 최종 증거, 남은 위험을 담은 짧은 영수증입니다. 기본적으로는 다른 보고서를 만들지 않습니다.

각 리뷰어는 자기 보고서를 디스크에 직접 제출하고, 리드는 리뷰어마다 요약 한 줄(`code-reviewer REVISE critical=0/0 important=1/0 minor=0/0`)만 읽습니다. 이 줄에는 건수만 있고 주장은 없습니다. 보고서의 경로는 런의 배치에서 나옵니다. `review --roles`는 제출된 보고서를 직접 가져가고, executor에게는 그 경로를 넘깁니다. 리뷰어는 서로의 보고서를 읽을 수 없습니다. 훅이 막으며, 잠금이 아니라 속도 방지턱입니다([설정](../reference/configuration.md) 참고).

`--reviewer claude|codex`와 `--executor claude|codex`는 레인을 Codex로 옮깁니다. `--executor lead`(또는 `--lead`)는 리드가 읽은 파일(작업의 범위 안의 파일이나 워크트리에서 git이 추적하는 아무 파일)을 인용하며 작업을 직접 구현하거나 범위가 겹치지 않는 다른 작업이 동시에 작성 중일 때 `kein-legacy:executor`에 `--delegated-because <reason>`으로 위임할 수 있게 하며, `--executor codex`와는 함께 쓸 수 없습니다. `--review final|task`는 리뷰가 놓일 자리를 고르며 런을 시작할 때 고정됩니다. 기본값 `final`은 리드가 직접 다시 실행한 검증으로 작업을 수락하고 변경 전체를 최종 감사에서 리뷰하며, `task`는 위의 설명대로 작업마다 리뷰합니다. `--max-rounds <n>`은 최종 감사의 막힌 패스 수를 제한하고, `--review task`에서는 대신 수정 라운드를 제한하며 상한에 이르렀는데도 `BLOCK`이 열려 있는 작업은 승인되지 않고 사용자에게 보고됩니다.

### 워크트리 레인

리드 런(`--executor lead`)은 태스크 하나를 자기 워크트리를 가진 자식 세션에 넘길 수 있습니다. 슬라이스가 리드 자신의 작업과 동시에 돌 수 있고 자식 런 하나의 비용을 넘길 만큼 클 때 득이 됩니다. 흐름은 세 단계입니다.

1. **준비.** 런의 `lanes/` 디렉터리 아래에 레인 플랜을 씁니다. `final-audit: parent`, 태스크의 범위·완료 조건·검증 경로, 범위 경로만 커밋하고 브랜치를 push하거나 머지하지 말라는 지시를 담습니다. 자식이 출발점으로 삼을 것은 먼저 커밋합니다. `ocs state execute dispatch <task> --delegated-because <reason> --lane-plan <path>`가 의도를 기록하고 `ocs toss` 명령을 출력하며, 이 명령은 런의 `--review`를 자식에게 넘깁니다. toss가 끝나면 `ocs state execute lane <task> --toss-output <file>`이 실행을 기록합니다. 그다음 리드는 턴을 끝냅니다. Orca는 자식의 보고를 놀고 있는 세션에만 전달하기 때문입니다.
2. **대기.** `ocs state execute reconcile`이 레인마다 자식 런, 그 lifecycle, 다음 단계를 디스크와 git에서 읽어 보여 줍니다. 최대 절전 상태의 리드는 깨어날 때만 자식의 보고를 받습니다. 창을 클릭하거나, 닫고 `orca terminal create --command "claude --resume <id>"`를 실행합니다.
3. **머지.** 자식이 끝나면 리드는 레인을 하나씩 머지하고, 머지된 트리에서 태스크의 검증 경로 전체를 돌려 `submit`한 뒤 수락합니다. 리드가 `lane <task> --stopped`를 기록하지 않았다면 브랜치가 머지되지 않은 레인은 수락되지 않습니다. 레인의 워크트리와 브랜치는 브랜치가 머지됐거나, 출발점 뒤로 커밋이 없거나, 중단 기록에 `--discard`가 있을 때만 지웁니다.

자식 자신의 런은 최종 감사 레인 없이 닫힙니다. 자식의 감사는 리드의 것이기 때문이며, 리드의 최종 감사가 머지된 변경 전체를 읽습니다. `ocs toss`는 `/kein-legacy:toss`와 같은 스크립트를 실행하고, 서브에이전트에는 거부됩니다. 단계별 규칙은 execute 스킬의 `lanes.md`에 있습니다.

## fsd: 전체 흐름을 무인으로

```
/kein-legacy:fsd "add a --json flag to the export command"
/kein-legacy:fsd .agents/kein/requirements/260101-export-json.md
/kein-legacy:fsd .agents/kein/plans/export-json.md
/kein-legacy:fsd .agents/kein/plans/export-json.md --executor lead --max-rounds 3 --execute '--review task --primed'
```

`/kein-legacy:fsd`("full self driving")는 인터뷰, ralplan, execute, 마무리 순으로 실행합니다. 사용자는 두 지점에서 참여합니다. 앞쪽의 인터뷰와 그 승인, 그리고 끝의 최종 요약입니다. 그 사이에는 아무것도 묻지 않습니다. 물었을 결정은 기록된 가정으로 처리되거나 질문으로 보류되며, 둘 다 최종 메시지와 회고에 나타납니다. 회고는 런이 완료되면 `.agents/kein/retros/`로 옮겨지고, 일시 중지된 런은 런 디렉터리에 둡니다.

인자가 시작 지점을 정합니다. 아이디어는 인터뷰에서, 승인된 요구사항은 ralplan에서, 승인된 계획은 execute에서 시작합니다. 앞 단계는 반복하지 않고 건너뜁니다.

인자 뒤의 플래그는 ralplan과 execute 자신의 플래그(`--reviewer`, `--planner`, `--executor`, `--primed`, `--max-rounds`, `--review`)입니다. 한 번 쓴 플래그는 그것을 받는 모든 단계로 가고, `--ralplan '<flags>'` 또는 `--execute '<flags>'`는 한 단계에 자기만의 값을 줍니다. 플래그는 런을 시작할 때 고정됩니다. 어느 단계도 받지 않는 플래그나 그 플래그가 받는 범위를 벗어난 값(`--max-rounds 0`이나 `--planner claude` 같은 것)은 인터뷰가 끝난 뒤가 아니라 시작할 때 런을 멈춥니다. 플래그는 입력이 가리키는 문서(요구사항, 계획, 파일로 쓴 아이디어)의 `fsd-flags:` 줄에 쓸 수도 있고, 둘 다 같은 플래그를 말하면 명령줄이 이깁니다. 우선순위는 [레퍼런스의 fsd](../reference/skills.md#fsd)를 참고하세요.

`/kein-legacy:fsd`는 사용자만 시작할 수 있고, 모델이 스스로 호출하지 않습니다. 런이 질문에서 일시 중지된 채 끝나면 같은 세션에서 답하세요. 그러면 재개됩니다. 훅이 오작동하면 [커스터마이징](customizing.md#fsd-훅-끄기)을 참고하세요.

## toss: 새 워크트리에서 런

```
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md export-json
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md -rx
/kein-legacy:toss .agents/kein/requirements/260101-export-json.md -r
/kein-legacy:toss .agents/kein/plans/export-json.md -x --model sonnet:medium
/kein-legacy:toss <worktree>/.agents/kein/plans/export-json.md -x --in <worktree>
```

`/kein-legacy:toss <requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--branch <name>] [--issue <number>] [--base <ref>] [worktree name] [flags of the run]`는 이 체크아웃의 브랜치의 하위로(`--base <ref>`는 다른 ref에서 시작하고, `--branch`는 브랜치 이름을 정하고, `--issue`는 GitHub 이슈에 연결합니다) 새 Orca 워크트리를 만들고, 문서를 그곳에 복사하고, 그 안에서 Claude 세션을 시작하고, 어디로 갔는지 보고한 뒤 멈춥니다. 런을 기다릴 필요가 없으며, 런이 살아 있는 동안 이 세션은 그 워크트리를 건드리면 안 됩니다. 새 세션은 그 문서만 보므로, 문서가 브리프 전체를 담고 있어야 합니다.

`-f`(`--fsd`, 기본)는 `/kein-legacy:fsd <path>`를 `opus:medium`으로 시작합니다. `-r`(`--ralplan`)은 `/kein-legacy:ralplan <path>`를 `opus:medium`으로 시작합니다. `-x`(`--execute`)는 인터뷰와 계획을 이 세션에서 이미 끝냈고 새 세션은 만들기만 할 때 `/kein-legacy:execute <path>`를 `sonnet:high`로 시작합니다. `-rx`는 ralplan을 돌리고, 계획이 승인되면 같은 워크트리에서 execute를 이어서 돌리며, execute 런은 이 세션에 보고합니다. `-l`(`--lead`)은 런에 `--lead`를 붙여, 플래너나 executor를 디스패치하는 대신 리드가 계획을 직접 쓰거나(`-r`) 작업을 직접 구현할 수 있게(`-x`) 합니다. `-x --in <worktree>`는 새 워크트리 대신 기존 워크트리에서 execute 런을 시작하며, 계획은 그 워크트리 안의 경로로 지정하고(`<worktree>`는 `-r` 토스가 출력한 `worktree:` 줄입니다), `-r`로 계획을 쓰고 읽은 뒤 `-x --in`으로 가는 경로를 위한 것입니다. 짧은 플래그는 묶을 수 있고(`-rxl`), `-f`는 `-r`, `-x`와 함께 쓸 수 없습니다. `--model`은 모델과, 콜론 뒤에 effort를 지정하며(`opus:high`, `sonnet:medium`), `-rx`에서는 ralplan용과 execute용을 `opus:high,sonnet:medium`처럼 최대 둘까지 받고, 하나만 주면 execute는 `sonnet:high`를 유지합니다.

런에 플래그를 주려면 워크트리 이름 뒤에 덧붙입니다. `--fsd`에서는 시작된 세션이 경로만 보므로, 플래그는 문서를 복사하기 전에 문서의 첫 `##` 제목 위에 `fsd-flags: <flags>` 줄로 쓰이고, 런은 시작할 때 거기서 플래그를 읽습니다. 한 줄을 서로 다른 단계에서 시작하는 런의 문서들에 넣을 수 있습니다. 그 런이 실행하지 않는 단계만 받을 플래그는 거부되지 않고 알림과 함께 버려지기 때문입니다. `-r`과 `-x`에서는 플래그가 프롬프트의 명령 뒤에 붙고, `-rx`는 ralplan과 execute가 같은 플래그를 받지 않으므로 플래그를 받지 않습니다. `-l`은 `-f`에서는 `fsd-flags:` 줄의 플래그 앞에, `-r`과 `-x`에서는 프롬프트에 `--lead`를 넣으며, 플래그가 `--planner`나 `--executor`를 지정하면 거부됩니다.

런은 이 세션에 결과를 보고합니다. 끝나거나 질문에서 멈추면 `ocs report-back`(이 명령이 `orca orchestration send`를 부릅니다)으로 요약을 이 터미널에 메일로 보내고, 메일은 이 세션이 유휴일 때 닿습니다. Orca 안에서만 되며, 밖에서는 스크립트가 `report-to: none`을 출력하고 돌아오는 것이 없습니다. `-rx`에서는 ralplan 세션이 마지막 단계로 `toss.sh --then`을 통해 execute 런을 시작합니다. 이것은 토스가 문서에 쓴 `toss-then:` 줄을 읽으므로, execute 런은 ralplan 세션이 아니라 이 세션에 보고합니다.

Orca가 설치되어 실행 중이어야 합니다. 세션은 `orca agent launch`로 시작하며 Orca의 오케스트레이션 설정은 필요하지 않습니다. Orca가 `ready`인지는 `ocs doctor`가 알려 줍니다. `-f`에 아이디어만 주면 먼저 그것을 요구사항 파일로 씁니다.

## paralplan: 여러 계획을 한꺼번에

```
/kein-legacy:paralplan .agents/kein/requirements/260101-export-json.md .agents/kein/requirements/260101-import-csv.md
/kein-legacy:paralplan "retry policy for the uploader" --reviewer claude,codex --execute '--review task --primed'
```

`/kein-legacy:paralplan`에서는 리드 한 명이 `/kein-legacy:ralplan` 런 여러 개를 함께 진행하므로, 서로 독립적인 문서를 차례로 하지 않고 동시에 계획합니다. 파일을 가리키는 위치 인자는 요구사항 문서이고, 그 밖의 위치 인자는 주제이며 리드가 먼저 `.agents/kein/requirements/`에 씁니다. 각 런은 ralplan 스킬을 그대로 통해 시작하므로, 런은 `/kein-legacy:ralplan` 하나를 돌릴 때와 똑같이 판정되고 모든 런의 판정자는 여전히 리드 하나입니다. ralplan 플래그는 모든 런에 적용되고, `--execute '<flags>'`는 보드에 저장되어 모든 toss에 execute의 플래그로 전달됩니다.

`ocs state paralplan`이 `.agents/kein/runs/paralplan/` 아래에 두는 보드에는 어떤 ralplan 런도 갖고 있지 않은 것만 있습니다. 어떤 계획이 보드에 속하는지, 사용자의 질문과 답, 계획마다의 Planner 핸들, 각 toss와 병합입니다. 런의 단계, 라운드, 승인 같은 나머지는 `ocs state paralplan status`를 실행할 때마다 ralplan 런에서 읽습니다. 컴팩션 뒤나 새 세션에서는 인자 없이 `/kein-legacy:paralplan`을 입력하면 그 출력에서 보드를 이어 갑니다.

계획의 질문이 열려 있는 동안 리드는 그 계획을 진행시키지 않고, 다른 계획은 계속 갑니다. 리드가 밟을 수 있는 단계가 어떤 계획에도 없을 때, 곧 모두 리뷰어, 플래너, toss된 런 또는 사용자를 기다릴 때, 리드는 열린 질문을 모두 `Q<n>`으로 번호를 매겨 계획별로 묶어 한 메시지로 묻고, toss할 준비가 된 승인된 계획도 함께 보여 줍니다. 각 답은 말한 그대로 기록되어 그 계획의 플래너에게 전달되며, 답을 오너의 판단으로 계획에 쓰라는 지시가 함께 갑니다.

승인된 계획은 사용자가 확인한 것만 toss됩니다. 그러면 `ocs state paralplan toss`는 완료된 ralplan 런이 현재 텍스트를 승인하지 않았거나 커밋되지 않은 계획을 거부하고, 범위 줄이나 execute 상태를 읽을 수 없는 계획도 거부합니다(종료 코드 3). 작업 범위가 아직 실행 중인 계획, 곧 이 보드에서 실행 중이거나 저장소의 다른 워크트리에서 실행 중인 계획과 겹치는 계획은 경고와 함께 toss되고 겹침이 기록됩니다. 범위는 리드가 플래너에게 작업마다 쓰도록 요구한 리터럴 경로의 `- **scope:**` 줄에서 읽습니다. 읽을 수 없는 것에 대해 사용자가 한 말은 그 toss 한 번에만 붙습니다. toss된 런이 완료를 보고하면 리드가 그 브랜치를 이 체크아웃의 브랜치에 병합하고 `ocs state paralplan merged`로 기록하며, 겹치는 두 슬롯 중 두 번째로 병합되는 슬롯(또는 보드 밖 워크트리와 겹친 슬롯)에는 `--verified`, 곧 병합된 트리에서 리드가 다시 돌린 것을 요구합니다. 병합 충돌이 나면 멈추고 사용자에게 묻습니다. [레퍼런스의 paralplan](../reference/skills.md#paralplan)을 참고하십시오.

`/kein-legacy:paralplan`은 사용자만 시작할 수 있고, 리드는 사용자가 요청할 때만 런을 네 개보다 많이 동시에 진행합니다.

## handoff: 대화를 다른 에이전트에 넘기기

```
/kein-legacy:handoff "the next session will fix the failing export test"
```

`/kein-legacy:handoff`는 현재 대화의 요약을 `.agents/kein/handoff/YYMMDD-<slug>.md`에 써서, 어느 벤더의 새 에이전트든 이어갈 수 있게 합니다. 명세, 계획, 이슈, 커밋은 복사하지 않고 경로로 참조하며, 비밀은 가립니다. 사용자만 시작할 수 있습니다.

## research: 출처로 답하는 질문

```
/kein-legacy:research "how does Orca deliver mail between panes"
```

이미 아는 것만으로는 답할 수 없고, 답이 인용이 달린 산출물로 남아야 하는 질문에 쓰세요. 계획용이 아니며, 저장소만으로 풀 수 있는 질문에도 맞지 않습니다. 먼저 기존 리서치에 답이 있는지 훑고, 어떤 출처에 물을지 계획하고, 병렬 레인에서 조사하고, 결과를 서로 대조해 평가하고, 새 크리틱에게 사각지대를 감사받습니다. 추가 라운드는 그 감사가 사각지대와 그것을 채울 수 있는 레인을 둘 다 짚을 때만 열립니다. 산출물은 `.agents/kein/research/` 아래에 쓰입니다.

## 프롬프트를 건강하게 유지하기

에이전트가 읽는 지침을 관리할 때 도움이 되는 스킬이 셋 있습니다.

```
/kein-legacy:deliberate "add a rule: always run the formatter before committing"
/kein-legacy:instructions
/kein-legacy:instructions --check AGENTS.md
/kein-legacy:guide prompts
```

- `/kein-legacy:deliberate <rule to check | file or skill whose rules to check one by one>`는 규칙을 하나씩, 그 규칙이 존재해야 하는지 판단합니다. 판정과 그것을 가른 근거를 돌려주며, 파일은 절대 편집하지 않습니다. 너무 길어 보이는 파일 전체는 먼저 `/kein-legacy:instructions --check`로 보냅니다.
- `/kein-legacy:instructions`는 저장소의 에이전트 지침을 `AGENTS.md`에 쓰고 `CLAUDE.md`는 한 줄 `@AGENTS.md`로 줄여, 모든 벤더가 파일 하나를 읽게 합니다. 먼저 저장소를 살펴보고, 확인하지 못한 것만 묻습니다. `--check [path]`를 주면 지침 파일 전체를 하네스의 상시 프롬프트 규칙(`kein-legacy:standing-prompt` 스킬)에 비추어 리뷰하고, 아무것도 편집하지 않은 채 finding과 옮기거나 고치거나 합치거나 잘라낼 것의 요약을 보고하며, `/kein-legacy:deliberate`로 가져갈 규칙의 이름을 댑니다.
- `/kein-legacy:guide prompts`는 리드와 워커의 프롬프트가 어디서 오는지, 역할의 규칙이 어디에 속하는지 알려 줍니다.

## 경로 고르기

| 상황 | 쓸 것 |
| :--- | :--- |
| 막연한 아이디어를 다듬고 싶다 | `/kein-legacy:interview` |
| 요구사항이 있고 접근 방식이 분명하다 | `/kein-legacy:plan`, 그다음 `/kein-legacy:execute` |
| 요구사항이 있고, 접근 방식에 이견이 있거나 틀리면 비용이 크다 | `/kein-legacy:ralplan`, 그다음 `/kein-legacy:execute` |
| 작고 범위가 정해진 변경 | `/kein-legacy:execute "<brief>"` |
| 자리를 비운 동안 만들어 두었으면 하는 아이디어 | `/kein-legacy:fsd` |
| 각각 승인된 계획이 필요한 문서 여러 개를 동시에 | `/kein-legacy:paralplan` |
| 격리된 워크트리에서 만들 문서 | `/kein-legacy:toss` |
| 새 세션이나 다른 벤더의 에이전트에서 이어갈 작업 | `/kein-legacy:handoff` |
| 외부 출처가 필요한 질문 | `/kein-legacy:research` |
| 무언가 망가지거나 실패하거나 느린데 원인이 보이지 않는다 | `/kein-legacy:diagnose "<symptom>"` |
| 리뷰할 기존 변경, PR, 이슈, 의존성 bump, 렌더된 화면, 코드의 한 영역 | `/kein-legacy:review` |
| 이 머신의 기존 컨텍스트를 보면 안 되는 세션 | `/kein-legacy:cleanroom` |
| 앱을 사용자처럼 띄우고 모는 방법을, 에이전트가 쓸 프로젝트 스킬로 | `/kein-legacy:generate-verify-skill` |
| 멈추려는 런, 또는 끝났는데 `close`가 완료시켜 주지 않는 런 | `/kein-legacy:cancel` |
