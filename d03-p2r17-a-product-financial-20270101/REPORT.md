# 🛡️ D-03 P2-R17-A 금융 계산·비용·타이머 교정 보고서 (v8.47 후속)

- **작업**: `D-03 P2-R17-A` — 외부 독립 감사 **`D03-P2R16-FINAL-AUDIT-001` (`v8.47`, 커밋 `24be68aa0914f90c99944504d94d284655b35e29`)** 트랙 A(금융 계산·비용·업무 신원) 격리 교정
- **승인**: `#182224` — `P2-R17` 3트랙 병렬 착수 (R17-G 자동 게시 포함)
- **감사 원문**: `/workspace/downloads/d03-v847-audit-reply-20270101.txt` (3,062줄, sha256 `4ea6ab98298722558e73b33b51f6f1d018e8ca2f4b2a8bfefb61774bd4f4daa8`) — `EXT-R16-01`(L756~818) · `EXT-R16-02`(L819~909) · `EXT-R16-03`(L910~~) · `MUT-R16A-15`(L2220~) · `F16-01~18`(L2385~2402) · `EXT-R16-06`(L1471~) 직접 정독
- **산출물**: `/workspace/downloads/d03-p2r17-a-product-financial-20270101/`
- **원칙 준수**: `R16-G`의 금융 핵심 교정(최대금액 가지치기·실현 가능성 미입증 강등·비율 의미 분리·혼합 산술 최대 강등)을 **원복·재설계하지 않았다.** 기존 F15·F14·…·R10B 회귀 전건 통과.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | **`r17a-from-r16g.patch`** — 3파일 · **76,435 B** · sha256 **`925283e6f14ddc818954d3b2fae5e4e848086413a0a7a40175f067ff774bea69`** |
| 패치 검증 | 깨끗한 R16-G 기준 트리(`64f14524…`)에 `git apply --check` rc 0 → 적용 tree **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** = 후보 tree **동일**(`results/patch-verification.json`) |
| 기준선 | `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996c889d0c798efe51148efaf2d13bf49b8`, 무변경) + `cumulative-r16-from-head.patch`(`2bdcb5d5…`) → R16-G tree `64f14524400ff3767cf0bda38ff7e7c264e79baa`, `shared.ts` `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f` |
| 격리 후보 | commit **`98ffbbdc7b492230de059c97353573bfa7a4a470`** · tree **`d98fa61f…`** · 추적 1,507파일(R16-G 1,506 + 신규 시험 1) · 변경 3파일: `shared.ts`(+235/−38) · `app.ts`(+11) · 신규 시험 `d03-r17a-financial-arithmetic-cost-identity.test.mjs`(+678) |
| **EXT-R16-01** | 산술 제외 해석 **사유 분류**(`FinancialArithmeticExclusionDisposition`) + **최소 EXACT 정당성 조건**(`unprovenArithmeticExclusionCount === 0`) + 증거 필드 3종. **양의 안전 정수 합 초과(PROVEN_ABOVE_SAFE_MINIMUM)만 EXACT 유지, 비정수 입력(INPUT_PRECISION_UNVERIFIED)은 EXACT 금지.** 독립 BigInt 모델 60회 무작위 대조 포함 불일치 0 |
| **EXT-R16-02** | 후보 키 **중복 제거·정렬 상위 1회 정규화** · 같은 금액 선택 단위 **Set 지연 구성 + O(1) 조회**(`includes` O(K×S) 제거) · 최대 **최선값 갱신 복사 비용 계측·예산 차감** · invariant `freeAmounts` 1회 구성 · 잔여 제약 후보 키 포함 검사·leaf 선택 금액 스캔 예산 차감. F16-08~11 실측 |
| **EXT-R16-03** | FIN-H27 동시 배치 **요청 준비와 실행 분리** — 준비 5건 완료 후 `performance.now` 단조 시계로 전체 시작 → 동시 실행 → 종료. **서버 in-flight 관측**(진입·종료·최대 동시 점유). r17a F16-15 `wall 74.692ms ≥ max 73.745ms`, 서버 최대 동시 점유 **5**. 기존 39<54 모순 제거 |
| **MUT-R16A-15** | **NOT_EQUIVALENT → KILLED.** 실제 반례: 같은 이름 대체 신원 키 없는 공동 행 2개 중 하나가 자기 `ownershipRef`로 PROVEN 단위, 다른 하나는 미확정 버킷 → `jointNameFallbackCounts=2` vs `unresolvedRefCounts=1`. 원본 가드 `AMBIGUOUS_ROW_IDENTITY`, 변이 `EXACT`(동일 rowRef 2행 배정) — `results/mut-r16a-15-counterexample.json` |
| **F16-01~18** | 단위 **F16-01~13·18 = 14/14 PASS**(수정 전 R16-G 기준선 3/14 → 수정 후 14/14) + HTTP **r17a 12케이스 27/27 checks**(F16-05·14·15·16·17·18 및 FIN-H21~H26 보존) · **관측 증거 누락 0**(EXT-R16-06 지원) |
| 회귀 | 단위 **12파일 172/172 PASS** · HTTP **11세트 206/206 checks rc 0** · `tsc` 4종 rc 0(로그 0B) · **골든63 63 docs · changedDocs 0 · changedFields 0** |
| 변이 | **7/7 KILLED**(MUT-R16A-15 재검증 + MUT-R17A-01~06), 전건 원본 바이트 복원 동일 |
| 경계 | `/workspace/dart` 무변경(HEAD·tree·status 동일) · PG **55483 FREE** · `postmaster.pid` 없음 · 임시 트리 `/workspace/.tmp/d03_r17a` 삭제 · 민감정보 스캔 **`PASS_0_HITS`** · Node egress 차단 `0` |

---

## 1. 절대 경계 준수

| 항목 | 결과 |
|---|---|
| `/workspace/dart` 제품 저장소 | **무변경** — HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/`(기존 동일) |
| `rhk103/dart` 쓰기 · `IAAS` 접촉 · GitHub 푸시 · 운영 DB · 텔레그램/AI 호출 | **0건** |
| PostgreSQL | 전용 격리 포트 **55483** 만 사용 (18.7 `18.7-1.pgdg13+5`, role/db `r17a_test`, 127.0.0.1, scram-sha-256, sandbox PGDATA) — 종료 후 **FREE**, `postmaster.pid` 없음 |
| 임시 트리 | `/workspace/.tmp/d03_r17a` **삭제 완료**(`cleanup.json`, `boundary-check.json`) |
| Node 시험 egress | 전 HTTP 세트 `egressBlocked 0` (`r1g_egress_guard.mjs`), `httpCalls` 전건 로컬 127.0.0.1 |

---

## 2. 교정 구현 상세

### 2.1 EXT-R16-01 — 산술 실패 해석 제외의 최소 EXACT 정당성 (MAJOR)

**원인 분석(정적 전수 열거)**: 최소 평가에서 해석이 산술 제외되는 지점은 다음뿐이다.
1. `selectedSum = safeAmountSum(selectedUnits)` 실패
2. `evaluateOwnershipInterpretation → solveOwnershipUnitAssignment`의 `ARITHMETIC_UNREPRESENTABLE`
   - 제약 0개 분기의 `freeAmounts` 합 초과
   - leaf의 `runningCost + freeAmounts` 합 초과
   - 분기 `runningCost + picked.amount` 합 초과
3. `total = safeAddAmount(selectedSum, extraTotal)` 실패

양의 안전 정수 금액만 들어오면 위 실패는 모두 **실제로 필요한 금액의 부분합**이 `2^53-1`을 초과한 것이므로(양수 단조), 그 해석의 실현 최소 > `MAX_SAFE_INTEGER` ≥ 채택 최소(안전 정수) → **최소를 더 낮출 수 없다**. 반면 비정수(예: 100.5) 등 안전 정수가 아닌 입력이 섞이면 `safeAddAmount`가 정밀도 미확인으로 null을 돌려주므로 **제외 정당성이 입증되지 않는다** — 기존 코드는 `interpretation.best !== null` 이기만 하면 EXACT 로 확정해 이 경로에서 임의 EXACT 를 냈다(수정 전 `results/prefix-behavior-probe.json`: fractional 케이스 `feasibleMinStatus: EXACT`, arithmetic 1).

**교정**:
- `FinancialArithmeticExclusionDisposition` 타입·분류기 `classifyFailedSafeSum(terms)` 추가 — 모든 항이 음이 아닌 안전 정수면 `PROVEN_ABOVE_SAFE_MINIMUM`, 아니면 `INPUT_PRECISION_UNVERIFIED`.
- 최소 평가의 각 실패 지점이 사유를 돌려주도록 `OwnershipCoverOutcome`·`OwnershipInterpretationOutcome`에 `disposition` 전파(복수 실패는 `worseArithmeticDisposition`으로 보수 집계).
- 최소 확정 조건 교정: `unprovenArithmeticExclusions = arithmetic − dispositions.PROVEN_ABOVE_SAFE_MINIMUM` **이 0일 때만 EXACT**. 아니면 `CONSERVATIVE_ONLY · reason UNSAFE_INTEGER_SUM · feasibleMinJoint=jointMin(보수 하한) · exactnessProven=false · optimizationState PARTIAL`.
- **일괄 강등 없음**: 양의 안전 정수 초과 경로(F15-09·F14-15 등)는 최소 EXACT 유지.
- 신규 증거 필드(`FinancialFeasibleMinProof`):
  - `arithmeticExclusionDispositions` (5종 카운트: `PROVEN_ABOVE_SAFE_MINIMUM`/`MAXIMUM_BOUND_OVERFLOW`/`INTERMEDIATE_UNREPRESENTABLE`/`INPUT_PRECISION_UNVERIFIED`/`UNCLASSIFIED`)
  - `unprovenArithmeticExclusionCount`
  - `minimumExactnessBasis` (`NO_ARITHMETIC_EXCLUSION` | `ALL_EXCLUDED_PROVEN_ABOVE_SAFE_MINIMUM` | `UNPROVEN_EXCLUSION_BLOCKED_EXACT` | `NOT_EXACT_WITHOUT_UNPROVEN_EXCLUSION`)
- 보조 상한(`disjointPackingLowerBound`·`suffixAmounts`) 초과는 실패 플래그를 세우지 않아 **해석을 제외하지 않는다** → F16-07 로 실측 확인(최소·최대 해석 제외 0, 최소 4e15 손실 없음).

**독립 정수 모델 검증** (`results/ext-r16-01-model-verification.json`): 제품 코드와 별개의 BigInt 완전 열거 모델로 6케이스 + 고정 시드 60회 무작위 경계 대조.
- `A-fractional-middle` [100, 100.5, 200] → 제품 `CONSERVATIVE_ONLY · UNPROVEN_EXCLUSION_BLOCKED_EXACT · INPUT_PRECISION_UNVERIFIED 1` (수정 전 EXACT)
- `B-exactly-MAX` A+G_MAX=9,007,199,254,740,991 → `EXACT · NO_ARITHMETIC_EXCLUSION · possibleTotalMin=9e15 · feasibleMaximum=MAX · POSSIBLE_EXCESS` = BigInt 최소·최대 일치
- `C-MAX-plus-1` → 제외 1(PROVEN)·`EXACT · ALL_EXCLUDED_PROVEN_ABOVE_SAFE_MINIMUM`·선택 단위 합 = BigInt 최소 9e15
- `D-both-over` → 제외 2(PROVEN)·`CONSERVATIVE_ONLY · NOT_ESTABLISHED/NOT_RUN` (BigInt 최소 > MAX)
- `E-aux-suffix-overflow` → 최소 `EXACT · arith 0 · 4e15`, 최대 해석 제외 0 (Actual max 8e15 는 안전, 행 합산 상한 12e15 만 초과)
- `F-random-60-sweep` → **EXACT 49건 전부 BigInt 최소와 정확히 일치 · MAX 초과 11건 전부 비EXACT · 불일치 0**

### 2.2 EXT-R16-02 — 후보 키·선택 목록·복사 비용 (MAJOR)

**발견(정적)**: `[...new Set(entry.possibleUnitKeys)].sort().find(key => sameAmountSelected.includes(key))` — 후보 키마다 `selectedByAmount` 배열 `includes` 가 O(S) 로 훑어 실제 비용이 `O(N×(K log K + K×S))` 인데 예산은 `O(N×K)` 만 차감했다. 최대 탐색 최선값 갱신 시 `new Map(chosenByKey)` + `freeEntries.map` + `[...assignmentKeys]` 복사 비용도 예산 외였다.

**교정(최소 충분)**:
1. **후보 키 정규화 1회**: 상위 전처리에서 `canonicalCandidateKeys`(중복 제거·정렬)를 항목마다 한 번만 수행하고 비용 `K + ceil(K·log2(K+1))` 를 예산에서 차감·`candidateKeyCanonicalizationEntryCount` 계측. 최소·최대 평가 모두 재정렬 제거, **기존 정렬 우선순위(가장 작은 키)와 동일 금액 복수 소유권 의미 보존**.
2. **같은 금액 선택 단위 Set**: 해석별 `selectedSetByAmount` 를 **지연 구성**(실제 같은 금액 후보 조회가 필요한 순간)하고 구성 원소 수 S 를 예산 차감·`selectedAmountSetEntryCount` 계측. 조회는 `Set.has` O(1), `sameAmountCandidateProbeCount` 로 실측. 후보 스캔·배제 필터 비용도 각각 K 차감.
3. **최대 최선값 갱신 복사 비용**: 탐색 중 불변인 자유 금액 목록은 1회만 만들어 참조하고, 갱신 시 실제 복사하는 `Map 키 + 배정 키 배열` 원소 수를 계측·예산 차감(`maximumBestUpdateCount` · `maximumBestUpdateCopiedEntryCount`).
4. 해석 최소 탐색의 부가 비용도 차감: 남은 제약의 `keys.includes(key)` 스캔(K), leaf 선택 금액 스캔(선택 단위 수).

**실측** (`results/ext-r16-02-cost-benchmark.json`, 제품 `assessFinancialConsistency` esbuild 번들 · warm 1 + 9회 · 중앙값 · 같은 호스트/Node 22.14.0):
- `same-amount S=1/5/20/100` (all-miss M=2): 후보 키 조회 **9회로 S 무관** (수정 전 동일 9회의 `includes` 가 각각 S 길이 배열을 훑었음), Set 구성 원소 1/5/20/100, 단계 132/156/246/726(비용 차감 반영).
- `last-match (K=4,S=1)`: 조회 16 = 항목 4×후보 키 4(마지막 키 일치), 흡수 단위 `group:Z0`, 최소 90억 EXACT.
- `best-updates n=5`: 최선값 갱신 **6회**, 복사 원소 **105개**, 단계 **317 → 542**. 예산 500: 수정 전 `EXACT`(복사 비용 미차감) → 수정 후 `CONSERVATIVE_ONLY(SEARCH_BUDGET_EXCEEDED)` — 복사 비용이 실제로 예산을 소비.
- 고립 연산 마이크로벤치(20만 회 조회): `Array.includes` vs `Set.has` — S=50 **15.57ms vs 2.39ms(6.51×)**, S=100 **22.07 vs 3.18(6.93×)**, S=200 **43.68 vs 0.61(71.99×)**, S=400 **80.21 vs 0.55(145.66×)** — `includes` 는 S 에 선형, `Set.has` 는 사실상 평탄.
- 정직 고지: 비용 차감을 강화했으므로 일부 입력의 `searchSteps` 는 늘어난다(예: best-updates 317→542, pairwise 248→455, F16-07 경로 63→99). 이는 실제 비용을 더 정확히 반영한 결과이며 판정(EXACT/보존 값)은 동일하다. R16-G HTTP 계약의 `searchSteps` 관찰값과 달라질 수 있어, 본 라운드 HTTP 관측은 **실제 값 원본 그대로** 기록했다(§4.3).

### 2.3 EXT-R16-03 — FIN-H27 동시 배치 타이머 측정 구간 (MAJOR)

**원인**: `r16a_verify.mjs` 가 `postReport()` 호출(이미 실행 시작) 뒤에 `t0 = Date.now()` 를 찍어, 전체 측정값이 "마지막 요청 등록 후 남은 Promise 시간"이었다. R16-G 제출값 `reported_max_request_ms 54` vs `reported_batch_wall_ms 39` 의 모순이 그 증거다.

**교정**(`r17a_verify.mjs` F16-15·16 및 `r16a_verify.mjs` FIN-H27 동시 블록):
- 5건의 `seed`·`reportState`·본문 생성을 **모두 마친 뒤** `batchStarted = performance.now()` → 요청별 `started/finished = performance.now()` → `Promise.all` → `batchFinished` → `wallMs = batchFinished − batchStarted`. 개별·전체 동일 단조 시계.
- `wallMs + 1 >= maxDuration` 관계 검증. 준비 소요는 별도 기록(측정 제외).
- **서버 측 동시 처리 관측**: 시험 하네스가 `http.createServer` 핸들러를 감싸 요청 진입·종료 시각과 in-flight 최대 점유를 기록 → F16-15 는 "동시 시작"과 "서버 동시 처리"를 구분해 기록한다.
- **실측** (`results/ext-r16-03-timer-measurement.json`):
  - r17a F16-15: 준비 5건 `[11.377, 10.082, 10.213, 9.518, 11.840]ms`(총 53.03ms, 측정 제외) · 전체 **74.692ms**, 개별 `[72.895, 67.544, 73.745, 69.086, 72.594]` · 최대 **73.745ms** → `wall ≥ max` ✔ · 시작 분산 1.231ms · 전건 400 · **서버 진입 5건 · 최대 동시 점유 5** · 서버 체류 구간 `[2.6→32.2, 5.7→35.1, 6.9→70.9, 8.5→67.3, 25.5→69.6]ms`.
  - 같은 환경에서 수정 전 원본 스크립트 재실행(`r16a-original-timer`): 최대 37ms · 총 19ms (**19 < 37 모순 재현**).
  - 수정 후 r16a FIN-H27: 최대 77.7ms · 총 79.0ms (`wall ≥ max`) ✔.

### 2.4 MUT-R16A-15 생존 변이 — 두 Map 모집단 차이 검증

- `jointNameFallbackCounts`(공동 양수 이름 대체 행) vs `unresolvedRefCounts`(미확정 버킷 항목)의 모집단은 실제로 다르다: **이름 대체 신원(키 없음) 행이 자기 `ownershipRef`를 가지면 PROVEN 단위가 되어 미확정 버킷에서 빠진다**(키 없는 같은 이름 행이 2개여도 `unresolvedByName` 후보가 없으면 `candidateAmbiguity` 가 설정되지 않아 PROVEN 가능).
- 반례 입력: 행 A `{name:"같은이름", ownership:"GROUP_TOTAL", investmentAmount:90억}`(소유 근거 없음) + 행 B `{name:"같은이름", ownership:"GROUP_TOTAL", ownershipRef:"G1", investmentAmount:90억}` → `jointNameFallbackCounts["name:같은이름"]=2`, `unresolvedRefCounts["name:같은이름"]=1`.
- 원본 가드: `CONSERVATIVE_ONLY · AMBIGUOUS_ROW_IDENTITY · NOT_ESTABLISHED · assignmentByRow [] · UNKNOWN(RANGE_UNCONFIRMED)`.
- MUT-R16A-15(임계값 `>1` → `>1000000000`): `EXACT · PROVEN_FEASIBLE · assignmentByRow` 에 같은 `rowRef "name:같은이름"` Physical 행 2개가 `group:G1` 에 배정 · `POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)` — **동등하지 않음 → KILLED**.
- `results/mut-r16a-15-counterexample.json`, `results/mutations-r17a.json`: F16-12 가 KILLED, 기존 F15 시험 파일은 여전히 통과(rc 0) — 새 반례가 킬의 원인임을 분리 확인.

### 2.5 F16-14 가 드러낸 512KB 초과 본문 처리(500 → 413)

F16-14("512KB 경계 정상 거부·내부 오류 없음") HTTP 실측에서 512KB 초과 본문이 `express.json({ limit: "512kb" })` 의 `entity.too.large` 로 전역 핸들러까지 올라가 **500 "서버에서 요청을 처리하지 못했습니다."** 를 반환하는 제품 결함을 확인했다. `app.ts` 전역 오류 핸들러에 `entity.too.large`/status 413 분기를 추가해 **413 + `{error, code:"PAYLOAD_TOO_LARGE"}`** 로 정상 거부하도록 최소 교정했다(잘못된 JSON 400 처리와 동일한 패턴, +11줄). 결과: 569,425B 요청 **413**(7.49ms), 500 0건.

---

## 3. 신규·필수 시험 F16-01~18 (pre-fix / post-fix)

`artifacts/api-server/test/d03-r17a-financial-arithmetic-cost-identity.test.mjs`(+678줄, esbuild 로 `shared.ts` 실제 제품 함수 호출, DB·네트워크 없음) = **F16-01~13·18**. HTTP `r17a_verify.mjs` = **F16-05·14·15·16·17·18 + FIN-H21~H26 보존**.

| ID | 시험 | 합격 기준 | 단위/HTTP | pre-fix(R16-G shared) | post-fix |
|---|---|---|---|---|---|
| F16-01 | FIN-H21 자유 상수항 | 최대 270억 유지 | 단위+HTTP | FAIL(신규 근거 필드 부재; 핵심값 270억·POSSIBLE_EXCESS 는 동일) | **PASS** |
| F16-02 | FIN-H22 복수 자유 금액 | 최대 270억 유지 | 단위+HTTP | FAIL(신규 필드 부재; 핵심값 동일) | **PASS** |
| F16-03 | 부분 탐색 중 유효 배정 0 | 확정 금지 | 단위+HTTP(H23) | FAIL(신규 basis 필드 부재; 핵심 판정 동일) | **PASS** |
| F16-04 | 부분 탐색 중 유효 배정 존재 | 유효 경계만 확정 | 단위+HTTP(H23) | PASS | **PASS** |
| F16-05 | 산술 제외 해석 분류 | 임의 EXACT 금지 | 단위+HTTP(H25·H25B) | **FAIL — fractional 케이스 `EXACT`(임의 확정)** | **PASS** — PROVEN_ABOVE 만 EXACT, INPUT_PRECISION 은 CONSERVATIVE_ONLY |
| F16-06 | 양수 합산 안전 범위 초과 | bigint 기준 대조 | 단위 | FAIL(신규 필드·경계 계약) | **PASS** (MAX·MAX+1·양쪽 초과·60회 무작위 불일치 0) |
| F16-07 | 보조 상한만 초과 | 실제 최소값 손실 없음 | 단위 | FAIL(신규 필드 부재; 최소 EXACT 4e15 동일) | **PASS** (최소·최대 해석 제외 0) |
| F16-08 | 같은 금액 선택 단위 증가 | 비용 계측 | 단위+HTTP(H26) | FAIL(계측 필드 부재) | **PASS** (조회 9회 S 무관 · Set 원소 S) |
| F16-09 | 마지막 후보 일치 | 의미 보존·비용 상한 | 단위 | FAIL(계측 필드 부재) | **PASS** (조회 16 · 흡수 `group:Z0` · 353단계) |
| F16-10 | 후보 키 전체 불일치 | 과다 탐색 방지 | 단위 | FAIL(계측 필드 부재) | **PASS** (조회 9회·S 무관 · 예산 20 → 안전 강등 21단계) |
| F16-11 | 최선값 반복 갱신 | 복사 비용 측정 | 단위 | **FAIL — 317단계·예산 500에도 EXACT(복사 비용 미차감)** | **PASS** — 542단계 · 갱신 6회 · 복사 105 · 예산 500 CONSERVATIVE_ONLY |
| F16-12 | 이름 대체 신원 모집단 차이 | 변이 동등성 판정 | 단위+변이 | PASS(가드 존재) · MUT-R16A-15 생존 | **PASS** · 변이 KILLED |
| F16-13 | 미확정·확정 행 혼합 | 정상값 보호 | 단위 | FAIL(신규 배정 단위키 단언) | **PASS** |
| F16-14 | 512KB 경계 | 정상 거부·내부 오류 없음 | HTTP | (수정 전: 초과 본문 500 — `app.ts` 미교정) | **PASS** — 507,828B 200 · 507,115B 400(CONSERVATIVE_ONLY) · 569,425B **413** |
| F16-15 | 동시 요청 5건 | 올바른 측정 구간 | HTTP | 원본 스크립트 19<37 모순 재현 | **PASS** — wall 74.692 ≥ max 73.745 · 서버 in-flight 최대 5 |
| F16-16 | 동시 요청 중 정상 소규모 | 결과 일치 | HTTP | — | **PASS** — 동시 pairwise 2건 = 단독 결과 업무 필드·배정 증거 전체 일치 |
| F16-17 | 조달금액 최소·최대 ±1원 | 독립 판정기 일치 | HTTP | — | **PASS** — MIN−1/MIN/MIN+1/MAX−1/MAX/MAX+1 6값 독립 판정기와 fundingComparison·basis 전건 일치 |
| F16-18 | 비율 종류 하류 소비 | 완화 최대의 실현 최대 오표시 0 | 단위+HTTP | PASS | **PASS** — EXACT 225/450 분리 · RELAXED 실현 null·완화 36 별도 라벨 · UNCONFIRMED 전부 null·숫자 억제 |

- 단위 pre-fix: **3/14 PASS** (`results/prefix/f16-prefix-unit.log`) → post-fix **14/14 PASS** (`results/unit/post-f16.log`).
- 수정 전 실제 동작·단계 수는 `results/prefix-behavior-probe.json`(R16-G shared 원본 번들 실측)에 보존.

---

## 4. 회귀·정적·골든 검증

### 4.1 단위 회귀 (12파일, `results/unit/*.log`, `results/unit-summary.json`)
| 파일 | tests | pass | fail |
|---|---:|---:|---:|
| `d03-r17a-…cost-identity` (F16) | 14 | 14 | 0 |
| `d03-r16a-maximum-budget-exactness` (F15) | 13 | 13 | 0 |
| `d03-r15a-financial-range-exactness` (F14) | 18 | 18 | 0 |
| `d03-r14a-ownership-cover-exactness` (F13) | 20 | 20 | 0 |
| `d03-r13a-physical-origin-feasible-min` (F12) | 22 | 22 | 0 |
| `d03-r12a-amount-binding-zk` (F11) | 19 | 19 | 0 |
| `d03-r11a-finance-v3-zj` | 9 | 9 | 0 |
| `d03-r11a-history-binding-hb` | 7 | 7 | 0 |
| `d03-r11a-ownership-ow` | 10 | 10 | 0 |
| `d03-r11a-v3-semantic-mapping` | 20 | 20 | 0 |
| `d03-r10a-finance-overlap-zi` | 10 | 10 | 0 |
| `d03-r10b-ownership-envelope` | 10 | 10 | 0 |
| **합계** | **172** | **172** | **0** |

기존 `d03-r16a-…test.mjs`(F15) 파일은 **수정하지 않았다**(그대로 13/13 통과).

### 4.2 정적 검증
- `tsc` 4종 전부 **rc 0**, 로그 **0 B** — root `--build`, root `--noEmit`, api `--noEmit`, admin `--noEmit` (`results/tsc-summary.json`, `logs/tsc-*.log`).
- API 빌드 rc 0 — 스탬프 `version=20270101-1204 commit=98ffbbd buildTime=2027-01-01T12:04:26+09:00` (`logs/build-api-post.log`).

### 4.3 HTTP 전 세트 (실 PG 18.7 · 127.0.0.1:55483 · `results/http-suites-summary.json`)
| 태그 | 스크립트 | 케이스 | checks | 결과 | 비고 |
|---|---|---:|---:|---|---|
| `r17a-post` (신규) | `r17a_verify.mjs` | 12/12 | 27/27 | rc 0 | FIN-H21~H26 · FIN-H25B(F16-05) · F16-14/17/18 · F16-15/16 · **관측 누락 0** |
| `r16a-post` | `r16a_verify.mjs`(타이머 교정본) | 7/7 | 19/19 | rc 0 | FIN-H27 `wall 79.0 ≥ max 77.7` |
| `r16a-budget3-post` | `r16a_budget_verify.mjs` | 1/1 | 3/3 | rc 0 | FIN-H28 |
| `r16a-budget4-post` | `r16a_budget_verify.mjs` | 2/2 | 3/3 | rc 0 | FIN-H29·H30 |
| `r15a-post` | `r15a_verify.mjs` | 6/6 | 15/15 | rc 0 | FIN-H11~H16 |
| `r14a-post` | `r14a_verify.mjs` | 4/4 | 12/12 | rc 0 | FIN-H06/07/08/10 |
| `r14a-budget3-post` | `r14a_verify.mjs` | 1/1 | 4/4 | rc 0 | FIN-H09 |
| `r13a-post` | `r13a_verify.mjs` | 14/14 | 26/26 | rc 0 | PB-X·FIN-H01~05 |
| `r12a-post` | `r12a_verify.mjs` | 17/17 | 37/37 | rc 0 | ZK-H·HB-X |
| `r11a-post` | `r11a_verify.mjs` | 9/9 | 19/19 | rc 0 | ZJ·OW·HB |
| `d10b-post` | `d10b_verify.mjs` | 18/18 | 41/41 | rc 0 | R10B-01~18 |
| **합계** | | **91/91** | **206/206** | 전건 rc 0 · `portFree true` · `egressBlocked 0` | |

### 4.4 골든63 (`results/golden63-compare-r16g-to-r17a.json`)
- 기준선 R16-G `results/golden63-r16g.json` sha `7696863f491ad30da5d47814af8fb43e6f0991211ffc2d4e88d0feaf0f9f3c14` → 현재 `results/golden63-r17a.json` sha `9f9dfa309b70aacf5e401a44af4f7f09c66d98336000d59a81b2a028f40149e6`
- **63/63 문서 · changedDocs 0 · changedFields 0 · extra 0 · missing 0** · 문서 ID 집합 지문·필드 계약 지문 동일.

### 4.5 변이 시험 (`results/mutations-r17a.json`, `logs/mutations-r17a.log`)
| ID | 내용 | 결과 |
|---|---|---|
| **MUT-R16A-15** | 중복 이름 Map 임계값 방어 무력화 | **KILLED** (F16-12) · F15 시험은 통과(생존 재현) — 두 모집단 차이 반례로 비동등 확정 |
| MUT-R17A-01 | 제외 정당성 미입증에도 최소 EXACT 강행 | KILLED (F16-05) |
| MUT-R17A-02 | 제외 사유 항상 PROVEN 으로 오분류 | KILLED (F16-05) |
| MUT-R17A-03 | 최대 최선값 복사 비용 예산 차감 제거 | KILLED (F16-11) |
| MUT-R17A-04 | 같은 금액 선택 단위 Set 조회 무력화 | KILLED (F16-08·09·10) |
| MUT-R17A-05 | 산술 제외 집계 증가 누락 | KILLED (F16-05·06) |
| MUT-R17A-06 | 최대 배정 행 복사 누락 | KILLED (F16-13) |
- **7/7 KILLED · survived [] · notApplied [] · allRestoredIdentical true** (`shared.ts` sha `2cd67bce…` 복원 동일).

---

## 5. EXT-R16-06 지원 — 관측 필드 원본 보존

`r17a_verify.mjs` 는 검사마다 실제 검사한 필드 목록(`fieldsChecked`)과 **원본 관측 객체**를 함께 저장한다.
- `observation.financial.fields` — `code`, `possibleTotalMin/Max`, `conservativeLowerBound`, `feasibleMaximum`, `feasibleMaximumStatus`, `feasibleMinStatus`, `feasibilityState`, `optimizationState`, `fundingComparison`, `fundingComparisonBasis`, `feasibleMinRatioPercent/kind`, `derivedRatioPercent/kind`, `possibleMaxRatioPercent/kind`, `feasibleMaximumRatioPercent`, `relaxedUpperBoundRatioPercent`, `relaxedUpperBound`, `ownershipEvidenceStatus`, `ownershipAmbiguityCodes`, **`feasibleMinProof` 전문**, **`feasibleMaximumProof` 전문**, `rowIdentityBasis`, `target`, `detail` (원문 절단 없음)
- `observation.financial.fieldPresence` — 필드 누락과 `null` 구분(`__ABSENT__` 센티널)
- `observation.messages.error` — `res.json.error` **원문 전체**
- `primaryObservation` — 케이스 대표 금융 관측 / F16-17 6값 각각 / F16-14 입력 형태별 / F16-15 측정 객체
- `results/r17a-post/r17a-observation-coverage.json` — 검사 27건의 `fieldsChecked` ↔ 관측 경로 대응, **`missingFieldCount: 0`**
- 각 케이스 `checks[].observation` 에 동일 원본 보존 → R17-C 가 결과 JSON 만으로 독립 재판정 가능.

---

## 6. 산출물 구조

```text
d03-p2r17-a-product-financial-20270101/
├─ REPORT.md                              (본 보고서)
├─ r17a-from-r16g.patch                   (3파일 · 76,435 B · 925283e6…)
├─ SHA256SUMS.txt                         (자기 제외 전수)
├─ results/
│  ├─ final-summary.json · patch-verification.json · runtime-environment.json
│  ├─ unit-summary.json · http-suites-summary.json · boundary-check.json · cleanup.json · sensitive-scan.json
│  ├─ ext-r16-01-model-verification.json · ext-r16-02-cost-benchmark.json · ext-r16-03-timer-measurement.json
│  ├─ prefix-behavior-probe.json · mut-r16a-15-counterexample.json · mutations-r17a.json
│  ├─ golden63-r17a.json · golden63-compare-r16g-to-r17a.json · tsc-summary.json
│  ├─ unit/ (post-f16·post-f15·post-f14·post-f13·post-f12·post-f11-*×4·post-r10a·post-r10b .log)
│  ├─ prefix/f16-prefix-unit.log          (R16-G 기준선에서 F16 3/14)
│  ├─ r17a-post/ (r17a-verify.json · r17a-observation-coverage.json · summary.json · node.log · postgres-server.log · http.jsonl · egress.jsonl)
│  ├─ r16a-post/ · r16a-budget3-post/ · r16a-budget4-post/ · r15a-post/ · r14a-post/ · r14a-budget3-post/
│  ├─ r13a-post/ · r12a-post/ · r11a-post/ · d10b-post/
│  └─ r16a-original-timer/                (수정 전 원본 스크립트 모순 재현 19<37)
├─ scripts/
│  ├─ r17a_verify.mjs · r16a_verify.mjs(타이머 교정본) · r16a_verify_original_timer.mjs
│  ├─ r16a_budget_verify.mjs · r15a_verify.mjs · r14a_verify.mjs · r13a_verify.mjs · r12a_verify.mjs · r11a_verify.mjs · d10b_verify.mjs
│  ├─ r17a_run.py · r17a_pg.py · setup_pg_r17a.py · run_http_all_r17a.sh · run_r17a_mutations.py
│  ├─ tsc4.sh · golden63_hashes.mjs · golden63_compare_r17a.py · r1g_egress_guard.mjs · 기타 러너
└─ logs/ (build-api-post · tsc 4종 · init-pg · setup_pg · mutations-r17a · golden63-hashes · run-*-post/prefix 등)
```

---

## 7. 투명 고지·한계

1. **전체 `node --test`(230파일)·DB54 51파일 전수 재실행은 하지 않았다.** 이번 브리프의 필수 범위대로 신규 F16 14건 + 지정 회귀 단위 12파일 172건 + HTTP 11세트 206 checks + `tsc` 4종 + 골든63 + 변이 7건을 실행했다. 변경 파일은 `shared.ts`·`app.ts`·신규 시험 1개뿐이고 `app.ts` 변경은 오류 핸들러 11줄(413)이다.
2. **관리자 `vite build` 미실행** — UI 소스 무변경, admin `tsc --noEmit` rc 0.
3. **`app.ts` 413 핸들러 추가는 F16-14 실측이 드러낸 제품 결함 교정**이다(요청 범위 F16-14 "정상 거부·내부 오류 없음"의 직접 원인). DDL·SQL 변경 0, 500 문구·기존 잘못된 JSON 400 경로 불변. 스키마·업무 정책 변경 아님.
4. **pre-fix/pre-post 경계**: pre-fix 실측은 단위 계층(R16-G `shared.ts` 원본으로 동일 F16 파일 실행: 3/14)과 `prefix-behavior-probe.json`(수정 전 fractional EXACT, 317단계, 예산 500 EXACT 등)으로 수행했다. **HTTP `r17a_verify` 의 baseline(pre-fix) 자동 재실행은 하지 않았다**(기준 dist 별도 빌드·격리 재구성이 필요해 생략). HTTP F16-14 의 수정 전 500 동작은 같은 하네스의 첫 실행 로그로 확인했다.
5. **F16-01·02·13 의 pre-fix FAIL 은 신규 계측/근거 필드 부재 때문**이며 핵심 업무값(270억·POSSIBLE_EXCESS·혼합 230~320억 등)은 R16-A·R16-G 에서와 동일하다. F16-03 도 신규 `minimumExactnessBasis` 단언 때문에 pre-fix FAIL 로 표기했다.
6. **단계 수 계약 변화**: EXT-R16-02 비용 차감 강화로 일부 입력의 `searchSteps` 가 늘었다(예: best-updates 317→542, pairwise 248→455). 기존 단위 시험 중 정확 단계 수를 고정한 것은 소진 시 `예산+1`(F14·F15·budget3/4·r14a)와 F15-11 의 `9001`(자유 항목만 있어 복사·정규화 비용 0)뿐이며 모두 그대로 통과했다. R16-G HTTP 계약의 `searchSteps` 관찰값(예: `R10B-05 41`)은 달라질 수 있어, 본 패키지 HTTP 결과에는 **실제 관찰값 원본**을 기록했다 — R17-C 독립 재판정용.
7. **F16-15 서버 동시 처리**: Node 단일 스레드 이벤트 루프에서 CPU 계산 구간은 직렬화되지만, 요청 처리(비동기 DB 대기 포함)가 서버에 동시 점유된 것은 진입·종료 시각으로 관측됐다(최대 in-flight 5). 이는 "HTTP 5건이 실제로 겹쳐 도착·처리됨"의 관측이며, CPU 병렬 실행 주장이 아니다.
8. **F16-16 동시 결과 일치**: 업무 판정 필드·최소/최대·근거·비율 종류·최소 배정 증거 전체(JSON) 일치를 비교했고, `searchSteps` 같은 요청별 부수 값은 비교 대상에서 제외했다.
9. **민감정보 스캔 화이트리스트**: 샌드박스 스크립트의 공개 더미 상수 `SESSION_SECRET "dart-test-session-secret"`(저장소 공용 시험 상수)는 비밀이 아니어서 스캔 예외로 명시했다. 실제 생성 PG 비밀번호(32 hex)는 산출물 어디에도 없다(검사 0건). `results/*/postgres-server.log` 는 비밀번호가 redact 되었고 시험용 합성 공시 데이터만 포함한다.
10. **`EXT-R16-01` 분류의 `MAXIMUM_BOUND_OVERFLOW`·`INTERMEDIATE_UNREPRESENTABLE` 카운트는 이번 입력 계열에서 0**이다 — 보조 상한/중간 계산 초과는 해석을 제외하지 않도록 구현돼 있고(F16-07 실측), 현재 최소 평가 경로에서 실제 제외를 일으키는 실패는 전부 실제 부분합 초과(PROVEN) 또는 입력 정밀도 미확인(INPUT)으로 분류된다. 미래 경로 확장 시 분류 틀은 그대로 수용한다.
11. **통합·최종 판정 권한**: 본 보고는 R17-A 트랙 산출이며, R17-C 독립 재판정·R17-G 통합·제품 병합·운영 적용에 대한 승인/합격 선언이 아니다. `approvalIssued=false`·`operationalCutoverReady=false` 는 그대로다.

---

## 8. 게시·후속 안내 (메인 에이전트용)

- 게시 위치 규칙(사용자 지침): 감사자료 전용 `rhk103/DART-` 에 **신규 폴더 `d03-p2r17-a-product-financial-20270101/`** 로 푼 폴더 원본 업로드(12-25·12-27 ZIP 금지 규칙), 제품 `rhk103/dart` 쓰기 금지.
- 패키지 sha 검증: `sha256sum -c SHA256SUMS.txt` 전수 OK. `REPORT.md`·`r17a-from-r16g.patch`·`results/`·`scripts/`·`logs/` 포함 전체.
- **R16-G(v8.47) 대비 변화 요약(함께 고지)**:
  - 제품 후보: `shared.ts` +235/−38 · `app.ts` +11 · 신규 시험 F16(+678) — `r17a-from-r16g.patch`(`925283e6…`, 적용 tree `d98fa61f…`)
  - 신규 증거 필드(모두 추가형): `feasibleMinProof.arithmeticExclusionDispositions`·`unprovenArithmeticExclusionCount`·`minimumExactnessBasis`·`selectedAmountSetEntryCount`·`sameAmountCandidateProbeCount`·`candidateKeyCanonicalizationEntryCount`, `feasibleMaximumProof.maximumBestUpdateCount`·`maximumBestUpdateCopiedEntryCount`
  - HTTP: 10세트 → **11세트**(r17a 신규 12케이스 27checks, **관측 커버리지 누락 0**), r16a FIN-H27 타이머 교정본
  - 단위: 기존 지정 11파일 + 신규 F16 14건 = **172/172**, 골든63 `changedDocs 0`, 변이 **7/7 KILLED**(MUT-R16A-15 해소)
  - 512KB 초과 본문 **500 → 413**(`PAYLOAD_TOO_LARGE`)
- **R17-B/C/G 로 넘기는 사실**: R17-C 가 재판정할 원본 관측 필드는 `results/r17a-post/r17a-verify.json`·`r17a-observation-coverage.json` 및 각 회귀 세트 결과 JSON 에 있다. `searchSteps`·측정 시간 등 R16-G 계약과 달라진 관찰값은 위 §7.6 대로 실제 값이다. R17-C 의 기존 4,580 단언 계약은 본 트랙에서 수정하지 않았다.

---

*작성: 2027-01-01 KST · 담당 `D-03 P2-R17-A`(subagent) · 후보 commit `98ffbbd` · tree `d98fa61f` · PG 55483 FREE · `/workspace/dart` 무변경 · 민감정보 스캔 PASS_0_HITS*
