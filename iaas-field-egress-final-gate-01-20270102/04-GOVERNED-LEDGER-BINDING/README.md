# 04-GOVERNED-LEDGER-BINDING — `IAAS-FIELD-EGRESS-FINAL-GATE-01` (v14.50 PATCH-G02)

> **오프라인 검증 완료 / 실제 VM·실제 원장 실행 없음.** 기준선 `iaas-field-egress-exec-ready-r1-patch-20270102/04-GOVERNED-LEDGER-BINDING/`에서 v14.50 `PATCH-G02`(종료 증거 최종 무결성)를 국소 반영했다. `iaas-governed-bind.py` sha256 `af96d9e1f51cdd9e5e3516abaffef0a734f553b35e9a46959771e4f046bce3b3`.

## FINAL-GATE-01 (`PATCH-G02`) 변경 요약

| 항목 | 보완 |
|---|---|
| 보호 종료 상태 ↔ 실제 보고서 직접 대조 | field-egress 결속 시 `state=PROBE_FINISHED`, `outcome=PROBE_COMPLETED_REPORT_GENERATED`, `limit_abort is None`, `report_sha256 == sha256(제출 보고서 원본 바이트)`(누락·null·불일치 거부: `EVIDENCE_PROBE_REPORT_SHA256_MISSING`/`_MISMATCH`), `case_id/execution_id/egress_decision_id/egress_decision_sha256/egress_context_sha256/approved_probe_policy_sha256/approved_probe_script_sha256`의 상태↔실행 컨텍스트 일치를 기술 PASS(`PASS_REAL_EGRESS_SCOPE_ONLY`) 주장 시 필수로 강제한다. `PROBE_FINISHED` 존재만으로 성공으로 보지 않는다. |
| 계수·상한 직접 대조 | 상태의 `connection_attempts_used`/`transfer_bytes_used`/`http_requests_used`가 보고서 `field_egress_evidence.limits`와 동일해야 하며(불일치 `EVIDENCE_PROBE_STATE_COUNT_MISMATCH:<field>`), `limit_enforcement=ENFORCED_AND_OBSERVED`·`limit_exceeded is None`이어야 한다(`EVIDENCE_PROBE_LIMITS_NOT_ENFORCED`). |
| 실패·중단 증거 분리 | 중단(`PROBE_ABORTED_*`)·실패·NOT_VERIFIED 보고서는 raw 그대로 `FAIL_EVIDENCE_PRESERVED`로 보존되나 `scoped_technical_classification`은 null, 기술 PASS 주장 시 `EVIDENCE_PROBE_OUTCOME_NOT_COMPLETED:<outcome>`/`EVIDENCE_PROBE_LIMIT_ABORT_PRESENT:<...>`/`EVIDENCE_PROBE_TECHNICAL_PASS_STATE_NOT_COMPLETED`로 거부한다. |
| 상태 내구성 미확인 | 종료 상태 내구성 미확인 복구 마커(`<EXEC>.recovery_required.json`)가 있으면 기술 PASS를 `EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED`로 거부한다. 상태 파일 부재 시에도 합격 주장은 `EVIDENCE_PROBE_STATE_MISSING_FOR_TECHNICAL_PASS`로 거부한다(offline-test 합성 보고서는 기술 PASS를 주장하지 않으므로 종전 허용 유지). |
| 산출물 | 결속 결과에 `probe_state_crosscheck`(상태·복구 마커·보고서 sha 대조·계수 대조·`technical_pass_supported`)를 기록한다. 원장 append 복구 계약과 FIELD-EGRESS 중복 키는 무변경. |

---

# 04-GOVERNED-LEDGER-BINDING — `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` (v14.49 R1-B01~B05)

> **오프라인 검증 완료 / 실제 VM·실제 원장 실행 없음.** 기준선 `iaas-field-egress-exec-ready-r1-20270102/04-GOVERNED-LEDGER-BINDING/`에서 R1-PATCH 5건(R1-B01/B02/B03/B04/B05)을 반영했다. 이 폴더 파일은 `iaas-governed-bind.py` 하나(설치 산출물 아님).

## R1-PATCH 변경 요약 (`iaas-governed-bind.py`)

| ID | 보완 |
|---|---|
| **R1-B01** | `--case-id` 기본값은 지배 케이스 `IAAS-FIELD-ENV-BOUNDARY-01`, `--package` 기본 `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH`. 보고서 case_id ≠ 대상 → rc3 `EVIDENCE_RAW_CASE_MISMATCH`; 실행 컨텍스트/소비 기록 컨텍스트 사슬에서 불일치 거부. |
| **R1-B02** | `compute_technical_result`가 관측 기반 `dns_scope`(hosts/dns 관측·resolv 관측·peer 핀·pin_set sha) / `policy_maintenance`(전후 이미지 sha·상태) / `tls_identity`(observed_peer_ip·pin set)를 재계산. `probe_limits_verified`, `dns_observation_status`, `policy_maintenance_basis`, `continuous_policy_monitoring_verified=false`를 기술 결과에 포함하고 수집기와 동일 규칙. |
| **R1-B03** | `destination_policy`에 `max_http_requests`·`automatic_retry_count` 포함(canonical 정책 해시 재계산). `field_egress_evidence.2`의 `limits`(`limit_enforcement=ENFORCED_AND_OBSERVED`, 사용량≤상한, `probe_connection_attempts=1`, `http_requests_used==redirect_control.http_requests_issued`) 검증. `approved_probe_policy_sha256` 선택 필드가 정책 sha와 다르면 거부. |
| **R1-B04** | field-egress 결속 시 `<evidence>/probe-executions/<egress_exec>.state.json`이 있으면 케이스·실행·결정·egress context sha 결속과 `state=PROBE_FINISHED`를 요구(production은 파일 부재 자체를 `EVIDENCE_PROBE_STATE_MISSING`로 거부, offline-test는 합성 보고서 위해 부재 허용). |
| **R1-B05** | append 결과에 `append_invoked`, `append_commit_state`(NOT_COMMITTED/CONFIRMED/UNKNOWN), `append_recovery_basis`, `record_observed`, `ledger_chain_verified`, `durability_verified`, `recovery_required`, `original_append_error`를 항상 기록. 호출 후 원장이 읽히고 체인 유효하며 count/head 불변 → `APPEND_NOT_COMMITTED_AFTER_INVOCATION`(rc6); 원장에서 봉투 관측(동기화 오류 보고 포함) → `APPEND_CONFIRMED`+`durability_verified=false`+`recovery_required=true`(원 오류 보존); 판독 불가/부분 기록 → `APPEND_OUTCOME_UNCERTAIN`·`append_commit_state=UNKNOWN`(rc7). 자동 재append 없음. |

---

# 04-GOVERNED-LEDGER-BINDING — 실제 결과 → 지배 이벤트 원장 결속 (`G-FIELD-03` + GF-R03/04/05/06/07)

> **오프라인 검증 완료 / 실제 VM·실제 원장 실행 없음.** 이 도구는 FIELD-EGRESS 승인 후 실제 보고서를 지배 이벤트 `NEGATIVE_CHECKS_RESULT`로 원장에 기록한다. 이 패키지의 모든 시험은 fake 수집기·합성 소비 기록·합성 apply report·fake 머신 ID 기반 오프라인 검증이다(실제 VM·실제 원장 변경 0).

## 파일

| 파일 | 내용 |
|---|---|
| `iaas-governed-bind.py` | 결속 스크립트(단독 실행, 표준 라이브러리만) |
| `README.md` | 이 문서 |

## v14.48 GF-R04~R07 보완

| ID | 보완 |
|---|---|
| **GF-R04** 프로필·고정 경로 | `--profile production`(기본, env `IAAS_EXECUTION_PROFILE` 미설정 시)은 모든 신뢰 경로를 절대경로로 고정한다: 증거 `/var/lib/iaas-evidence`, 접수 `/srv/iaas/intake`, 소비 `/var/lib/iaas-decisions/consumed`, 기대 ID `/usr/local/lib/iaas/expected-ids.manifest.json`, machine-id `/etc/machine-id`, 보호 출력 `/var/lib/iaas-evidence/governed-bind`, 수집기 `sudo -n /usr/local/sbin/iaas-collector`. production은 `IAAS_ROOT_PREFIX`·`IAAS_EVIDENCE_DIR`·`IAAS_INTAKE_DIR`·`IAAS_CONSUME_LEDGER_DIR`·`IAAS_GOVERNED_COLLECTOR_CMD`·`IAAS_GOVERNED_TEST`·`IAAS_COLLECTOR_TEST`, `--prefix/--evidence-dir/--intake-dir/--consume-ledger/--expected-manifest/--collector-cmd` 오버라이드와 비-root 실행을 rc2로 거부한다. 모든 경로·프로필 점검은 수집기 호출·envelope 작성 전에 끝난다. test 오버라이드는 `IAAS_EXECUTION_PROFILE=offline-test`(+`IAAS_GOVERNED_TEST=1`/`IAAS_COLLECTOR_TEST=1`)에서만 허용. |
| **GF-R05** 실행 출처 결속 | 보고서·매니페스트·소비 기록·apply report를 각각 **한 번 읽은 동일 바이트**에서 파싱·해시한다. 보고서의 probe-time `execution_context`(case/decision id·sha, execution id, run id, measured host, target commit/manifest, expected manifest sha, destination policy sha, probe script sha, probe 시작/종료, raw results sha, context file sha)를 측정 호스트·소비 기록·apply report와 대조한다. `--raw-results FILE`을 주면 sha와 checks를 항목별 재대조한다(production field-egress는 필수). 다른 실행/결정/호스트/목적지 정책/시간창 보고서는 rc4 `BINDING_MISMATCH`로 거부된다. |
| **GF-R06** 증거 보존·append 불확실성 | 결과·추출·envelope는 `O_CREAT|O_EXCL|O_NOFOLLOW`로만 생성하고 기존 파일을 덮어쓰지 않는다(rc3 `EVIDENCE_OUTPUT_EXISTS`/`ENVELOPE_OUTPUT_EXISTS`, 원본 보존). production 출력은 고정 보호 디렉터리 밖으로 못 나간다(root 0700 검증). append 결과는 `APPEND_NOT_ATTEMPTED` / `APPEND_CONFIRMED` / `APPEND_OUTCOME_UNCERTAIN`으로 구분하고, 응답 유실(rc7·무응답) 시 원장을 직접 조회해 봉투 canonical sha가 있으면 `APPEND_CONFIRMED`(recovered_by_ledger_inspection), 원장 상태를 확인할 수 없으면 `APPEND_OUTCOME_UNCERTAIN`으로 기록한다. append 성공 후 verify/head/readback이 실패하면 rc7이지만 `append_state=APPEND_CONFIRMED`, `auto_reappend_allowed=false`, `recovery=MANUAL_LEDGER_INSPECTION_REQUIRED`로 남기며 **자동 재append는 어디에도 없다**. |
| **GF-R07** 승인 범위 분리 | `stage=build`는 EXECUTION_APPROVAL/`apply-option-b` 소비 기록에 결속한다. `stage=field-egress`는 별도 FIELD_EGRESS_APPROVAL/`field-egress-probe` 소비 기록에 결속하며 `--decision-file`(서명 결정 파일, sha==소비기록 decision_sha256)의 `field_egress_scope`(목적지·포트·프로토콜·정책 sha·probe script sha·max_elapsed_seconds·승인 시간창)를 대조한다. 또한 `installation_ref`(APPLIED apply report의 apply execution/decision/decision sha, 소비파일 sha, apply report sha)로 설치 상태에 결속한다. EXECUTION_APPROVAL 기록으로 field-egress를, FIELD_EGRESS_APPROVAL 기록으로 build를 결속할 수 없다(rc4 `EVIDENCE_APPROVAL_TYPE_INVALID`). |
| **GF-R03** scoped 기술 판정 검증 | `field_egress_evidence`와 `field_egress_technical_result`를 검사·증거로부터 재계산해 대조한다. 실제로 24P/2F(환경 고유 2건)가 아니거나 TLS/리다이렉트/차단/DNS/정책 증거가 같은 실행 컨텍스트에 결속되지 않았는데 `PASS_REAL_EGRESS_SCOPE_ONLY`를 주장하면 rc5 `EVIDENCE_SCOPED_TECHNICAL_PASS_REJECTED`. 유효한 scoped PASS라도 `independent_pass_promoted=false`, `production_boundary_accepted=false`이며 raw `overall=FAIL`은 그대로 보존된다(`scoped_technical_classification=NON_DART_EGRESS_SCOPE_VERIFIED_RAW_FAIL_PRESERVED`). |

## 흐름

```text
실제 검사 원본 negative_checks.3 (+ execution_context BOUND + field_egress_evidence/technical_result)
    │  --report (1회 바이트 판독)  [--raw-results 재해시·검사 대조]
    ▼
독립 판정 재계산 + extras 검증 (신뢰 기대 ID 24/26, context/evidence/scoped 재계산)
    │  불일치 → rc5, 아무것도 쓰지 않음
    ▼
소비 기록 + apply report + 결정 파일 + 실측 호스트 결속
    │  build: EXECUTION_APPROVAL/apply-option-b + apply-report-<exec>.json
    │  field-egress: FIELD_EGRESS_APPROVAL/field-egress-probe + field_egress_scope + installation_ref
    │  불일치 → rc4 BINDING_MISMATCH
    ▼
ledger head 확인 (collector head; 원장 없음 = GENESIS 0^64)
    ▼
envelope O_EXCL 작성(intake, 0600, fsync) → collector append
    │  APPEND_NOT_ATTEMPTED(사전 거부 / 원장 불변 확인) → rc6
    │  APPEND_OUTCOME_UNCERTAIN(원장 상태 확인 불가) → rc7, 수동 점검 필요
    │  APPEND_CONFIRMED(수집기 ok 또는 원장 조회로 발견)
    ▼
verify → head → 원장 readback(레코드 canonical sha == 봉투 sha)
    │  실패 시 rc7 + append_state=APPEND_CONFIRMED, 자동 재append 금지
    ▼
결과/추출 O_EXCL 작성(기존 파일 덮어쓰기 금지)
```

## 사용법(승인 후 실제 실행)

```text
sudo -n python3 iaas-governed-bind.py \
  --report /path/negative-checks-field-egress.json \
  --decision-id <FIELD_EGRESS_APPROVAL 소비 decision id> \
  --package <실행 패키지명> \
  --decision-file /path/field-egress-decision.json \
  --raw-results /path/verify-results-field-egress.ndjson \
  [--event-id EVT-GOV-...] [--result-out /var/lib/iaas-evidence/governed-bind/<name>.json]
  [--extract-out /var/lib/iaas-evidence/governed-bind/<name>.extract.json]
  [--no-append]
```

- production 프로필에서는 위 고정 경로 외의 경로·오버라이드를 받지 않는다. `--result-out/--extract-out`도 `/var/lib/iaas-evidence/governed-bind/` 안이어야 하며 기존 파일이 있으면 rc3으로 거부한다.
- `build` 단계 보고서는 `--decision-id`로 APPLY 결정(EXECUTION_APPROVAL/apply-option-b) 소비 기록을 지정한다(`--decision-file` 불요).

## 종료 코드

```text
0  결속 완료(append→verify→head 확인, 또는 --no-append 봉투 생성)
2  인자·프로필 오류(PROFILE_OVERRIDE_FORBIDDEN, PRODUCTION_REQUIRES_ROOT, ARG_...)
3  입력·출력 파일 오류(보고서/매니페스트/소비/apply report/결정 파일, EVIDENCE_OUTPUT_EXISTS)
4  결속 불일치(호스트·실행·결정·manifest sha·context·목적지 정책·시간창·승인 범위)
5  독립 판정 불일치(검사 누락·중복·기대 밖 ID, 위조 PASS, raw results 불일치, forged scoped PASS)
6  collector append 실패(정의된 사전 거부, APPEND_NOT_ATTEMPTED)
7  collector verify/head/readback 실패(APPEND_CONFIRMED 유지) 또는 APPEND_OUTCOME_UNCERTAIN
```

## 오프라인 검증 (`tests/cases/test_n16_governed_ledger_binding.py` 5건 + `test_n17_exec_ready_r1.py` GF-R04/05/06/07 8건)

- n16(갱신): field-egress 2건은 GF-R07 계약에 따라 FIELD_EGRESS_APPROVAL 결정·소비 레코드·`--decision-file`로 결속한다(시험 이름·수 보존).
- n17: `r04_production_profile_fixed_absolute_paths`, `r04_production_refuses_test_overrides_and_non_root`, `r05_report_context_binds_decision_execution_host_and_time`, `r05_raw_results_mismatch_rejected`, `r05_duplicate_execution_and_destination_policy_binding`, `r06_output_preservation_refuses_overwrite`, `r06_append_confirmed_then_verify_failure_not_reappended`, `r06_append_outcome_recovery_and_uncertainty`, `r07_field_egress_decision_scope_validation`, `r07_field_egress_consumption_writes_context_and_no_reuse`, `r03_forged_scoped_pass_rejected_by_binder`.

## 한계

- 모든 시험은 오프라인 합성 환경이다. 실제 VM의 실제 소비 원장·apply report·원장 head와의 결속은 FIELD-EGRESS 실행 단계에서 처음 수행한다.
- 원장 이벤트는 여전히 `SUBMITTER_ASSERTED_EVENT`·`external_anchor=NOT_CONFIGURED`·`independent_pass_promoted=false`이며 IN-4 자동 충족이 아니다.
