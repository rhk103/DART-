# 00 — IAAS-EXECUTION-LAYER-R1 집중 교정 보고서 (ELR1-F01~07)

- 작업 단위: `IAAS-EXECUTION-LAYER-R1-FOCUSED-REMEDIATION` (사용자 승인 `#175912`, Astra 감사 회신 `IAAS-EL-R1-PILOT-001`, Handover `v11.6`)
- 계층: `IAAS-EXECUTION-LAYER-INTEGRATED-R1-REMED` v`1.2.0-remed` (R1 v1.1.0 위 집중 교정)
- 생성: 2026-12-28 (KST) · 산출물 폴더: `/workspace/downloads/iaas-execution-layer-r1-remed/` (평탄, 비순환 `SHA256SUMS.txt` 검증)
- 전용 임시 루트: `/workspace/.tmp/iaas_el_r1_remed/` (완료 후 잔여 0파일 / 0B)
- **기계시험 결과: 157/157 PASS · 0 FAIL**
  - 기존 R1 `125건` 회귀: 원본 R1 `test-results.json`의 시험 ID 125건 전부 존재·PASS (목적·기대값 수정 0, `r1_compound_harness.py`·`ex08_fault_harness.py` 원문 무변경 복사)
  - 신규 `ELR1-F01~07` 독립 부정 시험 `31건`: 31/31 PASS
  - 신규 전역 검증 `1건`(`GLOBAL-FROZEN-186-UNCHANGED`): PASS
- **동결 186파일(142 + R1 35 + Track A 9) 작업 전/후 SHA-256 전수 동일** (aggregate `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` = before = after, 변경·누락·추가 0)
- **`/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경** · 실제 `663건` 실행 0 · 외부 쓰기/네트워크/설치/비용 0 · `rhk103/DART-` 업로드 0
- 이 산출물은 **합성(fixture_only=true, independent_execution=false, real_candidate_executed=false)** 기계시험이며 실제 독립 검증 완료가 아니다. `TR-GATE-01~05` **0/5** 유지, EX-10 후속 초안 **`NOT_READY / BLOCKED`** 유지.

---

## 1. 산출물 구성 (`/workspace/downloads/iaas-execution-layer-r1-remed/`)

### 1.1 보고·재현·검증 산출물
| 파일 | 내용 |
|---|---|
| `00-EXECUTION-LAYER-R1-REMED-REPORT.md` | 본 보고서 |
| `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md` | EX-10 후속 초안 문서(ELR1-F07 준비 게이트 5조건 포함, `NOT_READY / BLOCKED`) |
| `ex10-next-real-execution-approval-draft-r1-remed.json` | 위 초안의 기계 판독본 |
| `pre-fix-elr1-repro.json` | **교정 전 반례 재현 결과** — ELR1-F01~07 7/7 `reproduced=true` (교정 전 remed 복사본 실행, 코드 SHA before=after) |
| `r1_remed_pre_fix_repro.py` | 위 반례 재현기(교정 전 코드 실행 전용) |
| `test-results.json` | 157건 시험 ID·판정·상세, 그룹 집계, 74건 v1.0 회귀 핀, 전역 검사 |
| `frozen-186-unchanged-proof.json` | 동결 186파일(112+30+35+9) 전/후 SHA-256 비교 증명 |
| `frozen_186_snapshot.py` | 위 스냅샷/비교 도구 |
| `frozen-baseline-142-sha256.json` | 동결 142파일(112 + v1.0.0 30) 전후 비교(러너 산출) |
| `ex08-fault-matrix-results.json` | 12개 장애 경계·자식 시나리오 7·승인 게이트 5·원장 실패 5·동시성 결과 |
| `ex09-track-bc-bridge-results.json` | Track C-R1/Track B-R1 읽기 전용 연동 결과 |
| `el08-readonly-analysis.json` | EL-08 읽기 전용 분석(E2E `--no-out`, 이전 의존성 26파일) |
| `resource-usage.json` / `observation-metrics.json` | 구조화 관측 레코드(정책한도/관측값/방법/커버리지 분리) |
| `evidence-sample-fixture-normal.json` / `evidence-sample-execution-uncertain.json` | 정상·불확실 증거 샘플(교정 후 7단 판정·게이트 관측·소비 계약 포함) |
| `SHA256SUMS.txt` | 자기 제외 전 산출물 목록(비순환), `sha256sum -c` 0 mismatch |

### 1.2 교정 코드·시험 하네스
| 파일 | 교정 여부 | 역할 |
|---|---|---|
| `ex08_pipeline.py` | **교정** | ELR1-F01/F02/F04/F05/F06 (+F03 파이프라인 배선) |
| `ex06_supervisor.py` | **교정** | ELR1-F03 부모 GO 게이트·fork/프로그램 진입 분리 관측 |
| `ex07_evidence.py` | **교정** | ELR1-F06 소비 계약·소비자 헬퍼, ELR1-F02 비-PASS 강제, F03 증거 필드, F05 결정 입력 기록 |
| `ex10_approval_package.py` | **교정** | ELR1-F07 준비 게이트 5조건·승격 규칙·후속 출력 파일명 |
| `fixture_synthetic_child.py` | **교정** | ELR1-F03 독립 프로그램 진입 관측(beacon), 전용 임시 루트 경로 |
| `iaas_exec_common.py` | 경로 상수만 | `OUT_DIR` → `iaas-execution-layer-r1-remed`, `TMP_ROOT` → `.tmp/iaas_el_r1_remed`, `LAYER_ID/VERSION` |
| `run_all_tests.py` | 배선 | 신규 `elr1_remed_harness` 실행 추가, 동결 186 스냅샷 보존·증명 추가(기존 125건 시험 정의 무변경) |
| `elr1_remed_harness.py` | **신규** | ELR1-F01~07 독립 부정 시험 31건 |
| `ex01`·`ex02`·`ex03`·`ex04`·`ex05`·`ex08_fault_harness`·`ex09_track_bc_bridge`·`r1_compound_harness` | 무변경 복사 | R1 원문과 바이트 동일 |
| 스키마 5종 (`approval-record-v1.1`, `execution-authorization-v1`, `additional-registry-v1.1`, `evidence-record-v1`, `execution-layer-display-v1`) | 무변경 복사 | 계약 스키마 유지 |

---

## 2. 교정 전 반례 재현 (`pre-fix-elr1-repro.json`)

방법: R1 35파일을 remed 폴더에 복사해 경로 상수만 새 폴더로 적응한 **교정 전 코드**를 그대로 실행(`python3 -I -B -S`, 합성 fixture 자식, remed 전용 임시 루트)했다. 재현 전/후 remed 소스 SHA-256 동일(`remed_source_unchanged_during_repro=true`), 동결 R1 35파일에는 어떤 쓰기도 없음. **7/7 `reproduced=true`.**

| 결함 | 교정 전 실제 관찰 | 재현 |
|---|---|---|
| **ELR1-F01** | `AFTER_CHILD_STARTED` 킬 → 불확실 증거 기록(sha `c48558bd…`, final `UNCONFIRMED`) → `evidence.json` verdicts를 PASS로 변조(sha `8b683494…`, 원장 sha와 불일치) → 재개 시 원장 SHA·식별값·상태·전용 검증기 재확인 없이 **변조된 `final_trust_verdict=PASS`를 그대로 반환** | true |
| **ELR1-F02** | 증거 쓰기 실패 주입 → 상태·원장은 `BLOCKED`·증거 파일·원장 SHA 없음인데 **반환 `final_trust_verdict=PASS`**, `verdicts` 전체 PASS(검증 직후 계산값 재사용) | true |
| **ELR1-F03** | `run_child('sleep_short')`에서 `on_spawn`이 0.35초 뒤 `/proc/<pid>/cmdline` 관찰 → 이미 `fixture_synthetic_child.py --scenario sleep_short`로 **execve 완료**(거부는 사후 SIGKILL) | true |
| **ELR1-F04** | `COMPLETED` → `result.json` 삭제(증거 유지) → 재개 시 `evidence_chain_valid: true`, `final_trust_verdict: PASS` 반환(결과 파일 존재·원 SHA 미확인). `result.json` 손상 시에도 동일 | true |
| **ELR1-F05** | `RESULT_CAPTURED`에서 `registry.json` 변경 후 재개 → 변경된 기준으로 `COMPLETED`·final `FAIL`(교정 전 결론 PASS→FAIL로 바뀜). `VERIFIED`에서 `authorization.json` 변경 후 재개 → 재확인 없이 `COMPLETED`·final `PASS` | true |
| **ELR1-F06** | `failing_check` 완료: legacy `verdict=PASS` + `final_trust_verdict=FAIL` 공존. 증거에 소비 계약 필드 없음, `consume_audit_verdict` 헬퍼 없음 → 레거시 값만 읽는 소비자는 PASS로 오판 | true |
| **ELR1-F07** | EX-10 초안에 `NOT_READY/BLOCKED` 표기는 있으나 5개 준비 조건(동결 원본 무변경·전용 출력 위치·109개 ID 전수 확보·readback 검증 보존·이전 의존성 고정)을 묶는 준비 게이트·승격 규칙 부재 | true |

---

## 3. ELR1-F01~07 교정 전 → 후

### ELR1-F01 (Critical) — `EXECUTION_UNCERTAIN` 재개 증거 재검증
- **교정 내용** (`ex08_pipeline.py` `_resume_uncertain`, `resume()`의 `EXECUTION_UNCERTAIN` 분기 대체):
  - 증거 JSON을 읽어 `verdicts`를 복사하던 코드 제거. 재개 시 ① 원장 기록 증거 SHA-256 vs 현재 파일 SHA ② 원장 증거 경로 = 현재 증거 경로 ③ 증거 `execution_id`·`approval_record_id` = 원장 실행/승인 식별값 ④ 증거 상태 `EXECUTION_UNCERTAIN` = 원장 evidence_status ⑤ **전용 검증기 `validate_evidence_uncertain(require_attestation=True)`** 을 모두 재확인.
  - 하나라도 불일치(변경·누락·손상·위조) → `UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED`(rc 78) + `final_trust_verdict=UNCONFIRMED` 고정 + 원장 이벤트(`UNCERTAIN_EVIDENCE_REVERIFICATION_FAILED` / `UNCERTAIN_EVIDENCE_MISSING_ON_RESUME`), **어떠한 경우에도 PASS 승격 금지**(검증 통과 시에도 `UNCONFIRMED`만 반환).
  - 원장에 기록된 증거 SHA가 있는데 파일이 없으면 **재생성하지 않고** 차단. 기록 자체가 없는 경우(불확실 확정 중 크래시)만 전용 규칙으로 1회 생성 후 같은 재검증 경로로 통과.
  - 재개 응답에 `reverification` 블록(ledger sha, current sha, sha/path/identity/status/validator match) 첨부.
- **교정 후 관찰**: 정상 불확실 증거 → `RESUME_REFUSED`·final `UNCONFIRMED`·`reverification.ok=true`(SHA·경로·식별·상태·검증기 전부 match), 재실행 0(spawn 1 유지). 변조 → 차단·UNCONFIRMED(`sha_match=false`). 누락 → 차단·파일 재생성 0. 식별값 불일치 → 차단(`identity_match=false`). `COMPLETED/PASS` 위조(원장 SHA까지 갱신) → 차단(상태·검증기 불일치).
- **시험**: `ELR1-F01-UNCERTAIN_VALID_RESPONSE_NO_PASS`, `…EVIDENCE_TAMPERED_BLOCKED_NO_PASS`, `…EVIDENCE_MISSING_BLOCKED_NO_PASS`, `…EVIDENCE_IDENTITY_MISMATCH_BLOCKED`, `…FORGED_COMPLETED_EVIDENCE_BLOCKED` (5/5 PASS).

### ELR1-F02 (High) — 증거 저장·readback·원장 기록 실패 시 PASS 금지
- **교정 내용** (`ex08_pipeline.py` `_evidence_finalize` 재구성, `_verify_complete`, `ex07_evidence.py` `force_non_pass_verdicts`):
  - 순서·조건을 구조적으로 고정: ① 검증 ② 영속 ③ readback+attestation 재검증 ④ **검증·readback 통과한 경우에만** 원장 `record_evidence` ⑤ `ok = 영속 AND readback AND 검증 AND (원장 기록 또는 skip)`.
  - 실패 시 반환 `verdicts`를 `force_non_pass_verdicts()`로 강제(non-PASS 구조 보장: evidence_status `FAIL` 또는 원시 상태 `BLOCKED`)하고, 메모리·반환 증거 객체의 `verdicts`도 같은 강제값으로 교체해 검증 직후 계산된 PASS를 재사용할 수 없게 함.
  - 영속은 됐으나 readback/원장 기록이 실패하면 디스크의 성공 표기 증거를 `BLOCKED`·강제 non-PASS로 재기록(`disk_evidence_downgraded=true`, 원장 SHA 미기록 유지).
  - 모든 반환 경로 정리: `_verify_complete`의 검증실패·완료거부(`complete()` 예외)·증거 재사용 실패 경로, `_resume_completed` 재생성 경로 모두 강제 non-PASS. 신규 주입 플래그 `--inject-evidence-readback-failure`, `--inject-ledger-record-failure` 추가.
- **교정 후 관찰**: 쓰기 실패 → `BLOCKED`·final `FAIL`·증거 파일 없음·원장 SHA null. readback 실패 → `BLOCKED`·final `FAIL`·디스크 증거 `BLOCKED/FAIL`로 강등. 원장 기록 실패 → `BLOCKED`·final `FAIL`·`recorded=false`·디스크 강등. 기록된 증거 변조 후 완료거부 → 강제 non-PASS verdicts.
- **시험**: `ELR1-F02-EVIDENCE_WRITE_FAILURE_RETURNED_NOT_PASS`, `…EVIDENCE_READBACK_FAILURE_RETURNED_NOT_PASS`, `…LEDGER_RECORD_FAILURE_RETURNED_NOT_PASS`, `…COMPLETE_REFUSED_VERDICTS_NOT_PASS`, `…FORCE_NON_PASS_UNIT_INVARIANT` (5/5 PASS).

### ELR1-F03 (High) — fork/execve 사이 부모 GO 게이트와 진입 0 관측
- **교정 내용** (`ex06_supervisor.py` `run_child`, `fixture_synthetic_child.py`, `ex08_pipeline.py` `_dispatch_phase` / `resume()`):
  - `os.pipe()` 게이트 추가: 자식은 fork 후 `execve` **전에** 게이트 파이프 read로 블록. 부모가 `on_spawn`(소유권+원장 `mark_running`) 성공 후 GO 바이트(`b"G"`)를 쓸 때만 execve 진행. `on_spawn` 거부·`on_spawn` 예외·원장 기록 실패·부모 사망(파이프 EOF / `PR_SET_PDEATHSIG`) 시 자식은 게이트에서 `exit 125`로 종료(**프로그램 진입 0회**).
  - fork와 프로그램 진입을 분리 관측: (fork) `fork_observed`, `child_pid_forked`, `/proc/<pid>` 존재, 게이트 전 `/proc/<pid>/cmdline`이 supervisor임(`pre_exec_cmdline_is_supervisor`), `spawn_receipts.jsonl`(단계 `FORK_OBSERVED_BEFORE_EXECVE`), `gate_signal_sent`. (프로그램 진입) `fixture_synthetic_child.py`가 execve 직후 첫 행동으로 자기 cwd에 0바이트 `program_entry_<pid>.beacon` 생성(RLIMIT_FSIZE=0에서도 0바이트 생성 가능) → 부모가 `program_entry_observed`/`program_entry_count`로 독립 관찰. 부모 사망 시 recovery가 child_cwd beacon 목록을 증거에 기록.
  - 신규 fault point `AFTER_FORK_BEFORE_GATE_GO`(fork+RUNNING 원장 기록 후 GO 전 부모 SIGKILL), `on_gate_sent` 콜백에서 기존 `AFTER_CHILD_STARTED` 발생(GO 후). `AFTER_CHILD_STARTED` 킬 → 불확실 recovery 증거에 `fork_observed=true`, beacon 0 관측.
  - 파이프라인 `CHILD_NOT_SPAWNED` 경로는 증거 `child.spawned=false`·`fork_observed=true`·`gate_signal_sent=false`·`child_exit_at_gate.exit_code=125`·`program_entry_observed=false`를 남기고 `EXECUTION_UNCERTAIN`(final `UNCONFIRMED`)로 종결. `--inject-mark-running-failure` 추가.
- **교정 후 관찰**: `on_spawn` 0.35s 지연 중 `/proc/<pid>/cmdline`은 supervisor 그대로(교정 전엔 fixture), 거부 시 자식 `exit 125`·beacon 0. 원장 기록 실패 → fork 1(영수증 1)·원장 CHILD_SPAWNED 0·프로그램 진입 0·증거 `spawned=false`·검증 PASS. 부모 사망(GO 전) → 원장 `RUNNING`·child_pid 기록·영수증 1·자식 사망·beacon 0 → recovery `EXECUTION_UNCERTAIN`·`program_entry_count=0`. 정상 실행 → `gate_signal_sent=true`·beacon 1·`COMPLETED`/`PASS`.
- **시험**: `ELR1-F03-FORK_EXEC_GATE_BLOCKS_UNTIL_PARENT_GO`, `…LEDGER_RECORD_FAILURE_PROGRAM_ENTRY_ZERO`, `…PARENT_DEATH_BEFORE_GO_PROGRAM_ENTRY_ZERO`, `…NORMAL_GATE_GO_PROGRAM_ENTRY_OBSERVED`, `…ON_SPAWN_EXCEPTION_PROGRAM_ENTRY_ZERO` (5/5 PASS).
- **회귀 확인**: 기존 `EX08-FAULT-*` 12경계·`TCR-02-*`(영수증 1줄 계약 유지)·`TCR-07-SUPERVISOR_CHILD_PROCESS_ERROR_NOT_ZERO` 모두 PASS.

### ELR1-F04 (High) — COMPLETED 재개의 증거 자체 유효성 vs 전체 연결 유효성 분리
- **교정 내용** (`ex08_pipeline.py` `_resume_completed`):
  - `evidence_record_self_valid`(원장 SHA 일치·파싱·실행/승인 식별 일치·`validate_evidence(require_attestation=True)` 통과)와 `result_chain_valid`(현재 결과 파일 존재·원장 최초 결과 SHA/경로/실행ID/승인ID 일치)와 `decision_input_identity_verified`를 분리 계산.
  - `evidence_chain_valid = evidence_record_self_valid AND result_chain_valid AND decision_input_identity_verified`.
  - 증거는 유효한데 결과 파일만 누락·손상·변조이면 → `ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME`, `evidence_record_self_valid=true`, `evidence_chain_valid=false`, `result_chain_valid=false`, 강제 non-PASS verdicts(`FAIL`), 원장 이벤트 `COMPLETED_RESUME_RESULT_INTEGRITY_MISMATCH`, 원본·증거 파일 보존. 정상(증거·결과 모두 유효)일 때만 `evidence_chain_valid=true`·`PASS`.
- **교정 후 관찰**: 결과 누락 → `evidence_chain_valid=false`·final `FAIL`·증거 무변경. 결과 손상(`JSON_INVALID`)·변조(관측 행 수정) → 동일, 변조 파일 보존. 정상 재개 → `evidence_chain_valid=true`·final `PASS`·`RESUME_REFUSED ALREADY_COMPLETED_NO_REEXEC`·spawn 1.
- **시험**: `ELR1-F04-COMPLETED_RESULT_MISSING_CHAIN_INVALID`, `…RESULT_CORRUPT_CHAIN_INVALID`, `…RESULT_TAMPERED_CHAIN_INVALID`, `…VALID_CHAIN_PASS` (4/4 PASS).

### ELR1-F05 (Medium) — 판정 기준(registry/authorization) 승인 시점 원본 동일성 확인
- **교정 내용** (`ex08_pipeline.py` `_decision_input_identity`, `_verify_complete`, `_resume_completed`):
  - 원장이 최초 승인 시점에 기록한 `approval_sha256`·`authorization_sha256`(core canonical SHA)·`registry_sha256`·`command_pin_sha256`을 현재 판정 입력 파일과 대조하는 공통 헬퍼 추가.
  - `_verify_complete`(RESULT_CAPTURED/VERIFIED·신규 완료 경로) 진입 시 불일치면 `DECISION_INPUT_CHANGED_BLOCKED`로 원장 `BLOCKED` 전환, 증거에 `decision_input_identity` 기록, 강제 non-PASS verdicts(`FAIL`).
  - `_resume_completed`(증거 유지 재개·증거 재생성)에서 불일치면 재생성 없이 `RESUME_REFUSED ALREADY_COMPLETED_DECISION_INPUT_CHANGED` + `evidence_chain_valid=false` + 강제 non-PASS, 이벤트 `COMPLETED_RESUME_DECISION_INPUT_CHANGED`.
- **교정 후 관찰**: RESULT_CAPTURED에서 registry 변경 → 차단(`BLOCKED`, final `FAIL`), authorization 변경(VERIFIED) → 차단, approval 변경 → 차단. COMPLETED+증거 소실+registry 변경 → 재생성 거부·증거 미생성·final `FAIL`. COMPLETED+증거 유지+authorization 변경 → `evidence_chain_valid=false`·final `FAIL`.
- **시험**: `ELR1-F05-REGISTRY_CHANGED_RESULT_CAPTURED_BLOCKED`, `…AUTHORIZATION_CHANGED_VERIFIED_BLOCKED`, `…APPROVAL_CHANGED_RESULT_CAPTURED_BLOCKED`, `…COMPLETED_REGEN_DECISION_INPUT_CHANGED_REFUSED`, `…COMPLETED_DECISION_INPUT_CHANGED_CHAIN_INVALID` (5/5 PASS).

### ELR1-F06 (Medium) — legacy_verdict vs final_trust_verdict 소비 계약
- **교정 내용** (`ex07_evidence.py` `VERDICT_CONSUMPTION_CONTRACT`·`consume_audit_verdict`·`result_contract_compact`, `ex08_pipeline.py` `_result`, 증거 `verdict_consumption_contract`):
  - 계약 명시: 권위 필드는 `verdicts.final_trust_verdict` 하나뿐이며 감사 PASS는 `final_trust_verdict=='PASS' AND evidence_status=='COMPLETED' AND evidence_validation.ok AND evidence_chain_valid!=False` 일 때만 성립. `verdict`/`status`/`exit_code`는 비권위(프로세스 분류·처리 상태)로 열거.
  - 소비자 헬퍼 `consume_audit_verdict(result, evidence)` 추가: 레거시 PASS + 최종 FAIL/BLOCK → `audit_pass=false`·`legacy_verdict_would_misjudge=true`. 증거 미제시·검증 실패·chain 무효 → `audit_pass=false`.
  - 파이프라인 결과 JSON에 `verdict_scope: LEGACY_PROCESS_CLASSIFICATION_NOT_AUDIT_PASS`, `authoritative_verdict_field`, `verdict_consumption_contract`(compact) 추가. COMPLETED 증거에 계약 필드 누락 시 검증기(`_common_checks`)가 `VERDICT_CONSUMPTION_CONTRACT_MISSING`으로 거부.
- **교정 후 관찰**: `failing_check`(legacy PASS/final FAIL)·`extra_unregistered`(legacy PASS/final BLOCK)에서 `consume_audit_verdict` → `audit_pass=false`. 정상 완료는 검증된 COMPLETED 증거+chain 유효일 때만 `true`, 증거 없이 결과 JSON만이면 `false`.
- **시험**: `ELR1-F06-LEGACY_PASS_FINAL_FAIL_NOT_AUDIT_PASS`, `…LEGACY_PASS_FINAL_BLOCK_NOT_AUDIT_PASS`, `…NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`, `…CONSUMPTION_CONTRACT_EXPLICIT` (4/4 PASS).

### ELR1-F07 (Medium) — EX-10 후속 초안 준비 게이트 5조건
- **교정 내용** (`ex10_approval_package.py`):
  - `REAL_EXECUTION_READINESS_GATES`(ELR1-F07-G1~G5: `frozen_original_immutable`, `dedicated_output_location`, `detail_109_ids_complete`, `readback_validation_preserved`, `legacy_dependency_pins`) — 각각 `status=UNCONFIRMED`, `blocking=true`, 확정 조건·현재 미확정 사유 명시.
  - `READINESS_PROMOTION_RULE`(`ALL_FIVE_READINESS_GATES_CONFIRMED_REQUIRED`, `any_unconfirmed_keeps={NOT_READY, BLOCKED}`, `self_promotion_allowed=false`, `confirmed_count_now=0/5`), `real_execution_readiness=NOT_READY`, `real_execution_status=BLOCKED`, `not_ready_reasons` 5건, 열린 차단 항목 `EX10-OPEN-11~15` 추가, 문서 §0 준비 게이트 표 추가.
  - 후속 출력 파일명 분리: `ex10-next-real-execution-approval-draft-r1-remed.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md` (R1 원본 폴더·파일명 무변경).
- **교정 후 관찰**: 초안은 `NOT_READY/BLOCKED` + 5게이트 전부 `UNCONFIRMED` + 승격 규칙 0/5, `TR-GATE 0/5`, 663건 4후보 순차, `no_execution_authorized=true`.
- **시험**: `ELR1-F07-EX10_DRAFT_NOT_READY_BLOCKED_WITH_5_GATES`, `…GATE_CONFIRMATION_CONTENT`, `…SUCCESSOR_OUTPUTS_DEDICATED` (3/3 PASS).

---

## 4. 파일별 변경점 (R1 원문 대비)

| 파일 | 줄 수 | 변경 요약 |
|---|---|---|
| `ex08_pipeline.py` | 1,405 → 1,770 | `_resume_uncertain` 신설(F01), `_evidence_finalize` 재구성·강제 non-PASS·주입 3종(F02), `_decision_input_identity` 신설·검증/완료/재생성 적용(F05), `_resume_completed` 연결 유효성 분리(F04), `_result` 소비 계약 필드(F06), `on_spawn`/`on_gate_sent`/`AFTER_FORK_BEFORE_GATE_GO`·fork 관측(F03), `_verify_complete` 반환 경로 강제 non-PASS |
| `ex06_supervisor.py` | 386 → 524 | GO 게이트 파이프(fork 후 execve 전 블록), `_reap_gate_child`(exit 125 관측), `_read_proc_cmdline`, `on_gate_sent`, `fork_observed`/`gate_signal_sent`/`program_entry_observed`/`pre_exec_cmdline_is_supervisor`/`child_exit_at_gate` 반환, `on_spawn` 예외 처리 |
| `ex07_evidence.py` | 610 → 714 | `VERDICT_CONSUMPTION_CONTRACT`·`consume_audit_verdict`·`result_contract_compact`·`force_non_pass_verdicts`(F02/F06), 증거 `child` 게이트·진입 필드(F03), `decision_input_identity` 필드(F05), COMPLETED 증거 프로그램 진입·소비 계약 검증 |
| `ex10_approval_package.py` | 633 → 690 | 준비 게이트 5조건·승격 규칙·미준비 사유·열린 항목 5건·문서 §0·후속 파일명(F07), 임시 루트 문자열 갱신 |
| `fixture_synthetic_child.py` | 140 → 156 | `_mark_program_entry()`(execve 직후 0바이트 beacon, F03), `WRITE_ATTEMPT_PATH`를 전용 임시 루트로 |
| `iaas_exec_common.py` | 726 → 726 | `OUT_DIR`/`TMP_ROOT`/`LAYER_ID`/`LAYER_VERSION`·주석 경로만 변경(6줄) |
| `run_all_tests.py` | 779 → 822 | `elr1_remed_harness`·`frozen_186_snapshot` 연동, 시작 정리 시 `frozen_186_before.json` 보존, 종료 시 186 증명 생성 후 임시 루트 0 정리. 기존 125건 시험 코드·기대값 무변경 |
| `elr1_remed_harness.py` | 신규 57KB | ELR1-F01~07 부정 시험 30건 |
| `frozen_186_snapshot.py` | 신규 | 186파일 전/후 스냅샷·비교·증명 |
| `r1_remed_pre_fix_repro.py` | 신규 | 교정 전 반례 재현기 |

---

## 5. 시험 결과 (`test-results.json`, 157/157 PASS)

| 그룹 | 건수 | PASS | FAIL | 비고 |
|---|---:|---:|---:|---|
| EX-01 | 7 | 7 | 0 | v1.0.0 회귀 유지 |
| EX-02 | 5 | 5 | 0 | 회귀 유지 |
| EX-03 | 5 | 5 | 0 | 회귀 유지 |
| EX-04 | 7 | 7 | 0 | 회귀 유지 |
| EX-05 | 2 | 2 | 0 | 회귀 유지 |
| EX-06 | 7 | 7 | 0 | 자식 시나리오 7 (GO 게이트 후 정상 동작) |
| EX-07 | 2 | 2 | 0 | 정상·불확실 증거 샘플 검증 |
| EX-08 | 18 | 18 | 0 | 12 장애 경계 매트릭스 + 요약 + 승인 게이트 5 |
| EX-09 | 18 | 18 | 0 | Track B/C 연동 회귀 유지 |
| EX-10 | 4 | 4 | 0 | 초안 구조·상태 회귀 유지 |
| R1-COMPOUND | 43 | 43 | 0 | R1 복합 반례 43건 전부 그대로 PASS |
| **ELR1-REMED (신규)** | **31** | **31** | **0** | ELR1-F01 5 · F02 5 · F03 5 · F04 4 · F05 5 · F06 4 · F07 3 |
| GLOBAL | 8 | 8 | 0 | 112/30/142 불변, 임시 정리 0, 피크 한도, 시간, pycache 0, v1.0 74건 회귀 핀, 관측 구조, **186 불변** |
| **합계** | **157** | **157** | **0** | 원본 R1 125개 시험 ID 전부 존재·PASS (누락 0·실패 0), 신규 32건(ELR1 31 + GLOBAL 1) |

- 자원·관측(러너): 임시 피크 `19파일 / 419,792B`(한도 30/50MB), 시험 시간 `89.48초`(한도 300초), 허용 경로 쓰기 `328회 / 1,057,043B`(tmp 320·out 8), 거부된 쓰기 시도 `3회`, `outside_allowed_roots_writes` 관측값 `null`, `additional_charge_microusd` 관측값 `null`, 자동 재시도 계기값 `0`, 임시 잔여 `0파일/0B`, `__pycache__`/`*.pyc` 0.
- 74건 v1.0 회귀 핀(`GLOBAL-V100-74-REGRESSION-IDS-PRESENT-AND-PASS`): 누락 0·실패 0.

---

## 6. 동결 186파일·경계 검증 (`frozen-186-unchanged-proof.json`)

| 그룹 | 파일 수 | 바이트 | aggregate SHA-256 (전=후) |
|---|---:|---:|---|
| 동결 112파일(제품 68 + 검증도구 44) | 112 | 12,050,981 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` |
| v1.0.0 원본 30파일 (`downloads/iaas-execution-layer-01/`) | 30 | 533,408 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` |
| R1 원본 35파일 (`downloads/iaas-execution-layer-r1/`) | 35 | 982,029 | `4648cac97f100d85ddf8e84b1c6db16f6c407d134d4c9284830868b0fbf24e3f` |
| Track A 원본 9파일 (`downloads/iaas-track-a-early-interop-20261228/`) | 9 | 129,460 | `5600169b736e69427b88508e06476977be1be9427cf4ccba03cb10f8407bf56e` |
| **합계** | **186** | **13,695,878** | **`6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066`** |

- 비교 결과: `changed=[]`, `missing=[]`, `added=[]`, `identical=true`, `unchanged=true`.
- `python3 -I -B -S`만 사용, `shell=False`, 산출물·동결 디렉터리 `__pycache__`/`*.pyc` 0, 전용 임시 루트 완료 후 0파일/0B.
- `/workspace/dart` git HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(작업 전/후 동일), 제품 저장소 항목 수정 0, `rhk103/DART-` 업로드·수정 0, 외부 쓰기 0, 추가 비용 `$0`.

---

## 7. 제한사항·미확인·잔여 항목

1. 본 교정·시험은 합성 fixture(`fixture_only=true`) 기계시험이며, 독립 외부 감사(Astra)의 재검토·재실행은 아직 없다. TR-GATE-01~05는 **0/5** 그대로다.
2. ELR1-F03의 "프로그램 진입 0회" 관측은 fixture 프로그램이 execve 직후 자기 작업 디렉터리에 0바이트 beacon을 만드는 방식이며, 합성 fixture에만 적용된 관측 수단이다. 실 후보 실행에서는 별도 관측 설계·승인이 필요하다.
3. ELR1-F02의 readback 실패·원장 기록 실패는 합성 주입 플래그(`--inject-evidence-readback-failure`, `--inject-ledger-record-failure`)로 재현했다. 디스크 강등 재기록(`disk_evidence_downgraded`)은 best effort이며, 강등 재기록 자체가 실패하는 이중 장애에서는 원본 파일에 성공 표기가 남을 수 있으나 원장 SHA는 기록되지 않고 완료 전이는 차단된다.
4. ELR1-F01의 "불확실 증거 미기록 상태 재생성" 경로(원장 evidence_sha256 null + 파일 없음)는 정상 재개 대비 직접 부정 시험으로 별도 고정하지 않았다(재생성 후에도 동일 재검증 경로를 통과해야만 반환).
5. OS 수준 전수 파일시스템 쓰기 관측·실제 청구 관측은 미실시(`null`)이며, 앱 내부 텔레메트리와 샘플링 관측만 기록했다.
6. EX-10 후속 초안은 여전히 `NOT_READY / BLOCKED`이며 5개 준비 게이트·TR-GATE 0/5·열린 차단 항목 15건이 남아 있다. 실제 `663건` 재실행, 실제 승인 발급, E2E 109건 상세 수집 계약 확정은 이번 범위 밖이다(실행 0).
7. `iaas_exec_common.py`의 경로 상수(`OUT_DIR`/`TMP_ROOT`/`LAYER_ID`)는 새 폴더 적응용 변경이며 결함 교정이 아니다.
8. /workspace/dart 작업 트리에 기존 미추적 항목(`BLOCKED.md`, `reports/`)이 보이나 이번 작업에서 생성·수정하지 않았다(HEAD 무변경).

## 8. 경계 문구

이 산출물은 `IAAS-EXECUTION-LAYER-R1-FOCUSED-REMEDIATION` 합성 기계시험 결과다. `fixture_only=true`, `independent_execution=false`, `real_candidate_executed=false`. 합성 PASS를 실제 독립 검증 완료로 승격하지 않는다. 실제 승인·실행 권한은 없으며, `real_execution_readiness=NOT_READY`, `real_execution_status=BLOCKED`, `tr_gates_confirmed=0/5`다.
