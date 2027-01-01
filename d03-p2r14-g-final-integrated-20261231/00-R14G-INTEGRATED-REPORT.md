# 🧩 D-03 P2-R14-G — 최종 통합·3단위 (`R14-A` · `R14-B` · `R14-C`) 검증 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R14-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r13-from-head.patch`(108파일, `d8b291d0…`) = R13-G 기준선(후보 commit `ae8cac8f…`, tree `56ebff83…`) 위에 **`R14-A`(`r14a-from-r13g.patch` 2파일)** 를 격리 트리 `/workspace/.tmp/d03_r14g/dart`에 **파일 겹침 0**으로 통합하고, **`R14-B`(`scripts/rollback_guard.mjs` `r14b-1`, 저장소 밖 운영 도구)** · **`R14-C`(게이트 판정기 `gate_evaluator_r14.py` · 자체시험 `gt_self_test_r14.py` · 매트릭스 빌더 `make_final_gate_matrix_r14g.py` · 비교기 `cmp_full_tests_r14g.py`)** 를 같은 산출물에 묶어 **EXT-R8-15 선동결 지문 first/final → 전체 `node --test`(228파일) → 골든63 → 지정 회귀 → 실 PG18.7(`127.0.0.1:55476`) DB54 51파일 3배치 → HTTP 회귀 6종 → 최종 R14-G v3 트리 위 `r14b-1` 가드 RB-01~145(146/146)·IS TRUE CHECK 10/10 → Chromium 관리자 종단 3종 → 신규 변이 32건 → 클린 재빌드·final 지문 → R14-C 판정기 FULL(동결 R10-G 증거 루트 G01~G39) + `GT-01~60` 재실행 + `CG-01~12` 자기시험 → 정리(cleanup) 후 `FINAL-GATE-MATRIX.json` 생성** 검증을 완결했다.
- 입력 3트랙(읽기 전용 무수정, `SHA256SUMS` 각 `115/115` · `202/202` · `25/25` OK):
  - `R14-A` `PRODUCT-FINANCIAL` — `r14a-from-r13g.patch` 2파일 69,445 B `b18c827f85c66936072ba25f2ec0418fe2c70cb199bdee06d3a8227aaef6df9c` · 신규 시험 `d03-r14a-ownership-cover-exactness.test.mjs` `2d81551c4d43d7df6749e8be9ec3777c2d07718842291386cded26994193f04f` · `r14a_verify.mjs` `bcac0183…` · 후보 tree `617ef63cf2da6d909499b2fbf69972ede0333996`
  - `R14-B` `OPERATIONAL-CUTOVER` — `rollback_guard.mjs` `r14b-1` `c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00` (기준선 `r13b-1` `49eeea79…`) · `r14b-from-r13b.patch` `d27bc463…` · `r14b_rb_verify.mjs` `b5b954ec…`
  - `R14-C` `EVIDENCE-ASSURANCE` — `gate_evaluator_r14.py` `d91e167e85627e7231e81bcb9ba87e29fa18d0687f05b844d7b7ae14d3ba774c` · `gt_self_test_r14.py` `27d6221d5559f527c6070ac45e7ba2226788bb624eed3e89aae0fb780cf0939e` · `make_final_gate_matrix_r14g.py`(입력) `c9fb496b…` · `cmp_full_tests_r14g.py` `158a94b1…`
  - 기준선 `R13-G` 누적 패치 `d8b291d0…` (tree `56ebff83…`) · `golden63-r13g.json` `7de6baac…` · 감사 원문 v8.44 `e9bb6190…` · 동결 `R10-G` 증거 루트 tree digest `bd5f115a…`(1,676파일), `gate-contract.json` `114f9b64…`, `evidenceCommit 6214bcf5…`
- 산출물: `/workspace/downloads/d03-p2r14-g-final-integrated-20261231/` — 본 보고서, `FINAL-GATE-MATRIX.json`(3단위 분리 상태 + 게이트 평가 + 기준선/후보 분리), `r14-delta-from-r13g.patch`(2파일 · 69,445 B · `b18c827f…`), `cumulative-r14-from-head.patch`(109파일 · 2,426,057 B · `22a83d45…`), `results/`·`logs/`·`scripts/`, `SHA256SUMS.txt`(자기 제외, 전수 OK)
- 대표 스크린샷: `/workspace/downloads/d03-r14g-admin-final.png` — sha256 `3fe76dd2ac4fc639f184be2a9641ac70c2176dbb13e807571b7a0b5ec5fcace6` (= `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55476`**, role/db `r14g_test`, 45테이블, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r14g`(완료 후 삭제·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(제품 HEAD `git archive`, tree `95eee996…`, 1,440) → `r13g`(`cumulative-r13-from-head.patch`, 108파일, 1,503, tree `56ebff83…`) → `r14g`(`r14a-from-r13g.patch`, 2파일: 수정 1 + 신규 시험 1, **1,504 추적파일**). 격리 후보 commit `f7c4c92e92a48bce237f3b727231ec130bafdea4`, tree **`617ef63cf2da6d909499b2fbf69972ede0333996`**(= R14-A 후보 tree와 일치). HEAD 대비 **109파일**(108 + 신규 시험 1), R13-G 대비 delta **2파일**, DDL/SQL 변경 **0**, **3단위 파일 겹침 0**(R14-A 2 · R14-B guard 1(저장소 밖) · R14-C 스크립트 4(저장소 밖)) |
| 산출 패치 | `r14-delta-from-r13g.patch` 2파일 · 69,445 B · `b18c827f…`(= 입력 `r14a-from-r13g.patch`와 바이트 동일) · `cumulative-r14-from-head.patch` 109파일 · 2,426,057 B · `22a83d450d3a5e19be7547a7df6295eaf2c928935c5edb34d214d76f9b1520c9`. 깨끗한 r13g에 delta 적용 tree = 깨끗한 HEAD에 cumulative 적용 tree = 후보 tree `617ef63c…` (diff 0). r13b-1 가드에 `r14b-from-r13b.patch` 적용 sha = `c2a71b79…` (`results/patch-verification.json` allPass true) |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api 빌드 rc 0 **194파일** (`version=20261231-1855 commit=f7c4c92 buildTime=2026-12-31T18:55:44+09:00`; 원복 뒤 클린 19:29:17 / 19:29:19) · admin `vite build` rc 0 **104파일** |
| 지문 4값 (EXT-R8-15) | 1,802파일(소스 **1,504** + api 194 + admin 104). **first raw `d08e23e178e13ac72920de51c9977951bf4196d0f0e85b715c4bf3779aff3143`**(18:56:01, 빌드 직후 선동결 · 18:56:07 읽기전용 동결) · final raw `1c042d71043af253e04e74cd22e61a2ff95d26eb5314c596e11d2c9326537b2b` · **스탬프 정규화 `d08e23e1…` = first raw (194/194)** · 경로+스탬프 `fe1fd30f2aed341265ddc9cb5595fea9643806cbcb0aec57ee2bd624ac39f6c3`(경로 의존 api 58 · admin 0) · `manifest-contract-check.json` allPass true (4종 1,802줄) · 동결 사본 api 194/admin 104 무변경(`first-frozen-integrity.json`) |
| 전체 `node --test` | 4분할(**228파일**) **1,696 · 1,610 PASS · 75 FAIL · 11 SKIP**(326: 306/20/0 · 651: 609/33/9 · 389: 376/11/2 · 330: 319/11/0). R13-G(227파일 1,676/1,590/75/11) 대비 추가 **20**(R14-A 신규 시험 F13 20건 전부 PASS)·누락 0. **신규 실패 0건** · 해소 0. `cmp_full_tests_r14g.py` 동적 비교: baselineId `R13-G` · candidateId `R14-G` · comparisonTarget `vs-r13g` · `failNameNew 0` · `failCauseNew 0` · `addedClassification {FIN 0, PB 0, OTHER 20}` · 로그 8개 SHA-256 기록·대조 OK. `--test-force-exit` 미사용, registry ok=true(228=228) |
| 골든63 | vs R13-G `changedDocs 0 · changedFields 0` (`results/golden63-compare.json`) |
| 지정 회귀(단위 29종) | **R14-A 신규 20/20** · R13-A 신규 22/22 · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 기존 의도적 v3 전환 그대로) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 배치 20/23/8 (144/144/0 · 182/132/50 · 46/43/2/1), 요약 tag **db54-batch1/2/3 고유**(`tagMismatch []` · `duplicateRawTags []`, EXT-R13-M02 교정) · 실패 이름 R13-G와 **52/52 동일**(신규 0·해소 0) · 날짜정규화·strict 서명 **51/52 동일** + 1건은 기존 실패의 비결정적 상세 차이로 단독 재실행에서 baseline 상세 재현(`results/db54-signature-transient-confirmation.json`) · 타이머 unref **70줄**(42+28, 3배치 범위) · **D-045 6/6 첫 시도 PASS** |
| R14-A 표적 | 단위 **신규 20/20** · HTTP `r14a_verify` **default 4/4 (12/12 checks)** · **budget3 1/1 (4/4)** · `r13a_verify` **14/14 (26/26)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최초·최종 클린 재빌드 뒤 모두 동일(`r14a-fs` 4/4·`r14a-budget3-fs` 1/1·`r13a-fs` 14/14·`r12a-fs` 17/17·`r11a-fs` 9/9·`d10b-fs` 18/18) |
| R14-B 표적 | 최종 R14-G v3 통합 트리에서 **RB-120~145 26/26** · RB-107~119 13/13 · RB-88~106 19/19 · RB-74~87 14/14 · RB-01~73 74/74 = **RB-01~145 146/146 PASS** (최종 클린 재빌드 뒤 146/146 재확인) · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false · tablesAfterReset 45 · leftover []) · 가드 `r14b-1` `c2a71b79…` · `operationalCutoverReady=false` |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 8/4/12건 · 대표 `d03-r14g-admin-final.png` (identity 하네스는 R11-G 금액 조정본 그대로 — §10) |
| 신규 변이 32건 | **R14-A 15/15 KILLED**(survived 0 · restoredIdentical true · shared.ts `82da90bb…` · cleanRebuildRc 0; 첫 시도에서 HTTP 변이 3건이 하네스 파일명 불일치로 미실행 → 적응 runner 배치 후 재실행 15/15) + **R14-B 17/17 KILLED**(survived [] · restoredIdentical true, 원본=`c2a71b79…`; 동등 변이 3종 EQ-01~03 생존 공개) = **32/32 KILLED**, 전건 원복 |
| R14-C 판정기·GT | `gate_evaluator_r14.py` FULL(동결 R10-G 루트, G01~G39) **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · 상태 분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `failedGatesContract.valid=true` · **`GT-01~60 60/60 DETECTED (76 subcase)`** 패키지에서 재실행 · behaviorAssurance 30개 불리언 true + `literalPassPatternMatches 0` · `evaluatedBaseline` = `R10-G-FROZEN-EVIDENCE-20261230` / `currentCandidateEvaluation.status` = `NOT_ASSESSED_BY_BASELINE_EVALUATOR` |
| `FINAL-GATE-MATRIX.json` | 3단위 분리 상태: **R14-A `VERIFIED` · R14-B `VERIFIED` · R14-C `EVIDENCE_CONDITIONS_MET`** + `currentR14CandidateVerification.verificationState=VERIFIED` · `CG-01~12 12/12 DETECTED`(clean baseline accepted) · DB54 3배치 로그 100% 동적 파싱(관측값 = 로그 합산, 계약 상수와 별도 블록) · `allPass` 키 중첩까지 0건 · `approvalIssued=false` · `operationalCutoverReady=false` · `matrixGeneratedAfterCandidateCleanup=true`(매트릭스 19:43:53 > cleanup 19:42:28, EXT-R13-M06) · `failClosed.errors []` |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 14종 sha 일치 · 동결 28폴더·**12,929줄** `sha256sum -c` FAILED 0 · PG 종료 · **55476 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r14g` 삭제 완료 |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` (tree `95eee996…`, commit `f27af7ee…`) | 1,440 |
| 1 | `r13g` | `cumulative-r13-from-head.patch` (`d8b291d0…`, 108파일) · tree `56ebff83…` (commit `76e5d3fe…`) | 1,503 |
| 2 | `r14g` | `r14a-from-r13g.patch` (`b18c827f…`, 2파일: `routes/admin/shared.ts` 수정 + 신규 시험 1) · tree `617ef63c…` (commit `f7c4c92e…`) | **1,504** |
| 3 | `r14b(ops)` | `r14b-from-r13b.patch` on `r13b-1` guard → `r14b-1` `c2a71b79…` (저장소 밖 운영 도구) | — |
| 4 | `r14c(scripts)` | `gate_evaluator_r14.py` · `gt_self_test_r14.py` · `make_final_gate_matrix_r14g.py` · `cmp_full_tests_r14g.py` (운영 평가지) | — |

- R14-A delta 2파일: `artifacts/api-server/src/routes/admin/shared.ts`(수정) + `artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs`(신규). HEAD 대비 109 = R13-G 108 + 신규 시험 1.
- **3단위 파일 겹침 0**: R14-A 2파일 ∩ R14-B 0 ∩ R14-C 0 (R14-B·R14-C 는 저장소 추적 파일 밖).
- 산출 패치 검증(`results/patch-verification.json` allPass true): 깨끗한 HEAD + cumulative → tree `617ef63c…` ; 깨끗한 r13g + delta → tree `617ef63c…` ; r13b-1 가드 + r14b patch → `c2a71b79…` ; 제품 repo head/tree 무변경. `r14-delta-from-r13g.patch`는 입력 `r14a-from-r13g.patch`와 바이트 동일.

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B(`results/tsc-summary.json`), api 최초 빌드 194파일·admin 104파일(`results/build-summary.json`).
- 지문 4값(`results/fingerprint-separation.json`): raw first `d08e23e1…`, raw final `1c042d71…`, 스탬프 정규화 `d08e23e1…`(= first raw, 194/194), 경로+스탬프 `fe1fd30f…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,802줄(소스 1,504 + api 194 + admin 104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**(`results/execution-timeline.jsonl`): 시작 18:54:07 → tsc 18:55:44 → 최초 api 빌드 18:55:46 → admin 빌드 18:55:56 → **first 지문 18:56:01 → first dist 동결 18:56:07 → 전체 node test 시작 18:56:11** → 골든63 19:00:31 → 지정 단위 19:03:52 → DB54 19:08:21 / 19:12:34 / 19:14:35 → Chromium 19:20:44 / 19:22:16 / 19:23:48 → 변이 19:25:12(R14-A) / 19:28:26(R14-B) → 클린 재빌드 19:29:19 / 19:29:23 → **final 지문 19:29:28** → 최종 unit sanity 19:31:43 → 경계 19:36:08 → 자원 실측 19:36:44 → 정리 19:42:28 → **매트릭스 생성 19:43:53**.

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 228파일: **1,696 · 1,610P · 75F · 11S**. 그룹별 326(306/20/0), 651(609/33/9), 389(376/11/2), 330(319/11/0). R13-G 대비 **추가 20건은 R14-A 신규 시험 F13- 20건 전부 PASS**(`results/full-node-test-compare-vs-r13g.json` `addedNames` 20 · `addedClassification {FIN 0, PB 0, OTHER 20}` — R14-C 동적 비교기는 FIN-/PB- 접두만 분류하므로 F13- 은 OTHER로 집계되고, 매트릭스가 `addedNames` 전원이 `F13-` 접두임을 별도 강제) · 신규 실패 0 · 기존 실패 해소 0 · 누락 0. 그룹 경계 이동으로 기존 실패 1건(`test/document-source.test.mjs`)이 group1→group2로 이동(총계·이름 집합 불변). `--test-force-exit` 미사용 · registry ok=true(228=228) · 취약 파일 선언 시험 누락 0(`results/force-exit-registry-check.json`).
- **골든63**: R13-G 기준 대비 `changedDocs 0 · changedFields 0`.
- 지정 29시험 + 최종 unit sanity 28시험(`results/final-unit-sanity.json`) 재실행 — 전건 예상 상태(§0). 최종 unit sanity 는 parse-golden-corpus(138s)를 제외한 목록(최종 클린 빌드 뒤 재확인).

## 4. 실 PG18.7(127.0.0.1:55476) DB54 51파일 (3배치 20/23/8, 타이머 unref 하네스)

- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0** (배치 시간 247.2s / 243.1s / 110.2s).
- 배치 식별자(EXT-R13-M02): 이번 실행은 배치별 `--tag db54-batch1/2/3` 로 분리 실행해 요약 tag 가 **고유**(`tagMismatch []` · `duplicateRawTags []`). `batchServerLog` 3종 `postgres-server-batch-20261231-190816.log`/`…191229`/`…191430`, `finishedAt` 3종 19:08:16 / 19:12:29 / 19:14:30 단조 증가.
- 서버 로그 스캔(`results/db54-server-log-scan.json`): `57014` 0 · `deadlock` 0 (배치 서버로그 3종 + TAP 51전수). 타이머 unref **70줄**(`logs/db54-timer-unref.jsonl`, setTimeout 42 · setInterval 28; 로그 전체 72줄 중 2줄은 배치3 이후 단독 재실행 `verify-power-map-rerun` 몫으로 집계 밖).
- 실패 시그니처 vs R13-G(`results/db54-failure-signatures-vs-r13g.json`): 실패 이름 **52/52 동일**, 신규 0·해소 0, 날짜정규화 **51/52** · strict **51/52** — 다른 1건은 기존 실패 `세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`(admin-power-map-api.test.mjs)의 단언 상세 차이(배치 실행 `assert.ok(edge)` vs baseline `'100' vs '501'`). 같은 R14-G 트리에서 같은 파일을 단독 재실행하면 baseline 상세가 그대로 재현됨(`results/db54-signature-transient-confirmation.json`, isolatedRerunMatchesBaseline true). power-map 라우트는 R14-A 변경 함수(`assessFinancialConsistency` 계열)를 호출하지 않으며 shared.ts 에서 가져오는 것은 변경되지 않은 보조 함수들이다 — DB 행 순회 순서에 의존하는 기존 실패의 비결정적 상세 차이로 판정하고 매트릭스 계약에 그 확인 파일을 결박했다.
- **D-045(security-chokepoints)**: 이번 실행에서 `6/6` **첫 시도 PASS**(재시도 없음).
- 리듀서는 배치별 `results/db54-batch1/2/3/` + 병합 `results/db54-final/` 에 보존.

## 5. R14-A · R14-B · R14-C 표적 (실 PG+HTTP, 최초·최종 클린 재빌드 뒤 동일)

### 5.1 R14-A (`PRODUCT-FINANCIAL`)
- 단위: **신규 시험 20/20**(`d03-r14a-ownership-cover-exactness.test.mjs` — F13-01~18 + F13-10B·11B) · R13-A 신규 22/22 · R12-A ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20.
- HTTP `r14a_verify`: **default 4/4 (12/12 checks)** — FIN-H06(쌍별 교집합 3집합 → 180억 EXACT·DEFINITE_EXCESS·배정 증거) · FIN-H07(3버킷·2키 → CONSERVATIVE_ONLY·비율 null) · FIN-H08(2버킷·2키 → 200억 EXACT·단위 배정) · FIN-H10(기존 70/90/180억 계약 유지) · **budget3 1/1 (4/4)** — FIN-H09(예산 3 → CONSERVATIVE_ONLY·SEARCH_BUDGET_EXCEEDED). 최종 클린 재빌드 뒤 `r14a-fs` 4/4 · `r14a-budget3-fs` 1/1.
- HTTP `r13a_verify` **14/14 (26/26 checks)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최종 클린 재빌드 뒤 `r13a-fs` 14/14 · `r12a-fs` 17/17 · `r11a-fs` 9/9 · `d10b-fs` 18/18.
- 변이 `MUT-R14A-01~15` **15/15 KILLED** — 단위 12건(F13- 케이스 검출) + HTTP 3건(13→FIN-H06·FIN-H08, 14→FIN-H09, 15→FIN-H08). 첫 시도에서 HTTP 변이 3건이 하네스 스크립트 파일명(`r14a_run.py` 부재)으로 실행되지 않았고(12/15), `r13a_run.py` 의 R14-G 적응본을 `r14a_run.py` 로 두고 15건 전부 재실행해 15/15 KILLED 확인(첫 로그 `logs/mut-r14a-attempt1.log` 보존). 전건 원본 복원 sha 일치(`82da90bb…`), 클린 재빌드 rc 0.

### 5.2 R14-B (`OPERATIONAL-CUTOVER`)
- **RB-120~145 26/26** — EXT-R13-05(동일 행 형상손상+출처 충돌/미입증 강제 격리 · 레거시 호환 유지) · EXT-R13-06(downgrade/restore 트랜잭션 내부 물리 신원 재대조·원복) · EXT-R13-07(상태 계약 불변식·rc 0 누출 차단) · EXT-R13-08(writeRequired/commitConfirmed 축) · EXT-R13-09(fallback O_EXCL·경로 충돌 차단·벽시계 마감·rc 7) · runId 대응.
- **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18) → **RB-01~119 120/120** → **RB-01~145 146/146** — 모두 최종 R14-G v3 통합 트리(`/workspace/.tmp/d03_r14g/dart`, api dist 194파일)에서 실행. `r13b_rb_verify` 는 `R14B_EXPECT_TOOL_VERSION=r14b-1` 분기(RB-109·RB-119 기대 강화)로 실행. `rb-r14b` ID 는 서술 접미(`RB-134 (OUT-01)`)를 정규화해 정확 집합으로 검증.
- **IS TRUE CHECK 10/10**(`results/ext-r7-15-check-truth.json`: newAllMatch true · oldAllMatch false — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치 · tablesAfterReset 45 · leftoverScratchTables []; 신규·기존 CHECK 각 10행).
- 최종 클린 재빌드 뒤 `rb-r14b-fs` 26/26 · `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **146/146** 재확인, IS TRUE CHECK 10/10 재확인. 가드 sha `c2a71b79…` 유지, `operationalCutoverReady=false`.
- 변이 `MUT-R14B-01~18`(08 제외 17종) **17/17 KILLED** — 변이별 RB-120~145 실패 케이스가 표적과 일치, 원본 바이트 복원 `c2a71b79…` 일치(`results/mutations-r14b/summary.json`). 동등 변이 3종(EQ-01·02 이중 방어, EQ-03 구조적 도달 불가)은 생존 사실을 그대로 기록·공개.

### 5.3 R14-C (`EVIDENCE-ASSURANCE`)
- 아래 §8 참조.

## 6. Chromium 관리자 종단

- **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 기록(8/4/12건).
- 대표 PNG: `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` → `/workspace/downloads/d03-r14g-admin-final.png` (sha256 `3fe76dd2…`).

## 7. 신규 변이 32건 전수

| 세트 | 등록 | KILLED | SURVIVED | 원복 |
|---|---:|---:|---:|---|
| R14-A (`MUT-R14A-01~15`) | 15 | **15** | 0 | 원복 15/15 · shared.ts `82da90bb…` · cleanRebuildRc 0 |
| R14-B (`MUT-R14B-01~18` 중 17 + EQ-01~03) | 17 | **17** | 0 (EQ 3종 생존 공개) | `c2a71b79…`=최종 (`restoredIdentical true`) |
| **합계(요구 변이)** | **32** | **32** | **0** | 전건 원복 |

## 8. R14-C 게이트 평가기·자체시험·최종 매트릭스 (기준선/후보 분리)

- `results/r14g-full-evaluation.json` (R14-G 패키지에서 `scripts/gate_evaluator_r14.py --root <동결 R10-G> --mode FULL`, `logs/r14g-gate-evaluation.log`):
  - **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · `failedGatesContract.valid=true` · `failedGatesContract.errors []`
  - 상태 분포: `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET`
  - **`allPass` 키 없음**(중첩 포함) · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`
- **기준선 분리** — 평가기 출력 최상위:
  - `evaluationSubject = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"`
  - `evaluatedBaseline = { baselineId: "R10-G-FROZEN-EVIDENCE-20261230", evidenceCommit: "6214bcf5…", evaluatedRootTreeDigest: "bd5f115a…", evaluatedRootFiles: 1676, gateContractSha256: "114f9b64…", evaluatorSha256: "d91e167e…" }`
  - `currentCandidateEvaluation.status = "NOT_ASSESSED_BY_BASELINE_EVALUATOR"` (`evidenceRootId` 는 evaluator 내부 상수 `R13-CURRENT-CANDIDATE`, `evidenceCommit: null`, `candidateGateResultsIncluded: false`, `separateEvaluationRequired: true`)
  - `evidencePathContract.namespacesDistinct=true` · 게이트 39건 `evidencePathErrors=[]` · `evidenceRootId` 일치
- **자체시험 GT-01~60**: R14-G 패키지 `scripts/gt_self_test_r14.py` 로 동결 R10-G 루트에 재실행(`logs/gt-selftest-rerun.log`) → **60/60 DETECTED · 76 subcase** (GT-01~16 16/16·18 · GT-17~32 16/16·28 · GT-33~46 14/14·16 · GT-47~53 7/7·7 · GT-54~60 7/7·7) · `cleanControl` 통과 · `behaviorAssurance` 불리언 **30개 전부 true** + `literalPassPatternMatches 0` · `realEvidenceUnchanged true`(root digest `bd5f115a…` 전후 동일). 재실행 산출물 5묶음(`results/gt-*.json`)을 G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(G38 VERIFIED).
- **매트릭스 자기시험 CG-01~12**: `--cg-selftest` 실행(`logs/cg-selftest-r14g.log`, `results/cg-selftest-r14g.json`) → **12/12 DETECTED**, clean baseline accepted true. 각 변조의 첫 검출 사유가 해당 계약(DB54 행 누락/중복/dart-template/집계변경, HTTP 내부 단언 누락, 변이 KILLED 감소, 브라우저 실패, 후보 tree 불일치, 지문 선후, 가드 sha 불일치, 기준선 이름 불일치, node 그룹 누락)로 표면화됨. 자기시험 중에는 아직 생성 전인 `cg-selftest-r14g.json` 자체를 요구하지 않도록 `require_cg=False` 로 빌드하고, 최종 매트릭스 실행(require_cg=True)에서 12/12 자기시험 결과를 강제한다.
- **`FINAL-GATE-MATRIX.json`** (생성 19:43:53 — 후보 cleanup 19:42:28 **이후**):
  - `unitStates.R14-A.state = "VERIFIED"`: 단위 시험 6파일(R14-A 20 · R13-A 22 · ZK 19 · ZJ 9 · OW 10 · HB 7) · HTTP 6종 post/fs 및 post↔fs 일치 · 변이 15/15(shared.ts sha·clean rc) · 전체 node(1,696/1,610/75/11 · added 20 F13 · failNameNew 0 · failCauseNew 0) · 골든63 0/0 · DB54 동적 합산 계약 일치·이름 52/52 동일·tag 고유·transient 확인
  - `unitStates.R14-B.state = "VERIFIED"`: RB 16개 결과 파일의 정규화 ID 정확 집합과 체크별 pass · 합계 74/74·107/107·120/120·146/146(post+fs) · `guardSha256 == 실제 rollback_guard.mjs sha == c2a71b79…` · IS TRUE CHECK 10/10 · 변이 17/17 + 동등 3종 공개 · `operationalCutoverReady=false`
  - `unitStates.R14-C.state = "EVIDENCE_CONDITIONS_MET"`: r14 FULL 39/39·evidenceConsistent·failedGatesContract · 평가기/러너/계약 SHA 결박 · evaluatedBaseline 동결 루트 일치 · 후보 블록 분리 · 경로 오류 0 · 자체시험 60/60(76 subcase)·behavior 30 true · CG 12/12
  - `currentR14CandidateVerification.verificationState = "VERIFIED"`: candidate commit/tree(617ef63c…) · patch-verification(1504/109/2/2/109, DDL 0, overlap 0, delta·cumulative clean apply = candidate tree, guard patch equality) · fingerprint(1,802=1,504+194+104, stamp 정규화=first raw, source diff 0) · first-frozen 무결 · manifest 4종 1,802줄 · tsc 4 rc 0 · build-summary(194/104, clean rebuilds rc 0, candidate tree/commit) · force-exit registry(228=228, equalsSummary) · final unit sanity · Chromium 3종(15/25/20, consoleErrors 0) · timeline 선후·cleanup timeline 일치 · boundary(제품 repo 불변, 입력 14 match, 동결 28 rc 0) · cleanup(tmp 삭제·포트 해제·postmaster 없음) · DB54 스캔(57014 0·deadlock 0·unref 70=42+28·D-045 6/6 retry 0) · 변이 32/32(15+17)
  - `evidenceConfirmation`: `matrixGeneratedAt 19:43:53` · `candidateBoundaryCheckedAt 19:36:08` · `candidateCleanupCompletedAt 19:42:28` · `candidateResourceAccountingMeasuredAt 19:36:44` · `matrixGeneratedAfterCandidateCleanup true` (EXT-R13-M06)
  - 최상위: `approvalIssued=false` · `operationalCutoverReady=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 부재**(빌더 assert 로 중첩까지 보장) · `failClosed.errors []` · `evidenceInputs` 73건(파일별 sha256)
  - `db54Aggregate.observed` 는 생성 시점에 `logs/db54-batch1..3.out` 의 파일 행에서 100% 동적 합산(관측값 리터럴 0건), `expectedContract`·`comparison`·`batchComparison` 은 별도 블록.

## 9. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 제품 저장소 쓰기·커밋·푸시·PR 0.
- 입력 14종 sha 일치, 동결 28폴더(R7-G~R13-C + R13-G + R14-A/B/C) **12,929줄** `sha256sum -c` FAILED 0(`results/boundary-check.json`).
- 정리 전 자원: 총 **1,180,230,382 B(1.10 GiB) · 48,906파일** (`results/resource-accounting-pre-cleanup.json`, 1회 실측 — 연속 표본 아님). PG 실행마다 `pg_ctl -m fast stop` rc 0 · **55476 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json`: completedAt 19:42:28, tmpDirExists false, ports 전부 true). 첫 cleanup 시도가 읽기전용 동결 사본(`dist-first-frozen`, chmod a-w) 때문에 PermissionError 로 멈춰 그 파일만 남았고, 소유자 쓰기 비트 복원 뒤 삭제 완료했다.
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

## 10. 한계·투명 고지 (`results/disclosures.json`)

1. **EXT-R7-16 / EXT-R7-19**: 기존 변이 재실행 필요 122건 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번엔 신규 **32건**(R14-A 15 + R14-B 17)만 전수 실행.
2. **EXT-R7-17 / EXT-R7-20**: 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 3배치 범위 unref **70줄** 실측 기록(로그 전체 72줄 중 2줄은 단독 재실행 몫, 집계 밖).
3. **R14-A 변경 2파일**: `routes/admin/shared.ts`(소유권 최소 히팅 집합·배정 증거·탐색 예산 보수 강등·전역 버킷 용량) + 신규 시험 1파일. DDL 0건. R14-B/R14-C와 파일 겹침 0.
4. **R14-B `r14b-1` 별도 운영 도구**: `scripts/rollback_guard.mjs` 는 저장소 추적 파일이 아니라 누적/델타 패치에 포함되지 않음(패키지 `scripts/rollback_guard.mjs`·입력 `r14b-from-r13b.patch` 로 대표). `operationalCutoverReady` 는 항상 false, rc 7 은 결과 JSON 이 어느 채널로도 도달하지 못함(원래 rc 0 → 7).
5. **R14-B 동등 변이 3종 생존**: EQ-01·02(이중 방어)·EQ-03(구조적 도달 불가)은 결함이 재현되지 않아 생존 사실 그대로 보고(요구 17종 17/17 KILLED).
6. **R14-B RB-109 기대 강화**: `r13b_rb_verify.mjs` 를 `R14B_EXPECT_TOOL_VERSION=r14b-1` 분기로 실행 — 미지원 봉투 버전은 출처 미입증 → 강제 격리(EXT-R13-05)라 post 기대가 강화된 계약으로 바뀜.
7. **DB54 실패 서명 1건 비결정적 상세 차이**: 실패 이름 집합 52/52 동일, 서명 51/52 동일 + 1건(기존 실패, admin-power-map-api)을 단독 재실행에서 baseline 상세 재현으로 확인(`results/db54-signature-transient-confirmation.json`). power-map 경로는 R14-A 변경 함수를 호출하지 않음. 매트릭스 계약은 이 확인 파일이 있을 때만 이 1건 차이를 허용한다.
8. **R14-A 변이 첫 시도 하네스 파일명 불일치**: HTTP 변이 3건이 `r14a_run.py` 부재로 미실행(12/15) → 적응본 배치 후 15건 전부 재실행 15/15 KILLED. 첫 로그 `logs/mut-r14a-attempt1.log` 보존.
9. **D-045(security-chokepoints)**: 첫 시도 `6/6` PASS(재시도 없음).
10. **전체 node 신규 실패 0**: R13-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R14-A 신규 20건 추가 전부 PASS. 그룹 경계 이동으로 기존 실패 1건(`document-source`)이 group1→group2 이동(비교기는 그룹을 식별자에서 제외).
11. **R14-C 판정기 계약**: 39게이트(G01~G39) 계약·고정 입력 목록은 R10-G 동결 시점 기준이며 동결 R10-G 루트를 대상으로 한다. 이 39/39 는 **평가기 회귀(evaluatedBaseline)** 이며 현재 R14 후보 안전성·승인·전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`). R14-G의 별도 후보 검증 실측은 `currentR14CandidateVerification`·`unitStates` 에 분리 기록했다. 판정기 내부 `currentCandidateEvaluation.evidenceRootId` 는 입력 원본 무수정 경계에 따라 `R13-CURRENT-CANDIDATE` 상수를 그대로 쓴다(판정기 입력 원본 불변).
12. **R14-C 자체시험 재실행**: GT-01~60을 R14-G 패키지에서 재실행해 산출물 5묶음을 새로 만들었고(generatedAt만 다름), G38이 SHA 결박으로 검증한다. 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
13. **EXT-R13-M04(identity 정상 대조군 금액 변경)**: Chromium identity 하네스는 R11-G에서 시나리오 ③ 금액을 조달금액 2,000,000,000 이내(1,000,000,000/50%)로 조정한 사본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용(제품 무수정). 30억/100% 음성 입력의 별도 회귀 자산 보존은 R14-C 보고와 같이 제품 시험 자산 사안으로 미해소 인계 — 이번 라운드에서 해소했다고 주장하지 않는다.
14. **EXT-R13-M06 준수**: 이 R14-G 매트릭스는 후보 정리(`cleanup.json completedAt 19:42:28`) 이후 19:43:53에 생성됐고 `evidenceConfirmation` 에 두 시각을 분리 기록했다(빌더가 선후를 강제). R13-G 에서는 매트릭스 생성이 정리 확인보다 앞섰다.
15. **매트릭스 빌더 적응**: `scripts/make_final_gate_matrix_r14g.py` 는 R14-C 입력 빌더(`c9fb496b…`, 원본 무수정)를 R14-G 증거 계약(단위 R14-A/B/C, 입력 목록, 기대값, CG 변조, `--candidate-root`)에 맞춰 적응한 R14-G 패키지 자체 스크립트다(표준 라이브러리만 사용하며 외부 실행 없음).
16. **단일 `allPass` 없음** / **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB·IAAS 무접촉.

## 11. 산출물 목록

```text
downloads/d03-p2r14-g-final-integrated-20261231/
  00-R14G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (3단위 분리 상태 + currentR14CandidateVerification + evaluatedBaseline/currentCandidateEvaluation + 게이트 평가 G01~G39, allPass 없음)
  r14-delta-from-r13g.patch               (2파일, 69,445 B, b18c827f…)
  cumulative-r14-from-head.patch          (109파일, 2,426,057 B, 22a83d45…)
  results/  (r14g-full-evaluation.json · gt-01-16/17-32/33-46/47-53/54-60-selftest.json · cg-selftest-r14g.json · final-gate-matrix-r14g.json ·
             patch-verification.json · tsc-summary.json · build-summary.json · fingerprint-separation.json · manifest-contract-check.json ·
             first-frozen-integrity.json · full-node-test-summary.json · full-node-test-compare-vs-r13g.json · force-exit-registry-check.json ·
             golden63-compare.json · golden63-r14g.json · designated-regressions.json · final-unit-sanity.json ·
             db54-batch1/ db54-batch2/ db54-batch3/ db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r13g.json ·
             db54-signature-transient-confirmation.json · r14a-post/ r14a-fs/ r14a-budget3-post/ r14a-budget3-fs/ · r13a-post/ r13a-fs/ ·
             r12a-post/ r12a-fs/ · r11a-post/ r11a-fs/ · d10b-post/ d10b-fs/ · rb-r14b-post/ fs/ · rb-r13b-post/ fs/ · rb-r12b-post/ fs/ ·
             rb-r11b-post/ fs/ · r7c..r10c-rb/ fs/ · ext-r7-15-check-truth.json · r6b-browser/ · browser-history/ · identity-browser/ ·
             mutations-r14a.json · mutations-r14b/ · mut-MUT-R14A-13/14/15/ · mut-MUT-R14B-01..18/ EQ-01..03/ · verify-power-map-rerun/ ·
             boundary-check.json · disclosures.json · resource-accounting-pre-cleanup.json · execution-timeline.jsonl · cleanup.json)
  logs/     (tsc-* · build-api* · build-admin · apply-check-r13g/r14a · make-tree · delta/cum-diff · golden63 · full-node-test-group_0..3 ·
             db54-batch1..3 · db54-timer-unref.jsonl · designated-run.out · r14a/r14a-budget3/r13a/r12a/r11a/d10b post·fs · rb-*-post·fs ·
             r6b-browser-run · browser-history-run · identity-browser-run · mut-r14a.log · mut-r14a-attempt1.log · mut-r14b.log ·
             mut-MUT-R14A-13/14/15-run.log · gt-selftest-rerun.log · r14g-gate-evaluation.log · full-node-compare-r14g.log ·
             cg-selftest-r14g.log · matrix-generate-r14g.log · manifest-contract.out · boundary-check.out 등)
  scripts/  (make_final_gate_matrix_r14g.py(R14-G 적응본) · gate_evaluator_r14.py · gt_self_test_r14.py · cmp_full_tests_r14g.py ·
             make_patch_verification_r14g.py · boundary_check_r14g.py · fp_separation_r14g.py · manifest_contract_check_r14g.py ·
             capture_fp.py · first_frozen_integrity.py · make_final_artifacts_r14g.py · cleanup_r14g.py · make_tree_r14g.sh ·
             tsc_build_first_r14g.sh · clean_rebuild_final_r14g.sh · run_full_tests.sh · make_full_summary_r14g.py · golden63_compare_r14g.py ·
             golden63_hashes.mjs · run_designated_r14g.py · run_final_unit_sanity_r14g.py · finish_scan_and_mutations_r14g.py ·
             db54_merge_and_signature_r14g.py · db54_signature_rerun_check_r14g.py · r13a_pg.py(r14g_pg) · r13a_run.py · r14a_run.py ·
             r14a_verify.mjs · r13a/r12a/r11a/d10b_verify.mjs · r14b_rb_verify.mjs · r13b/r12b/r11b/r7c..r10c_rb_verify.mjs · r10c_check_truth.py ·
             rollback_guard.mjs(r14b-1) · rollback_guard_r13b-1-baseline.mjs · r11b_iso_pg.py · r11b_iso_runner.py · run_r14a_mutations.py ·
             run_r14b_mutations.py · r6b_admin_consistency_browser.mjs · r5g_history_browser.mjs · r5g_admin_identity_browser_r11g.mjs ·
             serve_tree.mjs · egress/timer guards · setup_pg.py · make_matrix_patch.py · check_force_exit_registry.py 등)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r14g-admin-final.png        (대표 스크린샷, 3fe76dd2…)
```
