# D-03 P2-R17-C — 게이트·단언 계약 교정 보고서 (`EXT-R16-06` · `EXT-R16-07` · `EXT-R16-M01~M02`)

- 작성일: 2027-01-01 (KST)
- 대상 감사 의견서: `/workspace/downloads/d03-v847-audit-reply-20270101.txt` (`3,062줄`, v8.47, `D03-P2R16-FINAL-AUDIT-001`) — **`EXT-R16-06`(MAJOR)** · **`EXT-R16-07`(MAJOR)** · **`EXT-R16-M01~M02`(MINOR)** · CG-41~60 제안(§19.4)
- 기준선(읽기 전용, 무수정): `/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/` (`gate_evaluator_r16.py` `5f7a6e23…`, `make_final_gate_matrix_r16g.py` `d70d3f4c…`)
- 평가 대상 후보 증거 루트(읽기 전용, 무수정): `/workspace/downloads/d03-p2r16-g-final-integrated-20270101/` — tree digest `d405dda7bac37778042c5731b8942a4295d3800fd3166570851b64d7cabb645c` (1,376파일)
- 동결 기준선(읽기 전용, 무수정): `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/` — tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일)
- 산출물: `/workspace/downloads/d03-p2r17-c-gate-assurance-20270101/`
- 경계: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md`, `?? reports/` 전후 동일(무수정). `rhk103/dart` 쓰기 0 · 운영 DB 0 · IAAS 접촉 0 · 외부 GitHub 푸시 0 · PostgreSQL 미기동(정적·합성 매트릭스 평가). `__pycache__` 0.

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (`gate_evaluator_r17.py`, 동결 R10-G, 39게이트) | **39/39 통과** · `failedGates=[]` · `overallState=EVIDENCE_CONDITIONS_MET` · 상태분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `evaluatedBaseline.evaluatorSha256=df4b9792…`(= 실제 `scripts/gate_evaluator_r17.py`) · `candidateStage=R17` · `evidenceRootId=R17-CURRENT-CANDIDATE` |
| GT 자체시험 (`gt_self_test_r17.py`) | **GT-01~66 66/66 DETECTED · 82 subcase** (16·16·14·7·7·6) · `realEvidenceUnchanged=true` · `behaviorAssurance` 불리언 **33개 전부 true** · `literalPassPatternMatches=0` · evaluator sha `df4b9792…` / runner sha `d6fbb49b…` / contract sha `114f9b64…` 결박 |
| HTTP 고정 단언 계약 (v1, 4,580건 — R16-G 계약 유지 + v2 관측 계약 병행) | 10세트×post/fs=20파일 · 등록 단언 **4,580건** — R17-C v2 계약에서 r16a 계열 관측 필드 미기록으로 82건 미검증(`assertionsVerified=4498`) → fail-closed (`HTTP_ASSERTION_CONTRACT_INCOMPLETE`) |
| **`EXT-R16-06`** HTTP 관측 필드 1:1 계약 v2 | 대응표 `assertion_field_mapping_r17.json`: **검사 179개(10세트)** · v2 전수 계약 **25검사(r16a·r16aBudget3·r16aBudget4)** · **요구 177개(기존 기록 96 / R16-G 미기록 81)** · **관계 15개** · **조건 총 1,866행, 미매핑 0** · 기존 7세트(154검사)는 v1 계약 유지 + 조건 식별자 정적 스캔 509개 중 미기록 129개 공개. R16-G 증거 재판정: 요구 354건(177×2페이즈) 중 **검증 192 · 미기록 162**(=81×2) · 관계 30건 중 검증 4 · `HTTP_OBSERVATION_FIELD_MISSING` 187(요구 162+관계 피연산자 25) · `HTTP_OBSERVATION_KEYS_MISMATCH` 40 · `observationContractSatisfied=false`(fail-closed) |
| **`EXT-R16-07`** ① 시간 계약 | 측정시간 고정값 결박 **0건**. 임계값·관계만 강제: `durationMs` 0≤d<15000(FIN-H26 <10000) · `durations` 길이 5·각 원소 0≤d<15000·`max(durations)<15000` · `wallMs` 0≤w<30000 · **`max(durations) ≤ wallMs`**(허용오차 0, `batchWallMs ≥ maxRequestMs`) · **`summary.startedAt ≤ summary.finishedAt`**(20파일 전건). R16-G 실측에서 **FIN-H27 동시 5요청 위반 검출**: post `max(durations)=54ms > wallMs=39ms`, fs `50ms > 39ms` → `HTTP_TIME_CONTRACT_VIOLATION` 2건(EXT-R16-03 타이머 측정 구간 결함) |
| **`EXT-R16-07`** ② `EQ_SHA256` 타입 구분 | v1 계약 `EQ_SHA256` **109필드**에 고정 타입(string 100·array 9)을 선언, 해싱 전에 JSON 타입을 먼저 검증 → 불일치 `HTTP_ASSERTION_TYPE_MISMATCH`. 자기시험(`typedHashSelfTest`): 구 연산자에서 `"123"`(str)과 `123`(number)이 같은 해시 입력이던 충돌을 타입 연산자로 차단(`typeDistinctionEnforced=true`) |
| **`EXT-R16-07`** ③ `PAIR_SHA256` 기준선 분리 | `before==after`(불변 관계)와 `before==고정 기준선`을 분리. 18검사×2페이즈=**36 고정 pin**(R16-G 관측 before/after 해시로 계약에 리터럴 고정). pin 불일치 `HTTP_PAIR_BASELINE_MISMATCH`(CG-57), pin 없는 쌍은 `UNCHANGED_ONLY`로 의미 한정(현 계약: 전 18검사 pin 있음 → `pairsPinned=36`, `pairsUnchangedOnly=0`) |
| **`EXT-R16-M01`** `repoUnion` 범위 교정 | `patchScopeClassification`: `productTrackedDeltaCount=2` · `externalOperationalToolCount=1` · `externalVerificationScriptCount=7` · `allTrackUnionCount=10` · `isolatedTreeUnionCount=3`(구 `repoUnion`, = 제품 델타 2 + 외부 도구 1) · `productTrackedDeltaMatchesProductTrack=true` · `unionEqualsDeltaFiles=false`(의미 보존). 혼합 시 `PATCH_SCOPE_CLASSIFICATION_MISMATCH`(CG-60) |
| **`EXT-R16-M02`** 보고서↔JSON 키 경로 교정 | `reportKeyPathContract`: `patch-verification.json` 에 `applyCheckClassification` 키 **없음** · `cleanApplyVerification` 키 **있음** · 3분류 규약은 `logs/apply-check-classification.txt`(classA_·classB_·classC_ 존재) — 증거에서 기계 검증(`verdict=CORRECTED_IN_R17C_REPORT`). 본 보고서의 서술은 이 계약을 그대로 따른다 |
| CG 매트릭스 자기시험 | **CG-01~60 60/60 계약 충족** — **DETECTED 58** + **CG-23 EVALUATOR_ERROR 분류** + **CG-24 WRONG_TARGET_NOT_COUNTED** · 신규 **CG-41~60 20/20 검출** · `baselineCleanAccepted=true`(R16-G 증거에 없는 v2 관측 필드는 **합성 캡처 기준선**으로 메모리 사본에만 병합) · `baselineVerdictUnchanged=true` · `originalInputUnchanged=true` · `candidateEvidenceUnchanged=true` |
| 평가 대상 후보 증거(R16-G) 재판정 | 단위 **R16-A `EVIDENCE_INCOMPLETE`** · **R16-B `VERIFIED`** · **R16-C `EVIDENCE_CONDITIONS_MET`** · `currentCandidateVerification.verificationState=EVIDENCE_INCOMPLETE` · `failClosed.rejected=true`(오류 395 = R16-A HTTP 관측 누락·시간 위반 394 + candidate 1) — **EXT-R16-06 교정 계약이 R16-G 증거를 정직하게 거부** |
| R17 라운드 3단위 분리 상태 | `roundUnitStatesSummary`: **R17-A `NOT_SUBMITTED`**(병렬 트랙 패키지 디렉터리 미생성) · **R17-B `SUBMITTED_PENDING_R17G_INTEGRATION`**(패키지 REPORT·SHA256SUMS 존재 확인, 이 패키지는 평가하지 않음) · **R17-C `EVIDENCE_CONDITIONS_MET`**(이 게이트 단위) |
| `allPass` 키 부재 | 결정 JSON 11종(R17 FULL 1 · 최종 매트릭스 1 · CG 자체시험 1 · GT 6묶음 + 후보 R16-G r16g-full-evaluation 1 · 후보 cg-selftest-r16g 1) `allPass` 키 **0건**(재귀 키 스캔) · 후보 하위 검사 2건(`patch-verification.json`, `manifest-contract-check.json`)은 check-scoped 로 별도 열거 |
| 무결성 | 동결 R10-G `bd5f115a…`·1,676파일 재확인(무수정) · R16-G 후보 루트 `d405dda7…`·1,376파일 전후 동일(무수정) · `/workspace/dart` 무변경 · `__pycache__` 0 · 임시 루트 삭제 |
| 패키지 체크섬 | `SHA256SUMS.txt` 자기 제외 전 파일 `sha256sum -c` OK |

## 2. 지적별 교정 대응

### 2.1 `EXT-R16-06` (MAJOR) — HTTP 업무 단언 ↔ 저장 관측 필드 1:1 계약

**실제 시험기 조건의 고정 계약화.** `scripts/gen_r17_observation_contract.py` 가 R16-G 시험 스크립트(`scripts/r16a_verify.mjs`·`scripts/r16a_budget_verify.mjs`, 읽기 전용)의 모든 `c.add(name, condition, detail)` 조건을 정독해 **고정 관측 계약 v2**(`scripts/r17_http_observation_contract.json`, schema `d03-r17c-http-observation-contract-v2`)를 생성한다.

- **r16a 계열 3세트(r16a·r16aBudget3·r16aBudget4) 10 cases / 25 checks**: **요구 177개**(기존 detail 키로 이미 기록돼 재판정 가능한 요구 96 / R16-G 시험기가 저장하지 않은 요구 **81**) + **관계 15개**. 각 요구 = `(field, JSON type, operator, expected | relation, 원 시험 조건식)`.
- 감사가 지목한 필수 원본 관측값을 모두 요구로 포함:
  - `fundingComparisonBasis` → `basis`(FIN-H21 C0·H22 C0·H23 C0·H24 C0·H26 C1)
  - `maximumSearchComplete` → `maxProof.complete`(H21 C1·H24 C0·H25 C1)
  - 산술 제외 해석 수 → `maxProof.iar`/`ar`(H21 C1·H25 C0/C1)
  - 배정 행 → `maxProof.rows`/`rows`(H21·H22·H24: 행 수·`rowRef` 유일성·`unitKey ∈ units[].unitKey` 참조 정합) + 단위 증거 `maxProof.units` 합 == `feasibleMaximum`(SUM_FIELD_EQ)
  - 비율 종류 → `kind`(possibleMaxRatioPercentKind), 실현 최대 비율 → `fmr`(feasibleMaximumRatioPercent), `fmr == pmr` 관계
  - 오류·상세 설명 → `detailFull`·`errorFull`(전문, 절단 없음) + `fullText=true` 플래그, 원 조건의 `includes`(양성·음성)·정규식 부재를 전문에 대해 재판정(**600자 미리보기 절단 제거**)
  - 상태·근거·단위: `maxSt`(feasibleMaximumStatus)·`legacyMax`·`relaxedUpperBound`·`acc`·`fState`/`oState`·`clb`·`budget`·`reason`·`wcodes`
  - 유형·null 구분: `IS_NULL`(명시적 null)과 필드 부재(`HTTP_OBSERVATION_FIELD_MISSING`)를 분리, 타입 불일치 `HTTP_OBSERVATION_TYPE_MISMATCH`
- **연산자**(`_obs_apply`): `EQ`(canonical JSON 타입 엄격) · `IS_NULL` · `IN` · `CONTAINS` · `NOT_CONTAINS` · `REGEX_NOT_MATCH` · `LEN_EQ` · `RANGE`(개폐구간) · `ALL_ITEMS_EQ`/`ALL_ITEMS_RANGE` · `MAX_LT` · `ARRAY_SOME_FIELD_PREFIX` · `ARRAY_FIELD_SORTED_EQ` · `EACH_OBJECT_STR_FIELD` · `ANY_OF_OR`.
- **관계**(`_obs_relation`): `SUM_FIELD_EQ` · `LEN_EQ` · `UNIQUE_FIELD` · `REFS_IN` · `EQ_NUM` · `MAX_LE_TARGET`.
- **검증기 배선**: 기존 v1 고정 단언 계약(단언 ID `<caseId>.C<idx>.<field>`, 검사명 SHA-256, detail 키 집합, 관찰값 연산자 — 4,580건)은 그대로 유지하고, r16a 계열 검사에는 v2 계약을 **추가**한다. v2 계약이 있는 검사의 detail 키 집합 기대값은 `v2Keys`(기존 키 ∪ 신규 키)로 바뀐다.
- **신규 위반 코드**: `HTTP_OBSERVATION_FIELD_MISSING` · `HTTP_OBSERVATION_TYPE_MISMATCH` · `HTTP_OBSERVATION_VALUE_MISMATCH` · `HTTP_OBSERVATION_RELATION_VIOLATION` · `HTTP_OBSERVATION_KEYS_MISMATCH` · `HTTP_TIME_CONTRACT_VIOLATION`.
- **대응표** `assertion_field_mapping_r17.json` (schema `d03-r17c-assertion-field-mapping-v1`):
  - 10세트 179검사 전건에 `sourceFile·sourceLine·conditionExpression·detailExpression`(JS 정적 추출 `scripts/extract_js_assertions.py`, 템플릿 리터럴·헬퍼 생성 검사 포함 179/179 매칭) · `v1FieldAssertions`(1,674) · `v2Contract`(r16a 계열 25검사: 요구 177·관계 15·요구별 `capturedInR16GEvidence`/`status`) · 기존 7세트 `legacyIdentifierScan`(정적 식별자 509개 중 detail 식에 결박되지 않은 129개 공개).
  - **`totals.conditionsUnmapped = 0`** — 모든 시험 조건이 매핑 행(관측 요구 또는 명시적 NOT_CAPTURED)을 갖는다.
  - R16-G 증거 미기록 필드: r16a 55 · r16aBudget3 13 · r16aBudget4 13 (post 기준, fs 동일) — 예: `FIN-H21.C00.maxSt`, `FIN-H21.C00.basis`, `FIN-H21.C01.maxProof.complete/iar/rows/kind/fmr`, `FIN-H21.C02.detailFull/errorFull/fullText`, …
- **R16-G 증거 재판정 결과(fail-closed)**: 354요구 중 192 검증(기록된 96×2 전건 값 일치) · **162 미기록** → `observationContractSatisfied=false`. 관계 30건 중 4 검증(값이 기록된 `EQ_NUM` 2쌍×2페이즈), 나머지는 피연산자 필드 미기록 25건 + 시간 관계 위반 2건(FIN-H27 C4 — §2.2). R16-G 시험 결과 JSON 은 새 관측 필드를 저장하지 않았으므로 R17-C 평가기는 해당 조건을 "검증됨"으로 계상하지 않는다.
- **음성 대조(CG-41~51)**: 합성 캡처 기준선(§3.2)에 대해 ① `maxSt`(CG-41)·`basis`(CG-42)만 변경 ② `maximumSearchComplete`(CG-43)·`iar`(CG-44)·`kind`(CG-45) 변경 ③ 배정 행 누락(CG-46)·중복(CG-47) ④ 단위 금액↔증거 합계 불일치(CG-48) ⑤ `error` 문구만 위반(CG-49) ⑥ 600자 미리보기 불변·**600자 이후** detail 위반(CG-50) ⑦ 미입증 상태 accepted 수 변경(CG-51) — 전건 정확 코드·단위(`R16-A`)로 거부.

### 2.2 `EXT-R16-07` (MAJOR) — 시간 관계·타입·게이트 연산자 계약 완성

1. **시간 계약(고정값 결박 없음)**: 계약에 리터럴 측정시간 0건. `durationMs` 범위(0≤d<15000; FIN-H26 <10000) · `durations` 길이 5·원소별 범위·`max(durations)<15000` · `wallMs` 0≤w<30000 · 관계 `max(durations) ≤ wallMs`(허용오차 0) · 20개 HTTP 결과 `summary.startedAt ≤ summary.finishedAt`(ISO-8601 타입 검증). 위반 코드 `HTTP_TIME_CONTRACT_VIOLATION`.
   - R16-G 실측 검출: FIN-H27 C4 post `durations=[38,14,54,8,40]`, `wallMs=39` → **54>39**; fs `max=50 > wallMs=39` — R16-G 의 EXT-R16-03 타이머 측정 구간 결함(요청 준비와 실행 미분리)을 R17-C 게이트가 원본 관측에서 직접 검출했다.
2. **`EQ_SHA256` 타입 구분**: 감사 예시 그대로 — 구 연산자는 문자열 `"123"`(UTF-8)과 숫자 `123`(canonical JSON `123`)을 같은 해시 입력으로 만들어 같은 다이제스트를 냈다. R17-C 는 필드별 고정 타입(109필드: string 100·array 9)을 계약에 리터럴로 선언하고 **해싱 전에 타입을 먼저 검증**한다. `typedHashSelfTest` 로 `"123"` vs `123` 양방향 차단을 자기검증하고, CG-55(숫자→숫자 문자열)·CG-56(불리언→문자열)로 관측 레벨 변조를 거부한다.
3. **`PAIR_SHA256` 의미 분리**: `before == after`(불변 관계)만으로는 올바른 기준선임을 입증할 수 없다는 지적에 따라, 18검사(성공 케이스 PB-X01~X07·HB-X01~X12 계열)×2페이즈=**36개의 고정 기준선 pin** 을 계약에 리터럴로 선언했다(pin 값은 R16-G 관측 before/after 해시, 페이즈별 state 해시가 달라 페이즈별 고정). `before==after≠pin` 은 `HTTP_PAIR_BASELINE_MISMATCH`(CG-57), 64-hex/타입 위반은 `HTTP_PAIR_HASH_INVALID`, pin 없는 쌍은 `UNCHANGED_ONLY`로 의미를 한정 기록한다(현 계약 전 쌍 pin 존재).

### 2.3 `EXT-R16-M01` · `EXT-R16-M02` (MINOR)

- **M01**: R16-G `results/patch-verification.json` 의 `trackOverlap.repoUnion=3` 은 제품 델타 2파일(r16a)과 저장소 밖 운영 도구 1파일(r16b)을 합친 값으로, 이름과 수량이 "제품 패치 3파일"로 오해될 수 있었다. `make_final_gate_matrix_r17g.py` 는 `patchScopeClassification` 을 산출·검증한다: `productTrackedDeltaCount=2`(= `summary.deltaFiles` = 산출 델타 패치 file 목록 2 = `r16aCount`) · `externalOperationalToolCount=1`(r16b-1, 저장소 밖) · `externalVerificationScriptCount=7`(r16c 게이트 스크립트) · `allTrackUnionCount=10`(=2+1+7) · `isolatedTreeUnionCount=3`(구 `repoUnion`, =2+1) · `productTrackedDeltaMatchesProductTrack=true` · `unionEqualsDeltaFiles=false`. 혼합 시 `PATCH_SCOPE_CLASSIFICATION_MISMATCH`(CG-60).
- **M02**: R16 통합 보고서가 `patch-verification.json` 안에 `applyCheckClassification` 키가 있다고 서술한 것과 실제 구조가 어긋났다. R17-C 는 `reportKeyPathContract` 로 증거를 기계 검증한다 — `applyCheckClassification` 키 **부재**(false) · `cleanApplyVerification` 키 **존재**(true) · 3분류 규약은 `logs/apply-check-classification.txt`(classA_/classB_/classC_ 문자열 존재). 본 보고서의 모든 키 서술은 이 계약을 따랐고, 매트릭스 `reportKeyPathContract.verdict = CORRECTED_IN_R17C_REPORT`.

## 3. 평가기·매트릭스 시험

### 3.1 `gate_evaluator_r17.py` · `gt_self_test_r17.py`

- R16-C 평가기(`5f7a6e23…`)의 39게이트(G01~G39) 로직을 변경 없이 r17c 신원·스키마 문자열로 승계했다: `d03-r17c-gate-evaluation-v1` · `d03-r17c-gt-selftest-v1` · `d03-r17c-evidence-path-binding-v2` · `d03-r17c-qualified-evidence-contract-v2` · `R17-C-GATE-ASSURANCE-PACKAGE` · `R17-CURRENT-CANDIDATE`(stage 파생, fallback R17) · `d03-r17c-failed-gates-contract-v1`.
- FULL 39/39(`results/r17-full-evaluation.json`, `evaluatedBaseline.evaluatorSha256 = df4b9792…` = 실제 파일 SHA) · GT 6묶음(`results/gt-*-selftest.json`) 66/66 DETECTED·82 subcase·evaluator/runner/contract SHA 실파일 결박.

### 3.2 `make_final_gate_matrix_r17g.py`

- R16-G 통합 빌더(`623b3caa…`)를 승계해 **평가 대상 후보 증거 루트는 R16-G 패키지(읽기 전용)**, **산출물은 이 R17-C 패키지**로 분리했다. R16-G 패키지의 R16-A/R16-B/R16-C 단위 계약(DB54·전체 node·지정 회귀·HTTP v1·변이·골든63·RB 178건·R16-C 평가기 산출물·경계/정리 타임라인 등)을 그대로 재검증하며, 여기에 R17-C 교정(관측 계약 v2·시간·타입·PAIR·M01/M02·R17-C 게이트 단위)을 더한다.
- **CG 자기시험 기준선(합성 캡처)**: R16-G 증거에는 v2 관측 필드가 없다. CG-41~60 이 변조할 "깨끗한 기준선"이 필요하므로 `_seed_observation_capture()` 가 고정 계약의 기대 관측(`seedNew`)을 **메모리 사본에만** 병합한다(실제 후보 파일 무수정, 실제 증거 평가에는 미적용). CG 결과에 `baselineIsSyntheticObservationCapture=true`·`realCandidateEvidenceModified=false`·`realInputFingerprintUnseeded` 를 기록하고 공개한다. 합성 기준선은 알려진 FIN-H27 C4 시간 모순(wallMs 39<54)을 `wallMs=60` 으로 정합화한 값을 포함한다(CG-53 이 이를 다시 20으로 되돌려 위반 검출).
- **`R17-C` 게이트 단위**: `gate_evaluator_r17` FULL 39/39·evaluator SHA 실파일 결박·candidateStage R17/root id 파생·게이트 경로 오류 0 · GT 66/66·82 subcase·behaviorAssurance 33 true·`literalPassPatternMatches=0` · CG 소비 계약(행별 expected/actualCodes/detected/casePassed 재계산, 집계 60/60/58/1/1, 후보 루트 digest 전후 일치, original-input 지문 일치) · 매핑 파일 계약(`conditionsUnmapped=0`, 요구 177·신규 81·관계 15·검사 179) · typed-hash 자기시험.
- **`allPass` 키 0건**(매트릭스 전체 재귀 검증·AssertionError 가드 포함).

### 3.3 CG-01~60 상세

기존 CG-01~40 은 유지(단, CG 소비 계약 검증 단위가 `R17-C` 로 바뀐 CG-35~40 의 `expectedUnit` 만 `R17-C`). 신규 20건:

| CG | 의도적 관측 변조 | 기대 코드@단위 | 결과 |
|---|---|---|---|
| CG-41 | FIN-H21 `feasibleMaximumStatus(maxSt)`만 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-42 | `fundingComparisonBasis(basis)`만 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-43 | `maximumSearchComplete(maxProof.complete)` 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-44 | `interpretationArithmeticUnrepresentable(maxProof.iar)` 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-45 | `possibleMaxRatioPercentKind(kind)` 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-46 | 최대 배정 행 하나 누락 | `HTTP_OBSERVATION_RELATION_VIOLATION@R16-A` | DETECTED |
| CG-47 | 최대 배정 행 중복(rowRef 중복) | `HTTP_OBSERVATION_RELATION_VIOLATION@R16-A` | DETECTED |
| CG-48 | 단위 금액과 증거 합계 불일치 | `HTTP_OBSERVATION_RELATION_VIOLATION@R16-A` | DETECTED |
| CG-49 | `error` 문구만 위반 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-50 | `detail` 600자 이후 위반(600자 미리보기 불변) | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-51 | 미입증 상태에서 accepted 수 변경 | `HTTP_OBSERVATION_VALUE_MISMATCH@R16-A` | DETECTED |
| CG-52 | 시간 임계값 초과(durationMs=15000) | `HTTP_TIME_CONTRACT_VIOLATION@R16-A` | DETECTED |
| CG-53 | 전체 시간 < 최대 개별 시간(wallMs=20 < 54) | `HTTP_TIME_CONTRACT_VIOLATION@R16-A` | DETECTED |
| CG-54 | 측정 배열 원소 누락(durations 4) | `HTTP_TIME_CONTRACT_VIOLATION@R16-A` | DETECTED |
| CG-55 | 숫자 ↔ 숫자 문자열 교체 | `HTTP_OBSERVATION_TYPE_MISMATCH@R16-A` | DETECTED |
| CG-56 | 불리언 ↔ 문자열 교체 | `HTTP_OBSERVATION_TYPE_MISMATCH@R16-A` | DETECTED |
| CG-57 | before·after 동일하지만 기준선 불일치 | `HTTP_PAIR_BASELINE_MISMATCH@R16-A` | DETECTED |
| CG-58 | 시험 시작 시각이 종료 이후 | `HTTP_TIME_CONTRACT_VIOLATION@R16-A` | DETECTED |
| CG-59 | 실패한 최초 시도 기록 제거(RB-175 attempt1) | `RB_FIRST_ATTEMPT_RECORD_MISSING@R16-B` | DETECTED |
| CG-60 | 제품 델타와 외부 도구 혼합(r16aCount 2→3) | `PATCH_SCOPE_CLASSIFICATION_MISMATCH@candidate` | DETECTED |

집계: `casesTotal 60 · casesPassed 60 · detectedCount 58 · evaluatorErrorClassified 1(CG-23) · wrongTargetNotCounted 1(CG-24) · allPassed true · baselineCleanAccepted true · baselineVerdictUnchanged true · originalInputUnchanged true · candidateEvidenceUnchanged true`.
CG-59 를 위한 증거 계약: `results/rb-r16b-post-attempt1/r16b-rb.json`·`rb-r16b-fs-attempt1/r16b-rb.json` 의 summary 가 실패(fail≥1, failed 비어있지 않음, pass+fail=total)를 보존해야 한다 — 재시도 이력 삭제 금지.

## 4. R16-G 후보 증거 재판정과 3단위 분리 상태

교정된 R17-C 게이트를 **동결 R16-G 증거 루트**에 적용한 결과(정직한 fail-closed):

- `unitStates`: **R16-A `EVIDENCE_INCOMPLETE`** (오류 394 — 전부 HTTP v2 관측 계약 관련: 요구 미기록/키 불일치/시간 위반 및 그에 따른 단언 pass 불일치) · **R16-B `VERIFIED`** · **R16-C `EVIDENCE_CONDITIONS_MET`**.
- `currentCandidateVerification.verificationState`: **`EVIDENCE_INCOMPLETE`** · `failClosed.rejected=true` · 오류 395(R16-A 394 + candidate `UNIT_CONTRACT_ERRORS` 1) · 위반 코드별: `HTTP_OBSERVATION_FIELD_MISSING` 187 · `HTTP_ASSERTION_PASS_INCONSISTENT` 42 · `HTTP_CHECK_FAILED` 42 · `HTTP_OBSERVATION_KEYS_MISMATCH` 40 · `HTTP_CASE_CHECK_INCONSISTENT` 20 · `HTTP_SUMMARY_COUNT_MISMATCH` 6 · `HTTP_PASSED_CASES_MISMATCH` 6 · `HTTP_CASE_FAILED` 6 · `HTTP_TIME_CONTRACT_VIOLATION` 2 · `HTTP_ASSERTION_CONTRACT_INCOMPLETE` 1 · `UNIT_CONTRACT_ERRORS` 1.
- 원인은 R16-G 시험기(r16a 계열)가 새 관측 필드 81종을 저장하지 않은 것과 EXT-R16-03 타이머 측정 구간 결함(FIN-H27 C4)이다. **R17-A** 가 새 관측 필드를 원본 그대로 기록한 R17 증거를 제출하면 **R17-G 통합 라운드**에서 이 빌더를 다시 실행한다(그 시점에는 계약 JSON 의 키·기대값을 R17-A 관측 레코드 모양에 맞춰 재고정 — `scripts/gen_r17_observation_contract.py`).
- **R17 라운드 3단위 분리 상태**(`roundUnitStates`/`roundUnitStatesSummary`): **R17-A `NOT_SUBMITTED`** (평가 시점에 병렬 트랙 패키지 디렉터리 없음) · **R17-B `SUBMITTED_PENDING_R17G_INTEGRATION`** (R17-B 패키지의 REPORT.md·SHA256SUMS.txt 존재 확인만 기록, 이 패키지는 R17-B 내용을 평가하지 않음) · **R17-C `EVIDENCE_CONDITIONS_MET`** (이 게이트 단위). 승인·기술 준비도·업무 안전성·운영 전환 준비는 `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`/false 유지.

## 5. 산출물 (전체 체크섬은 `SHA256SUMS.txt`)

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r17.py` | 161,255 | `df4b97929edc8aa7f2be6ad8827ade77e7064fba111f742810572ea639611700` |
| `scripts/gt_self_test_r17.py` | 73,861 | `d6fbb49b5a41189353e40aea09dc7c8271f9cd2aa7268b98fcf9b0a8e956aee7` |
| `scripts/make_final_gate_matrix_r17g.py` | 399,840 | `1d18754ee8086859f4d7a457a8a82550b5c9e07f2b22c1afdd90f3daf3ebf50c` |
| `scripts/r17_http_observation_contract.json` | 77,796 | `77a217e3dfb9b7a146ff2893332a5bbc27d6ccf8a16bb2fd386cefb91dc1e1ee` |
| `scripts/gen_r17_observation_contract.py` | 48,195 | `ad1b8c66d21ab008b643cd6291e1675ed02fdba81df8b4929e8128728fa6ef0f` |
| `scripts/build_assertion_field_mapping_r17.py` | 13,057 | `566f5b7dba239b096593f73a9847f419cf8264491fff8790cf6acc72a93c3731` |
| `scripts/extract_js_assertions.py` | 4,537 | `cab7df246ea53e6346048e24952e84bd53a77f8eeea229b5dc484e4010cfd6c1` |
| `scripts/allpass_scope_check_r17c.py` | 5,308 | `50240a8a35410e33bda65c6b95a7cf048dc23a11cf3170e7abe7dae8e0d89e4b` |
| `assertion_field_mapping_r17.json` | 527,051 | `3a358e84cc03e9ef00b6f5a4241fb69417b63bfa0622ef6d8dbfabb7420f05ed` |
| `results/r17-full-evaluation.json` | 55,261 | `3411b867ed4cbb9aa7205c904cf06b86ac3cc561e9eca8afa3f73a4904c7e0ef` |
| `results/gt-01-16-selftest.json` | 21,983 | `e0fee2c4a46d143fc3e0cba0522cd643e4a3d8ee029adc1610c33b3c15cfb973` |
| `results/gt-17-32-selftest.json` | 27,387 | `284952725b48576c56940137b6bb356c2c2d48b4056e044bfa319ae50fafa434` |
| `results/gt-33-46-selftest.json` | 19,986 | `cc26641242d9ef854ab83485ded34c2c85429a696d6036150c4779c7cbb6deba` |
| `results/gt-47-53-selftest.json` | 12,089 | `9b3e729258e336afba74bd019849c33a47b23972b382c9c25f8c6b32f00d9a93` |
| `results/gt-54-60-selftest.json` | 12,183 | `a49cfab69aed96aecbd5234bd277beef97f37218817604c7f0e3b4b2417a4c00` |
| `results/gt-61-66-selftest.json` | 11,256 | `83301c6a67f5abfc9543025de11e4f5ae5e15bb7b0357bd018df10853d7548f1` |
| `results/cg-selftest-r17g.json` | 60,798 | `ff1262a2b9629a78e7eb758d0d2f96c0d334ec3a4b308cf2f8fc87bacaa6b914` |
| `results/final-gate-matrix-r17g.json` | 383,946 | `7030db8b4e8589c36a1e97892192471ad65ad9c4483594f34949bbde7268c51f` |
| `results/allpass-absence-r17c.json` | 2,200 | `8fb0d59a9b56a5063f53b8164c56fce6974a032e714e123bcbc81fc716624f83` |

- 평가기·러너·계약 해시 결박: `r17-full-evaluation.json` `evaluatedBaseline.evaluatorSha256`·GT 6묶음 `evaluator.sha256`/`selftestRunner.sha256`/`contract.sha256`·매트릭스 `r17GateUnit.evaluator.*Sha256` 이 실제 파일 SHA 와 일치(매트릭스가 강제).
- CG 결과는 `--cg-generated-at 2027-01-01T12:05:00+09:00` 고정으로 2회 생성해 바이트 동일(`ff1262a2…`)을 확인했다.

## 6. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r17-c-gate-assurance-20270101
# 재료 재생성(선택): 관측 계약 v2 → 매핑 표
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gen_r17_observation_contract.py
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/build_assertion_field_mapping_r17.py

# 1) GT-01~66 자체시험 (~2-4분, 원본 무수정·사본 변조)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r17.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r17c
# 2) FULL 게이트 평가 (39/39)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r17.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --candidate-stage R17 --out ./results/r17-full-evaluation.json
# 3) CG-01~60 자기시험 + 최종 매트릭스
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r17g.py --cg-selftest \
  --cg-generated-at 2027-01-01T12:05:00+09:00 \
  --cg-out ./results/cg-selftest-r17g.json --out ./results/final-gate-matrix-r17g.json
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r17g.py \
  --out ./results/final-gate-matrix-r17g.json
# 4) allPass 범위 점검 · 패키지 체크섬
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/allpass_scope_check_r17c.py --out ./results/allpass-absence-r17c.json
sha256sum -c SHA256SUMS.txt
```

## 7. 한계·투명 고지

1. **평가 대상**: R17-C 는 제품·가드 시험을 새로 실행하지 않았다. 평가 대상은 동결된 R16-G 통합 증거(읽기 전용)이며, R17-C 게이트 단위(`gate_evaluator_r17` FULL·GT·CG·매핑)만 이 패키지에서 새로 실행했다. FULL 39/39 는 동결 R10-G 증거 기준선에 대한 평가기 회귀다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`).
2. **R16-G 증거의 fail-closed 판정**: EXT-R16-06 교정 계약을 R16-G 증거에 적용하면 r16a 계열 관측 81종/162건 미기록과 FIN-H27 타이머 관계 위반 2건으로 R16-A 가 `EVIDENCE_INCOMPLETE` 가 된다. 이는 교정된 게이트의 정상 동작이며, R17-A 가 관측 필드를 기록한 R17 증거를 제출하면 R17-G 통합 라운드에서 재평가한다.
3. **v2 계약 키 이름**: R17-C 의 v2 관측 키(`maxSt`·`basis`·`maxProof.complete`·`iar`·`rows`·`kind`·`fmr`·`detailFull`·`errorFull`·`fullText` 등)는 이 패키지가 고정한 정규 스키마다. R17-A 가 다른 키 모양으로 기록하면 R17-G 에서 `gen_r17_observation_contract.py` 의 계약을 그 관측 레코드에 맞춰 재고정해야 한다(기대값 임의 완화 금지).
4. **기존 7세트(154검사)**: v1 고정 계약(4,580건 중 나머지)을 유지했고, 조건 식별자 정적 스캔으로 detail 식에 결박되지 않은 식별자 129개를 `assertion_field_mapping_r17.json` 에 공개했다. 이 세트의 숨은 조건에 대한 v2 관측 강제는 이번 라운드에서 하지 않았다(대응표에 미기록으로 명시).
5. **합성 캡처 기준선**: CG-41~60 의 깨끗한 기준선은 v2 관측 필드를 메모리 사본에 합성 병합한 것이다(실제 R16-G 파일 무수정). CG 는 평가기의 거부 동작을 시험하는 것이며 후보 증거의 관측값을 인정하는 것이 아니다. 합성 기준선의 FIN-H27 C4 `wallMs=60` 은 알려진 시간 모순을 정합화한 값이다.
6. **PAIR 기준선 pin**: 36개 pin 은 R16-G 관측 before/after 해시를 계약에 리터럴로 고정한 것이다(동적 상태 해시라 페이즈별로 다름). 이는 "그 라운드 관측 기준선과 동일"을 의미하며, 독립적인 외부 기준선 입증이 아니다.
7. **M02**: 원 감사 보고서의 R16 통합 보고서 서술 오류를 이 패키지가 정정해 기록했으며, R16-G 원문은 무수정이다.
8. **트랙 밖**: R17-A·R17-B 산출물의 내용 평가는 이 패키지의 범위가 아니다(R17-G 통합 라운드). `rhk103/dart`·IAAS·운영 DB 접촉 없음.
