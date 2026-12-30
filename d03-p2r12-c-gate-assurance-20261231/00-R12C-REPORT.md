# D-03 P2-R12-C — `EVIDENCE-ASSURANCE` G28/G38 불변식·기준선 분리 교정 보고서

- 작성일: 2026-12-31 (KST)
- 대상 감사 의견: `d03-v842-audit-reply-20261230.txt` — `R12-C` 게이트 평가기·자체시험 보증 담당 지적
  (`EXT-R11-04` MAJOR, `EXT-R11-05` MAJOR, `EXT-R11-06` MAJOR, `EXT-R11-M01` 참고)
- 입력 기준선(읽기 전용 무수정): `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/`
- 산출물: `/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/`
- 제품 코드·`rollback_guard.mjs`·`/workspace/dart`·동결 `R10-G`/`R11-G` 폴더·GitHub·IAAS 무접촉

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (동결 R10-G 증거 판정, 39게이트) | **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` |
| 상태 분포 | `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) |
| 기준선 분리 (`EXT-R11-06`) | `schema=d03-r12c-gate-evaluation-v2` · `evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE` · `evaluatedBaseline={baselineId:R10-G-FROZEN-EVIDENCE-20261230, tree digest bd5f115a…, 1,676파일, contract SHA, evaluator SHA}` · `currentCandidateEvaluation={status:NOT_ASSESSED_BY_BASELINE_EVALUATOR, evaluated:false}` · 게이트 39건마다 `evaluatedBaselineId`/`evaluationSubject` 부착 · **단일 `allPass` 키 부재** |
| 승인·업무 안전성 | `approvalIssued=false` · `technicalReadiness=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` |
| 기존 자체시험 `GT-01~32` 보존 | **32/32 DETECTED** (GT-01~16 16/16·18 subcase, GT-17~32 16/16·28 subcase) |
| 신규 자체시험 `GT-33~46` | **14/14 DETECTED** (16 subcase) |
| 자체시험 전체 | **46/46 GT · 62 subcase 전부 표적 게이트 검출** · 각 subcase `tamperedCopyDigest == postEvaluationCopyDigest` 직접 일치 · `copyUnchangedByEvaluate=true` |
| 자체시험 동작 보증 (`behaviorAssurance`) | 기존 11개 + 신규 10개 불리언 전부 `true` · `literalPassPatternMatches=0`(정적 패턴 한정 의미 명시) |
| 동결 원본 무수정 | `sha256sum -c SHA256SUMS.txt` rc=0 · 루트 tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393`(1,676파일) 자체시험 전후 및 현재 동일 |
| 다른 경로 독립 재현 | 패키지·증거 루트를 `/workspace/tmp_r12c/relocated/`로 복사해 무수정 실행 → 39게이트 상태·판정 전부 동일 (`results/r12-relocated-evaluation.json`) |
| 패키지 체크섬 | `SHA256SUMS.txt` 전수 OK (BOM/CR 없음, 최종 LF, 2-space 구분) |

## 2. 지적별 교정 대응

### 2.1 `EXT-R11-04` (MAJOR) — G28 음수 카운터·단언 수량 모순 거부

`gate_evaluator_r12.py`의 `validate_unit_suite()` / `validate_summary_suite()`를 강화했다.

- `validate_unit_suite()`:
  - 카운터 5종(`tests, pass, fail, skipped, cancelled`) **음수 금지**(`negative counter`) 추가. 감사 §17.2의 `tests=11, pass=7, fail=4, skipped=-1, cancelled=1` 합 불변식 통과 반례를 거부한다.
  - `fail > 0`이면 `exitCode > 0` 요구, `fail == 0`이면 `exitCode == 0` 요구(전환 시험의 비정상 종료코드 모순 차단).
  - 기존 `type(x) is int`(bool 제외)·`tests>0`·합 불변식·fullPass 조건·계약 기대값 일치 유지.
- `validate_summary_suite()`:
  - `pass/fail/total` 음수·불일치는 기존대로 거부.
  - **`checks`/`checksPass` 부분 존재 금지**: 둘 중 하나만 있으면 `partial assertion counts` 오류.
  - 둘 다 있으면 정수·`checks>0`·`0<=checksPass<=checks` 검사.
  - **fullPass에서 `checksPass != checks` 거부**(사례 전부 성공인데 단언 1건 실패한 모순 차단).
  - 계약 `expected`에 `checks/checksPass`가 있으면 값 대조.
- 대응 변이 자체시험 `GT-33~38` 추가 (아래 §3).

### 2.2 `EXT-R11-05` (MAJOR) — G38 자체시험 사본 전후 지문 직접 동일성 비교

- 새 헬퍼 `selftest_subcase_errors(gid, sc, exp_targets)`를 G38이 모든 subcase에 적용한다.
  - `tamperedCopyDigest`·`postEvaluationCopyDigest` 각각 64자리 16진수 형식 검사.
  - **두 지문을 직접 `before != after` 비교**하고 다르면 `evaluator changed the test copy` 실패 처리.
  - `copyUnchangedByEvaluate`가 `(before == after)`와 다르면 `flag contradicts digests` 실패 처리.
  - `detected`, 표적 게이트가 `observedFailedGates`에 포함되는지도 함께 검사.
- 감사 §18.3의 세부 시험 완전성 대응: 독립 상수 `GT_EXPECTED_SUBCASE_COUNTS`로 GT별 필수 subcase 수를 고정하고 G38이 **subcase 번호 집합이 정확히 `1..N`**인지(누락·중복·추가) 검사한다. (GT-01~32 합 46 subcase + 신규 16 = 총 62)
- G38 registry 설명 문자열의 과거 `GT-01~16` 표기(`EXT-R11-M06`)도 `GT-01~46`으로 정정했다.
- 대응 변이 자체시험 `GT-39~41` 추가.

### 2.3 `EXT-R11-06` (MAJOR) — R10 동결 증거 회귀와 R11/R12 후보 상태의 기준선 분리

- 평가 결과 최상위에 기준선/대상 축을 명시적으로 분리했다(단일 `allPass` 부재 유지).
  - `evaluationSubject = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"`
  - `evaluatedBaseline`: `baselineId="R10-G-FROZEN-EVIDENCE-20261230"`, `baselineKind="HISTORICAL_FROZEN_EVIDENCE_REGRESSION"`, `evaluatedRoot`, `evaluatedRootTreeDigest`, `evaluatedRootFiles`, `gateContractPath`, `gateContractSha256`, `contractProductHead`, `contractCandidateCommit`, `contractCandidateTree`, `evaluatorScript`, `evaluatorSha256`, `scopeNote`
  - `currentCandidateEvaluation`: `status="NOT_ASSESSED_BY_BASELINE_EVALUATOR"`, `evaluated=false`, `candidateGateResultsIncluded=false`, `separateEvaluationRequired=true`, `scopeNote`
  - 개별 게이트 39건 모두에 `evaluatedBaselineId`·`evaluationSubject` 필드를 부착해 게이트 결과가 어느 기준선의 것인지 레코드 단위로 고정했다.
  - 기존 축(`evaluationComplete/evaluationSucceeded/evidenceConsistent/verifiedGateCount/baselineExceptions/contractTransitions/knownLimitations/disclosures/unresolvedRisks/technicalReadiness/businessSafetyStatus/approvalIssued`)은 유지하되, 이 문서의 게이트 결과가 **R10-G 동결 증거 회귀**임을 명시했다.
- 자체시험 `cleanControl`에도 `evaluatedBaselineId`·`evaluationSubject`·`currentCandidateEvaluationStatus`를 기록하고 G38이 세 값의 일치를 검증한다.
- 대응 변이 자체시험 `GT-46` 추가(기준선 ID를 R11 후보로 바꾸거나 현재 후보 상태를 PASSED로 주장하는 cleanControl을 G38이 거부).

### 2.4 `EXT-R11-M01` (참고) — G27 변이별 담당 시험 실패 대응 검사 보강

`g27()`이 변이 1건마다 예상↔실제 실패 시험의 대응을 확인하도록 보강했다.

- `R10-A` (`mutation_r10a_correspondence_errors`): `expectedFailing` ID 유효성(`ZI-xx`/`ZH-xx`), `failingTests` 제목에서 실제 실패 ID 추출, **기대∩실제 교집합 필수**, `matchedExpected`가 `expectedFailing∩failingTests`와 정확히 일치하는지 검증.
- `R10-B` (`mutation_r10b_correspondence_errors`): `expectedFailed`·`actualFailed` ID 유효성(`R10B-01~15`, `HT-23~25`), **두 집합의 교집합 필수**(무관한 fixture/환경 실패로 KILLED 처리 금지).
- `R10-C` (`mutation_r10c_evidence_errors`): 변이 기록과 개별 원문 증거 `results/mut-MUT-R10C-xx/summary.json`·`r10c-rb.json`을 대조 — `exitCode != 0`, `timedOut=false`, `summary.failed`/`fail`/`pass+total` 일치, `guardSha256 == mutatedSha256`, **원문 checks의 실패 ID 집합 == failed 목록**, 유효 ID(`RB-56~73`) 검사.
- 대응 변이 자체시험 `GT-42~45` 추가.

## 3. 신규 자체시험 GT-33~46 (14/14 DETECTED)

모든 변조는 동결 원본의 사본에만 적용했고, 사본 `SHA256SUMS.txt`를 재서명해 표적 게이트 단독 검출(또는 표적 포함)을 확인했다.

| GT | 지적 | 표적 | subcase | 변조 실측 | 관측 실패 게이트 |
|---|---|---|---|---|---|
| GT-33 | EXT-R11-04 | G28 | 1 | 전환 시험 `skipped=-1, cancelled=1` (합 불변식·계약값 유지) | G28 |
| GT-34 | EXT-R11-04 | G28 | 1 | 전환 시험 `pass=8, fail=-1` 및 계약 기대값도 음수로 변조 | G28·G39 |
| GT-35 | EXT-R11-04 | G28 | 1 | fullPass `checks=41, checksPass=40` 단언 모순(pass=total 유지) | G28 |
| GT-36 | EXT-R11-04 | G28 | 1 | 요약 `checks`만 존재(`checksPass` 삭제) | G28 |
| GT-37 | EXT-R11-04 | G28 | 1 | 요약 `checksPass`만 존재(`checks` 삭제) | G28 |
| GT-38 | EXT-R11-04 | G28 | 1 | 전환 시험 `fail=3, exitCode=0`(계약 기대값도 0) | G28 |
| GT-39 | EXT-R11-05 | G38 | 1 | subcase `postEvaluationCopyDigest ≠ tamperedCopyDigest`인데 `copyUnchangedByEvaluate=true` | G38 |
| GT-40 | EXT-R11-05 | G38 | 1 | GT-23 필수 subcase 1개 누락(5→4) | G38 |
| GT-41 | EXT-R11-05 | G38 | 1 | GT-14 subcase 번호 중복([1,1,3]) | G38 |
| GT-42 | EXT-R11-M01 | G27 | 1 | R10-B `expectedFailed`∩`actualFailed`=∅ (R10B-MUT-01) | G27 |
| GT-43 | EXT-R11-M01 | G27 | 1 | R10-A `matchedExpected`/실패 제목이 `expectedFailing`과 불일치(MUT-R10A-02) | G27 |
| GT-44 | EXT-R11-M01 | G27 | 2 | (1) R10-C 원문 checks RB-56 pass 뒤집음(원문 실패목록 ∅ vs summary failed) (2) R10-C summary failed를 무관한 RB-73으로 변경 | G27 |
| GT-45 | EXT-R11-M01 | G27 | 1 | R10-C 개별 실행 summary `exitCode=0`(비시험 실패) | G27 |
| GT-46 | EXT-R11-06 | G38 | 2 | (1) cleanControl `evaluatedBaselineId="R11-G-CURRENT-CANDIDATE"` (2) `currentCandidateEvaluationStatus="PASSED"` | G38 |

- GT-34는 계약 기대값까지 음수로 변조해야 기존 로직을 통과하므로, 동결 게이트 계약 `finalUnit.expectedTransition`을 복사본에서만 바꿨다. 같은 변조가 `G39`(v3 전환 계약 대조)에도 걸려 `['G28','G39']`가 관측됐고 표적 G28은 포함된다. GT-38도 같은 방식으로 계약 `exitCode`를 0으로 맞춰 기존 로직이 통과하던 반례를 재현했다.
- GT-44·GT-46은 subcase 2개(총 신규 14 GT·16 subcase).

### GT-01~32 보존 확인

기존 32개 변조 시나리오(46 subcase)를 `gate_evaluator_r12`에 그대로 재실행해 32/32 DETECTED를 유지했다(`results/gt-01-16-selftest.json` 16/16·18 subcase, `results/gt-17-32-selftest.json` 16/16·28 subcase).

## 4. 자체시험 동작 보증 (`behaviorAssurance`)

| 항목 | 값 |
|---|---|
| registryComplete / registryUnique | true / true |
| coverageGuardMissingGate / coverageGuardDuplicateGate | true / true |
| fullModeExclusionRejected / selfTestModeSeparated | true / true |
| axesSeparated / noSingleAllPass | true / true (`allPass` 키 부재) |
| approvalNotIssued / technicalReadinessSeparated | true / true |
| externalPathIndependence | true (판정기 소스에 `/workspace/.tmp`, `d03-r10g-admin-final.png`, `/workspace/downloads` 리터럴 없음) |
| literalPassPatternMatches | 0 (정적 패턴 한정 의미 명시) |
| baselineSeparationFieldsPresent | true (SELF_TEST·FULL 제외 실행 모두 기준선/현재 후보 상태 필드 존재) |
| negativeCountersRejected | true (`validate_unit_suite` 음수 skipped/fail/pass 반례 함수 수준 거부) |
| partialAssertionCountsRejected | true (`checks`만 / `checksPass`만 반례 거부) |
| fullPassAssertionMismatchRejected | true (`checksPass<checks` fullPass 반례 거부) |
| transitionNonZeroExitEnforced | true (`fail>0, exitCode=0` 반례 거부) |
| normalFullPassAccepted / normalTransitionAccepted | true / true (정상 대조군 허용) |
| digestIdentityEnforced | true (`selftest_subcase_errors`가 A≠B·flag 모순 거부하고 동일·true 허용) |
| mutationFailureCorrespondenceEnforced | true (R10-A/B 기대↔실제 대응 헬퍼 양성/음성 대조) |
| subcaseCompletenessEnforced | true (`GT_EXPECTED_SUBCASE_COUNTS` 46 GT 전수·합 62 일치) |

## 5. 산출물 및 SHA-256

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r12.py` | 127,359 | `fce30c6a50c5df962da352ff04245fd9767d07cc19d8104abefea083689f843b` |
| `scripts/gt_self_test_r12.py` | 46,703 | `a9556f8137c916385b39e5f0f638945f9ed9c6550ac93f3eea108be4e78c433e` |
| `results/gt-01-16-selftest.json` | 17,960 | `aea0e9994792fce0fc5094cbde99218ebcdd23f5aea798bb7eaf6328c3385d27` |
| `results/gt-17-32-selftest.json` | 22,341 | `3dbeffcb292b5a0594438900eb7a0e5c0d8a51f86d61e3e49197fdafb90e0a43` |
| `results/gt-33-46-selftest.json` | 16,152 | `53e4e0da3e9b0898cde043a3af058862d39070c47b40c9ba5b3a6dfbdb840fbe` |
| `results/r12-full-evaluation.json` | 30,897 | `4c52dea4b1402d62651400538c43be4181d10dbc9488616f66c3b9769ce4d99c` |
| `results/r12-relocated-evaluation.json` | 30,877 | `e11b98c19aa5553b3465865527e52377d3a05b026ca3a600f449d7cfcaa16920` |

- 동결 입력 `results/gate-contract.json` SHA-256: `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`
- 동결 루트 tree digest(자체시험 전/후 및 현재 동일): `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일)
- FULL 평가 `evaluatedBaseline.evaluatedRootTreeDigest = bd5f115a…` / `evaluatedRootFiles = 1676`
- 전체 파일 무결성은 패키지 루트 `SHA256SUMS.txt`로 검증한다(자기 자신 미등재, BOM/CR 없음, 최종 LF). 본 보고서의 해시는 `SHA256SUMS.txt`에 등재돼 있다.

## 6. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r12-c-gate-assurance-20261231

# 1) 자체시험 (GT-01~46, 원본 무수정·사본 변조)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r12.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r12c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r12.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --out ./results/r12-full-evaluation.json

# 3) 패키지 체크섬
sha256sum -c SHA256SUMS.txt

# 4) 동결 입력 무수정 확인
cd /workspace/downloads/d03-p2r10-g-final-integrated-20261230 && \
  sha256sum -c SHA256SUMS.txt --quiet && echo OK
```

## 7. 잔여 한계·주의

- 이 판정기는 **동결 R10-G 증거 기준선에 대한 평가기 회귀 결과**만 계산한다. 현재 R11/R12 제품 후보 평가는 `currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`이며, 이 패키지의 39/39 결과를 현재 후보 안전성·승인으로 읽으면 안 된다(`EXT-R11-06` 대응). 현재 후보 평가는 별도 평가 계약·증거 패키지가 필요하다.
- `G38`은 `__file__` 기준 상대 위치(`<패키지>/results/gt-01-16-selftest.json`, `gt-17-32-selftest.json`, `gt-33-46-selftest.json`)에서 자체시험 산출물을 읽는다. 패키지와 자체시험 산출물이 함께 있어야 하며, 동결 R10-G 루트 단독 실행에서는 G38이 EVIDENCE_INCOMPLETE가 된다(설계상 의도: 자체시험 산출물은 R12-C 패키지 소속).
- `G27`의 신규 대응 검사는 동결 R10-G 증거에 존재하는 변이 결과·개별 `mut-*` 증거 범위에서 수행한다. R10-C는 별도 `expectedFailed` 필드가 없어 개별 원문 checks의 실패 ID 집합과 요약 실패목록의 일치로 대응을 확인했다. 향후 R12 변이에는 기대 실패 시험 ID를 명시적으로 기록하는 계약이 더 강하다.
- `G29` 고정 목록(`PINNED_INPUT_PATCHES`·`PINNED_FROZEN_EVIDENCE`)은 R10-G 동결 시점 기준 그대로다. 새 증거 패키지에 적용하려면 별도 계약 갱신이 필요하다.
- 39/39 통과는 이 평가기가 검사하는 증거 조건의 충족이며, 기술 준비도·금융 업무 안전성·사용자 승인은 `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` / `approvalIssued=false`로 분리해 주장하지 않는다.
- 자체시험·평가는 `PYTHONDONTWRITEBYTECODE=1`·`-B`로 실행해 동결 원본에 `__pycache__`를 남기지 않았다. 임시 작업 루트 `/workspace/tmp_r12c`는 검증 후 삭제했다.
