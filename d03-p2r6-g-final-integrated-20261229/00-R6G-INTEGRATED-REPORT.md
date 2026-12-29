# 🧩 D-03 P2-R6-G — 최종 단일 지문 통합 검증 보고서 (R6-A + R6-B + R6-C, R5-G 기준선)

- 작성: 2026-12-29 (Asia/Seoul) · D-03 P2-R6-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r5-from-head.patch`(`9dd8e96f…`, 91파일) 위에 **R6-A(12파일) → R6-B(3파일) → R6-C(2파일)** 를 격리 트리 `/workspace/.tmp/d03_r6g/dart`에 무충돌 통합 → 단일 최종 트리에서 정적·빌드·3단계 결합 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55452`)·Chromium·신규 변이 37건 전수 → `FINAL-GATE-MATRIX.json`(G01~G26)
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - R5-G 누적 `cumulative-r5-from-head.patch` — 91파일, 1,704,874 B, `9dd8e96f9036fa3979b02489882457c6bfa530fc3e8685967ee6b8f17c011158`
  - R6-A `r6a-from-r5g.patch` — 12파일, 104,975 B, `ab18a70a963fc386db7301d83e45dcdcf4d4704a7b77fb3c7ef5935eb0006cfb`
  - R6-B `r6b-from-r5g.patch` — 3파일, 29,465 B, `cfc051d0d22c77f08641f1ff01810dea1aef267f08b40feab799c7f2af1b31a0`
  - R6-C `r6c-from-r5g.patch` — 2파일, 42,818 B, `58ed5426cacbfcc2f4e64aed2a9d39bd2374a09065ce6aba3db035e2a02073ea`
- 산출물: `/workspace/downloads/d03-p2r6-g-final-integrated-20261229/`(자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r6g-admin-final.png`
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55452`**, role/db `r6g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r6g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r5g`(91파일) → `r6a`(12) → `r6b`(3) → `r6c`(2). 전 단계 `git apply --check` rc 0. **R6 3패치 파일 겹침 0**(R6-A 12 · R6-B 3 · R6-C 2 = 17파일 고유). 추적 **1,489파일**, HEAD 대비 변경 **94파일**, DDL/SQL 변경 **0** |
| 산출 패치 | **`r6-delta-from-r5g.patch`** 17파일 · 177,258 B · `1f737af237a24c99e94ab9262c44fa634847bff62529676041afe2a082a31815` · **`cumulative-r6-from-head.patch`** 94파일 · 1,823,880 B · `0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb`. 깨끗한 HEAD에 cumulative 적용 → `diff -rq` **0줄** · 깨끗한 R5-G에 delta 적용 → `diff -rq` **0줄** |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일**(commit `43facb3`) · admin `vite build` exit 0 **104파일** |
| 결합 지문 3단계 | 1,787파일(소스 1,489 + api dist 194 + admin dist 104). **raw first** `c34d6732…` · **raw final(클린 재빌드)** `059b2c6e…` · **스탬프 정규화** `c34d6732…`(= first raw) · **경로+스탬프 정규화** `4cfb88ee…`(경로 의존 api dist 58파일, admin 0) · `manifest-contract-check.json` **allPass true** |
| 전체 `node --test` | 2그룹씩 2배치(213파일) 합계 **1,490 tests · 1,429 PASS · 59 FAIL · 2 SKIP** (= R5-G 1,458 + R6-A ZE 18 + R6-C 단위 14). 실패 59건 이름 multiset R5-G와 **diff 0**(신규 0·해소 0). **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(등록 213=213, 선언 시험 누락 0) |
| 지정 회귀(R6-A) | **ZE-01~18 18/18** · **R5-A 30/30** · **ZC 18/18**(ZC-07 두 번째 단언 계약 갱신 반영) · **ZB/FB 22/22** · **ZA 10/10** · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14 단언 diff 0) · parse-golden-corpus 3/4(기존 실패 1건 동일) · **골든63 changedDocs 0 · changedFields 0** |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 실패 이름 multiset R5-G와 **diff 0** · 시그니처 **52/52 동일**(strict 52·날짜정규화 52) · `57014` 0 · `deadlock` 0 · `timedOut` 0 · 하네스 타이머 `unref` 70건(투명 기록) |
| R6-B 회귀 | **r6b_verify 20/20**(70/70 단언 · HTTP 47) · **r6b_verify_w 32/32**(157/157 · HTTP 106, W2-12 픽스처 갱신 투명) · **r3b 22/22**(104/104) · **r2b 26/26**(111/111) · **F6 51/51**(reports 17·pm-disclosure 17·pm-backfill 17) · **F1 76/76**(S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12, deadlock 0) · **unit-admin 358/358** |
| R6-C 회귀 | **H-01~14 14/14 · 113/113**(HTTP 141, egress 0) · **R5-C+R6-C 단위 25/25**(11+14) · **R6C-01~04 4/4 · 34/34**(HTTP 39) · **롤백 호환 가드 통합 실행 `r6c_rollback_verify` 22/22**(HEAD·R4-G 실 dist·실 PG, `rollback_guard.mjs` check/downgrade/restore-backup 왕복) |
| Chromium 관리자 종단 | **R6-B 15/15**(console 0 · 비루프백 8차단 · PNG 3) · **R6-C/R5-C 이력 25/25**(console 0 · 4차단 · PNG 3) · **R5-B identity 20/20**(③ 픽스처 갱신 · console 0 · 12차단 · PNG 4, 추가 회귀) · 대표 `d03-r6g-admin-final.png` |
| 변이(전수 재실행) | **R6-A 15/15 + R6-B 10/10 + R6-C 12/12 = 37/37 KILLED · SURVIVED 0 · NOT_APPLIED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 clean·정규화 dist 기준선 일치) · 원복 뒤 최종 클린 재빌드 raw `059b2c6e…` · 스탬프 정규화 = first raw `c34d6732…` |
| 기존 변이 | R5-G 매트릭스의 RERUN_REQUIRED **122건은 이번 라운드 미재실행**(R5-D/R5-G 실측 승계) — §6.3 투명 기재 |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 4폴더(R5-G·R6-A·R6-B·R6-C) `sha256sum -c` FAILED 0 · 입력 패치 5종 sha 일치 · PG 종료 · **포트 55452 FREE** · `/workspace/.tmp/d03_r6g` 삭제 완료(잔여 0) |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r6g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `6859c81` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r5g` | `192c389` | `cumulative-r5-from-head.patch` (`9dd8e96f…`) | 91 |
| 2 | `r6a` | `bb8e66a` | `r6a-from-r5g.patch` (`ab18a70a…`) | 12 |
| 3 | `r6b` | `13022ea` | `r6b-from-r5g.patch` (`cfc051d0…`) | 3 |
| 4 | `r6c` | `43facb3` | `r6c-from-r5g.patch` (`58ed5426…`) | 2 |

- 전 단계 `git apply --check` rc 0. R6 3패치 파일 집합 교집합 **0**(R6-A `parse/*` 9 + `financial-fact-identity.ts`(신규) + ZE 시험(신규) + `d03-r4a-attribution-zc.test.mjs`; R6-B `routes/admin/{shared,reports,power-map}.ts`; R6-C `lib/correction-history-snapshot.ts` + `d03-r6c-history-trust.test.mjs`(신규)).
- HEAD 대비 변경 **94파일** = R5-G 91 ∪ R6 17(R6 17파일 중 14파일은 R5-G가 이미 변경했던 파일, 3파일은 신규: `financial-fact-identity.ts`, `d03-r6a-finance-identity-ze.test.mjs`, `d03-r6c-history-trust.test.mjs`). R5-G 대비 삭제 0. 최종 추적 **1,489**. DDL·SQL 마이그레이션 변경 **0**. 상세 `results/patch-verification.json`.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r6-delta-from-r5g.patch`** | R5-G → 최종 R6-G | **17** | 177,258 | **`1f737af237a24c99e94ab9262c44fa634847bff62529676041afe2a082a31815`** | 깨끗한 R5-G(HEAD archive + cumulative-r5)에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |
| **`cumulative-r6-from-head.patch`** | HEAD `2d06f523` → 최종 R6-G | **94** | 1,823,880 | **`0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |

- delta 바이트(177,258) = R6-A 104,975 + R6-B 29,465 + R6-C 42,818 의 정확한 합과 같다(패치 간 겹침 훅 없음).

---

## 2. 정적·빌드·지문 3단계

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build | `node ./build.mjs` | exit 0, dist **194**파일. 최초 `version=20261229-2223 commit=43facb3 buildTime=2026-12-29T22:23:37+09:00` → 변이·원복 후 클린 재빌드 `20261229-2253 …22:53:58+09:00` | `logs/build-api.log`, `logs/build-api-final.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일(최초=최종 sha 동일) | `logs/build-admin.log`, `logs/build-admin-final.log` |

- api dist 194파일 = R5-G와 동일 개수(R6-A의 신규 `financial-fact-identity.ts`는 기존 엔트리 번들에 포함, R6-C는 R5-C가 노출한 `correction-history-snapshot.mjs` 그대로).

### 2.2 3단계 결합 단일 지문 (`results/fingerprint-separation.json`, `manifest-contract-check.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,489 | **`a00f3647600869583600429eeedee440e51293db69f2ac754faac98a8e7de9fd`** (최초=최종) | `results/source-files-{first,final}.sha256` |
| api dist 최초 빌드 raw | 194 | `bfdcdff9b451e64b1f34f3836ca229e525be2c10cbd43ba29d873bb7a20bc7df` | `results/api-dist-files-first.sha256` |
| api dist 클린 재빌드 raw | 194 | `02c9023970910770a2bb4d7813bc45b3de58774968750079414d2611af37c920` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a` (= 최초=최종) | `results/admin-dist-files-final.sha256` |
| **결합 1계층 — raw 최초 빌드** | 1,787 | **`c34d67321d3341e68d70df37d822c8a7a78adfe5367c33af7ac31877c20ae0cc`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 1계층 — raw 클린 재빌드** | 1,787 | **`059b2c6efbd279cb82a6d8a64298e8b8033894d5630f11b32c6a6eca592f6869`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 2계층 — 스탬프 정규화** | 1,787 | **`c34d6732…`** (= 최초 raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **결합 3계층 — 경로+스탬프 정규화** | 1,787 | **`4cfb88ee9e1ff3b6f839aceb3f59d174fb2e29e9ee7355a9ae2f7a0da0163f85`** | `results/final-single-fingerprint-pathstamp-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 스탬프 정규화 후 **194/194 일치**, 결합 2계층 = 최초 raw. 두 빌드 모두 `commit=43facb3`.
- 3계층은 api dist에서 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r6g/dart`)을 포함하는 **58파일**을 `<BUILD_ROOT>`로 치환하고 스탬프 2토큰을 정규화(admin dist 경로 의존 0). 정규화 범위는 토큰뿐이며 가격·금액·권한·분기·fixture·단언은 치환하지 않았다(`notNormalized`).
- **계약 검사**(`manifest_contract_check_r6g.py`): 네 결합 매니페스트 각각 1,787줄·212,344 B · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 1 · 경로 1,787 유일 · 전체 줄 바이트 오름차순 · 접두어 분포 `api-dist/ 194 · admin-dist/ 104 · 소스 1,489` · 구성 매니페스트 재조합 = 결합 매니페스트(first/final) · 트리에서 독립 재해시 = final 매니페스트 · 스탬프 정규화 = first raw · 경로+스탬프 정규화 독립 재구성 = 3계층 매니페스트 — **allPass true, errors []**.
- 변경 94파일의 파일별 sha256·bytes: `results/fingerprint-separation.json:changedSourceHashes`.

---

## 3. 전체 시험(DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할, **2그룹씩 2배치** (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` **213파일**을 연속 4분할(54/53/53/53), `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**. 메모리 안전을 위해 배치1(그룹 0·1 동시) → 배치2(그룹 2·3 동시)로 실행.
- **합계 1,490 tests · 1,429 PASS · 59 FAIL · 2 SKIP** — 그룹별 302(283P/19F), 536(515P/19F/2S), 368(358P/10F), 284(273P/11F).
- R5-G 기준선 1,458/1,397/59/2 대비 정확히 R6 신규 시험 32건 추가(R6-A ZE 18 + R6-C 단위 14). **실패 59건 이름 multiset R5-G 기준선과 diff 0 → 신규 실패 0, 해소 0**(`results/full-node-test-fail-names.txt`).
- **`--test-force-exit` 미사용 검증**: `check_force_exit_registry.py` → `ok: true`, `errors: []` — 그룹별 TAP 계획=파싱 수=# tests=summary 일치, 등록 시험 파일 수 213==213(meta 합==전체), 최상위 `await import(` 취약 93파일, 취약 파일 선언 시험 전부 로그 존재(누락 0). 결과 `results/force-exit-registry-check.json`.

### 3.2 지정 회귀 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r6a-finance-identity-ze.test.mjs` (ZE-01~18) | **18/18 PASS** | `logs/test-d03-r6a-finance-identity-ze.log` |
| `d03-r5a-financial-cell-authority.test.mjs` (ZD/PA/R4-04/C1C2) | **30/30 PASS** | `logs/test-d03-r5a-financial-cell-authority.log` |
| `d03-r4a-attribution-zc.test.mjs` (ZC-01~18) | **18/18 PASS** (ZC-07 두 번째 단언 계약 갱신 반영, §10.1) | `logs/test-d03-r4a-attribution-zc.log` |
| `d03-r3a-attribution-fallback.test.mjs` (ZB-01~16 + FB-01~06) | **22/22 PASS** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution.test.mjs` (ZA-01~10) | **10/10 PASS** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression.test.mjs` (P2-A) | **18/18 PASS** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict.test.mjs` (PX-01~04) | **4/4 PASS** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence.test.mjs` (P2-C) | **36/36 PASS** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes.test.mjs` (P1-D) | **14/14 PASS** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic.test.mjs` (R1-B) | **6/6 PASS** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden.test.mjs` (렌더 골든) | **1/1 · 14 단언 · diff 0** | `logs/test-dart-golden.log` |
| `parser-root-cause.test.mjs` | **17/17 PASS** | `logs/test-parser-root-cause.log` |
| `parse-golden-corpus.test.mjs` | **3/4** (exit 1) — R5-G 기준선과 동일한 기존 스냅샷 불일치 1건(신규 실패 아님) | `logs/test-parse-golden-corpus.log` |
| `d03-r5c-history-restore.test.mjs` (R5-C 단위) | **11/11 PASS** | `logs/test-d03-r5c-history-restore.log` |
| `d03-r6c-history-trust.test.mjs` (R6-C 단위) | **14/14 PASS** | `logs/test-d03-r6c-history-trust.log` |

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R5-G 기준선(`downloads/d03-p2r5-g-final-integrated-20261229/results/golden63-post.json`) 대비 **changedDocs 0 · changedFields 0** (`results/golden63-compare.json`, `logs/golden63.log`).

---

## 4. 실 PG18.7(127.0.0.1:55452) 통합 검증

### 4.1 `DB54` 51파일 전체 (`results/db54-final/`)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** |

- 3배치로 나눠 단일 PG 세션(배치당 start→batch→`pg_ctl -m fast stop`)으로 실행: 17 + 22 + 12 = 51파일, `state.json` `timedOut` 0, exitCode ∈ {0,1}.
- **`--test-force-exit` 미사용에 따른 하네스 조치(투명 고지)**: R5-G와 동일하게 DB54 배치 러너에서 플래그를 쓰지 않고, `dist/app.mjs` 모듈 로드 시 만드는 60초 이상 장수명 타이머만 `unref()`하는 테스트 하네스 전용 preload(`scripts/r5g_timer_unref.mjs`)를 썼다. unref 기록 **70건**: `setTimeout 90000ms` 28 · `setInterval 600000ms` 28 · `setTimeout 약 600000ms` 14 — `logs/db54-timer-unref.jsonl`. 시험을 건너뛰지 않으며 제품 소스는 무수정.
- **57014 · deadlock**: 보존된 서버 로그는 최종 배치(12파일)의 `postgres-server.log` 1개 — `57014` **0** · `deadlock` **0** · `ERROR` **0** · `FATAL` 1(pg_ctl fast stop의 정상 종료). 51개 TAP 로그 전체에서도 `57014`/`deadlock` 문자열 **0건**, `timedOut` 0.
- 비루프백 egress 차단 기록: DB54 로그 중 `*.egress.jsonl` 합계 **39건**(모두 `api.stock.naver.com:443` 차단 — 실제 외부 연결 0).

### 4.2 `DB54` 실패 시그니처 vs R5-G (`results/db54-failure-signatures-vs-r5g.json`)

- 시그니처 정의: TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256(경로 토큰 정규화 + 날짜 토큰 `<DATE>` 치환) — R5-G 비교 스크립트와 동일 파서.

| 비교 (R6-G vs R5-G) | 신규 실패명 | 해소 | 동명·동일 시그니처 | 동명·시그니처 변경 | strict 동일 |
|---|---:|---:|---:|---:|---:|
| DB54 실패 52건 | **0** | 0 | **52 / 52** | **0** | **52 / 52** |

- R5-G 보고서에서 R4-G 대비 변경 1건으로 기록됐던 `admin-power-map-api` 「세력지도 대량 응답은…」 비결정 모드도 이번 R6-G에서는 R5-G와 **동일 모드·동일 시그니처**로 관측됐다. 52건 전건 R5-G와 같은 이름·같은 시그니처(신규 0·해소 0).

### 4.3 `W + W2` — **32/32 · 157/157** (`results/w-post/r5b-w.json`)

- 실 PG18.7 + 실 HTTP(`dist/app.mjs`) `r6b_verify_w.mjs`: `W-01~16` **16/16** · `W2-01~12` **12/12** · `W2-13~16` **4/4** · HTTP 106콜 · egress 0 · 2.0s.
- **W2-12 픽스처 갱신(브리프 투명 기재)**: R6-B `EXT-R5-09` 금융 정합 가드 도입으로 R5-B 원안의 W2-12 픽스처(**조달 2,000,000,000원**에 기존 이름 행 2,000,000,000원(100%) + 신규 ROW-NEW-1 3,000,000,000원(100%) → 개별 3e9 > 조달 2e9·합산 5e9 > 2e9 모순)은 이제 400 `FINANCIAL_CONSISTENCY_CONFLICT` 로 거절된다. 신원 복구(레거시 400 → 명시 키 200) 의미를 유지하도록 **금액만 정합 숫자**(기존 1,000,000,000원(50%) + 신규 1,000,000,000원(50%) = 합산 2,000,000,000원 = 조달)로 `r6b_verify_w.mjs` 사본에서 갱신했다. 단언 수 157 유지, 제품·시험 파일 무수정.

### 4.4 `H-01~14` — **14/14 · 113/113** (`results/h-post/r5c-h.json`)

- HTTP 141콜 · egress 0 · 2.0s. R5-C의 정정 이력 스냅샷·복원 범위 계약(레거시 409 `RESTORE_SNAPSHOT_UNVERIFIED`·원천 불일치 409·ID 형상 400 `INVALID_RESTORE_CORRECTION_ID`·없는 ID 404·no-change 400 등)이 R6-C 봉투 씰 변경과 무관하게 전건 성립.

### 4.5 R6-B `r6b_verify` — **20/20 · 70/70** (`results/r6b-post/r6b-verify.json`)

- `EXT-R5-08`(저장 원본 비배열 손상 형상 구분: `recipientDetails`·`amountCandidates`·일반 배열 키 → 400 `STORED_ARRAY_SHAPE_CONFLICT`, 손상 원본 보존) · `EXT-R5-09`(관리자 정정 후 금융 정합성: 개별·합산 투자액 > 조달액, 명시 ratio > 100 거부, `acknowledgeFinancialConflict` 명시 확인 저장 · 충돌 메타 보존 · 해소된 모순 표지 제거 · 선재 모순 경계) — HTTP 47콜 · egress 0 · 2.0s.

### 4.6 `r3b_verify` · `r2b_verify`

| 시험 | 결과 | HTTP | egress | 증거 |
|---|---:|---:|---:|---|
| `r3b_verify` | **22/22 · 104/104** | 56 | 0 | `results/r3b-verify/r3b-verify.json` |
| `r2b_verify` | **26/26 · 111/111** | 40 | 0 | `results/r2b-verify/r2b-api.json` |

### 4.7 `F6` 3경로 — **51/51 PASS** (`results/f6-post/f6.json`)

- reports 17 · pm-disclosure 17 · pm-backfill 17, HTTP 61콜, egress 0, 3.9s.

### 4.8 `F1` 7태그 — **76/76 PASS** · `unit-admin` **358/358**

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
| `unit-admin` (dart-admin tsx 60파일) | `unit-admin-post` | **358/358 PASS** | – |

- 증거: `results/f1/` (각 태그 JSON·summary·server log), `logs/f1-*-run.log`.

### 4.9 R6-C `EXT-R5-11~13` HTTP/DB 실측 — **R6C-01~04 4/4 · 34/34** (`results/r6c/r6c-verify.json`)

- HTTP 39콜 · egress 0 · 1.4s. 연산-대상 링크 모순 4건(자기·미래 참조 RESTORE, EDIT+대상 ID, RESTORE 대상 누락) 409 `RESTORE_SNAPSHOT_UNVERIFIED`; 레거시 동형 초안(씰 없음)·변조 5건 409 격리; 정본/보강 원천별 `afterStored` 분리 보존·동반 사본 독립 보강 필드 보존·원천 불일치 409 `RESTORE_SOURCE_MISMATCH` — R6-C 단독 실측과 동일 결과.

### 4.10 롤백 호환성 실측 + `rollback_guard.mjs` 통합 실행 — **22/22 PASS** (`results/rollback/r6c-rollback.json`)

- 통합 트리(R6-C 포함)로 무DDL 봉투 v2 행을 실 DB에 저장 → **HEAD `2d06f523` 실 dist**(`/workspace/.tmp/d03_r6g/dart-head`, dist 164파일·`index.mjs` 기동)와 **R4-G 실 dist**(`/workspace/.tmp/d03_r6g/dart-r4g`, `cumulative-r4` 91e1613e…, dist 192파일·`app.mjs`)를 실제로 띄워 실측:
  - HEAD: GET 이력이 봉투를 그대로 노출, 구 UI 복구 POST 200 후 정본·사본이 봉투로 오염(이력 2→3) — 위험 재현.
  - R4-G: `submittedDraft`·`correctedExtracted` 봉투 오인, `afterStoredBasis` 추정값 회귀, 이력#1 복원 시 추정 150억 저장(직접 스냅샷 S1 100억 아님) — EXT-R4-10 회귀 재현.
  - 가드 왕복: `check` rc 2 차단(direct 4·untrusted 1·legacy 1) → `downgrade` 기본 rc 3 차단 → `downgrade --allow-untrusted` rc 0(5행 치환·봉투 0·아카이브 sha256 기록) → `restore-backup` rc 0(원 봉투 정확 복원) → 재다운그레이드 → HEAD/R4-G 재확인(평문 초안, 봉투 오염 없음).
- HTTP 20콜 · egress 0 · 4.6s. 사용 포트: PG 55452 + HEAD/R4-G HTTP 55501/55502(loopback, 종료 후 FREE 확인).
- **운영 롤백 시 필수**: 봉투 v2 행이 남아 있는 동안 R5-C/R6-C 경계를 넘어 내려가면 안 되며, 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) 선행 → `--mode downgrade --backup <파일>` → 이전 코드 배포 → `--mode restore-backup` 절차를 반드시 따른다.

---

## 5. Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55452)

| 시험 | 결과 | 비루프백 차단 | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r6b_admin_consistency_browser` (R6-B: ① 정합 숫자 저장 200·메시지 50.0% 일치 ② 모순 숫자 400 `FINANCIAL_CONSISTENCY_CONFLICT` 안내·무변경) | **15/15** | 8 | 0 | 92.2s | `results/r6b-browser/` (PNG 3) |
| `r5g_history_browser` (R6-C/R5-C 회귀: 근거 배지 구분·직접 스냅샷 복원 성공·재복원 거부·레거시 비활성) | **25/25** | 4 | 0 | 92.5s | `results/browser-history/` (PNG 3) |
| `r6g_admin_identity_browser` (R5-B 회귀 추가: 신원 병합·삭제·legacy 400 거부+`allocationRowKey` 복구 — ③ 픽스처 갱신 §10.1) | **20/20** | 12 | 0 | 91.9s | `results/identity-browser/` (PNG 4) |

- **대표 스크린샷 `/workspace/downloads/d03-r6g-admin-final.png`** = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png` — R6-B 정합 숫자 저장 후 화면(조달 20.0억·투자 10.0억·전체 조달규모의 50.0% 일치 메시지).
- R5-C/R6-C 이력 브라우저 스크린샷 3장(`d03-r5c-admin-01..03`)도 `results/browser-history/`에 보존.
- 브라우저 egress guard 차단(모두 `api.stock.naver.com:443`): R6-B 2 · history 1 · identity 3 (실제 외부 요청 0, Chromium 라우트 abort와 별도).

---

## 6. 변이 — 최종 단일 트리에서 전수 재실행 (신규 37건)

### 6.1 신규 37건 (`results/mutations-r6a.json` · `mutations-r6b.json` · `mutations-r6c.json`)

| 세트 | 등록 | KILLED | SURVIVED | 비적용/앵커실패 | 원복 |
|---|---:|---:|---:|---:|---|
| R6-A (`MUT-R6A-01~15`) | 15 | **15** | 0 | 0 | `sourceRestored=true`(소스 9파일 sha 동일) · `distRestored=true`(정규화 194파일 `56f5d483…`) · `baselineTestsPass=true` · `restoredTestsPass=true` |
| R6-B (`R6B-MUT-01~10`) | 10 | **10** | 0 | 0 | 10/10 `restoreOk` · `allRestored=true` · `sourceMatchesBaseline=true` · 최종 원복 뒤 `r6b_verify` **20/20 (70/70)** |
| R6-C (`MUT-R6C-01~12`) | 12 | **12** | 0 | 0 | 12/12 `restoredShaMatches` · `allRestored=true` · `sourceShaBefore==sourceShaAfter==a78a9187…` · 최종 빌드 rc 0 · 최종 단위 **25/25** |
| **합계** | **37** | **37** | **0** | **0** | 전건 원복, 최종 트리 `git status` clean |

- R6-A 검출: 01 ZE-01·02·18 · 02 ZE-03·04 · 03 ZE-06 · 04 ZE-16 · 05 ZE-01·02·05·18 · 06 ZE-09·ZC-07 · 07 ZE-09·R4-04-A·B · 08 C1C2-06 · 09 ZE-11 · 10 ZE-14 · 11 ZE-15 · 12 ZE-15·18 · 13 ZE-17 · 14 ZE-01·02·03·04 · 15 ZE-16. 앵커 15/15 `count==1`.
- R6-B 검출: 01 R6B-01·04 · 02 R6B-01·04·07·08 · 03 R6B-06 · 04 R6B-04·06 · 05 R6B-04·06 · 06 R6B-10 · 07 R6B-05 · 08 R6B-11·12 · 09 R6B-13 · 10 R6B-20. 기대 케이스 전건 명중.
- R6-C 검출: 01 3 fail · 02 3 · 03 2 · 04 2 · 05 2 · 06 3 · 07 1 · 08 4 · 09 2 · 10 2 · 11 2 · 12 12 (단위 `d03-r6c-history-trust` + `d03-r5c-history-restore`).

### 6.2 원복 뒤 지문 확인

- 최종 클린 재빌드(22:53:58) → 결합 raw `059b2c6e…` · 스탬프 정규화 `c34d6732…`(= 최초 raw) · 경로+스탬프 정규화 `4cfb88ee…` · 소스 최초=최종 `a00f3647…`. 원복 뒤 클린 dist로 `r6b_verify` 20/20 · `r6c_verify` 4/4 및 ZE/R5-A/ZC/R5-C/R6-C 단위 91/91 재통과(`results/r6b-final-sanity`, `results/r6c-final-sanity`, `logs/final-sanity-node.log`).

### 6.3 기존 변이 122건 미재실행 (투명 표기)

- R5-G 산출 `mutation-impact-matrix.json` 기준 등록 127건 = RERUN_REQUIRED **122** + FROZEN_REDESIGN_SEPARATE 3(M1·M18·M7) + EXCLUDED_WITH_BASIS 2(M228-12·M228-12S). **이번 R6-G에서 재실행한 변이는 신규 37건(R6-A 15 + R6-B 10 + R6-C 12)뿐이며 기존 122건은 재실행하지 않았다**(R3-G/R4-G/R5-G 라운드 실측 승계; 브리프 4가 요구한 범위는 신규 37건 전수 재실행·원복 지문 일치). 127건 매트릭스는 R6-G 변경 파일에 대해 재산출하지 않았다.

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G26` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 통합 패치 적용 순서 | R5-G(91) + R6-A(12) + R6-B(3) + R6-C(2) 무충돌 · 패치 간 겹침 0 · 변경 94 · 추적 1,489 · DDL 0 | PASS |
| G02 산출 패치 | delta 17 · cumulative 94 · clean apply diff -rq 0 | PASS |
| G03 tsc ×4 | 루트 build + 루트/api/admin noEmit exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 194/104 · commit 43facb3 | PASS |
| G05 지문 3단계 + 계약 | first `c34d6732…` · final `059b2c6e…` · 스탬프=first · 경로+스탬프 `4cfb88ee…` · 1,787줄 · allPass true | PASS |
| G06 전체 node --test + force-exit registry | 1,490 · 1,429P · 59F · 2S · 실패 이름 diff 0 · registry ok(213=213, 누락 0) · 플래그 미사용 | PASS |
| G07 골든63 | changedDocs 0 · changedFields 0 | PASS |
| G08 R6-A 회귀 — ZE-01~18 | 18/18 | PASS |
| G09 R6-A 회귀 — R5-A 30/30 · ZC 18/18 · ZB/FB 22/22 · ZA 10/10 | 전건 PASS(ZC-07 갱신 계약) | PASS |
| G10 지정 회귀 확장 | P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 14 diff 0 · parse-golden-corpus 3/4(기존) | PASS |
| G11 DB54 51파일 | 372 · 319P · 52F · 1S · dart-template 72/72 · 57014 0 · deadlock 0 · timedOut 0 · timer unref 70건 | PASS |
| G12 DB54 실패 시그니처 vs R5-G | 신규 0 · 해소 0 · 동일 52/52(strict 52) | PASS |
| G13 R6-B r6b_verify | 20/20 · 70/70 | PASS |
| G14 R6-B r6b_verify_w (W+W2) | 32/32 · 157/157 (W2-12 픽스처 갱신 투명) | PASS |
| G15 R6-B r3b 22/22 · r2b 26/26 | 104/104 · 111/111 | PASS |
| G16 F6 | 51/51 (17/17/17) | PASS |
| G17 F1 | 76/76 · deadlock 0 | PASS |
| G18 unit-admin | 358/358 | PASS |
| G19 R6-C H-01~14 | 14/14 · 113/113 | PASS |
| G20 R6-C 단위 · R6C-01~04 | 25/25 (11+14) · 4/4 · 34/34 | PASS |
| G21 롤백 호환 가드 통합 실행 | r6c_rollback_verify 22/22 (HEAD·R4-G 실 dist·실 PG) | PASS |
| G22 Chromium | R6-B 15/15 · R6-C/R5-C 25/25 · identity 20/20(③ 갱신) · console 0 · 대표 PNG | PASS |
| G23 변이 37건 전수 | R6-A 15 + R6-B 10 + R6-C 12 = 37/37 KILLED · SURVIVED 0 · NOT_APPLIED 0 · 원복 지문 일치 | PASS |
| G24 기존 변이 122건 미재실행 표기 | §6.3 투명 기재 | PASS |
| G25 계약 갱신·롤백 가드 안내 문서화 | ZC-07 두 번째 단언 · W2-12/브라우저 ③ 픽스처 변경 투명 기재 · 롤백 가드 필수 절차 수록 | PASS |
| G26 경계·정리·체크섬 | repo 무변경 · 동결 4폴더 OK · 입력 패치 5종 sha · PG stop · 55452 FREE · tmp 삭제 · SHA256SUMS 전건 OK | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-accounting-pre-cleanup.json`, `results/cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `SHA256SUMS.txt` 보유 4개 폴더(R5-G 447 · R6-A 50 · R6-B 273 · R6-C 59) 전수 `sha256sum -c` → rc 0, FAILED 0(`logs/frozen-evidence-verify.txt`). 입력 패치 5종 sha256 브리프 값과 일치(`results/boundary-check.json`).
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node 시험/HTTP preload egress guard(비루프백 차단), Chromium 비루프백 요청 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전 실측)**: 임시 루트 총 **2,257,116,874 B** — dart 631,220,237 · dart-r4g 621,638,318 · dart-head 588,832,441 · pgsetup 104,464,385 · verify 86,319,944 · pgdata 81,349,775 · results 11,445,515 · run 4,454,122 · scripts 1,112,378 · f1out 987,385 · logs 679,322.
- **정리**: PG는 배치·러너 종료 시마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55452 FREE** · `/workspace/.tmp/d03_r6g` **삭제 완료**(잔여 0) · 정리 시각 `results/cleanup.json`.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```text
downloads/d03-p2r6-g-final-integrated-20261229/
  00-R6G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G26)
  r6-delta-from-r5g.patch                 (17파일, 177,258 B, 1f737af2…)
  cumulative-r6-from-head.patch           (94파일, 1,823,880 B, 0d0e2f05…)
  results/
    patch-verification.json · fingerprint-separation.json · manifest-contract-check.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-fail-names.txt · force-exit-registry-check.json
    designated-regressions.json · golden63-post.json · golden63-compare.json
    db54-final/ (state.json · 51 TAP 로그 · postgres-server.log(최종 배치분) · last-run.json)
    db54-failure-signatures-vs-r5g.json
    r6b-post/ · w-post/ · h-post/ · r6c/ · r3b-verify/ · r2b-verify/ · f6-post/ · rollback/
    r6b-final-sanity/ · r6c-final-sanity/
    f1/ (f1-s1…s6·s5b·unit-admin-post·resource-samples.jsonl)
    r6b-browser/ (PNG 3) · browser-history/ (PNG 3) · identity-browser/ (PNG 4)
    mutations-r6a.json · mutations-r6b.json · mutations-r6c.json · mutations-r6b/ · mut-R6B-MUT-0*/ · mut-baseline/ · mut-final-restored/ · mut-MUT-R6C-01..12.log
    boundary-check.json · resource-accounting-pre-cleanup.json · resource-samples.jsonl · cleanup.json
  logs/
    tsc-root-build/root/api/admin · build-api(-final) · build-admin(-final) · build-api-head · build-api-r4g · setup_pg · pg_init · initdb
    apply-check-{r5g,r6a,r6b,r6c}.log · frozen-evidence-verify.txt
    fp-first.json · fp-final.json · fp-separation.out · manifest-contract.out
    full-node-test-group_00..03(.log/.meta.txt) · full-node-test-batch1-g*.out
    golden63.log · test-*.log · final-sanity-node.log
    r6b-post-run · w-post-run · h-post-run · r6c-run · r3b-run · r2b-run · f6-post-run · rollback-run · r6b-browser-run · browser-history-run · identity-browser-run · r6b-final-sanity · r6c-final-sanity
    f1-*-run.log · db54-batch1..3.log · db54-timer-unref.jsonl · mut-r6a.log · mut-r6b.log · mut-r6c.log
  scripts/
    r5g_pg.py · r5g_run.py · r5g_f1_pg.py · r5g_timer_unref.mjs · setup_pg.py · run_full_tests.sh · run_f1_all_r6b.sh · run_tsx_test.py
    r6b_run.py · r6b_pg.py · r6b_f1_pg.py · r6b_verify.mjs · r6b_verify_w.mjs · r6b_admin_consistency_browser.mjs · run_r6b_mutations.py
    r6c_iso_runner.py · r6c_iso_pg.py · r6c_verify.mjs · r6c_rollback_verify.mjs · rollback_guard.mjs · serve_tree.mjs · r5c_h_verify.mjs · run_r6c_mutations.py
    r6g_admin_identity_browser.mjs (③ 픽스처 갱신) · r5g_admin_identity_browser.mjs(원본) · r5g_history_browser.mjs · r3b_verify.mjs · r2b_verify.mjs · f6_verify.mjs · f1/
    run_r6a_mutations.py · ze_egress_guard.mjs · fp_util.py · fp_separation_r6g.py · manifest_contract_check_r6g.py · golden63_hashes.mjs · check_force_exit_registry.py · db54-files.txt
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r6g-admin-final.png          (대표 스크린샷 — 결과 폴더 밖)
```

---

## 10. 한계·잔여·특기사항 (투명 고지)

1. **계약 갱신 2건 투명 기재**
   - **(a) ZC-07 두 번째 단언** — R6-A 패치가 `d03-r4a-attribution-zc.test.mjs` ZC-07의 두 번째 블록을 구 계약(`CURRENT_EVENT`/`excluded=false`)에서 새 계약(`UNATTRIBUTED`·`excluded=true`·`financialAuthority=EXCLUDED`·사유 `numeric-only-identity-unproven`)으로 갱신(사용자 승인 A, R6-A 보고서 §6). 같은 절 보완표 종속 규칙으로 C1C2-06은 유지.
   - **(b) W2-12 / 브라우저 ③ 픽스처 변경** — R6-B `EXT-R5-09` 금융 정합 가드 도입으로 기존 픽스처(조달 2e9에 기존 2e9(100%) + 신규 3e9(100%) → 개별 3e9>2e9·합산 5e9>2e9 모순)가 400으로 거절되게 됐다. `r6b_verify_w.mjs` **W2-12**와 `r6g_admin_identity_browser.mjs` **③(legacy 400 거부→allocationRowKey 복구)** 의 금액만 정합 숫자(기존 1e9(50%) + 신규 1e9(50%) = 합산 2e9 = 조달)로 산출물 스크립트 사본에서 갱신했다. 신원 복구 의미(레거시 400 → 명시 키 200)와 단언 수는 유지, 제품 코드·제품 시험 파일 무수정. R6-G 브라우저 필수 세트(R6-B 15/15 + R6-C/R5-C 25/25) 외에 identity 브라우저 20/20을 이 갱신 픽스처로 추가 실행했다.
2. **`--test-force-exit` 절대 미사용과 DB54 장수명 타이머** — 전체 `node --test`는 플래그 없이(등록 누락 0 검증). DB54 배치 러너도 플래그를 제거했고, `dist/app.mjs` 모듈 로드 시 생성되는 60초 이상 타이머만 unref하는 하네스 전용 preload(`r5g_timer_unref.mjs`)를 썼다(unref 70건: 90초 setTimeout 28·600초 setInterval 28·약 600초 setTimeout 14). 시험을 건너뛰지 않으며 제품 소스 무수정.
3. **DB54 서버 로그 보존 범위** — 배치 러너가 tag당 `postgres-server.log` 1개를 덮어써 **최종 배치(12파일) 서버 로그만 보존**한다. 그 로그에서 57014 0·deadlock 0·ERROR 0(FATAL 1 = pg_ctl fast stop). 나머지 39파일은 51개 TAP 로그 전수에서 `57014`/`deadlock` 문자열 0·`timedOut` 0으로 확인했으나 서버 로그 원문 증거는 없다.
4. **DB54 실패 시그니처** — 52건 전건 R5-G와 동일 이름·동일 시그니처(strict 52, 날짜정규화 52). R5-G 보고서의 R4-G 대비 변경 1건(비결정 2모드)은 R6-G에서 재현되지 않았다.
5. **기존 변이 122건 미재실행** — §6.3. 이번 라운드 실행분은 신규 37건뿐이다.
6. **기존 상태 승계** — `parse-golden-corpus` 3/4(기존 불일치 1건)·전체 59 FAIL·DB54 52 FAIL은 R5-G와 동일하며 변경하지 않았다.
7. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로를 포함한다. 기록값은 `/workspace/.tmp/d03_r6g/dart` 빌드 기준이며, `fingerprint-separation.json`의 `firstEqualsFinalInSameRootSession:false` 필드는 R5-G와 같은 산식 특성(first 측 경로 정규화가 스탬프 토큰을 치환하지 않음)에 의한 것이고, 권위 값은 2계층 스탬프 정규화 = 최초 raw(`c34d6732…`), 3계층 경로+스탬프 정규화 = `4cfb88ee…`(contract allPass true)다. 다른 루트로의 교차 재현은 이번 라운드에서 하지 않았다.
8. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 완료 보고 후 별도 단계.
