# 01. D-03 P1-B-R1 — 실 PostgreSQL 18 연계 키트 3계열 8곳 패치 노트

- 작성: 2026-12-28 (KST)
- 근거: `D-03 P1-C` 격리 PostgreSQL 18.7 실검증(`downloads/d03-p1c-isolated-db-run-20261228/00-P1C-ISOLATED-DB-RUN-REPORT.md` §6)에서 P1-B 원본 키트가 실 PG18 에서 `rc=3` 으로 적재·실행 불가 → 진단 사본 3계열 8곳 수정으로 `74/74 · 64/64 · POINT_IN_TIME_COMPLETE` 확인.
- 기준 원본(무변경 보존): `/workspace/downloads/d03-p1b-scanner-remediation-20261228/` (`SHA256SUMS.txt` 16/16 OK)
- v1 원본(무변경 보존): `/workspace/downloads/d03-p0b-pollution-design-20261228/` (`SHA256SUMS.txt` 3/3 OK)
- 이 폴더: `/workspace/downloads/d03-p1b-scanner-remediation-r1-20261228/` — 원본 사본에 **정확히 3계열 8곳만** 반영하고 재생성 스크립트 `build_v2_sql.py` 도 함께 교정.
- 실행 경계: 운영 DB 접속 0건 · 네트워크 0건 · PostgreSQL 기동/재기동 0건. 실 PG18 `127.0.0.1:55432` 는 P1-C 정리 시 이미 정지·데이터 삭제됐으므로 재기동하지 않았다(브리프 지침).

---

## 1. 반영한 3계열 8곳

| # | 계열 | 위치 (R1 파일:줄) | 결함 | 반영 내용 |
|---:|---|---|---|---|
| 1 | fixture 상관 집계 | `pg18_link/pg18_fixture_v2.sql:167` (psql 오류 보고 지점 `:187`) | `jsonb_agg(jsonb_build_object(…, 'checkedValue', CASE WHEN g % 60 = 0 THEN … END))` 상관 스칼라 서브쿼리의 집계 인자 안에서 바깥 `g` 참조 → `ERROR: column "g.g" must appear in the GROUP BY clause or be used in an aggregate function` | `CASE WHEN g % 60 = 0 THEN (SELECT jsonb_agg(…'checkedValue', 1000000…)) ELSE (SELECT jsonb_agg(…'checkedValue', 5000000000…)) END` 로 이동(1곳, +9행) |
| 2 | CTE 구분 쉼표 | `readonly-query-plan-v2.sql:621` (`Q-K01-02`), `:709` (`Q-K01-03`), `:787` (`Q-K01-04`), `:869` (`Q-K01-05`), `:948` (`Q-K01-06`), `:2512` (`Q-K06-07`) | CTE `)` 다음 줄 `s AS (` / `t AS (` 앞 쉼표 누락 → `syntax error at or near "s"/"t"` | `)` → `),` (6곳; 줄 수 변화 0) |
| 3 | 대조 컬럼 누락 | `readonly-query-plan-v2.sql:3740-3741` (`Q-RECON-01`, 블록 헤더 `:3723`) | `object_known_rows` 집계 컬럼 누락 → `SHAPE_TOTAL_object_known_rows(1201)!=RECON(0)` → `RECONCILIATION_MISMATCH` | 다른 블록과 같은 `extracted ?| ARRAY[…]::text[]` 술어로 `object_known_rows` FILTER 컬럼 추가(1곳, +2행) |

- **쉼표 누락의 출처**: v1 원본 `readonly-query-plan.sql` 에도 같은 6곳이 `)` / `s AS (` 로 쉼표 없이 존재한다(242·296·340·388·433·1215행). v1 원본은 무변경 보존하므로, v2 생성 계층(`build_v2_sql.py`)에서 정규화한다.
- **Q-RECON-01 술어**: `count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb AND (extracted ?| ARRAY[116키]::text[])) AS object_known_rows` — `Q-K00-01`·`Q-RECON-01.object_unknown_keys_rows` 와 동일한 116키 배열(`q_array(KNOWN_KEYS)`).

## 2. 재발 방지 — `build_v2_sql.py` 교정 (2곳)

| 위치 | 교정 |
|---|---|
| `strip_page_header_from_v1()` (cte_part 끝 쉼표 제거 직후) | `re.sub(r"(?m)^\)\n(?=[A-Za-z_][A-Za-z0-9_]*\s+AS\s*\()", "),\n", cte_part)` — v1 에서 물려받은 누락 쉼표를 v2 생성 시 `),` 로 정규화. `sql_contract_validator.py` 도 이 함수를 통해 기대 술어를 만들므로 P-Q-K01-0x-pred/P-Q-K06-07-pred 검사와 정합. |
| `RECON_SUMMARY_SQL` (`object_unknown_keys_rows` 다음) | `object_known_rows` FILTER 컬럼 추가(`__KEYS__` 자리표시자 → `q_array(KNOWN_KEYS)` 치환). |

- `python3 build_v2_sql.py` 재실행으로 `readonly-query-plan-v2.sql`(64블록·66문장·46페이지루프)과 `query-inventory-v2.json`(outputSql 경로·`outputSqlSha256`)을 R1 폴더에서 재생성했다.
- 재생성 SQL 은 `diagnostic-patches.diff`(P1-C 진단 패치)를 원본 파일에 그대로 적용한 결과와 **바이트 동일**이다(§3).
- v1 원본(`/workspace/downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql`)은 수정하지 않았다.

## 3. 검증 결과

| 검증 | 결과 | 증거 |
|---|---|---|
| 진단 패치 diff 1:1 동등성 | **일치(바이트 동일)** | `diagnostic-patches.diff` 를 원본에 적용한 `DIAGNOSTIC-PATCHED` 와 R1 두 파일의 sha256 동일 |
| └ `readonly-query-plan-v2.sql` | `eacf184c1ae17f913b338bcf2e6452d64305f861bbf7cb7c17ec44e241ebeed6` | 양쪽 동일 |
| └ `pg18_link/pg18_fixture_v2.sql` | `1f1608bc15a8eb7b06fd55711c78f636075dfcae059b41700e9b94c9597f376c` | 양쪽 동일 |
| `sql_contract_validator.py` | **242/242 PASS** · failed 0 · exit 0 | `sql-contract-validation-v2.json` summary (`pageLoopQueryCount 46`, `totalQueryBlocks 64`, `totalStatements 66`) |
| `scanner_unit_tests.py` | **30/30 PASS** · 단언 186/186 · exit 0 | `scanner-unit-test-results.json` summary (`failedIds []`) |
| `sha256sum -c SHA256SUMS.txt` | 전 파일 OK (자기 제외 비순환) | `SHA256SUMS.txt` |
| 기존 원본 무변경 | p0b 3/3 OK · p1b 16/16 OK | 각 `SHA256SUMS.txt` 재확인 |
| 실 PG18 연계 결과(인용) | **checks 74/74 · blocks 64/64 · `POINT_IN_TIME_COMPLETE`** | P1-C 진단 사본 실행 로그 `p1b-link/04-diagnostic-all-3-fixes-PASS.log`, `p1b-link/pg18-verify-result.DIAGNOSTIC-PATCHED.json` |

### 3.1 실 PG18 결과 상세 (P1-C 진단 사본 실행 인용 — 재기동 없음)

- 실행 파일은 R1 산출물과 **sha256 이 바이트 동일한** `DIAGNOSTIC-PATCHED` 사본이므로 아래 결과가 R1 산출물에 그대로 해당한다.
- engines: PostgreSQL 18.7 (샌드박스 격리 일회성, `127.0.0.1:55432`, DB `d03_p1b_verify`) — P1-C 종료 시 정지·삭제, 재기동 금지.
- `allPassed true`, `checks 74`, `passed 74`, `failed 0`, `blocksOk 64`, `blocksTotal 64`, `failedBlocks []`, `elapsedSec 7.6`
- verdict: **`POINT_IN_TIME_COMPLETE`** (`pointInTimeComplete true`; reasons `SNAPSHOT_BOUNDED_BY_FIXED_UPPER_ID`, `NO_CHANGE_DETECTED`, `RECONCILIATION_OK`)
- totals: `pagesCommitted 3` (data 2 · terminal 1) · `scannedCountTotal 1,209` · `findingsTotal 10,830` · `findingsKept 10,830` · `statementsExecuted 230`
- 절단·재분할: `Q-K07-06` `page_size 2000 → 1000 → 500` (resplitEvents 2회; findingTotals 7,200 → 6,000) 후 전건 보존
- 형상 분류(`recon.shapeCounts`, 합 = 1,209): `sql_null`·`json_null`·`json_array`·`json_string`·`json_number`·`json_boolean`·`object_empty`·`object_unknown_keys` 각 1 + `object_known_rows` **1,201**
- 대표 findings: `Q-K00-01` 8 · `Q-K00-02` 2 · `Q-K01-01` 1,200
- 변경 감지: `finding_total 0`, `changed_ids []`, available true(`extracted_updated_at` 기준)

## 4. 원본 대비 변경 파일 (R1 폴더)

| 파일 | 변경 | 사유 |
|---|---|---|
| `pg18_link/pg18_fixture_v2.sql` | 1곳 수정(+9행) | 계열 1 — 상관 집계 `g` 참조 이동 |
| `readonly-query-plan-v2.sql` | 7곳 수정(쉼표 6곳 + `Q-RECON-01` 컬럼 1곳·+2행) | 계열 2·3 — `build_v2_sql.py` 재생성 결과(진단 패치본과 바이트 동일) |
| `build_v2_sql.py` | 2곳 수정 | 재발 방지(§2) |
| `query-inventory-v2.json` | 재생성 | `outputSql` 경로(R1)·`outputSqlSha256` 갱신 |
| `sql-contract-validation-v2.json` | 재실행 결과 | `validatedFile` 경로(R1) 갱신, 242/242 PASS |
| `scanner-unit-test-results.json` | 재실행 결과 | 단위 검증 30/30 PASS 재산출(elapsedMs 등) |
| `SHA256SUMS.txt` | 재생성 | R1 폴더 전 파일(자기 제외) 비순환 체크섬 |
| `01-P1B-R1-PG18-PATCH-NOTE.md` | 신규 | 이 노트 |

- 위 8개 외 파일(`00-P1B-SCANNER-REMEDIATION-REPORT.md`, `load-estimate-v2.json`, `build_load_estimate_v2.py`, `population_scanner.py`, `scanner_unit_tests.py`, `sql_contract_validator.py`, `pg18_link/README.md`, `pg18_link/psql_source.py`, `pg18_link/run_pg18_verify.sh`, `pg18_link/verify_v2_on_pg18.py`)은 원본과 바이트 동일(무변경).

## 5. 한계

- 실 PostgreSQL 18 실행은 P1-C 소유 격리 인스턴스에서 1회 수행한 진단 사본 결과를 sha256 동일성으로 귀속한 것이다. 이번 작업에서는 브리프 지침에 따라 PG18 을 재기동하지 않았으므로 R1 폴더에서의 추가 실기 실행은 없다.
- 샌드박스 PG 버전은 18.7(운영 기준 18.6 대비 minor +1)이며 P1-C 보고서 §7-3 의 한계를 그대로 승계한다.
