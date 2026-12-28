# D-03 P2-R1-C — 오염 모집단 조사기(`P2-B v4`) 완전성 판정 최종 교정 · 합성 17,401행 실 PG18 부하 측정

- **작업 단위**: `D-03 P2-R1-C` (DART 외부 독립 기술감사 `v8.31` §5 `EXT-P2-03` MAJOR · 사용자 승인 `#175469` ①)
- **문서 성격**: 격리 조사 도구 교정·검증 보고서. **제품 저장소(`/workspace/dart`) 무변경 · 운영 DB 접속·조회·수정 0건 · 실데이터 복제 0건**.
- **산출물 폴더**: `/workspace/downloads/d03-p2r1-c-scanner-complete-20261228/`
- **계약 버전**: `d03-p0b-page-contract-v4` (P2-B v3 계약 유지 + v4 판정·증거 계약)
- **동결 원본 무변경**: `d03-p0b-pollution-design-20261228` · `d03-p1b-scanner-remediation-20261228` · `d03-p1b-scanner-remediation-r1-20261228` · `d03-p2b-consistency-fix-20261228` — 4개 폴더 트리 SHA256 작업 전/후 **동일**.

---

## 0. 한눈 결론

- **교정 전 반례 재현 완료 (동결 P2-B v3 원본, 5/5 reproduced)**:
  - `C1~C3` 직접 판정: `shared_snapshot_proven=True` + `residual_drift=True`(또는 `internal_content_mismatch=True`, `content_version_reconciliation_ok=False`) → v3 가 **`POINT_IN_TIME_COMPLETE`를 먼저 반환**.
  - `C4` 전체 실행기(공유 스냅샷): 같은 스냅샷 안에서 페이지 내용 합 ≠ 대조 `content_hash`(내부 불일치)인데도 v3 **`POINT_IN_TIME_COMPLETE`**(pointInTimeComplete=true).
  - `C5` 전체 실행기(bounded): 재확인된 A행(id=5, 마커 갱신) + **설명되지 않은 B행(id=8, 마커 미갱신 내용 변경)** 혼합 → v3 는 재확인 1회·최종 변경 0건만으로 `contentDigestExplainedByRecheck=True` → **`BOUNDED_SCAN_NO_DRIFT_DETECTED`** (B의 내용 차이 미설명).
- **구조적 교정 (`v4`)**:
  1. **`verify_effective_population`** 도입 — 재확인된 행의 최종 내용 지문으로 **유효 모집단**을 재구성해 최종 대조 지문과 직접 비교. `재확인 수행 횟수/최종 변경 0건` heuristic(`contentDigestExplainedByRecheck`) **제거**.
  2. 판정 순서 교정 — `classify_coverage`: 행 신원 커버리지 → **`content_version_coverage_proven` 미입증 시 `CONTENT_COVERAGE_UNVERIFIED`** → **`internal_content_mismatch` 시 `CONTENT_VERSION_MISMATCH`** → **그 다음에야** `shared_snapshot_proven` → `POINT_IN_TIME_COMPLETE`. **내부 내용 불일치·지문 누락은 공유 스냅샷에서도 COMPLETE 금지**.
  3. **동일 스냅샷 내부 내용 불일치 ↔ 스냅샷 이후 외부 데이터 변경 엄격 분리** — `external_change_after_snapshot`(스냅샷 커밋 후 fresh 재대조로 탐지, 기준 시점 명시 하 COMPLETE 유지, 별도 사유·증거로 기록) vs `internal_content_mismatch`(CONTENT_VERSION_MISMATCH).
  4. **단일 트랜잭션 입증 강화** — 46 페이지형 쿼리 + `Q-CHANGE-01/-FALLBACK` + `Q-RECON-01/02` 최종 SELECT 가 `txn_backend_pid/txn_xact_start/txn_snapshot/txn_txid_snapshot/txn_isolation/txn_read_only` 를 반환하고, `Q-SNAP-01.xact_start` 를 추가. **모든 필수 SQL 결과의 실행 토큰이 스냅샷 세션과 일치할 때만** `all_queries_in_single_transaction`·`required_sql_tokens_verified` 입증. 중간 커밋·롤백·재접속·**같은 연결의 트랜잭션 재시작(스냅샷 토큰 문자열이 같아도 `xact_start` 변경으로 탐지)** 시 즉시 `TRANSACTION_SESSION_MISMATCH`로 판정 중단(INCOMPLETE).
  5. `required_rules_complete` 를 생략한 직접 호출은 **미입증(False)** → INCOMPLETE(COMPLETE 금지).
  6. 46 페이지형 `page_meta` 에 **`page_row_versions`**(행별 내용 버전 지문 `id:hash,…`, 결과 1행에만 실음) 추가 — 유효 모집단 재구성 입력.
- **검증 결과 (전건 PASS)**:
  - 교정 전 반례 재현: **5/5 reproduced** (`repro-before-fix-result.json`)
  - 정적 SQL 계약: v2 **242/242** 유지 + v3 **250/250** 유지 + **v4 258/258** PASS
  - 합성 단위(SQLite): **52/52 PASS · 431 단언** (기존 44건 유지 + 신규 반례 8종 T38~T45)
  - 격리 PostgreSQL 18.7 실검증: **22 시나리오 · 128 체크 · 128/128 PASS** (기존 14 시나리오 71체크 유지 + 신규 N1~N8 57체크)
  - 동결 P2-B v3 기준선(.tmp 복사본 재실행): 242/242 · 250/250 · **44/44** · PG18 **62/62** 유지
  - **합성 17,401행 실 PG18.7 부하 측정**: L1~L4 전건 체크 PASS (`load-measure-result.json`)
- **자원·정리**: 격리 PG18.7 `127.0.0.1:55437` — 종료·프로세스 0·LISTEN 소켓 없음(port FREE). 임시 공간 `/workspace/.tmp/d03_r1c` 최대 **262,554,581 bytes(250 MiB)** < 1.0 GiB, 완료 후 **삭제 완료**. 서버 RSS peak **134,201,344 bytes(128 MiB)**, Python maxrss **50.1 MB**.

---

## 1. 승인 범위·경계·산출물

| 구분 | 내용 |
|---|---|
| 승인된 것 | v8.31 §5 `EXT-P2-03` 에 따른 P2-B v3 교정(R1-C), 신규 반례 8종·기존 회귀·합성 17,401행 실 PG18.7 부하 측정, 보고서·체크섬 |
| 승인 아닌 것(하지 않음) | 제품 저장소 병합·커밋·푸시, 운영 DB 접속·조회·수정, 실데이터 복제, 외부 수집·발송, 동결 원본 변경 |
| 실제로 한 것 | 동결 v3 읽기 전용 import 로 반례 재현, v4 격리 사본 구현·정적/합성 검증, 격리 PG18.7 일회성 인스턴스(127.0.0.1:55437) 실검증·17,401행 부하 측정, 증거·체크섬 작성 |

### 1.1 산출물 목록 (`/workspace/downloads/d03-p2r1-c-scanner-complete-20261228/`)

| 파일 | 역할 |
|---|---|
| `00-P2R1C-COMPLETE-SCANNER-REPORT.md` | 이 보고서 |
| `population_scanner.py` | **v4 실행기·판정 참조 구현** (`d03-p0b-page-contract-v4`) — `verify_effective_population`, `TransactionToken`, `classify_coverage`(v8.31 §5.3 순서), `classify_consistency`, 스캐너 토큰 검증·유효 모집단 대조·스냅샷 이후 외부 변경 기록 |
| `population_scanner_v3_frozen.py` / `scanner_unit_tests_v3_frozen.py` | 동결 P2-B v3 원본 사본(바이트 동일 — 반례 재현·패치 기준선) |
| `p2r1c-scanner-from-v3.patch` | v3 `population_scanner.py` → v4 unified diff (1,084줄: +594 / −71) |
| `readonly-query-plan-v4.sql` / `build_v4_sql.py` / `query-inventory-v4.json` | v4 SQL(66블록 · 68문장 · 46 페이지루프 + `page_row_versions` · `txn_*` 6컬럼 · `Q-SNAP-01.xact_start`)과 생성기·인벤토리 |
| `readonly-query-plan-v2.sql` / `-v3.sql` / `build_v2_sql.py` / `build_v3_sql.py` / `query-inventory-v2/v3.json` | 동결 기준선 사본(회귀 검증용, 바이트 동일) |
| `sql_contract_validator.py` / `_v3.py` / `_v4.py` (+ 결과 JSON v2/v3/v4) | 정적 계약 검증기 — v4 258/258 PASS |
| `scanner_unit_tests.py` / `scanner-unit-test-results.json` | v4 합성 단위 검증 **52 테스트 · 431 단언 · 52/52 PASS** |
| `repro_before_fix.py` / `repro-before-fix-result.json` | 동결 P2-B v3 원본 반례 재현 **5/5 reproduced** |
| `evidence/8-counterexample-matrix.json` | 필수 반례 8종 → T38~T45 · N1~N8 · 교정 전 재현 C1~C5 매핑 (`allItemsPassed=true`) |
| `evidence/safety-and-boundary.json` | 운영 DB 미접속·동결 원본 무변경·제품 저장소 무변경·자원 상한·정리 확인 |
| `baseline-regression/` | 동결 v3 .tmp 복사본 재실행 결과(44/44 · 242/242 · 250/250) + 동결 v3 PG18 키트 실측(62/62) + `r1-baseline-rerun.json`(동결 4폴더 트리 해시 전/후) |
| `pg18_link/` | 격리 PG18.7 키트 — `pg18_fixture_v4.sql`(1,209행), `pg18_fixture_load_17401.sql`(**17,401행**), `psql_source_v4.py`, `verify_v4_on_pg18.py`, `run_pg18_verify_v4.sh`, `load_measure_17401.py`, `run_load_17401.sh`, `pg18-verify-result.json`(128/128), `load-measure-result.json`, `README.md`, `logs/`(최종 실행 로그 2건 + `logs/iterations/` 중간 개발 시도 로그 6건) |
| `SHA256SUMS.txt` | 이 폴더 전 파일(자기 제외) 비순환 SHA256 체크섬 |

---

## 2. 교정 전 반례 재현 (동결 P2-B v3 원본 — `repro_before_fix.py`)

대상: `/workspace/downloads/d03-p2b-consistency-fix-20261228/population_scanner.py`
sha256 `3fe59308c8c9ff6e75cd4c94e5e029ba66410d1cc349c0720d80916648c0e5ba`, 계약 `d03-p0b-page-contract-v3`.
**읽기 전용 import**(`sys.dont_write_bytecode=True` → 동결 폴더에 `__pycache__` 0, 작업 후 트리 해시 동일). 인메모리 SQLite 시뮬레이터만 사용, 운영 DB·네트워크 0.

| 케이스 | 입력 | v3 결과 | 판정 |
|---|---|---|---|
| **C1** `classify_coverage(evidence)` | v8.31 §5.3 반례 dict 그대로: 공통 전부 True + `shared_snapshot_proven=True` + `residual_drift=True` (내용 버전 증거 없음) | **`POINT_IN_TIME_COMPLETE`** | 재현 (오판) |
| **C2** `classify_coverage(evidence)` | 같은 dict + `content_version_coverage_proven=True`, `internal_content_mismatch=True` (v4 키 — v3 는 읽지 않음) | **`POINT_IN_TIME_COMPLETE`** | 재현 (오판) |
| **C3** `classify_consistency(...)` | 유효한 스냅샷 증거 + `shared_snapshot_proven=True` + `content_version_reconciliation_ok=False` + `reconciliation.contentDigestMatch=False` | **`POINT_IN_TIME_COMPLETE`** (pointInTimeComplete=true) | 재현 (오판) |
| **C4** 전체 실행기(공유 스냅샷) | 1,209행급 합성 20행, 단일 스냅샷 1트랜잭션, 대조 `content_hash` 를 +1 해 **같은 스냅샷 내부 내용 지문 불일치** 강제 | **`POINT_IN_TIME_COMPLETE`** (`contentDigestMatch=False` 인데도) | 재현 (오판) |
| **C5** 전체 실행기(bounded) | 30행, page1 후 **A(id=5) 마커 갱신 내용 변경** + **B(id=8) 마커 미갱신 내용 변경** → 재확인 1회( [5] ), 최종 변경 감지 0건, 내용 지문 불일치 | **`BOUNDED_SCAN_NO_DRIFT_DETECTED`** · `contentDigestExplainedByRecheck=True` | 재현 (오판) |

→ `repro-before-fix-result.json`: `casesTotal=5 · casesReproduced=5 · allReproduced=true`.

**원인**: (A) v3 `run()` 은 `contentDigestMatch=False ∧ recheck_rounds>0 ∧ recheck_residual=False ∧ finding_total=0` 이면 `contentDigestExplainedByRecheck=True` 로 기록 — 재확인이 설명하지 못한 B의 내용 차이를 "설명됨"으로 간주. (B) `classify_coverage()` 는 `shared_snapshot_proven` 을 내용 지문 검사보다 먼저 반환하고, 내용 버전 커버리지·내부 불일치 개념 자체가 없음. (C) 단일 트랜잭션 입증은 전후 스냅샷 토큰·pid·`in_transaction` 조합뿐이라 **같은 연결의 중간 COMMIT/BEGIN 재시작**(스냅샷 토큰이 같은 경우)과 개별 SQL 의 실제 실행 세션을 구분하지 못함.

---

## 3. 교정 구조 (v4)

### 3.1 `classify_coverage(evidence)` — v8.31 §5.3 판정 순서

```python
if evidence["aborted"]:                        return "INCOMPLETE"
if not evidence["population_reconciled"]:      return "RECONCILIATION_MISMATCH"
if not evidence["page_contract_valid"]:        return "INCOMPLETE"
if evidence["findings_truncated"]:             return "INCOMPLETE"
if not evidence["required_rules_complete"]:    return "INCOMPLETE"
if not evidence["row_identity_coverage_proven"]: return "COVERAGE_UNVERIFIED"
if not evidence["content_version_coverage_proven"]: return "CONTENT_COVERAGE_UNVERIFIED"   # v4 선행
if evidence["internal_content_mismatch"]:      return "CONTENT_VERSION_MISMATCH"           # v4 선행
if evidence["shared_snapshot_proven"]:         return "POINT_IN_TIME_COMPLETE"
if not evidence["change_detection_proven"]:    return "POINT_IN_TIME_UNVERIFIED"
if evidence["residual_drift"]:                 return "RESIDUAL_DRIFT"
return "BOUNDED_SCAN_NO_DRIFT_DETECTED"
```

`evidence` 키 12종: `aborted`, `population_reconciled`, `page_contract_valid`, `findings_truncated`, `required_rules_complete`, `row_identity_coverage_proven`, **`content_version_coverage_proven`**, **`internal_content_mismatch`**, **`external_change_after_snapshot`**, `shared_snapshot_proven`, `change_detection_proven`, `residual_drift`.

### 3.2 상태 전이표 (입력 조건 → 판정)

| 순서 | 상태 | 전이 조건(증거) | `pointInTimeComplete` | 대표 원인 |
|---:|---|---|---|---|
| 1 | `INCOMPLETE` | `aborted` (타임아웃·메타/내용/신원 불일치·절단 계약·보존 실패·**트랜잭션 세션 불일치**) | false | `TRANSACTION_SESSION_MISMATCH`, `PAGE_CONTENT_MISMATCH`, `RESULT_PERSISTENCE_FAILED` |
| 2 | `RECONCILIATION_MISMATCH` | `not population_reconciled` (총계·경계·형상·uid 중복·신원/유효 모집단 신원 불일치) | false | `SCANNED_TOTAL!=SCAN_UNIVERSE`, `IDENTITY_HASH_MISMATCH`, `EFFECTIVE_POPULATION_IDENTITY_MISMATCH` |
| 3 | `INCOMPLETE` | `not page_contract_valid` | false | 페이지 메타·시각 결손 |
| 4 | `INCOMPLETE` | `findings_truncated` | false | `change_check.truncated=True` |
| 5 | `INCOMPLETE` | `not required_rules_complete` (미설정/전 스텝 미실행/**직접 호출 시 증거 생략**) | false | `REQUIRED_RULE_NOT_CONFIGURED:*`, `REQUIRED_RULES_INCOMPLETE` |
| 6 | `COVERAGE_UNVERIFIED` | `not row_identity_coverage_proven` | false | `ROW_IDENTITY_COVERAGE_UNPROVEN` |
| **7** | **`CONTENT_COVERAGE_UNVERIFIED`** | `not content_version_coverage_proven` — 행별 내용 지문·대조 해시 등 **내용 버전 대조 자료 누락** | **false** | `CONTENT_VERSION_COVERAGE_UNPROVEN` |
| **8** | **`CONTENT_VERSION_MISMATCH`** | **`internal_content_mismatch`** — 같은 스냅샷 내부에서 유효 모집단 내용 지문 ≠ 최종 대조 지문(공유 스냅샷이어도 COMPLETE 금지) | **false** | `CONTENT_VERSION_MISMATCH` |
| **9** | **`POINT_IN_TIME_COMPLETE`** | 위 공통 + 내용 커버리지 입증 + 내부 불일치 없음 + **`shared_snapshot_proven`** — `Q-SNAP-01` 전후 `snapshot`·`txid_snapshot`·`backend_pid`·**`xact_start`** 동일, REPEATABLE READ/SERIALIZABLE·READ ONLY, **모든 필수 SQL 실행 토큰 일치**(`required_sql_tokens_verified`) | **true** | `SHARED_SNAPSHOT_PROVEN`, `RECONCILIATION_OK` (+ `EXTERNAL_CHANGE_AFTER_SNAPSHOT` 는 기록만) |
| 10 | `POINT_IN_TIME_UNVERIFIED` | 공통 + `not change_detection_proven` | false | `CHANGE_MARKER_UNAVAILABLE`, `TRIGGER_NOT_PROVEN`, `MARKER_COVERAGE_INCOMPLETE(n/m,…)` |
| 11 | `RESIDUAL_DRIFT` | 공통 + `change_detection_proven` + **`residual_drift`** — 재확인 잔존 / 변경 행 잔존 / **유효 모집단 내용 지문 불일치** | false | `EFFECTIVE_POPULATION_CONTENT_MISMATCH`, `CONTENT_VERSION_DRIFT`, `CHANGED_DURING_RECHECK`, `CHANGED_ROWS_REMAIN` |
| 12 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | 공통 + `change_detection_proven` + `residual_drift=False` (다중 독립 조회의 **제한 판정**) | false | `CHANGE_DETECTION_PROVEN`, `NO_DETECTED`, `BOUNDED_MULTI_QUERY` |

- **스냅샷 이후 외부 데이터 변경**: 공유 스냅샷 모드에서 `end_snapshot()`(COMMIT) 직후 동일 `Q-RECON-01` 을 fresh 로 재실행해 스냅샷 시점 대조 해시와 비교한다. 다르면 `external_change_after_snapshot=True`(사유 `EXTERNAL_CHANGE_AFTER_SNAPSHOT`, manifest `postSnapshotFreshRecon`)로 **별도 기록만** 하고 공유 스냅샷 판정은 유지한다(기준 시점 = `snapshotProof` 의 전후 토큰·`startedAt`/`endedAt`). 내부 불일치(`internal_content_mismatch`)와 절대 혼동하지 않는다.
- **직접 호출 보수적 기본값**: `required_rules_complete` 생략 → False(INCOMPLETE). `content_version_coverage_proven` 은 명시값이 없으면 `reconciliation.contentVersionCoverageProven` → `contentDigestMatch` 존재 여부 → `content_version_reconciliation_ok` 존재 여부 순으로 판정하고, 어느 것도 없으면 **False(CONTENT_COVERAGE_UNVERIFIED)**.

### 3.3 `verify_effective_population` (EXT-P2-03 A)

```python
def verify_effective_population(original_rows, rechecked_rows, final_population): ...
```

- `original_rows`: 본 스캔이 관측한 `{row_id: 내용 버전 지문}` (`page_row_versions` 46쿼리 집계).
- `rechecked_rows`: 재확인 스캔이 관측한 최종 `{row_id: 내용 버전 지문}` (마지막 라운드 우선).
- `final_population`: 참조 구현 그대로의 `{row_id: 버전}` 매핑(합성 단위시험) 또는 대규모 조사용 다이제스트 `{"count": scan_universe_rows, "contentHash": recon.content_hash}` (PG18 실검증·부하 측정).
- 반환 `status`: `MATCH` | `CONTENT_VERSION_MISMATCH` | `IDENTITY_MISMATCH` | `COVERAGE_MISSING`.
- **입력에 "재확인 횟수"·"최종 변경 감지 0건"이 존재하지 않는다** — 오직 유효 모집단의 내용 지문 대조 결과만 본다. v3 의 `contentDigestExplainedByRecheck` 기록 로직은 **삭제**됐다.
- `reconciliation` 에 `contentVersionCoverageProven`, `effectiveContentDigestMatch`, `effectivePopulation`(status·카운트·지문 합·`recheckedReplaced`·`unknownRecheckIds`), `originalRowVersionsCount`, `recheckedRowVersionsCount` 를 기록한다. 행별 지문 합 ≠ 페이지 `page_content_hash` 합이면 `ROW_VERSION_MAP_SUM_MISMATCH` 실패로 차단한다.

### 3.4 단일 트랜잭션 입증 강화 (EXT-P2-03 C)

- `TransactionToken(backend_pid, xact_start, snapshot, txid_snapshot, isolation_level, read_only)` — 모든 필수 SQL 결과에서 파싱.
- **SQL v4 추가** (`build_v4_sql.py`, v3 규칙 술어·해시·쓰기 차단 성질 불변 — 주입 조각 제거 시 v3 블록과 바이트 동일 검증 C-05/C-05b):
  - 46 페이지형 `page_meta` + 최종 SELECT: `page_row_versions`(행별 `id:` + `hashtextextended('ver:'||id||':'||xmin||':'||md5(extracted)||':'||extracted_updated_at||':'||extracted_at||':'||is_fixture, 0)`, 결과 1행에만 실음) + `txn_backend_pid`, `txn_xact_start`(`pg_stat_activity.xact_start`), `txn_snapshot`, `txn_txid_snapshot`, `txn_isolation`, `txn_read_only`.
  - `Q-CHANGE-01` · `Q-CHANGE-01-FALLBACK` · `Q-RECON-01` · `Q-RECON-02`: `txn_*` 6컬럼.
  - `Q-SNAP-01`: `xact_start` 추가.
- `shared_snapshot` 모드 동작:
  - `begin_snapshot()` → `Q-SNAP-01` 로 `snap_before` 토큰 고정 → `preflight` 토큰 검증 → **매 페이지 스텝(모든 46쿼리 + 단일 공시 승격 쿼리 포함) 결과 토큰**·`change_check`(초기/재확인 후)·`recon_summary`·`recon_post_upper`·`Q-SNAP-01 after` 토큰을 `snap_token` 과 비교.
  - 하나라도 누락·불일치면 **즉시** `aborted={"reason":"TRANSACTION_SESSION_MISMATCH"}` 로 스캔 중단 → `INCOMPLETE`. `transactionEvidence`(expectedToken·attemptedCount·verifiedCount·missingTokenCount·mismatches) 기록.
  - `validate_snapshot_proof` 추가 요구: `xact_start_before == xact_start_after`(누락 `XACT_START_MISSING` / 변경 `XACT_START_CHANGED`), `required_sql_tokens_verified=True`(아니면 `REQUIRED_SQL_TOKENS_NOT_VERIFIED`), `required_sql_token_mismatches` 없음(`TRANSACTION_TOKEN_MISMATCH`).
  - 같은 연결에서 `COMMIT; BEGIN …` 로 재시작하면 `pg_current_snapshot()` 문자열은 같을 수 있어도 `xact_start`·각 쿼리 토큰이 달라 탐지된다(N5 실측).

### 3.5 기타

- `META_COLUMNS` 에 `page_row_versions`, `txn_*` 추가(findings payload 에서 제외).
- `parse_contract_rows` 가 `page_row_versions` 를 `PageMeta.row_versions`(`{id: 해시}`)로, `txn_*` 을 `QueryPageResult.transaction_token` 으로 파싱.
- `parse_change_check_rows` · `ReconSummary` · `PostUpperInfo` · `PreflightInfo` 도 `transaction_token` 보유(어댑터 `psql_source_v4.py` 가 채움).
- 빈 페이지(`scanned_count=0`)는 `page_row_versions=''` → `{}` 로 정상 처리. 컬럼 자체가 없는 출처는 `None` → 내용 커버리지 미입증.

---

## 4. 필수 신규 반례 8종 · 기존 회귀 결과

`evidence/8-counterexample-matrix.json` (`allItemsPassed=true`). 합성 T38~T45, PG18 N1~N8 매핑.

| # | 반례 | 합성(SQLite) | PG18 실측 | 핵심 확인 (실측 판정) |
|---:|---|---|---|---|
| 1 | 재확인된 A행 + 설명되지 않은 B행 변경 혼합 | **T38 PASS** (21단언) | **N1 PASS** (8체크) | A(id=5)만 변경 감지·재확인 1회, B(id=8) 마커 미갱신 → `effectiveContentDigestMatch=false`·`effectivePopulation.status=CONTENT_VERSION_MISMATCH`·`recheckedReplaced=1` → **`RESIDUAL_DRIFT`** (v3 BOUNDED 오판 교정) · `contentDigestExplainedByRecheck` 키 없음 · 대조군(A만) → `BOUNDED` |
| 2 | 공유 스냅샷 내부 내용 지문 불일치 | **T39 PASS** (12단언) | **N2 PASS** (6체크) | 직접 판정 `classify_coverage`·`classify_consistency` 모두 **`CONTENT_VERSION_MISMATCH`**; 실행기에서 proof 유효(`shared_snapshot_proven=True`)인데도 `effectiveContentDigestMatch=false` → `CONTENT_VERSION_MISMATCH`·`pointInTimeComplete=false`·`internal_content_mismatch=true`, `external_change_after_snapshot=false` |
| 3 | 내용 지문 누락 | **T40 PASS** (10단언) | **N3 PASS** (6체크) | (a) 행별 지문 누락 `DropRowVersionsSource` → `contentVersionCoverageProven=false` → **`CONTENT_COVERAGE_UNVERIFIED`** (bounded) (b) 공유 스냅샷에서 대조 해시 누락 → proof 유효해도 **`CONTENT_COVERAGE_UNVERIFIED`** (c) 직접 호출 내용 증거 없음 → `CONTENT_COVERAGE_UNVERIFIED` |
| 4 | 필수 규칙 증거 누락 직접 호출 | **T41 PASS** (7단언) | **N4 PASS** (5체크) | `required_rules_complete` 생략 → **`INCOMPLETE`**·`REQUIRED_RULES_INCOMPLETE`; `False`→INCOMPLETE; `classify_coverage` 키 누락→INCOMPLETE; 감사 §5.3 dict → `CONTENT_COVERAGE_UNVERIFIED`; 명시 `True` 대조군 → `COMPLETE` |
| 5 | 같은 연결 중간 트랜잭션 재시작 | **T42 PASS** (11단언) | **N5 PASS** (6체크) | `COMMIT; BEGIN REPEATABLE READ READ ONLY`(같은 pid·같은 스냅샷 토큰 문자열) → `xact_start` 변경 → 페이지 질의 `TOKEN_MISMATCH` → **즉시 중단** `TRANSACTION_SESSION_MISMATCH`·dataPages 0·`INCOMPLETE`·proof issues `XACT_START_CHANGED`·`REQUIRED_SQL_TOKENS_NOT_VERIFIED` |
| 6 | 세션 교체 · 중간 커밋 · 롤백 | **T43 PASS** (11단언) | **N6 PASS** (9체크) | (a) 재접속(pid 변경) → `BACKEND_PID_MISMATCH_OR_MISSING`·`INCOMPLETE` (b) 중간 `COMMIT`(자동커밋) → 토큰 불일치·dataPages 0·`INCOMPLETE` (c) `ROLLBACK; BEGIN` → `xact_start` 변경·`INCOMPLETE` |
| 7 | 결과 보존 실패 · 부분 커밋 · 중복 재시도 | **T44 PASS** (22단언) | **N7 PASS** (9체크) + S10a/S10b PASS | (a) 부분 커밋 시도 실패→롤백→같은 커서(page 2) 재시도 성공, 페이지 1회씩 커밋·중복 0·persistRetries=1·`BOUNDED` (b) 커밋 성공+응답 유실→재시도 멱등(`duplicate_noops=1`)·중복 0·findingsKept=store 행 수·`BOUNDED` (c) 상한 초과→`RESULT_PERSISTENCE_FAILED`·`INCOMPLETE`·페이지 1만 커밋·실패 페이지 부분 잔재 0 |
| 8 | 단일 스냅샷 vs 제한 다중 조회 판정 분리 | **T45 PASS** (18단언) | **N8 PASS** (8체크) + S01~S04 | 같은 데이터: 공유 스냅샷=`POINT_IN_TIME_COMPLETE` / bounded=`BOUNDED_SCAN_NO_DRIFT_DETECTED`(not complete) / bounded+미설명 변경=`RESIDUAL_DRIFT`. 공유 스냅샷+스캔 중 외부 커밋→`COMPLETE` 유지·`externalChangeAfterSnapshot=true`·`internal_content_mismatch=false`·fresh 해시 ≠ 스냅샷 해시 |

### 4.1 기존 회귀 유지

| 검증 | 결과 | 증거 |
|---|---|---|
| 정적 SQL 계약 v2 | **242/242 PASS** | `sql-contract-validation-v2.json` |
| 정적 SQL 계약 v3 | **250/250 PASS** | `sql-contract-validation-v3.json` |
| 정적 SQL 계약 **v4** | **258/258 PASS** (250 유지 + v4 8 추가: 헤더·46페이지 row_versions/txn 6컬럼·변경/대조 txn·snap xact_start·v3 바이트 복원·지문식 일치·읽기전용) | `sql-contract-validation-v4.json` |
| 합성 단위 **v4** | **52/52 PASS · 431 단언** — 기존 44 시나리오(T01~T37) 전부 통과(판정 라벨·증거 기대값만 v4 계약에 맞게 갱신: T16 v4 검증 추가, T23 스냅샷 증거 필드·legacy 기대 INCOMPLETE, T27 유효 모집단 기대, T36 토큰 입증, T37 12분기·12키) + 신규 T38~T45 | `scanner-unit-test-results.json` |
| 격리 PG18.7 **v4** | **22 시나리오 · 128/128 체크 PASS** — 기존 14 시나리오 71체크 유지(S01~S11) + 신규 N1~N8 57체크 | `pg18_link/pg18-verify-result.json` |
| 동결 P2-B v3 기준선 (.tmp 복사본 재실행) | 합성 **44/44**, 정적 v2 **242/242**, v3 **250/250**, 격리 PG18(127.0.0.1:55437) **62/62** — 원본 폴더 무변경 | `baseline-regression/` |
| 교정 전 반례 재현 | **5/5 reproduced** | `repro-before-fix-result.json` |

**기존 테스트 유지 방식(투명성 기록)**: T01~T37 의 시나리오·커서/절단/재분할/형상/대조/회계 단언은 그대로 두고, v4 계약 변경에 따라 다음 기대값만 갱신했다.
- T16: v4 정적 검증(258/258) 추가(4→7단언).
- T23: 유효 스냅샷 증거 fixture 에 `xact_start_*`·`required_sql_tokens_verified` 추가; legacy 직접 호출(필수 규칙 증거 생략) 기대를 `COVERAGE_UNVERIFIED` → **`INCOMPLETE`** 로 변경(COMPLETE 금지 원칙은 동일).
- T24(a): 감사 §5.2 직접 호출 fixture 에 `reconciliation.contentDigestMatch=True` 를 추가해 내용 커버리지 규칙과 마커 커버리지 규칙을 분리(기대 `POINT_IN_TIME_UNVERIFIED` 유지).
- T27: `contentDigestExplainedByRecheck=True` 기대 → `effectiveContentDigestMatch=True`·`effectivePopulation.status=MATCH`·heuristic 키 부재 확인으로 교체.
- T36: 공유 스냅샷 소스가 토큰·`xact_start` 를 실어 보내도록 갱신(10단언).
- T37: 판정 순서 12분기(내용 커버리지·내부 불일치가 공유 스냅샷 COMPLETE 보다 선행)·증거 키 12종(16단언).
- 신규 T38~T45 8건 추가(44→52).

---

## 5. 합성 17,401행 실 PG18.7 부하 측정 (`load-measure-result.json`)

- 격리 인스턴스: **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)**, `127.0.0.1:55437`, 일회성 합성 DB `d03_p2r1c_load`
- 합성 fixture `pg18_fixture_load_17401.sql`: **17,401행** (전부 `is_fixture=false`, 전부 합성값) — 정상 17,390 + 비정상 형상 8 + 구조 이상 1 + 정상 2. gateIssues hold 10행(1700 배수) 포함 → **finding 110건**(Q-K07-06 60·Q-K07-04/02/01·Q-K01-01 각 10·Q-K00-01 8·Q-K00-02 2).
- fixture 적재 시간: **3.13s** (17,401행, `ANALYZE` 포함 후 측정), min_id 1 / max_id 17,401.
- page_size **2000**, finding_cap 5000, 필수 쿼리 **46개**(`Q-K00-01`~`Q-K09-02` 페이지루프), 스텝 = **9 데이터 페이지 + 1 터미널 = 10 스텝**.

| 실행 | 조건 | 총 소요 | 46페이지형 SQL 호출 | 판정 | finding | 재시도 |
|---|---|---:|---:|---|---:|---:|
| **L1** | bounded(다중 독립 psql), 디스크 SQLite `ResultStore` | **41.76s** | **460회** (46×10스텝, 쿼리별 10회 균일) | `BOUNDED_SCAN_NO_DRIFT_DETECTED` (pointInTimeComplete=false) | 110 | 0 |
| **L2** | 단일 스냅샷(REPEATABLE READ READ ONLY 1트랜잭션) | **16.35s** | **460회** (46×10스텝) | **`POINT_IN_TIME_COMPLETE`** (pointInTimeComplete=true) | 110 | 0 |
| **L3** | L1 + 보존 실패 1회(부분 커밋 롤백) → 같은 커서 재시도 | **27.80s** | **460회** | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | 110 | persistRetries **1** |
| **L4** | L1 + 보존 실패 반복 → 재시도 상한(1) 초과 중단 | **12.20s** | **184회** (46×4스텝: 커밋 3 + 실패 페이지 4 스텝 1회) | `INCOMPLETE` (`RESULT_PERSISTENCE_FAILED`, cursor 6000·pageSeq 4) | 30(페이지 1~3만) | persistRetries **2** |

- **호출 수 실측**: `CountingSource.execute_page_query` 로 셈. L1·L2·L3 각각 `pageQueryCalls=460`, `pageQueriesDistinct=46`, 쿼리별 호출 min/max = [10,10] (균일), `manifest.totals.statementsExecuted=460`. 추가 SQL: preflight 1 · change_check 1 · recon_summary 1(공유 스냅샷은 2: 트랜잭션 내 1 + 커밋 후 fresh 1) · recon_post_upper 1 · Q-SNAP-01 2 · db_now 1. **L2 는 필수 SQL 토큰 465/465 전부 일치**(preflight 1 + 페이지 460 + change_check 1 + recon 1 + post_upper 1 + snap-after 1), `xact_start` 전후 동일, `required_sql_tokens_verified=true`.
- **최대 메모리**: PostgreSQL 서버 프로세스(격리 인스턴스) RSS 합계 peak — L1 **134,201,344 B(128.0 MiB)**, L2 **131,256,320 B(125.2 MiB)**, L3 **117,829,632 B**, L4 **114,540,544 B** (동시 프로세스 최대 12개, 20ms 표본). Python 프로세스 maxrss **~50.1 MB**. 합계 peak **< 185 MB** (1.0 GiB 상한 대비 18%).
- **임시 공간**: `pg_stat_database.temp_files/temp_bytes` 변화 **0 / 0 bytes** (전 실행 — 디스크 임시 정렬 없음). PGDATA 크기 실행 중 delta L1 +330 KB · L2 +161 KB · L3/L4 0 (WAL). PGDATA 총 **98.9 MB**, 작업 전체 `.tmp/d03_r1c` 최대 **262,554,581 B(250.4 MiB)** < 1.0 GiB(1,073,741,824 B) — fixture 적재 후 261.9 MB에서 번역 끝 262.3 MB.
- **결과 보존 및 재개 동작**:
  - **L1**: 디스크 SQLite `ResultStore` 에 페이지 1~10(터미널 포함) 각 **1회** 원자 커밋, findings 110행·uid 중복 0·commit 총 0.062s(10회). 페이지 메타(scope·cursor·scanned·finding_count)와 finding 이 한 트랜잭션.
  - **L3 (실패 후 같은 커서 재개)**: page 2? — L3 는 **page 4** 커밋 시도에서 부분 쓰기 후 `ResultPersistenceError` → 롤백(스테이징 폐기) → **같은 커서(6000)/같은 page_seq(4)** 로 SQL 재실행 없이 커밋만 재시도(`attempts=[1,2,3,4,4,5,6,7,8,9,10]`) → 성공, 중복 0, findingsRows 110 == findingsKept.
  - **L4 (상한 초과 중단·재개 지점)**: page 4 커밋 2회 시도(1+1 재시도) 모두 실패 → 즉시 중단. **페이지 1~3 커밋 보존**(`committed [1,2,3]`, findings 30, 마지막 커밋 지점 **cursor_after=6000**), 실패 페이지 finding 잔재 0(`stagedResidue=None`, store findingsRows 30 == findingsKept), `aborted.reason=RESULT_PERSISTENCE_FAILED`, verdict `INCOMPLETE`. 전역 커서 재개 API 는 v3/v4 계약에 없고, 페이지 단위 원자 커밋 + 같은 커서 재시도(L3)로 재개하며, L4 의 lastCommitted(cursor 6000)가 보존된 재개 지점이다.
- **재분할·타임아웃 재시도**: L1~L4 모두 `resplitEvents=0`, `retryEvents=0` (finding_cap 5000 대비 페이지별 finding 최대 16건).

---

## 6. 경계·안전 확인

- **운영 DB 미접속**: 모든 실행은 ① 인메모리 SQLite, ② 파일 텍스트 검증, ③ 격리 PG18.7 `127.0.0.1:55437` 일회성 합성 DB(`d03_p2r1c_verify` 1,209행 / `d03_p2r1c_load` 17,401행) 뿐이다. 운영 연결 문자열·자격증명·호스트·실데이터 없음. `psql_source_v4._check_local_dsn` 은 호스트가 `127.0.0.1`/`localhost`/`::1` 이 아니면 거부, 러너는 DB 이름이 `d03_p2r1c_` 접두가 아니면 거부.
- **제품 저장소 무변경**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 유지, `git status` 기존 `?? BLOCKED.md`, `?? reports/` 그대로. 제품 코드에 병합하지 않았다.
- **동결 원본 무변경**: `d03-p0b-*`·`d03-p1b-*`(2종)·`d03-p2b-consistency-fix-20261228` 트리 SHA256 작업 전/후 동일(4/4 unchanged), P2-B `SHA256SUMS.txt` 30/30 OK. 반례 재현은 `sys.dont_write_bytecode=True` 읽기 전용 import(동결 폴더 `__pycache__` 0). 기준선 재실행은 `.tmp` 복사본에서만.
- **PG18.7 설치·기동**: 공식 PGDG(`apt.postgresql.org`)·Debian(`deb.debian.org`) `.deb` 를 SHA256 대조 후 `/workspace/.tmp/d03_r1c/pg_setup/sysroot` 에만 `dpkg-deb -x`(시스템 설치·dpkg 등록 0, 루트 권한 0, `libnss-wrapper` 로 임시 passwd/group uid 1000).
  - `postgresql-18_18.7-1.pgdg13+5_amd64.deb` `c3c67b3e…0ce3c7` OK, `libicu76 76.1-4` `c1bf7629…a01dc` OK, `libnuma1 2.0.19-1` `e578583f…d655` OK, `liburing2 2.9-1` `4b589c00…941ea` OK, `libxslt1.1 1.1.35-1.2+deb13u3` `c8e5a745…26160` OK, `libnss-wrapper 1.1.16-1` `7f1c57d8…90ad9` OK.
- **자원 상한 1.0GiB**: `.tmp/d03_r1c` 최대 262,554,581 B(250.4 MiB), 서버 RSS peak 134.2 MB, Python maxrss 50.1 MB — 상한 대비 여유.
- **종료·정리 확인**: 검증·측정 스크립트가 호출 안에서 `pg_ctl -m fast stop`(trap). 종료 후 `/proc` 에 postgres/psql 프로세스 **0**, `/proc/net/tcp` 에 **55437 LISTEN 없음**(port FREE). `/workspace/.tmp/d03_r1c/` **삭제 완료**(존재하지 않음).
- **외부 통신**: PGDG·Debian 패키지 인덱스/.deb 내려받기 외 0회.

---

## 7. 한계·남은 것

1. **운영 적용 전제**: 이 교정은 격리 조사 도구(`/workspace/downloads/d03-p2r1-c-scanner-complete-20261228/`)에만 반영했다. 운영 DB 대상 실행은 승인 범위 밖이며 별도 단계가 필요하다.
2. **행별 내용 지문의 메모리 비례**: `page_row_versions` 로 17,401행의 `{id: 64bit hash}` 맵을 스캔 메모리에 유지한다. 실제 대규모(수백만 행)에서는 행당 ~16–40 B 수준의 오버헤드가 비례한다(감사 참조안이 허용한 '행 ID + 내용 버전 지문' 방식). 17,401행에서는 431KB 미만 수준이나, 운영 규모 적용 시 메모리 산정이 필요하다.
3. **스냅샷 이후 외부 변경 판정의 비용·시점**: 공유 스냅샷 모드에서만 커밋 직후 `Q-RECON-01` 을 1회 추가 실행한다(46쿼리 대비 +1). 이 신호는 `external_change_after_snapshot` 기록용이며 판정에는 개입하지 않는다. bounded 모드에는 '스냅샷' 자체가 없으므로 이 신호는 쓰지 않는다(내용 지문 대조가 `RESIDUAL_DRIFT` 로 처리).
4. **xact_start 기반 트랜잭션 식별**: `pg_stat_activity.xact_start` 는 자기 백엔드 행이라 권한 제약이 없고 같은 트랜잭션 재시작 시 확실히 바뀐다. 다만 서버 시계 해상도 수준의 극히 짧은 두 트랜잭션이 마이크로초까지 같은 문자열을 만들 가능성은 이론상 0이 아니다 — 이 경우에도 `pg_backend_pid`·`isolation`·`read_only` 와 페이지 내용 해시·토큰 카운트가 보완한다. 실 PG18.7 N5 실측에서는 토큰 문자열이 같아도 `xact_start` 가 달라 탐지됐다.
5. **PG 버전**: 샌드박스 PG **18.7** vs 운영 **18.6**(minor +1) — P1-C 한계 승계. 사용 함수(`hashtextextended`, `pg_current_snapshot`, `txid_current_snapshot`, `xact_start`)는 PG 18 계열에서 실측 확인.
6. **전역 커서 재개 API 없음**: 결과 보존은 페이지 단위 원자 커밋 + 같은 커서 재시도(L3)로 재개하며, 중단 시 보존된 마지막 커밋 cursor(L4: 6000)를 재개 지점으로 남긴다. 스캔 전체를 중단 지점에서 이어 돌리는 API 는 v3/v4 계약에 없다(감사 필수 항목 아님).
7. **부하 측정 분산**: L1 총 소요는 같은 코드·같은 DB에서 실행마다 27.5s~41.8s 로 변동했다(psql 프로세스 460회 기동의 호스트 부하 영향). 최종 보고 수치는 최종 실행 로그(`logs/load-measure-20261228-190739.log`, `load-measure-result.json`) 기준이며, 구조적 지표(호출 수 460·페이지 10·finding 110·RSS·temp)는 안정적으로 동일했다.
8. **`L4 pageStepCountCheck.matches=false`**: L4 는 중단 실행이라 '커밋된 데이터+터미널 페이지 × 46' 공식(138)과 실제 호출(184 = 46×4스텝, 실패한 페이지 4 스텝 포함)이 다르다. 이는 부하 계산식의 한계이며 L1~L3 에서 `matches=true`(460=46×10)로 검증했다.
