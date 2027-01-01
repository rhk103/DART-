# 01 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` 오프라인 구현 보완·통합시험 검토 요청 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`)

- 회신 대상: Astra **Handover v14.36** (「ASTRA 독립 기술검토 보고서 — IAAS CORE FIELD PILOT EXEC-READY-01 정적 심사」, 기준 시각 2027-01-01 19:01:37 KST · 원문 79,778 B / 1,900줄 · sha256 `b0df35530abf47ca57b882b03ae60bb022b5d64aeeeac8e934fc914e7752cdb6`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` · 권고 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상위 기준: 부모 커밋 `e46fa5e0edc75a9d3cb5f683ff5c09962e625c9c` (EXEC-READY-01 제출 커밋 = v14.36 검토 커밋) · 기존 제출본 `iaas-core-field-pilot-01-exec-ready-20270101/` **원본 무수정 유지**
- 상태: **OFFLINE_IMPLEMENTATION_AND_SYNTHETIC_TESTS_ONLY · `SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `dg3_authorized: false` · `dg4~dg6: false` · `ab20_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `PRE_B: NOT_RUN` · `HK_D7: NOT_ISSUED` · `REAL_663: NOT_RUN` · `EXECUTION: BLOCKED` · `additional_charge_ceiling_microusd = 0` · `actual_billing_microusd = null` · 신규 외부 AI 감사 호출 0회 · `codex-watch.service` 정지/재시작/수정 0회 · 운영 VM 변경 0회 · GitHub 쓰기·App 변경·워크플로 실행 0회 · **`rhk103/DART-` push 금지(로컬 완성 패키지만 생성 — `D-03 Track D-DELTA2` 병행 중 충돌 방지)**

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 v14.36 §13·§15·§18 `next_recommended_work.required_work`에 따라 **`ER-N01`~`ER-N05` 구현 보완 + `B-03`(입력·지시문 핀) + `B-10`(합성 무중계 왕복) + `B-11`(중단·재시작·동시성·복구) + `B-12`(HK 최종 결정 카드 갱신)**을 단일 묶음으로 완성한 오프라인 결과의 기술 검토를 요청한다. 추가 설계 전용 라운드·승인 발급·실제 감사 실행·VM 권한 변경·비용 발생·제품 663건 실행을 요청하지 않는다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트(`parent_iaas_commit: e46fa5e0…`, `d03_mixed: false`, `approval_issued: false`, 항목별 보완 상태·파일 해시·경계 플래그) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-REPORT.md` | `ER-N01~05`·`B-03`·`B-10`·`B-11`·`B-12` 구현·시험 결과, **합성 통과 vs 실환경 미검증 경계 구분**, ER-M01·ER-M02 정합, 남은 미확인 목록 |
| `03-HK-E02-B-APP-PERMISSIONS.json` / `.md` | TRACK A `HK-E02-B` Pickle App 실제 설치 권한 관측 증빙(이전 패키지에서 승계, 원본 스크린샷 미포함) |
| `04-R2-MINOR-CORRECTIONS.md` | `R2-M01~M03` MINOR 교정 문안(이전 패키지에서 승계) |
| `06-HK-DECISION-CARD-R1.md` | **B-12** HK 최종 결정 카드 갱신판 — 검증값/미검증값 분리, `HK-E02-B` 완화 A/B/C안, HK 결정 항목 |
| `src/` | `isolation.py`(ER-N01) · `store.py`(ER-N01·B-11 영속 원자 저장소) · `transmission_guard.py`(ER-N02) · `budget_guard.py`(ER-N03~N05) · `input_pin.py`(B-03) · `synthetic_roundtrip.py`(B-10·B-11) · `sensitive_scan.py` · `package_builder.py` · `common.py` |
| `tests/` | 기존 150건 회귀 + ER-N01~05·B-03·B-10·B-11·B-12·문서 정합 표적 반례. 실행기 `run_all.py` |
| `logs/` | 실제 실행 로그(`run-*.log`, `test-results.json`), 정상 왕복 trace(`roundtrip-trace.json`), 복구 trace(`recovery-trace.json`) |
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** (패턴 20종 = `pattern_boolean_check` 불리언 키 20개, 1:1 일치) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 (`sha256sum -c` 전건 OK) |

---

## 2. 검토·판정을 요청하는 항목

1. **`ER-N01` (`R2-B01`) — 권한 매트릭스 기준선 고정·확정 기록 결속 (`src/isolation.py`, `src/store.py`, `tests/test_err_n01_binding.py`)**
   - 기존 권고 매트릭스를 **단일 기준선 SHA**(`BASELINE_MATRIX_SHA256`)로 고정하고, 기준선에 없는 역할·자원·행위·권한 확대를 전부 `FAIL_CLOSED`로 거부합니다. 모든 `authorize`·기록 판정은 기준선 검증을 선행 강제합니다.
   - 확정 기록 직전에 ① 사건 ID 일치 ② 승인된 10필드 메시지 체인 검증 완료(메시지가 체인 마지막 원소) ③ 페이로드 무결성 ④ `AUDITOR→COLLECTOR` 감사자 출력 원천 및 결과 일치 ⑤ 확정 가능 처리 상태(`RECORDED`)를 자체 결속하고, 하나라도 실패하면 기록하지 않습니다.
   - 영속 저장소(`DurableStore`)에서 최초 기록은 임시 파일 fsync → `os.link` 원자적 생성 → 증거 원장 `FIRST_RECORD` 추가로 처리하며, 재시작·동시 수신·삭제 후에도 동일 사건 재작성을 거부합니다(`FINALIZED_RECORD_OVERWRITE_DENIED`·`PRIOR_FIRST_RECORD_IN_EVIDENCE`).

2. **`ER-N02` (`R2-B02`) — 비밀 검사 수치 유효성·단일 전송 경계 (`src/transmission_guard.py`, `tests/test_err_n02_transmission_boundary.py`)**
   - 비밀 파일/패턴 검출 건수는 **정확한 비음수 정수**만 인정하고, 음수·불리언·실수·누락은 `SECRET_COUNT_INVALID:*`로 `FAIL_CLOSED`합니다. 무검출 통과는 `scan_completed: true` + `scan_status: COMPLETED` + 값 정확히 0일 때만이며, 미완료·실패·예외(`SECRET_SCAN_INCOMPLETE`·`SECRET_SCAN_ERROR`)는 무검출과 구분합니다.
   - `TransmissionGate`가 정책 유효성·목적지 허용목록·전송 자료 검사(오류·출력·부가 채널 포함)를 **하나의 강제 경계**로 묶어, 하나라도 실패하면 송신자를 호출하지 않습니다. 검사한 바이트 해시와 실제 송부·수신 바이트가 동일해야 `PASS`하며, 부가 채널(`telemetry`·`analytics`·`otel`·`usage_tracking`·`error_reporting`)은 `CHANNEL_FORBIDDEN`으로 차단합니다. `SyntheticReceiver`로 네트워크 호출 없이 시험했습니다.

3. **`ER-N03`·`ER-N04`·`ER-N05` (`R2-B03`) — 단일 강제 경로·실행 중 차단 분리·상태 단조 (`src/budget_guard.py`, `tests/test_err_n03_enforced_path.py`, `test_err_n04_enforcement.py`, `test_err_n05_state.py`)**
   - **ER-N03**: `preflight` 통과 → 승인 ID·계약 해시·유효 창 확인 → 영속적 단일 승인 소비(`DurableStore.consume_approval`, `os.link` 원자) → 사건 → 허용 업무 단계(동시 1개) → 실행 전 잔여량 확인 → 호출 → 계량·원장 확정을 하나의 강제 경로로 연결했습니다. 사전검사 후 계약 변조, 승인 불일치, 유효 창 밖, `STOPPED`·`INCOMPLETE`·`INCIDENT_BLOCKED` 이후 신규 호출/업무를 전부 `FAIL_CLOSED`로 차단합니다. 파일럿 고정 업무 상한(각 1회) 확대는 `PILOT_CONTRACT_LIMIT_EXCEEDED`로 거부합니다.
   - **ER-N04**: 사후 계량(`ACCOUNTING`)·초과 탐지(`DETECTION`, `detection_only: true`)·실행 전/중 차단(`ENFORCEMENT`)을 분리했습니다. `begin_metered_request`(요청 수 사전 차단), `write_output`(출력 상한 전 차단), `tick_time`(독립 하드 시간 종료·승인 만료 중단), `begin_invocation`(예산 소진 시 시작 거부)을 추가했습니다. 계량값은 출력 토큰·바이트 비음수 정수, 시간 유한 비음수, 승인 단위 `business_total_usage` 비음수 정수만 인정하며, 비정상 계량값은 장부에 반영하지 않습니다. **비캐시 입력은 별도 보조 지표(`auxiliary_uncached_input_limit`)로만 분리하고 Business 총사용량(`business_total_usage`)과 동일시하지 않습니다.** 단위 불일치·누락·미확인은 `FAIL_CLOSED`입니다.
   - **ER-N05**: 자동 상태 분류기에서 `PILOT_ACCEPTED` 반환 경로를 제거하고 최고 정상 상태를 `COMPLETED_REVIEW_REQUIRED`로 제한했습니다(신호 조합 전수 시험). 사고 신호는 정상 출력 여부와 무관하게 우선하며, 사용량 미확인·원장 실패·승인 소비 불확실·실행 시작 불명확을 보존합니다. `PILOT_ACCEPTED`는 독립 심사 레코드 + HK 직접 유효 결정(`ACCEPT`)에 결속된 명시적 전이로만 기록하며, 사고 상태는 단조 보존(영속 포함)되어 하향되지 않습니다.

4. **`B-03`·`B-10`·`B-11`·`B-12` 통합시험 (`src/input_pin.py`, `src/synthetic_roundtrip.py`, `src/store.py`, `06-HK-DECISION-CARD-R1.md`, 각 `tests/test_b*.py`)**
   - **B-03**: 입력 파일 집합·지시문 SHA-256 고정 매니페스트와 `pin_sha256`을 생성하고, 파일 변조·누락·무단 추가·지시문 변조·매니페스트/핀 변조·바인딩 불일치를 전부 차단했습니다.
   - **B-10**: 오프라인 합성 **무중계 왕복**(요청→감사→수집기 최초 기록→결과 전달→반론→재검토→추가 기록·결론 보존→상태 분류→복구)을 실행하고 trace를 남겼습니다. **HK 중계 0회**(메일박스가 HK 역할 송·수신을 `HK_RELAY_FORBIDDEN`으로 거부), 외부 네트워크 호출 0회, 자동 상태는 `COMPLETED_REVIEW_REQUIRED`입니다.
   - **B-11**: 기록 성공 후 응답 유실, 원자적 링크 직전 중단(임시 파일), 확정 기록 교체·삭제, 증거 원장 변조·삭제, 8자 동시 최초 기록·동시 승인 소비·동시 증거 추가, 재시작 후 승인 재소비 차단, 사건 ID만으로 요청·결과·반론·재검토·미해결·승인 소비 복구, 복합 장애 불확실성·사고 상태 영속을 시험했습니다.
   - **B-12**: `06-HK-DECISION-CARD-R1.md`에 검증값(오프라인·합성 한정)과 미검증값(`BUSINESS_REMAINING_USAGE = UNVERIFIED` 등)을 분리하고, `HK-E02-B` 완화 선택지 **A안(Pickle App 일시중지·권고)·B안(저장소 범위 조정)·C안(불권고)**과 미결정 HK 상한 4종·경계 플래그를 정직하게 기록했습니다.

5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(패턴 20종 = 불변 키 20개 1:1 일치), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK. **스캔 범위는 이 공개 메타데이터·코드 패키지에 한정**되며 실제 감사 입력(1,440파일·712MB DB 사본)의 민감정보 검증 완료를 의미하지 않습니다(`REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED`).

6. **문서 정합(`ER-M01`·`ER-M02`)** — 실행 로그 파일명은 실제 단일 `logs/run-*.log`와 일치하고(`test_docs_consistency.py` 기계 검증), 로컬 작성 당시 게시 보류 상태와 이후 커밋 게시 상태를 구분해 기재했습니다. 이 패키지는 `rhk103/DART-` push 없이 로컬 완성 패키지로만 생성했습니다.

7. **경계·미확인 유지** — 신규 외부 AI 감사 호출·운영 VM 변경·`codex-watch.service` 변경·GitHub 쓰기·App 변경·워크플로 실행·비용 발생은 0회입니다. `HARD_ELAPSED`·출력·요청 수 강제는 **오프라인 합성 시계·합성 수신자 기준**이며 실제 계정·독립 OS 계정·실제 외부 차단 계층·실제 비공개 대조군·PRE-A 28개·HK-D7은 별도 승인·실측 대상입니다. `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `IN_4_VERIFIED = false` · `EXECUTION = BLOCKED` 유지.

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

HK_E01 = CLOSED
HK_E02-A = CLOSED
HK_E02-B = PARTIAL_MITIGATION_REQUIRED — Pickle App 실제 쓰기 권한(actions·code·issues·pull requests, All repositories) 관측, 완화 OPEN
HK_E02-C = CLOSED
HK_E02 = PARTIAL
HK_E03 = CLOSED_BASELINE
HK_E04 = PENDING_AFTER_AUTHORIZATION

ER_N01 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
ER_N02 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
ER_N03 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
ER_N04 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
ER_N05 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
B_03 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS
B_10 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (HK relay 0, network 0)
B_11 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS
B_12 = UPDATED (06-HK-DECISION-CARD-R1.md, DRAFT)

R2_B01 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / UNVERIFIED_OPERATIONAL_BOUNDARY
R2_B02 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / CLI_EFFECTIVE_TELEMETRY_UNVERIFIED
R2_B03 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / BUSINESS_REMAINING_USAGE_UNVERIFIED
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

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`, `approval_issued: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `ER-N01`~`ER-N05` 각각의 보완 적합성 판정, `B-03`·`B-10`·`B-11`·`B-12` 통합 결과, 합성 vs 실환경 미검증 경계, `PASS_0_HITS`, 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·App 완화 적용·승인 소비·비용 확정·저장소 게시는 이 요청 범위가 아닙니다.
