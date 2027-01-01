# 🧩 D-03 P2-R11-G — 최종 통합·3단위 (`R11-A` · `R11-B` · `R11-C`) 검증 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R11-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r10-from-head.patch`(102파일) = R10-G 위에 **`R11-A`(`r11a-from-r10g.patch` 10파일)** 를 격리 트리 `/workspace/.tmp/d03_r11g/dart`에 **파일 겹침 0**으로 통합하고, **`R11-B`(`scripts/rollback_guard.mjs` `r11b-1`, 저장소 밖 운영 도구)** · **`R11-C`(게이트 판정기 `gate_evaluator_r11.py` · 자체시험 `gt_self_test_r11.py`)** 를 같은 산출물에 묶어 **EXT-R8-15 선동결 지문 first/final → 전체 `node --test` → 실 PG18.7(`127.0.0.1:55467`) DB54 → Chromium 관리자 종단 3종 → 신규 변이 39건 → R11-C 게이트 평가기 FULL(동결 R10-G 증거 루트 G01~G39, `allPass` 제거) + `GT-01~32`** 검증을 완결했다.
- 입력 3트랙(읽기 전용 무수정, `SHA256SUMS` 각 `64/64` · `83/83` · `3/3` OK):
  - `R11-A` `PRODUCT-FINANCIAL` — `r11a-from-r10g.patch` 10파일 157,009 B `1da80fb9de8d1d505f8830085438938b897d2e50a981f0f8af18c53581f27bbd` · `v2-v3-permission-mapping-16.json` `fd96da18…`
  - `R11-B` `OPERATIONAL-CUTOVER` — `rollback_guard.mjs` `r11b-1` `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c` (기준선 `r10c-1` `5909bd07…`) · `r11b-from-r10c.patch` `c3b693ad…`
  - `R11-C` `EVIDENCE-ASSURANCE` — `gate_evaluator_r11.py` `1d6fec5bc6e42a277027546e9316ee35c68926a0b6c292128d7e7f847f29aff1` · `gt_self_test_r11.py` `6dc8caba93248b8c04c26e1830c5dd017c2a8b9729d4924ea0b44d6b2c1c98b6`
  - 기준선 `R10-G` 누적 패치 `f8427b18…` (candidate `6214bcf5…`) · 감사 원문 v8.41 `c9ab5dc3…`
- 산출물: `/workspace/downloads/d03-p2r11-g-final-integrated-20261230/` — 본 보고서, `FINAL-GATE-MATRIX.json`(3단위 분리 상태 + 게이트 평가), `r11-delta-from-r10g.patch`(10파일 · 157,009 B · `1da80fb9…`), `cumulative-r11-from-head.patch`(106파일 · 2,305,779 B · `d10abc9b…`), `results/`·`logs/`·`scripts/`, `SHA256SUMS.txt`(자기 제외, 전수 OK)
- 대표 스크린샷: `/workspace/downloads/d03-r11g-admin-final.png` — sha256 `091d78a7a9bcbddd45c4eb6b1b2b7eae474e5a4f5986afaba73bf19e281d56e2` (= `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55467`**, role/db `r11g_test`, 45테이블, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r11g`(완료 후 삭제·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(제품 HEAD `git archive`, tree `95eee996…`, 1,440) → `r10g`(`cumulative-r10-from-head.patch`, 102파일, 1,497) → `r11a`(`r11a-from-r10g.patch`, 10파일 중 6 수정 + 4 신규 시험, **1,501 추적파일**). 후보 commit `107cd2b31231d365421b2059b38f40862f0e7c5a`, tree `b4f224026188c2db4aaf70607e3d35cd555d9269`. HEAD 대비 **106파일**(102 + 신규 시험 4), R10-G 대비 delta **10파일**, DDL/SQL 변경 **0**, **3단위 파일 겹침 0**(R11-A 10 · R11-B guard 1 · R11-C 스크립트 2) |
| 산출 패치 | `r11-delta-from-r10g.patch` 10파일 · 157,009 B · `1da80fb9…`(= 입력 `r11a-from-r10g.patch`와 바이트 동일) · `cumulative-r11-from-head.patch` 106파일 · 2,305,779 B · `d10abc9be829d73d90511f51691c845804b7898f51597e91f2f0f7dcf138387e`. 깨끗한 r10g에 delta 적용 tree = 깨끗한 HEAD에 cumulative 적용 tree = 후보 tree `b4f22402…` (diff 0). r10c-1 가드에 `r11b-from-r10c.patch` 적용 sha = `ae1c6ffa…` |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api 빌드 rc 0 **194파일** (`version=20261230-2228 commit=107cd2b buildTime=2026-12-30T22:28:59+09:00`; 원복 뒤 클린 22:55:54/22:55:56) · admin `vite build` rc 0 **104파일** |
| 지문 4값 (EXT-R8-15) | 1,799파일(소스 **1,501** + api 194 + admin 104). **first raw `e178a13536527f1ece037608775731efbf8cd0e3faaa14575c438897233b1bea`**(22:29:15, 빌드 직후 선동결 · 22:29:24 읽기전용 동결) · final raw `80e3089d511c219103c4b12b8469bf170311e68c8460ecfffd9178fdd6846d67` · **스탬프 정규화 `e178a135…` = first raw (194/194)** · 경로+스탬프 `b50efce0cca06234039db46fdff53e115060227cd5ee5f4b9c4a16396685c1b5`(경로 의존 api 58 · admin 0) · `manifest-contract-check.json` allPass true · 동결 사본 api 194/admin 104 무변경(`first-frozen-integrity.json`) |
| 전체 `node --test` | 4분할(**225파일**) **1,635 · 1,549 PASS · 75 FAIL · 11 SKIP**. R10-G(1,589/1,503/75/11) 대비 추가 **46**(ZJ 9 + OW 10 + HB 7 + 매핑 20, 전부 PASS)·누락 0. **신규 실패 0건**(비전환·전환 모두) · 해소 0. `--test-force-exit` 미사용, registry ok=true(225=225) |
| 골든63 | vs R10-G `changedDocs 0 · changedFields 0` (`results/golden63-compare.json`) |
| 지정 회귀(단위) | **ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20** · ZI 10/10 · R10-B 단위 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 기존 의도적 v3 전환 그대로) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · **실패 이름 R10-G와 52/52 동일**(신규 0·해소 0, strict 52/52 · 날짜정규화 52/52) · 배치별 서버 로그 3종 보존(22:41:01 / 22:45:09 / 22:47:20) · 타이머 unref **70줄 실측**(setTimeout 42 · setInterval 28) |
| R11-A 표적 | 단위 **ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20** (26/26) · HTTP `r11a_verify` **9/9 (19/19 checks)** · `d10b_verify` **18/18 (41/41)** — 최초·최종 클린 재빌드 뒤 모두 동일 |
| R11-B 표적 | **RB-74~87 14/14** · **RB-01~73 74/74**(17+18+21+18) · **IS TRUE CHECK 10/10**(newAllMatch true · oldAllMatch false=레거시 1건 불일치) · **RB-72 rc 6 계약**(code 6 · COMMITTED · commitRecordDurable false · operationalEvidenceComplete false) · 가드 `r11b-1` `ae1c6ffa…` |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r11g-admin-final.png` (identity 하네스 금액 1곳 조정 — §8-7 투명 고지) |
| 신규 변이 39건 | **R11-A 20/20 KILLED**(survived 0 · anchorFail 0 · buildFail 0 · 원복 20/20 · cleanRebuildRc 0) + **R11-B 19/19 KILLED**(survived [] · restoredIdentical true, 원본=`ae1c6ffa…`=최종) = **39/39 KILLED** |
| R11-C 판정기·GT | `gate_evaluator_r11.py` FULL(동결 R10-G 루트, G01~G39) **39/39 통과** · `evaluationSucceeded=true` · `evidenceConsistent=true` · `evaluationComplete=true` · `coverageComplete=true` · **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `GT-01~32 32/32 DETECTED`(16+16, 46 subcase) · `G38` VERIFIED |
| `FINAL-GATE-MATRIX.json` | 3단위 분리 상태: **R11-A `VERIFIED` · R11-B `VERIFIED` · R11-C `EVIDENCE_CONDITIONS_MET`** + 게이트 평가 전체(G01~G39) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · 입력 9종 sha 일치 · 동결 16폴더 **6,816줄** `sha256sum -c` FAILED 0 · PG 종료 · **55467 FREE** · `/workspace/.tmp/d03_r11g` 삭제 완료 |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` (tree `95eee996…`) | 1,440 |
| 1 | `r10g` | `cumulative-r10-from-head.patch` (`f8427b18…`, 102파일) | 1,497 |
| 2 | `r11a` | `r11a-from-r10g.patch` (`1da80fb9…`, 10파일: 소스 6 + 신규 시험 4) · tree `b4f22402…` | **1,501** |
| 3 | `r11b(ops)` | `r11b-from-r10c.patch` on `r10c-1` guard → `r11b-1` `ae1c6ffa…` (저장소 밖 운영 도구) | — |
| 4 | `r11c(scripts)` | `gate_evaluator_r11.py` · `gt_self_test_r11.py` (운영 평가지) | — |

- R11-A delta 10파일: `artifacts/api-server/src/dart-bot/parse/{financial-fact-identity,table-event-attribution}.ts`, `artifacts/api-server/src/lib/correction-history-snapshot.ts`, `artifacts/api-server/src/routes/admin/{power-map,reports,shared}.ts`, `artifacts/api-server/test/d03-r11a-{finance-v3-zj,ownership-ow,history-binding-hb,v3-semantic-mapping}.test.mjs`. 이 중 소스 6파일은 모두 R10-G에서 이미 변경된 파일과 동일 집합(HEAD 대비 106 = 102 + 신규 시험 4).
- **3단위 파일 겹침 0**: R11-A 10파일 ∩ R11-B 0 ∩ R11-C 0 (R11-B·R11-C 는 저장소 추적 파일 밖).
- 산출 패치 검증(`results/patch-verification.json` allPass true): 깨끗한 HEAD + cumulative → tree `b4f22402…` ; 깨끗한 r10g + delta → tree `b4f22402…` ; r10c-1 가드 + r11b patch → `ae1c6ffa…` ; 제품 repo head/tree 무변경.

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B(`results/tsc-summary.json`), api 최초 빌드 194파일·admin 104파일(`results/build-summary.json`).
- 지문 4값(`results/fingerprint-separation.json`): raw first `e178a135…`, raw final `80e3089d…`, 스탬프 정규화 `e178a135…`(= first raw, 194/194), 경로+스탬프 `b50efce0…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,799줄(소스 1,501 + api 194 + admin 104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**(`results/execution-timeline.jsonl`, `results/fingerprint-timeline.jsonl`): 통합·적용 22:28:31 → tsc 22:28:59 → 최초 api 빌드 22:29:01 → admin 빌드 22:29:11 → **first 지문 22:29:15 → first dist 동결 22:29:24 → 전체 node test 시작 22:29:31** → 골든63 22:34:24 → 지정 단위 22:37:02 → DB54 22:41:06 / 22:45:13 / 22:47:24 → Chromium 22:50:27 / 22:52:00 / 22:53:35 → 변이 22:54:25~22:55:50 → 클린 재빌드 22:55:55 / 22:55:57 → **final 지문 22:56:04** → 최종 PG sanity 22:57:06 → final unit 22:57:20 → 경계 22:57:40 → 자원 실측 22:58:55 → 정리.

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 225파일: **1,635 · 1,549P · 75F · 11S**. 그룹별 326(306/20/0), 593(550/34/9), 397(385/10/2), 319(308/11/0). R10-G 대비 **추가 46건은 R11-A 신규 4시험 파일 전부 PASS**(`results/full-node-test-compare-vs-r10g.json` `addedNames` 46) · 신규 실패 0 · 기존 실패 해소 0 · 누락 0. `--test-force-exit` 미사용 · registry ok=true(225=225) · 취약 파일 선언 시험 누락 0.
- **골든63**: R10-G 기준 대비 `changedDocs 0 · changedFields 0`.
- 지정 26시험 + 최종 unit 25시험(`final-unit-sanity.json`) 재실행 — 전건 예상 상태(위 §0).

## 4. 실 PG18.7(127.0.0.1:55467) DB54 51파일 (3배치 18/24/9, 타이머 unref 하네스)

- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0** (배치 시간 236.6s / 240.8s / 123.5s).
- 배치별 서버 로그 3종: `results/db54-final/postgres-server-batch-20261230-224101.log` / `…224509.log` / `…224720.log`; `results/db54-server-log-scan.json` — `57014` 0 · `deadlock` 0 (배치 로그 3종 + TAP 51전수). 타이머 unref **70줄**(`logs/db54-timer-unref.jsonl`, setTimeout 42 · setInterval 28 — 지연 90000/600000 등).
- 실패 시그니처 vs R10-G(`results/db54-failure-signatures-vs-r10g.json`): 실패 이름 **52/52 동일**, 신규 0·해소 0, strict 52/52 · 날짜정규화 52/52.

## 5. R11-A · R11-B 표적 (실 PG+HTTP, 최초·최종 클린 재빌드 뒤 동일)

### 5.1 R11-A (`PRODUCT-FINANCIAL`)
- 단위: **ZJ 9/9 · OW 10/10 · HB 7/7 · 매핑 20/20** (26/26). v2→v3 매핑표 `results/v2-v3-permission-mapping-16.json`(16건 3분류: FROZEN-V2 4파일 16건 유지 · LEGACY-V2 4 · SEMANTIC-V3 16).
- HTTP `r11a_verify` **9/9 (19/19 checks)** — HB-R1~R3(라우트 EDIT/RESTORE/backfill 행 id 결박·`ORIGIN_ROW_ID_MISMATCH` 409) · OW-H01~H05(명시적 0원·미기재·HELD·충돌) · R11-11H(하한 70억 vs 실현 가능 최소 90억). 최종 클린 재빌드 뒤 `r11a-fs` 9/9(19/19).
- `d10b_verify` **18/18 (41/41)** — 최종 `d10b-fs` 18/18.

### 5.2 R11-B (`OPERATIONAL-CUTOVER`)
- **RB-74~87 14/14** (search_path 오염·pg_locks 관측·스냅샷 관측 분리·완료 기록 내구성·rc 6 계약).
- **RB-01~73 74/74**: RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18(**RB-72 rc 6 계약** — code 6 · COMMITTED · dbChanged 2 · commitRecordDurable false · operationalEvidenceComplete false).
- **IS TRUE CHECK 10/10**(`results/ext-r7-15-check-truth.json`: newAllMatch true · oldAllMatch false — 레거시 `operation=NULL,restoreOf=7` 1건만 불일치 · tablesAfterReset 45 · leftoverScratchTables []).
- 최종 클린 재빌드 뒤 `rb-r11b-fs` 14/14 · `r7c/r8c/r9c/r10c-fs` 17/18/21/18 전건 PASS. 가드 회귀는 R11-B 라운드와 동일하게 R9-G 통합 참조 트리(`dart-r9`)에서 실행.

## 6. Chromium 관리자 종단

- **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 비루프백 차단 기록.
- 대표 PNG: `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` → `/workspace/downloads/d03-r11g-admin-final.png` (sha256 `091d78a7…`).
- identity 하네스 시나리오 ③ 금액 조정 1곳(투명 고지 §8-7): 원래 3,000,000,000/100% 는 조달 2,000,000,000 초과로 `FINANCIAL_CONSISTENCY_CONFLICT` 400 — R10-G·R11-G 제품 코드(`assessFinancialConsistency`)가 동일하게 CONFLICT 를 반환함을 순수 함수 대조로 확인했고, 하네스 금액을 1,000,000,000/50% 로 조정해 20/20 확인(`logs/harness-identity-amounts-diff.patch`).

## 7. 신규 변이 39건 전수

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R11-A (`MUT-R11A-01~20`) | 20 | **20** | 0 | 0 | 원복 20/20 · cleanRebuildRc 0 |
| R11-B (`MUT-R11B-01~19`) | 19 | **19** | 0 (survived []) | 사전검사 OK | `ae1c6ffa…`=최종 (`restoredIdentical true`) |
| **합계** | **39** | **39** | **0** | — | 전건 원복 |

- R11-A: identity 6 · shared 6 · snapshot 5 · routes 3(HTTP `mut-r11a-18~20`) KILLED. R11-B: `results/mutations-r11b/MUT-R11B-01..19.json` + `summary.json`. 결과: `results/mutations-r11a.json`, `results/mutations-r11b/`.

## 8. R11-C 게이트 평가기·자체시험·최종 매트릭스

- `results/r11c-full-evaluation.json` (R11-G 패키지 안에서 `gate_evaluator_r11.py --root <동결 R10-G> --mode FULL` 재실행, `logs/r11c-gate-evaluation.log`):
  - **39/39 통과** · `evaluationSucceeded=true` · `evaluationComplete=true` · `coverageComplete=true` · `evidenceConsistent=true` · `requiredGateCount 39` · `evaluatedGateCount 39` · `verifiedGateCount 27` · `passingGateCount 39` · `failedGates []`
  - 상태 분포: `VERIFIED` 27 · `BASELINE_UNCHANGED` 2(G11,G12) · `CONTRACT_TRANSITION` 7(G13,G15,G16,G20,G22,G24,G39) · `KNOWN_LIMITATION_REPRODUCED` 1(G21) · `DISCLOSED` 2(G32,G33) · `overallState EVIDENCE_CONDITIONS_MET`
  - **`allPass` 키 없음** · `approvalIssued=false` · `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `unresolvedRisks {failedOrIncomplete: [], knownLimitations:[G21], disclosedNotExecuted:[G32,G33], baselineUnchanged:[G11,G12]}`
- `GT-01~32`: `results/gt-01-16-selftest.json` 16/16 DETECTED · `results/gt-17-32-selftest.json` 16/16 DETECTED = **32/32 DETECTED (46 subcase)** · `realEvidenceUnchanged true`(digest `bd5f115a…`, 1,676파일) · `behaviorAssurance` 불리언 전부 true · `literalPassPatternMatches 0`. G38 이 evaluator/runner/contract SHA·독립 표적 계약·사본별 지문을 재검증해 VERIFIED.
- **`FINAL-GATE-MATRIX.json`**: 위 평가 결과를 `gateEvaluation` 으로 담고, 3단위 상태를 분리 기록:
  - `unitStates.R11-A.state = "VERIFIED"` (ZJ/OW/HB/매핑·HTTP·d10b·변이 20·전체 node 비전환 신규 0·골든 0/0)
  - `unitStates.R11-B.state = "VERIFIED"` (RB-74~87 14/14·RB-01~73 74/74·IS TRUE CHECK·RB-72 rc 6·변이 19·`operationalCutoverReady=false`)
  - `unitStates.R11-C.state = "EVIDENCE_CONDITIONS_MET"` (39/39·evidenceConsistent·32/32·approvalIssued false)
  - 최상위: `approvalIssued=false` · `technicalReadiness`/`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR` · `evaluationSucceeded=true` · `evidenceConsistent=true` · **`allPass` 키 부재**(빌더 assert 로 보장)

## 9. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 제품 저장소 쓰기·커밋·푸시·PR 0.
- 입력 9종 sha 일치, 동결 16폴더(R7-G~R10-C + R10-G + R11-A/B/C) **6,816줄** `sha256sum -c` FAILED 0(`results/boundary-check.json`).
- 정리 전 자원: 총 **1,797,517,226 B(1.67 GiB) · 89,963파일** (`results/resource-accounting-pre-cleanup.json`, 1회 실측 — 연속 표본 아님). PG 실행마다 `pg_ctl -m fast stop` rc 0 · **55467 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json`).
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.

## 10. 한계·투명 고지 (`results/disclosures.json`)

1. **R11-A `reports.ts` 훅 2곳**: `routes/admin/reports.ts` INSERT 2곳(EDIT·RESTORE)에 `returning(id)` 후 같은 트랜잭션 재씰 UPDATE 2훅(EXT-R10-12 행 id 결박). R11-A 패키지에 포함·고지된 사항이며, R11-B/R11-C 와 파일 겹침 0.
2. **EXT-R7-16 / EXT-R7-19 (구 EXT-R9-13)**: 기존 변이 재실행 필요 **122건** 미실행, 기존 **127건** 영향도 매트릭스 미갱신 — 이번엔 신규 **39건**만 전수 실행.
3. **EXT-R7-17 / EXT-R7-20 (구 EXT-R9-14)**: 전역 타이머 unref 하네스 유지(60초 이상), 호출 위치 허용목록·예상 외 경고 미구현 — DB54 unref **70줄** 실측 기록.
4. **R11-B `r11b-1` 별도 운영 도구**: `scripts/rollback_guard.mjs` 는 저장소 추적 파일이 아니라 누적/델타 패치에 포함되지 않음(패키지 `scripts/rollback_guard.mjs`·입력 `r11b-from-r10c.patch` 로 대표). `operationalCutoverReady` 는 항상 false, rc 6 은 "COMMITTED·외부 재확인 성공, 운영 증거 미완성 — 구버전 기동·전환 보류" 계약.
5. **R11-B 가드 회귀 기준 트리**: R11-B 라운드와 동일하게 R9-G 통합 참조 트리(`dart-r9`)에서 실행(R10-G/R11-G v3 봉투 전환으로 v2 형식 시험이 새로 실패하는 것과 분리).
6. **EXT-R10-01 (비결정 test 6)**: 이번 DB54 실행에서 실패 이름 52/52 동일·strict 52/52 — 이전 라운드에서 서명 변동이 있던 `admin-power-map-api` test 6 은 R10-G와 동일 서명. 참고로 1차 실행에서 `security-chokepoints` D-045 가 1회 실패했으나 동일 코드·DB 재실행 6/6 PASS(공유 DB 시험 비결정 실패)로 확인, 최종 state 는 재실행 결과.
7. **Chromium identity 하네스 금액 조정(제품 무수정)**: 시나리오 ③ `R3_COPY`·`d3ok` 금액 3,000,000,000/100% → 1,000,000,000/50%(조달 2,000,000,000 이내). 원래 값은 `FINANCIAL_CONSISTENCY_CONFLICT` 400 이며 R10-G(r10g) 순수 함수와 R11-A(r11a) 순수 함수가 **동일하게 CONFLICT** 를 반환함을 대조 확인 — 제품 회귀 아님. diff: `logs/harness-identity-amounts-diff.patch`.
8. **전체 node 신규 실패 0**: R10-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R11-A 신규 46건 추가 전부 PASS.
9. **R11-C 판정기 계약**: 39게이트(G01~G39) 계약·고정 입력 목록(PINNED_INPUT_PATCHES 7키·PINNED_FROZEN_EVIDENCE 12키)은 R10-G 동결 시점 기준이며 동결 R10-G 루트를 대상으로 한다. GT-01~32 자체시험 산출물은 R11-C 패키지 원본을 SHA 결박(G38)으로 검증하고 R11-G 패키지에서 FULL 재실행(39/39·32/32 검출)으로 재확인했다.
10. **단일 `allPass` 없음**: `FINAL-GATE-MATRIX.json` 은 3단위 상태를 각각 분리하고, 평가 성공과 기술 준비도·업무 안전성·승인 여부를 분리한다(`approvalIssued=false`, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`).
11. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB 무접촉. `IAAS` 무접촉.

## 11. 산출물 목록

```text
downloads/d03-p2r11-g-final-integrated-20261230/
  00-R11G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (3단위 분리 상태 + R11-C 게이트 평가 G01~G39, allPass 없음)
  r11-delta-from-r10g.patch               (10파일, 157,009 B, 1da80fb9…)
  cumulative-r11-from-head.patch          (106파일, 2,305,779 B, d10abc9b…)
  results/  (r11c-full-evaluation.json · FINAL-GATE-MATRIX 관련 · gt-01-16-selftest.json · gt-17-32-selftest.json ·
             v2-v3-permission-mapping-16.json · patch-verification.json · tsc-summary.json · build-summary.json ·
             fingerprint-separation.json · manifest-contract-check.json · first-frozen-integrity.json ·
             full-node-test-summary.json · full-node-test-compare-vs-r10g.json · force-exit-registry-check.json ·
             golden63-compare.json · golden63-r11g.json · designated-regressions(-first-run).json · final-unit-sanity.json ·
             db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r10g.json · r11a-post/ · r11a-fs/ ·
             d10b-post/ · d10b-fs/ · rb-r11b-post/ · rb-r11b-fs/ · r7c/r8c/r9c/r10c-rb/ · *-fs/ · ext-r7-15-check-truth.json ·
             r6b-browser/ · browser-history/ · identity-browser/ · mutations-r11a.json · mutations-r11b/ · mut-MUT-R11B-*/ ·
             mut-r11a-18~20/ · boundary-check.json · disclosures.json · resource-accounting-pre-cleanup.json ·
             execution-timeline.jsonl · fingerprint-timeline.jsonl · cleanup.json)
  logs/     (tsc-* · build-api* · build-admin · apply-check-* · delta/cum-diff · golden63 · full-node-test-group_0..3 ·
             db54-batch1..3 · db54-timer-unref.jsonl · designated-run.out · r6b-browser-run · browser-history-run ·
             identity-browser-run · harness-identity-amounts-diff.patch · mut-r11a.log · mut-r11b.log ·
             r11c-gate-evaluation.log · manifest-contract.out · capture-fp-final.log 등)
  scripts/  (gate_evaluator_r11.py · gt_self_test_r11.py · make_final_gate_matrix_r11g.py · make_patch_verification_r11g.py ·
             boundary_check_r11g.py · fp_separation_r11g.py · manifest_contract_check_r11g.py · capture_fp.py ·
             db54_signature_compare_vs_r10g.py · run_designated_r11g.py · run_final_unit_sanity_r11g.py ·
             run_r11a_mutations.py · run_r11b_mutations.py · r11a_verify.mjs · r11b_rb_verify.mjs · rollback_guard.mjs(r11b-1) ·
             rollback_guard_r10c-1-baseline.mjs · 회귀/브라우저 러너 일체)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r11g-admin-final.png        (대표 스크린샷, 091d78a7…)
```
