# 06 — HK 최종 결정 카드 R1 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`)

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1`
- 기준 회신: Astra Handover **v14.36** (2027-01-01 19:01:37 KST · `reply-raw.txt` 79,778 B / 1,900줄 · sha256 `b0df35530abf47ca57b882b03ae60bb022b5d64aeeeac8e934fc914e7752cdb6`)
- 부모 커밋: `e46fa5e0edc75a9d3cb5f683ff5c09962e625c9c` · 이전 제출본 `iaas-core-field-pilot-01-exec-ready-20270101/` **원본 무수정 유지**
- 성격: **`DRAFT` — HK 결정 준비용 카드이며 승인 발급이 아니다.** 이 카드 자체로 어떤 실행·설정 변경·권한 변경도 승인되지 않는다.
- 경계: `iaas_only = true` · `d03_mixed = false` · `approval_issued = false` · `approval_consumed = false` · `field_pilot_authorized = false` · `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `EXECUTION = BLOCKED`
- 외부 효과: 신규 외부 AI 감사 호출 0회 · 운영 VM 변경 0회 · `codex-watch.service` 변경 0회 · GitHub 쓰기·App 변경·워크플로 0회 · `rhk103/DART-` push 없음(로컬 완성 패키지)

---

## 1. 검증값 (오프라인·합성 실증만 — 실환경 검증으로 승격 금지)

아래는 **오프라인 합성 시험(`python3 tests/run_all.py`, `SYNTHETIC_PASS`)**과 패키지 스캔에서 확인된 값이다. 실제 계정·운영 VM·외부 서비스에서의 유효성을 증명하지 않는다.

| 항목 | 검증 결과 | 근거 |
|---|---|---|
| `ER-N01` 권한 기준선·확정 기록 결속 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/isolation.py`, `src/store.py`, `tests/test_err_n01_binding.py` |
| `ER-N02` 비밀 검사 수치·단일 전송 경계 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/transmission_guard.py`, `tests/test_err_n02_transmission_boundary.py` |
| `ER-N03` 사전검사·승인·호출 단일 강제 경로 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/budget_guard.py`, `tests/test_err_n03_enforced_path.py` |
| `ER-N04` 사후 계량 vs 실행 중 강제 차단·단위 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/budget_guard.py`, `tests/test_err_n04_enforcement.py` |
| `ER-N05` 자동 `PILOT_ACCEPTED` 제거·사고 신호 우선·단조 보존 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/budget_guard.py`, `tests/test_err_n05_state.py` |
| `B-03` 입력 매니페스트·지시문 SHA-256 핀 | `IMPLEMENTED_OFFLINE_SYNTHETIC_PASS` | `src/input_pin.py`, `tests/test_b03_input_pin.py` |
| `B-10` 오프라인 합성 무중계 왕복(HK 중계 0회) | `IMPLEMENTED_OFFLINE_SYNTHETIC_PASS` | `src/synthetic_roundtrip.py`, `logs/roundtrip-trace.json`, `tests/test_b10_roundtrip.py` |
| `B-11` 중단·재시작·동시성·독립 복구 | `IMPLEMENTED_OFFLINE_SYNTHETIC_PASS` | `src/store.py`, `tests/test_b11_recovery.py` |
| `B-12` HK 최종 결정 카드 갱신 | 이 문서 | `tests/test_b12_decision_card.py` |
| `R2-M01` 산술·용어 교정(전체 입력 4,417,695 / 캐시 4,281,416 / 비캐시 136,279 / 96.92%) | `CLOSED_TERMINOLOGY_ONLY` 유지 | `04-R2-MINOR-CORRECTIONS.md` |
| `R2-M02`·`R2-M03` MINOR 교정 | `CLOSED` 유지 | `04-R2-MINOR-CORRECTIONS.md` |
| 패키지 민감정보 스캔 | **`PASS_0_HITS`** (패턴 20종 = 불리언 키 20개) | `05-SENSITIVE-SCAN.json` |
| 체크섬 | `SHA256SUMS.txt` 전건 OK | `sha256sum -c` |
| HK-E02-B Pickle App 실제 설치 권한 관측 | 관측 완료 — `actions`·`code`·`issues`·`pull requests` 쓰기, `All repositories` | `03-HK-E02-B-APP-PERMISSIONS.json/.md` |
| 오프라인 합성 왕복 자동 상태 | `COMPLETED_REVIEW_REQUIRED` (자동 `PILOT_ACCEPTED` 0건) | `logs/roundtrip-trace.json` |

검증값의 범위는 **이 공개 메타데이터·코드 패키지와 오프라인 합성 시험에 한정**된다.

---

## 2. 미검증값 (실환경 미확인 — 정직하게 분리)

아래 값은 실환경에서 확인되지 않았거나 적용되지 않았으므로 **실행 근거로 사용할 수 없다**.

```text
BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
CONCURRENT_ACCOUNT_USAGE = UNKNOWN
BUSINESS_ADDITIONAL_COST_METERING_EQUIVALENCE = UNVERIFIED

actual_billing_microusd = null
additional_charge_ceiling_microusd = 0

CLI_EFFECTIVE_TELEMETRY = UNVERIFIED
EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED
REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED

OS_BOUNDARY = UNVERIFIED
WATCHER_TMP_EFFECTIVE_WRITE_ACCESS = UNVERIFIED
WATCH_PILOT_DIRECTORY_WRITE_DENIED = NOT_PROVEN
SAME_OS_IDENTITY = REPORTED_TRUE
INDEPENDENT_EVIDENCE_STORE = NOT_VERIFIED

max_model_service_requests = null
max_total_usage = null
max_elapsed_seconds = null
max_output_volume = null

approval_issued = false
approval_consumed = false
field_pilot_authorized = false
PILOT_EXECUTION_READY = false
FIELD_PILOT_ACCEPTED = false
IN_4_VERIFIED = false

CORE_VERIFIED = 0/5
P01_P12_EXECUTION_VERIFIED = 0/12
PRE_A = NOT_RUN   (PRE_A_SATISFIED = 0/28)
PRE_B = NOT_RUN
HK_D7 = NOT_ISSUED
REAL_663 = NOT_RUN
EXECUTION = BLOCKED
```

- `B-03`·`B-10`·`B-11`의 통과는 오프라인 합성 환경 기준이며, 실제 운영 계정·독립 OS 계정·실제 외부 차단 계층·실제 비공개 대조군의 검증이 아니다.
- `BUSINESS_REMAINING_USAGE = UNVERIFIED` 등 Business 계정 값이 미확인인 동안 실제 계정 `preflight`는 **`FAIL_CLOSED`**다.
- 승인 상한 4종이 HK에 의해 확정(`null` → 값)되기 전까지는 실행 경로가 열리지 않는다.

---

## 3. 결정 A — IAAS 조직 Pickle App 완화 방향 (`HK_E02-B = PARTIAL_MITIGATION_REQUIRED`)

관측 사실(2027-01-01 ~18:22 KST, HK 직접 UI 캡처, 익명화): IAAS 조직(`rhk103-iaas-lab`)에 설치된 App `Pickle`(개발자 `pickle-com`)은 **Read and write: `actions`, `code`, `issues`, `pull requests`**, Repository access **`All repositories`**를 보유한다. 따라서 "비-HK 쓰기 권한 0"으로는 닫을 수 없다.
상태: `mitigation_authorized = false` · `app_suspended = NOT_CONFIRMED` · `settings_change_requested = false` · `github_changes = 0`

| 선택지 | 내용 | 장점 | 단점·전제 | 기대효과 |
|---|---|---|---|---|
| **A안 — 권고 (Astra v14.36 §5·§14)** | IAAS 전용 조직에 설치된 **Pickle App을 독립 실행 검증 기간 동안 일시중지**(`TEMPORARY_SUSPENSION_OF_PICKLE_APP_INSTALLATION_ON_IAAS_ORGANIZATION`) | 실행 중 제3자 쓰기 경로를 단일 조치로 제거 | 기존 조직 설치에 의존하는 정상 작업·워크플로 등록/복원 행위자 확인 필요 · **기존 프로젝트 계정 전체 권한 변경은 제외** · **App 완전 삭제는 제외** · 증거 보호 확인 전 자동 복원 금지 | 독립성 및 실행 중 변경 방지 근거 확보 |
| **B안 — 대안** | App 저장소 접근 범위를 조정해 `iaas-sim`, `iaas-evidence` 두 저장소를 모두 보호(허용 범위에서 제외) | 설치 자체는 유지 | 두 저장소만 존재하는 조직이면 선택 가능한 범위·실제 적용 가능성부터 확인 필요 | 두 저장소 보호가 실효적으로 확인될 때만 유효 |
| **C안 — 불권고** | 기존 쓰기 권한을 그대로 둔 채 내부 승인 절차와 실행 전후 확인만으로 종결 | 변경 없음 | 독립성·실행 중 변경 방지 근거 부족(실행 직전 재확인만으로 종결 금지) | 권고하지 않음 |

**A안 권고 절차(별도 HK 승인 전 실행 금지):**
1. IAAS 조직 설치에 의존하는 기존 정상 작업 확인.
2. 승인된 워크플로 등록·삭제·복원 행위자를 HK 승인 범위에 맞게 확정.
3. HK 별도 완화 결정(이 카드는 결정 요청이며 승인이 아니다).
4. 일시중지 적용 후 독립 접근 경계·쓰기 차단 실효 확인 및 대체 쓰기 경로 부재 확인.
5. 기준선 무결성 확인·독립 증거 보존.
6. 증거 보호 확인 전 자동 복원 금지, 충돌 접근 복원은 별도 결정.

---

## 4. 결정 B — 오프라인 구현 보완·통합시험 묶음(`EXEC-READY-01-R1`) 수용 여부

| 구분 | 내용 |
|---|---|
| 작업 ID | `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1` |
| 수정 | `ER-N01`~`ER-N05` |
| 통합 | `B-03`, `B-10`, `B-11`, `B-12` 및 기존 구성요소 |
| 시험 | 오프라인 합성 — 기존 150건 회귀 + 신규 표적 반례 전건 통과, skip 0 |
| 외부 AI 감사·실계정 사용·운영 VM·감시 서비스·GitHub 설정 변경 | 0회 (금지 유지) |
| 잔여 게이트 | 실환경 경계 미검증 항목은 §2에 그대로 유지 |

**결정 B 선택지:** ① R1 오프라인 결과 수용(실환경 검증은 별도 승인 단계로 분리) · ② 특정 항목 보완 요구 · ③ 보류.
`FIELD_PILOT` 승인·`EXECUTION` 개방은 이 결정에 포함되지 않으며 **별도 HK 승인**이 필요하다.

---

## 5. 잔여 안전 통제 (상위 4개 범주 유지 — 세부 5건과 중복 합산 금지)

| 상위 통제 | 현재 상태 | 다음 행동 |
|---|---|---|
| `R2-A01` App 실제 권한 | `MITIGATION_REQUIRED` | HK 결정 A |
| `R2-B01` 격리·수집·기록 | `SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` | ER-N01 보완 완료(오프라인) + 실제 OS 권한 경계 실측(별도 승인) |
| `R2-B02` 분석·텔레메트리·전송 통제 | `SYNTHETIC_PASS` / `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED` / `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED` | ER-N02 보완 완료(오프라인) + 실제 외부 차단 계층 배치(별도 승인) |
| `R2-B03` 비용·사용량·실행 통제 | `SYNTHETIC_PASS` / `BUSINESS_REMAINING_USAGE = UNVERIFIED` | ER-N03~05 보완 완료(오프라인) + 계정·상한 확정(결정 C) |

---

## 6. HK가 지금 결정할 사항

| 번호 | 결정 사항 | 선택지 | 미결정 시 상태 |
|---|---|---|---|
| 1 | **결정 A** — IAAS 조직 Pickle App 완화 방향 | A안(권고·일시중지) / B안(저장소 범위 조정) / C안(불권고) / 보류 | `HK_E02-B = PARTIAL_MITIGATION_REQUIRED` 유지 |
| 2 | **결정 B** — `EXEC-READY-01-R1` 오프라인 결과 수용 여부 | 수용 / 보완 요구 / 보류 | 오프라인 결과만 유지, 실행 차단 |
| 3 | 승인 상한 4종 확정 | `max_model_service_requests` · `max_total_usage` · `max_elapsed_seconds` · `max_output_volume`의 실제 값(승인 사용량 단위 `business_total_usage` 기준) | `null` = 미정 → **결정 전까지 `preflight`가 차단** |
| 4 | 실제 Business 계정 잔여량·추가 과금 차단 확인 주체·시점 | 별도 실측 승인 / 불가 시 실행 보류 | `BUSINESS_REMAINING_USAGE = UNVERIFIED` → 실행 차단 |
| 5 | `FIELD-PILOT` 승인 | 별도 승인 단위 (`HK-D7`, `PRE-A` 28개, `AB-20` 등) | `approval_issued = false` · `EXECUTION = BLOCKED` |

> 이 카드는 **결정 준비용 초안(`DRAFT`)**이며, 여기에 적힌 어떤 선택지도 자동으로 선택·집행되지 않는다.
> 실제 설정 변경·App 일시중지·권한 변경·워크플로 등록·실행·비용 발생은 모두 **별도의 HK 명시적 승인** 뒤에만 진행한다.

---

## 7. 근거 파일

`00-CASE-MANIFEST.json` · `01-REVIEW-REQUEST.md` · `02-REPORT.md` · `03-HK-E02-B-APP-PERMISSIONS.md/.json` · `04-R2-MINOR-CORRECTIONS.md` · `05-SENSITIVE-SCAN.json` · `logs/roundtrip-trace.json` · `logs/recovery-trace.json` · `logs/run-*.log` · `logs/test-results.json` · `src/` · `tests/` · `SHA256SUMS.txt`
