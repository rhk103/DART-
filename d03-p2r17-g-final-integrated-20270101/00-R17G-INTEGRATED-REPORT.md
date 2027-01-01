# D-03 P2-R17-G 최종 통합 검증 보고서 (v8.47 후속 · R17 라운드)

- **작업**: `D-03 P2-R17-G` — `R17-A`(금융 계산·비용·타이머) · `R17-B`(운영 가드 `r17b-1`) · `R17-C`(게이트·단언 계약) 3단위 최종 통합·전수 검증
- **승인**: `#182224` (`P2-R17` 3트랙 병렬 착수 → `R17-G` 통합 → `rhk103/DART-` 자동 게시)
- **패키지(후보 증거 루트)**: `/workspace/downloads/d03-p2r17-g-final-integrated-20270101/`
- **실행**: 2027-01-01 12:12 ~ 12:57 KST · cleanup 완료 `12:56:30+09:00` → 매트릭스 생성 `12:58:53+09:00` (**cleanup 이후 생성**, `matrixGeneratedAfterCandidateCleanup=true`)
- **결론**: 3단위 분리 판정 **`R17-A VERIFIED` · `R17-B VERIFIED` · `R17-C VERIFIED`**, 후보 검증 `candidate VERIFIED`, `failClosed.rejected=false` · 오류 **0**. `approvalIssued=false`, `operationalCutoverReady=false`, `technicalReadiness`/`businessSafetyStatus = NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` 유지.

---

## 0. 필수 통합 검증 게이트 결과 요약

| # | 게이트 | 결과 |
|---|---|---|
| 1 | 격리 후보 트리 (`HEAD 2d06f523` + R16-G 누적 패치 + `r17a-from-r16g.patch`) | **tree `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` 일치** · 추적 1,507파일 · HEAD 대비 113파일 · R16-G 대비 **3파일**(`shared.ts`, `app.ts`, 신규 F16 시험) · **DDL 0** · 델타 패치 = 입력 `r17a-from-r16g.patch`와 바이트 동일(`925283e6…`) |
| 2 | `tsc` 4종 · 전체 `node --test` | **tsc 4종 rc 0(로그 0B)** · **231파일 1,741 tests · 1,655 PASS · 75 FAIL · 11 SKIP**(그룹 332/689/390/330) · vs R16-G **added 14 · missing 0 · failNameNew 0 · failCauseNew 0** (신규 F16 14건) |
| 3 | 골든63 `R16-G → R17-G` 직접 비교 | **63/63 문서 · changedDocs 0 · changedFields 0** · 문서 ID 집합·필드 계약 지문 동일 · 해시 결박 OK |
| 4 | 실 PG 18.7(55485) DB54 51파일 · HTTP 11세트 | DB54 **51파일 372/319/52/1** · 배치 20/23/8 · vs R16-G 서명 **strict 52/52 · changedSignatures []** · 예외 **`EXPIRED_NOT_INHERITED`** · HTTP **11세트 × post/fs = 22파일 전건 rc 0** · r17a **missingFieldCount 0** · **FIN-H27 wall 75.7ms ≥ max 74.4ms** · F16-15 wall 73.07 ≥ max 71.65 |
| 5 | R17-G 트리 위 `r17b-1` (`92a1ee18…`) | **RB-01~192 = 193/193 post·fs 각각** · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false 유지 · tablesAfterReset 45 · leftover `[]`) |
| 6 | Chromium 3종 화면 실측 | **r6b 15/15 · history 25/25 · identity 20/20** · consoleErrors 전건 `[]` · 대표 스크린샷 `/workspace/downloads/d03-r17g-admin-final.png`(sha `832823078d3425e7…`) |
| 7 | R17-C 게이트 평가기 | **FULL 39/39** · **GT-01~66 66/66(82 subcase)** · **CG-01~60 60/60** · **`allPass` 키 0건** · 관측 계약 재고정 후 **324/324 요구 + 40/40 관계, 누락 0** · **FINAL-GATE-MATRIX.json 3단위 분리 상태 출력** |
| 8 | 무결성·정리 | `SHA256SUMS.txt` 전수 OK · 민감정보 스캔 **`PASS_0_HITS`** · **PG 55485 FREE** · `/workspace/dart` 무변경 · **임시 후보 트리 삭제 후 매트릭스 생성** |

---

## 1. 절대 경계 준수

| 항목 | 결과 |
|---|---|
| `/workspace/dart` (제품 저장소) | **무변경** — HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md`, `?? reports/` (전후 동일) |
| `rhk103/dart` 쓰기 · `IAAS` 접촉 · 운영 DB · 외부 GitHub 푸시 | 0건 |
| 동결 `R10-G` (`/workspace/downloads/d03-p2r10-g-final-integrated-20261230`) | tree digest **`bd5f115a2c04959c94d77bc090de855ad8007764e508bf79011753795d1f4393`** · 1,676파일 재확인(무수정) |
| 입력 패키지 `R16-G`·`R17-A`·`R17-B`·`R17-C` | 읽기 전용(무수정, `results/boundary-check.json` 의 패키지 tree digest 기록) |
| 격리 PostgreSQL | **`18.7-1.pgdg13+5`** · `127.0.0.1:55485` 전용 · role/db `r17g_test`(45테이블) — 종료 후 **FREE**, `postmaster.pid` 없음 |
| 임시 트리 `/workspace/.tmp/d03_r17g` | **삭제 완료**(`results/cleanup.json`, `tmpTreeRemoved=true`) |

---

## 2. 격리 통합 트리와 패치

- 기준선: `HEAD 2d06f523…`(tree `95eee996…`, 1,440파일) + `cumulative-r16-from-head.patch`(R16-G 패키지, `2bdcb5d5…`, 111파일 → tree `64f14524…`) + `r17a-from-r16g.patch`(`925283e6…`, 3파일) → **후보 tree `d98fa61f…`** (1,507파일).
- 생성 패치(패키지 루트):
  - `r17-delta-from-r16g.patch` — 76,435 B · sha256 **`925283e6…`**(입력 R17-A 패치와 바이트 동일)
  - `cumulative-r17-from-head.patch` — 2,588,337 B · sha256 **`48682700…`** · 113파일
- `results/patch-verification.json` (`d03-r17g-patch-verification-v1`, sha `c6fba02e…`):
  - `isolatedCandidate.tree = d98fa61f…` · `shared.ts` `2cd67bce…` · `app.ts` `a56e5518…` · F16 시험 `e41445e9…`
  - clean apply: `cumulative-r16` on HEAD → tree `64f14524…` ✓ · `cumulative-r17` on HEAD → `d98fa61f…` ✓ · `r17-delta` on R16-G → `d98fa61f…` ✓ · `r17b-from-r16b.patch` on `r16b-1` baseline → sha **`92a1ee18…`** ✓
  - `productTrackedDeltaFiles` = 3 (r17a) — `guard`(저장소 밖 운영 도구 1) · R17-C 게이트 스크립트 7 은 제품 델타와 분리 기록

## 3. 빌드·지문

- **tsc 4종 rc 0** (root-build · root-noemit · api-noemit · admin-noemit, 로그 0B; `results/tsc-summary.json`)
- api build rc 0 → dist 194파일 · admin vite build rc 0 → dist/public 104파일(스탬프 `version=20270101-1242 commit=d563cd8`)
- 지문(`results/fingerprint-timeline.jsonl`, 1,805줄 = 소스 1,507 + api 194 + admin 104):
  - first `4b7218e63e203adf…` (capturedAt 12:15:51) — 전체 node 시험 시작(12:16:01) 전에 선동결
  - final `af01373396ab7fa0…` (clean rebuild 후 12:42:xx) — 차이는 api dist 빌드 스탬프 3파일뿐
  - 소스 manifest `f50f270a…` first=final 동일 · admin manifest `48f0ac02…` 동일
- clean 재빌드 2회 rc 0(194/104) — 클린 재빌드·최종 지문 후 `fs` 페이즈(HTTP·RB) 실행

## 4. 전수 검증 결과

### 4.1 전체 `node --test` (231파일 · 4분할, `--test-force-exit` 미사용)
- **1,741 tests · 1,655 PASS · 75 FAIL · 11 SKIP** (그룹 332/689/390/330; raw TAP footer 재계산 일치)
- vs R16-G(`results/full-node-test-compare-vs-r16g.json`, `d03-r14c-full-node-test-compare-v1`): **added 14(OTHER 14 = F16) · missing 0 · failNameNew 0 · failCauseNew 0 · footerConsistent true** — 기존 실패 75건은 R16-G와 동일
- `results/force-exit-registry-check.json`: `ok=true` · testFilesOnDisk 231 = metaSum 231 · 1,741/1,655/75/11 summary 일치

### 4.2 지정 회귀 32종 (`results/designated-regressions.json`, raw TAP 로그 전건 대조)
- **신규 `d03-r17a-financial-arithmetic-cost-identity` 14/14** · `d03-r16a-maximum-budget-exactness` 13/13 · `d03-r15a` 18/18 · `d03-r14a` 20/20 · `d03-r13a` 22/22 · `d03-r12a` 19/19 · `d03-r11a-*`(9·10·7·20) · `d03-r10a/b`(10·10) · `r9a…r2a` · `p2a` 18 · `p2c` 36 · `p1d` 14 · `r1b-*` · `dart-golden` 1/1 · `parser-root-cause` 17/17 — 전건 PASS
- 기존 실패 5파일(`parse-golden-corpus` 3/4 · `r5c-history-restore` 7/11 · `r6c-history-trust` 11/14 · `r7c-history-attribution` 3/8 · `r8c-restore-attribution` 7/11)은 R16-G와 동일(신규 실패 0)

### 4.3 골든63 (`results/golden63-compare-r16g-to-r17g.json`, sha `71ca05f3…`)
- 기준선 `golden63-r16g.json` sha `7696863f…` → 현재 `golden63-r17g.json` sha `02534ba7…`
- **63/63 문서 · changedDocs 0 · changedFields 0 · extra 0 · missing 0** · 문서 ID 집합·필드 계약 지문 동일

### 4.4 실 PG 18.7(55485) DB54 51파일
- **372 tests · 319 PASS · 52 FAIL · 1 SKIP** — 배치1 20파일(144/144) · 배치2 23파일(182/132/50) · 배치3 8파일(46/43/2/1) · `dart-template.test.mjs` 72/72 · 실패 파일 11개(99 tests · 47 pass · 52 fail) · 서버 로그 57014/deadlock **0**
- vs R16-G 서명 비교(`results/db54-failure-signatures-vs-r16g.json`): `newOnlyNames []` · `resolvedNames []` · **strict 52/52 · dateNormalized 52/52 · `changedSignatures []`**
- **DB54 예외 미승계**(`results/db54-signature-transient-confirmation.json`, sha `e4b3fa52…`): 전이 실패 1건의 서명이 R17-G 배치 = R17-G 단독 재실행 = R16-G baseline = R15-G baseline = R13-G baseline (**`3c813bee…`**) 로 동일, 역사 R14-G baseline 만 상이(`5fd1dcdb…`) → **`exceptionRequiredForR17G=false` · `exceptionStatus=EXPIRED_NOT_INHERITED`**

### 4.5 HTTP 11세트 (실 PG 55485, post = first-frozen dist · fs = final clean rebuild dist)
- **11세트 × 2페이즈 = 22파일 전건 rc 0**:

| 세트 | 케이스 | checks | 결과 | 비고 |
|---|---:|---:|---|---|
| **r17a**(신규) | 12/12 | 27/27 | rc 0 | FIN-H21~H26·H25B·F16-14·17·18·15·16 · **`missingFieldCount 0`** |
| r16a | 7/7 | 19 | rc 0 | FIN-H21~H27 · **FIN-H27 wall 75.7ms ≥ max 74.4ms** |
| r16a-budget3 | 1/1 | 3 | rc 0 | FIN-H28 |
| r16a-budget4 | 2/2 | 3 | rc 0 | FIN-H29·H30 |
| r15a | 6/6 | 15 | rc 0 | FIN-H11~H16 |
| r14a default | 4/4 | 12 | rc 0 | FIN-H06/07/08/10 |
| r14a budget3 | 1/1 | 4 | rc 0 | FIN-H09 |
| r13a | 14/14 | 26 | rc 0 | PB-X01~X08 · FIN-H01~H05 |
| r12a | 17/17 | 37 | rc 0 | ZK-H·HB-X |
| r11a | 9/9 | 19 | rc 0 | ZJ·OW·HB |
| d10b | 18/18 | 41 | rc 0 | R10B-01~18 |

- **HTTP 고정 단언 계약 v1 재고정**(`results/r17g-http-assertion-contract.json`, sha `2d64164e…` · 델타 `results/r17g-http-contract-delta-vs-r17c.json`, sha `5c32f25f…`):
  - 기존 10세트 **3,348 필드 단언 전건 검증(3,348/3,348, 실패 0)** · PAIR_SHA256 **36/36**(before==after + 이번 라운드 pin 일치)
  - **정직 재고정 13건**: ① `searchSteps`(측정 계측값) 12건 — R17-A EXT-R16-02 비용 차감 강화로 증가(`R10B-01 6→7`, `R10B-02 8→10`, `R10B-05 41→65`, `R10B-06 5→7`, `R10B-07 12→14`, `R10B-08 7→9`, `OW-H01 7→9`, `OW-H04 3→4`, `R11-11H 12→14`, `ZK-H01/H02/H03 12→14`; 판정·상태·금액 필드는 전건 계약값과 동일) ② `r16a FIN-H27 C4` 검사명·detail 키 — R17-A EXT-R16-03 타이머 측정 구간 교정으로 `maxDuration`·`prepareDurations` 추가(`durations`/`statuses`/`wallMs` 단언은 동일)
  - **PAIR 기준선 pin 36건**은 라운드별 동적 상태 해시라 이번 라운드 관측 before/after 로 재고정(불변 관계·64-hex·pin 일치 3중 강제)
  - **r17a 신규 세트**(12케이스/27검사): 검사명 SHA·pass·case pass·observation/fieldsChecked 존재를 구조 단언으로 고정
- **시간 계약**(`httpTimeContract`): 22파일 `summary.startedAt ≤ finishedAt` · `durationMs`/`durations`/`wallMs` 임계값 · `max(durations) ≤ wallMs`(r16a FIN-H27 양 페이즈, r17a F16-15 양 페이즈) **위반 0** · 고정 리터럴 시간값 결박 0
- **EXT-R16-06 관측 계약 v2 재고정**(`results/r17g-http-observation-contract.json`, sha `cb9b1d3d…` · 재매핑 회계 `results/r17g-http-observation-remap.json`, sha `e9ac50ea…`):
  - R17-A가 실제로 기록한 레코드 모양은 `check.observation { status, durationMs, financial.{fields, fieldPresence}, allWarningCodes, messages.{detail,error} }` + 케이스별 타이밍/오라클 객체 — **R17-C v2 계약(구 r16a 계열 `detail` 키)과 다름**을 확인하고, 동일 시나리오(FIN-H21~H26)의 **98요구를 같은 연산자·기대값·타입으로 1:1 재매핑**
  - r17a 스위트 27검사 전체에 관측 계약(요구 162 + 관계 20, 2페이즈) → **요구 평가 324/324 · 관계 40/40 통과 · 누락 0**(`observationContractSatisfied=true`)
  - R17-A가 관측 스위트(r17a)에서 재실행하지 않은 시나리오(FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30)의 **79요구는 `NOT CAPTURED`로 공개**하며 검증 완료로 계상하지 않음(기대 완화 없음)

### 4.6 운영 가드 `r17b-1` — RB-01~192 · IS TRUE CHECK
- 가드: `scripts/rollback_guard.mjs` sha **`92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015`** (= R17-B 패키지 원본)
- **post·fs 각각 193/193** (`results/rb-*/`, `results/r7c-*`…): r7c 17 · r8c 18 · r9c 21 · r10c 18 · r11b 14 · r12b 19 · r13b 13 · r14b 26 · r15b 14 · r16b 18 · **r17b 15(RB-178~192)** — `guardSha256` 결박 · `rb-175-attempts.json` 보존 확인
- **IS TRUE CHECK 10/10** (`logs/check-truth.log`·`check-truth-fs.log`): `newAllMatch true`(10/10) · `oldAllMatch false`(레거시 1건 불일치 유지) · `null7OldAllowed true` · `null7NewAllowed false` · `restoreSelfNewAllowed false` · `tablesAfterReset 45` · `leftoverScratchTables []`

### 4.7 Chromium 관리자 화면 3종
- `r6b-admin-consistency-browser` **15/15** · `r5c-admin-browser(history)` **25/25** · `r5b-admin-identity-browser` **20/20** — consoleErrors 전건 `[]`, 비루프백 차단 8/4/12
- 대표 스크린샷: `/workspace/downloads/d03-r17g-admin-final.png` (sha `832823078d3425e794928eec79d539daa01598e604de0dd0dcfb50b1e9e215d0`, `d03-r6b-admin-02-consistent-saved.png`)

### 4.8 변이 시험 (트랙 패키지 산출물 읽기 전용 인용)
- **R17-A `mutations-r17a.json`**: **7/7 KILLED** · survived `[]` (MUT-R16A-15 해소 포함)
- **R17-B `mutations-r17b/summary.json`**: **20/20 KILLED** · survived `[]`

### 4.9 R17-C 게이트 평가기 (동결 R10-G 기준선, 후보 스테이지 R17)
- **`gate_evaluator_r17.py`** (sha `df4b9792…`) FULL — **39/39 통과** (`results/r17g-full-evaluation.json`, sha `42a2bb4b…`): `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `failedGates=[]` · `overallState=EVIDENCE_CONDITIONS_MET` · 상태분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `evaluatedBaseline` R10-G tree `bd5f115a…` · 1,676파일 · `evaluatorSha256=df4b9792…`
- **GT 자체시험** (`gt_self_test_r17.py`, runner sha `d6fbb49b…`, contract sha `114f9b64…`): **GT-01~66 66/66 DETECTED · 82 subcase** (16·16·14·7·7·6묶음; 18+28+16+7+7+6) · 6묶음 전건 `realEvidenceUnchanged=true` · `literalPassPatternMatches` 0 · behaviorAssurance 불리언 전건 true · cleanControl·orderAgnosticControl 통과
- **CG-01~60 자기시험**(R17-C 패키지 원본 스크립트를 읽기 전용 재실행, 출력만 이 패키지로 리다이렉트 — `results/cg-selftest-r17c-rerun.json`, sha `350ad7c5…`): **60/60 계약 충족** · detected 58 · **CG-23 EVALUATOR_ERROR 1** · **CG-24 WRONG_TARGET_NOT_COUNTED 1** · `allPassed=true` · `baselineCleanAccepted=true` · `baselineVerdictUnchanged=true` · `originalInputUnchanged=true` · `candidateEvidenceUnchanged=true`
- 대응표 `results/assertion_field_mapping_r17.json`(R17-C 원본 무수정, sha `3a358e84…`): 179검사 · `conditionsUnmapped 0` · v2 요구 177 · R17-C 스크립트 6종 sha 전건 원본과 동일

### 4.10 `FINAL-GATE-MATRIX.json` (루트 = `results/final-gate-matrix-r17g.json`)
- sha **`678413e17fd1719aa28d429e41b0848e1a6a39398a40ac3d4d9f5f7634af9e64`** · schema `d03-r17g-final-gate-matrix-v1` · generatedAt `2027-01-01T12:58:53+09:00` (cleanup `12:56:30` 이후)
- **3단위 분리 상태**: `unitStates = { "R17-A": VERIFIED, "R17-B": VERIFIED, "R17-C": VERIFIED }` · `currentCandidateVerification = VERIFIED`
- `failClosed.rejected=false` · 오류 0 · `matrixGeneratedAfterCandidateCleanup=true` · evidenceInputs 1,345건
- **`allPass` 키 0건**: 매트릭스·평가 결과·CG·GT 6묶음·하위 검사 JSON 재귀 스캔 0 (`results/allpass-absence-r17g.json`, sha `ea8d006a…`, `NO_ALLPASS_KEY`)
- 포함 블록: `r17gateUnit`(FULL·GT·CG·매핑·입력 파일 sha) · `r17aUnit`(patch·tsc·fingerprints·fullNode·designated·golden63·db54·httpAssertionContract·httpTimeContract·httpObservationContract·mutations) · `r17bUnit`(guard·RB 11 suites×2페이즈·IS TRUE) · `candidateChecks`(browser·boundaryCheck·cleanup·evidenceConfirmation·timeline) · `disclosures` 6건

### 4.11 자원·경계·정리
- `results/resource-accounting-pre-cleanup.json`: 정리 전 단일 관측 — components(dart·pgsetup·pgdata·results·logs·scripts·dist-first-frozen·verify·run) 합계 기록
- `results/boundary-check.json`(sha `d184036b…`): 입력 13종 sha 일치 · `/workspace/dart` 무변경 · 동결 R10-G `bd5f115a…`/1,676파일 · PG 55485 FREE · `allPass` 대신 `checksAllPass=true`
- `results/cleanup.json`(sha `f3e1f942…`): 임시 트리·PG 샌드박스·stage symlink 삭제, `tmpTreeRemoved=true`, `pgPortFree=true`, `postmasterPidExists=false`, `productRepoUnchanged=true`, `completedAt=2027-01-01T12:56:30+09:00`
- 민감정보 스캔 `results/sensitive-scan-r17g.json`(sha `05dbb67f…`): 1,352파일 · **`PASS_0_HITS`** — 화이트리스트: 저장소 공용 시험용 더미 상수(`dart-test-session-secret` 등)·`r6b-browser-token`) 와 제품 시험 픽스처의 루프백 더미 DB URL(`postgres://golden:golden@127.0.0.1:5432/golden` 등, 사용자명=비밀번호) 만 예외. PG 실제 비밀번호·토큰 히트 0

---

## 5. 산출물 구조

```
d03-p2r17-g-final-integrated-20270101/
├─ 00-R17G-INTEGRATED-REPORT.md      (이 문서)
├─ FINAL-GATE-MATRIX.json            (= results/final-gate-matrix-r17g.json)
├─ SHA256SUMS.txt                    (자기 제외 전 파일)
├─ r17-delta-from-r16g.patch · cumulative-r17-from-head.patch
├─ logs/    (tsc 4종 · build · full-node group 4종 · designated 32 · DB54 batch 3 · HTTP 22 · RB 22 · browser 3 · gt · cg · check-truth 2 등 126파일)
├─ results/ (http 계약 3종+remap · r17g-full-evaluation · gt 6묶음 · cg 2종 · db54 4종 · golden63 2종 · full-node 2종 ·
│            designated/force-exit/tsc/patch-verification/fingerprint 4종 ×2 · boundary/cleanup/resource · sensitive-scan · allpass-absence ·
│            HTTP 11세트×2 · RB 22폴더 · browser 3폴더 · DB54 원본 로그 51파일 등 96항목)
└─ scripts/ (make_final_gate_matrix_r17g.py[통합 빌더] · gate_evaluator_r17.py · gt_self_test_r17.py ·
             r17c_gate_unit_make_final_gate_matrix_r17g.py[R17-C 원본] · gen_r17g_contracts.py · r17g_http_eval.py ·
             gen_r17_observation_contract.py · build_assertion_field_mapping_r17.py · extract_js_assertions.py ·
             rollback_guard.mjs[r17b-1] · RB 하네스 11종 · HTTP 검증 11종 · 러너 · boundary/cleanup/scan/allpass 스크립트 등 108파일)
```

- 매트릭스 빌더 `scripts/make_final_gate_matrix_r17g.py` sha **`a127045e8e16f719efcfa608d709e399e8c0cfff617469eb173a0444ee8e5382`**
- `FINAL-GATE-MATRIX.json` 과 `results/final-gate-matrix-r17g.json` 은 동일 파일(sha `678413e1…`)

## 6. 투명 고지 (disclosures)

1. **통합 매트릭스 빌더**: R17-G 매트릭스는 R16-G 통합 빌더와 R17-C 게이트 단위 빌더를 승계해 이번 라운드 증거용으로 새로 작성한 `scripts/make_final_gate_matrix_r17g.py` 가 생성했다. R17-C 게이트 단위의 음성 대조군 **CG-01~60 은 R17-C 패키지 원본 스크립트를 읽기 전용으로 다시 실행**(출력만 이 패키지로 리다이렉트)해 60/60 을 재확인한 것이다.
2. **EXT-R16-06 관측 계약 재고정(기대 완화 없음)**: R17-A는 새 관측 스위트 `r17a`에서 관측 원본을 `check.observation` 모양으로 기록했고, 구 `r16a` 계열은 legacy `detail` 만 남겼다. R17-C v2 계약 177요구 중 같은 시나리오(FIN-H21~H26) **98요구를 동일 연산자·기대값·타입으로 1:1 재매핑**했고, R17-A가 재실행하지 않은 시나리오(FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30)의 **79요구는 NOT CAPTURED 로 공개**하며 검증 완료로 계상하지 않았다. r17a 27검사에는 레코드 모양에 맞는 관측 계약(요구 162·관계 20)을 새로 고정해 2페이즈 전건 검증(324/324 · 40/40)했다.
3. **HTTP v1 계약 델타 13건**: ① `searchSteps` 12건은 측정 계측값으로, R17-A EXT-R16-02 비용 차감 강화를 반영한 R17-G 실측값으로 재고정(판정·상태·금액·비율 값은 계약과 동일). ② `r16a FIN-H27 C4` 는 R17-A 타이머 측정 구간 교정으로 검사명·detail 키(`maxDuration`,`prepareDurations`)가 바뀌어 재고정. ③ PAIR 기준선 pin 36건은 라운드별 동적 상태 해시로 이번 라운드 관측값에 재고정.
4. **변이 시험 재주입 없음**: R17-A 7/7·R17-B 20/20 변이 요약은 해당 트랙 패키지 산출물을 읽기 전용으로 인용(sha·killed/survived 확인)했으며 R17-G에서 변이를 다시 주입하지 않았다.
5. **DB54 예외 미승계**: R14-G 배치 한정 예외는 만료(`EXPIRED_NOT_INHERITED`)이며 R17-G 라운드는 자체 원본 로그에서 서명을 재도출했다(배치·단독 재실행·R16-G/R15-G/R13-G 동일, R14-G 역사만 상이). vs R16-G 서명은 strict 52/52 일치.
6. **기존 실패 75건·지정 회귀 기존 실패 5파일**은 R16-G와 동일하며 신규 실패 0건이다.
7. **민감정보 스캔 화이트리스트**: 저장소 공용 시험 더미 상수와 제품 시험 픽스처의 루프백 더미 DB URL 만 예외로 명시했고 실제 생성 PG 비밀번호(32 hex)·토큰 히트는 0건이다. `logs/*/postgres-server.log` 는 비밀번호 redact 상태로만 포함된다.
8. **판정 권한**: 본 보고는 R17-G 통합 트랙 산출이며 제품 병합·운영 적용·승인 선언이 아니다. `approvalIssued=false`·`operationalCutoverReady=false` 유지.

## 7. 게시 안내 (메인 에이전트용 — `rhk103/DART-`)

- 게시: 감사자료 전용 `rhk103/DART-` 에 **신규 폴더 `d03-p2r17-g-final-integrated-20270101/`** 로 **푼 폴더 원본 그대로**(ZIP 금지) — `00-R17G-INTEGRATED-REPORT.md` · `FINAL-GATE-MATRIX.json` · `SHA256SUMS.txt` · `results/` · `scripts/` · `logs/` · 패치 2개 포함 전체.
- `scripts/__pycache__` 없음(전 실행 `python3 -B`). 대표 PNG 는 패키지 밖 `/workspace/downloads/d03-r17g-admin-final.png`.
- 게시 후 `sha256sum -c SHA256SUMS.txt` 전수 OK 및 건수 확인.
- **R16-G(v8.47) 대비 변화 요약(함께 고지)**: 제품 후보 `shared.ts`·`app.ts`·신규 F16 시험(`r17a-from-r16g.patch` `925283e6…`, tree `d98fa61f…`) · 전체 node 1,727→**1,741**(+14 F16) · 지정 회귀 31→**32파일** · HTTP 10→**11세트**(r17a 신규 12케이스 27checks, 관측 누락 0) · DB54 372/319/52/1 동일·예외 미승계 · RB 178→**193**(r17b-1 `92a1ee18…`, RB-178~192 신규) · 게이트 FULL 39/39·GT 66/66·CG 60/60 · 골든 기준선 R16-G · 매트릭스 단위 R17-A/B/C 모두 VERIFIED.

---
*생성: 2027-01-01 KST · 담당 `D-03 P2-R17-G`(subagent) · 매트릭스 generatedAt `2027-01-01T12:58:53+09:00` · cleanup `2027-01-01T12:56:30+09:00` · `SHA256SUMS.txt` 1,352파일*
