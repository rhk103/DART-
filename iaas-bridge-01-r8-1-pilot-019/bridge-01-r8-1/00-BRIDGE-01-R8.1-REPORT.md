# IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 — 비교 계약 최소 교정·통합시험 보고서

- 대상: Astra Round 9 독립 기술 재검토(`IAAS-BRIDGE-01-R8-PILOT-018-R9`, Handover v14.9, 판정 `FAIL — SINGLE COMPARISON CONTRACT CORRECTION REQUIRED`)의 **유일한 차단 지적 `REB9-N01`(Medium)** + 비차단 관측 3건(**`REB9-OBS-01` · `REB9-OBS-02` · `REB9-OBS-03`**, Low)
- 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8.1` (Astra §15 권고 작업 단위)
- 산출물 경로: `/workspace/downloads/iaas-real-execution-bridge-01-r8-1/` (**35파일**, `SHA256SUMS.txt` 34/34 OK)
- 보호 기준선: **870엔트리 / 42,368,874 B** (기존 835 + R8 35파일) 변경·누락·추가 **0/0/0** — 시험 구간 대조 + 최종 `FINAL_870_POST_VALIDATION` 관측 양쪽
- 합성 회귀: **244/244 PASS / 0 FAIL** (기존 244개 시험 ID **전원 보존**, 신규 시험 ID **0**) — `R8-FA-02`에 `REB9-N01` 하위 사례 5종 추가
- 교정 전 반례: **5/5 재현** (`pre-fix-counterexamples-r8-1.json`, R8 기준선 읽기 전용)
- 경계 유지: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 제품 `663건 NOT_RUN`, `D-03` 완전 분리, `/workspace/dart` 무변경, GitHub push 없음(Pilot-019 별도)

---

## 1. 지적별 교정 내역

### REB9-N01 (Medium — 유일한 차단) — 별도 확정 행 전 필드 비교의 키 존재·자료형 의미 손실

**원본 결함(R8)** — `bridge_ledger.py`의 별도 확정 행 전 필드 비교가 양쪽 `.get()` 값만 비교했다.

```python
diffs = [f for f in cmp_fields if separate_record.get(f) != rec.get(f)]
```

이 비교식은 (1) 키 부재와 명시적 `None`을 동일시하고(`command_pin_sha256`은 필수 키이지만 값은 nullable), (2) `int` 11 vs `float` 11.0, `int` 1 vs `bool` True 같은 자료형 차이를 값 동등(`==`)으로 흡수한다. 교정 전 반례 `pre-fix-counterexamples-r8-1.json`에서 R8 원본 기준으로 5개 하위 사례 전부 재현·기록했다.

**교정 (`bridge_ledger.py`)** — 과잉 설계 없이 비교식 한 곳과 헬퍼 하나만 교체했다.

- 신규 헬퍼 `_strict_record_field_equal(a, b)`:
  - `type(a) is type(b)` 강제 — `int` vs `bool` vs `float`을 구분한다(`11 != 11.0`, `1 != True`).
  - 중첩 `dict` — **키 집합이 같아야** 하고(키 부재 vs 명시적 `None` 구분) 모든 값을 재귀적으로 엄격 비교한다.
  - 중첩 `list`/`tuple` — 같은 구체 자료형·같은 길이·원소별 재귀 엄격 비교.
  - 그 외 — 같은 자료형에서 `a == b`.
- 비교식 교체 (`evaluate_final_acceptance_state` 10~11번 항목):

```python
diffs = [f for f in cmp_fields
         if (f not in rec) or (f not in separate_record)
         or not _strict_record_field_equal(rec[f], separate_record[f])]
```

- R8의 `REB8-N01` 별도 확정 행 필수성 계약(수용 소비자 `require_separate_record=True`)은 그대로 유지한다. 기존 분류·필드(`SEPARATE_RECORD_CONTENT_MISMATCH:<fields>`, `record_field_diffs`, `separate_record_consistent`, `verified`)는 **그대로 유지**했고, 공통 평가기 소비자 3곳(`recover()`, `verify_integrity()`, 파이프라인 사후 재조회 `evaluate_final_acceptance_post_state`)이 같은 교정을 자동으로 받는다.
- 공용 평가기 docstring 11번 항목에 엄격 비교 계약을 명시했다.

**Astra REB9-N01 종결 확인 조건 대응**

| 하위 사례 (targeted_subcase) | 기대 | R8 동작(교정 전) | R8.1 결과 | 증거 |
|---|---|---|---|---|
| 정상 동일 행 | 수용 유지 | 수용 | **수용 유지** | `R8-FA-02`.`normal_equal_record_acceptance_retained` · `R8-FA-01`(e) · 정상 trial |
| 주 레코드 nullable 필드 존재·별도 행 키 누락 | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:command_pin_sha256` | `R8-FA-02`.`nullable_required_field_missing_from_separate_record` |
| 별도 행에 값이 null인 추가 키 | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:unexpected_null_field` | `R8-FA-02`.`additional_null_valued_field` |
| 양쪽 모두 명시적 null | 수용 | 수용 | **수용 유지** | `R8-FA-02`.`explicit_null_present_in_both_records` |
| 사건 순번 자료형 차이(int 11 vs float 11.0, int 1 vs bool True) | 거절 | 수용(오판) | **거절** `SEPARATE_RECORD_CONTENT_MISMATCH:confirmation_event_seq` | `R8-FA-02`.`strict_confirmation_event_seq_type_equality` |
| 기존 별도 행 전체 부재 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-01` · `R8-FA-02` |
| 기존 별도 행 비객체 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-02` |
| 기존 일반 내용 차이 | 거절 유지 | 거절 | **거절 유지** | `R8-FA-02` · `R7-FA-04` |

추가로 중첩 구조 재귀 엄격 비교를 같은 시험에서 확인한다(`nested_equal_acceptance_retained`, `nested_int_vs_float_refused`, `nested_int_vs_bool_refused`, `nested_key_missing_refused`). 파이프라인 사후 평가기와 `recover()`도 같은 하위 사례로 거절됨을 확인했다(`strict_pipeline`, `strict_recover` — `completion_accepted=False`, `reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`, `auto_rerun_allowed=False`, `approval_reuse_allowed=False`).

**R8-FA-02에 추가한 권고 하위 사례 5종 (시험 ID 추가 아님, 기존 ID 사용)**

- `nullable_required_field_missing_from_separate_record`
- `additional_null_valued_field`
- `explicit_null_present_in_both_records`
- `strict_confirmation_event_seq_type_equality`
- `normal_equal_record_acceptance_retained`

### REB9-OBS-01 (Low) — R8 합성 시험 식별자 및 설명의 R7 잔존

- `emit_synthetic_trial_artifact.py`:
  - 실행 ID `EXEC-SYNTH-TRIAL-R7` → **`EXEC-SYNTH-TRIAL-R8.1`**
  - 승인 레코드 ID `SYNTH-TRIAL-APPROVAL-R7` → **`SYNTH-TRIAL-APPROVAL-R8.1`**
  - `approval_reference` · `claim_boundary` · docstring의 R7 문구 → **R8.1**
- `synthetic-pipeline-trial.json` 재생성: `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `synthetic_evidence.execution_id/approval_record_id`, `sealed_receipt.execution_id/approval_record_id` 모두 R8.1 식별자이며 **R7 문자열 0회**. 정상 완료(`COMPLETED`/`SYNTHETIC_VALIDATION_PASS`), 8상태·11사건, 영속 GO 8/8, 완료 전 검증 11/11, 최종 확정·별도 레코드 일치(`separate_record_required=true`·`separate_record_consistent=true`)가 그대로 유지된다. R8 원본은 수정하지 않았다.

### REB9-OBS-02 (Low) — 기대값/설명 변경 표의 고유 시험 ID 집계

- **R8 보고서 정정**: R8 보고서 §2 표의 고유 기존 시험 ID는 9개(`OUT-09`, `OUT-15`, `R7-OWN-03`, `R7-FA-05`, `R7-POST-01`, `TR-04`, `OUT-01`, `POST-01`, `POST-05`)이므로 단순 차감은 `238 − 9 = 229`가 맞다. R8 보고서의 "나머지 230개 무수정" 서술은 산술 오기이며, **잔여 229개**가 정확한 수량이다(기존 238 ID 보존 결과에는 영향 없음).
- **R8.1 변경 집계(중복 제거 기준)** — R8.1은 기존 244개 ID 중 **고유 8개 ID**만 갱신했다.

| ID | 실행/기대값 로직 | 설명 | 비고 |
|---|---|---|---|
| `R8-FA-02` | 변경 | 변경 | `REB9-N01` 엄격 비교 하위 사례 5종 + 중첩/파이프라인/recover 검증 추가, reqs에 `REB9-N01` 추가 |
| `POST-01` | 변경 | 변경 | `final_870_post_validation` · `REB9-OBS-03` 관측 구간 분리 마커 검증 추가 |
| `OUT-15` | 변경 | 변경 | R8 기준선 보호(37→R8 35파일 SHA 34/34, 870엔트리 루트) 추가, `r8_1` 사고 카운트·작업단위 R8.1 |
| `POST-05` | 변경 | 변경 | R8.1/870 서술 기준으로 검증 갱신 |
| `R7-POST-01` | 변경 | 변경 | `FINAL_870_POST_VALIDATION` · `REB9-OBS-03` 마커 검증 추가 |
| `TR-04` | — | 변경 | 설명만 R8.1 의존성 매니페스트로 갱신 |
| `OUT-01` | — | 변경 | 설명만 R8.1 출력/임시 루트로 갱신 |
| `R7-POST-02` | — | 변경 | 설명만 R8.1 세대명으로 갱신 |

- 집계: 실행·기대값 로직 변경 **5개**(`R8-FA-02`, `POST-01`, `OUT-15`, `POST-05`, `R7-POST-01`) · 설명만 갱신 **3개**(`TR-04`, `OUT-01`, `R7-POST-02`) · 두 범주 중첩 **5개**(위 5개는 설명도 함께 갱신) · **중복 제거 후 총 변경 ID = 8개** · **무수정 236개**(244 − 8).
- 제너레이션 토큰의 기계적 공통 치환(`BRIDGE_R8_DIR`→`BRIDGE_R8_1_DIR`, `post_validate_r8`→`post_validate_r8_1`, `r8_execution_dependency_set`→`r8_1_execution_dependency_set` 등)으로 함수 본문 식별자 문자열이 바뀐 시험 함수 36개는 위 논리·기대값·설명 변경 집계에 넣지 않았다(의미 변화 없음).

### REB9-OBS-03 (Low) — 최종 관측 시각의 포함 범위

`post_validate_r8_1.py` / `post-validation.json`에서 보호 대상 관측·대조 구간과 선행 자료 확인 종료 시각을 분리 기록한다.

- `observation_interval` — **보호 대상 870엔트리 전수 재해시 스냅샷 캡처 + before 대조 구간만**으로 한정 (`scope: PROTECTED_TARGET_REHASH_AND_COMPARE_ONLY`, `excludes_prior_material_checks: true`). `what_happened_in_interval` 문구도 이 구간만 설명하도록 정정했다.
- `prior_materials_confirmation` — 관측 구간 **이후**의 선행 산출물 inventory + 필수 선행 검증 자료 9종 읽기·확인 + 종료 결정 구간을 별도 시간 필드로 기록 (`started_at_kst`, `ended_at_kst`, `duration_seconds`, `final_exit_decision_at_kst`, `post_observation_phase_started_at_kst`).
- `observation_time_fields_separation` — 두 구간의 시작·종료 및 `final_exit_decision_at_kst`를 필드별로 병기.
- 기존 `REB8-OBS-02` 논리곱(`final_exit_success = content_identity ∧ observation_order ∧ required_prior_materials`)과 필수 선행 검증 자료 9종 목록은 그대로 유지한다(파일명만 R8.1 산출물 기준: `pre-fix-counterexamples-r8-1.json`, `00-BRIDGE-01-R8.1-REPORT.md`).

---

## 2. 기존 244개 시험 ID 보존 및 갱신 요약

- `EXPECTED_TEST_IDS` = 기존 244개 그대로 (`LEGACY 102` − Z-01 처리 포함 기존 구성 + R2 28 + R3 34 + R4 26 + R5 14 + R6 17 + R7 17 + R8 6 + Z-01). **신규 시험 ID 0개**, 폐기 ID 0개.
- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`, `preserved_238_ids_preserved=true`, `r8_1_preserved_244_ids_preserved=true`, `r8_new_tests_total=6`, `r8_post_confirm_faults_total=9`, 시험 구간 `2026-12-30T22:47:45~22:48:44 KST`.
- `trace-consistency-check.json`: `all_consistent=true`, `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=244`, `r8_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`. 필수 요구 키에 `REB9-N01`(R8-FA-02) · `REB9-OBS-03`(POST-01)를 추가했다.
- `r8_1_correction` 요약 필드: `test_ids_added=0`, `r8_fa02_targeted_subcases` 5종 전부 `true`, `r8_fa02_targeted_subcases_all_ok=true`, `r8_fa02_strict_ok=true`.
- 카운터 출처 4분류 유지: `original_chmod_count=0`, `network_calls=0`, `synthetic_temp_root_cleanup_remaining=0`, 실승인·실실행·PRE-A 실측·L3 = `CODE_PATH_BLOCKED`.

---

## 3. 교정 전 반례 재현 (`pre-fix-counterexamples-r8-1.json`) — 5/5

- R8 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r8/`: **35파일 / 2,332,973 B**, `SHA256SUMS.txt` 34/34 OK(파일 SHA-256 `cec5c1e1…ee5802`), aggregate `e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb` 일치. R8 원본 무수정(읽기 전용 import·열람만, `sys.dont_write_bytecode`). R7~R1 핀도 일치.
- R8 코드에서 실제 재현한 5개 하위 사례(관찰값):

| 하위 사례 | R8 관찰 | R8.1 기대 |
|---|---|---|
| `nullable_required_field_missing_from_separate_record` | `verified=True` · `separate_record_consistent=True` · diffs `[]` (주 레코드 `command_pin_sha256=None`, 별도 행 키 부재) | 거절, diff `command_pin_sha256` |
| `additional_null_valued_field` | `verified=True` · diffs `[]` (별도 행 추가 키 `unexpected_null_field: None`) | 거절, diff `unexpected_null_field` |
| `explicit_null_present_in_both_records` | `verified=True` · diffs `[]` (양쪽 키 존재 + 명시적 null) | 수용 유지 |
| `strict_confirmation_event_seq_type_equality` | int 11 vs float 11.0 → `verified=True`, int 1 vs bool True → `verified=True` | 둘 다 거절, diff `confirmation_event_seq` |
| `normal_equal_record_acceptance_retained` | `verified=True` · diffs `[]` | 수용 유지 |

- `counterexample_count=5`, `defect_reproduced_count=5`, `all_defects_reproduced=true`, `all_pre_fix_defects_reproduced=true`, `prefix_temp_root_residue=0`.

---

## 4. 합성 회귀 244/244

- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`.
- `R8-FA-02`: `strict_subcases` 5종 전부 `true`, `strict_ok=true`; `strict_pipeline.verified=false`(diff `command_pin_sha256`), `strict_recover.completion_accepted=false`·`reason_code=SEPARATE_RECORD_CONTENT_MISMATCH`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`.
- 기존 R8 표적 시험 6건(`R8-FA-01`, `R8-FA-02`, `R8-FA-03`, `R8-REC-01`, `R8-OWN-01`, `R8-POST-01`)과 238개 회귀 시험 모두 PASS 유지.
- 새 요약 `r8_1_correction`으로 5종 하위 사례 결과를 기계 판독 가능하게 기록.

---

## 5. 보존 대조 (870엔트리 / 42,368,874 B, 0/0/0) 및 최종 관측

- **시험 구간 대조** `preservation-comparison.json`: before `22:47:38` → after `22:48:59 KST`(81초), **870엔트리 / 42,368,874 B**, changed/missing/added **0/0/0**, 기존 598/R1 28/R2 32/R3 35/R4 35/R5 37/R6 35/R7 35/**R8 35** 각각 동일. 선행 835(40,035,901 B), 800, 765, 728, 693 합계도 각각 동일.
- **최종 관측** `post-validation.json` (`FINAL_870_POST_VALIDATION`, REB7-OBS-01 + REB8-OBS-02 + REB9-OBS-03): 모든 R8.1 산출물(trial·pre-fix 반례·시험 결과·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **이후 마지막 단계**에서 870엔트리 전수 재해시 → `all_identical=true`, `total_changed/missing/added=0/0/0`, `after_total_870={870, 42,368,874}`, `observation_started_after_last_other_artifact=true`.
  - **종료 성공 결합**: `content_identity_result.all_identical=true` ∧ `observation_procedure_result.observation_started_after_last_other_artifact=true` ∧ `required_prior_validation_materials_result.ok=true`(필수 선행 자료 9종 성공, `final-validation.json all_valid=true`, `issues=[]`) → **`final_exit_success=true`, 종료 코드 0**.
  - **REB9-OBS-03 분리 기록**: `observation_interval`은 보호 대상 재해시·대조 구간만(선행 자료 확인 미포함), `prior_materials_confirmation`에 선행 자료 확인 시작·종료·`final_exit_decision_at_kst` 별도 기록.
  - 관측 후 생성 파일은 `SHA256SUMS.txt`(체크섬 매니페스트)뿐임을 기록.
- `final-validation.json`: `all_valid=true`, `issues=[]`; R8 baseline 34/34·35파일(SHA `cec5c1e1…`), R7·R6·R5·R4·R3·R2·R1·original bridge-01 전 세대 SHA256SUMS 전수 일치. `final_post_validation_step.pending_after_this_file=true`.

---

## 6. 합성 통합 파이프라인 trial (`synthetic-pipeline-trial.json`)

- `execution_id=EXEC-SYNTH-TRIAL-R8.1`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R8.1`.
- `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_evidence.final_trust_verdict=PASS`.
- `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`.
- R8.1 수용 계약: `final_acceptance_post_read_evaluation.verified=true`, `separate_record_required=true`, `separate_record_present=true`, `separate_record_consistent=true`, `separate_lookup_state=SEPARATE_ROW_PRESENT`, `failures=[]`.
- `synthetic_only=true`, `real_execution=false`, `approval_issued=false`. R7 잔존 문자열 0회.

---

## 7. 의존성 매니페스트 (`execution-input-manifest.json`)

- R8.1 실행 의존 집합: AST import closure 9 + 명시 비-AST 3 = **12파일 / 528,778 B**, `self_verification_on_build.ok=true`, `issues=[]`.
- R8 → R8.1 동일 집합(AST 9 + 명시 3 = 12) 기계 매핑, `r8_1_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT`), 보존 참조 집합에 `r8_deliverable_35` 추가.

---

## 8. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r8-1/`, 35파일)

- 보고/검증: `00-BRIDGE-01-R8.1-REPORT.md`, `final-validation.json`, `post-validation.json`, `execution-input-manifest.json`, `preservation-before.json`, `preservation-after.json`, `preservation-comparison.json`, `pre-fix-counterexamples-r8-1.json`, `synthetic-pipeline-trial.json`, `test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`, `SHA256SUMS.txt`
- 모듈: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_dependency_manifest.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`
- 스크립트: `build_execution_dependency_manifest.py`, `capture_r8_1_preservation_snapshot.py`, `compare_r8_1_preservation.py`, `emit_synthetic_trial_artifact.py`, `finalize_r8_1_validation.py`, `post_validate_r8_1.py`, `reproduce_r8_1_prefix_counterexamples.py`, `run_bridge_r8_1_tests.py`

---

## 9. 한계·미확인 사항

- 본 작업은 합성·정적 검증 범위다. 실제 HK 승인 채널·외부 실행자·영속 원장 위치·L3 실측은 미확정이며, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`을 유지한다.
- `preservation` 대조는 전후 두 관측 시점의 파일별 SHA-256 동일성만 입증한다(연속 무변경 보증 아님, `proven_whole_period_no_change_warranty=false`).
- 평가기 단독 사용(`evaluate_final_acceptance_state`, `require_separate_record=False`)은 순수 평가 범위로 남아 있으며, 별도 행 없는 상태에서 `verified=True`를 반환할 수 있다. 이는 감사 수용 판정이 아니며 수용 소비자(recover·verify_integrity·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance`를 사용한다.
- `REB7-N02` 대안 A(자동 삭제 포기·보존·보고)와 `REB7-N01` 활성 작업 단위 앵커 정책은 그대로 유지했다.
- `Pilot-019` 게시는 완료 보고 후 별도 게시 작업(승인에 따라)으로 진행한다.
