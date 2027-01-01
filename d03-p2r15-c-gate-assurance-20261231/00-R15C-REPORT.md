# D-03 P2-R15-C — 게이트 판정기·개별 단언 결박·골든63 직접 비교·canonical 경로·CG-13~26 보고서

- 작성일: 2026-12-31 (KST)
- 대상 감사 의견서: `/workspace/downloads/d03-v845-audit-reply-20261231.txt` (3,475줄, v8.45) — `EXT-R14-10~12`·`EXT-R14-14` MAJOR, `EXT-R14-M03~M06` MINOR, 반례 `CG-13~26`
- 입력(읽기 전용, 무수정):
  - 기준 게이트 평가기·자체시험: `/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/` (`gate_evaluator_r14.py` `d91e167e…` · `gt_self_test_r14.py` `27d6221d…`)
  - R14-G 판정기(입력 원형): `/workspace/downloads/d03-p2r14-g-final-integrated-20261231/scripts/make_final_gate_matrix_r14g.py` (`48fb3ff3…`)
  - 동결 기준선 증거: `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/` (tree digest `bd5f115a…` · 1,676파일 · `gate-contract.json` `114f9b64…`)
  - 골든63 직접 비교 기준선: `/workspace/downloads/d03-p2r13-g-final-integrated-20261231/` (`results/golden63-r13g.json` `7de6baac…`)
  - 현재 후보 증거: `/workspace/downloads/d03-p2r14-g-final-integrated-20261231/` (격리 후보 커밋 `f7c4c92e…` · tree `617ef63c…`, 읽기 전용)
- 산출물: `/workspace/downloads/d03-p2r15-c-gate-assurance-20261231/`
- 경계: `/workspace/dart`·`rhk103/dart`·IAAS·기존 `R14-*` 산출물·GitHub 푸시 무접촉 (읽기 전용 증거만 사용)

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (`gate_evaluator_r15.py`, 동결 R10-G, 39게이트) | **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `overallState=EVIDENCE_CONDITIONS_MET` · `failedGates=[]` · 상태분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 |
| GT 자체시험 | **GT-01~66 66/66 DETECTED · 82 subcase** (GT-01~16 16 · GT-17~32 16 · GT-33~46 14 · GT-47~53 7 · GT-54~60 7 · **GT-61~66 6/6 신규**) · `realEvidenceUnchanged=true` · `behaviorAssurance` 불리언 **33개 전부 true** · `literalPassPatternMatches=0`(정확 int) |
| CG 매트릭스 자기시험 | **CG-01~26 26/26 계약 충족** — CG-01~22·25·26 **24건 CONTROLLED_REJECTION(DETECTED, 기대 코드·단위 정확 일치)** + **CG-23 EVALUATOR_ERROR 분류**(검출로 계상 금지) + **CG-24 WRONG_TARGET_NOT_COUNTED**(목표 외 실패 불인정) · `baselineCleanAccepted=true` · `candidateEvidenceUnchanged=true` |
| `EXT-R14-10` 개별 단언 ↔ 요약 결박 | HTTP 6종×post/fs 의 `cases[].checks[]`·`caseId` 중복·`passedCases`/`failedCases` 재계산, RB 16파일 292 체크·ID 집합 재계산, Chromium 3종 `checks[]`, DB54 **51파일 정확 등록 집합**, 변이 15+17 개별 결과, 골든63 원본 문서, 전체 node TAP footer 재계산 — 전부 요약과 대조. `failClosed.violations`·`errorCodes` 코드화 |
| `EXT-R14-11` 골든63 직접 비교 | **R13-G → R14-G 직접 비교** `results/golden63-compare-r13g-to-r14g.json` — 양쪽 입력 파일 SHA-256(`7de6baac…`·`0fc4e14d…`)·문서 ID 집합 지문(`ae4aa1df…` 양쪽 동일)·필드 계약 지문(`bb64d3c7…` 양쪽 동일)·`changedDocs 0·changedFields 0` · 원본 문서에서 재계산 · R14-G 라벨 오기(`R12-G`) 정정 기록 |
| `EXT-R14-12` CG 예상 코드 정확 일치 | 각 CG에 `expectedOutcome`·`expectedCode`·`expectedUnit` 선언, 정확 일치만 DETECTED. 일반 예외는 `EVALUATOR_ERROR`(CG-23), 목표 외 코드만 있는 거부는 `WRONG_TARGET_NOT_COUNTED`(CG-24) |
| `EXT-R14-14` canonical 경로 결박 | `qualify_evidence_path_errors` 가 canonical POSIX 상대경로 강제(`.`/`..`/빈 세그먼트/역슬래시/물결/중복·후행 `/` 거부, `normpath` 불변), `canonical_evidence_path_errors` 가 `os.path.realpath` 루트 내부 + 존재 확인. 게이트 39건 `evidencePathErrors=[]`·`canonicalEvidencePathErrors=[]`, 공격 12종 전건 거부, GT-61~66 검출 |
| `EXT-R14-M03` allPass 범위 | 결정 JSON 10종 + 후보 R14-G 평가결과 = **allPass 키 0건**. 후보 하위 검사 2건(`patch-verification.json summary.allPass`, `manifest-contract-check.json allPass`)은 check-scoped 로 별도 열거 (`allPassScope`·`allpass-absence-r15c.json`) |
| `EXT-R14-M04` 플레이스홀더 동적화 | `candidate_root_id(stage) = <stage>-CURRENT-CANDIDATE` (기본 `R15-CURRENT-CANDIDATE`, `--candidate-stage`/`D03_CANDIDATE_STAGE`). evaluator 소스에 `R13-CURRENT-CANDIDATE` 리터럴 0건(G38 강제). GT-62·CG-25 검출 |
| `EXT-R14-M05` 패치 문구 정정 기준 | 실제 delta 패치 목록 = **1 수정(`shared.ts`) + 1 신규 시험 파일**, 누적 109 = 108 + 신규 1. R14-G `patch-verification.json` 원문의 모순 문구 1건(`기존 2 수정 파일은 R13-G에서 이미 변경됨`)을 `wordingConsistency`에 열거하고 정정 문구 명시(원문 무수정) |
| `EXT-R14-M06` 실행 계보 분리 | `executionLineage` — 선동결 dist(298파일, 통합 HTTP·Chromium·DB54 대상) vs R14-A 신규 단위시험의 **별도 임시 esbuild 번들**(delta 패치 L603·609·616·618, `usesFrozenDist=false`) 분리 기록 |
| 후보 판정 (`final-gate-matrix-r15g.json`) | 단위 **R14-A `VERIFIED` · R14-B `VERIFIED` · R15-C `EVIDENCE_CONDITIONS_MET`** · `currentCandidateVerification.verificationState=VERIFIED` (evidenceRootId `R15-CURRENT-CANDIDATE`, source R14-G 패키지) · `failClosed.rejected=false` · errors 0 · violations 0 · `approvalIssued=false` · `operationalCutoverReady=false` |
| 경로 이전 재현 | 패키지+세 증거 루트(R10-G·R13-G·R14-G)를 `/workspace/tmp_r15c/relocated/` 동일 이름으로 복사 → FULL 평가·매트릭스 재실행 → `gateDiff []`·`matrixTopLevelDiffKeys []` (generatedAt 제외) (`r15-reproduction-compare.json`) |
| 무결성 | 동결 R10-G·R13-G·R14-G·R14-C `sha256sum -c` 전부 RC=0 · `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 전후 동일 · `__pycache__` 0 · 임시 루트 삭제 |
| 패키지 체크섬 | `SHA256SUMS.txt` 자기 제외 전 파일 `sha256sum -c` OK (BOM/CR 없음, 최종 LF, 2-space) |

## 2. 지적별 교정 대응

### 2.1 `EXT-R14-10` (MAJOR) — 요약값과 개별 단언의 직접 결박

`make_final_gate_matrix_r15g.py` 는 요약을 신뢰하지 않고 개별 자료에서 재계산해 대조한다. 실패는 `failClosed.violations`의 `{code, unit, message}`와 `failClosed.errorCodes`로 남는다.

| 영역 | 재계산·결박 내용 | 대응 코드 |
|---|---|---|
| HTTP 6종(post/fs 12파일) | `cases[].checks[]` 순회로 사례 수·통과 사례·체크 수·통과 체크 수를 재계산, `caseId` 타입·중복, `case.pass`와 체크 일관성, `passedCases`/`failedCases` 순서 일치, 요약 카운터 **정확 int**(`type is int`) 강제, 계약(사례/체크 수·기대 통과 사례) 대조, post↔fs 일치 | `HTTP_CHECK_FAILED`, `HTTP_CHECK_COUNT_MISMATCH`, `HTTP_DUPLICATE_CASE_ID`, `HTTP_SUMMARY_TYPE_INVALID`, `HTTP_SUMMARY_COUNT_MISMATCH`, `HTTP_CASE_CHECK_INCONSISTENT`, `HTTP_PASSED_CASES_MISMATCH`, `HTTP_SPEC_MISMATCH`, `HTTP_CASE_FAILED`, `HTTP_POST_FS_MISMATCH`, `HTTP_CASES_INVALID` |
| RB 16파일 | `checks[]`에서 총계·통과·실패 재계산, ID 정확 집합·per-ID `pass is True`, `summary` 정확 int·`failed=[]`, `guardSha256` 실제 가드 sha 일치 | `RB_SUMMARY_TYPE_INVALID`, `RB_SUMMARY_COUNT_MISMATCH`, `RB_ID_SET_MISMATCH`, `RB_GUARD_SHA_MISMATCH` |
| DB54 3배치 | 파일 행을 동적 합산 + **51파일 정확 등록 집합**(동일 건수 파일 대체 검출) + 카운터 음수 거부 + 배치 tag·서버로그·시각 단조 + 실패 서명 대조 | `DB54_FILE_SET_MISMATCH`, `DB54_NEGATIVE_COUNTER`, `DB54_DUPLICATE_FILE`, `DB54_SUMMARY_RAN_MISMATCH`, `DB54_AGGREGATE_MISMATCH`, `DB54_FAILURE_SIGNATURE_MISMATCH` |
| 지정 회귀 6종 | `logs/designated-run.out` 원문 라인과 `designated-regressions.json` 항목 일치 | `DESIGNATED_MISMATCH`, `DESIGNATED_RAW_MISMATCH` |
| 전체 node | 그룹 로그 TAP footer(`# tests/pass/fail/cancelled/skipped`)를 원문에서 파싱해 그룹 요약과 대조, 그룹 sha256 실물 결박 | `FULL_NODE_FOOTER_MISMATCH`, `FULL_NODE_SUMMARY_INVALID`, `COMPARE_BASELINE_MISMATCH` |
| 변이 | `mutations-r14a.json` 개별 15건·`mutations-r14b` 17건의 `killed` 재계산이 요약과 일치 | `MUTATION_SUMMARY_MISMATCH` |
| Chromium 3종 | `checks[]`에서 통과 수 재계산, `checksPass`/`checksTotal`/`pass`·`consoleErrors` 대조 | `CHROMIUM_CHECK_FAILED`, `CHROMIUM_SUMMARY_MISMATCH` |
| 골든63 | 원본 문서에서 비교를 재계산해 비교 JSON과 대조 | `GOLDEN_RECOMPUTED_MISMATCH` 등(§2.2) |

### 2.2 `EXT-R14-11` (MAJOR) — 골든63 직접 비교 기준선·지문 검증

- `scripts/golden63_compare_r15g.py` → `results/golden63-compare-r13g-to-r14g.json` (schema `d03-r15c-golden63-direct-compare-v1`).
- 직접 비교: `R13-G results/golden63-r13g.json` (sha256 `7de6baaccba01a532f664bfcdbca5f227cdb8959e13c16001e62e2538d6cbf4e`, 181,545 B, docs 63) → `R14-G results/golden63-r14g.json` (sha256 `0fc4e14db4027bdeaccc351437f6651c1bb9f34bf8a142abad7b4931aebf8458`, docs 63). 결과 `changedDocs 0 · changedFields 0 · extraDocs [] · missingDocs []`.
- 바인딩 지문: 문서 ID 집합 지문 `sha256(sorted docIds) = ae4aa1df2bb2a5f7099536197551aa594c61959ea35f3caeabeab7187a1eafbe` (양쪽 동일), 필드 계약 지문 `sha256(sorted "docId:fields") = bb64d3c727b7c755eedbd1e4fbf05ff5e56f6536e635fbd6b1f3accbcf23c905` (양쪽 동일, 비교 필드 67종).
- 정정 기록(`metadataCorrection`): R14-G `results/golden63-compare.json` 은 `baseline: …golden63-r12g.json` 으로 라벨을 달았지만 실제 비교 스크립트(`scripts/golden63_compare_r14g.py`)는 `golden63-r13g.json` 을 읽었다 — 원문은 보존하고 이 파일을 직접 R13-G→R14-G 비교의 정본으로 제시.
- 빌더 검증: 기준선/후보 stageId 가 각 루트 디렉터리명에서 파생된 값과 일치, 두 입력 파일 sha256 이 실물 sha 와 일치, 문서 ID·필드 지문이 원본에서 재계산한 값과 일치, 비교 요약이 원본 재계산과 일치, 63/63. 위반 코드: `GOLDEN_BASELINE_SWAPPED`, `GOLDEN_FINGERPRINT_MISSING`, `GOLDEN_DOC_IDENTITY_CHANGED`, `GOLDEN_RECOMPUTED_MISMATCH`, `GOLDEN_DOC_COUNT_MISMATCH`, `GOLDEN_CURRENT_SHA_MISMATCH`.

### 2.3 `EXT-R14-12` (MAJOR) — CG 자체시험의 예상 코드·사유 정확 일치

`run_cg_selftest()` 산출 `results/cg-selftest-r15g.json` (schema `d03-r15g-cg-selftest-v2`). 각 사례는 `expectedOutcome`·`expectedCode`·`expectedUnit` 을 선언하고 다음 분류로만 판정한다.

- `CONTROLLED_REJECTION`: `failClosed.violations` 에 (기대 단위, 기대 코드) 쌍이 **정확히 존재** — 이것만 `detected=true` 로 계상.
- `EVALUATOR_ERROR`: `build_matrix` 가 예상 못 한 내부 예외를 던짐 — 검출로 계상하지 않음(CG-23: `results/cleanup.json` 을 정수로 치환 → `AttributeError: 'int' object has no attribute 'get'`).
- `WRONG_TARGET_NOT_COUNTED`: 거부는 됐으나 기대 코드·단위가 없음 — 목표 검출로 인정하지 않음(CG-24: Chromium 변조만으로 `CHROMIUM_CHECK_FAILED` 발생, 기대 코드 `HTTP_CHECK_COUNT_MISMATCH` 부재).
- 사례별 기록: 기대 단위/코드, 실제 코드 목록, 예외 여부, `casePassed`. 실행 전후 후보 루트 digest(`candidateRootDigestBefore/After`) 동일 = `candidateEvidenceUnchanged=true`, 기준 입력 재빌드 정상 = `originalInputUnchanged=true`.

**CG-01~12(기존)**: 12/12 기대 코드 정확 일치(DETECTED).
**CG-13~26(신규)**:

| CG | 반례 | 기대 결과 | 실제 결과·검출 코드 |
|---|---|---|---|
| CG-13 | HTTP 실제 단언 1개 제거·summary 유지 | 검출 | CONTROLLED_REJECTION · `HTTP_CHECK_COUNT_MISMATCH`@R14-A |
| CG-14 | HTTP 개별 pass=false·summary 유지 | 검출 | CONTROLLED_REJECTION · `HTTP_CHECK_FAILED`@R14-A |
| CG-15 | 동일 사례 ID 중복·요약 수량 정상 | 검출 | CONTROLLED_REJECTION · `HTTP_DUPLICATE_CASE_ID`@R14-A |
| CG-16 | 51개 DB 시험 파일 중 하나를 다른 파일로 대체 | 검출 | CONTROLLED_REJECTION · `DB54_FILE_SET_MISMATCH`@R14-A |
| CG-17 | DB 카운터 음수·합계 유지 | 검출 | CONTROLLED_REJECTION · `DB54_NEGATIVE_COUNTER`@R14-A |
| CG-18 | HTTP 성공 수를 boolean으로 변경 | 검출 | CONTROLLED_REJECTION · `HTTP_SUMMARY_TYPE_INVALID`@R14-A |
| CG-19 | RB 실패 수를 false로 변경 | 검출 | CONTROLLED_REJECTION · `RB_SUMMARY_TYPE_INVALID`@R14-B |
| CG-20 | 골든 기준선만 다른 후보로 교체 | 검출 | CONTROLLED_REJECTION · `GOLDEN_BASELINE_SWAPPED`@R14-A |
| CG-21 | 골든 비교 대상 지문 누락 | 검출 | CONTROLLED_REJECTION · `GOLDEN_FINGERPRINT_MISSING`@R14-A |
| CG-22 | golden docs 수 유지·문서 신원 변경 | 검출 | CONTROLLED_REJECTION · `GOLDEN_DOC_IDENTITY_CHANGED`@R14-A |
| CG-23 | 예상하지 못한 평가기 내부 예외 | EVALUATOR_ERROR | `EVALUATOR_ERROR` 분류 확인(검출 계상 제외) |
| CG-24 | 변조 목적과 무관한 실패만 존재 | 목표 검출 불인정 | `WRONG_TARGET_NOT_COUNTED` 확인(검출 계상 제외) |
| CG-25 | 정상 대상의 증거 루트 식별 불일치 | 검출 | CONTROLLED_REJECTION · `EVIDENCE_ROOT_ID_MISMATCH`@R15-C |
| CG-26 | 원본 카운터와 개별 변이 결과 불일치 | 검출 | CONTROLLED_REJECTION · `MUTATION_SUMMARY_MISMATCH`@R14-A |

집계: `casesTotal 26 · casesPassed 26 · detectedCount 24 · evaluatorErrorClassified 1 · wrongTargetNotCounted 1 · allPassed true · baselineCleanAccepted true`. (감사 §15.5 권고대로 CG-23 은 검증 성공 건수에 포함하지 않았고, CG-24 는 목표 검출로 인정하지 않는 것이 통과 조건이다.)

### 2.4 `EXT-R14-14` (MAJOR) — 정규 경로(canonical) 결박

- `qualify_evidence_path_errors(rel)`: 문자열 접두 일치만으로 통과하지 않는다. canonical POSIX 상대경로 규칙 — `.`/`..` 세그먼트, 빈 세그먼트(`//`), 역슬래시, `~`, 선행/후행 `/`, `posixpath.normpath` 로 변하는 비정규형을 모두 거부. `package:`·`evidence-roots/<baseline>/` 접두 뒤 나머지에도 같은 규칙 적용.
- `canonical_evidence_path_errors(rel, evidence_root, package_root)`: 정규형 규칙 통과 후 `os.path.realpath` 로 해석한 대상이 `os.path.realpath(evidence_root)` 내부인지 `os.path.commonpath` 로 확인하고, 존재하는 일반 파일인지 검사. `..`·심볼릭 링크·대체 구분자로 루트를 벗어나면 거부.
- `evaluate()` 는 게이트 39건의 모든 evidence 원문(159건)에 두 검사를 적용해 `evidencePathErrors`·`canonicalEvidencePathErrors` 를 부착하고 오류 시 `pass=false`·`state=FAILED`. FULL 39/39 결과 두 목록 모두 `[]`.
- `evidencePathContract.canonicalBindingEnforced=true`, `canonicalRule` 명시. 자체시험 `cleanControl.qualifiedEvidenceContract`(schema `d03-r15c-qualified-evidence-contract-v2`)에 `allCanonicalWithinBaselineRoot=true`·`canonicalViolations=[]`·`canonicalTargetsVerified=153`·`canonicalAttackProbes {count:12, rejected:12, rejectedAll:true}`·`canonicalRootDigest` 를 넣고 G38 이 강제.
- `behaviorAssurance` 신규 3개: `canonicalPathNormalizationEnforced`, `realpathEscapeRejected`(임시 루트에 실제 심볼릭 링크 탈출 시나리오 포함), `dynamicCandidateRootIdDerived`. 신규 GT-61~66(6/6 DETECTED): canonical 계약 위반·이전 스테이지 하드코딩 root id·subcase canonical 경로 `..` traversal·정규화 플래그 false·stage/namespace 불일치·canonicalViolations 비어있지 않음.

### 2.5 `EXT-R14-M03~M06` (MINOR)

- **M03 allPass 범위**: `allPassScope` 블록 + `results/allpass-absence-r15c.json`. 결정 JSON(r15 FULL·relocated 평가, 최종 매트릭스, CG 자체시험, GT 묶음 6종, 후보 R14-G 평가결과)에서 `allPass` **키** 0건(부분문자열이 아닌 키 완전 일치 재귀 탐색). 후보 하위 검사 JSON 2건(`results/patch-verification.json` → `summary.allPass`, `results/manifest-contract-check.json` → `allPass`)은 검사-scoped 불리언으로 출처·의미와 함께 열거.
- **M04 동적 후보 스테이지**: `gate_evaluator_r15.py` 의 `candidate_root_id(stage)`/`candidate_evidence_root_id()`/`candidate_evidence_path()` 로 `evidenceRootId=<stage>-CURRENT-CANDIDATE` 파생(기본 `R15-CURRENT-CANDIDATE`, CLI `--candidate-stage`·env `D03_CANDIDATE_STAGE`). `currentR13CandidateVerification` → `currentCandidateVerification` 로 일반화. evaluator 소스에 `R13-CURRENT-CANDIDATE` 리터럴 0건(G38 이 소스 검사), `behaviorAssurance.dynamicCandidateRootIdDerived=true`, GT-62·CG-25 검출.
- **M05 패치 문구 정정 기준**: `wordingConsistency` — delta 패치(`r14-delta-from-r13g.patch`)의 실제 파일 목록 `1 modified(shared.ts) + 1 new test file(d03-r14a-ownership-cover-exactness.test.mjs)`, 누적 109 = R13-G 108 + 신규 1. `patch-verification.json` 원문에서 모순 문구 1건(`patch-verification.json/outputPatches/cumulative-r14-from-head.patch/note`: "기존 2 수정 파일은 R13-G에서 이미 변경됨")을 열거, `verdict=SOURCE_NOTE_CONTRADICTS_FILE_LIST_CORRECTED_IN_R15C_REPORT`, 정본 문구(`canonicalWording`) 명시. 원문 무수정.
- **M06 실행 계보**: `executionLineage` — `frozenDist`(298파일=api 194+admin 104, `firstDistFrozenAt` 18:56:07, 통합 HTTP·Chromium·DB54 대상) vs `separateTempBundleUnitTests`(`d03-r14a-ownership-cover-exactness.test.mjs` — esbuild 가 `routes/admin/shared.ts` 를 `./r14a-shared-<pid>.mjs` 로 실행 시 번들, `usesFrozenDist=false`, delta 패치 L603·609·616·618). `lineageDistinctionRecorded=true`.

## 3. GT 자체시험 결과

| 묶음 | 파일 | 검출 | subcase |
|---|---|---:|---:|
| GT-01~16 | `results/gt-01-16-selftest.json` | 16/16 | 18 |
| GT-17~32 | `results/gt-17-32-selftest.json` | 16/16 | 28 |
| GT-33~46 | `results/gt-33-46-selftest.json` | 14/14 | 16 |
| GT-47~53 | `results/gt-47-53-selftest.json` | 7/7 | 7 |
| GT-54~60 | `results/gt-54-60-selftest.json` | 7/7 | 7 |
| **GT-61~66 (신규)** | `results/gt-61-66-selftest.json` | **6/6** | 6 |
| **합계** | | **66/66 DETECTED** | **82** |

- 신규 GT-61 qualifiedEvidenceContract canonical 위반 / GT-62 후보 root id 이전 스테이지 하드코딩 / GT-63 subcase `canonicalEvidencePath` `..` traversal / GT-64 `canonicalPathNormalizationEnforced=false` / GT-65 `candidateStage`·경로 네임스페이스 불일치 / GT-66 `canonicalViolations` 비어있지 않음 — 모두 G38 검출.
- `behaviorAssurance` 33개 불리언 전부 `true`(기존 30 + 신규 3), `literalPassPatternMatches=0`(정확 int), `subcaseOrderAgnosticAccepted=true`(역순 재정렬 정상 대조군 G38 통과), `realEvidenceUnchanged=true`(root digest `bd5f115a…` 전후 동일, 1,676파일).
- G38 `actual`: `GT-01~16 16/16 · GT-17~32 16/16 · GT-33~46 14/14 · GT-47~53 7/7 · GT-54~60 7/7 · GT-61~66 6/6 = 66/66 DETECTED · evaluator sha 7ea9ebcd7b28… · runner/contract SHA bound · root digest bd5f115a2c04… · pre/post digest identity enforced · subcase exact-int contract + failed-gate list contract enforced · baseline/current path namespace separated(dynamic stage) · canonical path + realpath containment enforced · literal pattern 0 (static-only)`

## 4. FULL 39/39 · 매트릭스 · 재현

- `results/r15-full-evaluation.json`: `d03-r15c-gate-evaluation-v1` · 39/39 · `failedGates []` · `evaluationSucceeded/Complete/coverageComplete/evidenceConsistent = true` · `evaluatedBaseline.evidenceCommit = 6214bcf5…`(동결 계약 `patch.candidateCommit`) · `evaluatedBaseline.evaluatorSha256 = 7ea9ebcd…` · `currentCandidateEvaluation.status = NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `evidenceRootId = R15-CURRENT-CANDIDATE`, `evidenceCommit = null`.
- `results/final-gate-matrix-r15g.json` (`d03-r15g-final-gate-matrix-v1`): `unitStates` R14-A `VERIFIED` · R14-B `VERIFIED` · R15-C `EVIDENCE_CONDITIONS_MET` · `currentCandidateVerification.verificationState=VERIFIED` (`evidenceRootId R15-CURRENT-CANDIDATE`, `evidencePackageStage R14-G`) · `failClosed {rejected:false, errors:[], violations:[], errorCodes:[]}` · `allPass` 키 0건 · `approvalIssued=false` · `operationalCutoverReady=false` · `technicalReadiness/businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evidenceInputs 85` · `db54Aggregate.fileRegistry {exactMatch:true, expectedCount:51, observedCount:51}` · `golden63DirectCompare.bindingOk=true` · `evidenceConfirmation.matrixGeneratedAfterCandidateCleanup=true`.
- `results/r15-reproduction-compare.json`: 이전 실행 — 패키지·R10-G·R13-G·R14-G 를 `/workspace/tmp_r15c/relocated/` 로 복사(동일 디렉터리명) → relocated FULL 평가 rc 0(39/39, `gateDiff []`, `evaluatedRoot` 외 요약 동일) · relocated 매트릭스 rc 0(`matrixTopLevelDiffKeys []`, `failClosed false`, `allPassKeys []`) · root tree digest 양쪽 `bd5f115a…` 동일. 실행 후 relocated 루트 삭제.

## 5. 산출물 및 SHA-256 (전체 목록은 `SHA256SUMS.txt`)

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r15.py` | 161,006 | `7ea9ebcd7b2868c5b40acab6992fce40534facd63df22b8da56e9dff8f04c76b` |
| `scripts/gt_self_test_r15.py` | 73,844 | `145872da633bd4b75648b87e48ce473b4c3f5c5847574f4353a5545d8c057c0b` |
| `scripts/make_final_gate_matrix_r15g.py` | 147,508 | `b1626f9dc4a04742f74f8e584ba3b236f28d571b9f62d623a96fe49c050c6a7f` |
| `scripts/golden63_compare_r15g.py` | 8,098 | `64b68b240f14e5ddd028d0511786620af857d1a406d0bb090bf254ca99473ff7` |
| `scripts/allpass_scope_check_r15c.py` | 5,333 | `48559b2ad99525a01ec485d13a5a12b50e054b983030889cbb370604363a934a` |
| `scripts/relocation_check_r15c.py` | 8,540 | `1d34db6b319888c35f5ec89b2ec0a764a5b78b4d057b7646863d0d33ed3d84e5` |
| `scripts/cmp_full_tests_r15g.py` | 16,020 | `158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443` (R14-C 원본과 바이트 동일) |
| `results/r15-full-evaluation.json` | 55,249 | `c3af7f5d729e2735a0b8aeb8e169b704bdbbf602ebc149b88b3f3b65a7fb0932` |
| `results/r15-relocated-evaluation.json` | 55,258 | `9809ba67a7be56be8576e5a52aff442c001032826553ce6d03ac741b0fcc123d` |
| `results/r15-reproduction-compare.json` | 2,850 | `ebfa1089d876ec00bfd6a7acbc1b1f1e8588ecec97562892eede4dea0bf632d0` |
| `results/golden63-compare-r13g-to-r14g.json` | 7,734 | `e42c431bd9aa70cc83930c44cbfe491af972142b9db416112ed9baf1ff5c21c1` |
| `results/cg-selftest-r15g.json` | 23,202 | `49bf08a768d4027b3572f7e63499bcb7e35f3f2d9231476e26eaaa33e7441ff9` |
| `results/final-gate-matrix-r15g.json` | 141,738 | `c17389f2c92a4bd1f19318414c9023d7e9360377bb441d4f1be6a7b71db72116` |
| `results/allpass-absence-r15c.json` | 2,309 | `6afc3a2cb4c8a7bda766b177e2c2d13267fd4aee0a2e6d61f1122200908d83f2` |
| `results/gt-61-66-selftest.json` | 11,256 | `03e452364cec6f1c4b10bd87b267af0e25a6091a406e3eaef35989aebd08cf3f` |

- 평가기·러너 해시 결박: `results/r15-full-evaluation.json`의 `evaluatedBaseline.evaluatorSha256` 및 GT 6묶음의 `evaluator.sha256`·`selftestRunner.sha256` 이 실제 파일 SHA와 일치(매트릭스가 강제).
- 동결 R10-G `results/gate-contract.json` sha256 `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`.

## 6. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r15-c-gate-assurance-20261231

# 1) GT-01~66 자체시험 (원본 무수정·사본 변조, ~90초)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r15.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r15c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r15.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --out ./results/r15-full-evaluation.json

# 3) 골든63 직접 비교 R13-G -> R14-G
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/golden63_compare_r15g.py \
  --baseline-root /workspace/downloads/d03-p2r13-g-final-integrated-20261231 \
  --candidate-root /workspace/downloads/d03-p2r14-g-final-integrated-20261231 \
  --out ./results/golden63-compare-r13g-to-r14g.json

# 4) CG-01~26 자기시험 + 매트릭스, 그리고 최종 매트릭스 재생성
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r15g.py --cg-selftest \
  --out ./results/final-gate-matrix-r15g.json --cg-out ./results/cg-selftest-r15g.json
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r15g.py \
  --out ./results/final-gate-matrix-r15g.json

# 5) allPass 범위 점검
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/allpass_scope_check_r15c.py --out ./results/allpass-absence-r15c.json

# 6) 경로 이전 재현 (임시 복사·재실행·비교·정리)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/relocation_check_r15c.py --tmp-root /workspace/tmp_r15c

# 7) 패키지 체크섬
sha256sum -c SHA256SUMS.txt
```

## 7. 한계·투명 고지

1. **FULL 39/39 의 의미**: 동결 R10-G 증거 기준선에 대한 평가기 회귀다. 현재 후보 안전성·승인·운영 전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`).
2. **후보 증거 범위**: R15-C 판정의 `currentCandidateVerification` 은 R14-G 통합 증거(커밋 `f7c4c92e…`·tree `617ef63c…`)를 대상으로 한 R15-C 판정이다. R15-A/R15-B 신규 패치 통합 후보는 R15-G 통합 단계에서 이 빌더를 다시 실행해야 한다(`--candidate-root`·`--golden-baseline-root`·`--candidate-stage` 인자화됨).
3. **CG-23·CG-24 는 검출 계상 제외**: 감사 §15.5·§21.3 에 따라 CG-23 은 `EVALUATOR_ERROR` 분류(검출로 계상 금지), CG-24 는 목표 외 실패만 있는 거부를 `WRONG_TARGET_NOT_COUNTED` 로 분류하여 검출로 인정하지 않는 것을 통과 조건으로 삼았다. 따라서 "DETECTED" 수는 24(나머지 24건)이고 계약 충족은 26/26이다.
4. **R14-G 원문 무수정**: `results/golden63-compare.json` 의 R12-G 라벨, `patch-verification.json` 의 '기존 2 수정 파일' 문구, `allPass` 키 2건은 R14-G 원본에 그대로 남아 있으며, R15-C 는 이를 고치지 않고 정정본·모순 목록·범위 분리를 별도 산출물에 기록했다.
5. **R14-A 단위시험 번들**: `d03-r14a-ownership-cover-exactness.test.mjs` 는 esbuild 로 `shared.ts` 를 별도 임시 번들(`.r14a-shared-<pid>.mjs`)로 만들어 실행한다 — 선동결 dist 계보와 분리했다(EXT-R14-M06).
6. **경로 이전 재현**: 복사본은 동일 디렉터리명(`d03-p2r…`)을 유지했다 — stageId 가 디렉터리명에서 파생되는 계약(EXT-R13-01)을 지키기 위해서다. 다른 이름의 디렉터리로 옮기면 stage 파생 검증이 의도대로 실패한다.
7. 이번 트랙의 기존 미해소 지적(EXT-R13-13 기존 변이 122건 · EXT-R13-14 전역 타이머 · EXT-R13-15 독립 재구성 · EXT-R13-M04 identity 대조군)은 제품·R14 트랙 사안으로 R15-C 범위 밖이며 해소를 주장하지 않는다.
