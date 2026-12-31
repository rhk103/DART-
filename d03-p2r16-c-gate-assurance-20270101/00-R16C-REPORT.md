# D-03 P2-R16-C — 게이트 판정기 업무 단언 ID·관찰값 결박 · DB54 예외 원본 로그 재계산 · CG 소비 계약 재검증 보고서

- 작성일: 2027-01-01 (KST)
- 대상 감사 의견서: `/workspace/downloads/d03-v846-audit-reply-20270101.txt` (4,207줄, v8.46, sha256 `0a79624e88a3d4ad555f5e22ebc679a7dc5b9a14def11d9ce4791b0d220f3507`) — `EXT-R15-09`·`EXT-R15-10` (MAJOR), `EXT-R15-M01~M06` (MINOR), `EXT-R15-11` (투명 고지 유지)
- 기준선(읽기 전용, 무수정): `/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/` (`gate_evaluator_r15.py` `7ea9ebcd…` · `make_final_gate_matrix_r15g.py` `b1626f9d…`) 및 R15-G 적응본 `/workspace/downloads/d03-p2r15-g-final-integrated-20261231/scripts/make_final_gate_matrix_r15g.py` (`1a175414…`)
- 입력(읽기 전용, 무수정):
  - 현재 통합 후보 증거: `/workspace/downloads/d03-p2r15-g-final-integrated-20261231/` — 디렉터리 tree digest `19e1665df0326a4f5012699347bb206da0a3b2827d1e11677d1a997144bc3a66` (1,130파일) · `SHA256SUMS.txt` 1,129줄 `sha256sum -c` rc 0
  - 골든63 기준선·DB54 예외 baseline: `/workspace/downloads/d03-p2r14-g-final-integrated-20261231/` — tree digest `f7eb97cb0d6e56850cd3dc2645c6896b543fbca88316243a4632761a8d491c59` (2,031파일) · `SHA256SUMS` 2,030줄 rc 0
  - DB54 예외 R13-G baseline 로그: `/workspace/downloads/d03-p2r13-g-final-integrated-20261231/` — tree digest `ae2dc38664676c49ad6e6b795f3de8270948eb5bdbe56ca57a56ff10c18c7e2c` (1,486파일) · `SHA256SUMS` 1,485줄 rc 0
  - 동결 기준선: `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/` — tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일) · `SHA256SUMS.txt` rc 0 · `results/gate-contract.json` `114f9b64…`
- 산출물: `/workspace/downloads/d03-p2r16-c-gate-assurance-20270101/`
- 경계: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md`, `?? reports/` 전후 동일(무수정). `rhk103/dart` 쓰기 0 · IAAS 접촉 0 · 외부 GitHub 푸시 0 · 동결 R10-G 무수정 · R15-C 기준선 `SHA256SUMS` rc 0.

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (`gate_evaluator_r16.py`, 동결 R10-G, 39게이트) | **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `overallState=EVIDENCE_CONDITIONS_MET` · `failedGates=[]` · 상태분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `evaluatedBaseline.evaluatorSha256=5f7a6e23…` |
| GT 자체시험 | **GT-01~66 66/66 DETECTED · 82 subcase** (GT-01~16 16 · GT-17~32 16 · GT-33~46 14 · GT-47~53 7 · GT-54~60 7 · GT-61~66 6) · `realEvidenceUnchanged=true` · `behaviorAssurance` 불리언 **33개 전부 true** · `literalPassPatternMatches=0` |
| HTTP 업무 단언 결박 (`EXT-R15-09`) | 고정 계약 `d03-r16c-http-assertion-contract-v1` — HTTP **7종 × post/fs = 14파일** · 154체크/phase(308 체크 실행) · **고정 단언 4,236건 전건 검증(4,236/4,236)** · 계약 지문 `db7052e6…` · 전 세트 정확 등록 케이스 ID·title SHA·passedCases 계약 |
| DB54 예외 원본 로그 재계산 (`EXT-R15-10 §17.1`) | 서명 4블록(14-G baseline·13-G baseline·15-G batch·15-G isolated rerun) 형식·text→sha256·**원본 TAP 로그 재계산 일치** · 해시 `5fd1dcdb…`(R14-G) vs `3c813bee…`(R13-G=R15-G batch=rerun) · 저장 동일성 불리언 5종 재계산 일치 · 실패 서명 52건 text→hash 및 원본 `not ok` 이름 양측 52/52 바인딩 · 예외 기록(승인 근거·만료 조건) |
| CG 소비 계약 재검증 (`EXT-R15-10 §17.2`) | 고정 CG 계약 40행(`CG-01~40`)에 대해 expectedOutcome/Code/Unit·actualCodes·detected·casePassed 재계산 · 집계 재계산(40/40/38/1/1) · `candidateEvidenceUnchanged=true` + 전후 digest == 실제 후보 tree digest `19e1665d…` · original-input 지문 전후 일치 |
| CG 매트릭스 자기시험 | **CG-01~40 40/40 계약 충족** — **DETECTED 38**(CG-01~22·25~40) + **CG-23 EVALUATOR_ERROR 분류**(검출 계상 금지) + **CG-24 WRONG_TARGET_NOT_COUNTED**(목표 외 실패 불인정) · **신규 CG-27~40 14/14 검출** · `baselineCleanAccepted=true` · `candidateEvidenceUnchanged=true` · `originalInputUnchanged=true` · `baselineVerdictUnchanged=true` |
| `EXT-R15-M02` | 원문 노트 모순 2건 자동 검출·정정 부록 기록(원문 무수정): ① `baseline(R14-G 배치 기록)과 같은 상세가 재현된다` ↔ 재계산 rerun≠R14 baseline ② `R14-A 변경 함수` ↔ 실제 R15-A 변경 함수 |
| `EXT-R15-M03` | `rbNewTestsClassification` — 신규 14(RB-146~159) · 기존 보호 확인 RB-158·159 · 직접 구현 대조 RB-149~151 · 주입 지원 제한 RB-153 · 교정 후 신규 14/14 |
| `EXT-R15-M04` | `verificationQuantities` — R15-C(R14-G 증거) HTTP 6종×2=12파일 · RB 8구간×2=16파일 292회 vs **R16-C(R15-G 증거) HTTP 7종×2=14파일(69사례·154체크/phase) · RB 9구간×2=18파일 160×2=320회** 분리 표 |
| `EXT-R15-M05` | `executionLineage.lineageLabels`/`lineagePerArtifact` — `SOURCE_TEMP_BUNDLE` · `FIRST_FROZEN_DIST` · `FINAL_CLEAN_DIST` · `FROZEN_HISTORICAL_EVIDENCE` · `UNIT_PACKAGE_MUTATION_EVIDENCE` 산출물별 기록 |
| `EXT-R15-M06` | `baselineVerdictUnchanged`(판정 일치)와 `originalInputUnchanged`(원본 입력 정규화 지문 전후 일치, sha256(canonical json of {json,text,sha})) 분리 · `inputIntegrity` 블록 |
| 후보 판정 (`final-gate-matrix-r16g.json`) | 단위 **R15-A `VERIFIED` · R15-B `VERIFIED` · R15-C `EVIDENCE_CONDITIONS_MET`** · `currentCandidateVerification.verificationState=VERIFIED`(`evidenceRootId R16-CURRENT-CANDIDATE`, candidateStage R16) · `failClosed {rejected:false, errors:[], violations:[], errorCodes:[]}` · `allPass` 키 0건(중첩 포함) · `approvalIssued=false` · `operationalCutoverReady=false` |
| `allPass` 키 부재 | 결정 JSON 11종(r16 FULL·relocated, 최종 매트릭스, CG 자체시험, GT 6묶음, 후보 r15g-full-evaluation) `allPass` **키 0건** · 후보 하위 검사 2건(`patch-verification.json summary.allPass`, `manifest-contract-check.json allPass`)은 check-scoped 로 별도 열거 |
| 골든63 직접 비교 | R14-G → R15-G `0/0` — 양쪽 파일 SHA-256(`0fc4e14d…`·`08ac5c3c…`)·문서 ID 집합 지문 `ae4aa1df…` 양쪽 동일·필드 계약 지문 `bb64d3c7…` 양쪽 동일·원본 문서 재계산 |
| 경로 이전 재현 | 패키지+R10-G·R14-G·R15-G·R13-G 를 `/workspace/tmp_r16c/relocated/` 동일 이름 복사 → FULL·매트릭스 재실행 → `gateDiff []`·`matrixTopLevelDiffKeys []`·`failClosed false` 양쪽 (`r16-reproduction-compare.json`) |
| 무결성 | 동결 R10-G `sha256sum -c` rc 0(tree digest `bd5f115a…` 재확인) · R15-G/R14-G/R13-G/R15-C `sha256sum -c` rc 0 · `/workspace/dart` 무변경 · `__pycache__` 0 · 임시 루트 삭제 |
| 패키지 체크섬 | `SHA256SUMS.txt` 자기 제외 전 파일 `sha256sum -c` OK |

## 2. 지적별 교정 대응

### 2.1 `EXT-R15-09` (MAJOR) — 업무 단언 ID·실제 관찰값을 판정기에 직접 결박

`make_final_gate_matrix_r16g.py` 에 **고정 HTTP 단언 계약**(`HTTP_ASSERTION_CONTRACTS`, schema `d03-r16c-http-assertion-contract-v1`)을 리터럴로 내장하고, `http_binding_errors()` 가 제출된 요약·`pass` 플래그가 아니라 **원본 관찰값**으로 각 단언을 재계산한다.

- **단언 ID**: `<caseId>.C<idx>.<field>` (예: `FIN-H11.C00.max`, `FIN-H11.C00.keys`, `FIN-H11.C00.pass`, `FIN-H11@title`). 사람이 읽는 제목이 아닌 고정 ASCII 식별자이며, 각 체크는 고정 `check-name SHA-256` 으로 신원을 묶는다(한국어 제목 문자열을 그대로 비교하지 않음).
- **연산자**(`operator`): `EQ`(관찰값과 기대값의 canonical JSON 완전 일치, 타입 엄격) · `IS_NULL` · `EQ_SHA256`(장문 텍스트/구조체는 UTF-8 또는 canonical JSON 의 sha256) · `PAIR_SHA256`(detail.before == detail.after 이고 둘 다 64-hex).
- **검증 순서**(감사 §16.4 권고 구조 그대로): 케이스 ID 집합·순서 일치 → 케이스 title SHA → 체크 수 일치 → 단언 ID(검사명 SHA) → detail 키 집합 → 고정 계약에서 기대값 조회 → 원본 관찰값에 연산자 적용 → **재계산 pass vs 제출 pass 비교** → 케이스 집계 → 요약 집계·passedCases 비교.
- **전 HTTP 세트 정확 등록 계약**(감사 §16.3): R15-A·R14-A(default/budget3)·**R13-A·R12-A·R11-A·D10-B** 모두 정확한 `caseIds` 목록·`titleSha256`·정확한 `passedCases` 목록을 계약으로 갖는다.
- **신규 위반 코드**: `HTTP_CASE_ID_SET_MISMATCH` · `HTTP_CASE_TITLE_MISMATCH` · `HTTP_ASSERTION_COUNT_MISMATCH` · `HTTP_ASSERTION_ID_MISMATCH` · `HTTP_ASSERTION_DETAIL_KEYS_MISMATCH` · `HTTP_ASSERTION_VALUE_MISMATCH` · `HTTP_ASSERTION_PASS_INCONSISTENT` · `HTTP_ASSERTION_CONTRACT_INCOMPLETE` · `HTTP_ASSERTION_CONTRACT_MISSING`.
- **집계**: `httpAssertionContract` — 14파일(post/fs), 단언 4,236건 전건 검증, 세트별 `assertionsTotal/Verified/idsDigest`, 전체 `assertionIdsDigest=db7052e694872bed…`.
- **음성 대조(CG-27~30)**:
  - CG-27: 감사 §16.1 반례 그대로 — `FIN-H11` 의 체크 C 제거 후 A 복제(체크 수 3·checksPass 15·case pass·요약 유지) → `HTTP_ASSERTION_ID_MISMATCH`.
  - CG-28: `FIN-H11.detail.max` 270억→180억, `pass=true` 유지 → `HTTP_ASSERTION_VALUE_MISMATCH`(+ PASS_INCONSISTENT).
  - CG-29: R13-A 첫 사례 title 변조(수량 유지) → `HTTP_CASE_TITLE_MISMATCH`.
  - CG-30: R13-A 등록 통과 케이스 `PB-X01` 제거·다른 고유 ID `PB-Z99` 추가(수량 유지, passedCases 도 치환) → `HTTP_CASE_ID_SET_MISMATCH`.

### 2.2 `EXT-R15-10` §17.1 (MAJOR) — DB54 비결정 서명 예외의 원본 로그 결박

`db54_transient_verification()` 이 예외 파일의 서술·불리언을 신뢰하지 않고 **원본 TAP 로그 4종**에서 직접 재계산한다. 대상 로그: `R14-G results/db54-final/admin-power-map-api.test.mjs.log` · `R13-G results/db54-final/…` · `R15-G results/db54-batch2/…` · `R15-G results/verify-power-map-rerun/…` (+ R15-G `db54-final` 도 로드).

- **형식 검증**: 각 블록 `found=true`, 비어있지 않은 `signatureText`, `signatureHash`·`signatureHashDateNormalized` 정확 64-hex. `sha256(signatureText) == signatureHash`(날짜 토큰 없는 서명은 date-normalized 도 동일 강제).
- **원본 로그 재계산**: TAP `not ok … - <시험명>` 블록의 `error`/`code`/`operator` 를 파싱해 `ERROR:\n…\nCODE:\n…\nOPERATOR:\n…` 서명 text 를 재구성 → 저장 `signatureText` 와 정확 일치, `sha256` 일치.
- **관계 재계산**: `R15-G batch == R15-G isolated rerun == R13-G baseline` (`3c813bee19e7…`), `R14-G baseline` 만 상이(`5fd1dcdba29b…`). 저장 불리언 5종(`isolatedRerunMatchesBaseline=false`, `batchRunDiffersFromBaseline=true`, `isolatedRerunMatchesR15gBatch=true`, `isolatedRerunMatchesR13GBaseline=true`, `r13gBaselineMatchesR15gBatch=true`)이 재계산과 전부 일치.
- **실패 서명 52건 바인딩**: `db54-failure-signatures-vs-r14g.json` 의 52개 항목 각각 `sha256(signatureText)==signatureHash`(불일치 0), 이름이 후보 `db54-final` 55개 로그와 R14-G baseline `db54-final` 55개 로그의 실제 `not ok` 이름 집합에 52/52 존재, transient 항목의 해시 == 재계산 R15-G batch 해시.
- **예외 기록**(`db54TransientException.exceptionRecord`): `status=TEMPORARY_ROUND_SCOPED_EXCEPTION` · `scope=R14-G baseline batch log only` · 승인 근거 3항(재계산 일치·이름 집합 52/52·power-map 경로가 변경 함수 미호출) · **만료 조건**(R15-G 라운드 한정, 이후 라운드는 해당 라운드 원본 로그로 재도출, 상세가 안정/교정되면 예외 제거 — R16-G+ 로 무조건 승계 금지).
- **신규 위반 코드**: `DB54_TRANSIENT_SIGNATURE_INVALID` · `DB54_TRANSIENT_RELATION_MISMATCH` · `DB54_FAILURE_SIGNATURE_INVALID`.
- **음성 대조(CG-31~34)**: CG-31 세 정규화 서명 누락(`None==None==None` 이전 등식 통과 차단) → SIGNATURE_INVALID · CG-32 서명 text 변조 → SIGNATURE_INVALID · CG-33 저장 불리언을 재계산 해시 관계와 모순(`isolatedRerunMatchesBaseline=true`) → RELATION_MISMATCH · CG-34 실패 서명 text 변조 → FAILURE_SIGNATURE_INVALID.

### 2.3 `EXT-R15-10` §17.2 (MAJOR) — CG 소비 단계의 잔여 요약 의존 제거

`cg_consumption_errors()` 가 소비한 `results/cg-selftest-r16g.json` 을 **고정 CG 계약**(`CG_CONTRACT`, 40행; `CG_CASES` 에서 파생한 기대 outcome/code/unit)으로 행 단위 재검증한다.

- 행 검증: `expectedOutcome/expectedCode/expectedUnit == 고정 계약` · `actualCodes` 가 정렬·중복 없는 `<unit>:<CODE>` 목록 · CONTROLLED_REJECTION 은 기대 `unit:code` 가 actualCodes 에 존재 + `detected is True` + `casePassed is True` · EVALUATOR_ERROR 는 `detected is False`·`actualCodes == []` · WRONG_TARGET_NOT_COUNTED 는 기대 코드 부재·다른 거부 코드 존재·`detected is False` · id 목록·순서 일치.
- 집계 재계산: rows 로 `casesTotal/casesPassed/detectedCount/evaluatorErrorClassified/wrongTargetNotCounted` 를 다시 세어 저장 정확 int 와 대조(`40/40/38/1/1`).
- 플래그·기준 상태: `allPassed`, `baselineCleanAccepted`, `baselineCleanState`(R15-A VERIFIED·R15-B VERIFIED·R15-C EVIDENCE_CONDITIONS_MET·candidate VERIFIED).
- **후보 증거 전후 digest**: `candidateEvidenceUnchanged is True`, `candidateRootDigestBefore == After == 실제 후보 tree digest`(`19e1665d…`, 1,130파일).
- **신규 위반 코드**: `CG_CASE_CONTRACT_MISMATCH` · `CG_AGGREGATE_MISMATCH` · `CG_CANDIDATE_EVIDENCE_DIGEST_MISMATCH` · `CG_INPUT_FINGERPRINT_MISMATCH` · `CG_CONSUMPTION_INVALID`.
- **음성 대조(CG-35~40)**: CG-35 `CG-13.actualCodes=[]`(detected/casePassed/outcome 유지) → CASE_CONTRACT · CG-36 소비 행 `expectedCode` 변조 → CASE_CONTRACT · CG-37 `candidateEvidenceUnchanged=false` → EVIDENCE_DIGEST · CG-38 `CG-23` EVALUATOR_ERROR 행 `detected=true` 위조 → CASE_CONTRACT · CG-39 original-input 지문 전후 불일치 → INPUT_FINGERPRINT · CG-40 집계 `detectedCount` 위조 → AGGREGATE.

### 2.4 `EXT-R15-M01~M06` 및 `EXT-R15-11`

| ID | 처리 | 위치 |
|---|---|---|
| M01 | **트랙 밖 인계** — 감사 재현 팩의 `logs/apply-check-delta-self.stderr`·`patch-verification.json` 서술/로그 규약(정상 적용 확인 / 의도한 중복 적용 거부(expected rc·actual rc 병기) / 우발적 실패 구분)은 R16-G 통합·감사 요청서 작성 트랙으로 인계 | `outOfTrackHandoffItems` · 본 보고서 §5 |
| M02 | 원문 노트 모순 2건 자동 검출·정정 부록(`correctionAppendix`) 기록, **원문 무수정**. 정본 문장: `R15 isolated = R15 batch = R13 baseline; R15 isolated ≠ R14 baseline` · `R14-A 변경 함수 → R15-A 변경 함수` | `db54TransientException` · unit A `db54.transientExceptionRecord` |
| M03 | RB-146~159 범주 분리(신규 14 / 기존 보호 확인 RB-158·159 / 직접 구현 대조 RB-149~151 / 주입 지원 제한 RB-153 / 교정 후 신규 14/14) | `rbNewTestsClassification` |
| M04 | R15-C 원본 빌더(R14-G 증거)와 R16-C(R15-G 증거)의 HTTP·RB 수량 분리 표 | `verificationQuantities` |
| M05 | 5개 계보 라벨 + 산출물별 매핑(테스트 결과 JSON 은 읽기 전용이라 매트릭스에 매핑 기록) | `executionLineage.lineageLabels`/`lineagePerArtifact` |
| M06 | `baselineVerdictUnchanged`(최초/최종 판정 수락 일치)와 `originalInputUnchanged`(원본 입력 `{json,text,sha}` 정규화 지문 전후 일치) 분리. CG 결과에 지문 알고리즘·전후 값 기록 | `inputIntegrity` · `cg-selftest-r16g.json` |
| EXT-R15-11 | 해소 주장 없음 — 제품 독립 재구성·전체 바이트 검증은 이 트랙 권한 밖이며 투명 고지 유지, R16-G·외부 독립 실행 트랙으로 인계 | `outOfTrackHandoffItems` · disclosures |

## 3. 신규 검출 케이스(CG-27~40) 상세

| CG | 반례 | 기대 코드@단위 | 실제 결과(첫 검출 코드) |
|---|---|---|---|
| CG-27 | HTTP 단언 C 제거·A 복제(수량·pass·요약 유지, §16.1) | `HTTP_ASSERTION_ID_MISMATCH@R15-A` | DETECTED (`FIN-H11.C01` name hash 불일치 + detail keys + value) |
| CG-28 | `FIN-H11.detail.max` 270억→180억, pass=true 유지 | `HTTP_ASSERTION_VALUE_MISMATCH@R15-A` | DETECTED (max 관찰값 불일치 + pass inconsistent) |
| CG-29 | 사례 title 변조(수량 유지) | `HTTP_CASE_TITLE_MISMATCH@R15-A` | DETECTED (PB-X01 title hash) |
| CG-30 | R13-A 등록 케이스 PB-X01→PB-Z99 치환(수량·passedCases 유지, §16.3) | `HTTP_CASE_ID_SET_MISMATCH@R15-A` | DETECTED (caseId 목록 계약 불일치) |
| CG-31 | DB54 세 정규화 서명 누락(`None==None==None`) | `DB54_TRANSIENT_SIGNATURE_INVALID@R15-A` | DETECTED (format invalid) |
| CG-32 | DB54 batch 서명 text 변조 | `DB54_TRANSIENT_SIGNATURE_INVALID@R15-A` | DETECTED (text→hash + 원본 로그 재계산 불일치) |
| CG-33 | `isolatedRerunMatchesBaseline=true` 위조 | `DB54_TRANSIENT_RELATION_MISMATCH@R15-A` | DETECTED (재계산 False 와 모순) |
| CG-34 | 실패 서명 52건 중 1건 text 변조 | `DB54_FAILURE_SIGNATURE_INVALID@R15-A` | DETECTED (text→sha256 불일치) |
| CG-35 | 소비 CG-13 `actualCodes=[]` | `CG_CASE_CONTRACT_MISMATCH@R15-C` | DETECTED (target 부재) |
| CG-36 | 소비 CG-14 `expectedCode` 변조 | `CG_CASE_CONTRACT_MISMATCH@R15-C` | DETECTED (expectedCode 불일치) |
| CG-37 | `candidateEvidenceUnchanged=false` | `CG_CANDIDATE_EVIDENCE_DIGEST_MISMATCH@R15-C` | DETECTED (digest 계약) |
| CG-38 | 소비 CG-23(EVALUATOR_ERROR) `detected=true` 위조 | `CG_CASE_CONTRACT_MISMATCH@R15-C` | DETECTED (detected must be False) |
| CG-39 | original-input 지문 전후 불일치(M06) | `CG_INPUT_FINGERPRINT_MISMATCH@R15-C` | DETECTED (지문 before≠after) |
| CG-40 | 소비 CG 집계 `detectedCount` 위조 | `CG_AGGREGATE_MISMATCH@R15-C` | DETECTED (재계산 38 != 저장 37) |

기존 CG-01~26 은 그대로 유지되며 전건 통과했다. 집계: `casesTotal 40 · casesPassed 40 · detectedCount 38 · evaluatorErrorClassified 1(CG-23) · wrongTargetNotCounted 1(CG-24)`.

## 4. FULL 39/39 · GT · 매트릭스 · 재현

- `results/r16-full-evaluation.json` (`d03-r16c-gate-evaluation-v1`, 39/39, `failedGates []`, `evaluatedBaseline.evidenceCommit=6214bcf5…`, `evaluatedBaseline.evaluatorSha256=5f7a6e23…` = `scripts/gate_evaluator_r16.py` 실제 SHA, `currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceRootId=R16-CURRENT-CANDIDATE`).
- `results/gt-*.json` 6묶음: GT-01~66 66/66 DETECTED · 82 subcase · `evaluator.sha256`=실제 r16 평가기 SHA · `selftestRunner.sha256`=실제 r16 러너 SHA · `contract.sha256=114f9b64…` · `behaviorAssurance` 33 불리언 true.
- `results/cg-selftest-r16g.json` (`d03-r16g-cg-selftest-v3`): 40/40 · detected 38 · EE 1 · WTN 1 · `candidateRootDigestBefore=After=19e1665d…` · `originalInputFingerprintBefore=After=284a05c19ea0f432…` · `baselineVerdictUnchanged=true`.
- `results/final-gate-matrix-r16g.json` (`d03-r16g-final-gate-matrix-v1`, 00:38 KST): 3단위 + 후보 `VERIFIED` · `failClosed 0` · `httpAssertionContract 4,236/4,236` · `db54TransientException.ok=true` · `golden63DirectCompare.bindingOk=true` · `evidenceInputs 85` · `disclosures 11`.
- `results/golden63-compare-r14g-to-r15g-r16c.json` (`d03-r16c-golden63-direct-compare-v1`): R14-G→R15-G `changedDocs 0 · changedFields 0 · docs 63/63`.
- `results/r16-reproduction-compare.json`: relocated FULL rc 0 · matrix rc 0 · `gateDiff []` · `matrixTopLevelDiffKeys []` · root digest 양쪽 `bd5f115a…` 동일.
- `results/allpass-absence-r16c.json`: 결정 JSON 11종 `allPass` 키 0 · 후보 하위 2건만 check-scoped.

## 5. 인계 목록(트랙 밖)

1. **EXT-R15-M01** — R16-G 감사 요청서/재현 팩에서 `logs/apply-check-delta-self.stderr` 와 `results/patch-verification.json` 의 중복 적용 실패 로그를 3분류(정상 적용 확인 / 의도한 중복 적용 거부 — expected rc·actual rc 함께 기록 / 우발적 실패)로 명시.
2. **EXT-R15-11** — 전체 바이트 검증·제품 독립 재구성 미완료는 그대로 공개 유지. 독립 실행용 제품 기준선 접근 사본 또는 별도 독립 실행자 재현 패키지가 필요하며 R16-C 는 해소를 주장하지 않는다.
3. **R15-B·변이·DB54 예외 만료** — R16-G 통합 라운드에서 DB54 실패 상세가 안정/교정되면 이 라운드 한정 예외를 제거해야 하며, R16-C 는 예외를 자동 승계하지 않는다(만료 조건 명시).

## 6. 산출물 및 SHA-256 (전체 목록은 `SHA256SUMS.txt`)

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r16.py` | 161,243 | `5f7a6e230bf90de39f72148476fa7488d7875eea84dc7920a9b099b0176c243a` |
| `scripts/gt_self_test_r16.py` | 73,861 | `50ceaaa2b3e8b5999a6682e1fa2aa0292208edcdbcd1980f265b7666aaef05c5` |
| `scripts/make_final_gate_matrix_r16g.py` | 317,954 | `d70d3f4c3faecd3c821bfcee61f817b328a35d0f23f7b5223c5e49b1d1bd0c2a` |
| `scripts/golden63_compare_r16g.py` | 6,870 | `ed5a73033c26384f309532e2fe15090abcdf89de7cc77be2d041c7632ff189ad` |
| `scripts/allpass_scope_check_r16c.py` | 5,349 | `31fc79220df147ab18db7b1a45f207b8c1b74f1ae4c4e70a7a4d07410eb2add1` |
| `scripts/relocation_check_r16c.py` | 8,830 | `6d813e9fdabc66737482f925a7ad5c763597f03fb55e3d6369f946620440e4d5` |
| `scripts/cmp_full_tests_r16g.py` | 16,020 | `158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443` |
| `results/r16-full-evaluation.json` | 55,249 | `6fb28b75896e8bdb4b526398f58374b9d4048b70239d14dbb2de6e62a23753e7` |
| `results/r16-relocated-evaluation.json` | 55,258 | `01b9503c30e748bcc583f2ed2e878e6e525d85bb7ac88b171dba3e52810e4be7` |
| `results/r16-reproduction-compare.json` | 2,850 | `e81443a2f29e1e74b63271b4529c1abcbd783f9647fa93cb7a08a3f5ecbcbedc` |
| `results/golden63-compare-r14g-to-r15g-r16c.json` | 7,438 | `db714307d40d6261dae62d40cf6c46ce33f24e05479f1034144fc8f7a0751ed9` |
| `results/cg-selftest-r16g.json` | 37,303 | `d06188472038ddab9feb9b9972e7d5e329972afcba78bcf683bb41f444394493` |
| `results/final-gate-matrix-r16g.json` | 188,153 | `5f7aca6d14d6852676ba505f0cbabe58837684bfaf73478581376743c76ce1b7` |
| `results/allpass-absence-r16c.json` | 2,309 | `84b005e3df679e31763c3bfab09ae892529a673caf84bed4fa71d59820c295e8` |
| `results/gt-01-16-selftest.json` | 21,983 | `465cef704ae07272c4dfce9627f9b20b8e80fdab82583cda49849618a90dd1e5` |
| `results/gt-17-32-selftest.json` | 27,387 | `e2055c22ecf813b408726af0e48155b8d1ae7b36b169eb75e51206fd0d3ebfe0` |
| `results/gt-33-46-selftest.json` | 19,986 | `e7912e3a182c8d94e4af19326678a86c52e974aa82377231fb2ef83af4360eb6` |
| `results/gt-47-53-selftest.json` | 12,089 | `1f91eab21f7872e29e8692d6f3fb36e00fe88afcf56728734fab3928808baa2e` |
| `results/gt-54-60-selftest.json` | 12,183 | `8b26d2e1d1be69c0ce77a2e967f293e033679d76ff42f58dcb31a266f8f5ac01` |
| `results/gt-61-66-selftest.json` | 11,256 | `8c6f537610c02a656fafdc91ec976e323a400a48213f228e328cb6852a97b891` |

- 평가기·러너 해시 결박: `r16-full-evaluation.json` `evaluatedBaseline.evaluatorSha256` 및 GT 6묶음의 `evaluator.sha256`·`selftestRunner.sha256` 이 실제 파일 SHA 와 일치(매트릭스가 강제).
- 동결 R10-G `results/gate-contract.json` sha256 `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`.

## 7. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r16-c-gate-assurance-20270101

# 1) GT-01~66 자체시험 (원본 무수정·사본 변조, ~90초)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r16.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r16c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r16.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --candidate-stage R16 --out ./results/r16-full-evaluation.json

# 3) 골든63 직접 비교 R14-G -> R15-G
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/golden63_compare_r16g.py \
  --baseline-root /workspace/downloads/d03-p2r14-g-final-integrated-20261231 \
  --candidate-root /workspace/downloads/d03-p2r15-g-final-integrated-20261231 \
  --out ./results/golden63-compare-r14g-to-r15g-r16c.json

# 4) CG-01~40 자기시험 + 매트릭스, 그리고 최종 매트릭스 재생성
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r16g.py --cg-selftest \
  --out ./results/final-gate-matrix-r16g.json --cg-out ./results/cg-selftest-r16g.json
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r16g.py \
  --out ./results/final-gate-matrix-r16g.json

# 5) 경로 이전 재현 (임시 복사·재실행·비교·정리) 후 allPass 범위 점검
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/relocation_check_r16c.py --tmp-root /workspace/tmp_r16c
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/allpass_scope_check_r16c.py --out ./results/allpass-absence-r16c.json

# 6) 패키지 체크섬
sha256sum -c SHA256SUMS.txt
```

## 8. 한계·투명 고지

1. **FULL 39/39 의 의미**: 동결 R10-G 증거 기준선에 대한 평가기 회귀다. 현재 후보 안전성·승인·운영 전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).
2. **후보 증거 범위**: R16-C 판정은 R15-G 통합 증거(root `19e1665d…`, 1,130파일)를 읽기 전용으로 재판정한 것이다. R16-C 는 제품 HTTP·RB·DB54·변이·Chromium 시험을 새로 실행하지 않았고 R15-G 패키지의 산출물(단위 R15-A/B/C)을 계약으로 재검증·인용했다. R16-A/B 신규 패치 통합 후보는 R16-G 통합 단계에서 이 빌더를 다시 실행해야 한다(`--candidate-root`·`--golden-baseline-root`·`--r13-baseline-root`·`--candidate-stage` 인자화).
3. **평가기 변경 범위**: `gate_evaluator_r16.py` 는 R15-C 평가기의 39게이트(G01~G39) 로직을 변경 없이 r16c 신원·스키마 문자열만 갱신했다. R16-C 교정은 매트릭스 빌더(`make_final_gate_matrix_r16g.py`)의 HTTP 단언 계약·DB54 예외 재계산·CG 소비 계약에 있다.
4. **DB54 예외**: R14-G 배치 로그 1건의 기존 실패 상세 변동에 대한 **라운드 한정 예외**다. 원문 확인 파일은 무수정이며, 노트 모순 2건은 정정 부록으로만 기록했다(M02). R16-G 이후 라운드에서 자동 승계하지 않는다.
5. **CG-23·CG-24 는 검출 계상 제외**: EVALUATOR_ERROR 분류·목표 외 실패 불인정을 통과 조건으로 삼는다. 따라서 DETECTED 는 38건, 계약 충족은 40/40이다.
6. **트랙 밖 항목**: EXT-R15-M01(패치 중복 적용 로그 규약)과 EXT-R15-11(전체 바이트·제품 독립 재구성)은 해소를 주장하지 않고 인계 목록으로 분리했다.
7. **경로 이전 재현**: 복사본은 동일 디렉터리명(`d03-p2r…`)을 유지했고 R13-G 로그 루트도 함께 복사했다(transient 원본 로그 재계산에 필요).
8. 이번 트랙의 기존 미해소 지적(EXT-R15-01~08 제품 A/B 트랙 사안)은 R16-A/B 트랙 범위이며 R16-C 는 해소를 주장하지 않는다.
