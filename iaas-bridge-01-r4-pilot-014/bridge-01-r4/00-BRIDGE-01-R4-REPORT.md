# IAAS-REAL-EXECUTION-BRIDGE-01-R4 보고서 — REB4-N01~06 + OBS-01~02 전수 교정, 합성 회귀 190/190, 보존 693 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R4` (Astra Handover v14.3 / `Pilot-013` Round 4 FAIL 지적 반영, 기존 원본·R1·R2·R3 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R3-PILOT-013-R4/reply-raw.txt` (2,772행, sha256 `173c373a7f45a8f978a69b8058ddc2acbf9b6b18e2d2381416fe7b37a1083dfc`, 2026-12-30 13:11:39 KST 기준) |
| 기준선(수정 금지) | R3 `/workspace/downloads/iaas-real-execution-bridge-01-r3/` 35파일 — `SHA256SUMS.txt` **34/34 OK**(sha256 `ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232`) · R2 32파일 — **31/31 OK** · R1 28파일 — **27/27 OK** · 원본 bridge-01 21파일 — **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r4/` (임시 `/workspace/.tmp/iaas_bridge_01_r4/` — 종료 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **693엔트리 / 32,075,796 B** (기존 598 + R1 28 + R2 32 + R3 35) 전후 대조 **changed/missing/added = 0/0/0** |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 164개 시험 ID 보존·통과 | **164/164 PASS** (레거시 66 + R1 36 + R2 28 + R3 34 — ID 전원 유지) |
| R4 신규 시험 | **26/26 PASS** — PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1) |
| 전체 합성 시험 | **190/190 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) — 시험 구간 13:42:38~13:43:19 KST |
| 교정 전 반례 재현(pre-fix) | **8/8 재현** (`pre-fix-counterexamples-r4.json`, 13:43:45 KST) — R3 폴더를 읽기 전용 import/열람, R3 34/34·R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **693엔트리 / 32,075,796 B** `0/0/0` — before 13:40:43 → after 13:43:22 KST (159초), 기존 598·R1 28·R2 32·R3 35 각각 동일 (`preservation-comparison.json`) |
| 최종 사후 대조(별도 단계) | `post_validate_r4.py` → `post-validation.json` **693엔트리 `0/0/0`** (13:40:43 → 13:43:50 KST; 시험 단계와 분리된 별도 산출물, 전용 생성 `guarded_create_text` 경유) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 마지막 사건 `FINAL_ACCEPTANCE_CONFIRMED` |
| 출력 루트 강제 가드 | `bridge_output_guard.py` — `--output-root` 필수, 보호 경로(R3 산출물·R3 임시 포함)·비허용·심볼릭 이탈·prefix 혼동·traversal 시 **rc 78**, 인자 누락 시 **rc 2** (계약 상수 `EXIT_CODE_CONTRACT`), 신규 산출물 **O_EXCL + 파일 객체 정합** 전용 생성 |
| 의존성 매니페스트 | `execution-input-manifest.json` — R4 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 429,161 B**, CB-FINAL 3집합 분리 유지 |

---

## 1. REB4-N01~06 + OBS-01~02 대응표

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| REB4-N01 | High | R4-C | `bridge_phase_evidence.py` (항목별 관측 계약 28개 + `validate_observation_for_item`) | PA-06~10 |
| REB4-N02 | Medium | R4-D | `bridge_phase_evidence.py` (`STAGE_TIME_RELATION_CONTRACT`), `bridge_approval.py` (`PRE_B_NOT_BEFORE_PRE_A_LINK`·`order_proven`) | TS-04~06 |
| REB4-N03 | High | R4-A | `bridge_ledger.py` (`FINAL_ACCEPTANCE_CONFIRMED` 영속 기록·`final_acceptance` 테이블·`recover` 분기), `bridge_pipeline.py` (9e 확정 기록·복합 실패 fault) | FT-07~12 |
| REB4-N04 | Medium | R4-F | `bridge_output_guard.py` (`guarded_create_text`·`guarded_replace_text`·`verify_open_file_object`), 후처리 스크립트 전부 전환 | OUT-07~09 |
| REB4-N05 | Medium | R4-E | `bridge_supervisor.py` (`auto_rerun_allowed=false` 상시, `execution_certainty`·`rerun_permission_source` 분리) | AR-01~03 |
| REB4-N06 | High | R4-B | `bridge_pipeline.py` (`_persistent_uncertain_termination` 공통 처리) | CF-01~04 |
| REB4-OBS-01 | Low·비차단 | R4-G | `bridge_output_guard.py` `EXIT_CODE_CONTRACT`·상수, 시험·보고서 계약 문서화 | OUT-10 |
| REB4-OBS-02 | Low·비차단 | R4-G | R3 원본 무수정 — `R3_START_TIME_ERRATA` + 본 보고서 **§8 정오표** | POST-03 |

---

## 2. 지적별 교정 상세

### 2.1 REB4-N01 (High) — PRE-A 항목별 관측 의미·원시 증거 결합

- `PRE_A_ITEM_OBSERVATION_CONTRACTS`: 28개 항목 ID 각각에 선언적 관측 계약을 정의 — `expected_metric`(항목 01→`pre_a_item_01_measurement` … 28), `measurement_meaning`, `value_type`, `synthetic_measured_value`(`SYNTH-OBS-01`…`28`), `synthetic_raw_token`(`SYNTHETIC_TEST_RAW_OBSERVATION:{item_id}:SYNTH-OBS-NN`).
- `validate_observation_for_item(item_id, payload)` 신설 — 기존 공통 5필드 스키마 검사(`validate_observation_payload`)에 **항목 결합**을 추가:
  - `ITEM_ID_NOT_IN_OBSERVATION_CONTRACT` (계약 없는 항목 ID 거부)
  - `METRIC_ITEM_CONTRACT_MISMATCH` (항목 ID ↔ 기대 측정명 불일치)
  - `MEASURED_VALUE_ITEM_CONTRACT_MISMATCH` (합성 측정값이 해당 항목의 계약값과 다름 — 결론 `SATISFIED`와 측정값 모순 시 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE` 동반)
  - `RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX` + `RAW_EVIDENCE_SHA256_INVALID` (정규식 `^[0-9a-f]{64}$` 강제 — 대문자·63/65자·비16진수 거부)
  - `RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH` (합성 원시 토큰 sha256 ≠ `raw_evidence_sha256`; 다른 항목의 근거를 해당 항목 근거로 수용 불가)
  - `REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH` — `REAL_IN_PLACE_MEASUREMENT` 출처는 독립 확인 기록(`REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS`, 현재 빈 레지스트리 = 미연결) 없이 `SATISFIED`로 승격 불가
- `verify_pre_a_evidence()`가 항목별 `item_id`를 검증 함수에 전달하도록 교체. 생성기(`default_observations`)와 검증기는 같은 선언 계약을 읽되, 검증은 **제출된 payload 자체**를 계약과 독립 대조한다.
- 시험: PA-06 측정명 불일치 거부, PA-07 항목 간 관측 payload 교체 거부(측정명·측정값·digest 3중 불일치, digest 재계산 일치 상태에서도 거부), PA-08 64-hex 강제 4종+관계 검증+정상 관계 확인, PA-09 결론-측정값 모순 거부, PA-10 실측 출처 미승격·레지스트리 유무 경계.

### 2.2 REB4-N02 (Medium) — 승인 연결과 PRE-B 시간 관계

- `check_phase_order()`에 **`PRE_B_NOT_BEFORE_PRE_A_LINK`**(PRE-B `performed_at_utc` ≥ link `linked_at_utc`) 직접 검사 추가. 기존 `PRE_B_NOT_BEFORE_HK_D7`·`PRE_A_LINK_NOT_BEFORE_HK_D7`와 함께 `order_proven` 계산의 차단 목록에 포함.
- 동률 정책 명시: `STAGE_TIME_RELATION_CONTRACT` — 비교는 비감소 `>=`(동일 시각 허용), 동일 시각의 선후는 append-only `stage_events` 순번으로 판정. 필수 관계 4개: `PRE_A <= HK_D7_ISSUANCE`, `HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK`, `PRE_A_APPROVAL_LINK <= PRE_B`, `PRE_B <= DISPATCH`. `phase.stage_order_contract.time_relation_contract`와 `check_phase_order` 반환 `time_relation_contract`에 동일 기록.
- 정상 fixture 생성 순서(엄격 증가 T, T+15s, T+30s, T+45s, T+60s)와 검증기 허용 순서(비감소)를 계약에 분리 문서화.
- 시험: TS-04 HK-D7 이후·link 이전의 PRE-B 거부(`order_proven=false`), TS-05 link==PRE-B 동률 허용과 정책 문서 확인, TS-06 link가 PRE-B보다 1µs 늦는 역전 거부 + phase 내 계약 기록 확인.

### 2.3 REB4-N03 (High) — 최종 수용 확인의 영속성 (Astra 권고 **방안 B** 채택)

- 원장 스키마 `bridge-1-r4`: append-only **`final_acceptance` 테이블**(execution_id PK, confirmed_at_utc, evidence/result/sealed_receipt/command_pin/approval sha256, confirmation_event_seq; UPDATE/DELETE 트리거 차단) 추가.
- `confirm_final_acceptance(execution_id, evidence_sha256, result_sha256, sealed_receipt_sha256, command_pin_sha256, approval_sha256)`: **한 트랜잭션**에서 ① 상태 `COMPLETED` ② 해시 바인딩 일치 ③ 기존 기록 부재 확인 후 **`FINAL_ACCEPTANCE_CONFIRMED` 이벤트 + `final_acceptance` 행**을 함께 COMMIT. 동일 해시 재호출만 멱등, 다른 해시는 불변 충돌 거부.
- `final_acceptance_state()`·`recover()`의 `COMPLETED` 분기: **확정 기록이 있을 때만** `ALREADY_COMPLETED_REFUSE_RERUN`(`completion_accepted=true`, `final_acceptance_confirmed=true`)을 반환. 기록이 없으면 `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`(`state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`) — **실패 기록 부재만으로 성공을 추정하지 않는다**.
- `reopen_final_acceptance()`는 확정 기록이 있으면 `REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED`. `verify_integrity()`가 확정 기록과 실행 행의 해시 일치를 재검증.
- 파이프라인 9e: 최종 재조회·파일 대조 통과 후에만 확정 기록. 확정 기록 실패 시 재개방을 시도하고(성공 시 `FINAL_ACCEPTANCE_UNCONFIRMED`, 실패 시 `COMPLETED` 무기록 잔존), 어느 경우든 반환 `completed=false`·`final_acceptance_confirmed=false`·`final_acceptance_confirmation_recorded=false`. 정상 경로는 `ledger_events`에 `EXECUTION_COMPLETED` 뒤 `FINAL_ACCEPTANCE_CONFIRMED`가 남는다.
- fault 주입: `CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY`(COMPLETED 커밋 직후 SimulatedProcessStop), `FINAL_LEDGER_READ_AND_REOPEN_FAIL`, `FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL`, `FINAL_ACCEPTANCE_CONFIRM_RECORD_FAIL`, `FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL`. 재개방 호출도 fault 프록시 경유로 일원화.
- 시험(파일 기반 재시작 회복 포함): FT-07 커밋 직후 중단 → 새 연결 recover 미확정 확인 → 재개방 성공 → `FINAL_ACCEPTANCE_UNCONFIRMED` 유지; FT-08 최종 원장 조회 실패+재개방 실패 결합; FT-09 최종 파일 대조 실패+재개방 실패 결합; FT-10 확정 기록 실패(재개방 성공/실패 양쪽); FT-11 정상 확정의 재시작 후 복원; FT-12 미확정·확정 양쪽 승인 재사용 금지.

### 2.4 REB4-N04 (Medium) — 경로 검사와 실제 파일 기록의 파일 객체 보호

- `guarded_create_text(path, text, output_root)` / `guarded_create_bytes`: `assert_write_target` → 부모·대상 realpath 재확인 → **`os.open(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW)`** 전용 생성 → **`verify_open_file_object(fd, validated_resolved)`** — ① `fstat` 정규 파일 ② `fstat(dev,ino) == stat(validated path)` ③ `/proc/self/fd/{fd}` 링크가 검증 경로와 일치 → 쓰기·`fsync`·크기 재확인. 기존 파일은 `WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED`로 거부.
- `guarded_replace_text()`: 명시적 교체 전용 — 심볼릭 링크/비정규 파일 거부 후 열린 파일 객체 정합 재확인.
- 기존 `guarded_write_text()` 기본값을 전용 생성으로 변경(`exclusive=True`).
- 후처리 스크립트 보호 경계 일관화: `run_bridge_r4_tests.py`(산출물 4종), `capture_r4_preservation_snapshot.py`, `compare_r4_preservation.py`, `post_validate_r4.py`, `finalize_r4_validation.py`, `emit_synthetic_trial_artifact.py`, `build_execution_dependency_manifest.py`, `reproduce_r4_prefix_counterexamples.py` 전부 `guarded_create_text`만으로 기록(단순 `Path.write_text` 제거).
- 보호 목록 강화: R3 산출물 폴더·R3 임시 루트(`iaas_bridge_01_r3`, `_trial`, `_prefix`) 추가(693 대상).
- 시험: OUT-07 전용 생성·dev/ino 일치·재생성 거부·원본 불변·교체 경로, OUT-08 심볼릭 링크·파일 객체 불일치 검출·R3 보호 경로 거부(검사만, 쓰기 없음)·R3 파일 해시 불변, OUT-09 전 스크립트 정적 일관성 + `post_validate_r4.py` 서브프로세스로 기존 대상 rc 78 불변·신규 대상 rc 0·허용 밖 대상 rc 78.

### 2.5 REB4-N05 (Medium) — 자동 재실행 허용 표현 정리

- `bridge_supervisor.py`: `auto_rerun_allowed`는 **상시 `false`** — `execution_uncertain`(관측)과 분리. `execution_certainty`(관측 라벨), `rerun_permission_source="LEDGER_AND_APPROVAL_POLICY_ONLY"`, `auto_rerun_denied_reason="AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY"`, `approval_reuse_allowed=false` 추가. 정상·불확실·차단 모든 반환에 동일.
- 원장 `recover()`의 `auto_rerun_allowed=false` 정책과 일치.
- 시험: AR-01 정상 Supervisor 결과 `auto_rerun_allowed=false`·정책 출처·원장 복구 일치, AR-02 불확실 종료의 확실성 필드 분리, AR-03 정상 완료가 재실행 권한이 아님·소비된 승인 재사용 거부.

### 2.6 REB4-N06 (High) — 일반 자식 실패 분기 영속 종결 확인

- `bridge_pipeline._persistent_uncertain_termination()` 공통 처리 도입 — 자식 실행 실패(`classification != NORMAL_EXIT_0`), 결과 슬롯 부재, 결과 읽기 실패, 결과 JSON 파싱 실패, `capture_result` 실패의 5개 분기가 모두 이 함수를 사용:
  1. 실패 사건 기록 시도(성공 여부 `failure_event_recorded`, 오류 `failure_event_record_error`로 분리)
  2. `EXECUTION_UNCERTAIN` 전이 시도(`uncertainty_transition_error`)
  3. 원장 재조회로 실제 `EXECUTION_UNCERTAIN` 확인(`uncertainty_confirmed_in_ledger`, `ledger_state_after_failure`)
  4. **확인된 경우에만** `explicitly_terminated=true`; 전이·재조회 실패 시 `explicitly_terminated=false`, `explicitly_terminated_unconfirmed=true`, `ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`
  - `auto_rerun_allowed=false`, `approval_reuse_allowed=false` 항상 유지.
- `bridge_test_child.py`에 `exit_nonzero` 모드(rc 3) 추가(합성 자식 실패 유도).
- 시험: CF-01 정상적 불확실 종결 확인, CF-02 불확실 상태 기록 실패(원장 RUNNING 잔존·명시 종결 미표시), CF-03 상태 재확인 읽기 실패(원장은 EXECUTION_UNCERTAIN이나 확인 못 했으므로 미표시), CF-04 사건 기록 실패와 상태 전이 성공의 분리.

### 2.7 REB4-OBS-01 (Low) — 종료 코드 계약 rc 2 vs rc 78

- `bridge_output_guard.py`에 `EXIT_OK=0`, `EXIT_CLI_USAGE_ERROR=2`, `EXIT_POLICY_DENIED=78`, `EXIT_CODE_CONTRACT`(의미·발생 조건·직렬화 처리기 해석 규칙) 명시 — 모듈 docstring에도 기재.
- 필수 인자 누락은 argparse 기본 사용 오류 **rc 2**(검사 전·쓰기 없음), 보호/비허용/위험 대상은 guard **rc 78**. 시험 OUT-10이 guard CLI·스냅샷 스크립트의 rc 2와 보호 루트 rc 78·JSON `OUTPUT_ROOT_IS_PROTECTED`·계약 상수를 대조.

### 2.8 REB4-OBS-02 (Low) — R3 시험 시작 시각 정오표

- R3 원본 무수정. `bridge_output_guard.R3_START_TIME_ERRATA`와 본 보고서 §8 정오표에 원시 기록 기준 정정. 시험 POST-03이 R3 보고서(13:01:15)·R3 `test-results.json`(`started_at_kst` 13:01:11+09:00)·R3 `test-log.txt` 첫 줄(`13:01:11.408`)·R3 원본 해시 불변(보존 before 스냅샷 `r3_35` 대조)을 검증.

---

## 3. 합성 회귀시험 190/190

| 세대 | 그룹 | 시험 수 | PASS |
|---|---|---:|---:|
| 원본 | A·B·C·D·F·G·R·Z | 66 | 66 |
| R1 추가 | RE·RB·RC·RF·RI | 36 | 36 |
| R2 추가 | AP·SG·EV·TR | 28 | 28 |
| R3 추가 | OUT(6)·PA(5)·TS(3)·GO(5)·FT(6)·REC(4)·DEP(3)·POST(2) | 34 | 34 |
| **R4 추가** | **PA-06~10(5)·TS-04~06(3)·FT-07~12(6)·CF-01~04(4)·AR-01~03(3)·OUT-07~10(4)·POST-03(1)** | **26** | **26** |
| **합계** | | **190** | **190** |

- 기존 164개 ID 전원 보존(연속 ID 확장 — R4 신규는 기존 그룹 뒤 번호 연장 및 신규 그룹 CF·AR). `preserved_164_ids_preserved=true`.
- **기존 시험 기대값 갱신(문서화)**: ① `TR-02`·`RE-05`·`RI-09` — 계획 총수 164→190, `RI-09`의 164 체크 → 190, `TR-02`/`RE-05`의 164 체크 → 190. ② `TR-04`·`DEP-02`·`DEP-03` — 의존성 매니페스트 키 `r4_execution_dependency_set`·`r3_dependency_relationship`·검사명 `r4_dependency_all_exist_and_match` 정합 반영(검증 강도 동일). ③ `POST-01` — 별도 후처리 스크립트 `post_validate_r4.py`, `FINAL_693_POST_VALIDATION`, `guarded_create_text` 존재 확인(658→693). 그 외 기존 시험 단언은 유지.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `r4_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `all_consistent=true`.

---

## 4. 교정 전 반례 재현 8/8 (`pre-fix-counterexamples-r4.json`)

| ID | R3 기준선 재현 관측 | 증거 유형 |
|---|---|---|
| REB4-N01 | R3 `verify_pre_a_evidence`가 항목 0의 관측에 항목 1의 payload를 넣고 digest 재계산해도 `ok=true`(항목 계약 없음) | 실행 관측(R3 read-only import) |
| REB4-N02 | link 시각을 PRE-B 이후(DISPATCH 이전)로 옮겨도 R3 `check_phase_order` `ok=true`·`order_proven=true`, `PRE_B_NOT_BEFORE_PRE_A_LINK` 검사 부재 | 실행 관측 |
| REB4-N03 | 정상 완료 R3 원장에 `FINAL_ACCEPTANCE_CONFIRMED` 기록 없음(반환값에만 존재), 최종 검증 없이 COMPLETED 커밋된 행을 R3 `recover`가 `ALREADY_COMPLETED_REFUSE_RERUN`·`TERMINAL_COMPLETED`로 분류 | 실행 관측 |
| REB4-N04 | R3 `guarded_write_text`는 `open(p,"w")`(O_EXCL·파일 객체 확인 없음), `post_validate_r3.py`·`capture_r3_*`는 `assert_write_target` 후 별도 `Path.write_text` | 정적 소스 분석(보호 경로 쓰기 없음) |
| REB4-N05 | R3 정상 합성(`NORMAL_EXIT_0`) Supervisor 결과 `auto_rerun_allowed=true` ↔ 같은 원장 `recover` `auto_rerun_allowed=false` 모순 | 실행 관측 |
| REB4-N06 | R3 일반 자식 실패 분기에서 불확실 전이 실패를 주입해도 `explicitly_terminated=true`·원장 RUNNING 잔존 | 실행 관측 |
| REB4-OBS-01 | R3 OUT-05 `missing_arg_rc=2`, 종료 코드 계약 부재인데 보고서는 `rc 78`로 기술 | 결과·계약 대조 |
| REB4-OBS-02 | R3 보고서 13:01:15 vs R3 `test-results.json` 13:01:11 vs `test-log.txt` 13:01:11.408 | 원시 시각 대조 |

R3 기준선 35파일 `SHA256SUMS` 34/34 일치, R2 31/31·R1 27/27 일치, 임시 잔존 0. R3/R2/R1 폴더에는 어떤 쓰기도 하지 않았다.

---

## 5. 합성 EX-08급 통합 파이프라인 (`synthetic-pipeline-trial.json`, 13:43:48 KST)

- execution_id `EXEC-SYNTH-TRIAL-R4`, approval_record_id `SYNTH-TRIAL-APPROVAL-R4`(합성, 실제 발급 아님), `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- 상태 전이: `REQUESTED → VALIDATED → AUTHORIZED → DISPATCH_MARKED → RUNNING → RESULT_CAPTURED → VERIFIED → COMPLETED`.
- 영속 사건 11개: `APPROVAL_CONSUMED`, `DISPATCH_OWNERSHIP_ACQUIRED`, `PRE_GO_GATES_VERIFIED`, `SPAWN_GATE_CONFIRMED`, `CHILD_SPAWNED`, `GO_SENT`, `RESULT_CAPTURED`, `EVIDENCE_RECORDED`, `EVIDENCE_SEALED`, `EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**.
- 증거 sha256 `0489146e5a3f44c2ecd70b94442dd040b1881852892a37623694d6818f99683b`(11,375 B), 결과 `a9a613fc87cbf68a45b4fc035da628aee61ef1027f71134f881763a76cc04f5b`, 봉인 영수증 `198eb15f5c17cec35ba2411352450458530f65c200c9422848f445b45ed17daa`(1,754 B), 명령 핀 `8d1dad29edc0d93dfe7e00cc81044bd6de4c2fc9c9311a421e39aa452e2eca54`.
- 최종 수용 확정 기록: `final_acceptance` 행 + `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq 11, confirmed_at 2026-12-30T04:43:48Z), 증거·결과·봉인·핀·승인 sha 바인딩.

---

## 6. 보존 693엔트리 대조

| 항목 | 시험 구간(before→after) | 별도 사후(post-validation) |
|---|---:|---:|
| before | 13:40:43 KST | 13:40:43 KST |
| after | 13:43:22 KST | 13:43:50 KST |
| 엔트리 | 693 | 693 |
| 바이트 | 32,075,796 | 32,075,796 |
| changed / missing / added | 0 / 0 / 0 | 0 / 0 / 0 |
| 기존 598 / R1 28 / R2 32 / R3 35 동일 | true / true / true / true | true / true / true / true |
| 연속 무변경 보증 | false (시점 간 동일성만 입증) | false |

693 = 기존 598 + R1 28 + R2 32 + R3 35(관리상 중복 미제거 합계). 신규 동결 범위 승인이 아니며, 전체 기간 연속 무변경 보증이 아니다. R4 신규 사고 0건(위반 정황 없음). R2 08:49 KST R1 4파일 덮어쓰기 사고 기록은 `R2_WRITE_INCIDENT_RECORD`에 `original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`로 그대로 보존.

---

## 7. 실행 의존성 매니페스트 (`execution-input-manifest.json`)

- R4 AST import closure **9파일**: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`.
- 명시 비-AST **3파일**: `bridge_manifest_verify.py`(매니페스트 검증 지원), `bridge_output_guard.py`(출력 보호 가드), `bridge_test_child.py`(합성 시험 자식).
- 관리 의존 집합 **12파일 / 429,161 B** — AST 9 + 명시 3, 중복 0. R3 관계(12) → R4 관계(12) 동일 집합(내부 변경만 존재).
- CB-FINAL 3집합 유지: `CB_FINAL_TRUST_BASELINE_5`(5) / `CB_FINAL_RUNTIME_MEASURE_5`(5) / `CB_FINAL_UNION_REFERENCE_6`(6, 관계 표현 전용·`new_frozen_scope_approved=false`).
- 보존 참조: bridge-01 원본 21, R1 28, R2 32, R3 35(신규 추가, 읽기 전용). 매니페스트 자체 검증 `ok=true`.

---

## 8. 정오표 (REB4-OBS-02)

**대상: R3 보고서(`00-BRIDGE-01-R3-REPORT.md`, R3 원본 무수정)**

| 자료 | 시험 시작 시각 |
|---|---|
| R3 보고서 기재 (L124) | 13:01:15 KST — **오기** |
| R3 `test-results.json` `started_at_kst` | **2026-12-30T13:01:11+09:00** |
| R3 `test-log.txt` 첫 줄 | **13:01:11.408 KST** |
| 종료 시각(양쪽 일치) | 13:02:09 KST |

**정정: R3 합성 시험 시작 시각은 13:01:11 KST(원시 로그 13:01:11.408)이다.** 13:01:15는 보고서 편집상 오기이며 시험 결과·보존 구간 판정에는 영향이 없다. 근거: Astra Handover v14.3 §13.4, R3 원시 기록 2종. R3 파일은 수정하지 않았고 해시가 보존 전 스냅샷(`r3_35`)과 동일함을 POST-03이 검증했다.

---

## 9. 경계·미확인 사항

- `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 실제 제품 663건 NOT_RUN · `D-03` 완전 분리 · `/workspace/dart` 무변경(보호 목록·가드 시험으로 지지, 독립 호스트 실측 미수행).
- 실제 HK 승인 채널·외부 실행자·원장 위치·L3 실측은 미확정이며 이번 R4는 합성·정적 범위다. 독립 재실행·전 파일 원본 바이트 재해시는 Astra 검토 단계 몫이다.
- 미관측 과금·OS 전체 쓰기를 0으로 승격하지 않는다(카운터 출처 4분류 `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED` 유지).
- R1·R2·R3 원본 및 08:49 사고 기록은 변경·축소 없이 보존한다.
- R4 신규 자동 재실행 금지 표현은 Supervisor 전 반환에 적용했으며, 실제 실행 경로는 여전히 하드 차단(`run_real_execution_request` → `execution_started=false`, `execution_count=0`).
