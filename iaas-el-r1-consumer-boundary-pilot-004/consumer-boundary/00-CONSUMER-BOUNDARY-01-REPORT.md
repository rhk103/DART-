# 00 — IAAS 실행 계층 R1 Consumer Boundary Closure 01 (`TCLOS-F01~03`, `CB-01~10`) 교정 보고서

- 계층: `IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY` · 버전 `1.3.0-consumer-boundary`
- 산출물 경로: `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/` (신규 폴더)
- 입력: Astra `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003` 독립 재감사 (`Handover v11.8`, 커밋 `b5aa7983703e9d47f204ca32f420afd889edc62e`, 원문 `/workspace/iaas-interop/inbox/IAAS-EL-R1-TRUST-CLOSURE-PILOT-003/reply-raw.txt`)의 `TCLOS-F01~03` + `CB-01~10`
- 기준 사본: `/workspace/downloads/iaas-execution-layer-trust-closure-01/` 41파일 (v1.2.1-trust-closure, 바이트 무수정 · 아래 6절 동결 265 증명)
- 실행 환경: `python3 -I -B -S`(Python 3.12.16), `shell=False`, 임시 루트 `/workspace/.tmp/iaas_consumer_boundary_01/` (종료 시 `0파일 / 0B`), `__pycache__`/`.pyc` 생성 0
- 안전 경계: `fixture_only=true` · `independent_execution=false` · `real_candidate_executed=false` · 실제 제품 663건 독립 실행 `NOT_RUN` · TR-GATE `0/5` · EX-10 준비 게이트 5개 `UNCONFIRMED` · `NOT_READY / BLOCKED` · 비용 `$0`(추가 과금 미관측 `null`) · GitHub 업로드 없음(메인에서 완료 보고 후 자동 게시)

---

## 1. 결과 요약

| 필수 게이트 | 결과 | 증거 |
|---|---|---|
| 교정 전 사본(`trust-closure-01` 41파일)에서 `TCLOS-F01~03` 재현 | **3/3 재현** (`all_reproduced=true`) | `pre-fix-consumer-boundary-repro.json` |
| 신규 `CB-01~10` | **10/10 PASS, 0 FAIL** | `test-results.json` → `CONSUMER-BOUNDARY` 10/10, `GLOBAL-CONSUMER-BOUNDARY-CB-ALL-PASS` |
| 기존 206건 회귀 | **206/206 ID 존재·PASS, 누락 0·실패 0** | `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS` |
| 기존 157(r1-remed) 회귀 / v1.0.0 74건 핀 | **157/157 PASS / 74/74 PASS** | `GLOBAL-LEGACY-157-...`, `GLOBAL-V100-74-...` |
| 기존 Trust-Closure `CONS-01~10`·`TC-01~12` | **22/22 PASS** (`CONS-10`는 명시적 계약 변경, 아래 3절) | `GLOBAL-TRUST-CLOSURE-CONS-TC-ALL-PASS` |
| 전체 기계시험 | **224/224 PASS, 0 FAIL** (`all_passed=true`) | `test-results.json` `summary` |
| 명시적 계약 변경 기록 | **2건**(`CONS-10`, `ELR1-F06-NORMAL...`) — 전후 SHA-256·1행 diff·근거 | `consumer-boundary-contract-change-log.json` |
| 동결 **265파일**(224 + 41) 전후 무변경 | **before == after, changed/missing/added 0/0/0** | `frozen-265-unchanged-proof.json` (`GLOBAL-FROZEN-265-UNCHANGED`) |
| 동결 224 서브 aggregate 기존 핀 일치 | `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` | `GLOBAL-FROZEN-224-UNCHANGED` |
| 동결 186 서브 aggregate 기존 핀 일치 | `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` | `GLOBAL-FROZEN-186-UNCHANGED` |
| Trust-Closure 41 aggregate | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` (전후 동일) | `GLOBAL-FROZEN-TRUST-CLOSURE-41-UNCHANGED` |
| `/workspace/dart` HEAD 무변경 | `2d06f5234018261301610ca72474a69fda299223` (`D-03` 무관) | `git rev-parse HEAD` |
| 임시 루트 정리 | **0파일 / 0B** | `resource-usage.json` `cleanup_remaining`, `GLOBAL-TEMP-CLEANUP-ZERO` |
| 임시 피크 한도(30파일 / 50MB) | **21파일 / 616,456B** (한도 이내, 12,083회 샘플링) | `resource-usage.json` `peak_observed`, `GLOBAL-TEMP-PEAK-LIMITS` |
| 실행 시간(한도 300s) | **62.15s** | `GLOBAL-DURATION-300S` |
| 자기 제외 비순환 `SHA256SUMS.txt` | **44파일 전건 `OK`** (`sha256sum -c`) | `SHA256SUMS.txt` |

### 시험 그룹별 집계 (`test-results.json`)

| 그룹 | 총계 / PASS | 비고 |
|---|---|---|
| EX-01 / 02 / 03 / 04 / 05 / 06 / 07 / 08 / 09 / 10 | 7 / 5 / 5 / 7 / 2 / 7 / 2 / 18 / 18 / 4 — 전건 PASS | v1.0.0·R1 기존 계보 유지 |
| R1-COMPOUND | 43 / 43 | 동결 원문 그대로 |
| ELR1-REMED | 31 / 31 | `elr1_remed_harness.py` 1행 계약 변경(3절) 외 원문 그대로 |
| TRUST-CLOSURE | 45 / 45 | `CONS-01~10`, `TC-01~12`, `REMED-F01~F07-*` (`CONS-10`·`TC-12`는 3절 계약 변경) |
| **CONSUMER-BOUNDARY (신규)** | **10 / 10** | `CB-01~10` |
| GLOBAL | 20 / 20 | 기존 12건 유지 + 신규 8건(265/41 동결, CB 존재·전건 PASS, 206 회귀, 계약 변경 3건) |

---

## 2. `TCLOS-F01~03` 교정 내역 (최소 변경 원칙)

### `TCLOS-F01` (Critical) — 내장 원장 스냅샷과 독립 원장 검증의 엄격한 분리 (`ex07_evidence.py`, `ex08_pipeline.py`)
- 계약 ID를 `IAAS-VERDICT-CONSUMPTION-CONTRACT-TRUST-CLOSURE-V2` → **`IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`**로 올리고 `concepts`에 5개 의미를 명시했다:
  - `evidence_claimed_pass`: 증거 객체가 자기 `verdicts.final_trust_verdict == 'PASS'` 주장
  - `evidence_self_valid`: 증거 객체가 전용 검증기(attestation 포함)를 지금 통과
  - `snapshot_consistent`: 결과에 **내장된** `ledger_audit_binding` 스냅샷 기준으로 결과·증거·식별·SHA·판정이 상호 일치(내부 일관성)
  - `ledger_independently_verified`: **읽기 전용 별도 원장 DB 독립 재조회(`LEDGER_DB_READ`)**로 원장 완료·전이·증거/결과 SHA·식별 결속이 모두 일치
  - `audit_pass`: `ledger_independently_verified` AND 증거 영속·검증 AND `evidence_chain_valid` strict bool True AND 최종 판정 일치 PASS
- `consume_audit_verdict()`를 단일 평가기 `_consume_eval()` 기반으로 재구성해, 같은 결속 검사(원장 필수 필드·증거 파일 단일 읽기 SHA·증거 자가 검증·chain strict bool·ID 일치·결과 파일 SHA·7단 판정 일치)를 ① 내장 스냅샷과 ② DB 재조회 원장 각각에 대해 독립 수행한다.
  - `ledger_path` **미지정(내장 스냅샷 전용, `RESULT_EMBEDDED_LEDGER_SNAPSHOT`)**: `snapshot_consistent=True` 가능하나 **`ledger_independently_verified=False`, `audit_pass=False` 강제**. `blocking_reasons`에 `LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED` 추가.
  - `ledger_path` **지정(`LEDGER_DB_READ`)**: 읽기 전용 독립 재조회가 성공(발견·무결성·필수 구조·파일 무변경)하고 모든 결속이 일치할 때만 `ledger_independently_verified=True`; 전체 차단 사유가 없을 때만 `audit_pass=True`.
  - 내장 스냅샷은 `snapshot_consistent` 계산에만 쓰고, `ledger_path`가 함께 주어지면 내장 스냅샷의 12개 원장 필드를 DB 재조회 값과 교차 확인해 불일치 시 `RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER`로 차단(CB-03).
- `ex08_pipeline.py` 최소 변경(출력 계약만): 결과 JSON에 `ledger_audit_binding_scope = "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_AUDIT_VERIFICATION"`, `audit_pass_requires_independent_ledger_read = true`, 내장 `ledger_audit_binding.binding_role = "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_LEDGER_READ"`를 추가하고 `result_contract_compact()`에 `audit_pass_requires`/`embedded_snapshot_only_yields`를 명시. 결과 JSON 생성·판정 로직 자체는 변경 없음.
- `CONS-10` 기대값 변경은 숨기지 않고 `consumer-boundary-contract-change-log.json`에 명시 기록(3절).

### `TCLOS-F02` (High) — 순수 읽기 전용 원장 재조회 (`ex07_evidence.py`)
- `read_ledger_audit_binding()`에서 `ex04_execution_ledger.ExecutionLedger`(쓰기 가능 생성자) 호출을 **완전히 제거**하고 `sqlite3` 직접 연결로 재작성했다.
  - URI `file:<path>?mode=ro&immutable=1` + `PRAGMA query_only=ON`. `-wal` 사이드카가 없거나 0바이트이면 이 경로를 쓴다(⇒ SQLite가 원장 옆에 `-shm`/`-wal`을 만들지 않고, `0444` 파일/`0555` 디렉터리에서도 정상 조회). 비어 있지 않은 `-wal`이 있는 라이브 WAL 상황에서는 원본 디렉터리를 건드리지 않도록 자체 임시 루트 안에 db+wal **섀도 사본**을 만들어 `mode=ro`로 읽고 즉시 삭제한다(`READ_ONLY_SHADOW_COPY_WITH_WAL`, CB-07 보충 시험에서 `-wal` 8,272B 상태로 실측).
  - 스키마 생성·마이그레이션·`journal_mode` 변경·트리거 생성·메타데이터 `INSERT OR IGNORE` **전무**. 실행하는 SQL은 `PRAGMA query_only/integrity_check/table_info`와 `SELECT`뿐.
  - 필수 구조를 읽기 전용으로 검사: 테이블 5개(`ledger_meta`, `executions`, `approval_consumption`, `state_transitions`, `ledger_events`), 트리거 4개(`state_transitions_no_update/no_delete`, `ledger_events_no_update/no_delete`), 필수 컬럼, `ledger_meta.schema_version == "2"`. 누락/불일치는 자동 수리 없이 `LEDGER_REQUIRED_STRUCTURE_MISSING:<상세>` + `structure_issues`로 반환.
  - 조회 전후 원장 파일(db 및 `-wal`/`-shm` 존재·바이트·SHA-256)을 비교해 `db_sha256_before/after`, `db_file_unchanged`, `sidecar_files_unchanged`, `ledger_files_unchanged` 기록. 조회 중 변경 감지 시 `LEDGER_CHANGED_DURING_AUDIT_READ` 차단.
  - 원장 DB 미존재/읽기 불가/손상/실행 미발견은 모두 예외 없이 구조화된 `error`(`LEDGER_DB_MISSING`, `LEDGER_DB_UNREADABLE`, `LEDGER_INTEGRITY_CHECK_FAILED`, `EXECUTION_NOT_FOUND`, …)와 함께 `found=False`로 fail-closed.

### `TCLOS-F03` (Medium) — 증거·결과 파일 읽기 실패의 구조화 차단 (`ex07_evidence.py`)
- `consume_audit_verdict()`의 증거 파일·결과 파일 `is_file()`/`read_bytes()` 구간을 `OSError`(하위 `PermissionError` 포함) `try/except`로 감싸 **예외를 상위로 던지지 않는다**.
- 실패 시 `audit_pass=False`, `ledger_independently_verified=False`, `blocking_reasons`에 `EVIDENCE_READ_ERROR:<ExcType>` 또는 `RESULT_READ_ERROR:<ExcType>`, 출력 필드 `evidence_read_error`/`result_read_error`에 `"<ExcType>:<메시지>"` 기록. 원장 읽기 실패도 위 F02의 구조화 오류 + `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`로 반환한다.

### 변경 파일 목록 (신규 폴더 기준, 기준 사본 `trust-closure-01` 대비)
- **소스 수정(6파일)**: `iaas_exec_common.py`(계층 ID/버전/OUT_DIR/TMP_ROOT), `ex07_evidence.py`(F01·F02·F03 핵심), `ex08_pipeline.py`(출력 계약 필드만), `trust_closure_harness.py`(CONS-10 계약 변경 + TC-12 1파일 예외 검증), `elr1_remed_harness.py`(1행: 823행 `ledger_path=wd / "ledger.db"`만 추가), `run_all_tests.py`(CB 그룹·206 회귀·265 동결·계약 변경 검사/로그).
- **신규 추가(7파일)**: `consumer_boundary_harness.py`(CB-01~10), `consumer_boundary_pre_fix_repro.py`, `frozen_265_snapshot.py`, `00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json`, `consumer-boundary-contract-change-log.json`
- **실행으로 재생성(11파일)**: `test-results.json`, `resource-usage.json`, `observation-metrics.json`, `frozen-baseline-142-sha256.json`, `el08-readonly-analysis.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `evidence-sample-fixture-normal.json`, `evidence-sample-execution-uncertain.json`, `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` (EX-10 도구 `ex10_approval_package.py`는 무수정이며 기존 출력 파일명 그대로 `layer_version=1.3.0-consumer-boundary`로 재생성, `NOT_READY/BLOCKED` 유지).
- **바이트 동일 유지(21파일)**: 스키마 5종, `ex01`~`ex06`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `r1_compound_harness.py`, `frozen_186_snapshot.py`, `frozen_224_snapshot.py`, `r1_remed_pre_fix_repro.py`, `trust_closure_pre_fix_repro.py` 등.
- **신규 폴더에서만 제거한 전 라운드 산출물(3파일)**: `00-TRUST-CLOSURE-01-REPORT.md`, `pre-fix-trust-closure-repro.json`, `frozen-224-unchanged-proof.json` (원본 `trust-closure-01` 폴더는 41파일 그대로 무수정).
- 신규 대규모 계층 없음: `ex06_supervisor.py`, Runtime, Adapter, Durable Mailbox, E2E, Track B/C, `ex04_execution_ledger.py` 등 기존 동결/보존 도구 무수정.

---

## 3. 명시적 계약 변경 기록 (`consumer-boundary-contract-change-log.json`)

`TCLOS-F01`에 따라 내장 스냅샷 단독 소비는 독립 감사 PASS가 아니게 되었고, 이와 직접 충돌하는 기존 기대값 **2건만** 명시적으로 변경했다(나머지 204건은 시험 ID·기대값 무수정). 승인: main agent steering — "추천안 그대로 확정 승인한다" (2026-12-29). `TCLOS-F01` / `CB-01` 핵심 불변조건은 완화하지 않았다.

| 시험 ID | 파일 | 종류 | 변경 전(V2) | 변경 후(V3) |
|---|---|---|---|---|
| `CONS-10` | `trust_closure_harness.py` | 기대값 변경 | `valid_embed = consume_audit_verdict(p, ev)`(ledger_path 없음) → `audit_pass is True`, `ledger_source == RESULT_EMBEDDED_LEDGER_SNAPSHOT` | `valid_embed` → `snapshot_consistent=True, ledger_independently_verified=False, audit_pass=False`(+`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`); `valid_ledger`(ledger_path) → `audit_pass=True, ledger_independently_verified=True, snapshot_consistent=True` |
| `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` | `elr1_remed_harness.py` | 시험 호출 1행 변경 | 823행 `good = EX07.consume_audit_verdict(p, ev)` (내장 스냅샷 → `audit_pass True` 기대) | 823행 `good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")` (독립 원장 대조 → `audit_pass True` 기대). 시험 ID·목적·나머지 단언 모두 동일 |
| — 전후 SHA-256 | `elr1_remed_harness.py` | — | `802030af6f38513b6f905fb8574ac2c594838e1e1ea2adfb6bc5c7948d0865f0` (r1-remed 원본) | `3c03043397b3de3fa2069c22d8b9750b8f04ab64248b24414d516bd971598b59` |
| — 정확한 diff | — | — | 823행 원본: `good = EX07.consume_audit_verdict(p, ev)` | 823행 현재: `good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")` (`diff_line_count=1`, 동일 줄 수) |

- **TC-12 처리**: r1-remed 원본과 바이트 동일 검사 7개 중 `elr1_remed_harness.py` 1건만 예외 분리했고, TC-12가 `diff_line_count == 1`, 동일 줄 수, 정확한 변경 문구, 전후 SHA-256 차이를 기계 검증한다. 나머지 6개(`r1_compound_harness.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex04_execution_ledger.py`, `ex02_baseline_authorization.py`, `ex05_boundary_check.py`)는 r1-remed 원본과 **바이트 동일 true**.
- 근거(왜 ELR1-F06도 계약 변경인가): 이 시험은 `ledger_path` 없이 내장 스냅샷 경로로 `audit_pass=True`를 기대하는 유일한 레거시 시험이었고(코드 전수 확인), `TCLOS-F01`을 엄격 적용하면 기대값이 성립하지 않는다. 시험 목적("정상 PASS는 검증된 COMPLETED 증거 + chain strict True를 요구")은 독립 원장 대조 경로로 그대로 보존했다.
- 관련 GLOBAL 검사(전건 PASS): `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-CONS10`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-ELR1-F06`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-LOG-WRITTEN`, `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS`.

---

## 4. 신규 시험 `CB-01~10` (10/10 PASS)

| ID | 검증 조건 | 실측 결과 | 판정 |
|---|---|---|---|
| CB-01 | 정상 내장 스냅샷만 존재 | `consume(p, ev)` → `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `blocking_reasons=["LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED"]`, `evidence_claimed_pass=true`, `evidence_self_valid=true`, 결과 JSON `ledger_audit_binding_scope` 확인 | PASS |
| CB-02 | 신뢰 가능한 실제 원장 + 전체 결속 일치 | `consume(p, ev, ledger_path)` → `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `ledger_source=LEDGER_DB_READ`, `ledger_read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_integrity_ok=true`, `ledger_structure_ok=true`, `ledger_files_unchanged=true`, `blocking_reasons=[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| CB-03 | 전달 스냅샷 vs 독립 원장 불일치 | (a) 원장 사본의 `evidence_sha256` 변경 → `audit_pass=false, ledger_independently_verified=false, snapshot_consistent=true`, blocking `EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER`+`RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER`; (b) 전달 스냅샷을 `VERIFIED`로 변조 → `audit_pass=false, snapshot_consistent=false`, cross-check 차단. 정상 대조군 `audit_pass=true` | PASS |
| CB-04 | 원장 확인 불가·미제공 | (a) DB 미존재 → `audit_pass=false, ledger_independently_verified=false, snapshot_consistent=true, ledger_error=LEDGER_DB_MISSING`; (b) 실행 미발견(`EXECUTION_NOT_FOUND`); (c) 스냅샷·원장 모두 없음(`LEDGER_COMPLETION_BINDING_MISSING`, `snapshot_consistent=false`); (d) DB chmod 000 → `LEDGER_DB_UNREADABLE` — 모두 예외 없이 non-PASS | PASS |
| CB-05 | 실제 읽기 전용(`0444`/`0555`) 정상 원장 | 비-WAL(`journal_mode=DELETE`, 헤더 `0101`) 및 WAL 헤더(`0202`) 사본 모두 0555 디렉터리·0444 파일에서 `found=true, integrity_ok=true, structure_ok=true, ledger_state=COMPLETED, ledger_files_unchanged=true, read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`; `consume(...)` `audit_pass=true`; 전후 파일 목록·SHA-256 동일(`-wal`/`-shm` 생성 0) | PASS |
| CB-06 | 필수 원장 구조/메타데이터 누락 → 자동 생성·수리 없이 차단 | 4케이스 모두 차단: `MISSING_TRIGGER:ledger_events_no_delete`, `MISSING_TABLE:approval_consumption`, `MISSING_METADATA:schema_version`, `SCHEMA_VERSION_MISMATCH:3` → `structure_ok=false, found=false, audit_pass=false, ledger_independently_verified=false`, blocking `LEDGER_REQUIRED_STRUCTURE_MISSING`; 조회·소비 전후 DB 바이트·SHA·schema·내용 **완전 동일**(자동 복구 0) | PASS |
| CB-07 | 조회 전후 원장 내용·필수 구조·바이트 SHA-256 무변경 | `consume`+`read` 전후 DB SHA-256 `0d4e7f00…e8fd` 동일, 파일 목록 `["ledger.db"]` 동일, 구조/내용 스냅샷 SHA 동일, sidecar before/after 모두 없음. 보충: 라이브 WAL(`-wal` 8,272B + `-shm` 존재) 상태에서 `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true`로 정상 조회, 원본 db/`-wal`/`-shm` 파일 상태 무변경, 임시 섀도 잔여 0 | PASS |
| CB-08 | 증거 파일 읽기 실패 → 구조화 non-PASS | `evidence.json` chmod 000 → 예외 없이 `audit_pass=false, ledger_independently_verified=false, evidence_read_error=PermissionError:…, blocking_reasons=["EVIDENCE_READ_ERROR:PermissionError"]`; `read_bytes`에 `OSError(EIO)` 주입 → `EVIDENCE_READ_ERROR:OSError`; 권한 복구 후 대조군 `audit_pass=true` | PASS |
| CB-09 | 결과 파일 읽기 실패 → 구조화 non-PASS | `result.json` chmod 000 → `audit_pass=false, ledger_independently_verified=false, result_read_error=PermissionError:…, blocking_reasons=["RESULT_READ_ERROR:PermissionError"]`; `OSError(EIO)` 주입 → `RESULT_READ_ERROR:OSError`; 복구 후 대조군 `audit_pass=true` | PASS |
| CB-10 | 기존 정상·거부·미확인 소비 경로 보장 유지 | 정상 독립 PASS `audit_pass=true`; 내장 단독 false(일관성 true); 증거 단독 false(`evidence_claimed_pass=true`, `evidence_self_valid=true`); `chain=false/null` false; 승인 ID 불일치·교차 실행·최종 판정 FAIL 모두 false; 원장 기록 전(`VERIFIED`, evidence SHA null) non-PASS(`LEDGER_NOT_COMPLETED`); `EXECUTION_UNCERTAIN` 1차 재개 `EXECUTION_UNCERTAIN/UNCONFIRMED` → 2차 재개 `RESUME_REFUSED`/`reverification.ok=true`/`UNCONFIRMED`, 소비 `audit_pass=false, ledger_state=EXECUTION_UNCERTAIN` | PASS |

---

## 5. 교정 전 재현 (`pre-fix-consumer-boundary-repro.json`)

- 방법: `trust-closure-01` 41파일을 임시 루트 별도 사본(`prefix_copy`)으로 바이트 복사하고 사본의 `iaas_exec_common.py` 경로 상수 2개(`OUT_DIR`, `TMP_ROOT`)와 `fixture_synthetic_child.py` 쓰기 경로 상수 1개만 적응해 교정 전 코드를 실제 실행·import했다(`copy_source_unchanged_during_repro=true`, `trust_closure_41_originals_unchanged=true`, 원본 41파일 전후 hash 동일).
- 결과: **`TCLOS-F01`~`TCLOS-F03` 전부 `reproduced=true`** (`reproduced_count=3`, `all_reproduced=true`)

| 항목 | 교정 전 실측(원문 기록) | 교정 후 대응 |
|---|---|---|
| TCLOS-F01 | 정상 완료 실행에서 `consume(p, ev)`(내장 스냅샷 단독) `audit_pass=true`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`; `snapshot_consistent`/`ledger_independently_verified` 필드 부재; 실제 원장 `evidence_sha256`를 바꿔 스냅샷과 불일치시켜도 `audit_pass=true` 유지(DB 미조회), 같은 시점 `ledger_path` 소비는 `false` | CB-01(내장 단독 false·일관성 true), CB-02(독립 원장 true), CB-03(불일치 차단), CONS-10 |
| TCLOS-F02 | `read_ledger_audit_binding()` 소스가 `ledger = EX04.ExecutionLedger(db)` 호출; 누락 트리거(`ledger_events_no_delete`)를 **자동 재생성**(전 파일 SHA 변경 `10a8ce…`→`315827…`), 누락 `ledger_meta.schema_version` **자동 재삽입**; `0444/0555` 읽기 전용 저장소의 정상 비-WAL 원장 조회는 `LedgerFailClosedError:…attempt to write a readonly database`로 실패 | CB-05(0444/0555 정상 조회), CB-06(자동 수리 없이 차단·DB 무변경), CB-07(전후 무변경) |
| TCLOS-F03 | `evidence.json` chmod 000 시 `consume_audit_verdict()`가 **미처리 `PermissionError`를 상위로 던짐**; `result.json` chmod 000 시도 동일하게 **미처리 `PermissionError`** (구조화된 반환 없음) | CB-08/CB-09(구조화된 `audit_pass=false` + `EVIDENCE_READ_ERROR:`/`RESULT_READ_ERROR:`) |

---

## 6. 동결 265파일 무변경 증명 (`frozen-265-unchanged-proof.json`)

- 방법: 교정 착수 전 `frozen_265_snapshot.py --before`로 265파일 전체 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조. 임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존.
- **전체 aggregate SHA-256: `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52` (before == after)**, `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 265파일 / 16,200,290B.

| 그룹 | 파일 수 | 바이트 | aggregate SHA-256 |
|---|---:|---:|---|
| FROZEN_112 (v1.0.0 초기 동결: 제품 68 + 도구 44) | 112 | 12,050,981 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` |
| V100_30 (`iaas-execution-layer-01/`) | 30 | 533,408 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` |
| R1_35 (`iaas-execution-layer-r1/`) | 35 | 982,029 | `4648cac97f100d85ddf8e84b1c6db16f6c407d134d4c9284830868b0fbf24e3f` |
| TRACK_A_9 (`iaas-track-a-early-interop-20261228/`) | 9 | 129,460 | `5600169b736e69427b88508e06476977be1be9427cf4ccba03cb10f8407bf56e` |
| R1_REMED_38 (`iaas-execution-layer-r1-remed/`) | 38 | 1,119,025 | `978a19642ae88df6c81a82d4d8b3c4ff5bd13cb2ded3dde6527c4c714b4fc912` |
| **TRUST_CLOSURE_41 (`iaas-execution-layer-trust-closure-01/`)** | **41** | **1,385,387** | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` |
| **합계** | **265** | **16,200,290** | `e06030d2…ea52` |

- 서브 핀 일치: 동결 224 aggregate `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` (before==after==기존 핀), 동결 186 aggregate `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` (before==after==기존 핀), Trust-Closure 41 aggregate `2e187f1f…7960` (before==after==신규 핀).
- 교정 작업·시험·재현은 전부 신규 폴더(`iaas-execution-layer-consumer-boundary-01/`)와 임시 루트에서만 수행했으며, 동결 폴더 265파일은 열람(읽기) 외 어떤 쓰기도 하지 않았다.

---

## 7. 자원·관측 (`resource-usage.json`, `observation-metrics.json`)

| 항목 | 한도 | 관측값 | 관측 방법 / 한계 |
|---|---|---|---|
| 임시 파일 피크 | 30 | **21** | 인프로세스 샘플러 스레드 5ms 간격 12,083회 샘플링(연속 관측 아님) |
| 임시 바이트 피크 | 50,000,000B | **616,456B** | 동일 샘플러 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 종료 후 자체 임시 루트 전체 순회 |
| 실행 시간 | 300s | **62.15s** | 단조 시계 |
| 자동 재시도 | 0 | **0** | 인프로세스 카운터(재시도 코드 경로 없음) |
| 허용 루트 쓰기 | — | 474회 / 1,772,052B (`tmp_root` 466, `out_dir` 8) | 자체 쓰기 래퍼 카운터(프로세스 내부만; 자식 프로세스 쓰기는 RLIMIT_FSIZE=0 커널 강제로 별도) |
| 거부된 허용 외 쓰기 시도 | — | 3 | 쓰기 래퍼가 `WriteBoundaryError` 발생시킨 횟수 (`/tmp/...`, `/workspace/...` 프로브) |
| **OS 수준 허용 외 쓰기 전수 관측** | — | **`null` (UNOBSERVED)** | 오프라인 환경에 OS 전수 파일시스템 감사 없음 — 자체 래퍼 카운터만 존재. 숨기지 않고 미관측으로 표기 |
| **추가 과금** | 0원 | **`null` (UNOBSERVED)** | 오프라인·청구 피드 없음. 비용 `$0`은 정책 한도이며 계측값은 미관측 |

- `resource-usage.json`의 모든 관측 항목은 `policy_limit / observed_value / observation_method / coverage` 4필드를 갖추며 `unobserved_items`에 `additional_charge_microusd`, `outside_allowed_roots_writes(OS_LEVEL_FULL_FS_AUDIT)`를 명시(`GLOBAL-OBSERVATION-STRUCTURED-NULL-UNOBSERVED` PASS).

---

## 8. 재현 방법

```
cd /workspace/downloads/iaas-execution-layer-consumer-boundary-01
python3 -I -B -S frozen_265_snapshot.py --before     # 동결 265 전 스냅샷 (임시 루트)
python3 -I -B -S run_all_tests.py                    # 224 시험 → test-results.json, proof, resource, 계약 변경 로그
python3 -I -B -S consumer_boundary_pre_fix_repro.py --out pre-fix-consumer-boundary-repro.json
sha256sum -c SHA256SUMS.txt                          # 44파일 전건 OK
```
- `run_all_tests.py`는 종료 시 임시 루트를 스스로 정리한다(잔여 0). `consumer_boundary_pre_fix_repro.py`도 자신의 사본·작업 디렉터리를 정리한다.
- 재실행 시 `frozen_265_snapshot.py --before`를 먼저 다시 찍어야 `frozen-265-unchanged-proof.json`이 갱신된다(정리 단계에서 before 스냅샷이 삭제되기 때문).

---

## 9. 안전 경계·정직 고지 / 미관측 항목

- **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `fixed_regression_total=663`, 준비 게이트 5개 전부 `UNCONFIRMED`(`not_ready_reasons` 5건), `tr_gates_confirmed=0/5`(TR-GATE-02는 `PARTIAL_FIXTURE_ONLY`, 나머지 4개 `NOT_READY_UNCONFIRMED`), 고정 회귀 663건 `NOT_RUN`. `ex10_approval_package.py`는 무수정이며 기존 출력 파일명 그대로다.
- **읽기 전용 조회 전략의 한계(정직 고지)**: `read_ledger_audit_binding()`은 `-wal`이 비어 있으면 `mode=ro&immutable=1`로 원본을 직접 읽는다(테스트 환경·정상 완료 원장 모두 이 경로, CB-05/CB-07 실측). 비어 있지 않은 `-wal`이 동시에 존재하면 자체 임시 루트 안 섀도 사본(`READ_ONLY_SHADOW_COPY_WITH_WAL`)을 읽는다(CB-07 보충 시험에서 라이브 WAL 8,272B로 실측). `immutable=1`은 원본을 변경할 수 없다고 선언하는 SQLite 모드이므로, 조회 중 다른 프로세스가 원장을 바꾸는 경우를 대비해 조회 전후 DB·WAL·SHM SHA-256 비교로 변경 감지 시 차단(`LEDGER_CHANGED_DURING_AUDIT_READ`)하도록 했다. 다만 OS 수준 파일시스템 잠금/스냅샷은 사용하지 않는다.
- **계약 변경의 범위**: 내장 스냅샷 경로에서 `audit_pass=True`를 기대하던 기존 시험은 `CONS-10`과 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` 2건뿐임을 코드 전수 확인했다(`consume_audit_verdict` 호출 전수 grep, 기대값 true는 이 2곳). 두 건 모두 3절에 전후 SHA-256·1행 diff·근거를 남겼고, `TCLOS-F01`/`CB-01` 불변조건은 완화하지 않았다.
- **교정 전 재현의 사본 적응**: `trust-closure-01` 원본을 직접 쓰지 않기 위해 별도 사본에서 경로 상수만 적응했다. 사본 소스 파일은 실행 중 변하지 않았고(`copy_source_unchanged_during_repro=true`), `trust-closure-01` 41파일은 원본 폴더에서 무수정이다(`trust_closure_41_originals_unchanged=true`).
- **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다.
- **업로드**: GitHub 등 외부 게시는 수행하지 않았다(메인에서 완료 보고 후 자동 게시 예정).

---

## 10. 산출물 (`/workspace/downloads/iaas-execution-layer-consumer-boundary-01/`, 총 44파일 + 자기 제외 `SHA256SUMS.txt`)

| 파일 | 역할 |
|---|---|
| `00-CONSUMER-BOUNDARY-01-REPORT.md` | 이 보고서 |
| `SHA256SUMS.txt` | 자기 제외 비순환 SHA-256 목록(아래 44파일, 정렬 `sha256sum -c` 전건 OK) |
| `test-results.json` | 전체 224 시험 결과·GLOBAL 20 검사·경계 플래그 |
| `consumer-boundary-contract-change-log.json` | 명시적 계약 변경 2건(`CONS-10`, ELR1-F06) 전후 SHA-256·1행 diff·근거 |
| `pre-fix-consumer-boundary-repro.json` | 교정 전 `TCLOS-F01~03` 재현 증거 (3/3) |
| `frozen-265-unchanged-proof.json` | 동결 265파일(224 + 41) 전후 무변경 증명 |
| `resource-usage.json`, `observation-metrics.json` | 자원·관측 기록(미관측 항목 `null` 명시) |
| `consumer_boundary_harness.py` | 신규 `CB-01~10` 시험 하니스 |
| `consumer_boundary_pre_fix_repro.py` | 교정 전 재현 스크립트 |
| `frozen_265_snapshot.py` | 동결 265 전후 스냅샷 도구 |
| `ex07_evidence.py` | `TCLOS-F01~03` 핵심 교정 + 소비 계약 V3 |
| `ex08_pipeline.py` | 결과 JSON 출력 계약 최소 변경(`ledger_audit_binding_scope` 등) |
| `trust_closure_harness.py`, `elr1_remed_harness.py`, `run_all_tests.py`, `iaas_exec_common.py` | CONS-10/TC-12 계약 변경, ELR1-F06 1행 변경, 실행기, 계층 상수 |
| `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | EX-10 후속 초안(NOT_READY/BLOCKED, 재생성) |
| `ex01~ex06`, `ex09`, `ex08_fault_harness.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py` 외 하니스, 스키마 5종 | 기존 계보 사본(무수정 21파일 포함) |
| `evidence-sample-*.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `el08-readonly-analysis.json`, `frozen-baseline-142-sha256.json` | 재생성 참조 산출물 |
