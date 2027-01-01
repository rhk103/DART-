# EXT-R17-C01 — 원래 업무 객체·필드 경로 대조(EXT-TF-01) · 79요구 전수 정정표

- 작성: 2027-01-01 (Asia/Seoul)
- 근거 외부 감사 의견: `v8.54-R17-TARGETED-REAUDIT` (`D03-R17-TARGETED-FIX-001`, 기준 시각 2027-01-01 13:53:09 KST, 대상 커밋 `da2174d87b5ae304aea4c9ce5cda9729d6a20292`)
- 결함: `EXT-TF-01` (MAJOR) — `build_h27_h30_observation_contract.py` 전역 `FIELD_MAP` 이 `st`·`fState`·`oState` 를 원래 시험 조건의 업무 객체와 다른 계층으로 매핑
- 대상: `R17-C v2` 원래 관측 계약의 미수집 79요구(FIN-H27~H30) → `v4` 관측 계약 경로
- 제품 후보(무수정): R17-G 격리 tree `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` · 제품 금융 알고리즘 변경 0 · 운영 DB 접촉 0 · `IAAS` 미혼합
- v4 계약: `r17fix-http-observation-contract-v4-h27-h30.json` (sha256 `0d2eac2b1db77a559f475f614a11b63a2e4f555e5e78eef430a62e586df7b2c7`)

## 0. 요약

| 항목 | 값 |
|---|---:|
| 원래 R17-C v2 요구(미수집) | 79 |
| v4 매핑 요구 | 79 (1:1, `mapped1to1=true`) |
| 원래 의미 경로와 불일치(수정 후) | **0** |
| 미매핑(unmapped) | **0** |
| 중복 매핑(duplicate) | **0** |
| v3 에서 실제로 틀렸던 요구 | **8** (아래 §2) |
| 나머지 검증 동등 요구 | 71 |
| 기대값·연산자·타입 변경 | 0 (8건 모두 `field` 경로만 교정) |
| 저장 관측 재평가 | 요구 158/158 · 관계 4/4 · 관측 24/24 (`02-C01-SEMANTIC-RECHECK.json`) |

## 1. 원래 업무 객체(source scope) → 관측 경로

`STATE_SOURCE_PATHS` (v8.54 §5.6 권장 구조 그대로):

| 원래 업무 객체 | `st` (`feasibleMinStatus`) | `fState` (`feasibilityState`) | `oState` (`optimizationState`) |
|---|---|---|---|
| `warning` (`w?.` · `pairW.`) | `financial.fields.feasibleMinStatus` | `financial.fields.feasibilityState` | `financial.fields.optimizationState` |
| `minimum_proof` (`proof?.`) | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibilityState` | `financial.fields.feasibleMinProof.optimizationState` |

그 밖의 원래 조건 연산자: `w?.feasibleMinProof?.reason`·`proof?.reason` → `financial.fields.feasibleMinProof.reason`, `w?.fundingComparison`·`pairW.fundingComparison` → `financial.fields.fundingComparison`, `w?.detail` → `messages.detail`, `res.json?.error` → `messages.error`, 타이밍 필드(`statuses`·`durations`·`wallMs`) → 관측 레코드 루트.

## 2. v3 → v4 경로 교정 8건 (EXT-TF-01 직접 확인분)

| # | R17-C 검사 | 원래 조건 | sourceScope | 수정 전 v3 판정 경로 | 수정 후 v4 판정 경로 |
|---:|---|---|---|---|---|
| 1 | `r16a/FIN-H27/1` `st` | `w?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `warning` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinStatus` |
| 2 | `r16a/FIN-H27/2` `st` | `w?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `warning` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinStatus` |
| 3 | `r16aBudget3/FIN-H28/0` `fState` | `proof?.feasibilityState === "NOT_ESTABLISHED"` | `minimum_proof` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` |
| 4 | `r16aBudget3/FIN-H28/0` `oState` | `proof?.optimizationState === "NOT_RUN"` | `minimum_proof` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` |
| 5 | `r16aBudget4/FIN-H29/0` `fState` | `proof?.feasibilityState === "PROVEN_FEASIBLE"` | `minimum_proof` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` |
| 6 | `r16aBudget4/FIN-H29/0` `oState` | `proof?.optimizationState === "PARTIAL"` | `minimum_proof` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` |
| 7 | `r16aBudget4/FIN-H30/0` `fState` | `proof?.feasibilityState === "PROVEN_FEASIBLE"` | `minimum_proof` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` |
| 8 | `r16aBudget4/FIN-H30/0` `oState` | `proof?.optimizationState === "PARTIAL"` | `minimum_proof` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` |

- v3 는 H27 C1·C2 에서 원래 최상위 `w.feasibleMinStatus` 를 내부 `feasibleMinProof.feasibleMinStatus` 로 읽었고, H28·H29·H30 C0 에서 원래 `proof.feasibilityState`·`proof.optimizationState` 를 최상위 `financial.fields.feasibilityState`·`financial.fields.optimizationState` 로 읽었다.
- v4 는 원래 R17-C v2 `condition` 에서 업무 객체(`w?.` / `proof?.`)를 먼저 읽어 경로를 정하고, 도출 경로와 매핑 필드가 다르면 생성 단계에서 즉시 중단한다(`SOURCE_PATH_MISMATCH`).
- 8건 모두 **기대값·연산자·타입은 v3/R17-C v2 원래 업무 기대 그대로**이며 바뀐 것은 `field` 경로뿐이다.
- 양방향 단일 계층 변조 반례(TF-C01-01~09)에서 v3 계약은 수용(결함 미검출)했고 v4 계약은 거부했다. 정상 대조(TF-C01-10)는 v4 도 158/158·4/4 유지.

## 3. 79요구 전수 대조표

- `원래 조건` 은 R17-C v2 계약의 `condition` 원문이다. `v3 판정 경로(수정 전)` 는 `da2174d8` 게시 v3 계약의 실제 `field`, `v4 판정 경로(수정 후)` 는 이번 v4 계약의 `field` 이다.
- `변경` 은 v3 대비 경로가 바뀐 경우 `**교정**`, 그 밖에는 `동등` 이다.

| # | R17-C 검사 | field | 원래 조건(v2 condition) | sourceScope | 원래 업무 객체·필드 | v3 판정 경로(수정 전) | v4 판정 경로(수정 후) | 변경 |
|---:|---|---|---|---|---|---|---|---|
| 1 | `r16a/FIN-H27/0` | `status` | `res.status !== 500 && [200,201,400].includes(res.status) (observed 200)` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 2 | `r16a/FIN-H27/0` | `bytes` | `bytes <= 512*1024 && bytes >= 480*1024` | `http_response` | `bytes` | `bytes` | `bytes` | 동등 |
| 3 | `r16a/FIN-H27/0` | `durationMs` | `res.durationMs < 15000` | `http_response` | `res.durationMs` | `durationMs` | `durationMs` | 동등 |
| 4 | `r16a/FIN-H27/1` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 5 | `r16a/FIN-H27/1` | `bytes` | `bytes <= 512*1024 && bytes >= 480*1024` | `http_response` | `bytes` | `bytes` | `bytes` | 동등 |
| 6 | `r16a/FIN-H27/1` | `durationMs` | `res.durationMs < 15000` | `http_response` | `res.durationMs` | `durationMs` | `durationMs` | 동등 |
| 7 | `r16a/FIN-H27/1` | `st` | `w?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `warning` | `w?.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinStatus` | **교정** |
| 8 | `r16a/FIN-H27/1` | `reason` | `["SEARCH_BUDGET_EXCEEDED","RECURSION_DEPTH_EXCEEDED"].includes(w?.feasibleMinProof?.reason)` | `warning.feasibleMinProof` | `w?.feasibleMinProof?.reason` | `financial.fields.feasibleMinProof.reason` | `financial.fields.feasibleMinProof.reason` | 동등 |
| 9 | `r16a/FIN-H27/2` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 10 | `r16a/FIN-H27/2` | `bytes` | `bytes <= 512*1024 && bytes >= 480*1024` | `http_response` | `bytes` | `bytes` | `bytes` | 동등 |
| 11 | `r16a/FIN-H27/2` | `durationMs` | `res.durationMs < 15000` | `http_response` | `res.durationMs` | `durationMs` | `durationMs` | 동등 |
| 12 | `r16a/FIN-H27/2` | `st` | `w?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `warning` | `w?.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinStatus` | **교정** |
| 13 | `r16a/FIN-H27/2` | `reason` | `["SEARCH_BUDGET_EXCEEDED","RECURSION_DEPTH_EXCEEDED","INCONSISTENT_EVIDENCE"].includes(w?.feasibleMinProof?.reason)` | `warning.feasibleMinProof` | `w?.feasibleMinProof?.reason` | `financial.fields.feasibleMinProof.reason` | `financial.fields.feasibleMinProof.reason` | 동등 |
| 14 | `r16a/FIN-H27/3` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 15 | `r16a/FIN-H27/3` | `bytes` | `bytes <= 512*1024 && bytes >= 480*1024` | `http_response` | `bytes` | `bytes` | `bytes` | 동등 |
| 16 | `r16a/FIN-H27/3` | `durationMs` | `res.durationMs < 15000` | `http_response` | `res.durationMs` | `durationMs` | `durationMs` | 동등 |
| 17 | `r16a/FIN-H27/3` | `reason` | `w?.feasibleMinProof?.reason === "AMBIGUOUS_ROW_IDENTITY" \|\| String(res.json?.error ?? "").includes("DUPLICATE_ARRAY_IDENTITY")` | `warning.feasibleMinProof` | `w?.feasibleMinProof?.reason` | `financial.fields.feasibleMinProof.reason` | `financial.fields.feasibleMinProof.reason` | 동등 |
| 18 | `r16a/FIN-H27/3` | `wcodes` | `wcodes = conflictWarnings(...).warnings.map(x => x.code)` | `warning_codes` | `conflictWarnings(...).warnings.map(x => x.code)` | `allWarningCodes` | `allWarningCodes` | 동등 |
| 19 | `r16a/FIN-H27/3` | `errorFull` | `String(res.json?.error ?? "").includes("DUPLICATE_ARRAY_IDENTITY") (full error text, not a 200-char slice)` | `error_message` | `res.json?.error` | `messages.error` | `messages.error` | 동등 |
| 20 | `r16a/FIN-H27/3` | `fullText` | `messages stored in full (untruncated detailFull/errorFull)` | `messages_invariant` | `messages stored in full (untruncated detailFull/errorFull)` | `messages.error` | `messages.error` | 동등 |
| 21 | `r16a/FIN-H27/4` | `statuses` | `statuses.every(s => s === 400) / 5 concurrent requests` | `request_timing` | `statuses (timing observation)` | `statuses` | `statuses` | 동등 |
| 22 | `r16a/FIN-H27/4` | `statuses` | `statuses.every(s => s === 400)` | `request_timing` | `statuses (timing observation)` | `statuses` | `statuses` | 동등 |
| 23 | `r16a/FIN-H27/4` | `durations` | `durations length == 5 (measured request durations)` | `request_timing` | `durations (timing observation)` | `durations` | `durations` | 동등 |
| 24 | `r16a/FIN-H27/4` | `durations` | `each duration int 0 <= d < 15000` | `request_timing` | `durations (timing observation)` | `durations` | `durations` | 동등 |
| 25 | `r16a/FIN-H27/4` | `durations` | `Math.max(...durations) < 15000` | `request_timing` | `durations (timing observation)` | `durations` | `durations` | 동등 |
| 26 | `r16a/FIN-H27/4` | `wallMs` | `wallMs < 30000` | `request_timing` | `wallMs (timing observation)` | `wallMs` | `wallMs` | 동등 |
| 27 | `r16a/FIN-H27/5` | `min` | `pairW.possibleTotalMin === 180 * EOK` | `warning` | `pairW.possibleTotalMin` | `financial.fields.possibleTotalMin` | `financial.fields.possibleTotalMin` | 동등 |
| 28 | `r16a/FIN-H27/5` | `max` | `pairW.feasibleMaximum === 270 * EOK` | `warning` | `pairW.feasibleMaximum` | `financial.fields.feasibleMaximum` | `financial.fields.feasibleMaximum` | 동등 |
| 29 | `r16a/FIN-H27/5` | `maxSt` | `pairW.feasibleMaximumStatus === "EXACT"` | `warning` | `pairW.feasibleMaximumStatus` | `financial.fields.feasibleMaximumStatus` | `financial.fields.feasibleMaximumStatus` | 동등 |
| 30 | `r16a/FIN-H27/5` | `fc` | `pairW.fundingComparison === "DEFINITE_EXCESS"` | `warning` | `pairW.fundingComparison` | `financial.fields.fundingComparison` | `financial.fields.fundingComparison` | 동등 |
| 31 | `r16aBudget3/FIN-H28/0` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 32 | `r16aBudget3/FIN-H28/0` | `st` | `proof?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `minimum_proof` | `proof?.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | 동등 |
| 33 | `r16aBudget3/FIN-H28/0` | `reason` | `proof?.reason === "SEARCH_BUDGET_EXCEEDED"` | `minimum_proof` | `proof?.reason` | `financial.fields.feasibleMinProof.reason` | `financial.fields.feasibleMinProof.reason` | 동등 |
| 34 | `r16aBudget3/FIN-H28/0` | `budget` | `proof?.searchBudget === 3` | `minimum_proof` | `proof?.searchBudget` | `financial.fields.feasibleMinProof.searchBudget` | `financial.fields.feasibleMinProof.searchBudget` | 동등 |
| 35 | `r16aBudget3/FIN-H28/0` | `steps` | `proof?.searchSteps === 4` | `minimum_proof` | `proof?.searchSteps` | `financial.fields.feasibleMinProof.searchSteps` | `financial.fields.feasibleMinProof.searchSteps` | 동등 |
| 36 | `r16aBudget3/FIN-H28/0` | `acc` | `proof?.acceptedInterpretations === 0` | `minimum_proof` | `proof?.acceptedInterpretations` | `financial.fields.feasibleMinProof.acceptedInterpretations` | `financial.fields.feasibleMinProof.acceptedInterpretations` | 동등 |
| 37 | `r16aBudget3/FIN-H28/0` | `fState` | `proof?.feasibilityState === "NOT_ESTABLISHED"` | `minimum_proof` | `proof?.feasibilityState` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` | **교정** |
| 38 | `r16aBudget3/FIN-H28/0` | `oState` | `proof?.optimizationState === "NOT_RUN"` | `minimum_proof` | `proof?.optimizationState` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` | **교정** |
| 39 | `r16aBudget3/FIN-H28/1` | `clb` | `w?.conservativeLowerBound === 270 * EOK` | `warning` | `w?.conservativeLowerBound` | `financial.fields.conservativeLowerBound` | `financial.fields.conservativeLowerBound` | 동등 |
| 40 | `r16aBudget3/FIN-H28/1` | `fc` | `w?.fundingComparison === "UNKNOWN"` | `warning` | `w?.fundingComparison` | `financial.fields.fundingComparison` | `financial.fields.fundingComparison` | 동등 |
| 41 | `r16aBudget3/FIN-H28/1` | `basis` | `w?.fundingComparisonBasis === "RANGE_UNCONFIRMED"` | `warning` | `w?.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | 동등 |
| 42 | `r16aBudget3/FIN-H28/1` | `detailFull` | `!String(w?.detail ?? "").includes("DEFINITE_EXCESS")` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 43 | `r16aBudget3/FIN-H28/1` | `errorFull` | `!String(res.json?.error ?? "").includes("DEFINITE_EXCESS")` | `error_message` | `res.json?.error` | `messages.error` | `messages.error` | 동등 |
| 44 | `r16aBudget3/FIN-H28/1` | `detailFull` | `String(w?.detail ?? "").includes("UNKNOWN(RANGE_UNCONFIRMED)")` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 45 | `r16aBudget3/FIN-H28/1` | `fullText` | `messages stored in full (untruncated detailFull/errorFull)` | `messages_invariant` | `messages stored in full (untruncated detailFull/errorFull)` | `messages.detail` | `messages.detail` | 동등 |
| 46 | `r16aBudget3/FIN-H28/2` | `maxSt` | `w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND"` | `warning` | `w?.feasibleMaximumStatus` | `financial.fields.feasibleMaximumStatus` | `financial.fields.feasibleMaximumStatus` | 동등 |
| 47 | `r16aBudget3/FIN-H28/2` | `max` | `w?.feasibleMaximum === null` | `warning` | `w?.feasibleMaximum` | `financial.fields.feasibleMaximum` | `financial.fields.feasibleMaximum` | 동등 |
| 48 | `r16aBudget3/FIN-H28/2` | `fmr` | `w?.feasibleMaximumRatioPercent === null` | `warning` | `w?.feasibleMaximumRatioPercent` | `financial.fields.feasibleMaximumRatioPercent` | `financial.fields.feasibleMaximumRatioPercent` | 동등 |
| 49 | `r16aBudget3/FIN-H28/2` | `pmr` | `w?.possibleMaxRatioPercent === 270` | `warning` | `w?.possibleMaxRatioPercent` | `financial.fields.possibleMaxRatioPercent` | `financial.fields.possibleMaxRatioPercent` | 동등 |
| 50 | `r16aBudget3/FIN-H28/2` | `kind` | `w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE"` | `warning` | `w?.possibleMaxRatioPercentKind` | `financial.fields.possibleMaxRatioPercentKind` | `financial.fields.possibleMaxRatioPercentKind` | 동등 |
| 51 | `r16aBudget3/FIN-H28/2` | `rur` | `w?.relaxedUpperBoundRatioPercent === 270` | `warning` | `w?.relaxedUpperBoundRatioPercent` | `financial.fields.relaxedUpperBoundRatioPercent` | `financial.fields.relaxedUpperBoundRatioPercent` | 동등 |
| 52 | `r16aBudget3/FIN-H28/2` | `detailFull` | `String(w?.detail ?? "").includes("실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 270.0%")` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 53 | `r16aBudget3/FIN-H28/2` | `detailFull` | `!/[·] 가능한 최대 비율/.test(String(w?.detail ?? ""))` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 54 | `r16aBudget3/FIN-H28/2` | `fullText` | `messages stored in full (untruncated detailFull/errorFull)` | `messages_invariant` | `messages stored in full (untruncated detailFull/errorFull)` | `messages.detail` | `messages.detail` | 동등 |
| 55 | `r16aBudget4/FIN-H29/0` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 56 | `r16aBudget4/FIN-H29/0` | `st` | `proof?.feasibleMinStatus === "CONSERVATIVE_ONLY"` | `minimum_proof` | `proof?.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | `financial.fields.feasibleMinProof.feasibleMinStatus` | 동등 |
| 57 | `r16aBudget4/FIN-H29/0` | `reason` | `proof?.reason === "SEARCH_BUDGET_EXCEEDED"` | `minimum_proof` | `proof?.reason` | `financial.fields.feasibleMinProof.reason` | `financial.fields.feasibleMinProof.reason` | 동등 |
| 58 | `r16aBudget4/FIN-H29/0` | `budget` | `proof?.searchBudget === 4` | `minimum_proof` | `proof?.searchBudget` | `financial.fields.feasibleMinProof.searchBudget` | `financial.fields.feasibleMinProof.searchBudget` | 동등 |
| 59 | `r16aBudget4/FIN-H29/0` | `steps` | `proof?.searchSteps === 5` | `minimum_proof` | `proof?.searchSteps` | `financial.fields.feasibleMinProof.searchSteps` | `financial.fields.feasibleMinProof.searchSteps` | 동등 |
| 60 | `r16aBudget4/FIN-H29/0` | `acc` | `proof?.acceptedInterpretations === 1` | `minimum_proof` | `proof?.acceptedInterpretations` | `financial.fields.feasibleMinProof.acceptedInterpretations` | `financial.fields.feasibleMinProof.acceptedInterpretations` | 동등 |
| 61 | `r16aBudget4/FIN-H29/0` | `fState` | `proof?.feasibilityState === "PROVEN_FEASIBLE"` | `minimum_proof` | `proof?.feasibilityState` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` | **교정** |
| 62 | `r16aBudget4/FIN-H29/0` | `oState` | `proof?.optimizationState === "PARTIAL"` | `minimum_proof` | `proof?.optimizationState` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` | **교정** |
| 63 | `r16aBudget4/FIN-H29/1` | `fc` | `w?.fundingComparison === "DEFINITE_EXCESS"` | `warning` | `w?.fundingComparison` | `financial.fields.fundingComparison` | `financial.fields.fundingComparison` | 동등 |
| 64 | `r16aBudget4/FIN-H29/1` | `basis` | `w?.fundingComparisonBasis === "LOWER_BOUND_EXCEEDS_FUNDING"` | `warning` | `w?.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | 동등 |
| 65 | `r16aBudget4/FIN-H29/1` | `detailFull` | `String(w?.detail ?? "").includes("DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING)")` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 66 | `r16aBudget4/FIN-H29/1` | `errorFull` | `String(res.json?.error ?? "").includes("DEFINITE_EXCESS")` | `error_message` | `res.json?.error` | `messages.error` | `messages.error` | 동등 |
| 67 | `r16aBudget4/FIN-H29/1` | `fmr` | `w?.feasibleMaximumRatioPercent === null` | `warning` | `w?.feasibleMaximumRatioPercent` | `financial.fields.feasibleMaximumRatioPercent` | `financial.fields.feasibleMaximumRatioPercent` | 동등 |
| 68 | `r16aBudget4/FIN-H29/1` | `kind` | `w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE"` | `warning` | `w?.possibleMaxRatioPercentKind` | `financial.fields.possibleMaxRatioPercentKind` | `financial.fields.possibleMaxRatioPercentKind` | 동등 |
| 69 | `r16aBudget4/FIN-H29/1` | `rur` | `w?.relaxedUpperBoundRatioPercent === 300` | `warning` | `w?.relaxedUpperBoundRatioPercent` | `financial.fields.relaxedUpperBoundRatioPercent` | `financial.fields.relaxedUpperBoundRatioPercent` | 동등 |
| 70 | `r16aBudget4/FIN-H29/1` | `detailFull` | `!/[·] 가능한 최대 비율/.test(String(w?.detail ?? ""))` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 71 | `r16aBudget4/FIN-H29/1` | `fullText` | `messages stored in full (untruncated detailFull/errorFull)` | `messages_invariant` | `messages stored in full (untruncated detailFull/errorFull)` | `messages.detail` | `messages.detail` | 동등 |
| 72 | `r16aBudget4/FIN-H30/0` | `status` | `res.status === 400` | `http_response` | `res.status` | `status` | `status` | 동등 |
| 73 | `r16aBudget4/FIN-H30/0` | `fState` | `proof?.feasibilityState === "PROVEN_FEASIBLE"` | `minimum_proof` | `proof?.feasibilityState` | `financial.fields.feasibilityState` | `financial.fields.feasibleMinProof.feasibilityState` | **교정** |
| 74 | `r16aBudget4/FIN-H30/0` | `oState` | `proof?.optimizationState === "PARTIAL"` | `minimum_proof` | `proof?.optimizationState` | `financial.fields.optimizationState` | `financial.fields.feasibleMinProof.optimizationState` | **교정** |
| 75 | `r16aBudget4/FIN-H30/0` | `max` | `w?.possibleTotalMax === 180 * EOK` | `warning` | `w?.possibleTotalMax` | `financial.fields.possibleTotalMax` | `financial.fields.possibleTotalMax` | 동등 |
| 76 | `r16aBudget4/FIN-H30/0` | `fc` | `w?.fundingComparison === "WITHIN"` | `warning` | `w?.fundingComparison` | `financial.fields.fundingComparison` | `financial.fields.fundingComparison` | 동등 |
| 77 | `r16aBudget4/FIN-H30/0` | `basis` | `w?.fundingComparisonBasis === "RELAXED_UPPER_BOUND_WITHIN_FUNDING"` | `warning` | `w?.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | `financial.fields.fundingComparisonBasis` | 동등 |
| 78 | `r16aBudget4/FIN-H30/0` | `detailFull` | `String(w?.detail ?? "").includes("WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING)")` | `warning_message` | `w?.detail` | `messages.detail` | `messages.detail` | 동등 |
| 79 | `r16aBudget4/FIN-H30/0` | `fullText` | `messages stored in full (untruncated detailFull/errorFull)` | `messages_invariant` | `messages stored in full (untruncated detailFull/errorFull)` | `messages.detail` | `messages.detail` | 동등 |

## 4. 검증 근거

- `02-C01-SEMANTIC-RECHECK.json`: `original_semantic_path_mismatches: 0` · `unmapped: 0` · `duplicate: 0` · 요구 `158/158` · 관계 `4/4` · 관측 `24/24` · 추가 표적 케이스 `10/10` · 기존 반례 11/11.
- 저장 관측값 6파일(`c01-http-observation/results/rerun` — R17-G 후보 트리 `d98fa61f…` 에서 수집된 값)을 그대로 재사용했다. HTTP·Node·DB54·Chromium 재실행 없음.
- 최상위 ↔ `feasibleMinProof` 상태값 교차 확인: 관측 18건 × 상태 3필드 = 54/54 일치(0 불일치). 이는 참고 교차 증거이며 계약 요구/관계 분모에 포함하지 않았다.
- 신규 관계는 추가하지 않았다(별도 분모 0/0). 원래 79요구에는 최상위와 proof 상태의 일치를 요구하는 조건이 없고, 이름이 비슷하다는 이유로 정상적으로 다를 수 있는 값을 강제하지 않는다(v8.54 §5.6).
- 비차단 MINOR(`EXT-TF-M01`·`M02`·`M05`·`M06` 의 문서/표현 항목 등)는 이번 C01 의미 경로 마무리 범위 밖으로 두고 후속 백로그로 분리했다. `M02`(실수 배타 상한)는 v3 와 동일하게 정수 도메인 `max-1` 보존을 유지한다.

