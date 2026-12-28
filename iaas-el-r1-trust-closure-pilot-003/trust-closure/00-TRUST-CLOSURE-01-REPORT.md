# 00 — IAAS 실행 계층 R1 Trust Closure 01 (`REMED-F01~07`) 교정 보고서

- 계층: `IAAS-EXECUTION-LAYER-R1-TRUST-CLOSURE` · 버전 `1.2.1-trust-closure`
- 산출물 경로: `/workspace/downloads/iaas-execution-layer-trust-closure-01/`
- 입력: Astra `Pilot-002` 재감사 (`Handover v11.7`, `ff4fe9c0`, 원문 `/workspace/iaas-interop/inbox/IAAS-EL-R1-REMED-PILOT-002/reply-raw.txt`)의 `REMED-F01~07`
- 기준 사본: `/workspace/downloads/iaas-execution-layer-r1-remed/` 38파일(바이트 무수정, 아래 2절 참조)
- 최종 시험 실행 시각(UTC): `2026-12-28T15:28:55Z` (`test-results.json`)
- 실행 환경: `python3 -I -B -S`, `shell=False`, 임시 루트 `/workspace/.tmp/iaas_trust_closure_01/`(종료 시 `0파일 / 0B`)
- 안전 경계: `fixture_only=true` · `independent_execution=false` · `real_candidate_executed=false` · 실제 제품 663건 독립 실행 `NOT_RUN` · EX-10 준비 게이트 `0/5` 확정(`5/5 UNCONFIRMED`) · TR-GATE `0/5` 확정 · `NOT_READY / BLOCKED` · GitHub 업로드 없음

---

## 1. 결과 요약

| 필수 게이트 | 결과 | 증거 |
|---|---|---|
| 교정 전 복사본(`r1-remed`)에서 `REMED-F01~07` 결함 재현 | **7/7 재현** (`all_reproduced=true`) | `pre-fix-trust-closure-repro.json` |
| 기존 R1-REMED `157/157 PASS` 무변경 회귀 | **157/157 PASS, ID 누락 0** | `test-results.json` → `GLOBAL-LEGACY-157-REGRESSION-IDS-PRESENT-AND-PASS` |
| Astra 권고 `TC-01~12` + `CONS-01~10` | **22/22 PASS, 0 FAIL** | `test-results.json` → `TRUST-CLOSURE` 45/45 PASS |
| 전체 기계시험 | **206/206 PASS, 0 FAIL** | `test-results.json` `summary.all_passed=true` |
| 동결 224파일(186 + `r1-remed` 38) 전후 무변경 | **before == after, changed/missing/added 0/0/0** | `frozen-224-unchanged-proof.json` |
| 동결 186파일 기존 핀 일치 | `6902d04b…583158066` (전후 동일) | `frozen-224-unchanged-proof.json`, `GLOBAL-FROZEN-186-UNCHANGED` |
| `/workspace/dart` HEAD 무변경 | `2d06f5234018261301610ca72474a69fda299223` | `git rev-parse HEAD` |
| 임시 루트 정리 | **0파일 / 0B** | `resource-usage.json` `cleanup_remaining`, `GLOBAL-TEMP-CLEANUP-ZERO` |
| 임시 피크 한도(30파일 / 50MB) | 21파일 / 537,950B (한도 이내) | `resource-usage.json` `peak_observed` |
| 비용 | `$0` (추가 과금 `UNOBSERVED(null)`으로 정직 표기) | `resource-usage.json` `observations.additional_charge_microusd` |
| 자기 제외 비순환 `SHA256SUMS.txt` | 40파일 전건 `OK` (`sha256sum -c`) | `SHA256SUMS.txt` |

### 시험 그룹별 집계 (`test-results.json`)

| 그룹 | 총계 / PASS | 비고 |
|---|---|---|
| EX-01 | 7 / 7 | |
| EX-02 | 5 / 5 | |
| EX-03 | 5 / 5 | |
| EX-04 | 7 / 7 | |
| EX-05 | 2 / 2 | |
| EX-06 | 7 / 7 | |
| EX-07 | 2 / 2 | |
| EX-08 | 18 / 18 | |
| EX-09 | 18 / 18 | |
| EX-10 | 4 / 4 | |
| R1-COMPOUND | 43 / 43 | 동결 원문 그대로 |
| ELR1-REMED | 31 / 31 | 동결 원문 그대로 (157건 중 121건 + GLOBAL 7건 포함) |
| **TRUST-CLOSURE (신규)** | **45 / 45** | `CONS-01~10`, `TC-01~12`, `REMED-F01~F07-*` |
| GLOBAL | 12 / 12 | 기존 7건 유지 + 신규 5건 |

- 기존 `157` 시험 ID·기대값은 하나도 바꾸지 않았다. `r1-remed` 기준 `test-results.json`의 157개 ID가 전부 현재 실행에 존재하고 전부 PASS임을 `GLOBAL-LEGACY-157-REGRESSION-IDS-PRESENT-AND-PASS`가 대조 확인한다. 기존 회귀 하니스(`elr1_remed_harness.py`, `r1_compound_harness.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex04_execution_ledger.py`, `ex02_baseline_authorization.py`, `ex05_boundary_check.py`)는 `r1-remed` 원본과 바이트 동일이다(`TC-12`).

---

## 2. 동결 224파일 무변경 증명 (`frozen-224-unchanged-proof.json`)

- 방법: 교정 착수 전 `frozen_224_snapshot.py --before`로 224파일 전체의 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `--after`로 재산출해 대조(임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존).
- 전체 aggregate SHA-256: `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` (before == after)
- `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 224파일

| 그룹 | 파일 수 | 바이트 |
|---|---|---|
| FROZEN_112 (v1.0.0 초기 동결) | 112 | 12,050,981 |
| V100_30 (v1.0.0 추가 30) | 30 | 533,408 |
| R1_35 (R1 원본 35) | 35 | 982,029 |
| TRACK_A_9 (Track A 9) | 9 | 129,460 |
| R1_REMED_38 (`iaas-execution-layer-r1-remed/` 38) | 38 | 1,119,025 |
| **합계** | **224** | — |

- 동결 186파일(112+30+35+9) aggregate: `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` (기존 핀과 동일, before/after 동일)
- `/workspace/downloads/iaas-execution-layer-r1-remed/SHA256SUMS.txt` 재검증: `sha256sum -c` **37/37 OK** (38번째 항목은 `SHA256SUMS.txt` 자기 자신)
- 교정 작업은 전부 신규 폴더(`/workspace/downloads/iaas-execution-layer-trust-closure-01/`)에서 수행했다.
- 이 폴더에서 `r1-remed` 시절 산출물 5건(`00-EXECUTION-LAYER-R1-REMED-REPORT.md`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md`, `ex10-next-real-execution-approval-draft-r1-remed.json`, `frozen-186-unchanged-proof.json`, `pre-fix-elr1-repro.json`)은 신규 폴더 내에서만 제거했고(원본 폴더는 무수정), 소스 계보 파일(`frozen_186_snapshot.py`, `r1_remed_pre_fix_repro.py`)과 스키마는 유지했다.

---

## 3. `REMED-F01~07` 교정 내역 (항목별)

### REMED-F01 (Critical) — 감사 소비 계약 강화 (`ex07_evidence.py`, `ex08_pipeline.py`)
- **교정 전 결함**: `consume_audit_verdict()`가 `evidence_chain_valid is not False`로 판정해 `null`·누락·`0`·문자열을 모두 통과시켰고, 증거 객체 단독 소비·다른 `execution_id`의 증거 혼용·원장 기록 전 디스크 잔존 증거도 `audit_pass=true`가 됐다(사전 재현에서 6가지 전부 `true`).
- **교정 후**:
  - 체인 불변조건은 **strict `type(...) is bool` + `is True`**만 허용(`EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE`, `evidence_chain_valid_present/type` 기록). `None`·누락·`0`·`1`·`"true"`·`"True"`·`[]`·`{}` 모두 거부.
  - `evidence_claimed_pass`(증거 자체가 PASS 주장) / `evidence_self_valid`(증거 형식·검증기 통과) / `audit_pass`(감사 PASS) 3개념을 분리했다. 증거 형식으로 보이는 `result_obj` 단독 소비는 `EVIDENCE_ONLY_INPUT_NOT_RESULT_OBJECT`로 `audit_pass=false`.
  - 감사 성공 불변조건 전부 강제: 원장 `COMPLETED`(+ `COMPLETED` 전이 관측, `LEDGER_NOT_COMPLETED`/`LEDGER_STATE_NOT_COMPLETED`/`LEDGER_COMPLETED_TRANSITION_NOT_OBSERVED`) · 원장 증거 SHA 기록(`LEDGER_EVIDENCE_SHA_NOT_RECORDED`) · 증거 영속·검증(`evidence_validation.ok is True`, `evidence_validated_completed`) · `evidence_chain_valid is True` · `execution_id`/`approval_record_id` 일치 · 원장이 기록한 결과/증거 SHA와 현재 파일 SHA 일치(`EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER`, `RESULT_FILE_SHA_NOT_BOUND_TO_LEDGER`) · 최종 판정 일치·`PASS`(`FINAL_VERDICT_NOT_PASS`, `RESULT_TOP_LEVEL_INTERNAL_VERDICT_MISMATCH`, `RESULT_EVIDENCE_VERDICTS_MISMATCH`).
  - 원장 바인딩은 `ledger_path` 지정 시 원장 DB 직접 재읽기(`LEDGER_DB_READ`, 무결성 확인 필수), 미지정 시 `_result`가 결과에 넣는 `ledger_audit_binding`(`LEDGER_EXECUTION_ROW_SNAPSHOT_AT_RESULT_TIME`)만 허용. `ledger_path` 없이 `evidence_obj`도 없는 결과 단독 소비는 파일을 자동 로드하지 않고 `EVIDENCE_OBJECT_NOT_PROVIDED`로 거부(기존 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`의 `no_ev=false` 기대 보존).
  - 계약 ID `IAAS-VERDICT-CONSUMPTION-CONTRACT-TRUST-CLOSURE-V2`, 필수 키(`authoritative_verdict_field`, `legacy_fields_NOT_authoritative`, 규칙 목록) 유지.
- **대응 시험**: `CONS-01~10`, `REMED-F01-EVIDENCE_ONLY_SINGLE_CONSUMPTION_NOT_PASS`, `REMED-F01-STRICT_CHAIN_BOOL_MISSING_NULL_TYPE_REJECTED`, `REMED-F01-TAMPERED_EVIDENCE_FILE_NOT_PASS`, `TC-01~TC-05` — 전건 PASS.

### REMED-F02 (High) — 판정 입력 단일 읽기 바인딩 (`ex08_pipeline.py`, `ex01_approval_contract.py`, `ex03_additional_registry.py`)
- **교정 전 결함**: 신원 확인은 승인·레지스트리만 디스크 해시, 승인권한·command pin은 초기 캐시를 사용했고 판정은 항상 초기 캐시 객체를 사용했다. 그래서 (a) `Pipeline` 초기화 후 `authorization.json`을 바꿔도, (b) 초기화 때 변조 레지스트리를 캐시한 뒤 디스크를 원본으로 되돌려도 `COMPLETED / PASS`가 났다(사전 재현 둘 다 `COMPLETED`, `final_trust_verdict=PASS`, `identity_verified=true`).
- **교정 후**:
  - `_read_decision_inputs()`가 `approval`·`authorization`(`command_pin`·`core_sha256` 포함)·`registry`를 각 1회 읽어 **바이트 SHA와 파싱 객체를 하나의 번들**(`single_read_rule=ONE_READ_BYTES_SHA_AND_PARSED_OBJECT_BOUND`)로 결합하고, `_decision_input_identity(dump, bundle)`가 그 번들 SHA와 캐시 일치를 원장 최초 해시와 대조한다.
  - 초기 메모리 캐시와 현재 디스크 파일이 다르면 `<name>_initial_cache_differs_from_current_file` 태그로 `DECISION_INPUT_CHANGED_BLOCKED`(EXIT 78, `final_trust_verdict=FAIL`, 원장 `BLOCKED`, `COMPLETED` 전이 없음).
  - `_common_gate`/`_validate_inputs`/`_fixed_comparison`/`_additional_status`/`_evidence_finalize`/`_build_result_obj`/`_dispatch_phase`/`run_fresh`/`resume` 전 경로가 같은 번들 객체만 판정에 전달하고, `evidence.verdict_basis.decision_input_bundle_rule`과 `evidence.decision_input_identity`에 그 규칙을 기록한다. `ex01.evaluate_approval(preloaded_*)`, `ex03.verify_registry_binding(preloaded_*)`로 재읽기 제거.
- **대응 시험**: `REMED-F02-SAME_PROCESS_AUTHORIZATION_CHANGE_BLOCKED`, `REMED-F02-SAME_PROCESS_REGISTRY_CACHE_VS_DISK_RESTORED_BLOCKED`(디스크는 원장 해시와 일치하지만 캐시 불일치로 차단), `REMED-F02-SAME_PROCESS_REGISTRY_CHANGE_BLOCKED`, `REMED-F02-SINGLE_READ_BUNDLE_USED_FOR_JUDGEMENT`, `TC-06` — 전건 PASS.

### REMED-F03 (High) — GO 쓰기 정직성·`on_spawn` 엄격성 (`ex06_supervisor.py`, `ex08_pipeline.py`)
- **교정 전 결함**: GO 파이프 `os.write`의 `OSError`를 무시하고 `gate_signal_sent=True`·`on_gate_sent` 호출을 수행했으며, `on_spawn`은 `False`만 아니면(`None`, `0`, 객체) 통과시켜 GO를 보냈다(사전 재현: `None → NORMAL_EXIT_0`, 사망 자식에 GO 쓰기 실패 → `gate_signal_sent=true`, `on_gate_sent` 호출됨).
- **교정 후**:
  - GO 파일 쓰기는 실제 기록 바이트 수(`written == len(GATE_GO_TOKEN)`)와 예외 없음이 확인될 때만 `gate_signal_sent=True`·`on_gate_sent` 호출. 실패 시 `gate_signal_sent=False`, `gate_send_error="OSError:…"`, `on_gate_sent_called=False`, `spawned=False`, 분류 `BLOCKED_GATE_GO_SEND_FAILED`, gate에서 자식 회수.
  - `on_spawn` 승인은 `type(resp) is bool and resp is True`만 허용. 그 외는 `BLOCKED_ON_SPAWN_NOT_EXPLICIT_TRUE`, GO 미전송, 자식 회수(`GATE_NO_GO_EXIT=125`), `on_spawn_response_type`/`on_spawn_response_is_explicit_true` 기록. `False`는 기존 `BLOCKED_OWNERSHIP_NOT_HELD_BEFORE_RUNNING` 유지, 예외는 `BLOCKED_ON_SPAWN_EXCEPTION` 유지.
  - 파이프라인 수준 GO 실패는 `EXECUTION_UNCERTAIN / UNCONFIRMED`로 기록되고 증거 `child`에 `gate_signal_sent=false`, `gate_send_error`, `on_gate_sent_called=false`, `observation_states=[FORK_OBSERVED, GATE_REJECTED_CONFIRMED]`가 남는다.
- **대응 시험**: `REMED-F03-GO_WRITE_FAILURE_NOT_RECORDED_AS_SENT`, `REMED-F03-GO_WRITE_FAILURE_PIPELINE_UNCERTAIN_NOT_PASS`(in-process `os.write` 1바이트 GO 토큰 주입), `REMED-F03-ON_SPAWN_NON_EXPLICIT_TRUE_REJECTED`(None·0·"true"·dict·list), `TC-08`, `TC-09` — 전건 PASS.

### REMED-F04 (Medium) — 증거 단일 읽기 (`ex08_pipeline.py`)
- **교정 전 결함**: 3경로 모두 `sha256_file` + `load_json_strict` 이중 읽기(사전 재현: 파일 열기 2/2/2회).
- **교정 후**: `VERIFIED` 증거 재사용(`_verify_complete` 5단계)·`COMPLETED` 재개(`_resume_completed`)·`EXECUTION_UNCERTAIN` 재개(`_resume_uncertain`) 모두 `load_json_strict` 단일 읽기의 `(객체, 오류, SHA, 바이트수)`를 원장 SHA와 직접 대조하고 그 동일 객체를 검증기·판정에 사용한다.
  - audit hook 파일 열기 실측: **1 / 1 / 1회** (`REMED-F04-EVIDENCE_SINGLE_READ_IDENTICAL_OBJECT_ALL_PATHS`, `TC-07`).
  - 단, `VERIFIED` 재사용 경로에서 `ledger.complete()`가 전이 전 자체 증거 SHA 무결성 재확인을 수행하므로(원장 내장 검사, 별도 호출 1회로 기록) `ledger.complete` 내장 검사까지 포함한 파일 열기 횟수는 2회다. 시험은 파이프라인 읽기 횟수를 1회로 분리 집계하되 원장 내장 검사 호출 사실(`ledger_complete_internal_integrity_check_called=1`)을 뺀 것이 아니라 **별도로 기록**해 숨기지 않았다(아래 8절).
- **대응 시험**: `REMED-F04-EVIDENCE_SINGLE_READ_IDENTICAL_OBJECT_ALL_PATHS`, `TC-07` — PASS.

### REMED-F05 (Medium) — 실제 `ledger.complete()` 예외 분기 시험 (`trust_closure_harness.py` 신규)
- **교정 전 결함**: 기존 `ELR1-F02-COMPLETE_REFUSED_VERDICTS_NOT_PASS`는 `complete()` 호출 전 증거 SHA 불일치 분기(`EVIDENCE_SHA_MISMATCH_ON_RESUME_BLOCKED`)만 관찰했고, 실제 `ledger.complete()` 예외 분기를 지나는 시험은 0건이었다(사전 재현에서 기존 시험 원인 문자열·하니스 참조 0건 확인). 기존 시험·기대값은 그대로 보존했다.
- **교정 후 추가 시험**:
  1. `REMED-F05-COMPLETE_REFUSED_NORMAL_COMPLETION_ACTUAL_LEDGER_COMPLETE_EXCEPTION`: 신규 증거로 완료 시도 중 `ExecutionLedger.complete`가 `LedgerTransitionError`를 던지는 분기(in-process 패치 주입, 호출 1회) → RC 78, `COMPLETE_REFUSED`, `complete_refusal_branch=NEW_EVIDENCE_BEFORE_COMPLETE`, 강제 비PASS(`final_trust_verdict=FAIL`), `evidence_chain_valid=false`, 원장 `VERIFIED`·`COMPLETED` 전이 없음.
  2. `REMED-F05-COMPLETE_REFUSED_EVIDENCE_REUSE_ACTUAL_LEDGER_COMPLETE_EXCEPTION`: **패치 없는 실제 원장 거부** — 기록된 증거 SHA는 디스크 파일과 일치·검증 OK인데 원장 행의 `evidence_path`가 없는 파일을 가리켜 `ledger.complete()`가 스스로 `COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT`를 발생 → `COMPLETE_REFUSED`, `EVIDENCE_REUSE_BEFORE_COMPLETE`, `evidence_reused_existing=true`, 원장 `VERIFIED`, 강제 비PASS.
  3. `REMED-F05-COMPLETE_REFUSED_EXTERNAL_CONSUMER_AUDIT_PASS_FALSE` / `..._NORMAL_BRANCH_EXTERNAL_CONSUMER_AUDIT_PASS_FALSE`: 거부 후 디스크 증거 파일이 PASS 형태·`evidence_validation.ok=true`여도 외부 소비 함수가 `audit_pass=false`(원장 지정·내장 스냅샷·증거 단독 모두), `evidence_claimed_pass=true`/`evidence_self_valid=true`와 분리 유지.
- **대응 시험**: 위 4건 + `TC-04` — PASS.

### REMED-F06 (Medium) — 관측 상태 정직 분리 (`fixture_synthetic_child.py`, `ex06_supervisor.py`, `ex07_evidence.py`, `ex08_pipeline.py`)
- **교정 전 결함**: fixture가 beacon 생성 예외를 삼켰고(`except BaseException: pass`, 실패 표시 없음), 슈퍼바이저·복구 관측은 beacon 0개를 곧 "프로그램 미진입"(`program_entry_observed=false, count=0`)으로 단정했다(사전 재현: 자식이 정상 종료 0·유효 JSON인데도 미진입으로 기록; 복구 경로도 GO 전송 후 beacon 없음을 미진입으로 단정).
- **교정 후**:
  - fixture는 beacon 생성 실패 시 stderr에 `PROGRAM_ENTRY_BEACON_CREATE_FAILED:<ExcType>:<msg>`를 기록한다.
  - 관측 상태를 `FORK_OBSERVED`, `GO_SENT_CONFIRMED`(원장 이벤트 `GATE_GO_SENT_CONFIRMED` 기록), `GATE_REJECTED_CONFIRMED`(GO 미전송·gate 종료 확인), `PROGRAM_ENTRY_OBSERVED`, `PROGRAM_ENTRY_UNCONFIRMED`로 분리. GO 전송 확인 후 beacon 미관측은 `program_entry_observed=None, program_entry_count=None, program_entry_state=PROGRAM_ENTRY_UNCONFIRMED`로 기록(미진입 단정 금지). 필드: `observation_states`, `program_entry_state`, `gate_observation_state`, `gate_send_error`, `beacon_observed`, `beacon_creation_failure_reported`.
  - COMPLETED 증거 검증에 `COMPLETED_CHILD_PROGRAM_ENTRY_UNCONFIRMED`(UNCONFIRMED는 통과 불가 → BLOCKED 비PASS) / `COMPLETED_CHILD_PROGRAM_ENTRY_NOT_OBSERVED` 추가. 결함 시험에서 원본 검증 코드 목록이 결과 `evidence_validation_issues`에 보존된다.
  - 복구 분기(`resume`의 `DISPATCH_MARKED`/`RUNNING`): `DISPATCH_MARKED`는 fork 미관측, `RUNNING`+beacon=OBSERVED, `RUNNING`+GO 이벤트+beacon 없음=UNCONFIRMED, `RUNNING`+GO 이벤트 없음=`PROGRAM_ENTRY_NOT_ENTERED_GATE_NOT_RELEASED_CONFIRMED`(기존 `ELR1-F03-PARENT_DEATH_BEFORE_GO`의 `false/0` 기대 보존).
- **대응 시험**: `REMED-F06-BEACON_FAILURE_PROGRAM_ENTRY_UNCONFIRMED_SUPERVISOR`(cwd `chmod 0555`로 beacon 생성 실패 유도), `REMED-F06-BEACON_FAILURE_PIPELINE_NOT_COMPLETED_PASS`, `REMED-F06-GO_SENT_NO_BEACON_RECOVERY_PROGRAM_ENTRY_UNCONFIRMED`, `REMED-F06-NORMAL_OBSERVATION_STATES_COMPLETE`, `TC-10` — PASS.

### REMED-F07 (Low) — `EXECUTION_UNCERTAIN` 엄격 재검증 + 최초 미기록 재생성 시험 (`ex08_pipeline.py`)
- **교정 전 결함**: 원장 `evidence_status`가 `None`이어도 검증 통과(`ok=True`)였고(사전 재현 `accepted_null_status_as_verified=true`), 원장 SHA·증거가 모두 없는 최초 재생성 경로의 부정 시험이 없었다.
- **교정 후**:
  - 원장 `evidence_status == "EXECUTION_UNCERTAIN"`이고 증거 파일 상태도 `EXECUTION_UNCERTAIN`일 때만 `status_ok=True`. `None`은 `reverification.evidence_status_match=false`, `ledger_evidence_status_recorded=false`, 사유 `…STATUS_MISMATCH…`로 RC 78 차단(UNCONFIRMED).
  - 미기록 재생성: 원장 SHA·경로 없음 + 파일 없음 → 전용 규칙으로 1회 재생성(`_finalize_uncertain`, `uncertain_evidence_regenerated=true`), 재검증 항목(`sha_match`, `path_match`, `identity_match`, `evidence_status_match`, `validator_rule=UNCERTAIN_DEDICATED_RULE_V1`)을 **단일 읽기**로 검증. 성공 시에도 `RESUME_REFUSED` / `UNCONFIRMED`, 재실행 없음(`spawn_count=1` 유지, 2차 재개도 재검증만). 쓰기 실패(`--inject-evidence-write-failure`)·영속 후 원장 기록 전 중단(`DURING_EVIDENCE_GENERATION` SIGKILL → 다음 재개에서 `unrecorded_evidence_file_present=true`로 차단) 모두 RC 78 / UNCONFIRMED. 실패·중단·미기록 모두 PASS 불가.
- **대응 시험**: `REMED-F07-UNCERTAIN_REGEN_FROM_UNRECORDED_SUCCESS_UNCONFIRMED`, `REMED-F07-UNCERTAIN_REGEN_WRITE_FAILURE_BLOCKED_UNCONFIRMED`, `REMED-F07-UNCERTAIN_REGEN_INTERRUPTED_THEN_RESUME_BLOCKED_UNCONFIRMED`, `REMED-F07-UNCERTAIN_LEDGER_EVIDENCE_STATUS_NULL_REJECTED`, `TC-11` — PASS.

---

## 4. 신규 시험 `CONS-01~10` · `TC-01~12` (전건 PASS)

### CONS-01~10 (`REMED-F01` 소비 계약)
| ID | 검증 내용 | 결과 |
|---|---|---|
| CONS-01 | `evidence_chain_valid` 필드 누락 → `audit_pass=false`(원장 소비·내장 모두), `EVIDENCE_CHAIN_VALID_NOT_EXPLICIT_TRUE`; 정상 대조 PASS | PASS |
| CONS-02 | `evidence_chain_valid=null` → 거부, `evidence_chain_valid_type=NoneType` | PASS |
| CONS-03 | `0, 1, "true", "True", [], {}, "yes"` 전부 거부, 정상은 strict bool True만 통과 | PASS |
| CONS-04 | 실행 A 결과 + 실행 B 증거 결합(원장·내장 소비 모두) → `EXECUTION_ID_MISMATCH` | PASS |
| CONS-05 | 결과·증거 `approval_record_id` 불일치 → `APPROVAL_RECORD_ID_MISMATCH` | PASS |
| CONS-06 | 원장 기록 전 디스크 잔존 정상 형태 증거(원장 `VERIFIED`, SHA null): 증거 단독·자가·가짜 결과·원장 소비 모두 `audit_pass=false`; `evidence_claimed_pass=true`, `evidence_self_valid=true` 분리 | PASS |
| CONS-07 | 성공 형태 증거 + 원장 SHA 없음 → `LEDGER_EVIDENCE_SHA_NOT_RECORDED`, `LEDGER_NOT_COMPLETED` | PASS |
| CONS-08 | 완료 후 증거 파일 변조(파일 SHA 변경) → `EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER` | PASS |
| CONS-09 | 최상위 `final_trust_verdict`와 내부 `verdicts` 불일치 → `RESULT_TOP_LEVEL_INTERNAL_VERDICT_MISMATCH`/`RESULT_EVIDENCE_VERDICTS_MISMATCH` | PASS |
| CONS-10 | 완전 결속된 정상 실행: 원장 DB 소비·내장 스냅샷 소비 모두 `audit_pass=true`, 3개념 모두 true, `LEDGER_DB_READ`/`RESULT_EMBEDDED_LEDGER_SNAPSHOT` 출처 구분 | PASS |

### TC-01~12 (Astra §17.3 완료 조건)
| ID | 검증 내용 | 결과 |
|---|---|---|
| TC-01 | 체인 필드 누락·null·비bool 타입 미통과 | PASS |
| TC-02 | 다른 실행 결과·증거 조합 미통과 | PASS |
| TC-03 | 원장 기록 전 정상 형태 증거 단독 소비 미통과 | PASS |
| TC-04 | 실제 원장 완료 거부 후 외부 소비 PASS 금지 (`COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT`, `ledger_state=VERIFIED`) | PASS |
| TC-05 | 디스크 강등 재기록 실패(`--inject-disk-downgrade-failure`) + 원장 기록 실패(`--inject-ledger-record-failure`) 결합: 디스크에 PASS 형태 증거 잔존해도 `BLOCKED`, 원장 SHA null, 외부 소비 `audit_pass=false` | PASS |
| TC-06 | 동일 프로세스 내 입력 변경(`Pipeline` 초기화 후 `authorization.json` 변경) → `DECISION_INPUT_CHANGED_BLOCKED`, `final_trust_verdict=FAIL`, `COMPLETED` 전이 없음 | PASS |
| TC-07 | 3경로 증거 파일 열기 1/1/1회 + 변조 증거 재개 `ALREADY_COMPLETED_EVIDENCE_TAMPERED` | PASS |
| TC-08 | GO 쓰기 실패를 성공으로 기록하지 않음(`gate_signal_sent=false`, `gate_send_error` 기록, `on_gate_sent` 미호출) | PASS |
| TC-09 | `on_spawn` 명시적 `True` 외 응답(None·0·"true"·dict) 실행 차단·GO 미전송·자식 회수 | PASS |
| TC-10 | beacon 생성 실패(읽기 전용 cwd) → 프로그램 실행·결과는 있으나 `PROGRAM_ENTRY_UNCONFIRMED`(None/None), 미진입 단정 아님 | PASS |
| TC-11 | 최초 미기록 `EXECUTION_UNCERTAIN` 재생성 성공·실패 모두 비PASS·UNCONFIRMED 유지 | PASS |
| TC-12 | 기존 정상 합성 완료·`COMPLETED` 재개 경로 보존(`spawn_count=1`), 기존 회귀 하니스 7종 r1-remed와 바이트 동일, 157 레거시 ID 핀 | PASS |

---

## 5. 교정 전 재현 (`pre-fix-trust-closure-repro.json`)

- 방법: `r1-remed` 38파일을 임시 루트의 별도 사본(`prefix_copy`)으로 바이트 복사하고 사본의 `iaas_exec_common.py` 경로 상수 2개(`OUT_DIR`, `TMP_ROOT`)와 `fixture_synthetic_child.py`의 쓰기 시도 경로 상수 1개만 적응해 교정 전 코드를 실제 실행·import했다(사본 소스 실행 중 SHA 불변 `copy_source_unchanged_during_repro=true`, `r1-remed` 원본 38파일 전후 해시 불변 `r1_remed_originals_unchanged=true`).
- 결과: **`REMED-F01`~`REMED-F07` 전부 `reproduced=true`** (`all_reproduced=true`)

| 항목 | 교정 전 실측 | 교정 후 |
|---|---|---|
| F01 | 정상 실행 증거 단독 `audit_pass=true`; 체인 null/누락/0/"true" `true`; A 결과+B 증거 `true`; 원장 기록 전(`VERIFIED`, SHA null) 디스크 증거 단독 `true` | 전부 `false` (`CONS-01~08`) |
| F02 | 초기화 후 `authorization.json` 변경(파일 SHA 변경) → `COMPLETED/PASS`, `identity_verified=true`; 변조 레지스트리 캐시 후 디스크 원복 → `COMPLETED/PASS`(변조 `ADD-UNREG-900` 캐시로 판정) | `DECISION_INPUT_CHANGED_BLOCKED` / `FAIL` (`REMED-F02-*`, `TC-06`) |
| F03 | `on_spawn=None` → `spawned=true, NORMAL_EXIT_0`; 사망 자식에 GO 쓰기 실패 → `gate_signal_sent=true`, `on_gate_sent` 호출됨, 오류 사유 없음 | `spawned=false`, `gate_signal_sent=false`, 오류 기록, 콜백 미호출 (`REMED-F03-*`, `TC-08/09`) |
| F04 | 증거 파일 열기 2 / 2 / 2회 | 1 / 1 / 1회 (`REMED-F04-*`, `TC-07`) |
| F05 | 기존 `COMPLETE_REFUSED` 시험은 완료 전 SHA 불일치 분기(`EVIDENCE_SHA_MISMATCH_ON_RESUME_BLOCKED`)에 그침, 실제 `complete()` 예외 참조 시험 0건 | 실제 `complete()` 거부 분기 2종 + 외부 소비 시험 (`REMED-F05-*`, `TC-04`) |
| F06 | 자식 정상 종료(exit 0, 유효 JSON)인데 `program_entry_observed=false, count=0`; fixture beacon 예외 삼킴(실패 표시 없음); GO 후 복구도 미진입 단정 | `PROGRAM_ENTRY_UNCONFIRMED` (`REMED-F06-*`, `TC-10`) |
| F07 | 원장 `evidence_status=null` 수용(`reverification.ok=true`); 미기록 재생성 시험 0건 | null 거부(`STATUS_MISMATCH`) + 재생성 성공/실패/중단 시험 (`REMED-F07-*`, `TC-11`) |

---

## 6. 재현 방법

```
cd /workspace/downloads/iaas-execution-layer-trust-closure-01
python3 -I -B -S frozen_224_snapshot.py --before     # 동결 224 전 스냅샷 (임시 루트)
python3 -I -B -S run_all_tests.py                    # 206 시험 → test-results.json, proof, resource 등
python3 -I -B -S trust_closure_pre_fix_repro.py --out pre-fix-trust-closure-repro.json
sha256sum -c SHA256SUMS.txt                          # 40파일 전건 OK
```
- `run_all_tests.py`는 종료 시 임시 루트를 스스로 정리한다(잔여 0). `trust_closure_pre_fix_repro.py`도 자신의 사본·작업 디렉터리를 정리한다.
- 재실행 시 `frozen_224_snapshot.py --before`를 먼저 다시 찍어야 `frozen-224-unchanged-proof.json`이 갱신된다(정리 단계에서 before 스냅샷이 삭제되기 때문).

---

## 7. 자원·관측 (`resource-usage.json`, `observation-metrics.json`)

| 항목 | 한도 | 관측값 | 관측 방법 / 한계 |
|---|---|---|---|
| 임시 파일 피크 | 30 | **21** | 프로세스 내 샘플러 스레드 5ms 간격 12,036회 샘플링(연속 관측 아님) |
| 임시 바이트 피크 | 50,000,000B | **537,950B** | 동일 샘플러 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 종료 후 자체 임시 루트 전체 순회 |
| 실행 시간 | 300s | **62.84s** | 단조 시계 |
| 자동 재시도 | 0 | **0** | 프로세스 내 카운터(재시도 코드 경로 없음) |
| 허용 루트 쓰기 | — | 453회 / 1,700,239B (`tmp_root` 445, `out_dir` 8) | 자체 쓰기 래퍼 카운터(프로세스 내부만; 자식 프로세스 쓰기는 RLIMIT_FSIZE=0 커널 강제로 별도) |
| 거부된 허용 외 쓰기 시도 | — | 3 | 쓰기 래퍼가 `WriteBoundaryError` 발생시킨 횟수 |
| **OS 수준 허용 외 쓰기 전수 관측** | — | **`null` (UNOBSERVED)** | 오프라인 환경에 OS 전수 파일시스템 감사 없음 — 자체 래퍼 카운터만 존재. 숨기지 않고 미관측으로 표기 |
| **추가 과금** | 0원 | **`null` (UNOBSERVED)** | 오프라인·청구 피드 없음. 비용 `$0`은 정책 한도이며 계측값은 미관측 |

- `resource-usage.json`의 모든 관측 항목은 `policy_limit / observed_value / observation_method / coverage`를 갖추고, `unobserved_items`에 `additional_charge_microusd`, `outside_allowed_roots_writes(OS_LEVEL_FULL_FS_AUDIT)`를 명시했다(`GLOBAL-OBSERVATION-STRUCTURED-NULL-UNOBSERVED` PASS).
- `observation-metrics.json`은 파이프라인 자식의 쓰기 관측이 프로세스별 `evidence.boundary_observation.write_observation`에 기록되고 프로세스 경계를 넘어 합산되지 않음을 명시한다.

---

## 8. 안전 경계·미확인 항목 (정직 고지)

- **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `no_execution_authorized=true`. ELR1-F07 준비 게이트 5개 모두 `UNCONFIRMED`(`not_ready_reasons` 5건), `tr_gates_confirmed=0/5`(TR-GATE-02는 `PARTIAL_FIXTURE_ONLY`, 나머지 4개 `NOT_READY_UNCONFIRMED`), 고정 회귀 663건 `NOT_RUN`.
- **`ledger.complete()` 내장 SHA 검사**: `VERIFIED` 증거 재사용 경로에서 `ledger.complete()`가 전이 전 증거 파일 SHA를 자체 재확인하므로(원장 무결성 검사 1회) 이 경로의 전체 파일 열기는 원장 내장 1회가 더해진다. REMED-F04의 "단일 읽기" 대상은 파이프라인의 해시-파싱 이중 읽기이며, 시험은 원장 내장 검사를 제거하지 않고 별도 호출로 기록한다(`ledger_complete_internal_integrity_check_called=1`).
- **REMED-F05 정상 완료 분기 시험**: 이 분기는 실제 `ledger.complete`를 in-process에서 `LedgerTransitionError`를 던지도록 일시 패치해 유도했다(호출 1회 확인). 기록된 증거 재사용 분기는 패치 없이 실제 원장 행 `evidence_path` 불일치로 원장 스스로 거부하게 했다.
- **REMED-F06 beacon 실패 유도**: 자식 cwd를 `chmod 0555`(uid 1000, 비루트)로 만들어 fixture beacon 생성이 실제로 `PermissionError`를 내게 했다(테스트 훅 없음). 정리 전 권한 복구.
- **교정 전 재현의 사본 적응**: `r1-remed` 원본을 직접 쓰지 않기 위해 별도 사본에서 경로 상수만 적응했다. 사본 소스 파일은 실행 중 변하지 않았고 `r1-remed` 38파일은 원본 폴더에서 무수정이다.
- **산출물 정리**: 신규 폴더에서만 `r1-remed` 시절 산출물 5건을 제거했다(2절). `r1-remed` 폴더는 38파일 그대로다.
- **업로드**: GitHub 등 외부 게시는 수행하지 않았다.

---

## 9. 산출물 (경로: `/workspace/downloads/iaas-execution-layer-trust-closure-01/`)

| 파일 | 역할 |
|---|---|
| `00-TRUST-CLOSURE-01-REPORT.md` | 이 보고서 |
| `SHA256SUMS.txt` | 자기 제외 비순환 SHA-256 목록(아래 40파일, 정렬 `sha256sum -c` 전건 OK) |
| `test-results.json` | 전체 206 시험 결과·GLOBAL 검사·경계 플래그 |
| `pre-fix-trust-closure-repro.json` | 교정 전 `REMED-F01~07` 재현 증거 |
| `frozen-224-unchanged-proof.json` | 동결 224파일 전후 무변경 증명 |
| `resource-usage.json`, `observation-metrics.json` | 자원·관측 기록(미관측 항목 `null` 명시) |
| `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | EX-10 후속 초안(NOT_READY/BLOCKED) |
| `ex01~ex10` 계열 소스, `iaas_exec_common.py`, `fixture_synthetic_child.py` | 교정된 실행 계층 소스 |
| `trust_closure_harness.py` | 신규 `CONS/TC/REMED` 시험 하니스 |
| `trust_closure_pre_fix_repro.py` | 교정 전 재현 스크립트 |
| `frozen_224_snapshot.py` | 동결 224 전후 스냅샷 도구 |
| `elr1_remed_harness.py`, `r1_compound_harness.py`, `ex08_fault_harness.py`, `ex02/ex04/ex05`, `ex09_track_bc_bridge.py`, `frozen_186_snapshot.py`, `r1_remed_pre_fix_repro.py` | r1-remed 바이트 동일 사본(기존 157 회귀 정의 무변경) |
| 스키마 5종, `frozen-baseline-142-sha256.json`, `el08-readonly-analysis.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `evidence-sample-*.json` | 기존 계약·참조·재생성 산출물 |
