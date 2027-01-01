# 01 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1` 잔여 구현 수정·회귀시험 검토 요청

- 회신 대상: Astra **Handover v14.37** (「ASTRA 독립 기술검토 보고서 — IAAS EXEC-READY-01-R1」, 기준 시각 2027-01-01 19:41:52 KST · `iaas-interop/inbox/IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1/reply-raw.txt` 83,979 B / 1,974줄 · sha256 `1d0a8a07af97631ef2d770f6c955e7b0abce19be3a884fb7c239425088123ace`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1` · 권고 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상위 기준: 부모 커밋 `284b154f0f3e409ed435fd25b1c8e320b60b2176` (EXEC-READY-01-R1 제출 커밋 = v14.37 검토 커밋) · 기존 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-20270101/` **원본 무수정 유지**(사본에서만 확장)
- 상태: **OFFLINE_IMPLEMENTATION_AND_SYNTHETIC_TESTS_ONLY · `SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `approval_consumed: false` · `dg3_authorized: false` · `dg4~dg6: false` · `ab20_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `PRE_B: NOT_RUN` · `HK_D7: NOT_ISSUED` · `REAL_663: NOT_RUN` · `EXECUTION: BLOCKED` · `additional_charge_ceiling_microusd = 0` · `actual_billing_microusd = null` · 신규 외부 AI 감사 호출 0회 · 운영 VM 변경 0회 · `codex-watch.service` 변경 0회 · GitHub 쓰기·App 변경·워크플로 실행 0회 · **`rhk103/DART-` push 보류(로컬 완성 패키지만 생성 — `D-03 Track D-DELTA2` 병행 중 충돌 방지)**

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 Handover v14.37 §15·§18 `next_recommended_work.required_work`에 따라 **`R1-F01`~`R1-F04` 잔여 구현 수정 4개 묶음 + 기존 313/313 회귀 기준선 보존 + 표적 안전 반례(T01~T16) + 통합 정상/실패 trace + 별도 OS 프로세스 복구 실증 + 영향받은 HK 결정 카드 항목만 갱신(`06-HK-DECISION-CARD-R1.1.md`)**을 단일 오프라인 묶음으로 완성한 결과의 기술 검토를 요청한다. 추가 설계 전용 라운드·승인 발급·실제 감사 실행·VM 권한 변경·비용 발생·제품 663건 실행을 요청하지 않는다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | R1.1 케이스 매니페스트(`parent_iaas_commit: 284b154f…`, `d03_mixed: false`, `approval_issued: false`, `R1-F01~04` 상태, `inherited_regression: 313`, 파일 해시·경계 플래그) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-REPORT.md` | `R1-F01~04` 구현·표적 반례 T01~T16, 통합 정상/실패 trace, 별도 OS 프로세스 복구, 합성 vs 실환경 한계, ER-M01·ER-M02 정합 |
| `03-HK-E02-B-APP-PERMISSIONS.json` / `.md` | TRACK A `HK-E02-B` Pickle App 실제 설치 권한 관측 증빙(이전 패키지에서 승계, 원본 스크린샷 미포함) |
| `04-R2-MINOR-CORRECTIONS.md` | `R2-M01~M03` MINOR 교정 문안(이전 패키지에서 승계) |
| `06-HK-DECISION-CARD-R1.md` | 이전 R1 결정 카드 **원본 무수정 보존**(회귀 기준선) |
| `06-HK-DECISION-CARD-R1.1.md` | **R1.1 영향 필드만 갱신한 HK 결정 카드** — `R1-F01~04` 해소, `R1-M01~M03` 정리, v14.37 기준 |
| `src/` | `input_pin.py`(B-03·계약 핀 결속) · `budget_guard.py`(ER-N03~N05·R1-F02·R1-F04) · `store.py`(ER-N01·B-11·R1-F03 영속 저장) · `transmission_guard.py`(ER-N02·R1-F01 수신 확인) · `synthetic_roundtrip.py`(B-10·B-11·R1-F01 순서) · `process_runner.py`(별도 OS 프로세스 복구 CLI) · `isolation.py` · `sensitive_scan.py` · `package_builder.py` · `common.py` |
| `tests/` | 기존 313건 회귀 기준선(문서 정합 6건은 R1.1 식별자로 기대값 갱신) + 신규 표적 안전 반례(T01~T16) + 별도 프로세스 복구 + R1.1 문서 정합. 실행기 `run_all.py` |
| `logs/` | 실제 실행 로그(`run-*.log`, `test-results.json`), 정상 왕복 trace(`roundtrip-trace.json`), 새 객체 복구 trace(`recovery-trace.json`), 실패·부분 기록 trace(`failure-traces.json`), 별도 OS 프로세스 복구 trace(`process-recovery-trace.json`) |

기존 기준선 항목은 `ER-N01` · `ER-N02` · `ER-N03` · `ER-N04` · `ER-N05` · `B-03` · `B-10` · `B-11` · `B-12`이며, R1.1 보완 항목은 `R1-F01` · `R1-F02` · `R1-F03` · `R1-F04`이다.
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** (패턴 20종 = `pattern_boolean_check` 불리언 키 20개, 1:1 일치) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 (`sha256sum -c` 전건 OK) |

---

## 2. 검토·판정을 요청하는 항목

1. **`R1-F01` — 승인·입력 핀·실행 통제와 실제 메시지 전달 순서 (`src/input_pin.py`, `src/budget_guard.py`, `src/transmission_guard.py`, `src/synthetic_roundtrip.py`, `tests/test_r1_1_remediation.py`)**
   - 승인 계약에 `case_id`·`approval_id`·`input_pin_sha256`·`input_manifest_sha256`·`instruction_sha256`·`policy_sha256`을 결속(`bind_contract_pins`)하고, `preflight`(매니페스트 대조 포함)부터 감사 요청·결과·증거 기록까지 같은 승인 기준으로 대조합니다. 핀 필드 누락·형식 오류·매니페스트/정책 불일치는 `CONTRACT_PIN_MISSING`·`CONTRACT_PIN_MISMATCH`·`CONTRACT_POLICY_MISMATCH`로 `FAIL_CLOSED`입니다(T01).
   - 왕복의 각 메시지는 **업무 단계 유효성 확인 → 승인·계약·입력·시간·잔여량 확인(호출 시작 판정 `begin_invocation`) → 실행 중 요청 수 사전 강제 → 승인된 메시지 전달(단일 전송 경계 `TransmissionGate`) → 실행 결과·사용량 기록(`end_invocation`)** 순서를 통과해야만 공개됩니다. 업무 단계·메시지 종류 불일치는 소비 가능한 요청 0건입니다(T02). 호출 시작 판정 실패 시 trace만 남기고 진행하는 경로를 제거해 후속 메시지·감사가 0건입니다(T03).
   - 최초 확정 기록(`final.json`+`FIRST_RECORD`)과 재검토 증거(`REREVIEW_RECORD`)가 **영속 성공한 뒤에만** `RECORDED` 전달 메시지를 메일박스에 공개합니다. 기록·증거 실패 시 전달 메시지 공개 0건입니다(T04·T05).
   - 전송 경계는 수신 확인(`received_sha256`)이 없거나 비면 `RECEIPT_CONFIRMATION_MISSING`으로 전달 완료를 거부하고, `transmission_state`로 미송신 차단(`NOT_SENT_BLOCKED`)·수신 확인 누락(`SENT_RECEIPT_MISSING`)·송신 후 응답 유실(`SEND_OUTCOME_UNCERTAIN`)·수신 일치(`SENT_CONFIRMED`)를 구분합니다(T06). 합성 메일박스 전송은 디스크 재독 해시를 수신 확인으로 사용합니다.

2. **`R1-F02` — 실행 중·종료 후 계량 단일 정산과 중단 경계 (`src/budget_guard.py`, `tests/test_r1_1_remediation.py`)**
   - `begin_metered_request`·`write_output`이 실행 중 관측량(장부 반영)을 기록하고, `end_invocation`은 같은 호출의 관측량과 최종 보고량을 대조해 **일치하면 추가 가산 0(1회 반영)**, 불일치하면 임의로 낮추지 않고 보수적 최대값을 유지하며 `METERING_RECONCILIATION_MISMATCH:*`·`USAGE_RECONCILIATION_UNCERTAIN`·`INCOMPLETE`로 불확실성을 보존합니다(T07·T08). 이미 소모한 관측량은 취소·삭제하지 않습니다.
   - `STOPPED`·`INCOMPLETE`·`INCIDENT_BLOCKED`(및 결과 잠금) 이후에는 진행 중인 호출의 `begin_metered_request`·`write_output`도 `TERMINAL_STATE_LOCKOUT:<state>`로 거부합니다. 이미 발생한 사용량 정산은 `USAGE_SETTLED_ONLY`와 함께 보존하되 정상 완료로 반환하지 않습니다(T09). 합성 시계에 의한 상태 변경을 실제 강제 프로세스 종료로 승격하지 않습니다(`UNVERIFIED` 유지).

3. **`R1-F03` — 영속 기록 장애 처리·증거 완전성·거부 계량 영속·별도 OS 프로세스 복구 (`src/store.py`, `src/budget_guard.py`, `src/synthetic_roundtrip.py`, `src/process_runner.py`, `tests/test_r1_1_remediation.py`, `tests/test_r1_1_process_recovery.py`)**
   - `BudgetGuard._persist_case`의 예외 무시 제거 — 상태 기록 실패를 호출자에게 `STATE_PERSISTENCE_FAILED`로 반환하고 신규 실행·정상 완료를 차단합니다. `store.py`는 전체 바이트 쓰기·파일 fsync·디렉터리 fsync 실패를 `PersistenceError`/FAIL_CLOSED로 처리하며, 상태 읽기는 `MISSING`/`CORRUPT`/`READ_ERROR`/`OK`를 구분합니다(T10·T11).
   - `verify_final`·`verify_evidence`가 최초 결과만 있고 최초 증거 없음(`FIRST_RECORD_EVIDENCE_MISSING`), 최초 증거만 있고 확정 파일 없음(`EVIDENCE_WITHOUT_FINAL_RECORD`), 사건과 다른 증거(`EVIDENCE_CASE_MISMATCH`), 기대 이벤트 누락(마지막 `REREVIEW_RECORD` 누락 포함)을 탐지하고, 재검토 후 마지막 증거 누락 시 `recovery_complete=false`로 복구 완료를 금지합니다(T11·T12).
   - 거부된 계량 기록(`rejected_metering`)과 정산 내역을 상태 파일에 영속하고, `BudgetGuard.recover`·`process_runner.py recover_state`가 **별도 OS 프로세스**에서 사건 ID만으로 원래 거부 기록을 복원합니다(T13, `B11-N15` 보강).
   - 프로세스 A가 합성 왕복을 수행·종료한 뒤, 메모리를 공유하지 않는 프로세스 B가 사건 ID와 저장소 경로만으로 요청·결과·반론·재검토·미해결·사용량·승인 소비·결과 잠금을 복원하고, 승인 재소비(`APPROVAL_ALREADY_CONSUMED`)·확정 기록 재작성(`FINALIZED_RECORD_OVERWRITE_DENIED`)·기존 실행 재개(`OUTCOME_LOCKOUT`)를 거부합니다(`logs/process-recovery-trace.json`).

4. **`R1-F04` — 사고 우선·사건 결속 인수·실행 가드 결과 잠금 (`src/budget_guard.py`, `src/synthetic_roundtrip.py`, `tests/test_r1_1_remediation.py`)**
   - 실행 시작이 불명확(`started` 누락)해도 사고 신호가 있으면 `INCIDENT_BLOCKED`를 최상위로 반환하고 `EXECUTION_START_UNCERTAIN`·`INCOMPLETE`·사고 조건을 함께 보존합니다(T14).
   - `PILOT_ACCEPTED` 전이는 사건 ID 필수이며, 독립 심사·HK 결정 모두 비어 있지 않은 동일 사건 ID가 필요합니다. HK 결정은 `origin: HK_DIRECT` 자기 표기에 더해 별도 출처(`decision_source: HK_DIRECT_AUTHORITY`)·증명 참조(`authority_proof_ref`)·유효성(`decision_valid: true`)을 확인합니다. 독립 심사가 참조한 확정 결과 해시·증거 머리 해시와 인수 대상이 일치해야 하며, 기존 사고·중단·불확실 조건 또는 종료 가드 상태에서의 인수 전이는 거부합니다(T15).
   - 정상 종료(`COMPLETED_REVIEW_REQUIRED`) 시 실행 가드에 `outcome_locked`·`case_outcome_status`를 영속해 같은 승인으로 추가 호출을 `OUTCOME_LOCKOUT:COMPLETED_REVIEW_REQUIRED`로 차단합니다. `guard_state=ACTIVE` 값은 유지하되 추가 실행 가능 여부를 trace(`additional_execution_allowed: false`, `post_outcome_invocation_denied: true`)에 명시하며, 재시작 복구 후에도 유지됩니다(T16).

5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(패턴 20종 = 불변 키 20개 1:1 일치), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK. **스캔 범위는 이 공개 메타데이터·코드 패키지에 한정**되며 실제 감사 입력(1,440파일·712MB DB 사본)의 민감정보 검증 완료를 의미하지 않습니다(`REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED`).

6. **비차단 MINOR 정리(별도 처리)** — `R1-M01`: 실행 결과 시각과 로그 파일명 시각을 구분 기재. `R1-M02`: 새 객체 복구와 새 프로세스 복구 용어를 구분(이번 제출은 별도 OS 프로세스 복구를 실제 증빙). `R1-M03`: 제한 FIELD-PILOT 승인과 정식 `PRE-A`·`HK-D7`·제품 663건 승인 관계를 카드에서 분리 서술(정식 게이트 삭제·완화 없음).

7. **회귀 기준선·경계 유지** — 기존 313건 회귀 기준선을 전건 보존·통과(문서 정합 6건은 R1.1 패키지 식별자·로그 파일명에 맞춰 기대값만 갱신, `B11-N15`는 요구대로 새 객체 복원 검증을 추가 보강)하고 신규 표적 시험을 추가했습니다. `logs/failure-traces.json`·`logs/process-recovery-trace.json`·`logs/roundtrip-trace.json`·`logs/recovery-trace.json`을 제출합니다. 신규 외부 AI 감사 호출·운영 VM 변경·`codex-watch.service` 변경·GitHub 쓰기·App 변경·워크플로 실행·비용 발생은 0회이며, `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `IN_4_VERIFIED = false` · `EXECUTION = BLOCKED`를 유지합니다.

---

## 3. 경계 상태 (요약)

```text
iaas_only = true
d03_mixed = false

approval_issued = false
approval_consumed = false
dg3_authorized = false
dg4_authorized = false
dg5_authorized = false
dg6_authorized = false
ab20_authorized = false
field_pilot_authorized = false
in_4_verified = false

R1_F01 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R1_F02 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R1_F03 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R1_F04 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
ER_N01..ER_N05 = REMEDIATED_OFFLINE_SYNTHETIC_PASS (R1 기준선 승계 + R1.1 보완)
B_03 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (승인 계약 핀 결속 보완)
B_10 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (HK relay 0, network 0)
B_11 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (별도 OS 프로세스 복구 실증 포함)
B_12 = UPDATED (06-HK-DECISION-CARD-R1.1.md, DRAFT)

PILOT_EXECUTION_READY = false
FIELD_PILOT_ACCEPTED = false

PRE_A = NOT_RUN
PRE_A_SATISFIED = 0/28
PRE_B = NOT_RUN
HK_D7 = NOT_ISSUED
REAL_663 = NOT_RUN
EXECUTION = BLOCKED

BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
actual_billing_microusd = null
additional_charge_ceiling_microusd = 0

new_external_audit_calls = 0
codex_watch_service_changes = 0
vm_changes = 0
github_changes = 0
workflow_dispatch = 0
dart_repo_push = NOT_PERFORMED_LOCAL_PACKAGE_ONLY
```

---

## 4. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1`, `approval_issued: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `R1-F01`~`R1-F04` 각각의 해소 판정, 기존 313건 회귀 + 신규 표적 반례 집계, 통합 정상/실패 trace·별도 프로세스 복구 증빙, 합성 vs 실환경 미검증 경계, `PASS_0_HITS`, 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·App 완화 적용·승인 소비·비용 확정·저장소 게시는 이 요청 범위가 아닙니다.
