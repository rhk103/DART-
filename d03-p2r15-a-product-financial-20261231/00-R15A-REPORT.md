# 🛡️ D-03 P2-R15-A — 원본 금액·최대 합계·배정 불가·예산/정수 안전성 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R15-A (`PRODUCT-FINANCIAL`)
- 교정 대상: 외부 독립 감사 **`v8.45`** (`/workspace/downloads/d03-v845-audit-reply-20261231.txt`, sha256 `c4ec21ff350eb9f9ea6c02588e2f203c1d71c5feb8cb650128bc6e534bd4a32c`, 144,392 B)의 **EXT-R14-01~05 · EXT-R14-M01~M02** 및 **F14-01~18**
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `R14-G` 누적 패치(`/workspace/downloads/d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch`, `22a83d45…`) = 후보 tree **`617ef63cf2da6d909499b2fbf69972ede0333996`**
- 격리 작업 트리: `/workspace/.tmp/d03_r15a/dart`(셸 호출마다 초기화되는 128M `/tmp` tmpfs 대신 상위 작업 관례 경로 사용, 완료 후 삭제) · 격리 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, `127.0.0.1:55477`, role/db `r15a_test`, 45테이블) — 종료·**55477 FREE** 확인
- 산출물: `/workspace/downloads/d03-p2r15-a-product-financial-20261231/`
  - **`r15a-from-r14g.patch`** — 2파일 · **102,888 B** · sha256 **`52f2f1064bbfccfcc9c088b7b28c7c391db6ff6c59c8f31d4f798a39e6e930ff`**
  - `results/` · `logs/` · `scripts/` · `SHA256SUMS.txt` · 본 보고서

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | `r15a-from-r14g.patch` 2파일(수정 1 + 신규 시험 1) · 102,888 B · `52f2f106…`. 깨끗한 R14-G 기준 tree(`617ef63c…`)에 `git apply --check` rc 0, 적용 결과 `shared.ts` `df9e909a…` · 신규 시험 `634cee27…` 이 작업 트리와 바이트 동일 |
| 변경 파일 | `artifacts/api-server/src/routes/admin/shared.ts` (**+696 / −80**) · `artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs` (**신규, F14-01~18**) · DDL/SQL 0 · UI 소스 0 |
| 신규 F14 단위 시험 | **수정 전 0/18 PASS (18 FAIL) → 수정 후 18/18 PASS** (`results/f14-prefix-unit.log` · `results/f14-post-unit.log`) |
| 신규 HTTP `r15a_verify` (실 PG18.7 55477) | **수정 전 0/6 (2/15 checks) FAIL → 수정 후 6/6 (15/15 checks) PASS** — FIN-H11~H16 |
| 기존 단위 회귀 | R14-A `20/20` · R13-A `22/22` · R12-A ZK `19/19` · R11-A OW `10/10` (전부 rc 0) |
| 기존 HTTP 회귀 (실 PG18.7 55477) | `r14a_verify` default **4/4(12/12)** · budget3 **1/1(4/4)** · `r13a_verify` **14/14(26/26)** · `r12a_verify` **17/17(37/37)** · `r11a_verify` **9/9(19/19)** · `d10b_verify` **18/18(41/41)** (전부 rc 0) |
| `tsc` 4종 | root `--build` · root `--noEmit` · api `--noEmit` · admin `--noEmit` **전부 rc 0 · 로그 0B** (`results/tsc-summary.json`) |
| 골든63 | 63 docs · **changedDocs 0 · changedFields 0** vs R13-G 기준선 (`results/golden63-compare.json`) |
| 변이 시험 | **15건 중 14 KILLED · 1 SURVIVED(공개)** · 전건 원본 바이트 복원 동일(`allRestoredIdentical true`, `shared.ts` `df9e909a…`) (`results/mutations-r15a.json`) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` 무변경 · PG 종료 · **55477 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r15a` 삭제 완료 (`results/boundary-check.json` · `results/cleanup.json`) |

---

## 1. EXT-R14-01~05 · M01~M02 교정 내용

| 지적 | 심각도 | 교정 구현 (shared.ts) |
|---|---|---|
| **EXT-R14-01** 원본 행 금액과 선택 해석 금액의 증거 분리 | BLOCKER 위험 | `FinancialFeasibleMinAssignmentRow`에 `rawRowAmount`(원래 물리 행의 투자금액, 미기재·보류 null) · `selectedInterpretationAmount`(선택 해석의 단위 금액) · `bucketAmount`(legacy 호환 별칭=선택 금액) · `amountAgreement(MATCH/DIFFERENT/UNKNOWN)` · `evidenceState(OBSERVED_AND_SELECTED/CONFLICTING_ALTERNATIVE/CANDIDATE_ASSIGNMENT/UNCONSTRAINED_ASSIGNMENT/UNIT_ASSIGNED_AMOUNT_UNOBSERVED/UNASSIGNED)` · `rowIdentityBasis`를 분리 보존. `feasibleMinProof.unitAmountClaims`에 확정 단위별 원문 금액 주장 전부(`observedAmounts`)와 선택 금액(`selectedAmount`)을 함께 보존한다. `PROVEN_UNIT`은 행→단위 배정 근거일 뿐 원문 상충 금액의 확정을 뜻하지 않는다. |
| **EXT-R14-02** 최대 합계에도 동일 공동 소유권 배정 제약 적용 | BLOCKER 위험 | `evaluateOwnershipInterpretationMaximum()` 신규 — 최소와 같은 해석(충돌 단위 금액 선택)과 같은 제약(한 키=한 금액, 행은 후보 키에 배정, 같은 단위·같은 금액 중복 합산 금지) 아래 실현 가능한 최대를 탐색. `feasibleMaximum` · `feasibleMaximumStatus(EXACT/RELAXED_UPPER_BOUND/UNCONFIRMED)` · `feasibleMaximumProof`(선택 단위·행 배정·`relaxedUpperBound`·사유) 추가. 기존 `possibleTotalMax`는 `possibleTotalMaxKind: "RELAXED_ROW_SUM_UPPER_BOUND"`로 명시한 **단순 행 합산 완화 상한**으로 유지하고 `relaxedUpperBound`에 같은 값을 둔다. 문구는 `실현 가능한 최대 합계 X · 행 합산 상한(완화) Y`로 분리한다. `fundingComparison`은 실현 최소·실현 최대 기준으로만 산정하고, 최대가 EXACT가 아니면 행 합산 상한만으로 `POSSIBLE_EXCESS`를 주장하지 않는다(UNKNOWN·사유 코드). |
| **EXT-R14-03** 실행 가능 해석 0건에서 확정 초과·최대 금액 표현 차단 | MAJOR | `acceptedInterpretations === 0`·`INCONSISTENT_EVIDENCE`이면 `fundingComparison="UNKNOWN"` · `fundingComparisonBasis="INCONSISTENT_OWNERSHIP_EVIDENCE"`로 강등하고 `feasibleMaximum=null` · `feasibleMaximumStatus="UNCONFIRMED"` · `possibleMaxRatioPercent=null`. 사람 문구는 `실현 가능한 최대 합계 미확정`으로 바꾸고 **숫자 최대 합계(540억)를 표시하지 않는다**(`DEFINITE_EXCESS` 부재). `fundingComparisonBasis`로 `FEASIBLE_MINIMUM_EXCEEDS_FUNDING` · `FEASIBLE_RANGE_EXCEEDS_FUNDING` · `FEASIBLE_MAXIMUM_WITHIN_FUNDING` · `LOWER_BOUND_EXCEEDS_FUNDING` · `RELAXED_UPPER_BOUND_WITHIN_FUNDING` · `INCONSISTENT_OWNERSHIP_EVIDENCE` · `RANGE_UNCONFIRMED`를 구분한다. |
| **EXT-R14-04** 전처리·분기 비용·재귀 깊이까지 예산 상한 | MAJOR | `chargeOwnershipCoverWork()`로 최상위 전처리 · 해석별 버킷 필터링/제약 구축 · 제약 스캔 · 후보 키 분기 시도마다 `consumeOwnershipCoverStep()`을 차감한다. `OwnershipCoverSearchBudget`에 `depthExceeded` · `maxDepthObserved` · `depthLimit=128`을 추가하고 최소 탐색·최대 탐색·해석 열거 3층 모두에서 재귀 깊이를 제한한다. 예산·깊이 중단 시 `CONSERVATIVE_ONLY`로 강등하고 `RECURSION_DEPTH_EXCEEDED` 사유·코드(`OWNERSHIP_COVER_RECURSION_DEPTH_EXCEEDED`)를 남긴다. `resolveOwnershipCoverSearchBudget()`은 명시 인자·환경변수 모두 **기본 상한 400,000을 넘겨 확대할 수 없도록 절감**하고 `searchBudgetCap` · `searchBudgetRequested` · `searchBudgetWasCapped`를 증거에 남긴다. |
| **EXT-R14-05** 정수 표현 한계와 소유권 불가능성 분리 | MAJOR | `OwnershipCoverOutcome` · `OwnershipInterpretationOutcome`에 **`ARITHMETIC_UNREPRESENTABLE`**을 추가. solver 내부 `runningCost` · `extraTotal` · 하한 합산은 `safeAddAmount()`로 검사하고 넘치면 `INCONSISTENT_EVIDENCE`가 아닌 `UNSAFE_INTEGER_SUM`으로 기록한다. `arithmeticUnrepresentableInterpretations` 수를 보존하고 모호 사유 코드는 `OWNERSHIP_ARITHMETIC_UNREPRESENTABLE`(소유권 용량 충돌 코드 `OWNERSHIP_UNIT_CAPACITY_CONFLICT`와 분리)로 남긴다. 안전 정수 조기 보류 경고(`UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`)에도 `feasibleMinProof` · `ownershipAmbiguityCodes`를 결박한다. |
| **EXT-R14-M01** `searchSteps` 계수 정의 | MINOR | `searchStepsDefinition: "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"` 필드 추가 및 타입 주석 명문화 — `searchSteps`는 전처리·분기·탐색 노드 + 소진을 감지한 호출까지 포함한 `consumeOwnershipCoverStep` 호출 횟수(예산+1 가능). |
| **EXT-R14-M02** 중단 시 `acceptedInterpretations` 부분 집계 명시 | MINOR | `interpretationCountsState: COMPLETE | PARTIAL_BUDGET_ABORTED | PARTIAL_RECURSION_DEPTH_ABORTED | NOT_RUN` 추가. 예산·깊이 중단 시 부분 집계임을 명시한다. |
| 추가(F14-04) | — | 물리 행 키 누락 + 표시 이름 중복 등 배정 행 신원이 불명확하면 `AMBIGUOUS_ROW_IDENTITY`·`OWNERSHIP_ASSIGNMENT_AMBIGUOUS_ROW_IDENTITY`로 `CONSERVATIVE_ONLY` 강등, 확정 배정 증거(`assignmentByRow`)를 만들지 않는다. |

### 안전성·호환성 판단

- **기존 R14-A/R13-A/R12-A/R11-A 회귀 계약 보존**: `possibleTotalMax`(540억 등)와 `bucketAmount`(선택 금액 별칭) 필드는 유지하되 각각 `possibleTotalMaxKind: "RELAXED_ROW_SUM_UPPER_BOUND"` · `selectedInterpretationAmount`로 의미를 분리했다. 실행 가능 해석 0건에서는 `feasibleMaximum=null`·`UNCONFIRMED`·문구 차단으로 최대 금액 표현을 막고, legacy 수치 필드는 완화 상한 표지와 함께만 남긴다.
- **최대 비율**: 실현 최대가 EXACT이면 `possibleMaxRatioPercent`는 실현 최대 기준으로 계산하고(예: FIN-H06 270억/120억 = 225.0%), `UNCONFIRMED`이면 null, `RELAXED_UPPER_BOUND`이면 완화 상한 기준 기존 계약을 유지한다.
- **예산 정책**: 명시 인자 > 환경변수 > 기본 400,000 순으로 해석하되 양의 안전 정수만 채택하고 400,000 초과 요청은 400,000으로 절감한다(정책상 확대 불가).

---

## 2. F14-01~18 반례 실측 (수정 전 FAIL → 수정 후 PASS)

단위 시험 `artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs` — 수정 전(R14-G 기준 `shared.ts`) **0/18 PASS**, 수정 후 **18/18 PASS**.

| ID | 반례 | 수정 전 | 수정 후 | 확인한 계약 |
|---|---|---:|---:|---|
| F14-01 | G70·G90 상충의 최소 해석 | FAIL | **PASS** | `rawRowAmount` 70/90 보존, `selectedInterpretationAmount` 분리, `amountAgreement`·`evidenceState(CONFLICTING_ALTERNATIVE/OBSERVED_AND_SELECTED)`·`unitAmountClaims.observedAmounts [70,90]` |
| F14-02 | G70·G90 선택 순서 반전 | FAIL | **PASS** | 행 순서 반전에도 `feasibleMinProof`·`feasibleMaximumProof`·`identity`·`detail` 완전 동일 |
| F14-03 | 서로 다른 행이 같은 표시 이름 사용 | FAIL | **PASS** | `key:ROW-N1`·`key:ROW-N2` 독립 유지, 원본 금액 70/90 각각 보존 |
| F14-04 | 물리 키 누락·이름 중복 | FAIL | **PASS** | `CONSERVATIVE_ONLY` · `AMBIGUOUS_ROW_IDENTITY` · `assignmentByRow []` · 확정 증거 금지 |
| F14-05 | FIN-H06 최대 합계 검증 | FAIL | **PASS** | 실현 최대 270억(3단위·6행 배정) vs 완화 행 합산 상한 540억 분리, 문구 일치 |
| F14-06 | FIN-H08 자금조달액 300억 | FAIL | **PASS** | 실현 최소·최대 200억 → `WITHIN`(완화 상한 400억으로 `POSSIBLE_EXCESS` 금지) |
| F14-07 | 동일 사례 조달액 200억 | FAIL | **PASS** | 경계값 정확 처리 `WITHIN` · 실현 최소/최대 비율 100 · `DEFINITE/POSSIBLE` 부재 |
| F14-08 | 동일 사례 조달액 199억 | FAIL | **PASS** | 실현 최소 200억 > 199억 → `DEFINITE_EXCESS(FEASIBLE_MINIMUM_EXCEEDS_FUNDING)` · 비율 100.5 |
| F14-09 | 실행 가능한 소유권 배정 0건 | FAIL | **PASS** | `fundingComparison UNKNOWN` · `INCONSISTENT_OWNERSHIP_EVIDENCE` · `feasibleMaximum null/UNCONFIRMED` · 문구에서 540억·DEFINITE_EXCESS 차단 · capacity 코드 보존 |
| F14-10 | 일부 배정만 실행 가능 | FAIL | **PASS** | accepted 3 · infeasible 1 · arithmetic 0 · `interpretationCountsState COMPLETE` · 선택 금액 70/90 각 1단위 |
| F14-11 | 예산 소진 전 유효 후보 발견 | FAIL | **PASS** | 예산 4에서 유효 후보 발견 후 소진 → `CONSERVATIVE_ONLY` · `PARTIAL_BUDGET_ABORTED` · `searchSteps 5`(예산+1) · 부분 accepted |
| F14-12 | 예산 변경 후 정상 재계산 | FAIL | **PASS** | 제한 예산 소진 → 기본 예산 재계산 EXACT 90억·accepted 2 회복 → 다시 제한 시 소진(잔류 없음) |
| F14-13 | 기본 상한보다 큰 예산 설정 | FAIL | **PASS** | 1,000,000·env 2,000,000 요청 → `searchBudget 400000` · `searchBudgetCap 400000` · `searchBudgetWasCapped true` |
| F14-14 | 고유 제약 다수·허용 최대 입력 | FAIL | **PASS** | 200셀·400행 → 예외 없이 `CONSERVATIVE_ONLY` · `RECURSION_DEPTH_EXCEEDED` · `maxRecursionDepthObserved > 128` · `searchSteps <= budget+1` |
| F14-15 | 금액 합산 안전 정수 경계 | FAIL | **PASS** | `UNSAFE_INTEGER_SUM` · arithmetic 2 · infeasible 0 · `OWNERSHIP_ARITHMETIC_UNREPRESENTABLE`(capacity 코드 부재) · 정수 문제와 소유권 충돌 분리 |
| F14-16 | 개별 확정 행과 공동 배정 혼재 | FAIL | **PASS** | 개별 50억 + 공동 배정 180억 = 230억 · 실현 최대 320억 · 완화 590억 대응 · 근거 없는 흡수 행 원문 금액 보존 |
| F14-17 | HTTP·관리자 동일 사례 | FAIL | **PASS** | `describeFinancialAmountRange`/`Ratio` 결과가 `detail` 접두와 정확히 일치, 하한·최소·실현 최대·완화 상한 문구 일치 |
| F14-18 | 관리자 정정 저장 후 재조회 | FAIL | **PASS** | 평가가 입력 원본을 변경하지 않고, 선택 금액이 반대 주장 금액을 역덮어쓰지 않음(원문 70/90 존재) |

### HTTP 실측 (실 PG18.7 55477) — `r15a_verify`

- **수정 전(R14-G dist)**: 0/6 PASS · 2/15 checks (`results/r15a-verify-prefix/r15a-verify.json`, exitCode 1)
- **수정 후**: **6/6 PASS · 15/15 checks** (`results/r15a-verify/r15a-verify.json`, exitCode 0)

| HTTP 케이스 | 대상 F14 | 수정 전 | 수정 후 |
|---|---|---:|---:|
| FIN-H11 | F14-05 FIN-H06 실현 최대 270억 vs 완화 540억 · 최대 증거 · detail/error | FAIL | **PASS** |
| FIN-H12 | F14-06 FIN-H08 조달 300억 → WITHIN | FAIL | **PASS** |
| FIN-H13 | F14-07 조달 200억 경계 → WITHIN · 비율 100 | FAIL | **PASS** |
| FIN-H14 | F14-08 조달 199억 → DEFINITE_EXCESS | FAIL | **PASS** |
| FIN-H15 | F14-09 배정 0건 → UNKNOWN·UNCONFIRMED·최대 숫자 문구 차단 | FAIL | **PASS** |
| FIN-H16 | F14-01·10·17·18 원본 증거 분리 + 확인 저장(acknowledgeFinancialConflict) 후 GET 재조회 원본 금액 [70,90,70,90]·행 키 보존 | FAIL | **PASS** |

---

## 3. 검증 상세

### 3.1 단위 시험
- 신규 F14: 수정 전 `results/f14-prefix-unit.log` **18 tests · 0 pass · 18 fail**, 수정 후 `results/f14-post-unit.log` **18 tests · 18 pass · 0 fail**.
- 기존 회귀: `results/unit-d03-r14a-ownership-cover-exactness.log` **20/20** · `unit-d03-r13a-physical-origin-feasible-min.log` **22/22** · `unit-d03-r12a-amount-binding-zk.log` **19/19** · `unit-d03-r11a-ownership-ow.log` **10/10**.
- 변이 복원 확인 후 원본 `shared.ts` sha256 `df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c`.

### 3.2 HTTP 회귀 (실 PG18.7 `127.0.0.1:55477`, role/db `r15a_test`, 45테이블)
| 태그 | 스크립트 | 결과 | exitCode | 포트 |
|---|---|---|---:|---|
| `r15a-verify` | `r15a_verify.mjs` | 6/6 (15/15 checks) | 0 | stop rc 0 · FREE |
| `r15a-verify-prefix` | `r15a_verify.mjs` (수정 전 dist) | 0/6 (2/15 checks) | 1 | stop rc 0 · FREE |
| `r14a-post` | `r14a_verify.mjs` default | 4/4 (12/12) | 0 | stop rc 0 · FREE |
| `r14a-budget3-post` | `r14a_verify.mjs` budget3 | 1/1 (4/4) | 0 | stop rc 0 · FREE |
| `r13a-post` | `r13a_verify.mjs` | 14/14 (26/26) | 0 | stop rc 0 · FREE |
| `r12a-post` | `r12a_verify.mjs` | 17/17 (37/37) | 0 | stop rc 0 · FREE |
| `r11a-post` | `r11a_verify.mjs` | 9/9 (19/19) | 0 | stop rc 0 · FREE |
| `d10b-post` | `d10b_verify.mjs` | 18/18 (41/41) | 0 | stop rc 0 · FREE |

### 3.3 정적·골든·변이
- `tsc` 4종: `results/tsc-summary.json` — root-build rc0 · root-noemit rc0 · api-noemit rc0 · admin-noemit rc0 (각 로그 0B).
- 골든63: `results/golden63-r15a.json` · `results/golden63-compare.json` — `docs 63`, `changedDocs 0`, `changedFields 0`, extra/missing 0.
- 변이 `MUT-R15A-01~15` (`results/mutations-r15a.json` · `logs/mutations-r15a.log`): **15건 중 14 KILLED**, 전건 원본 복원 동일.
  - **생존 1건 공개**: `MUT-R15A-09`(최소 탐색의 깊이 검사 1곳만 128→1e9로 무력화)은 최대 탐색 층의 깊이 검사가 동일 상한을 계속 강제해 F14-14 가 여전히 `RECURSION_DEPTH_EXCEEDED`로 통제됨(이중 방어로 생존). 최소·최대·해석 열거 3층을 모두 무력화한 `MUT-R15A-15`는 **KILLED**(F14-14 FAIL). 생존 사실을 그대로 기록한다.

---

## 4. 투명 고지·한계

1. **`possibleTotalMax` legacy 필드 유지**: 기존 R14-A/R13-A/R12-A/R11-A 회귀 시험이 이 필드 값을 고정하고 있어 필드명·수치는 유지했다. 대신 `possibleTotalMaxKind: "RELAXED_ROW_SUM_UPPER_BOUND"` · `relaxedUpperBound`로 완화 상한임을 명시하고, 실현 가능한 최대(`feasibleMaximum`)를 별도 필드·증거·문구로 분리했다. 실행 가능 배정 0건(`UNCONFIRMED`)의 사람 문구에서는 최대 숫자를 완전히 차단한다.
2. **`bucketAmount` legacy 별칭**: 기존 시험이 `assignmentByRow[].bucketAmount`를 선택 단위 금액으로 검증하므로 유지했고, `selectedInterpretationAmount`와 같은 값임을 타입·주석에 명시했다. 원문 금액은 `rawRowAmount`에 있다.
3. **재귀 깊이 상한 128**: 고유 제약이 128개를 넘는 입력은 완전 탐색 대신 `RECURSION_DEPTH_EXCEEDED`로 보수 강등된다(F14-14 실측: 200 제약). 예산 상한 400,000과 함께 통제된 응답을 보장한다.
4. **F14-14·F14-15는 시험 입력 기준**: “허용 최대 입력”은 본 라운드에서 400행·200고유 제약 합성 입력과 4.5e15~5e15 안전 정수 경계 입력으로 재현했다. HTTP 512KB 본문 상한 전체를 채운 최대 입력 실측은 하지 않았다.
5. **전체 `node --test` 228파일 전수 재실행은 하지 않았다**: 이번 라운드 요구 범위대로 신규 F14 18건 + 기존 r14a/r13a/r12a/r11a 단위 회귀 + HTTP 5종(r14a default·budget3·r13a·r12a·r11a·d10b) + 골든63 + tsc4를 실행했다. 변경 파일은 `shared.ts` 1개 소스와 신규 시험 1개뿐이다.
6. **관리자 production 빌드(`vite build`)는 실행하지 않았다**: UI 소스 무변경, admin `tsc --noEmit` rc 0. API `build.mjs`는 수정 후·수정 전 각각 빌드해 HTTP 실측에 사용했다.
7. **격리 경로**: `/tmp`가 셸 호출마다 초기화되는 128M tmpfs여서 `/workspace/.tmp/d03_r15a`를 사용했고 완료 후 삭제했다. `/workspace/dart`·`rhk103/dart`·`IAAS`·기존 R14 산출물·GitHub 무접촉.
8. **PG 18.7 패키지**: PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개(`results/pg-setup-report.json`), `initdb` 스크립트 `logs/initdb.log`, 실서버 버전 `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)`.

---

## 5. 산출물 목록

```text
downloads/d03-p2r15-a-product-financial-20261231/
  00-R15A-REPORT.md                         (본 보고서)
  r15a-from-r14g.patch                      (2파일 · 102,888 B · 52f2f106…)
  SHA256SUMS.txt                            (자기 제외 전수, sha256sum -c OK)
  results/
    f14-post-unit.log · f14-prefix-unit.log
    unit-d03-r14a-… · r13a-… · r12a-… · r11a-….log
    tsc-summary.json · golden63-r15a.json · golden63-compare.json
    mutations-r15a.json · boundary-check.json · cleanup.json · pg-setup-report.json
    r15a-verify/ (post 6/6) · r15a-verify-prefix/ (pre 0/6)
    r14a-post/ · r14a-budget3-post/ · r13a-post/ · r12a-post/ · r11a-post/ · d10b-post/
  logs/  (mutations · tsc 4 · build api pre/post · initdb · setup_pg)
  scripts/ (r15a_verify.mjs · r15a_run.py · setup_pg.py · run_r15a_mutations.py · tsc4.sh ·
            golden63_*.{mjs,py} · r14a/r13a/r12a/r11a/d10b_verify.mjs · r1g_egress_guard.mjs)
```
