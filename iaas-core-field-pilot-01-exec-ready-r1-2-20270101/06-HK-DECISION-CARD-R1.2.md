# 06 — HK 최종 결정 카드 R1.2 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2`)

- 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2`
- 기준 회신: Astra Handover **v14.38** (2027-01-01 20:09:08 KST · `reply-raw.txt` 87,239 B / 1,956줄 · sha256 `5fb897c509a7227db179b6cb5e4c4e3896b82600219dc4aba07ee5b4a335f827`)
- 부모 커밋: `16755e04282bfd63a533cc53fb7810ce08d97e04` (EXEC-READY-01-R1.1 제출 커밋) · 이전 결정 카드 `06-HK-DECISION-CARD-R1.md`·`06-HK-DECISION-CARD-R1.1.md` **원본 무수정 보존**
- 성격: **`DRAFT` — HK 결정 준비용 카드이며 승인 발급이 아니다.** 이 카드 자체로 어떤 실행·설정 변경·권한 변경도 승인되지 않는다.
- 경계: `iaas_only = true` · `d03_mixed = false` · `approval_issued = false` · `approval_consumed = false` · `field_pilot_authorized = false` · `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `EXECUTION = BLOCKED`
- 외부 효과: 신규 외부 AI 감사 호출 0회 · 운영 VM 변경 0회 · `codex-watch.service` 변경 0회 · GitHub 쓰기·App 변경·워크플로 0회 · `rhk103/DART-` push 보류(로컬 완성 패키지)

> **갱신 원칙:** 이 카드는 v14.38 심사가 지적한 **영향 필드만** 갱신했다. 검증값/미검증값 분리, HK-E02-B 완화 선택지, 미결정 HK 상한 4종, 경계 플래그는 R1·R1.1 카드 기준선을 그대로 승계한다.

---

## 1. 검증값 (오프라인·합성 실증만 — 실환경 검증으로 승격 금지)

아래는 **오프라인 합성 시험(`python3 tests/run_all.py`, `SYNTHETIC_PASS`, 352건)**과 패키지 스캔에서 확인된 값이다. 실제 계정·운영 VM·외부 서비스에서의 유효성을 증명하지 않는다.

| 항목 | 검증 결과 | 근거 |
|---|---|---|
| `R11-S01` 최종 인수 증거·HK 결정 필수 결속 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/budget_guard.py`, `tests/test_r1_2_remediation.py` (`R12-S01`~`R12-S04` = S01~S04) |
| `R11-S02` 종료 실패 전파·재사전검사 재개 금지·송신 후 불확실·출력 관측 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/budget_guard.py`, `src/synthetic_roundtrip.py`, `R12-S05`~`S07`·`R12-S12` |
| `R11-S03` 복구 완전성 필수 조건·실패 후 별도 OS 프로세스 복구 | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` | `src/synthetic_roundtrip.py`, `src/process_runner.py`, `R12-S08`~`S09`·`R11P02`·`R12P02`, `logs/process-failure-recovery-trace.json` |
| 기존 `R1-F01`~`R1-F04` | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` (R1.1 기준선 승계 + R1.2 잔여 통제 보완) | `tests/test_r1_1_remediation.py` |
| 기존 `ER-N01`~`ER-N05` | `REMEDIATED_OFFLINE_SYNTHETIC_PASS` (R1 기준선 승계) | `src/isolation.py`, `src/store.py`, `src/budget_guard.py` |
| `B-03` 입력 핀 · `B-10` 합성 무중계 왕복 · `B-11` 별도 OS 프로세스 복구 | `IMPLEMENTED_OFFLINE_SYNTHETIC_PASS` | `src/input_pin.py`, `src/synthetic_roundtrip.py`, `logs/roundtrip-trace.json`, `logs/process-recovery-trace.json` |
| `B-12` HK 최종 결정 카드 갱신 | 이 문서(R1.2) · R1·R1.1 카드 원본 보존 | `tests/test_r1_2_docs.py` |
| 회귀 기준선 | 기존 337/337 보존·통과 + 신규 15건 통과 = 352/352 | `logs/test-results.json` |
| 정상 왕복 실행 중 출력 관측 | 호출 3회 각 1회 관측·종료 정산 1회 반영·`output_bytes = 6000` | `logs/roundtrip-trace.json` |
| 별도 OS 프로세스 실패 복구 | 최초 기록 실패·재검토 증거 실패 모두 `recovery_complete=false`·재개 거부 | `logs/process-failure-recovery-trace.json` |
| 패키지 민감정보 스캔 | **`PASS_0_HITS`** (패턴 20종 = 불리언 키 20개) | `05-SENSITIVE-SCAN.json` |
| 체크섬 | `SHA256SUMS.txt` 전건 OK | `sha256sum -c` |
| HK-E02-B Pickle App 실제 설치 권한 관측 | 관측 완료 — `actions`·`code`·`issues`·`pull requests` 쓰기, `All repositories` | `03-HK-E02-B-APP-PERMISSIONS.json/.md` |

검증값의 범위는 **이 공개 메타데이터·코드 패키지와 오프라인 합성 시험에 한정**된다.

---

## 2. 미검증값 (실환경 미확인 — 정직하게 분리)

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

HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV   (합성 시험 원장만 사용 — 실환경 최종 인수 비활성)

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

- `R11-S01`~`S03`·`R1-F01`~`F04`·`B-03`·`B-10`·`B-11`의 통과는 오프라인 합성 환경 기준이며, 실제 운영 계정·독립 OS 계정·실제 외부 차단 계층·실제 비공개 대조군·실제 HK 결정 원장의 검증이 아니다.
- 실환경 권한 증명 계층이 없는 동안 `PILOT_ACCEPTED` 전이는 `HK_AUTHORITY_LEDGER_UNAVAILABLE`로 차단된다(합성 원장은 시험 전용).
- `BUSINESS_REMAINING_USAGE = UNVERIFIED` 등 Business 계정 값이 미확인인 동안 실제 계정 `preflight`는 **`FAIL_CLOSED`**다.
- 승인 상한 4종이 HK에 의해 확정(`null` → 값)되기 전까지는 실행 경로가 열리지 않는다.

---

## 3. 결정 A — IAAS 조직 Pickle App 완화 방향 (`HK_E02-B = PARTIAL_MITIGATION_REQUIRED`, 변경 없음)

관측 사실(2027-01-01 ~18:22 KST, HK 직접 UI 캡처, 익명화): IAAS 조직(`rhk103-iaas-lab`)에 설치된 App `Pickle`(개발자 `pickle-com`)은 **Read and write: `actions`, `code`, `issues`, `pull requests`**, Repository access **`All repositories`**를 보유한다. 따라서 "비-HK 쓰기 권한 0"으로는 닫을 수 없다.
상태: `mitigation_authorized = false` · `app_suspended = NOT_CONFIRMED` · `settings_change_requested = false` · `github_changes = 0`

| 선택지 | 내용 | 장점 | 단점·전제 | 기대효과 |
|---|---|---|---|---|
| **A안 — 권고 (Astra v14.38 유지)** | IAAS 전용 조직에 설치된 **Pickle App을 독립 실행 검증 기간 동안 일시중지**(`TEMPORARY_SUSPENSION_OF_PICKLE_APP_INSTALLATION_ON_IAAS_ORGANIZATION`) | 실행 중 제3자 쓰기 경로를 단일 조치로 제거 | 기존 조직 설치에 의존하는 정상 작업·워크플로 등록/복원 행위자 확인 필요 · **기존 프로젝트 계정 전체 권한 변경은 제외** · **App 완전 삭제는 제외** · 증거 보호 확인 전 자동 복원 금지 | 독립성 및 실행 중 변경 방지 근거 확보 |
| **B안 — 대안** | App 저장소 접근 범위를 조정해 `iaas-sim`, `iaas-evidence` 두 저장소를 모두 보호(허용 범위에서 제외) | 설치 자체는 유지 | 두 저장소만 존재하는 조직이면 선택 가능한 범위·실제 적용 가능성부터 확인 필요 | 두 저장소 보호가 실효적으로 확인될 때만 유효 |
| **C안 — 불권고** | 기존 쓰기 권한을 그대로 둔 채 내부 승인 절차와 실행 전후 확인만으로 종결 | 변경 없음 | 독립성·실행 중 변경 방지 근거 부족(실행 직전 재확인만으로 종결 금지) | 권고하지 않음 |

**A안 권고 절차(별도 HK 승인 전 실행 금지):** ① IAAS 조직 설치 의존 기존 작업 확인 ② 워크플로 등록·삭제·복원 행위자 확정 ③ HK 별도 완화 결정 ④ 일시중지 적용 후 독립 접근 경계·대체 쓰기 경로 부재 확인 ⑤ 기준선 무결성·독립 증거 보존 확인 ⑥ 증거 보호 확인 전 자동 복원 금지.

---

## 4. 결정 B — `EXEC-READY-01-R1.2` 오프라인 결과 수용 여부 (R1.2 갱신 필드)

| 구분 | 내용 |
|---|---|
| 작업 ID | `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` |
| 선행 판정 | v14.38 **CONDITIONAL** — R1.1 합성 성과·정상 별도 OS 프로세스 복구 수용, 잔여 안전 통제 3묶음(`R11-S01~03`) 표적 수정 요구 |
| 수정 | `R11-S01`, `R11-S02`, `R11-S03` (FIX-01~08 매핑) |
| 통합 | 기존 337건 회귀 기준선 + 신규 15건(`S01~S12` 매핑) + 정상·실패 별도 OS 프로세스 복구 trace + 출력 관측·종료 정산 trace |
| 시험 | 오프라인 합성 전건 통과, skip 0 (`logs/test-results.json`) — **SYNTHETIC_PASS** |
| 외부 AI 감사·실계정 사용·운영 VM·감시 서비스·GitHub 설정 변경 | 0회 (금지 유지) |
| 잔여 게이트 | 실환경 경계 미검증 항목은 §2에 그대로 유지 |

**결정 B 선택지:** ① `EXEC-READY-01-R1.2` 오프라인 결과 수용(실환경 검증은 별도 승인 단계로 분리) · ② 추가 항목 보완 요구 · ③ 보류.
`FIELD_PILOT` 승인·`EXECUTION` 개방은 이 결정에 포함되지 않으며 **별도 HK 승인**이 필요하다.

**승인 계약 구분(R1-M03 교정 승계):**
1. **제한 FIELD-PILOT 전용 승인** — 이 카드의 잔여 게이트(§2)와 별도 HK 승인 단위로만 다룬다.
2. **TRACK A의 독립 실행 환경 및 정식 제품 663건 실행 승인** — 기존 정식 게이트(`PRE-A` 28개, `PRE-B`, `HK-D7`, `AB-20`, `REAL_663`)를 삭제·완화하지 않는다. 제한 파일럿이 정식 제품 실행 승인을 자동으로 요구하거나 대체하지도 않는다.

---

## 5. 잔여 안전 통제 (상위 4개 범주 유지 — 세부 항목과 중복 합산 금지)

| 상위 통제 | 현재 상태 | 다음 행동 |
|---|---|---|
| `R2-A01` App 실제 권한 | `MITIGATION_REQUIRED` | HK 결정 A (변경 없음) |
| `R2-B01` 격리·수집·기록 | R11-S01·S03 보완 완료(오프라인) / `UNVERIFIED_OPERATIONAL_BOUNDARY` | 실제 OS 권한 경계 실측(별도 승인) |
| `R2-B02` 분석·텔레메트리·전송 통제 | R11-S02 보완 완료(오프라인) / `CLI_EFFECTIVE_TELEMETRY = UNVERIFIED` / `EFFECTIVE_EGRESS_ENFORCEMENT = NOT_DEPLOYED` | 실제 외부 차단 계층 배치(별도 승인) |
| `R2-B03` 비용·사용량·실행 통제 | R11-S02·S01 보완 완료(오프라인) / `BUSINESS_REMAINING_USAGE = UNVERIFIED` | 계정·상한 확정(결정 C) |

---

## 6. 비차단 MINOR 처리

| ID | 내용 | 처리 |
|---|---|---|
| `R11-M01` | 스캔 시각이 요청 기준 시각보다 미래 | `05-SENSITIVE-SCAN.json` `scanned_at_kst`는 시험 종료 직후 실제 측정 시각으로 기록, 로그 파일명 시각(`IAAS_RUN_STAMP`)·`executed_at_kst`와 분리 기재 |
| `R11-M02` | T05 실패 trace의 `reason_codes` null | `logs/failure-traces.json` T05에 `reason_codes`(`SIMULATED_EVIDENCE_DISK_FULL`)·`rereview_delivery_published` 명시 |
| `R11-M03` | 메시지 승인 절차와 계량 업무 호출·메시지 전달 구분 | 보고서·카드에서 계량 업무 호출 3회와 제어된 메시지 전달 6회를 분리 서술 |
| `R1-M01`~`M03` | 이전 MINOR 3건 | R1.1에서 종결(승계) |

---

## 7. HK가 지금 결정할 사항

| 번호 | 결정 사항 | 선택지 | 미결정 시 상태 |
|---|---|---|---|
| 1 | **결정 A** — IAAS 조직 Pickle App 완화 방향 | A안(권고·일시중지) / B안(저장소 범위 조정) / C안(불권고) / 보류 | `HK_E02-B = PARTIAL_MITIGATION_REQUIRED` 유지 |
| 2 | **결정 B** — `EXEC-READY-01-R1.2` 오프라인 결과 수용 여부 | 수용 / 추가 보완 요구 / 보류 | 오프라인 결과만 유지, 실행 차단 |
| 3 | 승인 상한 4종 확정 | `max_model_service_requests` · `max_total_usage` · `max_elapsed_seconds` · `max_output_volume`의 실제 값(승인 사용량 단위 `business_total_usage` 기준) | `null` = 미정 → **결정 전까지 `preflight`가 차단** |
| 4 | 실제 Business 계정 잔여량·추가 과금 차단 확인 주체·시점 | 별도 실측 승인 / 불가 시 실행 보류 | `BUSINESS_REMAINING_USAGE = UNVERIFIED` → 실행 차단 |
| 5 | `FIELD-PILOT` 승인 | 별도 승인 단위 (`HK-D7`, `PRE-A` 28개, `AB-20` 등 · §4 승인 계약 구분) | `approval_issued = false` · `EXECUTION = BLOCKED` |

> 이 카드는 **결정 준비용 초안(`DRAFT`)**이며, 여기에 적힌 어떤 선택지도 자동으로 선택·집행되지 않는다.
> 실제 설정 변경·App 일시중지·권한 변경·워크플로 등록·실행·비용 발생은 모두 **별도의 HK 명시적 승인** 뒤에만 진행한다.

---

## 8. 근거 파일

`00-CASE-MANIFEST.json` · `01-REVIEW-REQUEST.md` · `02-REPORT.md` · `03-HK-E02-B-APP-PERMISSIONS.md/.json` · `04-R2-MINOR-CORRECTIONS.md` · `05-SENSITIVE-SCAN.json` · `06-HK-DECISION-CARD-R1.md`(원본 보존) · `06-HK-DECISION-CARD-R1.1.md`(원본 보존) · `logs/roundtrip-trace.json` · `logs/recovery-trace.json` · `logs/failure-traces.json` · `logs/process-recovery-trace.json` · `logs/process-failure-recovery-trace.json` · `logs/run-*.log` · `logs/test-results.json` · `src/` · `tests/` · `SHA256SUMS.txt`
