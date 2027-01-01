# D-03 v2.2.6 격리 구현 보고서 — 승인 7단위(U-R1a·R1b·R1d·R2a·R3a·R3b·R4a)

- 작성: 2026-12-27 KST · 단일 통합 담당자(격리 작업본 `.tmp/d03_v226_impl/dart`)
- 근거: `D-03 외부 기술감사 v8.18 CONDITIONAL GO` 정식 승인(`#171976`, 2026-12-27 11:54 KST)
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (무변경) · `dist-v225` SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (무변경)
- 산출 dist: `dist-v226.mjs` SHA256 `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7` · 703,481 B
- 변경: 소스 14파일 수정 + 6파일 신규(내부 모듈 5 + 신규 시험 1) — `changed-files.txt` · `v225-to-v226.patch`(3,090줄) · `patched/`

---

## 1. 결론 요약

| 축 | 결과 |
|---|---|
| 승인 7단위 구현 | U-R1d · U-R3a · U-R3b · U-R1a · U-R1b · U-R2a · U-R4a 전부 구현·빌드(tsc 통과, `build.mjs` 산출) |
| 기존 기대값·시험 원본 | 무수정(기존 `.ts/.mjs` 시험 0건 수정, 신규 시험 1파일만 추가) |
| 공개 계약 | `structured` 키 배열·순서·개수·타입 v225↔v226 완전 동일(T3 키트 `full-snapshot`/`diff-snapshot` 실측, 63건 골든 문서) · `invariants`·`issuanceResult.status` 변경 0 · 신규 공개 필드 0 |
| 전 시험 교차 비교 | 기존 시험 실패 집합 = 기준선과 동일(56건) + **신규 1건**(엄격 스코프 검증에 따른 의도된 비확정 — §8) · 외부 강화 시험 38/38·35/35·39/40·39/40·167/3/5 모두 기준선 동일 |
| 코호트 31필드 | v225의 오귀속 29건 전부 `null`(정답 방향 복귀) · fixed 1건 유지 · unverified 1건은 본문 근거 명칭으로 개선(P-1 정책 확인 대상) |
| 15문서 오염(T3 확인) | 취득 4·매도 11 후보 15문서 전부 `contaminated-not-event` — v226에서 취득·매도 하위 객체 전 필드·신원 `null`(16/16, 대조군 `20200924000435` 포함) |

---

## 2. 단위별 구현 요약

### 신규 공통 모듈 (6)
| 파일 | 역할 |
|---|---|
| `parse/scope-identity.ts` | **U-R1d** — 실제 사건·증권 스코프 식별자(`event:<B>:<회차>:<form>`, `security:<C>:<회차>`)와 입증 여부(`eventProven`·`securityProven`), `scopeProven(scope, kind)` 판정. 고정 `current-event`/`current-security` 기본값 폐지 |
| `parse/structured-decisions.ts`(재작성) | **U-R1d·U-R3a** — `DecisionContext`에 스코프 실식별자·`scopeKind`·입증 여부, `DecisionTrace`에 `role`·`precedence`·`lineage`, `decisionTrace` eligibility 기본값 `undetermined`, `makeDecision(…, policy)` 확정 적합성 검증, `blocksRefinement` 공용화(align+assemble) |
| `parse/internal-decisions.ts` | **조건①** — 공개 64키를 건드리지 않고 파싱 판정(`conversionPrice`·`conversionShares`·`funding`·`treasuryBondEvent`·`recipientAllocation`·`sourceReadComplete`)을 `WeakMap`으로 저장 계층에만 전달. `decisionClearsStoredValue`/`decisionOverridesStoredValue` 정책 헬퍼 |
| `parse/treasury-bond-event.ts` | **U-R1a** — 자기사채 취득·매도 **업무 적용성 단일 판정** `resolveTreasuryBondEvent`(resolved/not-applicable/excluded/undetermined) + 게이트 신호 함수 이관(`bondAcquisitionSignal`·`shareAcquisitionSignal`·`saleBondSignal`·`saleAmountSignal`) |
| `parse/target-allocation.ts` | **U-R2a** — 대상자 배정 판정 단일기 `resolveTargetAllocation`(행별 disposition·복제표 same-fact/distinct-facts/unresolved·부분집합 입증·경합 보존) |
| `parse/threshold-contracts.ts` | **U-R4a** — 업무 개념별 임계값 레지스트리(14개 개념, 값·비교식·경계 포함성·승인 상태 `POLICY_PENDING`·site) + 명명 상수 + `assertThresholdRegistryConsistent`(모듈 로드 시 자체 검증) |

### U-R1d — 고정 귀속 ID 제거·실제 스코프 전달
- `structured-context.ts`: `scopeIdentity = deriveScopeIdentity({ attribution, issueRound: resolvedIssueRound, detailedRoundKey, form })` 를 상태에 추가.
- `price-evidence.ts`: `collectPriceEvidence(text, scope: PriceScope)`·`supportsIssuePrice(expected, scope, …)`·`supportsCoverUnitPrice(expected, scope, …)` — 스코프 인자 필수(빈 ID면 근거 미생성, fail-closed).
- 호출부 3곳(`structured-align.ts` `alignIssuePriceWithFunding`/`alignProspectusBondTerms`, `funding.ts` `prospectusCoverUnitSupported`)에 `state.scopeIdentity` 전달.
- `conversion.ts`: `decisionContext(issueRound, null)` → `decisionContext(scopeIdentity, "security")`.
- `structured-decisions.ts`: `decisionContext`의 `"current-event"`/`"current-security"` 기본값 제거.

### U-R3a — `makeDecision` 확정 적합성 검증·`fundingDecision` 계약 통일·`blocksRefinement` 단일화·합병보정 부활 차단
- `makeDecision` 이 `resolved`를 낼 때 **모두** 검증: (a) 값≠null, (b) 업무별 요구 범위(document/event/security/allocation) 입증 + trace의 `eventId`·`securityId`가 판정 스코프와 **같은 실 식별자**, (c) trace 역할이 policy 허용 역할, (d) `evidenceId`·`source` 존재(파생 출처는 `lineage` 필수), (e) 같은 스코프·역할에 다른 값의 적격 trace가 있으면 채택 값의 최고 `precedence`가 **엄격히** 높을 때만 해소(그 외 conflict).
  - 실패 시 강등 사유: `resolved-without-value` · `scope-unproven:event|security|event+security` · `no-eligible-evidence` · `no-eligible-evidence:excluded-only`(→excluded) · `no-eligible-evidence:other-values`(→conflict) · `eligible-competition-unresolved`(→conflict).
  - `evidenceIds`는 적격 matched만(전체 traces 낙하 제거). P8(적격+미확정 동값 병존)은 적격만 세므로 resolved 유지.
- `conversion.ts`: `conversionPricePolicy{roles:["conversion-price"],requiredScope:"security"}`, `conversionSharesPolicy{roles:["conversion-shares"],requiredScope:"security"}`. trace precedence: 정정·명시 조정가(`plaintext:adjusted`)=2, 라벨-값 표 칸(`table`)=2, 열형/행 일치=1, 평문·산술 파생=0. `convertible-shares`(산술)에 `lineage:"arithmetic:price×shares=funding"`, `convertible-shares-cell` 폴백에 적격 trace 추가(근거 없는 resolved 차단).
- `funding.ts`: `fundingDecision`을 `FieldDecision<number>`로 통일(makeDecision + trace; roles `["funding-total"]`, requiredScope `"document"` — 조달금액은 문서 전체 업무 범위). 출처 식별: 정정(2)·ACODE DNM_SUM·표지 모집총액·유상증자·전환사채 권면·차입·일반·파생(주식수×발행가/환율 환산, lineage).
- `structured-assemble.ts`: fundingDecision·conversionSharesDecision·conversionPriceDecision 소비를 `blocksRefinement`/`resolvedValue` 공용 함수로 통일.
- `structured-align.ts`: `alignProspectusBondTerms` 첫머리에서 `blocksRefinement(conversionPrice|conversionShares)` 확인(종전엔 표지 단가 블록 **뒤**라 우회 가능) · `alignIssuePriceWithFunding`에 `decisions` 전달.
- `dart-client.ts`: 합병보정(`applyStructuredPostGuards`) `decisionBlocked = blocksRefinement(priceDecision|sharesDecision)` 를 `upstreamUndetermined`에 포함 — conflict/undetermined/excluded면 사후 확정 승격 금지.
- 정상 경로 보존을 위한 정합 수정 1건: 열형 전환가 스캔에서 라벨-값 행이 머리글보다 먼저 오는 표(AC14·IND224-20)의 `labelValueSeen` 순서 버그 교정 — 코드 주석의 기존 계약("같은 표에 라벨-값 행이 있으면 그 값이 정본")대로 동작.

### U-R3b — 가격 업무 역할·텍스트 폴백 경계 강제
- `price-evidence.ts`: 40/80자 폴백 거리 상수를 레지스트리(`TEXT_FALLBACK_ISSUE_PRICE_DISTANCE`·`TEXT_FALLBACK_COVER_UNIT_DISTANCE`)로 치환, 주석에 **P-6(탐색 한계일 뿐 업무 귀속 입증 아님)** 명시. `supportsIssuePrice`는 `issue-price` 역할만, `supportsCoverUnitPrice`는 `issue-price|conversion-price` 역할만 허용(기존 유지).
- `structured-align.ts`: `alignIssuePriceWithFunding` — `conversionPrice` 판정이 경합·미확정·제외면 `supportedByConversionTerms` 금지(독립 `supportsIssuePrice` 경로는 유지).

### U-R1a — 자기사채 취득·매도 적용성 단일 판정 및 신원 자동 상속·복원 차단
- `resolveTreasuryBondEvent` 단일 판정:
  - 증권신고서(채무·지분·기타, 머리 3,000자 `증권신고서` 또는 서식 분류)는 **발행 신고서** — 취득·매도 신호가 걸려도 `excluded`(사유 `acquisition-signal-in-prospectus`/`sale-signal-in-prospectus`), 신호가 없으면 `not-applicable`.
  - 비(非)신고서: 취득 = 사채 취득 라벨 신호 ∨ 머리 제목 취득결정 서식 ∨ 자기주식 취득 서식(취득예정주식/신탁계약+자기주식+머리 자기주식취득 서식). 매도 = 매도 대상 사채 라벨 ∨ 머리 제목 매도결정 ∨ 재매각 처분내역 ∨ (약한 `(처분|매도) 금액` + 사채 매도 문맥 + 취득 아님). 한쪽이 resolved면 반대쪽은 `excluded`.
  - `disposalOnly`(처분내역 있고 `취득 후 … 권면잔액` 없음)를 판정으로 흡수 — 재매각 문서에서 과거 취득 이력 신호가 취득을 열지 못한다.
- `readTreasuryBonds`: resolved가 아니면 값은 물론 **`issueRound`·`bondName`까지 전 필드 null**(P-7: 키·타입 그대로, `emptyTreasuryBondAcquisition()`/`emptyTreasuryBondSale()` 빌더). 게이트 닫힘 시 `...spread` 신원 잔존(EXT-16·13) 제거.
- `structured-assemble.ts`: `bondResaleTerms` 스프레드는 `treasuryBondEvent.sale === "resolved"`일 때만(게이트 밖 덮어쓰기 차단). disposeOnly 특례 블록 제거(판정기로 일원화).
- `structured-align.ts`: `normalizeRoundConsistency` 에 TBS 추가(비적용 문서는 신원 null이라 자연히 제외).
- 저장 우회 차단(조건①):
  - `dart-client.ts` `documentResultInternal` → `attachInternalDecisions(aligned, {...})`.
  - `service.ts` `applyStructuredFields`: 판정이 `resolved`가 아니면(비적용·배제·경합·미확정) `treasuryBondAcquisition/Sale`을 빈 빌더로 비움 · 판정이 없으면(구조화 JSON 등) 종전 병합 유지.
  - `service.ts` 원공시 승계(부모 취득·매도 문서)는 원공시 판정이 `resolved`일 때만.
  - `restoreMissingDocumentFields`는 **원문 읽기 실패(문서 미판독) 경로에서만** 호출됨(종전 그대로) — 판독 완전한 재파싱은 복원하지 않는다(원문 불완전 시 기존값 자동 삭제 금지, 조건① B).
  - `extracted-field-policy.ts`: `treasuryBondAcquisition/Sale`에 `guardedChildren: ["issueRound","bondName"]` 등재(문서화 + 복원 가드 대상 명시).
  - `extracted-integrity.ts`는 변경하지 않음(사후 `exactIssuanceName` 정리 규칙은 다른 목적 — 주식 공시·다회차 불일치 — 로 신원 투영 경로와 무관).
- `service.ts` `sanitizeRecipients`·`readRecipients` 등은 U-R2a에서 함께 정리(아래).

### U-R1b — 상세 회차 입증 기준 통일·순서 반전 불변
- `structured-context.ts`: 본문 사채 명칭 후보를 **전부** 수집(`bodyBondNameCandidates`), 문맥(`과거`/`현재` 표지)은 **앞선 텍스트(이전 후보 끝~이 후보 앞 48자)**에서 가장 가까운 표지로만 정한다(다음 후보 문맥 번짐 차단). 표 칸 줄바꿈은 공백 1개로 접는다.
- `detailedRoundKey` 후보에 **본문 상세 후보 전부**를 대조(`317-1`·`317-2` 가 함께 있으면 상세 미입증 → null).
- 선택 규칙: ① 과거 문맥 후보 배제 ② 상세가 입증되면 그 상세만(+같은 상위의 요약 후보) ③ 상세 미입증이면 상세 후보 자동 채택 금지(문맥 `현재` 유일 후보만) ④ 같은 상위라도 증권 종류(전환사채·신주인수권부사채·교환사채)가 갈리면 경합(null) ⑤ 동일 값 반복은 하나의 사실. 약한 회차 근거(`strongRoundEvidence` false)일 때의 종전 계약은 유지.
- 공개 `issueRound` 접힘(`317-1`→`317회`)은 불변.

### U-R2a — 대상자 배정 판정 단일화·복제표 1회 정규화·정상 행 보존·경합 보존
- `structured-readers.ts`: `recipientTableMismatch` 전량 삭제 블록 제거 · 표별 블록 서명·절 문맥·행별 표 id(`rowTableIds`·`tableMeta`, 내부 전용) 수집.
- `funding.ts` `resolveFundingAmounts`: `recipientAllocationConflict` 자체 판정 블록 제거 → `resolveTargetAllocation` **1회** 실행. kept 행만 남기고 `subscribers`를 유지 행 이름으로 재구성, `recipientTableRejected`는 판정기 `rejected`(유효 행 0)로.
- `extracted-store-guards.ts` `sanitizeRecipients`: 합계 비율(1%·3배) 삭제 블록 제거 — 라벨·머리글 행 정리만.
- `target-allocation.ts` 판정:
  - 행별 disposition: `valid` · `duplicate`(same-fact 복제표의 비대표 표 행) · `contaminated`(라벨·머리글) · `conflict-excluded`(집계 부분집합 미입증 행).
  - 복제표: 행 튜플 서명 동일 + 블록 서명(공백 제거) 동일 + 절 문맥 동일 → `same-fact`(1벌 정규화) · 블록 같고 절 다름 / 행 같고 블록 다름 → `unresolved`(병합·이중합산 금지, conflict) · 같은 (이름·금액)이 서명 다른 표에 재등장 → `distinct-facts`(둘 다 보존).
  - 집계 경합: 합계가 1% 미만·3배 초과(임계는 레지스트리 상수, 값 불변)이면 **조달금액과 일치하는 최대 부분집합**만 `valid`, 나머지 행 `conflict-excluded`; 부분집합 없으면 행을 지우지 않고 `conflict`로 남긴다(빈 배열 은폐 금지). `recipientListPartial`(대표만 기재 서식)이면 집계 검사 생략(기존 계약).
  - 경합 상태는 `internalDecisions.recipientAllocation`(비공개)로만 전달 — 공개 `invariants` 불변, 새 공개 필드 0(P-3 부합).

### U-R4a — 임계값 28사이트 업무 개념별 레지스트리화 (수치·비교 동작 불변)
- `threshold-contracts.ts`: 14개 개념 — `PRICE_AMOUNT_TOL 0.01` · `RECIPIENT_SUM_MIN_RATIO 0.01` / `RECIPIENT_SUM_MAX_MULTIPLE 3` · `DERIVED_AMOUNT_CAP 1.01` · `STATED_TOTAL_PREF 1.5` · `IMPLIED_SHARES_FLOOR 0.01` · `PRICE_AMOUNT_ABS_TOL 0.01` · `FUNDS_TOTAL_TOL 0.01` · `FUNDS_TABLE_MATCH_TOL 0.02` · `DERIVED_UNIT_PRICE_ROUNDING 0.5` · `DEGENERATE_SHARES_RATIO 0.5` · `RIGHTS_ISSUE_RECALC_TOL 0.02` · `TEXT_FALLBACK_ISSUE_PRICE_DISTANCE 40` · `TEXT_FALLBACK_COVER_UNIT_DISTANCE 80`. 전부 `approvalStatus: POLICY_PENDING`(P-4·P-6: 수치 근거 승인 전 변경 금지).
- 리터럴 치환: `structured-align.ts`(5) · `structured-assemble.ts`(6) · `structured-fields/conversion.ts`(9) · `structured-readers.ts`(8) · `structured-fields/funding.ts`(4) · `funds.ts`(12) · `extracted-store-guards.ts`(1, U-R2a로 제거) · `price-evidence.ts`(2) — 총 **47개 비교 사이트**를 명명 상수로 치환(값·부등호 방향·경계 포함성 동일). 정합성 자체 검증은 모듈 로드 시 실행.

---

## 3. v8.18 필수 구현 조건 5가지 대응

| 조건 | 대응 | 증거 |
|---|---|---|
| ① 저장 복원: null 여부가 아니라 상태로 구분(오염 부활 차단 + 정상값 무조건 삭제 방지) | 판정 6상태를 `WeakMap`(`internalDecisions`)으로 저장 계층에 전달. `conflict`·`undetermined`·`excluded` → 저장값 비움 · `resolved` → 확정값 덮음 · `not-applicable`(사건 적용성 필드) → 비움 · `absent`/판정 없음 → 기존 병합 유지 · 원문 미판독 → `restoreFieldsForUnreadableSource` 복원 허용 | 신규 시험 `d03-v226-storage-decisions.test.mjs` 7/7 PASS(메모리 모의) |
| ② 정상 대조군 원문 확인(취득4·매도11 후보를 정상으로 믿지 않음) | T3 재확인(15/15 `contaminated-not-event`)을 전제로 15문서가 아닌 **실제 사건 대조군**(fixture sal-extract 취득/매도·합성 재매각·자기주식 취득/신탁 fixtures)으로 검증. 15문서는 v226에서 16/16 전 필드 null | `verification/m7-v226.json` · cohort·golden diff · T3 `normal-controls-recheck.md` 교차 참조 |
| ③ 복제표 판정: 해시·이름·금액 일치만으로 same-fact 확정 금지 | `same-fact`/`distinct-facts`/`unresolved` 3분류(블록 서명 + 절 문맥 + 행 서명), 별도 배정 보존, unresolved는 병합·이중합산 금지 | M7 재구성 프로브 11 시나리오 v225↔v226 대조 |
| ④ `makeDecision`: null 동등성·숫자 동일성 통과 금지 | 확정 적합성 5축 검증(값·스코프 입증·역할·적격 원천/계보·경합 해소). 실제 스코프 식별자 + 입증 여부 | P1~P14 프로브 14/14 PASS |
| ⑤ 전 경로 방어(표지·정렬·조립·사후 정리·저장 게이트·정정 승계·기존값 복원) | blocksRefinement를 align 첫머리·alignIssuePrice·alignFunding·assemble·합병보정·저장 병합·부모 승계에 적용 · bondResaleTerms·disposalOnly를 판정 소비로 통일 · `restoreMissingDocumentFields`는 원문 미판독 경로 전용 유지 | 아래 §4 시험 교차 비교 |

정책 경계: **P-2**(과거 문맥 배제·경합 보존 — RN02/04/07/08 null) · **P-3**(경합은 내부 trace만, 공개 `invariants` 불변) · **P-5**(명시 정정·현재 조건만 경합 해소, 행 순서 금지) · **P-6**(40/80자 탐색 한계 상수화) · **P-7**(비적용 문서 하위 객체 키·타입 유지, 값만 null) · **POL-D03-CORRECTION-01**(물리적 마지막 행 단독 우선 없음, 일괄 null 없음).
**보류 준수**: U-R1c(P-1) 미변경 — 단, U-R1b 후보 선택의 부수효과로 `20201014000275` `exactIssuanceName`이 본문 명칭(`제3회 무기명식 이권부 무보증 전환사채`)으로 나온다(16A가 "원문에 명칭이 있는데 `제N회 사채`인 경로는 결함"이라 지적한 방향 — P-1 확정 시 재확인 대상). U-R2b(P-4) 미변경 — 임계 수치 불변. 기존 기대값 9개·시험 원본·공개 64키/순서/타입·`invariants`·`issuanceResult.status`·`m-8/9` 불변. 특정 공시·회사·금액 하드코딩 0.

---

## 4. 전 시험 교차 비교 (v225 기준선 ↔ v226)

| 시험 | 기준선(v225) | v226 | 차이 |
|---|---|---|---|
| `node --experimental-strip-types --test test/*.test.mjs` 전체(신규 시험 포함) | 1264건: PASS 1206 · FAIL 56 · skip 2 | **1271건: PASS 1212 · FAIL 57 · skip 2** (신규 7건 전부 PASS) | NEW 1: `R3 블루엠텍…`(§8) · 기존 실패 56건 동일 |
| `product115`(d03 v221/222/223 `.ts`) | 111 PASS / 4 FAIL(#70·#102·#114·#115) | 111 / 4 — 같은 4건 | 동일 |
| 적대 35 (`indrev-v224-adv`) | 35 / 0 | 35 / 0 | 동일 |
| 강화 38 (`v225-enhanced-eval`) | 38 / 0 | 38 / 0 | 동일 |
| suited 40 (`indrev-v223-adv`) | 39 / 1(IND223-25) | 39 / 1(IND223-25) | 동일 |
| e224 통합 40 | 39 / 1(E224-P02) | 39 / 1(E224-P02) | 동일 |
| v223 강화 176 | 167 / 3(V223-34·46·47) / 5 obs | 167 / 3 / 5 | 동일 |
| 저장/재파싱 메모리 모의(신규 7) | — | **7 / 0** | 신규 |
| RN01~RN08(+RN03R·RN04R·RN08R·RN01_title) 12건 재구성 프로브 | 12건 관측 기록(`rn-v225.json`) | §5 표 | 순서 반전 불변·경합 보존 |
| M7·EXT-11A 재구성 11 시나리오 | `m7-v225.json` | §6 표 | 복제 1~4 정규화·정상행 보존 |
| P1~P10(+P11~P14) makeDecision 프로브 | v225: P2~P6·P9 resolved 유지(결함) | **14 / 14 PASS** | §7 표 |
| T3 키트 단위 selftest(`--dist` 없음) | — | PASS 66 / FAIL 0 / SKIP 1 | `--dist=dist-v226`는 지문 게이트(동결 v225 SHA 고정)가 `BASELINE_SHA_MISMATCH(3)`로 거부 — 설계상 정상, T3 키트 무수정 |
| T3 키트 관측 모듈로 63건 골든 `full-snapshot` diff | — | 43문서 변경, **모든 변경이 의도 경로**(`treasuryBond*` 신원 null + 하이퍼코퍼레이션 1문서 recipients) · 키 배열·순서·개수 100% 동일(64키, 1문서 선택 키 65키 동일) | `verification/t3-diff-golden.json` |
| 코호트 33문서 (`final-cohort33.jsonl` sha `192c1aa8…`) | `cohort33-v225.jsonl` sha `8f6dfcec…` | 33/33 문서 변경 = treasury 하위 신원 null 33 + exactIssuanceName 1 | §5 |

---

## 5. RN01~RN08 재구성 결과 (v225 → v226)

원본 T1·T2 프로브 입력은 보존돼 있지 않아(관측표만 증거) 설명표의 조건을 합성 입력으로 **재구성**했다 — 원본 복원 아님(`verification/rn-v226.mjs`, 결과 `rn-v225.json`·`rn-v226.json`).

| ID | 기대 | v225 | v226 | 판정 |
|---|---|---|---|---|
| RN01 상위 317·현재 317-1 | 상세 보존 | 317-1 보존 | 317-1 보존 | 유지 |
| RN02 과거 317-1만 | 과거 자동 승격 금지 | 317-1 채택(결함) | `제317회 사채`(배제) | 개선 |
| RN03 과거 317-1·현재 317-2(과거 먼저) | 현재 귀속 | 317-1 채택 | 317-2 | 개선 |
| RN03R 순서 반전 | RN03와 동일 | 317-2 | 317-2 | 순서 불변 |
| RN04 317-1·317-2 동등 후보 | 경합(null) | 317-1 | `제317회 사채`(경합 보존) | 개선 |
| RN04R 순서 반전 | RN04와 동일 | 317-2 | `제317회 사채` | 순서 불변 |
| RN05 상위 317·316-1 | 기존 교정 유지 | `제317회 사채` | `제317회 사채` | 유지 |
| RN06 회차 미확정·상세 명칭만 | 317-1 보존 | 317-1 | 317-1 | 유지 |
| RN07 상위 317-2·본문 317-1 | 상세 충돌 차단 | 317-1 채택(결함) | `제317회 사채` | 개선 |
| RN08/RN08R 같은 상위 다른 증권 종류 | 역할 구분 | 순서 의존(전환사채/신주인수권부사채) | 둘 다 `제317회 사채` | 개선·순서 불변 |
| RN01_title 제목 제317회·317-1 | 317-1 보존 | 317-1(funding null) | 317-1(funding null) | 유지 |

---

## 6. M7·EXT-11A 재구성 결과 (v225 → v226)

원본 프로브 입력 보존 안 됨 → 관측표 조건으로 재구성(`verification/m7-v226.mjs`). "v226 alloc"은 비공개 내부 판정(`internalDecisions.recipientAllocation`).

| 시나리오 | v225 (행수·합·rejected) | v226 (행수·합·rejected · alloc) | 판정 |
|---|---|---|---|
| A1-dup1 (복제 1회) | 1행 4B · false | 1행 4B · false · resolved | 유지 |
| A2-dup2 (복제 2회) | 2행 8B · false | **1행 4B** · false · resolved(정규화) | 개선 |
| A3-dup3 (복제 3회) | 3행 12B · false | **1행 4B** · false · resolved | 개선 |
| A4-dup4 (복제 4회) | **0행 rejected true**(전량 삭제) | **1행 4B** · false · resolved | 개선 |
| A5-M7 (복제 2회 + 정정 4B→8B) | 2행 8B · funding 4B | **1행 4B** · funding 4B | 개선 |
| B1 정상2+오염1(합 11B>3×2B) | **0행**(정상 2 소실) | **정상 2행 2B** · false · conflict/aggregate-sum | 개선 |
| B5 정상2+오염1(합 15M<1%×2B) | **0행** | 3행 15M · false · conflict/aggregate-sum(부분집합 입증 없음 → 행 보존) | 개선 |
| B3 정상 2만 | 2행 2B · false | 2행 2B · false · resolved | 유지 |
| B4 정상2+머리글 오염 1 | 2행 2B · false | 2행 2B · false · resolved | 유지 |
| C1 동일 투자자·동일 금액 2행 | 2행 1B · subscribers 1 | 2행 1B · subscribers 1 · resolved | 보존 |
| C2 동일 투자자·다른 금액 2행 | 2행 1B · subscribers 1 | 2행 1B · subscribers 1 · resolved | 보존 |

---

## 7. P1~P14 makeDecision 프로브 (v226, `verification/p1-p10-v226.json`)

| ID | 입력 | v225 결과 | v226 결과 |
|---|---|---|---|
| P1 resolved+적격 동값 | — | resolved | **resolved** ✓ |
| P2 resolved·빈 traces | resolved 유지(결함) | **undetermined(no-eligible-evidence)** |
| P3 resolved·제외만 | resolved 유지(결함) | **excluded(no-eligible-evidence:excluded-only)** |
| P4 resolved·적격 다른 값만 | resolved 유지(결함) | **conflict(no-eligible-evidence:other-values)** |
| P5 resolved·타 사건 적격 | resolved 유지(결함) | **undetermined(no-eligible-evidence)** |
| P6 resolved·적격 5,000·8,000 경합 | resolved(첫 값) | **conflict(eligible-competition-unresolved)** |
| P7 resolved null | undetermined | **undetermined(resolved-without-value)** ✓ |
| P8 resolved·적격 + 미확정 동값 | resolved | **resolved** ✓ (P8 보존) |
| P9 ctx 미입증(undetermined 문서) | resolved | **undetermined(scope-unproven:event+security)** |
| P10 conflict 5,000 | conflict·null | **conflict·null** ✓ |
| P11 경합 해소(precedence 2 vs 1) | — | **resolved 5,000** |
| P12 역할 불일치(issue-price) | — | **undetermined** |
| P13 파생 출처·계보 없음 | — | **undetermined** |
| P14 파생 출처·계보 있음 | — | **resolved** |

---

## 8. 코호트 31필드 전이표(v225 → v226)와 신규/기존 실패·개선·정책 미결

### 8.1 31필드 전이(전체 1건=1행: `results/cohort31-transition-v225-v226.json`)

| v225 판정(transition) | 건수 | v226 값 | v226 분류 |
|---|---:|---|---|
| fixed (#1 `20201014000275 issueRound`) | 1 | `3회` 유지 | fixed(유지) |
| unverified (#2 `20201014000275 exactIssuanceName`) | 1 | `제3회 사채` → `제3회 무기명식 이권부 무보증 전환사채` | 근거 명칭으로 개선 — **정책 P-1 확인 대상** |
| regressed (#3,4,6,7,9,10,12,15,17,19,22,23,25,28,30 — 15건) | 15 | 전부 `null` | **corrected(null)** — T3 재확인(취득·매도 사건 없음)과 정합 |
| still-incorrect (#5,8,11,13,14,16,18,20,21,24,26,27,29,31 — 14건) | 14 | 전부 `null` | **corrected(null)** — 오귀속 명칭·회차 제거 |

- 코호트 33문서 전체 diff: 변경 필드는 `treasuryBondAcquisition/Sale`의 `issueRound`·`bondName`·값 필드(전부 null) + `20201014000275` `exactIssuanceName` 1건뿐. 그 외 공개 필드 변경 0.
- 15문서(취득 4·매도 11)는 T3 `normal-controls-recheck.md`에서 15/15 `contaminated-not-event`로 확인 — **정상 보존 대조군으로 분류하지 않았고**, v226에서 16/16(대조군 `20200924000435` 포함) 취득·매도 객체 전 필드·신원 `null`.
- 실제 정상 대조군(`iel-20261013000135-acquisition.html`·`iel-20261130001788-sale.html`·합성 재매각·자기주식 취득/신탁 fixtures·A15/A26)은 전부 유지: 적출 fixture — acquisition `faceValue 4,500,000,000`·`acquisitionAmount 4,730,971,500`·`postAcquisitionBalance 4,500,000,000` 유지(J 양성·gate-j 7/7 PASS), sale `faceValue 1,345,500,000`·`saleAmount 1,999,725,000`·`initialBondAmount 9,000,000,000` 유지, 합성 재매각 `bondResaleTerms` 4.68B/1.65B/매수자 2곳 유지.

### 8.2 실패 분류

| 구분 | 내용 |
|---|---|
| **신규 실패(1)** | `R3 블루엠텍: 공모희망가 하단 최저가액을 최저 조정가액으로 읽지 않는다`(repro-corpus) — 이 문서는 `증권신고서(지분증권)`인데 귀속 판정이 `currentBusinessEvent=undetermined`·`targetSecurity=undetermined`(본문에 신주 발행가액 등 지분 증권 구조 근거 없음). 조건④의 스코프 입증을 엄격 적용하면 `conversionPrice 10,500`은 **미확정(null)** 이 맞다. 기존 시험은 부수적으로 conversionPrice 10,500을 기대하고 있었다(lowestAdjustmentPrice null이 원래 목적). → **의도된 강화에 따른 기존 기대와의 충돌(정책 미결: 귀속 판정에 지분증권 공모 근거 보강 또는 기대값 조정 중 택1, 별도 승인 필요)** |
| **기존 실패(56)** | 기준선과 동일 집합·동일 건수. product115의 #70·#102·#114·#115(설계 문서가 "별도 승인"으로 명시한 기존 기대값)·v223eval 3건·adv40 1건·e224 1건 등 |
| **개선(전이)** | 코호트 31필드 중 29건 오귀속 제거(→null) · unverified 1건 본문 근거 명칭 · RN02/03/04/07/08(순서 불변) · M7 복제 1~4 정규화·정상 2행 보존 · B1/B5 전량 삭제 → 행 보존 + conflict · P2~P6·P9 resolved 오확정 차단 |
| **정책 미결** | (a) `exactIssuanceName` 정확명/표시명(P-1 — §8.1 #2) (b) 임계값 업무 근거(P-4·P-6 — 레지스트리 `POLICY_PENDING`) (c) 블루엠텍류 지분증권 문서의 scoped 스코프 입증 기준 (d) 복제표 same-fact 서명 정의(업무 확인 — 현 구현: 행 튜플 서명+블록 서명+절 문맥) (e) 저장 병합 정책 변경(`recipientTableRejected: preserve` 등)은 승인 범위 밖으로 미변경 |

---

## 9. 미확인 사항·후속 확인 필요

1. **원본 프로브 입력 부재**: RN01~08·M7·EXT-11A·P1~P10 의 원본 입력 문서는 보존돼 있지 않아(관측표만 존재) 같은 조건의 **재구성 입력**으로 대조했다. 원본 입력으로의 재확인은 원본 복원 시 별도 수행 필요.
2. **T3 키트 통합 검사(`--dist=dist-v226`)**: 키트의 지문 게이트가 동결 `dist-v225` SHA를 고정하므로 `BASELINE_SHA_MISMATCH(3)`로 거부된다(정상). 대신 키트의 관측 모듈(`snapshot`·`full-snapshot`·`diff-snapshot`)을 `dist-v226`에 직접 적용해 63건 골든 전체 경로 diff와 14경로 원자 관측을 수행했다(`verification/t3-diff-golden.json`).
3. **v225 mutated test suite**(`tests/v225-mutation/run-mutations.mjs`): 소스 변이 후 빌드하는 자체 경로 가정이 있어 이번 작업에서 실행하지 않았다.
4. **하이퍼코퍼레이션(20260513000874)**: U-R2a로 `recipientDetails`가 v225의 전량 삭제(0행)에서 10행 보존 + `conflict/aggregate-sum`로 바뀌었다(골든 기대값 시험에는 이 필드가 포함되지 않음, 스냅샷 시험은 기준선부터 실패 상태). 행 중 일부(`13,335,216주`·`대표이사(대표조합원)` 등)는 라벨 판별로 거르지 못한 행으로, 오염 행 판별 기준 세부는 정책 미결(§8.2 d·e)이다.
5. **저장·재파싱 모의는 메모리 합성 데이터**로만 수행했다(DB 쓰기 0 · 운영 재파싱 0 · 백필 0). 실 DB 행은 변경하지 않았고, 재처리 시 코호트 11문서 하위 29필드가 null로 돌아갈 예정(별도 승인 범위).
6. **`dart-client.mjs` 외 산출물**: `service.mjs` 등 다른 번들도 같은 소스로 재빌드됐으나, 동결 대조 대상 `dist-v226.mjs`는 `dart-client.mjs`이다(보고서 내 서비스 계층 모의 시험은 재빌드된 `service.mjs`로 실행).

---

## 10. 재현·검증 명령 (요약)

```sh
D=/workspace/.tmp/d03_v226_impl; OUT=/workspace/downloads/d03-v226-impl-20261227
# 빌드(격리 트리) — tsc --noEmit → build.mjs → dist-v226.mjs
sh $D/build.sh
sha256sum $D/dist-v226.mjs   # 249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7
# 전체 시험(신규 시험 포함)
cd $D/dart/artifacts/api-server && NODE_ENV=test /workspace/.tools/node22/bin/node --experimental-strip-types --test test/*.test.mjs
# 프로브
node $OUT/verification/rn-v226.mjs $D/dist-v226.mjs /tmp/rn.json
node $OUT/verification/m7-v226.mjs $D/dist-v226.mjs $D/dist-v226-internal.mjs /tmp/m7.json
node $OUT/verification/p1-p10-v226.mjs $D/dist-v226-internal.mjs /tmp/p.json
# 체크섬(비순환 — SHA256SUMS.txt 자신 제외)
cd $OUT && sha256sum -c SHA256SUMS.txt
```
