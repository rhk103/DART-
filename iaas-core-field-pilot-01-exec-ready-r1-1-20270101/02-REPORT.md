# 02 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1` 잔여 구현 수정·회귀시험 보고서

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1` · 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1`
- 기준 회신: Astra Handover **v14.37** (2027-01-01 19:41:52 KST · `iaas-interop/inbox/IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1/reply-raw.txt` 83,979 B / 1,974줄 · sha256 `1d0a8a07af97631ef2d770f6c955e7b0abce19be3a884fb7c239425088123ace`)
- 부모 커밋: `284b154f0f3e409ed435fd25b1c8e320b60b2176` · 이전 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-20270101/` **원본 무수정**
- 범위: **오프라인·합성 전용** (외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 변경 0 · GitHub 쓰기·App 변경·워크플로 0 · **`rhk103/DART-` push 보류** — 로컬 완성 패키지만 생성)
- 판정 요약: **`SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / `approval_issued: false` / `EXECUTION: BLOCKED`**

---

## 1. 결과 요약

| 항목 | 구현 | 표적 시험 | 결과 |
|---|---|---|---|
| **`R1-F01`** 승인·입력 핀·실행 통제와 전달 순서 | `src/input_pin.py`, `src/budget_guard.py`, `src/transmission_guard.py`, `src/synthetic_roundtrip.py` | `T01~T06` + 통합 정상 trace | **전건 PASS** |
| **`R1-F02`** 실행 중·종료 후 계량 단일 정산·중단 경계 | `src/budget_guard.py` | `T07~T09` | **전건 PASS** |
| **`R1-F03`** 저장 실패 처리·증거 완전성·거부 계량 영속·별도 OS 프로세스 복구 | `src/store.py`, `src/budget_guard.py`, `src/synthetic_roundtrip.py`, `src/process_runner.py` | `T10~T13`, `B11-N15` 보강, 프로세스 A→B 복구 | **전건 PASS** |
| **`R1-F04`** 사고 우선·사건 결속 인수·결과 잠금 | `src/budget_guard.py`, `src/synthetic_roundtrip.py` | `T14~T16` | **전건 PASS** |
| 기존 313건 회귀 기준선 | 이전 R1 소스·시험 승계 | 313건 | **313/313 PASS, skip 0** |
| 신규 표적·복구·문서 시험 | `tests/test_r1_1_remediation.py`(18), `tests/test_r1_1_process_recovery.py`(2), `tests/test_r1_1_docs.py`(4) | 24건 | **24/24 PASS** |
| 합계 | — | **337건** | **337 PASS · FAIL 0 · ERROR 0 · SKIP 0** |

**테스트 실행**: `python3 tests/run_all.py` → `total=337 passed=337 failed=0 errors=0 skipped=0 verdict=SYNTHETIC_PASS` (Python 3.12.16, 오프라인).
실제 실행 로그: **`logs/run-20270101T201500.log`** · `logs/test-results.json`. 실행 시각(`executed_at_kst`)과 로그 파일명 시각(`IAAS_RUN_STAMP=20270101T201500`)은 `run_all.py`가 명시적으로 분리 기록한다(`R1-M01`).

**회귀 기준선 보존 방식(투명성):** 기존 313개 시험 ID를 그대로 보존했다. 그중 ① `test_docs_consistency.py` 6건은 패키지 식별자(R1.1)·부모 커밋(`284b154f…`)·새 trace 파일명에 맞춰 기대값만 갱신했고, ② `test_fixtures`의 합성 계약에 R1-F01 핀 필드(`case_id`·`input_pin_sha256`·`input_manifest_sha256`·`instruction_sha256`·`policy_sha256`)를 추가했으며, ③ `test_err_n05_state.py`의 합성 HK 결정 픽스처에 R1-F04 증명 필드(`decision_source`·`authority_proof_ref`·`decision_valid`)를 추가했다. ④ `B11-N15`는 v14.37 지적대로 기존 실행 객체의 목록 길이만 보던 것을 **새 객체의 영속 상태 복원 검증**까지 보강했다. 나머지 306건은 무수정이다.

---

## 2. `R1-F01` — 승인·입력 핀·실행 통제와 실제 메시지 전달 순서

### 2.1 구현

1. **승인 계약 핀 결속 (`src/input_pin.py`)** — `CONTRACT_PIN_FIELDS = (case_id, approval_id, input_pin_sha256, input_manifest_sha256, instruction_sha256, policy_sha256)`.
   - `bind_contract_pins(contract, manifest, policy_sha256=…)`: 승인 계약에 매니페스트·핀·지시문·정책 해시를 고정한다. 합성 왕복의 `synthetic_contract`가 사용한다.
   - `verify_contract_pin_format`·`verify_contract_pin_binding`: 6개 필드 누락(`CONTRACT_PIN_MISSING:*`)·형식 오류(`CONTRACT_PIN_FORMAT_INVALID:*`)·매니페스트 불일치(`CONTRACT_PIN_MISMATCH:{input_pin_sha256|input_manifest_sha256|instruction_sha256}`)·정책 불일치(`CONTRACT_POLICY_MISMATCH:policy_sha256`)·사건 불일치(`CONTRACT_CASE_MISMATCH:*`)·승인 불일치(`CONTRACT_APPROVAL_MISMATCH:approval_id`)를 FAIL_CLOSED.
   - `payload_pins_match_contract`: 감사 요청·결과·반론·재검토 메시지 페이로드에 실린 핀·사건·정책 참조가 승인 계약과 다르면 `PAYLOAD_PIN_MISMATCH:*`로 거부.
   - `budget_guard.preflight(contract, account_state, manifest=…)`: 사전검사 단계에서 6개 핀 형식과 정책 해시(`isolation.BASELINE_MATRIX_SHA256`)를 확인하고, 매니페스트가 주어지면 `verify_contract_pin_binding`으로 승인 대상과 대조한다. `BudgetGuard.run_preflight`는 통과한 매니페스트 해시를 보관한다.

2. **전달 전 순서 강제 (`src/synthetic_roundtrip.py::_authorized_step`)** — 각 승인 메시지는 다음 순서를 통과해야만 공개된다.
   ```text
   업무 단계-메시지 종류 유효성 확인(validate_task_message_authority)
     → 페이로드 핀-계약 대조(payload_pins_match_contract)
     → 업무 단계 시작(start_task: 승인·한도·단말 잠금)
     → 호출 시작 판정(begin_invocation: 사전검사·계약 불변·승인 소비·유효 창·잔여량)
     → 실행 중 요청 수 사전 강제(begin_metered_request)
     → 승인된 메시지 전달(TransmissionGate.transmit + 수신 확인)
     → 실행 결과·사용량 기록(end_invocation) → end_task
   ```
   어느 단계든 실패하면 그 자리에서 중단하고 메시지는 0건 공개된다. 이전에 호출 검증 실패를 trace에만 적고 다음 단계로 진행하던 경로를 제거했다.

3. **확정 기록 성공 후 공개 (`src/synthetic_roundtrip.py`)**
   - 최초 결과: 전달 메시지를 후보 체인(`msgs + [msg3]`, 아직 메일박스 미기록)으로 만들어 `record_finalized_result`(확정 `final.json` + `FIRST_RECORD` 증거)를 먼저 성공시킨 뒤, `TransmissionGate`로 메일박스에 공개한다. 기록·증거 실패 시 메일박스에는 `MSG-RT-0003`이 존재하지 않는다.
   - 재검토 결과: 후보 체인으로 재작성 시도가 `FINALIZED_RECORD_OVERWRITE_DENIED`로 거부됨을 확인하고, `verify_final` 통과 후 `REREVIEW_RECORD` 증거를 먼저 영속한 뒤에만 `MSG-RT-0006`을 공개한다. 증거 실패 시 재검토 전달은 공개되지 않는다.

4. **단일 전송 경계·수신 확인 (`src/transmission_guard.py`)**
   - `TransmissionGate.transmit`는 정책·채널·허용목적지·내용 검사 중 하나라도 실패하면 sender를 호출하지 않는다(`transmission_state: NOT_SENT_BLOCKED`).
   - 송신 후 `sent_bytes`가 검증 바이트와 다르면 `SENT_CONTENT_MISMATCH`.
   - **수신 확인(`received_sha256`)이 없거나 비면 `RECEIPT_CONFIRMATION_MISSING`으로 전달 완료를 거부**하고 `transmission_state: SENT_RECEIPT_MISSING`, `delivery_confirmed: false`를 남긴다. 불일치는 `RECEIVED_CONTENT_MISMATCH`(`SENT_RECEIPT_MISMATCH`).
   - 송신 호출 예외는 `SENDER_ERROR` + `transmission_state: SEND_OUTCOME_UNCERTAIN`으로 사전 차단과 구분한다. 수신 해시까지 일치할 때만 `SENT_CONFIRMED`/`delivery_confirmed: true`로 PASS한다.
   - 합성 `_MailboxTransport`는 메일박스에 기록 후 **디스크에서 해당 메시지 줄을 재독한 SHA-256**을 수신 확인으로 반환한다. 정상 왕복 6회 공개 전부가 `SENT_CONFIRMED`다(trace `transmission_checks`). 외부 네트워크 호출은 0회(`external_transmission_count: 0`, `network_calls: 0`)다.

### 2.2 표적 반례

| 번호 | 시험 | 판정 |
|---|---|---|
| T01 | 계약 핀(입력 핀·매니페스트·지시문·정책) 불일치 → 전달·실행 거부, 메시지 0·승인 미소비 | PASS |
| T02 | 승인되지 않은 업무 단계 → 소비 가능한 요청 0 | PASS |
| T03 | 첫 호출 시작 판정 실패 → 후속 감사 진행 금지(메시지 0), 두 번째 호출 예산 소진 시 반론 공개 0 | PASS |
| T04 | 최초 기록 실패 → 확정 결과 공개 0(메시지 2건에서 정지) | PASS |
| T05 | 재검토 증거 기록 실패 → 재검토 확정 공개 0(메시지 5건에서 정지) | PASS |
| T06 | 수신 확인 유실·응답 유실·사전 차단 상태 구분, `SENT_CONFIRMED`만 전달 완료 | PASS |

---

## 3. `R1-F02` — 실행 중 계량과 종료 후 계량의 단일 정산·중단 경계

- `BudgetGuard`는 호출 시작 시 `inflight_observation`(관측 요청 수·출력 바이트·호출 횟수)을 만든다. `begin_metered_request`·`write_output`은 장부에 반영하면서 같은 관측량을 누적한다.
- `end_invocation`은 관측량과 최종 보고량을 대조한다.
  - 관측 호출이 없으면(기존 경로) 보고값을 그대로 1회 반영한다.
  - 관측값 == 보고값이면 추가 가산 0 — 동일 사용량을 두 번 더하지 않는다.
  - 불일치하면 `METERING_RECONCILIATION_MISMATCH:{metered_requests|output_bytes}`와 `USAGE_RECONCILIATION_UNCERTAIN`을 남기고, **보수적 최대값**을 유지한다. 관측량을 낮추거나 삭제하지 않으며, 상한 초과 시 `STOPPED`, 상한 내 불일치는 `INCOMPLETE`로 보존한다.
  - 정산 기록은 `ledger.invocations[].reconciliation`과 상태 파일(`reconciliation`)에 남는다.
- `STOPPED`·`INCOMPLETE`·`INCIDENT_BLOCKED` 및 결과 잠금(`outcome_locked`) 이후에는 진행 중인 호출의 `begin_metered_request`·`write_output`도 `TERMINAL_STATE_LOCKOUT:<state>`/`OUTCOME_LOCKOUT:<status>`로 거부한다. `end_invocation`은 기존 사용량 정산만 `USAGE_SETTLED_ONLY`와 함께 보존하고 정상 PASS를 반환하지 않는다.
- 정상 왕복 trace: 3개 호출 모두 `observed metered_requests=1 == reported=1`, `applied_delta.metered_requests=0`, 최종 `ledger.metered_requests=3`, `business_total_usage=30,000`.

| 번호 | 시험 | 판정 |
|---|---|---|
| T07 | 실행 중 계량(요청 1·출력 2,000B)과 종료 정산 → 장부 1회 반영(2/4,000 아님) | PASS |
| T08 | 관측<보고·관측>보고·출력 불일치 → 보수적 최대값 유지, 불확실성 보존 | PASS |
| T09 | 하드 시간 종료·승인 만료 후 진행 중 호출 → 후속 요청·출력 거부, 사용량 정산만 보존 | PASS |

---

## 4. `R1-F03` — 영속 기록 장애 처리·증거 완전성·별도 OS 프로세스 복구

### 4.1 구현

- **`_persist_case` 예외 무시 제거 (`src/budget_guard.py`)**: 상태 저장 예외·FAIL_CLOSED 반환을 `STATE_PERSISTENCE_FAILED`로 호출자에게 돌려주고 상태를 `INCOMPLETE`로 보존한다. `start_case`·`start_task`·`end_task`·`begin_invocation`·`begin_metered_request`·`write_output`·`tick_time`·`end_invocation`·`apply_case_outcome` 모두 저장 실패 시 FAIL_CLOSED이며, `begin_invocation`은 진입하지 않은 호출로 되돌린다. `end_invocation`은 저장 실패 시에도 사용량을 장부에 보존하되 PASS를 반환하지 않는다. `OutcomeTracker.apply`도 상태 저장 실패 시 `state_persisted: false`·`STATE_PERSISTENCE_FAILED` 조건·`INCOMPLETE`로 격상한다.
- **저장소 완전성 (`src/store.py`)**: `_atomic_create`·`append_evidence`·`write_state`가 전체 바이트 쓰기 확인·파일 fsync·디렉터리 fsync 실패를 `PersistenceError`/FAIL_CLOSED(`EVIDENCE_PARTIAL_WRITE`·`EVIDENCE_FSYNC_FAILED`·`EVIDENCE_DIR_SYNC_FAILED`·`STATE_PARTIAL_WRITE`·`STATE_WRITE_FAILED`·`STATE_DIR_SYNC_FAILED`·`FINAL_RECORD_PERSISTENCE_FAILED`·`APPROVAL_PERSISTENCE_FAILED`)로 처리한다. `_fsync_dir`는 오류를 더 이상 삼키지 않는다.
- **상태 읽기 구분**: `read_state_ex`가 `MISSING`/`CORRUPT`/`READ_ERROR`/`OK`를 반환한다.
- **증거 완전성·사건 일치**: `verify_evidence(case_id, expected_events=…, require_exists=…)`는 체인·순번·해시에 더해 `EVIDENCE_CASE_MISMATCH`, 원장 미존재(`EVIDENCE_LEDGER_MISSING`), 읽기 실패(`EVIDENCE_READ_ERROR`), 기대 이벤트 누락(`EVIDENCE_EXPECTED_EVENT_MISSING:*`, 특히 마지막 `REREVIEW_RECORD`)을 검사한다. `verify_final`은 `FIRST_RECORD_EVIDENCE_MISSING`, `EVIDENCE_WITHOUT_FINAL_RECORD`, `INCOMPLETE_COMMIT_STATE`를 구분한다.
- **`recover_case`**: 메시지로부터 기대 증거 이벤트를 도출해 검증하고 `recovery_complete`·`recovery_reasons`·`evidence_head_sha256`·`state_status`·`outcome_locked`·`additional_execution_allowed`·`rejected_metering`·`reconciliation`을 반환한다.
- **거부 계량 영속·복원**: `rejected_metering`과 `reconciliation`을 상태 파일에 저장하고, `BudgetGuard.recover(contract, store, case_id)`·`process_runner.py recover_state`가 별도 OS 프로세스에서 사건 ID만으로 복원한다.
- **별도 OS 프로세스 복구 (`src/process_runner.py`)**: 프로세스 A `roundtrip`이 왕복을 마치고 종료하면, 프로세스 B `recover`가 사건 ID와 저장소 경로만으로 요청·결과·반론·재검토·미해결 2건·사용량·승인 소비·결과 잠금을 복원한다. 이어 B에서 승인 재소비(`APPROVAL_ALREADY_CONSUMED`), 확정 기록 재작성(`FINALIZED_RECORD_OVERWRITE_DENIED`), 결과 잠금 상태의 추가 호출(`OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED`)이 실제 거부된다. 증빙: `logs/process-recovery-trace.json`(프로세스 A/B PID 상이, `fresh_process: true`, `recovery_complete: true`).

### 4.2 표적 반례

| 번호 | 시험 | 판정 |
|---|---|---|
| T10 | 상태 기록 FAIL_CLOSED·예외(디스크 부족 모의) → 신규 실행·정상 완료 차단 | PASS |
| T11 | 확정 결과만/최초 증거만 존재하는 부분 기록 → 불완전 판정·재작성 거부, 증거 사건 불일치 거부, 상태 읽기 3상태 구분 | PASS |
| T12 | 재검토 후 마지막 증거 누락 → `recovery_complete: false` | PASS |
| T13 | 별도 OS 프로세스에서 거부 계량 복구 → 원래 거부 기록(`INV-1`, `USAGE_FIELD_INVALID:output_tokens`) 확인 | PASS |
| `B11-P01`/`R11P01` | 프로세스 A 왕복 종료 → 프로세스 B 사건 ID만으로 복구, 승인 재소비·재작성·재개 거부 | PASS |

---

## 5. `R1-F04` — 사고 우선·최종 인수 사건 결속·실행 가드 결과 잠금

- **사고 우선 (`classify_outcome`)**: `started is None`이고 사고 신호가 하나라도 있으면 상태를 `INCIDENT_BLOCKED`로 반환하고 `EXECUTION_START_UNCERTAIN`·`INCOMPLETE`·`INCIDENT_PRIORITY`·사고 조건을 `preserved_conditions`에 함께 보존한다. 사고 신호가 없으면 기존처럼 `INCOMPLETE`+`execution_start_uncertain`이다. 사고와 불확실성 중 하나만 선택하지 않는다.
- **사건 결속 인수 (`transition_case_state`)**: `PILOT_ACCEPTED` 전이는 `case_id` 필수(`CASE_ID_REQUIRED_FOR_ACCEPTANCE`), 독립 심사·HK 결정 모두 사건 ID 누락 금지·대상 사건 일치(`REVIEW_CASE_ID_MISSING`·`REVIEW_CASE_MISMATCH`·`HK_DECISION_CASE_ID_MISSING`·`HK_DECISION_CASE_MISMATCH`). HK 결정은 `origin=HK_DIRECT` 자기 표기에 더해 `decision_source=HK_DIRECT_AUTHORITY`·`authority_proof_ref`·`decision_valid=true`를 별도 확인한다(`HK_DECISION_SOURCE_UNVERIFIED`·`HK_AUTHORITY_PROOF_MISSING`·`HK_DECISION_VALIDITY_UNCONFIRMED`). `target_record_sha256`·`target_evidence_head_sha256`가 주어지면 독립 심사·HK 결정의 참조 해시가 인수 대상 확정 결과·증거와 일치해야 한다(`REVIEW_RECORD_REFERENCE_MISSING`·`REVIEW_RECORD_MISMATCH`·`REVIEW_EVIDENCE_*`·`HK_DECISION_RECORD_*`). 기존 사고·중단·불확실 조건이나 종료 가드 상태에서의 인수는 거부한다(`ACCEPTANCE_FROM_TERMINAL_CONDITION_FORBIDDEN:*`, `ACCEPTANCE_FROM_TERMINAL_GUARD_STATE:*`).
- **결과 잠금 (`BudgetGuard.apply_case_outcome`)**: 자동 분류가 `COMPLETED_REVIEW_REQUIRED`(또는 종료·인수 상태)를 기록하면 `outcome_locked=true`·`case_outcome_status`를 상태 파일에 영속한다. 기존 실행 가드는 `guard_state: ACTIVE` 값을 유지하되 추가 호출·업무 단계를 `OUTCOME_LOCKOUT:<status>`로 거부한다. 정상 왕복 trace의 `OUTCOME_CLASSIFIED` 단계에 `additional_execution_allowed: false`, `post_outcome_invocation_denied: true`, `post_outcome_reason_codes`를 명시하며, `recover_case`·`BudgetGuard.recover` 후에도 잠금이 유지된다. 같은 승인을 다시 쓰려면 새 승인·새 사건이 필요하다.

| 번호 | 시험 | 판정 |
|---|---|---|
| T14 | 시작 불명확 + 사고 신호(4종) → `INCIDENT_BLOCKED` + 시작 불확실성·불완전 조건 보존 | PASS |
| T15 | 사건 ID 누락·불일치·증명 누락 HK 결정·증거 불일치·종료 조건 인수 거부, 실제 확정 해시 결속 인수 PASS | PASS |
| T16 | 정상 종료 후 기존 실행 권한 재사용 거부(`OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED`), 재시작 복구 후 유지 | PASS |

---

## 6. 통합 trace·로그 산출물

| 파일 | 내용 |
|---|---|
| `logs/roundtrip-trace.json` | 정상 합성 무중계 왕복(6개 메시지, 6회 `SENT_CONFIRMED`, 계약 핀 결속, 계량 정산 일치, 결과 잠금) |
| `logs/recovery-trace.json` | 같은 프로세스의 새 객체에서 사건 ID만으로 복구(정상 경로) |
| `logs/failure-traces.json` | 실패·부분 기록 trace 요약(T01·T02·T03·T03b·T04·T05·T11·T12) — 메시지 공개 0/2/5건, 부분 기록 복구 거절 |
| `logs/process-recovery-trace.json` | **별도 OS 프로세스** A(왕복)→B(복구) PID·복원 내용·금지 행위 거부 결과 |
| `logs/run-20270101T201500.log` · `logs/test-results.json` | 337건 실행 로그·기계 판독 결과(`SYNTHETIC_PASS`) |

---

## 7. 합성 vs 실환경 — 검증한 것과 검증하지 못한 것

| 구분 | 상태 |
|---|---|
| `R1-F01~F04`·`ER-N01~N05`·`B-03`·`B-10`·`B-11`·`B-12` 구현·표적 반례·회귀(합성) | **검증(SYNTHETIC_PASS, 337건)** |
| 별도 OS 프로세스 복구(오프라인 파일 저장소) | **검증(합성, 프로세스 PID 상이·메모리 미공유)** |
| 패키지 민감정보 스캔 | **`PASS_0_HITS`** (공개 메타데이터·코드 한정) |
| 실제 OS 계정 분리·`/tmp` 유효 쓰기 차단·`codex-watch` 격리 강제 | **미검증 — `UNVERIFIED_OPERATIONAL_BOUNDARY`** |
| `codex-cli 0.178.0` 실제 유효 분석·텔레메트리 설정, 실제 egress 차단 | **미검증 — `UNVERIFIED` / `NOT_DEPLOYED`** |
| ChatGPT Business 잔여량·추가 과금 차단·실제 청구액·사용량 단위 등가성 | **미검증 — `BUSINESS_REMAINING_USAGE = UNVERIFIED` / `actual_billing_microusd = null`** |
| 실제 계정에 대한 시간·출력·요청 수 강제·실제 프로세스 강제 종료 | 오프라인 합성 시계·합성 수신자 기준만 검증, 실계정 **`UNVERIFIED`** |
| 독립 증거 저장소(OS 수준 분리) | 오프라인 파일 저장소만 검증, **`NOT_VERIFIED`** |
| 실제 감사 입력(1,440파일·712MB DB) 민감정보 스캔 | **미검증 — `UNVERIFIED`** |
| 실제 FIELD-PILOT 실행·외부 AI 감사·CORE-01~05·실제 제품 663건 | **미수행 — `EXECUTION: BLOCKED`, `CORE_VERIFIED = 0/5`** |

**남은 미확인·후속 승인 대상:** 실제 Pickle App 완화 결정(`HK-E02-B`, A안 권고·미승인), 실행 상한 4종 HK 확정(`null` 유지), 실제 Business 계정 잔여량·추가 과금 차단 실측, 실제 OS/계정 격리 강제, 실제 egress 차단 계층, 실제 감사 입력 민감정보 스캔, `PRE-A` 28개·`PRE-B`·`HK-D7`·비공개 대조군·실제 제품 663건 실행. 이 패키지는 설정 변경·실행 승인을 요청하지 않는다.

---

## 8. `ER-M01`·`ER-M02`·`R1-M01~M03` 정합

- **ER-M01**: `run_all.py`가 시험 시작 전에 실행 로그 파일을 먼저 생성하며, 이 보고서는 실제 파일명 **`logs/run-20270101T201500.log`**을 기재한다. `tests/test_docs_consistency.py`가 `logs/`의 단일 `run-*.log`와 보고서·`test-results.json`의 파일명을 기계 대조한다.
- **ER-M02**: 로컬 작성 당시 게시 상태(`rhk103/DART-` push 보류 = 로컬 완성 패키지만 생성)와 이후 커밋 게시 상태를 구분한다. 이번 패키지는 **`rhk103/DART-` push 보류**이며 게시 수행자·시각은 기록하지 않는다(추정 금지).
- **R1-M01**: 결과 시각(`logs/test-results.json`의 `executed_at_kst`)과 로그 파일명 시각(`IAAS_RUN_STAMP`)을 구분한다.
- **R1-M02**: `logs/recovery-trace.json`(새 객체 복구)과 `logs/process-recovery-trace.json`(별도 OS 프로세스 복구)을 용어·증빙에서 분리했다.
- **R1-M03**: `06-HK-DECISION-CARD-R1.1.md` §4에서 제한 FIELD-PILOT 승인과 정식 `PRE-A`·`HK-D7`·제품 663건 게이트의 관계를 분리 서술했다(정식 게이트 삭제·완화 없음).

---

## 9. 산출물·검증

- 산출물 경로: `downloads/iaas-core-field-pilot-01-exec-ready-r1-1-20270101/` (**로컬 완성 패키지, `rhk103/DART-` push 보류**)
- HK 결정 카드: `06-HK-DECISION-CARD-R1.1.md`(R1.1 갱신판, DRAFT) · `06-HK-DECISION-CARD-R1.md`(이전 R1 카드 원본 무수정 보존)
- `05-SENSITIVE-SCAN.json`: **`PASS_0_HITS`**, `total_hits: 0`, 패턴 20종 = `pattern_boolean_check` 불리언 키 20개 1:1
- `SHA256SUMS.txt`: 자기 제외 전 항목 `sha256sum -c` **OK**
- 이전 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-20270101/` **원본 무수정 유지**
- 외부 효과: 신규 외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 정지/재시작/수정 0 · GitHub 쓰기·App 변경·워크플로 실행 0 · 비용 발생 0
