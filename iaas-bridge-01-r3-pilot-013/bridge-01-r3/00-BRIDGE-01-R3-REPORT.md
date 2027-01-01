# IAAS-REAL-EXECUTION-BRIDGE-01-R3 보고서 — REB3-N01~07 + OBS-01~02 전수 교정, 합성 회귀 164/164, 보존 658 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R3` (Astra Handover v14.2 / `Pilot-012` R3 FAIL 지적 반영, 기존 원본·R1·R2 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R2-PILOT-012-R3/reply-raw.txt` (2,465행, sha256 `497f38a7bb060ee479b93a4d7529c54603bc879b142b7d300ff14fca87f91b2e`, 2026-12-30 10:35:22 KST 기준) |
| 기준선(수정 금지) | R2 `/workspace/downloads/iaas-real-execution-bridge-01-r2/` 32파일 — `SHA256SUMS.txt` **31/31 OK** · R1 28파일 — **27/27 OK** · 원본 bridge-01 21파일 — **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r3/` (임시 `/workspace/.tmp/iaas_bridge_01_r3/` — 종료 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **658엔트리 / 30,458,985 B** (기존 598 + R1 28 + R2 32) 전후 대조 **changed/missing/added = 0/0/0** |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 130개 시험 ID 보존·통과 | **130/130 PASS** (레거시 66 + R1 36 + R2 28 — ID 전원 유지) |
| R3 신규 시험 | **34/34 PASS** — OUT 6 · PA 5 · TS 3 · GO 5 · FT 6 · REC 4 · DEP 3 · POST 2 |
| 전체 합성 시험 | **164/164 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) |
| 교정 전 반례 재현(pre-fix) | **9/9 재현** (`pre-fix-counterexamples-r3.json`) — R2 폴더를 읽기 전용 import/열람, R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **658엔트리 / 30,458,985 B** `0/0/0`, 기존 598·R1 28·R2 32 각각 동일 (`preservation-comparison.json`, 관측 12:58:19~13:02:32 KST, 253초) |
| 최종 사후 대조(OBS-01 별도 단계) | `post_validate_r3.py` → `post-validation.json` **658엔트리 `0/0/0`** (시험 단계와 분리된 별도 산출물) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true` |
| 출력 루트 강제 가드 | 신규 `bridge_output_guard.py` — `--output-root` 필수, 보호 경로·비허용 경로·심볼릭 이탈·prefix 혼동·쓰기 대상 재검사 시 **rc 78 hard-fail**, R2 08:49 사고 기록 보존 |
| 의존성 매니페스트 | `execution-input-manifest.json` — R3 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 390,793 B**, CB-FINAL 3집합 분리 |

---

## 1. REB3-N01~07 + OBS-01~02 대응표

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| REB3-N01 | High | R3-B | `bridge_phase_evidence.py` | PA-01~05 |
| REB3-N02 | Medium | R3-C | `bridge_phase_evidence.py`, `bridge_approval.py` | TS-01~03 |
| REB3-N03 | High | R3-D | `bridge_supervisor.py`, `bridge_pipeline.py` | GO-01~05 |
| REB3-N04 | High | R3-E | `bridge_pipeline.py`, `bridge_ledger.py` | FT-01~06 |
| REB3-N05 | Medium | R3-F | `bridge_ledger.py` | REC-01~04 |
| REB3-N06 | Medium | R3-G | `bridge_dependency_manifest.py`, `execution-input-manifest.json` | DEP-01~03, TR-04 |
| REB3-N07 | High | R3-A | `bridge_output_guard.py`(신규) + 전 실행기·시험 스크립트 | OUT-01~06 |
| REB3-OBS-01 | Medium·비차단 | R3-H | `run_bridge_r3_tests.py` 단계 선언, `post_validate_r3.py`(신규), `post-validation.json` | POST-01 |
| REB3-OBS-02 | Medium·비차단 | R3-H | `run_bridge_r3_tests.py` 감사 훅·`counter_provenance` | POST-02 |

---

## 2. 지적별 교정 상세

### 2.1 REB3-N01 (High) — PRE-A 관측 payload 의미 검증

- `OBSERVATION_REQUIRED_FIELDS = (measurement_source, synthetic_measurement, metric, measured_value, raw_evidence_sha256)` 스키마를 `validate_observation_payload()`로 강제.
- 빈 객체(`PAYLOAD_EMPTY_OBJECT`), 필수 필드 누락(`PAYLOAD_MISSING_REQUIRED_FIELDS`), `null/None/UNOBSERVED/UNKNOWN/N/A/TBD` 등 미관측 sentinel(`MEASURED_VALUE_NULL_UNOBSERVED`, `MEASURED_VALUE_UNOBSERVED_SENTINEL`), 잘못된 타입을 거부.
- 결론(`status=SATISFIED`)과 원시 관측(`observed`)을 분리 — 원시 관측이 스키마를 통과하지 못하면 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`를 추가한다.
- 합성/실측 출처를 `measurement_source∈{SYNTHETIC_TEST, REAL_IN_PLACE_MEASUREMENT}` + `synthetic_measurement` 일치로 묶고, 한 레코드에 합성·실측이 섞이면 `OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN`. 레코드에 `observation_source_summary`를 저장·재대조한다.
- digest 재계산이 정상 일치해도 의미가 불충분하면 거부(PA-04: digest_match=true, ok=false).

### 2.2 REB3-N02 (Medium) — 승인·연결·검증 사건 시각 분리

- `bridge_phase_evidence.build_phase_after_approval()` 기본 순서를 **PRE-A(T) → HK-D7 발급(T+15) → 내부 연결 레코드(T+30) → PRE-B(T+45) → DISPATCH(T+60)** 로 고정.
- `stage_order_contract`로 `hk_d7_role=ACTUAL_APPROVAL_ISSUANCE`와 `pre_a_approval_link_role=INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE`를 명시.
- `bridge_approval.check_phase_order()`의 시간식 교체: 기존 `HK_D7_NOT_BEFORE_LINK`(link ≤ HK-D7)를 **`PRE_A_LINK_NOT_BEFORE_HK_D7`(link ≥ HK-D7)** 로 바꾸고, `PRE_A_LINK_TIME_FIELD_SEMANTICS`·`PRE_A_LINK_REQUIRES_HK_D7_ISSUED`를 추가. `order_proven` 계산에도 반영.
- TS-01에서 5개 시각의 엄격 증가를, TS-02/03에서 link 역전·PRE-B 역전·DISPATCH 역전·HK-D7 역전을 각각 BLOCKED로 검증.

### 2.3 REB3-N03 (High) — GO_SENT 영속 사건 결합 확인

- `bridge_supervisor._run_child_core()`: 콜백이 `{"ok": true}`를 반환해도 곧바로 성공으로 보지 않고 **원장을 재조회**하는 `_verify_persistent_go_record()` 수행. 검증 항목: `state == RUNNING`, `child_pid == 실제 자식 pid`, `dispatch_token == owner_token`, 해당 `execution_id`의 `GO_SENT` 이벤트 존재, 이벤트 detail의 `execution_id`·`child_pid`·`owner_token` 일치.
- 실패 시 `gate_event_record_ok=false`, `execution_uncertain=true`, `auto_rerun_allowed=false`, `mark_uncertain` + 재조회 확인, 결과에 `go_persistent_verification` 상세 기록.
- `bridge_pipeline.on_gate_sent()`의 `GO_SENT` detail에 `execution_id`·`child_pid`·`owner_token`·`approval_sha256`·`command_pin_sha256` 결합.
- 5.5(불확실 상태 기록 자체 실패): `uncertainty_confirmed_in_ledger`가 참일 때만 `explicitly_terminated=true`. 기록 실패 시 `explicitly_terminated=false`, `explicitly_terminated_unconfirmed=true`, `ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`(GO-05, `FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL`).
- 기존 SG-03은 성공 케이스에 실제 원장 기록 콜백을 사용하도록 기대값을 갱신(콜백만 ok:true는 GO-01에서 차단 확인).

### 2.4 REB3-N04 (High) — 원장 COMPLETED 전이 순서

- `bridge_pipeline`: `VERIFIED` 전이 후 **9b 최종 사전검증**(원장 무결성, 원장 재조회 state=VERIFIED, 증거·결과·봉인 파일 해시 재계산과 원장 값 일치, command pin/approval/candidate 일치) → 통과 시에만 **9c `complete()`**(결과·봉인 파일 핀을 함께 넘겨 원장 내부에서도 재검증) → **9d 사후 재조회·재검증**.
- `bridge_ledger.complete()`에 `result_path/result_sha256/sealed_receipt_path/sealed_receipt_sha256` 선택 인자를 추가해 전이 전 파일 무결성을 이중 확인.
- 사전검증 실패: 원장은 `VERIFIED` 유지(COMPLETED 전이 없음), `FINAL_VERIFICATION_FAILED` 사건 기록, `recover()`는 `POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED` 반환(FT-01 결과 파일 변조, FT-02 봉인 영수증 변조).
- `complete()` 이후 최종 읽기/일관성 검증 실패: 신규 원장 상태 **`FINAL_ACCEPTANCE_UNCONFIRMED`** 로 재개방(`reopen_final_acceptance`, `COMPLETED→FINAL_ACCEPTANCE_UNCONFIRMED`, append-only 사건 `FINAL_ACCEPTANCE_UNCONFIRMED` 유지). `recover()`는 `FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`completion_accepted=false`를 반환(FT-03~05).
- 재개방 후에도 승인 재소비·재dispatch·자동 실행 불가(FT-06).
- 원장 스키마 버전 `bridge-1-r3`, 상태 CHECK 제약에 `FINAL_ACCEPTANCE_UNCONFIRMED` 추가.

### 2.5 REB3-N05 (Medium) — 재시작 recover 상태 분류

- `BridgeLedger.recover()`에 전용 분기 추가:
  - `RESULT_CAPTURED` → `POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY`, `state_class=POST_EXECUTION_INTERMEDIATE`, `execution_occurred=true`, `result_captured=true`, `verified=false`, `evidence_reverification_required=true`, `auto_resume_allowed=false`, `auto_rerun_allowed=false`.
  - `VERIFIED` → `POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED`, `state_class=POST_EXECUTION_INTERMEDIATE`, `verified=true`, `completion_accepted=false`, `final_acceptance_reverification_required=true`, 자동 재실행 금지.
  - `FINAL_ACCEPTANCE_UNCONFIRMED` → `FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `approval_reuse_allowed=false`.
- REC-01~04로 상태별 분류·상태 불변·승인 재소비/재dispatch 거부를 검증.

### 2.6 REB3-N06 (Medium) — CB-FINAL 5핀 집합과 AST/관리 의존 집합 매핑

- `execution-input-manifest.json`(`reb.r3.execution-input-manifest.1`)에 `cb_final_pin_sets` 신설:
  - `CB_FINAL_TRUST_BASELINE_5` = ex01, iaas_exec_common, ex04, ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` (A-01 신뢰 기준).
  - `CB_FINAL_RUNTIME_MEASURE_5` = ex01, iaas_exec_common, ex04, ex06 + `approval-record-v1.1.schema.json` (원위치 동결 측정).
  - `CB_FINAL_UNION_REFERENCE_6` = 합집합 참조(공통 4 + 신뢰 기준만 1 + 원위치 측정만 1). `new_frozen_scope_approved=false` 명시.
- 의존 집합: R3 `bridge_pipeline.py` AST import closure **9파일** + 명시 비-AST **3파일**(`bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_test_child.py`) = 관리 **12파일 / 390,793 B**. `managed_set_equals_ast_closure_plus_explicit=true`, `explicit_non_ast_members` 기계 매핑, R2 관계(AST 9 + 명시 2 = 11)도 `r2_dependency_relationship`에 기록.
- DEP-01~03, TR-04로 집합 정의·디스크 해시·재생성 동일성·변조 탐지를 검증.

### 2.7 REB3-N07 (High) — 출력 루트 강제·보호 대상 쓰기 전 차단

- 신규 `bridge_output_guard.py`:
  - `R3_ALLOWED_ROOTS = (/workspace/downloads/iaas-real-execution-bridge-01-r3, /workspace/.tmp/iaas_bridge_01_r3)`만 허용(realpath + 구분자 경계 prefix).
  - `require_cli_output_root()`가 모든 실행기·시험 스크립트의 **첫 쓰기 전** `--output-root`를 파싱·검증, 실패 시 JSON 출력 후 **exit 78**.
  - `check_output_root`: 누락(`OUTPUT_ROOT_REQUIRED`)·상대경로(`OUTPUT_ROOT_NOT_ABSOLUTE`)·보호 경로(`OUTPUT_ROOT_IS_PROTECTED`)·허용 밖(`OUTPUT_ROOT_NOT_ALLOWED`)·prefix 혼동(`OUTPUT_ROOT_PREFIX_CONFUSION`)·심볼릭 이탈(realpath 기준 거부)을 차단.
  - `assert_write_target`/`guarded_write_text`: 개별 쓰기 대상도 보호 경로·output_root 밖·traversal이면 open 전에 거부. 테스트 산출물 4종은 모두 이 경로로 기록.
  - `R2_WRITE_INCIDENT_RECORD`에 2026-12-30 08:49 KST R1 4파일(`test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`) 덮어쓰기 사고를 보존(`original_write_prohibition_complied=false`, `incident_disclosed=true`, `byte_restore_reported=true`, `affected_count=4`).
- `bridge_boundary.BRIDGE_OUT_DIR`/`BRIDGE_TMP_ROOT`를 R3 경로로 교체(보호 목록에 R2·R2 임시 루트 포함).
- OUT-01~06: 유효 루트 허용, 더미 보호 디렉터리(임시)에서의 OUTPUT_ROOT/쓰기 거부, R1/R2//workspace/dart 실경로의 가드 거부(검사만 수행, 쓰기 없음), prefix 혼동 거부, 심볼릭 이탈 거부, `--output-root` 누락·상대·traversal 거부, 가드 쓰기 거부 후 더미 sentinel 바이트 불변·R1 파일 불변·사고 기록 보존을 검증. 스냅샷 스크립트에 보호 경로를 `--output-root`로 넘긴 subprocess가 **rc 78**로 종료함도 확인.

### 2.8 REB3-OBS-01 — 관측 시점 구분

- `run_bridge_r3_tests.py`는 `STAGE_SYNTHETIC_TEST_RUN_ONLY` 단계로 선언하고 `observation_stage_separation`에 "TR-03/R-05 등은 R2/R1 세대 626 관측이며 최종 658 사후 대조가 아님 / 최종 대조는 별도 `post_validate_r3.py` 산출물"을 명시.
- `compare_r3_preservation.py`는 시험 구간(before→after) 관측에 `observation_stage_separation` 필드를 둔다.
- `post_validate_r3.py`가 시험 종료 후 658엔트리를 새로 캡처(`capture_r3_preservation_snapshot.capture_snapshot`)해 before와 파일별 SHA-256 대조, `post-validation.json`(`IAAS_REAL_EXECUTION_BRIDGE_01_R3_FINAL_658_POST_VALIDATION`)을 별도 단계 산출물로 생성. 결과 `658/658`, `0/0/0`, `all_identical=true`(관측 12:58:19~13:02:33 KST).
- `preservation-comparison.json`도 `proven_whole_period_no_change_warranty=false`로 연속 무변경 보증이 아님을 유지.

### 2.9 REB3-OBS-02 — 0 카운터 출처 4분류

`test-results.json`의 `counter_provenance`(4분류 enum: `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED`):

| 카운터 | 값 | 분류 | 근거 |
|---|---:|---|---|
| `real_approval_issued` | 0 | CODE_PATH_BLOCKED | `REAL_EXECUTION_LAYER_READY=False` 하드 상수·ALLOW 도달 불가, 발급 API 없음 |
| `real_product_execution_count` | 0 | CODE_PATH_BLOCKED | `run_real_execution_request` 항상 `execution_started=false`·`execution_count=0` |
| `real_pre_a_measurement_count` | 0 | CODE_PATH_BLOCKED | 실제 PRE-A/L3 호스트 측정 함수 없음(합성 fixture만) |
| `l3_applied_count` | 0 | CODE_PATH_BLOCKED | L3 강제 코드 경로 없음 |
| `original_chmod_count` | 0 | MEASURED | `sys.addaudithook` `os.chmod` 이벤트(보호 루트) 계측 = 0 |
| `network_calls` | 0 | MEASURED | `sys.addaudithook` `socket.connect/connect_ex` = 0 |
| `network_calls_in_child_process` | 0 | DECLARED | 자식 `bridge_test_child.py`는 소켓 import 없는 소형 JSON emitter, 자식 계측 없음 |
| `synthetic_temp_root_cleanup_remaining` | 0 | MEASURED | Z-01 파일시스템 존재 확인 = 0 |
| `independent_host_measurement` | null | UNOBSERVED | 독립 실행자 호스트 실측은 이 프로세스에서 관측 불가 |
| `real_dispatch_allow_results_process_stat` | 0 | MEASURED | `bridge_approval._PROCESS_STATS` 프로세스 전역 카운터 |

---

## 3. 교정 전(pre-fix) 반례 재현 — `pre-fix-counterexamples-r3.json`

R2 폴더(32파일, `SHA256SUMS.txt` 31/31)를 읽기 전용 import/열람해 9건 전부 재현(R1 27/27도 전후 일치, prefix 임시 루트 잔존 0):

| 지적 | R2 관측값 (재현) |
|---|---|
| REB3-N01 | 빈 `observed={}` + digest 재스탬프 → R2 `verify_pre_a_evidence` **ok=true**; R2 기본 observed 키는 `synthetic_measurement,value`뿐(측정 스키마 없음) |
| REB3-N02 | `linked_at_utc`(T+15) < `hk_d7.issued_at_utc`(T+30), 15초 역전인데 R2 `check_phase_order` **ok=true**·`HK_D7_NOT_BEFORE_LINK=true` |
| REB3-N03 | 콜백 `{"ok": true}`만으로 `gate_event_record_ok=true`, `execution_uncertain=false`인데 원장 상태 `DISPATCH_MARKED`, `GO_SENT` 이벤트 0 |
| REB3-N04 | R2 파이프라인 최종 원장 읽기 실패 → 반환 `completed=false`인데 영속 원장 `COMPLETED`, 재시작 recover `ALREADY_COMPLETED_REFUSE_RERUN`; R2 소스에서 `complete()`가 최종 get/파일 재해시보다 앞(인덱스로 확인) |
| REB3-N05 | R2 `recover()`가 `RESULT_CAPTURED`/`VERIFIED`를 `PRE_DISPATCH_STATE:*`로 분류 |
| REB3-N06 | A-01 5핀과 R2 원위치 5핀은 공통 4 + 각 1 차이(trust 문서 vs approval-record 스키마)인데 R2 매니페스트에 집합 ID 없음; AST closure 9 vs 관리 11의 비-AST 2파일 매핑 없음 |
| REB3-N07 | R2 실행기에 `--output-root`/argparse/가드 모듈 없음, 출력 쓰기가 `BRIDGE_R2_DIR` 상수에 하드코딩, R2 보고서에 08:49 R1 4파일 덮어쓰기 공개 기록 존재 |
| REB3-OBS-01 | R2 TR-03은 R2 before만 읽고 R2 after는 읽지 않음, R2 폴더에 post-validation 산출물 없음, `observation_stage_separation` 필드 없음 |
| REB3-OBS-02 | R2 러너에 0 리터럴 6개(`real_approval_issued` 등), R2 `test-results.json`에 `counter_provenance` 없음 |

---

## 4. 교정 후 전체 시험 — 164/164 PASS / 0 FAIL

- 실행: `python3 -I -B -S run_bridge_r3_tests.py --output-root /workspace/downloads/iaas-real-execution-bridge-01-r3` (표준 라이브러리만, 네트워크 0, 샌드박스 `/workspace/.tmp/iaas_bridge_01_r3/` → Z-01 삭제·잔존 0)
- 시각: 2026-12-30 13:01:15 ~ 13:02:09 KST

| 시험군 | 수 | 결과 |
|---|---:|---|
| 기존 원본 (A 6 · B 13 · C 12 · D 14 · F 7 · G 8 · R 5 · Z-01) | 66 | 66 PASS |
| R1 추가 (RE 6 · RB 6 · RC 6 · RF 8 · RI 10) | 36 | 36 PASS |
| R2 추가 (AP 8 · SG 8 · EV 8 · TR 4) | 28 | 28 PASS |
| **기존 130 소계** | **130** | **130 PASS** |
| R3 OUT-01~06 (REB3-N07) | 6 | 6 PASS |
| R3 PA-01~05 (REB3-N01) | 5 | 5 PASS |
| R3 TS-01~03 (REB3-N02) | 3 | 3 PASS |
| R3 GO-01~05 (REB3-N03) | 5 | 5 PASS |
| R3 FT-01~06 (REB3-N04) | 6 | 6 PASS |
| R3 REC-01~04 (REB3-N05) | 4 | 4 PASS |
| R3 DEP-01~03 (REB3-N06) | 3 | 3 PASS |
| R3 POST-01~02 (REB3-OBS-01/02) | 2 | 2 PASS |
| **R3 신규 소계** | **34** | **34 PASS** |
| **전체** | **164** | **164 PASS / 0 FAIL** |

기존 130 ID 중 기대값만 갱신한 시험(보고): SG-03(성공 콜백에 실제 원장 기록 요구, 콜백-only는 GO-01), TR-02(계획 총수 130→164), RE-05/RI-09(계획 총수 130→164), TR-04(R3 매니페스트 검증 키). 레거시 ID·의미는 보존.

---

## 5. 합성 전용 EX-08급 통합 파이프라인 (R3)

단일 흐름: PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 17 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → 사후 재검증.

`synthetic-pipeline-trial.json`:
- `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`
- `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`
- `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`
- `supervisor_result.go_persistent_verification.ok=true`
- 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, sha256 `b016d50bd7968bb84f7a5a157e2376e5c197d15c641d0fad79c8fcda56b42eba`, 11,091 B
- 봉인 영수증 sha256 `ce4b1934f20ef8354fc019f08e920445faf6e781ce2727a38cdf0762057f4ca1`, 1,754 B, `readback_confirmed=true`

---

## 6. 보존 검증 (658엔트리) 및 관측 범위

| 집합 | 엔트리 | 바이트 | 전후 동일 |
|---|---:|---:|---|
| 관리상 보존 526 | 526 | 24,682,815 | true |
| 역사 51 (R4 39·EXEC-PRE R1 9·C1 3) | 51 | 2,183,274 | true |
| 원본 bridge-01 | 21 | 1,090,538 | true (SHA256SUMS 20/20) |
| **기존 598** | **598** | **27,956,627** | **true** |
| R1 산출물 | 28 | 1,098,989 | true (27/27) |
| R2 산출물 | 32 | 1,403,369 | true (31/31) |
| **관리상 합계(중복 미제거)** | **658** | **30,458,985** | **changed/missing/added 0/0/0** |

- 시험 구간 관측(`preservation-comparison.json`): 12:58:19~13:02:32 KST(253초), 파일별 SHA-256 동일.
- 최종 사후 대조(`post-validation.json`, OBS-01 별도 단계): 12:58:19~13:02:33 KST, 658엔트리 `0/0/0`, `all_identical=true`.
- `claim_scope.proven_whole_period_no_change_warranty=false` — 두 관측 시점 동일성만 입증.
- R2 08:49 KST R1 4파일 덮어쓰기 사고는 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`와 본 보고서에 보존. R3 작업 중 보호 대상 쓰기는 0건(0/0/0, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용).

---

## 7. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r3/`)

| 파일 | 역할 |
|---|---|
| `00-BRIDGE-01-R3-REPORT.md` | 본 보고서 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외), `sha256sum -c` 전건 OK |
| `bridge_output_guard.py` | **신규** REB3-N07 출력 루트 강제 가드·R2 사고 기록 |
| `bridge_phase_evidence.py` | REB3-N01 관측 스키마·의미 검증, REB3-N02 시간 순서/역할 |
| `bridge_approval.py` | REB3-N02 `PRE_A_LINK_NOT_BEFORE_HK_D7` 시간식·의미 검사 |
| `bridge_supervisor.py` | REB3-N03 영속 RUNNING+GO_SENT 재조회 검증 |
| `bridge_pipeline.py` | REB3-N03 GO_SENT 결합·불확실 기록 구분, REB3-N04 최종 사전검증→COMPLETED→사후재검증/재개방 |
| `bridge_ledger.py` | REB3-N04 `FINAL_ACCEPTANCE_UNCONFIRMED`·`reopen_final_acceptance`·complete 핀 검증, REB3-N05 recover 전용 분류 |
| `bridge_boundary.py` | R3 출력/임시 루트·보호 목록 갱신 |
| `bridge_dependency_manifest.py` | REB3-N06 CB-FINAL 3집합·AST 9/관리 12 매핑 |
| `bridge_evidence.py` · `bridge_command_pins.py` · `bridge_manifest_verify.py` · `bridge_precheck_guard.py` · `bridge_test_child.py` | R2 코드 유지(회귀 기준) |
| `run_bridge_r3_tests.py` | 164 시험 러너(기존 130 + R3 34, `--output-root` 가드, 감사 훅, 카운터 출처) |
| `reproduce_r3_prefix_counterexamples.py` | 교정 전 반례 9건 재현(R2 읽기 전용) |
| `capture_r3_preservation_snapshot.py` / `compare_r3_preservation.py` | 658 스냅샷 캡처·전후 대조 |
| `post_validate_r3.py` | REB3-OBS-01 최종 658 사후 대조(별도 단계) |
| `emit_synthetic_trial_artifact.py` | 합성 통합 1회 시험 산출물 |
| `build_execution_dependency_manifest.py` | 의존성 매니페스트 빌더·자기검증 |
| `finalize_r3_validation.py` | 최종 검증 |
| `execution-input-manifest.json` | R3 의존성 매니페스트 |
| `pre-fix-counterexamples-r3.json` | 교정 전 반례 9/9 |
| `synthetic-pipeline-trial.json` | 합성 통합 시험 |
| `preservation-before.json` / `preservation-after.json` / `preservation-comparison.json` | 658 전후 스냅샷·대조 |
| `post-validation.json` | 최종 658 사후 대조(별도) |
| `test-results.json` / `test-log.txt` / `requirements-trace.json` / `trace-consistency-check.json` | 시험 원시 결과·로그·추적표·정합성 |
| `final-validation.json` | 최종 검증 결과 |

---

## 8. 절대 제약 준수 확인

| 제약 | 결과 |
|---|---|
| 기존 보존본 658엔트리 수정·삭제 금지 | 준수 — changed/missing/added 0/0/0, 기존 598·R1 28·R2 32 각각 identical |
| R1 28파일 / R2 32파일 / 원본 bridge-01 21파일 변경 금지 | 준수 — SHA256SUMS 27/27 · 31/31 · 20/20 OK |
| 실제 제품 663건 실행 0 | 준수 — `real_product_execution_count=0` (CODE_PATH_BLOCKED) |
| 실제 HK 승인 레코드 발급 0 | 준수 — `approval_issued=false`, `real_dispatch_allow_results=0` |
| 실제 PRE-A 실측·L3 적용·원본 chmod 0 | 준수 — 각 카운터 0 (분류·근거는 2.9) |
| `rhk103/dart`·`rhk103/DART-` 쓰기/푸시 금지 | 준수 — GitHub/네트워크 접촉 0 |
| D-03 자료 혼합 금지 | 준수 — 접근·혼합 없음 |
| 임시 폴더 종료 시 삭제 | 준수 — `.tmp/iaas_bridge_01_r3*` 잔존 0 |
| 추가 비용 | $0 (표준 라이브러리만) |
| 출력 루트 강제·보호 대상 쓰기 전 차단 | 준수 — 신규 가드 + 반례 시험 OUT-01~06 |

---

## 9. 남은 한계 — 다음 단계 (자동 승격 금지)

1. 실제 HK 승인 채널 진본성 검증 수단 미연결 — 기본 플러그인 fail-closed, 실제 수단은 HK 지정·연결 필요.
2. `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `approval_issued=false` 유지 — 실제 실행 진입 하드 차단.
3. 실제 경로 승인 미완(`PENDING_HK`) — EXEC-PRE-R1 제안 경로·승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았다.
4. 실제 후보 4종 `BOUNDED_FILE_WRITE` 상한은 HK 확정 필요(현재 합성 64KiB).
5. Astra 독립 재실행 0 — 본 제출은 자체 실행 결과이며 독립 재실행·호스트 재측정은 Astra 몫.
6. 실제 663건 실행·PRE-A 실측·L3 실측은 별도 HK 승인·실행자·환경 확정 후에만 진행한다.
7. 관측 범위는 두 시점(before/after·사후 관측) 파일별 SHA-256 동일성이며 전 작업 기간 연속 무변경 보증이 아니다.
