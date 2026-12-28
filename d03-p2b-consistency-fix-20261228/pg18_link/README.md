# D-03 P2-B | pg18_link — 격리 PostgreSQL 18.7 실검증 키트 (v3)

- 대상: `D-03 P2-B` 오염 모집단 완전성·시점 일관성 판정 교정 (`EXT-P1-02` BLOCKER · `EXT-P1-03` MAJOR)
- 엔진: **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)** on x86_64 — 일회성 격리 인스턴스 `127.0.0.1:55433`
- DB: `d03_p2b_verify` (합성 fixture `pg18_fixture_v3.sql` 만 적재). **운영 DB 접속 0건**. 5432/5499 미접속.
- 산출물: `pg18-verify-result.json` (14 시나리오 · 62 체크 · 62/62 PASS), `logs/pg18-verify-*.log`

## 1. 구성 파일

| 파일 | 역할 |
|---|---|
| `pg18_fixture_v3.sql` | 격리 합성 fixture (P1-B-R1 `pg18_fixture_v2.sql` 기반 + v3 트리거 `trg_dart_disclosures_extracted_updated_at` 추가). 1,209행(정상 1,200 + 비정상 형상 8 + 구조 이상 1) |
| `psql_source_v3.py` | `PsqlSource`(다중 독립 psql 조회) + `PsqlSingleSessionSource`(psql 1프로세스·REPEATABLE READ READ ONLY 1트랜잭션 = 단일 스냅샷) |
| `verify_v3_on_pg18.py` | 시나리오 러너 S01~S11 (`--scenarios all` 또는 쉼표 선택, 결과 병합 저장) |
| `run_pg18_verify_v3.sh` | 한 호출 안에서 PG 기동 → 검증 → 정지(trap). 새 PID 네임스페이스 환경 대응 |
| `pg18-verify-result.json` | 최종 실행 결과 (14 시나리오/62 체크) |
| `logs/` | 실행 로그 |

## 2. PostgreSQL 18.7 확보·기동 절차 (P1-C 와 동일, 무루트·시스템 무변경)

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
3. `dpkg-deb -x` 로 `/workspace/.tmp/d03_p2b/pg_setup/sysroot` 에만 전개(시스템 설치·dpkg 등록 0).
   `/etc/passwd` 가 없는 컨테이너라 `libnss-wrapper` 로 임시 passwd/group(uid 1000) 제공.
4. `initdb -D /workspace/.tmp/d03_p2b/pgdata -U postgres --auth=trust --encoding=UTF8 --locale=C` →
   `postgresql.conf`: `listen_addresses='127.0.0.1'`, `port=55433`, `unix_socket_directories=<tmp>/pg_run`,
   `shared_buffers=64MB`, `max_wal_size=64MB`, `min_wal_size=32MB`, `temp_file_limit=64MB`, `fsync=off`,
   `full_page_writes=off`, `jit=off`, `timezone='Asia/Seoul'`.
5. 작업 종료 후 `pg_ctl -m fast stop` 로 정지하고 `/workspace/.tmp/d03_p2b/` 전체 삭제(임시 공간 정리).
   (이 키트의 `run_pg18_verify_v3.sh` 는 위 `.tmp` 환경이 준비돼 있어야 실행된다.)

## 3. 시나리오와 기대 결과

| 시나리오 | 무엇을 검증 | 기대 판정 |
|---|---|---|
| S01 | bounded 다중 독립 조회 기준선 (트리거·전 행 마커·대조 정상) | `BOUNDED_SCAN_NO_DRIFT_DETECTED` (COMPLETE 아님) |
| S02 | 단일 스냅샷: REPEATABLE READ READ ONLY 1트랜잭션, Q-SNAP-01 전후 토큰 동일 | `POINT_IN_TIME_COMPLETE` |
| S03 | 단일 스냅샷 + 스캔 중 외부 커밋: 스냅샷은 커밋을 보지 못함(일관) | `POINT_IN_TIME_COMPLETE` + 사후 조회는 변경 확인 |
| S04 | bounded + 스캔 중 기존 행 변경(트리거 마커 갱신) → 재확인 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` |
| S05 | bounded + **조사 시작 전 시작된 tx 가 조사 중 커밋** (마커는 tx 시작 시각 < scan_started_at → 마커 미검출) | `RESIDUAL_DRIFT` (내용 버전 대조로 검출) |
| S06 | 전체 1,209행 중 마커 1행만 존재 (트리거는 입증) | `POINT_IN_TIME_UNVERIFIED` |
| S06b | 마커 일부 null (809/1,209 존재) | `POINT_IN_TIME_UNVERIFIED` |
| S07 | 마커 컬럼·값은 있으나 트리거 없음 | `POINT_IN_TIME_UNVERIFIED` (`TRIGGER_NOT_PROVEN`) |
| S08 | 스캔 중 `is_fixture` false→true | `RECONCILIATION_MISMATCH` |
| S09 | 행 수·최소·최대 동일, 중간 ID 집합 변경(delete 250 + insert 299, 커서 0 페이지 이후) | `RECONCILIATION_MISMATCH` (`IDENTITY_HASH_MISMATCH`) |
| S09b | 동일 페이지 규칙별 원본 내용 변경 (`PAGE_CONTENT_MISMATCH`) | `INCOMPLETE` |
| S10a | 결과 보존 1회 실패 → 재시도 성공, 중복 0 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` |
| S10b | 결과 보존 실패 반복 → 재시도 상한 초과, 부분 결과 없음 | `INCOMPLETE` (`RESULT_PERSISTENCE_FAILED`) |
| S11 | 필수 규칙 1개 누락(`Q-K08-06`) | `INCOMPLETE` (`REQUIRED_RULE_NOT_CONFIGURED:Q-K08-06`) |

실행: `bash pg18_link/run_pg18_verify_v3.sh all` (약 65초 + 기동). 결과는 `pg18-verify-result.json` 에 병합 저장된다.

## 4. 안전 경계

- DSN 호스트는 `127.0.0.1`/`localhost`/`::1` 만 허용, DB 이름은 `d03_p2b_` 접두만 허용(코드 강제).
- 운영 DB·운영 VM·운영 자격증명·운영 데이터 0건. 모든 데이터는 합성 fixture 생성값.
- 외부 통신은 공식 PGDG/Debian 저장소에서 PG18 `.deb` 를 받는 데만 사용(위 SHA256 대조).
- 시스템 패키지 설치·상시 서비스 등록·전역 설정 변경 0회. 임시 트리(./.tmp)는 작업 종료 후 삭제.
