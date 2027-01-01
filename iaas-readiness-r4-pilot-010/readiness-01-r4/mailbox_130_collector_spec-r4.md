# READY-04/05/06-R4 — Durable Mailbox v0.13 130-ID 전용 수집 래퍼 계약 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` (`R4-A`/`R4-B`) + R3·R2 계약 유지
- 구현: `mailbox_130_collector_wrapper.py` — 버전 **`0.4.0-r4`** (동결 제품 원본 무수정, R1·R2·R3 래퍼는 비교 증거로 보존)
- R3 계약(아래 전 절)은 그대로 유지되고, 9 절의 R4 최종 수락 하드닝이 추가된다.
- 상태: **R4 후보 · 미승인**. 실제 제품 실행 횟수 = **0**.

## 1. R2-A (`RDR2-N01`, Critical) — 실제 제품 역할 ID 계약으로 교정

| 항목 | R1 (0.1.0-r1) | R2 (0.2.0-r2) |
|---|---|---|
| 필수 핵심 역할 ID | `MB-Z04`, `MB-SUITE-02` (합성 전용) | **`Z-04`**(E2E trace 재독해), **`SUITE-02`**(실패 주입 비정상 종료코드) — 동결 v0.13 실제 ID |
| 기대 목록 대조 | 목록 핀 일치만 확인 | PRE 에서 **정적 상호 대조 강제**: (a) 래퍼 `REQUIRED_ROLE_IDS` 각 ID 가 기대 목록에 정확히 1회, (b) 기대 목록에 합성 별칭(`MB-` 접두·`MB-Z04`·`MB-SUITE-02` 등) 혼입 시 즉시 거부, (c) 래퍼 자신의 역할 ID 가 합성 별칭이면 거부 → `REQUIRED_ROLE_ID_CONTRACT_MISMATCH` (exit 78, 제품 호출 전, 결과 디렉터리 쓰기 0) |
| 합성 ID 별칭 허용 | — | **금지**(`if rid in ("Z-04","MB-Z04")` 같은 단순 완화 없음) |

## 2. R2-C (`RDR2-N02`) — 핵심 행 상세 의미 독립 대조

- `SUITE-02` 행: `status == PASS` 만으로 통과시키지 않는다. `detail` 이 객체이고
  `child_returncode == 1`, `child_exit_code_field == 1`, `child_totals.FAIL >= 1`, `child_totals.PASS == 0`,
  `child_fail_ids` 비어있지 않은 문자열 목록 + `SUITE-INNER-FORCED-FAIL` 포함,
  `child_results_removed == true`, `child_results_bytes >= 1`, 상태·상세·자식 종료코드 일치(`nested_child_rc_is_1`)를 모두 대조. 모순 시 `core_detail_semantics_ok=false` → 수집 실패.
- `Z-04` 행: `trace_written_and_matches == true`, `summary.counterexamples_all_expected_match == true`, `summary.counterexamples_total >= 1`, 상태 PASS.
- 역할 행 존재: `Z-04`·`SUITE-02` 각 **정확히 1건**(`required_role_rows_exactly_once`).

## 3. R2-D (`RDR2-N03`) — JSON 문법/구조 검증 분리와 실패 증거 보존

- `validate_result_structure()` 가 예외 없이 구조 오류를 목록화: `checks` 비배열, 행 비객체, 비문자열 ID, 잘못된 `group`/`status`, `elapsed_ms`/`truncated` 자료형, `totals`/`groups`/`harness`/`harness.final_results_integrity`/`exit_code` 자료형, PASS 행 `detail` 비객체.
- 구조 오류가 있으면 정상 집계 경로(집합·정렬·그룹 집계·재계산)를 **실행하지 않는다**.
- 기록: `evidence_outcome.parse_or_structure_error`(error_class `JSON_PARSE_ERROR`/`STRUCTURE_ERROR`, first_error_field, structure_errors), `original_results_file`(bytes·sha256), `original_file_preserved`, 원본 종료코드, 수집기 최종 종료코드.
- 상태: 파싱 실패 → `FAIL_EVIDENCE_INCOMPLETE`; 구조 오류 → `FAIL_STRUCTURE_ERROR`; 둘 다 `re_execution_allowed=false`, `automatic_retry=false`, 실패 매니페스트·영수증 보존.
- 매니페스트 작성 실패 시 stderr 에 `MANIFEST_WRITE_FAILED` + `TREAT_AS_FAILURE_NO_MANIFEST_NO_ACCEPTANCE` + 비-0 종료(상위 계층 기록 계약).

## 4. R2-E (`RDR2-N04`, `N05`) — 관측 범위 분리 + 최종 봉인 receipt

- 기존 영역 관측: `existence_unchanged`, `directory_entries_unchanged`, `content_snapshot_unchanged`(허용 범위=합성 승인 temp 영역에서만 전 트리 SHA-256), `content_snapshot_status`(`MATCH`/`MISMATCH`/`UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`), `transient_writes_status="UNCONFIRMED"`, `os_readonly_enforcement="UNCONFIRMED"`, `full_untouched_certified=false`, `observed_scope_unchanged`(존재·항목·허용 내용 대조의 결합, UNCONFIRMED 를 PASS 로 과장하지 않음).
- 결과 디렉터리 허용 파일: `mailbox-test-results.json`, `mailbox-e2e-demo-trace.json`, `mailbox-collector-manifest.json`, `mailbox-collector-final-receipt.json` (+ 불일치 시 `mailbox-collector-final-receipt-conflict.json`).
- 매니페스트는 `record_role="PROVISIONAL_COLLECTOR_MANIFEST"`(잠정 기록). 매니페스트 작성 후 최종 목록 재검사 → 최종 봉인 영수증 `mailbox-collector-final-receipt.json` 기록(`manifest.sha256`, `post_manifest_observation`, `final_decision`, `final_consistent`, `process_exit_code`, `acceptance_rule`). 영수증 후 추가 출력은 conflict 기록 + 비-0.
- 상위 수락 함수 `verify_final_evidence(manifest, receipt, process_returncode, results_dir=...)`: 영수증 process_exit_code==0, manifest_ok==true, final_exit_code==0, manifest sha 일치, final_consistent==true, 호출자 rc==영수증 rc, 디렉터리 목록 허용 범위(추가·conflict 없음)를 모두 만족해야 `accepted=true`. **매니페스트만으로 성공 확정 불가.**

## 5. CLI (승인 후보 R2 확정 argv)

```text
python3 -I -B -S /workspace/downloads/iaas-independent-execution-readiness-01-r2/mailbox_130_collector_wrapper.py \
  --frozen-dir /workspace/downloads/iaas-mailbox-offline-v013 \
  --track-c /workspace/.tmp/iaas_real_exec_02/mailbox/track_c \
  --results /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-test-results.json \
  --trace   /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json \
  --state-dir /workspace/.tmp/iaas_real_exec_02/mailbox_collector_state \
  --expected-ids-file /workspace/downloads/iaas-independent-execution-readiness-01-r2/mailbox_130_expected_ids.json
```

## 6. 검증 (합성 fixture — 실제 제품 실행 0)

- `fixtures/synth_mailbox/` 는 동결 v0.13 의 실제 ID 130개·18그룹 그대로 사용(R2-B). `product-contract-parity-results.json` 의 읽기 전용 구조 대조 통과(역할 ID 각 1건, 그룹·ID 순서 일치, 상세 의미 계약 일치).
- RR-01~44 유지 + RR-45~52 (실제품 ID 계약·상세 의미), RR-53~55 (구조 오류 보존), RR-56~58 (관측 범위·봉인) 통과.

## 7. R3-A (`RDR3-N01`·`RDR3-N05`) — 최종 증거 수락 검증기 강화
- E2E 와 동일한 강화 계약을 Mailbox 에도 적용: `results_dir` 필수(`RESULTS_DIR_REQUIRED`/`RESULTS_DIR_MISSING`/`RESULTS_DIR_NOT_DIRECTORY`), 경계는 `manifest.paths.results_file`·`trace_file` 부모 실경로 == `results_dir`, 필수 원시 파일 2종(`mailbox-test-results.json`, `mailbox-e2e-demo-trace.json`)+manifest+receipt 의 실재·일반파일(심볼릭 거부)·**봉인 `manifest.outputs` 대비 현재 디스크 바이트·SHA-256 재측정**, 잘린/비객체 manifest 명시 거부, 종료코드 정확 정수형(`type(x) is int`), `record_type`/`record_role`(manifest=`PROVISIONAL_COLLECTOR_MANIFEST`, receipt=`FINAL_SEAL_RECEIPT`)·중복 성공 필드 일관성 검증.
- manifest 기록 후 receipt 작성 전 2출력 재측정 일치 확인(변질 시 `FAIL_OUTPUT_CHANGED_AFTER_MANIFEST`).

## 8. R3-C (`RDR3-N04`·`RDR2-N07`·`RDR1-N10`) — Mailbox 실제 trace 구조 동등성
- `fixtures/synth_mailbox/` 합성 trace 를 실제 동결 Mailbox v0.13 trace(`e2e-demo-trace.json`)와 동등 구조로 보강: 최상위 키 12종, 4단계 `normal_session`(17)·`crash_and_resume`(15)·`stale_fencing`(14)·`recovery_crash_resume`(6) 각 `{steps:[{step,action,input,observed,ok}...], result}` 객체 배열, `counterexamples.entries` 83건(실제 ID 목록과 동일)·`summary` 6필드. Z-04 detail 의 단계·반례 수는 고정값이 아니라 생성 배열 길이에서 계산.
- 수집기 `validate_trace_document()`: 최종 trace 파일 자체의 top-level 키·trace_version·4단계 steps 객체 배열 길이(17/15/14/6)·step 키·`counterexamples.entries` 83건·summary 플래그/카운트 일관성 독립 검증(`TRACE_SECTION_STEP_COUNT_MISMATCH:*` 등).
- 수집기 `check_trace_z04_consistency()`: 최종 trace 의 단계별 개수·반례 수·summary 를 Z-04 행 detail 과 독립 대조(`Z04_DETAIL_TRACE_MISMATCH:*`·`Z04_DETAIL_SUMMARY_MISMATCH` 등) → manifest 조건 `trace_schema_valid`·`trace_z04_detail_consistent_with_trace` 에 결합.
- `product_contract_parity.py`: 실제 동결 trace(읽기 전용) ↔ 합성 trace 구조·ID·counterexamples·summary 동등성 및 수집기 검증기를 실제 trace·Z-04 행에 적용해 통과 확인.
- 검증: RR-70·71 (실제 trace 구조 기반 정상·모순 2종) + RR-61~65·72.

## 9. R4-A/R4-B (`RDR4-N01`·`RDR4-N02`) — 최종 증거 수락 하드닝
- `REQUIRED_OUTPUT_NAMES` 고정 필수 원시 출력 집합(Mailbox 2개)을 상수화. 검증 대상은 항상 이 고정 집합이다.
- `allowed_output_names` 는 `None` 또는 고정 집합과 정확히 일치(문자열 `list`, 중복 0)할 때만 허용. 축소·확대·중복·오타·비목록 자료형은 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`(+`_DETAIL:*`)로 명시 거부하고 `allowed_output_set_verified=false`.
- `results_dir` 의 `_evidence_file_kind()` 반환값이 `"dir"` 이 아닌 모든 경우(`error:<Type>`·`missing`·`symlink`·`regular`·`other`)에 `FAIL_RESULTS_DIR_INVALID`(+ 구체 사유; `error:<Type>` 는 `RESULTS_DIR_STATE_UNVERIFIABLE:<kind>`)를 기록하고 재측정 단계를 수행하지 않는다.
- 재측정 단계 완료 여부 `raw_remeasurement_completed`(bool)와 실제 재측정 완료 파일 집합 `remeasured_output_names` 를 기록하고, 최종 `accepted=true` 는 `acceptance_conditions` 전부의 AND — `no_rejection_reasons`, `allowed_output_set_fixed_and_verified`, `results_dir_kind_is_dir`, `directory_state_verified`, `directory_boundary_verified`, `listing_verified`, `raw_remeasurement_completed`, `remeasured_output_names_equal_required`, `all_required_outputs_match_recorded`, `required_output_set_fixed_size` — 로만 성립한다.
- record_type/schema 버전: manifest `*_R4`, receipt `*_R4`, schema `r4.0`, `verifier_version="r4"`.
- 검증: RR-73 (results_dir 상태 오류·비디렉터리·재측정 미완료), RR-74 (allowed_output_names 불일치·자료형), RR-75 (재측정 완료 집합 정확 일치 양성/부정), RR-76 (시험 집합 완전성·비정상 종료) + RR-61~72 유지.
