# READY-04/05/06-R2 — E2E v0.1.2 109-ID 상세 수집 래퍼 계약 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` (`R2-B`/`R2-C`/`R2-D`/`R2-E`)
- 구현: `e2e_109_collector_wrapper.py` — 버전 **`0.3.0-r2`** (동결 E2E v0.1.2 원본 무수정, R1 래퍼 0.2.0-r1 은 비교 증거로 보존)
- 기대 ID 핀: `/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json` candidate `e2e` (109 IDs, 목록 sha `046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289`)
- 상태: **R2 후보 · 미승인**. 실제 제품 실행 횟수 = **0**.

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
