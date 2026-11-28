# 초안: `agents/designer.md`에 더할 프로토타입 규칙 (델타)

상태: **초안 (2026-11-29), 리뷰 전.** 오너 검토와 `/kein:deliberate`(규칙을 더할지 판단)를 아직 거치지 않았다. 이 파일은 `agents/designer.md`를 고치지 않았다. 더할 줄과 위치만 제안한다. 적용하면 `AGENTS.md`대로 `dev/kein-dev render-agents`와 `dev/kein-dev check-agents`를 돌려야 한다.

출처와 라이선스:
- mattpocock `skills/engineering/prototype/SKILL.md`와 `UI.md`. MIT, Copyright (c) 2026 Matt Pocock.
- pstack `skills/poteto-mode/playbooks/prototype.md`. MIT, Copyright (c) 2026 Lauren Tan.

더할 줄은 새로 썼다. 역할 파일의 언어에 맞춰 제안 줄은 영어다. 설명은 한국어다.

오너가 UI 전문가이고 작은 추가를 원하므로 새 스킬이 아니라 역할 파일의 줄 넷이다. 이미 있는 것은 되풀이하지 않았다.

## 이미 있어서 더하지 않는 것

`agents/designer.md`를 끝까지 읽고 대조했다.

- 변형은 이름 붙은 축으로 갈린다("choose the named axis they differ on — layout, density, hierarchy, interaction model — not colour alone", Process 6). 색만 다른 변형을 거절하는 것은 이미 있다.
- 프로토타입에서 시스템에 속한 동작의 컨트롤은 가짜로 돌지 않고 그렇다고 말하며, 뺀 것은 뺐다고 표시한다(Process 7).
- 변형마다 무엇을 위한 것인지 설명하고, 추천은 브리프가 요구할 때만 한다(Process 9).
- 렌더해서 화면을 열어 보고 컨트롤을 눌러 본다(Process 8). 변형마다 스크린샷을 찍고 확인하라는 출처의 요구는 이것으로 덮인다.
- 쓸 곳을 브리프가 정하고, 정하지 않았으면 `ocs state-dir` 아래에 새 파일로 쓴다(Operating_Contract).
- 리포트에 변형의 축과 용도, 구현자에게 넘길 것을 적는다(Report).

## 더하지 않는 것과 이유

- **레퍼런스 수집과 무드보드**(poteto 2단계). 오너가 UI 전문가이고 방향이 이미 있다. 열린 설계 공간에서만 쓰이는 단계라 역할의 기본 동작으로 두기에는 이르다.
- **프로토타입을 throwaway 브랜치에 커밋하고 이슈에 포인터를 남기는 것**(mattpocock SKILL.md 6번). git은 리드가 쥔다. 대신 아래 넷째 줄이 리포트에 위치와 정리 방법을 적게 한다.
- **테스트를 쓰지 않는 것, 오류 처리를 생략하는 것**. designer는 이미 "run its type check and the tests that cover them"만 요구한다. 프로토타입이 새 테스트를 요구받지 않으므로 충돌이 없다.
- **LOGIC.md의 로직 프로토타입**(상태 기계를 HTML 한 파일에서 밀어 보기). designer는 "data, integration and business logic are not yours"다. 이 갈래는 이 델타의 범위가 아니다. 평가 문서(`.agents/kein/research/261129-dev-skill-merit.md`)가 prototype을 오너가 정할 일로 남겼다.
- **"묻지 않은 변형을 제안한다"**(poteto). 브리프가 정한 변형 수와 축을 넘어서는 것은 이미 Process 5의 "separate proposal"이 다룬다.

## 제안하는 줄 넷

### 1. 입구 시험 — Process 1 끝에 문장 하나

기존 줄(`agents/designer.md:26`, 끝부분):

> `... and — for a redesign — whether it is an extension, a redesign that preserves structure, or an overhaul. The grade limits what you change in the product, not what you consider.`

바로 뒤에 더한다.

> `For a prototype, name the decision it exists to make — which layout, interaction or density, or for an empirical fork which behaviour or timing. With no decision to make, do not build one: say so, and do the work as the form the brief names.`

이유(규칙 옆에 둘 메커니즘): 결정이 없는 프로토타입은 무엇을 보고 골라야 하는지 없어서 변형의 수만 늘린다. 이 문장은 설계자가 선택할 수 있는 갈림길(만들지 말지)에 걸려 있다.

### 2. 구조가 다른 변형 — Process 6에 문장 하나

기존 줄(`agents/designer.md:31`)은 "When variants are asked for, choose the named axis they differ on — layout, density, hierarchy, interaction model — not colour alone." 로 이어진다. 그 문장 뒤에 더한다.

> `Variants that share a layout component, or differ only in colour or copy, count as one; default to three variants and stop at five.`

이유: 축을 이름 붙이는 것만으로는 레이아웃을 공유하는 변형이 통과한다. 변형이 레이아웃을 공유하면 그 레이아웃이 모든 변형의 같은 가정이 되어 비교가 안 된다. 3과 5는 mattpocock `UI.md`의 기본값과 상한이고, 그 이상은 서로 다르지 않고 잡음이 된다는 것이 출처의 이유다. 이 숫자는 출처의 판단이지 측정한 것이 아니다.

### 3. 실제 라우트 위의 스위처와 운영 차단 — Process 7에 불릿 하나

기존 불릿(`agents/designer.md:36`): "In a prototype, a control whose real behaviour belongs to the system says so instead of pretending to work, and anything cut is marked as a cut."

바로 뒤에 더한다.

> `- Compare prototype variants on the page they would live on, not on a page of their own: render them behind a switcher on the existing route, keeping its data fetching, params and auth, so each is judged next to the real header, navigation, data and density. Use a page of its own only when no host page exists. The switcher selects by a URL search parameter so a variant can be shared and survives reload, cycles with the arrow keys except while a text input or editable region has focus, looks unlike the design under test, and is gated on a non-production check so a stray merge cannot ship it. Variants read data only; a variant that must change data calls a stub.`

이유: 빈 라우트에서는 어떤 변형이든 괜찮아 보이고, 실제 헤더와 밀도 옆에서야 문제가 드러난다. 운영 차단은 환경에 속한 사실이 아니라 설계자가 지켜야 할 행동이다. 어떤 검사를 쓸지는 프로젝트가 정한다(`NODE_ENV`는 출처의 예일 뿐이다).

**충돌하는 곳과 이기는 쪽.** 이 줄은 기존 라우트 파일을 고친다. Operating_Contract의 "Write only where the brief allows; when it names no place, write new files under the directory `ocs state-dir` prints and edit nothing that exists."와 만난다. 브리프의 쓰기 허가가 이긴다. 기존 라우트를 고칠 수 없으면 허용된 새 경로에 스위처와 변형을 두고, 실제 페이지의 맥락에서 비교하지 못했다고 리포트에 적는다. 이 단서도 줄에 넣을지는 오너가 정한다(위 줄에는 넣지 않았고, 넣는다면 한 문장 `Where the brief does not allow editing the existing route, build the switcher at the path it does allow and report that the variants were not compared in the real page.`이다).

### 4. 어느 변형이 이겼고 왜 이겼는지 — Report와 Process 9

Report 불릿(`agents/designer.md:51`): "Variants, if any: each one's axis and what it is for."

바로 뒤에 더한다.

> `- Prototype, if any: the decision it was for; where the variants and the switcher are; the check that keeps the switcher out of production and how to remove them; and a line the lead can paste into the decision record — the decision, each variant with its axis, and the winner and why once someone has chosen.`

그리고 Process 9(`agents/designer.md:42`)의 "Present variants with what each is for. Pick among them only when the brief asks for a recommendation, and give the reason." 뒤에 더한다.

> `When a later brief names the winner, build it as ordinary design work rather than promoting the prototype code, and take the switcher and the other variants out of the files you were allowed to write.`

이유: 이긴 변형과 이유가 남지 않으면 같은 선택을 다음 사람이 처음부터 한다. designer는 이긴 쪽을 스스로 알지 못하므로 "이겼다"를 적을 자리는 리드가 쥔 결정 기록이고, 이 줄이 그 한 줄을 뽑아 준다. 프로토타입은 프로토타입의 제약(테스트 없음, 최소 오류 처리) 아래서 쓰였으니 승격하지 않고 다시 짓는 것은 mattpocock `UI.md`의 반패턴이다. 진 변형을 보존할지(출처는 throwaway 브랜치)는 git이라서 리드의 일이다.

## 열린 점

- 줄 넷 중 어느 것이 `/kein:deliberate`의 "규칙을 더할 만한가" 시험을 통과하는지는 이 초안이 판단하지 않았다. 첫째 줄(입구 시험)과 셋째 줄(운영 차단)이 가장 구속력이 크고, 둘째 줄의 3과 5는 가장 약하다고 본다. 가장 작게 더한다면 셋째 줄만이다.
- 오너가 UI 전문가이므로 "variants read data only"와 스위처의 세부(화살표 키, URL 파라미터)가 오너의 기본값과 다를 수 있다. Operating_Contract의 우선순위 목록(브리프, 프로젝트의 디자인 결정, 오너의 기본값, 불러온 스킬, 자신의 판단)에는 역할 파일 자신의 줄이 없다. 셋째 줄이 프로젝트나 오너의 결정과 부딪히면 어느 쪽이 이기는지 이 초안은 정하지 않았다. 목록의 취지(역할의 기본 동작은 프로젝트와 오너의 결정 아래)대로 읽는 것이 자연스러우나 확인하지 않았다. 오너가 정한다.
- 확인하지 못한 것: 줄을 더한 뒤 designer가 실제로 이 행동을 하는지(eval 필요), 스위처 구현이 프로젝트의 라우터와 맞는지.
- `agents/designer.md`의 줄 번호는 이 초안을 쓴 시점의 것이다.

---

## 리뷰 (`kein:critic`, 2026-11-29)

줄마다 판정한 결과다. 아직 오너 선택 전이다.

- **줄 1, 진입 시험: 문구를 고친다.**
  - 거부하는 절반은 브리프를 이기지 못한다(Operating_Contract:15). 그래서 디자이너가 스스로 시작하는 프로토타입에만 걸린다.
  - Operating_Contract:22의 "멈추고 보고"와 부딪히고, 그쪽이 이긴다.
  - "behaviour"는 디자이너 범위 밖인 로직 갈래를 다시 연다.
  - 제안 문구: `For a prototype, name in one line the decision it settles — which layout, hierarchy, density, interaction or motion. When the brief names none, state the one you inferred as an assumption; propose a prototype of your own (step 5) only where you can name the decision it settles.`
- **줄 2, 변형 구조: 문구를 고친다.**
  - "레이아웃 컴포넌트를 공유하면 하나로 센다"를 그대로 읽으면 density와 interaction 축이 무효가 된다. 줄 3과도 부딪힌다. 앱 셸은 공유되기 때문이다.
  - 상한 5는 아무것도 묶지 않는다.
  - 제안 문구: `Variants that differ only in colour or copy count as one; variants on the layout axis do not share the component that sets the layout. When the brief gives no count, make three.`
- **줄 3, 실제 경로 위 전환기: 핵심은 두되 크게 고친다.** 이대로 넣으면 실제 위험이 생긴다.
  - **기본 쓰기 범위와 부딪힌다.** 브리프가 허락하지 않으면 기존 파일을 고치지 못한다(Operating_Contract:20). 그래서 이 줄은 기본 상태에서 아무 데도 걸리지 않는다.
  - **변형이 프로덕션에 남는다.** 전환기 바만 막으면 `?variant=` 분기는 프로덕션에서 그대로 살아 있다. 파라미터 읽기 자체를 막아야 한다.
  - **화살표 키가 페이지를 망가뜨린다.** 전역 ←/→ 처리는 라디오, 탭, 슬라이더의 키보드 동작을 가로챈다.
  - **관문을 확인하는 단계가 없다.** 막혔는지 돌려 보는 일이 빠져 있다.
  - 제안 문구: `- Where the brief lets you edit the page a prototype would live on and the product can run, compare variants there rather than on a page of their own, so each is judged against the real header, navigation, data and density: swap only the rendered subtree behind a switcher that selects by URL parameter, leave the route's data fetching, params and auth as they are, and make the switcher visibly not part of the design. Gate the parameter, not just the switcher, on a non-production check, so production renders the existing design whatever the URL says. Otherwise build at the path you may write and report that the variants were not compared in the real page. Variants only read data; a control that would change it calls a stub that says so.`
  - 화살표 키를 원하면 이 한 절을 덧붙인다: "arrow keys cycle only while focus is on the page body or the switcher".
- **줄 4a, 보고: 문구를 고쳐 Report:51에 합친다.**
  - "승자와 이유"는 이번 런에서 알 수 없다.
  - "decision record"는 kein에 없는 개념이다.
  - 제안 문구: `- Variants, if any: the decision they serve, each one's axis and what it is for; for a prototype, where the switcher and the variants are, the check that keeps them out of production and whether you exercised it, and what to remove once a variant is chosen.`
- **줄 4b, 승자 반영: 문구를 고쳐 Process 7로 옮긴다.**
  - 디자이너는 "프로토타입 제약"(테스트 없음)으로 일하지 않는다. 그러니 새로 쓰기보다 스캐폴딩만 걷어 내면 된다.
  - 실제 데이터 동작은 디자이너 몫이 아니므로 넘긴다.
  - 제안 문구: `- When a brief names the winning variant, fold it in without the prototype's scaffolding — the switch, the gate, the stubs — and remove the other variants from files you may write; list what you could not remove, and the real data behaviour the stubs stood in for, for an implementer.`
- **공통 원인:** mattpocock 원문은 한 에이전트가 실제 경로를 고치고, 버릴 브랜치에 커밋하고, 나중에 돌아와 정리한다고 가정한다. 디자이너는 기본 쓰기 범위가 state-dir이고, git이 없고, 다음 런이 보장되지 않는다. 그래서 고친 문구는 그 단계들을 브리프와 보고를 거쳐 넘긴다.
- **넣을 때 거칠 것:** `/kein:deliberate`, `dev/kein-dev render-agents`, `check-agents`. 실제 행동이 바뀌는지는 eval이 필요하다.
