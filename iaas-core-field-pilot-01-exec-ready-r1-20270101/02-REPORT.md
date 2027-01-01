# 02 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` 오프라인 구현 보완·통합시험 보고서

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` · 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`
- 기준 회신: Astra Handover **v14.36** (2027-01-01 19:01:37 KST · 79,778 B / 1,900줄 · sha256 `b0df35530abf47ca57b882b03ae60bb022b5d64aeeeac8e934fc914e7752cdb6`)
- 부모 커밋: `e46fa5e0edc75a9d3cb5f683ff5c09962e625c9c` · 이전 제출본 `iaas-core-field-pilot-01-exec-ready-20270101/` **원본 무수정**
- 범위: **오프라인·합성 전용** (외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 변경 0 · GitHub 쓰기·App 변경·워크플로 0 · `rhk103/DART-` push 보류 — 로컬 완성 패키지만 생성)
- 판정 요약: **`SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / `approval_issued: false` / `EXECUTION: BLOCKED`**

---

## 1. 결과 요약

| 항목 | 구현 | 표적 시험 | 결과 |
|---|---|---|---|
| `ER-N01` (`R2-B01`) 권한 기준선·확정 기록 결속 | `src/isolation.py`, `src/store.py` | 22건 (`test_err_n01_binding.py`) | **전건 PASS** |
| `ER-N02` (`R2-B02`) 비밀 검사 수치·단일 전송 경계 | `src/transmission_guard.py` | 21건 (`test_err_n02_transmission_boundary.py`) | **전건 PASS** |
| `ER-N03` (`R2-B03`) 사전검사·승인·호출 단일 강제 경로 | `src/budget_guard.py`, `src/store.py` | 20건 (`test_err_n03_enforced_path.py`) | **전건 PASS** |
| `ER-N04` (`R2-B03`) 사후 계량 vs 실행 중 차단·단위 검증 | `src/budget_guard.py` | 26건 (`test_err_n04_enforcement.py`) | **전건 PASS** |
| `ER-N05` (`R2-B03`) 자동 인수 제거·사고 우선·단조 보존 | `src/budget_guard.py` | 23건 (`test_err_n05_state.py`) | **전건 PASS** |
| `B-03` 입력 매니페스트·지시문 SHA-256 핀 | `src/input_pin.py` | 14건 (`test_b03_input_pin.py`) | **전건 PASS** |
| `B-10` 오프라인 합성 무중계 왕복 | `src/synthetic_roundtrip.py` | 8건 (`test_b10_roundtrip.py`) | **전건 PASS** (`logs/roundtrip-trace.json`) |
| `B-11` 중단·재시작·동시성·독립 복구 | `src/store.py`, `src/synthetic_roundtrip.py` | 16건 (`test_b11_recovery.py`) | **전건 PASS** (`logs/recovery-trace.json`) |
| `B-12` HK 최종 결정 카드 갱신 | `06-HK-DECISION-CARD-R1.md` | 7건 (`test_b12_decision_card.py`) | **전건 PASS** |
| 기존 150건 회귀시험 | `test_r2_b01/b02/b03_*`, `test_minor_corrections`, `test_track_a_evidence`, `test_package_scan` | 150건 | **전건 PASS, skip 0** |
| 문서 정합 (`ER-M01`·`ER-M02`, 표준 문구, 매니페스트) | `01`, `02`, `00` | 6건 (`test_docs_consistency.py`) | **전건 PASS** |

**테스트 실행**: `python3 tests/run_all.py` → `total=313 passed=313 failed=0 errors=0 skipped=0 verdict=SYNTHETIC_PASS` (Python 3.12.16, 오프라인). 리눅스 `unittest` 기반 합성 시험으로, 시작 시 `05-SENSITIVE-SCAN.json` 예비 생성으로 `SCAN-P03`이 SKIP 없이 판정되고 종료 후 최종 매니페스트를 다시 생성한다.
실제 실행 로그: **`logs/run-20270101T193000.log`** · `logs/test-results.json` (이 보고서의 로그 파일명은 `test_docs_consistency.py`가 실제 파일과 기계 대조한다).

---

## 2. `ER-N01` — 권한 매트릭스 기준선 고정·확정 기록 결속 (`src/isolation.py`, `src/store.py`)

### 2.1 구현

1. **단일 기준선 정책 고정** — 기존 `RECOMMENDED_MATRIX`를 `normalize_matrix`·`policy_sha256`으로 직렬화해 `BASELINE_MATRIX_SHA256`으로 고정했다.
   - `validate_access_matrix`: ① 기준선에 없는 역할(`UNKNOWN_ROLE_POLICY`)·자원(`UNKNOWN_RESOURCE_POLICY`)·행위(`UNKNOWN_ACTION`) ② 기준선 셀에 없는 권한 확대(`POLICY_PERMISSION_EXCEEDED`) ③ 기준선 권한 누락(`POLICY_BASELINE_PERMISSION_MISSING`) ④ 비정상 셀 구조(`POLICY_CELL_INVALID`) ⑤ 최종 해시 불일치(`POLICY_NOT_BASELINE`)를 전부 `FAIL_CLOSED`. 기존 금지 목록 검사(감사자 직접 쓰기·PICKLE 쓰기·수집기 덮어쓰기·watcher 권한 등)도 유지한다.
   - `authorize`: 호출 시마다 `validate_access_matrix`를 선행 강제하며, 검증되지 않은 변조·확대 정책은 `POLICY_NOT_VALIDATED`로 거부한다.
2. **확정 기록 결속** — `record_finalized_result(store, case_id, message, actor_role, matrix, *, chain=...)`가 기록 직전에 자체적으로 확인한다.
   - 검증된 기준선 정책만 사용, 수집기 `first_record` 권한
   - 메시지 내부 `case_id` == 기록 대상 사건 ID (`EVENT_CASE_MISMATCH`)
   - 승인된 10필드 메시지 체인 검증 완료(`validate_message_chain`) 및 메시지가 체인 마지막 원소(`CHAIN_NOT_VALIDATED`·`MESSAGE_NOT_CHAIN_TAIL`)
   - 페이로드 해시 무결성(`PAYLOAD_INTEGRITY_FAILED`)
   - 최종 메시지는 `COLLECTOR→PICKLE`(`FINAL_MESSAGE_NOT_COLLECTOR_RESULT`)이며 처리 상태 `RECORDED`(`RESULT_NOT_FINALIZABLE_STATE`)
   - `source_output_message_id`로 지정된 `AUDITOR→COLLECTOR` 원본 출력 존재·해시 일치(`AUDITOR_OUTPUT_SOURCE_MISSING`·`AUDITOR_OUTPUT_HASH_MISMATCH`·`AUDITOR_OUTPUT_SOURCE_NOT_AUDITOR_CHANNEL`) 및 **수집기 전달 결과 == 감사자 원본 결과**(`RESULT_SOURCE_MISMATCH`)
3. **영속·원자적 최초 기록 + 독립 증거** — `DurableStore`가 임시 파일 fsync → `os.link(tmp, final.json)`(대상 존재 시 `FileExistsError`, 커널 원자성으로 1명만 성공) → 디렉터리 fsync 후 증거 원장 `evidence.jsonl`에 `FIRST_RECORD` 레코드를 `flock` + O_APPEND + fsync로 추가한다. 기존 `FIRST_RECORD` 증거가 있으면 확정 파일이 삭제됐어도 재작성을 `PRIOR_FIRST_RECORD_IN_EVIDENCE`로 거부한다. `verify_final`은 파일 해시·증거 원장 해시 체인·최초 기록 해시를 대조해 교체·삭제·손상을 탐지한다.

### 2.2 표적 반례 (22건 전건 통과)

기준선/변조 정책 거부(8), 사건 ID 불일치·체인 미검증·페이로드 변조·비-tail·비확정 상태·감사자 직접 메시지·결과 불일치·원본 해시 불일치·출처 누락·비감사자 채널(10), 영속 최초 기록·재기록 차단·파일 변조 탐지·삭제 후 재작성 차단(4).

---

## 3. `ER-N02` — 비밀 검사 수치 유효성·단일 전송 경계 (`src/transmission_guard.py`)

### 3.1 구현

- **비밀정보 검사 건수**: `dot_env_count`·`key_file_count`·`secret_pattern_hits`는 **정확한 비음수 정수(`int`, `bool` 제외)**만 인정한다. 음수·불리언·실수·문자열·누락은 `SECRET_COUNT_INVALID:*`로 `FAIL_CLOSED`하며, 양수 건수는 `SECRET_FILE_PRESENT:*`다. 무검출 통과는 `scan_completed: true` + `scan_status: "COMPLETED"` + 세 값 정확히 0일 때만이며, 미완료·실패는 `SECRET_SCAN_INCOMPLETE`, 검사 예외는 `SECRET_SCAN_ERROR`(+`SECRET_SCAN_INCOMPLETE`)로 무검출과 구분한다.
- **단일 전송 경계 `TransmissionGate.transmit(destination, payload, sender, channel=...)`**: ① 채널 허용 검사(허용: `audit_request`·`audit_result`·`error_message`·`stderr`·`stdout`·`status_update`; 부가 채널 `telemetry`·`analytics`·`otel`·`usage_tracking`·`error_reporting`은 `CHANNEL_FORBIDDEN`, 미정의 채널은 `CHANNEL_NOT_ALLOWED`) ② `evaluate_policy` ③ `check_egress` 목적지 허용목록 ④ 전송 자료의 동일 원문(정규 JSON/UTF-8 바이트)을 `scan_outbound_text`로 비밀 검사 ⑤ 하나라도 실패하면 **sender를 호출하지 않음**(송신 0회) ⑥ 통과 시 검증 바이트 SHA-256을 계산해 sender를 1회 호출, 반환된 `sent_bytes` 동일성(`SENT_CONTENT_MISMATCH`)·수신 해시(`RECEIVED_CONTENT_MISMATCH`) 확인. 경계 내부 예외는 `TRANSMISSION_VALIDATION_ERROR`로 차단한다.
- `SyntheticReceiver`는 네트워크를 호출하지 않고(수신 호출 0회) 전달된 바이트만 기록하는 오프라인 수신기다.

### 3.2 표적 반례 (21건 전건 통과)

음수·실수·불리언·누락·미완료·실패·예외 검사 수치(9), 미승인 목적지·비밀값 포함 자료·이메일·부가 채널·미정의 채널·송신자 변조·수신 해시 불일치·송신자 예외·정책 미충족·목적지 형식 오류·경계 예외 시 송신 0회 및 정상 경로 1회 송신(12).

---

## 4. `ER-N03`·`ER-N04`·`ER-N05` — 강제 경로·차단 분리·상태 보존 (`src/budget_guard.py`)

### 4.1 ER-N03 — 사전검사·승인·사건·업무·호출 단일 강제 경로 (20건)

`BudgetGuard`는 `run_preflight(account_state)` 통과 전에는 승인 소비·사건·업무·호출을 모두 `PREFLIGHT_REQUIRED`로 거부한다. 통과 시 계약을 복사해 SHA-256으로 고정(`CONTRACT_MUTATED_AFTER_PREFLIGHT`로 사후 변조 차단)하고, `consume_approval`은 승인 ID 결속(`APPROVAL_CONTRACT_MISMATCH`)·유효 창(`APPROVAL_NOT_YET_VALID`·`APPROVAL_EXPIRED`·`APPROVAL_WINDOW_INVALID`·`APPROVAL_TIME_UNVERIFIED`)·단일 소비(`APPROVAL_ALREADY_CONSUMED`, 영속 `DurableStore`의 `os.link` 원자 생성으로 재시작·동시 소비 차단)을 강제한다. 이어 `start_case`(승인 소비 필수, `APPROVAL_NOT_CONSUMED`) → `start_task`(단일 활성 업무, `TASK_ALREADY_ACTIVE`, 고정 업무 상한 확대는 `PILOT_CONTRACT_LIMIT_EXCEEDED`) → `begin_invocation`(사전검사·계약 불변·승인 소비·비종료 상태·사건·업무·유효 창·호출 ID 재사용 금지·동시 호출 금지·실행 전 잔여량 5종 확인) 순서가 모두 충족돼야 한다. `STOPPED`·`INCOMPLETE`·`INCIDENT_BLOCKED` 이후에는 같은 승인으로 신규 업무·호출을 `TERMINAL_STATE_LOCKOUT:<state>`로 차단한다.

### 4.2 ER-N04 — 사후 계량 vs 실행 중 강제 차단·단위 검증 (26건)

- **3계층 분리**: `ACCOUNTING`(누적 집계) / `DETECTION`(종료 후 초과 탐지, `detection_only: true`, `detected_after_completion: true`) / `ENFORCEMENT`(실행 전·중 차단). `enforcement_status()`가 계층별 상태와 실제 계정 `UNVERIFIED`를 함께 반환한다.
- **실행 중 강제**: `begin_metered_request`(요청 수 상한 초과 전 차단, `MODEL_SERVICE_REQUESTS_EXCEEDED`·`preemptive: true`), `write_output`(출력 상한을 넘기기 전 청크 차단 `OUTPUT_CAP_ENFORCEMENT_BLOCKED`, 장부 무변경), `tick_time`(공급 시계 기준 하드 시간 상한 `HARD_TIME_LIMIT_TERMINATED`·승인 만료 `APPROVAL_EXPIRED_WHILE_RUNNING` → `STOPPED`), `begin_invocation`(요청·시간·출력·총사용량·보조 비캐시 예산 소진 시 `*_BUDGET_EXHAUSTED`로 시작 전 거부).
- **계량 수치 검증**: 출력 토큰·출력 바이트는 비음수 정수, 시간은 유한 비음수 수(`NaN`·`inf`·불리언 거부), `business_total_usage`는 비음수 정수만 인정한다. 비정상 계량값은 장부에 **전혀 반영하지 않고**(누적 감소·오염 금지) `INCOMPLETE`·`rejected_metering`에 보존한다.
- **단위 결속**: 승인된 총사용량 단위 `business_total_usage`와 계정 잔여량 단위(`business_remaining_usage_unit`)가 일치해야 하며(`USAGE_UNIT_MISSING`·`USAGE_UNIT_MISMATCH`), 계약 상한 > 잔여량이면 `CONTRACT_LIMIT_EXCEEDS_REMAINING_USAGE`다. **비캐시 입력(`uncached_input_tokens`)은 별도 보조 지표(`auxiliary_uncached_input_limit`·`AUX_UNCACHED_INPUT_LIMIT_EXCEEDED`)로만 쓰고 Business 총사용량과 동일시하지 않는다** — 비캐시 136,279가 총사용량 한도 10,000보다 커도 `business_total_usage`가 5,000이면 통과하며, 반대로 비캐시가 작아도 `business_total_usage` 초과면 `TOTAL_USAGE_EXCEEDED`다.

### 4.3 ER-N05 — 자동 인수 제거·사고 우선·단조 보존 (23건)

- `classify_outcome`에서 `PILOT_ACCEPTED` 반환 경로를 제거했다. 자동 최고 정상 상태는 `COMPLETED_REVIEW_REQUIRED`이며, 신호 조합 전수(3×2⁸=768)에서 `PILOT_ACCEPTED` 반환 0건을 확인했다.
- 사고 신호(`unauthorized_write`·`input_change_trace`·`sensitive_transmission_suspected`·`pre_run_state_write_conflict`)는 정상 출력 신호 유무와 무관하게 최우선(`INCIDENT_BLOCKED`)이다. `usage_unverified`·`ledger_record_failed`·`approval_consumption_uncertain`은 정상 출력·결과 확보 여부와 무관하게 보존되며, `started` 누락은 `REFUSED_BEFORE_START`가 아니라 `INCOMPLETE`+`execution_start_uncertain`이다. `STOPPED`와 승인 소비 불확실이 겹치면 둘 다 `preserved_conditions`에 남고, 복합 장애도 하위 상태로 증거를 잃지 않는다.
- `transition_case_state(..., target="PILOT_ACCEPTED")`는 `COMPLETED_REVIEW_REQUIRED`에서만, **독립 심사 레코드**(`reviewer_role` AUDITOR/INDEPENDENT_REVIEWER/ASTRA, `independent: true`, `findings_reviewed: true`, `review_record_id`) + **HK 직접 유효 결정**(`authority: HK`, `decision: ACCEPT`, `origin: HK_DIRECT`, `decision_id`, 같은 `case_id`)이 모두 있을 때만 `PASS`한다. 자가 심사(`SELF_REVIEW_FORBIDDEN`)·비-HK·중계 출처·다른 사건 결정·비-COMPLETED 출발은 모두 거부한다.
- `OutcomeTracker`는 사건별 상태·조건을 **단조 보존**한다(사고 후 정상 신호로 하향 금지, 심각도 상승만 허용). `DurableStore`와 함께 쓰면 재시작 후에도 조건이 복원된다.

---

## 5. `B-03` 입력·지시문 핀 (`src/input_pin.py`, 14건)

`build_input_manifest(case_id, files, instruction)`가 상대경로별 크기·SHA-256, 지시문 SHA-256·길이를 담은 매니페스트를 만들고 `manifest_sha256`·`pin_sha256`을 고정한다. `verify_manifest_integrity`는 본문 해시(`MANIFEST_HASH_MISMATCH`)와 핀 해시(`PIN_TAMPERED`)를 대조한다. `verify_input_pin`은 현재 파일 집합과 지시문을 고정본과 비교해 `FILE_HASH_MISMATCH:<path>`·`FILE_SIZE_MISMATCH`·`FILE_MISSING:<path>`·`UNLISTED_FILE_PRESENT:<path>`·`INSTRUCTION_HASH_MISMATCH`·`MANIFEST_CASE_MISMATCH`를 차단한다. `check_pin_binding`은 요청·기록의 핀 해시가 승인 매니페스트와 다르면 `PIN_BINDING_MISMATCH`·`MANIFEST_BINDING_MISMATCH`로 거부한다. 변조 파일로 매니페스트를 재계산해도 원본 파일·원본 핀과 불일치해 차단된다.

---

## 6. `B-10` 오프라인 합성 무중계 왕복 (`src/synthetic_roundtrip.py`, 8건)

`logs/roundtrip-trace.json`에 전체 trace를 남긴다. 흐름은 다음과 같다.

```text
합성 AuditCase 생성 · 입력·지시문 핀 고정(B-03)
  → PICKLE preflight → 승인 소비 → 사건 → initial_audit 업무
  → 요청 메시지(seq1 PICKLE→AUDITOR) 로컬 메일박스 기록
  → 독립 합성 감사자: 체인·핀 바인딩·입력 재검증 → 결과 생성(seq2 AUDITOR→COLLECTOR)
  → 제한 수집기: 체인 검증 → 최초 확정 기록(final.json+FIRST_RECORD) → 전달(seq3 COLLECTOR→PICKLE)
  → PICKLE 반론(seq4 PICKLE→AUDITOR) · developer_response 업무
  → 감사자 재검토(seq5 AUDITOR→COLLECTOR, 원 결론 보존)
  → 수집기: 최초 기록 재작성 거부(FINALIZED_RECORD_OVERWRITE_DENIED) + REREVIEW_RECORD 증거 추가(seq6)
  → OutcomeTracker: COMPLETED_REVIEW_REQUIRED (자동 PILOT_ACCEPTED 시도 거부)
  → 프로세스 종료 후 새 객체에서 사건 ID만으로 복구
```

- **HK 중계 0회**: `LocalMailbox`는 `HK` 역할 송·수신을 `HK_RELAY_FORBIDDEN`으로 거부한다(trace `hk_relay_count: 0`).
- **외부 전송·네트워크 0회**: `external_transmission_count: 0`, `network_calls: 0`, `SyntheticReceiver`/로컬 파일만 사용.
- **핀 변조 차단**: 요청 직전 입력 변조 시 `INPUT_PIN_AT_REQUEST`로 중단하고 메시지·승인 소비 0건.

---

## 7. `B-11` 중단·재시작·동시성·독립 복구 (`src/store.py`·`src/synthetic_roundtrip.py`, 16건)

`logs/recovery-trace.json`에 복구 결과를 남긴다. 시험한 사고 조건:

| 사고 조건 | 결과 |
|---|---|
| 최초 기록 성공 후 응답 유실·재시도 | 재기록 `FINALIZED_RECORD_OVERWRITE_DENIED`, 원본·증거 1건 유지 |
| 원자적 링크 직전 중단(고아 임시 파일) | 임시 파일 무시, 확정 기록 정상 검증 |
| `final.json` 부분 기록(손상 JSON) | `FINAL_RECORD_CORRUPT` |
| 확정 기록 교체(자체 해시 재계산 포함) | `FINAL_RECORD_EVIDENCE_MISMATCH` |
| 확정 기록 파일 변조·삭제 | `FINAL_RECORD_TAMPERED` / `FINAL_RECORD_MISSING` + 재작성 차단 |
| 증거 원장 변조·삭제 | `EVIDENCE_HASH_MISMATCH` / `EVIDENCE_SEQ_INVALID` |
| 8자 동시 최초 기록 | 정확히 1건 PASS, 7건 `FAIL_CLOSED`, `FIRST_RECORD` 1건 |
| 8자 동시 승인 소비 | 정확히 1건 PASS, 7건 `APPROVAL_ALREADY_CONSUMED` |
| 8자 동시 증거 추가 | 8건 전건 기록, seq 1..8 해시 체인 정합 |
| 재시작(새 실행 객체) 후 승인 재소비 | `APPROVAL_ALREADY_CONSUMED`, 사건 시작 불가 |
| STOPPED 상태 영속·복구 | 상태·사용량 복원, 신규 호출 불가 |
| 왕복 후 사건 ID만으로 독립 복구 | 요청·결과·반론·재검토·미해결 2건·승인 소비·확정 해시·과업 수·원장 복원 |
| 복합 장애(원장 실패+결과 확보+사용량 불명) | `INCOMPLETE`+불확실성·조건 영속, 재시작 후 조건 유지 |
| 사고 조건 영속 후 정상 신호 | `INCIDENT_BLOCKED` 단조 유지(재시작 포함) |
| 재시작 복구의 미결 항목·거부 계량 보존 | 미결 항목·`rejected_metering` 유지, 선행 조건 없는 호출 거부 |

---

## 8. `B-12` HK 최종 결정 카드 갱신 (`06-HK-DECISION-CARD-R1.md`, 7건)

- **검증값(오프라인·합성 한정)**과 **미검증값**을 분리했다: `BUSINESS_REMAINING_USAGE = UNVERIFIED`, `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`, `CONCURRENT_ACCOUNT_USAGE = UNKNOWN`, `actual_billing_microusd = null`, `additional_charge_ceiling_microusd = 0`, `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED`, `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED`, `REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED`, `OS_BOUNDARY = UNVERIFIED`, `WATCHER_TMP_EFFECTIVE_WRITE_ACCESS = UNVERIFIED`, `WATCH_PILOT_DIRECTORY_WRITE_DENIED = NOT_PROVEN`, `CORE_VERIFIED = 0/5`, `P01_P12_EXECUTION_VERIFIED = 0/12`, `PRE_A = NOT_RUN`, `PRE_B = NOT_RUN`, `HK_D7 = NOT_ISSUED`, `REAL_663 = NOT_RUN`, 승인 상한 4종 `null`, `approval_issued = false`, `field_pilot_authorized = false`, `PILOT_EXECUTION_READY = false`, `FIELD_PILOT_ACCEPTED = false`, `EXECUTION = BLOCKED`.
- **`HK_E02-B = PARTIAL_MITIGATION_REQUIRED`** 완화 선택지: **A안(권고)** IAAS 조직 Pickle App 독립 실행 검증 기간 한정 일시중지(조직 전체 권한 변경·App 삭제 제외, 의존 작업·행위자 확인, 증거 보호 전 자동 복원 금지), **B안** 저장소 접근 범위에서 `iaas-sim`·`iaas-evidence` 제외, **C안(불권고)** 기존 쓰기 권한 유지+내부 절차만. `mitigation_authorized = false`·`app_suspended = NOT_CONFIRMED`로 사실대로 표기.
- 카드는 `DRAFT`이며 **승인 발급이 아니다**. 승인 상한 4종 미결정 시 `preflight` 차단을 명시한다.

---

## 9. `ER-M01`·`ER-M02` 문서 정합

- **`ER-M01`**: 이전 라운드에서 보고서의 로그 파일명이 실제 제출 로그와 달랐던 오기가 있었다. 재발하지 않도록 `run_all.py`가 시험 시작 전에 실행 로그 파일을 먼저 생성하고, 이 보고서는 실제 파일명 **`logs/run-20270101T193000.log`**을 기재한다. `tests/test_docs_consistency.py`가 `logs/`의 단일 `run-*.log`와 보고서·`test-results.json`의 파일명을 기계 대조하며 이전 오기 파일명이 없음을 확인한다.
- **`ER-M02`**: 로컬 작성 당시 게시 상태(`rhk103/DART-` push 보류 = 로컬 완성 패키지만 생성, `DART-`에 미게시)와 이후 커밋 게시 상태를 구분한다. 이번 패키지는 **`rhk103/DART-` push 없음**이며 게시 수행자·시각은 기록하지 않는다(추정 금지).

---

## 10. 합성 vs 실환경 — 검증한 것과 검증하지 못한 것

| 구분 | 상태 |
|---|---|
| `ER-N01~05`·`B-03`·`B-10`·`B-11`·`B-12` 구현·표적 반례(합성) | **검증(SYNTHETIC_PASS, 신규 163건)** |
| 기존 150건 회귀(합성) | **검증(150건 PASS, skip 0)** |
| 패키지 민감정보 스캔 | **`PASS_0_HITS`** (공개 메타데이터·코드 한정) |
| 실제 OS 계정 분리·`/tmp` 유효 쓰기 차단·`codex-watch` 격리 강제 | **미검증 — `UNVERIFIED_OPERATIONAL_BOUNDARY`** |
| `codex-cli 0.178.0` 실제 유효 분석·텔레메트리 설정, 실제 egress 차단 | **미검증 — `UNVERIFIED` / `NOT_DEPLOYED`** |
| ChatGPT Business 잔여량·추가 과금 차단·실제 청구액·실제 사용량 단위 등가성 | **미검증 — `UNVERIFIED` / `actual_billing_microusd = null`** |
| 실제 계정에 대한 시간·출력·요청 수 강제 | 오프라인 합성 시계·합성 수신자 기준만 검증, 실계정 **`UNVERIFIED`** |
| 독립 증거 저장소(OS 수준 분리) | 오프라인 파일 저장소만 검증, **`NOT_VERIFIED`** |
| 실제 감사 입력(1,440파일·712MB DB) 민감정보 스캔 | **미검증 — `UNVERIFIED`** |
| 실제 FIELD-PILOT 실행·외부 AI 감사·CORE-01~05 | **미수행 — `EXECUTION: BLOCKED`, `CORE_VERIFIED = 0/5`** |

### 남은 미확인·후속 승인 대상

실제 Pickle App 완화 결정(`HK-E02-B`), 실행 상한 4종 HK 확정, 실제 Business 계정 잔여량·추가 과금 차단 실측, 실제 OS/계정 격리 강제, 실제 egress 차단 계층, 실제 감사 입력 민감정보 스캔, `PRE-A` 28개·`PRE-B`·`HK-D7`·비공개 대조군·실제 제품 663건 실행. 이 패키지는 설정 변경·실행 승인을 요청하지 않는다.

---

## 11. 산출물·검증

- 산출물 경로: `/workspace/downloads/iaas-core-field-pilot-01-exec-ready-r1-20270101/` (**로컬 완성 패키지, `rhk103/DART-` push 없음**)
- `05-SENSITIVE-SCAN.json`: **`PASS_0_HITS`**, `total_hits: 0`, 패턴 20종 = `pattern_boolean_check` 불리언 키 20개 1:1, 스캔 파일 수는 매니페스트 참조
- `SHA256SUMS.txt`: 자기 제외 전 항목 `sha256sum -c` **OK**
- trace: `logs/roundtrip-trace.json`(B-10), `logs/recovery-trace.json`(B-11)
- 외부 효과: 신규 외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 정지/재시작/수정 0 · GitHub 쓰기·App 변경·워크플로 실행 0 · 비용 발생 0 · 이전 제출본 8파일 무수정
