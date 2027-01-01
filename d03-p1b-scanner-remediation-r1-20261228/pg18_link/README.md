# pg18_link — P1-C 격리 PostgreSQL 18 연계 검증 키트

D-03 P1-B 합성 단위 검증은 운영 DB 비접속 원칙에 따라 **인메모리 SQLite 시뮬레이터**(`../scanner_unit_tests.py`)로
실행했다. 이 폴더는 **P1-C 가 샌드박스에 띄우는 일회성 PostgreSQL 18(127.0.0.1:55432)** 에서
`readonly-query-plan-v2.sql` 의 **실제 PostgreSQL 문장 64블록 전체**와 `population_scanner.py` 전체 스캔을
실기 검증하기 위한 키트다.

## 파일

| 파일 | 역할 |
|---|---|
| `pg18_fixture_v2.sql` | 1회성 로컬 DB `d03_p1b_verify` 전용 합성 fixture (dart_disclosures 1,209행 + 관련 테이블 최소 행). 운영 데이터 복제 0. |
| `psql_source.py` | `population_scanner.PageSource` 의 psql 어댑터(로컬 host 만 허용, SELECT 만 실행) |
| `verify_v2_on_pg18.py` | ① 전 64 쿼리 블록 실기 실행(문법·의미 검증) ② 46 페이지형 쿼리로 `PopulationScanner` 전체 스캔(절단·재분할·형상 분류·대조·verdict) |
| `run_pg18_verify.sh` | 일회성 로컬 DB 재생성 → fixture 적재 → read-only 세션(`PGOPTIONS default_transaction_read_only=on`)으로 검증 실행 |

## 실행 (P1-C)

P1-C 가 일회성 PostgreSQL 18 을 **127.0.0.1:55432** 에 띄운 뒤:

```bash
PG18_ADMIN_DSN='postgresql://postgres@127.0.0.1:55432/postgres' \
PG18_TEST_DB=d03_p1b_verify \
bash downloads/d03-p1b-scanner-remediation-20261228/pg18_link/run_pg18_verify.sh
```

- 호스트가 127.0.0.1/localhost 가 아니면 스크립트가 거부한다(5432/5499 등 fallback 금지).
- DB 이름은 `^d03_p1b_[a-z0-9_]+$` 만 허용하며, 그 로컬 DB 만 DROP/CREATE 한다.
- 검증 세션은 `default_transaction_read_only=on` — 쓰기 SQL 은 애초에 없다(W-01 정적 검증 0건).
- 결과: `pg18_link/pg18-verify-result.json` (fixture 가정상 합격 기대: verdict `POINT_IN_TIME_COMPLETE`,
  scanned 1,209, 형상 8종 각 1 + known 1,201, Q-K07-06 7,200 finding 전건 회수, resplit ≥ 1).

## 기대값 요약 (fixture 기준)

| 항목 | 기대 |
|---|---|
| dart_disclosures 행 | 1,209 (is_fixture=false 전부) |
| 형상 분류 | sql_null/json_null/array/string/number/boolean/empty/unknown 각 1, object_known 1,201 |
| Q-K00-01 census findings | 8 |
| Q-K00-02 구조 이상 findings | 2 (id 1209 fundingAmount=string, gateIssues=string) |
| Q-K07-06 findings | 7,200 (1,200행 × gateIssues 6건 hold, released_holds 일치) |
| 절단·재분할 | page_size 2000 → 1000 → 500 (resplit ≥ 1) 후 7,200 전건 보존 |
| verdict | `POINT_IN_TIME_COMPLETE` (extracted_updated_at = 12-27 < scan started) |

## 주의

- 이 키트는 **P1-C 소유의 격리 환경에서만** 실행한다. 운영 DB·운영 VM·기존 5432/5499 서비스 접속 금지.
- 스크립트는 PostgreSQL 설치·기동·중지를 하지 않는다(P1-C 자산). 데이터 디렉터리·WAL 정리는 P1-C 절차를 따른다.
- 이 폴더의 파일은 P1-B 작업에서 실행되지 않았다(운영 DB 비접속). 결과 JSON 은 P1-C 실행 후 생성된다.
