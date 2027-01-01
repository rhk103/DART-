# 🧩 D-03 P2-R8-G — 최종 단일 지문 통합 검증 보고서 (R8-A + R8-B + R8-C, R7-G 기준선)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r7-from-head.patch`(`3a77e843…`, 96파일) = R7-G 위에 **R8-A(4파일) → R8-B(2파일) → R8-C(4파일)** 을 격리 트리 `/workspace/.tmp/d03_r8g/dart`에 무충돌 통합 → 단일 최종 트리에서 정적·빌드·4값 결합 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55458`)·Chromium·신규 변이 43건 전수 → `FINAL-GATE-MATRIX.json`(G01~G32)
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - R7-G 누적 `cumulative-r7-from-head.patch` — 96파일, 1,934,003 B, `3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681`
  - R8-A `r8a-from-r7g.patch` — 4파일, 82,613 B, `4d447eda913c3707939a2b2970c7be6719545245b38e5698f5533fbbc4bb356d`
  - R8-B `r8b-from-r7g.patch` — 2파일, 91,541 B, `ca4cd6a05ee5c177e432a02fbd9aef80c494f6eadc9081a4f0ee830c5f92f123`
  - R8-C `r8c-from-r7g.patch` — 4파일, 36,455 B, `5ddc4d15dce6776a8cd802c93c2388968faf9ea2cedc96233ded94dc57a08fc3` + 운영 도구 `scripts/rollback_guard.mjs`(`r8c-1`, `34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5`)
  - 감사 원문 `d03-v838-audit-reply-20261230.txt` `4ebaec14…` (대조용)
- 산출물: `/workspace/downloads/d03-p2r8-g-final-integrated-20261230/`(자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r8g-admin-final.png`(sha256 `523a610b…`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55458`**, role/db `r8g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r8g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r7g`(96파일, 1,491) → `r8a`(4) → `r8b`(2) → `r8c`(4). 전 단계 `git apply --check` rc 0. **R8 3패치 파일 겹침 0**(R8-A `parse/*` 3 + ZG 시험 · R8-B `routes/admin/shared.ts` + R8-B 시험 · R8-C `lib/correction-history-snapshot.ts`·`routes/admin/reports.ts` + R7-C 시험 1건 기대값 교체 + R8-C 시험 = 10파일 고유). 추적 **1,494파일**, HEAD 대비 변경 **99파일**(R7-G 96 + R8 신규 시험 3), DDL/SQL 변경 **0** |
| 산출 패치 | **`r8-delta-from-r7g.patch`** 10파일 · 210,609 B · `1bab6673f9f00f2def86618aaafe2ef84695dec79cc77fe46b0002bb861845fa`(바이트 = 82,613+91,541+36,455 정확히 일치) · **`cumulative-r8-from-head.patch`** 99파일 · 2,057,631 B · `4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4`. 깨끗한 R7-G에 delta 적용 → `diff -rq` **0줄** · 깨끗한 HEAD에 cumulative 적용 → `diff -rq` **0줄** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일**(initial `20261230-0938 commit=f7f737e`, 클린 1차 `10:26:05`, 클린 최종 `10:26:22`) · admin `vite build` exit 0 **104파일** |
| 결합 지문 4값 | 1,792파일(소스 1,494 + api dist 194 + admin dist 104). **raw first** `78101811…` · **raw final** `4ba87d12…` · **스탬프 정규화** `78101811…`(= first raw) · **경로+스탬프 정규화** `bc0c0f7e…`(경로 의존 api dist 58파일, admin 0) · `manifest-contract-check.json` **allPass true** |
| 전체 `node --test` | 4분할(218파일) 합계 **1,551 tests · 1,481 PASS · 59 FAIL · 11 SKIP** (= R7-G 1,516/1,455/59/2 + ZG 15 + R8-B 9[DB 미설정 skip] + R8-C 11). 실패 59건 이름 multiset R7-G와 **diff 0**(신규 0·해소 0), 추가 시험 35·누락 0. **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(218=218, errors []) |
| 지정 회귀 | **ZG 15/15** · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14 단언 diff 0) · parse-golden-corpus 3/4(기존 실패 1건·불일치 88 동일) · R5-C 11/11 · R6-C 14/14 · R7-C HT 단위 8/8 · **R8-C 단위 11/11** · **골든63 changedDocs 0 · changedFields 0** |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 실패 이름 52/52 동일 · `57014` 0 · `deadlock` 0 · `timedOut` 0 · 타이머 unref 70건(DB54 실행분) · egress 차단 39건 · **배치별 서버 로그 3종 보존**(EXT-R7-17 권고 반영) |
| DB54 시그니처 vs R7-G | 신규 실패명 0 · 해소 0 · strict 51/52 · 날짜정규화 51/52 — 1건(`admin-power-map-api` test 6)의 실패 지점 변동은 **기존 실패시험의 비결정 변동**(같은 R7-G 트리 재실행이 두 서명을 모두 재현)으로 실측 확인(§4.2) |
| R8 회귀 | **r8b_verify 18/18·63/63**(HTTP 79, egress 0) · **HTTP 귀속 R8C-R01~R10 10/10·25/25**(HTTP 51) · **HT-01~22 22/22**(knownLimit HT-17) · **RB-01~16(+09b) 17/17**(r8c 가드) · **RB-17~34 18/18** · **롤백 호환 22/22** · **IS TRUE CHECK 10/10**(기존 CHECK 9/10) · R8-B 저장소 시험 실PG **9/9** |
| R7-G 회귀 | **FC 16/16**(65/65)·**M05 5/5**(12/12)·**W+W2 33/33**(172/172)·**r6b 20/20**(70/70)·**r3b 22/22**(104/104)·**r2b 26/26**(111/111)·**F6 51/51**(17/17/17)·**H-01~14 14/14**(113/113)·**R6C 4/4**(34/34)·**F1 76/76**(9·11·14·15·9·6·12)·**unit-admin 358/358** |
| Chromium 관리자 종단 | **R6-B 15/15**(console 0 · 비루프백 8차단 · 92.4s) · **이력 25/25**(console 0 · 4차단 · 92.6s) · **identity 20/20**(console 0 · 12차단 · 92.5s) · 대표 `d03-r8g-admin-final.png` |
| 변이(전수 재실행) | **R8-A 17/17 + R8-B 12/12 + R8-C 14/14 = 43/43 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·가드 sha `34db540e…` 동일) · 원복 뒤 클린 재빌드 2회·스탬프 정규화 = first raw · 최종 sanity 전건 PASS |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 8폴더(총 2,919줄) `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **포트 55458 FREE** · `/workspace/.tmp/d03_r8g` 삭제 완료(잔여 0) |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r8g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `7f1395c` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r7g` | `60cd7bf` | `cumulative-r7-from-head.patch` (`3a77e843…`, 96파일) | 1,491 |
| 2 | `r8a` | `dc523a8` | `r8a-from-r7g.patch` (`4d447eda…`, 4파일) | 1,492 |
| 3 | `r8b` | `1ca4c18` | `r8b-from-r7g.patch` (`ca4cd6a0…`, 2파일) | 1,493 |
| 4 | `r8c` | `f7f737e` | `r8c-from-r7g.patch` (`5ddc4d15…`, 4파일) | 1,494 |

- 최종 격리 후보: commit `f7f737e8807e0be3eef37dd6b9f68bc017df374b` · tree `dba0010d6a40c03915967917d267696131589752`. 제품 기준선 `productRepo`(HEAD `2d06f523…` · tree `95eee996…`)와 명확히 분리 기록(`results/patch-verification.json` — EXT-R6-02).
- HEAD 대비 변경 **99파일** = R7-G 96 ∪ R8 10(R8 10파일 중 7파일은 R7-G가 이미 변경한 파일, 3파일은 신규 시험: `d03-r8a-finance-identity-zg.test.mjs`·`d03-r8b-admin-financial-scope.test.mjs`·`d03-r8c-restore-attribution.test.mjs`). 삭제 0. DDL·SQL 변경 **0**.
- R8 3패치 파일 집합 교집합 **0** — R8-A: `parse/{financial-fact-identity,structured-align,structured-assemble}.ts` + ZG 시험(신규) / R8-B: `routes/admin/shared.ts` + R8-B 시험(신규) / R8-C: `lib/correction-history-snapshot.ts`·`routes/admin/reports.ts`·`test/d03-r7c-history-attribution.test.mjs`(HT-04 기대값 1건 교체)·R8-C 시험(신규).

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r8-delta-from-r7g.patch`** | R7-G → 최종 R8-G | **10** | 210,609 | **`1bab6673f9f00f2def86618aaafe2ef84695dec79cc77fe46b0002bb861845fa`** | 깨끗한 R7-G(HEAD archive + cumulative-r7)에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |
| **`cumulative-r8-from-head.patch`** | HEAD `2d06f523` → 최종 R8-G | **99** | 2,057,631 | **`4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |

- delta 바이트 210,609 = R8-A 82,613 + R8-B 91,541 + R8-C 36,455 의 정확한 합. union 10파일 == delta 파일 목록.
- 검증 로그: `logs/delta-diff.txt`(0B)·`logs/cum-diff.txt`(0B)·`logs/apply-check-{r7g,r8a,r8b,r8c}.log`.

---

## 2. 정적·빌드·지문 4값

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **194**파일. 최초 `version=20261230-0938 commit=f7f737e buildTime=…09:38:51`(`build-api-initial.log`) → 변이·원복 후 클린 1차 `10:26:05`(`build-api.log`) → 클린 최종 `10:26:22`(`build-api-final.log`) | `logs/build-api*.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일(매니페스트 sha `48f0ac02…` = R7-G admin과 동일 — admin 소스 무변경·결정적 빌드) | `logs/build-admin.log` |

- api dist 194파일 = R7-G와 동일 개수(R8 3트랙 모두 기존 번들에 포함, 새 엔트리 없음).

### 2.2 결합 단일 지문 (`results/fingerprint-separation.json`, `manifest-contract-check.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,494 | **`a8c0d43e11eeb5da890c8519de82fbded9bf9e4cc61466be571dfa57ad77b55e`** (first=final) | `results/source-files-{first,final}.sha256` |
| api dist 클린 1차 raw | 194 | `07eaf706842ac5f4ccc00e4c45aa58e03dd7e28941bb0da05f6f3356587b6fa1` | `results/api-dist-files-first.sha256` |
| api dist 클린 최종 raw | 194 | `73c7407c04437cc35f26197ca0f6bea5d76a14cf196f6b975676437fe0d48b19` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a` | `results/admin-dist-files-final.sha256` |
| **결합 1계층 — raw first(클린 1차)** | 1,792 | **`78101811ad845daf55085de6f7ef1d73320baa80f1832782248e7b52f84be5e2`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 1계층 — raw final(클린 최종)** | 1,792 | **`4ba87d12c761b4686f1040b2e1fa248762bb46df1f48793476ccaa3c2ef6f4df`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 2계층 — 스탬프 정규화** | 1,792 | **`78101811…`** (= first raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **결합 3계층 — 경로+스탬프 정규화** | 1,792 | **`bc0c0f7e6eb8f6c973999f89fd79ada355b7717c18c0188c038386da11610ffe`** | `results/final-single-fingerprint-pathstamp-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 스탬프 정규화 후 **194/194 일치**, 결합 2계층 = first raw. 두 빌드 모두 `commit=f7f737e`.
- 3계층은 api dist에서 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r8g/dart`)을 포함하는 **58파일**을 `<BUILD_ROOT>`로 치환하고 스탬프 2토큰을 정규화(admin dist 경로 의존 0). 정규화 범위는 토큰뿐이며 가격·금액·권한·분기·fixture·단언은 치환하지 않았다(`notNormalized`).
- **지문 first/final 정의(투명 고지)**: 최초 빌드(09:38)는 지문 매니페스트를 채취하기 전에 변이 재빌드로 dist가 덮여, `first`는 **원복 뒤 클린 1차(10:26:05)**, `final`은 **클린 최종(10:26:22)** 으로 산출했다. 두 빌드의 소스 매니페스트는 동일(`a8c0d43e…`).
- **계약 검사**(`manifest_contract_check_r8g.py`): 네 결합 매니페스트 각각 1,792줄 · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 1 · 경로 1,792 유일 · 전체 줄 바이트 오름차순 · 접두어 분포 `api-dist/ 194 · admin-dist/ 104 · 소스 1,494` · 구성 매니페스트 재조합 = 결합 매니페스트 · 트리에서 독립 재해시 = final 매니페스트 · 스탬프 정규화 = first raw · 경로+스탬프 정규화 독립 재구성 = 3계층 매니페스트 — **allPass true, errors []**.
- 변경 99파일의 파일별 sha256·bytes: `results/fingerprint-separation.json:changedSourceHashes`.

---

## 3. 전체 시험(DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할 (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` **218파일**을 연속 4분할(55/55/54/54), `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**. 그룹 0+1 동시 → 그룹 2 → 그룹 3 순차(R7-G에서 2+3 동시 실행 시 OOM이 관측되어 이번에는 2·3을 단독 실행; SIGKILL 0).
- **합계 1,551 tests · 1,481 PASS · 59 FAIL · 11 SKIP** — 그룹별 303(283P/20F, 7.6s), 579(550P/18F/11S, 63.2s), 364(354P/10F, 190.7s), 305(294P/11F, 66.9s).
- R7-G 기준선 1,516/1,455/59/2 대비 **추가 시험 35 = ZG 15(R8-A) + R8-B 9(DB 미설정 → skip) + R8-C 11**. **실패 59건 이름 multiset R7-G와 diff 0 → 신규 실패 0, 해소 0**(`results/full-node-test-compare-vs-r7g.json`), 누락 0.
- **`--test-force-exit` 미사용 검증**: `check_force_exit_registry.py` → `ok: true`, `errors: []` — 그룹별 TAP 계획=파싱 수=# tests=summary 일치, 등록 시험 파일 218==218, 최상위 `await import(` 취약 파일 전부 로그 존재(누락 0). `results/force-exit-registry-check.json`.

### 3.2 지정 회귀 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r8a-finance-identity-zg.test.mjs` (ZG-01~15, R8-A 신규) | **15/15 PASS** | `logs/test-d03-r8a-finance-identity-zg.log` |
| `d03-r7a-finance-identity-zf.test.mjs` (ZF-01~18) | **18/18 PASS** | `logs/test-d03-r7a-finance-identity-zf.log` |
| `d03-r6a-finance-identity-ze.test.mjs` (ZE-01~18) | **18/18 PASS** | `logs/test-d03-r6a-finance-identity-ze.log` |
| `d03-r4a-attribution-zc.test.mjs` (ZC-01~18) | **18/18 PASS** | `logs/test-d03-r4a-attribution-zc.log` |
| `d03-r5a-financial-cell-authority.test.mjs` (ZD/PA/R4-04/C1C2) | **30/30 PASS** | `logs/test-d03-r5a-financial-cell-authority.log` |
| `d03-r3a-attribution-fallback.test.mjs` (ZB/FB) | **22/22 PASS** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution.test.mjs` (ZA-01~10) | **10/10 PASS** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression.test.mjs` (P2-A) | **18/18 PASS** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict.test.mjs` (PX-01~04) | **4/4 PASS** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence.test.mjs` (P2-C) | **36/36 PASS** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes.test.mjs` (P1-D) | **14/14 PASS** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic.test.mjs` (R1-B) | **6/6 PASS** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden.test.mjs` (렌더 골든) | **1/1 · 14 단언 · diff 0** | `logs/test-dart-golden.log` |
| `parser-root-cause.test.mjs` | **17/17 PASS** | `logs/test-parser-root-cause.log` |
| `parse-golden-corpus.test.mjs` | **3/4** (exit 1) — R7-G 동일 기존 스냅샷 불일치 1건(불일치 88건 동일) | `logs/test-parse-golden-corpus.log` |
| `d03-r5c-history-restore.test.mjs` (R5-C 단위) | **11/11 PASS** | `logs/test-d03-r5c-history-restore.log` |
| `d03-r6c-history-trust.test.mjs` (R6-C 단위) | **14/14 PASS** | `logs/test-d03-r6c-history-trust.log` |
| `d03-r7c-history-attribution.test.mjs` (R7-C HT 단위, R8-C가 HT-04 기대값 교체) | **8/8 PASS** | `logs/test-d03-r7c-history-attribution.log` |
| `d03-r8c-restore-attribution.test.mjs` (R8-C 신규 단위) | **11/11 PASS** | `logs/test-d03-r8c-restore-attribution.log` |

- 최종 클린 재빌드 뒤 핵심 7종(ZG·ZF·R7-C 단위·R8-C 단위·dart-golden·R5-C·R6-C) 재실행 결과는 `results/final-unit-sanity.json`(전건 PASS).

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R7-G 기준선(`downloads/d03-p2r7-g-final-integrated-20261230/results/golden63-r7g.json`) 대비 **changedDocs 0 · changedFields 0** (`results/golden63-r8g.json`, `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55458) 통합 검증

### 4.1 `DB54` 51파일 전체 (`results/db54-final/`)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** |

- 3배치로 나눠 단일 PG 세션(배치당 start→batch→`pg_ctl -m fast stop`)으로 실행: 17 + 22 + 12 = 51파일(배치 249.2s / 220.8s / 163.7s), `timedOut` 0, exitCode ∈ {0,1}.
- **EXT-R7-17 권고 반영 — 배치별 서버 로그 보존**: `r5g_pg.py`를 1곳 확장해 배치 종료마다 `postgres-server-batch-<YYYYMMDD-HHMMSS>.log`를 남기고 `last-run.json`에 `batchServerLog`·`finishedAt`·`stop`을 기록한다. 보존 로그 3개: `postgres-server-batch-20261230-095450.log`(배치1 17파일) · `…095840.log`(배치2 22파일) · `…100134.log`(배치3 12파일) + 최종본 `postgres-server.log`(배치3과 동일). **확인이 바뀐 점**: R7-G에서는 최종 배치(12파일) 로그만 남았으나, 이번에는 51파일 전부의 배치 서버 로그가 보존된다. `57014`·`deadlock` 문자열 0(보존 로그 3개 + TAP 51개 전수).
- **타이머 하네스(EXT-R7-17 지적 유지·공개)**: R7-G와 동일한 `r5g_timer_unref.mjs`(대기 60초 이상 전역 `setTimeout`/`setInterval`을 unref, 호출 위치 제한 없음)를 그대로 썼다. 51파일 실행분 기록 **70건** = `setTimeout 90000ms` 28 · `setInterval 600000ms` 28 · `setTimeout ≈600000ms` 14(`logs/db54-timer-unref.jsonl`; 이후 db-r8b·재현 실행분 12건 포함 총 82건). 각 기록에 callsite 스택이 남지만 **호출 위치 허용목록·예상 외 호출 경고는 미구현**(공개). 시험을 건너뛰지 않으며 제품 소스는 무수정, `--test-force-exit` 미사용.
- 비루프백 egress 차단 기록: DB54 로그 중 `*.egress.jsonl` 합계 **39건**(실제 외부 연결 0).

### 4.2 `DB54` 실패 시그니처 vs R7-G (`results/db54-failure-signatures-vs-r7g.json`)

- 시그니처 정의: TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256(경로 토큰 정규화 + 날짜 토큰 `<DATE>` 치환) — R7-G 비교 스크립트와 동일 파서.

| 비교 (R8-G vs R7-G) | 신규 실패명 | 해소 | 동명·동일 시그니처(날짜정규화) | 동명·strict 동일 | 시그니처 변경 |
|---|---:|---:|---:|---:|---:|
| DB54 실패 52건 | **0** | 0 | **51 / 52** | 51 / 52 | **1** |

- **브리프 기대(날짜정규화 52/52)와 다른 1건에 대한 규명 — `admin-power-map-api.test.mjs` test 6**:
  - R7-G 기준선 서명: `assert.ok(edge)` falsy(테스트 595행). R8-G 서명: `strictEqual '유상증자 대량 근거 100' vs '유상증자 대량 근거 501'`(598행).
  - 원인 규명 실측: 같은 테스트를 ① **R7-G 소스 트리**(tag `r7g`, 별도 dist 빌드)로 재실행 → 1회차 `assert.ok(edge)`(R7-G 기준선과 동일), 2회차 `strictEqual 100 vs 501`(R8-G와 동일) — **같은 R7-G 코드가 두 서명을 모두 냈다**. ② R8-A 단독 트리·R8-B 단독 트리·R8-G 통합 트리 재실행은 모두 `strictEqual 100 vs 501`. 즉 이 시험은 두 버전 모두에서 **이미 실패하는 기존 실패**이며, 실패 지점이 실행마다 번갈아 나오는 **비결정 변동**이다(R8 변경으로 인한 신규 실패 아님 — 실패 이름 multiset 52건 완전 동일). 증거: `results/db54-flakiness-evidence/`(db54-r7check·db54-r7check2·db54-r8acheck·db54-r8bcheck·db54-recheck) 및 `logs/db54-{r7check,r7check2,r8acheck,r8bcheck,recheck}.log`.
  - 따라서 이 라운드의 정직한 값은 **strict 51/52 · 날짜정규화 51/52**이며, 52번째는 위 변동 1건이다.

### 4.3 R8 신규·R8-C 귀속·복원·가드 (`results/{r8b,route,ht,rb,rb-legacy,rollback,ext-r7-15-check-truth.json}`)

| 시험 | 결과 | HTTP | 증거 |
|---|---:|---:|---|
| `r8b_verify.mjs` (R8B-01~18, EXT-R7-06·07·08) | **18/18 · 63/63** | 79 | `results/r8b/r8b-verify.json` · `results/r8b-final/` |
| `r8c_route_verify.mjs` (HTTP 귀속 R8C-R01~R10, EXT-R7-09·10) | **10/10 · 25/25** | 51 | `results/route/r8c-route.json` · `results/route-final/` |
| `r8c_ht_probe.mjs` (HT-01~22, 순수 모듈 프로브) | **22/22** · knownLimitations `["HT-17"]` | – | `results/ht/r8c-ht.json` · `results/ht-final/` |
| `r7c_rb_verify.mjs` (RB-01~16 + RB-09b, r8c-1 가드) | **17/17** | 0 | `results/rb-legacy/r7c-rb-post.json` · `results/rblegacy-final/` |
| `r8c_rb_verify.mjs` (RB-17~34, EXT-R7-11~14) | **18/18** | 0 | `results/rb/r8c-rb.json` · `results/rb18-final/` |
| `r7c_rollback_legacy_verify.mjs` (롤백 호환 22검사, HEAD·R4-G 실 dist + r8c-1 가드) | **22/22** | 20 | `results/rollback/r7c-rollback-legacy.json` · `results/rollback-final/` |
| `r8c_check_truth.py` (EXT-R7-15 SQL NULL 삼값 진리표, 실 PG18.7 임시 테이블) | **`(...) IS TRUE` 10/10** (기존 CHECK 9/10 — `NULL`/`7` 조합 허용) | – | `results/ext-r7-15-check-truth.json` · `logs/check-truth-run.log` |
| 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` (실 PG) | **9/9 PASS** (전체 DB 미설정 실행에서는 9 skip) | – | `results/db-r8b-final/state.json` |

- RB 합계는 **RB-01~34 + 09b = 35검사 전건 PASS**. `r8c_check_truth`는 `leftoverScratchTables []`(임시 테이블 삭제 확인), DDL·운영 스키마 무변경.

### 4.4 R7-G 회귀 (`results/{fc,m05,w,r6b,r3b,r2b,f6,h,r6c,f1}/`)

| 시험 | 결과 | HTTP | egress | 증거 |
|---|---:|---:|---:|---|
| `r7b_fc_verify` (FC-01~16) | **16/16 · 65/65** | 60 | 0 | `results/fc/r7b-fc-verify.json` · `results/fc-final/` |
| `r7b_m05_verify` (M05-01~05) | **5/5 · 12/12** | 11 | 0 | `results/m05/r7b-m05-verify.json` · `results/m05-final/` |
| `r7b_verify_w` (W+W2, W2-17 포함) | **33/33 · 172/172** | 118 | 0 | `results/w/r5b-w.json` · `results/w-final/` |
| `r6b_verify` | **20/20 · 70/70** | 47 | 0 | `results/r6b/r6b-verify.json` · `results/r6b-final/` |
| `r3b_verify` | **22/22 · 104/104** | 56 | 0 | `results/r3b/r3b-verify.json` · `results/r3b-final/` |
| `r2b_verify` | **26/26 · 111/111** | 40 | 0 | `results/r2b/r2b-api.json` · `results/r2b-final/` |
| `F6` 3경로 | **51/51** (reports 17·pm-disclosure 17·pm-backfill 17) | 61 | 0 | `results/f6/f6.json` · `results/f6-final/` |
| `r5c_h_verify` (H-01~14) | **14/14 · 113/113** | 141 | 0 | `results/h/r5c-h.json` · `results/h-final/` |
| `r6c_verify` (R6C-01~04) | **4/4 · 34/34** | 39 | 0 | `results/r6c/r6c-verify.json` · `results/r6c-final/` |
| `F1` 7태그 | **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) | – | 0 | `results/f1/f1-*/` |
| `unit-admin` (tsx 60파일) | **358/358** (0 fail·0 skip·0 todo) | – | 0 | `results/f1/unit-admin-post/` |

### 4.5 롤백 가드·복원 운영 계약 (R8-C 승계 사항)

- 운영 롤백 시 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C/R8-C 경계를 넘어 내려가면 안 되며, 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) 선행 → `--mode downgrade --backup <새 파일>` → 이전 코드 배포 → `--mode restore-backup` 절차를 따른다. **이번 라운드 가드 `r8c-1`은** 백업 디렉터리 fsync 실패를 중단조건으로(BACKUP_DIR_* rc 1), COMMIT 불명확을 `COMMIT_OUTCOME_UNKNOWN`(rc 5·`dbChanged:null`·`reconciliationRequired:true`)로 보고하며, 대상 신원 fail-closed(`TARGET_IDENTITY_UNVERIFIED/CHANGED` rc 4)와 `atomicity.database` vs `atomicity.operationalCutover(guaranteed:false)` 분리를 결과에 담는다. 운영 전환 원자성 계약 문서는 R8-C 산출물의 `ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md`·`EXT-R7-15-CHECK-NULL-LOGIC-PROPOSAL-R8C.md` 참조(제품 DDL 무변경, IS TRUE CHECK 채택은 별도 승인 대상).

---

## 5. Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55458)

| 시험 | 결과 | 비루프백 차단 | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r6b_admin_consistency_browser` (R6-B: 정합 숫자 200·모순 400 거부 화면) | **15/15** | 8 | 0 | 92.4s | `results/r6b-browser/` (PNG 3) |
| `r5g_history_browser` (R5-C/R7-C/R8-C 회귀: 근거 배지·직접 스냅샷 복원·재복원 거부·레거시 비활성) | **25/25** | 4 | 0 | 92.6s | `results/browser-history/` (PNG 3) |
| `r6g_admin_identity_browser` (R5-B 회귀: 신원 병합·삭제·legacy 400+`allocationRowKey` 복구) | **20/20** | 12 | 0 | 92.5s | `results/identity-browser/` (PNG 4) |

- **대표 스크린샷 `/workspace/downloads/d03-r8g-admin-final.png`** = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`(정합 숫자 저장 후 조달 20.0억·투자 10.0억·50.0% 일치 화면) — sha256 `523a610bb2aab46f319ad7b822f15cbbff3013b8c4306da01c1fc565fd9d61ed`.
- 브라우저 egress guard 차단(모두 외부 폰트 CDN 등 — 실제 외부 요청 0): R6-B 2 · history 1 · identity 3 (Chromium 라우트 abort와 별도).

---

## 6. 변이 — 최종 단일 트리에서 전수 재실행 (신규 43건 = 17 + 12 + 14)

### 6.1 신규 43건 (`results/mutations-r8a/`, `results/mutations-r8b.json`, `results/mutations-r8c.json`)

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R8-A (`MUT-R8A-01~17`) | 17 | **17** | 0 | 0 | 전건 원복(소스 `git diff` 0줄) · 기대 케이스 17/17 명중 |
| R8-B (`R8B-MUT-01~12`) | 12 | **12** | 0 | 0 | 12/12 `restoreOk` · `sourceMatchesBaseline=true` · 최종 `r8b_verify` 18/18 |
| R8-C (`MUT-R8C-01~14`) | 14 | **14** | 0 | 0 | 14/14 바이트·sha 복원(`correction-history-snapshot.ts dd8a173d…`·`reports.ts 47afb901…`·가드 `34db540e…`) · 재빌드 rc 0 |
| **합계** | **43** | **43** | **0** | **0** | 전건 원복 |

- **R8-A 검출(재구성 러너 — 투명 고지)**: R8-A 산출물에는 변이 실행 스크립트가 동봉되지 않아, R8-A 보고서 §3.5의 17개 방어선(무력화 대상·기대 검출 케이스)을 그대로 옮겨 `scripts/run_r8a_mutations.py`를 이번에 재구성했다(앵커 17/17 고유 count==1, 검출기는 ZG 시험 + ZF 시험). 결과: 01 → ZF-11·ZG-01·02·03·06 · 02 → ZG-01·03 · 03 → ZF-11 · 04 → ZG-04 · 05 → ZG-04 · 06 → ZF-09·10 + ZG-01~08 · 07 → ZG-07 · 08 → ZG-08·09 · 09 → ZG-08 · 10 → ZG-08 · 11 → ZG-13 · 12 → ZG-14·15 · 13 → ZG-14 · 14 → ZG-14 · 15 → ZG-12 · 16 → ZF-18·ZG-15 · 17 → ZG-02·06. 기대 케이스 전건 명중.
- **R8-B 검출**: 01 → R8B-01·02·16·18 · 02 → 03 · 03 → 04·05·06 · 04 → 05 · 05 → 07·09·10 · 06 → 08·10 · 07 → 11·18 · 08 → 12 · 09 → 12 · 10 → 13 · 11 → 13 · 12 → 09. 앵커 12/12 `count==1`.
- **R8-C 검출**: 01~05 → ht-probe(HT-14·15·16·10·22) · 06 → R8C-R07 · 07 → R8C-R03·R06 · 08 → RB-17·18·19 · 09 → RB-20·21 · 10 → RB-24·33 · 11 → RB-26 · 12 → RB-27·32·34 · 13 → RB-23 · 14 → RB-21. 앵커 14/14.
- 변이 스크립트 실행 로그: `logs/mut-r8a*.log` 없음(대화형 실행, 결과 JSON·MUT 로그 보존) — R8-A 17개 로그 `results/mutations-r8a/MUT-R8A-*.log`, R8-B `results/mutations-r8b-dirs/mut8-*`, R8-C `results/mutations-r8c-dirs/mut-*`. `scripts/run_r8a_mutations.py`·`run_r8b_mutations.py`·`run_r8c_mutations.py` 동봉.

### 6.2 원복 뒤 지문·최종 sanity 확인

- 소스 `git diff` **0줄**, `rollback_guard.mjs` sha `34db540e…` 동일 → 원복 뒤 클린 재빌드 2회(10:26:05 → 10:26:22, `commit=f7f737e`, api 194·admin 104) → raw final `4ba87d12…` · 스탬프 정규화 = first raw `78101811…` · 경로+스탬프 `bc0c0f7e…`.
- 클린 최종 빌드 dist로 최종 sanity 재실행(`results/final-sanity-summary.json`, `logs/final-*.log`): **r8b 18/18 · route 10/10 · FC 16/16 · M05 5/5 · W 33/33 · r6b 20/20 · r3b 22/22 · r2b 26/26 · H 14/14 · R6C 4/4 · RB legacy 17/17 · RB17~34 18/18 · 롤백 22/22 · F6 51/51 · HT 22/22** + 단위 7종(`results/final-unit-sanity.json`) 전건 PASS.

### 6.3 기존 변이 미재실행 (EXT-R7-16 공개 고지)

- 이번 R8-G에서 재실행한 변이는 **신규 43건(R8-A 17 + R8-B 12 + R8-C 14) 전부**뿐이다. 이전 라운드 변이(R5-D/R5-G/R6-A~C/R7-A~C)는 각 라운드 실측을 승계하며 재실행하지 않았다. 감사 v8.38 §15.2 `EXT-R7-16`이 지적한 **기존 재실행 필요 122건은 여전히 미실행**이고, **127건 영향도 매트릭스도 갱신하지 않았다**(공개).

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G32` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 통합 패치 적용 순서 | R7-G(96)+R8-A(4)+R8-B(2)+R8-C(4) 무충돌 · 겹침 0 · 변경 99 · 추적 1,494 · DDL 0 | PASS |
| G02 산출 패치 | delta 10 · cumulative 99 · clean apply diff -rq 0 · delta 바이트=입력 3패치 합 | PASS |
| G03 tsc ×4 | 루트 build + 루트/api/admin noEmit exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 194/104 · commit f7f737e | PASS |
| G05 지문 4값 + 계약 | first `78101811…` · final `4ba87d12…` · 스탬프=first · 경로+스탬프 `bc0c0f7e…` · 1,792줄 · allPass true | PASS |
| G06 전체 node --test + force-exit registry | 1,551 · 1,481P · 59F · 11S · 실패 이름 diff 0 · registry ok(218=218) · 플래그 미사용 | PASS |
| G07 골든63 | changedDocs 0 · changedFields 0 | PASS |
| G08 R8-A 회귀 ZG-01~15 | 15/15 | PASS |
| G09 ZF 18 · ZE 18 · ZC 18 · R5-A 30 | 전건 PASS | PASS |
| G10 지정 회귀 확장 | ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser 17 · dart-golden 14 diff 0 · parse-golden 3/4(기존) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 | PASS |
| G11 DB54 51파일 | 372 · 319P · 52F · 1S · dart-template 72/72 · timedOut 0 · unref 70(DB54분) · egress 39 · 배치 서버 로그 3종 | PASS |
| G12 DB54 실패 시그니처 vs R7-G | 신규 0 · 해소 0 · strict 51/52 · 날짜정규화 51/52 — 1건 기존 비결정 실패시험 변동(규명 완료) | PASS |
| G13 R8-B r8b_verify | 18/18 · 63/63 | PASS |
| G14 FC · M05 · W+W2 | 16/16·65/65 · 5/5·12/12 · 33/33·172/172 | PASS |
| G15 r6b · r3b · r2b | 20/20·70/70 · 22/22·104/104 · 26/26·111/111 | PASS |
| G16 F6 | 51/51 (17/17/17) | PASS |
| G17 F1 · unit-admin | 76/76 · 358/358 | PASS |
| G18 R8-B 저장소 시험(실 PG) | 9/9 (DB 미설정 9 skip) | PASS |
| G19 HTTP 귀속 R8C-R01~R10 | 10/10 · 25/25 | PASS |
| G20 HT-01~22 | 22/22 · knownLimitations [HT-17] | PASS |
| G21 H-01~14 · R6C-01~04 | 14/14·113/113 · 4/4·34/34 | PASS |
| G22 RB-01~16(+09b) · RB-17~34 | 17/17 · 18/18 (r8c-1 가드) | PASS |
| G23 롤백 호환 가드 통합 실행 | 22/22 (HEAD·R4-G 실 dist·실 PG) | PASS |
| G24 EXT-R7-15 IS TRUE CHECK | 실 PG18.7 10/10 (기존 CHECK 9/10) | PASS |
| G25 Chromium 관리자 종단 | R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 대표 PNG | PASS |
| G26 신규 변이 43건 전수 | R8-A 17 + R8-B 12 + R8-C 14 = 43/43 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복 | PASS |
| G27 원복 뒤 클린 재빌드·최종 sanity | 클린 2회 · stamp-norm=first raw · 최종 sanity 전건 PASS | PASS |
| G28 경계·정리·체크섬 | repo 무변경 · 동결 8폴더 2,919 OK/FAILED 0 · 입력 sha 일치 · PG stop · 55458 FREE · tmp 삭제 · SHA256SUMS 전건 OK | PASS |
| G29 EXT-R6-02 제품 기준선 vs 격리 후보 분리 | `patch-verification.json`에 `productRepo`와 `isolatedCandidate` 분리 · boundary-check 일치 | PASS |
| G30 EXT-R6-03 · M03/M04 | DB54 배치별 서버 로그 보존·시각 순서·임시 공간 최대 사용량 기록 | PASS |
| G31 EXT-R7-16 공개 고지 | 기존 122건 변이 미실행·127건 영향도 매트릭스 미갱신(공개) | PASS |
| G32 EXT-R7-17 공개 고지 | 배치별 서버 로그 3종 보존(권고 반영) · 전역 타이머 unref 하네스 그대로(호출 위치 허용목록 미구현 공개) | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-accounting-pre-cleanup.json`, `results/cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `SHA256SUMS.txt` 보유 8개 폴더(R6-G 466 · R7-A 69 · R7-B 439 · R7-C 243 · R7-G 911 · R8-A 73 · R8-B 471 · R8-C 247 = **2,919줄**) 전수 `sha256sum -c` → rc 0, FAILED 0. 입력 7종(cumulative-r7·r8a·r8b·r8c·rollback_guard r8c-1·cumulative-r4·v8.38) sha256 일치.
- **EXT-R6-02 분리 기록**: `results/patch-verification.json` — `productRepo.head 2d06f523… / tree 95eee996…` vs `isolatedCandidate.commit f7f737e8… / tree dba0010d…`(격리 트리, 작업 후 삭제). `boundary-check.json` 값과 일치.
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node 시험/HTTP preload egress guard(비루프백 차단), Chromium 비루프백 요청 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전 실측, M03/M04)**: 임시 루트 총 **2,954,579,229 B(2.752 GiB)** — dart 675,154,310 · dart-r4g 650,381,679 · dart-head 617,994,899 · r8bcheck 257,492,800 · r8acheck 257,352,822 · r7check 256,614,356 · pgsetup 104,464,161 · pgdata 99,441,206 · results 23,818,547 · run 8,078,416 등. R7-G(2.009 GiB)보다 큰 것은 DB54 시그니처 변동 규명용 참조 트리 3종(r7check·r8acheck·r8bcheck, 각 ~250 MB) 때문이며 정리 시 전부 삭제했다.
- **시각 순서**: 작업 시작 09:31:40 → 최초 api 빌드 09:38:51 → DB54 배치 09:54:50/09:58:40/10:01:34 → 변이 43건 완료 10:24 → 클린 1차 빌드 10:26:05 → 클린 최종 빌드 10:26:22 → 지문 10:26:56 → 경계 10:28:56 → resource 10:30:06 → patch-verification 10:29:18 → **임시 폴더 삭제·정리 완료 10:31:10** → `FINAL-GATE-MATRIX.json` 생성 → 보고서·`SHA256SUMS.txt`.
- **정리**: PG는 배치·러너 종료 시마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55458 FREE**(55501/55502/55601/55602도 FREE) · `/workspace/.tmp/d03_r8g` **삭제 완료**(잔여 0, `results/cleanup.json`).

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```text
downloads/d03-p2r8-g-final-integrated-20261230/
  00-R8G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G32, allPass true)
  r8-delta-from-r7g.patch                 (10파일, 210,609 B, 1bab6673…)
  cumulative-r8-from-head.patch           (99파일, 2,057,631 B, 4d9373b8…)
  results/
    patch-verification.json (productRepo vs isolatedCandidate 분리) · boundary-check.json · cleanup.json
    resource-accounting-pre-cleanup.json · resource-samples.jsonl · final-sanity-summary.json · final-unit-sanity.json
    fingerprint-separation.json · manifest-contract-check.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-compare-vs-r7g.json · full-node-test-fail-names.txt · force-exit-registry-check.json
    designated-regressions.json · designated-regressions-part1.json · golden63-r8g.json · golden63-compare.json
    db54-final/ (state.json · 51 TAP 로그 · postgres-server-batch-<ts>.log ×3 · postgres-server.log · last-run.json) · db54-failure-signatures-vs-r7g.json
    db54-flakiness-evidence/ (db54-r7check · db54-r7check2 · db54-r8acheck · db54-r8bcheck · db54-recheck — 변동 1건 규명 실측)
    db-r8b-final/ (R8-B 저장소 시험 실PG 9/9)
    r8b/ · r8b-final/ · route/ · route-final/ · ht/ · ht-final/ · rb/ · rb18-final/ · rb-legacy/ · rblegacy-final/ · rollback/ · rollback-final/
    ext-r7-15-check-truth.json
    fc/ · fc-final/ · m05/ · m05-final/ · w/ · w-final/ · r6b/ · r6b-final/ · r3b/ · r3b-final/ · r2b/ · r2b-final/ · f6/ · f6-final/ · h/ · h-final/ · r6c/ · r6c-final/
    f1/ (f1-s1…s6·s5b·unit-admin-post·resource-samples.jsonl)
    r6b-browser/ (PNG 3) · browser-history/ (PNG 3) · identity-browser/ (PNG 4)
    mutations-r8a/ (MUT-R8A-01..17.log · mutations-r8a-0-8.json · mutations-r8a-9-16.json · mutations-r8a.json)
    mutations-r8a.json · mutations-r8b.json · mutations-r8b/ (baseline·rec-R8B-MUT-01..12·final-restored·mutations-r8b.json)
    mutations-r8b-dirs/ (mut8-*) · mutations-r8c.json · mutations-r8c-dirs/ (mut-* · ht-mutant.json)
  logs/
    tsc-root-build/root/api/admin · build-api-initial · build-api · build-api-final · build-admin · build-dart-head · build-dart-r4g
    apply-check-{r7g,r8a,r8b,r8c}.log · delta-diff.txt · cum-diff.txt · r8*-files.txt · final-changed-files.txt
    setup_pg.log · pg_init.log · fp-first.json · fp-final.json · fp-separation.out · manifest-contract.out
    full-node-test-group_00..03(.log/.meta.txt) · full-node-test-batch1/2-g*.out
    test-*.log · final-*.log · final-unit-sanity.log · check-truth-run.log · golden63.log
    r8b-run · route-run · ht-run · rb-run · rb-legacy-run · rollback-run · fc-run · m05-run · w-run · r6b-run · r3b-run · r2b-run · f6-run · h-run · r6c-run
    f1-*-run.log · db54-batch1..3.log · db54-chunk1..3.txt · db54-timer-unref.jsonl · db54-{recheck,r7check,r7check2,r8acheck,r8bcheck}.log
    r6b-browser-run · browser-history-run · identity-browser-run · db-r8b-final.log
  scripts/
    r8g_harness/ (setup_tree.sh · make_patches.sh · run_tsc_build.sh · build_ref_trees.sh · prep_scripts.py
                  cmp_full_tests.py · make_full_summary.py · boundary_check.py · make_patch_verification.py
                  run_final_pg_sanity.sh · make_gate_matrix.py)
    R7-G 스크립트 기반 + R8 트랙 스크립트 오버레이 (경로 d03_r8g·포트 55458·role r8g_test 치환)
    r8b_verify.mjs · r8c_route_verify.mjs · r8c_ht_probe.mjs · r8c_rb_verify.mjs · r8c_check_truth.py
    run_r8a_mutations.py(재구성) · run_r8b_mutations.py · run_r8c_mutations.py · run_designated_r8c.py(확장)
    rollback_guard.mjs (r8c-1, 34db540e…) · r5g_pg.py(배치 서버 로그 보존 확장) · r6b_run.py(R8B/R8C_PHASE 전달)
    fp_util.py · fp_separation_r8g.py · manifest_contract_check_r8g.py · db54_signature_compare_vs_r7g.py
    r6b_admin_consistency_browser.mjs · r5g_history_browser.mjs · r6g_admin_identity_browser.mjs · 회귀 스크립트 사본
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r8g-admin-final.png          (대표 스크린샷 — 결과 폴더 밖, 523a610b…)
```

---

## 10. 한계·잔여·특기사항 (투명 고지)

1. **EXT-R7-16 (미해소·공개)** — 기존 변이 재실행 필요 122건은 이번에도 재실행하지 않았고(신규 43건만 전수), 기존 127건 영향도 매트릭스도 갱신하지 않았다. R8 변경 파일(parse 3·shared.ts·reports.ts·correction-history-snapshot.ts)이 기존 변이에 미치는 영향은 분석 범위 밖이다.
2. **EXT-R7-17 (부분 반영·잔여 공개)** — DB54 PostgreSQL 서버 로그를 이번에는 **배치별 3개 파일로 분리 보존**하고 배치 종료시각·stop 결과를 `last-run.json`·`logs/db54-batch*.log`에 남겼다. 다만 전역 타이머 `unref` 하네스(`r5g_timer_unref.mjs`)는 R7-G와 동일하게 60초 이상 모든 타이머에 적용되며(호출 위치 허용목록·예상 외 경고 미구현), "unref는 취소가 아니라 이벤트 루프를 붙잡지 않음"이라는 한계는 그대로다. callsite 스택은 기록에 남는다(예: 전부 `scripts/r5g_timer_unref.mjs` 래퍼 프레임까지).
3. **DB54 시그니처 1건 변동(브리프 기대 52/52와 다름)** — `admin-power-map-api` test 6은 두 버전 모두에서 실패하는 기존 실패이며, 그 실패 지점(`assert.ok(edge)` ↔ `strictEqual '…100' vs '…501'`)이 실행마다 번갈아 나온다. 같은 R7-G 트리로 두 번 실행해 두 서명을 모두 재현해 R8 변경과 무관함을 확인했다(§4.2). 정직한 값은 strict 51/52 · 날짜정규화 51/52.
4. **지문 first/final 재정의** — 최초 빌드(09:38)의 매니페스트를 변이 재빌드 전에 채취하지 못해, 지문의 `first`는 원복 뒤 클린 1차(10:26:05), `final`은 클린 최종(10:26:22)이다. 두 빌드 모두 같은 소스(`commit=f7f737e`)이며 스탬프 정규화 = first raw가 성립한다.
5. **R8-A 변이 러너 재구성** — R8-A 산출물에 변이 스크립트가 없어 보고서 표의 17개 변이를 이번에 재구성했다(앵커 고유성·기대 케이스 명중 확인). 변이의 의미는 R8-A 보고서 기재와 동일하나, R8-A가 실제로 쓴 변이 코드와 바이트 단위로 같지는 않을 수 있다.
6. **R8-C §10 승계 공개** — ① `routes/admin/power-map.ts`는 이번에도 무수정이어서 power-map 경로의 RESTORE 봉투 복원은 lib의 fail-closed 판정으로 409(`RESTORE_SNAPSHOT_UNVERIFIED`)가 되며 정상 복원도 막힌다(R8C-R08 실측, 일반 편집 복원은 정상). 응답에 `attributionIssue`를 싣지 않는 차이도 남는다(후속 과제). ② HT-17: v2 봉투 씰은 내용만 결박하고 행·공시 결박이 없어 `attributionBinding="V2_CONTENT_ONLY"`로 한계를 표시(근본 해결은 봉투 v3 설계 과제). ③ R7-C 단위시험 HT-04 1건의 기대값을 R8-C가 새 계약(partial 은닉)으로 교체했다(변경 전후 단언은 R8-C 보고서 §10.3). ④ EXT-R7-15 `IS TRUE` CHECK는 임시 테이블로 실측만 했고 제품·운영 DDL은 변경하지 않았다(채택은 별도 승인 대상). ⑤ 롤백 가드의 운영 전환 원자성은 보장되지 않는다(`operationalCutover.guaranteed=false`, 운영 절차 의존).
7. **R8-B §7 승계 공개** — ① 저장 스키마에 분자·분모 기준 시점 선언 전용 필드가 없어 "후보 금액이 같으면 같은 시점, 다르면 미확인(보수 계약)"으로 구현돼 있다. ② 물리 행 키 없는 행은 `name:` 대체 신원을 써서, 이름·금액이 같은 다른 대상자는 구분할 수 없다. ③ `resolvedWarningIdentities`는 무한 보존(개정 번호별 이력 분리는 범위 밖). ④ 기존 계약(실제 0원 vs 양수 계획)과 신규 시점 불일치 경로는 `scopeReason`으로 구분한다.
8. **전체 `node --test` 59 FAIL·11 SKIP** — 59 FAIL은 R7-G와 동일(이름 multiset diff 0)이며 이번 교정과 무관한 기존 상태다. 11 SKIP = 기존 2 + R8-B 저장소 시험 9(DB 미설정 시, 실PG 배치는 9/9 PASS).
9. **지정 회귀 JSON 재구성** — 최종 재빌드 뒤 핵심 7종 재실행(`final-unit-sanity.json`)이 `designated-regressions.json`을 덮어써, part1(18종) + `logs/test-parse-golden-corpus.log`에서 재구성한 parse-golden-corpus 항목으로 19종 JSON을 복원했다(원문 로그 보존).
10. **하네스 수정 범위(제품 코드 무수정)** — ① `r5g_pg.py`: 배치별 `postgres-server-batch-<ts>.log`·`finishedAt` 기록(EXT-R7-17). ② `r6b_run.py`·`r8c_iso_runner.py`: `R8B_PHASE`·`R8C_PHASE` 환경변수 전달. ③ `fp_separation_r8g.py`: 태그(p0→r7c→r8c)·schema 갱신, `manifest_contract_check_r8g.py`: 1,792줄·소스 1,494·schema 갱신. ④ `run_designated_r8c.py`에 ZG 시험 항목 추가. ⑤ `db54_signature_compare_vs_r7g.py`(R7-G 기준 비교). ⑥ `run_r8a_mutations.py` 신규(재구성). 제품 코드·제품 시험 파일은 R8 입력 패치 3종 그대로이며 추가 수정 0.
11. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r8g/dart`)를 포함한다. 권위 값은 2계층 스탬프 정규화 = first raw(`78101811…`), 3계층 경로+스탬프 정규화 = `bc0c0f7e…`(contract allPass true)다. 다른 루트로의 교차 재현은 하지 않았다.
12. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·게시·업로드는 완료 보고 후 별도 단계다.
