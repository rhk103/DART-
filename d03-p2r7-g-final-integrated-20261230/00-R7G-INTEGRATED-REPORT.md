# 🧩 D-03 P2-R7-G — 최종 단일 지문 통합 검증 보고서 (R7-A + R7-B + R7-C, R6-G 기준선)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r6-from-head.patch`(`0d0e2f05…`, 94파일) = R6-G 위에 **R7-A(5파일) → R7-B(3파일) → R7-C(2파일)** 를 격리 트리 `/workspace/.tmp/d03_r7g/dart`에 무충돌 통합 → 단일 최종 트리에서 정적·빌드·4값 결합 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55455`)·Chromium·신규 변이 47건 전수 → `FINAL-GATE-MATRIX.json`(G01~G30)
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - R6-G 누적 `cumulative-r6-from-head.patch` — 94파일, 1,823,880 B, `0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb`
  - R7-A `r7a-from-r6g.patch` — 5파일, 93,021 B, `7ddaf7e7be894ec199b7c6e55aed3404a6023c448f88b6bb3a8a522e13888d4d`
  - R7-B `r7b-from-r6g.patch` — 3파일, 52,462 B, `df950974f64d396cb0e709fdabda8e2fccb8e84739c9bc71fd879c3e395600e9`
  - R7-C `r7c-from-r6g.patch` — 2파일, 36,785 B, `efb1345c386e7716a383576f75bdd2a6e14e0b997f7822c446de8a01e70b1dbd` + 운영 도구 `scripts/rollback_guard.mjs`(`r7c-2`, `fba2fbd83f2ee2a4482dc504b051f07b5c242182740183117e8bac55a8c63ea5`)
- 산출물: `/workspace/downloads/d03-p2r7-g-final-integrated-20261230/`(자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r7g-admin-final.png`
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55455`**, role/db `r7g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r7g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r6g`(94파일, 1,489) → `r7a`(5) → `r7b`(3) → `r7c`(2). 전 단계 `git apply --check` rc 0. **R7 3패치 파일 겹침 0**(R7-A `parse/*` 4 + ZF 시험 · R7-B `routes/admin/*` 3 · R7-C `lib/correction-history-snapshot.ts` + HT 시험 = 10파일 고유). 추적 **1,491파일**, HEAD 대비 변경 **96파일**(R6-G 94 + 신규 시험 2), DDL/SQL 변경 **0** |
| 산출 패치 | **`r7-delta-from-r6g.patch`** 10파일 · 182,268 B · `4bd4c8c60147e761a569305358a76a837b9fc6d33d94e79cd45f034e0f43404a`(바이트 = 93,021+52,462+36,785 정확히 일치) · **`cumulative-r7-from-head.patch`** 96파일 · 1,934,003 B · `3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681`. 깨끗한 R6-G에 delta 적용 → `diff -rq` **0줄** · 깨끗한 HEAD에 cumulative 적용 → `diff -rq` **0줄** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일**(commit `ee3f9f1`) · admin `vite build` exit 0 **104파일** |
| 결합 지문 4값 | 1,789파일(소스 1,491 + api dist 194 + admin dist 104). **raw first** `66b7ffe8…` · **raw final(클린 재빌드)** `85afbd6a…` · **스탬프 정규화** `66b7ffe8…`(= first raw) · **경로+스탬프 정규화** `c10c06d8…`(경로 의존 api dist 58파일, admin 0) · `manifest-contract-check.json` **allPass true** |
| 전체 `node --test` | 4분할(215파일) 합계 **1,516 tests · 1,455 PASS · 59 FAIL · 2 SKIP** (= R6-G 1,490 + R7-A ZF 18 + R7-C HT 8). 실패 59건 이름 multiset R6-G와 **diff 0**(신규 0·해소 0). 신규 시험 26건 전부 로그 존재·누락 0. **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(215=215, errors []) |
| 지정 회귀 | **ZF-01~18 18/18** · **ZE 18/18** · **ZC 18/18** · **R5-A 30/30** · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14 단언 diff 0) · parse-golden-corpus 3/4(기존 실패 1건 동일, snapshotMismatch 88) · R5-C 11/11 · R6-C 14/14 · R7-C HT 단위 8/8 · **골든63 changedDocs 0 · changedFields 0** |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 실패 이름 multiset R6-G와 **diff 0** · 시그니처 **날짜정규화 52/52 동일**(strict 51/52 — 1건은 CSV 파일명 날짜 토큰) · `57014` 0 · `deadlock` 0 · `timedOut` 0 · 하네스 타이머 `unref` 70건 · egress 차단 39건 |
| R7-B 회귀 | **FC-01~16 16/16**(65/65, HTTP 60) · **M05 5/5**(12/12) · **W+W2 33/33**(172/172, W2-17 포함, HTTP 118) · **r6b_verify 20/20**(70/70) · **r3b 22/22**(104/104) · **r2b 26/26**(111/111) · **F6 51/51**(17/17/17) · **F1 76/76**(S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) · **unit-admin 358/358** |
| R7-C 회귀 | **H-01~14 14/14 · 113/113**(HTTP 141) · **R6C-01~04 4/4 · 34/34**(HTTP 39) · **RB-01~16(+09b) 17/17**(r7c-2 가드) · **HT-01~08 8/8**(실 dist 모듈 프로브) · **롤백 호환 `r7c_rollback_legacy_verify` 22/22**(HEAD·R4-G 실 dist + r7c-2 가드 왕복) |
| Chromium 관리자 종단 | **R6-B 15/15**(console 0 · 비루프백 8차단 · 91.8s) · **이력 25/25**(console 0 · 4차단 · 92.3s) · **identity 20/20**(console 0 · 12차단 · 92.1s) · 대표 `d03-r7g-admin-final.png` |
| 변이(전수 재실행) | **R7-A 19/19 + R7-B 14/14 + R7-C 14/14 = 47/47 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·가드 sha `fba2fbd8…` 동일) · 원복 뒤 최종 클린 재빌드 raw `85afbd6a…` · 스탬프 정규화 = first raw `66b7ffe8…` · 최종 sanity 전건 PASS |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 4폴더(R6-G 466 · R7-A 69 · R7-B 439 · R7-C 243) `sha256sum -c` FAILED 0 · 입력 패치 5종 sha 일치 · PG 종료 · **포트 55455 FREE** · `/workspace/.tmp/d03_r7g` 삭제 완료(잔여 0) |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r7g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `6cdf50e` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r6g` | `6ca0be2` | `cumulative-r6-from-head.patch` (`0d0e2f05…`, 94파일) | 1,489 |
| 2 | `r7a` | `9b83cb1` | `r7a-from-r6g.patch` (`7ddaf7e7…`, 5파일) | 1,490 |
| 3 | `r7b` | `77fdfb4` | `r7b-from-r6g.patch` (`df950974…`, 3파일) | 1,490 |
| 4 | `r7c` | `ee3f9f1` | `r7c-from-r6g.patch` (`efb1345c…`, 2파일) | 1,491 |

- 최종 격리 후보: commit `ee3f9f18bc13c681f834916504665a113c36ce97` · tree `db928b771975c41cc93cbb5dbd6dcb316d3fe471`. 제품 기준선 `productRepo`(HEAD `2d06f523…` · tree `95eee996…`)와 명확히 분리 기록(`results/patch-verification.json` — EXT-R6-02).
- HEAD 대비 변경 **96파일** = R6-G 94 ∪ R7 10(R7 10파일 중 8파일은 R6-G가 이미 변경한 파일, 2파일은 신규: `artifacts/api-server/test/d03-r7a-finance-identity-zf.test.mjs`, `artifacts/api-server/test/d03-r7c-history-attribution.test.mjs`). R6-G 대비 삭제 0. DDL·SQL 변경 **0**.
- R7 3패치 파일 집합 교집합 **0** — R7-A: `parse/financial-fact-identity.ts`·`structured-align.ts`·`structured-assemble.ts`·`table-event-attribution.ts` + ZF 시험(신규) / R7-B: `routes/admin/{power-map,reports,shared}.ts` / R7-C: `lib/correction-history-snapshot.ts` + HT 시험(신규).

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r7-delta-from-r6g.patch`** | R6-G → 최종 R7-G | **10** | 182,268 | **`4bd4c8c60147e761a569305358a76a837b9fc6d33d94e79cd45f034e0f43404a`** | 깨끗한 R6-G(HEAD archive + cumulative-r6)에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |
| **`cumulative-r7-from-head.patch`** | HEAD `2d06f523` → 최종 R7-G | **96** | 1,934,003 | **`3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |

- delta 바이트 182,268 = R7-A 93,021 + R7-B 52,462 + R7-C 36,785 의 정확한 합.
- 검증 로그: `logs/delta-diff.txt`(0B)·`logs/cum-diff.txt`(0B)·`logs/apply-check-r6g/r7a/r7b/r7c.log`.

---

## 2. 정적·빌드·지문 4값

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **194**파일. 최초 `version=20261230-0108 commit=ee3f9f1 buildTime=2026-12-30T01:08:55+09:00` → 변이·원복 후 클린 재빌드 `20261230-0145 …01:45:46+09:00` | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일(최초=최종 sha 동일) | `logs/build-admin.log`, `logs/build-admin-final.log` |

- api dist 194파일 = R6-G와 동일 개수(R7 3트랙 모두 기존 번들에 포함, 새 엔트리 없음).

### 2.2 결합 단일 지문 (`results/fingerprint-separation.json`, `manifest-contract-check.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,491 | **`6c16437dd8468509368de9b4bdec59680ca72e60da4aa32b9ddc86b442d09eb5`** (최초=최종) | `results/source-files-{first,final}.sha256` |
| api dist 최초 빌드 raw | 194 | `d395aba28a63651124b68a4519e36d0c2fd4eaeee77934782ff6f847bf446d04` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 194 | `8d1288fa01e7c804763f011a77c4bdb6253e8c5ff803902ad4e1bf7b3feceb27` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a` (= 최초=최종) | `results/admin-dist-files-final.sha256` |
| **결합 1계층 — raw 최초 빌드** | 1,789 | **`66b7ffe8b25b99165c196940776aec6ae0efc74f37d0ae02e881fbe4afa21bee`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 1계층 — raw 클린 재빌드** | 1,789 | **`85afbd6ae00c9d9d3fe2e01ad97da80c22bb89968666c3945898d24e0403920a`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 2계층 — 스탬프 정규화** | 1,789 | **`66b7ffe8…`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **결합 3계층 — 경로+스탬프 정규화** | 1,789 | **`c10c06d83a69e594c9febd0838b5055cbc80468699c8589d41863c8e64ece2c6`** | `results/final-single-fingerprint-pathstamp-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 스탬프 정규화 후 **194/194 일치**, 결합 2계층 = 최초 raw. 두 빌드 모두 `commit=ee3f9f1`.
- 3계층은 api dist에서 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r7g/dart`)을 포함하는 **58파일**을 `<BUILD_ROOT>`로 치환하고 스탬프 2토큰을 정규화(admin dist 경로 의존 0). 정규화 범위는 토큰뿐이며 가격·금액·권한·분기·fixture·단언은 치환하지 않았다(`notNormalized`).
- **계약 검사**(`manifest_contract_check_r6g.py` → R7-G 상수로 1,789줄·소스 1,491·schema r7g로 갱신): 네 결합 매니페스트 각각 1,789줄·212,602 B · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 1 · 경로 1,789 유일 · 전체 줄 바이트 오름차순 · 접두어 분포 `api-dist/ 194 · admin-dist/ 104 · 소스 1,491` · 구성 매니페스트 재조합 = 결합 매니페스트(first/final) · 트리에서 독립 재해시 = final 매니페스트 · 스탬프 정규화 = first raw · 경로+스탬프 정규화 독립 재구성 = 3계층 매니페스트 — **allPass true, errors []**.
- 변경 96파일의 파일별 sha256·bytes: `results/fingerprint-separation.json:changedSourceHashes`.

---

## 3. 전체 시험(DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할 (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` **215파일**을 연속 4분할(54/54/54/53), `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**.
- **합계 1,516 tests · 1,455 PASS · 59 FAIL · 2 SKIP** — 그룹별 302(283P/19F), 558(537P/19F/2S), 372(362P/10F), 284(273P/11F).
- R6-G 기준선 1,490/1,429/59/2 대비 정확히 R7 신규 시험 26건 추가(R7-A ZF 18 + R7-C HT 8). **실패 59건 이름 multiset R6-G 기준선과 diff 0 → 신규 실패 0, 해소 0**(`results/full-node-test-compare-vs-r6g.json`, `results/full-node-test-fail-names.txt`). 신규 시험 이름 26건 로그 존재·누락 0.
- **`--test-force-exit` 미사용 검증**: `check_force_exit_registry.py` → `ok: true`, `errors: []` — 그룹별 TAP 계획=파싱 수=# tests=summary 일치, 등록 시험 파일 수 215==215(meta 합==전체), 최상위 `await import(` 취약 93파일, 취약 파일 선언 시험 전부 로그 존재(누락 0). 결과 `results/force-exit-registry-check.json`.
- **투명 기록(OOM 재실행)**: 배치2에서 그룹 2+3을 동시 실행했을 때(4 GB RAM) `sanity-invariant-gate.test.mjs` 파일 프로세스가 95.6s 후 `SIGKILL`되어 파일 수준 1건 실패로 기록됐다. 그룹 3을 단독 재실행 → **284 tests · 273P · 11F · 0S · SIGKILL 0**로 R6-G와 동일 결과 확보. 최종 로그는 단독 재실행분이며, 실패 이름 diff·registry 검사는 이 최종 로그 기준이다.

### 3.2 지정 회귀 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 | 로그 |
|---|---:|---|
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
| `parse-golden-corpus.test.mjs` | **3/4** (exit 1) — R6-G 기준선과 동일한 기존 스냅샷 불일치 1건(불일치 88건 동일) | `logs/test-parse-golden-corpus.log` |
| `d03-r5c-history-restore.test.mjs` (R5-C 단위) | **11/11 PASS** | `logs/test-d03-r5c-history-restore.log` |
| `d03-r6c-history-trust.test.mjs` (R6-C 단위) | **14/14 PASS** | `logs/test-d03-r6c-history-trust.log` |
| `d03-r7c-history-attribution.test.mjs` (R7-C HT 단위) | **8/8 PASS** | `logs/test-d03-r7c-history-attribution.log` |

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R6-G 기준선(`downloads/d03-p2r6-g-final-integrated-20261229/results/golden63-post.json`) 대비 **changedDocs 0 · changedFields 0** (`results/golden63-r7g.json`, `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55455) 통합 검증

### 4.1 `DB54` 51파일 전체 (`results/db54-final/`)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** |

- 3배치로 나눠 단일 PG 세션(배치당 start→batch→`pg_ctl -m fast stop`)으로 실행: 17 + 22 + 12 = 51파일(배치 220.4s / 214.4s / 155.7s), `state.json` `timedOut` 0, exitCode ∈ {0,1}.
- **`--test-force-exit` 미사용에 따른 하네스 조치(투명 고지)**: R6-G와 동일하게 DB54 배치 러너(`r5g_pg.py`)에서 플래그를 쓰지 않고, `dist/app.mjs` 모듈 로드 시 만드는 60초 이상 장수명 타이머만 `unref()`하는 테스트 하네스 전용 preload(`scripts/r5g_timer_unref.mjs`)를 썼다. unref 기록 **70건**: `setTimeout 90000ms` 28 · `setInterval 600000ms` 28 · `setTimeout 약 600000ms` 14 — `logs/db54-timer-unref.jsonl`. 시험을 건너뛰지 않으며 제품 소스는 무수정.
- **EXT-R6-03 로그 보존 범위**: 배치 러너는 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(12파일) 서버 로그만 보존**한다. 그 로그에서 `57014` **0** · `deadlock` **0** · `ERROR` **0** · `FATAL` 1(pg_ctl fast stop의 정상 종료 `57P01`). 나머지 39파일은 51개 TAP 로그 전수에서 `57014`/`deadlock` 문자열 **0건**, `timedOut` 0으로 확인했으나 서버 로그 원문 증거는 없다.
- 비루프백 egress 차단 기록: DB54 로그 중 `*.egress.jsonl` 합계 **39건**(모두 `dart.fss.or.kr`·`finance.daum.net`·`m.stock.naver.com` 등 차단 — 실제 외부 연결 0).

### 4.2 `DB54` 실패 시그니처 vs R6-G (`results/db54-failure-signatures-vs-r6g.json`)

- 시그니처 정의: TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256(경로 토큰 정규화 + 날짜 토큰 `<DATE>` 치환) — R6-G 비교 스크립트와 동일 파서.

| 비교 (R7-G vs R6-G) | 신규 실패명 | 해소 | 동명·동일 시그니처(날짜정규화) | 동명·strict 동일 | 시그니처 변경 |
|---|---:|---:|---:|---:|---:|
| DB54 실패 52건 | **0** | 0 | **52 / 52** | 51 / 52 | **0** |

- strict 1건 차이는 `admin-events` 재처리 이력 CSV 다운로드 파일명의 날짜 토큰(`admin-events-2026-12-29.csv` → `admin-events-2026-12-30.csv`)뿐 — 작업이 자정을 넘겨 실행된 결과이며, 날짜 정규화 시 52/52가 R6-G와 동일하다.

### 4.3 R7-B FC·M05·W+W2·r6b·r3b·r2b·F6 (`results/*-post/`, `results/*-final/`)

| 시험 | 결과 | HTTP | egress | 증거 |
|---|---:|---:|---:|---|
| `r7b_fc_verify` (FC-01~16) | **16/16 · 65/65** | 60 | 0 | `results/fc-post/r7b-fc-verify.json` · `results/fc-final/` |
| `r7b_m05_verify` (M05-01~05) | **5/5 · 12/12** | 11 | 0 | `results/m05-post/r7b-m05-verify.json` · `results/m05-final/` |
| `r7b_verify_w` (W+W2, W2-17 포함) | **33/33 · 172/172** | 118 | 0 | `results/w-post/r5b-w.json` · `results/w-final/` |
| `r6b_verify` | **20/20 · 70/70** | 47 | 0 | `results/r6b-post/r6b-verify.json` · `results/r6b-final/` |
| `r3b_verify` | **22/22 · 104/104** | 56 | 0 | `results/r3b-verify/r3b-verify.json` · `results/r3b-final/` |
| `r2b_verify` | **26/26 · 111/111** | 40 | 0 | `results/r2b-verify/r2b-api.json` · `results/r2b-final/` |
| `F6` 3경로 | **51/51** (reports 17·pm-disclosure 17·pm-backfill 17) | 61 | 0 | `results/f6-post/f6.json` · `results/f6-final/` |

### 4.4 `H-01~14` · `R6C-01~04` · `RB-01~16` · `HT-01~08` · 롤백 호환

| 시험 | 결과 | HTTP | 증거 |
|---|---:|---:|---|
| `r5c_h_verify` (H-01~14) | **14/14 · 113/113** | 141 | `results/h-post/r5c-h.json` · `results/h-final/` |
| `r6c_verify` (R6C-01~04) | **4/4 · 34/34** | 39 | `results/r6c-post/r6c-verify.json` · `results/r6c-final/` |
| `r7c_rb_verify` (RB-01~16 + RB-09b) | **17/17** (`r7c-2` 가드 `fba2fbd8…`) | 0 | `results/rb-post/r7c-rb-post.json` · `results/rb-final/` |
| `r7c_ht_probe` (HT-01~08, 실 dist 모듈) | **8/8** | – | `results/ht-post/r7c-ht-post.json` · `results/ht-final/` |
| `r7c_rollback_legacy_verify` (롤백 호환 22검사) | **22/22** | 20 | `results/rollback/r7c-rollback-legacy.json` · `results/rollback-final/` |

- 롤백 호환 실측: 통합 트리(R7-C 포함)로 무DDL 봉투 v2 행을 실 DB에 저장 → **HEAD `2d06f523` 실 dist**(`dart-head`, 164파일·`index.mjs` 기동)와 **R4-G 실 dist**(`dart-r4g`, `cumulative-r4` `91e1613e…`, 192파일·`app.mjs`)를 실제로 띄워 오인·오염 재현 후, **r7c-2 가드**로 `check` rc 2 차단(direct 4·untrusted 1·legacy 1) → `downgrade` 기본 rc 3 차단 → `downgrade --allow-untrusted` rc 0(5행 치환·봉투 0) → `restore-backup` rc 0(원 봉투 정확 복원) → 재다운그레이드(`rollback-backup-3.json`, RB-05 덮어쓰기 금지) → HEAD/R4-G 재확인(봉투 오염 없음).
- 운영 롤백 시 필수: 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C 경계를 넘어 내려가면 안 되며, 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) 선행 → `--mode downgrade --backup <파일>`(새 경로, 기존 백업 덮어쓰기 거부) → 이전 코드 배포 → `--mode restore-backup` 절차를 반드시 따른다(R7-C 보고서 부록 B).

### 4.5 `F1` 7태그 — **76/76 PASS** · `unit-admin` **358/358**

| 시나리오 | 태그 | 결과 |
|---|---|---:|
| S1 최초 기동 후 첫 정정 | `f1-s1-startup-first` | **9/9** |
| S2 사전 초기화 완료 후 정정 | `f1-s2-preinit` | **11/11** |
| S3 초기화 함수 멱등성 | `f1-s3-idempotency` | **14/14** |
| S4 두 관리자 정정 동시 | `f1-s4-concurrency` | **15/15** |
| S5 초기화 실패 시 업무데이터 무변경 | `f1-s5-initfail` | **9/9** |
| S5b 기동 경로 초기화 실패 | `f1-s5b-startup-initfail` | **6/6** |
| S6 정정 트랜잭션 실패 원복 | `f1-s6-rollback` | **12/12** |
| **합계** | | **76/76 PASS** |
| `unit-admin` (dart-admin tsx 60파일) | `unit-admin-post` | **358/358 PASS** (0 fail·0 cancelled·0 skipped·0 todo) |

- 증거: `results/f1/f1-*/`(JSON·summary·server log), `logs/f1-*-run.log`.

---

## 5. Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55455)

| 시험 | 결과 | 비루프백 차단 | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r6b_admin_consistency_browser` (R6-B: 정합 숫자 200·모순 400 거부 화면) | **15/15** | 8 | 0 | 91.8s | `results/r6b-browser/` (PNG 3) |
| `r5g_history_browser` (R5-C/R7-C 회귀: 근거 배지·직접 스냅샷 복원·재복원 거부·레거시 비활성) | **25/25** | 4 | 0 | 92.3s | `results/browser-history/` (PNG 3) |
| `r6g_admin_identity_browser` (R5-B 회귀: 신원 병합·삭제·legacy 400+`allocationRowKey` 복구) | **20/20** | 12 | 0 | 92.1s | `results/identity-browser/` (PNG 4) |

- **대표 스크린샷 `/workspace/downloads/d03-r7g-admin-final.png`** = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`(정합 숫자 저장 후 조달 20.0억·투자 10.0억·50.0% 일치 화면) — sha256 `64a90928bf9837081aa559637ec07ca4806a1596efac96f777157c80c2152dad`.
- 브라우저 egress guard 차단(모두 `api.stock.naver.com:443` 등): R6-B 2 · history 1 · identity 3 (실제 외부 요청 0, Chromium 라우트 abort와 별도).

---

## 6. 변이 — 최종 단일 트리에서 전수 재실행 (신규 47건 = 19 + 14 + 14)

### 6.1 신규 47건 (`results/mutations-r7a/`, `results/mutations-r7b.json`, `results/mutations-r7c.json`)

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R7-A (`MUT-R7A-01~19`) | 19 | **19** | 0 | 0 | 전건 원복(소스 `git diff` 0줄) · 클린 재빌드 후 ZF 18/18 |
| R7-B (`R7B-MUT-01~14`) | 14 | **14** | 0 | 0 | 14/14 `restoreOk` · `sourceMatchesBaseline=true` · 최종 `r7b_verify` FC 16/16 · M05 5/5 |
| R7-C (`MUT-R7C-01~14`) | 14 | **14** | 0 | 0 | 14/14 `restoredShaMatches=true` · `allRestored=true` · 가드 sha `fba2fbd8…` · lib sha `6e97c5ea…` |
| **합계** | **47** | **47** | **0** | **0** | 전건 원복, 최종 트리 `git status` clean |

- R7-A 검출: 01 ZF-02 · 02 ZF-01·05 · 03 ZF-04 · 04 ZF-04 · 05 ZF-04 · 06 ZF-02 · 07 ZF-01·11 · 08 ZF-06·07 · 09 ZF-08 · 10 ZF-09·10 · 11 ZF-11 · 12 ZF-11 · 13 ZF-12 · 14 ZF-14 · 15 ZF-13 · 16 ZF-17 · 17 ZF-15·16·18 · 18 ZF-18 · 19 ZF-15·16·18. 앵커 19/19, 기대 케이스 전건 명중.
- R7-B 검출: 01 FC-01 · 02 FC-04 · 03 FC-03·13 · 04 FC-13 · 05 FC-14 · 06 FC-05·06 · 07 FC-07 · 08 FC-08 · 09 FC-15 · 10 FC-09·16 · 11 FC-16 · 12 FC-01·03·04·07·10·11·12·13·14·16 · 13 M05-01~04 · 14 M05-05. 앵커 14/14 `count==1`.
- R7-C 검출: 01 RB-05 · 02 RB-04 · 03 RB-09·10 · 04 RB-13 · 05 RB-11·14·16 · 06 RB-14 · 07~14 HT 단위시험 실패(변조 모듈 빌드 후 `d03-r7c-history-attribution.test.mjs` 실패·원복 뒤 재빌드·재통과). 앵커 14/14.
- 변이 스크립트 실행 로그: `logs/mut-r7a.log`, `logs/mut-r7b-batch1.log`, `logs/mut-r7b-batch2.log`, `logs/mut-r7c.log`, `logs/mut-build-*.log`. R7-B 변이는 배치 분할 실행(1~7, 8~14) 후 최종 재확인.

### 6.2 원복 뒤 지문·최종 sanity 확인

- 소스 `git diff` **0줄**, `rollback_guard.mjs` sha `fba2fbd8…` 동일 → api 클린 재빌드(01:45:46, `commit=ee3f9f1`, 194파일) · admin 재빌드(104) → raw final `85afbd6a…` · 스탬프 정규화 = first raw `66b7ffe8…` · 경로+스탬프 `c10c06d8…`.
- 클린 재빌드 dist로 최종 sanity 재실행(`results/final-sanity-summary.json`, `logs/final-*.log`, `logs/final-sanity-node.log`): **FC 16/16 · M05 5/5 · W+W2 33/33(172/172) · r6b 20/20(70/70) · r3b 22/22(104/104) · r2b 26/26(111/111) · H 14/14(113/113) · R6C 4/4(34/34) · RB 17/17 · 롤백 22/22 · F6 51/51 · HT 8/8 · 단위(ZF 18·ZE 18·ZC 18·R5-A 30·HT 8 등) 전건 PASS**.

### 6.3 기존 변이 미재실행 (투명 표기)

- 이번 R7-G에서 재실행한 변이는 **신규 47건(R7-A 19 + R7-B 14 + R7-C 14) 전부**뿐이다. 이전 라운드 변이(R5-D/R5-G/R6-A~C)는 각 라운드 실측을 승계하며 재실행하지 않았다.

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G30` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 통합 패치 적용 순서 | R6-G(94)+R7-A(5)+R7-B(3)+R7-C(2) 무충돌 · 겹침 0 · 변경 96 · 추적 1,491 · DDL 0 | PASS |
| G02 산출 패치 | delta 10 · cumulative 96 · clean apply diff -rq 0 | PASS |
| G03 tsc ×4 | 루트 build + 루트/api/admin noEmit exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 194/104 · commit ee3f9f1 | PASS |
| G05 지문 4값 + 계약 | first `66b7ffe8…` · final `85afbd6a…` · 스탬프=first · 경로+스탬프 `c10c06d8…` · 1,789줄 · allPass true | PASS |
| G06 전체 node --test + force-exit registry | 1,516 · 1,455P · 59F · 2S · 실패 이름 diff 0 · registry ok(215=215, 누락 0) · 플래그 미사용 | PASS |
| G07 골든63 | changedDocs 0 · changedFields 0 | PASS |
| G08 R7-A 회귀 — ZF-01~18 | 18/18 | PASS |
| G09 R7-A 회귀 — ZE 18 · ZC 18 · R5-A 30 | 전건 PASS | PASS |
| G10 지정 회귀 확장 | ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 14 diff 0 · parse-golden-corpus 3/4(기존) | PASS |
| G11 DB54 51파일 | 372 · 319P · 52F · 1S · dart-template 72/72 · 57014 0 · deadlock 0 · timedOut 0 · timer unref 70건 · egress 39 | PASS |
| G12 DB54 실패 시그니처 vs R6-G | 신규 0 · 해소 0 · 날짜정규화 동일 52/52 · strict 51/52(CSV 파일명 날짜 토큰) | PASS |
| G13 R7-B FC-01~16 | 16/16 · 65/65 | PASS |
| G14 R7-B M05-01~05 | 5/5 · 12/12 | PASS |
| G15 R7-B W+W2 | 33/33 · 172/172 (W2-17 포함) | PASS |
| G16 R6-B r6b_verify | 20/20 · 70/70 | PASS |
| G17 r3b_verify · r2b_verify | 22/22 · 104/104 · 26/26 · 111/111 | PASS |
| G18 F6 | 51/51 (17/17/17) | PASS |
| G19 F1 | 76/76 (9·11·14·15·9·6·12) | PASS |
| G20 unit-admin | 358/358 | PASS |
| G21 H-01~14 · R6C-01~04 | 14/14·113/113 · 4/4·34/34 | PASS |
| G22 R7-C RB-01~16(+09b) | 17/17 (r7c-2 가드) | PASS |
| G23 R7-C HT-01~08 | 프로브 8/8 · 단위시험 8/8 | PASS |
| G24 롤백 호환 가드 통합 실행 | 22/22 (HEAD·R4-G 실 dist·실 PG) | PASS |
| G25 Chromium 관리자 종단 | R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 대표 PNG | PASS |
| G26 신규 변이 47건 전수 | R7-A 19 + R7-B 14 + R7-C 14 = 47/47 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복 | PASS |
| G27 원복 뒤 최종 클린 재빌드·재검증 | clean rebuild rc 0 · stamp-norm=first raw · 최종 sanity 전건 PASS | PASS |
| G28 경계·정리·체크섬 | repo 무변경 · 동결 4폴더 OK · 입력 sha 일치 · PG stop · 55455 FREE · tmp 삭제 · SHA256SUMS 전건 OK | PASS |
| G29 EXT-R6-02 제품 기준선 vs 격리 후보 분리 | `patch-verification.json`에 `productRepo`와 `isolatedCandidate` 분리 · boundary-check 일치 | PASS |
| G30 EXT-R6-03 · M03/M04 | DB54 로그 보존 범위 명시 · 시각 순서·임시 공간 최대 사용량 기록 | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-accounting-pre-cleanup.json`, `results/cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `SHA256SUMS.txt` 보유 4개 폴더(R6-G 466 · R7-A 69 · R7-B 439 · R7-C 243) 전수 `sha256sum -c` → rc 0, FAILED 0. 입력 패치 5종 + `cumulative-r4` sha256 브리프/기준 값과 일치(`results/boundary-check.json`).
- **EXT-R6-02 분리 기록**: `results/patch-verification.json` — `productRepo.head 2d06f523… / tree 95eee996…` vs `isolatedCandidate.commit ee3f9f18… / tree db928b77…`(격리 트리, 작업 후 삭제). `boundary-check.json` 값과 100% 일치.
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node 시험/HTTP preload egress guard(비루프백 차단), Chromium 비루프백 요청 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전 실측, M03/M04)**: 임시 루트 총 **2,157,329,789 B(2.009 GiB)** — dart 674,240,781 · dart-r4g 636,923,581 · dart-head 604,536,801 · pgdata 108,803,497 · pgsetup 104,464,161 · results 16,875,873 · run 8,117,586 · scripts 1,471,214 · f1out 987,385 · logs 679,322 · mutations 164K.
- **시각 순서**: 작업 시작 01:04:14 → 최초 api 빌드 01:08:55 → 최종 클린 재빌드 01:45:46 → 지문 생성 01:46:31 → 경계 확인 01:50:20 → 자원 실측 01:51:04 → patch-verification 01:51:47 → **임시 폴더 삭제·정리 완료 01:52:44** → `FINAL-GATE-MATRIX.json` 생성 01:53:51.
- **정리**: PG는 배치·러너 종료 시마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55455 FREE**(55501/55502/55601/55602도 FREE) · `/workspace/.tmp/d03_r7g` **삭제 완료**(잔여 0, `results/cleanup.json`).

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```text
downloads/d03-p2r7-g-final-integrated-20261230/
  00-R7G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G30, allPass true)
  r7-delta-from-r6g.patch                 (10파일, 182,268 B, 4bd4c8c6…)
  cumulative-r7-from-head.patch           (96파일, 1,934,003 B, 3a77e843…)
  results/
    patch-verification.json (productRepo vs isolatedCandidate 분리) · boundary-check.json · cleanup.json
    resource-accounting-pre-cleanup.json · resource-samples.jsonl · final-sanity-summary.json
    fingerprint-separation.json · manifest-contract-check.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-compare-vs-r6g.json · full-node-test-fail-names.txt · force-exit-registry-check.json
    designated-regressions.json · golden63-r7g.json · golden63-compare.json
    db54-final/ (state.json · 51 TAP 로그 · postgres-server.log(최종 배치분) · last-run.json) · db54-failure-signatures-vs-r6g.json
    fc-post/ · fc-final/ · m05-post/ · m05-final/ · w-post/ · w-final/ · r6b-post/ · r6b-final/ · r3b-verify/ · r3b-final/ · r2b-verify/ · r2b-final/ · f6-post/ · f6-final/ · h-post/ · h-final/ · r6c-post/ · r6c-final/ · rb-post/ · rb-final/ · ht-post/ · ht-final/ · rollback/ · rollback-final/
    f1/ (f1-s1…s6·s5b·unit-admin-post·resource-samples.jsonl)
    r6b-browser/ (PNG 3) · browser-history/ (PNG 3) · identity-browser/ (PNG 4)
    mutations-r7a/ (mutations-r7a-0-18.json + MUT-R7A-01..19.log) · mutations-r7b/ (rec-R7B-MUT-01..14·baseline·final-restored·mutations-r7b.json) · mutations-r7b.json · mutations-r7c.json · mut-R7B-MUT-*/ · mut-MUT-R7C-*/ · mut-r7b-baseline-*/ · mut-r7b-final-restored-*/
  logs/
    tsc-root-build/root/api/admin · build-api(-final) · build-admin(-final) · build-dart-head · build-dart-r4g · setup_pg · pg_init
    apply-check-{r6g,r7a,r7b,r7c}.log · delta-diff.txt · cum-diff.txt · r7*-files.txt · final-changed-files.txt
    fp-first.json · fp-final.json · fp-separation.out · manifest-contract.out
    full-node-test-group_00..03(.log/.meta.txt) · full-node-test-batch1/2-g*.out
    test-*.log · final-sanity-node.log · final-*-run.log · ht-final.log
    fc-post-run · m05-post-run · w-post-run · r6b-post-run · r3b-run · r2b-run · f6-post-run · h-post-run · r6c-run · rb-post-run · rollback-run · r6b-browser-run · browser-history-run · identity-browser-run
    f1-*-run.log · db54-batch1..3.log · db54-chunk1..3.txt · db54-timer-unref.jsonl
    mut-r7a.log · mut-r7b-batch1/2.log · mut-r7c.log · mut-build-*.log
  scripts/
    (R6-G 스크립트 기반 + R7 트랙 스크립트 오버레이 — 경로·포트 55455·role r7g_test 치환)
    r5g_pg.py · r6b_pg.py · r6b_run.py · r6b_f1_pg.py · r7c_iso_runner.py · r7c_iso_pg.py · r5g_timer_unref.mjs · run_full_tests.sh · run_f1_all_r6b.sh · run_tsx_test.py
    r7b_fc_verify.mjs · r7b_m05_verify.mjs · r7b_verify_w.mjs · run_r7b_mutations.py · run_r7a_mutations.py
    rollback_guard.mjs (r7c-2, fba2fbd8…) · r7c_rb_verify.mjs · r7c_ht_probe.mjs · r7c_rollback_legacy_verify.mjs · run_r7c_mutations.py
    r6b_verify.mjs · r3b_verify.mjs · r2b_verify.mjs · f6_verify.mjs · r5c_h_verify.mjs · r6c_verify.mjs · serve_tree.mjs · f1/
    r6b_admin_consistency_browser.mjs · r5g_history_browser.mjs · r6g_admin_identity_browser.mjs
    fp_util.py · fp_separation_r6g.py(R7-G 상수 패치) · manifest_contract_check_r6g.py(1,789줄·소스 1,491 패치) · golden63_hashes.mjs · check_force_exit_registry.py · db54_signature_compare_vs_r6g.py · run_designated_r7g.py · db54-files.txt
    r7g_harness/ (setup·패치 생성·빌드·비교·경계·게이트 매트릭스 생성 스크립트)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r7g-admin-final.png          (대표 스크린샷 — 결과 폴더 밖, 64a90928…)
```

---

## 10. 한계·잔여·특기사항 (투명 고지)

1. **전체 `node --test` 배치2 OOM 재실행** — 그룹 2+3 동시 실행 중 `sanity-invariant-gate` 파일 SIGKILL(95.6s). 그룹 3 단독 재실행(284/273P/11F, SIGKILL 0) 결과를 최종 채택했으며, 실패 59건 multiset diff 0·registry 검사는 이 로그 기준이다. 그룹 0+1 동시 실행은 영향 없었다.
2. **DB54 서버 로그 보존 범위(EXT-R6-03)** — 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 최종 배치(12파일) 로그만 보존. 보존 로그에서 57014 0·deadlock 0·ERROR 0·FATAL 1(정상 종료 57P01). 나머지 39파일은 TAP 로그 전수에서 57014/deadlock 0·timedOut 0 확인(서버 로그 원문 증거 없음).
3. **DB54 실패 시그니처 strict 51/52** — 1건은 CSV 다운로드 파일명의 날짜 토큰(자정 경과). 날짜 정규화 52/52로 R6-G와 동일.
4. **기존 상태 승계** — 전체 59 FAIL·DB54 52 FAIL·parse-golden-corpus 3/4(불일치 88건)는 R6-G와 동일하며 변경하지 않았다.
5. **기존 변이 미재실행** — 이번 라운드 실행분은 신규 47건(R7-A 19 + R7-B 14 + R7-C 14) 전부뿐이다.
6. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r7g/dart`)를 포함한다. 기록값은 해당 루트 빌드 기준이며, 권위 값은 2계층 스탬프 정규화 = 최초 raw(`66b7ffe8…`), 3계층 경로+스탬프 정규화 = `c10c06d8…`(contract allPass true)다. 다른 루트로의 교차 재현은 하지 않았다.
7. **스크립트 사본 조정** — R6-G 산출 스크립트를 경로(`/workspace/.tmp/d03_r7g`)·포트(`55455`)·role/db(`r7g_test`)로 치환해 사용했고, `fp_separation_r6g.py`의 태그 참조(p0→r7c)·태그 설명, `manifest_contract_check_r6g.py`의 기대 줄 수(1,787→1,789)·소스 수(1,489→1,491)·schema를 R7-G 기준으로 갱신했다. `r6b_run.py`는 R7C/R7B/R6C 환경변수(`R7C_GUARD` 등)를 전달하도록 1곳 확장했다. 제품 코드·제품 시험 파일은 무수정.
8. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·게시·업로드는 완료 보고 후 별도 단계다.
