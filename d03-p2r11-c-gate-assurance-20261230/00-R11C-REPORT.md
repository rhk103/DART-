# D-03 P2-R11-C — `EVIDENCE-ASSURANCE` 게이트 판정기·자체시험 교정 보고서

- 작성일: 2026-12-30 (KST)
- 대상 감사 의견: `d03-v841-audit-reply-20261230.txt` — `EVIDENCE-ASSURANCE` 단위
  (`EXT-R10-02` BLOCKER, `EXT-R10-04` BLOCKER, `EXT-R10-03/05/06/07/21` MAJOR)
- 입력 기준선(읽기 전용 무수정): `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/`
- 산출물: `/workspace/downloads/d03-p2r11-c-gate-assurance-20261230/`
- 제품 코드·`rollback_guard.mjs`·`/workspace/dart`·`IAAS` 무접촉

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (동결 R10-G 증거 루트, 39게이트) | 39/39 통과 · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` |
| 상태 분포 | `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) |
| 상위 상태 축 분리 (EXT-R10-21) | 단일 `allPass` 제거. `evaluationComplete/evidenceConsistent/verifiedGateCount/baselineExceptions/contractTransitions/knownLimitations/disclosures/unresolvedRisks/technicalReadiness/businessSafetyStatus/approvalIssued` 별도 필드 |
| 승인·업무 안전성 | `approvalIssued=false` · `technicalReadiness=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` |
| 기존 `GT-01~16` 보존 | **16/16 DETECTED** (`results/gt-01-16-selftest.json`, 사본 변조 재실측) |
| 신규 `GT-17~32` | **16/16 DETECTED** (28개 subcase, `results/gt-17-32-selftest.json`) |
| 자체시험 전체 subcase | GT-01~16 18 + GT-17~32 28 = **46개 subcase 전부 표적 게이트 검출** |
| 자체시험 동작 보증 (behaviorAssurance) | 11개 불리언 전부 `true`, `literalPassPatternMatches=0`(정적 패턴 한정 의미 명시) |
| 동결 원본 무수정 | `sha256sum -c SHA256SUMS.txt` rc=0 · 루트 tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일) 자체시험 전후 동일 |
| 다른 경로 독립 재현 | 패키지·증거 루트를 `/workspace/tmp_r11c/relocated/`로 복사해 무수정 실행 → 39개 게이트 상태·판정 전부 동일 (`results/r11-relocated-evaluation.json`) |
| 패키지 체크섬 | `SHA256SUMS.txt` 전수 OK (BOM/CR 없음, 최종 LF) |

## 2. 지적별 교정 대응

### 2.1 `EXT-R10-02` (BLOCKER) — 필수 게이트 제외·누락 시 전체 성공 반환 차단

- `gate_evaluator_r11.py`에 `REQUIRED_GATE_IDS = G01..G39` 고정 계약과 `coverage_check()`, `registry_check()`를 도입했다.
- `registry_check(GATES)`가 레지스트리 완결성(39개 일치·중복 없음·누락 0·초과 0·함수 callable)을 평가하며, 불완전하면 `REGISTRY_INVALID_FAIL_CLOSED`로 fail-closed 반환한다.
- `coverage_check(actual_ids, allowed_ids, excluded_ids, evaluation_mode)`는 실제 평가 ID 목록에 대해:
  - `missingGateIds = REQUIRED - actual` (제외 포함 누락으로 기록)
  - `duplicateGateIds` 중복 검출
  - `unexpectedGateIds` 계약 밖 ID 검출
  - `evaluatedSetMatchesExpected` 여부
  - `coverageComplete = evaluatedSetMatchesExpected and excludedIdsValid and not excluded`
- `evaluate(root, ignore_gates, mode)`:
  - `mode="FULL"`: 제외가 하나라도 있으면 `excludedGateIds`에 기록하고 `coverageComplete=false`, `evaluationComplete=false`, `evaluationSucceeded=false`, `missingGateIds`에 누락 게이트 명시. (정적 반례: 39개 필수 중 G38 제외 → `missingGateIds=["G38"]`, 성공 반환 불가)
  - `mode="SELF_TEST"`: 제외를 허용하되 정식 전체 성공과 분리하여
    `evaluationMode=SELF_TEST`, `requiredGateCount=39`, `evaluatedGateCount=38`,
    `excludedGateIds=["G38"]`, `subsetChecksPassed=true`, `fullEvaluationComplete=false`,
    `evaluationComplete=false`, `evaluationSucceeded=false`로 표현한다.
- `CLI`: `--mode FULL|SELF_TEST`, `--ignore-gates` 지원. FULL 모드에서의 제외는 성공(exit 0) 불가.

### 2.2 `EXT-R10-04` (BLOCKER) — G28 0/0·누락 필드·타입/합 불변식 차단

`_final_sanity_check()`를 `validate_unit_suite()` / `validate_summary_suite()`로 교체·강화했다.

- `final-unit-sanity.json` 항목: 필수 정수 키 `tests, pass, fail, skipped, cancelled, exitCode` 6종의 **존재 및 `type(x) is int`**(bool 제외)를 요구.
  - `tests > 0`, `pass+fail+skipped+cancelled == tests`, fullPass는 `fail=0, pass=tests, skipped=0, cancelled=0, exitCode=0`.
  - v3 전환 4종은 `tests/pass/fail/exitCode` 계약값 일치 + `fail>0` + 합 불변식.
  - 반례 A(`{fail:0, exitCode:0}`: tests·pass 둘 다 없음) → `missing keys` FAIL.
  - 반례 B(`{tests:0, pass:0, fail:0, exitCode:0, ...}`) → `empty suite tests=0` FAIL.
- `final-sanity-summary.json` 항목: `total, pass, fail` 정수 존재, `total>0`, `pass+fail==total`, `checks/checksPass` 범위 검증.
  - fullPass는 `fail=0, pass=total`에 더해 잔여 `failedCases/failedCheckNames/failed` 목록이 비어 있어야 함.
  - 계약 기대 항목은 `failedCases`/`failedCheckNames` **목록 존재 자체를 요구**하고 기대 목록과 정렬 비교, 길이==`fail` 검증(반례 C: `route-fs.failedCases` 누락 → FAIL). 목록 미지정 전환 시에도 `fail>0`이면 실패 ID 목록 존재 요구.
  - `repo-fs` 세부 시험도 `tests/pass/fail` 정수 타입과 9/9·10/10 검증.

### 2.3 `EXT-R10-03` (MAJOR) — `hardcodedTrueGateCount=0` 의미 축소·정확화

- 자체시험·`G38`에서 명칭을 `literalPassPatternMatches`로 바꾸고, `literalPassPatternMeaning`에
  “정적 정규식 리터럴 패스 패턴 일치 수일 뿐 게이트의 증거 판정 유효성 증명이 아니다(EXT-R10-03). 유효성은 GT-01~32 행동 시험과 원본 재구성으로 뒷받침한다”를 명시했다.
- 실제 게이트 신뢰성은 ① 필수 증거 부재·원본 로그 변조·요약/원본 불일치·ID 중복 등 **GT-17~32 행동 시험**과 ② `G02/G06/G07/G11/G17/G25/G27/G29/G36`의 **원본 재구성**으로 평가한다.

### 2.4 `EXT-R10-05` (MAJOR) — 게이트별 원본 증거 대응 강화

| 게이트 | 강화 내용 |
|---|---|
| G02 | 패치 실제 파일 바이트·SHA·구조적 파일 수(`diff --git`/`---`/`+++` 짝) 검증, 입력 패치 바이트 합(`r10a 38,470 + r10b 95,835 = delta 134,305`) 검산, `logs/delta-diff.txt`·`logs/cum-diff.txt`를 정규식으로 파싱해 **적용 트리 해시 40자 == `candidateTree`** 결박(문자열 `True` 존재 검사 제거), 가드 적용 로그 `<guardSha>  scripts/rollback_guard.mjs` 구조 검증, 가드 패치 헤더의 기준/결과 SHA 결박 |
| G06 | 4개 원본 TAP 로그를 직접 파싱(`# tests/pass/fail/skipped/cancelled`, `1..N`)해 그룹 요약과 대조, 원본 로그 SHA-256 == summary `sha256`, 메타 파일 `group N: m files (of 221)` 파싱으로 파일 수 합 221 일치, 원본 합계 == 계약 |
| G07 | `golden63-r10g.json` 원본에서 63개 문서 ID·`corp_name`·해시 4,035필드(16자 hex)·필드 집합 3종을 독립 재구성, `docs/baselineDocs=63`, `changedDocs/changedFields=0`, `extra/missing=[]`, `details=[]`, `current` 경로 검증 |
| G11 | DB54 51개 파일의 **개별 원본 TAP 로그**(`results/db54-final/*.log`)를 직접 파싱해 `state.json`의 `tap`·`notOk` 이름·plan과 전건 대조(51/51), 배치 로그 3종 JSON 레코드 51개(중복 0·집합 일치)의 `rc/tap/notOk`와 state 대조, `order` 길이 검증 + 기존 서버로그 57014/deadlock 0 |
| G17 | F6 3경로 51케이스의 `caseId` 집합(`F6-01..16,F6-X`)·중복·케이스별 `checks` 전건 `pass=true`·`status==expectedStatus`·`byPath` 재집계(17/17/17, 153 checks 234/234)를 원본 `results`에서 재구성 |
| G25 | `oldConstraint`/`newConstraint` 각 10케이스의 `match == (allowed == expectedAllowed)` 재계산, `oldAllMatch=false`(불일치 정확히 1건 = `operation=NULL, restoreOf=7` 레거시 허용), `newAllMatch=true`·기대 패턴 `[T,F,T,F,F,F,F,F,T,F]`, `null7Old/New`·`restoreSelfOld/New` 요약값-원본 케이스 결박, 제약 문자열 `IS TRUE` 유무, PostgreSQL 18.7, `tablesAfterReset=45`, `leftoverScratchTables=[]` |
| G27 | 변이 ID 집합 고정(R10-A `MUT-R10A-01..13`, R10-B `R10B-MUT-01..14`, R10-C `MUT-R10C-01..17`)·중복 0 검사, 각 변이의 `testRc/runnerExit` 비영, `expectedFailing/failingTests/matchedExpected/actualFailed` 비어있지 않음, `restored/restoredIdentical/restoreBuildRc`, `appliedEdits>0` 검증 |
| G29 | `boundary-check.json`의 `inputPatches` 7키·`frozenEvidence` 12키를 **고정 목록과 집합 일치** 요구, 입력 패치 `expectedSha256==actualSha256`, 동결 증거 `rc=0/failed=0/okLines==total>0` 검증 |
| G36 | d10b_verify `post`/`fs` 각각 18케이스 ID 집합·`passedCases` 일치·전 케이스 `pass=true`·각 케이스 `checks` 전건 pass(41/41, raw 합계 41==41) 검증(기존 대표 5건만 보던 것 확대) |

### 2.5 `EXT-R10-06` (MAJOR) — 자체시험 지문 결박

- `gate_evaluator_r11.py` 내 **독립 표적 계약** `GT_EXPECTED_TARGETS`(GT-01~32 각각의 기대 게이트)를 고정하고, G38이 자체시험 결과의 `targetGates`를 이 계약과 대조한다.
- G38 재검증 항목:
  - 실행 중 판정기 파일 `__file__`의 실제 SHA-256 재계산 == 자체시험 결과 `evaluator.sha256` (전체 32케이스)
  - 자체시험 러너 `scripts/gt_self_test_r11.py` SHA-256 == 결과 `selftestRunner.sha256`
  - `results/gate-contract.json` SHA-256 == 결과 `contract.sha256`
  - 각 `GT-01~32` ID 정확히 존재, 각 케이스 `targetGates == 독립 계약`, 각 subcase `detected=true` **및 표적 게이트 전부가 `observedFailedGates`에 포함**
  - 각 subcase의 `tamperedCopyDigest`·`postEvaluationCopyDigest`(64자 hex) 존재, `copyUnchangedByEvaluate=true`(평가가 사본을 변조하지 않음)
  - 각 케이스의 `realEvidenceDigestAfter`가 **실제 동결 루트의 현재 tree digest와 일치**하고 파일 수(1,676) 일치
  - 전역 전후 지문·`realEvidenceUnchanged`, SELF_TEST cleanControl 분리 상태, behaviorAssurance 11항목 + `literalPassPatternMatches=0`
- 자체시험 러너는 각 케이스 종료 직후 동결 원본 루트의 tree digest를 **실제 재계산**해 기록한다(기존처럼 `before_digest`를 사후값으로 복사하지 않음). 사본별 변조 직후·평가 직후 지문도 각각 기록한다.
- `GT-22`(3 subcase: evaluator SHA·runner SHA·contract SHA 변조)와 `GT-23`(5 subcase: `tamperedDetected` 거짓, 독립 표적 불일치, subcase 지문 누락, behaviorAssurance 거짓, 케이스 사후 지문 불일치)는 임시 패키지 사본에서 G38이 실제로 FAIL함을 입증했다.

### 2.6 `EXT-R10-07` (MAJOR) — 외부 절대경로 의존 제거

- 상수 `SCREENSHOT = "/workspace/downloads/d03-r10g-admin-final.png"` 삭제.
- G26 필수 증거는 패키지 내 커밋 PNG `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` 한 곳으로 고정(계약 SHA 일치). 외부 전달용 대표 PNG는 선택 옵션 `--delivery-screenshot`으로 지정할 때만 검증하며 미지정 시 `delivery optional NOT_CHECKED`로 기록하고 실패 조건으로 삼지 않는다.
- `DEFAULT_ROOT`는 `__file__` 기준 상대 경로/환경변수 `D03_EVIDENCE_ROOT`로 계산하며 소스에 `/workspace/...` 절대경로 리터럴이 없다.
- 자체시험 임시 루트는 `--tmp-root` 인자로 지정(미지정 시 시스템 temp). `/workspace/.tmp` 하드코딩 제거.
- 동결 루트와 패키지를 `/workspace/tmp_r11c/relocated/`로 복사해 무수정 재실행 → 39개 게이트 상태·판정 전부 동일.

### 2.7 `EXT-R10-21` (MAJOR) — 증거 평가 성공과 업무 안전성/공개의 상위 상태 분리

최상위 결과에서 단일 `allPass`를 제거하고 다음 축을 분리했다(`schema: d03-r11c-gate-evaluation-v1`).

| 필드 | FULL 결과값 |
|---|---|
| `evaluationComplete` | `true` |
| `coverageComplete` | `true` |
| `evidenceConsistent` | `true` |
| `evaluationSucceeded` | `true` (전체 필수 게이트 실행 + 제외 0 + 실패 0) |
| `evaluatedGateCount` / `requiredGateCount` | 39 / 39 |
| `verifiedGateCount` / `passingGateCount` | 27 / 39 |
| `baselineExceptions` | `["G11","G12"]` |
| `contractTransitions` | `["G13","G15","G16","G20","G22","G24","G39"]` |
| `knownLimitations` | `["G21"]` |
| `disclosures` | `["G32","G33"]` |
| `disclosedLimitations` | `["G21","G32","G33"]` |
| `unresolvedRisks` | `{failedOrIncomplete: [], knownLimitations: [G21], disclosedNotExecuted: [G32,G33], baselineUnchanged: [G11,G12]}` |
| `technicalReadiness` | `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` |
| `businessSafetyStatus` | `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` |
| `approvalIssued` | `false` |
| `overallState` | `EVIDENCE_CONDITIONS_MET` |

## 3. 자체시험 GT-17~32 상세 (신규 16/16 DETECTED)

모든 변조는 동결 원본의 **사본**에만 적용했고, `GT-24~32`는 대상 게이트 외 `G29` 체크섬이 가리지 않도록 변조 파일의 `SHA256SUMS.txt` 항목을 사본에서 재서명해 표적 게이트 단독 실패를 확인했다. `전체 16케이스 28 subcase`, 각 subcase `copyUnchangedByEvaluate=true`, 표적 게이트가 `observedFailedGates`에 포함됨.

| GT | 지적 | 표적 | subcase | 변조 실측 | 관측 실패 게이트 |
|---|---|---|---|---:|---|---|
| GT-17 | EXT-R10-04 | G28 | 1 | final-unit에서 `tests`·`pass` 동시 누락 (반례 A) | G28 |
| GT-18 | EXT-R10-04 | G28 | 1 | final-unit `tests=0,pass=0,fail=0` 빈 시험군 (반례 B) | G28 |
| GT-19 | EXT-R10-04 | G28 | 1 | final-sanity-summary `route-fs.failedCases` 누락 (반례 C) | G28 |
| GT-20 | EXT-R10-04 | G28 | 3 | `pass` 문자열 타입 / `skipped=1` 합 불변식 위반 / fullPass에 잔여 `failedCases=["ghost"]` | G28 |
| GT-21 | EXT-R10-07 | G26 | 1 | 패키지 내 대표 PNG 마지막 바이트 변조 | G26 |
| GT-22 | EXT-R10-06 | G38 | 3 | selftest `evaluator.sha256` / `selftestRunner.sha256` / `contract.sha256` 변조 | G38 |
| GT-23 | EXT-R10-06 | G38 | 5 | `tamperedDetected=false` / 독립 표적 변경 / subcase 지문 삭제 / behaviorAssurance 거짓 / 케이스 사후 지문 불일치 | G38 |
| GT-24 | EXT-R10-05 | G29 | 2 | `frozenEvidence` 1키 삭제 / `inputPatches` 1키 삭제 | G29 |
| GT-25 | EXT-R10-05 | G06 | 2 | group_01 TAP `# pass 526→525` / group_02 meta `55→54 files` | G06 |
| GT-26 | EXT-R10-05 | G11 | 1 | `dart-template` 원본 TAP 로그 `72→71 pass, 0→1 fail` (state 유지) | G11 |
| GT-27 | EXT-R10-05 | G07 | 1 | `golden63-r10g.json` 원본 문서 1건 삭제 (비교 요약 유지) | G07 |
| GT-28 | EXT-R10-05 | G17 | 1 | F6 세부 check 1건 `false` (요약 유지) | G17 |
| GT-29 | EXT-R10-05 | G25 | 1 | `newConstraint[1].allowed=true` (newAllMatch 요약 유지) | G25 |
| GT-30 | EXT-R10-05 | G27 | 1 | R10-A 변이 ID 중복 `MUT-R10A-01` (건수·상태 유지) | G27 |
| GT-31 | EXT-R10-05 | G36 | 2 | 기존 미검사 R10B-05 `pass=false` / R10B-06 내부 check `false` (요약 유지) | G36 |
| GT-32 | EXT-R10-05 | G02 | 2 | `delta-diff.txt` / `cum-diff.txt` 적용 트리 해시 40자 변경, 줄 끝 `True` 유지 | G02 |

### GT-01~16 보존 확인

기존 16개 변조 시나리오를 `gate_evaluator_r11`에 그대로 재실행해 16/16 DETECTED를 유지했다(`results/gt-01-16-selftest.json`, subcase 18개). 기존 GT는 사본 매니페스트를 재서명하지 않으므로 대부분 `G29`도 함께 실패하지만 표적 게이트 검출은 모두 유지된다.

## 4. 자체시험 동작 보증 (`behaviorAssurance`)

| 항목 | 값 |
|---|---|
| registryComplete / registryUnique | true / true |
| coverageGuardMissingGate / coverageGuardDuplicateGate | true / true |
| fullModeExclusionRejected | true (FULL에서 G38 제외 → `evaluationSucceeded=false`, `evaluationComplete=false`, `coverageComplete=false`, `excludedGateIds=["G38"]`, `missingGateIds=["G38"]`) |
| selfTestModeSeparated | true (SELF_TEST 깨끗한 사본: `subsetChecksPassed=true`, `fullEvaluationComplete=false`, `evaluationComplete=false`, `evaluationSucceeded=false`, `evaluatedGateCount=38/39`, `excludedGateIds=["G38"]`, failed 0) |
| axesSeparated / noSingleAllPass | true / true (`allPass` 키 부재) |
| approvalNotIssued | true (`approvalIssued=false`) |
| technicalReadinessSeparated | true (`technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`) |
| literalPassPatternMatches | 0 (정적 패턴 한정 의미 명시) |
| externalPathIndependence | true (판정기 소스에 `/workspace/.tmp`, `d03-r10g-admin-final.png`, `/workspace/downloads` 리터럴 없음; 외부 PNG 미사용 깨끗한 사본 통과) |

## 5. 산출물 및 SHA-256

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r11.py` | 114,382 | `1d6fec5bc6e42a277027546e9316ee35c68926a0b6c292128d7e7f847f29aff1` |
| `scripts/gt_self_test_r11.py` | 33,559 | `6dc8caba93248b8c04c26e1830c5dd017c2a8b9729d4924ea0b44d6b2c1c98b6` |
| `results/gt-01-16-selftest.json` | 17,351 | `d97bbf22181cee7aa8c66a76c9d31d79cc19e6965b80c2285aa7c2709f4f7f6c` |
| `results/gt-17-32-selftest.json` | 21,732 | `2d3f9cc7d5a325b2fccdeb622c9db952c2309cd720abaac6d64a4e72d2cd5cb7` |
| `results/r11-full-evaluation.json` | 23,855 | `1cce77479f5b64d13661ca7464f5796cc93f23cca32bf4bb597c991f0f4ae6eb` |
| `results/r11-relocated-evaluation.json` | 23,855 | `f9d43e759f08da2d2526ffcd78dda1205e02285f14e0b3c2e6b309d4471053df` |

- 동결 입력 `results/gate-contract.json` SHA-256: `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`
- 동결 입력 `SHA256SUMS.txt` SHA-256: `8f73ff1f2c179efe3291a89ce259fc983ad5bd355a6dbb4b1195f453dfb68673`
- 동결 루트 tree digest(자체시험 전/후 동일): `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일)
- 전체 파일 무결성은 패키지 루트 `SHA256SUMS.txt`로 검증한다(자기 자신 미등재, BOM/CR 없음, 최종 LF).

## 6. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r11-c-gate-assurance-20261230

# 1) 자체시험 (GT-01~32, 원본 무수정·사본 변조)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r11.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r11c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r11.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --out ./results/r11-full-evaluation.json

# 3) 패키지 체크섬
sha256sum -c SHA256SUMS.txt

# 4) 동결 입력 무수정 확인
cd /workspace/downloads/d03-p2r10-g-final-integrated-20261230 && sha256sum -c SHA256SUMS.txt --quiet && echo OK
```

## 7. 잔여 한계·주의

- 이 판정기는 **증거 평가 조건 충족**만 계산한다. 업무 안전성·기술 준비도·승인 여부는 `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` / `approvalIssued=false`로 분리해 주장하지 않는다.
- `G38`은 `__file__` 기준 상대 위치(`<패키지>/results/gt-01-16-selftest.json`, `gt-17-32-selftest.json`)에서 자체시험 산출물을 읽는다. 따라서 R11 패키지와 `gt_self_test_r11.py` 산출물이 함께 있어야 하며, 동결 R10-G 루트 단독 실행에서는 G38이 EVIDENCE_INCOMPLETE가 된다(설계상 의도: 자체시험 산출물은 R11 패키지 소속).
- `G29`의 고정 목록(`PINNED_INPUT_PATCHES` 7키, `PINNED_FROZEN_EVIDENCE` 12키)은 R10-G 동결 시점 기준이다. 이후 새 증거 패키지에 적용하려면 고정 목록을 새 계약에 맞춰 갱신해야 한다.
- 외부 전달용 대표 PNG는 `--delivery-screenshot` 인자를 준 경우에만 SHA를 검증한다(선택 항목, G26 필수 조건 아님).
- `GT-22`/`GT-23`은 임시 패키지 사본의 자체시험 번들에서 1개 필드를 변조해 FULL 서브프로세스의 G38 FAIL을 실측한 것이다. 시드용 자체시험 번들은 같은 실행에서 이미 검출된 나머지 케이스와 GT-22/23 자리표시자를 사용해 만들었고, 최종 산출물에는 실제 GT-22/23 실행 결과가 기록되어 G38이 재검증했다.
- 초기 탐색 과정에서 동결 원본 `scripts/`에 파이썬 `__pycache__`가 잠깐 생성되었으나 즉시 삭제하고 `sha256sum -c SHA256SUMS.txt` 전수 rc=0 및 tree digest 일치로 원본 무수정을 재확인했다. 이후 자체시험은 `sys.dont_write_bytecode=True`·`-B`로 원본을 쓰지 않는다.
