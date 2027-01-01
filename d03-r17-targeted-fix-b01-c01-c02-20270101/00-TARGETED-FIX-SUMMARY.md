# D-03 P2-R17 잔여 3건 최소 보완 — `EXT-R17-B01` · `EXT-R17-C01` · `EXT-R17-C02`

- 작성: 2027-01-01 (Asia/Seoul)
- 근거 감사 의견: `/workspace/downloads/d03-v848-audit-reply-20270101.txt` (v8.48 · `D03-P2R17-FINAL-AUDIT-001` · 기준 시각 2027-01-01 13:17:49 KST · 고정 커밋 `2d4c6670dc2a5aa5fff72f84f902737aa62e4d90`)
- 감사 결론: `CONDITIONAL` · `targeted_safety_rework_units = [EXT-R17-B01, EXT-R17-C01, EXT-R17-C02]` **3건만** 보완. 신규 대규모 `P2-R18`·`FV-03`·신규 검증 플랫폼 없음.
- 제품 후보 기준선(무수정): R17-G 격리 tree **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** · 누적 패치 `48682700…` · `artifacts/api-server/src/routes/admin/shared.ts` `2cd67bcea58d…`
- 경계: `/workspace/dart` 무수정(HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` 전후 동일) · 운영 DB 접촉 0 · `IAAS` 미혼합 · 격리 포트 `127.0.0.1:55487`(종료 후 FREE) · `rhk103/DART-` 게시 없음(로컬 패키지까지만).
- 산출물 위치: `/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101/`

## 0. 결과 요약

| 단위 | 지적 | 최소 보완 | 검증 결과 |
|---|---|---|---|
| **`EXT-R17-B01`** | 롤백 receipt 소비자의 스냅샷 최종화 확인 ↔ 실제 DB 복구 성공 의미 혼재 · 필수 지문/바이트/내구성 검증 공백 (`§7.1·§7.2`) | `r17b_receipt_consumer.mjs` v2 — `normalRecovery` 제거, `snapshotFinalizationVerified`·`databaseRecoveryStatus=NOT_ASSESSED_BY_RECEIPT_CONSUMER`·`operationalCutoverReady=false` 분리, SHA-256 64-hex 형상·바이트 정수/실제 길이·교체 후 지문·내구성 모순 검사, 운영 모드 `--require-external-run-id` 필수 | 반례 **23/23** 통과 — 결함 재현 13건(v1 전건 `accepted=true` → v2 전건 거부), 기존 거부/수용 10건 보존(RB-189 정상 스냅샷 최종화 확인·가드 `exitCode=2` 유지) |
| **`EXT-R17-C01`** | 기존 v2 관측 계약 177개 중 **미수집 79개**(FIN-H27~H30)에 금융 안전 판정 증거 잔존 (`§10`) | `r16a_verify.mjs`·`r16a_budget_verify.mjs` 에 R17-A 관측 레코드 모양(`check.observation`) 부착, 미수집 79요구를 **동일 기대값·연산자**로 `v3` 계약에 1:1 재매핑, 평가기에 `ANY_OF_OR` 추가 | R17-G 후보 트리(`d98fa61f`)에서 6개 suite 재실행 전건 PASS(78 HTTP 호출) · **158/158 요구 + 4/4 관계** 통과(79×2단계) · 관측 변조 10건 전건 거부 · 기존 v1 단언 **3,348/3,348** 무회귀 |
| **`EXT-R17-C02`** | 계약 재고정이 허용된 계측 필드 밖 EQ·금융 기대값까지 추종 가능 · F16-17 상위 재판정이 제품 관측값에 의존 (`§11·§12`) | `gen_r17g_contracts.py` — 사전 고정 `ALLOWED_MEASUREMENT_FIELDS={"w.feasibleMinProof.searchSteps"}` + 승인 ID 12개 allow-list, 그 외 EQ 불일치 `UNEXPECTED_CONTRACT_DELTA` 중단 · `r17g_http_eval.py` — F16-17 고정 독립 기준(180억·270억·±1원 6한계) 직접 결박 | 반례 **18/18** 통과 — 금액 1원/억 변조 시 원본 생성기는 기대값 자동 변경(180억·89억9999만9999원), 보완본은 중단·계약 미갱신. 최종 집계기 음성 대조 5/5(원본은 +1원 일관 이동 통과 → 보완은 `HTTP_OBSERVATION_CONTRACT_VIOLATION`) |
| **`R17-G` 제품 알고리즘 무변경** | 동결 기준선 보존 | 제품 추적 파일 수정 **0** — 보완 5파일은 전부 `rhk103/dart` 추적 밖 검증 도구/계약 | `/workspace/dart` HEAD·tree·status 무변경 · 누적 패치 적용 재구성 tree `d98fa61f…` 일치 · 변경 113파일 · DDL 0 (`evidence/r17g-product-unchanged-proof.json`) |

---

## 1. `EXT-R17-B01` — receipt 소비자 의미 분리·필수 관측 검증

### 원인 (v8.48 §7.1·§7.2)
1. 반환 구조 `{ accepted, normalRecovery: accepted === true }` 가 **스냅샷 파일 최종화 확인 성공**과 **실제 DB 정상 복구 완료**를 같은 불리언으로 보고했다. RB-189 정상 대조 스냅샷은 `mode=check · exitCode=2 · databaseOperationSucceeded=null · commitOutcome=NOT_STARTED · rollbackAllowed=false · operationalCutoverReady=false` — 롤백 완료가 아니라 검사 결과인데도 `normalRecovery=true` 였다.
2. 필수 지문을 Boolean 조건(`disk.observedSha256 && disk.observedSha256 !== actualSha256`)으로 비교해 `null` 은 거부했지만 **빈 문자열·`0` 같은 거짓값은 null 검사와 비교를 모두 통과**했다. `intended.bytes` 는 `typeof === "number"` 일 때만 대조했고 `disk.observedBytes`·`finalize.postReplace*` 는 대조하지 않았다.
3. 내구성은 디렉터리 fsync 두 필드만 확인해 `tempFileFsyncCompleted`·`postReplaceReadbackCompleted`·`finalSnapshotDurability` 와 `finalize` 대응 필드의 모순을 잡지 않았다. 외부 실행 ID 도 선택이었다.

### 최소 수정 (`b01-receipt-consumer/r17b_receipt_consumer.mjs`, `CONSUMER_ID=d03-r17b-finalization-receipt-consumer-v2`)
- **의미 분리**: `normalRecovery` 키 제거. 출력 계약 `verdict` · `snapshotFinalizationVerified` · `accepted` · `databaseRecoveryStatus="NOT_ASSESSED_BY_RECEIPT_CONSUMER"` · `operationalCutoverReady=false` · `externalRunIdBinding`(+`externalRunIdRequiredForOperationalUse=true`) · `reasons` · `evidence`. `evidence` 에 스냅샷의 원래 가드 의미(`snapshotGuardExitCode`·`snapshotMode`·`snapshotDatabaseOperationSucceeded`·`snapshotCommitOutcome`·`snapshotRollbackAllowed`·`snapshotLegacyCompatible`·`snapshotOperationalCutoverReady`)를 그대로 보존한다. **가드(`r17b-1`, `92a1ee18…`)는 무수정** — 스냅샷 `exitCode=2` 유지.
- **SHA-256 형상**: `intended.sha256`·`disk.observedSha256` 은 소문자 64-hex 만 허용. null 은 기존 `RECEIPT_OBSERVED_SHA_NULL`/`RECEIPT_INTENDED_SHA_NULL`, 그 밖의 빈 문자열·거짓값·형식 오류는 `…_SHA_INVALID`. 값 비교는 형상 통과 여부와 무관하게 실제 재계산 지문과 대조한다(`SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION`, `SNAPSHOT_CONTENT_NOT_INTENDED`).
- **바이트 수**: `intended.bytes`·`disk.observedBytes` 0 이상 정수 형상 + 실제 파일 길이 대조(`RECEIPT_*_BYTES_INVALID`, `SNAPSHOT_BYTES_NOT_INTENDED`, `SNAPSHOT_BYTES_STALE_VS_RECEIPT_OBSERVATION`). 재읽기 완료를 주장하면 `finalize.postReplaceBytes`·`postReplaceSha256` 도 실제 파일과 대조(`FINALIZE_POST_REPLACE_*`).
- **내구성 모순**: `durability(tempFileFsyncCompleted·directoryFsyncAfterReplaceCompleted·postReplaceReadbackCompleted·postReplaceReadbackStatus·finalSnapshotDurability)` ↔ `finalize(fileSynced·directorySyncedAfterReplace·postReplaceReadbackVerified·postReplaceReadbackStatus)` 불일치 시 `DURABILITY_EVIDENCE_CONTRADICTORY:<축>` → `REJECTED`. 모순 없이 미확인(directory fsync 실패 등)은 기존 계약대로 단일 사유 `["DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED"]` · `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED` 유지(RB-183 회귀 보존).
- **외부 실행 ID**: `--expect-run-id` 형식(`UUID_RE`) 검증(`RUN_ID_EXPECTED_INVALID`), 일치 시 `externalRunIdBinding=MATCHED`. CLI `--require-external-run-id` 를 주면 미지정을 `EXTERNAL_RUN_ID_REQUIRED` 로 거부(exit 3). 플래그 없는 일반 확인은 기존과 같이 최종화만 확인하되 `NOT_PROVIDED`·`operationalCutoverReady=false` 로 표시한다.
- 사용법: `node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json> [--expect-run-id <uuid>] [--require-external-run-id]` (exit 0 accepted · 3 not accepted · 2 usage).

### 반례 검증 (`verify_b01.mjs` → `results/b01-verification.json`, `logs/b01-verify.log`)
입력은 R17-G 게시 RB-189·RB-178·RB-183·RB-185 스냅샷·receipt 읽기 전용 복사본이다. **RB-189 게시 receipt 파일은 R17-B 하네스 RB-189 (b) 위조 단계 뒤 원복되지 않은 파일**(`disk.observedSha256=000…`)이므로, 정상 대조 입력은 같은 receipt 의 `observedSha256` 을 `intended.sha256 = 실제 파일 SHA = finalize.postReplaceSha256 = 04671fa7…`(6,381 B)로 둔 원래 정상 관측값으로 재구성했다(`fixtures/rb-189-baseline.receipt.json`, 실제 스냅샷 sha·byte·intended·postReplace 모두 일치 확인).

| 케이스 | 입력 | v1 원본 | v2 보완 | 판정 |
|---|---|---|---|---|
| B01-01 | RB-189 정상 스냅샷 + 실행 ID 일치 | exit 0 · `CONFIRMED_FINAL_SNAPSHOT` · **`normalRecovery=true`** | exit 0 · `CONFIRMED_FINAL_SNAPSHOT` · `snapshotFinalizationVerified=true` · `databaseRecoveryStatus=NOT_ASSESSED_BY_RECEIPT_CONSUMER` · `operationalCutoverReady=false` · `normalRecovery` 키 없음 · `evidence.snapshotGuardExitCode=2` · `snapshotMode=check` · `snapshotRollbackAllowed=false` | PASS |
| B01-02 | 운영 모드 + 실행 ID 일치 | accepted=true(플래그 미인식) | accepted=true · `externalRunIdBinding=MATCHED` | PASS |
| B01-03 | 운영 모드인데 실행 ID 없음 | **accepted=true** | exit 3 `REJECTED` · `EXTERNAL_RUN_ID_REQUIRED` | PASS (결함→차단) |
| B01-04 | 일반 확인 · 실행 ID 없음 | accepted=true | accepted=true · binding `NOT_PROVIDED` · 운영 사용 경고 필드 | PASS |
| B01-05 | `disk.observedSha256=""` | **accepted=true** | exit 3 · `RECEIPT_OBSERVED_SHA_INVALID`+`SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION` | PASS (결함→차단) |
| B01-06 | `intended.sha256=""` | **accepted=true** | exit 3 · `RECEIPT_INTENDED_SHA_INVALID`+`SNAPSHOT_CONTENT_NOT_INTENDED` | PASS (결함→차단) |
| B01-07 | 예상·관측 지문 모두 `""` | **accepted=true** | exit 3 · 두 형식 오류 | PASS (결함→차단) |
| B01-08 | `disk.observedSha256=0`(falsy) | **accepted=true** | exit 3 · `RECEIPT_OBSERVED_SHA_INVALID` | PASS (결함→차단) |
| B01-09 | `intended.bytes="6381"`(문자열) | **accepted=true** | exit 3 · `RECEIPT_INTENDED_BYTES_INVALID` | PASS (결함→차단) |
| B01-10 | `disk.observedBytes=6380`(실제 6,381) | **accepted=true** | exit 3 · `SNAPSHOT_BYTES_STALE_VS_RECEIPT_OBSERVATION` | PASS (결함→차단) |
| B01-11 | `disk.observedBytes=null` | **accepted=true** | exit 3 · `RECEIPT_OBSERVED_BYTES_INVALID` | PASS (결함→차단) |
| B01-12 | `durability.tempFileFsyncCompleted=false` ↔ `finalize.fileSynced=true` | **accepted=true** | exit 3 · `DURABILITY_EVIDENCE_CONTRADICTORY:TEMP_FILE_FSYNC` | PASS (결함→차단) |
| B01-13 | `durability.postReplaceReadbackCompleted=false` ↔ `finalize…Verified=true` | **accepted=true** | exit 3 · `DURABILITY_EVIDENCE_CONTRADICTORY:POST_REPLACE_READBACK` | PASS (결함→차단) |
| B01-14 | `finalSnapshotDurability=미확인 문구` ↔ directory fsync=true | **accepted=true** | exit 3 · `DURABILITY_EVIDENCE_CONTRADICTORY:FINAL_SNAPSHOT_DURABILITY` | PASS (결함→차단) |
| B01-15 | `finalize.postReplaceBytes=6380` | **accepted=true** | exit 3 · `FINALIZE_POST_REPLACE_BYTES_MISMATCH` | PASS (결함→차단) |
| B01-16 | `finalize.postReplaceSha256` 다른 값 | **accepted=true** | exit 3 · `FINALIZE_POST_REPLACE_SHA_MISMATCH` | PASS (결함→차단) |
| B01-17 | 스냅샷 1바이트 사후 변조 | rejected(STALE·BYTES_NOT_INTENDED) | 동일 rejected | PASS (보존) |
| B01-18 | RB-183 실제 저장 입력(디렉터리 fsync 실패) | `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED` · `["DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED"]` | 동일 verdict·동일 단일 사유 + 의미 분리 필드 | PASS (보존) |
| B01-19 | RB-178 실제 저장 입력(재읽기 EIO) | rejected · `READBACK_STATUS_UNAVAILABLE`·`RECEIPT_OBSERVED_SHA_NULL` | 동일 rejected(+바이트 형상) | PASS (보존) |
| B01-20 | RB-185 실제 저장 입력(최종화 150ms 지연·정상) | accepted | accepted(최종화 확인만) · 의미 분리 필드 | PASS (보존) |
| B01-21 | 게시된 RB-189 (b) 위조 receipt | rejected | 동일 rejected | PASS (보존) |
| B01-22 | 다른 실행 UUID 로 `--expect-run-id` | rejected | rejected · `RUN_ID_EXPECTED_MISMATCH` · binding MISMATCH | PASS (보존) |
| B01-23 | 형식 오류 실행 ID(`not-a-uuid`) | rejected | rejected · `RUN_ID_EXPECTED_INVALID` · binding INVALID | PASS |

- **23/23 통과** (`allPass=true`) · 결함 재현 케이스 13건: v1 수용 **13/13** → v2 수용 **0/13**.
- 기준선 판정 샘플: `b01-receipt-consumer/results/b01-baseline-verdict.json`.
- 패치: `r17b_receipt_consumer.patch` (`feb72b08…` patched / patch `15495c81…`).

---

## 2. `EXT-R17-C01` — FIN-H27~H30 미수집 금융 관측 79개 보완

### 원인 (v8.48 §10)
R17-G v2 관측 계약은 `r17a` 스위트 레코드 모양으로 FIN-H21~H26 98요구를 1:1 재매핑했지만, R17-A 관측 스위트가 재실행하지 않은 **FIN-H27(idx 0~5)·FIN-H28·FIN-H29·FIN-H30 의 79요구**는 `NOT CAPTURED` 였다. 그중 `feasibleMinStatus`·`reason`·`feasibilityState`·`optimizationState`·`acceptedInterpretations`·`fundingComparison`·`fundingComparisonBasis`·`conservativeLowerBound`·`feasibleMaximum(Status/Ratio)`·`relaxedUpperBoundRatioPercent`·`possibleMaxRatioPercent(Kind)`·`detail`·`error` 원문 등 금융 안전 판정 증거가 포함된다.

### 최소 수정
1. **관측 캡처(`c01-http-observation/r16a_verify.mjs`, `r16a_budget_verify.mjs`)** — R17-A(`r17a_verify.mjs`)의 `FINANCIAL_FIELDS`·`financialObservation()`·`observationOf()` 를 그대로 재사용해 FIN-H27 C0~C5, FIN-H28 C0~C2, FIN-H29 C0~C1, FIN-H30 C0 의 각 검사에 `check.observation` 을 부착한다. 기존 `detail`·검사명·통과 조건은 **한 글자도 바꾸지 않았다**(기존 v1 단언 3,348건 무회귀). FIN-H27 C4(동시 5요청)는 `{statuses,durations,maxDuration,wallMs,prepareDurations}` 타이밍 관측 객체, FIN-H27 C3(중복 신원 오류)는 `messages.error` 전문과 `allWarningCodes` 를 보존한다.
2. **v3 관측 계약(`build_h27_h30_observation_contract.py` → `r17fix-http-observation-contract-v3-h27-h30.json`)** — R17-G `r17g-http-observation-remap.json` 의 `notCaptured` **79항목을 원문 그대로 순회**해 R17-C v2 계약의 원래 요구(기대값·연산자·타입)를 R17-A 레코드 경로로 1:1 매핑한다(12검사 · 요구 **79** · 관계 **2** · `mapped1to1=true`, 매핑표 `remapDisclosure` 79행 전부 기록). 기대값은 제품 관측에서 가져오지 않고 **R17-C v2 계약의 원래 업무 기대값**을 승계한다. 조정은 다음뿐이며 전부 `remapDisclosure` 에 공개했다: 시간 필드(`durationMs·durations·wallMs`)는 레코드 모양에 맞춰 `type: number`(값·범위 유지) · 정수 배타 상한 `< max` 는 `max-1` 로 보존(예: 0≤d<15000 → `{min:0,max:14999}`) · `fullText` 불변식은 메시지 원문 `FULL_TEXT_NOT_TRUNCATED` 로 적용 · FIN-H30 `max` 는 원 조건(`possibleTotalMax === 180억`)대로 `financial.fields.possibleTotalMax` 로 매핑.
3. **평가기 `ANY_OF_OR`(`c02-expectation-independence/r17g_http_eval.py`, C02 패치와 같은 파일)** — FIN-H27 C3 의 원 요구 `ANY_OF_OR(reason == AMBIGUOUS_ROW_IDENTITY OR errorFull CONTAINS DUPLICATE_ARRAY_IDENTITY)` 를 관측 레코드 루트에서 그대로 평가한다(원 평가기는 필드 누락으로 오판 — `C01-00`).

### 검증 — 격리 재실행 + 평가 (`results/c01-rerun-evidence.json`, `c01-h27-h30-evaluation.json`, `c01-counterexample-verification.json`)
- 환경: `/workspace/dart` 읽기 전용 사본 + `cumulative-r17-from-head.patch` 적용 → **tree `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` 일치**(추적 1,507 · HEAD 대비 113파일) → `build.mjs` 재빌드 → 격리 PostgreSQL **18.7** `127.0.0.1:55487` (초기화 45테이블, 실행마다 `pg_ctl -m fast stop`, `portFree=true`, `postmaster.pid` 없음).
- 실행: 보완 시험기로 6 suite — `r16a-post/fs` 각 **7/7 cases · 19/19 checks**(HTTP 31회씩) · `r16a-budget3-post/fs` 각 **1/1 · 3/3**(3회씩) · `r16a-budget4-post/fs` 각 **2/2 · 3/3**(5회씩) = **6/6 rc 0 · 50/50 checks · HTTP 78회**.
- 평가: `eval_h27_h30.py` → **요구 158/158 (79×post·fs) · 관계 4/4 (2×2) · 검사 24/24 관측 존재 · 위반 0 · `allVerified=true`**.
- post/fs 업무 상태 일치 확인(감사 §10.2 교차값과 동일):
  - FIN-H27 C0 200(행 수 최대형, bytes 491,520~524,288) · C1/C2 400 `CONSERVATIVE_ONLY`(`SEARCH_BUDGET_EXCEEDED`/`INCONSISTENT_EVIDENCE`) · C3 400 `DUPLICATE_ARRAY_IDENTITY` · C4 동시 5건 전건 400·`max(durations)≤wallMs` · C5 180억/270억 EXACT `DEFINITE_EXCESS`
  - FIN-H28 400 · `CONSERVATIVE_ONLY` · `searchBudget 3/searchSteps 4` · `acceptedInterpretations 0` · `NOT_ESTABLISHED/NOT_RUN` · `conservativeLowerBound 270억 > 조달 200억`이어도 **`UNKNOWN/RANGE_UNCONFIRMED`**(DEFINITE_EXCESS 문구 부재) · `RELAXED_UPPER_BOUND` · `feasibleMaximum=null` · `feasibleMaximumRatioPercent=null` · `possibleMaxRatioPercent 270` · `relaxedUpperBoundRatioPercent 270` · 완화 라벨 문구
  - FIN-H29 400 · `PROVEN_FEASIBLE/PARTIAL` · `acceptedInterpretations 1` · 보수 하한 70억 > 조달 60억 → **`DEFINITE_EXCESS/LOWER_BOUND_EXCEEDS_FUNDING`** · `feasibleMaximumRatioPercent=null` · `relaxedUpperBoundRatioPercent 300`
  - FIN-H30 400 · `PROVEN_FEASIBLE/PARTIAL` · **`possibleTotalMax 180억 ≤ 조달 300억 → WITHIN/RELAXED_UPPER_BOUND_WITHIN_FUNDING`**
- 반례 11케이스 전건 PASS: 기준선 통과 외에 ① H28 `conservativeLowerBound` 변조 ② H30 `possibleTotalMax` 변조 ③ H29 `fundingComparisonBasis` 변조 ④ H27 C3 오류 원문에서 `DUPLICATE_ARRAY_IDENTITY` 제거(ANY_OF_OR 두 분기 미충족) ⑤ H28 C0 `financial=null` ⑥ H27 C4 `wallMs` 를 `max(durations)` 미만으로 변조(관계 위반) ⑦ H27 C5 `feasibleMaximum` 270억+1원 ⑧ H28 C2 `possibleMaxRatioPercent 270→271` ⑨ H29 C1 `feasibleMaximumRatioPercent null→300` → 전부 정확 필드·코드로 거부. `C01-00` 원 평가기는 `ANY_OF_OR` 요구를 `HTTP_OBSERVATION_FIELD_MISSING` 으로 오판(평가기 확장 필요 증명).
- **기존 계약 무회귀**: 새 6결과 파일을 R17-G 매트릭스에 투입(원 스크립트) → `HTTP_ASSERTION 3,348/3,348 · PAIR 36/36 · 관측 324/324 · 관계 40/40 · failClosedErrors 0`.

---

## 3. `EXT-R17-C02` — 기대값 독립성(재고정 allow-list · F16-17 고정 독립 기준)

### 원인 (v8.48 §11·§12)
- `gen_r17g_contracts.py` 의 `if not ok: if op == "EQ": … it["fields"][fi] = [path, op, obs]` 는 EQ 불일치면 경로가 무엇이든 관측값으로 기대값을 다시 썼고, 사유도 일괄 `SEARCH_STEPS_COST_ACCOUNTING_DELTA` 로 기록했다. 향후 금액·판정 기대값이 어긋나도 "새 정상값"으로 받아들일 수 있었다.
- `r17g_http_eval.py` 의 `CASES_ORACLE_MATCH` 는 각 사례의 관측 `possibleTotalMin`/`feasibleMaximum` 을 읽어 판정을 **제품 관측값으로 다시 계산**했고, 관측값이 고정 독립 기준(180억·270억)과 같은지, 조달금액 6개가 정확히 ±1원 목록인지 강제하지 않았다.

### 최소 수정
1. **`gen_r17g_contracts.py`** (`c02-expectation-independence/`, 패치 `gen_r17g_contracts.patch`):
   - `ALLOWED_MEASUREMENT_FIELDS = {"w.feasibleMinProof.searchSteps"}` · `APPROVED_MEASUREMENT_DELTA_IDS` = R17-G 공개 델타의 searchSteps **12개 단언 ID 사전 고정 목록**(결과 파일에서 추출하지 않음).
   - `allowed_expectation_refix()`: `op != "EQ" or path not allowed or assertion_id not in approved` → `SystemExit("UNEXPECTED_CONTRACT_DELTA: …")` 즉시 중단(계약 파일 미갱신). 측정값·기대값은 `int` 이고 음수 불가(`INVALID_MEASUREMENT`). 기존 FIN-H27 C4 타이머 구조 델타 분기는 종전의 좁은 조건(`r16a/FIN-H27/k=4/post` 의 `nameSha256·detailKeys`) 그대로만 허용.
   - 델타 공개 JSON 에 `automaticExpectationRefixPolicy`(허용 필드·승인 ID·규정) 기록.
2. **`r17g_http_eval.py`** (`c02-expectation-independence/`, 패치 `r17g_http_eval.patch`):
   - 고정 독립 상수 `F16_17_INDEPENDENT_MIN=18,000,000,000` · `MAX=27,000,000,000` · `F16_17_FIXED_LIMITS=(17,999,999,999, 18,000,000,000, 18,000,000,001, 26,999,999,999, 27,000,000,000, 27,000,000,001)`.
   - `CASES_ORACLE_MATCH`: ① 선언된 `independentOracle` 자체가 고정값과 일치해야 ② `cases[].limit` 집합이 고정 6한계와 정확히 일치해야 ③ 각 사례 관측 `possibleTotalMin`·`feasibleMaximum` 이 고정 독립 기준과 **정확히** 같아야 ④ 최종 판정 기대값은 관측 최소·최대가 아니라 **고정 독립 기준**과 `limit` 으로 계산해 관측·선언 `fundingComparison/Basis` 와 대조. 하나라도 어긋나면 `HTTP_OBSERVATION_RELATION_VIOLATION`.

### 반례 검증 (`verify_c02.py` → `results/c02-verification.json`, `logs/c02-verify.log` — **18/18 PASS**)

**A. 계약 재고정 가드 (7/7)**

| 케이스 | 입력(관측 변조) | 원본 생성기 | 보완 생성기 | 판정 |
|---|---|---|---|---|
| GEN-01/02 | R17-G 게시 결과 그대로 | rc 0 · 게시 계약 동일 · 델타 13 | rc 0 · 게시 계약 동일 · 델타 13(검색 12+타이머 1) · 정책 기록 존재 | PASS |
| GEN-03 | `FIN-H21.C0.max` 270억→180억 | rc 0 · **기대값 `after=180억` 으로 재고정** | **rc 1 `UNEXPECTED_CONTRACT_DELTA: FIN-H21.C0.max`** · 계약 파일 sha 불변 | PASS |
| GEN-04 | `FIN-H21.C0.min` 90억→90억-1원 | rc 0 · **`after=89억9999만9999원` 재고정** | rc 1 `UNEXPECTED_CONTRACT_DELTA: FIN-H21.C0.min` | PASS |
| GEN-05 | 승인 12개 중 `R10B-01…searchSteps` 7→8 | (허용) | rc 0 · 델타 before 6 → after 8 기록(허용 경로 보존) | PASS |
| GEN-06 | 승인 목록 밖 searchSteps(`R10B-11.C0`) 1→2 | rc 0 허용 | rc 1 `UNEXPECTED_CONTRACT_DELTA: R10B-11.C0.w.feasibleMinProof.searchSteps` | PASS |
| GEN-07 | 승인 필드지만 `searchSteps=-1` | — | rc 1 `INVALID_MEASUREMENT: … before=6 after=-1` | PASS |

**B. F16-17 독립 기준 결박(6/6, 실제 R17-A 관측 사용)**

| 케이스 | 입력 | 원본 평가기 | 보완 평가기 | 판정 |
|---|---|---|---|---|
| EVAL-01 | 실제 F16-17 관측 기준선 | 위반 0 | 위반 0 | PASS |
| EVAL-02 | 관측 최소·최대·판정을 **+1원 일관 이동**(18,000,000,001 / 27,000,000,001, 자기 일관) | **위반 0 (통과)** | `CASES_ORACLE_MATCH` 위반 | PASS |
| EVAL-03 | 조달금액 1건을 최소-2원으로 변조(자기 일관) | **위반 0 (통과)** | `CASES_ORACLE_MATCH` 위반 | PASS |
| EVAL-04 | 실현 최소 1원만 오관측(판정 그대로) | 위반 1 | 위반 1 | PASS |
| EVAL-05 | `fundingComparisonBasis` 누락(`__ABSENT__`) | 위반 2 | 위반 2 | PASS |
| EVAL-06 | `independentOracle.max` 를 180억으로 변조(요구 기대도 함께 변조) | **위반 0 (통과)** | `CASES_ORACLE_MATCH` 위반 | PASS |

**C. 최종 집계기(실제 `make_final_gate_matrix_r17g.py` `check_r17a`) 음성 대조 (5/5)**

| 케이스 | 입력 변조 | 결과 |
|---|---|---|
| MATRIX-01 | 보완 평가기로 R17-G 기준선 재실행 | rc 0 · `failClosedRejected=false` · 324/324 · 40/40 (무회귀) |
| MATRIX-02 | F16-17 관측 +1원 일관 이동 | **원본 평가기 집계기: rc 0 통과(`rejected=false`)** → **보완 평가기 집계기: rc 1 `HTTP_OBSERVATION_CONTRACT_VIOLATION`**(관계 39/40) |
| MATRIX-03 | 제품 금융금액 1원 오관측(`FIN-H21 feasibleMaximum 270억-1`) | rc 1 `HTTP_OBSERVATION_CONTRACT_VIOLATION` (요구 322/324) |
| MATRIX-04 | 금융 판단 근거 누락(`FIN-H21 fundingComparisonBasis=__ABSENT__`) | rc 1 `HTTP_OBSERVATION_CONTRACT_VIOLATION` (요구 322/324) |
| MATRIX-05 | 허용하지 않은 기대값 변경(F16-17 `independentOracle.max` 270억→180억) | rc 1 `HTTP_OBSERVATION_CONTRACT_VIOLATION` (요구 322/324) |

---

## 4. `R17-G` 제품 금융 알고리즘 무변경 증명 (`evidence/r17g-product-unchanged-proof.json`)

| 항목 | 값 |
|---|---|
| `/workspace/dart` HEAD / tree | `2d06f5234018261301610ca72474a69fda299223` / `95eee996c889d0c798efe51148efaf2d13bf49b8` (작업 전후 동일) |
| `/workspace/dart` status | `?? BLOCKED.md`, `?? reports/` (R17-G patch-verification.json 기록과 동일, 변경 0) |
| 누적 패치 sha256 | `48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076` (감사 보고 기준값과 일치) |
| 재구성 후보 tree (스크래치 사본 + 누적 패치) | **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** (일치) · 추적 1,507 · HEAD 대비 113파일 · DDL 0 |
| `shared.ts` sha256 | `2cd67bcea58d2c7f31e7ece8650da5e81a9d9c35a0be8d559125111bdff4c255` (감사 보고 기준값과 일치) |
| 수정한 도구 경로가 제품 추적 파일인가 | **0건** — 5개 도구(`scripts/r17b_receipt_consumer.mjs`, `scripts/r16a_verify.mjs`, `scripts/r16a_budget_verify.mjs`, `scripts/gen_r17g_contracts.py`, `scripts/r17g_http_eval.py`)는 모두 저장소 밖 검증 자산. 제품 코드·테스트·패치 diff **0** |
| 가드 `rollback_guard.mjs` (`r17b-1`) | 무수정 `92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015` (감사 보고 기준값 일치) |
| 원본 도구 sha256 | 소비자 v1 `14ba3a3e757a…`(감사 보고 `receipt_consumer_sha256` 일치) · `r16a_verify.mjs` `7e841198…` · `r16a_budget_verify.mjs` `bd2ba092…` 등 — 원본 파일 무수정(패치는 별도 사본) |
| 격리 포트 | `127.0.0.1:55487` — 6회 실행 후 FREE · `postmaster.pid` 없음 · 운영 DB 접촉 0 |

## 5. 패키지 구성 · 무결성

```
00-TARGETED-FIX-SUMMARY.md               (이 문서)
01-AUDIT-REQUEST.md                       (재감사 요청서)
SHA256SUMS.txt                            (자기 제외)
sensitive_scan.py · evidence/sensitive-scan.json   (PASS_0_HITS)
evidence/r17g-product-unchanged-proof.json         (제품 무변경·후보 재구성 증명)
b01-receipt-consumer/
  r17b_receipt_consumer.mjs (v2) · r17b_receipt_consumer.patch
  verify_b01.mjs · results/b01-verification.json · results/b01-baseline-verdict.json · logs/b01-verify.log
  fixtures/ (RB-189 스냅샷·게시 위조 receipt·재구성 정상 receipt, RB-178/183/185 실제 입력, v1 원본 소비자)
c01-http-observation/
  r16a_verify.mjs · r16a_verify.patch · r16a_budget_verify.mjs · r16a_budget_verify.patch
  build_h27_h30_observation_contract.py · r17fix-http-observation-contract-v3-h27-h30.json
  eval_h27_h30.py · verify_c01.py · logs/c01-verify.log
  results/c01-rerun-evidence.json · c01-h27-h30-evaluation.json · c01-counterexample-verification.json
  results/rerun/ (보완 시험기로 격리 재실행한 6개 결과 JSON+summary)
c02-expectation-independence/
  gen_r17g_contracts.py · gen_r17g_contracts.patch
  r17g_http_eval.py · r17g_http_eval.patch
  verify_c02.py · results/c02-verification.json · logs/c02-verify.log
```

- 핵심 파일 sha256: `r17b_receipt_consumer.mjs` `feb72b08…` · `r16a_verify.mjs` `c7e87cf5…` · `r16a_budget_verify.mjs` `61c6cfb4…` · v3 계약 `40beb30b…` · `gen_r17g_contracts.py` `5fd3447f…` · `r17g_http_eval.py` `594beced…` · 무변경 증명 `1c08d864…`
- 민감정보 사전 스캔: **`PASS_0_HITS`** (`evidence/sensitive-scan.json`)
- `SHA256SUMS.txt`: 자기 제외 전 파일, `sha256sum -c` 전건 OK
- 원본 R17-G/R17-A/R17-B/R17-C 패키지·감사 원문은 읽기 전용으로만 사용(무수정)

## 6. 투명 고지 · 한계

1. **RB-189 게시 receipt 는 하네스 (b) 위조 파일이 남은 것** — R17-B `r17b_rb_verify.mjs` RB-189 (b) 단계가 `disk.observedSha256` 을 `0…0` 으로 바꾼 receipt 를 원복하지 않았다. 정상 대조 입력은 같은 receipt 에서 `observedSha256` 을 `intended.sha256 = 실제 파일 SHA = finalize.postReplaceSha256 = 04671fa7…`(6,381 B 일치)로 둔 **재구성 정상 receipt** 로 만들었으며 `fixtures/rb-189-baseline.receipt.json` 으로 고정했다. 이 재구성 사실은 `b01-verification.json.fixtures` 에 기계 기록했다.
2. **C01 재실행 환경** — `/workspace/dart` 는 수정하지 않고 스크래치 사본에 누적 패치를 적용(tree `d98fa61f…` 일치)해 api dist 를 재빌드하고 격리 PG 18.7(`127.0.0.1:55487`)에서 `r16a`·`r16a-budget3`·`r16a-budget4` 3개 suite 의 post/fs 6회만 실행했다(전체 11 suite·전체 node 시험 재실행 아님). 결과 JSON 의 `tree` 필드는 스크래치 경로다. build 스탬프의 `commit=2d06f52` 는 사본 `.git` HEAD 표시(빌드 스크립트가 git HEAD 를 읽음)이며 소스 내용은 누적 패치 적용분이다.
3. **C01 기대값은 완화하지 않았다** — 79요구는 R17-C v2 계약의 원래 기대값·연산자를 그대로 승계했다. 레코드 모양 적응으로 (i) 시간 필드 타입을 `number` 로 정규화, (ii) 배타 상한을 `max-1` 로 보존, (iii) `fullText` 를 `FULL_TEXT_NOT_TRUNCATED` 원문 검사로 적용, (iv) FIN-H27 C3 `ANY_OF_OR` 를 평가기에 추가했다(전부 `remapDisclosure` 에 79행 공개). 원본 평가기는 이 연산자를 지원하지 않아 보완 평가기로 평가했다.
4. **C01 은 `r17a` 스위트에 이어 `r16a` 계열 4 시나리오만 보완** — 감사 권고 ①(기존 4 시나리오 재사용)에 한정했고 다른 미수집(다른 세트) 없음: 79개 전부가 H27~H30 이었다. 79요구 1:1 매핑으로 `notCaptured` 를 0으로 만든 것은 **이 네 시나리오에 한정**이며, `r17g-http-observation-remap.json` 파일 자체(역사 증거)는 수정하지 않았다.
5. **C02 생성기 정책** — 자동 재고정 허용은 **searchSteps 12개 승인 ID + FIN-H27 타이머 구조 1건**뿐이다. 측정값이 바뀌어도 승인 ID 가 아닌 searchSteps(`R10B-11.C0` 등)는 중단한다(보수적). 향후 정당한 측정 변경이 생기면 결과를 따라 바꾸는 대신 **사전 목록을 사람이 승인·갱신**해야 한다.
6. **운영·게시 없음** — `rhk103/DART-` 게시·제품 병합·운영 DB·배포·실발송 0. 이 패키지는 로컬 산출물이며, 외부 감사 의견(`CONDITIONAL`)은 **승인이 아니다**(`approval_issued=false`, `operationalCutoverReady=false`). `EXT-R17-M01~M03` MINOR 및 감사 §17·§21 의 나머지 초기화 항목(독립 재구성·기존 변이 127/122·FV-02.1·타 금융 모듈·오염 모집단·운영 준비·격리 종단)은 이번 범위 밖으로 유지한다.
7. **스크래치 정리** — 검증용 스크래치(`/workspace/.tmp/d03_r17fix`, PG sysroot·사본 트리) 삭제, B01 하네스가 임시로 재구성한 `/workspace/.tmp/d03_r17g` receipt 경로 정리, 포트 `55487` FREE 확인.
