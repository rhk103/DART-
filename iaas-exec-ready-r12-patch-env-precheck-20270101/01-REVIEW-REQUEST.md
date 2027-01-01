# 01 — `IAAS-EXEC-READY-R12-PATCH-01` (R12-N01 국소 패치) + `IAAS-FIELD-ENV-PRECHECK-01` 검토 요청

- 작업 ID: `IAAS-EXEC-READY-R12-PATCH-01` (코드 패치) · `IAAS-FIELD-ENV-PRECHECK-01` (읽기 전용 환경 사전점검)
- 기준 회신: Astra **Handover v14.39** (`iaas-interop/inbox/IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2/reply-raw.txt`, §5.2 `R12-N01`, §11.1~11.2)
- 기준선 패키지: `downloads/iaas-core-field-pilot-01-exec-ready-r1-2-20270101/` **원본 무수정 보존**(사본 확장) · 이 패키지: `downloads/iaas-exec-ready-r12-patch-env-precheck-20270101/`
- 상태: **OFFLINE_IMPLEMENTATION_AND_SYNTHETIC_TESTS_ONLY · `SYNTHETIC_PASS` / ENV-PRECHECK 읽기 전용 / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `approval_consumed: false` · `field_pilot_authorized: false` · `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `real_execution: BLOCKED` · `EXECUTION = BLOCKED` · `additional_charge_ceiling_microusd = 0` · `actual_billing_microusd = null` · 신규 외부 AI 감사 호출 0회 · 운영 VM 변경 0회 · `codex-watch.service` 변경 0회 · GitHub 쓰기·App 변경·워크플로 실행 0회 · **`rhk103/DART-` push 보류(로컬 완성 패키지만 생성 — `D-03` 결합과 충돌 방지)**

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

## R12-A. 이번 요청의 범위

1. **`R12-N01` 국소 수정** (`src/budget_guard.py` 최종 인수 검증): 증거 검증 상세 객체(`evidence_verification["details"]`)의 유효 구조 확인 + 필수 3대 식별값(`case_id`·`record_sha256`·`evidence_head_sha256`) 전부 필수화 + 인수 대상과 정확히 일치할 때만 다음 검사 진행 + 누락·null·빈 값·형식 오류·미확인·불일치 시 인수 거부. 표적 회귀시험 `R12N01-T01`~`T08` 추가. 원장·승인 카드 재설계 없음.
2. **기존 `352`건 회귀 기준선 전건 보존** (`python3 tests/run_all.py`, 기준선 시험 파일 무수정).
3. **`IAAS-FIELD-ENV-PRECHECK-01` 읽기 전용 실측**: `04-ENV-PRECHECK-01.json`·`.md`의 9항목 `VERIFIED`/`UNVERIFIED`/`CHANGE_REQUIRED` 매트릭스(비밀값 0, VM 변경 0).
4. **`R12-M01`은 BACKLOG 유지** — 기존 시험 변경 목록·ID 표기(`ERC05-P01` vs `ERN05-P01`) 정합은 이번 작업 범위에서 확장하지 않는다.

## R12-B. 이 패키지의 파일 (이번 추가·갱신분)

- `01-REVIEW-REQUEST.md` — 이 문서(앞부분 R12 패치·ENV-PRECHECK 요청, 뒤부분 R1.2 기준선 원문 보존)
- `02-REPORT.md` — R12-N01 수정·diff 통계·시험 집계·ENV-PRECHECK 요약(뒤부분 R1.2 기준선 원문 보존)
- `03-R12-N01-FOCUSED.diff` — `R12-N01` 코드·시험 변경만 담은 통합 diff(`src/budget_guard.py`, `tests/test_r12_n01_evidence_details.py`)
- `04-ENV-PRECHECK-01.json` / `.md` — ENV-PRECHECK-01 9항목 매트릭스·근거 명령·요약(비밀값·IP·이메일 미수록)
- `05-SENSITIVE-SCAN.json` — 패키지 민감정보 스캔(20종 패턴 = 불리언 키 20개, `PASS_0_HITS`)
- `logs/` — `logs/test-results.json`, 실제 실행 로그 `logs/run-20270101T211500.log`(최종 실행 기록과 일치), 기존 R1.2 trace 파일
- `SHA256SUMS.txt` — 패키지 전 파일 체크섬(검증 OK)
- `00-CASE-MANIFEST.json`·`06-HK-DECISION-CARD-R1*.md`·`03-HK-E02-B-*`·`04-R2-MINOR-CORRECTIONS.md` — R1.2 기준선 원본 무수정 보존

## R12-C. 요청 사항

- `R12-N01` 국소 수정과 `R12N01-T01`~`T08` 표적 회귀시험, 기존 `352`건 보존 결과의 기술 검토.
- `04-ENV-PRECHECK-01`의 9항목 판정과 각 `다음 단계`(특히 `CHANGE_REQUIRED` 4건: OS·감시기 격리, egress 차단, 독립 수집·증거 저장소, 실제 HK 권한 원장)에 대한 검토·우선순위 의견.
- 이 요청은 승인 발급·실제 FIELD-PILOT 실행·운영 VM/서비스/계정/방화벽 변경·GitHub 설정 변경·`rhk103/DART-` push를 요청하지 않는다.

---

# [R1.2 기준선 원문 보존] 아래는 `downloads/iaas-core-field-pilot-01-exec-ready-r1-2-20270101/01-REVIEW-REQUEST.md` 원문이다(무수정).

# 01 — `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` 잔여 안전 통제 3묶음·표적 시험 검토 요청

- 회신 대상: Astra **Handover v14.38** (「ASTRA 독립 기술검토 보고서 — IAAS EXEC-READY-01-R1.1」, 기준 시각 2027-01-01 20:09:08 KST · `iaas-interop/inbox/IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.1/reply-raw.txt` 87,239 B / 1,956줄 · sha256 `5fb897c509a7227db179b6cb5e4c4e3896b82600219dc4aba07ee5b4a335f827`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` · 권고 작업 ID: `IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상위 기준: 부모 커밋 `16755e04282bfd63a533cc53fb7810ce08d97e04` (EXEC-READY-01-R1.1 제출 커밋 = Handover v14.38 검토 커밋) · 기존 제출본 `downloads/iaas-core-field-pilot-01-exec-ready-r1-1-20270101/` **원본 무수정 유지**(사본에서만 확장)
- 상태: **OFFLINE_IMPLEMENTATION_AND_SYNTHETIC_TESTS_ONLY · `SYNTHETIC_PASS` / `UNVERIFIED_OPERATIONAL_BOUNDARY` / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `approval_consumed: false` · `dg3_authorized: false` · `dg4~dg6: false` · `ab20_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `PRE_B: NOT_RUN` · `HK_D7: NOT_ISSUED` · `REAL_663: NOT_RUN` · `EXECUTION: BLOCKED` · `additional_charge_ceiling_microusd = 0` · `actual_billing_microusd = null` · 신규 외부 AI 감사 호출 0회 · 운영 VM 변경 0회 · `codex-watch.service` 변경 0회 · GitHub 쓰기·App 변경·워크플로 실행 0회 · **`rhk103/DART-` push 보류(로컬 완성 패키지만 생성 — `D-03` 결합과 충돌 방지)**

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 Handover v14.38 §13.2·§20 `next_recommended_work.required_work`에 따라 **잔여 안전 통제 3묶음(`R11-S01`·`R11-S02`·`R11-S03`) 직접 수정 + 기존 `337/337` 회귀 기준선 보존 + 표적 검증 `S01~S12` 매핑 + 별도 OS 프로세스(`subprocess`)의 실패 최초 기록 복구·불완전 재검토 증거 복구 실증 + 영향받은 결정/증빙 메타데이터만 갱신(`06-HK-DECISION-CARD-R1.2.md`)**을 단일 오프라인 묶음으로 완성한 결과의 기술 검토를 요청한다. 추가 설계 전용 라운드·승인 발급·실제 감사 실행·VM 권한 변경·비용 발생·저장소 게시를 요청하지 않는다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | R1.2 케이스 매니페스트(`parent_iaas_commit: 16755e04…`, `d03_mixed: false`, `approval_issued: false`, `R11-S01~S03` 상태, `inherited_regression: 337`, 파일 해시·경계 플래그) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-REPORT.md` | `R11-S01~S03` 구현·`S01~S12` 매핑·표적 반례·별도 OS 프로세스 실패 복구 trace·회귀 337 기준선 + 신규 시험·합성 vs 실환경 한계 |
| `03-HK-E02-B-APP-PERMISSIONS.json` / `.md` | TRACK A `HK-E02-B` Pickle App 실제 설치 권한 관측 증빙(이전 패키지에서 승계, 원본 스크린샷 미포함) |
| `04-R2-MINOR-CORRECTIONS.md` | `R2-M01~M03` MINOR 교정 문안(이전 패키지에서 승계) |
| `06-HK-DECISION-CARD-R1.md` | R1 결정 카드 **원본 무수정 보존** |
| `06-HK-DECISION-CARD-R1.1.md` | R1.1 결정 카드 **원본 무수정 보존** |
| `06-HK-DECISION-CARD-R1.2.md` | **R1.2 영향 필드만 갱신한 HK 결정 카드** — `R11-S01~S03` 해소, `R11-M01~M03` 처리, v14.38 기준 |
| `src/` | `budget_guard.py`(ER-N03~N05·R1-F01~F04 승계 + **R11-S01·S02** 인수 증거 결속·권한 원장·재사전검사 잠금·송신 후 불확실 정산) · `synthetic_roundtrip.py`(B-10·B-11·R1-F01 + **R11-S02·S03** 종료 실패 전파·출력 관측·복구 완전성 교차 대조) · `process_runner.py`(**R11-S03** 실패 왕복 `roundtrip_fail` CLI 포함 별도 OS 프로세스 CLI) · `store.py` · `input_pin.py` · `transmission_guard.py` · `isolation.py` · `sensitive_scan.py` · `package_builder.py` · `common.py` |
| `tests/` | 기존 337건 회귀 기준선(문서 정합·인수 시험 기대값 6건만 R1.2 계약에 맞춰 보강) + 신규 `R1.2` 표적 시험(`test_r1_2_remediation.py`) + 별도 OS 프로세스 실패 복구(보강 `R11P02`, 신규 `R12P02`) + R1.2 문서 정합(`test_r1_2_docs.py`). 실행기 `run_all.py` |
| `logs/` | 실제 실행 로그(`run-*.log`, `test-results.json`), 정상 왕복 trace(`roundtrip-trace.json`), 새 객체 복구 trace(`recovery-trace.json`), 실패·부분 기록 trace(`failure-traces.json`), 별도 OS 프로세스 정상 복구 trace(`process-recovery-trace.json`), **별도 OS 프로세스 실패(최초 기록·재검토 증거) 복구 trace(`process-failure-recovery-trace.json`)** |
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** (패턴 20종 = `pattern_boolean_check` 불리언 키 20개, 1:1 일치) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 (`sha256sum -c` 전건 OK) |

기존 기준선 항목은 `ER-N01` · `ER-N02` · `ER-N03` · `ER-N04` · `ER-N05` · `B-03` · `B-10` · `B-11` · `B-12` · `R1-F01` · `R1-F02` · `R1-F03` · `R1-F04`(표적 반례 `T01`~`T16` 포함)이며, R1.2 보완 항목은 `R11-S01` · `R11-S02` · `R11-S03`이다.

---

## 2. 검토·판정을 요청하는 항목

1. **`R11-S01` — 최종 인수 증거 필수 결속 (`src/budget_guard.py`, `tests/test_r1_2_remediation.py`)**
   - `transition_case_state(..., "PILOT_ACCEPTED")`에서 인수 대상 확정 결과 해시(`target_record_sha256`)와 증거 원장 최종값 해시(`target_evidence_head_sha256`)를 **필수**로 한다(`ACCEPTANCE_TARGET_RECORD_REQUIRED`·`ACCEPTANCE_TARGET_EVIDENCE_HEAD_REQUIRED`). 값이 없거나 64자 소문자 16진수가 아니면 거부한다(S01).
   - 저장소에서 직접 검증한 증거 확인 결과(`verify_acceptance_evidence(store, case_id)`)를 필수로 받아, 누락(`ACCEPTANCE_EVIDENCE_VERIFICATION_REQUIRED`)·실패(`ACCEPTANCE_EVIDENCE_UNVERIFIED` + 사유)·대상 해시 불일치(`ACCEPTANCE_EVIDENCE_RECORD_MISMATCH`·`ACCEPTANCE_EVIDENCE_HEAD_MISMATCH`)면 인수하지 않는다(S02).
   - 독립 심사·HK 결정·인수 대상이 **같은 사건·같은 결과 버전**으로 결속된다. HK 결정은 `record_sha256`과 `evidence_head_sha256` 참조가 모두 필수이며 다른 버전 참조는 `HK_DECISION_RECORD_MISMATCH`·`HK_DECISION_EVIDENCE_MISMATCH`로 거부한다(S03).
   - HK 결정의 `authority_proof_ref`는 자기 표기·불리언만으로 인정하지 않고 **신뢰 결정 원장(`authority_ledger`)**에서 실제 유효 결정으로 해석한다(`resolve_hk_authority_proof`). 원장이 없으면 `HK_AUTHORITY_LEDGER_UNAVAILABLE`로 인수 불가, 미해석·결정 불일치·비-HK·철회·무효·만료는 각각 `HK_AUTHORITY_PROOF_*`로 거부한다(S04). 합성 시험에서는 `make_synthetic_hk_authority_entry` 합성 원장만 사용한다.
   - 기존 `INCOMPLETE`/`STOPPED`/`INCIDENT_BLOCKED`/`STATE_PERSISTENCE_FAILED` 조건(`ACCEPTANCE_FROM_TERMINAL_CONDITION_FORBIDDEN`), 미확인·불확실 조건(`ACCEPTANCE_FROM_UNCERTAIN_CONDITION_FORBIDDEN`), `uncertain_preserved=True`(`ACCEPTANCE_WITH_UNCERTAINTY_FORBIDDEN`) 및 종료 가드 상태에서는 인수를 거부한다. 신뢰 권한 증명 계층·증거 검증이 없는 환경에서는 `PILOT_ACCEPTED` 전이가 열리지 않는다.

2. **`R11-S02` — 실행·업무 종료 실패 전파, 중단 이후 재개 금지, 송신 후 불확실성 (`src/budget_guard.py`, `src/synthetic_roundtrip.py`, `tests/test_r1_2_remediation.py`)**
   - `_authorized_step`의 **모든 `end_task` 반환값을 확인**한다. 호출 종료(`end_invocation`)는 성공했는데 업무 종료 상태 저장이 실패하면 그 단계를 정상 완료로 처리하지 않고 `TASK_END`로 중단한다(`STATE_PERSISTENCE_FAILED`). 이미 발생한 전달·계량·기록은 삭제하지 않고 보존하며, 최초 실행 실패와 정리(`end_task`) 실패를 `primary_reason_codes`·`cleanup_reason_codes`에 함께 기록한다(S05).
   - `BudgetGuard.run_preflight`는 종료 상태(`STOPPED`/`INCOMPLETE`/`INCIDENT_BLOCKED`), 결과 잠금(`outcome_locked`), 승인 소비 후, 그리고 `INIT`이 아닌 상태의 **재사전검사를 거부**한다(`TERMINAL_STATE_REENTRY_FORBIDDEN:*`, `OUTCOME_LOCKED_REENTRY_FORBIDDEN:*`, `APPROVAL_CONSUMED_REENTRY_FORBIDDEN`, `PREFLIGHT_REENTRY_FORBIDDEN:*`). 실패·거부된 재검증은 이전 `preflight_passed`·계약 바인딩을 제거해 이전 성공 상태를 재사용할 수 없다. 종료 후에는 정산·증거 보존·복구·조사만 허용하며 신규 실행은 새 승인 범위에서만 가능하다(S06).
   - 송신 결과 상태가 `NOT_SENT_BLOCKED`(실제 미송신)일 때만 0 사용량 정산을 허용한다. 송신 후 수신 확인 누락(`SENT_RECEIPT_MISSING`)·응답 유실(`SEND_OUTCOME_UNCERTAIN`)은 `settle_uncertain_transmission`으로 `POST_SEND_USAGE_UNCONFIRMED`/`POST_SEND_OUTCOME_UNCERTAIN`·`usage_confirmed_zero: false`·`INCOMPLETE`를 영속하고 이미 관측된 요청 수를 보존한다(0 사용량 단정 금지)(S07).
   - 정상 왕복의 각 호출은 실행 중 `write_output`으로 출력을 관측하고 `end_invocation` 종료 정산과 **1회만** 합산하며, 상한 초과분은 반영 전 차단한다(`OUTPUT_CAP_ENFORCEMENT_BLOCKED`·`STOPPED`)(S12).

3. **`R11-S03` — 복구 완료 필수 조건과 실패 후 별도 OS 프로세스 실증 (`src/synthetic_roundtrip.py`, `src/process_runner.py`, `tests/test_r1_2_remediation.py`, `tests/test_r1_1_process_recovery.py`)**
   - `recover_case`는 영속 사건 단계·실행 상태 ↔ 메시지 체인 ↔ 확정 기록·증거 원장을 상호 대조한다. `recovery_complete=True`는 정상 완료 단계(`COMPLETED_REVIEW_REQUIRED`)에서 승인 소비 기록 존재(`APPROVAL_CONSUMPTION_RECORD_MISSING`, S08), 결과 잠금 존재(`OUTCOME_LOCK_MISSING*`, S09), 필수 메시지 6종·업무 단계 3종·필수 증거 2종 일치, 계량 장부 필수 항목 완전·호출 수 일치, 불확실 전송·사고·종료 조건 부재일 때만 반환한다. 사건 상태·승인 대상 계약 불일치(`APPROVAL_TARGET_CONTRACT_MISMATCH`·`APPROVAL_RECORD_CORRUPT`)와 사고 사건(`INCIDENT_PRESERVED_NORMAL_COMPLETION_FORBIDDEN`)은 `recovery_refused=True`로 복구 거부한다.
   - `process_runner.py`에 실패 주입 합성 왕복 `roundtrip_fail <root> <case_id> <first_record|rereview_evidence>`를 추가했다. **프로세스 A**(별도 OS 프로세스, PID 상이)에서 최초 기록 영속 실패 후 미확정 결과 미공개(메시지 2건, `result_delivery` 없음)를 확인하고 종료하면, **프로세스 B**(별도 OS 프로세스, 메모리 미공유)가 사건 ID만으로 복구해 `recovery_complete=false`·미완료 상태·승인 재소비/기록 재작성/재사전검사/자동 재개 거부를 실증한다(`R11P02`, S10). 재검토 증거 영속 실패에서도 같은 별도 프로세스 복구를 실증한다(`R12P02`, S11). 증빙: `logs/process-failure-recovery-trace.json` (정상 경로 `logs/process-recovery-trace.json`은 PID 상이·`recovery_complete=true` 유지).

4. **`S01~S12` 표적 검증 매핑** — `S01`→`R12-S01`, `S02`→`R12-S02`, `S03`→`R12-S03`, `S04`→`R12-S04`, `S05`→`R12-S05`, `S06`→`R12-S06`, `S07`→`R12-S07`, `S08`→`R12-S08`, `S09`→`R12-S09`, `S10`→`R11P02`, `S11`→`R12P02`, `S12`→`R12-S12`. 각 시험의 합격 기준(거부·인수 불가·단계 성공 금지·재개 금지·0 단정 금지·완전 복구 금지·미공개 유지·허위 정상 복구 금지·1회 반영·상한 준수)은 `02-REPORT.md` §2~§5와 `logs/test-results.json`의 `case_id` 필드로 확인할 수 있다. (기존 `T01`~`T16` 표적 반례는 `tests/test_r1_1_remediation.py`에서 전건 유지·통과한다.)

5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(패턴 20종 = 불변 키 20개 1:1 일치), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK. **스캔 범위는 이 공개 메타데이터·코드 패키지에 한정**되며 실제 감사 입력(1,440파일·712MB DB 사본)의 민감정보 검증 완료를 의미하지 않는다(`REAL_INPUT_SENSITIVE_SCAN = UNVERIFIED`). `R11-M01`에 따라 이 매니페스트의 `scanned_at_kst`는 시험 종료 직후 실제 측정 시각이고, 실행 로그 파일명 시각(`IAAS_RUN_STAMP`)은 식별용 값으로 분리 기재한다.

6. **회귀 기준선·경계 유지** — 기존 `337/337` 회귀 기준선을 전건 보존·통과(기대값만 R1.2 계약에 맞춘 6건: `DOC-P03`·`DOC-P05`·`ERC05-P01`·`R11F04-T15`·`R11F04-T16`·`R11DOC-P04`, 그리고 `T05` trace `reason_codes`를 명시한 `R11-M02` 교정)하고 신규 표적 시험을 추가했다. 신규 외부 AI 감사 호출·운영 VM 변경·`codex-watch.service` 변경·GitHub 쓰기·App 변경·워크플로 실행·비용 발생은 0회이며, `PILOT_EXECUTION_READY = false` · `FIELD_PILOT_ACCEPTED = false` · `IN_4_VERIFIED = false` · `EXECUTION = BLOCKED`를 유지한다.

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

R11_S01 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R11_S02 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R11_S03 = REMEDIATED_OFFLINE_SYNTHETIC_PASS
R1_F01..F04 = REMEDIATED_OFFLINE_SYNTHETIC_PASS (R1.1 기준선 승계 + R1.2 잔여 통제 보완)
ER_N01..ER_N05 = REMEDIATED_OFFLINE_SYNTHETIC_PASS (R1 기준선 승계)
B_03 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS
B_10 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (HK relay 0, network 0)
B_11 = IMPLEMENTED_OFFLINE_SYNTHETIC_PASS (정상·실패 별도 OS 프로세스 복구 실증 포함)
B_12 = UPDATED (06-HK-DECISION-CARD-R1.2.md, DRAFT)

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

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-EXEC-READY-01-R1.2`, `approval_issued: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `R11-S01`~`R11-S03` 각각의 해소 판정, `S01~S12` 대응 결과, 기존 337건 회귀 + 신규 시험 집계, 정상·실패 별도 OS 프로세스 복구 증빙, 합성 vs 실환경 미검증 경계, `PASS_0_HITS`, 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·App 완화 적용·승인 소비·비용 확정·저장소 게시는 이 요청 범위가 아닙니다.
