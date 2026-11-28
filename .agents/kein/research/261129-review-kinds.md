# 하네스가 제공할 수 있는 리뷰의 종류와 평가

작성일: 2026-11-29. 오너가 "architecture 보니까 걍 review하는 스킬도 여러가지 생각해볼 수 있지 않을까"라고 해서 시작했다. 기준은 `AGENTS.md`의 "스킬과 프롬프트 개선" 절이다. PR은 오너가 쓰는지가 아니라, 일반 사용자와 현업 팀 기준으로 봤다.

## 방법

- 평가자는 Claude general-purpose 서브에이전트 하나다. codex 평가자는 오너 지시로 중간에 뺐다. codex 구독이 끝나 있었다(`ocs doctor`의 `codex:` 절, `6fc5e5f`).
- 패키지는 이 세션 scratchpad의 `review-eval-package.md`에 있다(휘발성). 받은 것은 다음과 같다.
  - 열 개 출처 레포에서 리뷰 계열 스킬, 에이전트, 명령을 모아 만든 목록.
  - 내장 `/code-review`, `/code-review ultra`, `/security-review`, `/simplify`. 본문이 디스크에 없어서 한 줄 설명으로만 판단했다. `/steward`와 `/ship`도 같다.
  - kein의 기존 리뷰 장치.
  - 종류마다: 열어 주는 작업, 최선의 방법과 그 약점, 충돌과 어느 쪽이 이기는지, 호출 방식, 같은 강도의 찬반, 등급, 모양.
- 평가자는 `261129-dev-skill-merit.md`를 읽었다. 다만 architecture와 triage는 따로 평가했고, 겹치는 결론은 겹친다고 밝혔다.

## kein이 이미 가진 것

- **리뷰는 `execute` 안에만 있다.**
  - 증거가 답해야 할 질문으로 레인을 고른다.
  - 수정에는 blind 재리뷰가 붙는다.
  - 마지막에 final audit을 한다.
  - `Blocks`는 조건을 인용해야 하고, 확신도는 1~5단 사다리로 적는다(`execute/references/review-contract.md`).
- **이미 있는 diff를 리뷰하는 입구가 없다.** 자기가 끝낸 diff든 동료의 diff든 마찬가지다. 리드가 `kein:code-reviewer`를 임시로 부를 수는 있지만, 그 리뷰를 다스리는 계약이 없다.
- **플랜은 `ralplan`이, 규칙은 `deliberate`와 `instructions --check`가 리뷰한다.**
- **PR이나 GitHub를 다루는 면이 없다.** `grep -riE "gh pr|pull request" plugin agents`를 돌리면 아무것도 나오지 않는다. git은 리드가 쥔다.

## 종류별 평가 (요지)

| # | 종류 | 등급 | 모양 | 주된 충돌 (이기는 쪽) |
|---|---|---|---|---|
| 2 | 실행으로 증명된 적대적 리뷰 (pstack `interrogate`, `blast-radius`, ECC `orch-review`) | **high** | `review --prove`. 나중에 execute final audit의 선택 패스 | execute final audit (런 안에서는 execute) |
| 1 | 머지 전 자기 diff와 스펙 축 (mattpocock `code-review`와 ECC의 보고 전 관문, fail-closed) | medium | `review` 기본 모드 | `/code-review` (빠른 버그 확인은 그쪽) |
| 10 | 의존성 bump 리뷰 (changelog와 우리 호출 지점을 대조, 격리된 워크트리에서 테스트) | medium | `review` deps 모드 | document-specialist (조사 절반을 공급) |
| 3 | 남의 PR (PR 코드를 신뢰하지 않음, 격리 실행, 초안만 쓰고 미리보기 뒤 게시) | medium | `review #<n>` | `/code-review <PR>` (핵심 발견은 그쪽) |
| 12 | UI·접근성 관문 (agency finish-gate. 렌더된 결과로 판정, HOLD/PASS) | medium | `review` ui 모드. 진단은 designer, 판정은 리드 | designer는 판정하지 않음 (`designer.md:11`) |
| 13 | 이슈 하나 검증 (ECC `issue-review`. 고정 SHA에서 검증, 근본 원인 기준 중복 판별, 초안만) | medium | `review issue` 모드 | 없음 |
| 4 | 내 PR에 달린 리뷰 코멘트 처리 (pstack `babysit`과 `bugbot-triage`. 고침, 반증을 붙여 기각, 질문) | medium | `/steward` 본문을 읽은 뒤 작은 별도 스킬이나 reference | `/steward`, `/ship` |
| 8 | 성능 주장 검증 (`benchmark-checklist`) | medium | verifier가 읽는 reference | 없음 |
| 6 | 아키텍처 (변경이 잦은 곳으로 범위, 삭제 시험, 의존성 범주, design-it-twice) | medium | architect 디스패치 때 쓰는 reference와 `review <path>`의 렌즈 | architect, ralplan |
| 5 | 코드베이스·모듈 전체 감사 (`ponytail-audit`. 예상 부하, 읽지 않은 곳 명시) | 모드로 medium | `review <path>` | architect, `/code-review <path>` |
| 7b | 플랜의 위협 모델 (STRIDE) | lane으로 medium | ralplan의 조건부 lane reference | ralplan |
| 7a, 9, 11, 16, 17, triage 큐 | diff 보안, 테스트 적정성, 문서, 출시 전 점검, 커밋·PR 본문, 큐 상태 기계 | low | 없음. 9는 2에, 16은 1과 5에 접는다 | `/security-review`, verifier, writer |
| 14, 15 | 플랜, 규칙 | 이미 있음 | 바꾸지 않음 | — |

### 높게 본 이유와 약점

- **2 (실행으로 증명):** 발견의 값을 바꾸는 유일한 방법이다. LLM 리뷰의 지배적인 실패인 그럴듯한 거짓 양성을 친다. 방법은 다음과 같다.
  1. 의도를 다시 적는다.
  2. "이것 덕분에 안전하다"는 사실 하나를 찾는다.
  3. grep이 멈추는 곳을 본다. 고정 버전의 라이브러리 소스, 타이밍, 같은 바이트의 다른 독자 같은 곳이다.
  4. 워크트리마다 적대자를 둔다.
  5. 돌린 것만 남긴다.
  6. 리드가 모든 명령을 다시 돌린다.

  약점은 "돌리지 않았으면 버린다"가 재현하기 비싼 결함(경쟁 조건, 인프라가 필요한 인증, 설계 빈틈)을 버린다는 것이다. ECC 규칙으로 막는다. 검증하지 못한 높은 심각도의 발견은 "unverified"라고 붙여 남긴다.
- **1 (기본 모드):** 스펙 축이 있다. 플랜이나 요구사항에 맞게 구현했는지를 본다. 내장 `/code-review`는 버그만 본다고 밝힌다. 다른 벤더 레인도 선택할 수 있다. 다만 `/code-review`가 이미 있어서, 얻는 것은 실재하지만 제한적이다. 다른 모드들이 공유하는 바탕으로서 값을 얻는다.
- **3, 4, 13:** PR과 이슈 쪽의 가장 큰 위험은 공개 부작용이다. 실명으로 잘못된 코멘트나 승인이 올라가고, 이슈 본문에서 프롬프트 주입이 들어올 수 있다. 공통 장치로 막는다. 초안만 쓰고, 정확한 미리보기를 보이고, 명시적인 플래그가 있을 때만 게시한다. 승인, 머지, 닫기는 하지 않는다. PR 코드는 격리된 워크트리에서만 돌린다.

## 모양 (평가자 제안)

1. **사용자가 부르는 `/kein:review` 스킬 하나에 모드를 둔다.** 대상은 1, 2, 3, 5, 10, 12, 13이다.
   - **`SKILL.md`에는 모든 모드가 공유하는 것만 둔다.**
     - 대상 해석: 기본은 작업 트리나 브랜치, `#<n>`은 PR, 경로, `issue <n>`.
     - 증거가 답할 질문으로 렌즈를 고른다.
     - execute의 발견 형식에서 태스크 묶음을 뺀 것. `Blocks`는 스펙 절이나 리포 지침을 인용한다.
     - 스펙 축과 표준 축을 따로 둔다.
     - fail-closed.
     - 신뢰하지 않는 내용에 대한 규칙.
     - 초안만 쓰는 게시 관문.
   - **모드별 절차는 `references/<mode>.md`에 둔다.**
   - **`--prove`가 2번이다.** 기본은 일정 심각도 이상만 검증하고, 검증하지 못한 것은 "unverified"로 남긴다.
   - **사용자 호출인 이유:** 모델 호출 description은 `/code-review`와 같은 말("review")을 두고 경쟁하고, 모든 세션에 목록 한 줄을 더한다. 대가로 이 스킬을 모르는 사람은 찾지 못한다. 그래서 README와 execute·fsd의 마지막 메시지가 가리키게 한다.
   - **execute 안에 두지 않는 이유:** execute의 판정은 태스크, 라운드, fingerprint에 묶여 수락을 위해 존재한다. 독립 리뷰에는 수락할 태스크가 없다.
   - **배포 전에 eval로 잰다.** 심어 둔 버그와, 발견이 0건이어야 하는 깨끗한 diff를 쓴다.
2. **4번(내 PR 코멘트)은 `/steward` 본문을 읽은 뒤에 정한다.** 이 일은 커밋하고 push하고 공개적으로 답한다. 아무것도 고치지 않는 리뷰와는 권한이 다르므로, 넣는다면 별도 스킬로 둔다.
3. **8, 6, 7b는 스킬이 아니라 reference로 둔다.**
   - 8: verifier 브리프에 붙인다. 측정 reference 초안 `261129-measurement-reference-draft.md`와 같은 것이다.
   - 6: architect를 디스패치할 때 쓴다.
   - 7b: ralplan의 조건부 lane으로 둔다.

## 한계

- 내장 `/code-review`, `ultra`, `/security-review`, `/simplify`, `/steward`, `/ship`의 본문을 읽지 못했다. 1, 3, 4, 7a의 충돌 판단이 그 설명에 기대고 있다.
- 몇몇 출처는 일부만 읽었다. 평가자의 "What I could not read" 목록에 있다. wshobson의 큰 명령들, ECC의 보안·접근성, pstack `triage-issue-reports`의 앞 60줄 등이다.
- 평가자가 하나라 서로 교차 확인하지 못했다.
