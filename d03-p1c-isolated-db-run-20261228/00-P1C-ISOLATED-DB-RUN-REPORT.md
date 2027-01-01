# 00. D-03 P1-C — 샌드박스 격리 PostgreSQL 18 · DB54(51파일) 실검증 보고서

- 작성: 2026-12-28 (KST) · Pickle 샌드박스 전용 일회성 실행
- 승인 근거: `DART 외부 독립 기술감사 v8.29` §5·§11 [3] 반영 (2026-12-28 10:35 KST, hk 승인 완료)
- 범위: **샌드박스 한정 일회성 실 PostgreSQL 18(OPT-2) 설치·기동·`DB54`(51파일) 실검증·P1-B 연계(지시)·정리**
- 제품 기준: HEAD `2d06f5234018261301610ca72474a69fda299223` + 53파일 누적패치 `9621931b…` (제품 저장소 무변경)
- 산출물: 본 보고서, `db51-execution-results.json`, `resource-and-safety-log.json`, `head-baseline-results.json`, `logs/`(51 TAP 원문, 비밀번호 마스킹), `p1b-link/`, `scripts/`, `SHA256SUMS.txt`

> **한 줄 결론** — 격리 PG18.7에서 **51/51 파일이 로드·실행**됐고 테스트 **372개(316 PASS·55 FAIL·1 SKIP)**가 실제로 돌았다. 기존 `ENVIRONMENT_BLOCKED` 54행은 **PASS(해소) 41 · FAIL 12 · SKIP 1**로 재판정됐다. 게이트 33파일(36행)은 **35 PASS / 1 FAIL** — 실패 1건은 `dart-template`의 2테스트로, **제품 HEAD 빌드(72/72 PASS)에서는 통과하고 53파일 후보 패치에서는 실패하는 신규 회귀**다. 비게이트 11파일의 실패 53테스트는 **제품 HEAD 빌드에서도 동일하게 실패**한다(비게이트=CI 게이트 밖 기존 실패). P1-B 연계 키트는 **원본 그대로는 실 PG18에서 적재 불가(rc=3)**이며, 진단 사본에 3계열 8곳 수정 시 **74/74·64/64·`POINT_IN_TIME_COMPLETE`**로 통과했다.

---

## 1. 결과 요약

### 1.1 총괄 (게이트 33파일 / 비게이트 18파일 분리)

| 구분 | 파일 수 | 완전 통과(실패0·스킵0) | 실패 파일 | 스킵만 | 발견 테스트 | PASS | FAIL | SKIP | ENV_BLOCKED 행 | 행 PASS | 행 FAIL | 행 SKIP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **전체** | 51 | 38 | 12 | 1 | 372 | 316 | 55 | 1 | 54 | 41 | 12 | 1 |
| 게이트(33파일) | 33 | 32 | 1 | 0 | 233 | 231 | 2 | 0 | 36 | 35 | 1 | 0 |
| 비게이트(18파일) | 18 | 6 | 11 | 1 | 139 | 85 | 53 | 1 | 18 | 6 | 11 | 1 |

- **발견·실행 테스트 수 372** = 인벤토리 정적 `test()/it()` 수 372(게이트 233·비게이트 139)와 정확히 일치. 파일 로드 실패 0건(`DATABASE_URL must be set` 0, 파일 최상위 ECONNREFUSED 0).
- **54개 실패 행 해소(행 단위)**: 파일 수준(FILE) 35 PASS·12 FAIL·1 SKIP, 개별 테스트 수준(TEST) **6 PASS**.
  - TEST 수준 6행: `disclosure-issues` 4행·`p0-wiring` 1행·`sanity-invariant-gate` 1행 — 해당 파일 전체 통과(6/6·3/3·3/3)로 각 테스트명 PASS 확인.
- **SKIP 1행**: `dart-gemma-live.test.mjs` — `RUN_DART_GEMMA_LIVE_TESTS` 미설정으로 유일 테스트 skip(외부 호출 0). PASS 대신 SKIP으로 기록(P0C 계획 §2.4-3 일치).
- 실행 시간 합계 213.4초(파일별 프로세스, 순차). 최장: `sanity-invariant-gate` 42.3s, `power-map-source-verification` 34.3s, `dart-template` 27.9s.

### 1.2 핵심 발견 (요약)

1. **후보 패치 회귀(게이트)**: `dart-template.test.mjs` 70 PASS / **2 FAIL** — `정정 유상증자 원문은 현재 발행주식수·발행가·조달액·납입일을 구조화한다`(line 3057), `Gemini 실패에도 유상증자 원문 핵심 숫자를 저장 메시지에 유지한다`(line 3258). 두 건 모두 `issuePrice` 기대 `1387` → 실제 `null`. **제품 HEAD 빌드는 같은 파일 72/72 PASS** → 53파일 누적패치가 유발한 회귀(§5.1).
2. **실 PG에서 드러난 기존 실패(비게이트 11파일 53테스트)**: 제품 HEAD 빌드에서도 **동일 실패 집합** → 후보 패치 무관. 비게이트 18파일은 CI 게이트(`tests/gate-files.txt`) 밖으로 "아직 초록 아님" 상태(P0C 계획 §2.1). 이번 DB 확보로 처음 실측됐다.
3. **실 PG 고유 양상**: `admin-power-map-api`·`admin-reports-api`에서 요청 처리 중 500 + `statement_timeout`(57014, 15s) — `persistExtracted` 트랜잭션 안 `ensureDisclosureDispatchSchema` DDL 대기 중 한도 초과(§5.2). PGlite 단일연결에서는 재현되지 않던 유형.
4. **P1-B 연계 키트는 원본 그대로 실행 불가(rc=3)** — fixture 적재 SQL 오류 + 6개 CTE 쉼표 누락 + `Q-RECON-01` 컬럼 누락. 진단 사본에서 3계열 8곳만 고치면 **74/74 checks·64/64 blocks·`POINT_IN_TIME_COMPLETE`**(§6).

---

## 2. 환경·설치 (공식 배포 경로, 무루트·시스템 무변경)

### 2.1 사전 점검 (G-04)

| 항목 | 기준 | 실측 | 판정 |
|---|---|---|---|
| `/workspace` 여유 | ≥ 50 GiB | 224.1–224.8 GiB | PASS |
| 가용 RAM(MemAvailable) | ≥ 1.5 GiB | 2.47–2.61 GiB (실행 중 최저 1.585 GiB) | PASS |
| 포트 127.0.0.1:55432 | 비점유 | FREE (바인드 시험) | PASS |
| 호스트 | — | Linux 6.12 x86_64, 4 vCPU, MemTotal 3.84 GiB, `/workspace` 254G(12% 사용), `/etc/os-release`·`/etc/passwd` 없는 최소 컨테이너 이미지, uid 1000 | 기록 |

### 2.2 PostgreSQL 18.7 확보 — 공식 PGDG apt 저장소 .deb의 샌드박스 전개

- 샌드박스에는 psql 등 **클라이언트(PostgreSQL 18.7, Debian 18.7-1.pgdg13+5)** 만 있고 서버 바이너리(`postgres`/`initdb`/`pg_ctl`)가 없었고, 루트 권한·apt 목록·컴파일러도 없는 환경이다.
- 공식 배포 경로: `https://apt.postgresql.org/pub/repos/apt/dists/trixie-pgdg/main/binary-amd64/Packages.gz` (sha256 `134c510d…`)에서 `postgresql-18=18.7-1.pgdg13+5` 스탠자 확인 → `.deb` 내려받아 **Packages 인덱스 SHA256과 대조**, `dpkg-deb -x`로 `/workspace/.tmp/p1c-setup/sysroot`에 전개(시스템 패키지 설치·`dpkg` 등록 0회).
- 부족한 공유라이브러리는 공식 Debian trixie 인덱스(`Packages.xz` sha256 `be3d7d96…`)와 SHA256 대조 후 같은 방식으로 전개. `/etc/passwd`가 없는 환경 때문에 `libnss-wrapper`(Debian)로 가짜 passwd/group(uid 1000 `p1c`) 제공 — `initdb`의 `getpwuid(1000)` 실패 해결, 시스템 파일 무변경.

| 구성요소 | 출처 | 버전 | SHA256(인덱스 일치) |
|---|---|---|---|
| postgresql-18 (서버) | apt.postgresql.org trixie-pgdg main | 18.7-1.pgdg13+5 (7,372,720 B) | `c3c67b3eff04872768ba8f001dfd1c71486ec0f0c77d67afc0fe7943930ce3c7` |
| libicu76 | deb.debian.org trixie main | 76.1-4 | `c1bf762996de9ecba9b9d871e4928a8090f023a3e9e7fa3240b3d90f892a01dc` |
| libnuma1 | 〃 | 2.0.19-1 | `e578583f73f8208564e5035b18aa729c441fc7ecb389c666923552e123f4d655` |
| liburing2 | 〃 | 2.9-1 | `4b589c00c7a51172aace2cb2fb3d3ff32daf86c644023126dcfcaa840cc941ea` |
| libxslt1.1 | 〃 | 1.1.35-1.2+deb13u3 | `c8e5a745ca3afaa079b01e0c00d80a241101d1ab840407fcd4bb423de3326160` |
| libnss-wrapper | 〃 | 1.1.16-1 | `7f1c57d82bf64e31cc5bbd2e254a460c1236ce19f847fd0079839f28ae390ad9` |

### 2.3 일회성 격리 DB 기동

| 항목 | 값 |
|---|---|
| 엔진·버전 | **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)** on x86_64 — 운영 VM 18.6과 **minor +1** (기록 필요) |
| 데이터 디렉터리 | `/workspace/.tmp/p1c-pgdata` (initdb 40 MB → 실행 중 최대 138.1 MiB, 종료 후 삭제) |
| 주소 | `127.0.0.1:55432` · unix socket `/workspace/.tmp/p1c-run` (5432/5499 미접속) |
| 핵심 설정 | `shared_buffers=128MB`, `max_wal_size=64MB`, `temp_file_limit=64MB`, `listen_addresses=127.0.0.1`, `port=55432`, `fsync=off`, `full_page_writes=off`, `jit=off`, `timezone=Asia/Seoul` |
| 편차 1 | `min_wal_size=32MB` — PG18 `wal_segment_size=16MB` 제약(≥2×세그먼트)으로 P0C 계획의 16MB가 기동 거부(FATAL). 32MB로 조정 |
| 편차 2 | 전역 `statement_timeout` 미설정(0) — 파일별 300s timeout으로 상한 관리. 테스트 앱 풀은 자체 `options=-c statement_timeout=15000`(CI 하네스와 동일 조건) 유지 |
| 인증 | local trust(소켓), host 127.0.0.1 scram-sha-256. 슈퍼유저 `postgres`, 테스트 역할 `p0c_test`(LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE, DB 소유자) — 비밀번호는 `.tmp` 전용 파일(0600), 로그·보고서 인용 0(로그 마스킹) |
| DB·스키마 | `p0c_test` DB. `DROP SCHEMA public CASCADE; CREATE SCHEMA public AUTHORIZATION p0c_test;` 후 `tests/fixtures/local-db-schema.sql`(sha256 `cc0f0bc1…`)을 `SET check_function_bodies=false` 세션에서 적용(public 테이블 45개), 시드 `INSERT INTO dart_bot_settings (id) VALUES (1)` 1행 |
| 런타임 DDL | DB 소유자 권한으로 `ensureDisclosureIssuesSchema`·`ensureRecoverySchema`·`ensureExtractionOverridesSchema`·`ensureDisclosureDispatchSchema` 정상 동작(SUPERUSER 불필요) |

### 2.4 깨끗한 격리 사본·빌드 재현

- `git archive 2d06f5234018261301610ca72474a69fda299223` → `/workspace/.tmp/p1c-work/dart`에 전개 → `git apply -p1 cumulative-diff-from-product-head.patch`(53파일) 1회. `node_modules`는 `/workspace/dart` 설치본 심볼릭(대용량 복사 0).
- **51개 테스트 파일 SHA256 = 인벤토리 51/51 일치**. 하네스 지문 일치(`local-db-schema.sql cc0f0bc1…`, `test-db-shim.mjs 71cf830b…`, `gate-files.txt b31ed0d8…`, `test-gate.mjs 539af760…`, `test-with-db.mjs 2b34f522…`).
- `tsc -p tsconfig.json --noEmit` exit 0(출력 0B) → `node ./build.mjs` exit 0. 빌드 지문: `dart-client.mjs` **`8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f`**(동결과 바이트 일치), `service.mjs` `636080dc…`(경로 1곳 정규화 시 `9549d1ed…` 동결 일치). Node v22.14.0.
- **제품 HEAD 기준선 빌드**(회귀 귀속용): 같은 방식으로 `2d06f523`만 빌드 — `dart-client.mjs 692cf83c…`(=`/workspace/dart` 기존 dist와 일치), `service.mjs 94c73a6a…`. 1차 실행에서 실패한 12파일에만 같은 PG18에서 실행.

---

## 3. 실행 프로토콜·가드레일

### 3.1 파일별 실행 방식

```
cwd = <tree>/artifacts/api-server
node --experimental-strip-types --test --test-force-exit --test-reporter=tap \
     --import <tree>/tests/test-db-shim.mjs --test-timeout=300000 <relativeFile>
per-file subprocess timeout = 300s (killpg), 순차 1파일=1프로세스, 게이트 33파일 먼저 → 비게이트 18파일
```

- **환경변수(최소 세트, 가짜 값)**: `NODE_ENV=test`, `DATABASE_URL`=`TEST_CLIENT_DATABASE_URL`=`postgres://p0c_test:***@127.0.0.1:55432/p0c_test`, `SESSION_SECRET=dart-test-session-secret`, `TELEGRAM_BOT_TOKEN=123456789:dart-test-bot-token`, `GEMINI_API_KEY=dart-test-gemini-key`, `DART_API_KEY=dart-test-dart-key`, `TELEGRAM_CHUNK_RETRY=off`. `RUN_DART_GEMMA_LIVE_TESTS`·`NVIDIA_*`·`DART_TEST_PGLITE`·`DART_TEST_SETUP_SCHEMA` 미설정. 상속 env는 최소(셸 비밀키 `ORACLE_SSH_KEY_*`·`GH_TOKEN` 등은 자식에 전달하지 않음).
- **스키마 리셋**: DB 세션(배치) 시작마다 `DROP SCHEMA public CASCADE` → 스키마 덤프 → 시드.
- **egress 차단(G-08)**: 하네스 전용 preload `scripts/p1c_egress_guard.mjs`(`NODE_OPTIONS=--import`)로 **비루프백 `net.Socket.connect`를 즉시 `ENETUNREACH`** 처리(`unshare -n`과 같은 무출구 조건 모사). 127.0.0.1/::1/localhost·unix 소켓은 그대로. 테스트 파일 무변경.
  - 도입 경위: 가드 없이 처음 실행했을 때 `dart-template` 테스트 11이 테스트의 `globalThis.fetch` 목킹을 우회하는 공개 뷰어 `node:http` 요청(`https://dart.fss.or.kr/dsaf001/main.do`)에서 실제 네트워크 대기에 걸려 290초+ 정지 → 호출 상한 300초에 하네스가 종료. 이후 가드 적용으로 해당 요청은 즉시 ENETUNREACH(코드가 fallback 처리) → 파일 완주. 가드 후 이 파일 외 어떤 실패 로그에도 ENETUNREACH 흔적 없음(통과 파일 `security-chokepoints` 2회만 의도적 확인용).
- **샌드박스 제약**: 이 환경의 셸 도구는 호출마다 새 PID 네임스페이스가 생겨 백그라운드 데몬이 다음 호출로 생존하지 못한다. 그래서 **호출(배치)마다 DB 기동 → 스키마 리셋 → 남은 파일 순차 실행 → `pg_ctl -m fast stop`(매 배치 rc=0)** 하도록 오케스트레이션했다(입력: `scripts/run_p1c.py`).

### 3.2 자원·가드레일 실측 (`resource-and-safety-log.json`)

| 가드레일 | 기준 | 실측 | 판정 |
|---|---|---|---|
| 샌드박스 전체 용량(G-03) | ≤ 1.0 GiB | sysroot+pgdata+work 트리 합계 최대 **465,063,213 B = 0.433 GiB(43.3%)** | PASS |
| DB 데이터 디렉터리(WAL·임시 포함) | ≤ 256 MiB 목표, 경고 300 / 중단 600 MiB | 최대 **144,787,109 B = 138.1 MiB** (경고 미달) | PASS |
| `/workspace` 여유 | ≥ 50 GiB | 최저 240,630,116,352 B(224.10 GiB), 종료 후 241,349,263,360 B(224.78 GiB) | PASS |
| MemAvailable | ≥ 1.5 GiB | 최저 1,701,597,184 B(1.585 GiB) (테스트 프로세스 1개 순차) | PASS |
| 프로세스·포트 잔존 | 0 | 종료 후 포트 55432 FREE, 데이터 디렉터리 삭제, `postmaster.pid` 없음(정상 정지) | PASS |
| 300초 호출 강제 종료 | — | 1회(위 egress 가드 도입 전 `dart-template` 대기) → 다음 기동 시 정상 crash recovery 후 계속. 최종 배치들은 전부 정상 정지 | 기록 |

### 3.3 절대 금지 경계 준수

| 금지 항목 | 준수 |
|---|---|
| 운영 VM·운영 DB·운영 자격증명·운영 데이터 복제 | **0회** (VM·운영 DB 접속 없음, 스키마 DDL·합성 fixture만) |
| 시스템 상시 서비스 등록·전역 설정 변경 | **0회** (`.deb`는 `dpkg-deb -x`로 `/workspace/.tmp` 전개만, 루트/`dpkg` 설치 없음) |
| 유료 서비스·실제 발송/수집 | **0회** (가짜 키, `RUN_DART_GEMMA_LIVE_TESTS` 미설정, `TELEGRAM_CHUNK_RETRY=off`, egress guard) |
| 기존 5432·5499 fallback | **0회** (127.0.0.1:55432 + 유닉스 소켓만) |
| 제품 저장소(`/workspace/dart`, `rhk103/dart`) 변경 | **0건** — HEAD `2d06f523…`, tree `95eee996…`, status `?? BLOCKED.md`·`?? reports/`(기존) 작업 전후 동일 |
| 테스트 기대값 완화 | **0건** — 테스트 파일 수정 0, 51/51 SHA256 인벤토리 일치 |

---

## 4. DB54 51파일 실행 결과

### 4.1 파일별 결과 (1파일=1행, 실행 순서)

판정: PASS=로드·전체 통과(실패0·스킵0), SKIP=스킵만, FAIL=실패 있음. `HEAD`열은 1차 실패 12파일에 대한 제품 HEAD 빌드 재실행 결과.

| # | 파일 | 게이트 | 발견 | P | F | S | 초 | 판정 | HEAD 기준 |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | `test/admin-auth-api.test.mjs` | Y | 2 | 2 | 0 | 0 | 6.179 | **PASS** | — |
| 2 | `test/admin-correction-repair-api.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.716 | **PASS** | — |
| 3 | `test/admin-issuance-result-repair-api.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.314 | **PASS** | — |
| 4 | `test/admin-price-impact-api.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.365 | **PASS** | — |
| 5 | `test/dart-template.test.mjs` | Y | 72 | 70 | 2 | 0 | 27.872 | **FAIL** | PASS(72) |
| 6 | `test/disclosure-issues.test.mjs` | Y | 6 | 6 | 0 | 0 | 0.516 | **PASS** | — |
| 7 | `test/document-source.test.mjs` | Y | 3 | 3 | 0 | 0 | 2.771 | **PASS** | — |
| 8 | `test/gemini-usage-api.test.mjs` | Y | 4 | 4 | 0 | 0 | 0.665 | **PASS** | — |
| 9 | `test/impact.test.mjs` | Y | 9 | 9 | 0 | 0 | 0.315 | **PASS** | — |
| 10 | `test/p0-wiring.test.mjs` | Y | 3 | 3 | 0 | 0 | 0.264 | **PASS** | — |
| 11 | `test/power-map-officer-report-filter.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.314 | **PASS** | — |
| 12 | `test/extraction-overrides-db.test.mjs` | Y | 4 | 4 | 0 | 0 | 0.264 | **PASS** | — |
| 13 | `test/collect-missing-d7.test.mjs` | Y | 2 | 2 | 0 | 0 | 1.266 | **PASS** | — |
| 14 | `test/public-feed-scope.test.mjs` | Y | 2 | 2 | 0 | 0 | 0.465 | **PASS** | — |
| 15 | `test/stored-message-defects-api.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.314 | **PASS** | — |
| 16 | `test/disclosure-dispatch.test.mjs` | Y | 10 | 10 | 0 | 0 | 6.38 | **PASS** | — |
| 17 | `test/sanity-invariant-gate.test.mjs` | Y | 3 | 3 | 0 | 0 | 42.327 | **PASS** | — |
| 18 | `test/admin-events-counts.test.mjs` | Y | 1 | 1 | 0 | 0 | 0.364 | **PASS** | — |
| 19 | `test/dispatch-guards.test.mjs` | Y | 11 | 11 | 0 | 0 | 0.465 | **PASS** | — |
| 20 | `test/dispatch-cp-repair.test.mjs` | Y | 7 | 7 | 0 | 0 | 0.464 | **PASS** | — |
| 21 | `test/dispatch-v01-v08.test.mjs` | Y | 6 | 6 | 0 | 0 | 0.364 | **PASS** | — |
| 22 | `test/dilution-unified.test.mjs` | Y | 7 | 7 | 0 | 0 | 0.364 | **PASS** | — |
| 23 | `test/withdrawal-display.test.mjs` | Y | 4 | 4 | 0 | 0 | 0.314 | **PASS** | — |
| 24 | `test/public-sort.test.mjs` | Y | 7 | 7 | 0 | 0 | 0.364 | **PASS** | — |
| 25 | `test/security-chokepoints.test.mjs` | Y | 6 | 6 | 0 | 0 | 0.865 | **PASS** | — |
| 26 | `test/security-batch2.test.mjs` | Y | 8 | 8 | 0 | 0 | 4.822 | **PASS** | — |
| 27 | `test/dispatch-state-machine.test.mjs` | Y | 10 | 10 | 0 | 0 | 1.116 | **PASS** | — |
| 28 | `test/company-name-search-api.test.mjs` | Y | 2 | 2 | 0 | 0 | 0.865 | **PASS** | — |
| 29 | `test/d009-ui-chain.test.mjs` | Y | 5 | 5 | 0 | 0 | 0.364 | **PASS** | — |
| 30 | `test/batch2-collection-stability.test.mjs` | Y | 12 | 12 | 0 | 0 | 0.314 | **PASS** | — |
| 31 | `test/partial-document-l.test.mjs` | Y | 6 | 6 | 0 | 0 | 2.218 | **PASS** | — |
| 32 | `test/prospectus-category-label-n.test.mjs` | Y | 4 | 4 | 0 | 0 | 0.217 | **PASS** | — |
| 33 | `test/correction-parent-candidate-h.test.mjs` | Y | 12 | 12 | 0 | 0 | 0.364 | **PASS** | — |
| 34 | `test/admin-company-profile-api.test.mjs` | N | 6 | 1 | 5 | 0 | 4.422 | **FAIL** | F5/P1 |
| 35 | `test/admin-dashboard-api.test.mjs` | N | 4 | 2 | 2 | 0 | 1.018 | **FAIL** | F2/P2 |
| 36 | `test/admin-digests-api.test.mjs` | N | 1 | 1 | 0 | 0 | 0.314 | **PASS** | — |
| 37 | `test/admin-disclosure-search-api.test.mjs` | N | 1 | 0 | 1 | 0 | 0.364 | **FAIL** | F1/P0 |
| 38 | `test/admin-events-api.test.mjs` | N | 16 | 13 | 3 | 0 | 17.747 | **FAIL** | F3/P13 |
| 39 | `test/admin-power-map-api.test.mjs` | N | 36 | 7 | 29 | 0 | 17.802 | **FAIL** | F29/P7 |
| 40 | `test/admin-reports-api.test.mjs` | N | 5 | 2 | 3 | 0 | 15.5 | **FAIL** | F3/P2 |
| 41 | `test/admin-sessions-api.test.mjs` | N | 4 | 3 | 1 | 0 | 0.465 | **FAIL** | F1/P3 |
| 42 | `test/capital-ledger-phase2.test.mjs` | N | 15 | 10 | 5 | 0 | 0.615 | **FAIL** | F5/P10 |
| 43 | `test/collection-runs-api.test.mjs` | N | 5 | 3 | 2 | 0 | 6.476 | **FAIL** | F2/P3 |
| 44 | `test/company-name-history-display.test.mjs` | N | 1 | 0 | 1 | 0 | 0.314 | **FAIL** | F1/P0 |
| 45 | `test/dart-gemma-live.test.mjs` | N | 1 | 0 | 0 | 1 | 0.314 | **SKIP** | — |
| 46 | `test/dispatch-state-series2.test.mjs` | N | 8 | 8 | 0 | 0 | 0.515 | **PASS** | — |
| 47 | `test/gemini-usage.test.mjs` | N | 15 | 15 | 0 | 0 | 0.264 | **PASS** | — |
| 48 | `test/parallel-paths-series3.test.mjs` | N | 3 | 3 | 0 | 0 | 0.264 | **PASS** | — |
| 49 | `test/power-map-backfill-isolation.test.mjs` | N | 6 | 5 | 1 | 0 | 7.377 | **FAIL** | F1/P5 |
| 50 | `test/power-map-source-verification.test.mjs` | N | 8 | 8 | 0 | 0 | 34.279 | **PASS** | — |
| 51 | `test/value-domain-persist.test.mjs` | N | 4 | 4 | 0 | 0 | 0.214 | **PASS** | — |

### 4.2 54개 ENVIRONMENT_BLOCKED 행 재판정 요약

| 수준 | PASS(해소) | FAIL | SKIP | 합 |
|---|---:|---:|---:|---:|
| FILE(파일 로드 차단/최상위 연결) | 35 | 12 | 1 | 48 |
| TEST(개별 테스트 연결) | 6 | 0 | 0 | 6 |
| **합계** | **41** | **12** | **1** | **54** |

- FAIL 12행 = 게이트 1(`dart-template`) + 비게이트 11. 전부 FILE 수준 행이며, 각각 §5의 원인으로 분류.
- TEST 수준 6행(`disclosure-issues` 4·`p0-wiring` 1·`sanity-invariant-gate` 1)은 모두 PASS. 개별 행 매핑은 `db51-execution-results.json`의 `failureRowOutcomes`(54항목)에 1행=1객체로 수록.

### 4.3 실패 12파일 원인 분류 (상세는 §5)

| 파일 | 게이트 | 실패/전체 | 대표 실패 지점 | 분류 | HEAD 동일? |
|---|---:|---:|---|---|---|
| `test/dart-template.test.mjs` | Y | 2/72 | line 3057·3258 `issuePrice` 1387→null | **후보 패치 회귀(신규)** | **아니오(HEAD 72/72 PASS)** |
| `test/admin-company-profile-api.test.mjs` | N | 5/6 | 시장데이터·후보비교·성능(2865.9ms) 등 | 기존(비게이트) | 예(5/6 동일) |
| `test/admin-dashboard-api.test.mjs` | N | 2/4 | KST 경계 deepEqual·휴일 fixture 누락 | 기존(비게이트) | 예(2/4 동일) |
| `test/admin-disclosure-search-api.test.mjs` | N | 1/1 | items total 기대 1→실제 0 | 기존(비게이트) | 예(1/1 동일) |
| `test/admin-events-api.test.mjs` | N | 3/16 | 재처리/Gemini 전용 필터, CSV 파일명 `admin-events-2026-12-28.csv`(기대 `admin-events.csv`) | 기존(비게이트) | 예(3/16 동일) |
| `test/admin-power-map-api.test.mjs` | N | 29/36 | 다수 의미 불일치 + `statement_timeout` 15s로 500(테스트3) | 기존(비게이트) | 예(29/36 동일) |
| `test/admin-reports-api.test.mjs` | N | 3/5 | 정책·정정·탐색 deepEqual + 테스트3 `statement_timeout` 15s로 500 | 기존(비게이트) | 예(3/5 동일) |
| `test/admin-sessions-api.test.mjs` | N | 1/4 | x-forwarded-for IP 세션 기록 기대 1→0 | 기존(비게이트) | 예(1/4 동일) |
| `test/capital-ledger-phase2.test.mjs` | N | 5/15 | 표 파싱·잔액 재계산·pending_review 기대→verified | 기존(비게이트) | 예(5/15 동일) |
| `test/collection-runs-api.test.mjs` | N | 2/5 | 오류 분류 deepEqual, 재시도 기대 100→200 | 기존(비게이트) | 예(2/5 동일) |
| `test/company-name-history-display.test.mjs` | N | 1/1 | 결과 `[]` | 기존(비게이트) | 예(1/1 동일) |
| `test/power-map-backfill-isolation.test.mjs` | N | 1/6 | 격리 필터 기대 true→false | 기존(비게이트) | 예(1/6 동일) |

### 4.4 실패 55테스트 전수 목록 (파일별, 1테스트=1행)

**`test/dart-template.test.mjs` — 2 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 정정 유상증자 원문은 현재 발행주식수·발행가·조달액·납입일을 구조화한다 | Expected values to be strictly equal: / null !== 1387 / expected: 1387 / actual: ~ | test/dart-template.test.mjs:3038 |
| 2 | Gemini 실패에도 유상증자 원문 핵심 숫자를 저장 메시지에 유지한다 | issuePrice should retain its DART source value after Gemini fails / null !== 1387 / expected: 1387 / actual: ~ | test/dart-template.test.mjs:3079 |

**`test/admin-company-profile-api.test.mjs` — 5 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 기업 프로필은 종목코드 우선·기업명 fallback과 타임라인 연결을 반환한다 | Expected values to be strictly equal: / 2000000 !== null / expected: ~ / actual: 2000000 | test/admin-company-profile-api.test.mjs:96 |
| 2 | 최신 시장 데이터 성공·실패에 따라 시가총액 출처와 값이 반환된다 | Expected values to be strictly equal: / + actual - expected / + 80000000 / expected: 1234567890 / actual: 80000000 | test/admin-company-profile-api.test.mjs:221 |
| 3 | 정정 보고서 상세 API는 잘못된 날짜와 여러 원본 후보의 비교 불가 사유를 반환한다 | Expected values to be strictly equal: / + actual - expected / + '현재 공시와 비교할 이전 공시를 저장된 공시에서 찾지 못했습니다.' / expected: '원본 공시 후보가 여러 건이라 비교 대상을 확정할 수 없습니다.' / actual: '현재 공시와 비교할 이전 공시를 저장된 공시에서 찾지 못했습니다.' | test/admin-company-profile-api.test.mjs:290 |
| 4 | 대량 기업 프로필은 요약을 DB에서 집계하고 페이지 데이터만 반환한다 | '기업 프로필 응답이 너무 느립니다: 2865.9ms' / expected: true / actual: false | test/admin-company-profile-api.test.mjs:381 |
| 5 | 만기전사채취득은 최초 라벨 대신 공시 유형으로 표시하고 정정 금액은 누계에서 제외한다 | Expected values to be strictly deep-equal: / + actual - expected / [ | test/admin-company-profile-api.test.mjs:500 |

**`test/admin-dashboard-api.test.mjs` — 2 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 인증된 관리자 대시보드는 KST 자정 경계의 이벤트·Gemini 사용량과 OpenAPI 계약을 반환한다 | Expected values to be strictly deep-equal: / + actual - expected / + undefined | test/admin-dashboard-api.test.mjs:214 |
| 2 | 인증된 대시보드는 공휴일 휴무 사유와 평일 미실행 누락 판정을 날짜별로 반환한다 | 'dashboard should include the fixture holiday' / expected: true | test/admin-dashboard-api.test.mjs:437 |

**`test/admin-disclosure-search-api.test.mjs` — 1 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 공시탐색 검색·필터·페이지네이션은 격리 fixture의 items와 total을 정확히 반환한다 | Expected values to be strictly equal: / 0 !== 1 / expected: 1 / actual: 0 | test/admin-disclosure-search-api.test.mjs:108 |

**`test/admin-events-api.test.mjs` — 3 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 재처리 전용 이벤트 필터는 원래 실패·제외 이벤트를 제외하고 최신 실패 원인을 유지한다 | Expected values to be strictly deep-equal: / + actual - expected / [ | test/admin-events-api.test.mjs:242 |
| 2 | Gemini 사용량 기록 장애 전용 필터는 재처리 이력과 구분해 JSON·CSV에서 같은 이벤트만 반환한다 | The input did not match the regular expression /Gemini 사용량 기록 저장 실패/. Input: / '"이벤트시각(KST)","상태","회사명","공시 제목","접수번호","법인코드","종목코드","공시일","접수일","제출인","원천 법인명","원천 제목","사유","최근 실패 사유","반복 횟수","재처리 횟수","재처리 실패 횟수","최근 재처리 시각","최근 실패 시각","해결 / '"2036-09-15 00:00:00","실패","Task 29 관리자 이벤트 테스트 법인","Gemi | test/admin-events-api.test.mjs:456 |
| 3 | 재처리 이력 CSV는 현재 필터·집계와 접수번호 없는 원천 식별정보를 함께 내보낸다 | Expected values to be strictly equal: / + actual - expected / + 'attachment; filename="admin-events-2026-12-28.csv"' / expected: 'attachment; filename="admin-events.csv"' / actual: 'attachment; filename="admin-events-2026-12-28.csv"' | test/admin-events-api.test.mjs:956 |

**`test/admin-power-map-api.test.mjs` — 29 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 세력지도 관리자 입력 관계는 감사 이력·출처 표식과 필터를 유지한다 | The expression evaluated to a falsy value: / assert.ok(manualEdge) / expected: true | test/admin-power-map-api.test.mjs:293 |
| 2 | 세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다 | Expected values to be strictly equal: / 500 !== 200 / expected: 200 / actual: 500 | test/admin-power-map-api.test.mjs:356 |
| 3 | 확정 원본의 명시 철회 공시와 정정 금액 0원은 철회 관계로 표시한다 | The expression evaluated to a falsy value: / assert.ok(inferredEdge) / expected: true | test/admin-power-map-api.test.mjs:432 |
| 4 | 세력지도 관계는 기본 3건만 보내고 검색어와 선택한 관계의 전체 근거를 보존한다 | Expected values to be strictly equal: / + actual - expected / + '유상증자 결정 근거 10' / expected: '유상증자 결정 근거 13' / actual: '유상증자 결정 근거 10' | test/admin-power-map-api.test.mjs:519 |
| 5 | 세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다 | The expression evaluated to a falsy value: / assert.ok(edge) / expected: true | test/admin-power-map-api.test.mjs:571 |
| 6 | 사업보고서 임원·대표자가 동일 주체 후보·검색·병합에 포함된다 | Expected values to be strictly equal: / + actual - expected / + 'organization' / expected: 'person' / actual: 'organization' | test/admin-power-map-api.test.mjs:658 |
| 7 | 동일명 임원은 전체 생년월일이 같은 경우만 자동 병합한다 | Expected values to be strictly equal: / + actual - expected / + 'organization' / expected: 'person' / actual: 'organization' | test/admin-power-map-api.test.mjs:797 |
| 8 | 임원 동일인 후보는 원문 겸직을 교차확인하고 생년월일 충돌을 우선 분리한다 | The expression evaluated to a falsy value: / assert.ok(sourceCrosscheck) / expected: true | test/admin-power-map-api.test.mjs:993 |
| 9 | 세력지도는 원문 근거가 있는 주식 보유 수량·비율·변동을 별도 관계로 표시한다 | The expression evaluated to a falsy value: / assert.ok(edge) / expected: true | test/admin-power-map-api.test.mjs:1529 |
| 10 | 집계 주주 라벨은 지도·검색·병합 후보에서 빠지지만 원문과 실제 주체명은 유지한다 | The expression evaluated to a falsy value: / assert.ok(fundingNames.has(legitimateSimilarName)) / expected: true / actual: false | test/admin-power-map-api.test.mjs:1575 |
| 11 | 세력지도는 5% 이상만 표시하고 명시된 특수관계인 지분을 대표주주로 합산한다 | The expression evaluated to a falsy value: / assert.ok(groupEdge) / expected: true | test/admin-power-map-api.test.mjs:1773 |
| 12 | 공식 상장사명과 일치하면 종목코드 누락 행도 동일 회사 노드로 연결한다 | The expression evaluated to a falsy value: / assert.ok(graph.nodes.some((node) => / node.id === `company:${stockCode}` && node.type === "company")) / expected: true / actual: false | test/admin-power-map-api.test.mjs:2053 |
| 13 | 유일한 영문 약자와 한글 음차 사명은 자동 병합한다 | '[]' / expected: true | test/admin-power-map-api.test.mjs:2129 |
| 14 | 비상장 법인 음차 후보를 모든 이름 검색에 표시하고 기존 분리 병합을 검토 대상으로 합친다 | '[]' / expected: true | test/admin-power-map-api.test.mjs:2226 |
| 15 | 시장 재분류 뒤에도 과거 회사 병합을 조직에 이어 붙이고 주요시장 병합은 유지한다 | The expression evaluated to a falsy value: / assert.ok(nonprimaryMergeNode) / expected: true | test/admin-power-map-api.test.mjs:2373 |
| 16 | 세력지도는 명시된 투자 주체를 회사 간 1·2단계 관계와 근거 공시로 반환한다 | 금융사 현재명·영문명·과거 명칭은 지도에서 숨겨져야 한다 / + actual - expected / + [ | test/admin-power-map-api.test.mjs:2626 |
| 17 | 동일명 자동 병합은 개인·메이저 금융사를 병합하고 금융사는 지도에서 숨긴다 | Expected values to be strictly equal: / 2 !== 3 / expected: 3 / actual: 2 | test/admin-power-map-api.test.mjs:3481 |
| 18 | 주체 검색은 같은 데이터 revision의 후보 스냅샷을 재사용한다 | Expected values to be strictly equal: / null !== 'HIT' / expected: 'HIT' / actual: ~ | test/admin-power-map-api.test.mjs:3589 |
| 19 | 동일명 상장사는 회사 종류 안에서 자동 병합하고 지도에는 통합 노드로 표시한다 | Expected values to be strictly equal: / 'MISS' !== 'HIT' / expected: 'HIT' / actual: 'MISS' | test/admin-power-map-api.test.mjs:3627 |
| 20 | 법인 표기는 개인 힌트를 덮고 공식 상장사명과 같은 코드 누락 행은 자동 병합한다 | Expected values to be strictly equal: / + actual - expected / + 'organization' / expected: 'company' / actual: 'organization' | test/admin-power-map-api.test.mjs:3728 |
| 21 | 법인 형태별 회사는 자동 병합하고 생년월일 없는 개인 중복은 검토 후보에 남긴다 | The expression evaluated to a falsy value: / assert.ok(candidates.autoMergeEligibleCount >= 1) / expected: true / actual: false | test/admin-power-map-api.test.mjs:3942 |
| 22 | 이미 나뉜 법인 형태별 병합도 동일명 후보로 보여주고 하나로 합친다 | Expected values to be strictly equal: / 1 !== 2 / expected: 2 / actual: 1 | test/admin-power-map-api.test.mjs:4086 |
| 23 | 사모투자 주체는 공백·호수 표기·법적 형태가 달라도 분리된 병합을 후보로 다시 묶는다 | Expected values to be strictly equal: / 3 !== 4 / expected: 4 / actual: 3 | test/admin-power-map-api.test.mjs:4207 |
| 24 | 동일명 자동 병합은 혼합 종류 그룹을 종류별로 집계하고 병합한다 | The expression evaluated to a falsy value: / assert.ok(after.candidates.some((candidate) => candidate.name === "혼합 자동병합 회귀 대상")) / expected: true / actual: false | test/admin-power-map-api.test.mjs:4334 |
| 25 | 동일 이름이 회사와 조직으로 나뉘어도 자동 병합 후보로 묶는다 | Expected values to be strictly equal: / 2 !== 4 / expected: 4 / actual: 2 | test/admin-power-map-api.test.mjs:4457 |
| 26 | 여러 원문 배치의 전체 후보 수와 300건 초과 자동 병합 대상을 정확히 계산한다 | Expected values to be strictly equal: / 0 !== 300 / expected: 300 / actual: 0 | test/admin-power-map-api.test.mjs:4529 |
| 27 | 일반 공시와 최대주주 연쇄추적은 발행사 식별 문맥이 달라도 같은 노드를 사용한다 | direct disclosures and both sides of the ownership chain must share one issuer node / 2 !== 1 / expected: 1 / actual: 2 | test/admin-power-map-api.test.mjs:4638 |
| 28 | 혼합 종류 주체는 후보에 표시하고 종류 수정 후 검색·수동 병합할 수 있다 | Expected values to be strictly equal: / + actual - expected / + 'organization' / expected: 'mixed' / actual: 'organization' | test/admin-power-map-api.test.mjs:4735 |
| 29 | 검색 결과에서 주체의 병합 상태를 확인하고 서로 다른 이름·종류 병합을 취소할 수 있다 | Expected values to be strictly equal: / + actual - expected / + 'organization' / expected: 'person' / actual: 'organization' | test/admin-power-map-api.test.mjs:4840 |

**`test/admin-reports-api.test.mjs` — 3 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 영향도 정책 저장 후 목록 필터·정렬과 상세 등급이 현재 정책을 따른다 | Expected values to be strictly deep-equal: / + actual - expected / { | test/admin-reports-api.test.mjs:214 |
| 2 | 원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다 | Expected values to be strictly equal: / 500 !== 200 / expected: 200 / actual: 500 | test/admin-reports-api.test.mjs:324 |
| 3 | 공시탐색 필터 조합·영향도 정렬·페이지네이션 결과가 유지된다 | Expected values to be strictly deep-equal: / + actual - expected / + [] | test/admin-reports-api.test.mjs:430 |

**`test/admin-sessions-api.test.mjs` — 1 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 로그인하면 접속 IP(x-forwarded-for 첫 값)와 접속 기기를 세션에 기록한다 | Expected values to be strictly equal: / 0 !== 1 / expected: 1 / actual: 0 | test/admin-sessions-api.test.mjs:255 |

**`test/capital-ledger-phase2.test.mjs` — 5 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 정기보고서 미상환 전환사채 표 — 코드 표에서 회차·잔액·전환가를 읽고 합계 행은 뺀다 | Expected values to be strictly equal: / false !== true / expected: true / actual: false | test/capital-ledger-phase2.test.mjs:109 |
| 2 | 잔액 재계산 멱등 — 같은 입력으로 두 번 계산해도 같은 값(음수는 0으로 만들지 않는다) | Expected values to be strictly equal: / 0 !== 1500000000 / expected: 1500000000 / actual: 0 | test/capital-ledger-phase2.test.mjs:269 |
| 3 | 불일치 검증 — 정기보고서 잔액과 수시공시 누적이 어긋나면 접수번호·금액·차액을 문장으로 남긴다 | Expected values to be strictly equal: / + actual - expected / + 'verified' / expected: 'pending_review' / actual: 'verified' | test/capital-ledger-phase2.test.mjs:303 |
| 4 | 불일치 검증 — 잔액보다 큰 차감, 발행총액 충돌, 전환가능주식수 산식 오차 | Expected values to be strictly equal: / + actual - expected / + 'verified' / expected: 'pending_review' / actual: 'verified' | test/capital-ledger-phase2.test.mjs:362 |
| 5 | 불일치 보류 — 원장 잔액보다 큰 차감이면 값을 덮지 않고 pending_review 사유를 남긴다 | Expected values to be strictly equal: / + actual - expected / + 'partial' / expected: 'pending_review' / actual: 'partial' | test/capital-ledger-phase2.test.mjs:648 |

**`test/collection-runs-api.test.mjs` — 2 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | DART 빈 응답·API·인증·제한 오류는 분류된 실행 기록으로 저장된다 | Expected values to be strictly deep-equal: / + actual - expected / { | test/collection-runs-api.test.mjs:154 |
| 2 | 첫 페이지를 다시 읽는 관리자 재시도는 이미 발송된 접수번호를 건너뛰고 성공 결과를 기록한다 | Expected values to be strictly equal: / 200 !== 100 / expected: 100 / actual: 200 | test/collection-runs-api.test.mjs:300 |

**`test/company-name-history-display.test.mjs` — 1 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 과거 사명 이력: 인증 잠금·최신 1개 정렬·전체 이력 열람 | '[]' / expected: true | test/company-name-history-display.test.mjs:99 |

**`test/power-map-backfill-isolation.test.mjs` — 1 FAIL**

| # | 실패 테스트 | 오류 요약 | 위치 |
|---:|---|---|---|
| 1 | 세력지도 전용 공시는 지도에는 포함되고 일반 목록·대시보드·Telegram 모음에서는 제외된다 | The expression evaluated to a falsy value: / assert.ok(dashboard.recentReports.some((report) => report.receiptNo === normalReceipt)) / expected: true / actual: false | test/power-map-backfill-isolation.test.mjs:136 |

---

## 5. 신규 실패 원인 정밀 기록

### 5.1 후보 패치 회귀 — `test/dart-template.test.mjs` 2건 (게이트)

- **실패**: `정정 유상증자 원문은 현재 발행주식수·발행가·조달액·납입일을 구조화한다`(dart-template.test.mjs:3057) 및 `Gemini 실패에도 유상증자 원문 핵심 숫자를 저장 메시지에 유지한다`(line 3258). 두 건 모두 `document.structured.issuePrice` / `issuePrice should retain its DART source value after Gemini fails`: **expected 1387, actual null**.
- **입력 XML**(테스트 내 인라인): `1. 신주의 종류와 수` 표의 `정정 전/정정 후` 구조, `보통주식 (원) … 1,387`(정정 후) — 나머지 필드(`exactIssuanceName` 일반공모 유상증자, fundingAmount 1,999,999,907, newShares 1,441,961, existingShares 5,276,050, paymentDate)는 통과하고 **가격만 null**.
- **격리 재현**: ① 후보 빌드에서 위 2테스트만 `--test-name-pattern` 단독 실행 → 동일 실패(파일 내 다른 테스트·동시성 무관) ② **제품 HEAD 빌드(패치 0) 같은 2테스트 포함 파일 전체 72/72 PASS** ③ 나머지 11개 실패 파일은 HEAD에서 후보와 **실패 테스트 집합이 완전 동일**(programmatic 비교 same_notOk=True).
- **귀속**: 53파일 누적패치(`cumulative-diff-from-product-head.patch`)가 유발한 회귀. 패치에서 발행가액 추출·역할 게이트 계열이 바뀐 흔적: `parse/structured-align.ts`의 `alignIssuePriceWithFunding` — 종전 "문서 어딘가 같은 숫자"에서 **`supportsIssuePrice(unit, scope, evidence, documentText)` 또는 확정 전환가액 일치** 일 때만 `issuePrice` 채움(주석 v2.2.5 REV224-M03·EXT-V224-14), `parse/structured-fields/funding.ts`·`parse/pricing-discount.ts` 등 가격 증거 모듈 추가. `정정 후` 칸의 `보통주식 (원) 1,387`이 새 역할·범위 게이트에서 발행가 증거로 인정되지 않은 것으로 보인다.
- **미규명(남은 것)**: 8단계 패치 체인 중 어느 단계에서 처음 깨졌는지는 단계별 빌드 재실행(비셋)으로 확정하지 않았다. 또한 `supportsIssuePrice` 입력(evidence/scope/decisions) 중 어느 조건이 1,387을 탈락시켰는지의 라인 단위 추적은 제품 코드 수정 단계에서 확인 필요. **테스트 기대값·테스트 파일은 수정하지 않았다.**

### 5.2 비게이트 11파일 53건 — 실 PG에서 드러난 기존 실패(제품 HEAD 동일)

- 전 파일이 `tests/gate-files.txt` 밖(비게이트)이며, 제품 HEAD 빌드에서 **같은 개수·같은 테스트명이 실패**했다 → 53파일 패치 유발 아님. RC2 실행에서는 `DATABASE_URL` 부재로 파일이 아예 로드되지 않아 보이지 않던 실패다. CI 정본 게이트(176파일)에도 없어 CI 초록 여부와 무관.
- **실 PG 고유 관측(2건)**: `admin-power-map-api` 테스트3(`:396`, POST `/api/admin/power-map/disclosures/…/extraction-corrections`)과 `admin-reports-api` 테스트3(`:379`)이 **HTTP 500** — 서버 로그 `DatabaseError 57014 "canceling statement due to statement timeout"` at `ensureDisclosureDispatchSchema` ← `persistExtracted` 트랜잭션(응답시간 15,007ms). 앱 풀의 `options=-c statement_timeout=15000`(CI 하네스와 같은 값)에 DDL 대기가 걸린 것으로, PGlite(단일 연결 직렬화)에서는 나타나지 않는 실 PG 특유 양상. 락 보유 세션·대기 원인을 라인 단위로 확정하지는 않았다.
- **나머지 유형**(실패 메시지 요약, 오류 어느 것도 egress guard(ENETUNREACH)와 무관 — 실패 로그에서 ENETUNREACH 0건): 응답 필드/필터/집계의 기대 불일치(예: `admin-events` CSV `Content-Disposition`이 `admin-events-2026-12-28.csv`로 날짜 접미 — 실행일 2026-12-28 기준), `admin-dashboard` KST 자정 경계·휴일 fixture 누락, `admin-disclosure-search` total 0(기대 1), `company-name-history-display` `[]`, `capital-ledger-phase2` 표 파싱·`pending_review`→`verified`, `collection-runs-api` 오류 분류·재시도 200(기대 100), `admin-sessions` x-forwarded-for IP 미기록, `power-map-backfill-isolation` 필터 불일치, `admin-company-profile` 시장데이터 값·비교 후보 안내·대량 프로필 응답 2865.9ms(성능 임계 초과 — 샌드박스 CPU 영향 가능).
- 전수 55개 테스트명·오류 요약은 §4.4 및 `db51-execution-results.json`의 각 파일 `run.notOkTests`, TAP 원문 `logs/`.

---

## 6. P1-B 합성 검증 연계 (`pg18_link`)

P1-B 완료 통지에 따라 정리 전 같은 격리 PG18.7 인스턴스(127.0.0.1:55432, DB `d03_p1b_verify`)에서 `downloads/d03-p1b-scanner-remediation-20261228/pg18_link/run_pg18_verify.sh`를 실행했다. **P1-B 원본 폴더는 변경하지 않았다**(진단 수정은 `.tmp` 사본에서만 수행).

### 6.1 원본 키트 그대로 실행 — 실패(rc=3)

- `[2/3] load fixture: pg18_fixture_v2.sql` 단계에서 중단:
  - `pg18_fixture_v2.sql:187` — `ERROR: column "g.g" must appear in the GROUP BY clause or be used in an aggregate function` (LINE 5: `SELECT g,`)
  - 원인: 1..1200 `INSERT … SELECT`의 상관 스칼라 서브쿼리 `(SELECT jsonb_agg(jsonb_build_object(…, 'checkedValue', CASE WHEN g % 60 = 0 … END)) FROM generate_series(1,6) k)`가 **집계 인자 안에서 바깥 `g` 참조** → 실 PostgreSQL 거부. 최소 재현 쿼리로 동일 오류 확인(같은 참조를 집계 밖으로 빼면 통과).
- 결과 JSON 미생성. 로그: `p1b-link/01-original-kit-run.log`.

### 6.2 진단 사본에서 확인된 추가 결함과 수정(원본 미변경)

| # | 위치 | 결함 | 진단 수정 |
|---:|---|---|---|
| 1 | `pg18_fixture_v2.sql` line 165–176 | `jsonb_agg(... CASE WHEN g % 60 = 0 ...)` — 상관 집계에 바깥 `g` 참조 | `CASE WHEN g % 60 = 0 THEN (SELECT jsonb_agg(... 'checkedValue',1000000) ...) ELSE (SELECT jsonb_agg(... 5000000000 ...)) END`로 이동(1곳) |
| 2 | `readonly-query-plan-v2.sql` `Q-K01-02/03/04/05/06`·`Q-K06-07` | CTE 사이 **쉼표 누락** — `)
s AS (` / `)
t AS (` → 구문 오류 `syntax error at or near "s"/"t"` | `),
s AS (` / `),
t AS (`(6곳) |
| 3 | `readonly-query-plan-v2.sql` `Q-RECON-01` | **`object_known_rows` 집계 컬럼 누락**(다른 페이지 쿼리엔 존재) → recon shapeCounts.object_known_rows=0 → `RECONCILIATION_MISMATCH / SHAPE_TOTAL_object_known_rows(1201)!=RECON(0)` | 다른 블록과 같은 `extracted ?| ARRAY[...]::text[]` 술어로 컬럼 추가(1곳) |

- 단계별 진단: 수정 1만 → fixture 적재 통과, 58/64 블록 OK·6블록 구문 오류로 B-SCAN 예외 (`02-…log`). 수정 1+2 → **64/64 블록 OK**, 스캔 완주하나 recon 불일치로 `RECONCILIATION_MISMATCH` (`03-…log`). 수정 1+2+3 → **전부 통과** (`04-…log`). 패치 diff: `p1b-link/diagnostic-patches.diff`.

### 6.3 진단 사본(3계열 8곳 수정) 실행 결과 — PASS

| 항목 | 결과 |
|---|---|
| 실행 | `rc=0`, allPassed **true**, checks **74/74**, blocks **64/64**, elapsed 7.6s |
| verdict | **`POINT_IN_TIME_COMPLETE`** (pointInTimeComplete true; reasons `SNAPSHOT_BOUNDED_BY_FIXED_UPPER_ID`, `NO_CHANGE_DETECTED`, `RECONCILIATION_OK`) |
| 스캔 | pagesCommitted 3(data 2·terminal 1), scannedCountTotal **1,209**, findingsTotal 10,830·kept 10,830, statementsExecuted 230 |
| 형상 분류(recon=shapeTotals 일치) | sql_null·json_null·json_array·json_string·json_number·json_boolean·object_empty·object_unknown_keys 각 **1** + object_known **1,201** |
| 절단·재분할 | `Q-K07-06`: page_size **2000→1000→500** (resplitEvents 2회, truncatedQueries `Q-K07-06`, findingTotals 7,200→6,000) 후 전건 보존 |
| 대표 findings | Q-K00-01 **8**, Q-K00-02 **2**, Q-K01-01 **1,200** (검증 초기 실행에서도 동일) |
| 변경 감지 | changeCheck finding_total 0, changed_ids [], available true (extracted_updated_at 기준) |
| 결과 파일 | `p1b-link/pg18-verify-result.DIAGNOSTIC-PATCHED.json` |

**해석**: P1-B v2 SQL·`PopulationScanner` 로직은 실 PG18에서 기대값대로 동작한다. 원본 키트가 통과하려면 위 3계열 8곳(코드 생성 산출물)을 P1-B 원본에 반영해야 한다. 진단 사본 수정은 P1-C 산출물이 아니며 P1-B 원본 파일은 그대로다.

---

## 7. 한계·미확인·남은 위험

1. **후보 패치 회귀 1건(게이트)**: `dart-template` 2테스트 — 정확한 도입 패치 단계와 `supportsIssuePrice` 탈락 조건은 비셋·라인 추적으로 확정하지 않았다. 제품 수정·재검증 필요.
2. **비게이트 11파일 53건**: HEAD에서도 동일 실패임을 확인했을 뿐, 각 실패가 제품 결함인지 시험 기대 충돌인지의 판정은 이번 범위 밖이다(비게이트 후속 과제). 실 PG 전용 `statement_timeout` 500 2건은 원인 세션·락 추적이 더 필요하다.
3. **버전 차이**: 샌드박스 PG **18.7** vs 운영/CI **18.6** (minor +1). planner·제약 동작의 동등성은 major 일치 수준으로만 확인.
4. **egress 차단 조건**: 실제 CI VM은 인터넷 가능. 샌드박스는 G-08에 따라 egress를 ENETUNREACH로 차단했다. `dart-template` 테스트 11은 원래 공개 뷰어 실 HTTP 호출로 외부 의존이 있는 테스트이며, 차단 상태에서도 해당 테스트를 포함해 70/72가 통과했다(실패 2건은 §5.1 가격 파싱 회귀와 무관하게 재현됨).
5. **판정 규율**: 위 PASS 41행은 "환경 장벽 해소 + 테스트 통과"이며 제품 정확성 최종 승인을 대신하지 않는다. FAIL 12행은 원인별로 기록했을 뿐 기대값을 완화하지 않았다.
6. **HEAD 기준선 범위**: 제품 HEAD 재실행은 1차 실패 12파일에만 수행(비실패 파일은 후보에서 전건 통과).

---

## 8. 산출물·재현·정리 확인

| 파일 | 내용 |
|---|---|
| `00-P1C-ISOLATED-DB-RUN-REPORT.md` | 본 보고서 |
| `db51-execution-results.json` | 51파일 결과(테스트 수·P/F/S·시간·TAP 요약·실패 테스트·HEAD 비교·로그 경로), 54행 재판정 매핑(`failureRowOutcomes`), 환경·프로토콜·총괄 |
| `resource-and-safety-log.json` | 사전점검, 자원 샘플 64건(최소·최대), 상한 대비 실측, 배치별 stop rc, egress guard·비정상 종료·금지경계 준수 |
| `head-baseline-results.json` | 제품 HEAD 빌드 12파일 재실행 결과(회귀 귀속 근거) |
| `logs/` | 51파일 TAP 원문(비밀번호 `***` 마스킹) |
| `p1b-link/` | P1-B 원본 실행 로그·진단 단계별 로그·진단 패치 diff·진단 결과 JSON |
| `scripts/` | 오케스트레이터 `run_p1c.py`, egress guard `p1c_egress_guard.mjs`, 환경 `pgenv.sh`, 본 보고서 생성기 `build_report.py` |
| `SHA256SUMS.txt` | 자기 자신 제외 전 항목 체크섬(비순환) |

- **정리 확인**: DB 정지(`pg_ctl -m fast stop` rc=0, `postmaster.pid` 없음) → `/workspace/.tmp/p1c-pgdata`·`p1c-setup`·`p1c-run`·`p1c-work`·`p1c-work-head` 삭제 → 포트 55432 FREE → `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`·tree `95eee996c889d0c798efe51148efaf2d13bf49b8`·status `?? BLOCKED.md`·`?? reports/`(작업 전과 동일) 확인. `/workspace` 여유 224.78 GiB.
- 재현 요지: PGDG `packages.gz` → `postgresql-18_18.7-1.pgdg13+5_amd64.deb` + libs + `libnss-wrapper` `dpkg-deb -x` 전개 → `initdb`(nss-wrapper env) → `postgresql.conf` 설정 → `pg_ctl start` → `p0c_test` 역할·DB·스키마·시드 → `run_p1c.py`(파일별 프로세스) → `pg_ctl stop` → 삭제.
