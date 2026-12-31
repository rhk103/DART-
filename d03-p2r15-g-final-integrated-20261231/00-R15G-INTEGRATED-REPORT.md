# 🧩 D-03 P2-R15-G — 최종 통합·3단위 (`R15-A` · `R15-B` · `R15-C`) 검증 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R15-G (`#181300` 승인: R15-A/B/C 완료 후 R15-G 통합 → `rhk103/DART-` 5폴더 v8.46 자동 게시는 메인에서 별도 실행)
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`, 1,440 추적파일) + `cumulative-r14-from-head.patch`(109파일, `22a83d45…`) = R14-G 기준선(commit `afd0164d…`, tree **`617ef63c…`**, 1,504) 위에 **`R15-A`(`r15a-from-r14g.patch` 2파일)** 를 격리 트리 `/workspace/.tmp/d03_r15g/dart`에 **파일 겹침 0**으로 통합하고, **`R15-B`(운영 가드 `r15b-1`, 저장소 밖)** · **`R15-C`(판정기 `gate_evaluator_r15.py` · 자체시험 `gt_self_test_r15.py` · 매트릭스 빌더 적응본 · 골든 비교기 · 전체시험 비교기)** 를 같은 산출물에 묶어 **EXT-R8-15 선동결 지문 first/final → 전체 `node --test`(229파일) → 골든63 R14-G→R15-G 직접 비교 → 지정 회귀(30) → 실 PG18.7(`127.0.0.1:55479`) DB54 51파일 3배치 → HTTP 7종(post·fs) → 최종 R15-G v3 트리 위 `r15b-1` 가드 RB-01~159(160/160)·IS TRUE CHECK 10/10 → Chromium 관리자 종단 3종 → 클린 재빌드·final 지문 → R15-C 판정기 FULL(동결 R10-G 루트 G01~G39) + GT-01~66 재실행 + CG-01~26 자기시험 → 정리(cleanup) 후 `FINAL-GATE-MATRIX.json` 생성** 검증을 완결했다.
- 입력 3트랙(읽기 전용 무수정, 각 `SHA256SUMS` 77/77 · 106/106 · 29/29 OK):
  - `R15-A` `PRODUCT-FINANCIAL` — `r15a-from-r14g.patch` 2파일 102,888 B `52f2f1064bbfccfcc9c088b7b28c7c391db6ff6c59c8f31d4f798a39e6e930ff` · `shared.ts` `df9e909a…` · 신규 시험 `d03-r15a-financial-range-exactness.test.mjs` `634cee27…` (F14-01~18) · `r15a_verify.mjs` `1c450c96…` · 변이 15건(14 KILLED · `MUT-R15A-09` 생존 공개)
  - `R15-B` `OPERATIONAL-CUTOVER` — `rollback_guard.mjs` `r15b-1` `4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d` (기준선 `r14b-1` `c2a71b79…`) · `r15b-from-r14b.patch` `84ca2db5…` · `r15b_rb_verify.mjs` `14c46030…` · 변이 17건(16 KILLED · `MUT-R15B-12` 생존 공개)
  - `R15-C` `EVIDENCE-ASSURANCE` — `gate_evaluator_r15.py` `7ea9ebcd7b2868c5b40acab6992fce40534facd63df22b8da56e9dff8f04c76b` · `gt_self_test_r15.py` `145872da…` · `make_final_gate_matrix_r15g.py`(입력) `b1626f9d…` · `golden63_compare_r15g.py`(입력) `64b68b24…` · `cmp_full_tests_r15g.py` `158a94b1…`
  - 기준선 `R14-G` 누적 패치 `22a83d45…` (tree `617ef63c…`) · `golden63-r14g.json` `0fc4e14d…` · 감사 원문 v8.45 `c4ec21ff…` · 동결 `R10-G` 증거 루트 tree digest `bd5f115a…`(1,676파일), `gate-contract.json` `114f9b64…`, `evidenceCommit 6214bcf5…`
- 산출물: `/workspace/downloads/d03-p2r15-g-final-integrated-20261231/` — 본 보고서, `FINAL-GATE-MATRIX.json`(`8f683e91…`, = `results/final-gate-matrix-r15g.json`), `r15-delta-from-r14g.patch`(2파일 · 102,888 B · `52f2f106…`), `cumulative-r15-from-head.patch`(110파일 · 2,490,949 B · `06d7e806…`), `results/`·`logs/`·`scripts/`, `SHA256SUMS.txt`(자기 제외, 전수 OK)
- 대표 스크린샷: `/workspace/downloads/d03-r15g-admin-final.png` — sha256 `0d167c405e668f1e3367c6d8c91ed939e0523fc589cc7931b1a09e9a6948b6b0` (= `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55479`**, role/db `r15g_test`, 45테이블, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r15g`(완료 후 삭제·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(제품 HEAD `git archive`, tree `95eee996…`, 1,440) → `r14g`(`cumulative-r14-from-head.patch`, 109파일, 1,504, tree `617ef63c…`, commit `afd0164d…`) → `r15g`(`r15a-from-r14g.patch`, 2파일: 수정 1 + 신규 시험 1, **1,505 추적파일**). 격리 후보 commit **`d3090bee8dca54a56cd564e5a3932ff462ac5c24`**, tree **`47270803319b5a5cdd2db4f98a2edac759aa18a8`**. HEAD 대비 **110파일**(109 + 신규 시험 1), R14-G 대비 delta **2파일**, DDL/SQL 변경 **0**, **3단위 파일 겹침 0**(R15-A 2 · R15-B guard 1(저장소 밖) · R15-C 스크립트 7(저장소 밖)) |
| 산출 패치 | `r15-delta-from-r14g.patch` 2파일 · 102,888 B · `52f2f106…`(= 입력 `r15a-from-r14g.patch`와 바이트 동일) · `cumulative-r15-from-head.patch` 110파일 · 2,490,949 B · `06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4`. 깨끗한 r14g에 delta 적용 tree = 깨끗한 HEAD에 cumulative 적용 tree = 후보 tree `47270803…` (diff 0). r14b-1 가드에 `r15b-from-r14b.patch` 적용 sha = `4183a264…` (`results/patch-verification.json` `72c93c08…`, allPass true) |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api 빌드 rc 0 **194파일** (`version=20261231-2234 commit=d3090be buildTime=2026-12-31T22:34:59+09:00`; 원복 뒤 클린 23:04:47 / 23:04:49) · admin `vite build` rc 0 **104파일** |
| 지문 4값 (EXT-R8-15) | 1,803파일(소스 **1,505** + api 194 + admin 104). **first raw `672fc79c8733f641502c11330aa078eeb138c1b65b717478226dd6a9fb0bbbd5`**(22:35:16, 빌드 직후 선동결 · 22:35:22 읽기전용 동결) · final raw `a4e928644d99a828221d8c4f6876b95a22c9b5a3d6621dee38d8dc30de670869` · **스탬프 정규화 `672fc79c…` = first raw (194/194)** · 경로+스탬프 `1cb386368156cf5248599258e8186ab6689010e8c1f965b181ef529c90a484d1`(경로 의존 api 58 · admin 0) · `manifest-contract-check.json` allPass true (4종 1,803줄) · 동결 사본 api 194/admin 104 무변경(`first-frozen-integrity.json`) |
| 전체 `node --test` | 4분할(**229파일**) **1,714 · 1,628 PASS · 75 FAIL · 11 SKIP**(332: 312/20/0 · 663: 621/33/9 · 389: 376/11/2 · 330: 319/11/0). R14-G(228파일 1,696/1,610/75/11) 대비 추가 **18**(R15-A 신규 시험 F14 18건 전부 PASS)·누락 0. **신규 실패 0건** · 해소 0. `cmp_full_tests_r15g.py` 동적 비교: baselineId `R14-G` · candidateId `R15-G` · comparisonTarget `vs-r14g` · `failNameNew 0` · `failCauseNew 0` · `addedClassification {FIN 0, PB 0, OTHER 18}` · 로그 8개 SHA-256 기록·대조 OK. `--test-force-exit` 미사용, registry ok=true(229=229) |
| 골든63 | vs R14-G `changedDocs 0 · changedFields 0` — 직접 비교 `results/golden63-compare-r14g-to-r15g.json` `4badcc0d…`(양쪽 파일 SHA-256·문서 ID 집합 지문 `ae4aa1df…`·필드 계약 지문 `bb64d3c7…` 결박) |
| 지정 회귀(단위 30종) | **R15-A 신규 F14 18/18** · R14-A 신규 20/20 · R13-A 신규 22/22 · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 기존 의도적 v3 전환 그대로) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 배치 20/23/8 (144/144/0 · 182/132/50 · 46/43/2/1), 요약 tag **db54-batch1/2/3 고유**(`tagMismatch []` · `duplicateRawTags []`) · 실패 이름 R14-G와 **52/52 동일**(신규 0·해소 0) · strict·날짜정규화 서명 **51/52 동일** + 1건은 기존 실패(power-map)의 실행별 상세 차이 — R15-G 배치·단독 재실행·R13-G 배치는 같은 상세('100' vs '501'), R14-G 배치만 `assert.ok(edge)`(`results/db54-signature-transient-confirmation.json` `06c56b6d…`: `isolatedRerunMatchesR15gBatch true` · `isolatedRerunMatchesR13GBaseline true` · `r13gBaselineMatchesR15gBatch true` · `batchRunDiffersFromBaseline true`) · 타이머 unref **70줄**(42+28, 3배치 범위, 전체 로그 72줄 중 2줄은 단독 재실행 몫) · **D-045 6/6 첫 시도 PASS** |
| HTTP 전건 | `r15a` **6/6 (15/15 checks)** — FIN-H11~H16 · `r14a` default **4/4 (12)** · budget3 **1/1 (4)** · `r13a` **14/14 (26)** · `r12a` **17/17 (37)** · `r11a` **9/9 (19)** · `d10b` **18/18 (41)** — post(선동결 dist)와 fs(최종 클린 재빌드) 양쪽 동일 (`results/*-post`·`results/*-fs`) |
| R15-B 표적 | 최종 R15-G v3 통합 트리에서 **RB-146~159 14/14** · RB-120~145 26/26 · RB-107~119 13/13 · RB-88~106 19/19 · RB-74~87 14/14 · RB-01~73 74/74 = **RB-01~159 160/160 PASS** (최종 클린 재빌드 뒤 160/160 재확인) · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false · tablesAfterReset 45 · leftover []) · 가드 `r15b-1` `4183a264…` · `operationalCutoverReady=false` |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 8/4/12건 · 대표 `d03-r15g-admin-final.png` (identity 하네스는 R11-G 금액 조정본 그대로 — §8) |
| 변이 (투명 고지) | R15-G 통합 라운드에서 변이 신규 실행 없음. 단위 패키지 증거 인용: **R15-A 15건 중 14 KILLED · `MUT-R15A-09` 생존 공개**(최소 탐색 깊이 검사 1곳 무력화 — 최대 탐색 층의 동일 상한이 계속 강제, 이중 방어) + **R15-B 17건 중 16 KILLED · `MUT-R15B-12` 생존 공개**(부분 쓰기 성공 직후 검사 제거 — EAGAIN 경로 마감 검사가 같은 절대 마감으로 잡음, `SURVIVED_REDUNDANT_DEFENSE_CANDIDATE`) = **30/32 KILLED · 2 생존 공개**. 전건 원본 복원 동일(shared.ts `df9e909a…` · guard `4183a264…`) |
| R15-C 판정기·GT | `gate_evaluator_r15.py` FULL(동결 R10-G 루트, G01~G39) **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · 상태 분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `failedGatesContract.valid=true` · **`GT-01~66 66/66 DETECTED (82 subcase)`** R15-G 패키지에서 재실행 · behaviorAssurance 불리언 **33개 전부 true** + `literalPassPatternMatches 0` · `evaluatedBaseline` = `R10-G-FROZEN-EVIDENCE-20261230` / `currentCandidateEvaluation.status` = `NOT_ASSESSED_BY_BASELINE_EVALUATOR` · root id `R15-CURRENT-CANDIDATE` · 게이트 경로 오류 0 · canonical 경로 오류 0 |
| `FINAL-GATE-MATRIX.json` | 3단위 분리 상태: **R15-A `VERIFIED` · R15-B `VERIFIED` · R15-C `EVIDENCE_CONDITIONS_MET`** + `currentCandidateVerification.verificationState=VERIFIED` · CG-01~26 **26/26 계약 충족** (DETECTED 24 + CG-23 `EVALUATOR_ERROR` 1 + CG-24 `WRONG_TARGET_NOT_COUNTED` 1, `baselineCleanAccepted=true`, `candidateEvidenceUnchanged=true`) · DB54 3배치 로그 100% 동적 파싱(관측값 = 로그 합산, 계약 상수와 별도 블록) · `allPass` 키 중첩까지 0건 · `approvalIssued=false` · `operationalCutoverReady=false` · `matrixGeneratedAfterCandidateCleanup=true`(매트릭스 23:16:32 > cleanup 23:14:00, EXT-R13-M06) · `failClosed.errors []` · `evidenceInputs 85` |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 21종 sha 일치 · 동결 32폴더·**15,171줄** `sha256sum -c` FAILED 0 · PG 종료 · **55479 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r15g` 삭제 완료 |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` (tree `95eee996…`, commit `6db9b7dd…`) | 1,440 |
| 1 | `r14g` | `cumulative-r14-from-head.patch` (`22a83d45…`, 109파일) · tree `617ef63c…` (commit `afd0164d…`) | 1,504 |
| 2 | `r15g` | `r15a-from-r14g.patch` (`52f2f106…`, 2파일: `routes/admin/shared.ts` 수정 + 신규 시험 1) · tree `47270803…` (commit `d3090bee…`) | **1,505** |
| 3 | `r15b(ops)` | `r15b-from-r14b.patch` on `r14b-1` guard → `r15b-1` `4183a264…` (저장소 밖 운영 도구) | — |
| 4 | `r15c(scripts)` | `gate_evaluator_r15.py` · `gt_self_test_r15.py` · `make_final_gate_matrix_r15g.py`(적응본) · `golden63_compare_r15g.py` · `cmp_full_tests_r15g.py` · `allpass_scope_check_r15c.py` · `relocation_check_r15c.py` (운영 평가지) | — |

- R15-A delta 2파일: `artifacts/api-server/src/routes/admin/shared.ts`(수정, +696/−80) + `artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs`(신규, F14-01~18). HEAD 대비 110 = R14-G 109 + 신규 시험 1.
- **3단위 파일 겹침 0**: R15-A 2파일 ∩ R15-B 0 ∩ R15-C 0 (R15-B·R15-C 는 저장소 추적 파일 밖).
- 산출 패치 검증(`results/patch-verification.json` `72c93c08…` allPass true): 깨끗한 HEAD + cumulative-r14 → tree `617ef63c…`; 깨끗한 r14g + delta → `47270803…`; 깨끗한 HEAD + cumulative-r15 → `47270803…`; r14b-1 가드 + r15b patch → `4183a264…`; 제품 repo head/tree 무변경. `r15-delta-from-r14g.patch`는 입력 `r15a-from-r14g.patch`와 바이트 동일.

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B(`results/tsc-summary.json` `b33b403a…`), api 최초 빌드 194파일·admin 104파일(`results/build-summary.json` `0090baf2…`).
- 지문 4값(`results/fingerprint-separation.json` `93e995fb…`): raw first `672fc79c…`, raw final `a4e92864…`, 스탬프 정규화 `672fc79c…`(= first raw, 194/194), 경로+스탬프 `1cb38636…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,803줄(소스 1,505 + api 194 + admin 104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**(`results/execution-timeline.jsonl`): 시작 22:33:48 → tsc 22:34:58 → 최초 api 빌드 22:35:00 → admin 빌드 22:35:11 → **first 지문 22:35:16 → first dist 동결 22:35:22 → 전체 node test 시작 22:36:57** → 골든63 22:42:06 → 지정 단위 22:45:14 → DB54 22:50:41 / 22:55:02 / 22:57:00 → Chromium 23:01:23 / 23:02:57 / 23:04:34 → 클린 재빌드 23:04:49 / 23:04:54 → **final 지문 23:04:59** → 최종 unit sanity 23:07:35 → 경계 23:08:46 → 자원 실측 23:10:58 → 정리 23:14:00 → **매트릭스 생성 23:16:32**.

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 229파일: **1,714 · 1,628P · 75F · 11S**. 그룹별 332(312/20/0), 663(621/33/9), 389(376/11/2), 330(319/11/0). R14-G 대비 **추가 18건은 R15-A 신규 시험 F14- 18건 전부 PASS**(`results/full-node-test-compare-vs-r14g.json` `5c9f1cc5…` `addedNames` 18 · `addedClassification {FIN 0, PB 0, OTHER 18}` — 비교기는 FIN-/PB- 접두만 분류하므로 F14- 은 OTHER로 집계되고, 매트릭스가 `addedNames` 전원이 `F14-` 접두임을 별도 강제) · 신규 실패 0 · 기존 실패 해소 0 · 누락 0. `--test-force-exit` 미사용 · registry ok=true(229=229) · 취약 파일 선언 시험 누락 0(`results/force-exit-registry-check.json`).
- **골든63**: R14-G 기준 대비 `changedDocs 0 · changedFields 0`.
- 지정 30시험 + 최종 unit sanity 29시험(`results/final-unit-sanity.json`) 재실행 — 전건 예상 상태(§0). 최종 unit sanity 는 parse-golden-corpus(146.6s)를 제외한 목록(최종 클린 빌드 뒤 재확인).

## 4. 실 PG18.7(127.0.0.1:55479) DB54 51파일 (3배치 20/23/8, 타이머 unref 하네스)

- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0** (배치 시간 256.7s / 253.1s / 110.0s).
- 배치 식별자(EXT-R13-M02): 배치별 `--tag db54-batch1/2/3` 로 분리 실행해 요약 tag 가 **고유**(`tagMismatch []` · `duplicateRawTags []`). `batchServerLog` 3종 `postgres-server-batch-20261231-225036.log`/`…225457`/`…225655`, `finishedAt` 3종 단조 증가.
- 서버 로그 스캔(`results/db54-server-log-scan.json` `0b5a62a0…`): `57014` 0 · `deadlock` 0 (배치 서버로그 3종 + TAP 51전수). 타이머 unref **70줄**(`logs/db54-timer-unref.jsonl`, setTimeout 42 · setInterval 28; 로그 전체 72줄 중 2줄은 배치3 이후 단독 재실행 `verify-power-map-rerun` 몫으로 집계 밖).
- 실패 시그니처 vs R14-G(`results/db54-failure-signatures-vs-r14g.json` `1f4d8ec2…`): 실패 이름 **52/52 동일**, 신규 0·해소 0, 날짜정규화 **51/52** · strict **51/52** — 다른 1건은 기존 실패 `세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`(admin-power-map-api.test.mjs)의 단언 상세 차이(R14-G 배치 기록 `assert.ok(edge)` vs R15-G 배치 `'유상증자 대량 근거 100' vs '501'`). 같은 R15-G 트리에서 이 파일을 단독 재실행하면 배치 상세가 그대로 재현되고(`isolatedRerunMatchesR15gBatch true`), 그 상세는 R13-G 배치 기록과도 같다(`isolatedRerunMatchesR13GBaseline true` · `r13gBaselineMatchesR15gBatch true` · `batchRunDiffersFromBaseline true`; `results/db54-signature-transient-confirmation.json`). power-map 라우트는 R15-A 변경 함수(`assessFinancialConsistency` 계열)를 호출하지 않으며 shared.ts 에서 가져오는 것은 변경되지 않은 보조 함수들이다 — DB 행 순회 순서에 의존하는 기존 실패의 비결정적 상세 차이로 판정하고 매트릭스 계약에 그 확인 파일을 결박했다.
- **D-045(security-chokepoints)**: 이번 실행에서 `6/6` **첫 시도 PASS**(재시도 없음).
- 리듀서는 배치별 `results/db54-batch1/2/3/` + 병합 `results/db54-final/` 에 보존.

## 5. R15-A · R15-B · R15-C 표적 (실 PG+HTTP, 최초·최종 클린 재빌드 뒤 동일)

### 5.1 R15-A (`PRODUCT-FINANCIAL`)
- 단위: **신규 시험 18/18**(`d03-r15a-financial-range-exactness.test.mjs` — F14-01~18) · R14-A 20/20 · R13-A 22/22 · R12-A ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20.
- HTTP `r15a_verify`: **6/6 (15/15 checks)** — FIN-H11(F14-05 FIN-H06 실현 최대 270억 vs 완화 540억 분리) · FIN-H12(F14-06 WITHIN) · FIN-H13(경계 200억 WITHIN) · FIN-H14(199억 DEFINITE_EXCESS) · FIN-H15(배정 0건 UNKNOWN·최대 숫자 문구 차단) · FIN-H16(원본 증거 분리 + 확인 저장 후 GET 재조회 보존). 최종 클린 재빌드 뒤 `r15a-fs` 6/6.
- HTTP `r14a_verify` default **4/4 (12/12)** · budget3 **1/1 (4/4)** · `r13a_verify` **14/14 (26/26)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최종 클린 재빌드 뒤(`*-fs`) 모두 동일.
- 변이 `MUT-R15A-01~15`(R15-A 패키지): **14 KILLED · `MUT-R15A-09` 생존 공개**(이중 방어, `results/mutations-r15a.json` `4341e77d…` 인용).

### 5.2 R15-B (`OPERATIONAL-CUTOVER`)
- **RB-146~159 14/14** — EXT-R14-06(손상 v3 RESTORE 대상 접수번호·공시 ID 신원 입증, 원본 귀속 대조) · EXT-R14-07(commitOutcome 닫힌 허용목록·권한 불변식·rollbackAllowed 강하) · EXT-R14-08(fallback 2단계 수명주기·durable 분리) · EXT-R14-09(전체 출력 공유 마감시간·runId 재대조).
- **RB-120~145 26/26** · **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74** → **RB-01~145 146/146** → **RB-01~159 160/160** — 모두 최종 R15-G v3 통합 트리(`/workspace/.tmp/d03_r15g/dart`, api dist 194파일)에서 실행. `r14b`·`r13b` 하네스는 R15-B 적응본(`R15B_EXPECT_TOOL_VERSION=r15b-1` 분기)으로 실행. `rb-r15b`, `rb-r14b` 결과의 `guardSha256` = `4183a264…`.
- **IS TRUE CHECK 10/10**(`results/ext-r7-15-check-truth.json` `42647fe6…`: newAllMatch true · oldAllMatch false — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치 · tablesAfterReset 45 · leftoverScratchTables []; 신규·기존 CHECK 각 10행).
- 최종 클린 재빌드 뒤 `rb-r15b-fs` 14/14 · `rb-r14b-fs` 26/26 · `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **160/160** 재확인, IS TRUE CHECK 10/10 재확인. 가드 sha `4183a264…` 유지, `operationalCutoverReady=false`.
- 변이 `MUT-R15B-01~17`(R15-B 패키지): **16 KILLED · `MUT-R15B-12` 생존 공개**(`results/mutations-r15b/summary.json` `69425790…` 인용).

### 5.3 R15-C (`EVIDENCE-ASSURANCE`)
- 아래 §8 참조.

## 6. Chromium 관리자 종단

- **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 기록(8/4/12건).
- 대표 PNG: `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` → `/workspace/downloads/d03-r15g-admin-final.png` (sha256 `0d167c40…`).

## 7. 변이 (투명 고지)

| 세트 | 등록 | KILLED | SURVIVED(공개) | 원복 | 출처 |
|---|---:|---:|---:|---|---|
| R15-A (`MUT-R15A-01~15`) | 15 | **14** | 1 (`MUT-R15A-09`, 이중 방어) | 15/15 `restoredIdentical` · shared.ts `df9e909a…` | R15-A 패키지 인용 |
| R15-B (`MUT-R15B-01~17`) | 17 | **16** | 1 (`MUT-R15B-12`, `SURVIVED_REDUNDANT_DEFENSE_CANDIDATE`) | before==after `4183a264…` | R15-B 패키지 인용 |
| **합계** | **32** | **30** | **2 (공개)** | 전건 원본 동일 | R15-G 통합 라운드 신규 변이 실행 0 |

## 8. R15-C 게이트 평가기·자체시험·최종 매트릭스 (기준선/후보 분리)

- `results/r15g-full-evaluation.json` (`e39ef356…`; R15-G 패키지에서 `scripts/gate_evaluator_r15.py --root <동결 R10-G> --mode FULL --candidate-stage R15`, `logs/r15g-gate-evaluation.log`):
  - **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · `failedGatesContract.valid=true` · `failedGatesContract.errors []`
  - 상태 분포: `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET`
  - **`allPass` 키 없음**(중첩 포함) · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`
- **기준선 분리** — 평가기 출력 최상위:
  - `evaluationSubject = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"`
  - `evaluatedBaseline = { baselineId: "R10-G-FROZEN-EVIDENCE-20261230", evidenceCommit: "6214bcf5…", evaluatedRootTreeDigest: "bd5f115a…", evaluatedRootFiles: 1676, gateContractSha256: "114f9b64…", evaluatorSha256: "7ea9ebcd…" }`
  - `currentCandidateEvaluation.status = "NOT_ASSESSED_BY_BASELINE_EVALUATOR"` (`evidenceRootId = R15-CURRENT-CANDIDATE`, `evidenceCommit: null`, `candidateGateResultsIncluded: false`, `separateEvaluationRequired: true`)
  - `evidencePathContract.namespacesDistinct=true` · 게이트 39건 `evidencePathErrors=[]` · `canonicalEvidencePathErrors=[]` · `canonicalBindingEnforced=true`
- **자체시험 GT-01~66**: R15-G 패키지 `scripts/gt_self_test_r15.py` 로 동결 R10-G 루트에 재실행(`logs/gt-selftest-rerun.log`) → **66/66 DETECTED · 82 subcase** (GT-01~16 16/16·18 · GT-17~32 16/16·28 · GT-33~46 14/14·16 · GT-47~53 7/7·7 · GT-54~60 7/7·7 · GT-61~66 6/6·6) · `cleanControl` 통과 · `behaviorAssurance` 불리언 **33개 전부 true** + `literalPassPatternMatches 0` · `realEvidenceUnchanged true`(root digest `bd5f115a…` 전후 동일). 재실행 산출물 6묶음(`results/gt-*.json`)을 G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(G38 VERIFIED).
- **매트릭스 자기시험 CG-01~26**: `--cg-selftest` 실행(`logs/cg-selftest-r15g.log`, `results/cg-selftest-r15g.json` `362b8786…`) → **26/26 계약 충족** · `detectedCount 24` · `evaluatorErrorClassified 1`(CG-23) · `wrongTargetNotCounted 1`(CG-24) · `baselineCleanAccepted true` · `candidateEvidenceUnchanged true` · `originalInputUnchanged true`. 각 변조의 첫 검출 사유가 해당 계약(DB54 행 누락/중복/파일 집합 대체/음수 카운터/dart-template/집계변경, HTTP 내부 단언 누락·개별 check 실패·caseId 중복·요약 타입·개별 변이, RB 요약·가드 sha, Chromium 실패, 후보 tree 불일치, 지문 선후, 기준선 이름 불일치, 노드 그룹 누락, 골든 기준선 교체·지문 누락·문서 신원 변경, 증거 루트 식별 불일치)로 표면화됨. 자기시험 중 산출 로그는 패키지 루트 밖에서 받아 `candidateEvidenceUnchanged` 를 훼손하지 않도록 했다(첫 시도에서 로그를 `logs/` 로 직접 받아 digest 가 변해 `allPassed false` → 로그를 루트 밖으로 받아 재실행해 26/26 `allPassed true`).
- **`FINAL-GATE-MATRIX.json`** (`8f683e91…`, 생성 23:16:32 — 후보 cleanup 23:14:00 **이후**):
  - `unitStates.R15-A.state = "VERIFIED"`: 단위 시험 7파일(R15-A 18 · R14-A 20 · R13-A 22 · ZK 19 · ZJ 9 · OW 10 · HB 7) · HTTP 7종 post/fs 및 post↔fs 일치 · 변이 14/15(생존 공개 · shared.ts sha) · 전체 node(1,714/1,628/75/11 · added 18 F14 · failNameNew 0 · failCauseNew 0) · 골든63 R14-G→R15-G 0/0 · DB54 동적 합산 계약 일치·이름 52/52 동일·tag 고유·transient 확인
  - `unitStates.R15-B.state = "VERIFIED"`: RB 18개 결과 파일의 정규화 ID 정확 집합과 체크별 pass · 합계 74/74·107/107·120/120·146/146·**160/160**(post+fs) · `guardSha256 == 실제 rollback_guard.mjs sha == 4183a264…` · IS TRUE CHECK 10/10 · 변이 16/17(생존 공개) · `operationalCutoverReady=false`
  - `unitStates.R15-C.state = "EVIDENCE_CONDITIONS_MET"`: r15g FULL 39/39·evidenceConsistent·failedGatesContract · 평가기/러너/빌더/비교기/계약 SHA 결박 · evaluatedBaseline 동결 루트 일치 · 후보 블록 분리 · 경로 오류 0 · 자체시험 66/66(82 subcase)·behavior 33 true · CG 26/26
  - `currentCandidateVerification.verificationState = "VERIFIED"`: candidate commit/tree(`d3090bee…`/`47270803…`) · patch-verification(1505/110/2/2/110, DDL 0, overlap 0, delta·cumulative clean apply = candidate tree, r14g cumulative → `617ef63c…`, guard patch `4183a264…`) · fingerprint(1,803=1,505+194+104, stamp 정규화=first raw, source diff 0) · first-frozen 무결 · manifest 4종 1,803줄 · tsc 4 rc 0 · build-summary(194/104, clean rebuilds rc 0, candidate tree/commit) · force-exit registry(229=229, equalsSummary) · final unit sanity · Chromium 3종(15/25/20, consoleErrors 0) · timeline 선후·cleanup timeline 일치 · boundary(제품 repo 불변, 입력 21 match, 동결 32 rc 0) · cleanup(tmp 삭제·포트 해제·postmaster 없음) · DB54 스캔(57014 0·deadlock 0·unref 70=42+28·D-045 6/6 retry 0) · 변이 30/32(2 생존 공개)
  - `evidenceConfirmation`: `matrixGeneratedAt 23:16:32` · `candidateBoundaryCheckedAt 23:08:46` · `candidateCleanupCompletedAt 23:14:00` · `candidateResourceAccountingMeasuredAt 23:10:58` · `matrixGeneratedAfterCandidateCleanup true` (EXT-R13-M06)
  - 최상위: `approvalIssued=false` · `operationalCutoverReady=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 부재**(빌더 assert 로 중첩까지 보장) · `failClosed.errors []` · `evidenceInputs` 85건(파일별 sha256)
  - `db54Aggregate.observed` 는 생성 시점에 `logs/db54-batch1..3.out` 의 파일 행에서 100% 동적 합산(관측값 리터럴 0건), `expectedContract`·`comparison`·`batchComparison` 은 별도 블록.
  - `allPassScope`: 결정 JSON allPass 키 0건, check-scoped allPass 2건(`results/patch-verification.json`, `results/manifest-contract-check.json`)만 별도 열거.
  - `wordingConsistency`: verdict `CONSISTENT` · 모순 문구 0건 · 정본 문구 = "R15-A delta = 2 files: 1 modified (shared.ts) + 1 new test file (d03-r15a-financial-range-exactness.test.mjs); cumulative vs HEAD = 110 files = R14-G 109 + 1 new test file".
  - `executionLineage`: 선동결 dist(298파일=api 194+admin 104) vs R15-A 신규 단위시험의 별도 임시 esbuild 번들(`.r15a-shared-<pid>.mjs`, 델타 패치 L1217·1223·1230·1232, `usesFrozenDist=false`) 분리 기록.

## 9. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 제품 저장소 쓰기·커밋·푸시·PR 0.
- 입력 21종 sha 일치, 동결 32폴더(R7-G~R14-C + R14-G + R15-A/B/C) **15,171줄** `sha256sum -c` FAILED 0(`results/boundary-check.json` `fe8d703f…`).
- 정리 전 자원(1회 실측, 23:10:58): **1,143,431,024 B(1.065 GiB) · 47,993파일** — **한계·투명 고지 §10-6 참조**(총계만 복원).
- PG 실행마다 `pg_ctl -m fast stop` rc 0 · **55479 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json` `0538f32c…`: completedAt 23:14:00, tmpDirExists false, ports 전부 true).
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

## 10. 한계·투명 고지 (`results/disclosures.json`)

1. **EXT-R7-16 / EXT-R7-19**: 기존 변이 재실행 필요 122건 미실행, 기존 127건 영향도 매트릭스 미갱신 — R15-G 통합 라운드에서 신규 변이 실행 0. R15-A(14/15 KILLED · `MUT-R15A-09` 생존) · R15-B(16/17 KILLED · `MUT-R15B-12` 생존)는 단위 패키지 산출물을 읽기 전용 증거로 인용했다.
2. **EXT-R7-17 / EXT-R7-20**: 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 3배치 범위 unref **70줄** 실측 기록(로그 전체 72줄 중 2줄은 단독 재실행 몫, 집계 밖).
3. **R15-A 변경 2파일**: `routes/admin/shared.ts`(+696/−80) + 신규 시험 1파일(F14-01~18). DDL 0건. R15-B/R15-C와 파일 겹침 0.
4. **R15-B `r15b-1` 별도 운영 도구**: `scripts/rollback_guard.mjs` 는 저장소 추적 파일이 아니라 누적/델타 패치에 포함되지 않음(패키지 `scripts/rollback_guard.mjs`·입력 `r15b-from-r14b.patch` 로 대표). `operationalCutoverReady` 는 항상 false.
5. **생존 변이 2건 공개**: `MUT-R15A-09`(이중 방어) · `MUT-R15B-12`(EAGAIN 경로의 마감 검사가 같은 절대 마감으로 계속 잡음 — `SURVIVED_REDUNDANT_DEFENSE_CANDIDATE`, 전역 동등성 미증명). 요구 32건 중 30 KILLED.
6. **산출물 3파일 재생성(투명 고지)**: `make_final_artifacts` 가 OUT/results 에 직접 쓴 `build-summary.json`·`disclosures.json`·`resource-accounting-pre-cleanup.json` 을 뒤이은 패키지 동기화(`rm -rf OUT/results` 후 BASE/results 복사)가 덮어써 유실했다. 정리 전에 재생성했고 — `build-summary`·`disclosures` 는 패키지 내 원본 로그·지문 매니페스트·patch-verification·DB54 증거에서 동일 내용으로 재생성했으며, `resource-accounting-pre-cleanup.json` 은 **측정 당시 stdout 총계(totalBytes 1,143,431,024 · filesTotal 47,993 · measuredAt 2026-12-31T23:10:58+09:00)만 복원**하고 하위 디렉터리별 내역(`subdirs`·`subdirFileCounts`)은 **유실되어 기록하지 않았다**(파일에 `recovery: RECOVERED_TOTALS_ONLY` 명시). 매트릭스의 `resourceAccounting` 블록도 이 복원 사실과 총계만 사용한다.
7. **DB54 실패 서명 1건 실행별 상세 차이**: 실패 이름 집합 52/52 동일, 서명 51/52 동일 + 1건(기존 실패, admin-power-map-api)을 단독 재실행에서 배치와 같은 상세로 확인하고 그 상세가 R13-G 배치 기록과도 같음(양방향 비결정 상세)을 확인했다(`results/db54-signature-transient-confirmation.json`). power-map 경로는 R15-A 변경 함수를 호출하지 않음. 매트릭스 계약은 이 확인 파일이 있을 때만 이 1건 차이를 허용한다.
8. **CG 자기시험 첫 시도 로그 위치**: 첫 실행에서 stdout 로그를 패키지 `logs/` 로 직접 받아 후보 루트 digest 가 변해 `candidateEvidenceUnchanged false`·`allPassed false` 가 됐고, 로그를 루트 밖에서 받아 재실행해 26/26 `allPassed true` 를 확인했다(최종 `logs/cg-selftest-r15g.log` 는 성공 실행 로그).
9. **D-045(security-chokepoints)**: 첫 시도 `6/6` PASS(재시도 없음).
10. **전체 node 신규 실패 0**: R14-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R15-A 신규 18건 추가 전부 PASS(그룹 경계 재분할로 그룹 내 배분이 332/663/389/330 으로 이동 — 비교기는 그룹을 식별자에서 제외).
11. **R15-C 판정기 계약**: 39게이트(G01~G39) 계약·고정 입력 목록은 R10-G 동결 시점 기준이며 동결 R10-G 루트를 대상으로 한다. 이 39/39 는 **평가기 회귀(evaluatedBaseline)** 이며 현재 R15 후보 안전성·승인·전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`). R15-G의 별도 후보 검증 실측은 `currentCandidateVerification`·`unitStates` 에 분리 기록했다.
12. **R15-C 자체시험 재실행**: GT-01~66을 R15-G 패키지에서 재실행해 산출물 6묶음을 새로 만들었고(generatedAt만 다름), G38이 SHA 결박으로 검증한다. 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
13. **EXT-R13-M04(identity 정상 대조군 금액 변경)**: Chromium identity 하네스는 R11-G 금액 조정본(`r5g_admin_identity_browser_r11g.mjs`)을 그대로 사용(제품 무수정) — 별도 보존은 제품 시험 자산 사안으로 미해소 인계.
14. **EXT-R13-M06 준수**: 이 R15-G 매트릭스는 후보 정리(`cleanup.json completedAt 23:14:00`) 이후 23:16:32에 생성됐고 `evidenceConfirmation` 에 두 시각을 분리 기록했다(빌더가 선후를 강제).
15. **매트릭스 빌더 적응**: `scripts/make_final_gate_matrix_r15g.py`(`1a175414…`)는 R15-C 입력 빌더(`b1626f9d…`, 원본 무수정)를 R15-G 증거 계약(단위 R15-A/B/C, R14-G→R15-G 골든 직접 비교, RB-01~159 160/160, R15-A/B 변이 생존 공개, R15-G 지문 1,803줄, 입력 21/동결 32)에 맞춰 적응한 R15-G 패키지 자체 스크립트다(표준 라이브러리만 사용하며 외부 실행 없음). R15-C 보고가 예고한 대로 "R15-A/R15-B 신규 패치 통합 후보는 R15-G 통합 단계에서 이 빌더를 다시 실행"해 달성했다.
16. **단일 `allPass` 없음** / **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB·IAAS 무접촉. `rhk103/DART-` 5폴더 v8.46 게시는 메인이 별도 실행.

## 11. 산출물 목록

```text
downloads/d03-p2r15-g-final-integrated-20261231/
  00-R15G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (3단위 분리 상태 + currentCandidateVerification + evaluatedBaseline/currentCandidateEvaluation + 게이트 평가 G01~G39, allPass 없음)
  r15-delta-from-r14g.patch               (2파일, 102,888 B, 52f2f106…)
  cumulative-r15-from-head.patch          (110파일, 2,490,949 B, 06d7e806…)
  results/  (r15g-full-evaluation.json · gt-01-16/17-32/33-46/47-53/54-60/61-66-selftest.json · cg-selftest-r15g.json · final-gate-matrix-r15g.json ·
             patch-verification.json · tsc-summary.json · build-summary.json · fingerprint-separation.json · manifest-contract-check.json ·
             first-frozen-integrity.json · full-node-test-summary.json · full-node-test-compare-vs-r14g.json · force-exit-registry-check.json ·
             golden63-compare-r14g-to-r15g.json · golden63-r15g.json · designated-regressions.json · final-unit-sanity.json ·
             db54-batch1/ db54-batch2/ db54-batch3/ db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r14g.json ·
             db54-signature-transient-confirmation.json · r15a-post/ r15a-fs/ · r14a-post/ r14a-fs/ r14a-budget3-post/ r14a-budget3-fs/ ·
             r13a-post/ r13a-fs/ · r12a-post/ r12a-fs/ · r11a-post/ r11a-fs/ · d10b-post/ d10b-fs/ ·
             rb-r15b-post/ fs/ · rb-r14b-post/ fs/ · rb-r13b-post/ fs/ · rb-r12b-post/ fs/ · rb-r11b-post/ fs/ ·
             r7c-rb/ r7c-fs/ · r8c-rb/ r8c-fs/ · r9c-rb/ r9c-fs/ · r10c-rb/ r10c-fs/ · ext-r7-15-check-truth.json ·
             r6b-browser/ · browser-history/ · identity-browser/ · mutations-r15a.json · mutations-r15b/ · probe-*.json ·
             boundary-check.json · disclosures.json · resource-accounting-pre-cleanup.json · execution-timeline.jsonl · cleanup.json)
  logs/     (tsc-* · build-api* · build-admin · apply-check-r14g/r15a · make-tree · cum/delta diff · golden63 · full-node-test-group_0..3 ·
             db54-batch1..3 · db54-timer-unref.jsonl · designated-run.out · r15a/r14a/r14a-budget3/r13a/r12a/r11a/d10b post·fs ·
             rb-*-post·fs · r6b-browser-run · browser-history-run · identity-browser-run · gt-selftest-rerun.log · r15g-gate-evaluation.log ·
             cg-selftest-r15g.log · matrix-generate-r15g.log · manifest-contract.out · boundary-check.out · setup_pg/initdb 등)
  scripts/  (make_final_gate_matrix_r15g.py(R15-G 적응본) · gate_evaluator_r15.py · gt_self_test_r15.py · golden63_compare_r15g.py ·
             cmp_full_tests_r15g.py · allpass_scope_check_r15c.py · relocation_check_r15c.py · make_patch_verification_r15g.py ·
             boundary_check_r15g.py · fp_separation_r14g.py · manifest_contract_check_r14g.py · capture_fp.py · first_frozen_integrity.py ·
             make_final_artifacts_r15g.py · regenerate_final_artifacts_r15g.py · cleanup_r14g.py · make_tree_r15g.sh ·
             tsc_build_first_r14g.sh · clean_rebuild_final_r14g.sh · run_full_tests.sh · make_full_summary_r14g.py · golden63_hashes.mjs ·
             run_designated_r14g.py · run_final_unit_sanity_r14g.py · db54_merge_and_signature_r14g.py · db54_signature_rerun_check_r14g.py ·
             finish_scan_and_mutations_r15g.py · run_http_all_r15g.sh · run_rb_all_r15g.sh · r13a_pg.py · r13a_run.py · r15b/r15a/r14a/r13a/
             r12a/r11a/d10b/r14b/r13b/r12b/r11b/r7c..r10c_rb_verify.mjs · r10c_check_truth.py · rollback_guard.mjs(r15b-1) ·
             rollback_guard_r14b-1-baseline.mjs · r11b_iso_pg.py · r11b_iso_runner.py · r6b_admin_consistency_browser.mjs ·
             r5g_history_browser.mjs · r5g_admin_identity_browser_r11g.mjs · egress/timer guards · setup_pg.py · check_force_exit_registry.py 등)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r15g-admin-final.png        (대표 스크린샷, 0d167c40…)
```
