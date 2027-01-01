# DART-FV-02.1 격리 보강 요약 — 상위 게이트·실행 신원·변이 분리·음성 대조 M29~M56 (R16-G 기준선 보존)

- **트랙**: `DART-FV-02.1` (외부 독립 기술감사 **`DART-FV-02-EXT-AUDIT-001` `v8.48-FV02-AUDIT`** 권고 후속 — `EXT-FV02-01~08` 교정 + `FV-M29~FV-M56` 음성 대조 28건)
- **게시 폴더**: `rhk103/DART-` / `dart-fv-02-1-r16g-hardening-20270101/`
- **승인**: `#182411` — Option ① (`DART-FV-02.1` 바로 착수, 완료 시 `rhk103/DART-` 자동 게시)
- **분류·경계**: `d03_fv_only: true` · `iaas_mixed: false` · `approval_issued: false` · `product_integration_approved: false` · `operationalCutoverReady: false`
- **무접촉 경계**: 제품 저장소(`/workspace/dart`, `rhk103/dart`), 제품 의존성·lockfile·CI, 운영 DB, `IAAS` 무접촉. **`FV-01`(`f9ceccbf…`) · `FV-02`(`6c7ec6a5…`) · R16-G 기준선 원본 무수정 보존** — 이 패키지는 별도 격리 폴더에서 FV-02 검증기·게이트만 보강한 판본이며, 속성 정의(`lib_fv02_*.mjs`)와 평가 번들은 FV-02 원본과 바이트 동일하다.

> **핵심 결론**: 감사가 지적한 검증기 MAJOR 5건(`EXT-FV02-01~05`)·MODERATE 3건(`EXT-FV02-06~08`)을 전부 교정하고, 감사 §12.2의 추가 음성 대조 **`FV-M29~FV-M56` 28건을 전부 기대 판정대로 검출**(28/28, 대부분은 실제 최종 집계기 `evaluateFinalGate` 경로에서)했다. 기존 `FV-M01~M28`은 새 분류 계약(기준선 통과·목표 속성 검출·검증기 예외 분리)으로 재실행해 28/28 KILLED, `FV02-P01~P24`·ENUM-A/B·Z3·회귀도 FV-02와 동일 수치로 재현됐다. **최종 게이트 `overallStatus: PASS`(10/10 파트)**, R16-G에서 새 제품 수치·판정 결함은 발견되지 않았다(사전 정의 유한 공간의 반례 부재이며 전칭 증명이 아니다).

---

## 1. 기준선과 단일 실행 신원 (EXT-FV02-04)

| 항목 | 값 | 확인 |
|---|---|---|
| 감사 원문 | `dart-fv-02-audit-reply-20270101.txt`, 2,016줄 | sha256 `652347d57be4408a0db0fd6489cc70c926b5364afcd39d81d342c3c8adc3fab0` 일치 |
| 대상 외부 감사 | `DART-FV-02-EXT-AUDIT-001` `v8.48-FV02-AUDIT` · 대상 커밋 `6c7ec6a5635e992518bd144f7b992dacbf4e3552` · 폴더 `dart-fv-02-r16g-pilot-20270101` | 보존(무수정) |
| 후보(제품) HEAD | `2d06f5234018261301610ca72474a69fda299223` | `verify_fingerprints_fv021` PASS (tracked/staged clean) |
| **R16-G 후보 tree** | `64f14524400ff3767cf0bda38ff7e7c264e79baa` | 계약 고정값과 일치 |
| R16-G `shared.ts` | sha256 `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f` | 일치 |
| R16-G 평가 번들 `build/shared_r16g.mjs` | sha256 `b8d3a126e7692a4836f67ba3d7d340b6d6de5a6322d9c0497cd2ebc45ce8c60b` | FV-02 실제 번들과 동일(재빌드 없음, lab 재사용) |
| R15-G 회귀 대조군 | tree `47270803319b5a5cdd2db4f98a2edac759aa18a8` · 번들 `18fe6b0a22310d5a089e1c1ac89e30b6c5b91b2ef28a81a58b2daba5b152af21` | 일치 |
| 검증 계약 | `scripts/contract_fv021.json` (실행 전 동결) | sha256 `fcdeac2bc74efb6e8b4dfe48ea0ae1bca4e519c2cb1b07e7c02617ab374816fc` |
| **runId** | `FV021-20270101T031321Z` | 모든 결과 파일 `runIdentity.runId` 동일 |
| 입력 코퍼스 지문 | `25e4dd3814f8f34d4e12c7012612a59785c0e7bde3e90e26b7c37db2f4dbd03e` | Z3 케이스 파일 sha `ecbc0e0a…` + 속성 시드·ENUM 공간·변이/음성 대조 계약 결박 |
| 검증기 판본 | `FV-02.1-r1` | 모든 결과 파일 `runIdentity.verifierRevision` |

- **단일 실행 식별 계약**: 각 결과 파일(`fingerprints · z3 · properties · exhaustive · regressions · mutations · negativeControls · new01 · safetyScan`)이 `runIdentity = {runId, candidateTree, sourceSha256, bundleSha256, verifierRevision, contractSha256, inputCorpusSha256, startedAt, finishedAt}` 를 싣고, 최종 집계기가 `runRecord(results/run_identity.json)`·계약과 전 필드를 대조한다. 하나라도 어긋나면 **BLOCKED**(음성 대조 `FV-M51`·`FV-M52`로 실제 차단 확인). 이로써 "이전 실행 결과 파일 + 새 지문 검사 + 다른 실행의 변이 결과" 혼합은 구조적으로 차단된다.
- **기대 실행량 사전 고정**: 속성 요청 실행량 1,200회·시드 20270101, ENUM 공간(n=2,3,4 · 행당 24상태 · 각 576/13,824/331,776건), Z3 355건, 필수 변이 M01~M28, 음성 대조 M29~M56 목록을 **계약 파일**에서만 읽는다. 결과 파일의 `runsPerProperty` 같은 자기 보고값은 기대값으로 쓰지 않는다(`FV-M53`로 차단 확인).

---

## 2. 최종 게이트 결과 (`results/gate_summary_fv021.json`)

| 파트 | 상태 | 판정 근거(독립 재판정) |
|---|---|---|
| identity | **PASS** | 9개 결과 파일 `runIdentity` ↔ `runRecord` ↔ 계약 전 필드 일치 |
| fingerprints | **PASS** | 실제 SHA값 ↔ 기대값 ↔ 계약 대상 직접 대조, 불일치 0 |
| z3 | **PASS** | 355건 개별 결과에서 재집계: feasible 342·infeasible 13·unknown 0 · 개별 problems 0 · Z3↔오라클 케이스별 재확인 · `PYTHON_DERIVED_MODEL` |
| properties | **PASS** | P01~P24 전수·유일성·결정적 세부 시험 ID·필수 수치 필드·합계 관계·실행량 계약 일치 재검증 |
| exhaustive | **PASS** | ENUM-A/B 필수 전체 공간(n=2,3,4) 완료·파티션·증거검사=2×feasible·경계/비율 관계식·불일치 0 재검증 |
| regressions | **PASS** | 필수 회귀 6건·RP 재현 2건(`EXPECTED_FAILURE_VERIFIED`)·R15-G 완전열거 11,764건 검출 유지 재검증 |
| mutations | **PASS** | M01~M28 각 1회·분류를 상세 증거에서 재계산·전건 KILLED·목표 속성 검출 확인 |
| negativeControls | **PASS** | M29~M56 각 1회·기대 판정=실제 판정·증거 존재·28/28 검출 |
| new01 | **PASS** | 순서 의존 재현·업무값 동일·소스 스캔 827파일/35일치/DB 스키마 0 |
| safetyScan | **PASS** | 민감정보 패턴 0건(`PASS_0_HITS`, benign 19건 분류 근거 기록) |

**`overallStatus: PASS` · 실패 파트 0 · `RUN_ALL_OVERALL_RC=0`** (전체 파이프라인 13단계 전부 rc=0, 106초).

---

## 3. `EXT-FV02-01~08` 교정 매핑

| 감사 지적 | 교정 구현 (FV-02.1) | 검증 증거 |
|---|---|---|
| **EXT-FV02-01** 필수 속성 목록·ID 유일성·전수성 미검사 | `gate_fv021.checkPropertyInventory` + `contract_fv021.json.propertySuite.requiredOrder`(P01~P24)·`deterministic`(P18 6·P22 11·P23 3·P24 7 세부 시험 ID)·`generatedKind`·`cleanControlsMin(P13=400)`. `run_properties_fv021`가 결정적 속성의 세부 시험 ID를 `subcases`로 고정 기록 | `FV-M29`(P14 삭제→INCOMPLETE) · `FV-M30`(P01 중복 위장→INCOMPLETE) · `FV-M31`(미등록 P99→ERROR) · `FV-M37`(P22 depth.129 삭제→INCOMPLETE) |
| **EXT-FV02-02** 필수 수치 필드 누락·NaN/음수·비정상 수량의 성공 처리 | `gate_fv021.requireNonNegativeInt`(참조 구현): `Object.hasOwn` 누락→INCOMPLETE, safe integer·≥0 위반→ERROR. `validatePropertyCounts`: `generated=applicable+skipped`, `asserted≥applicable`, `failed=0`, `applicable=0` 공허 통과 금지, 합계 재집계 대조. `evaluateZ3Gate`: 필수 요약 필드 존재·정수·관계식·개별 결과 배열 재집계 | `FV-M32`(failed 누락→INCOMPLETE) · `FV-M33`(applicable 누락→INCOMPLETE) · `FV-M34`(failed=-1→ERROR) · `FV-M35`(failed="0"→ERROR) · `FV-M36`(generated≠applicable+skipped→FAIL) · `FV-M38`(Z3 unknownCases 제거→INCOMPLETE) · `FV-M39`(Z3 합계≠배열→FAIL) · `FV-M40`(개별 problems 있는데 집계 0→FAIL) |
| **EXT-FV02-03** 최종 집계기가 하위 PASS 문자열을 신뢰 | `make_gate_summary_fv021`은 `gate_fv021.evaluateFinalGate`가 재계산한 파트 상태만 사용. `evaluateExhaustiveGate`: 필수 공간 2/3/4 정확히 존재·`cases=24^n`·파티션·`witnessChecks=2×feasible`·`boundaryEvaluations=6F+I−3×rangeCollapsed`·`ratioFieldComparisons=2×ratioEvaluatedCases`를 숫자에서 재계산. `evaluateMutationsGate`: 변이 ID별 상세(분류·호출·오류·위반)에서 분류·사망 수 재생성. `evaluateRegressionsGate`: 필수 회귀·재현·R15-G 공간별 재집계(11,764) | `FV-M41`(ENUM-A n=4 누락→INCOMPLETE) · `FV-M42`(ENUM-B 누락→INCOMPLETE) · `FV-M43`(mismatches=1·status PASS→FAIL) · `FV-M44`(M01 생존·상위 PASS→FAIL) · `FV-M45`(M02 삭제+M01 중복→INCOMPLETE) |
| **EXT-FV02-04** 실행 신원·기대 실행량·지문 결박이 최종 판정까지 미관통 | `lib_fv021_contract.mjs`의 `runIdentity`/`runRecord`(위 §1), `init_run_fv021` 발급. 속성 게이트는 `bundleShaVerified`를 리터럴 true가 아니라 **신원 판정 결과 + 결과 파일 bundleSha256**에서 파생. 요청 실행량은 계약값 고정. `verifyRunIdentity`가 9개 파일 전부 대조, 불일치→BLOCKED | `FV-M51`(다른 실행 runId 혼입→BLOCKED) · `FV-M52`(결과 파일 내 bundleSha256 교체→BLOCKED) · `FV-M53`(요청 실행량 100으로 축소 기록→INCOMPLETE) |
| **EXT-FV02-05** 목표 결함 검출과 검증기 자체 예외 미분리 | `gate_fv021.classifyMutant`(감사 §7 참조 구현 그대로): `INVALID_BASELINE`·`MUTATOR_ERROR`·`VERIFIER_ERROR`·`NOT_EXERCISED`·`KILLED`(허용 목표 속성·위반 코드 검출 시에만)·`SURVIVED`. `run_mutations_fv021`은 실행 전 기준선 셀 검사를 먼저 수행하고, 변이 생성기 예외와 `def.run` 예외를 각각 분리 집계(예외는 KILLED 금지). `PRIMARY` 목표 속성 검출이 KILLED의 필수 조건 | `FV-M46`(무관 속성만 실패→SURVIVED) · `FV-M47`(검증기 TypeError→VERIFIER_ERROR) · `FV-M48`(생성기 예외→MUTATOR_ERROR) · `FV-M49`(미적용→NOT_EXERCISED) · `FV-M50`(원본 실패→INVALID_BASELINE) + 각 오분류 주장을 실제 mutations 결과에 주입 시 최종 게이트 FAIL |
| **EXT-FV02-06** ENUM-B 산술 표현 불가·실현 불가능 동일 경로 | `gate_fv021.classifyEnumBBranch({jointFeasible, totalsSafe})`: `PROVEN_INFEASIBLE` / `ARITHMETIC_UNREPRESENTABLE` / `EXACT_FUNDING_COMPARISON` 3분기. `run_exhaustive_fv021`은 세 경로를 분리 평가하고 산술 불가를 PROVEN_INFEASIBLE로 판정 시 `arithmeticMisclassifiedAsInfeasible` 증가(게이트 FAIL). 현 유한 공간 산술 불가 0건(직접 실측) | `FV-M54`: 실현 가능·산술 불가 입력 → `ARITHMETIC_UNREPRESENTABLE`(INFEASIBLE 오분류 금지), 최종 게이트 카운터 주입 시 FAIL |
| **EXT-FV02-07** 변이 문맥 수와 처리 호출 수 혼재 | `run_mutations_fv021` 각 변이에 `uniqueCorpusInputs`(20) · `uniqueFundingContexts`(161) · `uniqueMutatedContexts` · `mutationApplicationCalls` · `propertyEvaluations` · `uniqueDetectedContexts` · `baselineFailedCellsExcluded` 분리 기록 | `results/mutations_fv021.json` (`counters` 객체) |
| **EXT-FV02-08** 자원 측정 대상 구분 부족 | `make_gate_summary_fv021.resources`: `summaryProcessRssBytes`(최종 집계기 프로세스만) / `peakRssBytesByStage`(단계 프로세스가 보고한 `process.resourceUsage().maxRSS`; z3는 `getrusage.ru_maxrss`) / `wholeRunElapsedMsFromRunIdentity` / `labDiskBytes` / `packageBytes` / `diskFreeBytesBefore·After` / `peakTemporaryDiskBytes: null` + `notMeasuredReason`(연속 샘플링 안 함을 명시). 모든 지표에 측정 대상 문구 병기 | `results/gate_summary_fv021.json.resources` |

추가로 감사 §4.3이 요청한 **비율 검증 실제 적용 건수**를 원시 카운터로 직접 기록했다: `ratioEvaluatedCases = 1,722,531`, `ratioFieldComparisons = 3,445,062` (FV-02 감사 추정치와 정확히 일치). `rangeCollapsedFeasibleCases = 45,837`도 실측해 경계 평가 수 관계식이 항등적으로 성립함을 증명했다.

---

## 4. FV02-P01~P24 결과 (FV-02와 동일 — 기대 완화 없음)

fast-check 5.0.1(동봉 vendor) · 시드 20270101 · 속성당 1,200 생성 + 결정적 경계 스위트.

| ID | generated | applicable | asserted | skipped | failed |
|---|---:|---:|---:|---:|---:|
| FV02-P01 | 1,200 | 1,184 | 1,184 | 16 | 0 |
| FV02-P02 | 1,200 | 1,200 | 1,200 | 0 | 0 |
| FV02-P03 | 1,200 | 1,178 | 2,356 | 22 | 0 |
| FV02-P04 | 1,200 | 1,191 | 2,382 | 9 | 0 |
| FV02-P05 | 1,200 | 847 | 847 | 353 | 0 |
| FV02-P06 | 1,200 | 744 | 4,464 | 456 | 0 |
| FV02-P07 | 1,200 | 808 | 1,616 | 392 | 0 |
| FV02-P08 | 1,200 | 818 | 1,636 | 382 | 0 |
| FV02-P09 | 1,200 | 826 | 1,652 | 374 | 0 |
| FV02-P10 | 1,200 | 1,135 | 5,289 | 65 | 0 |
| FV02-P11 | 1,200 | 829 | 8,210 | 371 | 0 |
| FV02-P12 | 1,200 | 1,200 | 1,265 | 0 | 0 |
| FV02-P13 | 1,200 | 1,200 | 1,200 | 0 | 0 (정상 대조군 400) |
| FV02-P14 | 1,200 | 1,123 | 3,570 | 77 | 0 |
| FV02-P15 | 1,200 | 1,097 | 2,194 | 103 | 0 |
| FV02-P16 | 1,200 | 1,046 | 4,335 | 154 | 0 |
| FV02-P17 | 1,200 | 857 | 2,571 | 343 | 0 |
| FV02-P18 (결정적 6) | 6 | 6 | 6 | 0 | 0 |
| FV02-P19 | 1,200 | 1,113 | 4,728 | 87 | 0 |
| FV02-P20 | 1,200 | 1,200 | 2,400 | 0 | 0 |
| FV02-P21 | 1,200 | 1,200 | 26,400 | 0 | 0 |
| FV02-P22 (결정적 11) | 11 | 11 | 11 | 0 | 0 |
| FV02-P23 (결정적 3) | 3 | 3 | 3 | 0 | 0 |
| FV02-P24 (결정적 7) | 7 | 7 | 7 | 0 | 0 |
| **합계** | **24,027** | **20,823** | **79,526** | **3,204** | **0** |

- **P18 세부 시험 ID(고정 기록)**: `dupkey-conflict-rows`, `dupname-conflict-rows`, `dupkey-proven-same-amount`, `dupkey-proven-diff-amount`, `dupkey-individual`, `dupname-conflict-rows-3`.
- **P22 세부 ID**: `budget.base.complete`, `budget.N-1`, `budget.N`, `budget.N+1`, `cap.399999`, `cap.400000`, `cap.400001`, `cap.500000`, `depth.127`, `depth.128`, `depth.129`(수치 N=7·cap·depth 값은 detail에 보존).
- **P23**: `comb.1023`, `comb.1024`, `comb.1025`. **P24**: `z3.count`, `z3.unknown`, `z3.threeWay`, `z3.modelDerivation`, `z3.pythonModelUsed`, `z3.perCase`, `z3.mismatchDetector`.
- **P4b 원본 관찰 보존(FV01-NEW-01)**: 1,200건 중 1,183 동일 / 17 순서 의존 — 합격 기준 아님, 보존 기록.
- 근거: `results/properties_fv021.json`, `logs/properties_fv021.log`.

---

## 5. 완전열거 ENUM-A·ENUM-B (원시 카운터 포함)

| 항목 | ENUM-A | ENUM-B |
|---|---:|---:|
| 전체 입력 | 346,176 (576 / 13,824 / 331,776) | 346,176 |
| 실현 가능 / 실현 불가능 / 산술 표현 불가 | 333,216 / 12,960 / 0 | 333,216 / 12,960 / 0 |
| 경계 조달금액 평가 | — | **1,874,745** |
| 비율 비교 적용 입력 (`ratioEvaluatedCases`) | — | **1,722,531** |
| 비율 필드 비교 (`ratioFieldComparisons`) | — | **3,445,062** |
| 정상 무경고 WITHIN (`noWarningWithin`) | — | 139,254 |
| 범위 붕괴 실현 가능(`min==max`, 6→3 경계) | — | 45,837 |
| 배정 증거 검사 (`witnessChecks`) | **666,432** (=2×333,216) | — |
| 금액 불일치 / 증거 위반 | **0 / 0** | — |
| 판정 불일치 / 비율 불일치 / 산술 오분류 | — | **0 / 0 / 0** |
| `fullSpaceComplete` | true | true |

- 관계식(게이트가 숫자에서 재계산): `boundaryEvaluations = 6×feasible + 1×infeasible + 1×arithmetic − 3×rangeCollapsed` = 1,874,745 ✓ · `ratioEvaluatedCases = boundary − infeasible − arithmetic − noWarningWithin` = 1,722,531 ✓ · `ratioFieldComparisons = 2×ratioEvaluatedCases` ✓ · `witnessChecks = 2×feasible` ✓ · `feasible+infeasible+arithmetic = totalCases` ✓.
- 근거: `results/exhaustive_fv021.json`, `logs/exhaustive_fv021.log`.

---

## 6. Z3 3자 대조 · 명시 회귀

- **Z3**: 355건(회귀 5 + 결정적 350) · feasible 342 · infeasible 13 · UNKNOWN 0 · 3자 불일치 0 · 오라클↔shared 0 · 모델 재도출 불일치 0 · `solvedWith: PYTHON_DERIVED_MODEL` · 2.28초. 게이트가 요약이 아니라 **개별 355건 결과에서 재집계**하고 케이스별 Z3↔오라클을 재확인한다. 근거 `results/z3_results_fv021.json`, `logs/z3_verify_fv021.log`.
- **명시 회귀 6건**(`FIN-X15-01`, `FIN-X15-02`, `EXT-R13-02`, `F14-09-three-bucket-infeasible`, `F15-12-legacy-conflict`, `F15-09-safe-integer-mixed-arithmetic`): 기대 필드 전건 일치(`allExpectationsMet: true`).
- **FV-01 최소 반례 2건 동일 입력 재현**: `R15G-RP1`(EXT-R15-01_MAX_UNDERCOUNT) · `R15G-RP5`(EXT-R15-02_DEFINITE_VERDICT_WITHOUT_FEASIBILITY) — 각각 `EXPECTED_FAILURE_VERIFIED`, R16-G 교정 후보 통과 확인.
- **R15-G 완전열거 대조군**: n=2/3/4에서 11,764건 불일치 재현(검출력 유지). 근거 `results/regressions_fv021.json`, `logs/regressions_fv021.log`.

---

## 7. 변이 시험 FV-M01~M28 (분류 계약 강화판)

- **기준선 셀 검사**: 변이 코퍼스(20입력·161문맥·충돌 6)의 (문맥×속성) 3,226개 셀을 정상 원본으로 먼저 실행 → 183개 셀에서 비목표 속성(P01/P02/P10 등)이 탐색예산 제한 문맥 때문에 보수적 부분결과로 실패함을 확인. **원본에서 실패한 셀은 변이 검출로 인정하지 않고 제외**했다(FV-02 변이 실행기가 이 잡음 셀까지 검출로 세던 문제를 EXT-FV02-05 요구대로 교정). 각 변이의 `targetBaselinePassEvaluations`(목표 속성 원본 통과 셀 수)가 1 이상일 때만 기준선 성립.
- **결과**: 28/28 `KILLED` — `classificationCounts: {KILLED 28, SURVIVED 0, NOT_EXERCISED 0, VERIFIER_ERROR 0, MUTATOR_ERROR 0, INVALID_BASELINE 0}` · `verifierErrors` 0 · `mutatorErrors` 0.
- 변이별 호출·문맥 수 분리 기록 예시: `FV-M01` — `uniqueCorpusInputs 20`, `uniqueFundingContexts 161`, `mutationApplicationCalls 2,037`, `uniqueMutatedContexts 95`, `propertyEvaluations 3,226`, `uniqueDetectedContexts 95`, `baselineFailedCellsExcluded 183`, `targetBaselinePassEvaluations 115`. (FV-02가 "appliedContexts 2,037"로 뭉뚱그린 값이 고유 문맥 95개에 대한 호출 수임을 분리 확인.)
- 변이별 상세(목표 속성 `PRIMARY` 검출 여부·검출 속성·증거)는 `results/mutations_fv021.json.mutants[]`, `logs/mutations_fv021.log`.
- **게이트 경로**: M22~M28은 보강 게이트 함수(`classifyCompletedRun`·`validateCompletedRun`·`evaluateZ3Gate`(실제 z3 결과 파일 변조)·`verifyFingerprints`+CLI exit 3·`checkRequiredFiles`·`verifyExpectedFailure`)를 상대로 KILLED 확인.

---

## 8. 추가 음성 대조 FV-M29~FV-M56 (28/28 기대 판정 검출)

| ID | 주입 오류 | 기대 | 실제 | 계층 |
|---|---|---|---|---|
| FV-M29 | 필수 P14 결과 행 삭제 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M30 | P01 중복으로 P14 누락 위장 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M31 | 미등록 속성 `FV02-P99` 추가 | ERROR | ERROR | evaluateFinalGate |
| FV-M32 | P01 `failed` 필드 누락 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M33 | P01 `applicable` 필드 누락 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M34 | P01 `failed=-1` | ERROR | ERROR | evaluateFinalGate |
| FV-M35 | P01 `failed="0"` 문자열 | ERROR | ERROR | evaluateFinalGate |
| FV-M36 | generated ≠ applicable+skipped | FAIL | FAIL | evaluateFinalGate |
| FV-M37 | P18·P22·P23·P24 중 P22 `depth.129` 세부 시험 삭제 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M38 | Z3 `unknownCases` 필드 제거 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M39 | Z3 합계(356) ≠ 실제 결과 배열(355) | FAIL | FAIL | evaluateFinalGate |
| FV-M40 | Z3 개별 문제 남기고 집계만 0 | FAIL | FAIL | evaluateFinalGate |
| FV-M41 | ENUM-A n=4 결과 누락 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M42 | ENUM-B 전체 누락 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M43 | 완전열거 mismatch 1 · status PASS 유지 | FAIL | FAIL | evaluateFinalGate |
| FV-M44 | 변이 M01 생존 1 · 상위 PASS 유지 | FAIL | FAIL | evaluateFinalGate |
| FV-M45 | M02 삭제 + M01 중복 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M46 | 목표 속성 대신 무관 속성만 실패 | SURVIVED (목표 검출 불인정) | SURVIVED | classifyMutant (+최종 게이트 FAIL) |
| FV-M47 | 변이 검증기 내부 TypeError | VERIFIER_ERROR | VERIFIER_ERROR | classifyMutant (+최종 게이트 FAIL) |
| FV-M48 | 변이 생성기 자체 예외 | MUTATOR_ERROR | MUTATOR_ERROR | classifyMutant (+최종 게이트 FAIL) |
| FV-M49 | 실제 변이 미적용(applied=0) | NOT_EXERCISED | NOT_EXERCISED | classifyMutant (+최종 게이트 FAIL) |
| FV-M50 | 정상 원본도 동일 실패 | INVALID_BASELINE | INVALID_BASELINE | classifyMutant (+최종 게이트 FAIL) |
| FV-M51 | 다른 실행(runId 상이) 결과 파일 혼입 | BLOCKED | BLOCKED | evaluateFinalGate |
| FV-M52 | 동일 결과 내 bundleSha256 교체 | BLOCKED | BLOCKED | evaluateFinalGate |
| FV-M53 | 요청 실행량 자체를 100으로 축소 기록 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M54 | 실현 가능하지만 산술 표현 불가 | ARITHMETIC_UNREPRESENTABLE | ARITHMETIC_UNREPRESENTABLE | classifyEnumBBranch (+최종 게이트 FAIL) |
| FV-M55 | 필수 게이트 항목(`new01`) 누락 | INCOMPLETE | INCOMPLETE | evaluateFinalGate |
| FV-M56 | 일반 게이트 항목에 EXPECTED_FAILURE_VERIFIED 부여 | FAIL | FAIL | aggregateGate |

- **"실제 최종 집계기를 통과시키는 경로"**: M29~M45·M51~M53·M55는 이번 실행이 실제로 만든 결과 파일을 깊은 복사해 주입한 뒤 `gate_fv021.evaluateFinalGate`(= `make_gate_summary_fv021.mjs`가 최종 판정에 호출하는 바로 그 함수)의 `overallStatus`를 검사했다. M46~M50은 분류기 직접 호출 결과와 함께, 같은 오분류 주장을 실제 `mutations` 결과에 주입했을 때 최종 게이트가 FAIL로 거부하는지 기록했고, M54는 분기 함수와 최종 게이트 카운터 주입을, M56은 최종 집계 함수 `aggregateGate`를 검사했다.
- **자기검사 기준선**: 음성 대조 실행 전, 실제 결과 묶음이 `negativeControls` 파트만 제외하고 `evaluateFinalGate` PASS임을 확인했다(기준선 PASS일 때만 대조 실행).
- 근거: `results/negative_controls_fv021.json`, `logs/negative_controls_fv021.log`.

---

## 9. 자원 실측 (측정 대상 명시, EXT-FV02-08)

| 지표 | 값 | 측정 대상 |
|---|---|---|
| `wholeRunElapsedMsFromRunIdentity` | 105,260 ms | runRecord.startedAt → 최종 요약 생성 시점 |
| `exhaustiveMs` / `regressionsMs` / `mutationsMs` / `propertiesMs` / `z3Sec` | 69,696 / 12,877 / 5,681 / 2,219 / 2.28 | 각 단계 실행 시간 |
| `peakRssBytesByStage.properties` | 204,800,000 B | 속성 단계 프로세스의 `maxRSS` |
| `peakRssBytesByStage.exhaustive` | 81,686,528 B | 완전열거 단계 프로세스 |
| `peakRssBytesByStage.regressions` | 203,378,688 B | 회귀 단계 프로세스 |
| `peakRssBytesByStage.mutations` | 214,003,712 B | 변이 단계 프로세스 |
| `peakRssBytesByStage.z3` | 85,639,168 B | Z3 Python 프로세스(`ru_maxrss`) |
| `summaryProcessRssBytes` | 50,794,496 B | **최종 집계기 프로세스만** — 전체 실행 최대 메모리 아님 |
| `labDiskBytes` / `packageBytes` | 912,181,025 B (86,391파일) / 8,337,114 B (112파일) | 격리 lab / 보존 패키지(요약 생성 시점) |
| `diskFreeBytesBefore` → `After` | 231,392,415,744 → 231,330,287,616 B | `/workspace` 여유 공간 |
| `peakTemporaryDiskBytes` | `null` | 연속 샘플링 미실시(사유 기록) |

---

## 10. 보존·한계 (감사 기준 유지)

- **R16 본선 MAJOR 7건·MINOR 4건은 FV-02.1로 종결되지 않는다**(감사 §10). 특히 `EXT-R16-01` 산술 제외 최소 EXACT·`MUT-R16A-15` 동등성·`FV02-OBS-01` HELD 계약 경계는 R17-A와 통합 몫이며, 이 패키지는 `classifyEnumBBranch`·분기 카운터로 기반만 마련했다.
- **FV01-NEW-01**: MINOR 유지, 제품 코드 무수정, 순서 의존 17건 보존 관찰.
- **`FV-02`는 D-03 HTTP 게이트의 대체물이 아니다** — 완전열거는 `shared.assessFinancialConsistency` 직접 호출 검증이며 추출→저장→재조회→API→웹→Telegram 경로는 R17-C 몫.
- 이 결과는 **사전 정의 유한 공간·생성 분포에서의 반례 부재**이며 전칭 증명이 아니다. R16-G 제품 코드·의존성·CI·운영 DB는 수정·접촉하지 않았다.
- Lean·LemmaScript 등 신규 도구는 도입하지 않았고(SKILL 유지), 새 업무 정책·기존 검증 기대 완화·정상값 삭제는 없다.
- 격리: 기존 FV-02 lab(`/workspace/.tmp/dart_fv02_lab`)을 읽기 전용으로 재사용했고(하드링크 없음, FV-02 바이트 동일 번들), 실행은 `env -i` + 더미 `DATABASE_URL` 강제 덮어쓰기로 수행했다.

---

## 11. 무결성

- `SHA256SUMS.txt`: 자기 자신을 제외한 패키지 전 파일 나열(매니페스트 포함), `sha256sum -c` 전수 OK.
- 게시 전 안전 스캔: 민감정보 패턴 **0건** (`PASS_0_HITS`; benign 19건은 로컬 더미 DSN·hex 해시 내 숫자열 등으로 분류 근거 기록).
- 지문 재현: `build/shared_r16g.mjs`·`build/shared_r15g.mjs` sha256이 FV-02 실제 번들과 동일(재빌드 없음). `lib_fv02_core/gen/props/witness/mutants.mjs`·`vendor/`도 FV-02 원본과 바이트 동일 복사본.
- 매니페스트: `00-FV021-MANIFEST.json`(파일별 크기·sha256, 지문, 게이트 결과, 교정 매핑, 변이·음성 대조 요약).
