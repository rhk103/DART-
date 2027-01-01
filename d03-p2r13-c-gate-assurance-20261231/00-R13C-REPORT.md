# D-03 P2-R13-C — 게이트 자기시험 형식검사·기준선 경로 바인딩 교정 보고서

- 작성일: 2026-12-31 (KST)
- 대상 감사 의견: `d03-v843-audit-reply-20261231.txt` (3,258줄, sha256 `d418ab1f…`) — `R13-C` 게이트 평가기·자체시험 보증 담당 지적
  (`EXT-R12-08` MAJOR, `EXT-R12-M03` MINOR)
- 입력 기준선(읽기 전용 무수정): `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/` (tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` · 1,676파일)
- 기반 패키지(무수정): `/workspace/downloads/d03-p2r12-c-gate-assurance-20261231/`
- 산출물: `/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/`
- 제품 코드·`rollback_guard.mjs`·`/workspace/dart`·동결 `R10-G`/`R12-C` 폴더·GitHub·IAAS 무접촉

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (동결 R10-G 증거 판정, 39게이트) | **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `overallState=EVIDENCE_CONDITIONS_MET` |
| 상태 분포 | `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) |
| `allPass` 키 | **부재** — 최상위 및 FULL·이동경로 결과 JSON 전체 재귀 순회에서 키 `allPass` 0건 |
| `failedGates` | `[]` · `failedGatesContract.valid=true` · `errors=[]` · `count=0` (평가기 자체 출력 형식 자체검증 통과) |
| 자체시험 전체 | **53/53 GT · 69 subcase 전부 표적 게이트 검출** · `GT-01~16` 16/16(18 subcase) · `GT-17~32` 16/16(28) · `GT-33~46` 14/14(16) · `GT-47~53` 7/7(7) |
| 신규 `GT-47~53` (`EXT-R12-08`) | **7/7 DETECTED** — subcase 인덱스 `true`·`1.0`·`"1"`·비객체 항목, `observedFailedGates` 객체(dict)·중복 ID·미등록 ID(G99) 전부 G38 검출 |
| subcase 순서만 변경 (감사 `GT-N08`) | **수락(긍정 대조)** — 원본 시드 패키지의 GT-14·GT-46 subcase를 역순으로 바꿔 FULL 재실행 → rc=0 · G38 통과 · 39게이트 · `evaluationSucceeded=true` · `behaviorAssurance.subcaseOrderAgnosticAccepted=true` · `orderAgnosticControl.reorderedAccepted=true` |
| `behaviorAssurance` | 기존 21 + 신규 5 = **26개 불리언 전부 `true`** · `literalPassPatternMatches=0`(정적 패턴 한정 의미 명시) |
| 기준선/현재 후보 경로 바인딩 (`EXT-R12-M03`) | `evaluatedBaseline.evidenceRootId=R10-G-FROZEN-EVIDENCE-20261230` · `baselineEvidencePath=evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/results/gate-contract.json` · `evidenceCommit=6214bcf597281a0507a32bf42e4d4254538d18f3` · `currentCandidateEvaluation.evidenceRootId=R13-CURRENT-CANDIDATE` · `currentCandidateEvidencePath=evidence-roots/R13-CURRENT-CANDIDATE/NOT_ASSESSED_BY_BASELINE_EVALUATOR` · `currentR13CandidateVerification` 동일 네임스페이스 · 게이트 39건마다 `evidenceRootId`·`qualifiedEvidence` 부착 · 최상위 `evidencePathContract` |
| 동결 원본 무수정 | `sha256sum -c SHA256SUMS.txt --quiet` rc=0 · 루트 tree digest `bd5f115a…`(1,676파일) 자체시험·평가 전후 및 현재 동일 · `R12-C` 패키지 체크섬도 전수 OK |
| 다른 경로 독립 재현 | 패키지·증거 루트를 `/workspace/tmp_r13c/relocated/`로 복사해 무수정 실행 → 요약 필드 diff 0 · 39게이트 레코드 diff 0(절대경로 `evaluatedRoot`만 상이) · 루트 digest 동일 (`results/r13-relocated-evaluation.json`, `results/r13-reproduction-compare.json`) |
| 패키지 체크섬 | `SHA256SUMS.txt` 전수 OK (자기 자신 미등재, BOM/CR 없음, 최종 LF, 2-space 구분) |

## 2. 지적별 교정 대응

### 2.1 `EXT-R12-08` (MAJOR) — 자기시험 하위번호·실패 게이트 목록의 정확한 형식 검사

감사 지적 위치(`gate_evaluator_r12.py:1362-1386,1443-1459`)의 `G38` 판정부를 `gate_evaluator_r13.py`에서 형식 계약으로 분리·강화했다.

**신규 형식 검사 함수**

- `validate_failed_gates_list(value, label, allowed_ids=G01..G39, require_nonempty)` (`gate_evaluator_r13.py:1476`)
  - **허용**: `type(value) is list` 인 JSON 배열, 각 원소가 정확한 `str`, `^G\d{2}$` 일치(앞뒤 공백 없음), 등록 게이트 ID(`REQUIRED_GATE_IDS` = `G01..G39`) 소속, 중복 없음. 빈 목록은 `require_nonempty=False`일 때만 허용.
  - **거부**: dict/object(`{"G38": true}`), 문자열 스칼라, 정수·불리언·`None` 등 비문자열 원소, 빈 문자열/공백 문자열(`""`), 형식 오류(`"G1"`, `"G099"`, `"g38"`), 미등록 ID(`"G00"`, `"G99"`), 중복 ID(`"G38"`×2).
- `validate_subcase_contract(subcases, expected_count)` (`gate_evaluator_r13.py:1506`)
  - `type(subcases) is list`, 각 원소 `type(item) is dict`, `"subcase"` 키 존재, **`type(index) is int` 정확 정수만 허용**(`bool`의 `True`/`False`, `float 1.0`, `str "1"` 거부), `len == expected_count`, 정렬한 인덱스 집합 == `1..expected_count`(누락·중복·범위 밖·추가 전부 거부). **목록 순서 자체는 자유**(정렬 비교 — 순서만 바꾼 정상 하위시험은 수락).
- `selftest_subcase_errors(gid, sc, exp_targets)` (`gate_evaluator_r13.py:1549`) — 기존 전후 지문 직접 동일성·flag 모순·검출 검사에 더해, subcase 인덱스 정확 정수 타입, `observedFailedGates` 형식 검사(비어 있지 않은 배열), `targetGates` 형식·계약 일치를 검사한다.

**G38 적용 범위 (`gate_evaluator_r13.py:1590`)**

- suite 4종: `gt-01-16-selftest.json` · `gt-17-32-selftest.json` · `gt-33-46-selftest.json` · **`gt-47-53-selftest.json`**.
- 케이스별: `subcases` 리스트 타입, `validate_subcase_contract(sub, exp_n)` 정확 인덱스, subcase별 `selftest_subcase_errors`, **케이스 수준 `observedFailedGates`** 형식 검사 + **subcase 관측 실패 목록 합집합과 정확 일치** 확인, `targetGates` 형식·계약 일치.
- 케이스 수준 `observedFailedGates`는 기존에는 검증되지 않았으나 같은 형식 계약을 적용했고, `targetGates`도 같은 리스트 타입 불변식을 적용했다(감사 권고 "검사기 전반에서 동일한 타입 불변식").
- `cleanControl.failedGatesFormatValid=true`, `cleanControl.failedGates=[]` 확인.

**평가기 자체 출력 `failedGates` 형식 검증**

- `evaluate()`는 산출 직전 `failedGates`를 같은 `validate_failed_gates_list`로 검사해 `failedGatesContract`(`schema=d03-r13c-failed-gates-contract-v1`, `valid`, `errors`, `count`)를 기록하고, 오류가 있으면 `evidenceConsistent=false`로 닫힌다(fail-closed).
- 게이트 평가 전 오류 분기(레지스트리 불완전·계약 로드 실패)의 `failedGates` 자리표시자를 미등록 `["G00"]`에서 `[]`로 바꿔 산출 형식 계약을 위반하지 않게 했다.

**감사 논리 반례에 대한 구 `r12` 대비 차이**

| 반례 | `r12` 동작 | `r13` 동작 |
|---|---|---|
| subcase `[True, 2]` | `sorted([True,2]) == [1,2]` → **수락** | `subcase entry 0 index not exact int (type=bool)` → 거부 |
| subcase `[1.0, 2]` | `sorted([1.0,2]) == [1,2]` → **수락** | `index not exact int (type=float)` → 거부 |
| subcase `["1", 2]` | `sorted` 비교 TypeError로 G38 예외 실패(비명시) | `index not exact int (type=str)` 명시 거부 |
| subcase 항목 `["not-an-object"]` | `.get` AttributeError로 G38 예외 실패(비명시) | `subcase entry 0 not object (type=list)` 명시 거부 |
| `observedFailedGates={"G38": true}` | `set(["G38"]) <= set(dict)` → **수락** | `not list (type=dict)` → 거부 |
| `observedFailedGates=["G38","G38"]` | `set` 중복 소거 → **수락** | `duplicate gate id 'G38'` → 거부 |
| `observedFailedGates=["G38","G99"]` | 부분집합만 확인 → **수락** | `unregistered gate id 'G99'` → 거부 |

### 2.2 신규 자체시험 `GT-47~53` (7/7 DETECTED)

모든 변조는 시드 패키지 사본(`pkg-GT-xx-0`)의 자체시험 번들에만 적용했고, FULL 하위 프로세스로 G38 검출을 확인했다.

| GT | 감사 매핑 | 표적 | subcase | 변조 실측 | 관측 실패 게이트 |
|---|---|---|---|---|---:|---|
| GT-47 | GT-N01 | G38 | 1 | GT-46 `subcases[0].subcase = true` (bool) | G38 |
| GT-48 | GT-N02 | G38 | 1 | GT-46 `subcases[0].subcase = 1.0` (float) | G38 |
| GT-49 | GT-N03 | G38 | 1 | GT-46 `subcases[0].subcase = "1"` (str) | G38 |
| GT-50 | GT-N04 | G38 | 1 | GT-46 `subcases[0] = ["not-an-object"]` (객체 대신 다른 타입) | G38 |
| GT-51 | GT-N05 | G38 | 1 | GT-46 `subcases[0].observedFailedGates = {"G38": true}` (배열 대신 객체) | G38 |
| GT-52 | GT-N06 | G38 | 1 | GT-46 subcase·case 수준 `observedFailedGates = ["G38","G38"]` (중복 ID) | G38 |
| GT-53 | GT-N07 | G38 | 1 | GT-46 subcase·case 수준 `observedFailedGates = ["G38","G99"]` (형식 유효·미등록 ID) | G38 |

- 감사 `GT-N08`(정상 하위시험 순서만 변경 → 기존 계약에 따라 수락)은 "검출" 케이스가 아니므로 `casesTotal`에 넣지 않고 **긍정 대조군**으로 실행했다: 원본 시드 패키지 사본에서 GT-14·GT-46의 `subcases` 배열만 역순으로 바꿔 FULL 하위 프로세스 실행 → `rc=0`, `failedGates=[]`, `evaluationSucceeded=true`, 39게이트 통과. 결과는 각 번들 `orderAgnosticControl`과 `behaviorAssurance.subcaseOrderAgnosticAccepted`에 기록. 함수 수준 대조(`validate_subcase_contract([{subcase:2},{subcase:1}], 2) == []`)도 `subcaseIndexTypeStrict`/`subcaseOrderAgnosticAccepted` 프로브에 포함.
- 기존 `GT-01~46`은 `gate_evaluator_r13.py`에 그대로 재실행해 46/46 DETECTED 유지(62 subcase → 신규 7 합계 69 subcase). `GT-14`(중복 인덱스), `GT-23`(누락 subcase), `GT-40`, `GT-41`, `GT-46`(기준선/후보 혼합) 모두 유지 확인.

### 2.3 `EXT-R12-M03` (MINOR) — 기준선과 현재 후보 상대경로의 기계판독 구분

동일한 상대경로(`results/gate-contract.json`, `results/final-unit-sanity.json` 등)가 R10-G 기준선과 현재(13차) 후보 증거 루트에 동시에 존재하므로, 상대경로를 근거 루트 ID 없이 소비하지 못하도록 결과 구조를 다음과 같이 바꿨다.

- **`evaluatedBaseline`** (기준선 전용, `gate_evaluator_r13.py:1807`):
  - `evidenceRootId="R10-G-FROZEN-EVIDENCE-20261230"`, `evidenceRootKind="HISTORICAL_FROZEN_EVIDENCE_REGRESSION"`
  - `relativePathNamespace="evidence-roots/R10-G-FROZEN-EVIDENCE-20261230"`
  - `baselineEvidencePath="evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/results/gate-contract.json"`
  - `gateContractRootQualifiedPath` (위와 동일 값, 기존 `gateContractPath="results/gate-contract.json"`도 유지)
  - `evidenceCommit="6214bcf597281a0507a32bf42e4d4254538d18f3"` — 동결 게이트 계약 `patch.candidateCommit`(동결 기준선이 증명하는 커밋). `evidenceCommitMeaning`에 "현재 R13 후보 커밋이 아님"을 명시.
- **`currentCandidateEvaluation`** (현재 후보 전용, `evaluated:false` 유지):
  - `evidenceRootId="R13-CURRENT-CANDIDATE"`, `evidenceRootKind="CURRENT_PRODUCT_CANDIDATE"`
  - `relativePathNamespace="evidence-roots/R13-CURRENT-CANDIDATE"`
  - `currentCandidateEvidencePath="evidence-roots/R13-CURRENT-CANDIDATE/NOT_ASSESSED_BY_BASELINE_EVALUATOR"`
  - `evidenceCommit=null`(평가 안 됨 — 기준선 커밋을 복사하지 않음), `status="NOT_ASSESSED_BY_BASELINE_EVALUATOR"` 유지.
- **`currentR13CandidateVerification`** — R13-G 통합자가 별도 후보 검증으로 채울 자리표시 블록. 같은 `R13-CURRENT-CANDIDATE` 네임스페이스·`currentCandidateEvidencePath`를 갖고, `evaluated:false`. 기준선 경로와 절대 합치지 않는다고 scopeNote에 명시.
- **`evidencePathContract`** 최상위 블록(`schema="d03-r13c-evidence-path-binding-v1"`): `baselineEvidencePath`, `currentCandidateEvidencePath`, `evidenceCommit`, `evidenceRootId`, `currentCandidateEvidenceRootId`, `relativePathRule`, `namespacesDistinct=true`.
- **게이트 레코드 39건**: `evidenceRootId="R10-G-FROZEN-EVIDENCE-20261230"` + `qualifiedEvidence` (기준선 증거는 `evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/...`, 패키지 내 자체시험 산출물은 `gate-package/R13-C-GATE-ASSURANCE-PACKAGE/...`). 기존 `evidence` 상대경로는 호환을 위해 유지하되 `evidenceRootId`와 짝으로만 읽도록 rule에 명시.
- **G38 검증**: `cleanControl`에 `evidenceRootId`, `baselineEvidencePath`, `evidenceCommit`, `currentCandidateEvidenceRootId`, `currentCandidateEvidencePath`, `currentR13CandidateVerificationPath`, `evidenceRootIdsDistinct`를 기록하고 G38이 (a) 기준선 root ID == `R10-G-FROZEN-EVIDENCE-20261230`, (b) `evidenceCommit` == 계약 `patch.candidateCommit`, (c) `baselineEvidencePath` == 상수, (d) 후보 root ID == `R13-CURRENT-CANDIDATE`, (e) 후보 경로 == `currentR13CandidateVerificationPath` == 상수, (f) 두 root ID 상이, (g) 각 경로가 자기 네임스페이스 접두사로 시작하고 상대 네임스페이스로 시작하지 않음을 확인한다. `behaviorAssurance.evidencePathNamespaceSeparated=true`.

## 3. `behaviorAssurance` 26개 (전부 `true`)

기존 21개(`registryComplete`, `registryUnique`, `coverageGuardMissingGate`, `coverageGuardDuplicateGate`, `fullModeExclusionRejected`, `selfTestModeSeparated`, `axesSeparated`, `noSingleAllPass`, `approvalNotIssued`, `technicalReadinessSeparated`, `externalPathIndependence`, `baselineSeparationFieldsPresent`, `negativeCountersRejected`, `partialAssertionCountsRejected`, `fullPassAssertionMismatchRejected`, `transitionNonZeroExitEnforced`, `normalFullPassAccepted`, `normalTransitionAccepted`, `digestIdentityEnforced`, `mutationFailureCorrespondenceEnforced`, `subcaseCompletenessEnforced`) + 신규 5개:

| 신규 플래그 | 검증 내용 |
|---|---|
| `subcaseIndexTypeStrict` | `validate_subcase_contract` 진리표: 정상/역순 수락, `true`·`1.0`·`"1"`·비객체 항목·중복·누락·초과·범위밖·키 누락·비배열 전부 거부 |
| `failedGateListStrict` | `validate_failed_gates_list` 진리표: 정상/빈 목록(비요구 시) 수락, 빈 목록(요구 시)·dict·스칼라·비문자열·`None`·중복·빈 문자열·형식 오류 3종·미등록 2종 거부 |
| `subcaseOrderAgnosticAccepted` | 원본 시드 패키지 FULL 통과 + subcase 역순 패키지 FULL 통과(rc=0, G38 통과, 39게이트) |
| `evidencePathNamespaceSeparated` | 기준선/후보 root ID·경로·커밋·플레이스홀더 및 게이트별 `qualifiedEvidence` 접두사 분리 확인 |
| `failedGatesFormatEnforced` | clean control·FULL(제외) 결과의 `failedGatesContract.valid=true`, `failedGates=[]` 확인 |

## 4. 산출물 및 SHA-256

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r13.py` | 143,739 | `6db27f5765802c7adac551f73733e42ee3df274d87181ef335d587276884bd73` |
| `scripts/gt_self_test_r13.py` | 57,810 | `6a72bb2b0a5a0c8dd2e3e9820fd6f2f246b0a699a612f9ada61352c3c6a8e958` |
| `results/gt-01-16-selftest.json` | 19,079 | `6852b2d566f3636fb64dda3fc9d202102f1e968a19a40cb5436800a9ffe2888c` |
| `results/gt-17-32-selftest.json` | 23,460 | `160e79b0b928c039bc1e4b307f3cbccb1410b1a524c1e7a646effec968e6befc` |
| `results/gt-33-46-selftest.json` | 17,271 | `f9b2293a3222dfd6e8b185947d9ae52d7d5b44a8d0f18276003c39149d7d84a5` |
| `results/gt-47-53-selftest.json` | 10,283 | `ad57f3435be1f49e970548e76cb245e96de1b44aa2285ee5f7adfb62be7973a1` |
| `results/r13-full-evaluation.json` | 51,308 | `aab03b8409172e49d7c4b1c8cd4fc83f408e457708f78e4df862ddb5443eb548` |
| `results/r13-relocated-evaluation.json` | 51,317 | `20bd5457f96c9a3add8f16a4794d2eb032ced52888a04e3247e68d36196b0112` |
| `results/r13-reproduction-compare.json` | 978 | `28654f45a27aeed5847fa5477534d82b4c0f339f8604af4c82727600318dffde` |
| `logs/gt-selftest-r13.log` | 3,926 | `9c2712fbac0b68ac3d2ebc0baa8d9922747f767e3d4c2a197224bc6bb1f86e6d` |
| `logs/r13-full-evaluation.log` | 1,176 | `d8a40d6338c8c6089b1f57fd8927d201adfdbf720fa18dcc7a67c39d46e36b28` |
| `logs/r13-relocated-evaluation.log` | 1,185 | `43630a4a1269aea4faed86d167fabc1e1e4d37e3864065be14bc4f915baf9ceb` |
| `logs/integrity-and-boundary-check.log` | 299 | `bcd0d91dbb6e22e06dda574650f17f09ac62594cf94481b938495107da9cb165` |

- 동결 입력 `results/gate-contract.json` SHA-256: `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`
- 동결 루트 tree digest(자체시험 전/후 및 현재 동일): `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일)
- FULL 평가 `evaluatedBaseline.evaluatedRootTreeDigest = bd5f115a…` / `evaluatedRootFiles = 1676`
- 자체시험 번들 4종 `evaluator.sha256 = 6db27f576580…`(현재 평가기와 일치) · `selftestRunner.sha256 = 6a72bb2b0a5a…` · `contract.sha256 = 114f9b64…`
- 전체 파일 무결성은 패키지 루트 `SHA256SUMS.txt`로 검증한다(자기 자신 미등재, BOM/CR 없음, 최종 LF). 본 보고서의 해시는 `SHA256SUMS.txt`에 등재돼 있다.

## 5. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r13-c-gate-assurance-20261231

# 1) 자체시험 (GT-01~53, 원본 무수정·사본 변조, ~35초)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r13.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r13c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r13.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --out ./results/r13-full-evaluation.json

# 3) 패키지 체크섬
sha256sum -c SHA256SUMS.txt

# 4) 동결 입력 무수정 확인
cd /workspace/downloads/d03-p2r10-g-final-integrated-20261230 && \
  sha256sum -c SHA256SUMS.txt --quiet && echo OK
```

## 6. 잔여 한계·주의

- 이 판정기는 **동결 R10-G 증거 기준선에 대한 평가기 회귀 결과**만 계산한다. 39/39는 현재 R13 제품 후보의 안전성·승인·기술 준비도가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `currentR13CandidateVerification.evaluated=false` 자리표시, `approvalIssued=false`, `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`).
- `evidenceCommit=6214bcf…`는 동결 게이트 계약의 `patch.candidateCommit`(R10-G 기준선이 증명하는 커밋)이다. 현재 R13 후보 커밋이 아니며, 후보 블록의 `evidenceCommit`은 `null`(평가 전)이다.
- `G38`은 자체시험 산출물을 `__file__` 기준 상대 위치(`<패키지>/results/gt-01-16-selftest.json`, `gt-17-32-selftest.json`, `gt-33-46-selftest.json`, `gt-47-53-selftest.json`)에서 읽는다. 패키지와 자체시험 산출물이 함께 있어야 하며, 동결 R10-G 루트 단독 실행에서는 G38이 EVIDENCE_INCOMPLETE가 된다(설계상 의도: 자체시험 산출물은 R13-C 패키지 소속).
- 감사 `GT-N08`(subcase 순서만 변경 → 수락)은 검출 케이스가 아니라 긍정 대조군이므로 `casesTotal`(53 GT)에 넣지 않았고, `orderAgnosticControl`·`behaviorAssurance.subcaseOrderAgnosticAccepted`로 기록했다. 검출 케이스 수는 감사 권고 `GT-N01~N07`의 7건이 `GT-47~53`에 대응한다.
- `observedFailedGates`·`targetGates` 외에 다른 게이트 내부 목록(예: `failedCases`류)은 이번 감사 지적 범위 밖이며 R12-C 계약을 그대로 유지했다. `targetGates` 형식 검사는 "검사기 전반 동일 타입 불변식" 권고에 따라 추가한 것이다.
- `G29` 고정 목록(`PINNED_INPUT_PATCHES`·`PINNED_FROZEN_EVIDENCE`)과 39게이트 평가 로직은 R12-C의 동결 R10-G 기준 그대로다(감사 지적 외 변경 없음).
- 자체시험·평가는 `PYTHONDONTWRITEBYTECODE=1`·`-B`로 실행해 동결 원본·패키지에 `__pycache__`를 남기지 않았다. 임시 작업 루트 `/workspace/tmp_r13c`는 검증 후 삭제했다.
