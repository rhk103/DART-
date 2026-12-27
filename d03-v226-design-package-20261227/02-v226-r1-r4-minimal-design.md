# 02 — D-03 v2.2.6 최소 충분 구조 교정 설계 (R1~R4)

- 작성: 2026-12-27 KST · 트랙 B · **설계 문서만** (v2.2.6 제품 코드·시험·기대값·CI·공개 계약 변경 0)
- 근거: 외부 통합 감사 v8.16 §15·§16(`attachments/2026-12-27/Pasted text-80dc0afdd9c44a91964d29bdcdcc8da8.txt`) · T1·T2 증거 7파일(`downloads/d03-v225-v813-t1-t2-evidence-20261226/`) · 236 R2·파서 계약(`.tmp/bplus-stage/d03-v225-bplus-t1t2-and-t3-inputs-20261227/t3-inputs/`)
- 코드 기준: **v2.2.5 patched 소스** `downloads/dart-main-d03-v225-impl-20261226/patched/src/dart-bot/**` (동결 dist `dist-v225.mjs` = 662,382 B · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`로 빌드한 트리). 아래 파일·줄은 모두 이 트리 기준이다. `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`는 v2.2.5 미반영(변경 0).
- 압축 원칙(v8.17 DART-FAST-TRACK-01): 구현 착수에 필요한 **코드 위치·변경 계약·의존·최소 변경·정상 대조군·금지·검증 게이트** 중심으로 적는다. 이미 확인된 사실은 재조사하지 않고 근거 ID로 연결한다.
- 표기: `①`~`⑩`은 v8.16 §16이 요구한 축별 10항목 순서다. **제안**은 설계 판단, **실측/확인**은 증거·소스에서 확인한 사실이다.

---

## 0. 구현 승인 단위 분해 (즉시 구현 가능 vs 정책 선행)

v8.17 지침 2항에 따라 R1~R4를 **하나의 구현 승인 단위**로 묶어 제출하되, 각 하위 단위를 「즉시 구현 가능」과 「선행 업무정책 확정 필요」로 분리한다. 즉시 단위는 정책 확정을 기다리지 않고 착수 가능하며, 정책 선행 항목은 그와 무관한 구조 교정을 막지 않는다.

| 단위 | 축 | 내용(최소 변경) | 선행 조건 | 관련 EXT |
|---|---|---|---|---|
| **U-R1a** | R1 | 자기사채 취득·매도 **사건 존재 판정을 단일 결정으로** 만들고, 사건이 없으면 하위 객체의 신원(issueRound·bondName)까지 null로 투영. `disposalOnly`·`bondResaleTerms` 덮어쓰기·`restoreMissingDocumentFields` 우회를 같은 결정 소비로 통일 | 없음(즉시) | 07·12·13·16 |
| **U-R1b** | R1 | 상세 회차 입증을 **접힌 `issueRound`가 아니라 보존된 상세 토큰**으로 판정. 상세 후보 다툼은 첫 매치 자동 채택 금지(상세 충돌 차단 분기 도달 가능화) | 없음(즉시) — 단 최종 상태 어휘(null vs conflict)는 P-2 | 15·20 |
| **U-R1c** | R1 | `SecurityIdentity` 내부 구조로 **원문 정확명(exactName)과 표시명(displayName)** 분리. 정확 근거가 있을 때 `제N회 사채`로 축약 금지 | **P-1**(공개 `exactIssuanceName` 계약 의미) | 16A·16B |
| **U-R1d** | R1 | 사건·증권 귀속 ID의 고정 문자열(`current-event`/`current-security`) 제거 — 문서 귀속(attribution)의 실제 사건·증권 식별자 전달 | 없음(즉시) | 02 |
| **U-R2a** | R2 | 대상자 거부·삭제 규칙 **3중 구현(리더·펀딩·저장 게이트)을 단일 판정기로 통합**. 표 단위 전량 삭제 대신 행별 근거 판정, 동일 사실 복제표는 1회로 정규화, 경합 상태 보존·전달 | 없음(즉시) — 경합 공개 경로(§R2 ⑩ P-3)만 승인 필요 | 11·11A·17·18·21 |
| **U-R2b** | R2 | 대상자 합계 임계(1%/3배)·파생 금액 상한(1.01)·명시 총액 우선(1.5)의 **업무 근거 계약화** | **P-4**(수치 승인) | 06·06A |
| **U-R3a** | R3 | `makeDecision`에 **확정 적격성 강제**: resolved는 같은 사건·증권의 적격 trace가 같은 값으로 1개 이상 있을 때만. `fundingDecision`도 같은 `FieldDecision` 계약으로 통일. 하류 부활(표지 정렬 블록·합병보정) 차단 | 없음(즉시) — 경합 해소(P6) 규칙은 P-5 | 14·19 |
| **U-R3b** | R3 | 가격 역할(발행가·전환가·기준) 근거를 정렬 단계까지 관통, 텍스트 폴백 경계는 계약 값으로 표기 | 없음(즉시) — 40자 폴백 계약 판단은 P-6 | 03·04·05 |
| **U-R4a** | R4 | 임계 28사이트를 **개념 ID별 계약 표**(단일 내부 레지스트리)로 묶고 리터럴을 명명 상수로 치환(동작 동일), 미승인 수치는 `PENDING` 표기(최종 진위 판정자 사용 금지 플래그는 P-4와 연동) | 없음(즉시, 동작 불변) | 06·06A |
| **U-R4b** | R4 | 시험 검증 구조: T3 B+ 부록(03 문서)·`AtomicAssertionEvidence`·목표/부가 단언 분리·기대 유형 태그·평가기 관측 경계 보강 설계, **EXT-CI-001 등록 설계**(CI 실제 변경 없음) | 없음(설계 즉시) — CI 반영은 별도 승인 | 01·08A·09A·10·CI-001·AUDIT-004 |

**선행 업무정책(P)** — 확정 전에는 해당 하위 설계의 최종 상태 어휘·기대값을 고정하지 않는다.

| ID | 결정 사항 | 막히는 범위 | 현재 임시 기준 |
|---|---|---|---|
| **P-1** | `exactIssuanceName`이 「원문 정확명」인가 「표시용 일반명 폴백 허용」인가 | U-R1c | 정확 근거가 있을 때만 정확명, 폴백은 표시 전용 표기 |
| **P-2** | 상세 회차 현재 귀속 입증 요건(RN02·04·07·08): 과거 상세 후보를 배제할지, 경합(`null`)으로 둘지 | U-R1b의 최종값 | 상세가 입증되지 않으면 후보 채택 금지(경합 보존) |
| **P-3** | 대상자 경합 상태를 어느 **기존 공개 경로**(`invariants` 코드 vs `recipientTableRejected` 의미 확장 vs 내부 전용)로 전달할지 | U-R2a 소비처 | 내부 판정 + `invariants` 레코드(새 필드 아님) — 승인 필요 |
| **P-4** | 임계 수치(1%·3배·1.01·1.5·0.01 하한·0.5·0.02)의 업무 승인 근거 | U-R2b·U-R4a | 수치는 현행 유지, 근거 없는 수치의 최종 판정자 사용 금지 규칙은 별도 |
| **P-5** | 적격 후보가 서로 다른 값으로 경합(P6: 5,000·8,000)할 때 우선순위·정정 근거 규칙 | U-R3a의 conflict 상태 | 경합 → 비확정(`conflict`) 유지 |
| **P-6** | 40자(발행가)·80자(표지 단가) 텍스트 폴백 거리 계약의 업무 근거 | U-R3b·03 문서 | 현행 정규식 경계(포함) 계약으로 표기 |
| **P-7** | 업무 비적용 문서에서 하위 객체(`treasuryBondAcquisition`/`Sale`)의 **존재 자체**(빈 객체 유지 여부) | U-R1a의 공개 형태 | 객체는 유지하되 신원 포함 전 필드 null(현행 형태 보존) |

하나의 구현 승인 단위 = **U-R1a·R1b·R1d·R2a·R3a·R3b·R4a·R4b(즉시) + U-R1c·R2b(정책 후속)**. 구현 순서·검증 게이트는 §5.

---

## 1. 공통 불변 조건과 공개 계약

1. **4대 불변 조건**(v8.16 §17): ① 없는 업무 사건을 만들지 않는다 ② 확인된 사실을 다른 사건·증권·역할에 귀속하지 않는다 ③ 경합·오염이 있어도 독립적으로 정상인 정보를 삭제하지 않는다 ④ 확정값은 적격 근거와 추적 가능한 계보를 가진다.
2. **공개 계약 불변**(실측: 파서 계약 §4.2 + 이번 RC1-A 프로브): `parseReportDocumentHtml`·`analyzeDocumentSemantics` export, `structured` 키 **64개**(같은 순서; 첨부 마커 문서 66개=`attachmentOnly`·`attachmentNames` 추가), `recipientDetails[]` 항목 키 8(선택 `shares`·`fundLabel` 포함), `subscribers: string[]`, `recipientTableRejected: boolean`, `treasuryBondAcquisition` 17키·`treasuryBondSale` 19키. v2.2.6은 **키 이름·타입·순서를 바꾸지 않는다**. 새 판정은 내부 `FieldDecision`·`evidenceIds`·`role`로만 나른다.
3. **최소 충분**: 기존 함수 책임(컨텍스트→추출기→조립→정렬→후처리 게이트)을 유지하고, 공통 원인(사건 존재 판정 부재·판정 계약 미강제·중복 구현·상세 회차 접힘)을 제거한다. 전면 재작성·임계값 단순 조정·회사/접수번호/금액/시험 ID 하드코딩 금지.
4. **판정 어휘**(기존 6상태 유지): `resolved | absent | not-applicable | excluded | undetermined | conflict`. 하류는 `resolved`일 때만 값을 소비하고 `conflict·undetermined·excluded`는 다른 경로로 되살리지 않는다(이미 계약, 강제가 부족한 것이 문제).
5. 파이프라인 순서 계약(바꾸지 않음, `structured-extractors.ts` L43–45 `STRUCTURED_PIPELINE`): 가격 → 자금목적 → 조달 후보 → 주식수·최저가 → 정정 → 전환 제한·행사 → 증자방식·청약결과 → 자기사채·미상환 → 대상자·통화 → 조달금액 확정 → 전환가액·주식수.

---

## 2. R1 — 업무 적용성·대상 증권·상세 회차·정확 명칭
대상: `EXT-V225-02·07·12·13·15·16·16A·16B·20`

### ① 실제 코드 위치 (파일:줄 / 함수 / 역할)

| 위치 | 함수/상수 | 현 동작(확인) |
|---|---|---|
| `parse/structured-fields/treasury-bond.ts:62–88` | `bondAcquisitionSignal`·`shareAcquisitionSignal`·`acquisitionGateOpen`·`saleGateOpen` | 사건 존재 게이트(라벨-양수값 2신호) |
| `…/treasury-bond.ts:90` | `readTreasuryBonds` | 하위 객체 생성 진입 |
| `…/treasury-bond.ts:109–111` | `treasuryBondAcquisition = { issueRound, bondName: exactIssuanceName, … }` | **게이트와 무관하게 상위 발행 신원 초기화** |
| `…/treasury-bond.ts:374–376` | `treasuryBondSale = { issueRound, bondName: exactIssuanceName, … }` | 동일 |
| `…/treasury-bond.ts:786–792` · `793–800` · `801` | `gatedAcquisition`·`gatedSale`·return | 게이트 닫힘 시 다른 필드만 null, **`...spread`로 issueRound·bondName 잔존** |
| `parse/structured-context.ts:115–134` | `bondFullNameMatch`·`fallbackRound`·`issueRound=resolveIssueRound`·`resolvedRoundDigits` | 공개 회차는 `issueRoundLabel`로 상위 접힘 |
| `parse/structured-context.ts:141–157` | `detailedRoundKey` | **상세 회차(`317-2`) 보존**(유일한 보존처) |
| `parse/structured-context.ts:163–186` | `bodyNameRoundDigits`·`strongRoundEvidence`·`bodyNameMatchesCurrentRound`·`currentBodyBondName` | 명칭 판정이 **접힌** `resolvedRoundDigits`와 비교(L178–182) → 상세-상세 차단 분기 도달 불가 |
| `parse/structured-context.ts:188–199` | `bondFullKind`·`exactIssuanceName` | 정확명 후보 없으면 `제${issueRound} 사채` 폴백 |
| `parse/guards.ts:195–219` · `225–251` · `173–191` | `issueRoundLabel`·`resolveIssueRound`·`isCanonicalIssueRound` | `raw.includes("-")` → head로 접음(연도형 `2026-1-1`만 상세 유지) |
| `parse/structured-align.ts:35–76` · `125·141` | `normalizeRoundConsistency` | 최종 구조에서 부모(`issueRound`/`exactIssuanceName`)와 **TBA만** 재조정, TBS 미포함 |
| `parse/structured-align.ts:400–405` | `alignProspectusBondTerms` `coverBondMatch` | 표지 문구로 `issueRound`·`exactIssuanceName`을 **무조건 덮어씀** |
| `parse/structured-assemble.ts:84–89` · `264–281` · `282–290` | 어셈블·`disposalOnly`·`bondResaleTerms` | `bondResaleTerms` spread가 **매도 신원 덮어씀**; disposalOnly는 신원 잔존 |
| `parse/structured-readers.ts:1878–1989` | `parseBondResaleTerms` | 재매각 조건의 `issueRound`(L1968 부근)·`bondName` 반환 |
| `parse/structured-readers.ts:2984–3003` | `treasuryBondDealDocumentKind` | 취득·매도 **서식 판정**은 funding에만 쓰이고 하위 신원 투영에는 미사용 |
| `parse/document-attribution.ts:54–81` · `742` · `964–989` · `1002` · `1037` | `DocumentAttribution`(`currentBusinessEvent` L62·`targetSecurity` L64·`applicability` L66·`isCurrentDebtOnly` L73)·`buildDocumentAttribution`·`buildCurrentScopeText/Html` | 문서 귀속 단일 권위 — **현재 사건·대상 증권은 있으나 「자기사채 취득·매도 사건 존재 여부」는 없음** |
| `parse/price-evidence.ts:73–74` | `collectPriceEvidence` | `eventId:"current-event"`·`securityId:"current-security"` **고정** |
| `parse/structured-decisions.ts:59–60` | `decisionContext` | 빈 값 → 고정 기본값 |
| `parse/structured-align.ts:306·446` · `parse/structured-fields/funding.ts:743` | `supportsIssuePrice/…CoverUnitPrice` 호출 | 고정 문자열 리터럴 전달 |
| `dart-client.ts:2938` · `2986–2989` | `applyStructuredPostGuards` | 비정규 `issueRound`만 제거(재검증 없음) |
| `dart-bot/service.ts:4932–4979` | 정정 승계(source acquisition/sale `??` 병합) | source의 `issueRound`·`bondName`이 null이면 기존값 유지 |
| `dart-bot/service.ts:6608–6685` | `restoreMissingDocumentFields`(object merge) | 재파싱이 null로 비운 하위 키를 **저장값으로 복원** |
| `dart-bot/extracted-field-policy.ts:93·185–186` | 정책 표 | `exactIssuanceName: parser-wins-if-truthy`, `treasuryBondAcquisition/Sale: composite(restore:"object")` |
| `dart-bot/extracted-integrity.ts:276–310` | `extracted-integrity` | `exactIssuanceName` 사후 정리(주식공시 사채명칭·다회차 불일치) |

### ② 현재 호출 관계 (확인)

```
buildStructuredContext(document)                    structured-context.ts
  ├ issueRound ← resolveIssueRound(제목>SEQ_NO>표지>역순>본문)  guards.ts:225
  │     └ issueRoundLabel: "317-1"→"317회" 접힘                guards.ts:195
  ├ detailedRoundKey ← 상세 후보 1개일 때만 보존               structured-context.ts:141
  ├ exactIssuanceName ← tableKind/본문명/제N회 사채 폴백        structured-context.ts:192
  └ attribution ← buildDocumentAttribution(documentText)      document-attribution.ts:742
runStructuredExtractors(state)                      structured-extractors.ts:76
  └ STRUCTURED_PIPELINE 순서: prices→purpose→candidates→numbers→correction→restrictions
       →method(issuanceResult)→treasury(readTreasuryBonds)→recipients→funding→conversion
assembleStructuredFields(state)                     structured-assemble.ts:51
  ├ issueRound/exactIssuanceName 조립                         :84–89
  ├ treasuryBondAcquisition/Sale 배치·덮어쓰기                  :264–290
alignStructuredFields({…decisions})                 structured-align.ts:78
  ├ alignProspectusBondTerms(coverBondMatch 덮어쓰기)          :400–405
  └ normalizeRoundConsistency(부모·TBA만 reconcile)            :35–76
applyStructuredPostGuards(structured, …)            dart-client.ts:2938
  └ 비정규 issueRound 제거                                     :2986
→ FetchedReportDocument.structured (공개 64키)
→ 저장 경로: service.ts applyStructuredFields/restoreMissingDocumentFields + store guards
```

### ③ 형제 구현체 (같은 신원·회차 정보를 만들거나 고치는 곳)

1. **하위 신원 초기화 2곳**: `treasury-bond.ts:109–111`(취득), `:374–376`(매도).
2. **게이트 닫힘 처리 2곳**: `:786–792`, `:793–800` — 둘 다 신원을 지우지 않음.
3. **사후 덮어쓰기 3곳**: `structured-assemble.ts:282–290`(bondResaleTerms → TBS), `structured-align.ts:400–405`(coverBond → 부모 회차·명칭), `structured-context.ts:192–199`(폴백 명칭 생성).
4. **회차 비교 3가지 기준**: `resolvedRoundDigits`(접힘·공개), `detailedRoundKey`(상세 보존), `bodyNameRoundDigits`(본문 후보 상세). `conversion.ts`의 행 매칭(L391 `lastConsistentBondRowTerms(scopeMainDoc, …, docRound, …)`)도 `resolvedRoundDigits`를 쓴다 → **상세 회차가 행 매칭에서도 접힘**.
5. **상속·복원 2곳**: `service.ts:4932–4979`(정정 승계), `service.ts:6618–6680`(object merge 복원) + `extracted-field-policy.ts:185–186`.
6. **고정 귀속 ID 4곳**: `price-evidence.ts:73–74`, `structured-align.ts:306·446`, `funding.ts:743`, `structured-decisions.ts:59–60`.

### ④ 후처리 우회 경로 (확인)

- `gatedAcquisition/gatedSale`의 `...spread`(:786–800) → 게이트 닫혀도 신원 잔존(EXT-16의 직접 원인).
- `structured-assemble.ts:282–290` `bondResaleTerms` spread → 매도 `issueRound`(11회 등)·`bondName` 덮어씀(EXT-12 관측 7문서).
- `structured-align.ts:400–405` `coverBondMatch` → `issueRound`·`exactIssuanceName` 무조건 덮어씀(정합성 reconcile은 `:35–76`에서 사후·부모만).
- `normalizeRoundConsistency`가 TBA만 reconcile하고 **TBS는 제외** → 매도 신원 불일치 잔존.
- `dart-client.ts:2986–2989`은 형식만 검사(`isCanonicalIssueRound`) — 근거·적용성 미검사.
- 저장 단계: `restoreMissingDocumentFields`(`service.ts:6618–6680`)가 파서가 null로 비운 하위 키를 기존 저장값으로 **복원** → v2.2.6 파서 교정만으로는 저장값이 안 바뀔 수 있음.
- 정정 승계(`service.ts:4932–4979`): source의 신원이 있으면 현재 값 위에 덮음 — 원발행 회차와 대상 채권 회차 구분 없음.
- `extracted-integrity.ts:276–310`: 사후에 `exactIssuanceName`을 null로 지우는 별도 규칙(사유는 다름, 중복 정리 지점).

### ⑤ 최소 충분 변경 후보 (설계 — 구현 아님)

**U-R1a — 사건 존재 판정 단일 결정(최우선)**
1. `document-attribution.ts`(또는 `structured-fields/treasury-bond.ts` 내부)에 **단일 판정 함수** `resolveTreasuryBondEvent(state)`를 둔다. 입력: `attribution`(`currentBusinessEvent`·`targetSecurity`·`applicability`), `acquisitionGateOpen`/`saleGateOpen`, `treasuryBondDealDocumentKind`, `disposalOnly` 신호. 출력(내부): `{ acquisition: DecisionStatus, sale: DecisionStatus }` — 사건 신호가 없으면 `not-applicable`(발행 공시 등), 신호는 있으나 대상 미확정이면 `undetermined`.
2. `readTreasuryBonds`의 초기화(:109–111, :374–376)에서 신원을 **넣지 않는다**. `gatedAcquisition`/`gatedSale`(:786–800)은 상태별 투영:
   - `resolved`(사건 존재): 사건 절이 가리키는 **대상 채권 신원**(회차·명칭)을 우선 사용. 사건 절에 대상 채권 회차·명칭이 없으면 부모 발행 신원을 그대로 쓰지 않고 **문서의 단일 사채 신원일 때만** `provenance:"document-bond"`로 투영(현행 정상 사건 문서 보존). 서로 다른 사채가 여럿이면 `undetermined` → null.
   - `not-applicable`·`absent`·`excluded`: `issueRound:null, bondName:null` 포함 **전 필드 null**(객체 형태·키는 유지 — P-7).
   - `conflict`·`undetermined`: null + 내부 trace.
3. 소비 통일: `structured-assemble.ts:282–290`의 `bondResaleTerms` spread는 **사건 상태가 resolved일 때만** 적용하고 신원은 사건 판정 결과를 보존(재매각 조건은 금액·매수자 등 조건 필드만 덮음). `structured-align.ts:400–405` `coverBondMatch`는 `SecurityIdentity` 결정을 거친다. `normalizeRoundConsistency`에 TBS를 포함하되 **판정이 resolved일 때만** reconcile.
4. 저장 우회 차단: `extracted-field-policy.ts`의 `treasuryBondAcquisition/Sale`에 `guardedChildren: ["issueRound","bondName"]`(현행 메커니즘) 또는 동등한 정책 표기 + `service.ts:4932–4979`에서 사건 부재 문서의 신원 승계 금지.

**U-R1b — 상세 회차 입증 기준 통일**
1. `structured-context.ts:174–184`의 비교 기준을 `resolvedRoundDigits`(접힘)에서 **정규화된 상세 토큰**으로 바꾼다: `currentDetail = detailedRoundKey ?? (resolvedRoundDigits에 '-' 있으면 정규화)`.
2. 판정표(제안): 본문 후보에 상세가 있고 현재 상세가 입증됨 → 상세 불일치면 배제; 현재 상세 미입증(상위만) → 상세 후보를 자동 채택하지 않음(P-2). 상세 후보가 둘 이상 다툼 → 첫 매치 채택 금지(경합 보존).
3. `conversion.ts:391` 행 매칭과 `guards.ts:195` 접힘은 **공개 `issueRound`만 접고** 내부 판정 함수에는 `detailedRoundKey`를 전달(EXT-20: 표시용 축약값의 업무 판정 역사용 금지).

**U-R1c — 정확 명칭/표시명 분리 (P-1 승인 후)**
- 내부 `SecurityIdentity { eventId, securityId, parentRound, detailedRoundKey, securityKind, exactName, displayName, role, evidenceIds }`.
- `exactIssuanceName` 공개값은 (P-1이 「정확명」이면) 정확 근거가 있을 때만 정확명(원문 속성 보존: `무기명식·무보증·전환사채` 등), 근거가 없으면 표시 폴백(`제N회 사채`)을 유지하되 내부 `nameProvenance:"display-fallback"`을 남긴다. **원문에 `무보증 전환사채`가 있는데 `제N회 사채`로 나오는 경로는 결함**(16A).

**U-R1d — 고정 귀속 ID 제거**
- `collectPriceEvidence`가 `eventId/securityId`를 **인자로** 받거나 호출자가 attribution에서 만든 실제 ID를 넘긴다. `decisionContext(issueRound, null)`(:101) → `decisionContext(eventId, securityId)`. 호출부 3곳(`structured-align.ts:306·446`, `funding.ts:743`) 정리. 공개 계약 변화 없음(내부 trace 값만).

### ⑥ 비변경 대상
- 공개 `issueRound` 표기 형식(`317회` 유지 — 상세를 `317-2회`로 바꾸지 않음, v2.2.1 J7 계약).
- `structured` 64키·타입·순서, `treasuryBondAcquisition/Sale` 키 집합(17/19).
- `attribution`의 Z90-2 `forbiddenSpans`·현재 구역 규칙(`document-attribution.ts`) 자체.
- 취득·매도 게이트 정규식(`bondAcquisitionSignal`·`saleGateOpen`)의 라벨 판정 — 사건 판정의 「신호」로 그대로 사용.
- 기존 31필드 기대값·시험 원본(§v8.16 §16-3: 기대값 수정은 별도 승인).

### ⑦ 소비처 영향 (공개 계약 불변 확인)
소비처(실측 grep): `dart-client.ts:2868–2915`(반환) → DB `dart_disclosures.extracted`(JSONB) → `service.ts:2040–2041`(`->'treasuryBondSale'->>'issueRound'`, `->'treasuryBondAcquisition'->>'issueRound'`), `routes/admin/reports.ts:465–480`(`exactIssuanceName`), `routes/admin/operations.ts:1560`, `dart-bot/disclosure-reparse.ts:190–224`(보강 필요 판정 `!meaningful(acquisition.acquisitionAmount) || !meaningful(acquisition.bondName)`), `impact.ts:192–193`, `power-map-realized.ts`, `funding-definition.ts:51–52`, `extracted-integrity.ts:276–310`.
- 키·타입 불변. **값 변화**: 사건 없는 문서의 하위 신원이 null이 됨(29필드 회복 + 33문서 취득 신원 잔존 제거). `disclosure-reparse.ts:218–224`는 `bondName` null을 **“보강 필요”로 재분류**하므로 재처리·백필 일괄 실행 시 작업량 신호가 늘 수 있음 → 재처리 금지 범위(이번 작업 0), 별도 승인.
- `changes` 없음: 신규 공개 필드 0.

### ⑧ 정상 대조군 (회귀 금지 기준)
| 대조군 | 기대 |
|---|---|
| `20201014000275` 상위 2필드(v225 정상 교정) | `issueRound=3회`, `exactIssuanceName=제3회 …` 유지(P-1에 따라 정확명) |
| 취득 사건 필드 보유 4문서(`20250908000204`·`20260916000455`·`20261102000322`·`20261106000275`) | 취득 신원·사건 필드 보존 |
| 매도 사건 필드 보유 11문서(코호트 33 기준) | 매도 신원 보존(사건 절 대상 채권이 다르면 그 신원) |
| RN01 상위 317·현재 317-1 | `제317-1회 …` 보존 |
| RN05 상위 317·316-1 | 기존 교정 유지(316-1 배제) |
| RN03R 순서 반전 | 입력 순서 무관 동일 결과 |
| 대조군 `20200924000435` | 취득·매도 신원 null(사건 없음) |
| EXT-02 정상 단일 사건·단일 증권 trace | 같은 값 `resolved` 유지 |

### ⑨ 기존 데이터 영향
- **v2.2.5로 저장된 값**(재파싱 시): 코호트 11문서 하위 29필드(취득 22·매도 7)가 null로 복귀 예상. 33문서 취득 신원(신원 외 필드 없는 29문서 등)의 오귀속 제거.
- 단, `restoreMissingDocumentFields` object merge와 `composite` 정책(:185–186)이 파서 null을 **저장값으로 되돌리므로**, 정책 `guardedChildren` 등록 없이는 **재파싱해도 저장값이 그대로** 남는다 → U-R1a 4번 항목과 한 묶음.
- `recipientTableRejected: preserve` 등 `preserve` 정책 필드는 재파싱으로 바뀌지 않는 기존 계약 — 변경하지 않음.
- 이번 작업에서는 DB 쓰기·재파싱·백필 0. 기존 데이터 교정은 별도 승인(금지 경계).

### ⑩ 잔여 정책/미결
- **P-1**(정확명 계약), **P-2**(상세 회차 입증 요건), **P-7**(비적용 문서 하위 객체 존재 형태).
- 사건은 있으나 대상 채권 회차·명칭이 원문에 없을 때 「문서 단일 사채 신원」 투영을 허용할지(제안: 허용, provenance 기록) — 업무 확인.
- 16B 전이 분류: 기존 null→신규 오귀속 15후보 / 기존 오귀속→다른 오귀속 14 구분은 **감사·시험 분류 체계** 문제(v2.2.6 코드는 결과만 교정; `FieldAuditVerdict` 타입은 감사 측 관리).

---

## 3. R2 — 대상자 동일 업무 사실·중복·정상 행·경합 보존
대상: `EXT-V225-11·11A·17·18·21`

### ① 실제 코드 위치

| 위치 | 함수/블록 | 현 동작(확인) |
|---|---|---|
| `parse/structured-readers.ts:904` | `extractTargetRecipients` | 대상자 표 추출 전체 |
| `…:1140–1157` | `recipients.push({… shares 선택 …})`·`subscribers` 이름 dedupe | 표마다 행 push(표 블록 중복 제거 없음), `subscribers`만 이름 중복 차단 |
| `…:1187–1203` | `recipientTableMismatch` | 금액 양수 행 ≥3이고 합계 `<총액×0.01` 또는 `>총액×3` → true |
| `…:1204–1207` | 거부 시 `recipients.length=0; subscribers.length=0` | **표 단위 전량 삭제** |
| `…:1335–1355` | 단가 되돌림(`issuePrice×전체주식수 > 총액×1.5`) | 발행가 칸 총액 오기 보정 |
| `…:1360–1367` | 파생 금액 상한(`amount > 총액×1.01` → null) | `derivedAmountIndexes` 행만 |
| `…:1368–1398` | `allocationCoversFunding` | 합계/단독 금액이 총액 1% 이내 |
| `…:1399–1403` | 단독 대상자 총액 부여 | 입증 시에만 |
| `parse/structured-fields/funding.ts:1087–1114` | `duplicatedRecipientTableBlock`·`independentRecipientSum` | 동일 표 블록 복제 시 대상자 합 보강 0(총액 계산 경로) |
| `…/funding.ts:1145–1157` | `recipientAllocationConflict` 설정 + **같은 삭제 규칙 재실행** | `amounts.length>=3`·`sum<총액×0.01 \|\| sum>총액×3` → `recipientDetails.length=0; subscribers.length=0` |
| `…/funding.ts:1206` | return의 `recipientAllocationConflict` | **소비처 0**(grep 3곳 모두 funding 내부) |
| `…/recipients.ts:45–56` | 주주우선공모·일반공모·소액공모 비움 | `recipientTableRejected=true` |
| `parse/structured-assemble.ts:305–308` | `subscribers`·`recipientDetails`·`recipientTableRejected` 조립 | 그대로 반영 |
| `dart-bot/extracted-store-guards.ts:51–90` | `sanitizeRecipients` | **세 번째 삭제 규칙**: 라벨 행 제거 후, `length>=2`·전 행 금액 양수·합계 `<1%` 또는 `>3배` → 전량 삭제 + `recipientTableRejected=true`; 라벨 제거로 0행이면 역시 비움 |
| `dart-bot/extracted-field-policy.ts:168·206·157` | `recipientDetails: composite`, `recipientTableRejected: preserve`, `subscribers: only-if-empty-array` | 저장 병합·복원 정책 |

### ② 현재 호출 관계
```
readIssuancePrices→readFundsPurpose→readFundingCandidates→readIssuanceNumbers→readCorrection→readConversionRestrictions→readIssuanceResult→readTreasuryBonds
→ readRecipients (recipients.ts:16)  ── extractTargetRecipients(currentMainDoc, funding, issuePrice, {prospectus})   [삭제 규칙 ①]
→ resolveFundingAmounts (funding.ts) ── 합계 검증·삭제 규칙 ② + duplicatedRecipientTableBlock(총액 보강 차단)
→ assembleStructuredFields (structured-assemble.ts:305–308)
→ alignStructuredFields (대상자 단계 없음)
→ applyStructuredPostGuards (대상자 단계 없음)
→ 저장: applyExtractedStoreGuards → sanitizeRecipients [삭제 규칙 ③] → normalizeDilution …
```
경합 변수 `recipientAllocationConflict`는 funding 반환에만 있고 assemble·align·API·저장 어디에도 닿지 않는다(EXT-18 확인).

### ③ 형제 구현체
1. `structured-readers.ts:1187–1206` — 조건: 유효 금액 행 ≥3, 1%·3배, 전량 삭제.
2. `structured-fields/funding.ts:1145–1156` — 같은 조건을 확정 조달금액 기준으로 **한 번 더** 실행(상류가 이미 비웠으면 `amounts.length`=0이라 이중 실행은 드러나지 않음; 상류가 다른 금액 기준으로 통과시킨 경우만 발동).
3. `extracted-store-guards.ts:63–76` — 조건: 행 ≥2·**전 행 금액 양수**, 1%·3배, 전량 삭제 + `recipientTableRejected=true`.
4. `structured-fields/recipients.ts:49–56` — 공모 유형 전량 삭제(별개 사유: 대상자 개념 부재 — 유지).
5. `funding.ts:1087–1114` — 같은 현상(복제표)에 대한 **총액 보강 차단** 규칙(삭제는 아님) — 복제 판정 기준이 삭제 규칙과 별개.

### ④ 후처리 우회 경로
- 저장 게이트 ③은 파서 ①·②와 **다른 모집단 조건**(행 수 ≥2, 전 행 금액 필요)으로 같은 삭제를 반복 → 파서만 고치면 저장 단계가 다시 삭제(EXT-17).
- `recipientTableRejected: preserve` → 한 번 true가 되면 재파싱에서 파서가 false를 내도 저장값이 유지(진짜 거부 해제 불가).
- `recipientDetails: composite`(“기존 행에 대표자·최대주주·관계만 보강”)·`subscribers: only-if-empty-array` → 재파싱이 빈 배열을 내면 기존 저장 행이 남을 수 있음(파서 결과와 저장값 괴리).
- 복제표 판정(`duplicatedRecipientTableBlock`)은 공백 제거 후 표 HTML 문자열 동일성만 본다 → 같은 표가 미세한 공백·각주 차이로 다르게 실리면 다른 표로 취급(과거 데이터 관찰 규칙과 공유).

### ⑤ 최소 충분 변경 후보 (설계)

**U-R2a — 대상자 배정 판정 단일화**
1. 새 내부 판정기(예: `parse/target-allocation.ts` 또는 `structured-decisions.ts` 확장) `resolveTargetAllocation(state): RecipientAllocationDecision`을 만들어 ①·②·③ 세 곳이 **같은 판정 결과**를 소비한다.
   - 입력: 원문 행 후보(행별 `{ name, rawAmount, rawShares, tableId, rowIndex, explicitAmount:boolean, headerLabel:boolean, sourceSpan }`), `funding`, `issuePrice`.
   - 출력(내부): `{ status: "resolved"|"absent"|"not-applicable"|"excluded"|"undetermined"|"conflict", recipients[], subscribers[], rejected:boolean, rowDecisions[], conflictKind?: "aggregate-sum"|"duplicate-table"|"amount-mismatch", evidenceIds[] }`.
2. **동일 사실 복제표 정규화**: 같은 업무 사실을 담은 표 블록(정규화 서명: 행 수·각 행의 (이름, 주식수, 금액) 튜플 + 머리글)이 N회 반복되면 **1회로 축소**(`sourceOccurrences:N` 기록, `evidenceIds`로 위치 보존). 복제 횟수가 업무 사실을 바꾸지 않는다. 같은 이름·같은 금액이라도 서명이 다른 별도 배정(다른 행 구성·다른 금액 분할)은 보존.
3. **표 단위 전량 삭제 폐지 → 행별 판정 + 경합 보존**: 합계·단일 금액 경합은 표 전체를 비우지 않는다.
   - 행별 근거 판정: 원문 명시 금액/주식수는 보존(현행 1.01 파생 상한·명시 보존 유지). 오염 의심 행(라벨 행·헤더·다른 역할 표 유입)은 **그 행만** 제외(`rowDecisions[i]`).
   - 집계 경합(합계 <1% 또는 >3배, 또는 명시 총액과 양립 불가)이면 정상으로 입증된 행은 유지하고 상태를 `conflict`로 남긴다. **빈 배열로 은폐하지 않는다.**
   - `subscribers`는 유지된 행의 이름으로 재구성(행별 판정과 같은 결과).
4. **단일 소유**: `funding.ts:1145–1157`의 삭제 블록 제거(같은 판정기 소비로 대체; `recipientAllocationConflict`는 판정기 결과로 대체). `extracted-store-guards.ts:63–76`의 비율 삭제 제거 — 라벨 행 제거만 남기고 배정 판정은 파서 판정 결과(파서가 이미 판정)를 신뢰. 삭제가 아니라 **판정기 호출**로 통일.
5. **경합 전달(P-3 승인 후)**: 공개 계약 불변을 위해 새 필드를 만들지 않고 기존 경로로 보존한다 — 제안: `structured.invariants`에 `{ code:"recipient_allocation_conflict", message, hold:false }` 레코드(기존 `absorbInvariantViolations` → `gateIssues` 경로로 소비됨: `extracted-store-guards.ts:193–220`). 대안은 내부 전용 + `gateIssues` 직행. `recipientTableRejected`의 기존 의미(표 자체가 대상자 표가 아님)는 바꾸지 않는다.
6. **문서 전체 일관성 분리(EXT-21)**: 행 명시값(예 990억) 보존과 상위 수량·대상자 수량·총액 경합 검사는 별개 판정으로 둔다(`rowDecisions` vs `documentConsistency` — 불일치는 `invariants` 정보 레코드).

### ⑥ 비변경 대상
- `recipientDetails[]` 항목 키·타입(선택 `shares`·`fundLabel`), `subscribers: string[]`, `recipientTableRejected: boolean` 계약.
- 라벨·머리글 판별 정규식(`isRecipientRoleLabel`·`isRecipientHeaderLabel`, `structured-readers.ts:887–902`)과 이름 정제 규칙.
- 공모 유형 비움 규칙(`recipients.ts:49–56`).
- 명시 금액 보존 원칙(v2.2.4 R02)과 `allocationCoversFunding`(전체 배정 입증 시에만 단독 대상자 총액 부여).
- 임계 수치 자체(1%·3배·1.01 — P-4 승인 전 변경 금지).
- 기존 v223 기대값(V223-46·47·#114·#115) — 별도 승인.

### ⑦ 소비처 영향 (공개 계약 불변 확인)
`structured-assemble.ts:305–308` → 공개 `structured` → DB `extracted` → `extracted-store-guards.ts`(저장), `routes/admin/shared.ts:1173–1186`(수동 보정), `extracted-integrity.ts`, `disclosure-reparse.ts:198`, `power-map-edges.ts:40–42`, `funding-definition.ts`.
- 키·타입 불변. 값 변화: (a) 동일 표 복제 시 행 중복 소멸(1벌), (b) 경합 시 정상 행 유지·빈 배열 감소, (c) 경합 `invariants` 레코드 추가(P-3 승인 시).
- `routes/admin/shared.ts:1173–1186`은 `recipientDetails`를 `key==="recipientDetails"` 직접 대입 — 타입 변화 없음.
- `gateIssues` 소비(텔레그램 경고·화면 배지)는 `hold:false`면 차단 없이 표시만.

### ⑧ 정상 대조군
| 대조군 | 기대 |
|---|---|
| A1-dup1(복제 1회) | 행 1, 합=총액 유지 |
| B3-normal2-only(정상 2) | 2행·subscribers 2·rejected=false |
| B4-normal2+label-contam | 정상 2 보존 |
| C1/C2 동일 투자자·동일/다른 금액 별도 배정 | 2행 보존(중복 제거 금지) |
| B2-normal2+contam-low | 3행 보존(현행) — 경합 판정은 P-3/P-4에 따름 |
| `allocationCoversFunding` 단독 대상자 입증 | 총액 부여 유지(v2.2.4 계약) |
| `V225-R05_POS` 등 1.01·1.5 경계 | 06A 경계 프로브 10건 결과 유지 |

### ⑨ 기존 데이터 영향
- v225 기준 M7 기준선(복제 2회 → 행 2·합 8B)·복제 3회(행 3·12B)가 v2.2.6에서는 1행·4B로 정규화 → reparse 시 저장 배열 모양이 달라짐(재처리 별도 승인).
- v225에서 전량 삭제된 케이스(복제 4회·정상2+오염1)는 정상 행이 복원될 수 있음.
- `recipientTableRejected: preserve`·`subscribers: only-if-empty-array` 정책 때문에 재파싱 병합 시 기존 저장값과의 충돌 가능 — 저장 정책 변경은 승인 범위 밖, 검토 항목으로 남김.
- DB 쓰기 0.

### ⑩ 잔여 정책/미결
- **P-3** 경합 공개 경로, **P-4** 임계 수치 근거.
- “동일 배정 사실”의 판정 서명 정의(행 튜플 기반 제안) — 업무 확인.
- 오염 행 분류 기준: 금액만 보고 오염이라 단정하지 않는다(EXT-21) — 행별 근거 규칙의 세부 기준은 P-3/P-4와 함께.
- `subscribers`의 이름 중복 병합(현행) 유지 여부.

---

## 4. R3 — 적격 근거·확정 상태 강제·가격 역할·하류 부활 방지
대상: `EXT-V225-03·04·05·14·19`

### ① 실제 코드 위치

| 위치 | 함수/블록 | 현 동작(확인) |
|---|---|---|
| `parse/structured-decisions.ts:58–62` | `decisionContext` | 기본값 `current-event`/`current-security`(L59–60) |
| `…:64–97` | `makeDecision` | `resolved && value===null`만 `undetermined` 강등(L72–84); 그 외 **traces 적격성 미검증**(L85 필터)·스코프 미검사; `evidenceIds`는 matched eligible이 없으면 전체 trace ID(L86) |
| `…:99–119` | `decisionTrace` | 적격성 기본 `eligible` — 호출자가 미표기 시 적격화 |
| `…:121–130` | `resolvedValue`·`mayRefineDecision` | **소비처 0** |
| `parse/structured-fields/conversion.ts:101` | `decisionCtx = decisionContext(issueRound, null)` | securityId null → 고정 |
| `…:323–330` | `conversionPriceDecision = makeDecision(...)` | 8개 호출 중 1 |
| `…:396` | `rowPriceConsistent` | 확정 전환가와 행 가격 비교 |
| `…:420–446` | `conversionSharesDecision` | `resolved` 호출(L435)은 trace 없는 폴백(L418 `return primaryConvertibleShares`) 가능 |
| `…:422·425·428·440·443·445` | 나머지 makeDecision 호출 | 줄 합계 8개 전부 `conversion.ts` |
| `parse/structured-fields/funding.ts:1202–1205` | `fundingDecision` | **plain `{status, reason}`** — `FieldDecision` 아님, evidenceIds/traces 없음 |
| `parse/price-evidence.ts:35–80` | `collectPriceEvidence` | `eventId/securityId` 고정(L73–74), `eligibility`는 통화 절 기준만(L77) |
| `…:91–117` | `supportsIssuePrice` | 적격 존재 + `undetermined` 배제 + 값 일치(L104–110); **40자 텍스트 폴백(L113)** |
| `…:125–148` | `supportsCoverUnitPrice` | issue-price·conversion-price 허용, 80자 폴백(L146) |
| `parse/structured-align.ts:170–171` | `blocksRefinement` | conflict·undetermined·excluded 차단 |
| `…:179·213·259·317·480` | 각 정렬 함수의 차단 위치 | `realignFundsWithFunding`·`alignSharesWithCorrectionTable`·`alignSwappedPriceAndShares`·`alignFundingWithFundsItems`·`alignProspectusBondTerms` |
| `…:384–486` | `alignProspectusBondTerms` | `coverBondMatch`(:400–405)·표지 단가 블록(:442–474, :475–486)이 **`blocksRefinement`(:480)보다 먼저** 실행 |
| `…:279–308` | `alignIssuePriceWithFunding` | 소비 결정 인자 없음; `supportsIssuePrice(...) \|\| supportedByConversionTerms`(:306) |
| `parse/structured-assemble.ts:142–149·154–160·543–547` | fundingAmount·newShares·conversionPrice | 결정을 우선 소비하되 폴백 경로 존재 |
| `dart-client.ts:1867–1882` | `alignStructuredFields({…decisions})` | 3결정 전달 |
| `dart-client.ts:2938–3090` | `applyStructuredPostGuards`(합병비율 적용) | `conversionBasis`(termsUndetermined·conflict)만 검사 — `conversionPriceDecision.status` 미소비 |
| `parse/structured-fields/conversion.ts:333–352` | `conversionUndeterminedConflict` | 평문 가격 후보 상충만 계산(결정 상태가 아닌 평문 재계산) |

### ② 현재 호출 관계
```
funding.ts resolveFundingAmounts  ── fundingDecision(plain) ─┐
conversion.ts readConversionTerms ── conversionPriceDecision ─┤
   (8 makeDecision 호출)            conversionSharesDecision ─┤
                                                              ▼
assembleStructuredFields ── fundingAmount/newShares/conversionPrice (결정 우선 소비)
        │
        ▼
dart-client.extractStructuredFields ── decisions{conversionPrice, conversionShares, funding}
        │
        ▼
alignStructuredFields ── blocksRefinement를 각 정렬 함수에서 확인(5곳)
        │
        ▼
applyStructuredPostGuards ── 합병보정(conversionBasis만), 불변식(invariants)
```
`makeDecision` 호출자는 `conversion.ts` 8곳뿐(EXT-14 확인). `fundingDecision`은 공통 함수를 쓰지 않는다(EXT-19).

### ③ 형제 구현체
1. `makeDecision`(FieldDecision) vs `fundingDecision`(평문) — 같은 「확정 상태」인데 계약·근거 구조가 다름.
2. `resolvedValue`/`mayRefineDecision`은 정의만 있고 미사용 — 하류는 `status === "resolved"`를 직접 비교.
3. `blocksRefinement`는 `structured-align.ts` 안에만 존재 — `structured-assemble.ts`(L145·157·545)는 같은 상태를 **다른 조건문으로 재구현**.
4. `decisionTrace`의 기본 `eligibility: "eligible"` — 적격성 미표기 trace가 적격으로 승격.
5. `conversionPrice`·`conversionShares`·`funding` 외 다른 확정값(예: `issueRound`·`exactIssuanceName`·`issuePrice`)은 `FieldDecision` 자체가 없음(R1과 공통 원인 — §5 의존).

### ④ 후처리 우회 경로 (확인)
- `alignProspectusBondTerms`: `coverBondMatch`(:400–405)와 표지 단가 블록(:442–486)이 `blocksRefinement(:480)` **앞**에서 값을 덮어씀 → `conflict` 판정이 있어도 표지로 `issuePrice`·`conversionPrice=null`·`newShares`를 재설정할 수 있음.
- `applyStructuredPostGuards` 합병보정: `conversionBasis`(미확정 문구·평문 경합)만 보고 `conversionPriceDecision.status`(예: conflict/undetermined)를 보지 않음 → 미확정 판정 값을 `priceAfter`로 사후 확정 승격 가능.
- `structured-align.ts`의 `alignIssuePriceWithFunding`은 `decisions`를 받지 않음 — `structured.conversionPrice`가 null이면 `supportedByConversionTerms=false`라 안전하지만, 계약으로 명시되지 않음(암묵 의존).
- `extracted-field-policy.ts`: `conversionPrice` 등 결정에 따른 null은 `restoreMissingDocumentFields`(scalar 복원, guarded 아님)로 **저장값이 되살아날 수 있음**. `guarded` 표시 필드는 `extracted-field-policy.ts`에서 소수(`conversionPrice`는 guarded 아님 — 확인 필요 항목으로 표기).
- `dart-client.ts:2986` 등 사후 정리는 결정을 소비하지 않음.

### ⑤ 최소 충분 변경 후보 (설계)

**U-R3a — 확정 적합성 강제(공통 검증 계층)**
1. `makeDecision`(또는 그 내부의 `verifyResolvedEligibility`)에 최소 불변 검증을 넣는다:
   - `status === "resolved"`이면 다음을 모두 만족해야 한다: (a) `value !== null`, (b) `traces`에 `eligibility === "eligible"` 이고 `trace.value === value` 이고 `trace.eventId === ctx.eventId` 이고 `trace.securityId === ctx.securityId` 인 trace가 ≥1개.
   - 불충족 시 강등 매핑(제안): 적격 trace 없음 & 제외 trace만 있으면 → `excluded`(reason `no-eligible-evidence:excluded-only`), 같은 스코프 적격 후보가 다른 값뿐이거나 복수 값 경합이면 → `conflict`(P-5 규칙 전까지 일괄 conflict), 그 외 → `undetermined`(reason `no-eligible-evidence`). `evidenceIds`는 matched eligible이 있을 때만 그 ID, 없으면 빈 배열(기존 `전체 traces` 낙하 제거).
   - **P8 보존**: 적격 5,000 + 미확정 5,000 → matched eligible 존재 → `resolved` 유지. **P7**·**P1**·**P10** 동작 유지. `P2·P3·P4·P5·P6` 비확정화.
2. `decisionTrace`의 `eligibility` **기본값을 `undetermined`**로 바꾸거나 호출자 전수에 명시(현재 모든 호출자가 `eligibility`를 넘기는지 확인 필요 — 미표기 호출은 적격으로 자동 승격 금지).
3. `fundingDecision`을 `makeDecision`으로 생성되는 `FieldDecision<number>`로 통일(내부 전용): `status`는 현재 식(`resolvedFundingAmount !== null ? "resolved" : bondDealKind ? "not-applicable" : bondCandidateExcluded ? "excluded" : bondCandidateConflict ? "conflict" : "absent"`) 유지, `value=resolvedFundingAmount`, `traces`는 정정/후보 근거(`correctionFundingTrace.evidenceIds` 등)에서 구성, `ctx`는 실제 event/security ID(U-R1d). `structured-assemble.ts:144–149`·`structured-align.ts:179·317`의 상태 비교를 `blocksRefinement(decision)`·`resolvedValue(decision)`로 통일.
4. **blocksRefinement 단일화**: `structured-decisions.ts`로 옮기고 `structured-align.ts`·`structured-assemble.ts`가 같은 함수를 쓴다. `alignProspectusBondTerms`는 **함수 첫머리에서** `blocksRefinement(decisions?.conversionPrice/conversionShares)`를 확인한 뒤 coverBond·표지 단가 블록 실행.
5. **합병보정 가드**: `applyStructuredPostGuards`에 `conversionPriceDecision`·`conversionSharesDecision` 상태를 넘겨 `conflict/undetermined/excluded`면 사후 확정 금지(`upstreamUndetermined`에 포함). `conversionUndeterminedConflict` 평문 전용 계산(:333–352)은 유지하되 결정 상태로 대체 가능.
6. **저장 복원 가드**: `extracted-field-policy.ts`에서 결정 기반으로 null이 된 필드가 `restoreMissingDocumentFields`로 되살아나지 않도록 정책 표기 검토(`guarded` 여부는 별도 승인 대상 — 현행 정책 변경은 범위 밖으로 표기).
7. `conversionSharesDecision` `resolved` 호출(:435)의 **trace 없는 폴백**(`primaryConvertibleShares`→`convertibleSharesFallback`)은 (1)에 따라 `undetermined`로 강등된다. 회귀 방지를 위해 폴백 값의 출처(같은 사건·같은 증권·산술 정합)를 `decisionTrace`로 남길 수 있을 때만 적격으로 등록(예: `primarySharesConsistent`일 때 이미 `convertible-shares` trace push :409). 그 외 폴백은 정책 확인 대상(P-2/P-5와 연계).

**U-R3b — 가격 역할·텍스트 폴백 계약**
1. `collectPriceEvidence`의 `eventId/securityId`를 attribution 기반 실제 ID로 교체(U-R1d) — `sameScope` 필터가 의미를 가진다.
2. `supportsIssuePrice`(40자)·`supportsCoverUnitPrice`(80자)의 경계 거리·라벨 어휘를 U-R4a 개념 레지스트리에 등록(동작 동일). 라벨 어휘·정규식은 현행 유지(P-6).
3. `alignIssuePriceWithFunding`에 `decisions`를 명시 전달해 `conversionPrice`가 `conflict/undetermined`이면 `supportedByConversionTerms`를 쓰지 않도록 계약화(현재는 null 간접 의존).
4. 표지 단가 블록(:442–486)은 `blocksRefinement` 통과 후, 그리고 `supportsCoverUnitPrice` 근거(convertion-price 허용 포함)로만 단가 채택 — 현행 로직 유지·가드 위치만 이동.

### ⑥ 비변경 대상
- `DecisionStatus` 6값·`FieldDecision`/`DecisionTrace` 필드 이름, `makeDecision` 시그니처.
- 결정 값은 공개 `structured`에 노출하지 않는다(내부 전용 — 기존 계약).
- `conversionPrice`·`conversionShares`·`funding`의 추출 우선순위(ACODE·정정·표·평문)와 40/80자 정규식 본문.
- `v2.2.5` 강화 시험 38건 기대·기존 원본.

### ⑦ 소비처 영향 (공개 계약 불변 확인)
공개 계약 불변: `structured.conversionPrice/newShares/fundingAmount/issuePrice/currency/exchangeRate/foreignAmount` 값 의미만 정확성 교정. 내부 결정은 `dart-client.ts:1879–1881`에서만 align에 전달되며 export되지 않음(공개 dist 75 export에 `makeDecision` 없음 — 파서 계약 §3.3 실측).
- 값 변화: P2–P6형 입력에서 `resolved`가 보이던 값이 null로 내려감(정상 교정). `EXT-14` 시험·`V225-AC03/AC08` 등은 이미 null 기대와 정합.
- `structured-assemble.ts:543–547`는 `priceDecision`가 항상 존재(resolved 아니면 null) → 폴백 미실행 유지.

### ⑧ 정상 대조군
| 대조군 | 기대 |
|---|---|
| P1 resolved 5,000 + 적격 5,000 | resolved·5000·evidenceIds 1 |
| P7 resolved + null | undetermined(`resolved-without-value`) |
| P8 적격 5,000 + 미확정 5,000 | resolved·5000 (과도 차단 금지) |
| P10 conflict + 5,000 값 전달 | conflict·null |
| AC01·AC02·AC04(현재 표·평문 근거) | 기존 값 보존 |
| #70 K4 표 경계(issue null·shares 2,000,000) | 보존 |
| 정상 파생값(EXT-ADV-18)·정정 후 가액 | 보존 |

### ⑨ 기존 데이터 영향
- 내부 결정만 바뀌고 공개 필드는 그대로 — 다만 위 P2–P6형 필드가 저장된 문서에서 재파싱 시 null로 바뀔 수 있음. `restoreMissingDocumentFields` scalar 복원 정책(:6618–6640)과의 상호작용 검토 필요.
- DB 쓰기·재처리 0.

### ⑩ 잔여 정책/미결
- **P-5** 경합(P6) 해소 규칙, **P-6** 폴백 거리 계약.
- 강등 상태 매핑(`excluded` vs `undetermined` vs `conflict`)의 확정 — 독립 계약 문언은 「resolved 금지」까지이며 어느 비확정 상태인지의 선택은 P-5와 함께.
- `conversionSharesDecision` 폴백 trace 없는 resolved의 대체 경로(회귀 범위) — P-2.
- `guarded` 정책 변경 여부(저장 복원 가드) — 별도 승인.

---

## 5. R4 — 임계값·검증 구조의 계약화
대상: `EXT-V225-01·06·06A·08A·09A·10·EXT-CI-001·EXT-AUDIT-004`

### ① 실제 코드 위치 — 임계 28사이트(증거 `03-thresholds-and-ext11-15.md` §2.1 표 재사용, 실측)

| 개념 ID(제안) | 파일:줄 | 비교식 | 업무 의미 | 도입 | 경계 |
|---|---|---|---|---|---|
| `REL_TOL` (가격×수량=금액 상대오차 1%) | `structured-align.ts:267·563`, `structured-assemble.ts:119·126·191`, `conversion.ts:200·308·363·475·493·544`, `structured-readers.ts:2032`, `funds.ts:502·530·539·648·656` | `<= 0.01` 등 | 가격·수량·조달금액 산술 정합 | 기준선~v2.2.1 | `<=` 포함 |
| `RECIPIENT_SUM_BOUNDS` (1%·3배) | `structured-readers.ts:1200`, `structured-fields/funding.ts:1152`, (`extracted-store-guards.ts:67` 제3 사본) | `sum < 총액×0.01 \|\| sum > 총액×3` | 대상자 표 합계 대조 | 기준선 | 경계 정확히 1%·3배 통과 |
| `DERIVED_AMOUNT_CAP` (1.01) | `structured-readers.ts:1360` | `amount > 총액×1.01` → null | 파생 대상자 금액 상한 | v2.2.5 | 1.01 정확 포함(보존) |
| `STATED_TOTAL_PREF` (1.5) | `structured-fields/funding.ts:322`, `structured-readers.ts:1335` | `derived <= 명시총액×1.5` 미채택 / `> 총액×1.5` 단가 되돌림 | 명시 총액 우선·발행가 총액 오기 보정 | v2.2.5 / 기준선 | 정확히 1.5배 미채택 |
| `IMPLIED_SHARES_FLOOR` (0.01) | `structured-fields/conversion.ts:550` | `implied >= shares×0.01` | 재계산 주식수 하한 | v2.2.5 | 1% 포함 |
| `PRICE_AMOUNT_TOL` | `structured-readers.ts:1346` (`Math.max(1, derived*0.01)`), `funding.ts:867`, `funding.ts:1119`, `structured-readers.ts:1368` | 1% 허용 오차 | 명시 금액 덮어쓰기 금지·환산·정정 보강·전체 배정 | 기준선~v2.2.4 | `<=` 포함 |
| `FUNDS_TOTAL_TOL` | `funds.ts:971` (`item.amount >= funding×0.01`) | 1% 하한 | 자금사용 항목 하한 | 기준선 | `>=` 포함 |
| 인접(참고) | `conversion.ts:530`(0.5), `:534`(0.02), `structured-align.ts:184·202·410`(0.02) | 상대오차 2%·0.5배 | 질문 범위 밖 — 별도 표기 |

- 시험·CI 위치: `.github/workflows/ci.yml:92`(golden)·`:110`(test-gate), `artifacts/api-server/package.json:13`(`test`=`test/*.test.mjs`), `artifacts/api-server/scripts/test-gate.mjs:35–37`(gate-files.txt 읽기)·`:69–102`(파일별 실행)·`:101–107`(실패 시 exit 1), `tests/gate-files.txt` 176줄(D-03 0건), `test/d03-v221/222/223-*.test.ts`(41+37+37=115), `tests/v225-enhanced-eval/*`(38케이스)·`tests/v225-mutation/*`(19)·`selftest-evaluator.mjs`(10).
- 증거: 06A 경계 프로브 10건(1.4999/1.5000/1.5001·1.009999/1.01/1.010001·1%/3배 경계), 08A 불일치 5중대+2경미, 09A 19/19·요약 누락 2필드, 평가기 메타 10/10·`observe()` `?? null` 소실, EXT-V225-01 태그(IMPLEMENTATION_OBSERVED 4·POLICY_PENDING 2·INDEPENDENT_RECONCILIATION 32·PRECOMMITTED 0).

### ② 현재 호출 관계
- 임계는 8개 파일에 **리터럴로 분산**되어 있고 공통 상수·근거 주석이 없다.
- CI 경로: `pnpm typecheck` → `pnpm build` → `pnpm --filter @workspace/api-server run test:golden` → `test-gate.mjs`(176파일). `.ts` 3파일(제품115)은 `package.json test` 글롭(`*.test.mjs`)·gate-files·CI 어디에도 없어 미실행(EXT-V225-10·EXT-CI-001 확인).
- 강화 시험(38)·변이(19)·평가기 자체시험(10)은 격리 `tests/`에서만 수동 실행. `run-v225.mjs:30–51` `observe()`가 `?? null` 투영, `:108` `gateExitCode`, `:124` `process.exit(noGate ? 0 : gateExitCode)`.

### ③ 형제 구현체
- `RECIPIENT_SUM_BOUNDS` **3중**: `structured-readers.ts:1200`·`funding.ts:1152`·`extracted-store-guards.ts:67`(저장 게이트, 조건 상이) — R2 ③과 동일 원인.
- `REL_TOL` 1% 패턴이 16개 사이트에 복제(개념은 같은데 근거·경계 주석은 제각각).
- `STATED_TOTAL_PREF` 1.5가 funding(명시 총액 채택)과 readers(발행가 오기 보정) 두 곳에서 다른 목적으로 쓰임.
- 시험 관측기 이중 구조: 기존 `run-v225.mjs observe()`(요약 15키·`?? null`) vs T3 `snapshotPublicFields`(누락/null 보존, RC1-A) — 03 문서 참조.

### ④ 후처리 우회 경로
- `--no-gate`는 항상 exit 0(`run-v225.mjs:124`) → 실행 성공과 정확성 PASS 미분리(EXT-AUDIT-004).
- `observe()` `?? null`·`Array.isArray ? : []` → missing/null/빈 배열 소실(가짜 dist 실측: fake-missing과 fake-null 38케이스 관측 바이트 동일, 빈 structured가 null 기대 8건 PASS).
- 변이 요약 `summarize()`가 `recipientDetails[].shares`·`foreignAmount` 등 누락(09A), 자동 검출 게이트는 복합 boolean 하나.
- `test-gate.mjs`는 목록 파일을 그대로 신뢰 — 필수 시험 파일 누락·기준선 개수·ID 집합 검증 없음. DATABASE_URL 없으면 exit 1(로컬 기본 실행 경로 없음).
- POLICY_PENDING 성격의 기대가 게이트와 분리되지 않음 → CI 등록 시 무력화/오차단 위험(v8.16 §4.1).

### ⑤ 최소 충분 변경 후보 (설계)

**U-R4a — 임계 개념 레지스트리(동작 불변, 코드 주석·명명 수준)**
- `parse/threshold-contracts.ts`(내부 전용, 공개 export 아님): 개념 ID → `{ value, comparison, purpose, approvalStatus: "APPROVED"|"POLICY_PENDING", sites: ["file:line"], boundaryInclusive: boolean }`.
- 28사이트의 리터럴을 이 표의 명명 상수 참조로 치환(값 변경 0 — 경계 프로브 10건으로 동작 동일 검증). `approvalStatus`가 `POLICY_PENDING`인 수치는 **최종 진위 판정자 사용 금지** 플래그를 판정기 로그·진단에 남기되, 판정 결과 자체는 P-4 승인 전까지 바꾸지 않는다(승인 시 전환).
- 임계별 업무 목적 분류표(1%라도 개념 분리)는 레지스트리 `purpose`로 고정.

**U-R4b — 시험 검증 구조**
1. **T3 B+ 부록**: 236 R2는 수정하지 않고 `EXT-AUDIT-004` 부록(`ReviewGateSummary`·`executionGate` 0..3/`accuracyVerdict` PASS|BLOCK|INCOMPLETE·HELD·필수 그룹·`--no-gate`)을 별도 문서로 추가 — 03 문서 §4에 초안.
2. **기존 v225 평가·변이 체계 보완 설계**(시험 수정은 별도 승인; 초안):
   - 관측 경계: `observe()`에 `Object.hasOwn` 기반 `fieldPresent`/`actualKind`(RC1-A `inspectField` 계열로 대체).
   - `summarize()`에 `recipientDetails[].shares`·`foreignAmount`·`recipientTableRejected`·`subscribers` 포함.
   - 변이: 목표/부가 단언 분리·`isTargetAssertion` 기록·기준선 PASS→변이 FAIL만 검출.
   - 평가기 자체시험: 236 §3.7 (a)~(j) 10케이스 이상 + 종료 코드 전달.
   - 기대 유형 태그: 38건 중 IMPLEMENTATION_OBSERVED 4·POLICY_PENDING 2는 채점 제외/별도 표시.
3. **EXT-CI-001 등록 설계(CI 실제 변경 없음)**:
   - (1단계) 기대 확정 완료된 구조 회귀 시험만 명시 등록. 등록 목록에 **파일·시험 ID 기준선**(예: 파일별 시험 수·ID 집합)을 함께 두고 `test-gate.mjs`가 실행 전 누락·개수 불일치를 실패로 처리.
   - (2단계) POLICY_PENDING 기대는 게이트 밖 별도 잡(정보성)으로 표시 — CI 차단과 분리.
   - (3단계) 기존 회귀시험 삭제·미등록 방지(목록 diff 검사).
   - DATABASE_URL 의존 없는 순수 파서 시험(제품115·38·변이)은 별도 노드 잡으로 분리 가능.
   - **현재 CI 변경 0** — 위는 설계이며 별도 승인 대상.

### ⑥ 비변경 대상
- 28개 임계 수치·비교식(경계 포함 규칙 포함) — 승인 전.
- 기존 시험 원본·기대값(§16-3).
- 236 R2 본문(부록으로만).
- CI 파일·`gate-files.txt`·`package.json` 스크립트(이번 작업 0).

### ⑦ 소비처 영향 (공개 계약 불변)
- U-R4a는 공개 산출물 불변(값 동일·상수 명명만). U-R4b는 시험·문서 계층 — 제품 무변경.
- 개발/CI 흐름: CI 등록 승인 시 PR 차단 범위가 바뀜(별도 승인).

### ⑧ 정상 대조군
- 06A 경계 프로브 10건(정확히 경계 포함/제외 유지).
- 평가기 메타 10/10, 변이 19/19, 강화 시험 38건 기준선.
- 제품115 111 PASS/4 FAIL(#70·#102·#114·#115) 기준선, 전체 1264(1206P/56F/2skip) 기준선.

### ⑨ 기존 데이터 영향
- 없음(코드 동작 불변). P-4 승인 후 임계 변경 시 광범위 영향 → 별도 설계.

### ⑩ 잔여 정책/미결
- **P-4** 임계 승인 근거, **P-6** 폴백 거리.
- CI 변경·시험 수정·기대 갱신 승인.
- T3 B+ 부록의 236 반영 방식(Codex 회신 요청 여부 — 추가 Codex 호출 금지 범위).

---

## 6. 축 간 의존·구현 순서·검증 게이트

### 6.1 의존 그래프
```
U-R1d(실제 귀속 ID) ─┬─▶ U-R3a(makeDecision 스코프 검증)
U-R1a(사건 존재 판정) ─┼─▶ (독립)
U-R1b(상세 회차 기준) ─┘
U-R2a(대상자 판정 단일화) ──▶ (U-R4a 개념 레지스트리는 임계 리터럴 치환 시 선행)
U-R3a(blocksRefinement 단일화) ──▶ U-R3b(정렬 가드 위치 이동)
U-R4a(레지스트리, 동작 불변) ──▶ U-R2b·U-R4a PENDING 전환(P-4 승인 후)
U-R4b(시험 구조) ──▶ 모든 단위의 검증 게이트
```
- 즉시 구현 순서(제안): `U-R1d → U-R3a → U-R3b → U-R1a → U-R1b → U-R2a → U-R4a` (동작 불변·공통 계층 먼저). 정책 후속: `U-R1c`(P-1)·`U-R2b`(P-4).

### 6.2 단위별 검증 게이트(구현 시 통과 기준 — 지금은 설계)
| 단위 | 합격 기준(테스트) |
|---|---|
| U-R1a | ① 코호트 11문서 하위 29필드 null ② 33문서 취득 신원 오귀속 0 ③ 사건 보유 4취득·11매도 문서 신원 보존 ④ `20201014000275` 상위 정상 교정 유지 ⑤ `restoreMissingDocumentFields` 재파싱 후 저장값 복원 0 |
| U-R1b | RN01·RN03·RN03R·RN05·RN07·RN08 기대(순서 반전 포함) — P-2 확정 후 고정; 상세 미입증 시 자동 승격 0 |
| U-R1c | 정확명 근거 문서에서 다중 속성 보존(정확히 원문), 폴백 문서에서 `nameProvenance` 기록 |
| U-R1d | 같은 값·다른 사건/증권 trace가 `sameScope`에서 배제, 같은 사건 적격 trace만 채택 |
| U-R2a | 복제 1~4회 → 1벌 정규화·총액 불변; 정상2+오염1에서 정상 2명 보존; 별도 배정 C1/C2 보존; 삭제 규칙 3중 → 단일 판정기 1회 실행; 경합 상태 소비처 도달(로그/`invariants`) |
| U-R3a | P1·P7·P8·P10 유지, P2·P3·P4·P5·P6 비확정; fundingDecision이 FieldDecision 계약 충족; `blocksRefinement` 1곳 정의·전 소비처 참조; 표지 블록이 결정 차단을 우회 못 함(대조 시험) |
| U-R3b | 40자 39/40/41 경계·표/역할 경계 기대 유지, role 분리 시험(#70 정상) |
| U-R4a | 28사이트 값·경계 프로브 10건 동일(동작 불변), 레지스트리 미등록 사이트 0 |
| U-R4b | 03 문서 §4 부록 규격 + RC1-A 보완안 + CI 등록 설계 승인 |

### 6.3 공통 검증 원칙
- 기존 시험 원본·기대값은 수정하지 않고 **신규 시험**으로 검증(테스트 파일 수·ID 기준선 기록).
- 실측은 동결 dist가 아니라 v2.2.6 빌드 dist로 하며, 실행 전후 지문·커밋·명령·종료 코드를 기록.
- `?? null` 금지, `Object.hasOwn` 기반 누락/null 보존(파서 계약 §4.3·236 §3.5).

---

## 7. 금지 범위·미확인

- **금지(이 작업·설계 단계)**: v2.2.5 제품·기존 시험 원본·기대값·공개 계약 변경, v2.2.6 제품 코딩, CI 변경, `rhk103/dart`·`rhk103/DART-` 쓰기, 운영 DB·오라클 SSH·Codex 추가 호출, 기존 T1·T2 증거 7파일 수정, `01-*` 파일 수정.
- **미확인/추론 구분**:
  - 확정: 코드 위치·호출 관계·임계 28사이트·CI 미등록·3중 삭제 규칙·고정 ID 4곳·`restoreMissingDocumentFields` 복원 경로(소스 정독).
  - 추론(구현·시험으로 확인 필요): v2.2.6 변경 후 각 문서의 정확한 필드 변화 집합, `conversionSharesDecision` 폴백 강등이 영향을 주는 문서 범위, `guarded` 정책 변경의 저장 영향.
  - 외부 원문 재판독·11문서 원문 재대조는 하지 않았다(기존 T1·T2 증거 재사용).
- 차기 조사 후보로 분리한 것: `OBS-V225-01~04`, `IND222-41`(v223eval-on-v225), `M9C` 원본 미보존, `E224-P02` 판정식, 원문 2문서 EUC-KR — 이 설계 범위 밖.
