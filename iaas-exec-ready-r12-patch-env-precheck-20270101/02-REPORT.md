# 02 — `IAAS-EXEC-READY-R12-PATCH-01` + `IAAS-FIELD-ENV-PRECHECK-01` 결과 보고서

- 기준 회신: Astra **Handover v14.39** (§5.2 `R12-N01`, §11.1~11.2)
- 기준선 패키지: `downloads/iaas-core-field-pilot-01-exec-ready-r1-2-20270101/` 원본 무수정 · 출력 패키지: `downloads/iaas-exec-ready-r12-patch-env-precheck-20270101/`
- 범위: 오프라인 합성 시험 + 읽기 전용 ENV-PRECHECK (외부 AI 호출 0 · 운영 VM 변경 0 · 서비스 변경 0 · GitHub 쓰기·App 변경 0 · **`rhk103/DART-` push 보류**)
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `real_execution: BLOCKED` · `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false`

## 1. R12-N01 수정 요약

- 수정 파일: `src/budget_guard.py` (+68/−9, `03-R12-N01-FOCUSED.diff` 395줄), 신규 `tests/test_r12_n01_evidence_details.py` (291줄).
- 추가 함수: `validate_acceptance_evidence_details(evidence_verification, *, case_id, record_sha256, evidence_head_sha256)` — `transition_case_state`의 `PILOT_ACCEPTED` 전이에서 `evidence_verification` 통과(`ok`/`decision`) 후 호출.
- 강제 필드(코드상 정확한 이름): `evidence_verification["details"]["case_id"]`, `["record_sha256"]`(확정 결과 해시), `["evidence_head_sha256"]`(증거 원장 최종값 해시).
- 검증 규칙:
  1. `details` 키 누락·None → `ACCEPTANCE_EVIDENCE_DETAILS_REQUIRED`, 매핑이 아닌 값(목록·문자열·숫자) → `ACCEPTANCE_EVIDENCE_DETAILS_INVALID`, 빈 매핑은 세 필수값 누락으로 거부.
  2. `details`의 `final_record_valid`·`evidence_chain_valid`가 존재하되 True가 아니면 → `ACCEPTANCE_EVIDENCE_UNVERIFIED` (검증 실패 `ok=False`/`decision != PASS`의 기존 `ACCEPTANCE_EVIDENCE_UNVERIFIED` 유지).
  3. 사건 ID 누락·null·빈 값·공백·비문자열 → `ACCEPTANCE_EVIDENCE_CASE_ID_REQUIRED`.
  4. 확정 결과 참조 누락·비문자열·소문자 64자리 hex 아님 → `ACCEPTANCE_EVIDENCE_RECORD_REQUIRED`.
  5. 증거 원장 최종값 참조 누락·형식 오류 → `ACCEPTANCE_EVIDENCE_HEAD_REQUIRED`.
  6. 값이 유효해도 인수 대상과 다르면 → `ACCEPTANCE_EVIDENCE_CASE_MISMATCH`·`ACCEPTANCE_EVIDENCE_RECORD_MISMATCH`·`ACCEPTANCE_EVIDENCE_HEAD_MISMATCH`.
  7. 세 값 모두 존재·유효·대상 일치일 때만 빈 사유 목록(다음 검사 진행).
- 기존 `R11-S01` 동작(대상 해시 필수, `evidence_verification` 누락/실패 거부, 기존 불일치 사유 코드)은 유지하고, 값이 없을 때 대조를 생략하던 `is not None` 우회만 제거했다. 원장·승인 카드·다른 파일 수정 없음. `R12-M01`은 BACKLOG 유지(범위 확장 없음).

## 2. 시험 결과 (회귀 기준선 보존 + 표적 시험)

- 실행: `python3 tests/run_all.py` (오프라인, Python 3.12)
- 집계: **total 360 · passed 360 · failed 0 · errors 0 · skipped 0 · verdict `SYNTHETIC_PASS`**
  - 기존 R1.2 기준선 `352`건 전건 보존·통과(기준선 시험 파일 무수정)
  - 신규 `R12-N01` 표적 회귀시험 `8`건: `R12N01-T01`(상세 객체 누락·비매핑·빈 매핑), `T02`(검증 실패 표시), `T03`(사건 ID 누락), `T04`(확정 결과 참조 누락), `T05`(증거 원장 최종값 참조 누락), `T06`(형식 오류·빈 값), `T07`(인수 대상 불일치), `T08`(전부 유효·일치 시 인수 PASS)
- 실제 실행 로그: `logs/run-20270101T211500.log` · `logs/test-results.json`

## 3. ENV-PRECHECK-01 요약

- 산출물: `04-ENV-PRECHECK-01.json` · `04-ENV-PRECHECK-01.md` (읽기 전용, 비밀값·IP·이메일 0)
- 집계: **VERIFIED 2 · UNVERIFIED 3 · CHANGE_REQUIRED 4** (9항목)

| # | 항목 | 상태 | 핵심 실측 |
|---|---|---|---|
| 1 | `zero_additional_charge_enforcement` | UNVERIFIED | ChatGPT Business 결제·추가 과금 차단은 계정 UI 밖에서 검증 불가, CLI 지출 하드캡 플래그 없음, 같은 계정 `codex-watch` 활성 |
| 2 | `remaining_usage_and_metering` | UNVERIFIED | 실시간 잔여량 조회 명령/API 없음. HK 진술(블라인드 감사 1회 = 5시간 창 10%·주간 2%)만 기록. 호출별 토큰은 `watch.log`에서 관측 가능 |
| 3 | `os_and_watcher_isolation_feasibility` | CHANGE_REQUIRED | 단일 계정 `opc` + `sudo (ALL) NOPASSWD:ALL` + 모든 서비스가 `opc` → OS 경계 미강제. `bwrap 0.6.3`(`--unshare-net`·`--unshare-user`) 실행 가능. `codex-watch.service` active, 감시 디렉터리 2곳, 마지막 활동 2026-12-26 |
| 4 | `cli_analytics_telemetry_enforcement` | VERIFIED | `codex-cli 0.178.0`, `~/.codex/config.toml`·`/etc/codex` 부재, 관련 환경변수 0건, 도움말에 analytics/telemetry 플래그 없음. `--ignore-user-config`·`--ephemeral` 확인(`installation_id` 존재) |
| 5 | `external_egress_enforcement` | CHANGE_REQUIRED | firewalld public 존 http·https·ssh 허용, iptables OUTPUT 정책 ACCEPT → egress 미차단. `bwrap --unshare-net`은 loopback만 보임(rc=0) |
| 6 | `independent_collector_and_evidence_store_feasibility` | CHANGE_REQUIRED | VM 앱 디렉터리 전부 `opc` 소유 + sudo 전체 권한 → 비-Pickle-writable 경로 없음. 외부 `rhk103-iaas-lab/iaas-evidence`는 비공개·빈 저장소·워크플로 0, Pickle integration push 권한 표시 |
| 7 | `actual_hk_decision_authority_resolution` | CHANGE_REQUIRED | 실환경 HK 권한 원장 없음(`HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV`), VM 검색 0건. 현재는 채팅 발화 + GitHub `rhk103` 계정 기록에만 의존 |
| 8 | `real_input_sensitive_scan_readiness` | UNVERIFIED | 패키지 스캐너(20종 패턴) 존재. VM 별도 스캔 스크립트 0건·`sqlite3` 미설치, `/tmp/codex-blind-audit-20270101`은 관측 시 21개 항목만 남고 DB 스냅샷 없음(청소 작업 중), 실제 입력 스캔 미실행 |
| 9 | `track_a_pickle_app_dependency_check` | VERIFIED | `rhk103/dart`는 개인 네임스페이스·비공개, 워크플로 3개 모두 self-hosted VM runner, `rhk103-iaas-lab` 참조 0건(파일 grep 0·코드 검색 0). VM runner `oracle-dart2`도 `rhk103/dart` 등록. 조직 Actions:Disable 진술은 API 403으로 독립 재확인 불가 |

- 실행 경계: 신규 외부 AI 감사 호출 0 · 운영 VM 파일/서비스/사용자/방화벽 변경 0 · GitHub 쓰기·App 변경·워크플로 실행 0 · 비밀값 열람·출력 0 · `rhk103/DART-` push 보류(로컬 완성 패키지)
- `05-SENSITIVE-SCAN.json`: `PASS_0_HITS` (20종 패턴 = 불리언 키 20개) · `SHA256SUMS.txt` 검증 OK

---

# [R1.2 기준선 원문 보존] 아래는 `downloads/iaas-core-field-pilot-01-exec-ready-r1-2-20270101/02-REPORT.md` 원문이다(무수정).

# 02 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` 잔여 안전 통제 3묶음·표적 시험 보고서

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` · 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2`
- 기준 회신: Astra Handover **v14.38** (2027-01-01 20:09:08 KST · `iaas-interop/inbox/IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1/reply-raw.txt` 87,239 B / 1,956줄 · sha256 `5fb897c509a7227db179b6cb5e4c4e3896b82600219dc4aba07ee5b4a335f827`)
- 부모 커밋: `16755e04282bfd63a533cc53fb7810ce08d97e04` · 이전 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-1-20270101/` **원본 무수정** (사본 확장)
- 범위: **오프라인·합성 전용** (외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 변경 0 · GitHub 쓰기·App 변경·워크플로 0 · **`rhk103/DART-` push 보류** — 로컬 완성 패키지만 생성)
- 판정 요약: **`SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / `approval_issued: false` / `EXECUTION: BLOCKED`**

---

## 1. 결과 요약

| 항목 | 구현 | 표적 시험 | 결과 |
|---|---|---|---|
| **`R11-S01`** 최종 인수 증거·HK 결정 필수 결속 | `src/budget_guard.py` | `R12-S01`~`R12-S04` (S01~S04) | **전건 PASS** |
| **`R11-S02`** 실행·업무 종료 실패 전파·재개 금지·송신 후 불확실·출력 관측 | `src/budget_guard.py`, `src/synthetic_roundtrip.py` | `R12-S05`~`R12-S07` (S05~S07), `R12-S12` (S12) | **전건 PASS** |
| **`R11-S03`** 복구 완전성 필수 조건·실패 후 별도 OS 프로세스 복구 | `src/synthetic_roundtrip.py`, `src/process_runner.py` | `R12-S08`~`R12-S09` (S08~S09), `R11P02` (S10), `R12P02` (S11) | **전건 PASS** |
| 기존 337건 회귀 기준선 | 이전 R1.1 소스·시험 승계 | 337건 | **337/337 PASS, skip 0** |
| 신규 R1.2 표적 시험 | `tests/test_r1_2_remediation.py`(10), 별도 프로세스 실패 복구 보강·신규(1), `tests/test_r1_2_docs.py`(4) | 15건 | **15/15 PASS** |
| 합계 | — | **352건** | **352 PASS · FAIL 0 · ERROR 0 · SKIP 0** |

**테스트 실행**: `python3 tests/run_all.py` → `total=352 passed=352 failed=0 errors=0 skipped=0 verdict=SYNTHETIC_PASS` (Python 3.12.16, 오프라인).
실제 실행 로그: **`logs/run-20270101T203500.log`** · `logs/test-results.json`. 실행 시각(`executed_at_kst`)과 로그 파일명 시각(`IAAS_RUN_STAMP=20270101T203500`, 식별용)은 분리 기록한다(`R11-M01`). `05-SENSITIVE-SCAN.json`의 `scanned_at_kst`는 시험 종료 직후 실제 측정 시각이다.

**회귀 기준선 보존 방식(투명성):** R1.1에서 보존한 기존 313건 기준선 + R1.1 신규 24건 = 337건을 전건 보존했다(표적 반례 `T01`~`T16` 목록: T01, T02, T03, T03b, T04, T05, T06, T07, T08, T09, T10, T11, T12, T13, T14, T15, T16). 기존 337개 시험 ID를 그대로 보존했다. R11-S01·S02 계약 강화에 맞춰 기대값을 보강한 6건은 ① `DOC-P03`(R1.2 케이스 ID), ② `DOC-P05`(부모 커밋 `16755e04…`·v14.38·매니페스트), ③ `ERN05-P01`(인수 PASS에 대상 해시·증거 검증·합성 권한 원장 전달), ④ `R11F04-T15`(동일), ⑤ `R11F04-T16`(결과 잠금 객체의 재사전검사 거부), ⑥ `R11DOC-P04`(매니페스트 R1.2 값)이다. 그 밖에 ⑦ `R11-P02`의 T05 trace에 `reason_codes`를 명시했다(`R11-M02`). 나머지 330건은 무수정이다.

---

## 2. `R11-S01` — 최종 인수 증거·HK 결정 필수 결속

### 2.1 구현 (`src/budget_guard.py`)

1. **대상 결과·증거 원장 최종값 필수화** — `transition_case_state(current, "PILOT_ACCEPTED", ...)`에서 `target_record_sha256`·`target_evidence_head_sha256`가 필수다. 누락·빈 값·64자 소문자 16진수가 아니면 `ACCEPTANCE_TARGET_RECORD_REQUIRED`/`ACCEPTANCE_TARGET_EVIDENCE_HEAD_REQUIRED`로 `FAIL_CLOSED`한다. R1.1처럼 "값이 있으면 대조"하는 선택적 조건이 아니다.
2. **증거 확인 결과 필수** — `verify_acceptance_evidence(store, case_id)`가 `verify_final`과 `verify_evidence(expected_events=["FIRST_RECORD","REREVIEW_RECORD"], require_exists=True)`를 함께 수행해 반환한 검증 결과를 필수 인수로 받는다. 누락 시 `ACCEPTANCE_EVIDENCE_VERIFICATION_REQUIRED`, 실패 시 `ACCEPTANCE_EVIDENCE_UNVERIFIED` + 하위 사유, 검증 해시가 대상 해시와 다르면 `ACCEPTANCE_EVIDENCE_RECORD_MISMATCH`/`ACCEPTANCE_EVIDENCE_HEAD_MISMATCH`로 인수하지 않는다.
3. **동일 결과 버전 결속** — 독립 심사(`record_sha256`·`evidence_head_sha256`), HK 결정(`record_sha256`·`evidence_head_sha256`), 인수 대상이 모두 같은 사건·같은 결과 버전이어야 한다. HK 결정에 증거 머리 참조가 없으면 `HK_DECISION_EVIDENCE_REFERENCE_MISSING`, 다른 버전이면 `HK_DECISION_RECORD_MISMATCH`/`HK_DECISION_EVIDENCE_MISMATCH`다.
4. **권한 증명의 신뢰 원장 해석** — `authority_proof_ref`는 자기 표기·불리언이 아니라 신뢰 결정 원장(`authority_ledger`)에서 `resolve_hk_authority_proof`로 해석한다. 원장 미제공·빈 원장은 `HK_AUTHORITY_LEDGER_UNAVAILABLE`(인수 비활성), 미해석 `HK_AUTHORITY_PROOF_UNRESOLVED`, 결정 ID 사건 불일치 `HK_AUTHORITY_PROOF_DECISION_MISMATCH`·`HK_AUTHORITY_PROOF_CASE_MISMATCH`, 비-HK `HK_AUTHORITY_PROOF_NOT_HK`, 거부 결정 `HK_AUTHORITY_PROOF_NOT_ACCEPT`, 무효·철회·만료 `HK_AUTHORITY_PROOF_INVALID`·`_REVOKED`·`_EXPIRED`, 결과 버전 불일치 `HK_AUTHORITY_PROOF_RECORD_MISMATCH`·`_EVIDENCE_MISMATCH`로 거부한다. 오프라인 시험은 `make_synthetic_hk_authority_entry` 합성 원장만 사용한다(실제 HK 결정 아님).
5. **불확실성·종료 조건 잔존 인수 금지** — `INCOMPLETE`/`STOPPED`/`INCIDENT_BLOCKED`/`STATE_PERSISTENCE_FAILED` 조건은 `ACCEPTANCE_FROM_TERMINAL_CONDITION_FORBIDDEN`, `*_UNVERIFIED`·`*UNCERTAIN*` 조건은 `ACCEPTANCE_FROM_UNCERTAIN_CONDITION_FORBIDDEN`, `uncertain_preserved=True`는 `ACCEPTANCE_WITH_UNCERTAINTY_FORBIDDEN`, 종료 가드 상태는 `ACCEPTANCE_FROM_TERMINAL_GUARD_STATE`로 거부한다. 자동 인수 금지(`AUTOMATIC_ACCEPTANCE_FORBIDDEN`)를 함께 남긴다.

### 2.2 표적 시험 (S01~S04)

| S | 시험 | 확인 내용 | 판정 |
|---|---|---|---|
| S01 | `R12-S01` | 인수 대상 결과 해시·증거 머리 해시 누락·비정상 값 → 거부. 정상 결속만 PASS | PASS |
| S02 | `R12-S02` | 증거 확인 결과 누락·실패·해시 불일치 → 거부. 증거 원장 훼손 시 `verify_acceptance_evidence` FAIL_CLOSED | PASS |
| S03 | `R12-S03` | HK 결정·심사·권한 원장이 다른 결과/증거 버전 참조 → 거부. 대상 해시 참조 누락도 거부 | PASS |
| S04 | `R12-S04` | 신뢰 권한 원장 없음 → 인수 불가. 미해석·비-HK·거부 결정·철회·무효·만료·다른 결정 ID → 거부 | PASS |

---

## 3. `R11-S02` — 종료 실패 전파·재개 금지·불확실 정산·출력 관측

### 3.1 구현

1. **모든 `end_task` 반환값 확인 (`src/synthetic_roundtrip.py::_authorized_step`)** — 호출 시작 실패·요청 수 사전 강제 실패·송신 전 차단·송신 후 불확실·출력 상한 초과·정상 종료의 모든 경로에서 `end_task` 반환값을 검사한다. 호출 종료가 성공해도 업무 종료 상태 저장이 실패하면 `TASK_END`로 중단하고 `STATE_PERSISTENCE_FAILED`를 전파한다. 최초 실행 실패와 정리(`end_task`) 실패는 `primary_reason_codes`·`cleanup_reason_codes`에 함께 보존한다. 이미 전달된 메시지·계량 장부·확정 기록은 삭제하지 않으며, 실패 단계 이후의 후속 업무·결과 공개·정상 인수 상태 승격은 진행되지 않는다.
2. **재사전검사 상태 초기화 금지 (`BudgetGuard.run_preflight`)** — `STOPPED`/`INCOMPLETE`/`INCIDENT_BLOCKED`는 `TERMINAL_STATE_REENTRY_FORBIDDEN:<state>`, `outcome_locked`는 `OUTCOME_LOCKED_REENTRY_FORBIDDEN:<status>`, 승인 소비 후는 `APPROVAL_CONSUMED_REENTRY_FORBIDDEN`, `INIT`이 아닌 상태는 `PREFLIGHT_REENTRY_FORBIDDEN:<state>`로 재사전검사를 거부한다. 실패·거부된 사전검사는 `preflight_passed`·`bound_contract_sha256`을 제거해 이전 성공 상태를 현재의 유효 상태로 재사용할 수 없게 한다. `consume_approval`도 종료·결과 잠금을 선행 검사한다.
3. **송신 후 불확실성 분리 (`settle_uncertain_transmission`)** — `NOT_SENT_BLOCKED`(실제 미송신 근거 있음)만 `end_invocation` 0 사용량 정산을 허용한다. `SENT_RECEIPT_MISSING`은 `POST_SEND_USAGE_UNCONFIRMED`·`usage_state=UNCONFIRMED_POST_SEND`, `SEND_OUTCOME_UNCERTAIN` 등은 `POST_SEND_OUTCOME_UNCERTAIN`·`UNCERTAIN_POST_SEND`로 `usage_confirmed_zero: false`·`INCOMPLETE`를 영속하고 관측된 요청 수(장부 반영분)를 보존한다. `uncertain_transmissions`는 상태 파일에 영속되고 복구 시 반환·`recovery_complete` 금지 사유가 된다.
4. **실행 중 출력 관측 + 종료 정산 통합 (S12)** — `_authorized_step`은 `begin_metered_request` 뒤 `write_output`으로 그 호출의 출력을 관측하고 `end_invocation` 종료 정산과 대조한다. 일치하면 `applied_delta.output_bytes = 0`(1회 반영), 상한 초과분은 반영 전 `OUTPUT_CAP_ENFORCEMENT_BLOCKED`로 차단해 `abort_invocation(..., "STOPPED")`로 잠근다. 정상 왕복 3개 호출 모두 `write_output_calls=1`·관측 2,000B==보고 2,000B·최종 `output_bytes=6,000`이다.

### 3.2 표적 시험 (S05~S07, S12)

| S | 시험 | 확인 내용 | 판정 |
|---|---|---|---|
| S05 | `R12-S05` | 업무 종료 저장 실패 → `TASK_END` 실패·`STATE_PERSISTENCE_FAILED`, 이미 전달된 요청 보존, 결과 공개·정상 인수 승격 차단. 최초 실행 실패 + 정리 실패 동시 보존 | PASS |
| S06 | `R12-S06` | `STOPPED`·`INCIDENT_BLOCKED`·`INCOMPLETE` 상태 재사전검사 거부, 사전검사 성공 상태 재검사 거부·이전 성공 재사용 금지, 복구된 결과 잠금 객체 재사전검사 거부 | PASS |
| S07 | `R12-S07` | 송신 후 수신 확인 누락·응답 유실 → 0 사용량 단정 금지, 관측 요청 보존·`INCOMPLETE`·영속. 왕복 경로에서 `SENT_RECEIPT_MISSING` 재현 | PASS |
| S12 | `R12-S12` | 정상 왕복 3회 실행 중 출력 관측·종료 정산 1회 반영·`output_bytes=6,000`. 상한 4,500 계약에서 셋째 출력 차단·`ledger.output_bytes=4,000`·`STOPPED` | PASS |

---

## 4. `R11-S03` — 복구 완전성 필수 조건·실패 후 별도 OS 프로세스 복구

### 4.1 구현 (`src/synthetic_roundtrip.py::recover_case`, `src/process_runner.py`)

1. **영속 상태 ↔ 메시지 ↔ 확정 기록·증거 상호 대조** — `_state_phase`가 영속 실행 상태(`state`·`status`·`conditions`·`case_outcome_status`·`outcome_locked`)에서 사건 단계(`COMPLETED`/`IN_PROGRESS`/`TERMINAL_INCOMPLETE`/`INCIDENT_BLOCKED`/`OUTCOME_LOCKED`/`UNKNOWN`)를 도출하고, 메시지 체인·확정 기록·증거 원장·계량 장부와 교차 확인한다. 기대 증거 이벤트는 메시지(`mailbox_expected_events`)와 영속 업무 상태(`state_expected_events`) 양쪽에서 도출한다.
2. **`recovery_complete=True` 필수 조건** — ① 정상 완료 단계(`COMPLETED_REVIEW_REQUIRED`), ② 승인 소비 기록 존재 + 승인 소비 계약 해시가 사건·승인 대상 계약과 일치, ③ `outcome_locked=true`, ④ 완료 필수 메시지 6종 순서 일치·업무 단계 3종(`initial_audit`·`developer_response`·`auditor_review`) 일치·필수 증거 2종(`FIRST_RECORD`·`REREVIEW_RECORD`) 일치, ⑤ 계량 장부 필수 9키 완전 + 호출 수 일치 + `metered_requests >= invocations`, ⑥ 불확실 전송·사고·종료 조건 부재. 하나라도 어긋나면 `recovery_complete=false`다(`APPROVAL_CONSUMPTION_RECORD_MISSING`, `OUTCOME_LOCK_MISSING*`, `CASE_NOT_IN_COMPLETED_PHASE:*`, `STAGE_MESSAGE_*`, `REQUIRED_MESSAGE_MISSING:*`, `METERING_LEDGER_*`, `UNCERTAIN_TRANSMISSIONS_PRESENT:*` 등).
3. **복구 거부** — 승인 대상 계약 불일치(`APPROVAL_TARGET_CONTRACT_MISMATCH`)·승인 기록 손상(`APPROVAL_RECORD_CORRUPT`)·증거 사건 불일치(`CASE_STATE_EVIDENCE_MISMATCH`)·사고 사건(`INCIDENT_STATE_PRESERVED`)은 `recovery_refused=True`로 복구를 거부한다. 사고 사건은 `INCIDENT_PRESERVED_NORMAL_COMPLETION_FORBIDDEN`으로 정상 완료 복원을 금지한다.
4. **별도 OS 프로세스 실패 복구 CLI** — `process_runner.py roundtrip_fail <root> <case_id> <first_record|rereview_evidence>`가 실제 영속 저장 실패를 주입한다(`_FailFirstRecordStore` — 확정 기록·증거 미생성, `_FailRereviewEvidenceStore` — `REREVIEW_RECORD` append 실패). 프로세스 A는 실패 단계에서 멈추고(exit 0 = 실패 시나리오 재현 성공), 프로세스 B(`recover`)는 별도 OS 프로세스에서 사건 ID만으로 복구해 `recovery_complete=false`·미완료 상태와 승인 재소비·기록 재작성·재사전검사·자동 재개 거부를 확인한다.

### 4.2 표적 시험 (S08~S11)

| S | 시험 | 확인 내용 | 판정 |
|---|---|---|---|
| S08 | `R12-S08` | 정상 종료 사건에서 승인 소비 기록 제거 → `APPROVAL_CONSUMPTION_RECORD_MISSING`, `recovery_complete=false` | PASS |
| S09 | `R12-S09` | 결과 잠금 누락 → `OUTCOME_LOCK_MISSING*`, `recovery_complete=false`. 승인 대상 계약 불일치 → `recovery_refused=true`. 사고 사건 → 사고 보존·정상 완료 금지 | PASS |
| S10 | `R11P02` | **프로세스 A 최초 기록 실패** → 메시지 2건·`result_delivery` 미공개·확정 기록 없음 확인 → **별도 프로세스 B** 복구: `recovery_complete=false`, `state_phase=IN_PROGRESS`, 승인 재소비(`APPROVAL_ALREADY_CONSUMED`)·기록 재작성·재사전검사(`PREFLIGHT_REENTRY_FORBIDDEN:ACTIVE`)·자동 재개 거부 | PASS |
| S11 | `R12P02` | **프로세스 A 재검토 증거 실패** → 메시지 5건·재검토 전달 미공개·증거 `FIRST_RECORD`만 존재 → **별도 프로세스 B** 복구: `recovery_complete=false`, `REREVIEW_EVIDENCE_MISSING`·`EVIDENCE_EXPECTED_EVENT_MISSING:REREVIEW_RECORD`, 기록 재작성(`FINALIZED_RECORD_OVERWRITE_DENIED`)·승인 재소비·재개 거부 | PASS |

증빙 trace: `logs/process-failure-recovery-trace.json`(first_record_failure·rereview_evidence_failure, 프로세스 A/B PID 상이, `memory_shared: false`), 정상 경로 `logs/process-recovery-trace.json`(PID 상이, `recovery_complete: true`, 6개 메시지·3회 요청·출력 6,000B·결과 잠금).

---

## 5. `S01~S12` 매핑 총괄

| 번호 | 표적 조건 (Handover v14.38 §13.2) | 합격 기준 | 대응 시험 | 판정 |
|---|---|---|---|---|
| S01 | 최종 인수에 대상 결과 식별 정보 누락 | 거부 | `R12-S01` | PASS |
| S02 | 대상 증거 원장 확인 누락 | 거부 | `R12-S02` | PASS |
| S03 | HK 결정이 다른 결과 버전 참조 | 거부 | `R12-S03` | PASS |
| S04 | 권한 증명 원문 미확인 | 인수 불가 | `R12-S04` | PASS |
| S05 | 업무 종료 시 상태 저장 실패 | 해당 단계 성공 금지 | `R12-S05` | PASS |
| S06 | 중단·사고 이후 재사전검사 | 기존 승인 실행 재개 금지 | `R12-S06` | PASS |
| S07 | 송신 후 수신 확인 유실 | 미송신·무비용으로 단정 금지 | `R12-S07` | PASS |
| S08 | 정상 종료 사건의 승인 소비 기록 누락 | 완전 복구 금지 | `R12-S08` | PASS |
| S09 | 정상 종료 사건의 결과 잠금 누락 | 완전 복구 금지 | `R12-S09` | PASS |
| S10 | 최초 결과 기록 실패 후 프로세스 교체 | 미공개·미완료 상태 유지 | `R11P02` | PASS |
| S11 | 재검토 증거 실패 후 프로세스 교체 | 허위 정상 복구 금지 | `R12P02` | PASS |
| S12 | 출력 실행 중 관측 후 종료 정산 | 출력 1회 반영·상한 준수 | `R12-S12` | PASS |

---

## 6. 통합 trace·로그 산출물

| 파일 | 내용 |
|---|---|
| `logs/roundtrip-trace.json` | 정상 합성 무중계 왕복(6개 메시지, 6회 `SENT_CONFIRMED`, 실행 중 출력 관측 3회, 계량 정산 일치, 결과 잠금, 복구 완전) |
| `logs/recovery-trace.json` | 같은 프로세스의 새 객체에서 사건 ID만으로 복구(정상 경로) |
| `logs/failure-traces.json` | 실패·부분 기록 trace 요약(T01·T02·T03·T03b·T04·T05·T11·T12) — T05 `reason_codes` 명시(`R11-M02` 교정) |
| `logs/process-recovery-trace.json` | **별도 OS 프로세스** A(정상 왕복)→B(복구) PID·복원 내용·재사전검사·금지 행위 거부 |
| `logs/process-failure-recovery-trace.json` | **별도 OS 프로세스** A(최초 기록 실패 / 재검토 증거 실패)→B(불완전 복구 판정·재개 거부) |
| `logs/run-20270101T203500.log` · `logs/test-results.json` | 352건 실행 로그·기계 판독 결과(`SYNTHETIC_PASS`) |

---

## 7. 합성 vs 실환경 — 검증한 것과 검증하지 못한 것

| 구분 | 상태 |
|---|---|
| 기존 `R1-F01` · `R1-F02` · `R1-F03` · `R1-F04`·`ER-N01`~`N05`·`B-03`·`B-10`·`B-11`·`B-12` 회귀 기준선(313→337건) | **전건 보존·통과(SYNTHETIC_PASS)** |
| `R11-S01~S03` 구현·`S01~S12` 표적 반례·기존 337건 회귀(합성) | **검증(SYNTHETIC_PASS, 352건)** |
| 별도 OS 프로세스 정상·실패 복구(오프라인 파일 저장소) | **검증(합성, 프로세스 A/B PID 상이·메모리 미공유)** |
| 패키지 민감정보 스캔 | **`PASS_0_HITS`** (공개 메타데이터·코드 한정) |
| 실제 HK 권한 증명 원장(실환경 결정 검증 계층) | **미확보 — 합성 원장만 사용, 실환경 `PILOT_ACCEPTED` 전이 비활성(`HK_AUTHORITY_LEDGER_UNAVAILABLE`) 유지** |
| 실제 OS 계정 분리·`/tmp` 유효 쓰기 차단·`codex-watch` 격리 강제 | **미검증 — `UNVERIFIED_OPERATIONAL_BOUNDARY`** |
| `codex-cli 0.178.0` 실제 유효 분석·텔레메트리 설정, 실제 egress 차단 | **미검증 — `UNVERIFIED` / `NOT_DEPLOYED`** |
| ChatGPT Business 잔여량·추가 과금 차단·실제 청구액·사용량 단위 등가성 | **미검증 — `BUSINESS_REMAINING_USAGE = UNVERIFIED` / `actual_billing_microusd = null`** |
| 실제 계정에 대한 시간·출력·요청 수 강제·실제 프로세스 강제 종료 | 오프라인 합성 시계·합성 수신자 기준만 검증, 실계정 **`UNVERIFIED`** |
| 독립 증거 저장소(OS 수준 분리) | 오프라인 파일 저장소만 검증, **`NOT_VERIFIED`** |
| 실제 감사 입력(1,440파일·712MB DB) 민감정보 스캔 | **미검증 — `UNVERIFIED`** |
| 실제 FIELD-PILOT 실행·외부 AI 감사·CORE-01~05·실제 제품 663건 | **미수행 — `EXECUTION: BLOCKED`, `CORE_VERIFIED = 0/5`** |

**남은 미확인·후속 승인 대상:** 실제 Pickle App 완화 결정(`HK-E02-B`, A안 권고·미승인), 실행 상한 4종 HK 확정(`null` 유지), 실제 Business 계정 잔여량·추가 과금 차단 실측, 실제 OS/계정 격리 강제, 실제 egress 차단 계층, 실제 감사 입력 민감정보 스캔, 실제 HK 결정 원장 연결, `PRE-A` 28개·`PRE-B`·`HK-D7`·비공개 대조군·실제 제품 663건 실행. 이 패키지는 설정 변경·실행 승인을 요청하지 않는다.

---

## 8. `ER-M01`·`ER-M02`·`R11-M01~M03` 정합

- **ER-M01**: `run_all.py`가 시험 시작 전에 실행 로그 파일을 먼저 생성하며, 이 보고서는 실제 파일명 **`logs/run-20270101T203500.log`**을 기재한다. `tests/test_docs_consistency.py`가 `logs/`의 단일 `run-*.log`와 보고서·`test-results.json`의 파일명을 기계 대조한다.
- **ER-M02**: 로컬 작성 당시 게시 상태(**`rhk103/DART-` push 보류** = 로컬 완성 패키지만 생성)와 이후 커밋 게시 상태를 구분한다. 게시 수행자·시각은 추정하지 않는다.
- **R11-M01**: `05-SENSITIVE-SCAN.json`의 `scanned_at_kst`는 시험 종료 직후 실제 측정 시각이며, 로그 파일명 시각(`IAAS_RUN_STAMP`)·`logs/test-results.json`의 `executed_at_kst`와 분리 기재한다.
- **R11-M02**: `logs/failure-traces.json`의 T05 항목에 `reason_codes`(`SIMULATED_EVIDENCE_DISK_FULL`)를 명시했다.
- **R11-M03**: 이 보고서와 카드에서 **계량 업무 호출 3회**(`initial_audit`·`developer_response`·`auditor_review`)와 **제어된 메시지 전달 6회**(감사자 출력·수집기 기록·전달 포함)를 구분한다. 모든 메시지가 서비스 요청으로 계량되는 것은 아니다.

---

## 9. 산출물·검증

- 산출물 경로: `downloads/iaas-core-field-pilot-01-exec-ready-r1-2-20270101/` (**로컬 완성 패키지, `rhk103/DART-` push 보류**)
- HK 결정 카드: `06-HK-DECISION-CARD-R1.2.md`(R1.2 갱신판, DRAFT) · `06-HK-DECISION-CARD-R1.1.md`·`06-HK-DECISION-CARD-R1.md`(이전 카드 원본 무수정 보존)
- `05-SENSITIVE-SCAN.json`: **`PASS_0_HITS`**, `total_hits: 0`, 패턴 20종 = `pattern_boolean_check` 불리언 키 20개 1:1
- `SHA256SUMS.txt`: 자기 제외 전 항목 `sha256sum -c` **OK**
- 이전 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-1-20270101/` **원본 무수정 유지**
- 외부 효과: 신규 외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 정지/재시작/수정 0 · GitHub 쓰기·App 변경·워크플로 실행 0 · 비용 발생 0
