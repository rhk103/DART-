# 🛡️ D-03 P2-R16-A — 최대 합계 가지치기·확정 판정·비율 의미·혼합 산술·탐색 예산 교정 보고서

- 작성: 2027-01-01 00:35 (Asia/Seoul) · D-03 P2-R16-A (`PRODUCT-FINANCIAL`, `#181536` 승인: P2-R16 3트랙 병렬 → R16-G 통합·게시)
- 교정 대상: 외부 독립 감사 **`v8.46`** (`/workspace/downloads/d03-v846-audit-reply-20270101.txt`, 4,207줄, sha256 `0a79624e88a3d4ad555f5e22ebc679a7dc5b9a14def11d9ce4791b0d220f3507`)의 **`EXT-R15-01`(BLOCKER) · `EXT-R15-02~05`(MAJOR 4건)** — 원문 L765~1590 · L3838~3842 직접 정독
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `R15-G` 누적 패치(`/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch`, sha256 `06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4`) → 격리 기준 트리 **tree `47270803319b5a5cdd2db4f98a2edac759aa18a8`** 일치 확인(1,505파일, `shared.ts` `df9e909a…`)
- 격리 작업: `/workspace/.tmp/d03_r16a/dart` · 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, `127.0.0.1:55480`, role/db `r16a_test`, 45테이블) — 종료 후 **55480 FREE** · `postmaster.pid` 없음 · 임시 트리 삭제 완료
- 절대 경계 준수: `/workspace/dart` 무수정(HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` 작업 전후 동일) · `rhk103/dart` 쓰기 0 · `IAAS` 접촉 0 · GitHub 푸시/PR 0 · 운영 DB/텔레그램/AI 호출 0 · Node/HTTP 시험 전건 비루프백 egress 차단(`egressBlocked 0`)
- 산출물: `/workspace/downloads/d03-p2r16-a-product-financial-20270101/`

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | **`r16a-from-r15g.patch`** — 2파일(수정 1 + 신규 시험 1) · **59,258 B** · sha256 **`9b558366e6d424558a3bbfac6878452c9497fc71a351a76d7a95dea7f7860d33`** · 깨끗한 R15-G tree(`47270803…`)에 `git apply --check` rc 0 → 적용 tree `64f14524400ff3767cf0bda38ff7e7c264e79baa` = 후보 tree 동일(`results/patch-verification.json`) |
| 변경 파일 | `artifacts/api-server/src/routes/admin/shared.ts` (**+146 / −35**, 288,679 B, sha256 `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f`) · `artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs` (**신규 476줄**, 29,990 B, sha256 `adb080ffb3e0b2520869edc446beca45beb7a5a974b3cb7bdaf60e04037dd7de`, **F15-01~13**) · DDL/SQL 0 · UI 소스 0 |
| 격리 후보 | commit **`3c06f815cd39a3de9b52b443d7559a3405397637`** · **tree `64f14524400ff3767cf0bda38ff7e7c264e79baa`** · 추적파일 **1,506**(R15-G 1,505 + 신규 시험 1) · R15-G 대비 delta 2파일 |
| 신규 F15 단위 시험 | **수정 전 0/13 PASS(13 FAIL) → 수정 후 13/13 PASS** (`results/unit/f15-prefix-unit.log` · `results/unit/f15-post-unit.log`) — EXT-R15-01 반례 `F15-01`(교정 전 최대 180억·WITHIN → 교정 후 270억·POSSIBLE_EXCESS)·`F15-02`(감사 반례 그대로 최소 180억·최대 270억) |
| 신규 HTTP `r16a_verify` (실 PG18.7 55480) | **수정 전 1/7 (8/19 checks) → 수정 후 7/7 (19/19 checks)** — FIN-H21~H27(EXT-R15-01~05·512KB 상한 직전 최대 입력 4종+동시 5요청) |
| 예산 모드 HTTP | `r16a-budget3` **1/1 (3/3)** FIN-H28(교정 전 0/1·0/3: DEFINITE_EXCESS → 교정 후 UNKNOWN) · `r16a-budget4` **2/2 (3/3)** FIN-H29·H30(입증+PARTIAL 제한 판정: DEFINITE_EXCESS/WITHIN) |
| 기존 HTTP 회귀 (실 PG18.7 55480) | `r15a` **6/6 (15/15)** · `r14a` default **4/4 (12/12)** · `r14a` budget3 **1/1 (4/4)** · `r13a` **14/14 (26/26)** · `r12a` **17/17 (37/37)** · `r11a` **9/9 (19/19)** · `d10b` **18/18 (41/41)** — 전건 rc 0, `timedOut 0`, `portFree true` |
| 기존 단위 회귀 | F14 **18/18** · F13 **22/22** · F12 **19/19** · F11 **10/10** — 전부 PASS(F15 포함 82/82) |
| `tsc` 4종 | root `--build` · root `--noEmit` · api `--noEmit` · admin `--noEmit` **전부 rc 0, 로그 0B**(`results/tsc-summary.json`) |
| 골든63 | vs R15-G **63 docs · changedDocs 0 · changedFields 0**(`results/golden63-compare.json`) |
| 변이 시험 | **15건 중 14 KILLED · 1 SURVIVED(공개)** · 전건 원본 바이트 복원 동일(`allRestoredIdentical true`, `shared.ts` `035d7bab…`) — `results/mutations-r16a.json` |
| 경계·정리 | `/workspace/dart` 무변경 · 입력 sha 일치 · PG 55480 FREE · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r16a` 삭제 완료(`results/boundary-check.json` · `results/cleanup.json`) |

---

## 1. EXT-R15-01~05 교정 구현 (`shared.ts`)

| 지적 | 심각도 | 교정 구현 |
|---|---|---|
| **EXT-R15-01** 자유 배정 금액을 제외한 가지치기 상한으로 최대 과소 계산 | **BLOCKER** | `evaluateOwnershipInterpretationMaximum()`: 자유 배정 합계 `freeTotal` 은 모든 완성 경로에 동일하게 더해지는 **상수항**이므로, 탐색 중 비교 기준을 제약 단위 추가 금액만으로 통일했다. `holder: { best, bestConstrainedExtra, arithmeticFailure }` 로 바꾸고 ① 가지치기 `bound = safeAddAmount(runningExtra, suffixAmounts[index]); bound <= holder.bestConstrainedExtra` ② 완성 해석 갱신 `runningExtra > holder.bestConstrainedExtra` 일 때만 `total = safeAddAmount(runningExtra, freeTotal)` 을 `extraTotal` 로 기록. 상한 계산이 안 되면(=`null`) 가지치지 않는 기존 안전 규칙 유지. |
| **EXT-R15-02** 실행 가능성 미입증 상태의 강한 확정 판정 | MAJOR | `FinancialFeasibleMinProof` 에 **`feasibilityState`**(`PROVEN_FEASIBLE`/`PROVEN_INFEASIBLE`/`NOT_ESTABLISHED`) · **`optimizationState`**(`EXACT`/`PARTIAL`/`NOT_RUN`) 추가(경고 최상위·최대 증명에도 같은 값 결박). 판정 분기에서 `comparedMin > limit → DEFINITE_EXCESS` 와 `comparedMax <= limit → WITHIN` 을 **`feasibilityState === "PROVEN_FEASIBLE"`**(수용 해석 ≥ 1)일 때만 허용하고, 미입증(중단·미실행)은 `UNKNOWN(RANGE_UNCONFIRMED)` 로 강등. 전수 완료·수용 0건은 `PROVEN_INFEASIBLE` → 기존 `UNKNOWN(INCONSISTENT_OWNERSHIP_EVIDENCE)` 유지. |
| **EXT-R15-03** 완화 상한 비율을 실현 최대 비율처럼 표시 | MAJOR | 비율 필드를 의미별로 분리: **`feasibleMaximumRatioPercent`**(EXACT 이고 실현 최대 숫자일 때만, 아니면 `null`) · **`relaxedUpperBoundRatioPercent`**(별도 라벨 전용, UNCONFIRMED 이면 `null`). 기존 `possibleMaxRatioPercent` 는 값 계약(회귀 시험 ZK-02·ZK-03·ZK-04) 유지를 위해 보존하되 **`possibleMaxRatioPercentKind`**(`EXACT_FEASIBLE_MAXIMUM`/`RELAXED_UPPER_BOUND_ESTIMATE`/`null`)로 의미 종류를 명시. `describeFinancialRatioSemantics()` 는 RELAXED_UPPER_BOUND 에서 `실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 X%` 로 표기하고 `가능한 최대 비율` 로 부르지 않는다(EXACT 는 실현 최대만, UNCONFIRMED 는 숫자 억제, status 생략 시 legacy 계약 유지). |
| **EXT-R15-04** 혼합 산술 실패 해석의 최대 정확성·증명 불일치 | MAJOR | ① 최대 EXACT 채택 조건에 해석 열거·최소 평가 단계 산술 실패 수 `interpretation.arithmetic === 0` 을 추가(기존 `maxArithmetic === 0 && !maxUnavailable` 에 더해) — 먼저 제외된 해석이 더 큰 최대 후보일 수 있으면 최대 EXACT 금지·사유 `UNSAFE_INTEGER_SUM`. ② `FinancialFeasibleMaximumProof` 에 **`maximumSearchComplete`** · **`interpretationArithmeticUnrepresentable`**(=`interpretation.arithmetic`) 추가. ③ 안전 정수 보류 경고(`UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`)에서 외부 `feasibleMaximum:null` + `feasibleMaximumStatus` + 내부 `feasibleMaximumProof` 를 같은 **`UNCONFIRMED`·`feasibleMaximum:null`·사유 `UNSAFE_INTEGER_SUM`·`maximumSearchComplete:false`·빈 증거**로 정규화(교정 전 모순: 외부 null + 상태 EXACT + 내부 proof 9e15). 도달 경로 F15-13·FIN-H25 로 실측. |
| **EXT-R15-05** 전처리·후보 스캔 계산 비용과 탐색 예산 불완전 대응 | MAJOR | ① 중복 이름 신원 판별을 사전 계산 `jointNameFallbackCounts` Map 으로 교체(O(N²) filter 제거). ② 버킷별 배제 집합 재구성(O(B×K))을 선택 키→금액 Map(`selectedKeyAmounts`/`selectedByKey`) 직접 판정으로 제거(최소·최대 양쪽). ③ **후보 키 수에 비례한 예산 차감** — 최소 평가 전처리(`entry.possibleUnitKeys.length`), 최소 탐색 제약 스캔(`constraint.keys.length`)·하한 계산(`remaining.length`), 최대 평가 전처리(`entry.possibleUnitKeys.length`), 최대 탐색 후보 스캔(`entry.keys.length`)마다 `chargeOwnershipCoverWork()` 차감, 소진 시 `EXHAUSTED` → 상위 `CONSERVATIVE_ONLY` 안전 강등. ④ 최대 규모 입력 실측 F15-10·F15-11·FIN-H26·FIN-H27. |

### 안전성·호환성 판단
- **기존 회귀 계약 보존**: F14 18/18 · F13 22/22 · F12 19/19 · F11 10/10 · r15a/r14a(기본·budget3)/r13a/r12a/r11a/d10b HTTP 전건 PASS. `possibleMaxRatioPercent` legacy 값 유지 + `possibleMaxRatioPercentKind` 로 의미 분리. 경고 업무 신원(`identity`) 페이로드는 바꾸지 않아 기존 저장 확인서와의 신원 호환을 유지.
- **예산 차감 강화에도 정상 소규모 결과 불변**: F14-05 270억·F14-06/07/08 WITHIN/경계/DEFINITE_EXCESS·F14-11 예산 4 `searchSteps 5`·F13-11B 1,024 조합 EXACT 등 기존 계약 그대로(F15-12·기존 4시험 세트 PASS).
- **도달성**: EXT-R15-04 의 "외부 null + 상태 EXACT + 내부 숫자 proof" 모순은 행 합산 상한(jointMax)만 안전 정수 범위를 넘고 실현 최대는 안전 정수인 입력(같은 셀 3행 4.5e15, F15-13/FIN-H25 변형)에서 실제로 도달함을 확인·교정했다.

---

## 2. F15-01~13 반례 실측 (교정 전 FAIL → 교정 후 PASS)

`artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs` — **수정 전(R15-G `shared.ts`) 0/13 PASS · 수정 후 13/13 PASS**.

| ID | 반례 | 지적 | 교정 전 | 교정 후 확인 계약 |
|---|---|---|---|---:|
| F15-01 | **FIN-X15-01 독립 반례**: 제약 2행(90억×2, G1/G2) + 자유 행 90억, 조달 200억 | EXT-R15-01 | **FAIL**(최대 180억·WITHIN) | **PASS** — 실현 최소 90억·**실현 최대 270억 EXACT**·**POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)**·비율 135%·최대 증거 3단위(제약 G1·G2 90억 + 자유 가상 90억)·3행 배정·행 순서 반전 불변 |
| F15-02 | 제약 2행 90억 + 자유 40억+50억(상수 합 90억), 조달 200억 — 감사 반례의 최소 180억/최대 270억 구조 | EXT-R15-01 | FAIL(최대 180억) | PASS — 최소 180억·최대 270억·POSSIBLE_EXCESS·최대 증거 4단위(G1·G2·자유40·자유50)·4행 |
| F15-03 | F14-09 3버킷·2단위 불가능 입력 + 예산 1·3 (보수 하한 270억 > 조달 200억) | EXT-R15-02 | FAIL(예산 부족 → **DEFINITE_EXCESS**, 예산 충분 → UNKNOWN: 정보 감소인데 판정 강화) | PASS — 전수 `PROVEN_INFEASIBLE·UNKNOWN(INCONSISTENT_OWNERSHIP_EVIDENCE)` / 예산 1·3 `NOT_ESTABLISHED·NOT_RUN·UNKNOWN(RANGE_UNCONFIRMED)`·DEFINITE_EXCESS 부재 |
| F15-04 | legacyRows + 예산 4(수용 1·PARTIAL), 조달 60억/300억/100억 | EXT-R15-02 | FAIL | PASS — `PROVEN_FEASIBLE+PARTIAL` 에서 증명된 하한 70억 > 60억 → DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING), 완화 상한 180억 ≤ 300억 → WITHIN, 70 ≤ 100 < 180 → UNKNOWN |
| F15-05 | 200제약·400행 깊이 상한 중단(수용 0), 조달 100000억(완화 상한 36000억 이내) | EXT-R15-02 | FAIL(완화 상한만으로 **WITHIN**) | PASS — `NOT_ESTABLISHED·UNKNOWN(RANGE_UNCONFIRMED)`·`RELAXED_UPPER_BOUND` |
| F15-06 | RELAXED_UPPER_BOUND 비율 표기(조달 100000억, 완화 36000억=36%) | EXT-R15-03 | FAIL(`가능한 최대 비율 36.0%`) | PASS — `feasibleMaximumRatioPercent null`·`possibleMaxRatioPercent 36`·`Kind RELAXED_UPPER_BOUND_ESTIMATE`·`relaxedUpperBoundRatioPercent 36`·`실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 36.0%`·`· 가능한 최대 비율` 부재 |
| F15-07 | pairwise EXACT(실현 270억·완화 540억·조달 120억) | EXT-R15-03 | FAIL(신규 의미 필드 부재) | PASS — 실현 최대 비율 225%·완화 비율 450% 필드 분리, 문구는 `· 가능한 최대 비율 225.0%` 만·450.0% 부재, 서술기·금액 문구 결박 일치 |
| F15-08 | 3버킷 불가능(UNCONFIRMED) | EXT-R15-03 | FAIL | PASS — 실현 최대 비율·완화 상한 비율 모두 null, `행 합산 상한(완화) 비율`·540억 숫자 억제 |
| F15-09 | 혼합 산술 실패: 충돌 G{4.5e15, 5e15} + 확정 A 4.5e15 (수용 1·산술 제외 1) | EXT-R15-04 | FAIL(최대 상태 EXACT + proof 숫자 9e15, 외부 null 모순) | PASS — `interpretationArithmeticUnrepresentable 1`·`maximumSearchComplete false`·최대 `UNCONFIRMED·null·UNSAFE_INTEGER_SUM`·빈 증거·외부/내부 상태 일치 |
| F15-10 | 밀집 후보 100키×100행: 예산 150/260/600·기본 400,000 | EXT-R15-05 | FAIL(키 스캔 비용 미차감 → 예산 600에서 수용 1) | PASS — 예산 150→151단계·260→261·**600→601단계 수용 0**(전처리 키 스캔이 예산 소진)·`NOT_ESTABLISHED`·기본 예산은 `CONSERVATIVE_ONLY·SEARCH_BUDGET_EXCEEDED·400001단계·수용 1·PROVEN_FEASIBLE/PARTIAL`·`RELAXED_UPPER_BOUND`·WITHIN·응답 <10s |
| F15-11 | 최대 규모 합성 입력 ≈3,000행(≈216KB): 서로 다른 이름 자유 행 / 같은 이름 키 없는 행 | EXT-R15-05 | FAIL | PASS — 서로 다른 이름 3,000행 `EXACT` 최소 90억·최대 270,000억·9,001단계(예산 내 완료), 같은 이름 3,000행 `AMBIGUOUS_ROW_IDENTITY`(배정 증거 금지·UNKNOWN), 지연 <10s |
| F15-12 | 정상 소규모 보존(F14-05·F13-16·F14-12) | 회귀 | FAIL(신규 상태 필드) | PASS — 180~270억·270억 EXACT·DEFINITE/POSSIBLE/WITHIN·예산 변경 후 재계산 회복 |
| F15-13 | **행 합산 상한만 산술 불가·실현 최대는 안전 정수**: 같은 셀 3행 4.5e15 (jointMax 13.5e15, 실현 최대 9e15) | EXT-R15-04 도달 경로 | FAIL(외부 null + 상태 **EXACT** + proof **9e15**) | PASS — `PROVEN_FEASIBLE`·`UNCONFIRMED·null·UNSAFE_INTEGER_SUM`·`maximumSearchComplete false`·`interpretationArithmeticUnrepresentable 0`(산술 실패 없이 상한만 불가한 경로)·빈 증거·`UNKNOWN(RANGE_UNCONFIRMED)` |

> 참고: 감사 §7.4 의 단순화 반례는 두 제약 행을 서로 다른 단위로 배정해 최소 180억을 전제했으나, 제품 최소 계약(F13-05: 같은 금액·같은 후보 집합 반복 행은 한 단위로 처리)에서는 같은 금액 행이 한 단위에 흡수되어 최소 90억이 된다. F15-01 은 제품 계약 그대로의 반례(교정 전 최대 180억·WITHIN → 교정 후 270억·POSSIBLE_EXCESS), F15-02 는 자유 행을 40억+50억으로 나누어 감사의 수치(최소 180억·최대 270억)를 공개 API 입력으로 그대로 재현한다.

### HTTP 반례 (`r16a_verify`, 실 PG18.7 55480)

- **수정 전(R15-G dist)**: **1/7 PASS · 8/19 checks** (`results/r16a-verify-prefix/r16a-verify.json`, exitCode 1) — FIN-H21~H26 0/6, FIN-H27 만 통과(부하·500 없음 인프라 계약은 기교정과 무관하게 baseline 도 통과). 핵심 prefix 실측: FIN-H21 `max 180억·WITHIN` / FIN-H22 `max 180억` / FIN-H23 `WITHIN(RELAXED…)·가능한 최대 비율 36.0%` / FIN-H24 신규 필드 부재 / FIN-H25 `maxSt EXACT·maxProof 9e15` 모순 / FIN-H26 수용 1건.
- **수정 후**: **7/7 PASS · 19/19 checks** (`results/r16a-verify/r16a-verify.json`, exitCode 0)

| HTTP 케이스 | 대상 | 수정 전 | 수정 후 |
|---|---|---:|---:|
| FIN-H21 | F15-01 FIN-X15-01: 최소 90억·최대 270억 EXACT·POSSIBLE_EXCESS·최대 증거 3단위·비율 135%·detail/error 문구 일치 | FAIL | **PASS** |
| FIN-H22 | F15-02 자유 40+50억: 최소 180억·최대 270억·POSSIBLE_EXCESS·최대 4단위·4행 | FAIL | **PASS** |
| FIN-H23 | F15-05·06 깊이 상한 중단: accepted 0·NOT_ESTABLISHED·UNKNOWN·RELAXED 비율 36% 분리·`· 가능한 최대 비율` 부재 | FAIL | **PASS** |
| FIN-H24 | F14-05 정상 소규모 보존: 180~270억·DEFINITE_EXCESS·실현 225%/완화 450% 분리·문구 225.0%만 | FAIL | **PASS** |
| FIN-H25 | F15-09 혼합 산술 실패: 해석 산술 실패 1 보존·외부/내부 UNCONFIRMED·`maximumSearchComplete false`·빈 증거 | FAIL | **PASS** |
| FIN-H26 | F15-10 밀집 100키×100행: CONSERVATIVE_ONLY·400001단계·수용 1·PROVEN_FEASIBLE/PARTIAL·RELAXED·WITHIN·27ms | FAIL | **PASS** |
| FIN-H27 | 512KB 상한 직전 최대 입력 4종 + 동시 5요청 — 전건 500 없음·지연 실측·정상 소규모 보존 | PASS | **PASS** |

**FIN-H27 최대 입력 실측(UTF-8 본문 바이트, 512KB=524,288B 상한 직전)**

| 입력 형태 | 행 수 | 본문 | 응답 | 지연 |
|---|---:|---:|---|---:|
| (a) 행 수 최대형(개별 행) | 5,200 | 507,828 B (495.9KB) | 200 | 334 ms |
| (b) 후보 집합 밀집형(1200키×1200행) | 1,200 | 507,115 B (495.2KB) | 400 · CONSERVATIVE_ONLY(RECURSION_DEPTH_EXCEEDED) | 210 ms |
| (c) 서로 다른 금액 버킷 600종(1,200행) | 1,200 | 507,205 B (495.3KB) | 400 · CONSERVATIVE_ONLY(INCONSISTENT_EVIDENCE) | 40 ms |
| (d) 중복 이름 최대형(1,000행) | 1,000 | 507,436 B (495.5KB) | 400 · 라우트 업무 신원 중복 거부(DUPLICATE_ARRAY_IDENTITY) | 14 ms |
| 동시 5요청(밀집형+정상 pairwise 혼합) | — | — | 전건 400 · 500 0건 | 최대 60 ms · 총 38 ms |

- 동시 요청 중 정상 pairwise 응답도 최소 180억·실현 최대 270억 EXACT·DEFINITE_EXCESS 로 보존 확인.

### 예산 모드 HTTP (`r16a_budget_verify`, 서버 환경변수 `DART_OWNERSHIP_COVER_SEARCH_BUDGET`)

| 태그 | 예산 | 케이스 | 수정 전 | 수정 후 |
|---|---:|---|---:|---:|
| `r16a-budget3` | 3 | FIN-H28: 3버킷 불가능 입력, 조달 200억 — 보수 하한 270억 > 200억이지만 | 0/1 (0/3): DEFINITE_EXCESS·`가능한 최대 비율 270.0%` | **PASS (3/3)**: CONSERVATIVE_ONLY·searchBudget 3/steps 4·accepted 0·NOT_ESTABLISHED/NOT_RUN·**UNKNOWN(RANGE_UNCONFIRMED)**·DEFINITE_EXCESS 부재·실현 최대 비율 null·완화 비율 270% 별도 라벨 |
| `r16a-budget4` | 4 | FIN-H29·H30: legacyRows, 조달 60억/300억 | 미실행(기본 dist 로직상 동일 결함 없음) | **PASS (2/2, 3/3)**: PROVEN_FEASIBLE/PARTIAL·DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING)·WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING) |

---

## 3. 회귀·정적 검증

### 3.1 기존 HTTP 회귀 (실 PG18.7 `127.0.0.1:55480`, role/db `r16a_test`, 45테이블)
| 태그 | 스크립트 | 결과 | exitCode | 포트 |
|---|---|---|---:|---|
| `r15a-post` | `r15a_verify.mjs` | 6/6 (15/15) | 0 | stop rc 0 · FREE |
| `r14a-post` | `r14a_verify.mjs` default | 4/4 (12/12) | 0 | stop rc 0 · FREE |
| `r14a-budget3-post` | `r14a_verify.mjs` budget3 | 1/1 (4/4) | 0 | stop rc 0 · FREE |
| `r13a-post` | `r13a_verify.mjs` | 14/14 (26/26) | 0 | stop rc 0 · FREE |
| `r12a-post` | `r12a_verify.mjs` | 17/17 (37/37) | 0 | stop rc 0 · FREE |
| `r11a-post` | `r11a_verify.mjs` | 9/9 (19/19) | 0 | stop rc 0 · FREE |
| `d10b-post` | `d10b_verify.mjs` | 18/18 (41/41) | 0 | stop rc 0 · FREE |

### 3.2 단위 회귀 (`results/unit/`)
F15 **13/13** · F14 **18/18** · F13 **22/22** · F12 **19/19** · F11 **10/10** — 전부 PASS(합 82/82).

### 3.3 정적·골든·변이
- `tsc` 4종: `results/tsc-summary.json` — root-build rc 0 / root-noemit rc 0 / api-noemit rc 0 / admin-noemit rc 0 (각 로그 0B).
- 골든63: `results/golden63-r16a.json` · `results/golden63-compare.json` — vs R15-G `docs 63` · **`changedDocs 0` · `changedFields 0`** · extra/missing 0.
- 변이 `MUT-R16A-01~15` (`results/mutations-r16a.json` · `logs/mutations-r16a.log`): **15건 중 14 KILLED**, 전건 원본 복원 동일(`allRestoredIdentical true`).
  - KILLED 14: EXT-R15-01 회귀 3(01~03) · EXT-R15-02 회귀 3(04~06) · EXT-R15-03 회귀 4(07~09·14) · EXT-R15-04 회귀 3(10·11·13) · EXT-R15-05 회귀 1(12, 해석 전처리 후보 키 스캔 차감 제거 → 예산 600에서 수용 1 누출).
  - **생존 1건 공개**: `MUT-R16A-15`(중복 이름 Map 사전계산 판정 임계값 무력화) — 같은 키 없는 중복 이름 행은 `rowRef`(`name:…`) 동일 → `unresolvedRefCounts > 1` 검사가 동일 결과를 계속 강제(이중 방어). Map 은 O(N²) filter 제거 목적의 성능 개선이며 판정 단일 의존이 아니다.

---

## 4. 투명 고지·한계

1. **전체 `node --test`(229파일) 전수 재실행은 하지 않았다**: 이번 라운드 범위대로 신규 F15 13건 + 금융 소유권/금액 단위 회귀 4파일(F14·F13·F12·F11) + HTTP 7종(r16a_verify·r16a-budget3/4·r15a·r14a default/budget3·r13a·r12a·r11a·d10b) + 골든63 + tsc4 + 변이 15건을 실행했다. 변경 파일은 `shared.ts` 1개 소스와 신규 시험 1개뿐이다. 전체 229파일·DB54 51파일 재실행은 R16-G 통합 라운드 몫으로 남긴다.
2. **관리자 production 빌드(`vite build`) 미실행**: UI 소스 무변경, admin `tsc --noEmit` rc 0. API `build.mjs` 는 prefix(R15-G `shared.ts`)·post(최종 후보, 스탬프 `commit=3c06f81`) 각각 빌드해 HTTP 실측에 사용.
3. **EXT-R15-05 ④ 조합 열거 노드 자체의 추가 차감은 미도입**: 충돌 단위 조합 열거는 기존 조합 상한 1,024 로 유계이며, 각 해석 평가마다 `selectedUnits.length + entries` 와 후보 키 스캔 비용이 예산에서 차감된다. 감사 권고 3종(중복 신원 Map·후보 키 수 비례 차감·최대 입력 실측)은 모두 반영했다. 최대 입력 실측은 512KB 상한 직전 4종(495KB대) + 동시 5요청으로 수행했고, 최악 계산량의 수학적 상한 증명은 아니다.
4. **`MUT-R16A-15` 생존 공개**: 중복 이름 Map 판정은 `unresolvedRefCounts` 와 이중 방어(위 §3.3).
5. **FIN-H27 (d) 중복 이름 최대형은 라우트 선단 거부**: 같은 이름·키 없는 행 1,000개(495.5KB)는 정정 이력의 업무 신원 배열 병합 검사에서 `400 DUPLICATE_ARRAY_IDENTITY` 로 먼저 거부된다(500 아님, 14ms). 소유권 평가 내부의 `AMBIGUOUS_ROW_IDENTITY` 경로는 단위 F15-11(같은 이름 3,000행)에서 검증했다.
6. **FIN-H27 prefix 통과 1건**: 최대 입력 부하·500 없음·동시 요청 지연·정상 소규모 보존은 기교정과 무관한 인프라 계약이라 baseline 에서도 통과한다. r16a 고유 6개 케이스(FIN-H21~H26)는 prefix 0/6 → post 6/6.
7. **`possibleMaxRatioPercent` legacy 필드**: ZK-02·ZK-03·ZK-04·FIN-H11·H13 등 기존 계약이 필드값을 고정하므로 값을 유지하고 `possibleMaxRatioPercentKind`·`feasibleMaximumRatioPercent`·`relaxedUpperBoundRatioPercent` 로 의미를 분리했다. RELAXED_UPPER_BOUND 의 legacy `possibleMaxRatioPercent` 는 완화 상한 비율(예: 36)이며 종류 표지가 `RELAXED_UPPER_BOUND_ESTIMATE` 이고, 서술기 문구·`feasibleMaximumRatioPercent` 는 실현 최대 미확정(null)을 유지한다.
8. **최소 정확성과 산술 실패 해석**: EXT-R15-04 교정은 감사 지적대로 **최대** 정확성(최대 EXACT 금지 조건·증명 일치)에 적용했다. 최소 평가에서 산술 실패 해석이 제외되는 기존 최소 계약은 바꾸지 않았다(F15-09: accepted 1·arithmetic 1 에서 최소 EXACT 유지, 최대는 UNCONFIRMED).
9. **격리 경로·PG**: 셸 호출마다 초기화되는 `/tmp` 대신 `/workspace/.tmp/d03_r16a` 사용, 완료 후 삭제. PG 18.7 은 PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개(`results/pg-setup-report.json`), `initdb` 로그 `logs/initdb-r16a.log`, 실서버 `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)`.
10. **F15 prefix 로그**: 최종 시험 파일(13건) 기준 prefix 0/13 FAIL 로그(`results/unit/f15-prefix-unit.log`)를 남겼다. prefix HTTP 는 최종 스크립트로 `r16a-verify-prefix`·`r16a-budget3-prefix` 만 재실행했다(budget4 는 post 만).

---

## 5. 산출물 목록

```text
downloads/d03-p2r16-a-product-financial-20270101/
  00-R16A-REPORT.md                         (본 보고서)
  r16a-from-r15g.patch                      (2파일 · 59,258 B · 9b558366…)
  SHA256SUMS.txt                            (자기 제외 전수, sha256sum -c OK)
  results/
    patch-verification.json · boundary-check.json · cleanup.json · pg-setup-report.json
    tsc-summary.json · golden63-r16a.json · golden63-compare.json · mutations-r16a.json
    unit/ (f15-prefix-unit.log · f15-post-unit.log · f14/f13/f12/f11 로그)
    r16a-verify/ (post 7/7) · r16a-verify-prefix/ (pre 1/7)
    r16a-budget3/ (post 1/1) · r16a-budget3-prefix/ (pre 0/1) · r16a-budget4/ (post 2/2)
    r15a-post/ · r14a-post/ · r14a-budget3-post/ · r13a-post/ · r12a-post/ · r11a-post/ · d10b-post/
  logs/   (build-api prefix/post · setup_pg · initdb-r16a · init-pg · mutations-r16a · tsc 4 ·
           run-r16a-verify[-prefix] · run-r16a-budget3[-prefix] · run-r16a-budget4 · run-*-post · prefix-probe.txt)
  scripts/ (r16a_run.py · r16a_verify.mjs · r16a_budget_verify.mjs · r15a/r14a/r13a/r12a/r11a/d10b_verify.mjs ·
            r1g_egress_guard.mjs · setup_pg.py · run_r16a_mutations.py · golden63_hashes.mjs · tsc4.sh)
```
