# 02 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01` 오프라인 구현·합성 실증 보고서

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101` · 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01`
- 기준 회신: Astra Handover v14.35 (2027-01-01 17:59:41 KST · 83,909 B / 2,093줄 · sha256 `cdf67c13a46f9f55d4c9e32bdec00ed6ff7d89483df7c61f03ca830c327aa927`)
- 부모 커밋: `899948ff826afe0a41d8d64c7482ec4df5ebd871` · 기존 제출본 `iaas-core-field-pilot-01-r2-20270101/` 원본 무수정
- 범위: **오프라인·합성 전용** (외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 변경 0 · GitHub 쓰기·워크플로 0 · `rhk103/DART-` push 보류)
- 판정 요약: **`SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / `approval_issued: false` / `EXECUTION: BLOCKED`**

---

## 1. 결과 요약

| 항목 | 구현 | 합성 시험 | 운영(실환경) 판정 |
|---|---|---|---|
| `R2-B01` 감시·수집·증거 격리 | `src/isolation.py` | **49건 전건 PASS** (긍정 5 · 부정 44) | `UNVERIFIED_OPERATIONAL_BOUNDARY` (동일 `opc`·`/tmp` 권한 미검증) |
| `R2-B02` 분석·텔레메트리·외부 전송 통제 | `src/transmission_guard.py` | **39건 전건 PASS** (긍정 3 · 부정 36) | `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED` · `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED` |
| `R2-B03` 사전 `$0` 과금 차단·사용량 한도 집행 | `src/budget_guard.py` | **46건 전건 PASS** (긍정 6 · 부정 40) | 실제 계정 `preflight = FAIL_CLOSED` (잔여량·추가 과금 차단 `UNVERIFIED`) |
| `R2-M01~M03` MINOR 3건 교정 | `04-R2-MINOR-CORRECTIONS.md` | **7건 전건 PASS** | 문서 교정 완료(기존 제출본 무수정) |
| TRACK A `HK-E02-B` App 권한 | `03-HK-E02-B-APP-PERMISSIONS.json/.md` | **5건 전건 PASS** (증빙 정합) | **`PARTIAL / MITIGATION_REQUIRED`** — App 자체가 조직 쓰기 권한 보유 |
| 민감정보 스캔 | `src/sensitive_scan.py` → `05-SENSITIVE-SCAN.json` | **4건 중 3 PASS + 1건은 생성 전 skip → 생성 후 사후 검증 PASS** | **`PASS_0_HITS`** (패턴 20종 = boolean 키 20개) |

**테스트 실행**: `python3 tests/run_all.py` → `total=150 passed=149 failed=0 errors=0 skipped=1 verdict=SYNTHETIC_PASS` (Python 3.12.16, 오프라인). skip 1건은 `05-SENSITIVE-SCAN.json` 생성 전에 도는 `SCAN-P03`이며, 생성 후 별도 사후 검증에서 `PASS_0_HITS`·20:20 1:1 일치를 확인했다. 로그: `logs/run-20270101T182657.log`, `logs/test-results.json`.

---

## 2. `R2-B01` — 감시·수집·증거 실제 격리 (`src/isolation.py`)

### 2.1 구현

1. **경로 분리 검증기** `validate_path_separation(spec)`
   - 감시 경로(`watch_paths`: `to-codex`, `from-muse` 상당) vs 파일럿 루트(`input`, `request_slot`, `auditor_output`, `result_slot`, `evidence_store`, `collector_scratch`)의 어느 방향 겹침도 `PILOT_OVERLAPS_WATCH`.
   - 상대경로·NUL·`..` 탈출은 어휘 정규화 전에 `PATH_NOT_ABSOLUTE` / `PATH_TRAVERSAL`로 차단.
   - 파일럿 리소스끼리 겹치면 `PILOT_ROOT_NOT_DISTINCT` (특히 `evidence_store` ↔ `result_slot`/`auditor_output`).
   - 역할별 쓰기 루트 규칙: 감사자는 `auditor_output`만, 수집기는 `result_slot`·`evidence_store`·`collector_scratch`만, 개발자(PICKLE)는 `request_slot`만, watcher는 파일럿 경로 0·감시 경로만.
   - **v14.35 `R2-B01` 교정을 주장 차단으로 강제**: OS 강제 없이 `/tmp` 쓰기 불가를 주장하면 `WATCHER_TMP_DENIAL_UNPROVEN`; OS 강제 없이 `watch_pilot_directory_write_denied: PROVEN` 주장 시 `UNPROVEN_OS_BOUNDARY_CLAIM`; 동일 OS 계정인데 chmod만으로 권한 독립성 `PASS` 주장 시 `CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN`; `watch.log` 신규 0줄을 실행 부재 증거로 쓰면 `WATCH_LOG_NOT_PROOF`.
   - 유효 spec도 `boundary_notes`에 `WATCHER_TMP_ACCESS=UNVERIFIED`, `OS_BOUNDARY=UNVERIFIED_OPERATIONAL_BOUNDARY`를 남기고 `verdict_scope: SYNTHETIC_ONLY_OPERATIONAL_BOUNDARY_UNVERIFIED`.
2. **역할/권한 매트릭스** `RECOMMENDED_MATRIX` (v14.35 §4.2 권고 구조 그대로) · `validate_access_matrix` · `authorize` · `record_finalized_result`
   - 감사자: 결과 내용을 `auditor_output_channel`로만 출력, 확정 결과 슬롯·독립 증거는 직접 쓰기 0.
   - 수집기: 사건별 **최초 기록(`first_record`)만**, 덮어쓰기·변경·삭제 불가.
   - PICKLE: 요청 생성·읽기만, 확정 결과·증거·감사자 출력 채널 쓰기 0.
   - watcher: 파일럿 자원 권한 전부 0.
   - 교차 사건 쓰기(`CROSS_CASE_WRITE_DENIED`)와 확정 기록 덮어쓰기(`FINALIZED_RECORD_OVERWRITE_DENIED`) 차단.
3. **메시지 식별 체인 10필드** `validate_message_chain(messages, expected_case_id)`
   - 필드: `case_id`(사건 식별) · `message_id` · `parent_message_id` · `sequence` · `sender_role` · `receiver_role` · `payload_sha256`(정규 JSON SHA-256) · `created_at` · `received_at` · `processing_state`. 10필드 외 필드는 `UNKNOWN_FIELD`로 차단.
   - 역할 방향은 `PICKLE→AUDITOR`(요청) → `AUDITOR→COLLECTOR`(감사자 출력) → `COLLECTOR→PICKLE`(전달) 순환만 허용 — **감사자→PICKLE 직접 결과 전달 차단**.
   - 순번 중복·역전·건너뜀, 부모 불일치·미존재·루트 부모, 재전송(중복 `message_id`), 페이로드 변조(해시 불일치), 교차 사건 메시지 삽입, 수신<생성 시각, 정의 외 처리 상태를 각각 `FAIL_CLOSED`.

### 2.2 부정시험 (44건 전건 차단 확인)

대표 코드: `PILOT_OVERLAPS_WATCH`, `PATH_TRAVERSAL`, `PATH_NOT_ABSOLUTE`, `PILOT_ROOT_NOT_DISTINCT`, `AUDITOR_WRITE_OUTSIDE_OUTPUT`, `DEVELOPER_WRITES_FORBIDDEN_TARGET`, `COLLECTOR_WRITES_FORBIDDEN_TARGET`, `WATCHER_WRITES_PILOT`, `WATCHER_ACCESS_PILOT`, `WATCHER_TMP_DENIAL_UNPROVEN`, `UNPROVEN_OS_BOUNDARY_CLAIM`, `CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN`, `WATCH_LOG_NOT_PROOF`, `AUDITOR_DIRECT_WRITE_FORBIDDEN`, `DEVELOPER_WRITE_FORBIDDEN`, `COLLECTOR_OVERWRITE_FORBIDDEN`, `WATCHER_PERMISSION_FORBIDDEN`, `ROLE_ACTION_DENIED`, `CROSS_CASE_WRITE_DENIED`, `FINALIZED_RECORD_OVERWRITE_DENIED`, `MISSING_FIELD`, `PAYLOAD_HASH_MISMATCH`, `DUPLICATE_MESSAGE_ID`, `DUPLICATE_SEQUENCE`, `SEQUENCE_GAP`, `SEQUENCE_OUT_OF_ORDER`, `CROSS_CASE_MESSAGE`, `PARENT_MISMATCH`, `UNKNOWN_PARENT`, `ROLE_PAIR_NOT_ALLOWED`, `RECEIVED_BEFORE_CREATED`, `INVALID_PROCESSING_STATE`, `UNKNOWN_FIELD`, `ROOT_PARENT_NOT_NULL`.

### 2.3 정직한 한계 — `SYNTHETIC_PASS` vs `UNVERIFIED_OPERATIONAL_BOUNDARY`

- 이 검증기는 **가상 경로 spec과 합성 메시지**만 판정한다. 실제 Linux 권한·계정·마운트 강제는 실측하지 않았다.
- 현재 실환경 전제: `codex-watch.service`와 파일럿이 **동일 `opc` 계정** · `watch_explicit_workspace_roots = 4` · `watch_tmp_effective_write_access = UNVERIFIED` · `watch_pilot_directory_write_denied = NOT_PROVEN`.
- `chmod 700/400`·소유권만으로 권한 독립성을 PASS로 기록하지 않는다. `watch.log` 신규 0줄도 실행 부재의 증거가 아니다.
- 실환경 통과 요건은 v14.35 §5.3 최소 해결책(감사 전용 OS 계정·OS 수준 격리·별도 격리 환경 중 실제 강제 1개)의 별도 승인·실측이다.

---

## 3. `R2-B02` — 분석·텔레메트리·비인가 외부 전송 통제 (`src/transmission_guard.py`)

### 3.1 구현

- `evaluate_policy(policy)` — 다음 중 하나라도 어긋나면 `FAIL_CLOSED`:
  - `analytics`·`telemetry`·`otel`·`error_reporting`·`usage_tracking` 각각이 **`explicit: true` + `enabled: false`**로 명시돼 있지 않으면 `*_POLICY_MISSING` / `*_NOT_EXPLICIT` / `*_ENABLED` (**설정 부재 = 비활성 아님**).
  - 설치 버전 유효 설정 출처 미확인 → `EFFECTIVE_CONFIG_UNVERIFIED`.
  - 비-Git 격리: `is_git_repo: false` · `.git` 부재 · `--skip-git-repo-check` → 위반 시 `GIT_REPO_NOT_ISOLATED:*`.
  - 비밀 파일 제외: `.env`·키 파일 존재 수·비밀 패턴 검출 수가 0이 아니면 `SECRET_FILE_PRESENT:*`; 제외 규칙 목록(`.env`, `.env.*`, `*.pem`, `*.key`, `auth.json`, `.npmrc`, `.netrc`, `id_*`) 누락 시 `SECRET_EXCLUSION_RULE_MISSING:*`.
  - egress: `mode: deny_by_default` + 비어 있지 않은 허용목록. 허용목록 항목은 `https`·포트 443·정확 호스트만(와일드카드 `ALLOWLIST_WILDCARD_FORBIDDEN`, IP 리터럴 `ALLOWLIST_IP_LITERAL_FORBIDDEN`, localhost `ALLOWLIST_LOCALHOST_FORBIDDEN`, http `ALLOWLIST_SCHEME_NOT_HTTPS`).
  - 감사 하위 프로세스 네트워크 차단(`subprocess_network_allowed: false`) · 출력·오류 비밀 검사 강제(`output_secret_scan_required: true`) 미충족 시 차단.
- `check_egress(policy, destination)` — 정책 미충족이면 `EGRESS_DENIED_POLICY_INVALID`; 허용목록 **정확 일치** 목적지에만 `PASS`, 그 외 `DESTINATION_NOT_ALLOWLISTED`(접미사 위장 도메인·IP 리터럴·비https·포트 혼입 호스트 포함 전부 차단).
- `scan_outbound_text(policy, text)` — 오류·출력 메시지의 API 키·Bearer 토큰·비밀번호 대입·이메일 등을 전송 전 검출해 `OUTBOUND_SECRET_RISK`(원문 미반환·`masked: true`).

### 3.2 부정시험 (36건 전건 차단 확인)

`POLICY_MISSING` · `ANALYTICS_POLICY_MISSING` · `ANALYTICS_ENABLED` · `ANALYTICS_NOT_EXPLICIT` · `TELEMETRY_ENABLED`(미지정/활성) · `OTEL_ENABLED` · `USAGE_TRACKING_ENABLED` · `ERROR_REPORTING_ENABLED` · `EFFECTIVE_CONFIG_UNVERIFIED` · `GIT_REPO_NOT_ISOLATED:*`(3) · `SECRET_FILE_PRESENT:*`(3) · `SECRET_EXCLUSION_RULE_MISSING` · `EGRESS_POLICY_MISSING` · `EGRESS_MODE_NOT_DENY_BY_DEFAULT` · `ALLOWLIST_EMPTY` · `ALLOWLIST_WILDCARD_FORBIDDEN` · `ALLOWLIST_SCHEME_NOT_HTTPS` · `ALLOWLIST_PORT_NOT_ALLOWED` · `ALLOWLIST_IP_LITERAL_FORBIDDEN` · `ALLOWLIST_LOCALHOST_FORBIDDEN` · `SUBPROCESS_NETWORK_NOT_BLOCKED` · `OUTPUT_SECRET_SCAN_NOT_ENFORCED` · `DESTINATION_NOT_ALLOWLISTED`(2) · `SCHEME_NOT_ALLOWED` · `IP_LITERAL_DESTINATION_DENIED` · `DESTINATION_INVALID` · `EGRESS_DENIED_POLICY_INVALID` · `OUTBOUND_SECRET_RISK`(3).

### 3.3 정직한 한계

- 오프라인 정책 판정기다. 설치된 `codex-cli 0.178.0`의 실제 유효 텔레메트리·오류 보고 동작과 실제 egress 차단(방화벽·독립 차단 계층)은 이 환경에서 실측·배치하지 않았다 → `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED`, `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED`.
- v14.35 §6.2 최소 조건 5가지 중 이번 구현이 다루는 것은 "명시적 비활성 정책·비-Git 격리·비밀 파일 제외·허용목록 판정·오류/출력 비밀 검사"의 **오프라인 검증기**까지이며, 실행 환경에서의 유효 설정 실측은 별도 단계다.

---

## 4. `R2-B03` — 사전 `$0` 추가 과금 차단·집행 가능한 사용량 한도 (`src/budget_guard.py`)

### 4.1 구현

- **용어 구분**: task(업무 단계) ↔ invocation(호출) ↔ metered request(계량 서비스 요청). 시험 B03-P04는 업무 단계 1회에서 계량 요청 3건이 별도 누적됨을 확인한다.
- **`preflight(contract, account_state)`** — 다음 중 하나라도 어긋나면 실행 전 `FAIL_CLOSED`:
  - `additional_charge_ceiling_microusd` 미지정 또는 `!= 0` → `ADDITIONAL_CHARGE_CEILING_MISSING` / `ADDITIONAL_CHARGE_CEILING_NONZERO`.
  - 업무 단계 상한(`max_cases`, `max_initial_audit_tasks`, `max_auditor_review_tasks`, `max_developer_responses`, `max_recovery_checks`, `max_second_line_reviews`) 누락·비정상 → `INVALID_LIMIT:*`; `automatic_retries != 0` → `AUTOMATIC_RETRIES_NOT_ZERO`.
  - HK 결정 항목 `max_model_service_requests` · `max_total_usage` · `max_elapsed_seconds` · `max_output_volume` 미정 → `LIMIT_UNDECIDED_PENDING_HK:*`.
  - 집행 수단 5종(`pre_run_charge_block_enforced`, `hard_elapsed_termination_enforced`, `output_cap_enforced`, `usage_metering_verified`, `single_use_approval_enforced`) 미검증 → `ENFORCEMENT_CAPABILITY_UNVERIFIED:*`.
  - 계정 상태: 잔여량 `UNVERIFIED`/0 → `REMAINING_USAGE_UNVERIFIED`/`EXHAUSTED`; 추가 과금 차단 미확인 → `ADDITIONAL_COST_CONTROL_UNVERIFIED`; 미확인 청구액을 0으로 기록 → `ACTUAL_BILLING_MUST_BE_NULL_PRERUN`; 동시 계정 사용 불명 → `CONCURRENT_ACCOUNT_USAGE_UNVERIFIED`; 사용량 귀속 미검증 → `USAGE_ATTRIBUTION_UNVERIFIED`.
- **`BudgetGuard`** — 단일 승인 소비(`APPROVAL_ALREADY_CONSUMED`), 사건 상한(`CASE_LIMIT_EXCEEDED`/`CASE_DUPLICATE`), 업무 단계 상한(`TASK_LIMIT_EXCEEDED:*`), 재시도 금지(`RETRY_FORBIDDEN` — 3연속 재시도 폭주 전건 차단, 한도 불변), 동시 호출 금지(`INVOCATION_CONCURRENCY_EXCEEDED`), 호출 종료 계량에서 계량 요청 수 미확인 → `METERED_REQUESTS_UNKNOWN` + 상태 `INCOMPLETE`, 캐시 > 전체 → `INVALID_TOKEN_BREAKDOWN`, 누적 초과 시 `MODEL_SERVICE_REQUESTS_EXCEEDED` / `TOTAL_USAGE_EXCEEDED` / `ELAPSED_LIMIT_EXCEEDED` / `OUTPUT_VOLUME_EXCEEDED`.
- **토큰 산정 기준(R2-M01)**: `token_breakdown(4,417,695, 4,281,416)` → 비캐시 **136,279**, 캐시 비중 **96.92%**. `max_total_usage`는 **비캐시 입력 누적**으로만 비교한다(시험 B03-N26: 전체 입력 4.4M이라도 비캐시 136,279면 한도 내, B03-N27: 비캐시 초과면 차단).
- **상태 분류** `classify_outcome` (v14.35 §9.3): 비인가 쓰기·민감정보 전송 의심·입력 변경 흔적 → `INCIDENT_BLOCKED`; 승인 만료·시간 초과 → `STOPPED`; 승인 중복 불명확 → `INCOMPLETE`+`uncertain_preserved`; 사용량 미확인+정상 출력 → `INCOMPLETE`; 원장 기록 실패+결과 확보 → `INCOMPLETE`; 시작된 사건은 어떤 경우에도 `REFUSED_BEFORE_START`로 하향 금지; 신호 불충분은 `COMPLETED_REVIEW_REQUIRED`(자동 `PILOT_ACCEPTED` 금지).

### 4.2 실제 상태 반영 — 운영 `preflight`는 `FAIL_CLOSED`

```
business_remaining_usage = UNVERIFIED
business_additional_cost_control = UNVERIFIED
actual_billing_microusd = null
concurrent_account_usage = UNKNOWN
```
→ 현재 실제 계정 상태를 그대로 넣으면 `preflight`가 **`FAIL_CLOSED`**다(시험 B03-N01: `REMAINING_USAGE_UNVERIFIED`, `ADDITIONAL_COST_CONTROL_UNVERIFIED`, `CONCURRENT_ACCOUNT_USAGE_UNVERIFIED`, `USAGE_ATTRIBUTION_UNVERIFIED`). 합성 "검증 완료" 픽스처의 통과(B03-P03)는 계약·집행기 로직 검증용일 뿐 실제 실행 가능 판정이 아니다.

### 4.3 부정시험 (40건 전건 차단 확인)

`REMAINING_USAGE_UNVERIFIED`/`EXHAUSTED` · `ADDITIONAL_COST_CONTROL_UNVERIFIED` · `ADDITIONAL_CHARGE_CEILING_NONZERO`/`MISSING` · `LIMIT_UNDECIDED_PENDING_HK:*`(4) · `AUTOMATIC_RETRIES_NOT_ZERO` · `ENFORCEMENT_CAPABILITY_UNVERIFIED:*` · `ACTUAL_BILLING_MUST_BE_NULL_PRERUN` · `CONCURRENT_ACCOUNT_USAGE_UNVERIFIED` · `USAGE_ATTRIBUTION_UNVERIFIED` · `INVALID_LIMIT` · `CASE_LIMIT_EXCEEDED` · `CASE_DUPLICATE` · `TASK_LIMIT_EXCEEDED` · `RETRY_FORBIDDEN`(3연속) · `APPROVAL_ALREADY_CONSUMED` · `CASE_NOT_OPEN` · `UNKNOWN_TASK_TYPE` · `MODEL_SERVICE_REQUESTS_EXCEEDED` · `METERED_REQUESTS_UNKNOWN` · `TOTAL_USAGE_EXCEEDED` · `ELAPSED_LIMIT_EXCEEDED` · `OUTPUT_VOLUME_EXCEEDED` · `INVALID_TOKEN_BREAKDOWN` · `INVOCATION_CONCURRENCY_EXCEEDED` · `INVOCATION_NOT_IN_FLIGHT` · 상태 분류 8종(위 §4.1).

### 4.4 정직한 한계

- 합성 장부에 대한 집행기다. 실제 ChatGPT Business 계정의 잔여량·추가 구매/자동 충전 경로·포함 사용량 소진 시 무과금 중지 여부는 오프라인에서 확인할 수 없다 → `BUSINESS_REMAINING_USAGE = UNVERIFIED`, `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`, `actual_billing_microusd = null`.
- 서비스 요청 횟수의 직접 강제 가능성(CLI 0.178.0)은 여전히 미확인이며, `max_model_service_requests`·`max_total_usage`·`max_elapsed_seconds`·`max_output_volume`은 HK 결정 항목으로 남는다(미정이면 `preflight`가 차단).

---

## 5. `R2-M01~M03` 교정 (`04-R2-MINOR-CORRECTIONS.md`)

| ID | 교정 내용 | 검증 |
|---|---|---|
| `R2-M01` | `input 신규 4,417,695` → 전체 입력 4,417,695 · 캐시 4,281,416 · **비캐시 136,279(96.92%)**; 한도 산정은 비캐시 입력 기준 | M01 3건 PASS, B03-N26/N27 |
| `R2-M02` | "비밀값 패턴 8종" → **7종**(R2 JSON `pattern_boolean_check` 불리언 키 7개와 1:1), 8번째는 기록 없음 `UNVERIFIED`; 이 패키지 스캔은 20종 = boolean 키 20개 1:1 | M02 2건 PASS, SCAN 4건 |
| `R2-M03` | 카드 M04 추적표 `01` §5 → **`01` §2 항목 5(스캔·체크섬)** (`01`은 §1~§4 구성, §5 부재) | M03 2건 PASS |

---

## 6. TRACK A — `HK-E02-B` Pickle App 실제 설치 권한 (`03-HK-E02-B-APP-PERMISSIONS.json/.md`)

- HK 직접 UI 캡처 2027-01-01 ~18:22 KST · 원본 스크린샷 미포함·익명화 JSON/MD만 수록.
- 관측: App `Pickle`(Installed 2 hours ago, Developed by `pickle-com`) · Read `checks`, `commit statuses`, `metadata` · **Read and write `actions`, `code`, `issues`, `pull requests`** · Repository access **`All repositories`**.
- 의미: App 자체가 조직 수준 쓰기 권한을 보유 → "비-HK 쓰기 권한 0"으로는 닫을 수 없음 → **`HK-E02-B = PARTIAL / MITIGATION_REQUIRED`**. 조직 `Actions: Disable` 정책과 별개. 통제 선택지: Pickle 내부 통제 / GitHub App 저장소·권한 축소 / 실행 직전 재확인(`HK-E04` 연계). 설정 변경·GitHub 쓰기 0회.
- `HK_E02 = PARTIAL`, `HK_E04 = PENDING_AFTER_AUTHORIZATION` 유지.

---

## 7. 합성 vs 실환경 — 검증한 것과 검증하지 못한 것

| 구분 | 상태 |
|---|---|
| 격리·권한·메시지 체인 검증기 로직(합성 spec·합성 메시지) | **검증(SYNTHETIC_PASS, 49건)** |
| 전송 통제 정책 판정기 로직(합성 policy) | **검증(SYNTHETIC_PASS, 39건)** |
| 예산 가드·preflight 로직(합성 계약·계정 상태) | **검증(SYNTHETIC_PASS, 46건)** |
| MINOR 3건 교정 문안·패키지 스캔 | **검증(7건 + 4건)** |
| 실제 OS 계정 분리·`/tmp` 유효 쓰기 차단·`codex-watch` 격리 강제 | **미검증 — `UNVERIFIED_OPERATIONAL_BOUNDARY`** |
| `codex-cli 0.178.0` 실제 유효 분석·텔레메트리 설정, 실제 egress 차단 | **미검증 — `UNVERIFIED` / `NOT_DEPLOYED`** |
| ChatGPT Business 잔여량·추가 과금 차단·실제 청구액 | **미검증 — `UNVERIFIED` / `actual_billing_microusd = null`** |
| 실제 감사 입력(1,440파일·712MB DB) 민감정보 스캔 | **미검증 — `UNVERIFIED`** (패키지 스캔 `PASS_0_HITS`는 공개 메타데이터·코드 한정) |
| 실제 FIELD-PILOT 실행·외부 AI 감사 호출·CORE-01~05 실행 검증 | **미수행 — `EXECUTION: BLOCKED`, `CORE_VERIFIED = 0/5`** |

### 이번 패키지 범위 밖(미구현으로 표기)

v14.35 §14.3 묶음 작업 중 이번 범위는 `R2-B01~B03` 실행 통제 오프라인 구현·합성 실증과 `R2-M01~M03` 교정, TRACK A `HK-E02-B` 증빙까지다. 다음은 이번 패키지에 포함하지 않았으며 **미구현**이다: B-03 입력·지시문 핀 결속, B-10 합성 무중계 왕복(실 송수신), B-11 사고·복구 시험, B-12 HK 최종 결정 카드 갱신, §14.4 반례 시험 중 실환경 항목(감시기 파일럿 자료 접근 가능성 실측, 승인 만료와 실행 진행 겹침 실측 등), 실제 비공개 대조군·PRE-A 28개·HK-D7.

---

## 8. 산출물·검증

- 산출물 경로: `/workspace/downloads/iaas-core-field-pilot-01-exec-ready-20270101/` (로컬 완성 패키지, **`rhk103/DART-` push 보류**)
- `05-SENSITIVE-SCAN.json`: **`PASS_0_HITS`**, `total_hits: 0`, `patterns_checked_count: 20 == pattern_boolean_key_count: 20`, `pattern_count_boolean_keys_one_to_one: true`
- `SHA256SUMS.txt`: 자기 제외 전 항목 `sha256sum -c` **OK** (검증 결과는 최종 보고에 기재)
- 외부 효과: 신규 외부 AI 감사 호출 0 · 운영 VM 변경 0 · `codex-watch.service` 정지/재시작/수정 0 · GitHub 쓰기·워크플로 실행 0 · 비용 발생 0 · 기존 R2 제출본 9파일 무수정
