# D-03 P2-R1-C | pg18_link — 격리 PostgreSQL 18.7 실검증·17,401행 부하 측정 키트 (v4)

- 대상: `D-03 P2-R1-C` 오염 모집단 조사기 완전성 판정 교정 (`EXT-P2-03` MAJOR · v8.31 §5)
- 엔진: **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)** on x86_64 — 일회성 격리 인스턴스 `127.0.0.1:55437`
- DB: `d03_p2r1c_verify`(합성 fixture 1,209행) · `d03_p2r1c_load`(합성 fixture 17,401행). **운영 DB 접속 0건**.
- 산출물:
  - `pg18-verify-result.json` — 22 시나리오(기존 S01~S11 14건 + 신규 N1~N8 8건) · **128 체크 · 128/128 PASS**
  - `load-measure-result.json` — 합성 17,401행 부하 실측(L1~L4) · **모든 체크 PASS**
  - `logs/` — 실행 로그

## 1. 구성 파일

| 파일 | 역할 |
|---|---|
| `pg18_fixture_v4.sql` | 격리 합성 fixture 1,209행 (P2-B v3 fixture 와 동일 — v4 SQL 은 컬럼만 추가) |
| `pg18_fixture_load_17401.sql` | 격리 합성 부하 fixture **17,401행**(전부 비픽스처·합성값): 정상 17,390 + 비정상 형상 8 + 구조 이상 1 + 정상 2. gateIssues hold 10행(1700 배수) → finding 110건 |
| `psql_source_v4.py` | `PsqlSource`(다중 독립 psql 조회 = bounded) + `PsqlSingleSessionSource`(psql 1프로세스·REPEATABLE READ READ ONLY 1트랜잭션 = 단일 스냅샷). 모든 필수 SQL 결과의 `txn_*` 실행 토큰 파싱, 시험용 `exec_raw()`·`force_reconnect()` |
| `verify_v4_on_pg18.py` | 시나리오 러너 S01~S11 · N1~N8 (`--scenarios all` 또는 쉼표 선택, 결과 병합 저장) |
| `run_pg18_verify_v4.sh` | 한 호출 안에서 PG 기동 → 검증 → 정지(trap) |
| `load_measure_17401.py` / `run_load_17401.sh` | 17,401행 부하 실측(L1~L4) — SQL 호출 수 · 소요시간 · 최대 메모리 · 임시 공간 · 재시도 · 결과 보존/재개 |

## 2. PostgreSQL 18.7 확보·기동 절차 (무루트·시스템 무변경)

1. 공식 PGDG 인덱스 `https://apt.postgresql.org/pub/repos/apt/dists/trixie-pgdg/main/binary-amd64/Packages.gz`
   에서 `postgresql-18=18.7-1.pgdg13+5` 확인 후 `.deb` 내려받아 SHA256 대조:
   - `postgresql-18_18.7-1.pgdg13+5_amd64.deb` — `c3c67b3eff04872768ba8f001dfd1c71486ec0f0c77d67afc0fe7943930ce3c7`
2. Debian trixie 인덱스(`https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz`)에서
   아래 라이브러리 `.deb` 를 SHA256 대조 후 함께 전개:
   - `libicu76 76.1-4` `c1bf762996de9ecba9b9d871e4928a8090f023a3e9e7fa3240b3d90f892a01dc`
   - `libnuma1 2.0.19-1` `e578583f73f8208564e5035b18aa729c441fc7ecb389c666923552e123f4d655`
   - `liburing2 2.9-1` `4b589c00c7a51172aace2cb2fb3d3ff32daf86c644023126dcfcaa840cc941ea`
   - `libxslt1.1 1.1.35-1.2+deb13u3` `c8e5a745ca3afaa079b01e0c00d80a241101d1ab840407fcd4bb423de3326160`
   - `libnss-wrapper 1.1.16-1` `7f1c57d82bf64e31cc5bbd2e254a460c1236ce19f847fd0079839f28ae390ad9`
3. `dpkg-deb -x` 로 `/workspace/.tmp/d03_r1c/pg_setup/sysroot` 에만 전개(시스템 설치·dpkg 등록 0).
   `/etc/passwd` 가 없는 컨테이너라 `libnss-wrapper` 로 임시 passwd/group(uid 1000) 제공.
4. `initdb -D /workspace/.tmp/d03_r1c/pgdata -U postgres --auth=trust --encoding=UTF8 --locale=C` →
   `postgresql.conf`: `listen_addresses='127.0.0.1'`, `port=55437`, `unix_socket_directories=<tmp>/pg_run`,
   `shared_buffers=64MB`, `max_wal_size=64MB`, `min_wal_size=32MB`, `temp_file_limit=64MB`, `fsync=off`,
   `full_page_writes=off`, `jit=off`, `timezone='Asia/Seoul'`.
5. 작업 종료 후 `pg_ctl -m fast stop` 로 정지하고 `/workspace/.tmp/d03_r1c/` 전체 삭제(임시 공간 정리).

## 3. 시나리오와 기대 결과

### 기존 회귀 (P2-B v3 PG18 키트 14건 유지)

| 시나리오 | 무엇을 검증 | 기대 판정 |
|---|---|---|
| S01 | bounded 다중 독립 조회 기준선 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` (+ 유효 모집단 MATCH) |
| S02 | 단일 스냅샷(REPEATABLE READ READ ONLY 1트랜잭션) | `POINT_IN_TIME_COMPLETE` (+ 465 필수 SQL 토큰 일치·xact_start 동일) |
| S03 | 단일 스냅샷 + 스캔 중 외부 커밋 | `POINT_IN_TIME_COMPLETE` + `externalChangeAfterSnapshot=True` |
| S04 | bounded + 스캔 중 기존 행 변경(재확인) | `BOUNDED_SCAN_NO_DRIFT_DETECTED` + 유효 모집단 MATCH |
| S05 | bounded + 조사 시작 전 시작 tx 의 조사 중 커밋 | `RESIDUAL_DRIFT` (유효 모집단 CONTENT_VERSION_MISMATCH) |
| S06 | 전체 1,209행 중 마커 1행만 존재 | `POINT_IN_TIME_UNVERIFIED` |
| S06b | 마커 일부 null (809/1,209) | `POINT_IN_TIME_UNVERIFIED` |
| S07 | 마커 컬럼·값은 있으나 트리거 없음 | `POINT_IN_TIME_UNVERIFIED` |
| S08 | 스캔 중 `is_fixture` false→true | `RECONCILIATION_MISMATCH` |
| S09 | 행 수·최소·최대 동일, 중간 ID 집합 변경 | `RECONCILIATION_MISMATCH` |
| S09b | 동일 페이지 규칙별 원본 내용 변경 | `INCOMPLETE` |
| S10a | 결과 보존 1회 실패 → 재시도 성공 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` |
| S10b | 결과 보존 실패 반복 → 재시도 상한 초과 | `INCOMPLETE` |
| S11 | 필수 규칙 1개 누락 | `INCOMPLETE` |

### v4 신규 반례 N1~N8 (EXT-P2-03)

| 시나리오 | 무엇을 검증 | 기대 판정 |
|---|---|---|
| N1 | 재확인된 A행(마커 갱신) + 설명되지 않은 B행(마커 미갱신 내용 변경) 혼합 | `RESIDUAL_DRIFT` (유효 모집단 CONTENT_VERSION_MISMATCH) |
| N2 | 공유 스냅샷 내부 내용 지문 불일치 | `CONTENT_VERSION_MISMATCH` (COMPLETE 금지) |
| N3 | 내용 지문 대조 자료 누락 (행별 지문 / 대조 해시) | `CONTENT_COVERAGE_UNVERIFIED` (공유 스냅샷이어도) |
| N4 | 필수 규칙 증거 누락 직접 호출 | `INCOMPLETE` (COMPLETE 금지) |
| N5 | 같은 연결 중간 트랜잭션 재시작(COMMIT; BEGIN — 스냅샷 토큰 동일, xact_start 변경) | 즉시 중단 → `INCOMPLETE` |
| N6 | 세션 교체(재접속) · 중간 커밋 · 롤백 | `TRANSACTION_SESSION_MISMATCH` → `INCOMPLETE` |
| N7 | 결과 보존 실패 · 부분 커밋 롤백 · 응답 유실 후 중복 재시도 | 부분 잔재 0 · 중복 0 · 상한 초과 시 `INCOMPLETE`(페이지 1~3 보존) |
| N8 | 단일 스냅샷 vs 제한 다중 조회 판정 분리 + 스냅샷 이후 외부 변경 별도 기록 | 공유=COMPLETE vs bounded=BOUNDED vs 미설명 변경=RESIDUAL_DRIFT |

실행: `bash pg18_link/run_pg18_verify_v4.sh all` (약 2.5분). 결과는 `pg18-verify-result.json` 에 병합 저장된다.
실행: `bash pg18_link/run_load_17401.sh` (약 90초). 결과는 `load-measure-result.json`.

## 4. 17,401행 부하 실측 요약 (L1~L4)

| 실행 | 조건 | 소요 | 46페이지형 SQL | 판정 | 비고 |
|---|---|---:|---:|---|---|
| L1 | bounded, page_size 2000, 디스크 SQLite ResultStore | 27.5s | 460회 (46×10스텝) | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | 9 데이터 페이지 + 1 터미널, finding 110, retry 0 |
| L2 | 단일 스냅샷 1트랜잭션 | 10.9s | 460회 | `POINT_IN_TIME_COMPLETE` | 465 필수 SQL 토큰 전부 일치, xact_start 전후 동일 |
| L3 | 보존 실패 1회(부분 커밋 롤백) → 같은 커서 재시도 | 28.0s | 460회 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | persistRetries 1, 페이지 4 재시도, 중복 0 |
| L4 | 보존 실패 반복 → 상한 초과 중단 | 20.3s | 184회 (46×4스텝) | `INCOMPLETE` (`RESULT_PERSISTENCE_FAILED`) | 페이지 1~3 커밋 보존(cursor 6000), 실패 페이지 부분 잔재 0 |

(정확한 수치는 `load-measure-result.json` 참조 — 서버 RSS peak · Python maxrss · PGDATA/temp_bytes · 총 임시공간 포함.)

## 5. 안전 경계

- DSN 호스트는 `127.0.0.1`/`localhost`/`::1` 만 허용, DB 이름은 `d03_p2r1c_` 접두만 허용(코드 강제).
- 운영 DB·운영 VM·운영 자격증명·운영 데이터 0건. 모든 데이터는 합성 fixture 생성값.
- 외부 통신은 공식 PGDG/Debian 저장소에서 PG18.7 `.deb` 를 받는 데만 사용(위 SHA256 대조).
- 시스템 패키지 설치·상시 서비스 등록·전역 설정 변경 0회. 임시 트리(`.tmp/d03_r1c`)는 작업 종료 후 삭제.
- `/workspace/.tmp/d03_r1c` 총량 < 1.0GiB, 서버 RSS peak < 1.0GiB 실측 확인.
