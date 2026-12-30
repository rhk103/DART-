# IAAS-REAL-EXECUTION-BRIDGE-01-R8 — 최종 제한 교정·통합시험 보고서

- 대상: Astra Round 8 독립 기술 재검토(`IAAS-BRIDGE-01-R7-PILOT-017-R8`, Handover v14.8, 판정 `FAIL — LIMITED FINAL CORRECTION REQUIRED`)의 유일한 차단 지적 **`REB8-N01`(Medium)** + 비차단 관측 3건(**`REB8-OBS-01` · `REB8-OBS-02` · `REB8-OBS-03`**, Low)
- 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R8` (Astra §15 권고 작업 단위)
- 산출물 경로: `/workspace/downloads/iaas-real-execution-bridge-01-r8/` (**35파일**, `SHA256SUMS.txt` 34/34 OK)
- 보호 기준선: **835엔트리 / 40,035,901 B** (기존 800 + R7 35) 변경·누락·추가 **0/0/0** — 시험 구간 대조 + 최종 `FINAL_835_POST_VALIDATION` 관측 양쪽
- 합성 회귀: **244/244 PASS / 0 FAIL** (기존 238개 ID 전원 보존 + R8 신규 6건)
- 교정 전 반례: **4/4 재현** (`REB8-N01` · `REB8-OBS-01` · `REB8-OBS-02` · `REB8-OBS-03`)
- 경계 유지: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 제품 `663건 NOT_RUN`, `D-03` 완전 분리, `/workspace/dart` 무변경, GitHub push 없음(Pilot-018 별도)

---

## 1. 지적별 교정 내역

### REB8-N01 (Medium — 유일한 차단) — 별도 확정 행 필수성·회복·무결성·사후 재조회 평가 통일

**원본 결함(R7)**: 공통 평가기 `evaluate_final_acceptance_state()`가 `separate_record is None`일 때 별도 확정 행 비교를 **건너뛰었다**. 정상 형식의 확정 상태와 별도 조회 기록 부재가 동시에 발생하면 `recover()`가 `completion_accepted=True`·`ALREADY_COMPLETED_REFUSE_RERUN`으로 최종 수용을 허용했고, 파이프라인 사후 평가기와 무결성 평가기도 별도 행 없이 `verified=True`를 반환할 수 있었다. (교정 전 반례 `REB8-N01`에서 R7 원본으로 실제 재현·기록)

**교정 (`bridge_ledger.py` · `bridge_pipeline.py`)**:
- **평가 범위 분리(단독 평가 vs 확정 수용)**: `evaluate_final_acceptance_state(..., require_separate_record=False, separate_lookup_state=None)` — 기본값은 순수 평가기 단독 사용 범위이고, `FINAL_ACCEPTANCE_EVALUATOR_SCOPES`에 두 범위를 기계 판독 가능하게 선언했다.
  - **확정 수용용 계약** `evaluate_final_acceptance_for_acceptance()` (`require_separate_record=True`)를 신설하고, 실제 수용 소비자 **`recover()` · `verify_integrity()` · 파이프라인 사후 재조회(`evaluate_final_acceptance_post_state`)**가 전부 이 계약을 사용한다.
  - 별도 조회 결과가 `None`(행 부재·조회 전체 부재)이면 검사 생략이 아니라 **명시적 실패 `SEPARATE_RECORD_REQUIRED_MISSING`**이다.
  - 별도 값이 객체가 아니면 **형식 오류 `SEPARATE_RECORD_NOT_OBJECT`**로 내용 불일치와 구분한다.
  - 별도 객체가 있으면 **전 필드 일치**(`FINAL_ACCEPTANCE_RECORD_FIELDS` ∪ 양쪽의 모든 키)를 강제하고 하나라도 다르면 **`SEPARATE_RECORD_CONTENT_MISMATCH:<필드>`**로 거절한다. `separate_record_consistent=True` + 명시적 존재가 `verified=True`의 필수 조건이다.
  - 조회 상태(`SEPARATE_ROW_PRESENT` / `SEPARATE_ROW_ABSENT` / `SEPARATE_LOOKUP_UNAVAILABLE` / `SEPARATE_LOOKUP_NOT_OBJECT` / `SEPARATE_ROW_FORMAT_ERROR`)를 결과에 그대로 기록한다.
- **`recover()`**: `_classify_separate_lookup()`으로 별도 조회(`get()`)를 분류하고(조회 예외도 구조화된 결측 증거로 처리), 수용 계약 평가가 실패하면 기존 커밋 기록은 보존하되 현재 수용을 거절한다. `record_present=True` + 정상 주 사유인데 수용 계약만 실패한 경우 별도 분기로 `reason_code` ∈ {`SEPARATE_RECORD_REQUIRED_MISSING` / `SEPARATE_RECORD_FORMAT_ERROR` / `SEPARATE_RECORD_CONTENT_MISMATCH`}, `reason_class` ∈ {`SEPARATE_RECORD_EVIDENCE_MISSING` / `SEPARATE_RECORD_FORMAT_ERROR` / `RECORD_CONTENT_MISMATCH`}, `operator_followup=INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED` 등을 반환하며, `auto_resume_allowed=False` · `auto_rerun_allowed=False` · `approval_reuse_allowed=False` · `independent_reverification_required=True`를 유지한다.
- **`verify_integrity()`**: `_read_separate_final_acceptance_row()`로 **독립적인 별도 재조회**를 수행하고 동일한 수용 계약으로 평가한다. 별도 행이 없으면 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH:<id>`와 함께 **`SEPARATE_RECORD_REQUIRED_MISSING:<id>`** 이슈를, 형식 오류면 `SEPARATE_RECORD_FORMAT_ERROR:<id>`를 남긴다.
- **파이프라인 사후 재조회**: `evaluate_final_acceptance_post_state()`가 수용 계약으로 위임한다. 사후 덤프에서 별도 행이 없거나(`SEPARATE_ROW_ABSENT`), 형식 오류거나(`SEPARATE_ROW_FORMAT_ERROR`), 덤프 자체가 없으면(`SEPARATE_LOOKUP_UNAVAILABLE`) `final_acceptance_confirmed=False` · `POST_COMMIT_REREAD_MISMATCH`(또는 덤프 부재 시 `post_commit_dump_unavailable=True`)로 거절하고, 커밋 기록(`final_acceptance_transaction_committed=True`)은 보존한다.
- 시험 전용 fault 3종 추가: `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT` · `…_SEPARATE_ROW_FORMAT` · `…_DUMP_UNAVAILABLE` (`R8_POST_CONFIRM_FAULTS` 9종).

**Astra 종결 조건 8항 대응**

| 조건 | 구현 결과 | 증거 시험 |
|---|---|---|
| 정상 상태 + 동일한 별도 행 | 수용 가능(`verified=True`, `separate_record_consistent=True`) | `R8-FA-01`(e) · 정상 trial · `FT-11` |
| 정상 상태 + 별도 조회 전체 부재 | 수용 거절(`SEPARATE_RECORD_REQUIRED_MISSING`) | `R8-FA-01` · `R8-FA-02` |
| 정상 상태 + 별도 확정 행 부재 | 수용 거절(`SEPARATE_RECORD_REQUIRED_MISSING`) | `R8-FA-01` · `R8-FA-02` · `R8-FA-03` |
| 정상 상태 + 별도 행 형식 오류 | 수용 거절(`SEPARATE_RECORD_NOT_OBJECT`) | `R8-FA-02` · `R8-FA-03` |
| 정상 상태 + 별도 행 내용 불일치 | 수용 거절(`SEPARATE_RECORD_CONTENT_MISMATCH`) | `R8-FA-02` · `R7-FA-04` |
| 비정상 주 상태 + 정상 별도 행 | 수용 거절 | `R7-FA-01`~`R7-FA-04` |
| 근거 불충분 상태의 회복 | 독립 확인 요구(`independent_reverification_required=True`) | `R8-FA-01` · `R8-FA-03` · `FT-07`~`FT-10` |
| 모든 미확정 분기 | 자동 재실행·승인 재사용 금지(`auto_rerun_allowed=False`, `approval_reuse_allowed=False`) | `R8-FA-01` · `R8-FA-02` · `R8-FA-03` · `R7-FA-05` |

### REB8-OBS-01 (Low) — 교체 FD 개방 이전 인코딩 완료로 인코딩 예외 시 FD 누수 0

**원본 결함(R7)**: `guarded_replace_text()`가 교체 대상 파일 FD를 먼저 `os.open` 한 뒤 `data = text.encode(encoding)`을 FD 종료 `try/finally` 진입 이전에 수행 → 지원하지 않는 인코딩/변환 불가 문자열 예외 시 FD가 닫히지 않았다(교정 전 반례에서 `UnicodeEncodeError`·`LookupError` 각각 FD 1개 누수 재현).

**교정 (`bridge_output_guard.py`)**: `data = text.encode(encoding)`을 **`os.open` 이전**으로 이동해 인코딩 실패 시 FD 자체가 열리지 않는다(내용·inode 무변경). FD가 열린 직후부터는 신원 검증·쓰기·`fsync`·예외 전 경로가 하나의 `try/finally` 안에 있어 모든 종료 경로에서 FD가 닫힌다. 시험 `R8-OWN-01`이 세 가지 인코딩 실패(ASCII 변환 불가 2종·미지 코덱 1종)에서 **FD 누수 0**, 내용·inode 불변, 실패 후 정상 교체 가능, 그리고 정적 순서(`text.encode` 위치 < `os.open` 위치)를 확인한다.

### REB8-OBS-02 (Low) — 최종 종료 성공 조건에 관측 순서·필수 선행 검증 자료 성공 결합

**원본 결함(R7)**: `post_validate_r7.py`의 종료 코드는 `return 0 if out["all_identical"] else 1`로 내용 동일성만 보았다. 관측 순서 위반과 `final-validation.json` 부재/불통과는 기록만 되고 종료 코드에 반영되지 않았다(교정 전 반례에서 두 조건 모두 위반인데 rc 0 반환 재현).

**교정 (`post_validate_r8.py`)**: `_final_exit_decision(all_identical, observation_started_after_last_other_artifact, required_materials_ok)`로 **세 조건의 논리곱**을 종료 성공으로 정의하고 `return 0 if final_exit_success else 1`로 종료한다. `_required_prior_materials_status()`가 필수 선행 검증 자료 9종(`final-validation.json` — 존재 + `all_valid=true` + `issues=[]`, `test-results.json`, `requirements-trace.json`, `trace-consistency-check.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `execution-input-manifest.json`, `preservation-comparison.json`, `00-BRIDGE-01-R8-REPORT.md`)의 존재·성공을 판정한다. 내용 동일성(`content_identity_result`)과 관측 절차 정상성(`observation_procedure_result`)은 별도 결과로 기록하되 최종 성공은 양쪽(그리고 선행 자료) 모두 충족일 때만이다. 시험 `R8-POST-01`이 8조합 진리표·가짜 선행 자료 디렉터리 3형태(부재/`all_valid=false`/전건 성공)·정적 종료문을 검증한다.

### REB8-OBS-03 (Low) — 비객체 회복 반환의 구조화된 미확정 응답 + FA-05 검사 범위 일치화

**원본 결함(R7)**: `recover()`가 평가 실패 후 `fas.get("record_present")`를 비객체 `fas`(None/list/str/int)에 직접 호출해 `AttributeError`로 중단됐다(교정 전 반례에서 재현). 또한 `R7-FA-05` 시험은 주석에서 "ledger confirm integrity rejects …"를 언급했지만 `verify_integrity()`를 실제로 호출하지 않았다(보증 범위 과대).

**교정 (`bridge_ledger.py` · `run_bridge_r8_tests.py`)**:
- `recover()`는 `isinstance(fas, dict)` 확인 후 아니면 `.get()` 없이 구조화된 미확정 응답을 반환한다: `action=COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `final_acceptance_state_not_object=True`, `final_acceptance_state_type=<타입명>`, `final_acceptance_evaluation_failures=["EVALUATION_INPUT_NOT_OBJECT", …]`, `reason_code=reason_class=FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`, 수용 거절·재실행/재사용 금지·독립 재검증 요구. 별도 조회(`get()`) 예외도 구조화된 결측 증거(`SEPARATE_LOOKUP_UNAVAILABLE` + `final_acceptance_separate_lookup_error`)로 반환한다. 시험 `R8-REC-01`이 None/list/str/int 4형태와 조회 예외를 검증한다.
- `R7-FA-05`(ID 보존)의 주석·설명을 실제 검사 범위에 맞추고 **`verify_integrity()`를 실제로 호출**하도록 강화했다: 정상 원장 `ok=True` → 실행 행 결합 변조(`executions.evidence_sha256`) 후 `ok=False`(`FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH`) → 복원 후 `ok=True`. 아울러 단독 평가기 범위(`verified=True`, 비수용 판정)와 등가 별도 행이 있는 수용 계약(`verified=True`)을 분리해 확인한다.

---

## 2. 기존 238개 시험 ID 보존 및 기대값 명시 갱신 내역

기존 ID는 하나도 폐기하지 않았고, R8 의미 변경에 따라 아래 시험의 **기대값·설명만 투명하게 갱신**했다(동일 ID 유지, 사유 명시):

| ID | R7 기대값 | R8 기대값 |
|---|---|---|
| `OUT-09` | 샌드박스 실행 `new_target_rc == 0` | 가드 경계·배타 생성은 동일하나, 테스트 시점 산출물 디렉터리에 `final-validation.json`이 없어 **REB8-OBS-02 결합 조건상 rc 1**(`final_exit_success=False`, `required_prior_validation_materials_ok=False`)을 확인·기록 |
| `OUT-15` | R4~R6 기준선 보호(800엔트리, 사고 0) | R4~**R7** 기준선 보호(R7 SHA256SUMS 34/34·35파일, 835엔트리, R7/R8 사고 기록 0, 작업단위 `…-R8`, 이전 작업단위에 R7 포함) |
| `R7-OWN-03` | fixture 경계 코드 `TEST_FIXTURE_OUTSIDE_R7_TMP_ROOT` | R8 임시 루트 경계 코드 `TEST_FIXTURE_OUTSIDE_R8_TMP_ROOT` |
| `R7-FA-05` | 주석에 무결성 언급(실제 호출 없음) | **실제 `verify_integrity()` 비정상 검증 포함**(변조→거절→복원) + 단독/수용 범위 분리 명시 |
| `R7-POST-01` | `FINAL_800_POST_VALIDATION` 마커 | `FINAL_835_POST_VALIDATION` + `REB8-OBS-02`·`final_exit_success` 마커 |
| `TR-04` · `OUT-01` · `POST-01` · `POST-05` 설명 | R7 / 800 | R8 / **835** / 244 기준, 이전 238 ID 보존 |
| `POST-01` 요구 키 | `R3-POST01` 등 | `REB8-OBS-02` 추가, `STAGE_SEPARATION.final_835_post_validation` |

그 외 230개 기존 시험은 무수정으로 통과했다(`RQ-`, `RB-`, `RC-`, `RF-`, `RI-`, `AP-`, `SG-`, `EV-`, `TR-`, `OUT-`, `PA-`, `TS-`, `GO-`, `FT-`, `REC-`, `DEP-`, `POST-`, `CF-`, `AR-`, `R6-*`, `R7-*` 나머지 전부).

## 3. 신규 R8 표적 시험 6건 (전건 PASS)

| ID | 연결 지적 | 검증 내용 |
|---|---|---|
| `R8-FA-01` | REB8-N01 | 정상 주 확정 상태 + 별도 레코드 부재 조합 거절: 단독 평가기 범위 불변(`verified=True`), 수용 계약 `SEPARATE_RECORD_REQUIRED_MISSING`, 파이프라인 fault(`SEPARATE_ROW_ABSENT`)→`POST_COMMIT_REREAD_MISMATCH`, `recover()` 거절·독립 재확인 요구·재실행/재사용 금지, 등가 별도 행은 수용(음성 대조) |
| `R8-FA-02` | REB8-N01 | 별도 조회 전체 부재·형식 오류(문자열/리스트)·내용 오류(1필드 상이·여분 필드·누락 필드)를 평가기·파이프라인 fault 3종·`recover()` 각각에서 거절하고 형식 오류와 내용 불일치를 구분 |
| `R8-FA-03` | REB8-N01 | `recover()`와 `verify_integrity()`가 동일한 별도 행 필수 계약 적용: 실제 원장에서 별도 행 재조회 부재/형식 오류 시 각각 `SEPARATE_RECORD_REQUIRED_MISSING:` / `SEPARATE_RECORD_FORMAT_ERROR:` 이슈, 정상 복원 `ok=True`, 실행 행 변조 시 `FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH` |
| `R8-REC-01` | REB8-OBS-03 | 비객체 `final_acceptance_state` 반환(None/list/str/int)에서 예외 없이 구조화된 미확정 응답(`EVALUATION_INPUT_NOT_OBJECT`, `FINAL_ACCEPTANCE_STATE_FORMAT_ERROR`), 별도 조회 예외→`SEPARATE_LOOKUP_UNAVAILABLE` 구조화 |
| `R8-OWN-01` | REB8-OBS-01 | 인코딩 실패 3종에서 FD 누수 0·내용·inode 불변·이후 교체 가능 + 정적 `text.encode` < `os.open` 순서 확인 |
| `R8-POST-01` | REB8-OBS-02 | `_final_exit_decision` 8조합 진리표(AND), 필수 선행 검증 자료 상태 판정(빈 디렉터리·`all_valid=false`·전건 성공·`final-validation.json` 부재), 정적 종료문(`return 0 if final_exit_success else 1`, all_identical 단독 반환 부재) |

## 4. 교정 전 반례 재현 (`pre-fix-counterexamples-r8.json`) — 4/4

R7 기준선 35파일 / 2,209,501 B, `SHA256SUMS` 34/34 OK(체크섬 파일 sha `8aed28a8…fb18df`), aggregate `5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd` 일치. R7 원본 무수정(읽기 전용 import·열람만, `sys.dont_write_bytecode`). R6/R5/R4/R3/R2/R1 핀 모두 일치.

| ID | R7 재현 관측 |
|---|---|
| `REB8-N01` (Medium) | R7 평가기 `separate_record=None` → `verified=True`(일치 None), 파이프라인 사후 평가기 별도 행 없이 `verified=True`, `recover()`가 `final_acceptance=None` 덤프에서도 `ALREADY_COMPLETED_REFUSE_RERUN`·`completion_accepted=True`·`final_acceptance_confirmed=True` 반환 |
| `REB8-OBS-01` (Low) | R7 `guarded_replace_text`에서 ASCII 변환 불가 문자열 → `UnicodeEncodeError`, FD 4→5(1개 누수); 미지 코덱 → `LookupError`, FD 5→6(1개 누수); 내용·inode 불변 |
| `REB8-OBS-02` (Low) | R7 `post_validate_r7.py`를 관측 순서 위반(미래 mtime 산출물)·`final-validation.json` 부재 상태에서 실행 → `all_identical=True`, `observation_started_after_last_other_artifact=False`, `final_validation_summary.present=False`인데도 **rc 0** |
| `REB8-OBS-03` (Low) | R7 `recover()`에 비객체 `fas`(None/list) → `AttributeError: 'NoneType'/'list' object has no attribute 'get'`; R7 `t_R7_FA05` 주석에 integrity 언급 있으나 `verify_integrity` 호출 없음 |

## 5. 합성 회귀 244/244

- `test-results.json`: `total=244`, `passed=244`, `failed=0`, `all_pass=true`, `preserved_221_ids_preserved=true`, **`preserved_238_ids_preserved=true`**, `r8_new_tests_total=6`, `r7_new_tests_total=17`, `r8_post_confirm_faults_total=9`, 시험 구간 `2026-12-30T22:09:29~22:10:11 KST`.
- `trace-consistency-check.json`: `all_consistent=true`, `preserved_238_ids_present=true`, `r8_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `expected_total=244`.
- 카운터 출처 4분류 유지: `original_chmod_count=0`, `network_calls=0`, `synthetic_temp_root_cleanup_remaining=0`, 실승인·실실행·PRE-A 실측·L3 = `CODE_PATH_BLOCKED`.

## 6. 보존 대조 (835엔트리 / 40,035,901 B, 0/0/0) 및 REB7-OBS-01 + REB8-OBS-02 최종 관측

- **시험 구간 대조** `preservation-comparison.json`: before `22:07:24` → after `22:10:24 KST`(179초), **835엔트리**, changed/missing/added `0/0/0`, 기존 598/R1 28/R2 32/R3 35/R4 35/R5 37/R6 35/**R7 35** 각각 동일, 765/728/693/800 합계 동일.
- **최종 관측** `post-validation.json`(`FINAL_835_POST_VALIDATION`, REB7-OBS-01 + REB8-OBS-02): 모든 R8 산출물(trial·pre-fix 반례·시험 결과·의존성 매니페스트·보고서·`final-validation.json`) 생성 완료 **이후 마지막 단계**에서 835엔트리 전수 재해시 → `all_identical=true`, `total_changed/missing/added=0/0/0`, `after_total_835={835, 40,035,901}`, `observation_started_after_last_other_artifact=true`. **REB8-OBS-02 결합 조건**: `content_identity_result.all_identical=true` ∧ `observation_procedure_result.observation_started_after_last_other_artifact=true` ∧ `required_prior_validation_materials_result.ok=true`(`final-validation.json all_valid=true`, 필수 선행 자료 9종 성공) → `final_exit_success=true`, 종료 코드 0. 관측 후 생성 파일은 `SHA256SUMS.txt`(체크섬 매니페스트)뿐임을 기록.
- `final-validation.json`: `all_valid=true`, `issues=[]`, `r7_baseline` 34/34·35파일(aggregate `5f84f596…0508cd`), `r6_baseline` 34/34, `r5` 36/36·37, `r4` 34/34·35, `r3` 34/34·35, `r2` 31/31·32, `r1` 27/27·28, `original_bridge01` 20/20·21 — 전 세대 SHA256SUMS 전수 일치. `final_post_validation_step.pending_after_this_file=true`(OBS-01 순서).

## 7. 합성 통합 파이프라인 trial (`synthetic-pipeline-trial.json`)

- `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_evidence.final_trust_verdict=PASS`.
- `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_content_verified=true`.
- R8 수용 계약: `final_acceptance_post_read_evaluation.verified=true`, `separate_record_required=true`, `separate_record_present=true`, `separate_record_consistent=true`, `separate_lookup_state=SEPARATE_ROW_PRESENT`, `failures=[]`; `final_acceptance_post_state.confirmed=true`, 4검사 전부 true.
- `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.

## 8. 의존성 매니페스트 (`execution-input-manifest.json`)

- R8 실행 의존 집합: AST import closure 9 + 명시 비-AST 3 = **12파일 / 525,831 B**, self-verification `ok=true`, issues `[]`.
- R7 → R8 동일 집합(AST 9 + 명시 3 = 12) 관계 기계 매핑, `r8_correction_tool_set`(검증·교정 도구 8파일, `TOOL_NOT_EXECUTION_INPUT`), 보존 참조 집합에 `r7_deliverable_35` 추가.

## 9. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r8/`, 35파일)

- 보고/검증: `00-BRIDGE-01-R8-REPORT.md`, `final-validation.json`, `post-validation.json`, `execution-input-manifest.json`, `preservation-before.json`, `preservation-after.json`, `preservation-comparison.json`, `pre-fix-counterexamples-r8.json`, `synthetic-pipeline-trial.json`, `test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`, `SHA256SUMS.txt`
- 모듈: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_dependency_manifest.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`, `bridge_test_child.py`
- 스크립트: `build_execution_dependency_manifest.py`, `capture_r8_preservation_snapshot.py`, `compare_r8_preservation.py`, `emit_synthetic_trial_artifact.py`, `finalize_r8_validation.py`, `post_validate_r8.py`, `reproduce_r8_prefix_counterexamples.py`, `run_bridge_r8_tests.py`

## 10. 한계·미확인 사항

- 본 작업은 합성·정적 검증 범위다. 실제 HK 승인 채널·외부 실행자·영속 원장 위치·L3 실측은 미확정이며, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`을 유지한다.
- `preservation` 대조는 전후 두 관측 시점의 파일별 SHA-256 동일성만 입증한다(연속 무변경 보증 아님, `proven_whole_period_no_change_warranty=false`).
- 평가기 단독 사용(`evaluate_final_acceptance_state`, `require_separate_record=False`)은 순수 평가 범위로 남아 있으며, 별도 행 없는 상태에서 `verified=True`를 반환할 수 있다. 이는 감사 수용 판정이 아니며 수용 소비자(recover·verify_integrity·파이프라인 사후 재조회)는 모두 `evaluate_final_acceptance_for_acceptance`를 사용한다.
- `REB7-N02` 대안 A(자동 삭제 포기·보존·보고)와 `REB7-N01` 활성 작업 단위 앵커 정책은 그대로 유지했다.
- `Pilot-018` 게시는 완료 보고 후 별도 게시 작업(승인에 따라)으로 진행한다.
