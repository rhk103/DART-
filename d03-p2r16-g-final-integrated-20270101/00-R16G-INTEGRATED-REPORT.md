# D-03 P2-R16-G 최종 통합 검증 보고서 (v8.47)

- **작업**: `D-03 P2-R16-G` — R16-A/B/C 3단위 최종 통합·전수 검증 (승인 기준 `#181536` — ① P2-R16 3트랙 병렬 착수 → R16-G 자동 게시)
- **패키지**: `/workspace/downloads/d03-p2r16-g-final-integrated-20270101/`
- **실행 창**: 2027-01-01 00:43:49 ~ 01:37:32 KST (cleanup 완료 01:31:33 KST → 매트릭스 01:37:30 KST, cleanup 이후 생성)
- **결론**: 3단위 분리 판정 **`R16-A VERIFIED` · `R16-B VERIFIED` · `R16-C EVIDENCE_CONDITIONS_MET`**, 후보 검증 `candidate VERIFIED`, `FINAL-GATE-MATRIX.json` 전체 `failClosed` 오류 0. `approvalIssued=false`, `operationalCutoverReady=false`, `technicalReadiness`/`businessSafetyStatus`는 `NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` 유지.

## 1. 절대 경계 준수

| 항목 | 결과 |
|---|---|
| `/workspace/dart` (제품 저장소) | **무변경** — HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8`, status `?? BLOCKED.md`, `?? reports/` 만 (기존 동일) |
| `rhk103/dart` 쓰기 · `IAAS` 접촉 · 외부 GitHub 푸시 | 0건 |
| 동결 `R10-G` (`/workspace/downloads/d03-p2r10-g-final-integrated-20261230`) | 수정 0건 (읽기 전용 평가·GT 실행만, tree digest `bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393`, 1,676파일) |
| 격리 포트 PostgreSQL | **55482 전용**, 종료 후 `FREE`, `postmaster.pid` 없음 |
| 임시 트리 `/workspace/.tmp/d03_r16g` | **삭제 완료** (`tmpDirExists=false`, cleanup.json `d03-r16g-cleanup-v1`) |

## 2. 격리 통합과 패치

- 기준선 `HEAD 2d06f523…`(tree `95eee996…`, 1,440파일) + `cumulative-r15-from-head.patch`(sha `06d7e806…`, 110파일, tag `r15g` → commit `a166f467524f8e73a955098df977072563cdd37c`, tree `47270803319b5a5cdd2db4f98a2edac759aa18a8`, 1,505파일) + `r16a-from-r15g.patch`(2파일, 59,258 B, sha `9b558366e6d424558a3bbfac6878452c9497fc71a351a76d7a95dea7f7860d33`) → **통합 커밋 `afc1c8b4356bcbd9e0fb217fa6822b289dfe9d5c`, tree `64f14524400ff3767cf0bda38ff7e7c264e79baa`** (1,506파일, HEAD 대비 111파일 변경)
- 생성 패치:
  - `r16-delta-from-r15g.patch` — 59,258 B, sha `9b558366e6d424558a3bbfac6878452c9497fc71a351a76d7a95dea7f7860d33` (= 입력 R16-A 패치와 바이트 동일). 2파일 = 1 수정(`artifacts/api-server/src/routes/admin/shared.ts`, sha `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f`) + 1 신규 시험(`artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs`, sha `adb080ffb3e0b2520869edc446beca45beb7a5a974b3cb7bdaf60e04037dd7de`)
  - `cumulative-r16-from-head.patch` — 111파일, 2,531,069 B, sha `2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43` (= R15-G 110 + 신규 시험 1)
- `patch-verification.json` (`d03-r16g-patch-verification-v1`): `allPass=true`, tracked 1506, changedVsHead 111, changedVsR15G 2, deltaFiles 2, cumulativeFiles 111, ddlChanges 0, overlapTotal 0. `cumulativeR15OnCleanHead` → tree `47270803…` ✓, `deltaOnCleanR15G`/`cumulativeOnCleanHead` → tree `64f14524…` ✓, `r16bPatchOnBaselineGuard` 결과 sha `f4e4863a…` = r16b-1 ✓.
- **EXT-R15-M01 반영**: `logs/apply-check-classification.txt` 에 3분류 규약 명시 — Class A 정상 적용(expected rc=0·actual rc=0) / Class B 의도한 중복 적용 거부(expected rc=1·actual rc=1, `logs/apply-check-delta-self.stderr`) / Class C 우발적 실패(0건). `patch-verification.json` 의 `applyCheckClassification` 에 동일 기록.

## 3. 빌드·지문 (EXT-R8-15 선동결)

- **`tsc` 4종 전부 rc 0** (root-build / root-noemit / api-noemit / admin-noemit, 로그 0 B).
- 빌드: api rc 0 → dist 194파일, 스탬프 `version=20270101-0044 commit=afc1c8b buildTime=2027-01-01T00:44:56+09:00`; admin vite rc 0 → dist 104파일. 클린 재빌드1 01:15:51 · 최종 01:15:58 모두 rc 0 (194/104).
- 지문 4값 (`results/fingerprint-separation.json`, 1,804줄 = 소스 1,506 + api 194 + admin 104):
  - **first raw (00:45:12 선동결)**: `f4e453d896107a526b9e861b86d7866e6ad956742775643b6a5684dea04ca524`
  - **final raw (01:16:05)**: `e59a31a7ba69ccccb346e4c968b91154ee137dc715314ef753dd86844337e7b4` (차이는 api dist 3파일 `app.mjs`·`index.mjs`·`routes/health.mjs` 의 빌드 스탬프뿐)
  - **스탬프 정규화**: `f4e453d896107a526b9e861b86d7866e6ad956742775643b6a5684dea04ca524` (**= first raw**, 194/194)
  - **경로+스탬프 정규화**: `f5e584121587021c4fa170cc8b04f925345adc76d9d248e4564b1cf9f668e276` (경로 의존 api 58·admin 0)
- `first-frozen-integrity.json` 194/104 모두 first manifest 일치, `manifest-contract-check.json` errors 0·allPass true.

## 4. 전수 검증 결과

### 4.1 전체 `node --test` (230파일, 4분할)
- **1,727 tests · 1,641 PASS · 75 FAIL · 11 SKIP** (그룹 332/676/389/330 — TAP footer 재계산 일치)
- vs R15-G(`results/full-node-test-compare-vs-r15g.json`, `d03-r14c-full-node-test-compare-v1`): added **13** (`F15-` 전건, classification OTHER 13), **failNameNew 0 · failCauseNew 0 · missing 0**. 기존 실패 75건은 R15-G와 동일.
- `force-exit-registry-check.json` ok true — testFilesOnDisk 230 = summary.

### 4.2 지정 회귀 31종 (`results/designated-regressions.json`, `logs/designated-run.out` raw 결박)
- **`d03-r16a-maximum-budget-exactness` 13/13** (신규 F15), `d03-r15a-financial-range-exactness` 18/18, `d03-r14a-ownership-cover-exactness` 20/20, `d03-r13a-physical-origin-feasible-min` 22/22, `d03-r12a-amount-binding-zk` 19/19, `d03-r11a-*`(9·10·7·20), `d03-r10a/b`, `d03-r9a…r2a`, `d03-p2a/p2c/p1d`, `d03-r1b*`, `dart-golden` 1/1 (diff 0), `parser-root-cause` 17/17 — 전건 PASS.
- 기존 실패 5파일(`parse-golden-corpus` 3/4, `d03-r5c-history-restore` 7/11, `d03-r6c-history-trust` 11/14, `d03-r7c-history-attribution` 3/8, `d03-r8c-restore-attribution` 7/11)은 R15-G와 동일(신규 실패 0).

### 4.3 골든63 (`results/golden63-compare-r15g-to-r16g.json`, `d03-r16g-golden63-direct-compare-v1`)
- **63/63 문서 · changedDocs 0 · changedFields 0**, baseline `golden63-r15g.json` sha `08ac5c3cc0bf0b717aad8ab138406a2bc380a7b20d3fbdbcaf329ca1ec23d234` (R15-G) → current `golden63-r16g.json` sha `7696863f491ad30da5d47814af8fb43e6f0991211ffc2d4e88d0feaf0f9f3c14` (R16-G), 문서 ID 집합·필드 계약 지문 결박 OK.

### 4.4 실 PG 18.7 (`18.7-1.pgdg13+5`, 포트 55482) — DB54 51파일
- **372 tests · 319 PASS · 52 FAIL · 1 SKIP** (`logs/db54-batch1..3.out` 원본 파일 행에서 동적 합산; batch 20/23/8파일 · 144/182/46 tests)
- `dart-template.test.mjs` 72/72, 실패 파일 11개(99 tests·47 pass·52 fail), 서버 로그 57014=0 · deadlock=0, timer unref scope 70줄(setTimeout 42·setInterval 28), D-045 보안 6/6 PASS(retries 0).
- vs R15-G 서명 비교(`results/db54-failure-signatures-vs-r15g.json`): newOnly/resolved `[]`, **날짜정규화 52/52 일치 · changedSignatures `[]`**, strict 51/52(차이는 CSV 파일명 날짜 토큰 1건뿐).
- **`DB54 예외 자동 승계 금지` 이행**: R15-C/R16-C가 기록한 R14-G 배치 한정 예외를 승계하지 않고 원본 TAP 로그에서 재도출 — `results/db54-signature-transient-confirmation.json` (`d03-r16g-db54-transient-signature-confirmation-v1`):
  - R16-G 배치 = R16-G 단독 재실행 = R15-G baseline = R13-G baseline = `3c813bee19e7e8f6…`, 역사 R14-G baseline = `5fd1dcdba29bb6da…` (상이)
  - **`exceptionRequiredForR16G=false`, `exceptionStatus=EXPIRED_NOT_INHERITED`**
  - reload: `power-map` 상세 재실행(`results/verify-power-map-rerun`)도 batch와 동일 해시.

### 4.5 HTTP 전건 (실 PG 55482, post = first-frozen dist · fs = final clean rebuild dist)
- **10세트 × 2페이즈 = 20파일, 사업 단언 4,580건 전건 검증** (`httpAssertionContract.allVerified=true`, 고정 계약 `d03-r16g-http-assertion-contract-v1`):

| 세트 | 케이스 | checks | 결과 | 비고 |
|---|---|---|---|---|
| **r16a** (신규) | 7/7 | 19 | rc 0 | FIN-H21~H27 (EXT-R15-01~05 · 512KB 직전 최대 입력 4종 + 동시 5요청) |
| **r16a-budget3** (신규) | 1/1 | 3 | rc 0 | FIN-H28 |
| **r16a-budget4** (신규) | 2/2 | 3 | rc 0 | FIN-H29·H30 |
| r15a | 6/6 | 15 | rc 0 | FIN-H11~H16 |
| r14a default | 4/4 | 12 | rc 0 | FIN-H06/07/08/10 |
| r14a budget3 | 1/1 | 4 | rc 0 | FIN-H09 |
| r13a | 14/14 | 26 | rc 0 | PB-X01~X08 · FIN-H01~H05 |
| r12a | 17/17 | 37 | rc 0 | ZK-H01~H04 · HB-X01~X12 |
| r11a | 9/9 | 19 | rc 0 | ZJ·OW·HB |
| d10b | 18/18 | 41 | rc 0 | R10B-01~18 |

- **EXT-R15-09 고정 계약**: 단언 ID `<caseId>.C<idx>.<field>` + 검사명 SHA-256 + detail 키 집합 + 관찰값 연산자(EQ/IS_NULL/EQ_SHA256/PAIR_SHA256). R16-C 계약 대비 갱신 6건과 사유는 `results/http-assertion-contract-delta-vs-r16c.json` 에 전후 값·사유까지 기록(§6.2). 신규 r16a 세트의 측정 시간 키(`durationMs`·`durations`·`wallMs`)는 값 결박 제외(detailKeys 만), FIN-H27 검사명의 측정 지연 토큰(`<N>ms`)은 해시 전 `<MS>` 로 고정 정규화(HTTP_CHECK_NAME_NORMALIZATION).

### 4.6 롤백 가드 `r16b-1` RB 전건 (최종 v3 후보 트리 위)
- 가드: `scripts/rollback_guard.mjs` sha **`f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254`** (r16b-1, 저장소 밖 운영 도구). 기준선 r15b-1 sha `4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d` (패치 적용 결과 바이트 동일).
- **RB-01~177 = 178/178, post·fs 각각 178/178**:
  - **RB-160~177 (R16-B 신규 18) = 18/18** post·fs (`results/rb-r16b-post|fs/r16b-rb.json`, 1차 flake 1회씩 후 재실행 18/18 — §6.4)
  - RB-146~159 14/14 · RB-120~145 26/26 · RB-107~119 13/13 · RB-88~106 19/19 · RB-74~87 14/14 · RB-01~73 74/74 (08개 절 10구간 전부 PASS)
- **IS TRUE CHECK 10/10** (`results/ext-r7-15-check-truth.json`: newAllMatch true·oldAllMatch false·tablesAfterReset 45·leftoverScratchTables `[]`).

### 4.7 Chromium 관리자 화면 3종 (`r6b`·`history`·`identity`, first-frozen dist, 비루프백 차단 8/4/12)
- **r6b 15/15 · history 25/25 · identity 20/20**, consoleErrors 전건 `[]`.
- 대표 PNG: `/workspace/downloads/d03-r16g-admin-final.png` (sha `1415b3204b5ac28b764f8333bd9a49175f8f0bc73b405c7112dd929ebedc2ab8`, r6b-admin-02-consistent-saved.png).

### 4.8 변이 시험
- **R16-A (`results/mutations-r16a.json`)**: 15건 중 **14 KILLED · 1 생존(`MUT-R16A-15`)** 공개, `allRestoredIdentical=true`·`notApplied=[]`·`originalSha256=035d7bab…`·전 행 `restoredSha256=035d7bab…`.
- **R16-B (`results/mutations-r16b/summary.json`)**: **22/22 KILLED**, survived `[]`, `restoredIdentical=true`, 가드 sha before=after=`f4e4863a…`.
- 합계 37건 중 36 KILLED · 1 생존(공개). probe 증거 `results/probe-r15b-1.json`·`probe-r16b-1.json` 포함.

### 4.9 R16-C 판정기·GT·CG (동결 R10-G 루트, 후보 루트 = 이 R16-G 패키지)
- **`gate_evaluator_r16.py` (sha `5f7a6e230bf90de39f72148476fa7488d7875eea84dc7920a9b099b0176c243a`) FULL 39/39** — `results/r16g-full-evaluation.json` (`d03-r16c-gate-evaluation-v1`, `evaluationMode=FULL`, `evaluationSucceeded=true`, `evidenceConsistent=true`, `evaluationComplete=true`, `coverageComplete=true`, `failedGates=[]`, `overallState=EVIDENCE_CONDITIONS_MET`, stateCounts VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2, `evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, `evaluatorSha256=5f7a6e23…`).
- **GT-01~66 66/66 DETECTED (82 subcase)** — `results/gt-01-16/17-32/33-46/47-53/54-60/61-66-selftest.json` (`d03-r16c-gt-selftest-v1`, runner sha `50ceaaa2b3e8b5999a6682e1fa2aa0292208edcdbcd1980f265b7666aaef05c5`), cleanControl true, behaviorAssurance 33개 플래그 전건 true, literalPassPatternMatches 0, realEvidenceUnchanged true.
- **CG-01~40 40/40 PASS** (`results/cg-selftest-r16g.json`, sha `9a8faf5fc1c90b71566300b2e77bec3e2fc4326b6e35409a8942d082ee509420`, `d03-r16g-cg-selftest-v3`): 38 CONTROLLED_REJECTION + CG-23 EVALUATOR_ERROR 1 + CG-24 WRONG_TARGET_NOT_COUNTED 1, `allPassed=true`, `baselineCleanAccepted=true`, `candidateEvidenceUnchanged=true`, 후보 증거 digest before=after=현재 `6dbf6f6a8de7a2fe4a5d9fcf744298740bcf21cb498acf9b989a9c2bf9646749`, `originalInputFingerprintBefore=After=64fb689c97c2e7e1…`.
  - **결정성**: `--cg-generated-at 2027-01-01T01:36:00+09:00` 고정으로 2회 실행(OUT 밖 산출 → OUT/results 에 설치 → 재실행)에서 **바이트 동일**(`9a8faf5f…`), 두 번째 실행은 실제 소비 경로(`require_cg`)로도 통과.

### 4.10 FINAL-GATE-MATRIX.json
- 경로: `FINAL-GATE-MATRIX.json` (루트) = `results/final-gate-matrix-r16g.json`, sha **`f215efa0334a18bbcf9d4ff9f3b5bfe1399b5d33ed4a11ca260385b0022bdd23`**, schema `d03-r16g-final-gate-matrix-v1`, generatedAt `2027-01-01T01:37:30+09:00` (**cleanup completedAt `01:31:33` 이후** — `matrixGeneratedAfterCandidateCleanup=true`, schema `d03-r16g-evidence-confirmation-v1`).
- **3단위 분리**: `unitStates = { "R16-A": VERIFIED, "R16-B": VERIFIED, "R16-C": EVIDENCE_CONDITIONS_MET }`, `currentCandidateVerification.verificationState = VERIFIED`.
- **`allPass` 키 중첩 포함 0건** (매트릭스·평가 결과·CG·GT 6묶음 전수 재귀 스캔 — `allPassScope.decisionFileAllPassKeyCount=0`; 하위 검사 JSON 2건 `patch-verification.json`·`manifest-contract-check.json` 의 `allPass` 는 별도 열거, `results/allpass-absence-r16g.json` 참조).
- `approvalIssued=false`, `operationalCutoverReady=false`, **`failClosed.rejected=false` · errors 0**.
- 포함 블록: `httpAssertionContract`(20파일, 4,580/4,580 검증), `httpAssertionBinding`, `db54SignatureStability`(relations 5종 true·exceptionRequiredForR16G false), `db54Aggregate`, `fullNodeCompareMetadata`, `allPassScope`, `wordingConsistency`(CONSISTENT, 모순 0), `verificationQuantities`(priorRoundR15C → priorRoundR16C → currentRoundR16G 분리), `rbNewTestsClassification`(RB-160~177 18건 분리), `outOfTrackHandoffItems`(EXT-R15-M01 ADDRESSED_IN_R16G · EXT-R15-11 UNRESOLVED 유지), `inputIntegrity`(originalInputUnchanged·baselineVerdictUnchanged 분리), `executionLineage`(`d03-r16g-execution-lineage-v1`), `evidenceConfirmation`, `evidenceInputs`(96건, 실파일 sha 전수 일치), `disclosures`(13건).
- **자기 참조 제외 규칙**: 후보 증거 digest(`candidate_digest`)는 evidence 동결 뒤 생성되는 패키지 산출물 6종(`results/cg-selftest-r16g.json`, `results/final-gate-matrix-r16g.json`, `FINAL-GATE-MATRIX.json`, `00-R16G-INTEGRATED-REPORT.md`, `SHA256SUMS.txt`, `results/allpass-absence-r16g.json`)만 제외하고 루트의 나머지 전 파일을 해시한다(CG 결과 `candidateDigestExclusionRule` 에도 기록). 이 보고서·`SHA256SUMS.txt` 기록 후 재계산해도 digest = `6dbf6f6a…` 불변.

### 4.11 자원·경계
- 정리 전 관측(`results/resource-accounting-pre-cleanup.json`): 1회 관측 2027-01-01T01:21:49+09:00, 총 1,143,731,861 B · 48,189파일 (단일 관측, 1 GiB 해석은 matrix `resourceAccounting` 참조).
- `boundary-check.json`: 입력 26종 sha 전수 일치 · 동결 증거 36폴더 FAILED 0 · 제품 저장소 무변경 · 55482 FREE · postmaster.pid 없음.
- `cleanup.json`: `d03-r16g-cleanup-v1`, 임시 트리 삭제, ports 55482 외 과거 포트 전부 FREE, completedAt `2027-01-01T01:31:33+09:00`.

## 5. 산출물 구조

```
d03-p2r16-g-final-integrated-20270101/
├─ 00-R16G-INTEGRATED-REPORT.md   (이 문서)
├─ FINAL-GATE-MATRIX.json         (= results/final-gate-matrix-r16g.json)
├─ SHA256SUMS.txt                 (자기 제외 전 파일)
├─ r16-delta-from-r15g.patch · cumulative-r16-from-head.patch
├─ logs/    (db54 batch1..3.out, full-node group 4종, designated-run.out, 브라우저·RB·HTTP 로그, apply-check-classification.txt 등 167파일)
├─ results/ (r16a*/r15a*/r14a*/r13a/r12a/r11a/d10b post·fs, rb-r16b·r15b…r10c post·fs + attempt1 2폴더,
│            mutations-r16a.json, mutations-r16b/summary.json, golden63-r16g.json · golden63-compare-r15g-to-r16g.json,
│            db54-*, http-assertion-contract-delta-vs-r16c.json, fingerprint-separation.json, patch-verification.json,
│            r16g-full-evaluation.json, cg-selftest-r16g.json, gt-*-selftest.json, allpass-absence-r16g.json,
│            cleanup.json, boundary-check.json, execution-timeline.jsonl 등)
└─ scripts/ (gate_evaluator_r16.py · gt_self_test_r16.py · make_final_gate_matrix_r16g.py · golden63_compare_r16g.py ·
             cmp_full_tests_r16g.py · allpass_scope_check_r16c.py · allpass_scope_check_r16g.py · relocation_check_r16c.py ·
             cleanup_r16g.py · rollback_guard.mjs(r16b-1) · rollback_guard_r15b-1-baseline.mjs · 검증 스크립트 49+종)
```

## 6. 투명 고지 (disclosures)

1. **EXT-R15-11 (유지)**: 전체 바이트 검증 및 제품 독립 재구성은 이 트랙에서 수행하지 않았고 해소를 주장하지 않는다. 별도 독립 실행자 재현 패키지가 필요하다.
2. **EXT-R15-09 HTTP 계약 델타 6건** (`results/http-assertion-contract-delta-vs-r16c.json`): R16-A 의도 교정의 부산물로 기존 단언 관찰값이 바뀌어 계약 expected 를 새 관측값으로 갱신함(단언 ID·검사명·키 집합·연산자는 유지).
   - 비율 문구 분리(EXT-R15-03) 5건: `r15a FIN-H15.C02.detail`, `r14aDefault FIN-H07.C03.detail`, `r14aBudget3 FIN-H09.C03.detail`·`.error`, `r12a ZK-H04.C01.detail` — detail·error 문자열 해시만 변경, 수치 필드 동일.
   - 예산 차감 강화(EXT-R15-05) 1건: `d10b R10B-05.C00.w.feasibleMinProof.searchSteps 22→41` (searchComplete true·searchBudget 400000 유지, 판정 필드 동일).
3. **DB54 예외 미승계**: R14-G 배치 한정 예외는 만료(`EXPIRED_NOT_INHERITED`). R16-G 라운드는 예외 없이 날짜정규화 52/52 일치(changedSignatures []), strict 51/52(CSV 파일명 날짜 토큰 차이 1건).
4. **RB-175(b) 시간 민감 단언 flake**: rb-r16b post·fs 각 1회(17/18)에서 fsync 지연으로 실패(최종화 소요 358ms/215ms) → 원본 `results/rb-r16b-post-attempt1`·`rb-r16b-fs-attempt1` 보존, 재실행 18/18(19ms/19ms) 채택. 실패 시에도 가드 계약 필드(totalDeliveryElapsedMs ≤ 외부 경과·WITHIN_BUDGET·completedAt=assembledAt·스냅샷 null·finalizationSelfCertified=false)는 전건 충족 — 제품 결함 아님.
5. **생존 변이 `MUT-R16A-15`**: R16-A 변이 15건 중 1건 생존(이중 방어, 상세는 R16-A 보고서), R16-B 22/22 KILLED.
6. **R16-A HTTP 검사명의 측정 지연**: FIN-H27 5개 검사명에 `<N>ms` 가 박혀 있어 해시 전 `<MS>` 고정 정규화. 측정 시간 필드는 detailKeys 만 결박.
7. **CG digest 제외 규칙**: §4.10 의 6개 자기 출력물 제외(규칙 문자열을 CG 결과에 기록).
8. **기존 실패 75건**: 전체 node test 75 FAIL 은 R15-G와 동일(신규 실패 0). 지정 회귀 기존 실패 5파일도 동일.

## 7. 게시 주의점 (메인 에이전트용 — `rhk103/DART-` 5폴더 `v8.47`)

- 폴더 5개: `00-R16G-INTEGRATED-REPORT.md` · `FINAL-GATE-MATRIX.json` · `SHA256SUMS.txt` · `results/` · `scripts/` (+ 루트 패치 2개 `r16-delta-from-r15g.patch`·`cumulative-r16-from-head.patch` 및 `logs/` 포함 전체 패키지). **ZIP 압축 없이 푼 폴더 원본 그대로** 게시(12-25·12-27 규칙), `scripts/__pycache__` 는 포함하지 않는다(현재 없음 — 실행 시 `python3 -B` 사용).
- `FINAL-GATE-MATRIX.json` 과 `results/final-gate-matrix-r16g.json` 은 동일 파일(sha `f215efa0…`).
- `scripts/rollback_guard.mjs` 는 저장소 밖 운영 도구 `r16b-1`(sha `f4e4863a…`) — 패키지에는 `rollback_guard_r15b-1-baseline.mjs` 와 함께 포함.
- `results/rb-r16b-post-attempt1/`·`rb-r16b-fs-attempt1/` (실패 원본, 고지 §6.4 근거)도 반드시 포함.
- `results/allpass-absence-r16g.json`·`scripts/allpass_scope_check_r16g.py`·`scripts/cleanup_r16g.py` 는 매트릭스 `evidenceInputs`/`R16_PACKAGE_SCRIPTS` 외의 사후 부가 산출물(digest 제외 6종 중 allpass-absence 하나). 제거하지 말 것.
- PNG 대표 이미지는 패키지 밖 `/workspace/downloads/d03-r16g-admin-final.png` (sha `1415b320…`).
- 게시 후 `sha256sum -c SHA256SUMS.txt` 전수 OK (1,3xx 파일) 및 `SHA256SUMS.txt` 건수를 보고에 명기.
- 함께 고지할 이전 라운드 대비 변화: HTTP 7→10세트(신규 r16a·r16a-budget3·r16a-budget4), RB 160→178건(r16b-1), 전체 node 1,714→1,727(+13), DB54 예외 미승계, 골든 기준선 R15-G.

---
*생성: 2027-01-01 KST · 담당 `D-03 P2-R16-G`(subagent) · 매트릭스 generatedAt `2027-01-01T01:37:30+09:00` · cleanup `2027-01-01T01:31:33+09:00`*
