# Claude Code best-practices 개정판과 kein 하네스 대조

Date: 2026-12-01

기준: Claude Code 2.1.332, 하네스는 dev의 `57a26f1`. 파일은 고치지 않았고, 아래 항목은 각각 결정이나 측정을 기다린다.

## 질문

`https://code.claude.com/docs/en/best-practices`가 업데이트됐다는데, 하네스가 짚어야 할 지점이 무엇인가. 범위를 넓게 잡아 달라는 요청이었다.

## 개정 여부

업데이트는 사실이다. 현재본은 `curl -sSL https://code.claude.com/docs/en/best-practices.md`로 받았고, 비교 대상은 Wayback에 저장된 `.md` 스냅샷(`https://web.archive.org/web/<timestamp>id_/https://code.claude.com/docs/en/best-practices.md`)이다. 스냅샷 목록은 `https://web.archive.org/cdx/search/cdx?url=code.claude.com/docs/en/best-practices.md&output=json`에서 다시 뽑을 수 있다.

- `20260713174042` (39KB): "Explore first, then plan, then code", "Manage context aggressively", "Use subagents for investigation" 같은 작업 요령 중심의 판.
- `20261027123438` (52KB): 전면 재작성된 판. 이 둘 사이에 재작성이 있었다는 것까지만 알고, 정확한 날짜는 모른다.
- `20261107`, `20261119`, `20261126`, `20261129`에 소폭 수정이 이어졌고, 현재본은 `20261129175359`와 바이트 단위로 같다.

11월 수정 가운데 하네스에 걸리는 것은 네 가지다.

- `mcp_tool` 훅이 결정적 강제 수단에 추가됐다(11/26).
- `--settings`로 넘긴 훅은 `--bare`에서 돌지 않는다는 문장이 들어왔다(11/07).
- Fable 5.2 표기로 바뀌었다(11/19).
- "Deny and ask rules and `PreToolUse` hooks apply before the classifier sees anything"(deny·ask 규칙과 PreToolUse 훅은 분류기보다 먼저 적용된다) 문장이 삭제됐다(11/26). 삭제만 확인했고, 동작이 바뀌었는지는 확인하지 않았다.

## 새 판의 뼈대

첫째는 결정적 지시와 비결정적 지시의 구분이다. 프롬프트·`CLAUDE.md`·스킬은 모델이 읽고 판단하고, 훅·deny 규칙·managed settings는 하네스가 매번 집행한다.

> If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too: if you have hooks for things that are only preferences, delete them and let Claude decide.
> (`CLAUDE.md`의 한 줄을 계속 강조해도 놓친다면 그 줄은 훅에 속한다는 신호다. 반대도 성립한다. 선호일 뿐인 것을 훅으로 만들었다면 지우고 Claude가 판단하게 두라.)

둘째는 "What you can stop doing"(이제 그만둬도 되는 것) 표다. 그중 하네스와 정면으로 만나는 항목은 이것이다.

> Delegate to a subagent for a better answer — Handing the same task to a subagent doesn't make the answer any better. A fresh reviewer does help, because it hasn't seen your reasoning, which is a different thing from delegating.
> (더 나은 답을 위해 서브에이전트에 위임하기 — 같은 일을 서브에이전트에 넘겨도 답이 나아지지 않는다. 새 리뷰어는 도움이 되는데, 그건 위임과는 다른 일이다.)

서브에이전트가 비용값을 하는 경우로 문서는 넷을 든다. 병렬 작업, 긴 출력을 메인 대화 밖에 두기, 작성 과정을 보지 않은 리뷰어, 메인 세션보다 적은 도구다. 반대로 비용은 "a fresh subagent first has to gather context your conversation already had, so it can end up *slower*"(새 서브에이전트는 대화가 이미 가진 맥락을 다시 모아야 해서 오히려 느릴 수 있다)이고, "by default it's the same model (or a smaller one) on the same task ... not a smarter answer"(기본적으로 같은 모델이나 더 작은 모델이 같은 일을 하므로 더 똑똑한 답은 아니다)라고 적는다.

## 바로 손볼 만한 것

근거가 문서와 코드에서 모두 확인된 항목이다.

### 1. 서브에이전트 `effort` 필드가 생겼고, 렌더러 주석은 낡았다

> 2026-12-01 처리됨. 프로브로 적용을 확인했고 렌더가 모든 역할에 `effort`를 넣는다. 아래는 처리 전 기록이다. 결과는 `.agents/docs/closed-threads.md`와 `.agents/docs/skills/dispatch/closed.md`에 있다.

문서에서 확인한 것:

- `sub-agents.md`의 지원 frontmatter 표에 `effort`가 있다. "Overrides the session effort level"(세션 effort를 덮어쓴다)이라고 적혀 있다.
- 플러그인 서브에이전트에서 무시되는 필드는 `hooks`, `mcpServers`, `permissionMode`(그리고 `initialPrompt`)뿐이고, `effort`는 그 목록에 없다.
- Agent 도구도 호출별 `effort` 파라미터를 받는다(v2.1.292+). 이 값은 재개해도 유지된다.
- `model-config.md`의 "Effort level of subagents and teammates" 절에 이 문장이 있다: "On another model, that level doesn't apply. To pick a subagent's level, set `effort` in its definition."(다른 모델의 서브에이전트에는 세션 effort가 적용되지 않는다. 정하려면 정의에 `effort`를 넣어라.)

하네스의 현재 상태:

- `dev/libexec/render-agents:79`에 "Claude has no per-agent effort field; effort comes from the session"(에이전트별 effort 필드는 없고 세션 값을 따른다)이라고 적혀 있다.
- 티어 매핑은 deep→opus, standard→sonnet, fast→haiku다.
- 따라서 리드가 Opus xhigh여도 standard 8개(debugger, document-specialist, executor, qa-tester, test-engineer, tracer, verifier, writer)와 fast 1개(explore)는 그 값을 받지 않는다. 이 역할들은 각자 모델의 기본값이나, 그 모델에 저장된 값으로 돈다.
- deep 역할도 리드가 Opus일 때만 세션 값을 받는다.
- Codex 쪽은 `plugin/libexec/ocs-team:39`에서 `DEFAULT_EFFORT='high'`로 명시하고, standard 레인만 medium으로 내린다(`:40`). Claude 쪽만 암묵적이다.

제안:

- tier→effort 매핑을 렌더에 넣는다. `model`을 렌더하는 방식과 같다.
- eval 비교를 위해 `KEIN_TIER_MODEL`과 같은 방식의 `KEIN_TIER_EFFORT` 오버라이드를 둔다.
- 이 필드가 들어가는 순간 그 전의 eval 런과는 비교가 끊긴다. run 매니페스트에 기록해야 한다.

미확인: 플러그인 에이전트에서 `effort`가 실제로 적용되는지는, 문서의 무시 목록에 없다는 것까지만 확인했다. `261122-stop-hook-payload-lists-running-background-tasks`에 따르면 Stop 훅 stdin에 `effort` 키가 실린다. 그러니 SubagentStop 훅이 플러그인 에이전트에서도 같은 키를 받는지 보는 프로브가 가장 싸 보인다. 받지 않으면 다른 관찰 수단을 찾아야 한다.

### 2. `--bare`가 `-p`의 기본값이 될 예정이다

문서에서 확인한 것:

- `headless.md`: "`--bare` is the recommended mode for scripted and SDK calls that don't need hooks, and will become the default for `-p` in a future release"(`--bare`는 훅이 필요 없는 스크립트 호출에 권장되며, 향후 `-p`의 기본값이 된다).
- bare 모드는 "never reads OAuth credentials or the system keychain"(OAuth 자격증명과 시스템 키체인을 읽지 않는다).
- 플래그로 로드한 플러그인의 `hooks/hooks.json`도 실행하지 않는다.
- 현재 문서에는 bare를 끄는 플래그가 나오지 않는다.

하네스의 현재 상태:

- `dev/eval/run.py`의 `launch_command`는 키체인에서 시드한 `.credentials.json`, `--plugin-dir`, 그리고 플러그인 훅(spawn-guard, git-guard)에 기대는 `claude -p`를 띄운다.
- `dev/eval/graded.py:552-554, 589`의 judge도 `claude -p`다.
- 기본값이 바뀌면 둘 중 하나가 된다. 인증 실패로 바로 드러나거나, 가드 훅 없이 돌아서 다른 하네스를 조용히 측정하게 된다.

제안: arm을 시작할 때 플러그인이 실제로 로드됐는지 확인하고, 아니면 실패시킨다. 스킬 목록이 init 이벤트에 실린다는 finding(`260905-headless-init-lists-plugin-skills`, eval 케이스에 사본이 있다)이 스킬 쪽 근거가 된다. 훅이 실제로 도는지는 따로 확인해야 한다. 그리고 Claude Code 릴리스 노트에서 이 전환 시점을 지켜본다.

### 3. 이 리포에는 `.claude/settings.json`이 없다

문서는 결정적 규칙의 예로 "Never edit the generated client in `src/gen/`"(생성된 클라이언트는 고치지 마라)를 든다. 또 `deny` 규칙은 "hold in every permission mode, including auto and `bypassPermissions`"(auto와 bypassPermissions를 포함한 모든 권한 모드에서 유지된다)라고 적는다. 그런데 이 리포의 `.claude/`에는 `skills/`만 있고, AGENTS.md의 기계적 규칙은 전부 산문이다.

후보:

- `AGENTS.md:13`(`plugin/agents/`와 `plugin/agents.json`은 렌더 결과라 직접 고치지 않는다)은 문서의 `src/gen/` 예시와 같은 경우다.
  - `permissions.deny`에 `Edit(plugin/agents/**)`, `Write(plugin/agents/**)`, `Edit(plugin/agents.json)`, `Write(plugin/agents.json)`를 넣는다.
  - render-agents는 Bash에서 실행한 python이 쓰므로 막히지 않는다. 문서가 한계로 든 "It won't catch a script that opens the file"(스크립트가 여는 파일은 잡지 못한다)이 여기서는 원하는 성질이다.
- `AGENTS.md:14`(고친 뒤 `render-agents`와 `check-agents` 실행)는 `agents/*.md`를 대상으로 하는 `PostToolUse` `Edit|Write` 훅으로 자동화할 수 있다. 문서의 prettier 훅 예시와 같은 모양이다.
- `AGENTS.md:48`의 "main에 커밋하지 않는다"는 예외가 없는 규칙이라 훅 후보다. 현재 브랜치가 main이면 `git commit`을 거절하는 `PreToolUse`로 만들 수 있다. 다만 `bump-version`이 main을 fast-forward하는 경로와 부딪히지 않는지 먼저 봐야 한다.
- `AGENTS.md:21`(docs/en과 docs/ko, README 쌍을 같은 커밋에서 고친다)은 번역 오타 수정 같은 예외가 있다. 문서 기준("a hook is for a rule with *zero* exceptions", 훅은 예외가 하나도 없는 규칙에만 쓴다)으로는 산문에 남기는 게 맞다.

문서는 강제 규칙의 수를 작게 유지하라고도 한다. 모든 훅과 deny 규칙은 가끔 엉뚱하게 발동하고, 누군가 유지해야 하기 때문이다.

### 4. `bump-version`에 `disable-model-invocation: true`가 없다

`.claude/skills/bump-version/SKILL.md`의 frontmatter에는 `name`, `description`, `argument-hint`만 있다. 그런데 이 스킬은 commit, push, tag, GitHub release, main fast-forward까지 한다. 문서는 바로 이 모양을 `/release` 예시로 들며 "For a workflow with side effects ... add `disable-model-invocation: true`"(부작용이 있는 워크플로에는 붙여라)라고 적는다.

이 플래그를 붙이면 `AGENTS.md:42`의 "버전을 올릴 때는 `bump-version` 스킬로"는 모델이 부를 수 없는 스킬을 지시하는 줄이 된다. "릴리스는 사용자가 `/bump-version`으로 시작한다"로 같이 고쳐야 한다. 붙일지 말지는 오너가 결정할 일이다.

## 측정이나 프로브가 먼저인 것

### 5. 가드 훅은 실패하면 통과시킨다(fail-open)

`hooks.md`에 따르면 command 훅이 0과 2가 아닌 코드로 끝나거나, 시작하지 못하거나, 타임아웃되면 non-blocking error가 되어 동작이 진행된다. "A policy hook with a wrong path or a crashing script then lets everything through"(경로가 틀리거나 크래시하는 정책 훅은 모든 것을 통과시킨다). `onFailure: "block"`은 command·http 훅이 v2.1.295+, mcp_tool 훅이 v2.1.328+에서 쓸 수 있고, 지금 설치본은 2.1.332다.

`plugin/hooks/git-guard.py`와 `plugin/hooks/spawn-guard.py`는 하네스의 결정적 층이다.

- JSON 파싱 실패 시 0을 반환하는 것은 의도된 설계다.
- 잡히지 않은 예외나 python3 부재는 위의 non-blocking 경로를 탄다.

대가: matcher가 `Bash`(spawn-guard는 `Agent|Task|Skill|Workflow|Bash`) 전체에 걸려 있고 워커 판별(`agent_id`)은 스크립트 안에서 한다. 그래서 fail-closed로 바꾸면 가드가 고장 났을 때 리드의 Bash도 전부 막힌다. git-guard는 공유 stash를 pop한 사고에서 나온 규칙이라 fail-closed 쪽이 맞아 보이지만, 판단이 필요하다.

먼저 확인할 것은 두 가지다. `claude plugin validate plugin --strict`가 `onFailure`를 받아주는지, 그리고 v2.1.295 미만 사용자에게 이 필드가 어떻게 동작하는지(무시되는지, 거부되는지).

### 6. fsd Stop 훅이 `stop_hook_active`를 보면 바로 통과시킨다

> 2026-12-02 프로브로 확인됨: 한 번 차단한 뒤 턴 내내 true로 남는다. 수정 방향은 `.agents/docs/skills/fsd/open.md`에 있다.

`plugin/skills/fsd/scripts/hook.py:397-398`은 `stop_hook_active`가 true면 바로 허용한다. 주석에 따르면 루프 방지가 목적이다.

그런데 `hooks.md`에 하네스 자체의 상한이 적혀 있다: "Claude Code applies an 8-consecutive-continuation cap ... The count of consecutive continuations resets each time Claude calls a tool"(연속 8회 계속시키면 다음 차단을 무시하고 턴을 끝낸다. 이 카운트는 Claude가 도구를 호출할 때마다 리셋된다). 상한은 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`으로 조정한다.

우려: `stop_hook_active`가 한 번 차단된 뒤 그 턴 내내 true로 남는다면, fsd 게이트는 턴당 한 번만 작동한다. 사용자에게 묻지 않는 fsd 런은 사실상 긴 한 턴이라, 두 번째로 단계 중간에 끝내려 할 때는 통과한다. 이 훅이 막으려던 사고(멈춘 레인을 기다리며 리드가 턴을 끝냄)가 두 번째부터 다시 열린다.

미확인: 문서 문구 "true when Claude Code is already continuing as a result of a stop hook"(Stop 훅 때문에 이미 계속 중일 때 true)만으로는 도구 호출 뒤 리셋되는지 알 수 없다.

프로브: Stop 훅이 stdin을 기록하면서 처음 두 번 차단하게 하고, 그 사이에 도구 호출을 끼운다. 두 번째 종료에서 `stop_hook_active` 값을 보면 판정된다.

- 턴 내내 true로 남으면: 조기 허용을 빼고 하네스 상한에 맡긴다. 필요하면 "직전 차단 이후 도구 호출이 없었는가"를 transcript로 확인한다.
- 리셋되면: 지금 설계로 충분하다.

결과는 findings에 남긴다.

### 7. 서브에이전트 프롬프트 캐시는 구독에서도 5분이다

> 2026-12-02 측정 후 닫힘: 1시간 TTL은 본전이거나 손해다. `.agents/docs/closed-threads.md` 참고.

`prompt-caching.md`의 "Which TTL each request gets" 절에 따르면 구독에서 메인 대화는 1시간이고, 서브에이전트는 "they get five minutes even on a subscription"(구독에서도 5분)이다. 바꾸는 방법은 두 가지다. 사용자 설정 `subagentPromptCacheTtl`(또는 `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`), 그리고 서브에이전트 frontmatter의 `experimental.cacheTtl`(v2.1.248+)이다.

하네스는 워커 재개를 권한다. `plugin/prompts/lead.md:15`의 "Answer a worker by sending to its **name** ... Respawning discards that"(워커에게는 이름으로 답하라. 새로 띄우면 배운 것을 버린다)가 그 문장이다. 또 `--primed`는 BLOCK을 낸 리뷰어를 재개하고, execute의 수정 라운드는 원래 executor를 쓸 수 있다. 5분 넘게 쉰 워커를 재개하면 그 워커의 컨텍스트 전체를 캐시 쓰기 가격으로 다시 처리한다.

1시간 TTL은 쓰기 단가가 더 높으므로 측정한 뒤 정한다. 재개 간격이 실제로 5분을 넘는 경우가 얼마나 되는지부터 본다. 플러그인 에이전트 파일에서 `experimental.cacheTtl`이 읽히는지도 미확인이다.

### 8. eval의 비용 백스톱과 권한 모드

`dev/eval/run.py:728`에는 "It also cannot reach a subagent's own turns, so the real cost lever is the pinned model, not this"(max-turns는 서브에이전트 턴에 닿지 않으니, 실제 비용 레버는 모델 고정이다)라고 적혀 있다.

그런데 `cli-reference.md`의 `--max-budget-usd`는 다르다. "Spend from subagents counts toward the cap"(서브에이전트 지출도 상한에 포함된다)이고, 상한에 닿으면 서브에이전트를 새로 띄울 수 없고 실행 중인 백그라운드 서브에이전트도 멈춘다(v2.1.217+). 값은 클라이언트 쪽 추정치이며 상한을 넘을 수 있다.

폭주 백스톱으로 추가할 만하다. 다만 예산 때문에 멈춘 arm은 품질 실패가 아니라 별도 결과로 기록해야 비교가 깨지지 않는다.

arm은 컨테이너 밖에서 `bypassPermissions`로 돈다(`run.py:732`). 문서 기준으로 이 모드는 "only makes sense in a disposable container"(일회용 컨테이너에서만 말이 된다)다. 샌드박스로 arena 밖 쓰기를 막을 수 있는지는 확인하지 않았다.

## 전략 질문

판정은 `/kein:deliberate`의 몫이다.

### 9. 역할 라이브러리를 "서브에이전트의 네 가지 이득"으로 다시 보기

문서 기준으로 역할을 나눠 보면 이렇다.

- 이득이 분명한 경우:
  - critic, code-reviewer, verifier, 그리고 리뷰로 쓸 때의 architect: 작성 과정을 보지 않은 리뷰어.
  - explore: 긴 출력 격리.
  - executor: 병렬로 돌릴 때.
- 문서가 폐기한 패턴에 가까운 경우: planner(초안 작성), analyst, 조언으로 쓸 때의 architect, tracer, debugger를 *결과물을 만드는 쪽*으로 쓸 때다. 리드와 같은 모델이라면 맥락을 다시 모으는 비용만 남는다. 이득이 생기는 경우는 deep 티어가 리드보다 강한 모델일 때(예: Sonnet 리드)뿐이다.

이 질문은 이미 측정된 결과와 맞물린다. 2026-11-29 review 초안 blind trial에서 Sonnet 런은 레인을 띄우지 않았고 Opus 런은 띄웠다(`24c49fc`, `a332024`). 문서에 따르면 `/usage`가 이제 서브에이전트 타입·스킬·플러그인별로 사용량을 나눠 보여주므로, 역할별 비용 몫을 근거로 쓸 수 있다.

같은 기준으로 보면 네 번째 이득(도구 제한)도 반쯤만 성립한다. read-only 역할은 Bash를 유지하므로, `dev/libexec/render-agents:73-74` 스스로 "Shell-level read-only therefore remains prompt-enforced, not tool-enforced"(셸 수준의 read-only는 도구가 아니라 프롬프트로 강제된다)라고 적는다. 문서의 리뷰어 예시는 `tools: Read, Grep, Glob`으로 이것을 하네스가 강제하게 만든다. 하네스의 역할은 테스트 실행 때문에 Bash가 필요하다는 이유로 그 길을 택하지 않았다. 이 선택은 그대로 둘 수 있다. 다만 가능한 중간 단계는 있다. 이미 git-guard가 하듯, `agent_type`으로 read-only 역할을 골라 명백한 쓰기(리다이렉션, `sed -i`, `rm`, `mv`)를 막는 플러그인 훅이다.

비용 쪽 요소가 하나 더 있다. `permission-modes.md`의 "How auto mode handles subagents"에 따르면, auto mode에서 서브에이전트는 세 지점에서 분류기를 거친다. 띄울 때 작업 설명, 실행 중 매 동작, 끝난 뒤 작업과 최종 보고다. 레인 수가 지연과 비용에 그대로 붙는다. 분류기가 보고를 문제 삼으면 보고 앞에 보안 경고가 붙어서 전달된다.

## 싸게 해볼 수 있는 것

### 10. `/doctor prompt-audit`를 경로를 지정해서 돌리기

`memory.md`의 "Audit your instruction files" 절에 따르면 기본 범위는 `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, 그리고 `.claude/`와 `~/.claude/` 아래 규칙·스킬·에이전트다. 그래서 `agents/`, `plugin/skills/`, `plugin/prompts/`는 보지 않는다. `/doctor prompt-audit plugin/skills`처럼 경로를 넘기면 구 모델용 문구, 존재하지 않는 파일 참조, 문서 간 모순을 외부 시각으로 한 번 훑을 수 있다. 대화형 명령이라 사용자가 직접 쳐야 한다.

### 11. 플러그인 MCP 서버의 상시 비용

`plugin/.mcp.json`의 context7과 exa는 kein이 켜진 모든 세션의 시스템 프롬프트에 서버 지침을 싣는다. 이 조사를 한 세션에도 실려 있었다. 문서는 "Connected servers add their tool names and instructions to the context even when you're not using them"(연결된 서버는 쓰지 않을 때도 도구 이름과 지침을 컨텍스트에 더한다)이라고 적는다. `/usage`의 MCP 서버별 몫을 보고, 플러그인에 둘지 사용자 설정으로 옮길지 정한다.

## 이미 문서와 맞는 것

- `agents/*.md`, `plugin/skills/*/SKILL.md`, `plugin/prompts/*.md` 전체에서 `IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS` 대문자 강조가 0건이다. "think hard", "be thorough", "keep going" 류도 없다. 폐기 표의 두 항목을 이미 지킨다.
- AGENTS.md는 48줄이고 명령 블록이 중심이다. "Keep CLAUDE.md short"(CLAUDE.md를 짧게 유지하라)와 맞는다.
- review와 verify-app은 내장 `/code-review`, `/run-skill-generator`와의 관계를 본문에 적는다. verify-app은 이 시점 작업 트리에서 `generate-verify-skill`로 이름이 바뀌는 중이다.
- review의 "every finding citing what it defeats"(모든 지적은 무엇을 깨는지 밝힌다)는 문서의 "skip style" 경고를 더 강하게 구현한 것이다. 문서는 "A reviewer that's asked to find problems will always find *something*"(문제를 찾으라는 리뷰어는 언제나 뭔가를 찾는다)이라고 경고한다. ralplan의 "A gate that cannot fail is ceremony"(실패할 수 없는 게이트는 의식일 뿐이다)도 같은 방향이다.
- 언어 규칙을 `CLAUDE.md`가 아니라 lead 레이어에 둔 이유("CLAUDE.md는 모든 headless `claude -p`에 닿는다")는 여전히 유효하다. `--bare`는 구독 로그인을 쓰지 못해서, 구독 사용자의 스크립트에는 대안이 되지 못한다. `plugin/hooks/prompt-layers.py`가 entrypoint `cli`에만 레이어를 주는 것도 같은 문제를 막는다.
- fsd가 문서가 `/goal`에 맡기는 일("Claude sometimes ends a turn with a progress summary while items are still open", 항목이 남았는데 진행 요약으로 턴을 끝내는 경우)을 Stop 훅으로 결정적으로 하고 있다. 항목 6의 프로브 결과에 따라 강도가 달라질 뿐, 방향은 문서와 같다.

## 출처

모두 2026-12-01에 `.md` 접미사로 받았다.

- `https://code.claude.com/docs/en/best-practices.md`
- `https://code.claude.com/docs/en/sub-agents.md`: 지원 frontmatter 표, "Choose an effort level"
- `https://code.claude.com/docs/en/model-config.md`: "Effort level of subagents and teammates"
- `https://code.claude.com/docs/en/headless.md`: "Start faster with bare mode"
- `https://code.claude.com/docs/en/cli-reference.md`: `--bare`, `--max-budget-usd`, `--max-turns`
- `https://code.claude.com/docs/en/hooks.md`: "Block the action when a hook fails", Stop input
- `https://code.claude.com/docs/en/env-vars.md`: `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`
- `https://code.claude.com/docs/en/prompt-caching.md`: "Cache lifetime"
- `https://code.claude.com/docs/en/memory.md`: "Audit your instruction files", "My CLAUDE.md is too large"
- `https://code.claude.com/docs/en/permission-modes.md`: "How auto mode handles subagents"
- `https://code.claude.com/docs/en/skills.md`: frontmatter 표, "Run and verify your app"
