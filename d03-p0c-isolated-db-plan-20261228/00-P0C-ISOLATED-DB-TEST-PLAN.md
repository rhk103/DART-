# 00. D-03 P0-C 격리 DB 통합검증 환경 계획

- 작성: 2026-12-28 09:10 KST
- 승인 근거: **`DART 외부 독립 기술감사 v8.28` §12(DB-54)·§13 P0-C·§14 [5]·[8] (2026-12-28 08:31 KST, hk 승인 완료)**
- 범위: **계획·설계만.** DB 생성·신규 서비스 설치·운영 VM 대용량 쓰기·운영 데이터 복제·유료 인프라 사용 **0회**.
- 산출물 위치: `/workspace/downloads/d03-p0c-isolated-db-plan-20261228/`
- 이 문서의 모든 수치·목록은 기존 RC2 실행 로그(`full-node-test-rc2.log`, sha256 `479347b0…`)와 51개 테스트 파일 정적 분석(sha256 대조 통과)에서 나온 것이며, **어떤 시험도 새로 실행하지 않았다.**

> **한 줄 결론** — RC2 `ENVIRONMENT_BLOCKED` 54건은 **51개 테스트 파일**(48개 파일 로드 실패 + 3개 파일의 개별 테스트 6건)이다. 사유는 ① `DATABASE_URL must be set` 47건(파일 로드 차단), ② `ECONNREFUSED 127.0.0.1:5432` 6건(개별 테스트), ③ `ECONNREFUSED 127.0.0.1:5499` 1건(파일 최상위 연결)이다. 51개 파일은 `tests/fixtures/local-db-schema.sql`(48,811B)·런타임 DDL 3표·`dart_bot_settings(id=1)` 시드·환경변수 세트만 있으면 격리 DB에서 실행 가능하며 **운영 데이터 복제는 필요 없다**. 환경 선택지는 **① 샌드박스 PGlite(기설치·0원, 예비용)** → **② 샌드박스 일회성 실 PostgreSQL 18(서버 바이너리 설치 별도 승인, 최종 권위)** 을 권고하고, VM 기존 `dart_ci_test`는 운영 VM 자원 공유·ENOSPC 이력 때문에 '완전 분리' 미달로 **조건부 보류**, CI 컨테이너·무료 티어 관리형 DB·VM Docker·운영 DB 직접 연결은 **부적격·금지**로 정리했다.

---

## 1. 승인 범위·경계와 이번 작업의 실측/무변경

### 1.1 한 일 (읽기 전용 정적 분석)

| # | 행동 | 결과 |
|---:|---|---|
| 1 | 기존 분류기 산출 `59-failures-multi-axis-rc2.json`에서 `technicalCause=ENVIRONMENT_BLOCKED` 54행 추출 | 54행·51개 파일 확인 (47·6·1 = 파일 로드 47 + 개별 테스트 6 + 파일 최상위 연결 1) |
| 2 | 51개 테스트 파일의 정적 분석(정규식) | 환경변수·포트·fallback·advisory lock·런타임 DDL·SQL 표·fixture·소스 읽·fetch 목킹 |
| 3 | 스키마·마이그레이션·하네스 대조 | `local-db-schema.sql` 45표(활성 31), 마이그레이션 5파일 전부 덤프 반영, 런타임 DDL 3표, 시드 1행 |
| 4 | 기존 하네스·CI 확인(읽기) | `scripts/test-with-db.mjs`(PGlite 5498), `test-gate.mjs`(gate 176파일), `tests/test-db-shim.mjs`, `.github/workflows/ci.yml`(VM PG 18.6 `dart_ci_test`) |
| 5 | 환경 실측(읽기) | 샌드박스 df/meminfo/노드/PGlite 설치, VM 디스크·PG 설정·ENOSPC 이력(기존 보고서·history) |
| 6 | 환경 선택지 7개 비교·가드레일·권고안 작성 | `env-options-matrix.json` + 본 문서 §4~§6 |

### 1.2 하지 않은 일 (0건) — 경계 준수

| 금지 항목 | 이번 작업 | 근거 |
|---|---|---|
| DB 생성·기동·접속(PGlite 포함) | **0회** — PGlite 인스턴스도 띄우지 않음 | `ls`·`stat`·파일 읽기만 |
| 신규 서비스·패키지 설치 | **0회** — PostgreSQL 서버 바이너리 부재만 확인 | `which`·디렉터리 목록 |
| 운영 VM 쓰기·SSH | **0회** — VM 수치는 기존 보고서(`ops-disk-enospc-20261223`)·오늘 브리핑·12-13 history 재인용 | 문서 읽기 |
| 운영 데이터 복제·운영 DB 자격증명 사용 | **0회** — 운영 데이터·비밀번호를 읽지 않음 | — |
| 유료 인프라·외부 계정 | **0회** — 가입·조회·호출 없음 | — |
| 시험 재실행 | **0회** — 기존 RC2 로그 재분류·정적 분석만 | — |
| 제품 저장소 변경 | **0건** — `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (2026-12-23) 무변경, untracked `BLOCKED.md`·`reports/`는 작업 전부터 존재 | `git status` |

- **테스트 파일 지문 대조**: 51개 파일 전부 `/workspace/dart/artifacts/api-server/test/`와 `.tmp/d03_iso/dart/artifacts/api-server/test/`의 sha256이 동일(불일치 0/51). 하네스 4파일(`scripts/test-with-db.mjs`·`artifacts/api-server/scripts/test-gate.mjs`·`tests/gate-files.txt`·`tests/fixtures/local-db-schema.sql`)도 두 트리에서 동일.
- RC2 로그가 가리키는 실행 트리 `/workspace/.tmp/d03_v228_rc2_impl`은 현재 존재하지 않는다(정리됨). 따라서 인벤토리는 저장소·`.tmp/d03_iso`의 동일 지문 파일을 기준으로 했다.

---

## 2. 54건 실패의 실제 테스트 파일·유형

### 2.1 총괄

| 구분 | 값 | 비고 |
|---|---:|---|
| ENVIRONMENT_BLOCKED 실패 행 | **54** | 분류기 `technicalCause=ENVIRONMENT_BLOCKED`·`businessDisposition=UNVERIFIED` |
| 관련 테스트 파일(중복 제거) | **51** | 48개 파일은 파일 로드 실패(FILE), 3개 파일은 개별 테스트 실패(TEST) |
| 실패 수준 | FILE **48** · TEST **6** | FILE 실패 1건 = 그 파일 전체의 테스트가 실행조차 못 됨 |
| 사유 | `DATABASE_URL must be set` **47** · `ECONNREFUSED 127.0.0.1:5432` **6** · `ECONNREFUSED 127.0.0.1:5499` **1** | 외부 감사 v8.25 §11 표(47·6·1)와 일치 |
| CI 정본 게이트(`tests/gate-files.txt`, 176줄) 수록 | **33개 파일 / 36행** | 게이트 파일은 실 DB가 있으면 CI가 이미 초록으로 관리하려는 집합 |
| 게이트 미수록 | **18개 파일 / 18행** | 별도 후속 과제 대상(레거시·수동·미편입) — DB를 줘도 다른 사유로 실패 가능 |
| 51개 파일의 정적 `test()`/`it()` 호출 수 | **372** (게이트 33=**233**, 비게이트 18=**139**) | 정적 카운트(하위 테스트·동적 생성 제외) — 환경 확보 시 실행 가능해지는 범위 |
| 직접 `pg.Client`/Pool 사용 파일 | **41** | — |
| advisory lock 사용 파일 | **12** | `withDatabaseFixtureLock`/`pg_advisory_lock` — PGlite는 이 기능을 no-op 처리(§4.2) |
| 런타임 DDL(`ensure*Schema`) 호출 파일 | **9** | 덤프에 없는 표 3개를 테스트가 직접 생성 |
| `globalThis.fetch` 목킹 파일 | **16** | 나머지는 순수 로직·로컬 in-process HTTP 호출 |
| 외부 opt-in live 시험 파일 | **1** | `dart-gemma-live.test.mjs` — 미설정 시 skip |

**DB 의존 유형 3분류** (51개 파일):

| 유형 | 파일 수 | 실패 행 | 내용 |
|---|---:|---:|---|
| `FILE_LOAD_BLOCKED_DATABASE_URL` | 47 | 47 | `DATABASE_URL`이 없어 `dist/app.mjs`·`dist/dart-bot/service.mjs` 등이 `@workspace/db`를 로드하는 순간 throw → 파일 전체가 1개 실패로 기록 |
| `TEST_LEVEL_CONNECT_REFUSED` | 3 | 6 | `disclosure-issues`(4)·`p0-wiring`(1)·`sanity-invariant-gate`(1). 소스에 `DATABASE_URL ||= …:5432/…` fallback이 있고 dynamic import 뒤라 로드에 성공했으나, 개별 테스트의 첫 연결에서 ECONNREFUSED |
| `FILE_TOPLEVEL_CONNECT_REFUSED` | 1 | 1 | `value-domain-persist.test.mjs` — `??= …:5499/…` fallback 뒤 dynamic import, 그러나 파일 최상위 `await client.connect()`가 5499에서 거부돼 파일 전체 실패 |

### 2.2 54개 실패 행 전수표 (1건=1행)

| TAP순 | 분류기 seq | TAP | 로그 줄 | 수준 | 테스트 파일 | 개별 테스트명(TEST만) | 사유 | 근거 |
|---:|---:|---:|---:|---|---|---|---|---|
| 1 | 1 | 1 | 16 | FILE | `test/admin-auth-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:16 (#1) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 2 | 2 | 2 | 40 | FILE | `test/admin-company-profile-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:40 (#2) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 3 | 3 | 3 | 64 | FILE | `test/admin-correction-repair-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:64 (#3) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 4 | 4 | 4 | 90 | FILE | `test/admin-dashboard-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:90 (#4) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 5 | 5 | 5 | 114 | FILE | `test/admin-digests-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:114 (#5) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 6 | 6 | 6 | 138 | FILE | `test/admin-disclosure-search-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:138 (#6) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 7 | 7 | 7 | 164 | FILE | `test/admin-events-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:164 (#7) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 8 | 8 | 8 | 188 | FILE | `test/admin-events-counts.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:188 (#8) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 9 | 9 | 9 | 212 | FILE | `test/admin-issuance-result-repair-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:212 (#9) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 10 | 10 | 10 | 238 | FILE | `test/admin-power-map-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:238 (#10) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 11 | 11 | 11 | 262 | FILE | `test/admin-price-impact-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:262 (#11) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 12 | 12 | 12 | 286 | FILE | `test/admin-reports-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:286 (#12) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 13 | 13 | 13 | 310 | FILE | `test/admin-sessions-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:310 (#13) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 14 | 14 | 17 | 542 | FILE | `test/batch2-collection-stability.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:542 (#17) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 15 | 15 | 27 | 901 | FILE | `test/capital-ledger-phase2.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:901 (#27) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 16 | 16 | 37 | 1216 | FILE | `test/collect-missing-d7.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:1216 (#37) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 17 | 17 | 41 | 1397 | FILE | `test/collection-runs-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:1397 (#41) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 18 | 18 | 43 | 1451 | FILE | `test/company-name-history-display.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:1451 (#43) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 19 | 19 | 45 | 1545 | FILE | `test/company-name-search-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:1545 (#45) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 20 | 20 | 55 | 2024 | FILE | `test/correction-parent-candidate-h.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:2024 (#55) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 21 | 21 | 59 | 2193 | FILE | `test/d009-ui-chain.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:2193 (#59) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 22 | 22 | 70 | 3041 | FILE | `test/dart-gemma-live.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3041 (#70) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 23 | 23 | 75 | 3202 | FILE | `test/dart-template.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3202 (#75) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 24 | 24 | 78 | 3271 | FILE | `test/dilution-unified.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3271 (#78) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 25 | 25 | 79 | 3291 | FILE | `test/disclosure-dispatch.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3291 (#79) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 26 | 26 | 83 | 3576 | FILE | `test/dispatch-cp-repair.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3576 (#83) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 27 | 27 | 84 | 3596 | FILE | `test/dispatch-guards.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3596 (#84) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 28 | 28 | 85 | 3620 | FILE | `test/dispatch-state-machine.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3620 (#85) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 29 | 29 | 86 | 3640 | FILE | `test/dispatch-state-series2.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3640 (#86) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 30 | 30 | 87 | 3660 | FILE | `test/dispatch-v01-v08.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3660 (#87) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 31 | 31 | 88 | 3680 | FILE | `test/document-source.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:3680 (#88) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 32 | 32 | 102 | 4183 | FILE | `test/extraction-overrides-db.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:4183 (#102) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 33 | 33 | 107 | 4332 | FILE | `test/gemini-usage-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:4332 (#107) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 34 | 34 | 109 | 4377 | FILE | `test/gemini-usage.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:4377 (#109) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 35 | 35 | 113 | 4589 | FILE | `test/impact.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:4589 (#113) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 36 | 36 | 128 | 5250 | FILE | `test/parallel-paths-series3.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:5250 (#128) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 37 | 37 | 131 | 5574 | FILE | `test/partial-document-l.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:5574 (#131) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 38 | 38 | 132 | 5595 | FILE | `test/power-map-backfill-isolation.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:5595 (#132) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 39 | 39 | 144 | 6007 | FILE | `test/power-map-officer-report-filter.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6007 (#144) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 40 | 40 | 154 | 6447 | FILE | `test/power-map-source-verification.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6447 (#154) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 41 | 41 | 156 | 6497 | FILE | `test/prospectus-category-label-n.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6497 (#156) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 42 | 42 | 158 | 6557 | FILE | `test/public-feed-scope.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6557 (#158) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 43 | 43 | 159 | 6581 | FILE | `test/public-sort.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6581 (#159) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 44 | 44 | 169 | 6870 | FILE | `test/security-batch2.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6870 (#169) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 45 | 45 | 170 | 6894 | FILE | `test/security-chokepoints.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:6894 (#170) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 46 | 46 | 177 | 7188 | FILE | `test/stored-message-defects-api.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:7188 (#177) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 47 | 47 | 195 | 7676 | FILE | `test/value-domain-persist.test.mjs` | — | `ECONNREFUSED 127.0.0.1:5499` (파일 최상위 연결 거부) | `full-node-test-rc2.log:7676 (#195) — ECONNREFUSED 127.0.0.1:5499` |
| 48 | 48 | 198 | 7745 | FILE | `test/withdrawal-display.test.mjs` | — | `DATABASE_URL must be set` (파일 로드 차단) | `full-node-test-rc2.log:7745 (#198) — DATABASE_URL must be set (dist db 모듈 로드 실패)` |
| 49 | 52 | 533 | 3357 | TEST | `test/disclosure-issues.test.mjs` | 저장 경로 사실이 표에 투영되고, 다시 돌면 교체된다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:3357 (#533) — ECONNREFUSED 127.0.0.1:5432` |
| 50 | 53 | 535 | 3378 | TEST | `test/disclosure-issues.test.mjs` | 전수 감사 결과는 저장 경로의 사실을 지우지 않고 접수번호 단위로 교체된다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:3378 (#535) — ECONNREFUSED 127.0.0.1:5432` |
| 51 | 54 | 536 | 3394 | TEST | `test/disclosure-issues.test.mjs` | 긴 사유(2,000자)도 유니크 키 한도에 걸리지 않는다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:3394 (#536) — ECONNREFUSED 127.0.0.1:5432` |
| 52 | 55 | 537 | 3411 | TEST | `test/disclosure-issues.test.mjs` | 요약은 심각도·출처별로 센다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:3411 (#537) — ECONNREFUSED 127.0.0.1:5432` |
| 53 | 56 | 834 | 5115 | TEST | `test/p0-wiring.test.mjs` | P0-5: 수집 실패는 회수 큐(stage=collect)에 들어가고 drain이 재수집 경로를 갖는다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:5115 (#834) — ECONNREFUSED 127.0.0.1:5432` |
| 54 | 59 | 1101 | 6846 | TEST | `test/sanity-invariant-gate.test.mjs` | DB 왕복: 저장된 값에도 100조 초과·1,000배 점프·1,000원 미만 잔액이 없다 | `ECONNREFUSED 127.0.0.1:5432` (연결 거부) | `full-node-test-rc2.log:6846 (#1101) — ECONNREFUSED 127.0.0.1:5432` |

### 2.3 51개 파일 의존성 요약표

열 설명 — **게이트**: `tests/gate-files.txt` 수록 여부(괄호는 순번). **유형**: §2.1 3분류. **fallback**: 소스에 박힌 `DATABASE_URL` 기본값(유효=동적 import 뒤). **잠금**: advisory lock 사용. **런타임 DDL**: 테스트가 호출하는 `ensure*Schema`. **표 수**: 테스트 본문 SQL 문자열에서 정적으로 잡힌 스키마 표 수(라우트·서비스 내부 SQL은 미포함). **fixture/소스 읽**: 픽스처·`src/*.ts` 파일 읽기 여부.

| 파일 | 게이트 | 정적 test | 실패행(TAP) | 유형 | fallback | 잠금 | 런타임 DDL | 표 수 | fixture/소스 읽 |
|---|---|---:|---|---|---|---|---|---:|---|
| `admin-auth-api.test.mjs` | Y(1) | 2 | 1 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 3 | — |
| `admin-company-profile-api.test.mjs` | N | 6 | 2 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `admin-correction-repair-api.test.mjs` | Y(2) | 1 | 3 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `admin-dashboard-api.test.mjs` | N | 4 | 4 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 6 | — |
| `admin-digests-api.test.mjs` | N | 1 | 5 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 3 | — |
| `admin-disclosure-search-api.test.mjs` | N | 1 | 6 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `admin-events-api.test.mjs` | N | 16 | 7 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 4 | — |
| `admin-events-counts.test.mjs` | Y(128) | 1 | 8 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `admin-issuance-result-repair-api.test.mjs` | Y(3) | 1 | 9 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `admin-power-map-api.test.mjs` | N | 36 | 10 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 11 | — |
| `admin-price-impact-api.test.mjs` | Y(4) | 1 | 11 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `admin-reports-api.test.mjs` | N | 5 | 12 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 4 | — |
| `admin-sessions-api.test.mjs` | N | 4 | 13 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 3 | — |
| `batch2-collection-stability.test.mjs` | Y(159) | 12 | 17 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | SRC 2읽 |
| `capital-ledger-phase2.test.mjs` | N | 15 | 27 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 5 | — |
| `collect-missing-d7.test.mjs` | Y(117) | 2 | 37 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | ensureRecoverySchema | 2 | — |
| `collection-runs-api.test.mjs` | N | 5 | 41 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 6 | — |
| `company-name-history-display.test.mjs` | N | 1 | 43 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 6 | — |
| `company-name-search-api.test.mjs` | Y(148) | 2 | 45 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 7 | — |
| `correction-parent-candidate-h.test.mjs` | Y(174) | 12 | 55 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `d009-ui-chain.test.mjs` | Y(149) | 5 | 59 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `dart-gemma-live.test.mjs` | N | 1 | 70 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | — |
| `dart-template.test.mjs` | Y(40) | 72 | 75 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 6 | — |
| `dilution-unified.test.mjs` | Y(135) | 7 | 78 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `disclosure-dispatch.test.mjs` | Y(121) | 10 | 79 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 7 | FIX fixtures/dart-rights-issue.xml |
| `disclosure-issues.test.mjs` | Y(42) | 6 | 533,535,536,537 | TEST_LEVEL_CONNECT_REFUSED | 유효 `127.0.0.1:5432` | — | ensureDisclosureIssuesSchema | 0 | SRC 1읽 |
| `dispatch-cp-repair.test.mjs` | Y(130) | 7 | 83 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | ensureDisclosureDispatchSchema | 4 | — |
| `dispatch-guards.test.mjs` | Y(129) | 11 | 84 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | — |
| `dispatch-state-machine.test.mjs` | Y(140) | 10 | 85 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 5 | — |
| `dispatch-state-series2.test.mjs` | N | 8 | 86 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | ensureDisclosureDispatchSchema | 4 | — |
| `dispatch-v01-v08.test.mjs` | Y(131) | 6 | 87 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | ensureDisclosureDispatchSchema | 4 | — |
| `document-source.test.mjs` | Y(45) | 3 | 88 | FILE_LOAD_BLOCKED_DATABASE_URL | 무효 `127.0.0.1:5432` | — | — | 0 | — |
| `extraction-overrides-db.test.mjs` | Y(116) | 4 | 102 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | ensureExtractionOverridesSchema | 0 | — |
| `gemini-usage-api.test.mjs` | Y(55) | 4 | 107 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `gemini-usage.test.mjs` | N | 15 | 109 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `impact.test.mjs` | Y(60) | 9 | 113 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | — |
| `p0-wiring.test.mjs` | Y(68) | 3 | 834 | TEST_LEVEL_CONNECT_REFUSED | 유효 `127.0.0.1:5432` | — | ensureRecoverySchema | 1 | SRC 1읽 |
| `parallel-paths-series3.test.mjs` | N | 3 | 128 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | ensureDisclosureDispatchSchema | 4 | SRC 1읽 |
| `partial-document-l.test.mjs` | Y(170) | 6 | 131 | FILE_LOAD_BLOCKED_DATABASE_URL | 무효 `127.0.0.1:1` | — | — | 0 | — |
| `power-map-backfill-isolation.test.mjs` | N | 6 | 132 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 5 | — |
| `power-map-officer-report-filter.test.mjs` | Y(85) | 1 | 144 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | — |
| `power-map-source-verification.test.mjs` | N | 8 | 154 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `prospectus-category-label-n.test.mjs` | Y(172) | 4 | 156 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 0 | — |
| `public-feed-scope.test.mjs` | Y(118) | 2 | 158 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `public-sort.test.mjs` | Y(137) | 7 | 159 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |
| `sanity-invariant-gate.test.mjs` | Y(126) | 3 | 1101 | TEST_LEVEL_CONNECT_REFUSED | 유효 `127.0.0.1:5432` | — | — | 3 | FIX fixtures/parse, fixtures/repro; SRC 4읽 |
| `security-batch2.test.mjs` | Y(139) | 8 | 169 | FILE_LOAD_BLOCKED_DATABASE_URL | — | Y | — | 4 | — |
| `security-chokepoints.test.mjs` | Y(138) | 6 | 170 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | ensureDisclosureIssuesSchema | 5 | — |
| `stored-message-defects-api.test.mjs` | Y(120) | 1 | 177 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 2 | — |
| `value-domain-persist.test.mjs` | N | 4 | 195 | FILE_TOPLEVEL_CONNECT_REFUSED | 유효 `127.0.0.1:5499` | — | — | 2 | — |
| `withdrawal-display.test.mjs` | Y(136) | 4 | 198 | FILE_LOAD_BLOCKED_DATABASE_URL | — | — | — | 1 | — |

### 2.4 특수 케이스

1. **정적 import가 fallback보다 먼저 평가(ESM hoisting)** — `document-source.test.mjs`·`partial-document-l.test.mjs`는 파일 안에 `process.env.DATABASE_URL ||= "postgres://…@127.0.0.1:…"`가 있지만, `import … from "../dist/dart-bot/service.mjs"`가 정적 import라 본문보다 먼저 평가된다. 그래서 fallback이 무효이고 RC2에서 `DATABASE_URL must be set` 파일 실패로 남았다. `partial-document-l`의 fallback 포트 `1`은 자리표시자다.
2. **동적 import 뒤 fallback(유효)** — `disclosure-issues`·`p0-wiring`·`sanity-invariant-gate`는 `await import(...)` 전에 fallback 5432를 세워 파일이 로드됐고, 개별 테스트 6건만 ECONNREFUSED 5432로 실패했다. `value-domain-persist`는 같은 구조로 5499에 연결을 시도하다 파일 최상위에서 거부됐다.
3. **`dart-gemma-live.test.mjs`** — `RUN_DART_GEMMA_LIVE_TESTS === "1"`일 때만 NVIDIA Gemma·DART API를 호출하고, 미설정 시 `skip`이다. RC2에서는 `DATABASE_URL` 부재로 로드 실패했지만, 격리 DB에서는 `skip`으로 기록된다(외부 호출 0, **PASS 아님**).
4. **`value-domain-persist.test.mjs`는 게이트 미수록** — 게이트 33파일에는 없고, DB를 줘도 별도 검토가 필요하다.

---

## 3. 요구 의존성 분류 (스키마·마이그레이션·환경변수·서비스·fixture·네트워크/포트)

### 3.1 환경변수

| 변수 | 참조 파일 수 | 용도·비고 |
|---|---:|---|
| `DATABASE_URL` | 44 | 필수. 없으면 dist 번들(@workspace/db) import 시 즉시 throw. 51개 중 4개 파일이 127.0.0.1:5432 fallback(그중 3개는 동적 import 뒤 유효, document-source는 정적 import가 먼저라 무효), 1개 파일은 127.0.0.1:5499 fallback(??=), 1개 파일은 포트 1 자리표시자 fallback(무효). |
| `DART_API_KEY` | 8 | 가짜 키. DART 호출은 목킹/차단 전제. |
| `NODE_ENV` | 7 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `TEST_CLIENT_DATABASE_URL` | 3 | test-db-shim.mjs가 테스트 프로세스의 pg.Client 연결을 이 URL로 우회. test-with-db/test-gate가 DATABASE_URL과 같은 값으로 설정. |
| `TELEGRAM_BOT_TOKEN` | 2 | 가짜 토큰. 실제 발송은 테스트가 globalThis.fetch를 목킹. |
| `AI_PROVIDER` | 2 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_BACKFILL_STATE_DIR` | 2 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `DART_TEST_ALLOW_MARKET_INFO` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `DART_GEMMA_TEST_MODEL` | 1 | dart-gemma-live 전용. RUN_DART_GEMMA_LIVE_TESTS=1일 때만 사용 → 이번 검증에서는 미설정 유지. |
| `NVIDIA_API_KEY` | 1 | dart-gemma-live 전용. RUN_DART_GEMMA_LIVE_TESTS=1일 때만 사용 → 이번 검증에서는 미설정 유지. |
| `NVIDIA_MODEL` | 1 | dart-gemma-live 전용. RUN_DART_GEMMA_LIVE_TESTS=1일 때만 사용 → 이번 검증에서는 미설정 유지. |
| `RUN_DART_GEMMA_LIVE_TESTS` | 1 | dart-gemma-live.test.mjs의 opt-in 스위치. 미설정 시 skip(외부 NVIDIA/DART 호출 0). |
| `GEMINI_API_KEY` | 1 | 가짜 키. HTTP 호출은 목킹/차단 전제. |
| `GEMINI_INPUT_USD_PER_MILLION` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `GEMINI_MODEL` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `GEMINI_OUTPUT_USD_PER_MILLION` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_TEST_FAIL_LAST_MONTH` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_TEST_REPORT` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_TEST_STATE_KEY` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_TEST_DATE` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |
| `POWER_MAP_TEST_REPORTS` | 1 | 테스트 자체 제어용/선택 값. 실행 전 실제 값 유무 확인 필요. |

**기존 하네스가 주입하는 환경변수**(그대로 재사용 가능):

| 하네스 | 주입 값(테스트 전용 가짜 값) |
|---|---|
| `scripts/test-with-db.mjs` (PGlite) | `DATABASE_URL=postgres://postgres:postgres@127.0.0.1:5498/postgres`, `TEST_CLIENT_DATABASE_URL`(동일), `NODE_ENV=test`, `DART_TEST_PGLITE=1`, `SESSION_SECRET=dart-test-session-secret`, `TELEGRAM_BOT_TOKEN=123456789:dart-test-bot-token`, `GEMINI_API_KEY=dart-test-gemini-key`, `DART_API_KEY=dart-test-dart-key` |
| `artifacts/api-server/scripts/test-gate.mjs` (실 DB) | `DATABASE_URL`(호출자 제공), `TEST_CLIENT_DATABASE_URL`(기본=위 URL), `NODE_ENV=test`, `SESSION_SECRET`·`TELEGRAM_BOT_TOKEN`·`GEMINI_API_KEY`·`DART_API_KEY`(기본값은 위와 동일한 가짜 값) |
| `.github/workflows/ci.yml` (VM CI) | 위 + `TELEGRAM_CHUNK_RETRY=off`, `DART_TEST_SETUP_SCHEMA=1`, `TEST_FILE_TIMEOUT_MS=360000`, `TEST_TIMEOUT_MS=300000` |

### 3.2 포트·연결 경로

| 포트(127.0.0.1) | 쓰임 |
|---:|---|
| 5432 | 테스트 소스 fallback 기본 URL(\|\|=). 51개 집합 중 4개 파일이 보유: disclosure-issues·p0-wiring·sanity-invariant-gate(동적 import 뒤 유효 → 6개 TEST ECONNREFUSED), document-source(정적 import가 먼저 평가돼 fallback 무효 → FILE DATABASE_URL 실패). 전체 테스트 폴더 195개 중 26개 파일이 5432 fallback 보유. CI dart_ci_test·VM PostgreSQL 포트와 동일. |
| 5499 | 레거시 테스트 fallback 포트(??=). 전체 테스트 폴더 10개 파일이 보유하나, 51개 집합에는 value-domain-persist 1개만 있고 이 파일만 최상위 await client.connect()로 실제 연결 → ECONNREFUSED 5499. 나머지 9개는 순수 함수 테스트로 DB 미연결. |
| 5498 | scripts/test-with-db.mjs가 띄우는 PGlite 소켓 서버 포트(기본). |
| 5497 | 과거 로컬 게이트 스크립트(/workspace/pglite-gate-server.mjs)가 쓰던 PGlite 포트(현재 미사용·참고). |

- 테스트의 HTTP 서버는 `createServer(app)` → `server.listen(0, "127.0.0.1")` **임시 포트**로 열리고 외부 노출이 없다.
- `tests/test-db-shim.mjs`가 테스트 프로세스의 `pg.Client` 연결을 `TEST_CLIENT_DATABASE_URL`로 우회한다(앱 Pool은 영향 없음). `test-db-shim`은 `--import`로만 로드된다.

### 3.3 스키마·마이그레이션·시드

| 항목 | 값 |
|---|---|
| 정본 스키마 덤프 | `dart/tests/fixtures/local-db-schema.sql` · 48,811B · sha256 `cc0f0bc164268b5b99680f4e7cae3c7fd0c9e0851b9a27fd50a9ec0e7b069165` |
| CREATE TABLE | **45개** = 활성 31개 + 백업/스테이징 14개 |
| 활성 표 | `company_bond_tranches`, `company_capital_events`, `company_capital_supplements`, `company_equity_baselines`, `dart_admin_sessions`, `dart_auth_codes`, `dart_bot_settings`, `dart_collection_runs`, `dart_company_name_history`, `dart_corp_code_directory`, `dart_digest_runs`, `dart_disclosure_extraction_corrections`, `dart_disclosures`, `dart_disclosures_funding_repair_20261127`, `dart_events`, `dart_gemini_usage`, `dart_power_map_backfill_state`, `dart_power_map_disclosures`, `dart_power_map_edges`, `dart_power_map_entity_exclusions`, `dart_power_map_entity_kind_overrides`, `dart_power_map_entity_name_normalizations`, `dart_power_map_full_corp_code_directory`, `dart_power_map_graph_snapshots`, `dart_power_map_manual_relation_events`, `dart_power_map_manual_relations`, `dart_power_map_merges`, `dart_power_map_ownership_chain_runs`, `dart_raw_documents`, `dart_telegram_chunks`, `dart_telegram_polling_incidents` |
| 백업·스테이징 표(테스트 비의존) | `company_bond_tranches_backup_20261129_merger`, `company_bond_tranches_r7_backup_20261129`, `company_capital_events_backup_20261129_merger`, `company_capital_supplements_backup_20261129_merger`, `dart_disclosures_backup_20261129_merger`, `dart_disclosures_repair_backup_20261129`, `dart_power_map_edges_backup_20261129_merger`, `dart_power_map_graph_snapshots_backup_20261128`, `dart_power_map_merges_dedup_backup_20261127`, `dart_power_map_merges_yangon_backup2_20261127`, `dart_power_map_merges_yangon_backup_20261127`, `dart_telegram_chunks_cleanup_backup_20261127`, `stg_tranches`, `stg_tranches_backup_20261129_merger` |

**마이그레이션 5파일** (`dart/lib/db/migrations/`) — 관련 표가 모두 덤프에 존재한다(표 단위 대조; 컬럼 단위 동일성은 별도 대조 아님):

| 파일 | 크기 | 생성 표 | 변경 표 | 덤프 반영 |
|---|---:|---|---|---|
| `2026-11-26-capital-ledger-phase2.sql` | 1,071B | — | company_bond_tranches, company_equity_baselines | 예 |
| `2026-11-26-capital-ledger.sql` | 3,662B | company_bond_tranches, company_capital_events, company_equity_baselines | — | 예 |
| `2026-11-27-capital-ledger-phase3.sql` | 2,284B | company_capital_supplements | company_bond_tranches, company_capital_events | 예 |
| `2026-11-28-capital-ledger-manual-accept.sql` | 1,009B | — | company_bond_tranches | 예 |
| `2026-11-29-company-name-choseong.sql` | 2,906B | — | dart_company_name_history, dart_corp_code_directory, dart_disclosures, dart_power_map_disclosures, dart_power_map_full_corp_code_directory | 예 |

**런타임 DDL (덤프에 없는 표 3개 + 컬럼 ALTER)** — 테스트가 직접 호출하므로 격리 테스트 DB 역할에 `CREATE TABLE/INDEX`·`ALTER TABLE` 권한이 필요하다(SUPERUSER 불필요):

| 함수 | 대상 | 소스 |
|---|---|---|
| `ensureDisclosureIssuesSchema()` | `dart_disclosure_issues` | `dart/artifacts/api-server/src/dart-bot/disclosure-issues.ts:47,69` |
| `ensureRecoverySchema()` | `dart_recovery_queue` | `dart/artifacts/api-server/src/dart-bot/recovery-queue.ts:18,59` |
| `ensureExtractionOverridesSchema()` | `dart_extraction_overrides` | `dart/artifacts/api-server/src/dart-bot/extraction-overrides.ts:23,65` |
| `ensureDisclosureDispatchSchema()` | `dart_disclosures (+컬럼 ALTER·인덱스)` | `dart/artifacts/api-server/src/dart-bot/disclosure-dispatch.ts:35-49` |

- 호출 파일(9개): `collect-missing-d7.test.mjs`, `disclosure-issues.test.mjs`, `dispatch-cp-repair.test.mjs`, `dispatch-state-series2.test.mjs`, `dispatch-v01-v08.test.mjs`, `extraction-overrides-db.test.mjs`, `p0-wiring.test.mjs`, `parallel-paths-series3.test.mjs`, `security-chokepoints.test.mjs`
- **유일한 시드 행**: `INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING` — `test-with-db.mjs`·`test-gate.mjs`·`ci.yml`이 공통으로 심는다. 다른 운영 데이터 행 이관은 없다.
- `drizzle-kit push`는 PGlite에서 생성열 함수(`dart_choseong`) 순서 문제로 일부 표만 만들고 exit 0을 돌려준 이력이 있어(`test-with-db.mjs` 주석), **스키마는 덤프 적용으로 고정**한다.

### 3.4 fixture·소스 파일

| 위치 | 크기 | 내용 |
|---|---|---|
| `dart/tests/fixtures/local-db-schema.sql` | 48,811B | 스키마 정본 덤프(§3.3) |
| `dart/tests/fixtures/parse/` | — | 실공시 63건 ZIP(`docs/*.zip`) + `manifest.json` + `structured-snapshot.json`(골든 스냅샷) |
| `dart/tests/fixtures/repro/` | — | 최소 재현 4문서 + `manifest.json` (`r1-hanjin-unit-scale.xml`, `r2-hanul-cb2-columns.xml`, `r3-blueemtech-ipo-floor.xml`, `r6-geumbi-split.xml`) |
| `dart/tests/fixtures/` 전체 | 3.9M | 위 포함 |
| `dart/artifacts/api-server/test/fixtures/` | 4.0M | `dart-rights-issue.xml` 등 테스트 직접 참조 XML·문서 픽스처 |

- `sanity-invariant-gate.test.mjs`가 `tests/fixtures/parse`(63건)와 `tests/fixtures/repro`(4건)를 읽어 파싱·DB 왕복을 수행한다(과거 RC2에서 이 파일의 비DB 테스트 1건이 44.3초 — 무거운 파일).
- `batch2-collection-stability`·`disclosure-issues`·`p0-wiring`·`parallel-paths-series3`는 `src/*.ts` 소스 텍스트를 직접 읽는다(배선 확인용) → **`src/` 디렉터리가 있는 후보 트리에서 실행해야 한다**(dist만으로 부족).

### 3.5 외부 서비스·네트워크

- 51개 파일 중 외부 API를 **실제로** 호출하는 상시 의존은 없다. 16개 파일이 `globalThis.fetch`를 목킹하고, `admin-*-api` 계열은 in-process HTTP 서버(임시 포트)에 요청한다.
- 파일 안의 `https://dart.fss.or.kr/...`·`api.telegram.org` 문자열은 주로 **저장 데이터·검증 문자열**이며 호출이 아니다.
- 유일한 live 외부 시험은 `dart-gemma-live.test.mjs`(`RUN_DART_GEMMA_LIVE_TESTS=1` opt-in)이며 미설정 시 skip이다. 검증 실행에서도 미설정·`NVIDIA_API_KEY` 미제공·`TELEGRAM_CHUNK_RETRY=off`를 유지해 외부 호출 0을 보장한다.
- `power-map-backfill-isolation.test.mjs`는 `POWER_MAP_BACKFILL_STATE_DIR`를 `mkdtemp`로 만들어 로컬 상태 파일만 쓰고 fetch를 목킹한다.

### 3.6 격리 DB가 갖춰야 할 최소 요건 (51개 파일 합집합)

| 요건 | 값 |
|---|---|
| 데이터베이스 | 빈 PostgreSQL 18 호환 DB 1개(테스트 전용 이름 `p0c_*`·역할 `p0c_test`) |
| 스키마 | `local-db-schema.sql` 적용(활성 31표) + 런타임 DDL 3표 생성 권한 |
| 시드 | `dart_bot_settings(id=1)` 1행 |
| 환경변수 | `DATABASE_URL`(필수), `TEST_CLIENT_DATABASE_URL`, `NODE_ENV=test`, 가짜 `SESSION_SECRET`·`TELEGRAM_BOT_TOKEN`·`GEMINI_API_KEY`·`DART_API_KEY`, `TELEGRAM_CHUNK_RETRY=off` (PGlite만 `DART_TEST_PGLITE=1`) |
| 포트 | 서버 DB 127.0.0.1:55432(예시) 또는 PGlite 5498. 테스트 fallback 5432/5499를 쓰지 않도록 `DATABASE_URL`이 항상 우선하게 실행 |
| fixture | `tests/fixtures/` 3.9M + `artifacts/api-server/test/fixtures/` 4.0M + `src/` 텍스트 읽기 |
| 외부 | egress 차단 권장, `RUN_DART_GEMMA_LIVE_TESTS` 미설정, `TELEGRAM_CHUNK_RETRY=off` |
| 권한 | 해당 테스트 DB에 한정한 CREATE/ALTER(런타임 DDL), SUPERUSER·운영 자격증명 금지 |

---

## 4. 격리 DB 환경 선택지 비교

전체 필드·근거는 `env-options-matrix.json`에 있다. 아래는 요약과 선택지별 장단점·초기화·정리다.

### 4.1 비교 요약표

| ID | 안 | 운영과의 분리 | DB 버전 | 디스크(추정/실측) | 메모리 | 비용 | 현 승인 범위 | 위험 | 판정 |
|---|---|---|---|---|---|---|---|---|---|
| OPT-0 | 운영 DB(dart) 직접 연결 | 없음(운영 그 자체) | PostgreSQL 18.6 (운영) | 해당 없음(금지) | 해당 없음(금지) | 비용 문제가 아니라 금지 경계 위반 | PROHIBITED | prohibited | **not_eligible_prohibited** |
| OPT-1 | 샌드박스 PGlite 인메모리/임시 데이터 디렉터리 (기설치 재사용) | 물리적 완전 분리: 운영 VM과 다른 호스트·파일시스템·메모리. 외부 네트워크 호출 없음. | PGlite(WASM PostgreSQL). 기존 데이터 디렉터리 PG_VERSION=19 확인. 운영 VM PostgreSQL 18.6과 동일 엔진 빌드 아님. | 기존 /workspace/pglite 57M 재사용. 실행 중 신규 쓰기: 메모리 모드 ~0, dataDir 모드 29–34M 관측(기존 gate-db 34M·gate-db2 30M). 상한 100MiB. | 테스트 node 프로세스당 약 150–400MB(추정). 샌드박스 3.84GiB 총/2.77GiB 가용 — 순차 실행(TEST_CONCURRENCY=1) 전제. | 기설치 오픈소스 재사용, 무료 | NO_NEW_INSTALL_NEEDED_BUT_PLAN_ONLY | low (자원) / medium (판정 권위 한계) | **recommended_precheck_only** |
| OPT-2 | 샌드박스 일회성 실 PostgreSQL 18 (별도 설치 승인 필요) | 물리적 완전 분리(샌드박스 호스트·파일시스템·메모리). 운영 자격증명·운영 데이터 복제 0. | PostgreSQL 18.x (VM 18.6과 같은 주 버전; 설치 후 exact version 기록) | 서버 패키지 20–60MB(추정) + data dir 40–60MB(추정), 상한 1.0GiB — 샌드박스 여유 224.2GiB | shared_buffers 128MB + 순차 테스트 프로세스 1개 약 200–400MB → 피크 1GiB 이하(추정). 샌드박스 3.84GiB 총/2.77GiB 가용. | 오픈소스 패키지, 무료. 유료 인프라 0. | REQUIRES_SEPARATE_APPROVAL_FOR_SERVER_BINARY_INSTALL | low | **recommended_primary_final** |
| OPT-3 | Oracle VM 기존 격리 DB dart_ci_test 재사용 (PostgreSQL 18.6·역할 dart_test_runner) | 논리 격리만(다른 DB·다른 역할, 운영 dart DB 접근 권한 없음). 물리 분리 아님: 같은 VM·같은 PG 클러스터·같은 루트 디스크·같은 CPU/RAM. | PostgreSQL 18.6 (운영과 동일) | 기존 dart_ci_test 13M + 수십MB(추정) + WAL 회전(클러스터 최대 1GB 공유), VM 여유 5.1GiB(83%) | VM Mem 10Gi/가용 8.5Gi(2026-12-13 실측)+스왑 4GiB. shared_buffers 128MB. 운영 dart-monitor와 같은 호스트. | 기존 VM·self-hosted runner 재사용. GitHub Actions 무료 분 소모 없음. | REQUIRES_SEPARATE_APPROVAL_PROHIBITED_NOW | high (운영 공유 자원) | **conditional_fallback_only_with_explicit_approval** |
| OPT-4 | CI ephemeral service container (GitHub Actions hosted runner + postgres 서비스 컨테이너) | 완전 분리(일회성 러너·일회성 DB). | postgres:16-alpine(또는 18 이미지 지정 가능). 현 CI 표준 18.6과 불일치 가능. | 러너 일회성 디스크 사용(VM 디스크 미사용) | 호스팅 러너 자원(모델별 상이) — 로컬 VM·샌드박스 무영향 | 무료 한도(월 2,000분 등) 내 가능성 있으나 저장소 공개 여부·요금제에 따라 유료. 유료 인프라 사용은 별도 승인·현재 금지. | NOT_ELIGIBLE_NOW | medium (경계 위반·비용 위험) | **not_eligible_under_current_approval** |
| OPT-5 | 별도 무료 티어 관리형 DB (Neon/Supabase 등) | 운영과 분리되지만 데이터가 외부로 나감. | 제공자별 상이(PostgreSQL 16/17 계열), 18.6과 불일치 | 로컬 0 | 로컬 0 | 무료 티어 전제이나 한도 초과·기능 제한 시 유료 전환 위험. 현재 금지 경계. | NOT_ELIGIBLE_NOW | medium | **not_eligible** |
| OPT-6 | Oracle VM Docker/Podman 컨테이너 PostgreSQL | 논리 격리(같은 VM 자원 공유). | postgres 이미지(버전 선택 가능) | 컨테이너 런타임+이미지+데이터 수백 MB 이상(추정) — VM 5.1GiB 여유에 추가 부담 | 컨테이너+데몬 — VM 10Gi 공유 | 오픈소스·0원 | NOT_ELIGIBLE_NOW | high | **not_eligible** |

### 4.2 선택지별 상세

#### OPT-0 — 운영 DB(dart) 직접 연결

- **요약**: 운영 PostgreSQL의 dart 데이터베이스를 그대로 테스트에 연결하는 안 — 검토 대상이 아니라 금지 기준선.
- **DB 엔진·버전**: PostgreSQL 18.6 (운영)
- **위치**: Oracle VM 운영 DB
- **격리**: 없음(운영 그 자체)
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — 해당 없음(금지) / 메모리 — 해당 없음(금지) / CPU — 해당 없음(금지) / 네트워크 — 운영 DB
- **비용**: 비용 문제가 아니라 금지 경계 위반
- **권한 경계**: 운영 DB 슈퍼/앱 권한 — 금지
- **현 승인 판정**: `PROHIBITED` — v8.25 §11 운영 DB 연결 반려 권고 · v8.28 §14 [8] 운영 DB 접속·쓰기 금지 · 운영 데이터 복제 금지
- **초기화·시드**: 해당 없음
- **복구·정리**: 해당 없음(실행 금지)
- **단점·위험**: 운영 데이터 오염·누출 위험 · 공시 저장·발송 경로 오작동 위험 · 승인 경계 명시 금지
- **54건 커버**: 실행 금지

#### OPT-1 — 샌드박스 PGlite 인메모리/임시 데이터 디렉터리 (기설치 재사용)

- **요약**: 이미 /workspace/pglite에 설치된 @electric-sql/pglite 0.6.0 + pglite-socket 0.3.0과 제품 저장소의 scripts/test-with-db.mjs(PGlite 127.0.0.1:5498)를 그대로 사용해 51개 파일을 실행하는 안. 신규 설치·VM 접촉·비용 0.
- **DB 엔진·버전**: PGlite(WASM PostgreSQL). 기존 데이터 디렉터리 PG_VERSION=19 확인. 운영 VM PostgreSQL 18.6과 동일 엔진 빌드 아님.
- **위치**: Pickle 샌드박스 /workspace (node 프로세스 내 WASM + 127.0.0.1:5498 로컬 소켓)
- **격리**: 물리적 완전 분리: 운영 VM과 다른 호스트·파일시스템·메모리. 외부 네트워크 호출 없음.
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — 기존 /workspace/pglite 57M 재사용. 실행 중 신규 쓰기: 메모리 모드 ~0, dataDir 모드 29–34M 관측(기존 gate-db 34M·gate-db2 30M). 상한 100MiB. / 메모리 — 테스트 node 프로세스당 약 150–400MB(추정). 샌드박스 3.84GiB 총/2.77GiB 가용 — 순차 실행(TEST_CONCURRENCY=1) 전제. / CPU — 4 vCPU 중 순차 1 프로세스. / 네트워크 — 127.0.0.1:5498 소켓만. 외부 egress 없음.
- **비용**: 기설치 오픈소스 재사용, 무료
- **권한 경계**: PGlite 단일 사용자(역할 구분 없음). 운영 자격증명·운영 데이터 불필요. DB role·GRANT·권한 경계 검증은 불가.
- **현 승인 판정**: `NO_NEW_INSTALL_NEEDED_BUT_PLAN_ONLY` — 기설치 PGlite 재사용이라 신규 설치 0. 다만 이번 승인은 '계획·설계만'이므로 실제 실행은 별도 승인 필요. 실행 시에도 advisory lock·버전·권한 한계로 '최종 권위' 아님.
- **초기화·시드**: PGlite.create() (메모리) 또는 dataDir 지정 / tests/fixtures/local-db-schema.sql(48,811B) 적용 + SET check_function_bodies=false / INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING / env: DATABASE_URL=postgres://postgres:postgres@127.0.0.1:5498/postgres, TEST_CLIENT_DATABASE_URL=동일, NODE_ENV=test, DART_TEST_PGLITE=1, SESSION_SECRET·TELEGRAM_BOT_TOKEN·GEMINI_API_KEY·DART_API_KEY는 가짜 값
- **복구·정리**: 프로세스 종료 시 메모리 DB 소멸 / dataDir 모드면 종료 후 디렉터리 삭제(실패 시에도) / 소켓 포트 5498 잔존 프로세스 확인
- **장점**: 신규 설치·승인 없이 즉시 사용 가능(이미 설치됨) · 운영 VM·운영 DB 접촉 0, 비용 0 · 제품 저장소에 검증된 게이트 스크립트(test-with-db.mjs)와 env 세트가 이미 존재 · 1차 예비 분류(어느 파일이 DB만 있으면 로드되는가)에 빠름
- **단점·위험**: PGlite는 pg_advisory_lock을 no-op 처리(2026-12-06 실측: dart-template 동시 재처리 1건 로컬 실패 → 실 Postgres CI 통과). 51개 중 12개 파일이 advisory lock 사용 · 단일 프로세스 소켓·연결 경합 한계(2026-12-11 기록: 154파일 병렬 실행에서 77건 실패·30분 정체) · drizzle-kit push가 PGlite에서 일부 표만 만들고 exit 0(스크립트 주석 실측) → 스키마 덤프 의존 · 운영 PostgreSQL 18.6과 버전·planner·제약 동작 미일치 가능 · DB role/권한 경계·동시성·잠금 동작을 검증하지 못함 → 54건 최종 통합검증 권위로 부적합 · 무거운 파일(admin-power-map-api 36 테스트 등) 타임아웃 위험
- **54건 커버**: 51개 파일 모두 로드·실행 가능. 단 advisory lock·권한 경계 동작은 권위 없음 → 결과는 '예비' 등급으로만 기록.

#### OPT-2 — 샌드박스 일회성 실 PostgreSQL 18 (별도 설치 승인 필요)

- **요약**: Pickle 샌드박스(/workspace)에 PostgreSQL 18 서버 바이너리만 설치해, /workspace/.tmp 아래 일회성 data dir로 127.0.0.1:55432(예시) 로컬 서버를 띄우고 51개 파일을 실행한 뒤 정지·삭제하는 안. 운영 VM·운영 DB와 물리적으로 완전 분리되면서 실제 PostgreSQL 18 동작을 검증.
- **DB 엔진·버전**: PostgreSQL 18.x (VM 18.6과 같은 주 버전; 설치 후 exact version 기록)
- **위치**: Pickle 샌드박스 /workspace/.tmp/p0c-pgdata (일회성) + 127.0.0.1:55432 / unix socket
- **격리**: 물리적 완전 분리(샌드박스 호스트·파일시스템·메모리). 운영 자격증명·운영 데이터 복제 0.
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — serverPackage=약 20–60MB (추정, 설치 전); initdbDataDir=약 40–60MB (추정, WAL 16MB 포함); schemaAndTestData=수십 MB 이하 (스키마 덤프 48KB·합성 fixture, 운영 데이터 복제 0); walCap=max_wal_size=64MB, min_wal_size=16MB, temp_file_limit=64MB; totalCap=1.0GiB 상한(경고 300MiB, 중단 600MiB); available=샌드박스 /workspace 224.2GiB 가용(12% 사용) / 메모리 — shared_buffers 128MB + 순차 테스트 프로세스 1개 약 200–400MB → 피크 1GiB 이하(추정). 샌드박스 3.84GiB 총/2.77GiB 가용. / CPU — 4 vCPU, 순차 실행(TEST_EACH=1, TEST_CONCURRENCY=1). / 네트워크 — 127.0.0.1:55432 / unix socket만. 외부 egress 없음.
- **비용**: 오픈소스 패키지, 무료. 유료 인프라 0.
- **권한 경계**: 테스트 전용 DB/역할(p0c_test) 생성, 해당 DB만 권한. ensure*Schema 런타임 DDL용 CREATE/ALTER 권한만 부여. SUPERUSER·운영 자격증명·운영 DB 접속 금지.
- **현 승인 판정**: `REQUIRES_SEPARATE_APPROVAL_FOR_SERVER_BINARY_INSTALL` — 현재 샌드박스에는 psql 등 PG18 클라이언트 도구만 있고 postgres·initdb·pg_ctl 서버 바이너리가 없다. 서버 패키지 설치는 '신규 서비스 설치'에 해당해 v8.28 §14 [5]·[8]의 별도 승인 대상.
- **초기화·시드**: initdb --auth=scram-sha-256(또는 로컬 소켓 trust) → 1회 / postgres -D <dataDir> -c listen_addresses=127.0.0.1 -c port=55432 -c fsync=off -c full_page_writes=off -c shared_buffers=128MB -c max_wal_size=64MB -c min_wal_size=16MB -c temp_file_limit=64MB -c statement_timeout=60000 -c idle_in_transaction_session_timeout=30000 -c log_destination=stderr / 배치마다: DROP SCHEMA public CASCADE; CREATE SCHEMA public; → psql -f dart/tests/fixtures/local-db-schema.sql → INSERT INTO dart_bot_settings (id) VALUES (1) ON CONFLICT DO NOTHING / 테스트: DATABASE_URL=postgres://p0c_test:<임시비번>@127.0.0.1:55432/p0c_test, TEST_CLIENT_DATABASE_URL=동일, NODE_ENV=test, SESSION_SECRET·TELEGRAM_BOT_TOKEN·GEMINI_API_KEY·DART_API_KEY=가짜 값, TELEGRAM_CHUNK_RETRY=off, DART_TEST_PGLITE 미설정, RUN_DART_GEMMA_LIVE_TESTS 미설정 / 실행: 파일별 node --experimental-strip-types --test --test-force-exit --import dart/tests/test-db-shim.mjs --test-timeout=300000 <file> (또는 test-gate 스크립트의 파일 목록만 지정해 순차 실행)
- **복구·정리**: 종료: pg_ctl -D <dataDir> -m fast stop (실패 시 SIGTERM→SIGKILL) / rm -rf <dataDir> 및 임시 로그 / 127.0.0.1:55432 LISTEN·잔존 postgres 프로세스 0 확인 / 실패·중단 시에도 동일 정리
- **장점**: 운영 VM·운영 DB와 물리·자원 완전 분리 · 실제 PostgreSQL 18 동작(advisory lock, 제약, DDL, 권한, 동시성) 그대로 검증 → 54건 최종 판정 권위 · 제품 CI가 쓰는 스키마 덤프·test-db-shim·게이트 목록을 그대로 재사용 · 운영 데이터 복제 0(합성 fixture만), 비용 0 · VM 디스크 5.1GiB 여유를 1바이트도 쓰지 않음
- **단점·위험**: 현재 서버 바이너리 부재 → 설치 별도 승인 필요. 샌드박스는 /etc/os-release·/var/lib/apt/lists가 없는 최소 이미지(apt-get 바이너리만 존재)라 apt 목록 갱신 또는 /workspace/.tmp에 포터블 바이너리 전개(루트 불필요) 중 방법을 승인 후 확정해야 함 · 설치 전이므로 패키지 용량·소요시간은 추정치 · 샌드박스 RAM 3.84GiB 제한 → 무거운 파일은 순차·파일별 timeout(360s)·테스트 timeout(300s) 필요 · VM 18.6과 minor 버전 차이 가능(설치 후 기록 필요)
- **54건 커버**: 51개 파일 전부 실행 가능. 54개 실패 행의 환경 원인(47 DATABASE_URL·6 ECONNREFUSED 5432·1 ECONNREFUSED 5499)을 직접 해소한다. 별도 승인이 현실적인 후보 중 '완전 분리 + 실서버' 유일 후보(OPT-4는 완전 분리이나 CI 변경·비용으로 부적격, OPT-3는 완전 분리 아님).

#### OPT-3 — Oracle VM 기존 격리 DB dart_ci_test 재사용 (PostgreSQL 18.6·역할 dart_test_runner)

- **요약**: 제품 CI가 이미 매 PR에서 쓰는 VM 로컬 PostgreSQL 18.6의 dart_ci_test(역할 dart_test_runner, 운영 dart DB 권한 없음)에 후보 트리를 올려 파일별로 실행하는 안. 추가 설치·비용 0이지만 운영 VM 자원을 공유.
- **DB 엔진·버전**: PostgreSQL 18.6 (운영과 동일)
- **위치**: Oracle VM 127.0.0.1:5432 / dart_ci_test, self-hosted runner oracle-dart2(local)
- **격리**: 논리 격리만(다른 DB·다른 역할, 운영 dart DB 접근 권한 없음). 물리 분리 아님: 같은 VM·같은 PG 클러스터·같은 루트 디스크·같은 CPU/RAM.
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — currentDb=dart_ci_test 13M (2026-12-23 옵스 보고서); estimatedAdded=스키마+합성 데이터 수십 MB(추정) + WAL 회전(클러스터 max_wal_size 1024MB 공유) + 임시파일(temp_file_limit=-1 무제한 위험); freeNow=VM / 5.1GiB 여유(83% 사용, 2026-12-28); danger=12-23 20:39 루트 100% ENOSPC → PG PANIC → dart-monitor 10.5초 중단 이력 / 메모리 — VM Mem 10Gi/가용 8.5Gi(2026-12-13 실측)+스왑 4GiB. shared_buffers 128MB. 운영 dart-monitor와 같은 호스트. / CPU — 2 vCPU arm64 공유 — 176파일 CI 게이트·운영 수집/발송과 경합. ci.yml 주석: parse-golden-corpus가 oracle-dart2(arm64)에서 202초(ubuntu 176초)로 파일 timeout 상향이 필요했다. / 네트워크 — VM 로컬 127.0.0.1:5432. 외부 egress 금지(테스트 fetch 목킹, RUN_DART_GEMMA_LIVE_TESTS 미설정, TELEGRAM_CHUNK_RETRY=off).
- **비용**: 기존 VM·self-hosted runner 재사용. GitHub Actions 무료 분 소모 없음.
- **권한 경계**: 역할 dart_test_runner는 운영 dart DB 접근 권한 없음(ci.yml 주석). dart_ci_test의 public 스키마만 DROP/CREATE. 단 클러스터·디스크 공유.
- **현 승인 판정**: `REQUIRES_SEPARATE_APPROVAL_PROHIBITED_NOW` — 현재 승인은 '운영 VM 대용량 쓰기 금지·운영 DB 접속 금지'다. dart_ci_test는 운영 DB가 아니지만 운영 VM 자원을 쓰므로 별도 명시 승인 없이는 실행 불가. 완전 분리 요건에도 미달.
- **초기화·시드**: ci.yml과 동일: psql "$DATABASE_URL" -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;' / DART_TEST_SETUP_SCHEMA=1로 local-db-schema.sql 재적재 + dart_bot_settings(id=1) / test-gate.mjs 또는 파일별 node --test + tests/test-db-shim.mjs
- **복구·정리**: 실행 후 public 스키마 리셋(운영 dart DB 무접촉 확인) / dart_ci_test 크기·pg_wal·/tmp 사용량 확인 / 디스크 사용률 80% 초과 시 즉시 중단·보고
- **장점**: 운영과 동일한 PostgreSQL 18.6 · 이미 CI가 쓰는 격리 DB·역할·스크립트가 존재(추가 설치 0) · 비용 0
- **단점·위험**: 운영 시스템(VM)과 물리 자원 공유 → ENOSPC·CPU 경합이 운영으로 전이될 수 있음 · 12-23 ENOSPC 사고 이력 + 현재 83%(5.1GiB 여유)로 여유가 얇음 · temp_file_limit=-1(무제한)·max_wal_size 1024MB 설정 그대로면 대형 테스트가 디스크를 밀어낼 위험 · 현 승인 경계(운영 VM 대용량 쓰기 금지) 위반 → 별도 승인 필요 · 요건 '완전 분리'에 부적합(논리 격리만)
- **조건부 승인 시 가드레일**: 실행 전 VM / 사용률 <80% 및 여유 ≥6GiB 확인, 아니면 실행 금지 · dart_ci_test 전용 role로만 접속, 운영 DATABASE_URL·자격증명 사용 0 · 단일 파일 순차 실행, 동시 CI·배포와 겹치지 않는 시간대 · 세션/역할에 temp_file_limit=64MB, statement_timeout=60s 설정 · 실행 중 5분마다 df 확인, >80% 또는 healthz 실패 시 즉시 중단 · dart-gemma-live 등 외부 opt-in 파일 제외, TELEGRAM_CHUNK_RETRY=off
- **54건 커버**: 실서버라 51개 파일 실행 가능. 단 완전 분리 아님·승인 필요·자원 위험.

#### OPT-4 — CI ephemeral service container (GitHub Actions hosted runner + postgres 서비스 컨테이너)

- **요약**: 호스팅 GitHub Actions 러너에서 `services: postgres:…` 컨테이너를 붙여 테스트하는 표준 패턴. 완전 일회성·격리이지만 제품 CI 워크플로 변경과 월 무료 Actions 분이 필요.
- **DB 엔진·버전**: postgres:16-alpine(또는 18 이미지 지정 가능). 현 CI 표준 18.6과 불일치 가능.
- **위치**: GitHub-hosted runner 일회성 VM + Docker service container
- **격리**: 완전 분리(일회성 러너·일회성 DB).
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — 러너 일회성 디스크 사용(VM 디스크 미사용) / 메모리 — 호스팅 러너 자원(모델별 상이) — 로컬 VM·샌드박스 무영향 / CPU — 호스팅 러너 / 네트워크 — GitHub 네트워크 의존. 저장소 체크아웃·pnpm 설치·이미지 pull 필요
- **비용**: 무료 한도(월 2,000분 등) 내 가능성 있으나 저장소 공개 여부·요금제에 따라 유료. 유료 인프라 사용은 별도 승인·현재 금지.
- **권한 경계**: GitHub Actions 시크릿/워크플로 권한 — 제품 저장소 변경 금지.
- **현 승인 판정**: `NOT_ELIGIBLE_NOW` — 제품 .github/workflows 변경은 v8.28 §14 [8] '제품 GitHub 변경·CI 변경 금지' 대상. 별도 승인 필요. 또한 ci.yml 주석(2026-12-18)이 무료 Actions 월 2,000분 절약을 위해 VM self-hosted로 전환한 상태 → 호스팅 러너 사용은 한도 소진·유료 전환 위험으로 '유료 인프라 금지' 경계에 닿음.
- **초기화·시드**: workflow `services:` postgres + health-cmd / schema DROP/CREATE + local-db-schema.sql 적용 / env는 test-gate와 동일한 가짜 값
- **복구·정리**: 잡 종료 시 러너·컨테이너 자동 폐기
- **장점**: 운영 VM·샌드박스 자원 미사용 · 재현 가능·일회성
- **단점·위험**: 제품 CI 워크플로 변경 필요(현재 금지) · 월 무료 Actions 분 소모(이미 절약 위해 self-hosted로 전환한 이력) · 외부 네트워크 의존 · postgres:16 이미지(기본)와 운영 18.6 버전 차이
- **54건 커버**: 실서버로 실행 가능하나 현재 승인 밖.

#### OPT-5 — 별도 무료 티어 관리형 DB (Neon/Supabase 등)

- **요약**: 외부 클라우드의 무료 티어 PostgreSQL에 임시 프로젝트를 만들어 연결하는 안.
- **DB 엔진·버전**: 제공자별 상이(PostgreSQL 16/17 계열), 18.6과 불일치
- **위치**: 외부 클라우드(네트워크 경유)
- **격리**: 운영과 분리되지만 데이터가 외부로 나감.
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — 로컬 0 / 메모리 — 로컬 0 / CPU — 제공자 / 네트워크 — 외부 인터넷 경유(테스트마다 원격 DB 왕복)
- **비용**: 무료 티어 전제이나 한도 초과·기능 제한 시 유료 전환 위험. 현재 금지 경계.
- **권한 경계**: 외부 계정 자격증명 관리·데이터 국외 전송 — 합성 데이터만이어도 위험.
- **현 승인 판정**: `NOT_ELIGIBLE_NOW` — 신규 외부 서비스 계정·네트워크 연결은 현재 승인 경계(외부 수집·호출 금지·신규 서비스 설치 금지) 밖. 무료 티어라도 약관·한도·유료 전환 위험.
- **초기화·시드**: 원격 프로젝트 생성 → 스키마 덤프 적용 → 테스트 → 프로젝트 삭제
- **복구·정리**: 원격 프로젝트 삭제·계정 연결 해제
- **장점**: 로컬 자원 0
- **단점·위험**: 신규 외부 계정·서비스(승인 밖) · 네트워크 의존·지연·무료 티어 일시정지·cold start · 버전 불일치 · 유료 전환·데이터 외부 전송 위험
- **54건 커버**: 실행 가능성은 있으나 승인 경계 위반.

#### OPT-6 — Oracle VM Docker/Podman 컨테이너 PostgreSQL

- **요약**: 운영 VM에 컨테이너 런타임을 설치해 postgres 컨테이너를 일회성으로 띄우는 안.
- **DB 엔진·버전**: postgres 이미지(버전 선택 가능)
- **위치**: Oracle VM 컨테이너
- **격리**: 논리 격리(같은 VM 자원 공유).
- **자원(디스크/메모리/CPU/네트워크)**: 디스크 — 컨테이너 런타임+이미지+데이터 수백 MB 이상(추정) — VM 5.1GiB 여유에 추가 부담 / 메모리 — 컨테이너+데몬 — VM 10Gi 공유 / CPU — VM 2 vCPU 공유 / 네트워크 — 이미지 pull용 외부 네트워크
- **비용**: 오픈소스·0원
- **권한 경계**: VM root/systemd 필요 — 운영 VM 변경.
- **현 승인 판정**: `NOT_ELIGIBLE_NOW` — VM에 docker·podman 미설치(옵스 보고서 확인) → 신규 서비스 설치 금지. 이미지·데이터로 VM 5.1GiB 여유를 더 압박.
- **초기화·시드**: 런타임·이미지 설치 → 컨테이너 기동 → 스키마 적용
- **복구·정리**: 컨테이너·이미지·볼륨 삭제
- **장점**: 실서버 PostgreSQL
- **단점·위험**: docker/podman 미설치 → 신규 서비스 설치(금지) · VM 디스크·CPU·RAM 공유로 운영 위험 · 영속 변경이 VM에 남음
- **54건 커버**: 실행 가능성 있으나 승인 경계·VM 위험.

### 4.3 기존 하네스 — 새로 만들 필요 없음

| 파일 | sha256 | 내용 |
|---|---|---|
| `dart/scripts/test-with-db.mjs` | `2b34f5227a368bda5c450c1630c8378d5aff0a278869439b656369b8ce494e74` | PGlite 127.0.0.1:5498 소켓 서버 기동 → tests/fixtures/local-db-schema.sql 적용 → dart_bot_settings(id=1) 시드 → node --test 실행. TEST_EACH=1로 파일별 프로세스, TEST_FILES로 목록 지정, TEST_CONCURRENCY 기본 1 |
| `dart/artifacts/api-server/scripts/test-gate.mjs` | `539af7603104be7bcf911b12ba3b0dadf5685a67a5b9ae683462e6da1f2388bf` | tests/gate-files.txt 목록을 파일별 프로세스로 순차 실행. DART_TEST_SETUP_SCHEMA=1이면 스키마 덤프 재적재. CI Test gate 스텝이 사용 |
| `dart/tests/test-db-shim.mjs` | `71cf830bb4e64b2985ca3a53897253b19d51c46f16d705ccc74dcd1e94506190` | 테스트 프로세스의 pg.Client 연결을 TEST_CLIENT_DATABASE_URL로 우회(앱 Pool은 영향 없음) |
| `dart/tests/gate-files.txt` | `b31ed0d85bfe9d925a69ecbb76e92e775569719ce02b5236f12ef008506ca682` | 이번 54건 중 33파일이 수록, 18파일은 미수록 |
| `dart/tests/fixtures/local-db-schema.sql` | `cc0f0bc164268b5b99680f4e7cae3c7fd0c9e0851b9a27fd50a9ec0e7b069165` | 48811B |
| `dart/.github/workflows/ci.yml` | `e68a34053eb5ef043c3918b748a49970af734eb65aaad39eb9957f946d54c0ad` | runs-on self-hosted linux arm64(oracle-dart2, 운영 VM 내부). VM 로컬 PostgreSQL 18.6 dart_ci_test(역할 dart_test_runner, 운영 dart DB 권한 없음). 매 실행 public 스키마 DROP/CREATE 후 DART_TEST_SETUP_SCHEMA=1 재적재. TEST_FILE_TIMEOUT_MS 360000, TEST_TIMEOUT_MS 300000 |

---

## 5. 안전 가드레일 (디스크 사용량·과거 ENOSPC 이력 반영)

### 5.1 현재 상태·사고 이력 (읽기 전용 재인용)

| 항목 | 값 |
|---|---|
| VM 루트 디스크(현재) | 30G 중 25G 사용 83% / 여유 5.1G / inode 4% (2026-12-28) |
| VM PG 데이터(2026-12-23 옵스 보고서) | dart 386M(운영), dart_shadow 328M, WAL 97M, dart_test 36M, dart_ci_test 13M; max_wal_size 1024MB, temp_file_limit=-1 |
| 과거 ENOSPC 사고 | 2026-12-23 20:39 KST 루트 100% → PostgreSQL checkpointer PANIC → dart-monitor 재기동(약 10.5초 HTTP 공백). 7일간 62.9%→100% 점증. |
| 샌드박스 | /workspace 254G 중 30G 사용 12% / 224.2GiB 여유 (2026-12-28 df -B1) |
| 조기 경고 부재 | pmie filesys.filling은 95% 초과+20분 예측에서만 경고 → 자체 조기 중단 기준 필요 |

### 5.2 가드레일 (다음 단계 실행 승인 시 적용)

| ID | 규칙 |
|---|---|
| G-01 | 지역 경계: DB 프로세스·데이터 디렉터리·로그는 Pickle 샌드박스 /workspace 하위에만 둔다. Oracle VM(/opt/dart-monitor, /var/lib/pgsql, /home/opc, /tmp, CI runner _work)에 쓰기 0. |
| G-02 | VM 경로 사용 금지(OPT-3 포함): 명시 승인 없이는 VM에서 테스트 DB 작업을 하지 않는다. 승인 시에도 실행 전 VM / 사용률 <80% 및 여유 ≥6GiB, 실행 중 80% 초과 시 즉시 중단. |
| G-03 | 용량 상한: 샌드박스 검증 환경 전체 ≤1.0GiB, DB 데이터 ≤256MiB, WAL max_wal_size=64MB·min=16MB, temp_file_limit=64MB. 경고 300MiB·중단 600MiB. |
| G-04 | 사전 여유 게이트: 실행 전 df /workspace 여유 ≥50GiB 및 가용 RAM ≥1.5GiB 확인, 미달 시 실행 중단. |
| G-05 | 운영 데이터 비접촉: 운영 DB dart 접속·덤프·복제 0. 운영 자격증명·운영 비밀번호·운영 DATABASE_URL 사용 금지. 테스트 전용 DB명 p0c_*·역할 p0c_test만 사용. |
| G-06 | 스키마·시드: 빈 DB에 tests/fixtures/local-db-schema.sql(48,811B)만 적용하고 유일한 시드 행 dart_bot_settings(id=1)만 삽입. 운영 데이터 행 복사 0. |
| G-07 | 런타임 DDL 권한: dart_disclosure_issues·dart_recovery_queue·dart_extraction_overrides와 dart_disclosures ALTER를 위해 해당 테스트 DB에만 CREATE/ALTER 권한. SUPERUSER 불필요·금지. |
| G-08 | 외부 호출 차단: 가짜 SESSION_SECRET·TELEGRAM_BOT_TOKEN·GEMINI_API_KEY·DART_API_KEY, TELEGRAM_CHUNK_RETRY=off, RUN_DART_GEMMA_LIVE_TESTS·NVIDIA_API_KEY 미설정. 가능하면 네트워크 egress 차단(unshare -n 등), 실발송·실수집·Gemini 호출 0. |
| G-09 | 실행 격리: 후보 트리는 .tmp의 불변 사본에서 실행(제품 저장소 /workspace/dart 무변경, 산출물은 새 downloads 폴더). 파일별 별도 프로세스 순차 실행(TEST_EACH=1, TEST_CONCURRENCY=1), 파일 timeout 360s·테스트 timeout 300s. |
| G-10 | 초기화·정리: 배치마다 스키마 리셋(DROP SCHEMA public CASCADE; CREATE SCHEMA public;) 후 재적재, 종료 시 DB 정지·데이터 디렉터리 삭제(성공·실패 무관), 포트·프로세스 잔존 0 확인. |
| G-11 | 감사 기록: 실행 명령·env 키 목록(값은 비밀 마스킹)·디스크 before/after·DB 크기·파일별 결과(TAP)·실패 목록을 남긴다. 비밀 값은 로그·보고서에 인용하지 않는다. |
| G-12 | 중단 트리거: ENOSPC·디스크 80% 초과·OOM kill·예상 외 외부 호출·운영 healthz 이상·같은 실패 2~3회 반복 시 즉시 중단하고 원인·대안을 보고한다. |
| G-13 | 판정 규율: 시험 재실행 전에는 어떤 54건도 PASS로 승격하지 않는다. 실행 후 각 행을 PASS / FAIL(원인 분류) / SKIP(사유) / STILL_BLOCKED로만 기록하고, '환경 확보'와 '정확성 PASS'를 구분한다. |

---

## 6. 권고 실행 계획 (다음 승인용)

**권고: (예비) OPT-1 PGlite → (최종) OPT-2 샌드박스 일회성 실 PostgreSQL 18. OPT-3 VM dart_ci_test는 '완전 분리' 미달·ENOSPC 위험으로 보류, OPT-4/5/6/0 부적격·금지.**

| 단계 | 선택지 | 별도 승인 | 내용 |
|---:|---|---|---|
| 1 | OPT-1 | 아니오 | 무설치·0원·샌드박스 PGlite로 51개 파일 예비 실행(참고용). advisory lock 12파일·권한 경계는 권위 불인정. 이번 작업은 계획만이므로 실제 실행은 별도 승인. |
| 2 | OPT-2 | 예 | 샌드박스에 PostgreSQL 18 서버 바이너리 설치(20–60MB 추정) 승인 요청 → 일회성 data dir·127.0.0.1:55432·상한 1GiB → 51개 파일·54개 실패 행 최종 재판정. |
| 3 | OPT-3 | 예 | OPT-2가 불가할 때만 명시 승인+가드레일 조건부. 완전 분리 아님. |

### 6.1 승인 요청 초안 (탭 한 번으로 올릴 수 있는 1문장)

> 샌드박스(/workspace)에 PostgreSQL 18 서버 바이너리 설치 + 일회성 격리 DB(data dir /workspace/.tmp/p0c-pgdata, 127.0.0.1:55432, 테스트 전용 role p0c_test, 스키마 local-db-schema.sql, 합성 fixture만)에서 D-03 54건(51파일)을 1회 재실행하고 결과를 파일별로 분류한다. 운영 VM·운영 DB 접속 0, 운영 데이터 복제 0, 외부 호출 0, 유료 인프라 0. 용량 상한 1.0GiB·종료 시 삭제.

### 6.2 실행 승인 시 절차(권고안 — 이번 작업에서는 실행하지 않음)

1. **사전 읽기 점검**: `/workspace` 여유 ≥50GiB, 가용 RAM ≥1.5GiB, 55432 포트 비점유, 후보 트리(`.tmp/d03_iso/dart` 등) 지문 확인. 실패 시 실행 중단.
2. **설치(승인 시)**: 샌드박스에만 PostgreSQL 18 서버 바이너리 설치. 버전 기록. VM에는 아무것도 쓰지 않음.
3. **일회성 DB 생성**: `/workspace/.tmp/p0c_pgdata_<ts>` `initdb` → `127.0.0.1:55432` 기동(`fsync=off`, `shared_buffers=128MB`, `max_wal_size=64MB`, `min_wal_size=16MB`, `temp_file_limit=64MB`, `statement_timeout=60s`) → `p0c_test` 역할/DB 생성(해당 DB만 권한).
4. **스키마·시드**: `DROP SCHEMA public CASCADE; CREATE SCHEMA public;` → `psql -f dart/tests/fixtures/local-db-schema.sql` → `INSERT INTO dart_bot_settings (id) VALUES (1)`.
5. **배치 실행(파일별 별도 프로세스·순차)**: 게이트 33파일(36행) 먼저 → 비게이트 18파일(18행). 파일마다 `--test --test-force-exit --import tests/test-db-shim.mjs --test-timeout=300000`, 파일 timeout 360s. env는 §3.1의 가짜 값 세트, `RUN_DART_GEMMA_LIVE_TESTS`·`NVIDIA_API_KEY` 미설정.
6. **기록**: 파일별 TAP 결과·소요시간·실패 원문, 실행 전후 `df`·DB 크기(`pg_database_size`)·WAL 크기. 54개 실패 행 각각을 `PASS | FAIL(원인) | SKIP(사유) | STILL_BLOCKED`로 매핑.
7. **정리**: `pg_ctl stop -m fast` → data dir·로그 삭제 → 포트·프로세스 잔존 0 확인(실패 시에도).
8. **판정 규율**: 실행으로 PASS가 확인된 행만 `ENVIRONMENT_BLOCKED` 해제 후보로 기록한다. FAIL은 원인 분류(제품 결함/기대 충돌/환경/타임아웃)를 별도로 남기며, 이 단계의 결론이 '제품 정확성 최종 승인'을 대신하지 않는다.

### 6.3 이번 작업에서 하지 않는 것

- 이번 산출에서 DB 생성·설치·테스트 재실행·운영 연결 0회
- VM SSH·VM 쓰기·GitHub/CI 변경 0회
- 유료 인프라 조회·가입 0회

---

## 7. 미확인·경계·남은 위험

1. OPT-2 서버 패키지 실제 용량·설치 소요시간·설치 가능 여부는 미설치 상태의 추정치다(샌드박스에 /etc/os-release·/var/lib/apt/lists 부재, apt-get 바이너리만 존재 → 승인 후 apt 또는 포터블 바이너리 중 확정 필요).
2. OPT-2 패키지가 정확히 PostgreSQL 18.6인지(또는 18.x minor)는 설치 후 확인 필요.
3. VM RAM 10Gi는 2026-12-13 실측(<PRODUCTION_VM_IP_REDACTED>)이며, 이후 사양 변경은 확인하지 않았다(옵스 보고서에 변경 기록 없음).
4. GitHub 저장소 공개 여부·Actions 무료 한도 잔량은 확인하지 않았다(OPT-4 비용 판단의 전제).
5. PGlite 0.6.0 내장 PostgreSQL의 정확한 마이너 버전은 기존 데이터 디렉터리 PG_VERSION=19 파일로만 확인했고, 실행 질의로 재확인하지 않았다(이번 작업 DB 기동 금지).
6. 51개 파일 중 18개는 gate-files.txt 밖이라 DB 제공 후에도 별도 사유(기대 충돌·레거시·타임아웃)로 FAIL할 수 있다 — 이번 계획은 원인을 예측하지 않으며 실행 후 판정한다.
7. 각 파일의 SQL 테이블 참조는 테스트 파일 본문 정적 탐지이며, 라우트·서비스 모듈 내부 SQL(예: admin-*-api가 호출하는 route)은 탐지 범위 밖이다.
8. 외부 네트워크 호출 여부는 정적 탐지(globalThis.fetch 목킹 여부)와 기존 게이트 설계 전제에 근거하며, 실제 egress 0은 실행 시 네트워크 차단으로 보장해야 한다.

---

## 8. 산출물 목록

| 파일 | 크기 | 내용 |
|---|---:|---|
| `00-P0C-ISOLATED-DB-TEST-PLAN.md` | (본 문서) | 계획·의존성 요약·선택지 비교·가드레일·권고 |
| `db-54-dependency-inventory.json` | 170,921 B | 54개 실패 행 전수 + 51개 파일별 의존성·지문·하네스·스키마·env·포트 |
| `env-options-matrix.json` | 44,953 B | 환경 7개 선택지 비교·자원·비용·경계·초기화·복구·가드레일·권고·미확인 |
| `SHA256SUMS.txt` | — | 위 3파일 지문(자기 자신 제외·비순환), 검증 전항목 OK |

### 8.1 입력 출처 지문

| 입력 | sha256 |
|---|---|
| DART 외부 독립 기술감사 v8.28 (`attachments/2026-12-28/Pasted text-0494977d34d64dda8d6473df84c47409.txt`) | `76a122e7d398c5c760cfbc66676ab89f19fdaa92f4753a461cf6dc3f9528a5e3` |
| RC2 전체 테스트 로그 (`downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log`) | `479347b0736bb04ba159809c5554cbc5211285de4ca875f3224d8aa1a85f12d8` |
| 다축 분류기 산출 (`downloads/d03-rc2-failure-classifier-fix-20261227/59-failures-multi-axis-rc2.json`) | `bc949902213d77a656d95cce76ae118df9ea4487e829f7209581c4b61f325e71` |
| 업무 근거표 (`downloads/d03-rc2-failure-classifier-fix-20261227/evidence-disposition-table.json`) | `5f3f751e04e218a9ada593cb814b23dbab4aba7774702af8ca520f228ccf841b` |
| 스키마 덤프 (`dart/tests/fixtures/local-db-schema.sql`) | `cc0f0bc164268b5b99680f4e7cae3c7fd0c9e0851b9a27fd50a9ec0e7b069165` |
| 게이트 목록 (`dart/tests/gate-files.txt`) | `b31ed0d85bfe9d925a69ecbb76e92e775569719ce02b5236f12ef008506ca682` |
| `dart/scripts/test-with-db.mjs` | `2b34f5227a368bda5c450c1630c8378d5aff0a278869439b656369b8ce494e74` |
| `dart/artifacts/api-server/scripts/test-gate.mjs` | `539af7603104be7bcf911b12ba3b0dadf5685a67a5b9ae683462e6da1f2388bf` |
| `dart/tests/test-db-shim.mjs` | `71cf830bb4e64b2985ca3a53897253b19d51c46f16d705ccc74dcd1e94506190` |
| `dart/.github/workflows/ci.yml` | `e68a34053eb5ef043c3918b748a49970af734eb65aaad39eb9957f946d54c0ad` |
| VM 디스크 옵스 보고서 (`downloads/dart-constitution-audit-20261221/ops-disk-enospc-20261223/01-vm-disk-root-cause-and-cleanup-plan.md`) | `3794c5c58cc2750fb48265889dc3666819a7e931489e0a7b6d1427747e88195d` |

### 8.2 재생성 명령 (기존 로그·파일만 사용, DB·설치 0회)

```sh
python3 /workspace/.tmp/d03_p0c_build_inventory.py
python3 /workspace/.tmp/d03_p0c_build_matrix.py
python3 /workspace/.tmp/d03_p0c_build_report.py
cd /workspace/downloads/d03-p0c-isolated-db-plan-20261228 && sha256sum -c SHA256SUMS.txt
```

---

## 9. 요약 카드 (보고용)

- **무엇**: `D-03` RC2 `ENVIRONMENT_BLOCKED` 54건 = **51개 파일**(47 파일 로드 + 3파일 개별 테스트 6 + 1 파일 최상위 연결). 게이트 수록 33파일·36행 / 게이트 밖 18파일·18행.
- **무엇이 필요한가**: 빈 격리 DB + `local-db-schema.sql`(45표 중 활성 31) + 런타임 DDL 3표 권한 + `dart_bot_settings(id=1)` 1행 + 가짜 키 env 세트. **운영 데이터 복제 0.**
- **어디서**: 샌드박스 `/workspace`가 224.2GiB 여유·3.84GiB RAM. 운영 VM은 83%(5.1G 여유)이고 12-23 100% ENOSPC로 PG PANIC·10.5초 중단 이력.
- **권고**: (예비·무설치) PGlite → (최종·설치 승인) 샌드박스 일회성 PostgreSQL 18. VM `dart_ci_test`는 조건부·완전 분리 미달, CI 컨테이너·무료 티어·VM Docker·운영 DB는 부적격·금지.
- **지금 필요한 결정**: 샌드박스 PostgreSQL 18 서버 바이너리 설치 + 일회성 DB 1회 검증 승인(§6.1 초안). 이번 산출은 계획만 했고 DB·설치·재실행 0회.
