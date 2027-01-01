# 🧩 D-03 P2-R12-G — 최종 통합·3단위 (`R12-A` · `R12-B` · `R12-C`) 검증 보고서

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R12-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r11-from-head.patch`(106파일) = R11-G 위에 **`R12-A`(`r12a-from-r11g.patch` 4파일)** 를 격리 트리 `/workspace/.tmp/d03_r12g/dart`에 **파일 겹침 0**으로 통합하고, **`R12-B`(`scripts/rollback_guard.mjs` `r12b-1`, 저장소 밖 운영 도구)** · **`R12-C`(게이트 판정기 `gate_evaluator_r12.py` · 자체시험 `gt_self_test_r12.py`)** 를 같은 산출물에 묶어 **EXT-R8-15 선동결 지문 first/final → 전체 `node --test`(226파일) → 골든63 → 실 PG18.7(`127.0.0.1:55470`) DB54 → R12-A/B 표적(HTTP·RB-01~106 107/107·IS TRUE CHECK) → Chromium 관리자 종단 3종 → 신규 변이 36건 → R12-C 판정기 FULL(동결 R10-G 증거 루트 G01~G39, `evaluatedBaseline`/`currentCandidateEvaluation` 분리) + `GT-01~46` 재실행** 검증을 완결했다.
- 입력 3트랙(읽기 전용 무수정, `SHA256SUMS` 각 `74/74` · `92/92` · `8/8` OK):
  - `R12-A` `PRODUCT-FINANCIAL` — `r12a-from-r11g.patch` 4파일 50,950 B `2bda69e46fd5e892d4fc2cc65c59adb812b9bd58bebdb812d1fd9f8bfd74228c` · 신규 시험 `d03-r12a-amount-binding-zk.test.mjs` `7105fcfb…` · `r12a_verify.mjs` `63eb96cc…`
  - `R12-B` `OPERATIONAL-CUTOVER` — `rollback_guard.mjs` `r12b-1` `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78` (기준선 `r11b-1` `ae1c6ffa…`) · `r12b-from-r11b.patch` `553c67f5…` · `r12b_rb_verify.mjs` `f198f1e9…`
  - `R12-C` `EVIDENCE-ASSURANCE` — `gate_evaluator_r12.py` `fce30c6a50c5df962da352ff04245fd9767d07cc19d8104abefea083689f843b` · `gt_self_test_r12.py` `a9556f8137c916385b39e5f0f638945f9ed9c6550ac93f3eea108be4e78c433e`
  - 기준선 `R11-G` 누적 패치 `d10abc9b…` (tree `b4f22402…`) · `golden63-r11g.json` `4211c870…` · 감사 원문 v8.42 `77fd15d0…` · 동결 `R10-G` 증거 루트 tree digest `bd5f115a…`(1,676파일)
- 산출물: `/workspace/downloads/d03-p2r12-g-final-integrated-20261231/` — 본 보고서, `FINAL-GATE-MATRIX.json`(3단위 분리 상태 + 게이트 평가 + 기준선/후보 분리), `r12-delta-from-r11g.patch`(4파일 · 50,950 B · `2bda69e4…`), `cumulative-r12-from-head.patch`(107파일 · 2,340,665 B · `29c75c03…`), `results/`·`logs/`·`scripts/`, `SHA256SUMS.txt`(자기 제외, 전수 OK)
- 대표 스크린샷: `/workspace/downloads/d03-r12g-admin-final.png` — sha256 `c91601e64aa1e6c20bef7bfcd7d65e2eef1f97a6e0d3bc8f2a743d8579ec873c` (= `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55470`**, role/db `r12g_test`, 45테이블, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r12g`(완료 후 삭제·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(제품 HEAD `git archive`, tree `95eee996…`, 1,440) → `r11g`(`cumulative-r11-from-head.patch`, 106파일, 1,501, tree `b4f22402…`) → `r12a`(`r12a-from-r11g.patch`, 4파일: 수정 3 + 신규 시험 1, **1,502 추적파일**). 후보 commit `bdd28a0cb202ff7fc106e762332faf7c683fc61a`, tree **`caaea2b1ef4da0b17ca1b2464a812e73186bf761`**(= R12-A 후보 tree와 일치). HEAD 대비 **107파일**(106 + 신규 시험 1), R11-G 대비 delta **4파일**, DDL/SQL 변경 **0**, **3단위 파일 겹침 0**(R12-A 4 · R12-B guard 1(저장소 밖) · R12-C 스크립트 2(저장소 밖)) |
| 산출 패치 | `r12-delta-from-r11g.patch` 4파일 · 50,950 B · `2bda69e4…`(= 입력 `r12a-from-r11g.patch`와 바이트 동일) · `cumulative-r12-from-head.patch` 107파일 · 2,340,665 B · `29c75c033a26a59ca244650b34db14c7b99eec42b0663e3627bfb08e34d98d02`. 깨끗한 r11g에 delta 적용 tree = 깨끗한 HEAD에 cumulative 적용 tree = 후보 tree `caaea2b1…` (diff 0). r11b-1 가드에 `r12b-from-r11b.patch` 적용 sha = `be0c70f3…` |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api 빌드 rc 0 **194파일** (`version=20261231-0040 commit=bdd28a0 buildTime=2026-12-31T00:40:56+09:00`; 원복 뒤 클린 01:08:38 / 01:08:40) · admin `vite build` rc 0 **104파일** |
| 지문 4값 (EXT-R8-15) | 1,800파일(소스 **1,502** + api 194 + admin 104). **first raw `b84a4313a4ce19c9154000d32a46b811683c5916c86316ad34f6df2acd05d599`**(00:41:14, 빌드 직후 선동결 · 00:41:20 읽기전용 동결) · final raw `1edbb65820737ab3d1a7cce7bdcdd85a86f7f6339923c38a54d06b74b6e56d29` · **스탬프 정규화 `b84a4313…` = first raw (194/194)** · 경로+스탬프 `254df53f42d32028512c571bbe33a3917f20d46b9a64ea6f624f568a4383dc33`(경로 의존 api 58 · admin 0) · `manifest-contract-check.json` allPass true · 동결 사본 api 194/admin 104 무변경(`first-frozen-integrity.json`) |
| 전체 `node --test` | 4분할(**226파일**) **1,654 · 1,568 PASS · 75 FAIL · 11 SKIP**. R11-G(225파일 1,635/1,549/75/11) 대비 추가 **19**(R12-A 신규 ZK 8 + HB-U 11, 전부 PASS)·누락 0. **신규 실패 0건**(비전환·전환 모두) · 해소 0. `--test-force-exit` 미사용, registry ok=true(226=226) |
| 골든63 | vs R11-G `changedDocs 0 · changedFields 0` (`results/golden63-compare.json`) |
| 지정 회귀(단위 27종) | **ZK 19/19** · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 기존 의도적 v3 전환 그대로) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · **실패 이름 R11-G와 52/52 동일**(신규 0·해소 0, 날짜정규화 52/52 · strict 51/52 — 차이 1건은 CSV 파일명 날짜 토큰뿐) · 배치별 서버 로그 3종 보존(00:53:49 / 00:57:58 / 01:00:13) · 타이머 unref **70줄 실측**(setTimeout 42 · setInterval 28) · **D-045(security-chokepoints) 6/6 첫 시도 PASS(재시도 없음)** |
| R12-A 표적 | 단위 **ZK 19/19** · 기존 ZJ/OW/HB/매핑 46/46 · HTTP `r12a_verify` **17/17 (37/37 checks)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최초·최종 클린 재빌드 뒤 모두 동일(`r12a-fs` 17/17·`r11a-fs` 9/9·`d10b-fs` 18/18) |
| R12-B 표적 | **RB-88~106 19/19** · **RB-74~87 14/14** · **RB-01~73 74/74**(17+18+21+18) = **RB-01~106 107/107** (최종 R12-G v3 통합 트리에서 실행·최종 클린 재빌드 뒤 107/107 재확인) · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false) · 가드 `r12b-1` `be0c70f3…` · `operationalCutoverReady=false` |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r12g-admin-final.png` (identity 하네스는 R11-G 금액 조정본 그대로 사용 — §10-5) |
| 신규 변이 36건 | **R12-A 22/22 KILLED**(survived 0 · anchorFail 0 · buildFail 0 · 원복 22/22 · cleanRebuildRc 0) + **R12-B 14/14 KILLED**(survived [] · restoredIdentical true, 원본=`be0c70f3…`=최종) = **36/36 KILLED**, 전건 원복 |
| R12-C 판정기·GT | `gate_evaluator_r12.py` FULL(동결 R10-G 루트, G01~G39) **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · 상태 분포 VERIFIED 27 · BASELINE_UNCHANGED 2 · CONTRACT_TRANSITION 7 · KNOWN_LIMITATION_REPRODUCED 1 · DISCLOSED 2 · **`GT-01~46 46/46 DETECTED`(62 subcase)** 패키지에서 재실행·G38 VERIFIED · `evaluatedBaseline` = `R10-G-FROZEN-EVIDENCE-20261230` / `currentCandidateEvaluation.status` = `NOT_ASSESSED_BY_BASELINE_EVALUATOR` |
| `FINAL-GATE-MATRIX.json` | 3단위 분리 상태: **R12-A `VERIFIED` · R12-B `VERIFIED` · R12-C `EVIDENCE_CONDITIONS_MET`** + `evaluatedBaseline` · `currentCandidateEvaluation` · `currentR12CandidateVerification`(R12-G 별도 통합 검증) 분리 기재 + 게이트 평가 전체(G01~G39) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 13종 sha 일치 · 동결 20폴더 **8,404줄** `sha256sum -c` FAILED 0 · PG 종료 · **55470 FREE** · `postmaster.pid` 없음 · `/workspace/.tmp/d03_r12g` 삭제 완료 |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` (tree `95eee996…`, commit `a51238ec…`) | 1,440 |
| 1 | `r11g` | `cumulative-r11-from-head.patch` (`d10abc9b…`, 106파일) · commit `f535c55a…` · tree `b4f22402…` | 1,501 |
| 2 | `r12a` | `r12a-from-r11g.patch` (`2bda69e4…`, 4파일: 소스 3 + 신규 시험 1) · commit `bdd28a0c…` · tree `caaea2b1…` | **1,502** |
| 3 | `r12b(ops)` | `r12b-from-r11b.patch` on `r11b-1` guard → `r12b-1` `be0c70f3…` (저장소 밖 운영 도구) | — |
| 4 | `r12c(scripts)` | `gate_evaluator_r12.py` · `gt_self_test_r12.py` (운영 평가지) | — |

- R12-A delta 4파일: `artifacts/api-server/src/routes/admin/{shared,reports,power-map}.ts`(수정 3) + `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs`(신규 1). 수정 3파일은 모두 R11-G에서 이미 변경된 파일과 동일 집합(HEAD 대비 107 = 106 + 신규 시험 1).
- **3단위 파일 겹침 0**: R12-A 4파일 ∩ R12-B 0 ∩ R12-C 0 (R12-B·R12-C 는 저장소 추적 파일 밖).
- 산출 패치 검증(`results/patch-verification.json` allPass true): 깨끗한 HEAD + cumulative → tree `caaea2b1…` ; 깨끗한 r11g + delta → tree `caaea2b1…` ; r11b-1 가드 + r12b patch → `be0c70f3…` ; 제품 repo head/tree 무변경. `r12-delta-from-r11g.patch`는 입력 `r12a-from-r11g.patch`와 바이트 동일.

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B(`results/tsc-summary.json`), api 최초 빌드 194파일·admin 104파일(`results/build-summary.json`).
- 지문 4값(`results/fingerprint-separation.json`): raw first `b84a4313…`, raw final `1edbb658…`, 스탬프 정규화 `b84a4313…`(= first raw, 194/194), 경로+스탬프 `254df53f…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,800줄(소스 1,502 + api 194 + admin 104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**(`results/execution-timeline.jsonl`, `results/fingerprint-timeline.jsonl`): 통합·적용 00:38:19 → tsc 00:40:56 → 최초 api 빌드 00:40:58 → admin 빌드 00:41:09 → **first 지문 00:41:14 → first dist 동결 00:41:20 → 전체 node test 시작 00:41:25** → 골든63 00:47:01 → 지정 단위 00:49:40 → DB54 00:53:53 / 00:58:03 / 01:00:18 → RB 가드 01:01:26 → Chromium 01:01:44 / 01:03:11 / 01:06:14 → 변이 01:07:02~01:08:31 → 클린 재빌드 01:08:40 / 01:08:41 → **final 지문 01:08:48** → 최종 PG sanity 01:10:16 → final unit 01:10:16 → 경계 01:11:40 → 자원 실측 01:14:37 → 정리.

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 226파일: **1,654 · 1,568P · 75F · 11S**. 그룹별 326(306/20/0), 612(569/34/9), 397(385/10/2), 319(308/11/0). R11-G 대비 **추가 19건은 R12-A 신규 시험 파일 전부 PASS**(`results/full-node-test-compare-vs-r11g.json` `addedNames` 19: ZK-01~08 8 + HB-U01~11 11) · 신규 실패 0 · 기존 실패 해소 0 · 누락 0. `--test-force-exit` 미사용 · registry ok=true(226=226) · 취약 파일 선언 시험 누락 0(`results/force-exit-registry-check.json`).
- **골든63**: R11-G 기준 대비 `changedDocs 0 · changedFields 0`.
- 지정 27시험 + 최종 unit 26시험(`results/final-unit-sanity.json`) 재실행 — 전건 예상 상태(§0). 최종 unit 26시험은 parse-golden-corpus(144s)를 제외한 목록(최종 클린 빌드 뒤 재확인).

## 4. 실 PG18.7(127.0.0.1:55470) DB54 51파일 (3배치 18/24/9, 타이머 unref 하네스)

- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0** (배치 시간 238.4s / 241.5s / 126.0s).
- 배치별 서버 로그 3종: `results/db54-final/postgres-server-batch-20261231-005349.log` / `…005758.log` / `…010013.log`; `results/db54-server-log-scan.json` — `57014` 0 · `deadlock` 0 (배치 로그 3종 + TAP 51전수). 타이머 unref **70줄**(`logs/db54-timer-unref.jsonl`, setTimeout 42 · setInterval 28).
- 실패 시그니처 vs R11-G(`results/db54-failure-signatures-vs-r11g.json`): 실패 이름 **52/52 동일**, 신규 0·해소 0, 날짜정규화 **52/52** · strict **51/52**(차이 1건: `admin-events-api` CSV 다운로드 파일명의 날짜 토큰 `2026-12-31` vs R11-G `2026-12-30`뿐 — 오늘 날짜 의존).
- **D-045(security-chokepoints)**: 이번 실행에서 `6/6` **첫 시도 PASS**(state.json에 재시도 없음 기록). R11-G 당시 1차 실행에서 1회 실패 후 재시도로 6/6 PASS였던 비결정 실패가 이번에는 발생하지 않았다(최초 실패 아님).

## 5. R12-A · R12-B · R12-C 표적 (실 PG+HTTP, 최초·최종 클린 재빌드 뒤 동일)

### 5.1 R12-A (`PRODUCT-FINANCIAL`)
- 단위: **ZK 19/19**(`d03-r12a-amount-binding-zk.test.mjs` — ZK-01~08 8 + HB-U01~11 11) · 기존 ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20.
- HTTP `r12a_verify` **17/17 (37/37 checks)** — ZK-H01~H04(R11-11H 문구·비율 정합/조달 80억 DEFINITE_EXCESS/저장 표지/CONSERVATIVE_ONLY 1,025) · HB-X01~X05B(EDIT INSERT 0행·UPDATE 0행·예외·다른 id·미결박·재읽기 소실 → 500 + 전체 원복) · HB-X06~X08(정상 EDIT·RESTORE·power-map) · HB-X09~X10(RESTORE) · HB-X11~X12(power-map backfill). 최종 클린 재빌드 뒤 `r12a-fs` 17/17(37/37).
- HTTP `r11a_verify` **9/9 (19/19 checks)** · `d10b_verify` **18/18 (41/41 checks)** — 최종 클린 재빌드 뒤 `r11a-fs` 9/9 · `d10b-fs` 18/18.

### 5.2 R12-B (`OPERATIONAL-CUTOVER`)
- **RB-88~106 19/19**(EXT-R11-03 v3 호환 매트릭스 RB-89~98·EXT-R11-08 COMMIT 확정 후 예외 RB-99~103·EXT-R11-09 상태 필드 계약 RB-104~106).
- **RB-74~87 14/14** · **RB-01~73 74/74**(RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18) → **RB-01~106 107/107** — 모두 최종 R12-G v3 통합 트리(`/workspace/.tmp/d03_r12g/dart`, api dist 194파일)에서 실행.
- **IS TRUE CHECK 10/10**(`results/ext-r7-15-check-truth.json`: newAllMatch true · oldAllMatch false — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치 · tablesAfterReset 45 · leftoverScratchTables []; 신규 CHECK 10행 · 기존 CHECK 10행).
- 최종 클린 재빌드 뒤 `rb-r12b-fs` 19/19 · `rb-r11b-fs` 14/14 · `r7c-fs` 17/17 · `r8c-fs` 18/18 · `r9c-fs` 21/21 · `r10c-fs` 18/18 = **107/107** 재확인, IS TRUE CHECK 10/10 재확인. 가드 sha `be0c70f3…` 유지, `operationalCutoverReady=false`.

### 5.3 R12-C (`EVIDENCE-ASSURANCE`)
- 아래 §8 참조.

## 6. Chromium 관리자 종단

- **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 기록.
- 400 응답 본문에서 R12-A 새 서술 문구(`보수적 하한 3,000,000,000원 · 실현 가능한 최소 합계 3,000,000,000원 … DEFINITE_EXCESS`)가 실제 화면·응답에 반영됨을 확인.
- 대표 PNG: `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` → `/workspace/downloads/d03-r12g-admin-final.png` (sha256 `c91601e6…`).

## 7. 신규 변이 36건 전수

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R12-A (`MUT-R12A-01~22`) | 22 | **22** | 0 | 0 | 원복 22/22 · cleanRebuildRc 0 |
| R12-B (`MUT-R12B-01~14`) | 14 | **14** | 0 (survived []) | 사전검사 OK | `be0c70f3…`=최종 (`restoredIdentical true`) |
| **합계** | **36** | **36** | **0** | — | 전건 원복 |

- R12-A: 단위 17건(ZK 11 · HB-U 6) + HTTP 변이 5건(라우트 3경로 되돌림·금액 서술기 되돌림·조달 80억 판정 되돌림; `results/mut-MUT-R12A-18~22/`) KILLED. `results/mutations-r12a.json`.
- R12-B: `results/mutations-r12b/MUT-R12B-01..14.json` + `summary.json`.

## 8. R12-C 게이트 평가기·자체시험·최종 매트릭스 (기준선/후보 분리)

- `results/r12c-full-evaluation.json` (R12-G 패키지에서 `scripts/gate_evaluator_r12.py --root <동결 R10-G> --mode FULL` 실행, `logs/r12c-gate-evaluation.log`):
  - **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []`
  - 상태 분포: `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET`
  - **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`
- **기준선 분리(EXT-R11-06)** — 평가기 출력 최상위:
  - `evaluationSubject = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"`
  - `evaluatedBaseline = { baselineId: "R10-G-FROZEN-EVIDENCE-20261230", baselineKind: "HISTORICAL_FROZEN_EVIDENCE_REGRESSION", evaluatedRoot: "/workspace/downloads/d03-p2r10-g-final-integrated-20261230", evaluatedRootTreeDigest: "bd5f115a…", evaluatedRootFiles: 1676, gateContractSha256: "114f9b64…", evaluatorSha256: "fce30c6a…" }`
  - `currentCandidateEvaluation = { status: "NOT_ASSESSED_BY_BASELINE_EVALUATOR", evaluated: false, candidateGateResultsIncluded: false, separateEvaluationRequired: true, … }`
  - 39게이트 각각에 `evaluatedBaselineId`·`evaluationSubject` 부착(G38 포함 VERIFIED).
- **자체시험 GT-01~46**: R12-G 패키지 `scripts/gt_self_test_r12.py` 로 동결 R10-G 루트에 재실행(`logs/gt-selftest-rerun.log`) → **46/46 DETECTED · 62 subcase** (GT-01~16 16/16 · GT-17~32 16/16 · GT-33~46 14/14) · `cleanControl` 통과 · `behaviorAssurance` 불리언 전부 true · `literalPassPatternMatches 0` · `realEvidenceUnchanged true`(root digest `bd5f115a…` 전후 동일). 재실행 산출물(`results/gt-01-16-selftest.json` `fedd6c96…` · `gt-17-32-selftest.json` `dc2d4b86…` · `gt-33-46-selftest.json` `d62e02e2…`)을 G38이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다.
- **`FINAL-GATE-MATRIX.json`** (`5b628a08…`): 위 평가 결과를 `gateEvaluation` 으로 담고, 3단위 상태를 분리 기록:
  - `unitStates.R12-A.state = "VERIFIED"` (ZK 19/19·기존 단위 46/46·HTTP r12a 17/17(37/37)·r11a 9/9(19/19)·d10b 18/18(41/41)·변이 22/22·전체 node 추가 19 전부 PASS·신규 실패 0·골든 0/0·DB54 실패 이름 52/52 동일)
  - `unitStates.R12-B.state = "VERIFIED"` (RB-01~106 107/107·최종 클린 재빌드 뒤 107/107·IS TRUE CHECK 10/10·변이 14/14·`operationalCutoverReady=false`)
  - `unitStates.R12-C.state = "EVIDENCE_CONDITIONS_MET"` (39/39·evidenceConsistent·GT-01~46 46/46·approvalIssued false·기준선/후보 분리 필드)
  - **기준선/후보 분리 기재**: 최상위 `evaluatedBaseline`(동결 R10-G 평가기 회귀) · `currentCandidateEvaluation`(기준선 평가기는 현재 R12 후보를 평가하지 않음: `NOT_ASSESSED_BY_BASELINE_EVALUATOR`) · `currentR12CandidateVerification`(R12-G 격리 통합 트리에서 별도 수행한 R12 후보 검증 실측 — 승인·전환 준비 아님: `approvalIssued=false`, `operationalCutoverReady=false`)
  - 최상위: `approvalIssued=false` · `operationalCutoverReady=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 부재**(빌더 assert 로 보장, 중첩 포함)

## 9. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 제품 저장소 쓰기·커밋·푸시·PR 0.
- 입력 13종 sha 일치, 동결 20폴더(R7-G~R11-C + R10-G/R11-G + R12-A/B/C) **8,404줄** `sha256sum -c` FAILED 0(`results/boundary-check.json`).
- 정리 전 자원: 총 **1,135,052,644 B(1.06 GiB) · 48,465파일** (`results/resource-accounting-pre-cleanup.json`, 1회 실측 — 연속 표본 아님). PG 실행마다 `pg_ctl -m fast stop` rc 0 · **55470 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json`).
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

## 10. 한계·투명 고지 (`results/disclosures.json`)

1. **EXT-R7-16 / EXT-R7-19**: 기존 변이 재실행 필요 122건 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번엔 신규 **36건**(R12-A 22 + R12-B 14)만 전수 실행.
2. **EXT-R7-17 / EXT-R7-20**: 전역 타이머 unref 하네스 유지(60초 이상), 호출 위치 허용목록·예상 외 경고 미구현 — DB54 unref **70줄** 실측 기록.
3. **R12-A 3파일 수정 + 신규 시험 1파일**: `routes/admin/shared.ts`·`reports.ts`·`power-map.ts` (EXT-R11-01·07 금액 서술기·비율 의미 필드, EXT-R11-02 `bindInsertedCorrectionHistoryRowId` 공통 경계). DDL 0건. R12-B/R12-C와 파일 겹침 0.
4. **R12-B `r12b-1` 별도 운영 도구**: `scripts/rollback_guard.mjs` 는 저장소 추적 파일이 아니라 누적/델타 패치에 포함되지 않음(패키지 `scripts/rollback_guard.mjs`·입력 `r12b-from-r11b.patch` 로 대표). `operationalCutoverReady` 는 항상 false, rc 6 은 "COMMITTED·운영 증거 미완성 — 재실행 금지·재대조·기동 불허" 계약.
5. **Chromium identity 하네스 금액 조정(제품 무수정)**: R11-G에서 시나리오 ③ 금액을 조달금액 2,000,000,000 이내(1,000,000,000/50%)로 조정한 `r5g_admin_identity_browser_r11g.mjs` 사본을 그대로 사용했다(원래 3,000,000,000/100% 는 `FINANCIAL_CONSISTENCY_CONFLICT` 400 — R10-G·R11-G·R12-G 제품이 동일하게 CONFLICT).
6. **DB54 strict 서명 51/52**: 실패 이름은 52/52 동일하고 날짜정규화 서명도 52/52 동일하나, strict 서명 1건은 `admin-events-api` CSV 다운로드 파일명의 날짜 토큰(`2026-12-31` vs R11-G `2026-12-30`)이 달라 다르다 — 제품 회귀 아님.
7. **D-045(security-chokepoints)**: 이번 실행은 첫 시도 `6/6` PASS(재시도 없음). R11-G 당시 1차 실행 1회 실패·재시도 PASS 로 기록된 비결정 실패는 이번에 재현되지 않았다.
8. **전체 node 신규 실패 0**: R11-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R12-A 신규 19건 추가 전부 PASS.
9. **R12-C 판정기 계약**: 39게이트(G01~G39) 계약·고정 입력 목록은 R10-G 동결 시점 기준이며 동결 R10-G 루트를 대상으로 한다. 이 39/39 는 **평가기 회귀(evaluatedBaseline)** 이며 현재 R12 후보 안전성·승인·전환 준비가 아니다(`currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR`). R12-G의 별도 후보 검증 실측은 `currentR12CandidateVerification`·`unitStates` 에 분리 기록했다.
10. **R12-C 자체시험 재실행**: GT-01~46을 R12-G 패키지에서 재실행해 산출물을 새로 만들었고(원본 R12-C 패키지 산출물과 달리 `generatedAt`만 다름), G38이 SHA 결박으로 검증한다. 동결 R10-G 루트는 무수정(digest `bd5f115a…` 전후 동일).
11. **단일 `allPass` 없음** / **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB·IAAS 무접촉.

## 11. 산출물 목록

```text
downloads/d03-p2r12-g-final-integrated-20261231/
  00-R12G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (3단위 분리 상태 + evaluatedBaseline/currentCandidateEvaluation/currentR12CandidateVerification + 게이트 평가 G01~G39, allPass 없음)
  r12-delta-from-r11g.patch               (4파일, 50,950 B, 2bda69e4…)
  cumulative-r12-from-head.patch          (107파일, 2,340,665 B, 29c75c03…)
  results/  (r12c-full-evaluation.json · gt-01-16/17-32/33-46-selftest.json · patch-verification.json · tsc-summary.json · build-summary.json ·
             fingerprint-separation.json · manifest-contract-check.json · first-frozen-integrity.json · full-node-test-summary.json ·
             full-node-test-compare-vs-r11g.json · force-exit-registry-check.json · golden63-compare.json · golden63-r12g.json ·
             designated-regressions.json · final-unit-sanity.json · db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r11g.json ·
             r12a-post/ · r12a-fs/ · r11a-post/ · r11a-fs/ · d10b-post/ · d10b-fs/ · rb-r12b-post/ · rb-r12b-fs/ · rb-r11b-post/ · rb-r11b-fs/ ·
             r7c..r10c-rb/ · r7c..r10c-fs/ · ext-r7-15-check-truth.json · r6b-browser/ · browser-history/ · identity-browser/ ·
             mutations-r12a.json · mutations-r12b/ · mut-MUT-R12A-18~22/ · mut-MUT-R12B-01~14/ · boundary-check.json · disclosures.json ·
             resource-accounting-pre-cleanup.json · execution-timeline.jsonl · fingerprint-timeline.jsonl · cleanup.json)
  logs/     (tsc-* · build-api* · build-admin · apply-check-* · delta/cum-diff · golden63 · full-node-test-group_0..3 · db54-batch1..3 ·
             db54-timer-unref.jsonl · designated-run.out · r6b-browser-run · browser-history-run · identity-browser-run · mut-r12a.log · mut-r12b.log ·
             r12c-gate-evaluation.log · gt-selftest-rerun.log · manifest-contract.out · boundary-check.out 등)
  scripts/  (gate_evaluator_r12.py · gt_self_test_r12.py · make_final_gate_matrix_r12g.py · make_patch_verification_r12g.py · boundary_check_r12g.py ·
             fp_separation_r12g.py · manifest_contract_check_r12g.py · capture_fp.py · db54_signature_compare_vs_r11g.py · run_designated_r12g.py ·
             run_final_unit_sanity_r12g.py · run_r12a_mutations.py · run_r12b_mutations.py · r12a_verify.mjs · r12b_rb_verify.mjs · rollback_guard.mjs(r12b-1) ·
             rollback_guard_r11b-1-baseline.mjs · 회귀/브라우저 러너 일체)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r12g-admin-final.png        (대표 스크린샷, c91601e6…)
```
