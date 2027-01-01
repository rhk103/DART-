# 🧩 D-03 P2-R10-G — 최종 단일 지문 통합·GT-01~16 검증기 자체시험 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R10-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r9-from-head.patch`(100파일) = R9-G 위에 **R10-A(2파일) → R10-B(5파일) → R10-C(1파일 `scripts/rollback_guard.mjs`, 저장소 밖 운영 도구)** 를 격리 트리 `/workspace/.tmp/d03_r10g/dart`에 **겹침 0 무충돌 통합** → 단일 최종 트리에서 정적·빌드·결합 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55464`)·Chromium·신규 변이 44건 전수 → **`EXT-R9-01` 대응 최종 게이트 판정기 전면 교정 + `GT-01~16` 검증기 자체시험** → `FINAL-GATE-MATRIX.json`(G01~G39).
- **EXT-R8-15 반영**: 최초 클린 빌드 직후(19:12:13 api / 19:12:24 admin) **19:12:29** `first` 지문 4종을 즉시 선동결하고 19:12:36 api/admin dist를 읽기전용 사본(`dist-first-frozen/`)으로 동결했다. **전체 `node --test`·골든63·지정 단위·DB54·PG/HTTP 회귀·F1·Chromium 전부가 이 `first` 산출물에서 실행**됐고, 변이 44건 원복 뒤 클린 최종 빌드(19:48:37)의 `final`과 대조해 **스탬프 정규화 194/194 일치 = first raw** 를 확인했다.
- **EXT-R9-01 반영(핵심 변경)**: 구 `make_gate_matrix_r9g.py`의 무조건 `True` 게이트 5건(G03/G04/G31/G32/G33)과 `G11`(파일 수만)·`G18`(단언 개수만)·`G28`(부분 검사)을 전면 교체했다. `scripts/gate_evaluator_r10g.py`는 39개 전 게이트를 `results/gate-contract.json` 기대값과 **실제 증거 파일 파싱**으로 판정하며, 무조건 통과 게이트 0건이다. 실제 동결 증거를 건드리지 않고 **사본 입력만 변조**하는 `scripts/gt_self_test_r10g.py`로 **GT-01~16 16/16 을 `PASS`가 아니라 `FAIL`로 검출**했다(`results/gt-01-16-selftest.json`).
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - R9-G 누적 `cumulative-r9-from-head.patch` — 100파일 · 2,124,074 B · `9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714`
  - R10-A `r10a-from-r9g.patch` — 2파일 · 38,470 B · `7463d35e17862c0c9070dbb7c2d47593095a22d16e98086ea5c15a9d4d99f1e7`
  - R10-B `r10b-from-r9g.patch` — 5파일 · 95,835 B · `ba18b1223190bc0f5553ef226d5b00e66a1e27f6703efd75a9da2ac0eb713c8c`
  - R10-C `r10c-from-r9c.patch` — 1파일 · `4e2361397164ee5ac2d59a0b8bbcead4faaa93d7c7be4347d61bed5a15dc0b9e` → 가드 `r10c-1` `5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf` (`r9c-1` 기준선 `dcbb8f84…`)
  - 외부 감사 원문 v8.40 `d03-v840-audit-reply-20261230.txt` `7ae6ea5b6e62a5c665ebb8d334e74bf6467354c17260dc48c02e95ca30d90556`
- 산출물: `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/`(자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r10g-admin-final.png`(sha256 `f7f20abf706cd7a54211c1df188b7975dc0db32e10ac94b856297711d9d1eea0`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55464`**, role/db `r10g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r10g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r9g`(cumulative-r9 100파일, 1,495) → `r10a`(2, 1,496) → `r10b`(5, **1,497**). 전 단계 `git apply --check` rc 0. **R10 3트랙 파일 겹침 0** (R10-A `parse/financial-fact-identity.ts` + ZI 시험 / R10-B `routes/admin/{shared,power-map,reports}.ts`·`lib/correction-history-snapshot.ts` + 신규 시험 / R10-C `scripts/rollback_guard.mjs` 운영 도구). HEAD 대비 변경 **102파일**, R9-G 대비 delta **7파일**, DDL/SQL 변경 **0** |
| 산출 패치 | **`r10-delta-from-r9g.patch`** 7파일 · 134,305 B · `5e66e5ef698c2b1eee98481d50ced2c97b8b71792805862680834b2c369e3e27`(= R10-A 38,470 + R10-B 95,835 정확) · **`cumulative-r10-from-head.patch`** 102파일 · 2,197,178 B · `f8427b1846bad0c7095b9c7bf6428235fe95e0ee0b86eee18ebc8118e9e43586` · **`r10c-from-r9c.patch`** `4e236139…` → `scripts/rollback_guard.mjs` `5909bd07…`. 깨끗한 r9g/HEAD에 적용 → **tree `2c06dd2f75301717bdfdc902ef07a7e7404f1fee` = r10b tree** (diff 0) · r9c-1 가드에 적용 → `5909bd07…` |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 rc 0 (0B)** · api `node ./build.mjs` rc 0 **194파일** (`version=20261230-1912 commit=6214bcf buildTime=2026-12-30T19:12:11+09:00`; 원복 뒤 클린 19:48:35/19:48:37) · admin `vite build` rc 0 **104파일** |
| 결합 지문 4값 | 1,795파일(소스 **1,497** + api 194 + admin 104). raw first `a6f132899ff1…` · raw final `0e43cc423cdc…` · **스탬프 정규화 `a6f13289…` (= first raw, 194/194)** · 경로+스탬프 `323e3d0b949b…`(경로 의존 api 58파일, admin 0) · `manifest-contract-check.json` **allPass true** · 동결 사본 api 194/admin 104 무변경 |
| 전체 `node --test` | 4분할(**221파일**) 합계 **1,589 tests · 1,503 PASS · 75 FAIL · 11 SKIP**. R9-G(1,569/1,499/59/11) 대비 추가 20 = ZI 10 + R10-B 단위 10, 누락 0. **신규 실패 16건 = 전부 의도적 v3 계약 전환**(`r5c 4·r6c 3·r7c 5·r8c 4`, v2 봉투 형식 고정 단언) · 비전환 신규 실패 **0** · 기존 실패 해소 0. `--test-force-exit` 미사용, `check_force_exit_registry` ok=true(221=221) |
| 지정 회귀(단위) | **ZI 10/10** · **R10-B 단위 10/10** · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11 (4파일 실패 16건은 v3 전환만) |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 타이머 unref 74건 · 배치별 서버 로그 3종 보존(19:25:06 / 19:29:07 / 19:31:57) · 실패 이름 R9-G와 **52/52 동일**, 신규 0·해소 0, strict·날짜정규화 51/52(기존 비결정 `admin-power-map-api` test 6 변동) |
| R10 신규·기존 PG 회귀 | **d10b_verify 18/18(41/41)** · **RB-56~73 18/18** · r8b 18/18 · fc 16/16 · m05 5/5 · r6b 20/20 · f6 51/51 · rblegacy 17/17 · rb18 18/18 · rb-r9c 21/21 · rb-r10c 18/18 · repo r8b 9/9 · repo r10b 10/10 · EXT-R7-15 CHECK 신규 10/10(기존 9/10). **의도적 v3 전환/계약 전환으로 분리한 항목**: r9b 13/15(`R9B-05·07`) · route 7/10(`R8C-R01·07·08`) · w 31/33(`W-11·12`) · r3b 21/22(`E-01`) · r2b 25/26(`R2B-07-01a`) · h 13/14(`H-13`) · r6c 1/4(`R6C-01~03`) · rollback 18/22(v2 형식 4검사) · HT v2 프로브 12/22(knownLimitations `HT-17`, 실패 10) |
| Chromium 관리자 종단 | **R6-B 15/15** · **이력 25/25** · **identity 20/20** · console error 0 · 대표 `d03-r10g-admin-final.png` (이력 하네스의 v2 envelope version literal 2→3 1곳만 하네스에서 갱신, 제품 무수정) |
| 신규 변이(전수) | **R10-A 13/13 + R10-B 14/14 + R10-C 17/17 = 44/44 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복·sha 일치 |
| 게이트 판정기·GT 자체시험 | **`gate_evaluator_r10g.py` 전면 교정(무조건 True 0건)** · `FINAL-GATE-MATRIX.json` **G01~G39 전 게이트 통과** · **GT-01~16 16/16 사본 변조 `FAIL` 검출** · clean control PASS · 실제 증거 다이제스트 전후 동일 |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 12폴더 **4,987줄** `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **55464 FREE** · `/workspace/.tmp/d03_r10g` 삭제 완료(잔여 0) |

---

## 1. 통합 트리·패치 계보

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `7a96295` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r9g` | (r9g) | `cumulative-r9-from-head.patch` (`9135b494…`, 100파일) | 1,495 |
| 2 | `r10a` | (r10a) | `r10a-from-r9g.patch` (`7463d35e…`, 2파일) | 1,496 |
| 3 | `r10b` | `6214bcf597281a0507a32bf42e4d4254538d18f3` | `r10b-from-r9g.patch` (`ba18b122…`, 5파일) · tree `2c06dd2f…` | **1,497** |
| 4 | `r10c(ops)` | — | `r10c-from-r9c.patch` (`4e236139…`, 1파일) — r9c-1 가드에 적용 → `5909bd07…` | — |

- R10 delta 7파일: `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts`, `artifacts/api-server/src/lib/correction-history-snapshot.ts`, `artifacts/api-server/src/routes/admin/{power-map,reports,shared}.ts`, `artifacts/api-server/test/d03-r10a-finance-overlap-zi.test.mjs`, `artifacts/api-server/test/d03-r10b-ownership-envelope.test.mjs`.
- 산출 패치 검증: 깨끗한 r9g에 delta 적용 tree = r10b tree, 깨끗한 HEAD에 cumulative 적용 tree = r10b tree (`logs/delta-diff.txt`, `logs/cum-diff.txt`), r9c-1 가드에 r10c patch 적용 sha = `5909bd07…` (`logs/r10c-guard-apply.txt`).

---

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

- tsc 4종 rc 0·0B (`results/tsc-summary.json`), api 최초 빌드 194파일·admin 104파일 (`results/build-summary.json`).
- 지문 4값(`results/fingerprint-separation.json`): raw first `a6f13289…`, raw final `0e43cc42…`, 스탬프 정규화 `a6f13289…`(= first raw, 194/194), 경로+스탬프 `323e3d0b…`; raw 차이는 api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰뿐. `results/manifest-contract-check.json` allPass true · errors [] · 1,795줄(소스1,497 + api194 + admin104). `results/first-frozen-integrity.json` 동결 사본 api 194/admin 104 무변경.
- **선동결 시각 순서**: 통합 19:11:21 → tsc 19:12:11 → 최초 api 빌드 19:12:13 → admin 빌드 19:12:24 → **first 지문 19:12:29 → first dist 동결 19:12:36 → 전체 node test 시작 19:12:50** → DB54·회귀·Chromium → 변이 19:44:59~19:48:16 → 클린 재빌드 19:48:35/19:48:37 → **final 지문 19:48:46** → 최종 sanity 19:49:50~19:51:10 → 경계 19:53:10 → 정리. (`results/execution-timeline.jsonl`, `results/fingerprint-timeline.jsonl`, `results/cleanup.json`)

---

## 3. 전체 `node --test`·골든63·지정 회귀

- 전체 4분할 221파일: **1,589 · 1,503P · 75F · 11S**. 그룹별 319(299/20/0), 569(526/34/9), 388(376/10/2), 313(302/11/0). R9-G 대비 **신규 실패 16건은 전부 의도적 v3 계약 전환**(`results/full-node-test-compare-vs-r9g.json` `newFailNames` 16개: EXT-R5-11/12/13, H-03×2, H-13×2, HT-01/02/05/07/08/09·10/18/20/21 — 모두 v2 봉투 형식 고정 단언) · 비전환 신규 0 · 기존 해소 0 · 추가 20(ZI 10 + R10-B 단위 10). `--test-force-exit` 미사용 · registry ok=true(221=221).
- **골든63**: R9-G 기준 대비 `changedDocs 0 · changedFields 0` (`results/golden63-compare.json`).
- 지정 단위 22종(`results/designated-regressions.json`, 최초 원본 보존 `designated-regressions-first-run.json`) 및 최종 클린 재빌드 뒤 21종(`results/final-unit-sanity.json`) 재실행 — 전체 통과 항목과 v3 전환 4파일(16건)을 분리 기록.

---

## 4. 실 PG18.7(127.0.0.1:55464) 통합 검증

### 4.1 DB54 51파일 (3배치 17/22/12)
- **372 tests · 319 PASS · 52 FAIL · 1 SKIP · `dart-template 72/72` · timedOut 0**.
- 배치별 서버 로그 3종: `results/db54-final/postgres-server-batch-20261230-192506.log` / `…192907.log` / `…193157.log`; `results/db54-server-log-scan.json` — `57014` 0 · `deadlock` 0 (배치 로그 3종 + TAP 51전수). 타이머 unref 74건(`logs/db54-timer-unref.jsonl`).
- 실패 시그니처 vs R9-G: 실패 이름 **52/52 동일**, 신규 0·해소 0, strict 51/52 · 날짜정규화 51/52 — 1건은 R9-G에서 규명된 기존 비결정 실패시험(`admin-power-map-api` test 6)의 실행별 서명 변동(투명 고지).

### 4.2 R10 신규·기존 회귀 (`results/*-final`, `results/*-fs`)
| 시험 | 최초(first dist) | 최종 재빌드(fs) | 비고 |
|---|---:|---:|---|
| **d10b_verify (R10-B 신규)** | 18/18 (41/41) | 18/18 | R10B-01~15 + HT-23~25 |
| **r10c_rb_verify (R10-C 신규 RB-56~73)** | 18/18 | 18/18 | guard `5909bd07…` |
| r8b_verify | 18/18 (65/65) | 18/18 | |
| r9b_verify | 13/15 (40/42) | 13/15 | **v3 전환**: R9B-05·R9B-07(v2 수동 봉투) |
| r8c_route_verify | 7/10 (21/25) | 7/10 | **v3 전환/교정**: R8C-R01(v3 라벨 V3_ROW_BOUND), R8C-R07(수동 v2 봉투 자동복원 차단), R8C-R08(R9-B 409→200) |
| fc / m05 | 16/16·5/5 | 16/16·5/5 | |
| w+W2 | 31/33 (170/172) | 31/33 | **v3 전환**: W-11·W-12(봉투 v2 형식 단언) |
| r6b / r3b / r2b | 20/20·21/22·25/26 | 동일 | **v3 전환**: E-01, R2B-07-01a |
| h / r6c | 13/14·1/4 | 동일 | **v3 전환**: H-13, R6C-01~03 |
| f6 3경로 | 51/51 | 51/51 | |
| RB-01~16(+09b)/17~34/35~55 | 17/17·18/18·21/21 | 동일 | r10c-1 가드 |
| 롤백 호환 | 18/22 | 18/22 | **v3 형식 4검사 전환**(v2 version/7키/HEAD 오인 서술 고정) |
| HT v2 프로브 | 12/22 · knownLimitations [HT-17] | 동일 | 실패 10 = v2 프로브(HT-01/02/07/08/09/10/18/19/20/21), **v3 HT-23~25는 d10b_verify가 실측** |
| repo r8b/r10b (실 PG) | 9/9·10/10 | 9/9·10/10 | |
| IS TRUE CHECK | 신규 10/10 (기존 9/10) | — | leftover scratch [] |

### 4.3 F1·Chromium
- **F1 7태그 76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12), 모든 checks `pass:true`, **unit-admin 358/358 fail 0** (`results/f1/`).
- **Chromium**: R6-B 15/15 · 이력 25/25 · identity 20/20 · console error 0 · 대표 PNG `/workspace/downloads/d03-r10g-admin-final.png` (`f7f20abf…`). 이력 브라우저 하네스의 `__d03CorrectionHistory === 2` 고정 1곳을 v3 계약에 맞춰 `=== 3`으로 갱신(제품 코드 무수정; 하네스 수정 투명 고지).

---

## 5. 신규 변이 44건 전수

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R10-A (`MUT-R10A-01~13`, `parse/financial-fact-identity.ts`) | 13 | **13** | 0 | 0 | 원복 sha `2d47597a…` 동일 |
| R10-B (`R10B-MUT-01~14`, shared/snapshot/reports, 변이마다 api 재빌드 + d10b_verify 실 PG) | 14 | **14** | 0 | 0 | originSha=finalSha(shared `2c00e196…`·snap `921d2c15…`·reports `04ef7746…`) |
| R10-C (`MUT-R10C-01~17`, `scripts/rollback_guard.mjs`, r10c_rb_verify 실 PG) | 17 | **17** | 0 | 0 | final `5909bd07…` = original |
| **합계** | **44** | **44** | **0** | **0** | 전건 원복 |

- 원복 뒤 소스 `git status` clean · `git diff r10b` 0줄 → 클린 재빌드 2회 → `final` 지문 → 최종 sanity 전건 예상 상태 확인.

---

## 6. EXT-R9-01 — 최종 게이트 판정기 전면 교정과 GT-01~16 자체시험

- **`scripts/gate_evaluator_r10g.py`**: G01~G39 전 게이트가 `results/gate-contract.json`의 기대값과 실제 증거 파일을 파싱·대조. **무조건 통과 게이트 0건**(자체시험 `hardcodedTrueGateCount: 0`). 각 게이트는 v8.40 §6.6 권고 기계상태(`VERIFIED`/`BASELINE_UNCHANGED`/`CONTRACT_TRANSITION`/`KNOWN_LIMITATION_REPRODUCED`/`DISCLOSED`)를 명시하며, `CONTRACT_TRANSITION`·`KNOWN_LIMITATION_REPRODUCED`·`DISCLOSED`를 정상 PASS와 분리한다.
- **핵심 교정**:
  - `G11`: DB54 파일 51개 뿐 아니라 **51파일 각 TAP 파싱 합계 372/319/52/1**, `dart-template 72/72`, 파일별 `tests=pass+fail+skipped`·`len(notOk)=fail`·`timedOut=false`, **실패 이름 multiset 52 동일**, `57014` 0·`deadlock` 0, 배치 서버 로그 3종·unref 74건까지 실제 검증.
  - `G18`: F1 체크 개수 76 뿐 아니라 **각 체크 `pass===true`·false 0**, unit-admin 로그의 `# pass 358 # fail 0` 실제 파싱 검증.
  - `G28`: 최종 sanity **대상 집합 20키 정확 일치** + fullPass 11키 `fail===0`·`pass===total`, 전환 9키는 허용된 실패 이름 집합만 정확 일치, **`fail` 필드 누락을 0으로 간주하지 않음**(`EVIDENCE_INCOMPLETE`), final-unit 21키 정확 일치(17 fullPass 실패 0 + 4 v3 전환 기대치).
  - `G02`·`G06`·`G26`·`G27`·`G29`·`G34`: apply/tree·PASS/SKIP 구성·체크 총수 일치·전체 변이 registered/원복·SHA256SUMS 누락/중복/미등재/해시·시각 순서를 각각 실제 판정식에 포함.
- **`scripts/gt_self_test_r10g.py`**: 실제 동결 증거를 수정하지 않고 **사본 입력만 변조**해 판정기를 16회 시험.
  - **GT-01~16 16/16 DETECTED**(`tamperedDetected: true`) — 각 표적 게이트가 `FAILED`/`EVIDENCE_INCOMPLETE`로 정확히 잡힘.
  - **clean control PASS**(G38 제외 전 게이트 통과) · `realEvidenceDigestBefore == After` · `hardcodedTrueGateCount 0`.
  - GT 목록: GT-01 tsc rc / GT-02 빌드 산출물 / GT-03 dart-template 71/72 / GT-04 DB54 PASS 감소 / GT-05 DB54 SKIP 증가 / GT-06 F1 1단언 false / GT-07 unit-admin 357/358 / GT-08 최종 단위 ID 누락 / GT-09 최종 회귀 `fail` 필드 누락 / GT-10 변이 SURVIVED 공존 / GT-11 G21 경로 오류 / GT-12 선동결 앞선 시험 시각 / GT-13 최종 지문·후보 불일치 / GT-14 체크섬 누락·중복·미등재(3 subcase) / GT-15 공개만·미실행 / GT-16 HT-17 한계 재현을 정상 복원으로 오인.
- 최종 매트릭스 `FINAL-GATE-MATRIX.json`: `allPass: true` · `gateCount: 39` · `failedGates: []` · 상태 분포는 파일 참조(각 게이트 `expected`/`actual`/`state`/`evidence`/`errors` 포함).

---

## 7. 경계·정리·자원

- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 쓰기·커밋·푸시·PR 0.
- 동결 증거 12폴더(R7-G·R8-A/B/C/G·R9-A/B/C/G·R10-A/B/C) **4,987줄** `sha256sum -c` FAILED 0. 입력 7종 sha 일치.
- 자원(삭제 전): 총 **2,438,272,389 B**(2.27 GiB) · 131,774파일 (`results/resource-accounting-pre-cleanup.json`; `maxObserved`는 실행 중 resource-samples 22표본 기준 — 연속 표본 아님을 공개). PG는 실행마다 `pg_ctl -m fast stop` rc 0 · **55464 FREE** · `postmaster.pid` 없음 · 임시 루트 삭제 완료(`results/cleanup.json`).
- 외부·운영: 운영 DB 0 · 실 텔레그램 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node/HTTP 시험 비루프백 egress guard 차단, Chromium 비루프백 abort.

---

## 8. 한계·잔여·투명 고지

1. **EXT-R7-16 / EXT-R9-13 (미해소·공개)**: 기존 변이 재실행 필요 **122건**은 이번에도 재실행하지 않았고, 기존 127건 영향도 매트릭스도 갱신하지 않았다. 이번 R10-G에서 전수 재실행한 것은 **신규 44건(R10-A 13 + R10-B 14 + R10-C 17)** 뿐이다.
2. **EXT-R7-17 / EXT-R9-14 (부분 반영·공개)**: DB54 배치별 서버 로그 3종 보존. 전역 타이머 `unref` 하네스(`r5g_timer_unref.mjs`)는 R7-G~R9-G와 동일하게 60초 이상 전역 타이머에 적용되며 호출 위치 허용목록·예상 외 경고는 미구현(74건 기록).
3. **R10-B v3 계약 전환**: 기존 v2 봉투 형식 고정 단언(전체 node 신규 실패 16건, 지정·최종 unit 16건, r9b 2, route 3, w 2, r3b 1, r2b 1, h 1, r6c 3, rollback 4, HT v2 프로브 10)은 **의도적 계약 전환**으로 분리했다. 업무 단언(값·거부 코드·복원 권한)은 통과하며 새 v3 계약은 d10b_verify(18/18)와 R10-B 단위(10/10)가 실측한다. 과거 v2 이력의 자동 쓰기 복원은 `UNVERIFIED_LEGACY_V2`로 차단된다.
4. **DB54 기존 비결정 실패 1건**: `admin-power-map-api` test 6은 R8-G/R9-G에서 두 버전 모두 실패·서명 변동이 확인된 기존 실패다. 이번에도 실패 이름 52/52 동일, strict/날짜정규화 51/52.
5. **R8C-R08**: R9-B EXT-R8-08 교정으로 power-map 정상 복원이 409→200으로 바뀐 의도된 전환(route 7/10의 한 항목).
6. **HT-17**: v2 봉투는 내용 기준 표시만 가능(`V2_CONTENT_ONLY`)이라는 기존 한계가 남아 있다. v3 봉투 경로의 복사 봉투 거부는 HT-23~25가 실측한다.
7. **하네스 수정**: ① `r5g_history_browser.mjs` v2 envelope version literal 2→3 1곳(제품 무수정). ② R10-G용 경로·포트·태그·기대 수치 갱신(`gate_evaluator_r10g.py`, `gt_self_test_r10g.py`, `make_patch_verification_r10g.py`, `boundary_check_r10g.py`, `fp_separation_r10g.py`, `manifest_contract_check_r10g.py`, `db54_signature_compare_vs_r9g.py`, `run_r10a_mutations.py`). ③ R10-A는 패키지에 변이 러너가 없어 R10-A 보고서 §5 변이 13건 정의를 R10-G에서 재구성·전수 재실행했다.
8. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. `scripts/rollback_guard.mjs`는 저장소 추적 파일이 아니므로 누적/델타 패치에 포함되지 않으며 산출물 `scripts/rollback_guard.mjs`(r10c-1)와 `r10c-from-r9c.patch`로 대표한다.

---

## 9. 산출물 목록

```text
downloads/d03-p2r10-g-final-integrated-20261230/
  00-R10G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G39, evidence-driven v2)
  r10-delta-from-r9g.patch                (7파일, 134,305 B, 5e66e5ef…)
  cumulative-r10-from-head.patch          (102파일, 2,197,178 B, f8427b18…)
  r10c-from-r9c.patch                     (1파일, 4e236139… → guard 5909bd07…)
  results/  (gate-contract.json · gt-01-16-selftest.json · patch-verification.json · tsc-summary.json · build-summary.json ·
             fingerprint-separation.json · manifest-contract-check.json · first-frozen-integrity.json · full-node-test-* ·
             force-exit-registry-check.json · golden63-* · designated-regressions*.json · final-unit-sanity.json ·
             db54-final/ · db54-server-log-scan.json · db54-failure-signatures-vs-r9g.json · *-final/ · *-fs/ · f1/ ·
             r6b-browser/ · browser-history/ · identity-browser/ · mutations-r10a.json · mutations-r10b.json · mutations-r10c/ ·
             ext-r7-15-check-truth.json · boundary-check.json · resource-accounting-pre-cleanup.json · disclosures.json ·
             execution-timeline.jsonl · fingerprint-timeline.jsonl · cleanup.json 등)
  logs/     (tsc-* · build-api* · build-admin · apply-check-* · delta/cum-diff · golden63 · full-node-test-group_0..3 ·
             db54-batch1..3 · db54-timer-unref.jsonl · final-* · chromium/browser-run · mut-r10a/b/c.log · boundary-check.out 등)
  scripts/  (gate_evaluator_r10g.py · gt_self_test_r10g.py · make_patch_verification_r10g.py · boundary_check_r10g.py ·
             fp_separation_r10g.py · manifest_contract_check_r10g.py · db54_signature_compare_vs_r9g.py · run_r10a_mutations.py ·
             rollback_guard.mjs(r10c-1) · rollback_guard_r9c-1-baseline.mjs · 회귀/변이 러너 일체)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r10g-admin-final.png        (대표 스크린샷, f7f20abf…)
```
