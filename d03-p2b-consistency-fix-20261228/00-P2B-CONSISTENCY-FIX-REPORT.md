# D-03 P2-B — 오염 모집단 완전성·시점 일관성 판정 교정 (`EXT-P1-02` BLOCKER · `EXT-P1-03` MAJOR)

- **작업 단위**: `D-03 P2-B` (v8.30 §5.2~5.4 · 사용자 승인 `#175215` ①)
- **문서 성격**: 격리 조사 도구 교정 보고서. **제품 저장소(`/workspace/dart`) 무변경 · 운영 DB 접속·조회·수정 0건**.
- **산출물 폴더**: `/workspace/downloads/d03-p2b-consistency-fix-20261228/`
- **계약 버전**: `d03-p0b-page-contract-v3` (P1-B-R1 `d03-p0b-page-contract-v2` 페이지 계약 유지 + v3 판정·증거 계약)
- **동결 원본**: `downloads/d03-p1b-scanner-remediation-r1-20261228/`·`d03-p1b-scanner-remediation-20261228/`·`d03-p0b-pollution-design-20261228/` 전부 무변경(작업 전후 sha256 동일, `SHA256SUMS.txt` 17/17 OK)

---

## 0. 한눈 결론

- **교정 전 반례 재현 완료**: P1-B-R1 `classify_consistency()` 에 v8.30 §5.2 입력 그대로(`population_rows=17,401 · marker_present_rows=1 · extracted_updated_rows=1 · finding_total=0`)을 넣으면 **`POINT_IN_TIME_COMPLETE` (pointInTimeComplete=true)** 로 오판됨을 직접 호출로 재현했고, 전체 실행기에서도 17,401행 중 마커 1행(첫 행/끝 행 모두)이면 **`POINT_IN_TIME_COMPLETE`** 가 나오는 것을 재현했다(4케이스 전부 `reproduced=true`).
- **구조적 교정**: `classify_coverage(evidence)`(v8.30 §5.4 참조 판정 순서)를 도입하고 `classify_consistency()` 가 이를 사용한다. **단일 스냅샷이 실제 증거(`Q-SNAP-01`: REPEATABLE READ READ ONLY 1트랜잭션, 전후 `pg_current_snapshot()`/`txid_current_snapshot()` 동일)로 입증된 경우에만 `POINT_IN_TIME_COMPLETE`** 를 허용한다. 다중 독립 조회는 별도 제한 판정(`BOUNDED_SCAN_NO_DRIFT_DETECTED` / `POINT_IN_TIME_UNVERIFIED` / `COVERAGE_UNVERIFIED` / `RESIDUAL_DRIFT`)으로 엄격 분리했다.
- **증거 분리**: 마커 컬럼 존재 ≠ 마커 값 존재 ≠ 트리거·갱신 보장 ≠ 전체 마커 커버리지 ≠ 변경 감지 가능성 ≠ 동일 시점 보장. 컬럼 존재만으로는 `POINT_IN_TIME_UNVERIFIED` 이고, 전 행 마커 + 활성 UPDATE 트리거(카탈로그 실측 `Q-TRIGGER-01`)가 입증돼야 다중 조회에서 `BOUNDED_SCAN_NO_DRIFT_DETECTED` 까지 갈 수 있다.
- **원본 행 신원·내용 버전 대조**: 46개 페이지형 쿼리에 `page_identity_hash` / `page_content_hash`(id 집합 해시 · id+xmin+내용+마커+is_fixture 버전 해시)를 추가해 같은 페이지의 규칙 간 일치(`PAGE_IDENTITY_MISMATCH`/`PAGE_CONTENT_MISMATCH`)와 최종 모집단 대조(`Q-RECON-01.identity_hash/content_hash`)를 수행한다. 마커가 놓치는 **조사 시작 전 시작·조사 중 커밋** 변경도 내용 버전 대조가 `RESIDUAL_DRIFT` 로 잡는다.
- **필수 규칙·결과 보존**: `required_query_ids` 전량 설정·전 스텝 실행을 요구(`REQUIRED_RULE_NOT_CONFIGURED`/`REQUIRED_RULE_NOT_EXECUTED_EVERY_STEP` → `INCOMPLETE`), 페이지 완료와 결과 보존을 `ResultStore.commit_page` 원자 단위로 만들고 실패 시 같은 커서 재시도(`max_persist_retries=2`), 소진 시 `RESULT_PERSISTENCE_FAILED`·`INCOMPLETE`·부분 결과 0.
- **검증 결과**:
  - 합성(SQLite 시뮬레이터): **44/44 PASS · 303 단언** (기존 P1-B-R1 30건 시나리오 유지·판정 라벨 갱신 + 신규 T24~T37 14건)
  - 정적 SQL 계약: **v2 기준 242/242 유지 + v3 250/250 PASS** (66블록·68문장·46페이지루프, 쓰기·부작용 0)
  - 격리 PostgreSQL 18.7 실검증: **14 시나리오 · 62 체크 · 62/62 PASS** (`pg18_link/pg18-verify-result.json`)
  - 동결 원본(P1-B-R1) 재실행: **242/242 · 30/30 유지** (동일 사본에서 재실행, 원본 폴더 쓰기 0)
  - 미교정 반례 재현: `repro-before-fix-result.json` **4/4 reproduced**
  - `SHA256SUMS.txt`: 비순환(자기 제외) 전 파일 OK

---

## 1. 승인 범위·경계·산출물

| 구분 | 내용 |
|---|---|
| 승인된 것 | v8.30 §5.2~5.4 에 따른 `EXT-P1-02~03` 교정(판정 구조·증거 계약·12종 검증), 합성·정적·격리 PG18 검증, 보고서 작성 |
| 승인 아닌 것 | 제품 저장소 병합·커밋·푸시, 운영 DB 접속·조회·수정, 외부 수집·발송, 기존 동결 산출물 변경 |
| 실제로 한 것 | P1-B-R1 동결 사본 읽기/복사, v3 격리 사본 구현, 합성·정적 검증, 격리 PG18.7 일회성 인스턴스(127.0.0.1:55433) 실검증, 증거·체크섬 작성 |
| 하지 않은 것 | 운영 DB·운영 VM·운영 자격증명 0, `/workspace/dart` 쓰기 0, 기존 동결 폴더 쓰기 0, 제품 코드 병합 0 |

### 1.1 산출물 목록 (`/workspace/downloads/d03-p2b-consistency-fix-20261228/`)

| 파일 | 역할 |
|---|---|
| `00-P2B-CONSISTENCY-FIX-REPORT.md` | 이 보고서 |
| `repro_before_fix.py` / `repro-before-fix-result.json` | 교정 전 P1-B-R1 `classify_consistency()`·전체 실행기 반례 재현 (4케이스) |
| `population_scanner.py` | **v3 실행기·판정 참조 구현** (`classify_coverage`, `classify_consistency`, `TriggerProof`, 스냅샷 증명 검증, `ResultStore`, 해시 대조) |
| `p2b-scanner-from-r1.patch` | P1-B-R1 `population_scanner.py` → v3 unified diff (961줄) |
| `readonly-query-plan-v2.sql` / `query-inventory-v2.json` / `build_v2_sql.py` / `sql_contract_validator.py` | P1-B-R1 동결 사본(회귀 기준선; 원본과 바이트 동일) |
| `readonly-query-plan-v3.sql` / `query-inventory-v3.json` / `build_v3_sql.py` | v3 SQL(46 페이지 해시 컬럼 주입·Q-RECON-01 해시·`Q-TRIGGER-01`·`Q-SNAP-01`)과 생성기 |
| `sql_contract_validator_v3.py` / `sql-contract-validation-v3.json` | v3 정적 검증기·결과 (250/250) |
| `sql-contract-validation-v2.json` | v2 기준선 검증 결과 (242/242) |
| `scanner_unit_tests.py` / `scanner-unit-test-results.json` | v3 합성 단위 검증 (44 테스트·303 단언·전건 PASS) |
| `baseline-regression/` | 동결 P1-B-R1 동일 사본 재실행 결과(242/242·30/30)와 검증 JSON |
| `evidence/12-item-verification-matrix.json` | 필수 12종 → 합성 T24~T35 / PG18 시나리오 매핑 결과 |
| `pg18_link/` | 격리 PG18.7 키트(fixture v3·psql_source_v3·verify_v3_on_pg18·run_pg18_verify_v3.sh·README·`pg18-verify-result.json`·logs) |
| `SHA256SUMS.txt` | 이 폴더 전 파일(자기 제외) 비순환 SHA256 체크섬 |

---

## 2. 교정 전 `EXT-P1-02` 반례 재현 결과 (P1-B-R1 동결 원본)

`repro_before_fix.py` 는 동결 `downloads/d03-p1b-scanner-remediation-r1-20261228/population_scanner.py` (sha256 `e616a9bb82dfed7396837835308629cf3ef44e309aebeaf8bd7b68f86bcc05e7`, 계약 `d03-p0b-page-contract-v2`)를 읽기 전용 import 만 해 재현했다. 운영 DB·네트워크 0.

| 케이스 | 입력 | P1-B-R1 결과 | 판정 |
|---|---|---|---|
| R1 직접 호출 (v8.30 §5.2 그대로) | `marker_source="extracted_updated_at"`, `population_rows=17401`, `marker_present_rows=1`, `extracted_updated_rows=1`, `finding_total=0`, `truncated=False`, `aborted=None`, `reconciliation.ok=True`, `page_preconditions_ok=True`, `recheck_rounds=0`, `recheck_residual_drift=False` | **`POINT_IN_TIME_COMPLETE`** · `pointInTimeComplete=true` · reasons `SNAPSHOT_BOUNDED_BY_FIXED_UPPER_ID, NO_CHANGE_DETECTED, RECONCILIATION_OK` | **재현 (오판)** |
| R2 전체 실행기 | 합성 17,401행, 마커(id=1) 1행만 존재(나머지 extracted_updated_at·extracted_at NULL), 4개 규칙, page_size 2000 | `POINT_IN_TIME_COMPLETE` · dataPages 9 · scannedCountTotal 17,401 | **재현 (오판)** |
| R3 전체 실행기 변형 | 17,401행, 마지막 행(id=17,401) 1행만 마커 | `POINT_IN_TIME_COMPLETE` | **재현 (오판)** |
| R4 소규모 변형 | 30행 중 1행만 마커 | `POINT_IN_TIME_COMPLETE` | **재현 (오판)** |

→ `repro-before-fix-result.json`: `allReproduced=true` (R1~R4 전부).

**원인**: P1-B-R1 `classify_consistency()` 는 `change_check.marker_present_rows == 0` 인 경우만 미검증으로 막았고, `population_rows` 대비 마커 커버리지(1/17,401)를 보지 않았으며, 컬럼 존재(`has_extracted_updated_at`)+주 마커 소스+변경 0건이면 다중 독립 조회임에도 `POINT_IN_TIME_COMPLETE` 를 반환했다. 또한 `marker_present_rows` 는 `extracted_at` 대체 마커까지 포함하는 값이라 컬럼(트리거) 보장과도 분리돼 있지 않았다.

---

## 3. 교정 구조

### 3.1 판정 원칙 — `classify_coverage(evidence)` (v8.30 §5.4 참조 구현 그대로)

```python
def classify_coverage(evidence):
    if evidence["aborted"]: return "INCOMPLETE"
    if not evidence["population_reconciled"]: return "RECONCILIATION_MISMATCH"
    if not evidence["page_contract_valid"]: return "INCOMPLETE"
    if evidence["findings_truncated"]: return "INCOMPLETE"
    if not evidence["required_rules_complete"]: return "INCOMPLETE"
    if not evidence["row_identity_coverage_proven"]: return "COVERAGE_UNVERIFIED"
    if evidence["shared_snapshot_proven"]: return "POINT_IN_TIME_COMPLETE"
    if not evidence["change_detection_proven"]: return "POINT_IN_TIME_UNVERIFIED"
    if evidence["residual_drift"]: return "RESIDUAL_DRIFT"
    return "BOUNDED_SCAN_NO_DRIFT_DETECTED"
```

### 3.2 판정 상태 전이표 (입력 조건 → 판정)

| 순서 | 상태 | 전이 조건(증거) | `pointInTimeComplete` | 이번 구성에서의 대표 원인 |
|---:|---|---|---|---|
| 1 | `INCOMPLETE` | `aborted` (타임아웃·메타/내용/신원 불일치·절단 계약·보존 실패 등) | false | `PAGE_CONTENT_MISMATCH`, `PAGE_IDENTITY_MISMATCH`, `PAGE_META_MISMATCH`, `RESULT_PERSISTENCE_FAILED` |
| 2 | `RECONCILIATION_MISMATCH` | `not population_reconciled` (총계·경계·형상·uid 중복·신원 해시 불일치) | false | `SCANNED_TOTAL!=SCAN_UNIVERSE`, `IDENTITY_HASH_MISMATCH`, `SHAPE_TOTAL_*` |
| 3 | `INCOMPLETE` | `not page_contract_valid` (페이지 전제 실패: 커서 체인·NO_DATA_PAGES 등) | false | 페이지 메타·시각 결손 |
| 4 | `INCOMPLETE` | `findings_truncated` (변경 감지 절단 등) | false | `change_check.truncated=True` |
| 5 | `INCOMPLETE` | `not required_rules_complete` (필수 규칙 미설정/전 스텝 미실행) | false | `REQUIRED_RULE_NOT_CONFIGURED:*`, `REQUIRED_RULE_NOT_EXECUTED_EVERY_STEP:*` |
| 6 | `COVERAGE_UNVERIFIED` | `not row_identity_coverage_proven` (페이지 신원 해시 합 ≠ 최종 모집단 신원 해시 또는 해시 증거 없음) | false | `ROW_IDENTITY_COVERAGE_UNPROVEN`, `IDENTITY_DIGEST_MISMATCH`, `PAGE_IDENTITY_HASH_MISSING` |
| 7 | `POINT_IN_TIME_COMPLETE` | 위 공통 조건 충족 + **`shared_snapshot_proven`** — `Q-SNAP-01` 실측으로 단일 트랜잭션(REPEATABLE READ/SERIALIZABLE)·READ ONLY·동일 backend pid·전후 `pg_current_snapshot()`/`txid_current_snapshot()` 동일 입증 | **true** | `SHARED_SNAPSHOT_PROVEN` |
| 8 | `POINT_IN_TIME_UNVERIFIED` | 위 공통 조건 충족·공유 스냅샷 없음 + **`not change_detection_proven`** — 주 마커(`extracted_updated_at`) 아님 / 트리거 미입증 / 마커 커버리지 불완전(`marker_present_rows` 또는 `extracted_updated_rows` ≠ `population_rows`) / 변경 검사 절단 | false | `CHANGE_MARKER_UNAVAILABLE`, `FALLBACK_CHANGE_MARKER`, `TRIGGER_NOT_PROVEN`, `MARKER_COVERAGE_INCOMPLETE(n/m,extracted_updated=k)` |
| 9 | `RESIDUAL_DRIFT` | 공통 조건 + `change_detection_proven` + **`residual_drift`** — 재확인 잔여 변경 / 변경 행 잔존 / 내용 버전 대조 불일치(재확인으로 해소되지 않음) | false | `CHANGED_DURING_RECHECK`, `CHANGED_ROWS_REMAIN`, `CONTENT_VERSION_DRIFT` |
| 10 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | 공통 조건 + `change_detection_proven` + `residual_drift=False` (다중 독립 조회의 **제한 판정**; 스냅샷 보장 아님) | false | `CHANGE_DETECTION_PROVEN`, `NO_CHANGE_DETECTED`, `RECONCILIATION_OK`, `BOUNDED_MULTI_QUERY` |

- `classify_consistency()` 는 기존 키워드 인자를 그대로 받고, v3 증거는 생략 시 **보수적 기본값(미입증)** 이다.
  - v8.30 §5.2 반례 호출을 교정 후 그대로 실행하면 → `COVERAGE_UNVERIFIED` (증거 미제공 = 미입증, COMPLETE 불가).
  - "나머지 정상"을 v3 증거로 명시(`row_identity_coverage_proven=True`, 트리거 입증 등)한 동일 반례 → **`POINT_IN_TIME_UNVERIFIED`**, reason `MARKER_COVERAGE_INCOMPLETE(1/17401,extracted_updated=1)`.
- 반환값에는 `verdict` · `pointInTimeComplete` · `reasons` · `evidence`(9키, §5.4 이름 그대로) · `markerCoverage` · `snapshotProof` · `snapshotProofIssues` · `recheckRounds` · `residualDrift` 가 포함된다.

### 3.3 증거 계약 상세

1. **마커 vs 트리거 vs 커버리지 (EXT-P1-02)**
   - `has_extracted_updated_at`(컬럼 존재)는 더 이상 판정 근거가 아니다.
   - `TriggerProof`(신규): `PreflightInfo.trigger_proof`. PG 어댑터는 `Q-TRIGGER-01` 로 `pg_trigger`·`pg_get_triggerdef`·`pg_proc.prosrc` 를 실제 조회해 **활성(`tgenabled in ('O','A')`) 행 수준 BEFORE/AFTER UPDATE 트리거가 `NEW.extracted_updated_at` 에 값을 대입**하는지 확인한다. `uses_clock_timestamp` / `uses_transaction_timestamp` 도 기록한다.
   - `marker_coverage_complete = population_rows>0 and marker_present_rows==population_rows and extracted_updated_rows==population_rows`.
   - `change_detection_proven = (marker_source=="extracted_updated_at") and trigger_proven and marker_coverage_complete and not change_check.truncated`.
   - `marker_present_rows`(extracted_at 대체 포함)와 `extracted_updated_rows`(주 마커만)를 둘 다 요구한다.
2. **행 신원·내용 버전 대조 (EXT-P1-03)**
   - 46개 페이지형 쿼리 `page_meta` 에 추가:
     - `page_identity_hash = sum(hashtextextended('id:'||id::text, 0))`
     - `page_content_hash = sum(hashtextextended('ver:'||id||':'||xmin::text||':'||md5(coalesce(extracted::text,'<null>'))||':'||extracted_updated_at||':'||extracted_at||':'||is_fixture, 0))`
   - `_scan_loop` 는 한 페이지 스텝의 모든 규칙 쿼리 결과에서 `scanned_count/min/max/u0/non_object` 뿐 아니라 `page_identity_hash`(다르면 `PAGE_IDENTITY_MISMATCH`)·`page_content_hash`(다르면 `PAGE_CONTENT_MISMATCH`)를 비교한다 → 어긋나면 중단(`INCOMPLETE`).
   - `Q-RECON-01` 에 `identity_hash`·`content_hash`(비픽스처 필터) 추가. 페이지 합산 해시 == 최종 모집단 해시일 때만 `identityDigestMatch=True`/`identityCoverageProven=True` (아니면 `IDENTITY_HASH_MISMATCH` → `RECONCILIATION_MISMATCH`).
   - 내용 버전 불일치는 `contentDrift=True` → `RESIDUAL_DRIFT`. 단, 재확인 라운드가 있고 재확인 후 잔여 변경 0이면 `contentDigestExplainedByRecheck=True` 로 기록해 `BOUNDED_SCAN_NO_DRIFT_DETECTED`(재확인으로 해소된 드리프트)로 판정한다(여전히 COMPLETE 아님).
3. **단일 스냅샷 vs 다중 독립 조회 분리 (EXT-P1-03)**
   - `snapshot_mode = "bounded_multi_query"(기본)` 또는 `"shared_snapshot"`.
   - `shared_snapshot` 모드에서 소스는 `begin_snapshot()`/`snapshot_proof()`/`end_snapshot()` 를 제공해야 한다(없으면 `ValueError`). 스캔은 `Q-SNAP-01` 로 트랜잭션 시작 전후의 `pg_current_snapshot()`·`txid_current_snapshot()`·`pg_backend_pid()`·`transaction_isolation`·`transaction_read_only` 를 실측한다.
   - `validate_snapshot_proof`: 전후 스냅샷 토큰 동일·txid 스냅샷 동일·backend pid 동일·격리 수준 REPEATABLE READ/SERIALIZABLE·READ ONLY·단일 트랜잭션 — 하나라도 어긋나면 입증 실패.
   - `shared_snapshot_proven=True` 는 유효한 `snapshot_proof` 가 있을 때만 참이 되며, 이때만 `POINT_IN_TIME_COMPLETE` 가 허용된다(플래그만 넘기고 증거가 없으면 거부 → 제한 판정으로 떨어짐).
   - 다중 독립 조회(`bounded_multi_query`)는 `shared_snapshot_proven=False` 를 명시한 증거를 남기며, `NO_CHANGE_DETECTED` 로 승격하지 않는다.
4. **필수 규칙 완전성**
   - `PopulationScanner(..., required_query_ids=[...])`. 기본은 `[Q-K00-01]`(기존 호환). PG18 검증은 페이지 루프 46개 쿼리 전부를 필수로 전달했다.
   - `ruleCoverage.dataSteps` 와 쿼리별 실행 횟수를 기록해, 미설정(`REQUIRED_RULE_NOT_CONFIGURED`) 또는 일부 데이터 스텝 미실행(`REQUIRED_RULE_NOT_EXECUTED_EVERY_STEP`)이 있으면 `required_rules_complete=False` → `INCOMPLETE`.
5. **페이지 완료와 결과 보존의 원자성**
   - `ResultStore` 프로토콜(`commit_page(page, findings)`). 페이지 메타·커서 확정과 finding 확정을 한 커밋 단위로 묶는다.
   - `ResultPersistenceError` 발생 시 그 페이지의 finding·페이지 기록을 폐기하고 같은 커서로 재시도(`max_persist_retries=2`, `persistRetryEvents` 기록). 상한 초과 시 `RESULT_PERSISTENCE_FAILED` 중단 → `INCOMPLETE`, 커서·페이지 수·finding 에 실패 페이지 잔재 0.
6. **재확인 라운드(기존 유지 + v3 판정 연계)**
   - 스캔 중 변경 행이 마커에서 검출되면 기존처럼 `recheck_ids` 로 해당 id 만 재확인하고 이전 finding 을 supersede 한다. 연속 재확인 중 다시 변경되면 `RESIDUAL_DRIFT`. 재확인 후 깨끗하면 `BOUNDED_SCAN_NO_DRIFT_DETECTED`(pointInTimeComplete=false).

### 3.4 SQL 변경 (`readonly-query-plan-v2.sql` → `readonly-query-plan-v3.sql`)

`build_v3_sql.py` 가 v2 를 기계 변환한다. 규칙 술어 원문은 보존하며 주입 조각 제거 시 v2 블록과 바이트 동일함을 검증기 B-05/B-06 으로 확인했다.

- 46/46 페이지형 블록: `page_meta` 에 `page_identity_hash`, `page_content_hash` 추가 + 최종 SELECT 에 `m.page_identity_hash, m.page_content_hash` 추가.
- `Q-RECON-01`: `identity_hash`, `content_hash` 컬럼 추가.
- 신규 블록 2개:
  - `Q-TRIGGER-01`: `pg_trigger`/`pg_class`/`pg_proc` 카탈로그 실측(활성 여부 `tgenabled`, 행 수준 `tgtype & 1`, UPDATE `tgtype & 16`, 함수 본문의 `NEW.extracted_updated_at :=` 대입, `clock_timestamp()`/`now()` 사용 여부).
  - `Q-SNAP-01`: `pg_backend_pid()`, `transaction_isolation`, `transaction_read_only`, `pg_current_snapshot()::text`, `txid_current_snapshot()::text`, `pg_current_xact_id_if_assigned()::text`, `clock_timestamp()::text`.
- 결과: v3 = **66블록 · 68문장 · 46 페이지루프**. v2 사본은 그대로 두어 기존 242/242 검증기를 그대로 재실행했다.

---

## 4. 필수 검증 12종 결과

`evidence/12-item-verification-matrix.json` 참조. 합성은 인메모리 SQLite 시뮬레이터(T24~T35), 실환경은 격리 PostgreSQL 18.7 시나리오(S01~S11)다.

| # | 검증 항목 | 합성(T) 결과 | PG18(S) 결과 | 핵심 확인 |
|---:|---|---|---|---|
| 1 | 전체 중 마커 1행만 존재 | **T24 PASS** (직접 판정 + 17,401행 전체 실행기) | **S06 PASS** (1,209행 중 1행) | 교정 후 `POINT_IN_TIME_UNVERIFIED` · `pointInTimeComplete=false` · `MARKER_COVERAGE_INCOMPLETE(1/17401…)` / `(1/1209…)` |
| 2 | 마커 일부 null | **T25 PASS** (600/1000, 대조군 1000/1000) | **S06b PASS** (809/1209) | 부분 null → `POINT_IN_TIME_UNVERIFIED`; 전 행 + 트리거 입증 대조군 → `BOUNDED_SCAN_NO_DRIFT_DETECTED` |
| 3 | 마커 컬럼만 존재·갱신 보장 없음 | **T26 PASS** (실행기 + 카탈로그 파서 5케이스) | **S07 PASS** (트리거 DROP) | `triggerProof.update_trigger_proven=false` → `POINT_IN_TIME_UNVERIFIED`, `TRIGGER_NOT_PROVEN` |
| 4 | 스캔 중 기존 행 변경 | **T27 PASS**(마커 갱신·재확인), **T28 PASS**(마커 미갱신→내용 버전 대조) | **S04 PASS**(마커 갱신·재확인), **S05 PASS**(조사 전 tx 커밋) | T27/S04: `changed_ids=[5]`·재확인 1회·`BOUNDED_SCAN_NO_DRIFT_DETECTED`/`pointInTimeComplete=false`; T28: `RESIDUAL_DRIFT`·`CONTENT_VERSION_DRIFT` |
| 5 | 동일 페이지 규칙별 원본 내용 변경 | **T29 PASS** | **S09b PASS** | `PAGE_CONTENT_MISMATCH` 중단 → `INCOMPLETE` (행 수·min·max 동일해도 차단) |
| 6 | 행 수·최소·최대 동일, 중간 ID 집합 변경 | **T30 PASS** (같은 페이지 / 페이지 간) | **S09 PASS** (delete 250 + insert 299, 총계 1208·min1·max1209 동일) | 같은 페이지: `PAGE_IDENTITY_MISMATCH`→`INCOMPLETE`; 페이지 간: `IDENTITY_HASH_MISMATCH`만 기록→`RECONCILIATION_MISMATCH` (S09 failures에 SCANNED_TOTAL·SHAPE 실패 없음) |
| 7 | `is_fixture` 여부 변경 | **T31 PASS** (false→true / true→false) | **S08 PASS** (false→true) | 모두 `RECONCILIATION_MISMATCH` (S08: scanned 1209 vs recon 1208) |
| 8 | 조사 시작 전 시작·조사 중 커밋된 변경 | **T32 PASS** | **S05 PASS** | 트리거가 tx 시작 시각(`clock_timestamp`을 UPDATE 시점에 찍음, scan_started_at보다 이전)으로 마커를 찍어 마커 변경 검사는 `finding_total=0` 미검출 → 내용 버전 대조 불일치 → **`RESIDUAL_DRIFT`** (`CONTENT_VERSION_DRIFT`), `pointInTimeComplete=false` |
| 9 | 필수 규칙 누락 | **T33 PASS** (Q-SIM-B 누락) | **S11 PASS** (Q-K08-06 누락) | `REQUIRED_RULE_NOT_CONFIGURED:*` → `INCOMPLETE`; 전 규칙 대조군 `BOUNDED_SCAN_NO_DRIFT_DETECTED` |
| 10 | 결과 보존 실패 및 재시도 | **T34 PASS** (1회 실패 성공 / 상한 초과) | **S10a PASS** / **S10b PASS** | 1회 실패→재시도 성공: `persistRetries=1`·페이지 1회씩 커밋·finding 10,830·중복 uid 0·`BOUNDED_SCAN_NO_DRIFT_DETECTED`; 반복 실패: `RESULT_PERSISTENCE_FAILED`·`INCOMPLETE`·pagesCommitted=1·부분 finding 0(실패 페이지 finding 미포함, S10b findingsKept=4,508=page1만) |
| 11 | 원본 행 신원과 내용 버전 대조 | **T35 PASS** | **S01/S02 PASS** | 모든 페이지에 해시 존재, 합산 해시 == `Q-RECON-01` 값, 내용 변경 시 해시 변화 확인; S01/S02 모두 `identityDigestMatch=true`·`contentDigestMatch=true`·`identityCoverageProven=true` |
| 12 | 실제 동일 스냅샷 격리 PG18 검증(가능한 범위) | **T36 PASS**(공유 스냅샷 모드 합성) · **T37 PASS**(§5.4 10분기) | **S02 PASS**, **S03 PASS** | S02: REPEATABLE READ READ ONLY 1트랜잭션, `Q-SNAP-01` 전후 스냅샷 `1316:1316:` 동일·backend pid 424 동일·read_only true → **`POINT_IN_TIME_COMPLETE`** (`pointInTimeComplete=true`); S03: 스캔 중 외부 UPDATE 커밋에도 스냅샷 해시 불변(스캔 후 사후 조회는 7000000 확인, `scanReconContentHash != freshReconContentHash`) → 여전히 `POINT_IN_TIME_COMPLETE` |

전 항목 합성·PG18 **PASS**. (`12-item-verification-matrix.json: allItemsPassed=true`)

---

## 5. 추가 검증 (v8.30 §5.4 판정 순서·공유 스냅샷·정적 계약)

- **T37**: `classify_coverage` 10분기 순서를 하나씩 반전시켜 확인(aborted→INCOMPLETE, recon→RECONCILIATION_MISMATCH이 스냅샷보다 우선, page contract/findings truncated/required rules→INCOMPLETE, row identity→COVERAGE_UNVERIFIED, shared snapshot→COMPLETE, change detection→POINT_IN_TIME_UNVERIFIED, residual drift→RESIDUAL_DRIFT, 그 외→BOUNDED_SCAN_NO_DRIFT_DETECTED). `classify_consistency` 반환 `evidence` 키 9종이 §5.4 이름과 일치.
- **T36**: 합성 공유 스냅샷 모드에서 토큰이 전후 동일하면 `POINT_IN_TIME_COMPLETE`, 토큰이 달라지면 입증 거부(`shared_snapshot_proven=false`) → `BOUNDED_SCAN_NO_DRIFT_DETECTED`, `pointInTimeComplete=false`.
- **T23** 판정 매트릭스(확장): 레거시 호출은 `COVERAGE_UNVERIFIED`(COMPLETE 금지), 유효한 스냅샷 증거가 있을 때만 COMPLETE, 토큰/격리수준 불일치·증거 없는 플래그는 거부 등 23단언.
- **v3 정적 SQL 검증**: `sql_contract_validator_v3.py` → **250/250 PASS** (`checks 250 · failed 0 · allPassed true · 66 blocks · 68 statements · 46 page loop · baselineV2Checks 242 · v3AddedChecks 8`). 추가 검사 B-00~B-07: v3 헤더, 46 페이지 해시 주입, Q-RECON-01 해시, Q-TRIGGER-01, Q-SNAP-01, 주입 조각 제거 시 v2 블록과 바이트 동일(46/46 + RECON), 신규 블록 단일 SELECT, 쓰기·부작용 구문 0.

---

## 6. 격리 PostgreSQL 18.7 실검증 상세

- **엔진**: PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5), `127.0.0.1:55433`, 일회성 DB `d03_p2b_verify`, 합성 fixture 1,209행(v2 fixture + v3 트리거 `trg_dart_disclosures_extracted_updated_at`: `BEFORE UPDATE … NEW.extracted_updated_at := clock_timestamp()`).
- **결과 파일**: `pg18_link/pg18-verify-result.json` — **14 시나리오 · 62 체크 · 62/62 PASS · allPassed=true** (실행 로그 `pg18_link/logs/pg18-verify-*.log`, 총 65s + 기동).
- **접속 경계**: 모든 DSN 이 `127.0.0.1:55433` 로컬만 사용(코드에서 비루프백 호스트 거부). 운영 DB·5432/5499 접속 0.

| 시나리오 | 체크 | 기대·실측 판정 | 주요 실측 |
|---|---:|---|---|
| S01 bounded 기준선 | 10/10 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` (pointInTimeComplete=false) | trigger proof true(clock_timestamp) · required 46/46 · scanned 1,209(3 데이터 페이지) · findingsKept 10,830 (`Q-K07-06` 7,200 · `Q-K00-01` 8 · `Q-K00-02` 2) · recon ok · identity/content digest 일치 · 마커 1209/1209 |
| S02 단일 스냅샷 | 6/6 | **`POINT_IN_TIME_COMPLETE`** (pointInTimeComplete=true) | REPEATABLE READ READ ONLY 1트랜잭션 · snapshot `1316:1316:` 전후 동일 · txid 동일 · backend pid 424 동일 · read_only true · scanned 1,209 · findingsKept 10,830 |
| S03 단일 스냅샷 + 스캔 중 외부 커밋 | 5/5 | **`POINT_IN_TIME_COMPLETE`** | page1 이후 `UPDATE id=5 fundingAmount=7000000` 커밋 → 사후 조회는 7000000 확인, 스캔 스냅샷 해시(-119116…387) ≠ 사후 해시(-132635…841), snapshot `1350:1350:` 동일 |
| S04 bounded + 스캔 중 변경 | 5/5 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | `initialChangeCheck.changed_ids=[5]` · 재확인 1회 · `contentDigestMatch=false` + `contentDigestExplainedByRecheck=true` · 최종 변경 0 |
| S05 bounded + 조사 전 tx 커밋 | 5/5 | **`RESIDUAL_DRIFT`** | aux 마커 `16:09:31.068137` < scan_started_at `16:09:31.168071` → 마커 검사 `finding_total=0` · `contentDigestMatch=false` · `CONTENT_VERSION_DRIFT` |
| S06 마커 1/1209 | 4/4 | `POINT_IN_TIME_UNVERIFIED` | marker_present=1 · extracted_updated=1 · 트리거 입증 true · `MARKER_COVERAGE_INCOMPLETE(1/1209,extracted_updated=1)` |
| S06b 마커 809/1209 | 3/3 | `POINT_IN_TIME_UNVERIFIED` | `MARKER_COVERAGE_INCOMPLETE(809/1209,extracted_updated=809)` |
| S07 트리거 없음 | 3/3 | `POINT_IN_TIME_UNVERIFIED` | `enabled_trigger_count=0` · `update_trigger_proven=false` · `TRIGGER_NOT_PROVEN` (마커 1209/1209 존재) |
| S08 is_fixture 변경 | 3/3 | `RECONCILIATION_MISMATCH` | scanned 1209 vs recon 1208 · `SCANNED_TOTAL`·`SHAPE_TOTAL`·`IDENTITY_HASH_MISMATCH` |
| S09 중간 ID 집합 변경 | 4/4 | `RECONCILIATION_MISMATCH` | scanned 1208 = recon 1208 · min1 max1209 동일 · failures = **`IDENTITY_HASH_MISMATCH`만** (pages -135514…630 vs recon -146527…148) |
| S09b 같은 페이지 내용 변경 | 3/3 | `INCOMPLETE` | `aborted PAGE_CONTENT_MISMATCH` (`Q-K00-02 content_hash 134593…794 != ref 148353…095`) · pageSize 500 · cursor 0 |
| S10a 보존 재시도 | 4/4 | `BOUNDED_SCAN_NO_DRIFT_DETECTED` | `persistRetries=1` · 페이지 1~4 각 1회 커밋(500/500/209+터미널) · findingsKept 10,830 · uid 중복 0 |
| S10b 보존 재시도 소진 | 4/4 | `INCOMPLETE` | `RESULT_PERSISTENCE_FAILED`(cursor 500, pageSeq 2) · attempts 2(1+1) · pagesCommitted=1 · findingsKept=4,508(page1만) · 저장소 커밋 [1] |
| S11 필수 규칙 누락 | 3/3 | `INCOMPLETE` | `requiredRulesComplete=false` · `REQUIRED_RULE_NOT_CONFIGURED:Q-K08-06` |

---

## 7. 기존 정적·합성 회귀 결과

| 검증 | 결과 | 증거 |
|---|---|---|
| 동결 P1-B-R1 원본 무변경(작업 전/후 sha256 동일, `sha256sum -c` 17/17 OK) | **통과** | 작업 전후 체크섬 비교(동일), `baseline-regression/r1-baseline-rerun.json` |
| 동결 P1-B-R1 동일 사본 재실행 — 정적 SQL 계약 | **242/242 PASS** · failed 0 · allPassed true (64블록·66문장·46페이지루프) | `baseline-regression/sql-contract-validation-v2.json` |
| 동결 P1-B-R1 동일 사본 재실행 — 합성 단위 | **30/30 PASS** · 186단언 · failedIds [] | `baseline-regression/scanner-unit-test-results.json` |
| v3 폴더 — v2 기준선 사본 정적 검증 | **242/242 PASS** | `sql-contract-validation-v2.json` |
| v3 폴더 — v3 SQL 정적 검증 | **250/250 PASS** (242 기준 검사 유지 + 8 추가) | `sql-contract-validation-v3.json` |
| v3 폴더 — 합성 단위 | **44/44 PASS · 303 단언** (P1-B-R1 30건 시나리오 유지 + 신규 14건 T24~T37) | `scanner-unit-test-results.json` |
| 교정 전 반례 재현 | **4/4 reproduced** | `repro-before-fix-result.json` |
| `SHA256SUMS.txt` 비순환 검증 | 전 파일 OK (자기 제외) | `SHA256SUMS.txt` |

- **기존 30건 시나리오 유지 방식**: T01~T22 의 시나리오·커서/절단/재분할/형상/대조/회계 단언은 그대로 두고, **v8.30 계약 변경에 따라 판정 라벨 기대값만 갱신**했다.
  - `POINT_IN_TIME_COMPLETE` 기대 → `BOUNDED_SCAN_NO_DRIFT_DETECTED` (T01~T08, T09a, T10a, T11, T17, T18, T20 등) — 다중 독립 조회는 이제 COMPLETE 가 아니다.
  - T12a(재확인) `POINT_IN_TIME_RECONCILED` → `BOUNDED_SCAN_NO_DRIFT_DETECTED`, T15c(약마커) `POINT_IN_TIME_WEAK_MARKER` → `POINT_IN_TIME_UNVERIFIED`.
  - T16 은 v2 242/242 + v3 250/250 을 함께 검증하도록 확장(4→10 단언), T23 은 §5.4 매트릭스로 확장(13→23 단언).
  - 원본 R1 폴더 자체는 수정하지 않았고, 동일 사본 재실행으로 30/30 원본 결과가 그대로 유지됨을 별도 확인했다(위 표).

---

## 8. 경계·안전 확인

- **운영 DB 미접속**: 본 작업의 모든 실행은 ① 인메모리 SQLite(합성), ② 파일 텍스트 검증, ③ 격리 PG18.7 `127.0.0.1:55433` 일회성 합성 DB(`d03_p2b_verify`) 뿐이다. 운영 DB 연결 문자열·자격증명·호스트는 코드·로그·결과 어디에도 없다. PG 어댑터는 DSN 호스트가 `127.0.0.1`/`localhost`/`::1` 이 아니면 거부하고, 검증 러너는 DB 이름이 `d03_p2b_` 접두가 아니면 거부한다.
- **제품 저장소 무변경**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 유지, 작업 전후 동일(`git status` 는 기존 `?? BLOCKED.md`, `?? reports/` 그대로). 제품 코드에 병합하지 않았다(브리프대로 별도 조사 도구).
- **동결 원본 무변경**: `d03-p1b-scanner-remediation-r1-20261228`(전 17파일 체크섬 작업 전후 동일·`SHA256SUMS.txt` 17/17 OK), `d03-p1b-scanner-remediation-20261228`·`d03-p0b-pollution-design-20261228` 체크섬 작업 전후 동일. 재실행은 `.tmp` 동일 사본에서만 수행했다.
- **PG18 설치·안전**: 공식 PGDG/Debian `.deb`(SHA256 대조)를 `.tmp` sysroot 에만 `dpkg-deb -x` 전개(시스템 설치·dpkg 등록 0), 루트 권한 0. 격리 포트 `55433`(listen 0, 종료 후 LISTEN 소켓 없음·잔여는 로컬 psql 연결의 TIME-WAIT 뿐), 데이터 디렉터리 40MB·sysroot 75MB. 작업 종료 후 `/workspace/.tmp/d03_p2b/` 전체 삭제(임시 정리).
- **외부 통신**: 공식 PGDG(`apt.postgresql.org`)·Debian(`deb.debian.org`)에서 PG18.7 `.deb` 를 받는 데만 사용. 그 외 외부 통신·수집·발송 0.

---

## 9. 한계·남은 것

1. **운영 적용 전제**: 이 교정은 격리 조사 도구(`/workspace/downloads/d03-p2b-consistency-fix-20261228/`)에만 반영했다. 운영 DB 대상 실행은 이번 승인 범위 밖이며, 필요 시 승인된 읽기 전용 role 로 별도 단계가 필요하다.
2. **PG 버전**: 샌드박스 PG **18.7**(Debian 18.7-1.pgdg13+5) vs 운영 **18.6**(minor +1) — P1-C 한계를 승계한다. `hashtextextended`, `pg_current_snapshot()`, `txid_current_snapshot()` 등 사용 함수는 PG 18 계열에서 실측 확인했으나 18.6 동등성은 minor 차이 수준으로만 봤다.
3. **보수적 마커 커버리지 정책**: v8.30 §5.2 는 "일부 과거 행 마커가 null 이어도 트리거가 모든 변경에서 신뢰할 수 있음이 입증되면 다른 방식의 완전성 보증 가능"을 언급하지만, 이번 구현은 **마커 값 전 행 존재(`marker_present_rows == extracted_updated_rows == population_rows`) + 활성 UPDATE 트리거 대입 입증**을 모두 요구한다. 부분 null 을 다른 방식으로 보증하는 경로는 구현하지 않았고, 해당 경우 `POINT_IN_TIME_UNVERIFIED`(보수적 차단)로 처리한다.
4. **bounded 모드의 의미**: `BOUNDED_SCAN_NO_DRIFT_DETECTED` 는 "주 마커·트리거·전 행 커버리지로 변경 감지가 가능하고, 재확인·내용 버전 대조에서 잔여 드리프트가 없었다"는 제한 판정이며 동일 시점 스냅샷 보장이 아니다. 조사 시작 전 시작돼 조사 중 커밋된 변경은 마커 시각이 조사 시작 전이므로 마커 검사로는 놓치지만, 이미 읽은 페이지와 최종 모집단의 **내용 버전 해시 대조**가 `RESIDUAL_DRIFT` 로 잡는다(S05/T32 실측). 만약 그 변경이 해당 페이지를 읽기 전에 커밋돼 모든 페이지가 사후 상태를 일관되게 읽었다면 bounded 판정은 "드리프트 미검출"로 남는다(스냅샷 주장 아님).
5. **성능**: 격리 합성 fixture 1,209행 기준으로 검증했다. 운영 17,401행 규모에서 다중 psql 조회(46쿼리×페이지 스텝)의 소요 시간과 해시 집계 비용은 이번 범위에서 측정하지 않았다(구조상 단일 스냅샷 모드에서는 1 트랜잭션 유지 시간이 길어질 수 있어 별도 부하 산정이 필요).
6. **트리거 시점 주의**: `Q-TRIGGER-01`·`TriggerProof` 는 트리거의 `NEW.extracted_updated_at` 대입 여부와 `clock_timestamp()`/`now()` 사용을 기록하지만, 운영 DB 의 실제 트리거가 어떤 함수를 쓰는지는 운영 접속 없이 확인할 수 없다(이번 격리 fixture 의 트리거는 `clock_timestamp()` 사용). 운영에서 `now()`(트랜잭션 시작 시각) 트리거를 쓴다면 조사 전 시작 트랜잭션의 늦은 커밋을 마커가 놓칠 수 있고, 이 경우 내용 버전 대조가 최종 방어선이다.
