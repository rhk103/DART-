# 🧩 D-03 P2-R13-G — 최종 통합·3단위 (`R13-A` · `R13-B` · `R13-C`) 검증 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R13-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r12-from-head.patch`(107파일) = R12-G 위에 **`R13-A`(`r13a-from-r12g.patch` 3파일)** 를 격리 트리 `/workspace/.tmp/d03_r13g/dart`에 **파일 겹침 0**으로 통합하고, **`R13-B`(`scripts/rollback_guard.mjs` `r13b-1`, 저장소 밖 운영 도구)** · **`R13-C`(게이트 판정기 `gate_evaluator_r13.py` · 자체시험 `gt_self_test_r13.py`)** 를 같은 산출물에 묶어 **EXT-R8-15 선동결 지문 first/final → 전체 `node --test`(227파일) → 골든63 → 실 PG18.7(`127.0.0.1:55473`) DB54 → R13-A/B 표적(HTTP·RB-107~119 13/13·RB-01~106 107/107·IS TRUE CHECK 10/10) → Chromium 관리자 종단 3종 → 신규 변이 32건 → R13-C 판정기 FULL(동결 R10-G 증거 루트 G01~G39) + `GT-01~53` 재실행** 검증을 완결했다.
- 입력 3트랙(읽기 전용 무수정, `SHA256SUMS` 각 `138/138` · `949/949` · `14/14` OK):
  - `R13-A` `PRODUCT-FINANCIAL` — `r13a-from-r12g.patch` 3파일 54,606 B `7955fc39f3e55ed2e5aac7c5b727fb65937562609549c60967fc776c07373602` · 신규 시험 `d03-r13a-physical-origin-feasible-min.test.mjs` `cf6ffbe1…` · `r13a_verify.mjs` `c00dfd4d…` · 후보 tree `56ebff83…`
  - `R13-B` `OPERATIONAL-CUTOVER` — `rollback_guard.mjs` `r13b-1` `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185` (기준선 `r12b-1` `be0c70f3…`) · `r13b-from-r12b.patch` `5024e0b8…` · `r13b_rb_verify.mjs` `919d002d…`
  - `R13-C` `EVIDENCE-ASSURANCE` — `gate_evaluator_r13.py` `6db27f5765802c7adac551f73733e42ee3df274d87181ef335d587276884bd73` · `gt_self_test_r13.py` `6a72bb2b0a5a0c8dd2e3e9820fd6f2f246b0a699a612f9ada61352c3c6a8e958`
  - 기준선 `R12-G` 누적 패치 `29c75c03…` (tree `caaea2b1…`) · `golden63-r12g.json` `f72b572a…` · 감사 원문 v8.43 `d418ab1f…` · 동결 `R10-G` 증거 루트 tree digest `bd5f115a…`(1,676파일)
- 산출물: `/workspace/downloads/d03-p2r13-g-final-integrated-20261231/` — 본 보고서, `FINAL-GATE-MATRIX.json`(3단위 분리 상태 + 게이트 평가 + 기준선/후보 분리), `r13-delta-from-r12g.patch`(3파일 · 54,606 B · `7955fc39…`), `cumulative-r13-from-head.patch`(108파일 · 2,371,864 B · `d8b291d0…`), `results/`·`logs/`·`scripts/`, `SHA256SUMS.txt`(자기 제외, 전수 OK)
- 대표 스크린샷: `/workspace/downloads/d03-r13g-admin-final.png` — sha256 `53c267138b61f61c967c3b7a7d70c92a6d4233753bbd641f05acce2a66c519b6` (= `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55473`**, role/db `r13g_test`, 45테이블, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r13g`(완료 후 삭제·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(제품 HEAD `git archive`, tree `95eee996…`, 1,440) → `r12g`(`cumulative-r12-from-head.patch`, 107파일, 1,502, tree `caaea2b1…`) → `r13a`(`r13a-from-r12g.patch`, 3파일: 수정 2 + 신규 시험 1, **1,503 추적파일**). 후보 commit `ae8cac8f78579fe957e6f7ac8a781ff16e34d138`, tree **`56ebff8332fdf44d8ba112a1b6ccda9d5e851abd`**(= R13-A 후보 tree와 일치). HEAD 대비 **108파일**(107 + 신규 시험 1), R12-G 대비 delta **3파일**, DDL/SQL 변경 **0**, **3단위 파일 겹침 0**(R13-A 3 · R13-B guard 1(저장소 밖) · R13-C 스크립트 2(저장소 밖)) |
| 산출 패치 | `r13-delta-from-r12g.patch` 3파일 · 54,606 B · `7955fc39…`(= 입력 `r13a-from-r12g.patch`와 바이트 동일) · `cumulative-r13-from-head.patch` 108파일 · 2,371,864 B · `d8b291d0b16579f644b2f639e1b9dc01ebf9dbbc243e17d9728ba334ab56783d`. 깨끗한 r12g에 delta 적용 tree = 깨끗한 HEAD에 cumulative 적용 tree = 후보 tree `56ebff83…` (diff 0). r12b-1 가드에 `r13b-from-r12b.patch` 적용 sha = `49eeea79…` (`results/patch-verification.json` allPass true) |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api 빌드 rc 0 **194파일** (`version=20261231-0837 commit=ae8cac8 buildTime=2026-12-31T08:37:13+09:00`; 원복 뒤 클린 09:05:11 / 09:05:14) · admin `vite build` rc 0 **104파일** |
| 지문 4값 (EXT-R8-15) | 1,801파일(소스 **1,503** + api 194 + admin 104). **first raw `7091ccd4b805872603215db78f2dc0e448732fe643afa348ddfa20a0b385d3ff`**(08:37:28, 빌드 직후 선동결 · 08:37:34 읽기전용 동결) · final raw `44d3a1207e9451d11252c41bb01317bf304c55b80b67d65513256991a4a023a8` · **스탬프 정규화 `7091ccd4…` = first raw (194/194)** · 경로+스탬프 `0f23949343578b0cc1f38930c9162c67a623b2d1e794dbd64eaaba7bf4f3c34f`(경로 의존 api 58 · admin 0) · `manifest-contract-check.json` allPass true · 동결 사본 api 194/admin 104 무변경(`first-frozen-integrity.json`) |
| 전체 `node --test` | 4분할(**227파일**) **1,676 · 1,590 PASS · 75 FAIL · 11 SKIP**. R12-G(226파일 1,654/1,568/75/11) 대비 추가 **22**(R13-A 신규 시험 FIN 13 + PB 9, 전부 PASS)·누락 0. **신규 실패 0건** · 해소 0. `--test-force-exit` 미사용, registry ok=true(227=227) |
| 골든63 | vs R12-G `changedDocs 0 · changedFields 0` (`results/golden63-compare.json`) |
| 지정 회귀(단위 28종) | **R13-A 신규 22/22** · ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 기존 의도적 v3 전환 그대로) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · **실패 이름·서명 R12-G와 52/52 동일**(신규 0·해소 0, 날짜정규화 52/52 · strict 52/52) · 배치별 서버 로그 3종 보존(08:48:39 / 08:53:02 / 08:54:59) · 타이머 unref **70줄 실측**(setTimeout 42 · setInterval 28) · **D-045(security-chokepoints) 6/6 첫 시도 PASS(재시도 없음)** |
| R13-A 표적 | 단위 **신규 22/22** · R12-A ZK **19/19** · HTTP `r13a_verify` **14/14 (26/26 checks)** · `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최초·최종 클린 재빌드 뒤 모두 동일(`r13a-fs` 14/14·`r12a-fs` 17/17·`r11a-fs` 9/9·`d10b-fs` 18/18) |
| R13-B 표적 | 최종 R13-G v3 통합 트리에서 **RB-107~119 13/13** · **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(17+18+21+18) = **RB-01~106 107/107** · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false) · 가드 `r13b-1` `49eeea79…` · 최종 클린 재빌드 뒤 13/13·107/107·10/10 재확인 · `operationalCutoverReady=false` |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r13g-admin-final.png` (identity 하네스는 R11-G 금액 조정본 그대로 사용 — §10-5) |
| 신규 변이 32건 | **R13-A 16/16 KILLED**(survived 0 · anchorFail 0 · buildFail 0 · 원복 16/16 · cleanRebuildRc 0) + **R13-B 16/16 KILLED**(survived [] · restoredIdentical true, 원본=`49eeea79…`=최종) = **32/32 KILLED**, 전건 원복 |
| R13-C 판정기·GT | `gate_evaluator_r13.py` FULL(동결 R10-G 루트, G01~G39) **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · 상태 분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · `failedGatesContract.valid=true` · **`GT-01~53 53/53 DETECTED (69 subcase)`** 패키지에서 재실행 · G38 VERIFIED · `evaluatedBaseline` = `R10-G-FROZEN-EVIDENCE-20261230` / `currentCandidateEvaluation.status` = `NOT_ASSESSED_BY_BASELINE_EVALUATOR` |
| `FINAL-GATE-MATRIX.json` | 3단위 분리 상태: **R13-A `VERIFIED` · R13-B `VERIFIED` · R13-C `EVIDENCE_CONDITIONS_MET`** + `evaluatedBaseline` · `currentCandidateEvaluation` · `currentR13CandidateVerification`(R13-G 별도 통합 검증) 분리 기재 + 게이트 평가 전체(G01~G39), `allPass` 키 중첩까지 부재, `approvalIssued=false`, `operationalCutoverReady=false` |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 12종 sha 일치 · 동결 24폴더(R12-G 포함)·**11,102줄** `sha256sum -c` FAILED 0 · PG 종료 · **55473 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r13g` 삭제 완료 |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` (tree `95eee996…`) | 1,440 |
| 1 | `r12g` | `cumulative-r12-from-head.patch` (`29c75c03…`, 107파일) · tree `caaea2b1…` | 1,502 |
| 2 | `r13a` | `r13a-from-r12g.patch` (`7955fc39…`, 3파일: 소스 1 + 시험 갱신 1 + 신규 시험 1) · tree `56ebff83…` | **1,503** |
| 3 | `r13b(ops)` | `r13b-from-r12b.patch` on `r12b-1` guard → `r13b-1` `49eeea79…` (저장소 밖 운영 도구) | — |
| 4 | `r13c(scripts)` | `gate_evaluator_r13.py` · `gt_self_test_r13.py` (운영 평가지) | — |

- R13-A delta 3파일: `artifacts/api-server/src/routes/admin/shared.ts`(수정) + `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs`(픽스처 갱신) + `artifacts/api-server/test/d03-r13a-physical-origin-feasible-min.test.mjs`(신규). 수정 2파일은 모두 R12-G에서 이미 변경된 파일과 동일 집합(HEAD 대비 108 = 107 + 신규 시험 1).
- **3단위 파일 겹침 0**: R13-A 3파일 ∩ R13-B 0 ∩ R13-C 0 (R13-B·R13-C 는 저장소 추적 파일 밖).
- 산출 패치 검증(`results/patch-verification.json` allPass true): 깨끗한 HEAD + cumulative → tree `56ebff83…` ; 깨끗한 r12g + delta → tree `56ebff83…` ; r12b-1 가드 + r13b patch → `49eeea79…` ; 제품 repo head/tree 무변경. `r13-delta-from-r12g.patch`는 입력 `r13a-from-r12g.patch`와 바이트 동일.

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B(`results/tsc-summary.json`), api 최초 빌드 194파일·admin 104파일(`results/build-summary.json`).
- 지문 4값(`results/fingerprint-separation.json`): raw first `7091ccd4…`, raw final `44d3a120…`, 스탬프 정규화 `7091ccd4…`(= first raw, 194/194), 경로+스탬프 `0f239493…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,801줄(소스 1,503 + api 194 + admin 104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**(`results/execution-timeline.jsonl`, `results/fingerprint-timeline.jsonl`): 통합·적용 08:36:11 → tsc 08:37:13 → 최초 api 빌드 08:37:14 → admin 빌드 08:37:23 → **first 지문 08:37:28 → first dist 동결 08:37:34 → 전체 node test 시작 08:37:37** → 골든63 08:41:55 → 지정 단위 08:44:26 → DB54 08:48:43 / 08:53:06 / 08:55:03 → R13-A/B 표적 08:55~08:57 → Chromium 08:57:56 / 08:59:32 / 09:01:09 → 변이 09:01:46 / 09:05:07 → 클린 재빌드 09:05:13 / 09:05:16 → **final 지문 09:05:24** → 최종 PG sanity·final unit 09:07:24 → 경계 09:10:01 → 자원 실측 09:10:40 → 정리 09:11:01.

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 227파일: **1,676 · 1,590P · 75F · 11S**. 그룹별 326(306/20/0), 632(589/34/9), 399(387/10/2), 319(308/11/0). R12-G 대비 **추가 22건은 R13-A 신규 시험 파일 전부 PASS**(`results/full-node-test-compare-vs-r12g.json` `addedNames` 22: FIN-01~08·FIN-04a~e 13 + PB-U01~U09 9) · 신규 실패 0 · 기존 실패 해소 0 · 누락 0. `--test-force-exit` 미사용 · registry ok=true(227=227) · 취약 파일 선언 시험 누락 0(`results/force-exit-registry-check.json`).
- **골든63**: R12-G 기준 대비 `changedDocs 0 · changedFields 0`.
- 지정 28시험 + 최종 unit 27시험(`results/final-unit-sanity.json`) 재실행 — 전건 예상 상태(§0). 최종 unit 27시험은 parse-golden-corpus(133s)를 제외한 목록(최종 클린 빌드 뒤 재확인).

## 4. 실 PG18.7(127.0.0.1:55473) DB54 51파일 (3배치 20/23/8, 타이머 unref 하네스)

- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0** (배치 시간 246.3s / 242.9s / 108.5s).
- 배치별 서버 로그 3종: `results/db54-final/postgres-server-batch-20261231-084839.log` / `…085302.log` / `…085459.log`; `results/db54-server-log-scan.json` — `57014` 0 · `deadlock` 0 (배치 로그 3종 + TAP 51전수). 타이머 unref **70줄**(`logs/db54-timer-unref.jsonl`, setTimeout 42 · setInterval 28).
- 실패 시그니처 vs R12-G(`results/db54-failure-signatures-vs-r12g.json`): 실패 이름 **52/52 동일**, 신규 0·해소 0, 날짜정규화 **52/52** · strict **52/52** (변경 서명 0).
- **D-045(security-chokepoints)**: 이번 실행에서 `6/6` **첫 시도 PASS**(재시도 없음).

## 5. R13-A · R13-B · R13-C 표적 (실 PG+HTTP, 최초·최종 클린 재빌드 뒤 동일)

### 5.1 R13-A (`PRODUCT-FINANCIAL`)
- 단위: **신규 시험 22/22**(`d03-r13a-physical-origin-feasible-min.test.mjs` — FIN 13 + PB-U 9) · R12-A ZK **19/19** · ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20.
- HTTP `r13a_verify` **14/14 (26/26 checks)** — PB-X01~X08(물리 `receipt_no`·`disclosure_id` 변조 7건 → 500 전체 원복 · 정상 3자 일치 200) · FIN-H01~H05(최소 160억/180억/180억 반례 + 기존 70/90/180억·같은 그룹 중복 제거 유지). 최종 클린 재빌드 뒤 `r13a-fs` 14/14(26/26).
- HTTP `r12a_verify` **17/17 (37/37 checks)** · `r11a_verify` **9/9 (19/19 checks)** · `d10b_verify` **18/18 (41/41 checks)** — 최종 클린 재빌드 뒤 `r12a-fs` 17/17 · `r11a-fs` 9/9 · `d10b-fs` 18/18.
- 변이 `MUT-R13A-01~16` **16/16 KILLED** — 단위 12건(FIN-04a~d·PB-U02~U09 등 해당 케이스) + HTTP 재빌드 4건(04·14·15·16: `mut-MUT-R13A-04/14/15/16/`). 전건 원본 복원 sha 일치 · 클린 재빌드 rc 0.

### 5.2 R13-B (`OPERATIONAL-CUTOVER`)
- **RB-107~119 13/13** — EXT-R12-01(해독 함수 부재·비함수·예외 → `ENV_CONTRACT_MISSING`, DB 무변경) · EXT-R12-02(origin 불일치·타 공시·RESTORE 계보 → provenance 강제 격리, `--allow-untrusted` 로도 차단) · EXT-R12-04/05(상태 필드 의미·재대조 파생 전 분기 통일) · EXT-R12-06(완전 출력·fallback·초기 예외 상태 계약 JSON) · EXT-R12-M04(설명·`TOOL_VERSION=r13b-1`).
- **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18) → **RB-01~106 107/107** — 모두 최종 R13-G v3 통합 트리(`/workspace/.tmp/d03_r13g/dart`, api dist 194파일)에서 실행.
- **IS TRUE CHECK 10/10**(`results/ext-r7-15-check-truth.json`: newAllMatch true · oldAllMatch false — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치 · tablesAfterReset 45 · leftoverScratchTables []; 신규 CHECK 10행 · 기존 CHECK 10행).
- 최종 클린 재빌드 뒤 `rb-r13b-fs` 13/13 · `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **120/120** 재확인, IS TRUE CHECK 10/10 재확인. 가드 sha `49eeea79…` 유지, `operationalCutoverReady=false`.
- 변이 `MUT-R13B-01~16` **16/16 KILLED** — 변이별 RB-107~119 실패 케이스가 표적과 일치, 원본 바이트 복원 `49eeea79…` 일치(`results/mutations-r13b/summary.json`).

### 5.3 R13-C (`EVIDENCE-ASSURANCE`)
- 아래 §8 참조.

## 6. Chromium 관리자 종단

- **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 기록(8/4/12건).
- 400 응답 본문에서 금융 정합성 서술 문구가 실제 화면·응답에 반영됨을 확인.
- 대표 PNG: `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` → `/workspace/downloads/d03-r13g-admin-final.png` (sha256 `53c26713…`).

## 7. 신규 변이 32건 전수

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | BUILD_FAIL | 원복 |
|---|---:|---:|---:|---:|---:|---|
| R13-A (`MUT-R13A-01~16`) | 16 | **16** | 0 | 0 | 0 | 원복 16/16 · cleanRebuildRc 0 |
| R13-B (`MUT-R13B-01~16`) | 16 | **16** | 0 (survived []) | 사전검사 OK | — | `49eeea79…`=최종 (`restoredIdentical true`) |
| **합계** | **32** | **32** | **0** | — | — | 전건 원복 |

## 8. R13-C 게이트 평가기·자체시험·최종 매트릭스 (기준선/후보 분리)

- `results/r13g-full-evaluation.json` (R13-G 패키지에서 `scripts/gate_evaluator_r13.py --root <동결 R10-G> --mode FULL` 실행, `logs/r13g-gate-evaluation.log`):
  - **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []` · `failedGatesContract.valid=true` · `failedGatesContract.errors []`
  - 상태 분포: `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET`
  - **`allPass` 키 없음**(중첩 포함) · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`
- **기준선 분리(EXT-R12-M03)** — 평가기 출력 최상위:
  - `evaluationSubject = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"`
  - `evaluatedBaseline = { baselineId: "R10-G-FROZEN-EVIDENCE-20261230", evidenceRootId: "R10-G-FROZEN-EVIDENCE-20261230", baselineKind: "HISTORICAL_FROZEN_EVIDENCE_REGRESSION", baselineEvidencePath: "evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/results/gate-contract.json", evidenceCommit: "6214bcf597281a0507a32bf42e4d4254538d18f3", evaluatedRootTreeDigest: "bd5f115a…", evaluatedRootFiles: 1676, gateContractSha256: "114f9b64…", evaluatorSha256: "6db27f57…" }`
  - `currentCandidateEvaluation = { status: "NOT_ASSESSED_BY_BASELINE_EVALUATOR", evaluated: false, evidenceRootId: "R13-CURRENT-CANDIDATE", currentCandidateEvidencePath: "evidence-roots/R13-CURRENT-CANDIDATE/NOT_ASSESSED_BY_BASELINE_EVALUATOR", evidenceCommit: null, candidateGateResultsIncluded: false, separateEvaluationRequired: true }`
  - `currentR13CandidateVerification` (판정기 자리표시: `evaluated:false`) — R13-G 통합 검증 실측은 `FINAL-GATE-MATRIX.json`의 같은 이름 블록에 별도 기록
  - `evidencePathContract = { schema: "d03-r13c-evidence-path-binding-v1", evidenceRootId: "R10-G-FROZEN-EVIDENCE-20261230", currentCandidateEvidenceRootId: "R13-CURRENT-CANDIDATE", namespacesDistinct: true, … }` · 게이트 39건 각각 `evidenceRootId`·`qualifiedEvidence` 부착
- **자체시험 GT-01~53**: R13-G 패키지 `scripts/gt_self_test_r13.py` 로 동결 R10-G 루트에 재실행(`logs/gt-selftest-rerun.log`) → **53/53 DETECTED · 69 subcase** (GT-01~16 16/16·18 subcase · GT-17~32 16/16·28 · GT-33~46 14/14·16 · GT-47~53 7/7·7) · `cleanControl` 통과 · `behaviorAssurance` 불리언 26개 전부 true + `literalPassPatternMatches 0` · `realEvidenceUnchanged true`(root digest `bd5f115a…` 전후 동일). 재실행 산출물(`results/gt-01-16-selftest.json` · `gt-17-32` · `gt-33-46` · `gt-47-53`)을 G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(G38 VERIFIED).
- **`FINAL-GATE-MATRIX.json`**: 위 평가 결과를 `gateEvaluation` 으로 담고, 3단위 상태를 분리 기록:
  - `unitStates.R13-A.state = "VERIFIED"` (신규 22/22·ZK 19/19·HTTP r13a 14/14(26/26)·r12a 17/17·r11a 9/9·d10b 18/18·변이 16/16·전체 node 추가 22 전부 PASS·신규 실패 0·골든 0/0·DB54 실패 이름 52/52 동일)
  - `unitStates.R13-B.state = "VERIFIED"` (RB-107~119 13/13·RB-01~106 107/107·최종 클린 재빌드 뒤 120/120·IS TRUE CHECK 10/10·변이 16/16·`operationalCutoverReady=false`)
  - `unitStates.R13-C.state = "EVIDENCE_CONDITIONS_MET"` (39/39·evidenceConsistent·GT-01~53 53/53(69 subcase)·approvalIssued false·기준선/후보 분리 필드·evidencePathContract.namespacesDistinct true)
  - **기준선/후보 분리 기재**: 최상위 `evaluatedBaseline`(동결 R10-G 평가기 회귀) · `currentCandidateEvaluation`(기준선 평가기는 현재 R13 후보를 평가하지 않음) · `currentR13CandidateVerification`(R13-G 격리 통합 트리에서 별도 수행한 R13 후보 검증 실측 — 승인·전환 준비 아님)
  - 최상위: `approvalIssued=false` · `operationalCutoverReady=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 부재**(빌더 assert 로 중첩까지 보장)

## 9. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 제품 저장소 쓰기·커밋·푸시·PR 0.
- 입력 12종 sha 일치, 동결 24폴더(R7-G~R12-C + R12-G + R13-A/B/C) **11,102줄** `sha256sum -c` FAILED 0(`results/boundary-check.json`).
- 정리 전 자원: 총 **1,137,981,699 B(1.06 GiB) · 48,359파일** (`results/resource-accounting-pre-cleanup.json`, 1회 실측 — 연속 표본 아님). PG 실행마다 `pg_ctl -m fast stop` rc 0 · **55473 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json`).
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

## 10. 한계·투명 고지 (`results/disclosures.json`)

1. **EXT-R7-16 / EXT-R7-19**: 기존 변이 재실행 필요 122건 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번엔 신규 **32건**(R13-A 16 + R13-B 16)만 전수 실행.
2. **EXT-R7-17 / EXT-R7-20**: 전역 타이머 unref 하네스 유지(60초 이상), 호출 위치 허용목록·예상 외 경고 미구현 — DB54 unref **70줄** 실측 기록.
3. **R13-A 2파일 수정 + 신규 시험 1파일**: `routes/admin/shared.ts`(물리 출처 3자 대조·`possibleUnitKeys` 기반 최소 합계), `d03-r12a-amount-binding-zk.test.mjs`(HB-U 픽스처에 물리 출처 필드 추가 — 시험 19개·이름 유지), 신규 `d03-r13a-physical-origin-feasible-min.test.mjs`. DDL 0건. R13-B/R13-C와 파일 겹침 0.
4. **R13-B `r13b-1` 별도 운영 도구**: `scripts/rollback_guard.mjs` 는 저장소 추적 파일이 아니라 누적/델타 패치에 포함되지 않음(패키지 `scripts/rollback_guard.mjs`·입력 `r13b-from-r12b.patch` 로 대표). `operationalCutoverReady` 는 항상 false, rc 6 은 "COMMITTED·운영 증거 미완성 — 재실행 금지·재대조·기동 불허" 계약.
5. **Chromium identity 하네스 금액 조정(제품 무수정)**: R11-G에서 시나리오 ③ 금액을 조달금액 2,000,000,000 이내(1,000,000,000/50%)로 조정한 `r5g_admin_identity_browser_r11g.mjs` 사본을 그대로 사용했다.
6. **DB54 서명**: 이번 실행은 실패 이름 52/52 · 날짜정규화 서명 52/52 · strict 서명 52/52 모두 R12-G와 동일(변경 0).
7. **D-045(security-chokepoints)**: 첫 시도 `6/6` PASS(재시도 없음).
8. **전체 node 신규 실패 0**: R12-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R13-A 신규 22건 추가 전부 PASS.
9. **R13-C 판정기 계약**: 39게이트(G01~G39) 계약·고정 입력 목록은 R10-G 동결 시점 기준이며 동결 R10-G 루트를 대상으로 한다. 이 39/39 는 **평가기 회귀(evaluatedBaseline)** 이며 현재 R13 후보 안전성·승인·전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`). R13-G의 별도 후보 검증 실측은 `currentR13CandidateVerification`·`unitStates` 에 분리 기록했다.
10. **R13-C 자체시험 재실행**: GT-01~53을 R13-G 패키지에서 재실행해 산출물을 새로 만들었고(원본 R13-C 패키지 산출물과 달리 `generatedAt`만 다름), G38이 SHA 결박으로 검증한다. 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
11. **R13-B pre-phase 미실행(투명 고지)**: R13-B 결함 재현(pre `r12b-1`)은 입력 R13-B 패키지의 실측을 인용했고, R13-G 는 최종 통합 트리에서 post `r13b-1` 표적·회귀·변이만 실행했다.
12. **단일 `allPass` 없음** / **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB·IAAS 무접촉.

## 11. 산출물 목록

```text
downloads/d03-p2r13-g-final-integrated-20261231/
  00-R13G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (3단위 분리 상태 + evaluatedBaseline/currentCandidateEvaluation/currentR13CandidateVerification + 게이트 평가 G01~G39, allPass 없음)
  r13-delta-from-r12g.patch               (3파일, 54,606 B, 7955fc39…)
  cumulative-r13-from-head.patch          (108파일, 2,371,864 B, d8b291d0…)
  results/  (r13g-full-evaluation.json · gt-01-16/17-32/33-46/47-53-selftest.json · patch-verification.json · tsc-summary.json · build-summary.json ·
             fingerprint-separation.json · manifest-contract-check.json · first-frozen-integrity.json · full-node-test-summary.json ·
             full-node-test-compare-vs-r12g.json · force-exit-registry-check.json · golden63-compare.json · golden63-r13g.json ·
             designated-regressions.json · final-unit-sanity.json · db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r12g.json ·
             r13a-post/ · r13a-fs/ · r12a-post/ · r12a-fs/ · r11a-post/ · r11a-fs/ · d10b-post/ · d10b-fs/ · rb-r13b-post/ · rb-r13b-fs/ ·
             rb-r12b-post/ · rb-r12b-fs/ · rb-r11b-post/ · rb-r11b-fs/ · r7c..r10c-rb/ · r7c..r10c-fs/ · ext-r7-15-check-truth.json ·
             r6b-browser/ · browser-history/ · identity-browser/ · mutations-r13a.json · mutations-r13b/ · mut-MUT-R13A-04/14/15/16/ ·
             mut-MUT-R13B-01~16/ · boundary-check.json · disclosures.json · resource-accounting-pre-cleanup.json ·
             execution-timeline.jsonl · fingerprint-timeline.jsonl · cleanup.json)
  logs/     (tsc-* · build-api* · build-admin · apply-check-r12g/r13a · delta/cum-diff · golden63 · full-node-test-group_0..3 · db54-batch1..3 ·
             db54-timer-unref.jsonl · designated-run.out · r13a/r12a/r11a/d10b-post·fs · rb-*-post·fs · r7c..r10c-rb·fs ·
             r6b-browser-run · browser-history-run · identity-browser-run · mut-r13a.log · mut-r13b-a/b.log ·
             gt-selftest-rerun.log · r13g-gate-evaluation.log · manifest-contract.out · boundary-check.out · patch-verification.out 등)
  scripts/  (gate_evaluator_r13.py · gt_self_test_r13.py · make_final_gate_matrix_r13g.py · make_patch_verification_r13g.py ·
             boundary_check_r13g.py · fp_separation_r13g.py · manifest_contract_check_r13g.py · capture_fp.py · make_final_artifacts_r13g.py ·
             make_tree_r13g.sh · run_r13a_mutations.py · run_r13b_mutations.py · r13a_verify.mjs · r13b_rb_verify.mjs · r12a/r11a/d10b_verify.mjs ·
             r12b/r11b/r7c/r8c/r9c/r10c_rb_verify.mjs · rollback_guard.mjs(r13b-1) · rollback_guard_r12b-1-baseline.mjs · 회귀/브라우저 러너 일체 ·
             d03-r13a-physical-origin-feasible-min.test.mjs 사본)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r13g-admin-final.png        (대표 스크린샷, 53c26713…)
```
