# 경위서: lead 모드 ralplan에서 REVISE만 나온 라운드를 고치느라 새 라운드를 돌린 건

작성일: 2026-12-14 · 상태: 러프 메모 (결론 없음, 나중에 검토용)

## 요약

`/kein:ralplan --planner lead`로 계획을 검토하던 중이었다. 4라운드에서 두 검토 레인이 모두 `REVISE`(blocking 0)를 냈다. 규칙상 이 라운드는 바로 승인할 수 있었다. 하지만 lead 모드에서는 승인 후 `fix`가 막혀 있어, 승인하면 REVISE 지적 16건이 계획 본문에 반영되지 않은 채 실행 단계로 넘어간다. 나(lead)는 본문을 고치기로 했다. 본문을 고치면 리뷰 해시가 바뀌므로, 규칙에 따라 새 Architect·Critic 레인으로 5라운드를 열었다.

사용자 질문: "REVISE인데 계획을 고쳤다고 새 리뷰를 받는 건 억울한가?"

## 경과

- 대상 run: `<orca profile home>/kein/runs/ralplan/261214-174916-wasm-video-editor-round1/`
- 계획: `<orca profile home>/kein/plans/wasm-video-editor-round1.md` (Rust/WASM 영상 편집 엔진 1라운드 계획, 신규 프로젝트, 규모 큼)
- 라운드별 결과:

| 라운드 | architect@claude | critic@claude |
|---|---|---|
| 1 | BLOCK 6건 (blocking 2) | BLOCK 10건 (blocking 2) |
| 2 | BLOCK 10건 (blocking 2) | BLOCK 9건 (blocking 1) |
| 3 | BLOCK 7건 (blocking 2) | BLOCK 5건 (blocking 1) |
| 4 | REVISE 9건 | REVISE 7건 |
| 5 | 진행 중 | 진행 중 |

- 레인 하나의 비용: 서브에이전트 토큰 약 8만–11만, 소요 3–5분. 라운드 하나는 그 두 배다.
- 4라운드 뒤 내가 한 일:
  1. `ocs state ralplan block`을 실행했다. blocking finding이 없는 라운드였는데도 거부되지 않았다(rc=0, phase `revising`).
  2. REVISE 16건을 본문에 반영했다.
  3. `revised` → `open`으로 5라운드를 열고 새 레인 두 개를 보냈다.

## 왜 이렇게 됐나 (규칙 근거)

- `review-contract.md`: REVISE는 "approve, and answer each of these" 이다. 라운드를 추가로 쓰지 않고 승인에 도달하며, 승인 후 본문을 고쳐 `fix`로 기록할 수 있다.
- `lanes.md` "The lead as Planner": lead 모드에서는 `fix`와 `amend`가 거부된다. 이유는 "the author would be the only reader of its own fix" 이고, REVISE는 receipt에 실린 채 그대로 실행 단계로 넘어간다.
- `SKILL.md`: 리뷰 대상 내용이 바뀌면 이전 판정이 모두 무효가 되고, 새 레인이 필수다. `--primed`는 BLOCK을 낸 레인에게만 교정본을 돌려 보낼 수 있다.

lead 모드에서 REVISE를 본문에 반영하는 길은 "새 라운드" 하나뿐이다.

## 억울한 지점 (불균형)

- **모드 간 비대칭.** kein:planner 모드에서는 REVISE 수정을 승인 후 `fix`로 반영하고, 그 diff는 lead만 읽는다. 레인은 아무도 읽지 않는다. lead 모드에서 같은 수정을 하려면 전체 라운드(레인 2개, 약 20만 토큰)를 써야 한다. "작성자 혼자 읽는다"는 문제는 같은데 비용 차이가 매우 크다.
- **새 레인은 새 지적을 낸다.** 1–4라운드 모두 새 레인이 이전에 없던 지적을 냈다. REVISE 수정을 검증하려고 연 라운드가 BLOCK으로 끝날 수 있다. 그러면 비용이 수정 확인을 넘어 리뷰 범위를 넓히는 데까지 커진다. 수렴이 보장되지 않는다.
- **REVISE를 그대로 넘기는 선택지도 비싸다.** 이번 REVISE 중에는 프로젝트 생성 계약 누락, 디코딩된 프레임이 compositor로 가는 경로 누락, 색공간 계약 부재, server/mcp 의존 방향 모순이 있었다. 실행 단계에서 구현자가 이것을 각자 정하면 계획을 승인한 의미가 줄어든다.
- **`block` 명령의 구멍.** blocking ground가 없는 라운드에서도 `block`이 통과했다. 의도된 동작인지 확인이 필요하다. 의도라면 "REVISE 반영을 위한 재라운드"를 공식 경로로 문서화해야 하고, 아니라면 막아야 한다.

## 생각해 볼 선택지

1. **현행 유지.** lead 모드의 REVISE는 그대로 넘기고, 고치고 싶으면 새 라운드를 쓴다. 단순하지만 위의 비대칭이 남는다.
2. **REVISE 교정용 primed closure check.** REVISE를 반영한 diff를, 그 지적을 낸 레인(또는 round-N 파일로 priming한 새 에이전트)에게 closure 판정만 받는다. 판정은 CLOSED/PARTIAL/REWORDED-ONLY다. 전체 재리뷰보다 싸고, 작성자 혼자 읽는 문제도 해소된다. 이렇게 하면 lead 모드에서 `fix`를 허용하는 조건으로 쓸 수 있다.
3. **승인 후 `fix`를 lead 모드에서도 허용하되, closure check를 필수로.** 2를 상태 기계에 넣는 방식이다. 새 리뷰 해시에 대해 "fix diff를 레인이 읽었다"는 기록을 남긴다.
4. **REVISE 반영 라운드는 범위를 diff로 제한.** blind 원칙과 충돌한다(레인이 이전 지적을 알게 된다). 맞지 않을 가능성이 높다.
5. **이런 규모의 계획은 lead 모드를 피한다.** kein:planner에게 작성을 맡기면 `fix` 경로가 열린다. 대신 "lead만 읽는 fix"의 약점은 그대로다.
6. **`block`을 blocking ground가 있을 때로 제한하고, REVISE 재라운드는 별도 명령(예: `revise-round`)으로 의도를 기록.** 라운드 수가 늘어난 이유가 state에 남는다.

## 이번 건에서 확인할 사실

- 5라운드 결과: 새 레인이 PASS로 끝나는지, 새 BLOCK이 나오는지. "REVISE 반영 → 새 지적 발생"이 얼마나 자주 일어나는지 보는 데이터 포인트가 된다.
- `block`이 blocking 0인 라운드를 받아 준 동작이 의도된 것인지 (`ocs state ralplan block --help`, 구현 확인).
