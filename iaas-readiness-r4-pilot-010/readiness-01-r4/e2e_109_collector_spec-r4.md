# READY-04/05/06-R4 — E2E v0.1.2 109-ID 상세 수집 래퍼 계약 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` (`R4-A`/`R4-B`) + R3·R2 계약 유지
- 구현: `e2e_109_collector_wrapper.py` — 버전 **`0.5.0-r4`** (동결 제품 원본 무수정, R1·R2·R3 래퍼는 비교 증거로 보존)
- R3 계약(아래 전 절)은 그대로 유지되고, 9 절의 R4 최종 수락 하드닝이 추가된다.
- 상태: **R4 후보 · 미승인**. 실제 제품 실행 횟수 = **0**.

## 1. R1 유지 사항
- 최상위/내부 재진입 구조적 분리(토큰 계약·부모 PID·정확 인수 `[--simulate-fail, --no-out]`·1회용 소비), 프록시 판별/실행 분리·원본 fallback 0, 3단 종료(원본 rc / 수집 검증 상태 / 최종 rc), 기대 ID PRE 핀·사후 대조·순서 원형 보존, Adapter 식별과 무관, 경로·출력 경계·감사 재분류.

## 2. R2-B — 실제품 계약 대조
- `REQUIRED_ROLE_IDS = {"FAILURE_INJECTION_EXIT_CODE": "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"}` (동결 v0.1.2 실제 ID).
- PRE 정적 상호 대조: 래퍼 역할 ID 가 기대 목록에 정확히 1회; 합성 별칭(`SYN-` 접두·`SUITE-02`·`SIMULATED-FAIL`) 혼입 즉시 거부(`REQUIRED_ROLE_ID_CONTRACT_MISMATCH`, exit 78).
- `fixtures/synth_e2e/` 는 동결 v0.1.2 의 실제 ID 109개·23그룹을 그대로 사용(등록 순서는 의도적 회전으로 관측 순서 차이 유지). `product-contract-parity-results.json` 대조 통과.

## 3. R2-C — SUITE-02 핵심 상세 의미 대조 (`RDR2-N02`)
- `status == PASS` 외에 `detail` 객체 필수: `simulate_fail_exit_code == 1`, `exit_code_nonzero == true`,
  `nested_summary.checks == 110`, `.pass == 109`, `.fail == 1`, `.exit_code == 1`, `.integrity_ok == true`, `.simulated_fail_present == true`,
  `pass + fail == checks`, `fail >= 1`, 상태·상세·자식 종료코드(`nested_child_rc_is_1`) 일치.
- 모순 시 `core_detail_semantics_ok=false` / `suite02_detail_semantics_ok=false` / `nested_suite02_row_pass=false` → 수집 실패.

## 4. R2-D — JSON 문법/구조 검증 분리 (`RDR2-N03`)
- `validate_result_structure()`: `checks` 비배열, 행 비객체, 비문자열 ID, 잘못된 `group`/`status`, `elapsed_ms`/`truncated` 자료형,
  `summary`/`integrity`/`artifact_readback`/`resources`/`exit_code` 자료형 오류를 예외 없이 목록화.
- 구조 오류 시 정상 집계·독립 재계산(`build_integrity`/`summarize`) 경로 미실행, `FAIL_STRUCTURE_ERROR` 로 종료, 원본 파일·실패 매니페스트·영수증 보존, `re_execution_allowed=false`, `automatic_retry=false`.

## 5. R2-E — 관측 범위 분리 + 최종 봉인 receipt (`RDR2-N04`, `N05`)
- 기존 영역(`old_track_temp_root`) 관측: `existence_unchanged`, `directory_entries_unchanged`, `content_snapshot_unchanged`(허용 범위=합성 승인 temp 영역에서만), `content_snapshot_status`, `transient_writes_status="UNCONFIRMED"`, `os_readonly_enforcement="UNCONFIRMED"`, `full_untouched_certified=false`, `observed_scope_unchanged`.
- 결과 디렉터리 허용 파일: `e2e-test-results.json`, `e2e-trace.json`, `e2e-fault-point-results.json`, `e2e-recovery-invariant-results.json`, `e2e-collector-manifest.json`, `e2e-collector-final-receipt.json` (+ 불일치 시 `e2e-collector-final-receipt-conflict.json`).
- 매니페스트는 잠정 기록(`PROVISIONAL_COLLECTOR_MANIFEST`), 최종 판정은 `e2e-collector-final-receipt.json` 봉인 영수증과 `verify_final_evidence()` 상위 계약이 담당.

## 6. 검증 (합성 fixture — 실제 제품 실행 0)
- RR-01~44 유지 + RR-50·51 (SUITE-02 상세 모순), RR-53~55 (구조 오류 보존), RR-56~58 (관측 범위·봉인) 통과.

## 7. R3-A (`RDR3-N01`·`RDR3-N05`·`RDR2-N05`) — 최종 증거 수락 검증기 강화
- `verify_final_evidence(manifest, receipt, process_returncode, *, results_dir, allowed_output_names)` — `results_dir` **필수**(생략 시 `RESULTS_DIR_REQUIRED`, 부재 `RESULTS_DIR_MISSING`, 파일 `RESULTS_DIR_NOT_DIRECTORY`, 심볼릭 `RESULTS_DIR_SYMLINK_REJECTED`).
- 승인 디렉터리 경계: manifest/receipt 가 `results_dir` 안에 있고, `manifest.paths.out_dir` 실경로 == `results_dir` 실경로(`MANIFEST_OUTSIDE_RESULTS_DIR`·`RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR`).
- 필수 원시 파일 전건(E2E 4출력 + manifest + receipt): 일반 파일 실재(심볼릭 `REQUIRED_OUTPUT_SYMLINK:*`, 부재 `REQUIRED_OUTPUT_MISSING:*`) 및 봉인 `manifest.outputs[name]` 대비 현재 디스크 **바이트 수·SHA-256 직접 재측정** 일치(`REQUIRED_OUTPUT_BYTES_MISMATCH:*`/`REQUIRED_OUTPUT_SHA256_MISMATCH:*` — 동일 크기 내용 변경 검출).
- 비정상 manifest JSON: 잘림·비객체 등은 예외 대신 `MANIFEST_UNREADABLE:<Type>`/`MANIFEST_NOT_OBJECT` 명시 거부.
- 종료코드 정확 정수형 검사(`type(x) is int`, bool·float 제외): `receipt.process_exit_code`(`RECEIPT_PROCESS_EXIT_CODE_NOT_INT`), `manifest.outcome.final_exit_code`(`MANIFEST_FINAL_EXIT_CODE_NOT_INT`), 4중 `original_exit_code` 필드 일관성.
- `record_type`/`record_role`/`schema_version` 직접 검증(manifest=`PROVISIONAL_COLLECTOR_MANIFEST`, receipt=`FINAL_SEAL_RECEIPT`) 및 top-level `manifest_ok` ↔ `outcome.manifest_ok` 중복 성공 필드 일관성(`MANIFEST_DUPLICATE_MANIFEST_OK_INCONSISTENT`) 검증.
- 봉인 시점 재측정: manifest 기록 후 receipt 작성 전 출력 4파일을 재측정해 변하면 `FAIL_OUTPUT_CHANGED_AFTER_MANIFEST` 로 봉인.

## 8. R3-B (`RDR3-N02`·`RDR3-N03`·`RDR1-N06`/`N07`) — 중첩 감사 자료형·원시 무결성 결합
- `validate_result_structure()` 가 `resources.parent_audit_before_outputs`·`parent_audit_after_outputs` 내부 필드(`approved_output_unique_paths`·`deliverables_unique_paths` 문자열 목록, `unexpected_external_writes`·`external_writes`·`approved_output_writes` 객체 목록, 정수·bool 필드)와 `child_external_write_violations` 를 `set/sorted/list` 전에 검증 → `AUDIT_STRING_LIST_FIELD_NOT_LIST`·`AUDIT_STRING_LIST_ELEMENT_NOT_STRING`·`AUDIT_WRITE_LIST_FIELD_NOT_LIST`·`CHILD_EXTERNAL_WRITE_VIOLATIONS_NOT_INT` 등으로 구조 오류 분류(null·객체·혼합 자료형에서도 `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존 경로).
- 원시 결과 문서 `exit_code` == 외부 관측 프로세스 rc (`doc_exit_code_matches_original_rc`), 요약/integrity 와의 일관 종료코드 (`doc_exit_code_consistent_with_summary_integrity`), `integrity.ok is True` (`doc_integrity_ok_is_true`), 원시 `integrity` 와 독립 재계산 `build_integrity` 의미 필드 동등성(`doc_integrity_matches_recomputed` — ok·expected_total·total·missing·unexpected·duplicates·status_issues·simulate_fail_mode)을 `manifest_ok` 조건에 직접 결합.
- 검증: RR-66~69 (중첩 자료형 8종·원시 exit_code/integrity 모순 3종) + RR-61~65·72.

## 9. R4-A/R4-B (`RDR4-N01`·`RDR4-N02`) — 최종 증거 수락 하드닝
- `REQUIRED_OUTPUT_NAMES` 고정 필수 원시 출력 집합(E2E 4개)을 상수화. 검증 대상은 항상 이 고정 집합이다.
- `allowed_output_names` 는 `None` 또는 고정 집합과 정확히 일치(문자열 `list`, 중복 0)할 때만 허용. 축소·확대·중복·오타·비목록 자료형은 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`(+`_DETAIL:*`)로 명시 거부하고 `allowed_output_set_verified=false`.
- `results_dir` 의 `_evidence_file_kind()` 반환값이 `"dir"` 이 아닌 모든 경우(`error:<Type>`·`missing`·`symlink`·`regular`·`other`)에 `FAIL_RESULTS_DIR_INVALID`(+ 구체 사유; `error:<Type>` 는 `RESULTS_DIR_STATE_UNVERIFIABLE:<kind>`)를 기록하고 재측정 단계를 수행하지 않는다.
- 재측정 단계 완료 여부 `raw_remeasurement_completed`(bool)와 실제 재측정 완료 파일 집합 `remeasured_output_names` 를 기록하고, 최종 `accepted=true` 는 `acceptance_conditions` 전부의 AND — `no_rejection_reasons`, `allowed_output_set_fixed_and_verified`, `results_dir_kind_is_dir`, `directory_state_verified`, `directory_boundary_verified`, `listing_verified`, `raw_remeasurement_completed`, `remeasured_output_names_equal_required`, `all_required_outputs_match_recorded`, `required_output_set_fixed_size` — 로만 성립한다.
- record_type/schema 버전: manifest `*_R4`, receipt `*_R4`, schema `r4.0`, `verifier_version="r4"`.
- 검증: RR-73 (results_dir 상태 오류·비디렉터리·재측정 미완료), RR-74 (allowed_output_names 불일치·자료형), RR-75 (재측정 완료 집합 정확 일치 양성/부정), RR-76 (시험 집합 완전성·비정상 종료) + RR-61~72 유지.
