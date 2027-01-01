# 01 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01` 오프라인 구현·합성 실증 검토 요청 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101`)

- 회신 대상: Astra **Handover v14.35** (「ASTRA 독립 기술검토 보고서 — IAAS TRACK A+B 통합 종결 심사」, 기준 시각 2027-01-01 17:59:41 KST · 원문 83,909 B / 2,093줄 · sha256 `cdf67c13a46f9f55d4c9e32bdec00ed6ff7d89483df7c61f03ca830c327aa927`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101` · 권고 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상위 기준: 부모 커밋 `899948ff826afe0a41d8d64c7482ec4df5ebd871` (R2 제출 커밋 = v14.35 검토 커밋) · 기존 제출본 `iaas-core-field-pilot-01-r2-20270101/` **원본 무수정 유지**
- 상태: **OFFLINE_IMPLEMENTATION_AND_SYNTHETIC_TESTS_ONLY · `SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `dg3_authorized: false` · `dg4~dg6: false` · `ab20_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `PRE_B: NOT_RUN` · `HK_D7: NOT_ISSUED` · `REAL_663: NOT_RUN` · `EXECUTION: BLOCKED` · `additional_charge_ceiling_microusd = 0` · `actual_billing_microusd = null` · 신규 외부 AI 감사 호출 0회 · `codex-watch.service` 정지/재시작/수정 0회 · 운영 VM 변경 0회 · GitHub 쓰기·워크플로 실행 0회 · **`rhk103/DART-` push 보류(로컬 완성 패키지까지만 생성 — 진행 중 `D-03 Track D-DELTA`와 충돌 방지, 완료 후 메인이 순차 게시)**

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 v14.35 §14.3 권고 작업 `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01` 가운데 **`R2-B01~B03` 오프라인 구현·합성 시험**과 **`R2-M01~M03` MINOR 교정**, 그리고 **TRACK A `HK-E02-B` 실제 App 권한 관측 증빙**에 대한 기술 검토용이다. 승인 발급·실제 감사 실행·VM 권한 변경·비용 발생·제품 663건 실행을 요청하지 않는다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트(`iaas_only: true`, `d03_mixed: false`, `parent_iaas_commit: 899948ff…`, `approval_issued: false`, 파일 목록·해시, 합성 vs 운영 판정 상태) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-REPORT.md` | `R2-B01~B03` 구현·시험 결과, `R2-M01~M03` 교정, **합성 통과 vs 실환경 미검증 경계 구분**, 남은 미확인 목록 |
| `03-HK-E02-B-APP-PERMISSIONS.json` / `.md` | TRACK A `HK-E02-B` **Pickle App 실제 설치 권한** 관측 증빙(HK 직접 UI 캡처 ~18:22 KST, 원본 스크린샷 미포함, 익명화 JSON·MD만) |
| `04-R2-MINOR-CORRECTIONS.md` | `R2-M01`(전체 vs 비캐시 입력)·`R2-M02`(패턴 수 = boolean 키 수 1:1)·`R2-M03`(M04 추적 섹션 참조) 교정 문안 |
| `src/` | `isolation.py`(R2-B01 경로 분리·권한 매트릭스·메시지 체인 10필드 검증기) · `transmission_guard.py`(R2-B02 명시적 비활성·비-Git·비밀파일 제외·egress 허용목록) · `budget_guard.py`(R2-B03 사전 $0 과금 차단·한도 집행기) · `sensitive_scan.py` · `common.py` |
| `tests/` | 긍정·부정 시험(`test_r2_b01_isolation.py`, `test_r2_b02_transmission.py`, `test_r2_b03_budget.py`, `test_minor_corrections.py`, `test_track_a_evidence.py`, `test_package_scan.py`) + 실행기 `run_all.py` |
| `logs/` | 실제 실행 로그(`run-*.log`, `test-results.json`) — 오프라인 `unittest` 실행 결과 |
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** (패턴 20종 = `pattern_boolean_check` 불리언 키 20개, 1:1 일치) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 (`sha256sum -c` 전건 OK) |

---

## 2. 검토·판정을 요청하는 항목

1. **`R2-B01` — 감시·수집·증거 실제 격리 오프라인 구현·합성 실증 (`src/isolation.py`, `tests/test_r2_b01_isolation.py`)**
   - 합성 하네스로 ① 파일럿 작업/증거 경로(`evidence_store`)와 `codex-watch` 감시 경로 분리, ② `access_matrix` 역할/권한 경계(감사자 결과 슬롯 직접 쓰기 금지, 수집기 최초 기록·덮어쓰기 차단, PICKLE 단독 변경·삭제 금지, watcher 권한 0), ③ 메시지 식별 체인 10필드(`case_id`·`message_id`·`parent_message_id`·`sequence`·`sender_role`·`receiver_role`·`payload_sha256`·`created_at`·`received_at`·`processing_state`) 검증기를 구현하고 부정시험(경로 탈출·교차 쓰기·재전송·변조·중복 `sequence`·교차 사건 삽입·수집기 우회 직접 전달 등)으로 차단을 확인했습니다.
   - v14.35 §16 `R2-B01` 필수 교정을 코드가 **주장 단계에서 차단**합니다: `/tmp` 쓰기 불가 단정 금지(`WATCHER_TMP_DENIAL_UNPROVEN`), 동일 `opc` 소유권·chmod만으로 권한 독립성 PASS 금지(`CHMOD_INDEPENDENCE_CLAIM_FORBIDDEN`), `watch.log` 신규 0줄을 실행 부재 증거로 사용 금지(`WATCH_LOG_NOT_PROOF`).
   - **정직한 한계**: 실제 OS/VM 경계는 검증하지 않았습니다 → 판정은 **`SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY`**(동일 `opc` 계정, `codex-watch`의 `/tmp` 유효 쓰기 권한 `UNVERIFIED`, `watch_pilot_directory_write_denied = NOT_PROVEN`). 실환경 격리 강제는 별도 승인·실측 대상입니다.

2. **`R2-B02` — 분석·텔레메트리·비인가 외부 전송 통제 오프라인 구현·합성 실증 (`src/transmission_guard.py`, `tests/test_r2_b02_transmission.py`)**
   - **설정 부재 = 비활성화 아님**을 반영해, `analytics`·`telemetry`·`otel`·`error_reporting`·`usage_tracking` 5종의 **명시적 비활성 정책(`explicit: true`, `enabled: false`)** 미지정 시 `FAIL_CLOSED`, 비-Git 격리(`is_git_repo: false`, `.git` 부재, `--skip-git-repo-check`) 위반 시 `FAIL_CLOSED`, `.env`/키 파일 존재·비밀 패턴 검출 시 `FAIL_CLOSED`, egress `deny_by_default`+허용목록(https·443·정확 호스트, 와일드카드·IP 리터럴·localhost 금지) 외 목적지 `FAIL_CLOSED`, 하위 프로세스 네트워크 차단·출력/오류 비밀 검사 미강제 시 `FAIL_CLOSED`, 오류 메시지 내 비밀값·이메일 검출 시 전송 전 차단(원문 미반환)을 구현·부정시험으로 확인했습니다.
   - **정직한 한계**: 오프라인 정책 판정기이며 설치된 `codex-cli 0.178.0`의 실제 유효 텔레메트리 동작과 실제 egress 차단은 이 환경에서 실측하지 않았습니다 → `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED`, `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED`.

3. **`R2-B03` — 사전 `$0` 추가 과금 차단·집행 가능한 사용량 한도 오프라인 구현·합성 실증 (`src/budget_guard.py`, `tests/test_r2_b03_budget.py`)**
   - 업무 단계(task) vs 실제 서비스 요청(metered request) 구분(1회 호출에 계량 요청 3건 별도 집계), `max_cases: 1` · `max_initial_audit_tasks: 1` · `max_auditor_review_tasks: 1` · `max_developer_responses: 1` · `max_recovery_checks: 1` · `max_second_line_reviews: 1` · `automatic_retries: 0` · `additional_charge_ceiling_microusd: 0` · 토큰(`max_total_usage`, **비캐시 입력 기준**)·시간(`max_elapsed_seconds`)·출력(`max_output_volume`)·요청(`max_model_service_requests`) 상한 집행기와 실행 전 `preflight`를 구현했습니다.
   - 부정시험 전건 `FAIL_CLOSED`: 한도 초과·재시도 폭주(3연속 `RETRY_FORBIDDEN`)·동일 승인 재소비·과금 상한 `>0`·`UNVERIFIED` 잔여량/추가 과금 차단·동시 계정 사용 불명·귀속 미검증·시간/출력/요청/토큰 초과·캐시 입력 > 전체 입력·계량 요청 수 미확인(`INCOMPLETE` 보존).
   - **현재 실제 상태 반영**: `BUSINESS_REMAINING_USAGE = UNVERIFIED`, `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`, `actual_billing_microusd = null`, `CONCURRENT_ACCOUNT_USAGE = UNKNOWN` → **실제 계정에 대한 `preflight`는 `FAIL_CLOSED`**(시험 B03-N01). 합성 '검증 완료' 픽스처의 통과는 `SYNTHETIC_PASS`로만 표기하며 실제 실행 승인이 아닙니다.

4. **TRACK A — `HK-E02-B` Pickle App 실제 설치 권한 관측 (`03-HK-E02-B-APP-PERMISSIONS.json/.md`)**
   - HK 직접 UI 캡처(2027-01-01 ~18:22 KST, 원본 스크린샷 미포함·익명화 사실만): App `Pickle`(Developed by `pickle-com`) · Read `checks`, `commit statuses`, `metadata` · **Read and write `actions`, `code`, `issues`, `pull requests`** · Repository access **`All repositories`**.
   - 정직한 의미: `Pickle` App 자체가 조직 수준에서 `actions`·`code`·`issues`·`pull requests` 쓰기 권한을 보유하므로 "비-HK 쓰기 권한 0"으로는 닫을 수 없습니다 → **`HK-E02-B = PARTIAL / MITIGATION_REQUIRED`**(조직 `Actions: Disable` 정책과 별개, Pickle 내부 통제 및/또는 향후 GitHub App 저장소·권한 축소 또는 실행 직전 확인 필요). 설정 변경·GitHub 쓰기 0회. `HK_E02 = PARTIAL`, `HK_E04 = PENDING_AFTER_AUTHORIZATION` 유지.

5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(토큰·키·이메일·실명·공인 IP·회사 식별정보 0건, 패턴 20종 = `pattern_boolean_check` 불리언 키 20개 1:1 일치), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK. **스캔 범위는 이 공개 메타데이터·코드 패키지에 한정**되며 실제 감사 입력 1,440파일·712MB DB 사본의 민감정보 검증 완료를 의미하지 않습니다(실제 입력 스캔 `UNVERIFIED`, FIELD-PREP-M04 승계).

6. **`R2-M01~M03` 비차단 MINOR 3건 교정 (`04-R2-MINOR-CORRECTIONS.md`)**
   - `R2-M01`: 전체 입력 4,417,695 · 캐시 입력 4,281,416 · **비캐시 입력 136,279(캐시 비중 96.92%)**로 용어·산정 기준 교정(전체 입력을 신규 입력으로 사용 금지, 한도 산정은 비캐시 입력 기준 — 시험 B03-N26).
   - `R2-M02`: "비밀값 패턴 8종" → **7종**(`auth_token_assignment`, `openai_style_key`, `bearer_token`, `github_token`, `private_key_block`, `ipv4_literal`, `email_address`)으로 정정하고 R2 JSON `pattern_boolean_check` 불리언 키 7개와 1:1 일치시킴. 별도 8번째 패턴은 기록이 없어 `UNVERIFIED`로 둠. 이 패키지 `05-SENSITIVE-SCAN.json`은 패턴 20종 = 불리언 키 20개 1:1.
   - `R2-M03`: 카드 M04 추적표의 `01` §5 참조 → **`01` §2 항목 5(스캔·체크섬)**로 정정(`01`은 §1~§4 구성이며 §5 부재).

7. **경계·미확인 유지** — 이 패키지 작성에서 신규 외부 AI 감사 호출·운영 VM 변경·`codex-watch.service` 변경·GitHub 쓰기·워크플로 실행·비용 발생은 0회이며, `rhk103/DART-` push는 하지 않았습니다(로컬 완성 패키지). `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `IN_4_VERIFIED = false` 유지. `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01`의 나머지 권고 작업(B-03 입력·지시문 핀, B-10 합성 무중계 왕복 실송수신, B-11 사고·복구 시험 등)은 이번 패키지 범위 밖이며 미구현으로 표기합니다.

---

## 3. 경계 상태 (요약)

```text
iaas_only = true
d03_mixed = false

approval_issued = false
dg3_authorized = false
dg4_authorized = false
dg5_authorized = false
dg6_authorized = false
ab20_authorized = false
field_pilot_authorized = false
in_4_verified = false

HK_E01 = CLOSED
HK_E02-A = CLOSED
HK_E02-B = PARTIAL_MITIGATION_REQUIRED — Pickle App 실제 쓰기 권한(actions·code·issues·pull requests, All repositories) 관측
HK_E02-C = CLOSED
HK_E02 = PARTIAL
HK_E03 = CLOSED_BASELINE
HK_E04 = PENDING_AFTER_AUTHORIZATION

R2_B01 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / UNVERIFIED_OPERATIONAL_BOUNDARY
R2_B02 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / CLI_EFFECTIVE_TELEMETRY_UNVERIFIED
R2_B03 = IMPLEMENTED_OFFLINE / SYNTHETIC_PASS / BUSINESS_REMAINING_USAGE_UNVERIFIED
R2_M01_M03 = CORRECTED_IN_PACKAGE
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
dart_repo_push = DEFERRED_LOCAL_PACKAGE_ONLY
```

---

## 4. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101`, `approval_issued: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `R2_B01`·`R2_B02`·`R2_B03` 각각의 합성 구현 판정과 운영 경계 미검증 판정, `R2_M01`·`R2_M02`·`R2_M03` 교정 확인, `HK_E02-B` 재판정(PARTIAL/MITIGATION_REQUIRED 수용 여부와 남은 조치), 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·승인 소비·비용 확정·저장소 게시는 이 요청 범위가 아닙니다.
