# 🛡️ D-03 P2-R14-A — 최소 합계 공동 소유권 · 탐색 예산 정확성 · 전역 버킷 용량 검증 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R14-A (`PRODUCT-FINANCIAL`)
- 승인 근거: 사용자(hk) `#180972` 승인 `D-03 P2-R14`의 제품 금융정보 트랙
- 교정 대상: 외부 독립 감사 **`v8.44`** (`D03-P2R13-FINAL-AUDIT-001`, 커밋 `92e50ff4b1077b7efd872570ecc4d3a22030c3f5`, 원문 `downloads/d03-v844-audit-reply-20261231.txt`, sha256 `e9bb61902907def799a27d0aaeed7857a4438a873127a8f387d688d261e73abb`)의
  **EXT-R13-02(BLOCKER) · EXT-R13-03(BLOCKER) · EXT-R13-04(MAJOR)**
- 기준선(R13-G 최종 통합): 커밋 `ae8cac8f78579fe957e6f7ac8a781ff16e34d138`, tree `56ebff8332fdf44d8ba112a1b6ccda9d5e851abd` — 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r13-from-head.patch`(`d8b291d0…`, 108파일, 추적 1,503파일)
- 격리 작업 트리: `/workspace/.tmp/d03_r14a/dart` (완료 후 삭제) · 격리 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, `127.0.0.1:55474`, role/db `r14a_test`, 45테이블) — 종료·**55474 FREE** 확인
- 산출물: `/workspace/downloads/d03-p2r14-a-product-financial-20261231/` — 본 보고서, `r14a-from-r13g.patch`, `results/`, `logs/`, `scripts/`, `SHA256SUMS.txt`

---

## 0. 결론 요약

| 지적 | 심각도 | 교정 전(pre-fix 실측) | 교정 후(post-fix 실측) | 상태 |
|---|---|---|---|---|
| **EXT-R13-02** 쌍별 호환 ↔ 실제 공동 소유권 혼동 | BLOCKER | C1={G1,G2}·C2={G2,G3}·C3={G1,G3}(각 90억) → **90억 EXACT · POSSIBLE_EXCESS · 75%** (F13-01·FIN-H06 FAIL) | **180억 EXACT · DEFINITE_EXCESS · 150%** + 배정 증거 2단위(G1·G2 중 최적)·6행 배정 (PASS) | **교정 완료** |
| **EXT-R13-03** 내부 예산 소진 후 EXACT 승격 | BLOCKER | 예산 3단계 강제 → **EXACT 90억 · 75%**(F13-10 FAIL) / HTTP 예산 3 → **EXACT**(FIN-H09 FAIL) | **CONSERVATIVE_ONLY · possibleTotalMin=보수 하한 90억 · 비율 null · UNCONFIRMED_CONSERVATIVE_ONLY · `SEARCH_BUDGET_EXCEEDED` · `searchSteps 4/budget 3`** (PASS) | **교정 완료** |
| **EXT-R13-04** 금액 버킷 간 소유권 용량 공동 검증 부재 | MAJOR | 70/90/110억 세 버킷·두 키 → **270억 EXACT · 135%** (FIN-H07 FAIL) | **CONSERVATIVE_ONLY 강등 · `INCONSISTENT_EVIDENCE` · `OWNERSHIP_UNIT_CAPACITY_CONFLICT` · 비율 null** (2버킷·2키는 실제 배정 가능 → 200억 EXACT + 단위 배정 증거) | **교정 완료** |

| 게이트 | 결과 |
|---|---|
| `tsc` 4종 (root `--build` · root `--noEmit` · api · admin) | **전부 rc 0 · 로그 0B** (`results/tsc-summary.json`) |
| 골든63 | **63 docs · changedDocs 0 · changedFields 0** (R13-G `golden63-r13g.json` 대비, `results/golden63-compare.json`) |
| 신규 단위 시험 `d03-r14a-ownership-cover-exactness.test.mjs` | **20/20 PASS** (F13-01~18 + F13-10B·11B) · pre-fix **1/20** (F13-14만 통과) |
| 기존 단위 회귀 (shared.ts 번들 3파일) | R13-A **22/22** · R12-A ZK **19/19** · R11-A OW **10/10** → 4파일 합계 **71/71 PASS** |
| 신규 HTTP `r14a_verify` | default **4/4 (12/12 checks)** · budget3 **1/1 (4/4 checks)** · pre-fix default 0/4 · budget3 0/1 |
| 기존 HTTP 회귀 | `r13a_verify` **14/14 (26/26)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** |
| 신규 변이 시험 | **15/15 KILLED** (단위 12 + HTTP 3) · survived 0 · 원본 바이트 복원 일치 · 클린 재빌드 rc 0 (`results/mutations-r14a.json`) |
| 패치 검증 | 깨끗한 r13g + `r14a-from-r13g.patch` tree = 후보 tree **`617ef63cf2da6d909499b2fbf69972ede0333996`** (diff 0) |
| 경계·정리 | `/workspace/dart` 무변경(HEAD `2d06f523`·tree `95eee996`·status `?? BLOCKED.md`, `?? reports/`) · R13-G 패키지 1,485파일 `sha256sum -c` OK · 입력 5종 sha 일치 · PG 종료 · **55474 FREE** · `postmaster.pid` 없음 · 임시 트리 삭제 |

### 변경 파일 (R13-G 대비 delta — 2파일, +990/−79)

| 파일 | 변경 |
|---|---|
| `artifacts/api-server/src/routes/admin/shared.ts` | 수정 (+430/−79) — 소유권 단위 배정 탐색 계약·히팅 집합 해법·전역 버킷 용량·`feasibleMinProof`·탐색 예산 seam |
| `artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs` | 신규 (+560) — F13-01~18 + 예산 환경변수·1,024조합 경계 |
- 후보 커밋 `fc4232a37b682e814cd1245299c80956685b5ec1` · tree `617ef63cf2da6d909499b2fbf69972ede0333996` · 추적 1,504파일 (+1 신규 시험)
- `r14a-from-r13g.patch` 69,445 B · sha256 `b18c827f85c66936072ba25f2ec0418fe2c70cb199bdee06d3a8227aaef6df9c` · `shared.ts` `82da90bb…` · 신규 시험 `2d81551c…`
- DDL/SQL 변경 **0** · UI 소스 변경 **0**(관리자 화면은 `feasibleMin*` 필드를 직접 소비하지 않고 서버 경고 문구(`detail`)·오류 문구를 그대로 표시 — `artifacts/dart-admin/src` 전수 grep 0건)

---

## 1. EXT-R13-02 (BLOCKER) — 쌍별 키 일치와 실제 공동 소유권의 혼동

### 1.1 L1 현상 (pre-fix 재현)
감사 반례를 제품 입력으로 구성: 서로 다른 원문 금액 셀 C1·C2·C3(각 90억)에 서로 다른 강한 그룹(ownershipRef) 두 개가 같은 셀에서 충돌한다.

| 셀 | 행(강한 그룹) | 후보 소유 단위 키(제품 계산값) |
|---|---|---|
| C1 | G1·G2 | `possibleUnitKeys = [group:G1, group:G2]` |
| C2 | G2·G3 | `[group:G2, group:G3]` |
| C3 | G1·G3 | `[group:G1, group:G3]` |

- 단위 시험 **F13-01 pre-fix FAIL**: `possibleTotalMin = 9,000,000,000` (기대 18,000,000,000) · `fundingComparison POSSIBLE_EXCESS` (조달 120억) · `feasibleMinRatioPercent 75`.
- HTTP **FIN-H06 pre-fix FAIL** (`results/pre-fix-default/r14a-verify-default.json`): 400 응답의 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP` 경고 `possibleTotalMin 90억 · possibleTotalMax 540억 · feasibleMinStatus EXACT · POSSIBLE_EXCESS · 실현 가능한 최소 비율 75.0% · detail "실현 가능한 최소 합계 9,000,000,000원"`.
- 실제 최소 배정: C1→G1, C2→G2, C3→G1 = 독립 2단위 = **180억**. 3행 전체를 대표하는 공통 키(교집합)는 ∅.

### 1.2 L2 직접 원인
`minimumEvidenceUnitCover()` 가 호환성 행렬 `left.some(key => right.includes(key))`(쌍별 키 겹침)의 **최소 클리크 피복 수**를 계산했다. 클리크는 "쌍별 호환"이지 "공통 키 존재"가 아니다. 집합이 3개 이상이면 두 의미가 갈라진다(2개일 때는 같아서 기존 FIN-04c·04d가 구분하지 못했다). 또한 클리크는 어떤 키를 선택하는지(배정)를 산출하지 않는다.

### 1.3 L3 구현 구조
같은 금액 버킷의 미확인 행 → `unresolvedBucketExtraUnitCount()` → 키 집합 signature 로 접은 뒤 `minimumEvidenceUnitCover()` 의 숫자 반환 → 그 수만큼 버킷 금액 가산 → `feasibleMinJoint` → 상위 `feasibleMinStatus="EXACT"`. 계산기 출력에 선택 단위·행별 귀속·미배정 행·실행 가능성/최소성 입증 필드가 없었다.

### 1.4 L4 공통 설계
"소유 단위 = 하나의 키를 공유하는 행 집합"이라는 업무 모델을 쌍별 호환 그래프(클리크 피복)로 근사한 설계가 원인이다. 올바른 문제는 후보 키 집합 제약족의 **최소 히팅 집합**(선택한 키 집합 S, 각 행 제약은 S 중 하나 이상을 포함; 한 행은 그 키의 단위에 귀속)이며, 해와 함께 **실행 가능한 배정 증거(행→단위 키)** 가 따라야 한다.

### 1.5 L5 통제 실패
기존 반례 세트(FIN-04c·04d)가 2집합만 다뤄 의미 차이를 드러내지 못했고(감사 §8.2.5), F13-01 같은 3집합 반례·배정 증거 검증이 없었다. feasibleMin 계산 결과에 실행 가능성·최소성 입증이 없어 "EXACT" 표기가 계산 완료 여부와 무관했다.

### 1.6 교정 (구조)
- `solveOwnershipUnitAssignment()` — 후보 키 집합 제약에 대해 **분기한계 최소 히팅 집합 탐색**: 제약을 가장 후보가 적은 것부터 고르고, 키를 선택하면 같은 금액·같은 키를 포함한 제약을 덮는다(키 하나는 금액 하나 — §3). 해가 나오면 `chosenByKey`(키→금액)·`freeAmounts`·`extraTotal`; 해 없음 `INFEASIBLE`; 예산 소진 `EXHAUSTED`.
- `evaluateOwnershipInterpretation()` — 금액 선택 해석 하나에 대해 (a) 같은 금액 선택 단위 키를 지명한 행 흡수(추가 0), (b) 근거 없는 행(`possibleUnitKeys=null`): 같은 금액 단위 있으면 흡수·없으면 새 단위 1회, (c) 나머지는 제약 → 해 선택 → **행별 배정**(`rowRef·bucketAmount·unitKey·basis`)과 `selectedUnitAmounts` 생성.
- `FinancialFeasibleMinProof`(신규 선택 필드 `feasibleMinProof`, `FinancialConsistencyWarning`): `feasibleMinStatus · exactnessProven · feasibilityVerified · searchComplete · reason · selectedUnitKeys · selectedUnitAmounts · assignmentByRow · unassignedRows · acceptedInterpretations · infeasibleInterpretations · searchSteps · searchBudget`.
- **EXACT 는 실행 가능한 배정 증거가 있을 때만**(`exactnessProven = feasibilityVerified = status==="EXACT"`). 실행 불가능한 금액 해석(선택 단위 금액과 후보 행 금액 상충)은 제외하고 `infeasibleInterpretations` 로 보존한다.

### 1.7 post-fix 증거
- F13-01: `possibleTotalMin 180억 · possibleTotalMax 540억 · conservativeLowerBound 90억 · EXACT · DEFINITE_EXCESS · feasibleMinRatioPercent 150` · proof `selectedUnitKeys ["group:G1","group:G2"]`(둘 다 90억) · `assignmentByRow` 6행(C1→G1, C2→G2, C3→G1 — 각 배정 키가 그 행의 후보 키 집합에 속하고 선택 단위 금액=버킷 금액) · `unassignedRows []` · `acceptedInterpretations 1` · `infeasibleInterpretations 0` · `searchSteps 5`.
- FIN-H06: 400 · `possibleTotalMin 180억 · possibleTotalMax 540억 · conservativeLowerBound 90억 · EXACT · DEFINITE_EXCESS · 150%` · proof `selectedUnitKeys` 2개(서로 다름) · `assignmentByRow` 6행 · detail `실현 가능한 최소 합계 180,000,000,000원` · 오류 문구(error)도 180억 사용.
- F13-02(공통 G1 존재 → 90억·`selectedUnitKeys ["group:G1"]` 6행 모두 귀속), F13-03(서로소 3집합 → 270억·3단위), F13-04(부분 겹침 → 2단위 180억), F13-05(동일 후보 집합 반복 2셀 → 1단위 90억·4행), F13-06(그룹 키+셀 키 혼재 `[cell:C10,cell:C9,group:G1]` + 셀 충돌 `{G2,G3}` → 2단위 180억) 모두 PASS.

---

## 2. EXT-R13-03 (BLOCKER) — 탐색 예산 소진이 `EXACT` 로 승격될 수 있음

### 2.1 L1 현상 (pre-fix 재현)
- 단위 **F13-10 pre-fix FAIL**: 같은 F13-01 입력을 `{ ownershipCoverSearchBudget: 3 }` 로 강제 → pre-fix 는 옵션을 무시하고(예산 seam 없음) `feasibleMinStatus EXACT · possibleTotalMin 90억`. F13-10B(환경변수)·F13-11(상위 조합 2개 강제 중단)·F13-11B(1,024조합 강제 중단)도 pre-fix **EXACT** 반환(FAIL).
- HTTP **FIN-H09 pre-fix FAIL** (`results/pre-fix-budget3`): 서버 환경변수로 예산을 낮춰도 pre-fix 는 `EXACT · 90억 · 75%`.

### 2.2 L2 직접 원인
`minimumEvidenceUnitCover()` 의 반환형이 숫자 하나였다: `return exhausted ? 1 : best;` — 예산(400,000단계) 소진 사실이 값 `1` 에 섞여 호출자에게 전달되지 않았다.

### 2.3 L3 구현 구조
`unresolvedBucketExtraUnitCount` → `number` → 상위 해석 열거 루프가 합산 → `feasibleMinStatus` 는 오직 "상위 조합 수 ≤ 1,024" 조건에서만 `CONSERVATIVE_ONLY` 로 바뀌었고 내부 탐색 중단 여부와 무관하게 `EXACT` 유지. 이 값이 `possibleTotalMin · feasibleMinRatioPercent · fundingComparison(DEFINITE_EXCESS) · detail · 오류 문구` 로 그대로 흘러갔다.

### 2.4 L4 공통 설계
탐색 결과 반환 계약이 "값" 하나뿐이고, 정확성 상태(`searchComplete · exactnessProven · feasibilityVerified`)와 사유가 1급 반환 계약으로 승격되지 않은 설계. 감사 참조 계약(`OwnershipMinimumResult` 유니온)의 방향(내부 중단 사실을 소실하지 않음·미완료 탐색으로 정확한 비율을 만들지 않음)을 채택했다.

### 2.5 L5 통제 실패
예산 소진을 격리 시험에서 강제할 seam 이 없어(실제 대형 입력의 시간 초과를 기다려야) 회귀 시험이 없었다.

### 2.6 교정
- 결과 계약: `solveOwnershipUnitAssignment() → { kind:"SOLVED", solution } | { kind:"INFEASIBLE" } | { kind:"EXHAUSTED" }` · `evaluateOwnershipInterpretation() → FEASIBLE | INFEASIBLE | EXHAUSTED` — 상위 열거는 `coverBudget.exhausted` 즉시 루프 중단.
- 예산: `OwnershipCoverSearchBudget { steps, budget, exhausted }` 공유 단계 예산(기본 **400,000** — 기존 상수 유지) · `consumeOwnershipCoverStep()` 이 초과 시 `exhausted=true`. 상위 조합 1개든 1,024개든 동일하게 전파.
- 상위 상태: 예산 소진 → `feasibleMinStatus="CONSERVATIVE_ONLY"`, `feasibleMinJoint=jointMin`(보수 하한), `reason="SEARCH_BUDGET_EXCEEDED"`. 모든 해석이 실행 불가능하면 `CONSERVATIVE_ONLY` + `reason="INCONSISTENT_EVIDENCE"`. 조합 >1,024 → 기존대로 `CONSERVATIVE_ONLY` + `reason="COMBINATION_LIMIT_EXCEEDED"`.
- 파생 필드 전파: `feasibleMinRatioPercent=null`, `feasibleMinRatioKind="UNCONFIRMED_CONSERVATIVE_ONLY"`, `detail` 은 `describeFinancialAmountRange/describeFinancialRatioSemantics` 로 "실현 가능한 최소 합계 미확정(보수적 하한값만 제공)"·"실현 가능한 최소 비율 미확정", `fundingComparison` 은 `comparedMin` 기준(기존 보수 계약 유지), 모호 사유 코드 `OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED`(신원·detail 에 반영), `feasibleMinProof { searchComplete:false, exactnessProven:false, feasibilityVerified:false, reason:"SEARCH_BUDGET_EXCEEDED", selectedUnitKeys:[], assignmentByRow:[], unassignedRows:[6행], searchSteps:4, searchBudget:3 }`.
- **API/UI 전파**: `feasibleMinProof` 는 `financialConsistencyConflicts` 의 경고 JSON(정정·복원·power-map 응답)에 포함되고, `detail`·오류 문구(error)는 관리자 UI 오류 토스트에 그대로 표시된다. UI 소스는 `feasibleMin*` 를 직접 읽지 않으므로(전수 grep 0건) 별도 UI 변경은 불필요하며, 미확정 문구가 응답·화면 문구로 도달함을 HTTP 실측(FIN-H09)으로 확인했다.
- **격리 시험용 예산 seam (2경로)**: `assessFinancialConsistency(extracted, { ownershipCoverSearchBudget })` 인자 · 환경변수 `DART_OWNERSHIP_COVER_SEARCH_BUDGET`(양의 안전 정수만 채택, `"0"`·음수·`"abc"`·`"1.5"`·빈 값은 무시하고 기본 400,000). 예산은 탐색을 더 일찍 멈추게 할 뿐 **EXACT 로 승격하는 방향으로는 작동하지 않는다**(값을 낮추면 결과는 보수적 강등뿐). 무상태 — 중단 뒤 같은 입력 재계산 시 정확한 값 회복(F13-10 확인).

### 2.7 post-fix 증거
- F13-10: `CONSERVATIVE_ONLY · possibleTotalMin=conservativeLowerBound 90억 · possibleTotalMax 540억 · feasibleMinRatioPercent null · UNCONFIRMED_CONSERVATIVE_ONLY · derivedRatioPercent 75(하한 추정치) · OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED · proof.reason SEARCH_BUDGET_EXCEEDED · searchComplete false · steps 4/budget 3 · unassignedRows 6` · `detail` 에 "실현 가능한 최소 합계 미확정(보수적 하한값만 제공)"·"실현 가능한 최소 비율 미확정" 포함, "실현 가능한 최소 합계 180억" 미포함 · 같은 입력 기본 예산 재계산 → `EXACT 180억 · searchBudget 400000` · `{ ownershipCoverSearchBudget: 0 }` → 기본 예산(EXACT).
- F13-10B(env=2 → CONSERVATIVE_ONLY·budget 2, 잘못된 값 5종 → EXACT), F13-11(상위 조합 2개·budget 2 → CONSERVATIVE_ONLY·steps/budget 전파·보수 하한 70억; 기본 예산 → EXACT 250억·accepted 2), F13-11B(1,024조합·budget 5 → CONSERVATIVE_ONLY; 기본 예산 → EXACT 790억·accepted 1,024·selectedUnitKeys 11·max 1,080억) PASS.
- FIN-H09(budget3 HTTP): `400 · CONSERVATIVE_ONLY · possibleTotalMin=conservativeLowerBound 90억 · feasibleMinRatioPercent null · UNCONFIRMED_CONSERVATIVE_ONLY · 사유 코드 OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED · proof { reason SEARCH_BUDGET_EXCEEDED, searchComplete false, steps 4, budget 3, unassigned 6 } · detail·error 미확정 문구(180억을 실현 최소로 표기하지 않음)` PASS.
- F13-17: 미입증 상태(예산 소진·근거 상충 모두)에서 확정 비율·확정 최소를 만들지 않음 PASS.

---

## 3. EXT-R13-04 (MAJOR) — 서로 다른 금액 버킷 간 소유권 용량의 공동 검증 부재

### 3.1 업무 계약 확인 (선행 — 감사 §8.3 "먼저 확정할 업무 계약")
제품은 이미 **"하나의 소유 단위(강한 그룹 키)는 한 금액"** 을 전제로 동작한다:
- `jointUnitEvidence.explicitAmounts.length > 1 → amountConflict true → ownershipEvidenceStatus CONFLICT` (§shared.ts 합산 단위 집계)
- 실현 가능한 최소 계산의 `conflictUnits` 는 금액이 둘 이상인 단위에 대해 **금액을 하나 선택**한다(단위는 금액 하나를 가진다는 모델).

따라서 서로 다른 금액 버킷이 같은 소유 단위 키를 요구하면 그 키는 두 금액을 동시에 가질 수 없다. "같은 그룹이 복수 독립 투자계약을 가지면 키가 분리된다"는 것은 강한 그룹 키(`ownershipRef`/`groupId`/`groupKey`)가 계약·발행 단위로 부여된다는 기존 신원 계약에 맡긴다(키가 다르면 서로 다른 단위). 금액이 다른 물리 셀이 같은 그룹의 금액 충돌 후보이면 "추가 금액"이 아니라 **선택 관계**로 본다(기존 conflictUnits 모델과 동일).

### 3.2 L1 현상 (pre-fix 재현)
| 셀 | 금액 | 후보 키 |
|---|---:|---|
| B70 | 70억 | {G1, G2} |
| B90 | 90억 | {G1, G2} |
| B110 | 110억 | {G1, G2} |

- 단위 **F13-09 pre-fix FAIL**: `feasibleMinStatus EXACT · possibleTotalMin 270억`(버킷별 1단위×3 = 70+90+110) — 3개 금액을 2개 키로 **동시에 배정하는 것은 불가능**(비둘기집: 3금액 > 2키, 한 키=한 금액). **HTTP FIN-H07 pre-fix FAIL**: `EXACT · 270억 · 135% · EXACT_FEASIBLE_MIN`.
- 단위 **F13-08 pre-fix**: 두 버킷(90/110억)·두 키 → 200억 EXACT(값은 우연히 맞지만 실제 단위 배정 증거 없음).

### 3.3 L2 직접 원인
`unresolvedBucketExtraUnitCount()` 가 버킷마다 독립적으로 계산됐고, 선택 단위·다른 버킷에서 쓰인 키에 대한 **전역 용량 제약**이 없었다.

### 3.4 L3 구현 구조
`search()` 가 해석(충돌 단위 금액 선택) 하나마다 버킷을 순회하며 `sameAmountSelectedUnitKeys`(같은 금액 선택 단위)만 고려해 추가 단위 수를 더했다. 다른 금액의 키 재사용 여부를 검사하는 곳이 없었다.

### 3.5 L4 공통 설계
소유권 배정을 전역 자원 배분(키 = 금액 하나를 갖는 자원)으로 보지 않고 버킷별 합산 규칙으로 본 설계. 감사가 지적한 대로 "수치가 크거나 작다는 것이 아니라 실제 성립하는 해석인지 입증되지 않았다"는 문제다.

### 3.6 L5 통제 실패
금액이 다른 버킷에서 같은 키가 반복되는 반례(F13-08·F13-09)가 없었고, feasibleMin 계산이 **전역 실행 가능성**을 검증하지 않았다.

### 3.7 교정 — 전역 배정 탐색 + 명시적 보수 강등
- 해석 하나(선택 단위 = 확정 단위 + 충돌 단위 금액 선택)에서:
  - 같은 금액에 선택된 단위 키를 지명한 버킷 행은 그 단위에 흡수(추가 0),
  - **다른 금액에 선택된 단위 키는 그 버킷의 후보에서 배제**(`boundElsewhere`) — 후보가 비면 그 해석은 `INFEASIBLE`,
  - 남은 제약들은 **하나의 전역 탐색**(`solveOwnershipUnitAssignment`)에서 선택한 키가 전역적으로 금액 하나만 갖도록 묶어 최소 비용 배정을 찾는다(`chosenByKey`, 다른 금액의 키는 `available` 에서 제외).
- 탐색 완료 + 해 있음 → **EXACT** (그 해석이 전역 실행 가능한 배정 증거).
- 탐색 완료 + 해 없음(근거 상충) → **CONSERVATIVE_ONLY(BOUND 강등)**: `reason="INCONSISTENT_EVIDENCE"`, `possibleTotalMin=conservativeLowerBound(jointMin)`, `feasibleMinRatioPercent null`, `UNCONFIRMED_CONSERVATIVE_ONLY`, 사유 코드 `OWNERSHIP_UNIT_CAPACITY_CONFLICT`, `detail` 미확정 문구.
- 예산 소진 → `SEARCH_BUDGET_EXCEEDED`(§2). 모든 해석의 최솟값 선택은 실행 가능한 해석만 대상(`acceptedInterpretations` / `infeasibleInterpretations`).

### 3.8 post-fix 증거
- F13-09 / FIN-H07: `CONSERVATIVE_ONLY · possibleTotalMin=conservativeLowerBound 270억 · possibleTotalMax 540억 · 비율 null · UNCONFIRMED_CONSERVATIVE_ONLY · codes [OWNERSHIP_UNIT_CAPACITY_CONFLICT, SAME_CELL_GROUP_CONFLICT] · proof { reason INCONSISTENT_EVIDENCE, exactnessProven false, feasibilityVerified false, searchComplete true, selectedUnitKeys [], assignmentByRow [], unassignedRows 6, accepted 0, infeasible ≥1 } · detail "실현 가능한 최소 합계 미확정(보수적 하한값만 제공)"·"실현 가능한 최소 비율 미확정"`.
- F13-08 / FIN-H08(방어 — 실제 배정 가능): 두 버킷 90·110억·두 키 → **EXACT 200억 · DEFINITE_EXCESS(조달 150억) · 133.3%** · proof `selectedUnitAmounts` 2개 단위가 **서로 다른 키로 90억·110억** · `assignmentByRow` 4행 · `accepted 1 · infeasible 0`. (pre-fix 는 같은 200억이지만 배정 증거 없음)
- F13-07(선택 그룹 금액과 후보 행 금액 상충): 실행 불가능 해석 (G=70,H=70) 1개 제외 → `EXACT 160억 · accepted 3 · infeasible 1`.
- F13-12(기존 70/90/180억 계약 유지): `90억 EXACT · WITHIN · 45% · accepted 2 · selectedUnitAmounts [group:G-L@90억] · ROW-L1/L2 PROVEN_UNIT · ROW-LU UNCONSTRAINED`. FIN-H10 회귀 PASS.
- F13-13(정상 별도 소유권 2건 180억), F13-14(행 순서 반전 → 신원·금액·증거·문구 불변), F13-15(키 명칭 일대일 변경 → 판정·금액 불변·신원 불변·배정은 새 키 후보), F13-16(조달 120억→DEFINITE_EXCESS 150% · 200억→POSSIBLE_EXCESS 90% · 600억→WITHIN 30%), F13-18(정상+HELD+미기재 혼재 → 180억 EXACT·max 270억·`JOINT_UNIT_AMOUNT_HELD`·HELD 행 같은 단위 배정·`PROVEN_UNIT`) PASS.

---

## 4. pre-fix → post-fix 실측 대조

### 4.1 단위 (`d03-r14a-ownership-cover-exactness.test.mjs`, 20건)
| 상태 | pass | fail | 비고 |
|---|---:|---:|---|
| pre-fix (r13g `shared.ts`) | **1** | **19** | 통과 1건은 F13-14(행 순서 불변)뿐. 핵심 실패: F13-01 `actual 9,000,000,000` vs `expected 18,000,000,000` · F13-09 `EXACT` vs `CONSERVATIVE_ONLY` · F13-10·F13-11·F13-11B `EXACT` vs `CONSERVATIVE_ONLY` (`logs/unit-r14a-prefix.log`) |
| post-fix (후보 `shared.ts`) | **20** | **0** | `logs/unit-d03-r14a-ownership-cover-exactness.test.mjs.tap` |

### 4.2 HTTP (`r14a_verify.mjs`, 격리 PG 18.7 :55474, 실제 관리자 API)
| 모드 | pre-fix | post-fix |
|---|---|---|
| default (FIN-H06·H07·H08·H10) | **0/4** (12 checks 전패) | **4/4 (12/12)** |
| budget3 (FIN-H09, 서버 env `DART_OWNERSHIP_COVER_SEARCH_BUDGET=3`) | **0/1** | **1/1 (4/4)** |

- pre-fix-default 실패 핵심값(`results/pre-post-summary.json`): FIN-H06 `{lower 90억, min 90억, max 540억, EXACT, POSSIBLE_EXCESS, ratio 75, proof null}` · FIN-H07 `{EXACT, min 270억, ratio 135, EXACT_FEASIBLE_MIN, codes [SAME_CELL_GROUP_CONFLICT]}` · FIN-H08 `{min 200억, EXACT, proof null}` · FIN-H10 `{proof null}`.
- post-fix 핵심값: FIN-H06 `{min 180억, DEFINITE_EXCESS, ratio 150, proof.selectedUnitKeys 2, assignmentByRow 6}` · FIN-H07 `{CONSERVATIVE_ONLY, min 270억, ratio null, UNCONFIRMED_CONSERVATIVE_ONLY, OWNERSHIP_UNIT_CAPACITY_CONFLICT, proof INCONSISTENT_EVIDENCE}` · FIN-H08 `{min 200억, EXACT, 133.3%, proof units 2(90억·110억), 4행}` · FIN-H10 `{min 90억, EXACT, accepted 2}`.

### 4.3 기존 HTTP 회귀 (post-fix, 최종 클린 빌드)
| 스크립트 | 결과 | checks |
|---|---|---|
| `r13a_verify.mjs` | 14/14 (PB-X01~X08 · FIN-H01~H05) | 26/26 |
| `r12a_verify.mjs` | 17/17 (ZK-H01~H04 · HB-X01~X12) | 37/37 |
| `r11a_verify.mjs` | 9/9 | 19/19 |
| `d10b_verify.mjs` | 18/18 | 41/41 |

### 4.4 기존 단위 회귀 (post-fix)
| 시험 파일 | 결과 |
|---|---|
| `d03-r13a-physical-origin-feasible-min.test.mjs` (FIN-01~08·FIN-04a~e·PB-U01~09) | 22/22 |
| `d03-r12a-amount-binding-zk.test.mjs` (ZK-01~08·HB-U01~11) | 19/19 |
| `d03-r11a-ownership-ow.test.mjs` (OW-01~06·R11-11A~D) | 10/10 |
| 합계 (신규 포함 4파일) | **71/71** (`results/unit-tests.json`) |

---

## 5. 신규 변이 시험 — 15/15 KILLED (`results/mutations-r14a.json`)

| ID | 대상 | 변이(주입 결함) | 검출 |
|---|---|---|---|
| MUT-R14A-01 | EXT-R13-02 | 쌍별 후보 겹침만으로 제약 병합(교정 전 클리크 의미 복원) | 단위 7건 실패 (F13-01 등) |
| MUT-R14A-02 | EXT-R13-03 | 예산 소진 → 숫자 1 보수값 반환 + 상위 예산 상태 미전파 → EXACT 승격 | 단위 5건 (F13-10·10B·11·11B·17) |
| MUT-R14A-03 | EXT-R13-03 | 예산 단계 계수 미작동 | 단위 5건 |
| MUT-R14A-04 | EXT-R13-04 | 선택 키가 금액을 가리지 않고 다른 금액 버킷을 덮음 | 단위 1건 (F13-08) |
| MUT-R14A-05 | EXT-R13-04 | 다른 금액 선택 단위 키를 버킷 후보에서 배제 안 함 | 단위 1건 (F13-07) |
| MUT-R14A-06 | EXT-R13-02 | `exactnessProven` 항상 true | 단위 4건 (F13-09·10·12·17) |
| MUT-R14A-07 | EXT-R13-03 | 예산 소진 사유 코드 누락 | 단위 2건 (F13-10·11) |
| MUT-R14A-08 | EXT-R13-03 | 환경변수 예산 무시 | 단위 1건 (F13-10B) |
| MUT-R14A-09 | EXT-R12-07 | 근거 없는 행의 새 단위 금액 누락 | 단위 1건 (F13-12) |
| MUT-R14A-10 | EXT-R13-02 | 배정 증거 단위 키를 선택 결과 대신 후보 키 끝값으로 기입 | 단위 9건 |
| MUT-R14A-11 | EXT-R10-11/11-07 | 확정 초과 판정에 보수 하한 사용(회귀) | 단위 4건 (F13-16 등) |
| MUT-R14A-12 | EXT-R13-03 | `searchComplete` 항상 true | 단위 3건 (F13-10·11·11B) |
| MUT-R14A-13 | EXT-R13-02 | HTTP — 쌍별 병합 변이 | HTTP FIN-H06·FIN-H08 FAIL |
| MUT-R14A-14 | EXT-R13-03 | HTTP — 예산 소진 EXACT 승격 변이 (budget3 모드) | HTTP FIN-H09 FAIL |
| MUT-R14A-15 | EXT-R13-04 | HTTP — 금액 간 용량 검사 제거 변이 | HTTP FIN-H08 FAIL |

- 15/15 KILLED · survived 0 · 전건 원본 바이트 복원(`restoredSha256 = originalSha256 = 82da90bb…`) · 클린 재빌드 rc 0.

---

## 6. 패치·빌드·경계

- `r14a-from-r13g.patch`(R13-G 대비 delta): 2파일 · 69,445 B · `b18c827f…`. 깨끗한 r13g(`56ebff83…`)에 `git apply` → tree **`617ef63cf2da6d909499b2fbf69972ede0333996`** = 후보 커밋 `fc4232a…` tree (diff 0, `results/patch-verification.json`).
- `tsc` 4종 rc 0·0B(`logs/tsc-*.log`) · api 빌드 rc 0 **194파일** (`version=20261231-1843 commit=be11a27 buildTime=2026-12-31T18:43:38+09:00`) · 골든63 0/0.
- 경계(`results/boundary-check.json`): `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`·tree `95eee996c889d0c798efe51148efaf2d13bf49b8`·status `?? BLOCKED.md`, `?? reports/` — 무변경. 입력 5종 sha 일치(v8.44 감사 `e9bb6190…` · `cumulative-r13-from-head.patch` `d8b291d0…` · `r13-delta-from-r12g.patch` `7955fc39…` · `r13a-from-r12g.patch` `7955fc39…` · `golden63-r13g.json` `7de6baac…`). R13-G 패키지 1,485파일 `sha256sum -c` OK 0 FAIL. GitHub push/PR 0 · 운영 DB 0 · 실제 텔레그램 0 · AI 호출 0 · IAAS 0 · CI/배포 0. 모든 Node/HTTP 시험 비루프백 egress guard(차단 외 연결 0), Chromium 미사용.
- 격리 PG: `setup_pg.py`(PGDG/Debian 공식 인덱스 SHA 대조 후 `dpkg-deb -x` 무루트 전개) → `r14a_pg.py init` 45테이블. 각 실행 후 `pg_ctl -m fast stop` rc 0 · **55474 FREE** · `postmaster.pid` 없음 · 임시 트리 `/workspace/.tmp/d03_r14a` 삭제(`results/cleanup.json`).

---

## 7. 한계·투명 고지

1. **범위**: R14-A 는 제품 금융정보 트랙 교정이다. R13-G 통합 검증에서 수행한 전체 `node --test`(227파일)·실 PG DB54(51파일)·Chromium 관리자 종단은 이번에 재실행하지 않았다. 대신 변경 파일이 `shared.ts`(관리자 금융 정합성 계산)와 신규 시험 1파일뿐임을 근거로, shared.ts 를 번들하는 단위 시험 4파일 71건 · HTTP 5종(r13a·r12a·r11a·d10b 회귀 + r14a 신규) · 골든63 · tsc 4종을 실측했다. R13-G 기준선의 전체 결과는 `downloads/d03-p2r13-g-final-integrated-20261231/` 를 그대로 인용한다.
2. **변이**: 신규 15건만 실행(KILLED 15/15). 기존 변이(122건 등)는 재실행하지 않았다(R13-G 고지 유지).
3. **예산 seam**: 환경변수 `DART_OWNERSHIP_COVER_SEARCH_BUDGET` 는 기본값(400,000)을 바꾸지 않는 선택 설정이다. 운영에서 값을 낮추면 소유권 실현 최소 계산이 CONSERVATIVE_ONLY 로 보수 강등될 뿐 EXACT 로 승격되는 방향은 없다. 잘못된 값은 무시하고 기본 예산을 쓴다.
4. **`CONSERVATIVE_ONLY` 의 `acceptedInterpretations`**: 예산 소진으로 중단한 경우 그때까지 센 부분 집계다(EXACT 판정에는 쓰이지 않는다).
5. **BOUND 강등의 수치**: EXT-R13-04 상충(3버킷·2키)에서 `possibleTotalMin` 은 보수 하한(=`conservativeLowerBound`) 270억으로 유지되며 `feasibleMinStatus=CONSERVATIVE_ONLY`·비율 `null`·미확정 문구로 표시된다. 이 숫자는 실현 가능한 최소의 확정값이 아니다.
6. **학습·기준선 변화 없음**: `financialConsistency` 확인 표지 신원(identity) 계산 필드는 바꾸지 않았다(extP13-02/03/04로 `feasibleMinStatus` 가 EXACT→CONSERVATIVE_ONLY 로 바뀌는 경우에만 신원이 달라진다 — 기존 계약대로 새 모순으로 판정). 신규 사유 코드 `OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED`·`OWNERSHIP_UNIT_CAPACITY_CONFLICT` 는 해당 미확정 상태에서만 붙는다. 기존 70/90/180·ZK·OW·FIN·PB 시험 기대값은 모두 유지됐다.
7. **UI**: 관리자 UI 소스에는 `feasibleMin*`·`possibleTotalMin`·`ownershipAmountSummary` 를 직접 소비하는 코드가 없다(전수 grep 0건). 화면에는 서버 경고 `detail` 과 오류 문구가 그대로 표시되므로, 미확정 문구 전파는 HTTP 응답(경고·오류 문구)으로만 실측했다(브라우저 화면 실측은 미수행).

---

## 8. 산출물 목록

```
downloads/d03-p2r14-a-product-financial-20261231/
  00-R14A-REPORT.md                본 보고서
  r14a-from-r13g.patch             R13-G 대비 delta 2파일 +990/−79 (69,445 B, b18c827f…)
  results/
    pre-post-summary.json          pre-fix/post-fix 단위·HTTP 대조(실패 체크별 실제값)
    unit-tests.json                단위 4파일 71/71 + pre-fix 1/20
    http-regressions.json          r13a/r12a/r11a/d10b 회귀 결과
    mutations-r14a.json            신규 변이 15/15 KILLED + 변이별 검출 시험
    mutations-r14a/                변이별 TAP·검증 JSON·로그
    golden63-r14a.json / golden63-compare.json / golden63-summary.json
    tsc-summary.json               tsc 4종 rc 0·0B
    build-summary.json             api 빌드 194파일·스탬프
    patch-verification.json        패치 적용 tree 일치 검증
    pre-fix-default/ pre-fix-budget3/   교정 전 HTTP 실측(FAIL 증거)
    post-default/ post-budget3/         교정 후 신규 HTTP 실측(PASS)
    post-r13a/ post-r12a_verify/ post-r11a_verify/ post-d10b_verify/  기존 HTTP 회귀(PASS)
    mut-MUT-R14A-13/ -14/ -15/          HTTP 변이 실측
    boundary-check.json            경계·입력·제품 저장소 무변경
    resource-accounting.json       정리 전 자원 실측(1회 표본)
    cleanup.json                   PG 종료·55474 FREE·임시 트리 삭제
  logs/                            단위 TAP(pre/post)·tsc 4로그·골든63·빌드 로그
  scripts/                         r14a_verify.mjs · r14a_run.py · r14a_pg.py · setup_pg.py ·
                                   run_r14a_mutations.py · golden63_compare_r14a.py · golden63_hashes.mjs · tsc4.sh ·
                                   r13a/r12a/r11a/d10b_verify.mjs · r1g_egress_guard.mjs
  SHA256SUMS.txt                   자기 제외 전 파일 sha256sum -c OK
```
