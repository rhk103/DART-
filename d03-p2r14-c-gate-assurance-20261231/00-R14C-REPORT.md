# D-03 P2-R14-C — 게이트 평가기·매트릭스 고정값 제거·메타 정합성 교정 보고서

- 작성일: 2026-12-31 (KST)
- 대상 감사 의견: `d03-v844-audit-reply-20261231.txt` (3,001줄, 124,731 B, sha256 `e9bb61902907def799a27d0aaeed7857a4438a873127a8f387d688d261e73abb`) — `R14-C` 증거 보증·메타 트랙 지적
  (`EXT-R13-01`·`EXT-R13-10`·`EXT-R13-11`·`EXT-R13-12` MAJOR, `EXT-R13-M01`~`M06` MINOR)
- 입력 기준선(읽기 전용 무수정):
  - `R10-G` 동결 증거: `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/` (tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` · 1,676파일)
  - `R13-C` 선행 패키지: `/workspace/downloads/d03-p2r13-c-gate-assurance-20261231/` (`gate_evaluator_r13.py` `6db27f57…`, `gt_self_test_r13.py` `6a72bb2b…`)
  - `R13-G` 현재 후보 통합 증거: `/workspace/downloads/d03-p2r13-g-final-integrated-20261231/` (격리 후보 커밋 `ae8cac8f78579fe957e6f7ac8a781ff16e34d138`, tree `56ebff8332fdf44d8ba112a1b6ccda9d5e851abd`)
  - `R12-G` 비교 기준선 로그: `/workspace/downloads/d03-p2r12-g-final-integrated-20261231/` (격리 후보 커밋 `bdd28a0cb202ff7fc106e762332faf7c683fc61a`, tree `caaea2b1ef4da0b17ca1b2464a812e73186bf761`)
- 산출물: `/workspace/downloads/d03-p2r14-c-gate-assurance-20261231/`
- 제품 코드·`/workspace/dart`·`rhk103/dart`·`R13-G`·`R13-C`·동결 `R10-G` 원본·GitHub·IAAS 무접촉 (원격 push 없음)

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| FULL 게이트 평가 (`gate_evaluator_r14.py`, 동결 R10-G, 39게이트) | **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `overallState=EVIDENCE_CONDITIONS_MET` · `failedGates=[]` · `failedGatesContract.valid=true` |
| 상태 분포 | `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) |
| `allPass` 키 | **0건** — 최상위·중첩 전수 재귀 순회 11개 결과 파일에서 `allPass` 키 0건 (`results/allpass-absence-check.json`) |
| 자체시험 `GT-01~53` + 신규 `GT-54~60` | **60/60 DETECTED · 76 subcase** — GT-01~16 16/16(18) · GT-17~32 16/16(28) · GT-33~46 14/14(16) · GT-47~53 7/7(7) · **GT-54~60 7/7(7)** · `realEvidenceUnchanged=true` |
| `behaviorAssurance` | 기존 26 + 신규 4 = **30개 불리언 전부 `true`** · `literalPassPatternMatches=0`(정확 int, 정적 패턴 한정 의미 명시) |
| `EXT-R13-10` 지문·카운터 원래 타입 | `valid_digest`(type is str + `^[0-9a-f]{64}$`) · `valid_counter`(type is int, ≥0) · `literal_pass_errors`(정확 int 0만) 적용. GT-54~58·60 검출, `digestOriginalTypeStrict`·`counterOriginalTypeStrict`·`literalPassPatternStrict=true` |
| `EXT-R13-M03` 접두 경로 루트 일치 | `qualify_evidence_path_errors` — 절대경로·다른 루트 접두(`evidence-roots/<other>/…`)·빈 나머지 거부. 게이트 39건 `evidencePathErrors=[]`, `cleanControl.qualifiedEvidenceContract` G38 강제, GT-59 검출, `evidencePathPrefixRootValidated=true` |
| `EXT-R13-11` DB54 동적 산출 | `db54-batch1..3.out` 파일 행 **100% 런타임 합산** — 관측 `files 51 · tests 372 · pass 319 · fail 52 · skipped 1 · dart-template 72/72 · 실패파일 11(99/47/52)` · 기대 계약과 전건 일치 · 로그 누락/손상 시 `EVIDENCE_INCOMPLETE` · 관측값 리터럴 0건 |
| `EXT-R13-12` VERIFIED 전수 강제 | 4상태(R13-A `VERIFIED` · R13-B `VERIFIED` · R13-C `EVIDENCE_CONDITIONS_MET` · `currentR13CandidateVerification.verificationState=VERIFIED`) 모두 **표시 항목 전수**를 `checksAllPass`에 포함 · **CG-01~12 12/12 DETECTED**(깨끗한 입력은 `failClosed.rejected=false`) |
| `EXT-R13-01` 기준선 메타 동적 산출 | `baselineId=R12-G`(디렉터리명 파생) · `candidateId=R13-G` · `comparisonTarget=vs-r12g` · 기준선 git `bdd28a0c…`/tree `caaea2b1…` · 후보 git `ae8cac8f…`/tree `56ebff83…` · 입력 로그 8개 SHA-256 기록·실파일 대조 · `failNameNew=0`·`failCauseNew=0` 구분 · `added=22` (`FIN 12 · PB 10`) |
| `EXT-R13-M01` 분류 수정 | 신규 단위 22 = **FIN 12 + PB 10**(관측 이름에서 동적 분류·강제), HTTP 14 = **PB 9 + FIN 5** 로 기재 정정 |
| `EXT-R13-M02` 배치 식별자 | 파일명 `db54-batch<N>.out` 기준 정규화, 배치별 `batchServerLog` 3종·`finishedAt` 3종 상이·단조 증가 확인. 원본 요약 tag 중복(`db54-batch1`×3)은 `duplicateRawTags`로 기록하고 병합 키로 미사용 |
| `EXT-R13-M05` 자원 1회 관측 | `resourceAccounting.measurementCount=SINGLE_OBSERVATION` · `scope`·`oneGiBReference`·`deltaVsOneGiB=64,239,875 B`·해석 주석 분리 |
| `EXT-R13-M06` 확정 시각 분리 | `evidenceConfirmation` — 후보 매트릭스 09:09:28 · 후보 정리 09:11:01 · 본 R14-C 매트릭스 생성 18:30 KST(정리 이후) 분리 기록 |
| 이동 경로 재현 | 패키지·R10-G 루트를 `/workspace/tmp_r14c/relocated/`로 복사해 FULL 재실행 → 요약·게이트 diff 0(`generatedAt` 제외) · 루트 digest 동일 (`results/r14-reproduction-compare.json`) |
| 동결 원본 무수정 | R10-G·R12-G·R13-C·R13-G `sha256sum -c --quiet` rc=0 · `/workspace/dart` status `?? BLOCKED.md`, `?? reports/` 전후 동일 (`logs/integrity-and-boundary-check.log`) |
| 패키지 체크섬 | `SHA256SUMS.txt` 자기 제외 전 파일 `sha256sum -c` OK |

## 2. 지적별 교정 대응

### 2.1 `EXT-R13-11` (MAJOR) — DB54 실측값 고정 숫자 삽입 제거 · 로그 100% 동적 산출

`make_final_gate_matrix_r14g.py` 는 R13-G 의 `logs/db54-batch1.out`·`db54-batch2.out`·`db54-batch3.out` 원문을 생성 시점에 읽어 파일 행마다 다음을 검증·합산한다.

- 행 검증: `file` 비어있지 않은 str, `rc` int, `tap.{tests,pass,fail,skipped}` 정확 int, `tests == pass+fail+skipped`, `notOk == fail`, `(rc == 0) == (fail == 0)`.
- 배치 검증: 요약행 정확히 1개, `ran == 파싱 파일행 수`, 배치 간 파일명 중복 0, `ran+remaining == 총 파일 수`, `batchServerLog` 3종 distinct, `finishedAt` 3종 distinct·단조 증가.
- 합산(관측): `files 51 · tests 372 · pass 319 · fail 52 · skipped 1 · dartTemplate 72/72/0 · failedFiles 11 · failedFileTests 99 · failedFilePass 47 · failedFileFail 52`.
- 기대 계약(`EXPECTED_DB54`·`EXPECTED_DB54_BATCHES`)은 **검증 규칙으로만** 별도 블록에 존재하고, 출력은 `observed`(파싱 합산) · `expectedContract` · `comparison`(키별 불리언) · `batchComparison` 으로 분리한다(감사 §12.4 권고 구조). 출력의 관측값 필드에 고정 숫자 삽입은 0건이다.
- 로그 누락·JSON 파싱 실패·행/배치 불변식 위반 시 `observedComplete=false`, `errors` 기록, R13-A·후보 상태 `EVIDENCE_INCOMPLETE`(fail-closed).
- 독립 산출 파일: `results/db54-aggregate-r14g.json` (동일 파서 결과). CG-01(파일행 1건 누락)·CG-02(총계 유지·한 파일 중복)·CG-03(dart-template 71/72)·CG-04(집계 변경·실패명 유지)에서 전부 검출됐다.

### 2.2 `EXT-R13-12` (MAJOR) — 현재 후보 `VERIFIED` 조건이 모든 표시 항목을 강제 · CG-01~12 자기시험

`make_final_gate_matrix_r14g.py` 의 `build_matrix()` 는 다음 항목을 각각 `checksAllPass`에 넣고, 하나라도 어긋나면 해당 단위/후보 상태를 `EVIDENCE_INCOMPLETE`로 낮춘다(단순 부분 검사 승격 불가).

| 영역 | 강제 항목 (R13-G 대비 보강 포함) |
|---|---|
| R13-A | 신규 22/22 · ZK 19 · ZJ 9 · OW 10 · HB 7 각 `exitCode 0/fail 0/skipped 0/cancelled 0` · HTTP `r13a 14/14(26/26)`·`r12a 17/17(37/37)`·`r11a 9/9(19/19)`·`d10b 18/18(41/41)` **post 와 fs 모두** `checksPass==checks`·`passedCases` 길이까지 · post↔fs counts 동일 · 변이 16/16 KILLED **`buildFail=0`·`anchorFail=0`·`restoredMatches`·`cleanRebuildRc=0`·ID 집합** · 전체 node 그룹 합·로그 SHA·compare totals·`failNameNew 0`·`failCauseNew 0`·`added 22`(FIN 12/PB 10) · 골든63 63/63·변경 0·extra/missing 0 · DB54 관측/비교/실패시그니처 52/52 |
| R13-B | RB 14개 결과 파일 **정확한 ID 집합**(RB-107~119 13, RB-88~106 19, RB-74~87 14, RB-01~16+09b 17, RB-17~34 18, RB-35~55 21, RB-56~73 18)과 **체크별 `pass`** · 합계 74/74·107/107·120/120(post+fs) · `guardSha256 == 실제 rollback_guard.mjs sha` · IS TRUE CHECK `newAllMatch=true/oldAllMatch=false/rows 10/tablesAfterReset 45/leftover []` · 변이 16/16 `restoredIdentical`·`originalSha==finalSha==guard sha`·ID 집합 |
| R13-C | r14 FULL 39/39·`evidenceConsistent`·`failedGatesContract` · 평가기/러너/계약 SHA 결박 · `evaluatedBaseline`(R10-G, evidenceCommit=동결 계약 candidateCommit, root digest/files 현재 루트와 일치) · 후보 블록 분리 · 게이트 `evidencePathErrors=[]` · 자체시험 5묶음 60/60·76 subcase·behavior 30 플래그 true |
| 후보(`currentR13CandidateVerification`) | `candidateCommit/Tree` 40-hex · patch-verification summary 추적 1503·변경 108·R12G 대비 3·delta 3·cumulative 108·DDL 0·overlap 0 · delta/cumulative 적용 `applyCheckRc=0`·`appliedTree == candidate tree` · guard 패치 결과 sha == 실제 가드 sha · boundaryConsistency · **Chromium 3종**(15/15·25/25·20/20, 체크 전건 pass, consoleErrors 0) · 전체 node/골든63/DB54 · 지문(pack 1,801=소스 1,503+api 194+admin 104, stamp 정규화=first raw, sourceTree diff 0) · first-frozen 무결 · manifest 4종 1,801줄·독립 재구성 일치 · timeline 선후(`first_fingerprint_captured ≤ first_dist_frozen ≤ full_node_test_start`, `final_fingerprint_captured > clean_rebuild_final_done`, cleanup timeline 일치) · boundary(제품 head/tree 불변, 입력 12 match, 동결 24 rc 0) · cleanup(임시루트 삭제·포트 해제·postmaster 없음) · DB54 서버로그 스캔(57014 0·deadlock 0·unref 70=42+28·D-045 6/6 retry 0) · 변이 32/32 |

**추가 자기시험 CG-01~12** (`--cg-selftest`, 실제 입력의 깊은 사본만 변조, 기준선 무수정) — `results/cg-selftest-r14g.json`:

| CG | 변조 | 기대 | 결과 | 첫 검출 사유 |
|---|---|---|---|---|
| CG-01 | 정상 DB 파일 1건 행 누락 | EVIDENCE_INCOMPLETE | DETECTED | `summary ran 20 != parsed file rows 19` |
| CG-02 | 51파일·총계 유지·한 파일 이름 중복 | 검출 | DETECTED | `duplicate file row test/admin-auth-api.test.mjs` |
| CG-03 | dart-template 72/72→71/72 | 검출 | DETECTED | `db54 aggregate comparison failed` |
| CG-04 | 집계 변경(통과 1건→실패)·실패명 목록 유지 | 검출 | DETECTED | `db54 failure-signature comparison mismatch` |
| CG-05 | HTTP 사례 14 유지·내부 단언 1건 누락(`checksPass 25`) | 검출 | DETECTED | `http r13a post not 14/14 checks 26/26 clean` |
| CG-06 | 변이 `buildFail=1` | 검출 | DETECTED | `R13-A mutations not 16/16 killed with buildFail=0…` |
| CG-07 | Chromium r6b 1건 실패(14/15) | 후보 상태 반영 | DETECTED | `chromium r6bAdminConsistency not 15/15` |
| CG-08 | 후보 tree 불일치 | 검출 | DETECTED | `delta/cumulative clean apply tree != candidate tree` |
| CG-09 | 최초 지문 시각을 시험 시작 이후로 | 검출 | DETECTED | `timeline order invalid` |
| CG-10 | RB 결과 `guardSha256` ≠ 실제 가드 sha | 검출 | DETECTED | `RB rb-r13b post guardSha256 != actual rollback_guard sha` |
| CG-11 | compare 기준선 이름 `R11-G`·target `vs-r11g` | 검출 | DETECTED | `compare baselineId != baselineMetadata.stageId` |
| CG-12 | 전체 node 요약 그룹 1개 누락 | 검출 | DETECTED | `full-node summary groups 3 != 4` |

정상 입력에서 `failClosed.rejected=false`, `unitStates = {R13-A: VERIFIED, R13-B: VERIFIED, R13-C: EVIDENCE_CONDITIONS_MET}`, `currentR13CandidateVerification.verificationState = VERIFIED`, `approvalIssued=false`, `operationalCutoverReady=false`.

### 2.3 `EXT-R13-01` (MAJOR) — node 비교 기준선 메타데이터 동적 산출·비교 계약

`cmp_full_tests_r14g.py` (기존 로그만 사용, 제품 코드·node 재실행 없음) 교정 내용:

1. **하드코딩 문자열 제거** — 기준선/후보 ID 는 입력 루트 디렉터리명(`d03-p2r12-g-final-integrated-…`→`R12-G`, `d03-p2r13-g-final-integrated-…`→`R13-G`)에서 파생, 비교 대상명은 `vs-r12g` 로 파생(`comparisonTarget`).
2. **Git·입력 지문** — 기준선 git `bdd28a0cb202ff7fc106e762332faf7c683fc61a` / tree `caaea2b1ef4da0b17ca1b2464a812e73186bf761` (`R12-G results/patch-verification.json`, 파일 SHA 포함), 후보 git `ae8cac8f78579fe957e6f7ac8a781ff16e34d138` / tree `56ebff8332fdf44d8ba112a1b6ccda9d5e851abd`. 기준선 로그 4개·후보 로그 4개 각각의 SHA-256·바이트·TAP footer 를 기록하고 실파일 SHA 와 재대조한다(불일치 시 실패).
3. **시험 식별자** — `(file, name, parentPath, duplicateOrdinal)` 튜플. `file` 은 TAP YAML `location` 또는 `test/<file>.test.mjs` 이름에서 추출, 통과 항목은 flat TAP 이 location 을 생략하므로 `null`(한계 명시), `parentPath` 는 flat TAP(`suites 0`)에 부모 시험 경로가 없어 `null` 로 기록(한계 명시), `duplicateOrdinal` 은 동일 `(file,name,parent)` 의 실행 내 1-based 발생 순번. 그룹 로그는 식별자에서 제외하고 속성으로만 기록해 인접 그룹 경계 이동으로 인한 허위 diff 를 막는다.
4. **신규 실패 이름 0 vs 신규 실패 원인 0 분리** — `failNameNew`(기준선에 없던 실패 식별자) 0, `failCauseNew`(같은 식별자가 양쪽 실패·정규화 원인 서명 변경) 0, `resolvedFailNames` 0 을 각각 계산·출력. 원인 서명은 `failureType/code/name/operator/error/expected/actual` 에서 `stack` 제외·임시 루트 경로 정규화 후 비교.
5. **재생성 결과** — `newTotal 1676 · oldTotal 1654 · newPass 1590 · oldPass 1568 · newFail 75 · oldFail 75 · failNameNew 0 · failCauseNew 0 · failOldNotNew 0 · added 22 · missing 0 · footerConsistent true`, `addedClassification = {FIN: 12, PB: 10, OTHER: 0, total: 22}`.

### 2.4 `EXT-R13-10` (MAJOR) — 자기시험 지문·카운터의 원래 자료형 엄격 검증

`gate_evaluator_r14.py` 추가 함수:

- `valid_digest(value)` → `type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None` (64자리 JSON 숫자 int, float, bool, None, 대문자/길이 오류 거부)
- `valid_counter(value)` → `type(value) is int and value >= 0` (`True/False`, `0.0/16.0`, `"0"/"16"`, 음수, None 거부)
- `literal_pass_errors(value)` → **정확 int 0 만** 허용 (`False`·`0.0`·`"0"`·None·1 거부)

적용 대상: subcase `tamperedCopyDigest`·`postEvaluationCopyDigest`(str() 변환 제거), case `realEvidenceDigestAfter`·`realEvidenceFilesAfter`, 묶음 `realEvidenceDigestBefore/After`·`realEvidenceFilesBefore/After`·`casesTotal`·`casesDetected`, evaluator/runner/contract `sha256`, `literalPassPatternMatches`, cleanControl `requiredGateCount`·`evaluatedGateCount`.

신규 GT-54~60 (`gt-54-60-selftest.json`, G38 검출):

| GT | 변조 | 이전 r13 동작 | r14 |
|---|---|---|---|
| GT-54 | subcase 지문 = 64자리 JSON 숫자(int)·전후 동일 | `str()` 정규식 통과·동일 → 수락 | `valid_digest` 거부 → G38 FAILED |
| GT-55 | `literalPassPatternMatches=False` (0과 동등) | `False != 0` 거짓 → 수락 | 정확 int 아님 거부 |
| GT-56 | `literalPassPatternMatches=0.0` | `0.0 != 0` 거짓 → 수락 | 정확 int 아님 거부 |
| GT-57 | case `realEvidenceFilesAfter=1676.0` | `1676.0 != 1676` 거짓 → 수락 | `valid_counter` 거부 |
| GT-58 | 묶음 `casesTotal=16.0` | 검사 없음 | `valid_counter` 거부 |
| GT-59 | `cleanControl.qualifiedEvidenceContract` 위반(다른 루트 접두 경로) | 검사 없음 | G38 거부(`EXT-R13-M03`) |
| GT-60 | 묶음 `casesDetected="16"` | 검사 없음 | `valid_counter` 거부 |

### 2.5 `EXT-R13-M01` (MINOR) — FIN/PB 분류 수량 정정

- 신규 단위시험 22건 = **FIN 12건**(FIN-01~03 3 + FIN-04a~04e 5 + FIN-05~08 4) + **PB 10건**(PB-U01~U06 6 + PB-U06B 1 + PB-U07~09 3). R13-G 보고서의 "FIN 13 + PB 9" 표기를 정정하고, `cmp_full_tests_r14g.py` 가 `addedNames` 에서 동적 분류·강제한다(`FIN 12, PB 10, OTHER 0`).
- HTTP 14건 = **PB 9건**(PB-X01~X05·X05B·X06·X07·X08) + **FIN 5건**(FIN-H01~H05)으로 기재한다.

### 2.6 `EXT-R13-M02` (MINOR) — DB54 배치 식별자 중복 정상화

R13-G 원본 로그 3배치의 요약 tag 가 모두 `db54-batch1` 이다. 정규화 규칙: 배치 식별자는 로그 파일명 `db54-batch<N>.out` 의 N 을 정본(`db54-batch1/2/3`)으로 하고, `batchServerLog`(084839·085302·085459) 3종 distinct·`finishedAt` 3종 distinct·단조 증가로 상호 대조한다. 원본 tag 중복은 `db54Aggregate.duplicateRawTags=["db54-batch1"]`·`tagMismatch[2건]`으로 투명 기록하며 병합 키로 쓰지 않는다.

### 2.7 `EXT-R13-M03` (MINOR) — 접두 경로의 실제 루트 일치 추가 검사

- `qualify_evidence_path_errors(rel)`: 허용은 ① 비어있지 않은 상대경로 ② `package:<rel>` ③ 이미 루트 접두가 붙은 `evidence-roots/<EVALUATED_BASELINE_ID>/<비어있지 않은 rel>` 뿐. 절대경로(`/…`), 다른 루트 접두(`evidence-roots/R13-CURRENT-CANDIDATE/…`, `evidence-roots/R11-G-OLD/…`), 접두만 있고 나머지가 빈 경로, 비문자열은 거부.
- `evaluate()` 는 게이트 39건의 `evidence` 원문 각각을 같은 검사로 검증해 `evidencePathErrors`(정상 `[]`)를 부착하고, 오류가 있으면 해당 게이트 `pass=false`·`state=FAILED` 로 닫는다.
- 자체시험 runner 의 `cleanControl.qualifiedEvidenceContract` (`schema=d03-r14c-qualified-evidence-contract-v1`, `gateCount=38`, `baselineRoot=evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/`, `packageRoot=gate-package/R14-C-GATE-ASSURANCE-PACKAGE/`, `allWithinBaselineRoot=true`, `violations=[]`)를 G38 이 강제한다(GT-59).
- `behaviorAssurance.evidencePathPrefixRootValidated=true`(함수 진리표 12건).

### 2.8 `EXT-R13-M04`·`M05`·`M06`

- **M04 (identity 정상 대조군 금액 변경·기존 초과 금액 음성 입력 별도 보존)**: R13-A 제품 시험·Chromium identity 하네스(`r5g_admin_identity_browser_r11g.mjs`) 자산에 관한 지적이며 R14-C 산출물(게이트 평가기·자체시험·매트릭스·비교기) 범위 밖이다. R13-G 공개 고지 #5(시나리오 ③ 10억/50% 입력 사용)를 그대로 유지하고, 30억/100% 음성 입력의 별도 회귀 자산 보존은 **R13-A 후속 트랙으로 미해소 인계**한다(제품·R13-A 시험 무수정 경계 준수, 교정 완료로 주장하지 않음).
- **M05 (자원 1회 관측·전체 상한 해석)**: 매트릭스 `currentR13CandidateVerification.resourceAccounting` 에 `measuredAt=2026-12-31T09:10:40+09:00`, `totalBytes=1,137,981,699`, `filesTotal=48,359`, `measurementCount=SINGLE_OBSERVATION`, `scope=pre-cleanup candidate temp root total (not a continuous max sample)`, `oneGiBReference=1,073,741,824`, `deltaVsOneGiB=64,239,875 B`, `limitInterpretation`(1회 관측·전체 트리 vs PGDATA 적용 범위 미분리 → 1.0GiB 승인 위반 단정 안 함)을 분리 기록한다.
- **M06 (매트릭스 생성 이후 정리 결과 생성 — 최종 증거 확정 시각 분리)**: 매트릭스 `evidenceConfirmation` 에 `candidateMatrixGeneratedAt=2026-12-31T09:09:28+09:00`, `candidateCleanupCompletedAt=2026-12-31T09:11:01+09:00`, `matrixGeneratedAt`(본 R14-C 18:30 KST), `matrixGeneratedAfterCandidateCleanup=true`, 설명 주석을 분리 기록한다.

## 3. `behaviorAssurance` 30개 (전부 `true`)

기존 26개(`registryComplete`, `registryUnique`, `coverageGuardMissingGate`, `coverageGuardDuplicateGate`, `fullModeExclusionRejected`, `selfTestModeSeparated`, `axesSeparated`, `noSingleAllPass`, `approvalNotIssued`, `technicalReadinessSeparated`, `externalPathIndependence`, `baselineSeparationFieldsPresent`, `negativeCountersRejected`, `partialAssertionCountsRejected`, `fullPassAssertionMismatchRejected`, `transitionNonZeroExitEnforced`, `normalFullPassAccepted`, `normalTransitionAccepted`, `digestIdentityEnforced`, `mutationFailureCorrespondenceEnforced`, `subcaseCompletenessEnforced`, `subcaseIndexTypeStrict`, `failedGateListStrict`, `subcaseOrderAgnosticAccepted`, `evidencePathNamespaceSeparated`, `failedGatesFormatEnforced`) + 신규 4개:

| 신규 플래그 | 검증 내용 |
|---|---|
| `digestOriginalTypeStrict` | `valid_digest` 진리표: 소문자 64-hex str 수락, 대문자·64자리 int·0·0.0·None·True·63자·비hex 거부 |
| `counterOriginalTypeStrict` | `valid_counter` 진리표: 0·16 수락, True·False·0.0·16.0·"0"·"16"·-1·None 거부 |
| `literalPassPatternStrict` | `literal_pass_errors`: 정확 int 0 수락, False·True·0.0·"0"·None·1 거부 |
| `evidencePathPrefixRootValidated` | `qualify_evidence_path_errors` 진리표 + `qualifiedEvidenceContract.allWithinBaselineRoot=true`·`violations=[]` |

`subcaseOrderAgnosticAccepted`(GT-N08 긍정 대조군: GT-14·GT-46 subcase 역순 원본 시드 패키지 FULL 재실행 rc=0·G38 통과·39게이트)도 유지 확인됐다.

## 4. 산출물 및 SHA-256

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `scripts/gate_evaluator_r14.py` | 150,730 | `d91e167e85627e7231e81bcb9ba87e29fa18d0687f05b844d7b7ae14d3ba774c` |
| `scripts/gt_self_test_r14.py` | 64,944 | `27d6221d5559f527c6070ac45e7ba2226788bb624eed3e89aae0fb780cf0939e` |
| `scripts/make_final_gate_matrix_r14g.py` | 84,702 | `c9fb496b5932d84633e3ae0d110da81b60e34e8f01db9f3c5311ecec32c46744` |
| `scripts/cmp_full_tests_r14g.py` | 16,020 | `158a94b196b948d6497f199cd7778173b7499ec2af685a2d95391e2ea19b5443` |
| `results/r14-full-evaluation.json` | 52,727 | `90ed4be81408d2f5813fb09d6d005e198111ee81404e242753a3c15c8516467d` |
| `results/r14-relocated-evaluation.json` | 52,703 | `e55cdbcaa2d9a6b91ffa26ae622c2e028cb87947fc79f3e54f95e4f5cb0049fd` |
| `results/r14-reproduction-compare.json` | 1,092 | `877ae07080f4ad12ce68095037e008cb6416b346a120ce86546d26b881942630` |
| `results/gt-01-16-selftest.json` | 19,532 | `3e776607096cdb2582f5afced69e6c1d8b27033d014bc657ab57fba32c433740` |
| `results/gt-17-32-selftest.json` | 23,913 | `097d1da7eafbdb62f149e79ce187856c2ed9a31482348930cf0b70529ac470a5` |
| `results/gt-33-46-selftest.json` | 17,724 | `9d51cd179710b4121abf0bcdd3240ed618ce4b5cd2fc1c1dcf81524ea469544a` |
| `results/gt-47-53-selftest.json` | 10,736 | `ab248ff1c79bb0f2241832b22a70dbf846ec8cad9748d99589717135033c9415` |
| `results/gt-54-60-selftest.json` | 10,830 | `35b4a2099d78ea4a8f6d741e525a63e2047499db47139b06ebdf093f4fe7ca80` |
| `results/full-node-test-compare-vs-r12g.json` | 10,139 | `2f2b8b34160a6f5050b98c8ec329287e753066374496d0368c8998a8a5d71c33` |
| `results/final-gate-matrix-r14g.json` | 94,644 | `dfe43219dc613079635a2a3f7242009ebcc290d0da7a6c97a4d972433325b6b2` |
| `results/cg-selftest-r14g.json` | 6,993 | `c2c6ed7ad257018845ced8eccceaa6bf92dda574817dca0f2b4ddf8a27839d3b` |
| `results/db54-aggregate-r14g.json` | 4,549 | `0080a9c75bd549e2f524e11e81f0e3379e6c309b3c898d39709a33b48c7d7f07` |
| `results/allpass-absence-check.json` | 2,122 | `ca30c81688fac793404ac4878bba8c50cbe98bbd4874f423cd32604633ec63b4` |
| `logs/gt-selftest-r14.log` | 4,441 | `f0997540a3edd0c916fb349792bcaaec56488e28364a944b5a401331a4a68da7` |
| `logs/r14-full-evaluation.log` | 1,176 | `d8a40d6338c8c6089b1f57fd8927d201adfdbf720fa18dcc7a67c39d46e36b28` |
| `logs/r14-relocated-evaluation.log` | 1,152 | `62dc62e64cef0e27c86f726a5ba47bce6578aa6d3f4778cdafbe74dc7f4503c8` |
| `logs/full-node-compare-r14g.log` | 519 | `ced7e0a8265be954ed360ad9d6e7d2ce88e954fb15acdd1a3c2c141b3d91ffbf` |
| `logs/matrix-generate-r14g.log` | 800 | `aab52bc244944c34a5f0f5bae03b5a12eb49c82451ebc083963984c7a3d928aa` |
| `logs/cg-selftest-r14g.log` | 2,971 | `60596aec28682687186b4fa65e339c3b6b9355ba0d2aaf0734c097561562d1a1` |
| `logs/integrity-and-boundary-check.log` | 251 | `7d6e1df37a734ad45f1bb11f554290fcf2638d687683eab92cbbc9f8ee5225cb` |

- 동결 입력 `R10-G results/gate-contract.json` SHA-256: `114f9b645aadd308d8e3e351757a2eb2166345d06e39afb70350c571b9a824e4`
- 동결 루트 tree digest(자체시험·평가 전후 동일): `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393` (1,676파일)
- `evaluatedBaseline.evidenceCommit = 6214bcf597281a0507a32bf42e4d4254538d18f3` — 동결 게이트 계약 `patch.candidateCommit`. 현재 R13-G 후보 커밋 `ae8cac8…` 이 아니며 후보 블록 `evidenceCommit=null`.
- 전체 파일 무결성은 패키지 루트 `SHA256SUMS.txt`로 검증한다(자기 자신 미등재, BOM/CR 없음, 최종 LF, 2-space 구분). 본 보고서는 `SHA256SUMS.txt`에 등재돼 있다.

## 5. 검증 명령 (재현)

```bash
cd /workspace/downloads/d03-p2r14-c-gate-assurance-20261231

# 1) 자체시험 GT-01~60 (원본 무수정·사본 변조, ~3분)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gt_self_test_r14.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --out-dir ./results --tmp-root /workspace/tmp_r14c

# 2) FULL 게이트 평가 (39/39, G38 포함)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate_evaluator_r14.py \
  --root /workspace/downloads/d03-p2r10-g-final-integrated-20261230 \
  --mode FULL --out ./results/r14-full-evaluation.json

# 3) 전체 node 로그 비교 (기준선 메타 동적 산출)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/cmp_full_tests_r14g.py \
  --candidate-root /workspace/downloads/d03-p2r13-g-final-integrated-20261231 \
  --baseline-root /workspace/downloads/d03-p2r12-g-final-integrated-20261231 \
  --out ./results/full-node-test-compare-vs-r12g.json

# 4) 매트릭스 생성 (DB54 로그 동적 파싱·전수 VERIFIED 강제) + CG-01~12 자기시험
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r14g.py --cg-selftest
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_final_gate_matrix_r14g.py

# 5) 패키지 체크섬
sha256sum -c SHA256SUMS.txt

# 6) 동결 입력 무수정 확인
cd /workspace/downloads/d03-p2r10-g-final-integrated-20261230 && sha256sum -c SHA256SUMS.txt --quiet && echo OK
```

## 6. 잔여 한계·주의

- 이 평가기의 39/39는 **동결 R10-G 증거 기준선에 대한 평가기 회귀**다. 현재 R13-G 제품 후보의 안전성·승인·기술 준비도가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`, `approvalIssued=false`, `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`). R14-C 매트릭스의 `currentR13CandidateVerification.verificationState=VERIFIED` 는 R13-G 통합 증거의 표시 항목 전수 일치를 뜻할 뿐 승인이 아니다.
- `make_final_gate_matrix_r14g.py` 내 `EXPECTED_*` 상수(DB54 51/372/319/52/1 등 포함)는 **관측값이 아니라 검증 계약**이며, 출력의 `observed` 는 매번 원본 로그에서 합산된다(감사 §12.4 권고 구조). 관측값 필드에 하드코딩 리터럴은 없다.
- 전체 node TAP 로그는 flat reporter(`suites 0`)라 통과 항목의 `location`(파일 경로)과 부모 시험 경로가 없다. 동적 비교기는 이를 `file=null`/`parentPath=null` 로 명시하고 `(file, name, parentPath, duplicateOrdinal)` 로 식별하며, 실패 항목은 `location` 에서 파일 경로를 얻는다. 이 한계는 `full-node-test-compare-vs-r12g.json` 의 `identityContract` 에 기록했다.
- DB54 원본 배치 로그의 요약 tag 중복(`db54-batch1`×3)은 입력 로그 자체의 결함이다. R14-C 는 파일명·서버로그·시각으로 정규화해 결과에는 영향이 없게 했으나, **R13-G 를 재실행하지 않는 한 원본 로그의 tag 는 그대로 남는다**(원본 무수정 경계).
- `EXT-R13-M04`(identity 정상 대조군 금액 변경·기존 음성 입력 보존)는 제품 시험/브라우저 하네스 자산이며 R14-C 코드 범위 밖이다 — 미해소 항목으로 R13-A 후속에 인계한다.
- `EXT-R13-13`(기존 변이 122건 미실행)·`EXT-R13-14`(전역 타이머 unref 범위)·`EXT-R13-15`(전체 독립 재구성)는 R14-C 트랙 밖 기존 미해소 지적이며 이번 패키지는 이를 해소했다고 주장하지 않는다. R13-G 공개 고지 12건도 그대로 유효하다.
- 자체시험·평가는 `PYTHONDONTWRITEBYTECODE=1`·`-B`로 실행했고, 패키지·동결 원본에 `__pycache__` 를 남기지 않았다. 임시 작업 루트 `/workspace/tmp_r14c` 는 검증 뒤 삭제한다.
