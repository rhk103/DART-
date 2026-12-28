# 00 — IAAS 실행 계층 R1 CB-FINAL-PATCH-01 (`CBOUND-F01~03` · `FCB-01~07`) 교정 보고서

- 계층: `IAAS-EXECUTION-LAYER-CB-FINAL` · 버전 `1.3.1-cb-final-patch`
- 산출물 경로: `/workspace/downloads/iaas-execution-layer-cb-final-01/` (신규 폴더)
- 입력: Astra `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` 독립 재감사 (`Handover v11.9`, 고정 커밋 `fcdb5a21fae295322be844f087e501d01da14020`, 원문 `/workspace/iaas-interop/inbox/IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004/reply-raw.txt`)의 `CBOUND-F01~03` + 종결 확인 조건 `FCB-01~07`
- 기준 사본: `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/` 45파일 (v1.3.0-consumer-boundary, 바이트 무수정 · 아래 8절 동결 310 증명)
- 실행 환경: `python3 -I -B -S`(Python 3.12.16), `shell=False`, 임시 루트 `/workspace/.tmp/iaas_cb_final_01/` (종료 후 디렉터리 제거 · 잔여 `0파일 / 0B`), `__pycache__`/`.pyc` 생성 0
- 안전 경계: `fixture_only=true` · `independent_execution=false` · `real_candidate_executed=false` · 실제 제품 663건 독립 실행 `NOT_RUN` · TR-GATE `0/5` · EX-10 준비 게이트 5개 `UNCONFIRMED` · `NOT_READY / BLOCKED` · 비용 `$0`(추가 과금 미관측 `null`) · GitHub 업로드 없음(메인에서 완료 보고 후 자동 게시)

---

## 1. 결과 요약

| 필수 게이트 | 결과 | 증거 |
|---|---|---|
| 교정 전 사본(`consumer-boundary-01` 45파일)에서 `CBOUND-F01` 재현 | **재현 완료** (`all_reproduced=true`, 3/3 하위 반례) | `pre-fix-cb-final-repro.json` |
| 신규 `FCB-01~07` | **7/7 PASS, 0 FAIL** | `test-results.json` → `CB-FINAL` 7/7, `GLOBAL-CB-FINAL-FCB-ALL-PASS` |
| 기존 **224건** 회귀 (consumer-boundary-01 기준) | **224/224 ID 존재·PASS, 누락 0·실패 0** | `GLOBAL-LEGACY-224-REGRESSION-IDS-PRESENT-AND-PASS` |
| 전체 기계시험 | **238/238 PASS, 0 FAIL** (`all_passed=true`) | `test-results.json` `summary` (224 기존 + 7 FCB + 7 신규 GLOBAL) |
| 동결 **310파일** 전후 aggregate SHA-256 | **before == after** `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3`, changed/missing/added `0/0/0`, 310파일/17,738,988B | `frozen-310-unchanged-proof.json` (`GLOBAL-FROZEN-310-UNCHANGED`) |
| 동결 265(기존) / 224 / 186 / Trust-Closure 41 서브 핀 | `e06030d2…ea52` / `52630a24…6b3b0` / `6902d04b…8066` / `2e187f1f…7960` 전후 동일 | `GLOBAL-FROZEN-265/224/186/TRUST-CLOSURE-41-UNCHANGED` |
| 동결 Consumer-Boundary 45 신규 핀 | `a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993` (전후 동일, 45파일/1,538,698B) | `GLOBAL-FROZEN-CONSUMER-BOUNDARY-45-UNCHANGED` |
| 해시 인용 정정 기록 | 2건 불일치 원인·이번 라운드 정정값 수록, 보고서 인용 기계 검증 | `hash-citation-errata.json`, `report-citation-check.json` |
| 임시 루트 정리 | **0파일 / 0B**, 디렉터리 제거 | `resource-usage.json` `cleanup_remaining`, `GLOBAL-TEMP-CLEANUP-ZERO` |
| 임시 피크 한도(30파일 / 50MB) | **24파일 / 639,197B** (22,126회 샘플링) | `resource-usage.json` `peak_observed`, `GLOBAL-TEMP-PEAK-LIMITS` |
| 실행 시간(한도 300s) | **117.3s** | `GLOBAL-DURATION-300S` |
| 자기 제외 비순환 `SHA256SUMS.txt` | 전건 `OK` (`sha256sum -c`) | `SHA256SUMS.txt` |

### 시험 그룹별 집계 (`test-results.json`)

| 그룹 | 총계 / PASS | 비고 |
|---|---|---|
| EX-01 / 02 / 03 / 04 / 05 / 06 / 07 / 08 / 09 / 10 | 7 / 5 / 5 / 7 / 2 / 7 / 2 / 18 / 18 / 4 — 전건 PASS | v1.0.0·R1 기존 계보 유지 |
| R1-COMPOUND | 43 / 43 | 동결 원문 그대로 |
| ELR1-REMED | 31 / 31 | consumer-boundary 라운드의 1행 계약 변경 그대로 |
| TRUST-CLOSURE | 45 / 45 | `CONS-01~10`, `TC-01~12`, `REMED-F01~F07-*` |
| CONSUMER-BOUNDARY | 10 / 10 | `CB-01~10` 그대로 PASS |
| **CB-FINAL (신규)** | **7 / 7** | `FCB-01~07` |
| GLOBAL | 27 / 27 | 기존 20건 유지 + 신규 7건 |

---

## 2. `CBOUND-F01` (High · 필수) — `ex07_evidence.py` 최소 교정

원장 파일(DB·`-wal`·`-shm`) 관측 상태 처리만 교정했다. 새 실행 계층·원장·검증기 없음. `ex08_pipeline.py`, `ex04_execution_ledger.py`, `ex06_supervisor.py`와 기존 계약 V3 핵심은 무수정이다.

### 2.1 관측 성공 여부 명시 (`_ledger_path_state`)
- 각 파일 상태에 **`observed: bool`**을 추가했다(`observed=True` = 존재 확인 완료 AND 부재 또는 정규파일 전체 바이트·SHA-256 독해 성공).
- 기존 `path.is_file()`은 일부 OSError를 `False`로 삼켜 **관측 실패를 "부재"로 오인**할 수 있었다 → `os.stat()` 직접 호출로 바꿔 `FileNotFoundError`만 부재(`observed=True, exists=False`)로, 그 밖의 `OSError`는 `observed=False, exists=None, error=<ExcType>:<메시지>`로 기록한다. 디렉터리 등 비정규 파일도 `observed=False, error=NotARegularFile:…`로 기록한다.
- 상태 필드: `{"observed", "exists", "bytes", "sha256", ["error"]}`. `read_ledger_audit_binding()` 반환에 `db_before/db_after`, `sidecar_before/sidecar_after`(각 wal/shm), `db_observed_before/after`, `wal_observed_before/after`, `shm_observed_before/after`, `db_observed`, `wal_observed`, `shm_observed`, `observation_complete`, `unobserved_files`, `observation_errors`, `sidecar_unchanged`를 추가했다.

### 2.2 WAL 부재 확인과 접근·읽기 실패의 엄격 분리
- WAL 상태가 `observed is not True`이면 **즉시 차단**하고 구조화 오류를 반환한다(기존 `(bytes or 0) > 0`이 `bytes=None`을 0으로 취급해 WAL 없는 `mode=ro&immutable=1` 경로로 빠지던 문제 제거).
  - 존재 확인됨 + 읽기 실패: `error = "LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:<ExcType>:<메시지>"`
  - 존재 여부 자체 미관측: `error = "LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:<ExcType>:<메시지>"`
  - 이때 `found=False`, `read_strategy=None`, `ledger_independently_verified=False`, `audit_pass=False`.
- WAL 부재 확인(`observed=True, exists=False`)과 0바이트 확인(`observed=True, exists=True, bytes=0`)만 기존 `mode=ro&immutable=1` 경로를 허용하고, 0보다 큰 바이트를 확인한 WAL은 기존처럼 `READ_ONLY_SHADOW_COPY_WITH_WAL`(자체 임시 루트 db+wal 섀도 사본)로 읽는다.

### 2.3 전후 동일 관측 오류의 무변경 승격 금지
- `_unchanged_observation(before, after)`는 **양쪽 모두 `observed is True`이고 동일할 때만 `True`**, 어느 한쪽이라도 관측 실패면 **`None`(미확인)**을 반환한다.
- `db_file_unchanged`, `sidecar_unchanged{wal,shm}`, `sidecar_files_unchanged`, `ledger_files_unchanged` 모두 같은 규칙을 쓰며, `None`이면 `True`로 승격되지 않는다.
- `consume_audit_verdict()`의 `ledger_independently_verified` 조건에 `observation_complete is True`와 `ledger_files_unchanged is True`를 명시하고, 차단 사유를 추가했다:
  - `LEDGER_WAL_UNOBSERVED`, `LEDGER_SHM_UNOBSERVED`, `LEDGER_DB_OBSERVATION_FAILED`
  - `LEDGER_FILE_OBSERVATION_INCOMPLETE`, `LEDGER_FILES_UNCHANGED_UNVERIFIED`
  - (양쪽 관측 성공·불일치일 때만 기존 `LEDGER_CHANGED_DURING_AUDIT_READ`)
- 소비 결과에 `ledger_observation_complete`, `ledger_db_observed`, `ledger_wal_observed`, `ledger_shm_observed`, `ledger_unobserved_files`, `ledger_observation_errors`, `ledger_sidecar_unchanged`를 노출했다.
- V3 계약(`IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`) ID와 내장 스냅샷 단독=`snapshot_consistent`만 / 독립 `ledger_path`=감사 PASS라는 기존 계약은 **유지**하고, 계약 `rules`/`concepts`에 관측 완전성 문구만 추가했다.

### 변경 파일 (신규 폴더 기준, 동결 45파일 대비)
- **소스 수정(3)**: `ex07_evidence.py`(+158/−31행, 2~5절 핵심), `iaas_exec_common.py`(계층 ID/버전 `1.3.1-cb-final-patch`/OUT_DIR/TMP_ROOT 상수 4개), `run_all_tests.py`(FCB 그룹·errata·310 동결·신규 GLOBAL 검사).
- **신규 추가(6)**: `cb_final_harness.py`(FCB-01~07), `cb_final_pre_fix_repro.py`, `frozen_310_snapshot.py`, `00-CB-FINAL-01-REPORT.md`, `hash-citation-errata.json`, `pre-fix-cb-final-repro.json` (+ `report-citation-check.json`).
- **실행으로 재생성**: `test-results.json`, `resource-usage.json`, `observation-metrics.json`, `frozen-310-unchanged-proof.json`, `frozen-baseline-142-sha256.json`, `el08-readonly-analysis.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `evidence-sample-*.json` 2종, EX-10 초안 JSON+MD, `consumer-boundary-contract-change-log.json`, `SHA256SUMS.txt`.
- **바이트 동일 유지**: 스키마 5종, `ex01`~`ex06`, `ex08_pipeline.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py`, `consumer_boundary_harness.py`, `trust_closure_harness.py`, `r1_compound_harness.py`, `frozen_186/224/265_snapshot.py` 등 27파일(`ex08_pipeline.py`·`ex04`·`ex06` 무수정).
- **신규 폴더에서만 제외한 전 라운드 산출물(3파일)**: `00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json` (원본 `consumer-boundary-01` 폴더는 45파일 그대로 무수정).

---

## 3. `FCB-01~07` 실측 결과 (7/7 PASS)

| ID | 검증 조건 | 실측 결과 (`test-results.json` detail) | 판정 |
|---|---|---|---|
| FCB-01 | DB 정상·WAL 읽기 불가 → 독립 검증 false·감사 false | 정상 완료 실행(대조군 `audit_pass=true`), 원장 사본에 실제 라이브 WAL 4,152B(WAL-only 커밋 `state=VERIFIED`) + `-wal chmod 000`, 메인 DB 단독은 `COMPLETED`. `read_ledger_audit_binding`: `found=false`, `error=LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:PermissionError:…`, `read_strategy=null`, `observation_complete=false`, `db_observed=true/wal_observed=false/shm_observed=true`, `unobserved_files=["wal:before","wal:after"]`, `ledger_files_unchanged=null`, `wal_state={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`. 소비: `ledger_independently_verified=false`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`·`LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND` | PASS |
| FCB-02 | WAL 조회 전후 동일한 관측 오류 → 무변경 성공 승격 금지 | (a) chmod 000 WAL: before/after가 **동일한 PermissionError 상태**인데도 `ledger_files_unchanged=null`, `sidecar_files_unchanged=null`, `sidecar_unchanged={wal:null, shm:true}`, `audit_pass=false`. (b) 0바이트 WAL(대조군 `audit_pass=true`, `ledger_files_unchanged=true`) + after 상태 읽기에만 `OSError(EIO)` 주입: before `observed=true, bytes=0`, after `observed=false, error=OSError:[Errno 5]…`, `unobserved_files=["wal:after"]`, `ledger_files_unchanged=null`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED` | PASS |
| FCB-03 | WAL에만 반영된 최신 상태 확인 → 최신 원장 상태 실제 반영 | (A) WAL-only 커밋 `state=VERIFIED`(메인 DB 단독은 `COMPLETED`): `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true`, `found=true`, `ledger_state=VERIFIED`(최신 상태 반영), `observation_complete=true`, `ledger_files_unchanged=true`, 소비 `audit_pass=false`(`LEDGER_NOT_COMPLETED`), WAL 4,152B, 섀도 잔여 0. (B) 메인 DB를 `VERIFIED`·COMPLETED 전이 제거 상태로 만든 뒤(대조군 `audit_pass=false`) `state=COMPLETED`+COMPLETED 전이를 WAL-only 커밋(12,392B, 메인 DB 단독은 여전히 `VERIFIED`/전이 0): 섀도 조회 `ledger_state=COMPLETED`, `ledger_completed=true`, `ledger_completed_transition_observed=true`, 소비 `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, blocking `[]`, 조회 중 원본 db/wal/shm 파일 상태 무변경, 섀도 잔여 0 | PASS |
| FCB-04 | 관측할 수 없는 보조 파일의 상태·오류 원인 명시 | (a) WAL 존재·읽기 불가 → `sidecar_before.wal={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`, `observation_errors=[{file:wal, phase:before/after, exists:true, error:…}]`, 소비 `ledger_observation_errors`·`ledger_unobserved_files` 노출. (b) WAL 존재 여부 미관측(`os.stat` PermissionError) → `error=LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:PermissionError…`, `exists=null`, `unobserved_files=["wal:before","wal:after"]`. (c) SHM 존재·읽기 불가(대조군 읽기 가능 SHM은 `audit_pass=true`): 조회는 계속(`found=true`, `ledger_state=COMPLETED`)되나 `shm_observed=false`, `observation_complete=false`, `ledger_files_unchanged=null`, `sidecar_unchanged={wal:true, shm:null}`, 소비 `audit_pass=false`, blocking `LEDGER_SHM_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`. (d) DB 읽기 불가 → `error=LEDGER_DB_UNREADABLE:PermissionError…`, `db_observed=false`, `unobserved_files=["db:before","db:after"]`, blocking `LEDGER_DB_OBSERVATION_FAILED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE` | PASS |
| FCB-05 | 정상 원장 + 증거 검증 표시 실패 → 증거 검증 사유에 의한 non-PASS | **모든 대조군에 정상 독립 원장 `ledger_path` 전달**, 변조 증거는 원장이 결속한 `evidence.json` 그대로(증거 사본 SHA를 원장 사본·내장 스냅샷에 반영)라 `evidence_file_sha_match=true`. 대조군 `audit_pass=true`. (1) 증거 검증 **표시** 실패(`evidence_validation.ok=false`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, blocking `EVIDENCE_VALIDATION_ATTESTATION_NOT_OK`·`EVIDENCE_SELF_VALIDATION_FAILED`. (2) **실제 검증** 실패(`fixture_only=false` → 검증 이슈 `FIXTURE_ONLY_NOT_TRUE`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, `evidence_validated_completed=true`(attestation 자체는 정상), blocking `EVIDENCE_SELF_VALIDATION_FAILED`만. (3) 증거 판정 불일치(`comparison_status=FAIL`): blocking `EVIDENCE_SELF_VALIDATION_FAILED`·`RESULT_EVIDENCE_VERDICTS_MISMATCH`·`EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT`. 어느 경우도 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`·`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED` 등 원장 미제공 사유 없음 | PASS |
| FCB-06 | 정상 독립 원장·내장 단독 비교 → 기존 V3 계약 유지 | `contract_id=IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`. 내장 스냅샷 단독: `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`, `evidence_claimed_pass=true`, `evidence_self_valid=true`. 독립 원장: `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `LEDGER_DB_READ`, `READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_observation_complete=true`, blocking `[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| FCB-07 | 최종 보고서와 원시 JSON 식별값 → 일치 또는 서로 다른 실행임을 명시 | 동결 보고서/요청서 인용 `0d4e7f00…e8fd`·`10a8ce…/315827…`은 동결 원시 JSON(`f2bde926…c7fc`, `d4030335…8144 → d02b04f0…4df5`)과 불일치 확인. 원인 기록 + 이번 라운드 최종 원시 JSON 기준 정정값 수록(아래 5절). 동일 절차 재실측이 또 다른 SHA를 냄을 실증(`947f4f65…038f → a2d970bb…20ac`) | PASS |

---

## 4. `CBOUND-F02` (Medium) — 부정 시험 검출력 보완 (`FCB-05`)

- 기존 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`의 1행 변경(`ledger_path` 추가)은 **그대로 보존**했고 기존 시험 자체는 다시 수정하지 않았다(동결 224건 회귀 유지).
- 후속 합성 반례로 **정상 독립 원장을 명시적으로 전달한 상태에서** 증거 검증 표시 실패·실제 검증 실패·판정 불일치 각각이 **원장 미제공이 아니라 해당 증거 검증 차단 사유**로 non-PASS가 됨을 `FCB-05`에서 직접 단언했다(위 표 FCB-05 행). 연결 false 반례는 기존 `CB-10`이 이미 정상 원장으로 다루므로 중복 개발하지 않았다. 정상 대조군 `audit_pass=true` 유지.

---

## 5. `CBOUND-F03` (Low) — 해시 인용 불일치 정정 (`FCB-07`, `hash-citation-errata.json`)

### 5.1 확인된 불일치 (동결 보고서/요청서 vs 동결 원시 JSON)

| 자료 | CB-07 ledger DB SHA-256 | 교정 전 TCLOS-F02 ledger file SHA-256 |
|---|---|---|
| 동결 보고서/요청서 인용 | `0d4e7f00…e8fd` | `10a8ce…` → `315827…` |
| 동결 `test-results.json` CB-07 / `pre-fix-consumer-boundary-repro.json` TCLOS-F02 | `f2bde9267af1e9c45261f9732a72112c194421efdb798fcf0731fb3ee575c7fc` (before==after) | `d403033595d7463d0830d4e082a924ed1977ca88cc12cfcbf99c10e0a1378144` → `d02b04f0176ea3f836beaed6e49da56273a494a01c3bc154d0cd912d13a14df5` |

- 두 인용 축약값은 동결 폴더의 어떤 원시 JSON에도 존재하지 않는다. 동결 원시 JSON 안에서는 CB-07의 before==after 일관성, TCLOS-F02의 자동 수리 방향(파일 변경)이 그대로 성립한다.

### 5.2 원인 (분류: `DIFFERENT_EXECUTION_CITATION` — 서로 다른 실행의 인용)

- 합성 원장 DB/파일은 실행마다 새로 생성되며 `created_at_utc`·`updated_at_utc`·`state_transitions.at_utc`·`ledger_events.at_utc` 등 **현재 시각 문자열이 행 내용에 포함**되어 바이트(SHA-256)가 매 실행 달라진다.
- consumer-boundary 라운드에서 보고서/요청서는 먼저 완료된 실행의 출력에서 SHA를 인용해 작성됐고, 그 뒤 'before 스냅샷·전체 시험·교정 전 재현'을 **다시 실행**하면서 `test-results.json`과 `pre-fix-consumer-boundary-repro.json`이 새 실행 결과로 덮어써졌다(보고서 문구는 갱신되지 않음). 따라서 인용값은 **덮어써져 보존되지 않은 이전 실행**의 값이며, 그때의 원시 JSON은 최종 산출물에 남아 있지 않아 동일 실행 대조로 재확인할 수 없다(정직 고지).
- 실증: 이번 라운드에서 같은 TCLOS-F02 자동 수리 절차를 동결 `trust-closure-01` 41파일 바이트 사본에서 다시 실측한 결과 `947f4f65…038f → a2d970bb…20ac`로, 동결 원시 JSON(`d403…→d02b…`)과도 다르다(`dynamic_hash_evidence.same_procedure_different_execution_different_sha=true`; `pre-fix-cb-final-repro.json`의 `results.TCLOS-F02_HASH_REMEASURE`).
- 동결 보고서/요청서 원본은 수정하지 않았고(310파일 무변경), 후속 정정 기록 `hash-citation-errata.json`으로 연결했다.

### 5.3 이번 라운드 최종 원시 JSON 기준 정정값 (보고서 기재값)

<!-- CURRENT-CITATIONS:BEGIN -->
- CB-07 ledger DB SHA-256: `6e4b943b8afeb90e1eb82ae18d61678b1653a2628ad740f0600aece3e42af901`
- 교정 전 TCLOS-F02 ledger file SHA-256 (before): `947f4f652700543dc80ac6457b76d1fd13898260a86e0fc8303b2fc183c3038f`
- 교정 전 TCLOS-F02 ledger file SHA-256 (after): `a2d970bb67b8f5558910395bb16a9cff862c7577269ad23b9b5028e0dc4620ac`
<!-- CURRENT-CITATIONS:END -->

- 위 3개 값은 `test-results.json`(`tests[id=CB-07].detail.ledger_db_sha256`, `read_binding.db_sha256_before|after`, `consumer.ledger_db_sha256_before|after` 모두 동일값)과 `pre-fix-cb-final-repro.json`(`results.TCLOS-F02_HASH_REMEASURE.missing_trigger.file_sha_before|after`)에서 자동 추출된 값이며, `hash-citation-errata.json`의 `corrected_citation_from_this_round_raw_json`과 동일하다. 사후 기계 검증 결과는 `report-citation-check.json`에 있다.
- 이번 라운드 `test-results.json`은 **최종 실행 1회분**으로 고정했고, 그 이후 재실행하지 않았다(재실행 시 CB-07 SHA가 또 바뀌므로 보고서 인용과 원시 JSON을 분리하지 않기 위함).

---

## 6. 교정 전 재현 (`pre-fix-cb-final-repro.json`)

- 방법: 동결 `consumer-boundary-01` 45파일을 임시 루트 별도 사본(`prefix_copy`)으로 바이트 복사하고 사본의 `iaas_exec_common.py` 경로 상수 2개(`OUT_DIR`, `TMP_ROOT`)와 `fixture_synthetic_child.py` 쓰기 경로 상수 1개만 적응해 교정 전 코드를 실제 실행·import했다(`copy_source_unchanged_during_repro=true`, `consumer_boundary_45_originals_unchanged=true`(45파일 전후 hash 동일), `trust_closure_41_originals_unchanged=true`).
- 결과: **`CBOUND-F01` `reproduced=true`** (하위 3/3)

| 하위 반례 | 교정 전 실측(원문 기록) | 교정 후 대응 |
|---|---|---|
| A. 정상 DB(`COMPLETED`) + 실제 라이브 WAL 4,152B(WAL-only 커밋 `state=VERIFIED`) + `-wal chmod 000` | WAL 상태에 `observed` 키 없음, `bytes=null`·`error=PermissionError…`; before==after 동일 오류 상태 → `read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`로 빠져 `found=true`, `ledger_state=COMPLETED`(stale), `sidecar_files_unchanged=true`, `ledger_files_unchanged=true`, **`ledger_independently_verified=true`, `audit_pass=true`** | FCB-01: 즉시 차단(`LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:…`), `ledger_independently_verified=false`, `audit_pass=false`, `ledger_files_unchanged=null` |
| B. 0바이트 `-wal` + `read_bytes`가 전후 모두 `OSError(EIO)` | 동일 오류 상태 승격 → `ledger_files_unchanged=true`, `ledger_independently_verified=true`, `audit_pass=true` | FCB-02(b): before 관측·after 미관측 → `ledger_files_unchanged=null`, `audit_pass=false` |
| C. WAL `Path.is_file()`이 PermissionError → `exists=null` | 동일 미확인 상태 승격 → `ledger_files_unchanged=true`, `audit_pass=true` | FCB-04(b): `LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:…`, `audit_pass=false` |

- 부수 재실측(위 5절): `TCLOS-F02_HASH_REMEASURE` `reproduced=true` — 동결 `trust-closure-01` 41파일 사본에서 누락 트리거(`ledger_events_no_delete`) 자동 재생성(`triggers_after`에 재생성 확인), 파일 SHA `947f4f65…038f → a2d970bb…20ac` 변경.

---

## 7. 계약 변경 여부

- 이번 라운드는 **소비 계약 기대값 변경 없음**: `CONS-10`, `ELR1-F06-NORMAL…`을 포함한 기존 224건 시험 ID·기대값 모두 유지(224/224 PASS). `IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3` ID 유지, `FCB-06`·`GLOBAL-CB-FINAL-CONTRACT-V3-PRESERVED`로 확인.
- `consumer-boundary-contract-change-log.json`은 직전 라운드의 명시적 계약 변경 2건(`CONS-10`, `ELR1-F06-NORMAL…`) 기록으로, `run_all_tests.py`가 재생성했으며 내용·검증(`GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-*`) 모두 PASS다.
- `ex07_evidence.py` 계약 `rules`/`concepts`에는 CBOUND-F01 관측 완전성 문구 1건과 `ledger_independently_verified` 정의 보강만 추가했다(기대값 변경 아님).

---

## 8. 동결 310파일 무변경 증명 (`frozen-310-unchanged-proof.json`)

- 방법: 교정 착수 전 `frozen_310_snapshot.py --before`로 310파일 전체 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조. 임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존.
- **전체 aggregate SHA-256: `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3` (before == after)**, `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 310파일 / 17,738,988B.

| 그룹 | 파일 수 | 바이트 | aggregate SHA-256 |
|---|---:|---:|---|
| FROZEN_112 (v1.0.0 초기 동결: 제품 68 + 도구 44) | 112 | 12,050,981 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` |
| V100_30 (`iaas-execution-layer-01/`) | 30 | 533,408 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` |
| R1_35 (`iaas-execution-layer-r1/`) | 35 | 982,029 | `4648cac97f100d85ddf8e84b1c6db16f6c407d134d4c9284830868b0fbf24e3f` |
| TRACK_A_9 (`iaas-track-a-early-interop-20261228/`) | 9 | 129,460 | `5600169b736e69427b88508e06476977be1be9427cf4ccba03cb10f8407bf56e` |
| R1_REMED_38 (`iaas-execution-layer-r1-remed/`) | 38 | 1,119,025 | `978a19642ae88df6c81a82d4d8b3c4ff5bd13cb2ded3dde6527c4c714b4fc912` |
| TRUST_CLOSURE_41 (`iaas-execution-layer-trust-closure-01/`) | 41 | 1,385,387 | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` |
| **CONSUMER_BOUNDARY_45 (`iaas-execution-layer-consumer-boundary-01/`)** | **45** | **1,538,698** | `a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993` |
| **합계** | **310** | **17,738,988** | `d8d7673a…40d3` |

- 서브 핀 일치: 동결 265 `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52`, 224 `52630a24…6b3b0`, 186 `6902d04b…8066`, Trust-Closure 41 `2e187f1f…7960`, Consumer-Boundary 45 `a5b80d21…4993` (before==after). 교정 작업·시험·재현은 전부 신규 폴더와 임시 루트에서만 수행했고 동결 폴더 310파일은 열람(읽기) 외 쓰기는 없었다.

---

## 9. 자원·관측 (`resource-usage.json`, `observation-metrics.json`)

| 항목 | 한도 | 관측값 | 관측 방법 / 한계 |
|---|---|---|---|
| 임시 파일 피크 | 30 | **24** | 인프로세스 샘플러 스레드 5ms 간격 22,126회 샘플링(연속 관측 아님) |
| 임시 바이트 피크 | 50,000,000B | **639,197B** | 동일 샘플러 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 종료 후 자체 임시 루트 전체 순회(디렉터리도 제거) |
| 실행 시간 | 300s | **117.3s** | 단조 시계 |
| 자동 재시도 | 0 | **0** | 인프로세스 카운터(재시도 코드 경로 없음) |
| 허용 루트 쓰기 | — | 499회 / 1,845,311B (`tmp_root` 490, `out_dir` 9) | 자체 쓰기 래퍼 카운터(프로세스 내부만; 자식 프로세스 쓰기는 RLIMIT_FSIZE=0 커널 강제) |
| 거부된 허용 외 쓰기 시도 | — | 3 | 쓰기 래퍼가 `WriteBoundaryError` 발생시킨 횟수 |
| **OS 수준 허용 외 쓰기 전수 관측** | — | **`null` (UNOBSERVED)** | 오프라인 환경에 OS 전수 파일시스템 감사 없음 — 자체 래퍼 카운터만 존재. 숨기지 않고 미관측으로 표기 |
| **추가 과금** | 0원 | **`null` (UNOBSERVED)** | 오프라인·청구 피드 없음. 비용 `$0`은 정책 한도이며 계측값은 미관측 |

---

## 10. 재현 방법

```
cd /workspace/downloads/iaas-execution-layer-cb-final-01
python3 -I -B -S frozen_310_snapshot.py --before     # 동결 310 전 스냅샷 (임시 루트)
python3 -I -B -S cb_final_pre_fix_repro.py --out pre-fix-cb-final-repro.json   # 교정 전 CBOUND-F01 재현
python3 -I -B -S run_all_tests.py                    # 238 시험 → test-results.json, errata, proof, resource
python3 -I -B -S verify_report_citations.py          # 보고서 인용 == 이번 라운드 원시 JSON 검증
sha256sum -c SHA256SUMS.txt                          # 전 파일 OK
```
- `run_all_tests.py`는 종료 시 임시 루트를 스스로 정리한다(잔여 0). `cb_final_pre_fix_repro.py`도 자신의 사본·작업 디렉터리를 정리한다.
- 재실행 시 `frozen_310_snapshot.py --before`를 먼저 다시 찍어야 `frozen-310-unchanged-proof.json`이 갱신된다. **재실행하면 합성 원장 SHA(FCB-07·CB-07)가 달라지므로** 보고서 인용값·`hash-citation-errata.json`·`report-citation-check.json`도 함께 다시 만들어야 한다(5.2절 원인 그대로).

---

## 11. 안전 경계·정직 고지 / 미관측 항목

- **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입·파일 권한/통계 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `fixed_regression_total=663`, 준비 게이트 5개 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN` (`ex10_approval_package.py` 무수정, 기존 파일명 그대로 `layer_version=1.3.1-cb-final-patch`로 재생성).
- **관측 한계**: `immutable=1`은 원본 불변 선언 모드이므로 조회 중 외부 변경은 전후 DB·WAL·SHM 관측(SHA 비교)으로만 감지한다(OS 잠금·스냅샷 미사용). 이번 교정으로 **관측 자체가 실패한 경우**는 무변경으로 승격하지 않고 차단한다. WAL이 0보다 큰 바이트로 확인된 경우의 섀도 사본 읽기(`READ_ONLY_SHADOW_COPY_WITH_WAL`)는 FCB-03에서 WAL-only 상태 반영·COMPLETED 커밋 반영을 직접 단언했다.
- **SHM 처리**: SHM을 WAL과 같은 영속 데이터로 가정하지 않는다. 다만 조회 전후 무변경을 확인하지 못한 SHM은 `shm_observed=false`·`ledger_files_unchanged=null`로 두고 `LEDGER_SHM_UNOBSERVED`로 차단한다(FCB-04(c)).
- **차단 사유 부수 항목**: WAL 미관측으로 `found=false`가 되면 기존 CB-04(원장 DB 미존재) 경로와 동일하게 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`와 결속 평가의 부수 차단 사유(`EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER` 등)가 함께 붙는다. 이는 원장을 읽지 못한 결과이며 `audit_pass=false`를 유지한다.
- **해시 인용 정직 고지**: 동결 보고서가 인용한 `0d4e7f00…`·`10a8ce…/315827…`의 원래 실행 원시 JSON은 최종 산출물에 보존돼 있지 않아 재대조가 불가능하다. 확인 가능한 사실은 (i) 동결 원시 JSON과 불일치, (ii) 같은 절차의 새 실행마다 SHA가 달라짐, (iii) 이번 라운드 원시 JSON 기준 정정값과 보고서 인용의 완전 일치(5.3절, `report-citation-check.json`)다.
- **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다.
- **업로드**: GitHub 등 외부 게시는 수행하지 않았다(메인에서 완료 보고 후 자동 게시 예정). `D-03` 자료·코드와 완전 분리(IAAS 전용).

---

## 12. 산출물 (`/workspace/downloads/iaas-execution-layer-cb-final-01/`, 자기 제외 `SHA256SUMS.txt`)

| 파일 | 역할 |
|---|---|
| `00-CB-FINAL-01-REPORT.md` | 이 보고서 |
| `SHA256SUMS.txt` | 자기 제외 비순환 SHA-256 목록 (`sha256sum -c` 전건 OK) |
| `test-results.json` | 전체 238 시험 결과·신규 GLOBAL 7 검사·경계 플래그 (이번 라운드 최종 1회분) |
| `pre-fix-cb-final-repro.json` | 교정 전 `CBOUND-F01` 재현(3/3) + TCLOS-F02 해시 재실측 |
| `hash-citation-errata.json` | `CBOUND-F03` 해시 인용 불일치 2건 원인·분류·이번 라운드 정정값 |
| `report-citation-check.json` | 보고서 5.3절 인용값 == 이번 라운드 원시 JSON/errata 값 기계 검증 결과 |
| `verify_report_citations.py` | 위 검증 스크립트(FCB-07 보고서 인용 검증) |
| `frozen-310-unchanged-proof.json` | 동결 310파일(265 + CB 45) 전후 무변경 증명 |
| `resource-usage.json`, `observation-metrics.json` | 자원·관측 기록(미관측 항목 `null` 명시) |
| `cb_final_harness.py` | 신규 `FCB-01~07` 시험 하니스 |
| `cb_final_pre_fix_repro.py` | 교정 전 재현 스크립트(동결 45 + trust-closure 41 바이트 사본) |
| `frozen_310_snapshot.py` | 동결 310 전후 스냅샷 도구 |
| `ex07_evidence.py` | `CBOUND-F01` 핵심 교정(observed·WAL/부재 분리·전후 관측 실패 승격 금지) |
| `iaas_exec_common.py`, `run_all_tests.py` | 계층 상수(1.3.1-cb-final-patch), 실행기·FCB/errata/310 동결/신규 GLOBAL |
| `consumer_boundary_harness.py`, `consumer_boundary_pre_fix_repro.py`, `frozen_265_snapshot.py` | 직전 라운드 하니스·도구 사본(바이트 동일 보존) |
| `frozen_186/224/265_snapshot.py`, `frozen-baseline-142-sha256.json` | 이전 동결 스냅샷 도구·기준선 |
| `ex01`~`ex06`, `ex08_pipeline.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py`, `trust_closure_harness.py`, `r1_compound_harness.py`, 스키마 5종 | 기존 계보 사본(무수정) |
| `evidence-sample-*.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `el08-readonly-analysis.json`, `consumer-boundary-contract-change-log.json`, `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | 재생성 참조 산출물 |
