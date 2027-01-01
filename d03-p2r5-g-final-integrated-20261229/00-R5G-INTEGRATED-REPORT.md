# 🧩 D-03 P2-R5-G — 최종 단일 지문 통합 검증 보고서 (R5-A + R5-B + R5-C)

- 작성: 2026-12-29 (Asia/Seoul)
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r4-from-head.patch`(`91e1613e…`, 88파일) 위에 **R5-A(9파일) → R5-B(1파일) → R5-C(7파일)** 를 격리 트리 `/workspace/.tmp/d03_r5g/dart`에 통합 → 단일 최종 트리에서 정적·빌드·3단계 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55449`)·Chromium·변이 33건 전수 → `FINAL-GATE-MATRIX.json`
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - R4-G 누적 `cumulative-r4-from-head.patch` — 88파일, 1,581,743 B, `91e1613eb8786f1010fe2878ce71c0a69363c34608b1cad2108d8af36eb88c04`
  - R5-A `r5a-from-r4g.patch` — 9파일, 120,142 B, `ae86b8a69a52f6bc7492b844de5417fe70561873fc289f8d04e096deb63426ca`
  - R5-B `r5b-from-r4g.patch` — 1파일, 20,257 B, `2e17df1d9361e050f8a5559f7b512c4dc3a2011ac92b491b38bebf2f06b45686`
  - R5-C `r5c-from-r4g.patch` — 7파일, 74,366 B, `480466de55c9a54ba1ae3c2696441705358a05fd2fc20a4a865f698de099601b`
- 산출물: `/workspace/downloads/d03-p2r5-g-final-integrated-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r5g-admin-final.png`
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55449`**, role/db `r5g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r5g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r4g`(88파일) → `r5a`(9) → `r5b`(1) → `r5c`(7). 전 단계 `git apply --check` rc 0. **`routes/admin/shared.ts`는 텍스트 충돌 0으로 그대로 적용됐고, `git merge-file`(base=r4g, ours=r5b, theirs=r5c) 3-way 결과와 바이트 동일**임을 확인해 R5-B·R5-C 양쪽 의도 100% 보존 검증(R5-B 기호 `ResolvedIdentityBinding`·`AMBIGUOUS_LEGACY_NAME`·`MIXED_ARRAY_ELEMENT`·`validateWholesaleDraftContracts` 등 존재, R5-C가 제거한 R4-B 추정 헬퍼 `ExtractionCorrectionHistoryRecord/Snapshot`·`withExtractionCorrectionHistorySnapshots`·`resolveCorrectionRestoreSnapshot` 0건 → 신규 `lib/correction-history-snapshot.ts`로 이동). HEAD 대비 변경 **91파일**(R4 88 + R5 신규 3: `d03-r5a-financial-cell-authority.test.mjs`, `d03-r5c-history-restore.test.mjs`, `lib/correction-history-snapshot.ts`) · 추적 **1,486파일** |
| 산출 패치 | **`r5-delta-from-r4g.patch`** 16파일 · 214,516 B · `89930cfc88a67a18d2d8901d1a2e0edb16019bf215148494c24d7fd9e7c3d208` · **`cumulative-r5-from-head.patch`** 91파일 · 1,704,874 B · `9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`. 깨끗한 HEAD에 cumulative 적용 → `diff -rq` **0줄** · 깨끗한 R4-G에 delta 적용 → `diff -rq` **0줄** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일** · admin `vite build` exit 0 **104파일** |
| 결합 지문 3단계 | 1,784파일(소스 1,486 + api dist 194 + admin dist 104). **raw first** `ff87235376fdff3b6b1d6c20672a240031df6712ed9554df9860c07f45e54e2b` · **raw final(클린 재빌드)** `497335ac6dca52501c4b0c4346d2042434db660e3f912e5b43ed27330138e877` · **스탬프 정규화** `ff872353…`(= first raw) · **경로+스탬프 정규화** `17429fc26abcd62dad26cf7e6e24dc34b82b3e22b482f2f420756a4d21f56aca`(경로 의존 api dist 58파일, admin 0) · `manifest-contract-check.json` **allPass true** |
| 전체 `node --test` | 4분할 합계 **1,458 tests · 1,397 PASS · 59 FAIL · 2 SKIP** (= R4-G 1,417 + R5-A 30 + R5-C 11). 실패 59건 이름 multiset R4-G와 **diff 0**(신규 0·해소 0). **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(등록 시험파일 211=211, 선언 시험 누락 0) |
| 지정 회귀 | **R5-A 30/30**(ZD-01~12·PA-01~08·R4-04-A~C·C1C2-01~06+03b) · **ZC 18/18** · **ZB/FB 22/22** · **ZA 10/10** · **P2-A 18/18** · **PX 4/4** · **P2-C 36/36** · **P1-D 14/14** · **R1-B 6/6** · 렌더 골든 **14/14 diff 0** · parser-root-cause 17/17 · parse-golden-corpus 3/4(기존 88건 불일치 동일) · R5-C 단위 **11/11** · **골든63 changedDocs 0 · changedFields 0** |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 실패 이름 52 동명·신규 0·해소 0 · 시그니처 **동일 51 · 변경 1**(§4.2) |
| W + W2 | **32/32 케이스 · 157/157 단언**(W-01~16 16/16 · W2-01~12 12/12 · W2-13~16 4/4) |
| H-01~14 | **14/14 케이스 · 113/113 단언**(HTTP 141콜, egress 0) |
| 관리자·통합 | `unit-admin` **358/358** · `r3b_verify` **22/22 · 104/104** · `r2b_verify` **26/26 · 111/111** · `F6` **51/51** · `F1` **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12 · deadlock 0) |
| Chromium 관리자 종단 | **identity 20/20** (신원 병합·삭제·legacy 400 거부+복구) · **history 25/25** (근거 배지·복원 성공·거부) · R4-B 회귀 20/20 · R3-B 회귀 15/15 · console error 0 · 대표 스크린샷 `d03-r5g-admin-final.png` |
| 변이(전수 재실행) | **R5-A 15/15 + R5-B 8/8 + R5-C 10/10 = 33/33 KILLED · SURVIVED 0 · NOT_APPLIED 0** · 전건 원복(소스 sha·정규화 dist 기준선 일치) · 원복 뒤 최종 클린 재빌드 raw `497335ac…`·정규화 = first raw |
| 127건 매트릭스 | R5-D 도구(`build_mutation_impact_matrix_r5g.py`)로 **실제 R5 통합 변경 파일 기준 재산출**: 127 = RERUN_REQUIRED **122**(Tier1 DIRECT_R4 59 · Tier2 DIRECT_R5 11 + DIRECT_R5_SCOPE 31 = 42 · Tier3 21) + FROZEN 3(M1·M18·M7) + EXCLUDED 2(M228-12·M228-12S). **R5-G 미재실행 122건 투명 표기**(§6.3) |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 5폴더 `sha256sum -c` FAILED 0 · 입력 패치 4종 sha 일치 · DB DDL 변경 **0** · PG 종료 · `postmaster.pid` 없음 · 포트 **55449 FREE** · `/workspace/.tmp/d03_r5g`(944,286,850 B) 삭제 완료(잔여 0) · **정리 시각 20:28:30 KST < 매트릭스 생성 20:28:37 KST** |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r5g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `322f7f9fc0764be2c23646a0385b530138cdbfc4` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r4g` | `49e3f7e7b81f9092281602798057fd69dba61fa3` | `cumulative-r4-from-head.patch` (`91e1613e…`) | 88 |
| 2 | `r5a` | `7ffde2e84d9890ef6c1d128599b4ea49f7cbd97c` | `r5a-from-r4g.patch` (`ae86b8a6…`) | 9 |
| 3 | `r5b` | `0191ed8faa11b710cd6bf74a235b4b58fd7d35b4` | `r5b-from-r4g.patch` (`2e17df1d…`) | 1 |
| 4 | `r5c` | `bfb2ed9cebe3db243fe22eacd81de58a3f61830f` | `r5c-from-r4g.patch` (`480466de…`) | 7 |

- 전 단계 `git apply --check` rc 0. R5-A 9파일 전부 `parse/*` + 신규 시험 1, R5-B 1파일 `routes/admin/shared.ts`, R5-C 7파일(`build.mjs`, `lib/correction-history-snapshot.ts`(신규), `routes/admin/power-map.ts`, `routes/admin/reports.ts`, `routes/admin/shared.ts`, `test/d03-r5c-history-restore.test.mjs`(신규), `dart-admin/src/pages/reports/detail.tsx`).
- **충돌 해소 확인**: R5-C를 R5-A+R5-B 위에 적용한 결과는 텍스트 충돌 없이 rc 0으로 적용됐고, `shared.ts`에 대해 `git merge-file -p r5b.ts r4g(base).ts r5c_only.ts` 3-way 병합을 돌린 결과와 적용 트리의 `shared.ts`가 **바이트 동일**(`verify/3way/merge3.ts` vs 트리 파일 diff 0). R5-B 신설 기호(5회 미만 아님 전체 존재)와 R5-C 제거 대상 기호(0건)를 정적으로 확인했다. → **양쪽 의도 100% 보존**.
- HEAD 대비 변경 **91파일** = R4-G 88 ∪ R5-A/B/C. R5가 새로 넣은 파일 3개(`correction-history-snapshot.ts`, `d03-r5a-financial-cell-authority.test.mjs`, `d03-r5c-history-restore.test.mjs`), R4-G 대비 삭제 0. 최종 추적 파일 **1,486**. DDL·SQL 마이그레이션·DB 스키마 파일 변경 **0**(`lib/api-client-react/src/generated/api.schemas.ts`는 R4-G부터 있던 OpenAPI 생성 TS 타입). 상세 `results/patch-verification.json`.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r5-delta-from-r4g.patch`** | R4-G → 최종 R5-G | **16** | 214,516 | **`89930cfc88a67a18d2d8901d1a2e0edb16019bf215148494c24d7fd9e7c3d208`** | 깨끗한 R4-G(HEAD archive + cumulative-r4)에 `apply --check` rc 0 → 적용 → `diff -rq -x .git -x node_modules` **0줄** |
| **`cumulative-r5-from-head.patch`** | HEAD `2d06f523` → 최종 R5-G | **91** | 1,704,874 | **`9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |

---

## 2. 정적·빌드·지문 3단계

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **194**파일. 최초 `version=20261229-1941 commit=bfb2ed9 buildTime=2026-12-29T19:41:06+09:00` → 변이·원복 후 클린 재빌드 `20261229-2026 …20:26:28+09:00` | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일 | `logs/build-admin.log`, `logs/build-admin-final.log` |

- api dist 194파일 = R4-G 192 + R5-C가 `build.mjs` 엔트리로 노출한 `correction-history-snapshot.mjs`/`.map`.

### 2.2 3단계 결합 단일 지문 (`results/fingerprint-separation.json`, `manifest-contract-check.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,486 | **`da6d467a4ccec3768155b9b953f183029e3af877f753fbff4a62a6835ff60ddf`** (최초=최종) | `results/source-files-{first,final}.sha256` |
| api dist 최초 빌드 raw | 194 | `183ea3c183b968dfd881d9bba29642eda9b7366dd72f4043e576689736a7217f` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 194 | `c90d42fea119564372d70d3ada6c230de52a7d2500faefb1d9591168371601d6` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a` (= 최초=최종) | `results/admin-dist-files-final.sha256` |
| **결합 1계층 — raw 최초 빌드** | 1,784 | **`ff87235376fdff3b6b1d6c20672a240031df6712ed9554df9860c07f45e54e2b`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 1계층 — raw 클린 재빌드** | 1,784 | **`497335ac6dca52501c4b0c4346d2042434db660e3f912e5b43ed27330138e877`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 2계층 — 스탬프 정규화** | 1,784 | **`ff872353…`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **결합 3계층 — 경로+스탬프 정규화** | 1,784 | **`17429fc26abcd62dad26cf7e6e24dc34b82b3e22b482f2f420756a4d21f56aca`** | `results/final-single-fingerprint-pathstamp-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 스탬프 정규화 후 **194/194 일치**, 결합 2계층 = 최초 raw. 두 빌드 모두 `commit=bfb2ed9`.
- 3계층은 api dist에서 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r5g/dart`)을 포함하는 **58파일**을 `<BUILD_ROOT>`로 치환하고 스탬프 2토큰을 정규화(admin dist 경로 의존 0). 계층 정의: raw(무치환) / STAMP_NORMALIZED(스탬프 2토큰) / PATH_AND_STAMP_NORMALIZED(경로 토큰+스탬프). 정규화 범위는 토큰뿐이며 가격·금액·권한·분기·fixture·단언은 치환하지 않았다(`notNormalized`).
- **계약 검사**(`manifest-contract-check-r5g.py`): 네 결합 매니페스트 각각 1,784줄·211,959 B · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 1 · 경로 1,784 유일 · 전체 줄 바이트 오름차순 · 접두어 분포 `api-dist/ 194 · admin-dist/ 104 · 소스 1,486` · 구성 매니페스트 재조합 = 결합 매니페스트(first/final) · 트리에서 독립 재해시 = final 매니페스트 · 스탬프 정규화 = first raw · 경로+스탬프 정규화 독립 재구성 = 3계층 매니페스트 — **allPass true, errors []**.
- 변경 91파일의 파일별 sha256·bytes: `results/fingerprint-separation.json:changedSourceHashes`.

---

## 3. 전체 시험(DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할 (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` **211파일**을 연속 4분할(53/53/53/52), `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**.
- **합계 1,458 tests · 1,397 PASS · 59 FAIL · 2 SKIP** — 그룹별 297(278P/19F), 510(489P/19F/2S), 376(366P/10F), 275(264P/11F).
- R4-G 기준선 1,417/1,356/59/2 대비 정확히 R5 신규 시험 41건 추가(R5-A 30 + R5-C 11). **실패 59건 이름 multiset R4-G 기준선과 diff 0 → 신규 실패 0, 해소 0**.
- **`--test-force-exit` 미사용 검증**: `check_force_exit_registry.py` → `ok: true`, `errors: []` — C1~C2 그룹별 TAP 계획=파싱 수=# tests=summary 일치, C3 등록 시험 파일 수 211==211(meta 합==전체), C4 취약(최상위 `await import(`) 93파일, C5 취약 파일 선언 시험 전부 로그 존재(누락 0). 결과 `results/force-exit-registry-check.json`.

### 3.2 지정 회귀 (`logs/designated-regressions.json`, `logs/designated-run.log`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r5a-financial-cell-authority.test.mjs` (ZD-01~12 · PA-01~08 · R4-04-A~C · C1C2-01~06+03b) | **30/30 PASS** | `logs/r5a-post.log` |
| `d03-r4a-attribution-zc.test.mjs` (`ZC-01~18`) | **18/18 PASS** | `logs/zc-post.log` |
| `d03-r5c-history-restore.test.mjs` (R5-C 단위) | **11/11 PASS** | `logs/r5c-unit.log` |
| `d03-r3a-attribution-fallback.test.mjs` (`ZB-01~16` + `FB-01~06`) | **22/22 PASS** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution.test.mjs` (`ZA-01~10`) | **10/10 PASS** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression.test.mjs` (P2-A) | **18/18 PASS** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict.test.mjs` (`PX-01~04`) | **4/4 PASS** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence.test.mjs` (P2-C) | **36/36 PASS** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes.test.mjs` (P1-D) | **14/14 PASS** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic.test.mjs` (R1-B) | **6/6 PASS** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden.test.mjs` (렌더 골든) | **14/14 · diff 0** | `logs/test-dart-golden.log` |
| `parser-root-cause.test.mjs` | **17/17 PASS** | `logs/test-parser-root-cause.log` |
| `parse-golden-corpus.test.mjs` | 3/4 (exit 1) — 기존 스냅샷 불일치 **88건**(R4-G와 동일) | `logs/test-parse-golden-corpus.log` |

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R4-G 기준선 대비 **changedDocs 0 · changedFields 0** (`results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55449) 통합 검증

### 4.1 `DB54` 51파일 전체 (`results/db54-final/`)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** |

- 3배치로 나눠 단일 PG 세션(배치당 start→batch→`pg_ctl -m fast stop`)으로 실행: 18 + 23 + 10 = 51파일, `state.json` `timedOut` 0, exitCode ∈ {0,1}.
- **`--test-force-exit` 미사용에 따른 하네스 조치(투명 고지)**: R4-G는 DB54 배치를 `--test-force-exit`로 돌렸으나, R5-G 브리프의 절대 금지에 따라 이 플래그를 쓰지 않았다. 대신 `dist/app.mjs`가 모듈 로드 시 만드는 **60초 이상 장수명 타이머**(`routes/admin/power-map.ts`의 90초 `runDailySafeEntityAutoMerge` setTimeout — setInterval 쪽은 이미 `.unref()`됨 — 및 관리자 인증코드 캐시 만료 setTimeout 약 600초)이 시험 종료 후에도 프로세스를 붙잡아(파일당 ~90초) 종료가 늦어지는 문제를, **테스트 하네스 전용 preload `scripts/r5g_timer_unref.mjs`로 60초 이상 타이머만 `unref()`** 해 해결했다. `unref`는 이벤트 루프를 붙잡지 않게 할 뿐 타이머 취소·시험 건너뛰기가 아니며(프로세스가 60초 이상 살면 그대로 발화), 시험 등록·실행은 전수다. unref 기록 70건: `logs/db54-timer-unref.jsonl`(90초 1건·600초 interval 1건·약 600초 setTimeout 68건 — 전부 `dist/app.mjs` 125497/125502행과 `setPendingAuthCodeCache`). 제품 소스는 수정하지 않았다.
- **57014 · deadlock**: 보존된 서버 로그는 **최종 배치(3배치째, 10파일)의 `postgres-server.log` 1개**뿐이다(배치 러너가 tag당 1파일을 덮어씀). 그 로그에서 57014 **0** · `deadlock` **0** · `ERROR` 0 · `FATAL` 1(pg_ctl fast stop에 의한 `57P01 terminating connection`, 정상 종료). 나머지 41파일은 **51개 TAP 로그 전체에서 `57014`/`deadlock` 문자열 0건**과 `timedOut` 0으로 확인했다(서버 로그 원문 증거는 10파일분만 보존 — 한계 §10.3).

### 4.2 `DB54` 실패 시그니처 vs R4-G (`results/db54-failure-signatures-vs-r4g.json`)

- 시그니처 정의: TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256(경로 토큰 정규화 + 날짜 토큰 `<DATE>` 치환) — R4-G 비교 스크립트와 동일 파서.

| 비교 (R5-G vs R4-G) | 신규 실패명 | 해소 | 동명·동일 시그니처 | 동명·시그니처 변경 | strict 동일 |
|---|---:|---:|---:|---:|---:|
| DB54 실패 52건 | **0** | 0 | **51 / 52** | **1** | 51 / 52 |

- **변경 1건 — `admin-power-map-api` 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」**: R4-G는 모드 B(`'유상증자 대량 근거 100' !== '… 501'`), R5-G는 모드 A(`assert.ok(edge)` falsy). R3-G 최초 실행(모드 A) ↔ R3-G repeat/R4-G(모드 B)로 이미 기록된 **기존 비결정 2모드**(EXT-R4-15 OPEN, R5-D §4)의 반복이며 업무 변경이 아니다.
- R4-G에서 400 `AMBIGUOUS_EXISTING_ITEM`으로 바뀌었던 `admin-reports-api` 「원문 대조 추출값 정정은…」은 R5-G에서도 `400 !== 200`로 **시그니처 동일**(R5-B가 400 안내문에 해결 경로를 추가했지만 시험의 실패 지점은 상태코드 비교라 시그니처 불변). 나머지 50건도 R4-G와 동일 시그니처.

### 4.3 `W + W2` — **32/32 · 157/157** (`results/w-post/r5b-w.json`)

- 실 PG18.7 + 실 HTTP(`dist/app.mjs`) `r5g_verify_w.mjs`: `W-01~16` **16/16** · `W2-01~12` **12/12** · `W2-13~16` **4/4** · HTTP 106콜 · egress 0 · 2.1s.
- **R5-C 회귀 메모 반영(브리프 지시)**: R4-B W-11/W-12의 구 계약 단언 3건을 **산출물 복사본 스크립트에서만** 새 계약으로 갱신했다 — ① W-11 `afterStoredBasis === "next-before-stored"` → **`"DIRECT_SNAPSHOT"`**, ② W-11 복원 이력 3건째 `corrected_extracted` deepEqual S1 → **DB 봉투 v2**(`__d03CorrectionHistory:2`, `operation:"RESTORE"`, `restoreOfCorrectionId`, `source:"disclosure"`, `submittedDraft=S1`, `afterStored=S1`), ③ W-12 동일 봉투 확인. 추가로 같은 단언 안에서 **API 응답 `correctedExtracted`/`submittedDraft`가 종전 동일하게 S1**임을, 새 이력 행의 GET 응답 `restorationOperation:"RESTORE"`·`restoreOfCorrectionId`·`afterStoredBasis:"DIRECT_SNAPSHOT"`과 함께 확인했다. 단언 수는 그대로 81/157 유지.

### 4.4 `H-01~14` — **14/14 · 113/113** (`results/h-post/r5c-h.json`)

- HTTP 141콜 · egress 0 · 2.1s. R5-C의 정정 이력 스냅샷·복원 범위 계약(레거시 409 `RESTORE_SNAPSHOT_UNVERIFIED`·원천 불일치 409·ID 형상 400 `INVALID_RESTORE_CORRECTION_ID`·없는 ID 404·no-change 400 등)이 통합 트리에서 전건 성립.

### 4.5 `unit-admin` — **358/358 PASS** (`results/f1/unit-admin-postpatch/run_tsx_test.py.log`)

### 4.6 `r3b_verify` — **22/22 케이스 · 104/104 단언** (`results/r3b-verify/r3b-verify.json`, HTTP 56콜, egress 0)

- **스크립트 복사본만 갱신 1건**: E-01 「키 누락 레거시 행 비금액 정정」의 DB `corrected_extracted` 단언(`=요청 초안`)을 R5-C 봉투 계약(`__d03CorrectionHistory:2`, `operation:"EDIT"`, `source:"disclosure"`, `submittedDraft=요청 초안`, `afterStored=저장 직후 정본`)으로 갱신. 단언 수 104 유지, 제품·시험 파일 무수정.

### 4.7 `r2b_verify` — **26/26 케이스 · 111/111 단언** (`results/r2b-verify/r2b-api.json`, HTTP 40콜, egress 0)

- **스크립트 복사본만 갱신 1건**: R2B-07-01a 「이력 1행 previous=저장 원본, corrected=요청본」의 DB 봉투 계약 확인(§4.6과 같은 방식). 단언 수 111 유지.

### 4.8 `F6` 3경로 — **51/51 PASS** (reports 17 · pm-disclosure 17 · pm-backfill 17, HTTP 61콜, egress 0)

### 4.9 `F1` 7태그 — **76/76 PASS**

| 시나리오 | 태그 | 결과 | 57014 / deadlock |
|---|---|---:|---|
| S1 최초 기동 후 첫 정정 | `f1-s1-startup-first` | **9/9** | 0 / 0 |
| S2 사전 초기화 완료 후 정정 | `f1-s2-preinit` | **11/11** | 1(의도 probe) / 0 |
| S3 초기화 함수 멱등성 | `f1-s3-idempotency` | **14/14** | 0 / 0 |
| S4 두 관리자 정정 동시 | `f1-s4-concurrency` | **15/15** | 0 / 0 |
| S5 초기화 실패 시 업무데이터 무변경 | `f1-s5-initfail` | **9/9** | 0 / 0 |
| S5b 기동 경로 초기화 실패 | `f1-s5b-startup-initfail` | **6/6** | 0 / 0 |
| S6 정정 트랜잭션 실패 원복 | `f1-s6-rollback` | **12/12** | 0 / 0 |
| **합계** | | **76/76 PASS** | deadlock 0 |

---

## 5. Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

| 시험 | 결과 | 비루프백 차단 | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r5g_admin_identity_browser` (R5-B: 신원 병합·삭제·legacy 400 거부+`allocationRowKey` 복구) | **20/20** | 12 | 0 | 93.9s | `results/browser-identity/` (png 4장) |
| `r5g_history_browser` (R5-C: 근거 배지 구분·직접 스냅샷 복원 성공·재복원 거부·레거시 비활성) | **25/25** | 4 | 0 | 92.3s | `results/browser-history/` (png 3장) |
| `r4g_admin_browser` 회귀 (R4-B: 이력 스냅샷 복원·409) | **20/20** | 8 | 0 | 92.1s | `results/browser-r4b-w/` (png 4장) |
| `r3b_admin_browser` 회귀 (R3-B: 구 클라이언트 초안·저장·409) | **15/15** | 8 | 0 | 92.2s | `results/browser-r3b/` (png 2장) |

- **대표 스크린샷 `/workspace/downloads/d03-r5g-admin-final.png`** = `d03-r5c-admin-02-after-direct-snapshot-restore.png` — 복원 후 5건 이력 카드(직접 스냅샷 복원 카드 `이력 복원 (#2)` 배지, 레거시 `추정 근거 · 복원 불가` 비활성, 복원 성공 안내 토스트).
- R4-B 브라우저 회귀 스크립트(`r4g_admin_browser.mjs`)의 구 계약 단언 2건(**`afterStoredBasis="DIRECT_SNAPSHOT"`**, **복원 이력 3건째 DB 봉투 v2 `RESTORE`·`restoreOfCorrectionId`** )도 스크립트 복사본에서만 새 계약으로 갱신해 20/20으로 통과시켰다(제품 무수정).

---

## 6. 변이 — 최종 단일 트리에서 전수 재실행 (33건)

### 6.1 신규 33건 (`results/mutations-r5a.json` · `mutations-r5b.json` · `mutations-r5c.json`, `results/mut-*/`)

| 세트 | 등록 | KILLED | SURVIVED | 비적용 | 원복 |
|---|---:|---:|---:|---:|---|
| R5-A (`MUT-R5A-01~15`) | 15 | **15** | 0 | 0 | sourceRestored true · distRestored true(정규화 194파일) · 원복 뒤 R5A·ZC·P2-A·동등 fixture 9종 재통과 |
| R5-B (`R5B-MUT-01~08`) | 8 | **8** | 0 | 0 | 8/8 restoreOk · allRestored true · 최종 원복 후 W+W2 32/32 (157/157) · sourceMatchesBaseline true |
| R5-C (`MUT-R5C-01~10`) | 10 | **10** | 0 | 0 | 10/10 restoredShaMatches · sourceMatchesBaseline true · 정규화 dist 기준선 일치(194파일) · 원복 후 단위 11/11 · H 113/113 |
| **합계** | **33** | **33** | **0** | **0** | 전건 원복, 최종 클린 재빌드 raw `497335ac…` · 정규화 = first raw `ff872353…` |

- R5-A 검출: 01 ZD-01·07·ZC-07 · 02 ZD-01·02·05 · 03 ZD-01·11·ZC-07 · 04 ZD-03·09·10 · 05 ZD-03·04·12·ZC-08·M18-REMARK · 06 PA-01·03·05·06 · 07 PA-06 · 08 PR-Conflict·PA-01·05·07 · 09 R4-04-A/B·C1C2-04 · 10 C1C2-06·ZD-01 · 11 C1C2-02·04 · 12 C1C2-01 · 13 C1C2-03 · 14 ZD-01·07·11 · 15 M1-CURRENT·M1-OTHER·M1-MUT. 앵커 15/15 `count==1`.
- R5-B 검출: 01 W2-01·02·03·05·06·07·10·11 · 02 W2-09 · 03 W2-04 · 04 W2-13 · 05 W2-14 · 06 W2-12 · 07 W2-15 · 08 W2-16. 기대 케이스 전건 명중.
- R5-C 검출: 01 H-10·11·14/단위 · 02 H-04~08·12·14/단위 · 03 H-03·14/단위 · 04 단위 · 05 H-10 · 06 H-14 · 07 H-01·02·04~09·13·14 · 08 H-08·12/단위 · 09 H-01·02·04~09·13·14/단위 · 10 H-12.
- M1·M18·M7 동등 fixture 9종(R5-A `scripts/m1-m18-equivalent-fixtures.mjs`) 기준선·원복 모두 PASS, R5-A MUT-05·15 검출에 사용. 동결 원본 `fixtures.mjs` 무수정.

### 6.2 원복 지문 확인

- 변이 전 baseline 소스 매니페스트(16파일) `e35b3a44…` = 최종 원복 후 동일, 정규화 api dist `7a75bbce…`(194파일) = 동일.
- 모든 변이 종료 뒤 **클린 재빌드**(20:26:28) → 결합 raw `497335ac…` · 스탬프 정규화 `ff872353…`(= 최초 raw) — 변이 전 최초 빌드와 정규화 일치, 소스 최초=최종 `da6d467a…`.

### 6.3 등록 변이 127건 영향도 매트릭스 갱신 (R5-D 도구, `results/mutation-impact-matrix.json/.md`)

- `scripts/build_mutation_impact_matrix_r5g.py`로 **실제 R5 통합 변경 파일**(`r5-delta-from-r4g.patch` 16파일, 3트랙 패치 합집합과 동일함을 `r5PatchUnionEqualsIntegratedDelta: true`로 확인) 기준 재산출: 127 = 기존 105 + R4 신규 22.
  - RERUN_REQUIRED **122** = Tier1 DIRECT_R4 59 · Tier2 DIRECT_R5 11 + DIRECT_R5_SCOPE 31 = 42 · Tier3(상류 11·하류 10) 21
  - FROZEN_REDESIGN_SEPARATE 3(M1·M18·M7) · EXCLUDED_WITH_BASIS 2(M228-12·M228-12S)
- **투명 표기**: 위 122건(RERUN_REQUIRED)은 **R5-G에서 재실행하지 않았다**. 브리프 gate 8이 요구한 것은 신규 33건 전수 재실행 + 매트릭스 갱신·미재실행 투명 표기다. 122건은 R3-G/R4-G 라운드 실측을 승계하며(R4-A 15·R4-B 7은 R4-G에서 전수 재실행), 이번 라운드 실행분은 신규 33건뿐이다. 상세 `results/mutation-impact-matrix-r5g-status.json`.
- `results/cleanup.json`(정리 완료 20:28:30 KST)이 매트릭스 생성(20:28:37 KST)보다 앞서 기록됐다.

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G25` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 통합 패치 적용 순서 | 무충돌 · shared.ts 3-way 병합 바이트 동일 | PASS |
| G02 산출 패치 | delta 16 · cumulative 91 · clean apply diff -rq 0 | PASS |
| G03 tsc ×4 | exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 194/104 | PASS |
| G05 지문 3단계 + 계약 | first `ff872353…` · final `497335ac…` · 스탬프=first · 경로+스탬프 `17429fc2…` · allPass | PASS |
| G06 전체 node --test | 1,458 · 1,397P · 59F · 2S · 신규 실패 0 · force-exit registry ok | PASS |
| G07 R5-A ZD/PA/R4-04/C1C2 | 30/30 | PASS |
| G08 ZC | 18/18 | PASS |
| G09 지정 회귀 | ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · R5C 11 | PASS |
| G10 렌더 골든 | 14/14 diff 0 | PASS |
| G11 parser-root-cause | 17/17 | PASS |
| G12 골든63 | changedDocs 0 · changedFields 0 | PASS |
| G13 DB54 51파일 | 319P/52F/1S · dart-template 72/72 · 57014 0 · deadlock 0 | PASS |
| G14 DB54 실패 시그니처 vs R4-G | 신규 0 · 동일 51 · 변경 1(§4.2 투명 기재) | PASS |
| G15 W + W2 | 32/32 · 157/157 | PASS |
| G16 H-01~14 | 14/14 · 113/113 | PASS |
| G17 unit-admin | 358/358 | PASS |
| G18 r3b_verify | 22/22 · 104/104 | PASS |
| G19 r2b_verify | 26/26 · 111/111 | PASS |
| G20 F6 | 51/51 | PASS |
| G21 F1 | 76/76 · deadlock 0 | PASS |
| G22 Chromium 관리자 | identity 20 + history 25 + r4b 20 + r3b 15 · 대표 스크린샷 | PASS |
| G23 신규 변이 전수 | R5-A 15 + R5-B 8 + R5-C 10 = 33/33 KILLED · 원복 | PASS |
| G24 127건 매트릭스 갱신 | 실제 변경 파일 기준 재산출 · 미재실행 122 투명 표기 | PASS |
| G25 경계·정리 | repo 무변경 · 동결 5폴더 OK · PG stop · 55449 FREE · tmp 삭제 · 정리<매트릭스 | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `resource-accounting-pre-cleanup.json`, `cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `SHA256SUMS.txt` 보유 5개 폴더(R4-G, R5-A, R5-B, R5-C, R5-D) 전수 `sha256sum -c` → rc 0, FAILED 0(`logs/frozen-evidence-verify.txt`). 입력 패치 4종 sha256 브리프 값과 일치(`logs/input-patch-sha256.txt`). 기존 R5-A/B/C/D 폴더 무수정.
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0 · IAAS 접촉 0. 모든 Node 시험/HTTP preload egress guard(비루프백 차단), Chromium 비루프백 요청 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전 실측)**: 임시 루트 총 **944,286,850 B** — dart 671,374,409 · pgsetup 104,464,161 · pgdata 87,157,903 · verify 57,860,437 · results 16,079,912 · run 4,894,627 · f1out 988,376 · scripts 688,702 · logs 631,245. 삭제 직전 MemAvailable 2.91 GB · 디스크 여유 240.4 GB.
- **정리**: PG는 배치·러너 종료 시마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55449 FREE** · `/workspace/.tmp/d03_r5g` **삭제 완료**(잔여 0) · 정리 시작/완료 2026-12-29T20:28:29→20:28:30+09:00.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r5-g-final-integrated-20261229/
  00-R5G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G25)
  r5-delta-from-r4g.patch                 (16파일, 214,516 B, 89930cfc…)
  cumulative-r5-from-head.patch           (91파일, 1,704,874 B, 9dd8e96f…)
  results/
    patch-verification.json · fingerprint-separation.json · manifest-contract-check.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-fail-names.txt · force-exit-registry-check.json
    golden63-post.json · golden63-compare.json
    db54-final/ (state.json · 51 TAP 로그 · postgres-server.log(최종 배치분) · last-run.json)
    db54-failure-signatures-vs-r4g.json
    w-post/ (r5b-w.json·http.jsonl·node.log·summary.json·postgres-server.log)
    h-post/ (r5c-h.json·…) · r3b-verify/ · r2b-verify/ · f6-post/
    f1/ (f1-s1…s6·s5b·unit-admin-postpatch·resource-samples.jsonl)
    browser-identity/ (png 4) · browser-history/ (png 3) · browser-r4b-w/ (png 4) · browser-r3b/ (png 2)
    mutations-r5a.json · mutations-r5b.json · mutations-r5c.json · mutations-r5b/ · mut-R5B-MUT-0*/ · mut-MUT-R5C-0*/ · mut-baseline/ · mut-final-restored/
    mutation-impact-matrix.json/.md · r5g-rerun-scope.json · m1-m18-m7-freeze-separation.json · mutation-impact-matrix-r5g-status.json
    boundary-check.json · resource-accounting-pre-cleanup.json · resource-samples.jsonl · cleanup.json
  logs/
    tsc-root-build/root/api/admin · build-api(-final) · build-admin(-final) · setup_pg · pg_init · initdb
    apply-check-{r4g,r5a,r5b,r5c}.log · input-patch-sha256.txt · output-patch-sha256.txt · final-changed-files.txt
    fp-first.json · fp-final.json · fp-separation.out
    full-node-test-group_00..03(.log/.meta.txt) · designated-regressions.json · designated-run.log · test-*.log
    r5a-post.log · zc-post.log · r5c-unit.log · golden63.log
    f1-*-run.log · mut-r5a.log · mut-r5b.log · mut-r5c.log · mut-*.log · db54-timer-unref.jsonl
    frozen-evidence-verify.txt
  scripts/
    r5g_pg.py · r5g_run.py · r5g_f1_pg.py · r5g_timer_unref.mjs · setup_pg.py · run_full_tests.sh · run_f1_all.sh · run_designated.py · run_tsx_test.py
    r5g_verify_w.mjs · r5g_h_verify.mjs · r5g_admin_identity_browser.mjs · r5g_history_browser.mjs · r4g_admin_browser.mjs · r3b_admin_browser.mjs · r3b_verify.mjs · r2b_verify.mjs
    f6_verify.mjs · f6_http_probe.mjs · f6_egress_guard.mjs · r1g/r2g/r5a_egress_guard.mjs · f1/
    fp_util.py · fp_separation_r5g.py · manifest_contract_check_r5g.py · golden63_hashes.mjs · check_force_exit_registry.py
    db54_signature_compare_vs_r4g.py · db54-files.txt · m1-m18-equivalent-fixtures.mjs
    run_r5a_mutations.py · run_r5b_mutations.py · run_r5c_mutations.py
    build_mutation_impact_matrix.py · build_mutation_impact_matrix_r5g.py · diag.mjs · diag_run.py
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
```

---

## 10. 한계·잔여·특기사항 (투명 고지)

1. **검증 스크립트 복사본의 계약 갱신 6건(제품·시험 파일 무수정)** — R5-C의 DB `corrected_extracted` 버전 봉투(v2)·`afterStoredBasis` enum 변경에 따라, 산출물 복사본 스크립트에서만 구 계약 단언을 새 계약으로 바꿨다: `r5g_verify_w.mjs` W-11/W-12 3건(브리프 명시), `r3b_verify.mjs` E-01 1건, `r2b_verify.mjs` R2B-07-01a 1건, `r4g_admin_browser.mjs` 2건. 각 단언은 **DB 봉투**(`__d03CorrectionHistory:2`, `submittedDraft`, `afterStored`, `operation`, `source`, `restoreOfCorrectionId`)와 **API 응답의 종전 동일성**(`correctedExtracted`·`submittedDraft`=초안)을 함께 확인하도록 바꿨다. W-11/W-12·r3b·r2b·R4-B 브라우저에서 구 계약 단언 외 다른 회귀는 0.
2. **`--test-force-exit` 절대 미사용과 DB54 장수명 타이머** — 전체 `node --test`는 플래그 없이(등록 누락 0 검증). DB54 배치 러너도 플래그를 제거했고, `dist/app.mjs` 모듈 로드 시 생성되는 60초 이상 타이머(90초 power-map 일일 자동병합 setTimeout·약 600초 인증코드 캐시 setTimeout)만 unref하는 하네스 preload(`r5g_timer_unref.mjs`)를 썼다. 시험을 건너뛰지 않으며 제품 소스는 무수정. R4-G(파일당 4.6s 등)보다 파일당 종료가 ~10초 늘어(다른 잔여 핸들) DB54 총 소요가 3배치 약 10분이었다.
3. **DB54 서버 로그 보존 범위** — 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(10파일) 서버 로그만 보존**한다. 그 로그에서 57014 0·deadlock 0·ERROR 0(FATAL 1 = pg_ctl fast stop). 나머지 41파일은 51개 TAP 로그 전수에서 57014/deadlock 문자열 0·timedOut 0으로 확인했으나 서버 로그 원문 증거는 없다.
4. **DB54 실패 시그니처 변경 1건(§4.2)** — `admin-power-map-api` 대량 응답 시험이 R4-G 모드 B(100 vs 501) → R5-G 모드 A(assert.ok(edge)). R3-G부터 기록된 **기존 비결정 2모드**(EXT-R4-15 OPEN)의 반복이며 업무 변경 아님. 외부 재검토 대상으로 남긴다.
5. **127건 변이 매트릭스의 미재실행 122건** — R5-G는 신규 33건만 재실행했다(브리프 gate 8). RERUN_REQUIRED 122건은 재실행하지 않았으며(R3-G/R4-G 실측 승계) `mutation-impact-matrix-r5g-status.json`에 투명 기록.
6. **기존 상태 승계** — `parse-golden-corpus` 스냅샷 불일치 88건·3/4, 전체 59 FAIL, DB54 52 FAIL 등은 R4-G와 동일한 기존 상태이며 변경하지 않았다. `admin-reports-api` 「원문 대조 추출값 정정은…」도 R4-G의 400 동작(차단) 유지(시그니처 동일).
7. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로를 포함한다. 기록값은 `/workspace/.tmp/d03_r5g/dart` 빌드 기준이며 계층 3(경로+스탬프 정규화)은 같은 세션(first/final)에서 첫 빌드와 클린 재빌드가 동일 정규화 값이 되는지를 확인했다. 다른 루트로 재빌드한 교차 재현은 이번 라운드에서 하지 않았다(R5-D가 R4-G에서 수행).
8. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 완료 보고 후 별도 단계.
