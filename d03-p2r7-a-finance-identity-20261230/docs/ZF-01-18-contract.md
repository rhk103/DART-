# D-03 P2-R7-A — ZF-01~18 반례 계약·교정 전후 실측

- 기준선: R6-G (제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r6-from-head.patch` `0d0e2f05…`, 트리 커밋 `6f3f3d6`)
- 교정 패치: `r7a-from-r6g.patch` (`7ddaf7e7be894ec199b7c6e55aed3404a6023c448f88b6bb3a8a522e13888d4d`, 5파일, +1,048/−164)
- 시험 파일: `artifacts/api-server/test/d03-r7a-finance-identity-zf.test.mjs`
- 외부 감사 근거: `d03-v837-audit-reply-20261230.txt` §7.2(EXT-R6-04) · §7.3(EXT-R6-05) · §7.4(EXT-R6-06) · §7.5(EXT-R6-07) · §7.6(EXT-R6-08) · §9(ZF-01~18) · §29.1
- 실행: `node --experimental-strip-types --test test/d03-r7a-finance-identity-zf.test.mjs` (api `node ./build.mjs` 이후)

## 1. 계약 요약

| 지적 | 교정 계약 | 방어 코드 |
|---|---|---|
| EXT-R6-04 | 직접 조달총액(`FUNDING_AMOUNT`)은 구성요소와 다른 집계 계약이다. 같은 사건의 직접 총액은 **라벨과 무관하게** 값 집합으로 판정한다 — 동일 값이면 1회(뒤 셀은 `repeatedEvidence`·`REPEATED_EVIDENCE`), 서로 다른 값이면 합산하지 않고 `held-conflict`/`direct-total-values-conflict`(근거 보존·역할 `UNKNOWN`). 직접 총액이 있으면 총액을 쓰고 구성요소 합계는 `crossCheck`(total·componentSum·matched)로만 보존하며, 불일치는 `conflicts:["direct-total-component-mismatch"]` 로 남긴다(총액을 구성요소로 대체하지 않는다). 근거 표시 계층은 같은 키(`${eventGroup}|FUNDING_AMOUNT`)와 `componentRef=FUNDING_AMOUNT|CCY` 를 쓴다. | `financial-fact-identity.ts:aggregateFunding`·`resolveFundingAmountValue`·`annotateAggregationRoles`, `table-event-attribution.ts:componentRefOf` |
| EXT-R6-05 | `shareClass(보통/우선/기타/종류)` · `securityIdentity(세부 증권 정규화 라벨)` · `component(이번 사건 독립 발행분)`을 분리한다. 같은 세부 증권은 같은 사실(반복 1회·다른 값 충돌). 세부 증권이 다른 경우(`제1종우선주식` vs `제2종우선주식`)는 독립 구성요소로 합산한다. 입도만 다른 관계(`OVERLAP` — 세부 없는 기본 분류 라벨과 같은 종류의 세부 증권, `기타주식`·`종류주식` 포괄 구분과 보통주 외 세부 증권)는 같은 증권의 반복일 수 있으므로 합산하지 않는다(같은 값 1회, 다른 값은 `held-conflict`/`share-granularity-overlap-unproven`). | `shareSecurityIdentityOf`·`shareSecurityRelationOf`·`canonicalShareLabelMap`·`aggregateNewShares`·`annotateAggregationRoles` |
| EXT-R6-06 | 원화로 입증된 금액만 원 단위로 환산한다. 지원 단위는 원·천원·백만원·억원·십억원. 통화가 KRW 가 아닌 단일 외화(USD 등)는 `held-other-currency`/`foreign-currency-unconverted`, 미지원 단위(만원 등)는 `held-unsupported-unit`/`unsupported-unit`, 통화·단위 모두 없는 값은 `missing-unit-currency`. 통화 KRW 명시·단위 생략은 원화 기본 단위(원)로 본다. 환산값이 안전 정수 범위를 벗어나면 `unsafe-integer`. | `resolveFundingAmountValue`·`KRW_UNIT_FACTORS`·`aggregateFundingComponents`·`aggregateFunding` |
| EXT-R6-07 | 같은 정정사항 절 안 보완표 권한을 `REPEAT_ONLY`(기준 표 사실의 **진부분집합** 반복이고 새 가격 없음 → 같은 사건 종속) / `CONFLICT_ONLY`(정체성 부분집합이되 가격이 기존 근거와 충돌 → 충돌 검출 전용, `CURRENT_EVENT`+`PRICE_CONFLICT_ONLY` 가격 후보) / `UNATTRIBUTED`(동일 정체성 집합·새 가격 사실 존재·정체성 없음)로 구분한다. 독립 증명(`compareEventIdentity === SAME_EVENT_PROVEN`)은 종전대로 별도 경로다. | `table-event-attribution.ts:supplementAuthorityOf`·`analyzeEventGroups`(conflictOnlyMembers)·C1 `subordinatePairs` |
| EXT-R6-08 | 금융 권한을 필드별로 분리한다 — `FinancialFieldAuthority { fundingAmount, newShares, issuePrice: ABSENT\|CONFIRMED\|HELD }` (`financialFieldAuthorityOf`). 조립은 비열거 Symbol(`FINANCIAL_FIELD_AUTHORITY`)로 표시하고 정렬 함수는 간선 인자(`fieldAuthority`)로도 받는다(객체 복사·재구성 내성). `alignFundingWithFundsItems` 의 텍스트 항목 합 보정은 `fundingAmount==="CONFIRMED"` 일 때만 금지, 신주 수 텍스트 보정은 `newShares==="CONFIRMED"` 일 때만 금지 — 서로의 성공 여부와 독립이다. 조달금액이 없거나 보류여도 신주 수 보정·정본 판단은 신주 수 자신의 상태만 본다. | `financialFieldAuthorityOf`·`markFinancialFieldAuthority`·`financialFieldAuthorityOfStructured`, `structured-assemble.ts` 말미, `structured-align.ts:alignFundingWithFundsItems` |

## 2. ZF-01~18 교정 전/후 실측

교정 전 = R6-G 격리 트리(`6f3f3d6`) 빌드, 교정 후 = R6-G + `r7a-from-r6g.patch`. 동일 시험 파일·동일 명령.

| ID | 입력 요지 | 교정 전 관찰값 (R6-G) | 교정 후 (r7a) |
|---|---|---|---|
| ZF-01 | 직접 총액 동일값(30억)·상이 라벨(`자금조달 총액`/`발행 총액`) | `fundingAmount=6,000,000,000` (합산) — FAIL | `3,000,000,000`, 역할 `TOTAL`+`REPEATED_EVIDENCE`, `componentRef=FUNDING_AMOUNT\|KRW` — PASS |
| ZF-02 | 직접 총액 30억·35억 상이 라벨 | `fundingAmount=6,500,000,000` (합산) — FAIL | `null`(held-conflict `direct-total-values-conflict`, 근거 2셀·`conflicts` 보존, 역할 `UNKNOWN`) — PASS |
| ZF-03 | 직접 총액 3B = 구성 1B+2B | 값 3B(기존 방어)이나 `crossCheck` 부재 — FAIL | `3,000,000,000`, `crossCheck{matched:true,total:3B,componentSum:3B}` — PASS |
| ZF-04 | 직접 총액 3B vs 구성 1B+1.5B 불일치 | `crossCheck` 부재 — FAIL | `fundingAmount=3,000,000,000`(총액 우선), `crossCheck{matched:false,componentSum:2.5B}`, `conflicts:["direct-total-component-mismatch"]`, 근거 보존 — PASS |
| ZF-05 | 총액 두 행 순서 교환 | 두 순서 모두 6B — FAIL | 두 순서 모두 3B, 집계 결과·사건 그룹 동일 — PASS |
| ZF-06 | 단일 USD 직접 총액 900,000,000 | `fundingAmount=900,000,000` (원화 자동 확정) — FAIL | `null`(`held-other-currency`/`foreign-currency-unconverted`), 셀 통화 USD 보존·역할 `UNKNOWN` — PASS |
| ZF-07 | 단일 USD 세부 금액(`운영자금(USD)`) | `fundingAmount=900,000,000` — FAIL | `null`, `componentRef=운영자금\|USD`·통화 보존 — PASS |
| ZF-08 | 미지원 단위(`만원`)·통화/단위 누락 | 함수 단위 `resolved`(계수 1) — FAIL | E2E `null`, 함수 단위 `held-unsupported-unit`(`unsupported-unit`/`missing-unit-currency`), 지원 단위(천원) 양성 대조 `resolved` — PASS |
| ZF-09 | 제1종·제2종 우선주 각 300,000 | `newShares=300,000` (축약) — FAIL | `600,000`, 각 `COMPONENT`, `shareClass=우선주식` — PASS |
| ZF-10 | 제1종 300,000·제2종 500,000 | `newShares=null` (같은 종류 충돌) — FAIL | `800,000`, 각 `COMPONENT` — PASS |
| ZF-11 | `기타주식` 300,000 + `전환우선주` 300,000 | `newShares=600,000` (중복 합산) — FAIL | `300,000`(1회), 역할 `COMPONENT`+`REPEATED_EVIDENCE`; 상이 수량(300,000/400,000)은 `held-conflict`/`share-granularity-overlap-unproven` — PASS |
| ZF-12 | 같은 절, 두 표의 정체성 집합 동일(`보통주식 (주)=1,000,000`만) | 두 표 `CURRENT_EVENT`·`CONFIRMED`, `newShares=1,000,000` — FAIL | 두 표 `UNATTRIBUTED`·`EXCLUDED`(`numeric-only-identity-unproven`), `newShares=null` — PASS |
| ZF-13 | 보완표가 정체성 부분집합 + 가격 2,000 vs 3,000 충돌 | 보완표 `CURRENT_EVENT:CONFIRMED` (새 가격 3,000 공급) — FAIL | 기준 표 `CONFIRMED`, 보완표 `CURRENT_EVENT`+`PRICE_CONFLICT_ONLY`(`price-candidate-of-anchored-event`), `issuePrice=null`(가격 정상성 계약 별도 보류), `newShares=1,000,000`·`fundingAmount=2B` 유지 — PASS |
| ZF-14 | 보완표가 새 가격 사실(기준 표에 없는 가격 행) 포함 | 두 표 `CURRENT_EVENT:CONFIRMED`, 새 가격 2,000 확정 — FAIL | 두 표 `UNATTRIBUTED`(`numeric-only-identity-unproven`), 값 전부 `null` — PASS |
| ZF-15 | 신주 수 확정(1,300,000)·조달금액 셀 근거 없음(텍스트 표만) | `newShares=900,000` (텍스트 보정이 덮음) — FAIL | `newShares=1,300,000` 유지, `fundingAmount=3,000,000,000`, `useOfFundsItems` 추출 — PASS |
| ZF-16 | 신주 수 확정·조달액 보류(같은 용도 2B/6B 충돌) | `newShares=1,300,000`·`fundingAmount=null` (기존 방어: 조기 반환) — **PASS(기존 방어)** | 동일 — PASS |
| ZF-17 | 조달액 확정·신주 수 셀 근거 없음(함수 단위) | `newShares=1,300,000` 유지(조달액 잠금이 신주 수 보정 차단) — FAIL | `fundingAmount=3,000,000,000` 유지 + `newShares=1,000,000` 독립 텍스트 보정 — PASS |
| ZF-18 | 객체 전개 복사 후 정렬 재구성(간선 권한 전달) | 복사본 Symbol 유실 → `newShares=1,000,000` 으로 덮임 — FAIL | 표식 유실 확인 전제 + 간선 권한으로 `fundingAmount=3B`·`newShares=1,300,000` 유지, `financialFieldAuthorityOf` 재계산 일치 — PASS |

**결과: 교정 전 1 PASS / 17 FAIL → 교정 후 18/18 PASS.**
(ZF-16 만 교정 전에도 통과 — 당시 `alignFundingWithFundsItems` 가 조달금액 null 에서 조기 반환하던 우연적 기존 방어이며, 교정 후에는 필드별 권한 계약으로 구조적으로 보장된다. 그 외 17건은 모두 결함을 실제 재현했다.)

## 3. 경계·비채택

- 공개 `structured` 계약(직렬화 출력) 필드 변경 0 — 새 필드는 내부 집계 객체(`FinancialFactAggregation.conflicts/crossCheck`)와 비열거 Symbol 에만 있다. 골든63 changedDocs 0·changedFields 0.
- 운영 DB·DDL·발송·수집·외부 네트워크 호출 없음. `routes/admin/*`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs`·`dart-client.ts` 무수정.
- ZF-01/02/05/06/07/09/10/11/12/13/14/15/16 은 실제 제품 판독기(`parseReportDocumentHtml`·`analyzeDocumentSemantics`) 종단으로 재현했다. ZF-08 의 미지원 단위(통화 KRW 지정)와 ZF-17·18 은 함수 단위(`aggregateFunding`·`alignFundingWithFundsItems`)에서 재현했다 — 파서는 미지원 단위 라벨을 `OTHER` 로 분류해 금융 셀로 보내지 않으므로 E2E 는 `fundingAmount=null` 로 자연히 보류되나, `fundingUnitFactor` 계수 1 기본값 결함은 함수 단위 반례로 방어한다.
- 보완표 종속 규칙은 C1(정정사항 절 문맥)에만 존재하며 C2 경로는 종전부터 이 규칙을 쓰지 않는다(변경 없음).
- ZC-07 계약 갱신은 R6-A 에서 이미 반영된 상태 그대로이며 R7-A 는 ZC 시험을 변경하지 않았다(18/18 PASS).
