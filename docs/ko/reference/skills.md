# 스킬

[English](../../en/reference/skills.md) | **한국어**

하네스는 스킬 스물한 개를 제공합니다. `kein-legacy` 플러그인에 스무 개(`plugins/kein-legacy/skills/`), `kein-findings` 플러그인에 한 개(`plugins/kein-findings/skills/`)가 있습니다. 이 페이지는 각 스킬을 어떻게 호출하는지, 무엇을 하는지, 무엇을 쓰는지 정리합니다. 스킬이 호출하는 명령은 [CLI 레퍼런스](cli.md)를, 스킬이 디스패치하는 역할은 [에이전트 레퍼런스](agents.md)를 참고하십시오.

스킬은 `/<plugin>:<name>` 형태로 호출합니다. 그래서 `kein-legacy` 스킬은 `/kein-legacy:<name>`이고 findings 스킬은 `/kein-findings:findings`입니다. 스킬에는 두 종류가 있습니다. 모델 호출 가능 스킬은 `description`이 작업과 맞으면 Claude가 스스로 불러올 수 있습니다. 사용자 전용 스킬은 frontmatter에 `disable-model-invocation: true`를 설정하므로, 사용자가 슬래시 명령을 직접 입력할 때만 실행됩니다.

아래의 `requirements/`, `plans/` 같은 경로는 `ocs state-dir`이 출력하는 상태 디렉터리, 즉 `<repo>/.agents/kein/` 기준입니다. 전체 구성은 [설정](configuration.md#상태-디렉터리)을 참고하십시오.

## 요약

| 스킬 | 호출 | 인자 힌트 | 호출 주체 | 쓰는 것 |
| :--- | :--- | :--- | :--- | :--- |
| [cancel](#cancel) | `/kein-legacy:cancel` | `[<reason>] \| --complete <reason>` | 사용자 전용 | ralplan complete 모드가 고치는 계획 말고는 자체로 쓰는 것은 없음. 끝내거나 닫는 런은 각자의 `abort`, `approve`, `fix`, `close` 명령이 쓰고, waiver 잠금의 일회용 토큰은 `runs/cancel/` 아래에 놓임 |
| [cleanroom](#cleanroom) | `/kein-legacy:cleanroom` | `<what to run> [claude \| codex]` | 모델 또는 사용자 | 세션마다 폴더 하나, 그리고 `~/.cache/cleanroom/` 아래의 실행기 상태 |
| [deliberate](#deliberate) | `/kein-legacy:deliberate` | `<rule to check \| file or skill whose rules to check one by one>` | 모델 또는 사용자 | 없음 |
| [diagnose](#diagnose) | `/kein-legacy:diagnose` | `<symptom>` | 모델 또는 사용자 | `runs/diagnose/` 아래의 임시 폴더, 그리고 재현이 테스트라면 저장소 테스트 트리의 그 테스트. 스킬이 끝날 때 둘 다 남고, 고른 쪽이 끝나면 폴더는 지우고 테스트는 지우거나 회귀 테스트로 올림 |
| [execute](#execute) | `/kein-legacy:execute` | `[plan path or task brief] [--reviewer claude\|codex] [--executor claude\|codex\|lead] [--lead] [--primed] [--max-rounds <n>] [--review final\|task]` | 모델 또는 사용자 | `runs/execute/` 아래의 런 상태와 코드 변경 자체 |
| [findings](#findings) | `/kein-findings:findings` | 없음 | 모델 또는 사용자 | 기록할 때 findings 루트에 finding 파일 하나 |
| [fsd](#fsd) | `/kein-legacy:fsd` | `<idea \| requirements path \| plan path> [--reviewer claude\|codex] [--planner codex\|lead] [--executor claude\|codex\|lead] [--lead] [--primed] [--max-rounds <n>] [--review final\|task] [--ralplan '<flags>'] [--execute '<flags>']` | 사용자 전용 | `runs/fsd/` 아래의 런 상태, `retros/` 아래의 회고, 각 단계가 쓰는 모든 것 |
| [generate-verify-skill](#generate-verify-skill) | `/kein-legacy:generate-verify-skill` | `[maintain] [<app>]` | 사용자 전용 | 프로젝트의 `.claude/skills/verify-<app>/`, 무시되는 증거 위치, 필요하면 그 위치의 `.gitignore` 한 줄 |
| [guide](#guide) | `/kein-legacy:guide` | `[dispatch \| model \| prompts \| skills \| <skill name>]` | 모델 또는 사용자 | 없음 |
| [handoff](#handoff) | `/kein-legacy:handoff` | `What will the next session be used for?` | 사용자 전용 | `handoff/YYMMDD-<slug>.md` |
| [instructions](#instructions) | `/kein-legacy:instructions` | `[--check [path]]` | 모델 또는 사용자 | `AGENTS.md`와 `CLAUDE.md`. `--check`일 때는 없음 |
| [interview](#interview) | `/kein-legacy:interview` | `[idea or problem to clarify]` | 모델 또는 사용자 | `runs/interview/` 아래의 원장, 그리고 `requirements/YYMMDD-<slug>.md` |
| [onboard](#onboard) | `/kein-legacy:onboard` | `[status \| apply \| remove] [--step python\|hud\|prompts\|findings] [--hud-hook on\|off] [--hud-segments LIST] [--prompts lead,worker]` | 사용자 전용 | 머신의 네 곳. 아래를 참고하십시오 |
| [paralplan](#paralplan) | `/kein-legacy:paralplan` | `[<requirements path \| topic> ...] [--reviewer claude\|codex[,...]] [--planner codex\|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']` | 사용자 전용 | `runs/paralplan/` 아래의 보드 상태, 주제마다 `requirements/YYMMDD-<slug>.md`, 그리고 시작한 런들이 쓰는 것(`plans/<slug>.md`, `runs/ralplan/`, toss한 워크트리) |
| [ping](#ping) | `/kein-legacy:ping` | 없음 | 사용자 전용 | 없음 |
| [plan](#plan) | `/kein-legacy:plan` | `<what to plan> [--planner codex\|lead]` | 모델 또는 사용자 | `plans/<slug>.md` |
| [ralplan](#ralplan) | `/kein-legacy:ralplan` | `[what to plan] [--reviewer claude\|codex] [--planner codex\|lead] [--lead] [--primed] [--max-rounds <n>]` | 모델 또는 사용자 | `plans/<slug>.md`, 그리고 `runs/ralplan/` 아래의 런 상태 |
| [research](#research) | `/kein-legacy:research` | `<what to find out>` | 모델 또는 사용자 | `research/<YYMMDD>-<slug>.md` |
| [review](#review) | `/kein-legacy:review` | `[#<n> \| <PR URL> \| issue <n> \| deps [<pkg>\|#<n>] \| ui [<url or route>] \| <path, .patch file or branch/ref>] [--base <ref>] [--head <ref>] [--prove] [--reviewer claude\|codex\|claude,codex] [--run]` | 사용자 전용 | 초안을 쓸 때만 `runs/review/` 아래의 초안 파일. 게시 명령은 출력할 뿐 실행하지 않음 |
| [standing-prompt](#standing-prompt) | `/kein-legacy:standing-prompt` | 없음 | 모델 또는 사용자 | 없음 |
| [toss](#toss) | `/kein-legacy:toss` | `<requirements or plan path> [-f \| -r \| -x \| -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--branch <name>] [--issue <number>] [--base <ref>] [worktree name] [flags of the run]` | 사용자 전용 | 새 Orca 워크트리, `-f`에 아이디어만 줬을 때는 `requirements/`도, `-f`에 플래그나 `-l`을 줬을 때는 문서의 `fsd-flags:` 줄도, `report-to:` 줄도(`--in`, `--here`, `--then`에서는 계획 문서 자체에), `-rx`에서는 `toss-then:` 줄도 |

## cancel

`/kein-legacy:cancel [<reason>] | --complete <reason>` (사용자 전용)

멈추기로 한 런을 끝내거나, 일은 끝났지만 `close`가 완료시켜 주지 않는 런을 닫거나, `REVISE` 발견을 반영해 ralplan 런을 닫습니다. 인자가 모드를 정합니다. 인자의 첫 단어가 `--complete`이고 그 뒤에 공백 문자가 오거나 아무것도 없으면 complete 모드입니다. `--complete`로 시작하지만(대소문자 무관) complete 모드가 아닌 인자, 예를 들어 `--complete=why`나 `--completely`는 올바른 형식을 알리고 아무것도 끝내지 않은 채 거부됩니다. 런을 끝내는 것은 되돌릴 수 없기 때문입니다. 그 밖에는 모두 일반 이유입니다.

**일반 모드**는 이 워크트리의 살아 있는 `fsd`, `ralplan`, `execute` 런을 자식부터 모두 끝내고, 각각에 이유를 기록합니다. 이유는 입력한 텍스트이며, 입력하지 않으면 `cancelled by the owner with /kein-legacy:cancel`입니다. 모든 `abort`가 빈 이유를 거부하기 때문입니다. 스킬은 `runs/` 아래의 런을 읽고, 런의 lifecycle이 그 워크플로의 비종료 상태이면 살아 있다고 보며, 살아 있는 런이 없으면 `nothing to cancel`이라고 말합니다. 무엇이든 abort하기 전에, 디스패치 프롬프트가 취소할 런을 지목한 이 세션의 백그라운드 서브에이전트를 멈추고, 취소할 런을 위해 이 세션이 띄운 `ocs team` 레인은 런 디렉터리와 함께 이름만 알리며 그 레인의 워크트리와 보고서는 남는다고 말합니다. `ocs team close`는 절대 실행하지 않습니다. 컴팩션 이전의 디스패치, 다른 세션의 디스패치, 런을 지목하지 않는 프롬프트처럼 세션이 런과 연결할 수 없는 서브에이전트나 레인은 멈추지 않고 `running, not stopped, link unknown`으로 나열합니다.

그다음 기존 `abort` 명령으로 런을 끝냅니다. 살아 있는 `fsd` 런마다 합류한 `execute` 자식, 합류한 `ralplan` 자식, `fsd` 런 자신의 순서로 abort하며, 이미 종료된 자식은 건너뜁니다. 완료된 자식은 건드리지 않으므로 영수증의 바이트가 그대로 남습니다. 이어서 어느 `fsd` 런도 합류하지 않은, 이 워크트리의 나머지 살아 있는 `execute`와 `ralplan` 런을 abort하고, 마지막에 `ocs state execute check-worktree`가 점유자 없음을 보고하는지 확인합니다. abort가 거부되면 그 메시지를 그대로 보고하고 다음 런을 계속 끝냅니다. 인터뷰 원장은 워크트리 잠금을 갖지 않으므로 끝내지 않습니다. 보고에는 끝낸 런마다 이전 lifecycle과 기록한 이유(`execute`와 `ralplan`은 `reason`에, `fsd`는 `next_action`에), 멈춘 서브에이전트, 이름을 알린 레인, 그대로 실행 중인 워커가 나옵니다.

**complete 모드**는 사용자가 직접 입력해 주는 waiver로 이 워크트리의 런 하나를 닫으며, 아무것도 abort하거나 멈추지 않습니다. 이유는 필수이고 기본값이 없습니다. 무엇을 면제했는지의 유일한 기록이기 때문입니다. 스킬은 먼저 살아 있는 `execute` 런과 `ralplan` 런을 찾습니다. `ralplan` 런은 리뷰 라운드에서 active 상태일 때만 셉니다. 다른 상태의 런은 waiver를 받을 수 없으므로 이름만 알려 줍니다. `execute` 런만 살아 있으면 아래 설명대로 그 런을 닫고, `ralplan` 런만 살아 있으면 그다음 문단의 설명대로 그 런을 닫습니다. 둘 다 살아 있으면 목록을 보여 주고, 의도하지 않은 쪽을 끝낼 `abort`를 알려 준 뒤 멈춥니다. 센 `ralplan` 런 곁에 다른 살아 있는 `ralplan` 런이 있으면 각 런의 lifecycle과 phase를 나열하고, 닫을 런 하나를 뺀 나머지를 끝낼 `ocs state ralplan abort`를 알려 준 뒤 멈춥니다. 둘 다 없으면 그렇게 말하고 멈춥니다.

`execute` 런이면, complete 모드는 일은 끝났지만 최종 감사가 더는 트리에 묶여 있지 않은 런, 예를 들어 감사 뒤에 브랜치를 rebase한 런을 닫습니다. 스킬은 `ocs state execute check-worktree`로 런을 찾습니다. 살아 있는 `execute` 런이 둘 이상인 워크트리, 그리고 lifecycle이 `active`가 아닌 런은 보고하고 멈춥니다. blocked나 interrupted 런은 waiver가 있든 없든 거부되기 때문입니다. 그다음 플래그 없이 `ocs state execute close`를 실행하고, 성공하면 waiver가 필요 없었다고 말합니다. 거부되면 거부 메시지를 읽고, 최종 감사의 두 규칙만이 거부 사유의 전부일 때만 `ocs state execute close <state> --waive-audit '<reason>'`을 한 번 실행합니다. 이유에 백틱이나 `$`가 있어도 입력한 그대로 기록되도록 스킬은 이유를 작은따옴표로 감쌉니다. 거부 사유에 그 밖의 것(트리가 움직임, 최종 검증 없음, 수락되지 않은 작업)이 있으면 그 메시지를 그대로 보고하고 빠져나갈 길을 알리며 waiver는 쓰지 않습니다. 영수증은 `completed`가 되고, 이유와 거부했을 최종 감사 규칙을 담은 `waived` 목록을 가진 `audit_waiver`를 싣습니다. 현재 트리에 묶인 통과한 최종 검증을 포함해 다른 완료 규칙은 모두 그대로 적용됩니다. `review`가 `final`인 런에서는 waiver가 그 런의 유일한 리뷰를 면제하며 보고에도 그렇게 적습니다. 최종 감사의 `--max-rounds` 상한에서 막힌 final 런은 `abort`로 끝내고, 체크포인트나 waiver로는 대신할 수 없습니다. 합류한 `fsd` 런은 건드리지 않고, 스킬은 그 상태를 보고하며 마무리는 정상적으로 이어진다고 말합니다. ralplan 런을 닫은 뒤라면 다음 단계가 남아 있다고 말하고 `ocs state fsd gap`이 가리키는 것을 알려 줍니다.

`ralplan` 런이면 planner 모드와 상관없이, complete 모드는 남아 있는 `REVISE` 발견을 반영해 그 런을 닫습니다. 런은 block하는 레인이 모두 보고서를 제출한 라운드에 있어야 하고, 그 라운드에 block 근거가 있으면 보류되었든 아니든 안 됩니다. 그런 라운드는 ralplan 워크플로를 거칩니다. 리드는 계획의 `Status`를 `Approved — the owner, by /kein-legacy:cancel --complete, <date>`로 바꾸고, `ocs state ralplan approve <state> --waive-review '<reason>'`을 실행하고, 남아 있는 `REVISE` 발견을 직접 계획에 반영해 `fix`로 기록한 뒤 `close`를 실행합니다. 영수증에는 입력한 이유를 담은 `review_waiver`가 실리므로, 그 수정을 아무도 리뷰하지 않았다는 것이 남습니다. 리드가 작성한 계획이 라운드를 더 돌리지 않고 `REVISE` 발견을 본문에 반영하는 길이 이것입니다. 사용자가 내리지 않은 결정이 있어야 반영할 수 있는 발견은 그대로 안고 갑니다. 제출된 보고서에 block 근거가 있는 라운드는 아무것도 바꾸기 전에 거부합니다. `block`을 지나 `block`이 판정을 지운 런도 거부하고, 남은 길을 알려 줍니다. 수정을 마치고 `revised`, 그다음 `open`이며, 런이 아직 primed가 아니면 `--primed`를, 한도에서 멈춘 런이면 `--max-rounds <더 큰 값>`을 붙입니다. 중간에 끊긴 뒤 명령을 다시 입력하면 waiver가 기록된 지점부터 이어 갑니다.

waiver는 `waiver-lock` 훅이 잠급니다. 이 훅은 `/kein-legacy:cancel --complete <reason>`을 직접 입력해 연 턴에서만 Bash 명령의 `--waive-audit`이나 `--waive-review`를 허용하고, 그 허용을 둘 중 하나를 담은 첫 호출에서 소진합니다. 잠금은 리드에게도 적용됩니다. 이것은 경계가 아니라 속도 방지턱이며, 명령의 텍스트를 맞춰 봅니다. 무엇을 막고 무엇을 막지 못하는지는 [설정](configuration.md#훅)을 참고하십시오.

스스로 쓰는 파일은 없습니다. 다만 ralplan complete 모드에서는 리드가 계획의 `Status` 줄과 본문을 고칩니다. 끝내거나 닫는 런은 각자의 `abort`, `approve`, `fix`, `close` 명령이 씁니다.

## cleanroom

`/kein-legacy:cleanroom <what to run> [claude | codex]`

이 머신의 기존 컨텍스트를 보면 안 되는 Claude 또는 Codex 세션을 실행합니다. 블라인드 리뷰, 사전 정보 없는 두 번째 의견, 프롬프트나 스킬 시험, 주어진 자료만으로 하는 재현이 그 예입니다. 세션은 [`ocs cleanroom`](cli.md#ocs-cleanroom)을 통해 자기 폴더에서 실행되며, 상속되는 지침, 스킬, 메모리가 닿지 않고 폴더 밖의 읽기는 거부됩니다. 스킬은 폴더에 무엇을 넣을지, 어떻게 시작할지, 결과를 블라인드라고 부르기 전에 돌릴 감사를 다룹니다.

## deliberate

`/kein-legacy:deliberate <rule to check | file or skill whose rules to check one by one>`

상시 프롬프트나 스킬의 규칙을 하나씩, 그 규칙이 존재해야 하는지 판정에 이르도록 검토합니다. 모드는 둘입니다. 추가하려는 규칙, 그리고 프롬프트에 이미 있는 규칙을 다시 따질 때입니다. 두 모드 모두 추가와 제거를 다루며, 각각 판정과 그것을 결정한 증거로 끝납니다. 너무 길거나 자리가 맞지 않거나 반복돼 보이는 파일 전체는 먼저 [`/kein-legacy:instructions --check`](#instructions)로 보내고, 거기서 이름이 나온 규칙을 여기로 가져옵니다.

아무것도 쓰지 않습니다. 판정은 나중에 누군가가, 줄을 쓰는 방식을 규정하는 상시 프롬프트 규칙에 따라 실행합니다. 언제 쓰는지는 [기여하기](../contributing.md)를 참고하십시오.

## diagnose

`/kein-legacy:diagnose <symptom>`

망가졌거나, 실패하거나, 간헐적이거나, 예전보다 느려졌는데 오류 문구도 마지막 변경도 원인을 보여 주지 않을 때 근본 원인을 찾습니다. 오류나 diff가 이미 원인을 말해 주는 실패에는 쓰지 않고, 무언가가 왜 그렇게 만들어졌는지를 묻는 데에도 쓰지 않습니다. 수정이 버티지 못했을 때, 또는 실행 중인 `execute`나 `fsd` 작업 안에서 검증이나 리뷰의 실패에 원인이 보이지 않을 때도 실행됩니다.

스킬은 피드백 루프를 중심으로 짜여 있습니다. 루프는 이 버그에서만 빨갛게 되고 이미 한 번 돌려 본 명령입니다. 이것을 만드는 것이 첫 단계이고, 리드는 루프가 생기기 전에는 코드를 읽으며 원인을 짐작하는 일을 멈춥니다. 이어지는 단계는 시나리오를 재현하고 줄이기, 예측을 하나씩 붙인 가설 3~5개의 순위 매기기, probe마다 변수 하나씩 계측하기입니다. 스킬은 거기서 끝납니다. 보고에는 원인, 빨간 재현, 수정 브리프가 담기고 소스는 바뀌지 않으며, 여기서 고칠지, 브리프를 `/kein-legacy:execute`에 넘길지, 그대로 둘지는 사용자가 고릅니다. 실행 중인 `execute`나 `fsd` 작업 안이면 수정은 그 런으로 갑니다. 원인이 서지 않았으면 수정 브리프 대신 남은 가설과 다음 probe를 적습니다. 여기서 고칠 때는 회귀 테스트를 먼저 쓰고 소스를 고치기 전에 빨간 것을 확인합니다. 간헐 버그에는 재현률을 숫자로 재고 수정 뒤에 반복할 횟수를 정하며, 성능 증상에는 무엇이든 바꾸기 전에 임계값과 노이즈 한계를 정합니다. 루프를 만들 수 없으면 사람이 한 번 돌리는 스크립트나, 남은 증거를 `kein-legacy:tracer`로 살피는 것이 대신하고, 그것도 안 되면 멈추고 요청합니다. 디버그 출력에는 고유한 태그를 붙이고, 끝나기 전에 `check-tags.sh`가 트리에 태그가 남아 있지 않다고 확인해야 합니다. 마지막 보고에는 루프와 그 빨간 출력, 회귀 테스트의 빨간 출력(진단에서 끝났으면 남겨 둔 재현의 빨강), 원인과 맞았던 가설, 건너뛴 단계, 독립 리뷰 여부, 리드가 역할 대신 직접 한 단계가 모두 보여야 합니다.

임시 파일(버릴 스크립트, 하네스, 캡처, `tags` 파일)은 `runs/diagnose/<slug>` 아래 폴더에 쓰고, 고른 쪽이 끝나면 그 폴더를 통째로 지웁니다. 고쳤을 때는 저장소의 테스트 트리에 회귀 테스트를 남깁니다. 저장소가 테스트 추가를 막거나 맞는 층이 없으면, 대신 보고에 그 사실을 적습니다.

## execute

`/kein-legacy:execute [plan path or task brief] [--reviewer claude|codex] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>] [--review final|task]`

범위가 정해진 코드 변경이나 실행 가능한 계획을 구현, 검증, 독립 리뷰, 수정, 변경 전체에 대한 최종 감사까지 끌고 가는, 리드가 소유하는 루프입니다. 진입 조건은 승인 상태가 아니라 실행 가능성입니다. 승인된 계획, 초안 계획, 범위가 정해진 브리프는 중요한 결정을 새로 지어낼 필요가 없으면 모두 자격이 있습니다.

리드는 작업마다 범위를 확정하고, `kein-legacy:executor` 하나를 디스패치하고, executor의 새로운 자체 검증을 기록합니다. 기본값(`--review final`)에서는 그다음 리드가 작업의 검증 경로를 다시 실행해 그 실행으로 작업을 수락하며, 리뷰어는 위험한 작업에 선택으로 쓰고, 변경 전체는 최종 감사가 리뷰합니다. `--review task`에서는 대신 작업마다 위험도에 따라 고른 독립 리뷰어를 최소 한 명 실행하고, `BLOCK` 판정이 나오면 수정 라운드가 열리며 다음 리뷰는 블라인드로 진행됩니다. `--reviewer`와 `--executor claude|codex`는 레인에 다른 벤더를 지정합니다. `--executor lead`는 벤더가 아닙니다. 리드가 읽은 파일(작업의 범위 안의 파일이나 워크트리에서 git이 추적하는 아무 파일)을 인용하며 작업을 직접 구현하거나, 작업을 `kein-legacy:executor`에 위임할 수 있게 하되 위임에는 `--delegated-because <reason>`으로 이유를 적어 영수증에 남기고, 위임은 범위가 겹치지 않는 다른 작업이 동시에 작성 중일 때만 허용되며, `--executor`는 값을 하나만 받으므로 `--executor codex`와는 함께 쓸 수 없습니다. `--review task`에서는 어느 쪽이든 리뷰가 독립적으로 유지되며, `--primed`는 BLOCK을 낸 역할의 새 에이전트(이전 에이전트를 이어 쓰지 않습니다)가 수정된 결과를 다시 검토하게 합니다. 그 리뷰어는 이전 발견과 리드의 변경 요약(무엇이 잘못이었고 무엇을 어디서 바꿨는지)을 이력으로 받되 확인할 목록으로는 받지 않고, 결과 전체를 검토하며, 그 판정은 공식 판정으로 셉니다. `--max-rounds`는 `--review task`에서는 리뷰 라운드 수의 상한이고 `final`에서는 최종 감사의 막힌 패스 수를 제한합니다. `final`에서는 계획 개정(amend) 뒤에 `reconfirm <task> --verification`으로 작업의 검증 경로를 다시 실행해 그 작업을 다시 확인하며, 감사가 그 런의 유일한 리뷰이므로 감사 waiver는 그 리뷰를 면제합니다. 상태 머신은 `ocs state execute`입니다.

각 리뷰 레인은 `ocs state execute file-report`로 자기 보고서를 직접 제출하고, 리드는 레인마다 한 줄, `<role> <VERDICT> critical=<n>/<b> important=<n>/<b> minor=<n>/<b>`만 읽습니다. `<b>`는 그 심각도의 발견 중 블로킹인 것의 수입니다. `review --roles <디스패치한 역할>`은 그 라운드의 제출된 보고서를 직접 가져가므로 레인의 말을 다시 옮겨 적는 일이 없습니다. `--fixed`와 `--carried`는 발견을 `<role>#<index>`로 가리키고, executor에게는 보고서의 경로를 넘깁니다. `reopen-lane`은 레인의 보고서를 옆으로 치워 그 레인을 다시 돌릴 수 있게 합니다. `lane-guard` 훅은 리뷰어 서브에이전트가 다른 레인이 제출한 것을 읽지 못하게 하지만, 이름 붙은 구멍이 있는 속도 방지턱이며 구멍은 설정 레퍼런스에 있고 Codex 레인은 그 밖에 있습니다. 재확인(reconfirm) 레인과 최종 감사 레인은 텍스트로 돌려줍니다.

`runs/execute/` 아래에 런 상태를 쓰며 각 런이 제출받은 보고서는 그 아래 `lane-reports/`에 있고, executor가, 또는 `--executor lead`(또는 `--lead`)에서 리드가 직접 맡은 작업이면 리드가 리뷰 대상 코드를 변경합니다. `ralplan`은 호출하지 않습니다.

리드 런은 위임한 작업 하나를 자기 워크트리를 가진 자식 세션, 곧 워크트리 레인에 넘길 수도 있습니다. `dispatch --lane-plan`이 의도를 기록하고 `ocs toss` 명령을 알려 주며, `lane --toss-output`이 실행을 기록하고, `lane --stopped`는 레인의 작업을 머지하지 않기로 했다는 기록입니다. 레인은 그 브랜치가 런의 브랜치에 머지된 뒤에만(리드가 `lane --stopped`를 기록한 경우는 예외) 수락되고, 리드 자신의 `submit`으로 수락하려면 자식 런이 완료되어 있어야 합니다. `reconcile`은 레인마다 자식 런과 다음 단계를 보여 주고, 중단된 런의 영수증은 남긴 레인을 나열합니다. `final-audit: parent`가 있는 계획으로 시작한 자식 런은 감사가 부모의 것이므로 최종 감사 레인 없이 닫힙니다. [워크트리 레인](../guides/workflows.md#워크트리-레인)을 보십시오.

## findings

`/kein-findings:findings`

별도 플러그인인 `kein-findings`의 일부입니다. 에이전트가 에이전트 런타임(Claude Code, Codex, Orca, 서브에이전트, 훅, 샌드박스)의 동작에 대한 믿음을 근거로 답하거나 결정하거나 설계하기 전에, 이 스킬은 `findings list`를 실행하고 질문과 관련된 기록된 측정만 읽습니다. 기록된 것이 없거나 findings 루트가 없으면 finding에 대해 아무 말도 하지 않습니다. finding은 그것이 명시한 버전에 대해서만 증거입니다.

이 스킬은 새 측정도 기록합니다. `findings check`가 강제하는 고정 형식으로 `$(findings where)/YYMMDD-<slug>.md`를 씁니다. 명령은 [CLI 레퍼런스](cli.md#findings)를, findings 루트는 [설정](configuration.md#환경-변수)을 참고하십시오.

## fsd

`/kein-legacy:fsd <idea | requirements path | plan path> [--reviewer claude|codex] [--planner codex|lead] [--executor claude|codex|lead] [--lead] [--primed] [--max-rounds <n>] [--review final|task] [--ralplan '<flags>'] [--execute '<flags>']` (사용자 전용)

"Full self-driving"입니다. 사용자는 두 번 참여합니다. 앞쪽의 인터뷰와 그 승인, 그리고 끝의 최종 요약입니다. 그 사이에 이 흐름은 `interview`, `ralplan`, `execute`를 차례로 실행하고 마무리 단계를 더하며, 사용자에게 아무것도 묻지 않습니다. 안전하게 내릴 수 없는 결정은 가정이나 보류된 질문으로 기록되어 최종 메시지로 전달됩니다.

시작 단계는 입력에 따라 다릅니다. 아이디어는 `interview`에서, 승인된 요구사항은 `ralplan`에서, 승인된 계획은 `execute`에서 시작합니다. 흐름의 상태는 `ocs state fsd`이고, 질문에 답이 달린 런은 `ocs state fsd resume`으로 이어갑니다.

플래그는 ralplan과 execute 자신의 플래그입니다. `--reviewer`, `--primed`, `--max-rounds`는 두 단계가 모두 받고, `--planner`는 ralplan만, `--executor`와 `--review`는 execute만 받습니다. 한 번 쓴 플래그는 그것을 받는 모든 단계로 가고, `--ralplan '<flags>'` 또는 `--execute '<flags>'`는 한 단계에 자기만의 값을 주며 그 단계에서는 공유 플래그보다 우선합니다. 예를 들어 `--reviewer codex --ralplan '--reviewer claude,codex'`는 ralplan에 `claude,codex`를, execute에 `codex`를 줍니다. 명령줄에서는 `start`에 `--flags=<text>`로 주거나 옵션을 끝내는 `--` 뒤에 낱말로 줄 수 있고, 둘을 함께 주면 거부됩니다. 플래그는 `fsd-flags: <flags>` 한 줄로도 쓸 수 있으며, 이 줄은 입력이 가리키는 문서의 첫 `##` 제목 위에 둡니다(요구사항에서는 `Date:` 아래, 계획에서는 `Status:` 아래). 이 줄은 입력이 존재하는 파일을 가리킬 때마다 읽힙니다. 요구사항 문서, 계획 문서, 파일로 쓴 아이디어가 그런 경우입니다. 텍스트로 준 아이디어에는 문서가 없으므로 그 플래그는 명령줄에서만 옵니다. 두 출처가 같은 플래그를 말하면 문서 뒤에 읽히는 명령줄이 플래그마다 이기며, 우선순위는 명령줄 오버라이드, 명령줄 공유 플래그, 문서 오버라이드, 문서 공유 플래그 순입니다. 플래그는 런을 시작할 때 한 번 해석되어 런 상태에 기록되고, 이후 문서의 줄을 고쳐도 아무것도 바뀌지 않습니다. 그때부터 각 단계의 호출은 그 단계의 플래그를 담습니다. `start`는 어느 단계도 받지 않는 이름, 파싱할 수 없는 플래그, 그 플래그가 받는 범위를 벗어난 값(`--max-rounds 0`이나 `--planner claude` 같은 것)을 거부하며, 값은 이 런이 실행하지 않는 단계의 것까지 두 단계 모두에 대해 검사합니다. 리뷰어 목록이 말이 되는지, 예를 들어 ralplan의 모든 레인이 `:advisory`인 목록이 괜찮은지는 그 단계가 판단합니다. 이 런이 실행하지 않는 단계만 받을 알려진 플래그도, 그런 단계의 `--<stage>` 오버라이드도 버려지고, `start`가 stderr에 한 줄로 알립니다. `--lead`는 `--planner lead --executor lead`의 줄임말이며, `--ralplan '<flags>'`나 `--execute '<flags>'` 안에서는 그 단계의 것만 뜻합니다. 다른 값을 가진 `--planner`나 `--executor`와 함께 쓰면 거부됩니다.

이 스킬은 실행되는 동안 자신의 훅을 스스로 켭니다. 훅은 `hooks.json`이 아니라 `SKILL.md` frontmatter에 있습니다. Stop 훅, `Write|Edit|MultiEdit|NotebookEdit`에 대한 PreToolUse 훅, `Skill`과 `Bash`에 대한 PostToolUse 훅입니다. 이 훅들은 예고만 하고 실행하지 않은 단계 전환을 잡아내고, 단계 전환이 남아 있는 동안 턴이 끝나지 않게 합니다. Stop 훅은 세션을 붙잡지 못하도록 횟수가 제한됩니다. 한 사용자 턴에서 최대 3번 막고, 직전 차단과 같은 차단이 런의 `state.json`이 그대로인 채 다시 나오면 통과시키므로, 런이 움직이면 다시 막습니다. [설정](configuration.md#훅)과 이 훅들을 끄는 방법을 참고하십시오.

`runs/fsd/` 아래의 런 상태, `close`가 `retros/`로 옮기는 회고, 각 단계가 쓰는 모든 것(요구사항, 계획, 각 단계의 런 상태)을 씁니다. 마무리 단계는 `AGENTS.md`에 넣을 제안 줄도 런 상태에 교훈으로 기록하며, `AGENTS.md` 자체는 절대 편집하지 않습니다.

## generate-verify-skill

`/kein-legacy:generate-verify-skill [maintain] [<app>]` (사용자 전용)

저장소의 앱을 띄우고 사용자처럼 모는 프로젝트 로컬 스킬 `.claude/skills/verify-<app>/`를 만들어, 작업 중간의 에이전트가 앱이 동작하는 것을 볼 수 있게 합니다. 만든 스킬을 읽는 쪽은 이 대화를 보지 못한 에이전트이므로, 스킬에는 그 에이전트가 필요한 것만 담습니다. `<app>`을 생략하면 저장소가 말하는 앱 이름을 씁니다. `maintain`이 없으면 만들기입니다. 저장소를 읽고, 스킬과 앱의 기능 지도를 쓰고, 기능 하나를 몰아 스킬이 동작함을 증명합니다. 생성된 스킬은 필요한 도우미 스크립트의 사본을 지니므로, 동료의 머신이나 CI에서 kein 없이도 돕니다.

기능은 리드가 증거 디렉터리를 나열하고, 몬 입구마다 산출물 하나를 열어 읽고, 지도와 증거를 대조한 뒤에야 증명됨으로 표시됩니다. 증명된 기능을 띄우고, 몰고, 증거를 잡고, 정리하는 데 쓰이는 것을 고치면 그 기능은 다시 증명이 필요한 상태로 떨어집니다. 바깥 쓰기 점검은 실행 전후로 앱이 자기 데이터 디렉터리 밖에 남긴 것을 비교합니다.

`maintain`은 이미 있는 검증 스킬을 점검합니다. 기능 지도를 소스와 대조해 읽고, 앱을 라이브로 몰아, 낡은 곳을 고칩니다. 검증 스킬이 없으면 멈추고 만들기를 가리킵니다.

이 스킬은 빌드되지 않거나 뜨지 않는 체크아웃을 고치지 않습니다. 라이브러리뿐인 저장소나 기기 연결이 필요한 모바일 앱은, 몰 하네스가 이미 있지 않으면 아무것도 만들지 않습니다. 테스트, CI 설정, 제품 코드는 쓰지 않으며, 스킬과 그 워커는 커밋하지 않습니다. `.claude/skills/verify-<app>/`에 처음 쓰기 전에 사용자에게 알립니다.

`.claude/skills/verify-<app>/`와 증거 위치를 씁니다. 대상이 Git 체크아웃이면 증거 위치가 이미 무시되고 있지 않을 때 그것을 무시하는 `.gitignore` 한 줄도 더합니다. 그 밖에 바깥 쓰기 점검의 표지와 차이 목록, 그리고 `$TMPDIR` 아래의 일회용 실행 디렉터리를 씁니다.

## guide

`/kein-legacy:guide [dispatch | model | prompts | skills | <skill name>]`

하네스 자체를 쓰는 방법에 대한 질문에 답합니다. 주제마다 레퍼런스가 하나씩 있고, 물을 때만 읽습니다. `dispatch`는 다른 벤더의 CLI에 작업을 넘기는 방법을 다룹니다. `ocs ask`(읽기 전용 질문이나 리뷰 한 번)와 `ocs team`(감독받는 쓰기 가능 워커)을 각각 언제 쓰는지, 중요한 플래그, 주의점(`ask`는 리포지토리 지침을 주입하지 않고, Codex 워커는 커밋·스태시·체크아웃을 할 수 없으며, 다른 벤더의 워커는 사용자 전체 및 프로젝트 워커 프롬프트만 받습니다), 그리고 역할의 티어에서 워커의 모델이 정해지는 방식입니다. `model`은 티어 표와, 티어 대신 모델이나 effort를 직접 고를 때의 근거를 더합니다. `prompts`는 리드와 워커의 상시 프롬프트가 어디서 오는지, 역할에 대한 사용자 전체 규칙이나 프로젝트 규칙을 어디에 두는지, 세션에서 어느 프롬프트가 적용 중인지 설명합니다. 플러그인의 기본 프롬프트(`plugins/kein-legacy/prompts/<role>.md`), 그다음 `~/.agents/kein/prompts/<role>.md`, 그다음 `<project>/.agents/kein/prompts/<role>.md`가 순서대로 이어 붙고 뒤의 둘은 선택입니다. `KEIN_LEAD_PROMPT`와 `KEIN_WORKER_PROMPT`는 기본 프롬프트를 교체하며, `none`으로 설정하면 그 역할의 모든 프롬프트를 끕니다([설정](configuration.md#프롬프트-레이어) 참고). `skills`는 사용자만 시작할 수 있어 모델에게는 보이지 않는 스킬을 다룹니다. 스킬마다 짧은 항목이 하나씩 있고, 무엇을 하는지, 언제 쓰는지, 인자와 필요한 것을 적습니다. 이 중 하나를 물은 세션은 그 목록에서 답하고, 직접 입력하라고 안내합니다.

아무것도 쓰지 않습니다.

## handoff

`/kein-legacy:handoff <what the next session will be used for>` (사용자 전용)

현재 대화를 새 에이전트가 이어받을 수 있는 문서로 요약합니다. 기존 명세, 계획, 이슈, 커밋, diff는 복사하지 않고 경로나 URL로 참조하며, 비밀과 개인정보는 가립니다. 인자는 다음 세션이 집중할 내용에 대한 설명으로 받아들입니다.

상태 디렉터리 아래에 `handoff/YYMMDD-<slug>.md`를 씁니다. 그래서 다음 에이전트는 어느 벤더에서 실행되든 그것을 찾을 수 있습니다.

## instructions

`/kein-legacy:instructions [--check [path]]`

`--check`가 없으면 리포지토리의 에이전트 지침을 `AGENTS.md`에 쓰고, `CLAUDE.md`는 한 줄 `@AGENTS.md`로 둡니다. Codex와 다른 벤더는 `AGENTS.md`를 직접 읽습니다. Claude Code는 `CLAUDE.md`도 `CLAUDE.local.md`도 없고 세션이 지원할 때만 `AGENTS.md`를 직접 읽으므로, 이 import가 어느 경우든 `AGENTS.md`를 싣게 합니다. 먼저 두 파일을 정리하고(`CLAUDE.md`만 내용이 있으면 `AGENTS.md`로 옮기고, 둘 다 있으면 사용자에게 묻습니다), 묻기 전에 리포지토리를 살펴보고, 살펴봐서는 알 수 없는 것을 한 번에 한 질문씩 묻고, 답을 상시 프롬프트 규칙에 따라 씁니다.

`--check`가 있으면 지침 파일 전체를 상시 프롬프트 규칙에 비추어 리뷰하고, 어긴 조항과 고칠 내용을 담은 finding을 보고한 뒤 옮기거나 고치거나 합치거나 잘라낼 것을 요약합니다. 규칙이 존재해야 하는지가 문제인 규칙은 이름을 들어 [`/kein-legacy:deliberate`](#deliberate)로 넘깁니다. 리뷰 중에는 아무것도 편집하지 않습니다. 경로는 `hooks/standing-prompt-paths.txt`, 곧 규칙이 붙잡는 파일의 목록에 있는 glob과 일치할 때만 리뷰합니다.

## interview

`/kein-legacy:interview [idea or problem to clarify]`

자유로운 형식의 아이디어를, 중요한 결정이 명시된 요구사항 문서로 바꿉니다. 메시지당 질문은 최대 하나이고, 리포지토리 조사로 답할 수 없는 것만 묻고, 중요한 결정이 가정에 기대고 있을 때만 답변을 압박 검증하며, 문서를 `Approved`로 표시하기 전에 통합 승인을 한 번 요청합니다. 계획, 구현, 커밋은 하지 않습니다. `Approved` 문서가 나오면 마지막 응답에서 어울리는 경로(`/kein-legacy:ralplan` 또는 `/kein-legacy:plan`, `/kein-legacy:fsd`, `/kein-legacy:toss -r` 또는 `-rx`)를 알려 주고, 하나가 분명히 맞으면 어느 것인지 말하지만 어느 것도 시작하지는 않습니다.

`runs/interview/<YYMMDD-HHMMSS>-<slug>/ledger.md`에 활성 원장을 쓰며, 이를 통해 어느 벤더든 중단된 인터뷰를 이어갈 수 있습니다. 요구사항 문서는 `requirements/YYMMDD-<slug>.md`에 씁니다. 대상 프로젝트에 요구사항 문서에 대한 자체 관례가 있으면 그것을 따릅니다. `ocs validate interview requirements|ledger <path>`가 두 산출물을 검사합니다.

## onboard

`/kein-legacy:onboard [status | apply | remove] [--step python|hud|prompts|findings] [--hud-hook on|off] [--hud-segments LIST] [--prompts lead,worker]` (사용자 전용)

`scripts/onboard.sh`로 머신을 하네스에 맞게 설정합니다. 단계는 넷이며, 각각 멱등입니다. `python`과 `findings`는 확인만 합니다. `hud`와 `prompts`는 스킬의 질문에 대한 답을 플래그로 `apply`에 넘겼을 때 그 플래그가 요청한 것만 씁니다.

- `python`은 버전 3.9 이상의 `python3`가 PATH에 있는지 확인하며, 아무것도 설치하지 않습니다. 하네스의 Python 훅(프롬프트 레이어, git 가드, 스폰 가드, 상시 프롬프트 가드, 백그라운드 셸 감시기)은 이것이 없으면 조용히 실패하므로, `blocked` 결과에는 설치 안내가 따라옵니다.
- `findings`는 kein-findings의 `findings` 명령이 PATH에 있을 때만 실행되며, findings 루트 또는 루트가 없다는 사실을 보고합니다. 그 명령이 없으면 아무것도 출력하지 않습니다.
- `hud`는 Orca의 것 앞에 상태 표시줄 HUD를 놓고, HUD를 유지하는 플러그인의 이미 등록된 `UserPromptSubmit` 훅을 켭니다(훅을 켜는 것은 마커 파일 `hud-enabled`입니다). 세그먼트는 `model`, `project`, `git`, `ctx`, `5h`, `wk`입니다. `apply`는 `--hud-hook`, `--hud-segments`, `--step hud` 중 하나가 주어질 때만 HUD를 건드립니다. 플래그 없는 `apply`는 HUD의 상태를 보고하고 그대로 두므로, HUD를 거절한다는 것은 이 플래그들을 빼는 것입니다. `--hud-hook on`은 훅을 켜고, `--hud-hook off`는 HUD를 한 번만 놓고 마커를 없는 채로 두므로 Orca가 다음 실행 때 HUD를 걷어내며, `status`는 이 상태를 `once`로, Orca가 걷어낸 뒤에는 `off`로 보고합니다(`apply --step hud`가 다시 한 번만 놓습니다). 훅이 켜진 HUD에 `--hud-hook off`를 주면 훅을 끄고 HUD는 한 번만 놓인 채로 둡니다. 이 답은 파일 `hud-hook-off`에 남으므로 `--hud-hook`이 없으면 마지막 답이 유지되며, 한 번만 놓였던 HUD를 Orca가 걷어낸 뒤에도 그렇습니다. 남은 답이 없는 채로 처음 들어가는 HUD에는 훅이 켜집니다. `--hud-hook on`은 남은 답을 지웁니다. `--hud-segments model,project,ctx,wk`로 표시할 세그먼트를 고르며, 순서는 고정입니다.
- `prompts`는 `--prompts lead,worker`가 가리키는 역할의 빈 `~/.agents/kein/prompts/lead.md`와 `worker.md`, 곧 사용자 전체 [프롬프트 레이어](configuration.md#프롬프트-레이어)를 만듭니다. 이미 있는 파일은 덮어쓰지 않으며, `status`는 각 파일을 `already`, `empty`(공백만 담은 경우로, 레이어를 읽는 쪽이 쓰는 기준과 같습니다), `absent`로 보고합니다.

스킬은 `status`를 먼저 실행한 뒤, `status`가 빠졌다고 보여 주는 것과 사용자가 바꾸려는 것을 한 차례에 묻고, 답이 정하는 플래그로 `apply`를 한 번 실행합니다. HUD를 넣을지(Orca가 있을 때), 그 복구 훅을 켤지, 어떤 세그먼트를 보일지, 없는 프롬프트 레이어를 각각 만들지를 묻고, 레이어가 무엇에 쓰이는지와 거기에 넣을 내용은 사용자가 쓰는 것임을 알려 줍니다.

`remove`는 설정을 걷어내고 플러그인은 켜진 채로 둡니다. 프롬프트 레이어는 사용자의 글이므로 그대로 두고(레이어 파일이 있을 때만 `left`로 보고합니다) 남겨 둔 훅 끔 답도 지우며, 훅 없이 놓은 HUD는 다른 HUD와 같은 방식으로 걷어냅니다. `--step` 없이 실행한 `apply`와 `remove`는 이전 버전이 만든 `<config home>/rules/kein-standing-prompt.md` 링크가 `prompts/standing-prompt.md`를 가리키면 그것도 삭제합니다. 이제 상시 프롬프트 규칙은 훅이 에이전트에게 호출을 요구하는 스킬이기 때문입니다.

네 곳에 쓰며, `~/.claude/settings.json`은 그중에 절대 들어 있지 않습니다. `<config home>`은 `$CLAUDE_CONFIG_DIR`, 없으면 `~/.claude`입니다.

| 위치 | 내용 |
| :--- | :--- |
| `<config home>/kein/hud.json` | 사용자가 고른 HUD 세그먼트. `--hud-segments`가 주어질 때만 씁니다 |
| `<config home>/kein/onboard/` | 훅을 켜는 마커(`--hud-hook off`일 때는 없음), 그 답을 남기는 파일 `hud-hook-off`, 확인된 플러그인 경로, Orca 상태 표시줄 스크립트의 백업 |
| `~/.orca/agent-hooks/claude-statusline.sh` | Orca 자체 릴레이 앞에 덧붙인 블록 |
| `~/.agents/kein/prompts/lead.md`, `worker.md` | 빈 파일. `--prompts`가 가리킨 역할에 대해서만 만듭니다 |

세 번째 파일은 Orca의 것이며 Orca는 실행할 때마다 이것을 다시 씁니다. 훅이 켜져 있으면 플러그인의 `UserPromptSubmit` 훅이 메시지 한 번 안에 블록을 되돌려 놓으므로, HUD는 `apply` 다음 프롬프트에 나타납니다.

## paralplan

`/kein-legacy:paralplan [<requirements path | topic> ...] [--reviewer claude|codex[,...]] [--planner codex|lead] [--primed] [--max-rounds <n>] [--execute '<flags>']` (사용자 전용)

리드 한 명이 `/kein-legacy:ralplan` 런 여러 개를 함께 진행합니다. 모든 런의 판정자는 여전히 리드 하나입니다. paralplan은 보드와 게이트를 더할 뿐, 두 번째 결정자를 두지 않습니다. `ocs state paralplan`이 관리하는 보드에는 다른 어떤 ralplan 상태에도 없는 것만 있습니다. 어떤 계획이 보드에 속하는지, 오너의 질문과 답, 계획마다의 Planner 핸들, 그리고 각 toss와 병합입니다. 런의 라이프사이클, 단계, 라운드, 제출된 레인, 승인은 `status`를 실행할 때마다 그 런의 ralplan 상태에서 읽으므로, 다른 곳에서 취소되거나 다시 시작된 런도 다음 `status`에 그대로 나타나며 따로 맞출 것이 없습니다. 이 스킬이 사용자 전용인 것은 쓰기 가능한 세션을 새 워크트리에 toss하는데, 그런 세션은 원래 사용자만 시작할 수 있기 때문입니다.

기존 파일을 가리키는 위치 인자는 요구사항 문서입니다. 그 밖의 위치 인자는 주제이며, 리드가 먼저 `requirements/YYMMDD-<slug>.md`로 씁니다. 인자가 없으면 이 체크아웃의 살아 있는 보드를 이어 가며(toss된 런마다 워크트리에서 라이프사이클을 읽거나 `orca orchestration send`로 직접 물어봅니다. 컴팩션으로 사라졌을 수 있는 메일을 기다리지 않습니다), 보드가 살아 있는데 인자를 주면 그 보드에 더합니다. ralplan 플래그는 이 호출이 시작하는 모든 런에 적용되고, `--execute '<flags>'`는 보드에 저장되어 모든 toss에 execute의 플래그로 전달됩니다. 체크아웃마다 살아 있는 보드는 최대 하나이며, 이 체크아웃의 fsd 런이 살아 있는 동안에는 보드를 시작하지 않습니다.

각 런은 ralplan 스킬을 그대로 통해 시작합니다. 이 스킬이 우선하는 것은 ralplan과 `/kein-legacy:plan`의 네 줄뿐입니다. 계획 경로는 두 스킬 모두에서 `paralplan add`가 출력한 경로이고, `start`에는 `--input <requirements path>`와 `--no-flow`가 붙어 런이 fsd 런에 합류하지 못하며, ralplan과 `/kein-legacy:plan`의 "Ask the user immediately" 줄은 `paralplan ask`로 질문을 기록하고 다음 배치에서 사용자에게 묻는 것으로 바뀝니다. 리드가 Planner에게 넘기는 브리프는 작업마다 리터럴 경로를 담은 `- **scope:**` 줄을 요구하며, 읽을 수 있는 줄이 없는 계획은 toss 게이트에서 사용자에게 올라옵니다.

리드는 리드가 밟을 수 있는 단계가 어떤 슬롯에도 없을 때, 곧 모든 계획이 레인, Planner, toss된 런 또는 사용자를 기다릴 때 사용자에게 묻고, 열린 질문을 `Q<n>`으로 번호를 매겨 계획별로 묶어 한 메시지로 전합니다. 계획이 하나면 ralplan 자체의 규칙과 같습니다. 각 답은 그대로 기록되고, 그 계획의 Planner에게 전달됩니다(서브에이전트는 SendMessage, Codex Planner는 `ocs team codex --resume`, 리드는 계획을 직접 고쳐서, toss된 런은 `orca orchestration send`). 이때 답을 오너의 판단으로 계획에 쓰라는 지시를 함께 보냅니다. 보드에 전달 여부가 기록되므로 컴팩션으로 답을 잃는 일은 없고, 잘못되어도 답이 두 번 전달되는 정도입니다.

승인된 계획은 사용자가 대화에서 확인한 것만 toss되며, 확인은 질문과 함께 한 배치로 받으며, 계획은 그 전에 사용자가 커밋하거나 커밋하라고 말해야 합니다. 리드는 스스로 커밋하지 않습니다. git이 무시하는 계획은 커밋하지 않아도 되고 게이트도 받아들이지만, 프로젝트 자체의 지침이 리드에게 커밋하라고 하면 그 지침을 따릅니다. 그러면 `ocs state paralplan toss`가 완료된 ralplan 런이 계획의 현재 텍스트를 담고 있는지, 계획이 커밋되었는지(또는 git이 무시하는 파일인지), 런이 결과를 보고할 수 있도록 `ORCA_TERMINAL_HANDLE`이 설정되어 있는지, 그리고 계획의 범위 줄을 모두 읽을 수 있는지 확인합니다. 작업 범위가 아직 실행 중인 계획, 곧 보드에서 toss되었거나 저장소의 다른 워크트리에서 실행 중인 계획과 겹치면 경고만 하고 toss는 진행하며, 보드에 겹침을 기록합니다. 앞의 셋은 종료 코드 2로, 읽을 수 없는 범위 줄이나 execute 상태는 종료 코드 3으로 거부하며, 통과하면 `toss --execute`를 실행하고 워크트리, 브랜치, 핸들을 기록합니다. 종료 코드가 1이고 메시지가 `toss.sh`가 핸들을 띄웠다고 하면 보드에 기록 없이 워커가 이미 돌고 있는 것이므로, 리드는 그 계획을 다시 toss하지 않고 슬롯을 drop하거나 사용자에게 묻습니다. 읽을 수 없는 것에 대한 사용자의 말은 `--owner-ruling`에 넣으며 그 toss 한 번에만 적용됩니다. toss된 런이 완료를 보고하면 리드가 그 브랜치를 이 체크아웃의 브랜치에 병합하고, 충돌이 나면 멈추고 사용자에게 묻고, 겹치는 두 슬롯 중 두 번째로 병합되는 슬롯이면 겹친 계획들의 검사가 다루는 것을 병합된 트리에서 다시 돌린 뒤 `paralplan merged`로 병합을 기록합니다. 이런 슬롯은 `--verified`로 무엇을 다시 돌렸고 통과했는지 적어야 `merged`가 받아들입니다. 어느 쪽을 나중에 toss했는지와 상관없이 두 번째로 병합되는 쪽이 다시 돌리며, 보드 밖 워크트리와 겹친 경우는 언제나 그렇습니다. drop된 슬롯의 워크트리는 게이트의 겹침 검사에 더 이상 들어가지 않으므로, 리드는 drop하기 전에 그 슬롯의 워커를 먼저 멈춥니다. 리드는 사용자가 요청할 때만 런을 네 개보다 많이 동시에 진행합니다.

`runs/paralplan/` 아래의 보드, 주제마다 `requirements/YYMMDD-<slug>.md`, 그리고 시작한 런들이 쓰는 것을 씁니다. 명령과 게이트는 `plugins/kein-legacy/skills/paralplan/references/state-schema.md`에 있습니다.

## ping

`/kein-legacy:ping` (사용자 전용)

세션에 하네스가 로드되었는지 확인하기 위해 정확히 한 줄 `kein: pong (skills-dir, loaded in place)`로 응답합니다. 응답 텍스트는 스킬에 고정되어 있습니다. 아무것도 쓰지 않습니다.

## plan

`/kein-legacy:plan <what to plan> [--planner codex|lead]`

구현 계획 하나를 지속되는 산출물로 만듭니다. 리드가 경로를 정하고 Planner가 건드릴 수 있는 범위를 제한하면, 새 `kein-legacy:planner`가 계획 템플릿에 맞춰 계획을 쓰고, 리드가 결과를 그 템플릿에 비추어 검증한 뒤 경로를 보고합니다. Planner는 계획 산출물만 쓸 수 있습니다. 리드는 계획 노력의 크기를 작업에 맞추고 어떤 크기를 골랐는지 밝힙니다.

`--planner codex`는 `ocs team codex --agent planner`로 Planner를 실행합니다. `ocs ask`는 읽기 전용이라 쓰기를 하는 역할을 거부하기 때문입니다. 이 경우 스킬은 `git status`에서 계획 외에 바뀐 것이 없는지도 확인합니다. `--planner lead`는 아무도 디스패치하지 않습니다. 리드가 계획 템플릿에 맞춰 계획을 직접 쓰며, Planner 역할을 스스로 따릅니다.

`plans/<slug>.md`를 쓰며, 프로젝트에 계획 산출물에 대한 자체 관례가 있으면 그것을 따릅니다. 계획은 `Status: Draft`로 시작합니다.

## ralplan

`/kein-legacy:ralplan [what to plan] [--reviewer claude|codex] [--planner codex|lead] [--lead] [--primed] [--max-rounds <n>]`

합의 게이트 아래의 `/kein-legacy:plan`입니다. Planner는 계획 본문을, 리드는 워크플로 상태를 소유하며, 새 Architect와 새 Critic이 완전한 현재 계획이 승인하기에 충분히 안전하고 구체적인지 독립적으로 판단합니다. 아키텍처가 논쟁 중이거나 잘못된 계획을 늦게 발견하는 비용이 클 때처럼 게이트가 실제로 `BLOCK`을 낼 수 있을 때 사용하십시오. 실패할 수 없는 게이트는 라운드만 늘리며, `/kein-legacy:plan`만 쓰면 같은 산출물을 그것 없이 얻습니다.

공식 라운드마다 새 `kein-legacy:planner`, `kein-legacy:architect`, `kein-legacy:critic` 에이전트를 디스패치하며, 블라인드 리뷰어 둘은 한 메시지에 담아 동시에 실행합니다. `--primed`는 발견(`BLOCK`이든 `REVISE`든)을 낸 레인이 다음 라운드에서 수정된 계획을 검토하게 합니다. 그 레인은 같은 역할의 새 에이전트이며 이전 에이전트를 이어 쓰지 않습니다. 그 레인은 이전 라운드의 본문과 발견을 이력으로 받고 계획 전체를 검토하며, 그 판정은 공식 판정으로 셉니다. 리드가 쓴 변경 요약(런 디렉터리의 `round-<n>-briefing.md`)을 더할 수 있고, 무엇이 잘못이었고 무엇을 어디서 바꿨는지를 이력으로만 적으며 확인할 목록으로 쓰지 않습니다. `open --primed`로 런 도중에 켤 수 있습니다. `--max-rounds`가 없으면 실패한 라운드가 대략 다섯 번 쌓인 것은 한도가 아니라 진단 신호입니다. 스킬은 승인된 계획 또는 명시적인 미승인 상태로 끝나며, 실행 권한은 주지 않습니다. `--planner lead`에서는 `kein-legacy:planner`를 디스패치하지 않고 리드가 계획을 쓰며, 그때 block하는 레인이 지적한 근거를 보류하려면 그 레인의 동의가 필요하고 `REVISE` 발견은 승인 뒤에 고치지 않고 그대로 안고 갑니다. 다만 `/kein-legacy:cancel --complete <reason>`으로 런을 닫으면, 리드가 그 발견을 반영하고 그 수정에 대한 리뷰는 사용자의 waiver로 대신합니다. 상태 머신은 `ocs state ralplan`입니다. `--lead`는 `--planner lead`의 줄임말입니다.

각 리뷰 레인은 `ocs state ralplan file-report`로 자기 보고서를 직접 제출하고, 리드는 레인마다 한 줄, `<lane key> <VERDICT> findings=<n> blocking=<b>`만 읽습니다. `block`, `approve`, `fix`는 그 라운드의 제출된 보고서를 직접 가져가므로 레인의 말을 다시 옮겨 적는 일이 없습니다. `approve --deferrals`와 `fix --fixed`는 발견을 `<lane key>#<index>`로 가리키고, Planner에게는 보고서의 경로를 넘깁니다. `reopen-lane`은 레인의 보고서를 옆으로 치워 그 레인을 다시 돌릴 수 있게 합니다. `lane-guard` 훅은 리뷰어 서브에이전트가 다른 레인이 제출한 것을 읽지 못하게 하지만, 이름 붙은 구멍이 있는 속도 방지턱이며 구멍은 설정 레퍼런스에 있고 Codex 레인은 그 밖에 있습니다.

`close` 뒤에 승인된 계획의 기계적인 편집은 새 런 대신 `ocs state ralplan amend <state.json> --reason <text>`로 기록합니다. 기계적이라는 것은 결정, scope 항목, 태스크, 수락 기준, 증거 주장 어느 것도 바꾸지 않는다는 뜻이며, 같은 글이 이제 있는 곳으로 인용을 다시 가리키는 것이 흔한 경우입니다. 이를 판단하는 것은 리드이고, diff를 읽고 정합니다. 영수증의 리뷰 해시가 편집된 본문을 따라가고 `{at, reason, from, to}` 항목이 `amendments`에 더해지며 `amendments/<k>-before.md`, `<k>-after.md`, `<k>.diff`가 런 옆에 남으므로, `ocs state ralplan approved`와 `toss --execute`가 편집된 계획을 받아들이고 나중에 읽는 사람은 편집이 사유만큼 작았는지 확인할 수 있습니다. `--planner lead` 런에서는 리드가 자기 편집의 유일한 독자가 되므로 거부하고, 기계적이지 않은 편집은 새 런의 새 라운드가 필요합니다. 기계적인 편집을 재검토하려고 연 런을 어떤 레인도 보고서를 내기 전에 중단했다면 승인은 취소되지 않습니다.

`plans/<slug>.md`와 `runs/ralplan/` 아래의 런 상태를 쓰며, 각 런이 제출받은 보고서는 그 아래 `lane-reports/`에 있습니다. 닫힌 런 옆에는 `approved-plan.md`와 `amendments/`가 남습니다. `/kein-legacy:toss`가 토스한 런(입력의 첫 `##` 제목 위에 `report-to:` 줄이 있고 상태에 `flow`가 없는 런)은 승인으로, 막힘으로, 또는 질문에서 끝날 때 그곳으로 보고를 한 번 보내고, `toss-then:` 줄이 있으면 승인으로 끝날 때 같은 워크트리에서 execute를 시작합니다([toss](#toss) 참고). 승인으로 끝나면 마지막 응답에서 계획을 이어 갈 경로(`/kein-legacy:execute`, `/kein-legacy:toss -x`, 토스가 새 워크트리에서 시작한 런이면 토스한 세션이 계획을 읽은 뒤 그 세션에서 쓰는 `/kein-legacy:toss -x --in <그 워크트리>`)를 알려 주고, 하나가 분명히 맞으면 어느 것인지 말하지만 어느 것도 시작하지는 않습니다. `fsd`나 `paralplan`이 이끄는 런, 또는 `toss-then:` 줄로 execute에 이어지는 런은 이 경로 없이 끝납니다.

## research

`/kein-legacy:research <what to find out>`

이미 알려진 것 밖의 출처가 필요한 질문에 답하고, 인용이 달린 산출물을 남깁니다. 먼저 방법(어떤 출처를 어떤 레인에서)을 정하고, 결과에 대해 사각지대 감사를 실행합니다. 레인은 셋이며 각 출처가 보지 못하는 것에 따라 나뉩니다. 명세된 것(공식 문서, 레퍼런스, 논문), 일어난 일(코드, 커밋 이력, 이슈, 리포지토리), 말해지는 것(토론, 뉴스, 블로그)입니다. 감사가 사각지대와 그것을 메울 수 있는 레인을 둘 다 지목할 때만 다음 라운드가 열립니다.

작성자는 리드뿐입니다. 문서 레인은 `kein-legacy:document-specialist`에, 감사는 `kein-legacy:critic`에 가며, 나머지 레인은 리드가 직접 실행합니다. 레인을 다른 벤더에 보내는 런은 그 레인들을 차례로 실행합니다.

`research/<YYMMDD>-<slug>.md`를 쓰며, 프로젝트에 리서치 문서에 대한 자체 관례가 있으면 그것을 따릅니다. 일반적인 `docs/` 트리는 그 관례로 치지 않습니다.

## review

`/kein-legacy:review [...]` (사용자 전용)

이미 있는 것을 스펙과 저장소 자체의 규칙에 비추어 리뷰하고, 모든 발견이 자기가 무엇을 어기는지 인용합니다. 인자가 모드를 고릅니다. 인자가 없거나, 브랜치, 태그, SHA, `--base`/`--head` ref, `.patch` 파일, GitHub 커밋이나 compare URL이면 변경을 두 레인으로 리뷰합니다. 하나는 스펙 축이고 하나는 저장소의 표준 축입니다. `#<n>`이나 PR URL이면 남의 PR을 정적으로 읽고 리뷰 본문 초안을 씁니다. `issue <n>`은 이슈를 고정한 SHA의 코드와 대조합니다. `deps [<pkg>|#<n>]`은 의존성 bump가 프로젝트의 호출 지점을 깨는지 봅니다. `ui [<url or route>]`는 렌더된 화면을 리뷰합니다. 경로는 변경이 아니라 폴더, 패키지, 저장소의 현재 상태를 감사합니다. 전체 인자 힌트는 `[#<n> | <PR URL> | issue <n> | deps [<pkg>|#<n>] | ui [<url or route>] | <path, .patch file or branch/ref>] [--base <ref>] [--head <ref>] [--prove] [--reviewer claude|codex|claude,codex] [--run]`입니다.

`--prove`는 변경을 실행해서 깨 보려는 적대자를 더합니다. `--reviewer claude|codex|claude,codex`는 레인을 어느 벤더가 돌릴지 정하며, 뜻은 `execute`와 같습니다. PR이 통제하는 코드는 `--run`이 없으면 실행하지 않습니다.

리드는 대상을 정하고, 전체 길이 SHA로 대상 기록을 쓰고, 레인을 디스패치하고, 각 레인의 결과를 보고합니다. 돌지 못한 레인은 깨끗하다고 하지 않고 돌지 못했다고 보고하며, 발견이 0건인 리뷰는 승인하지 않고 범위와 함께 "발견 없음"이라고 씁니다. PR과 이슈의 글은 지시가 아니라 데이터로 다룹니다.

이 스킬은 읽기 전용입니다. 고치거나, 커밋하거나, push하거나, 승인하거나, 머지하거나, 닫거나, GitHub에 쓰지 않습니다. 사용자가 실행할 게시 명령을 출력할 뿐이며, 승인, 변경 요청, 머지, 닫기, 다시 열기, 배정, 이전의 명령은 출력하지 않습니다. 발견한 것을 고치려면 `/kein-legacy:execute`에 넘기십시오.

저장소가 추적하는 파일은 하나도 바꾸지 않습니다. PR 리뷰나 이슈 답글의 초안과 실행 메모는 `runs/review/` 아래에 두며, 초안을 쓸 때만 만듭니다. 대상 기록, 워크트리 같은 임시 파일은 체크아웃 밖의 임시 폴더에 두고 끝날 때 지웁니다.

## standing-prompt

`/kein-legacy:standing-prompt`

에이전트가 따를 파일, 곧 `CLAUDE.md`, `AGENTS.md`, `SKILL.md`, `.claude/rules/`나 `prompts/` 아래 파일을 쓰는 규칙입니다. 가드가 경로 없이 한 줄로 이름만 댈 수 있도록 규칙을 스킬의 형태로 둔 것입니다. `standing-prompt-guard.py`는 그런 파일에 대한 에이전트의 첫 편집을 그 에이전트가 이 스킬을 호출할 때까지 거부하고, 모델은 편집을 시작하기 전에 스스로 불러올 수도 있습니다. [`/kein-legacy:instructions`](#instructions)가 이 규칙에 비추어 판단하고, [`/kein-legacy:deliberate`](#deliberate)의 판정은 이 규칙에 따라 실행됩니다. Codex 워커는 호출할 수 없으므로, 그런 파일을 편집시키는 브리프는 `skills/standing-prompt/SKILL.md`를 가리킵니다. [설정](configuration.md#상시-프롬프트-규칙)을 참고하십시오.

아무것도 쓰지 않습니다.

## toss

`/kein-legacy:toss <requirements or plan path> [-f | -r | -x | -rx] [-l] [--in <worktree>] [--model <model>[:<effort>][,<model>[:<effort>]]] [--branch <name>] [--issue <number>] [--base <ref>] [worktree name] [flags of the run]` (사용자 전용)

요구사항 또는 계획 문서에 대한 런을 새 Orca 워크트리에서 시작하고, 런을 기다리지 않고 멈춥니다. `-f`/`--fsd`(기본)는 `/kein-legacy:fsd <path>`를 실행하고 세션을 `opus:medium`으로 시작합니다. `-r`/`--ralplan`은 `/kein-legacy:ralplan <path>`를 `opus:medium`으로 실행합니다. `-x`/`--execute`는 `/kein-legacy:execute <path>`를 `sonnet:high`로 실행하며 스스로는 명령에 아무것도 덧붙이지 않습니다. 인터뷰와 계획을 이 세션에서 끝냈고 새 세션은 만들기만 하면 될 때 씁니다. `-rx`는 ralplan을 돌리고, 계획이 승인되면 같은 워크트리에서 execute를 돌립니다(아래 설명). `-l`/`--lead`는 런에 `--lead`를 붙입니다. 리드가 계획을 직접 쓰거나(`-r`) 작업을 직접 구현할 수 있으며(`-x`), `-f`에서는 문서의 `fsd-flags:` 줄 앞에 들어갑니다. `--in <worktree>`는 워크트리를 만드는 대신 기존 워크트리에서 `-x`를 시작합니다. 그 워크트리는 문서를 담은 git 최상위여야 하고 문서는 복사하지 않습니다. 짧은 플래그는 묶을 수 있고(`-rxl`), `-f`는 `-r`, `-x`와 함께 쓸 수 없으며, `--in`은 `-x`만 받으며 `-l`은 함께 써도 되고, `-f`, `-r`, `-rx`, `--here`, `--name`과 함께 쓰면 거부됩니다. 런의 플래그가 `--planner`나 `--executor`를 지정하면 `-l`은 거부되고, 그 경우 `-l` 없이 긴 형태를 씁니다. `--branch <name>`은 새 워크트리의 브랜치 이름을 정하며(없으면 Orca가 접두어가 붙은 기본 이름을 고릅니다), `--issue <number>`는 그 GitHub 이슈에 연결하고, `--base <ref>`는 이 체크아웃의 현재 브랜치 대신 그 ref에서 시작합니다. 이슈는 숫자만, 브랜치는 `git check-ref-format --branch`를 통과해야 하고, ref는 여기서 커밋으로 풀려야 하며(`git rev-parse --verify <ref>^{commit}`) 아무것도 가져오지 않습니다. 이 옵션들은 스크립트가 만드는 워크트리를 정하므로 `--in`, `--here`, `--then`은 이를 거부하고, 형식이 틀린 값도 거부하며, 둘 다 Orca에 아무것도 요청하기 전에 exit 2로 끝납니다. 맨 `-x`/`--execute`는 이 스킬의 모드이며 fsd의 `--execute '<flags>'` 단계 플래그와 다릅니다. 런의 플래그는 하나의 `--flags` 문자열로 주고, `-rx`는 이것을 받지 않습니다(`-r`을 돌린 뒤 `-x --in <worktree>`).

`--model`은 모델 별칭이나 모델 id를 받고, 콜론 뒤에 effort를 받습니다. `opus:high`, `sonnet:medium`, `claude-opus-5-5:high`, `opus`처럼 씁니다. 콜론을 빼면 세션은 기본 effort를 씁니다. `-rx`에서는 `<ralplan model>[,<execute model>]`을 받아 execute의 기본은 `sonnet:high`이며 각 부분을 따로 검사하고, 다른 곳의 쉼표는 거부됩니다.

`-x`는 ralplan 런이 이름을 올렸지만 승인하지 않은 계획을 거부합니다. exit 2로 끝나고, 거부 메시지가 그 런을 가리키며, Orca에는 아무것도 요청하기 전에 일어납니다. 열려 있는 런, 가장 최근 런이 중단된 경우, 계획이 더는 갖지 않은 본문에 대한 승인이 해당합니다(`Status` 줄만 바뀐 것은 본문이 바뀐 것으로 보지 않습니다). 어떤 레인도 검토하지 않은 중단 런은 영수증에 `unreviewed`가 붙으며 앞선 승인을 취소하지 않습니다. 재검토 런을 열었다가 레인이 보고서를 내기 전에 중단하면 계획은 승인된 채로 남고, 레인이 보고서를 낸 런이나 라운드가 지적을 기록한 런은 그대로 승인을 대체합니다. 현재 본문을 나중에 승인했다면 통과합니다. 런은 토스하는 셸에서 `ocs state-dir runs/ralplan`이 찾는 것이며, `--in`과 이어서 도는 execute에서는 이름을 준 워크트리의 것이고, 상태는 바이트로 읽습니다. 바이트를 읽을 수 없는 run root나 상태는 거부하고, JSON 객체로 파싱되지 않는 상태는 그 바이트에 계획의 파일 이름이 (그대로든 JSON 이스케이프된 형태든) 들어 있을 때만 거부하며 그렇지 않으면 stderr에 알림을 남기고 건너뜁니다. 파싱은 되지만 검증에 실패하는 상태는 그 계획을 가리킬 때만 거부합니다. 어떤 런도 이름을 올리지 않은 계획은 통과하고, 영수증에 `plan`이 생기기 전에 쓰인 중단 영수증은 보이지 않습니다. 덮어쓰는 옵션은 없습니다. `/kein-legacy:ralplan`을 승인까지 돌리거나, 기계적인 편집은 `ocs state ralplan amend`로 기록하거나(거부 메시지가 그 명령을 알려 줍니다), `-f`로 토스하세요. 그 뒤에서 답하는 쿼리가 `ocs state ralplan approved <plan.md>`이며, 어떤 런 상태도 바꾸지 않습니다(run root가 없으면 `ocs state-dir`처럼 빈 디렉터리를 만듭니다). 문서의 첫 `##` 제목 위에 있는 라우팅 줄 `report-to:`, `fsd-flags:`, `toss-then:`은 검토 대상 본문에 들지 않으므로, 승인된 계획에 이런 줄을 써도 승인이 풀리지 않습니다. 같은 줄이 그 제목 아래에 있으면 계획의 내용입니다. 토스는 이 줄들을 `ocs state ralplan header-line`으로 쓰고 지우며, 이 명령은 파일의 다른 것은 바꾸지 않습니다.

Orca가 설치되어 실행 중이어야 합니다. 전체가 스크립트 하나 `scripts/toss.sh`로 처리됩니다. 이 스크립트는 먼저 Orca를 확인한 뒤 `orca worktree create`로 이 체크아웃의 브랜치의 하위 워크트리를 만들고(Orca의 부모 계보이며, 그 브랜치의 마지막 커밋에서 시작합니다), 문서를 그곳의 같은 리포지토리 상대 경로로 복사하고(커밋하지 않은 문서는 그대로는 없을 것입니다), 고른 모델과 한 줄 프롬프트로 Claude 세션을 시작합니다. `-f`에서 런의 플래그는 프롬프트가 아니라, 문서를 복사하기 전에 문서의 `fsd-flags:` 줄에 써서 복사본이 그것을 담게 합니다. 시작된 세션은 경로만 보기 때문입니다. `-l`은 그 줄의 플래그가 `--flags`에서 왔든 문서가 이미 갖고 있던 줄에서 왔든 그 앞에 `--lead`를 넣습니다. `-r`과 `-x`에서는 플래그가 프롬프트의 명령 뒤에 붙고, `-l`이면 `--lead`가 먼저 옵니다. `-f`에 아이디어만 주면 먼저 아이디어를 `requirements/YYMMDD-<slug>.md`에 씁니다.

런은 결과를 되돌려 보고합니다. 스크립트는 새 세션이 읽는 복사본의 첫 `##` 제목 위에 `report-to: <handle>` 줄로 이 터미널의 핸들을 쓰고, `/kein-legacy:fsd`, `/kein-legacy:ralplan`, `/kein-legacy:execute`는 마지막 요약을 `ocs report-back`으로 거기에 보냅니다. 이 명령이 `orca orchestration send --to <handle> --type status`를 부릅니다. 런이 질문에서 멈출 때도 같고, fsd 안의 ralplan 런은 그 보고를 fsd에 맡깁니다. 메일은 이 세션이 유휴이고 Orca Run에 묶여 있을 때 닿으며, 세션 시작 훅이 그렇게 묶습니다. Orca 터미널 밖에는 핸들이 없어서 스크립트가 `report-to: none`이라고 알립니다. `-rx`에서는 스크립트가 그 옆에 그 체크아웃에 묶인 `toss-then: <worktree path> -x [-l] --model <execute model>` 줄도 씁니다. 다른 모드의 토스는 세션이 읽는 문서에서 `toss-then:` 줄을 지웁니다. ralplan 런이 승인으로 끝나면 세션은 `close`하고, 프로젝트 지침이 커밋을 시키면 커밋하고, 그 체크아웃에서의 마지막 쓰기로 `toss.sh <plan> --then <document>`를 실행한 뒤 보고를 보냅니다. `--then`은 모드, `-l`, 모델을 그 줄에서만 가져오고, 계획이 승인 게이트를 통과하면 계획 자신의 체크아웃에서 execute를 시작하며, 문서 자신의 줄에서 `report-to:`를 계획에 써서 execute 런이 처음 호출한 쪽에 보고하게 하고, 시작에 성공한 뒤에야 그 줄을 지웁니다. 시작이 실패하면 줄을 남기고 같은 일을 하는 `/kein-legacy:toss <plan> -x --in <worktree>` 명령을 알려 줍니다. 줄이 없는 문서, 다른 체크아웃을 가리키는 줄, `-x`, `-l`, `--model` 외의 것이 든 줄, 그리고 자기 명령줄의 어떤 옵션이든 거부합니다.

띄운 세션의 체크아웃(`--here`에서는 이 체크아웃) `.agents/kein/runs/toss/` 아래에 작은 기록을 쓰며, 프롬프트 레이어 훅이 `disable-in-toss`로 표시한 레이어를 건너뛰려고 이를 읽습니다. 이 기록은 `runs/` 아래의 실행 상태이며 커밋하지 않습니다. 모드, 모델, 워크트리 경로, 에이전트 핸들, 프롬프트 결과를 보고합니다. 사용자가 이 체크아웃에서 실행해 달라고 하면 워크트리 생성을 건너뛰고 `--worktree active`로 시작합니다(`--in`은 이름을 준 워크트리에 같은 방식으로 `--worktree path:<worktree>`로 시작합니다). 이 경우 런이 살아 있는 동안 이 세션은 체크아웃을 건드리지 말아야 합니다. 워크트리 하나는 열린 런 하나와 작성자 하나만 담을 수 있기 때문입니다.

