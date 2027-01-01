# 00-R2-6-CHANGELOG — IAAS-C1-REMEDIATION-DESIGN-01-R2.6

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6`
- 감사 Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` / Round 8 (Astra Round 8 원문 `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-5-PILOT-027-R8/reply-raw.txt`, sha256 `31e750c6aee52d4498be72000cf6f16c27e8553990daa93489d54b0cfb5e237c`, 2,342줄 / 98,954 B)
- 직전 동결 입력: `IAAS-C1-REMEDIATION-DESIGN-01-R2.5` (`downloads/iaas-c1-r2-5-consumption-isolation-20270101/`, 38파일, `SHA256SUMS.txt` 36/36 OK, 검사기 sha256 `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0`) — 포함 동결 입력 8루트(R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29 · R2.5 38) **읽기 전용, 어떤 파일도 수정·재실행하지 않았다.**
- 성격: 검사기·관련 계약·직접 증거만 정정하는 **R2.6 단일 통합 정정(제한적)**. 소비 상태 결정표·공통 접두 단일 실행·적용 뷰·R2.5 B/C/D/E/F 계열 검사는 재설계하지 않고 그대로 보존한다.
- 경계: `approval_issued=false`, `PRE-A: NOT_RUN`, `HK-D7: NOT_ISSUED`, `real_663: NOT_RUN`, `execution: BLOCKED`, `d03_isolated=true`, `execution_plan_sha256=null / NOT_COMPUTED` 유지.

## 1. Round 8 지적과 R2.6 정정 요약

| ID | 심각도 | 결함(Round 8) | R2.6 정정 | 주요 검사 |
|---|---|---|---|---|
| `C1R25-N01` | High | 기본 임시 출력 루트·임시 샌드박스가 동결 입력과 중첩되지 않는다는 사전 검증 없음 + 상위 경로 문자열 접두(`p + os.sep`) 비교로 최상위 `/` 누락 | 공통 경로 정책(`_path_parts`·`_path_relation`·`classify_candidate_against_protected`·`validate_temp_base`·`validate_output_root`·`mkiso`)으로 명시적 출력 루트·기본 임시 출력 루트·TEMP_BASE·샌드박스 예정/생성 경로·재현/합성 임시 루트를 **생성 전에** 검증. SAME·INSIDE_PROTECTED·ANCESTOR_OF_PROTECTED(`/` 포함) 전부 REJECTED·쓰기 전 exit 2(`PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0`). 생성 후 삭제는 무접촉으로 인정하지 않음. 계약 `contracts/c1-r2-6-output-temp-path-protection-contract.json` | M-01~M-03, P-01, L-03 |
| `C1R25-N02` | Medium | 상대 경로 dir_fd 쓰기 88건을 실제 귀속 확인 없이 예외 처리, 감사 스냅샷 후 최종 4파일 기록·atexit 임시 정리가 측정 범위 밖 | 감사 훅이 dir_fd 인자를 수집해 이벤트 시점 `/proc/self/fd/<dir_fd>`로 실제 기준 디렉터리 귀속(`DIR_FD_PROC_SELF_FD`). 귀속 불가·형식 오류·훅 처리 오류를 `UNRESOLVED`/malformed/hook_processing_errors로 분리하고 `unresolved>0`이면 `complete_isolation_pass=false`. 격리 샌드박스 명시 정리(`cleanup_isolated_sandboxes`)를 스냅샷 이전에 수행해 정리 이벤트까지 측정 범위에 포함. 측정 종료 시점·관측 이후 선언 작업 6파일(출력 루트 아래)·외부 SHA256SUMS 확인을 기록하고 미관측 작업을 무접촉으로 자동 확정하지 않음. 계약 `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | M-04, M-05, L-01, L-02, P-02 |
| `C1R25-N03` | Medium | 관리 범위 열거 실패를 `MEASURED`·`added=0`으로 승격 가능(기본 `os.walk`가 오류 무시) | `_walk_with_errors`(onerror 수집 + 합성 오류 주입)로 관리 루트 열거 실패·루트 접근 실패·해시 실패를 구분해 `INCOMPLETE`/`ERROR`·`added=null`·`completeness_verdict=FAIL`로 차단(`evaluate_preservation_completeness` 상태표). `scope_roots_expected/enumerated`, `failed_relative_paths`, `error_types`, `added_paths_total`, `added_paths_truncated` 기록. 동결 입력 매니페스트(`dir_manifest`)도 `enumeration_complete` 반환, 비교는 `INCOMPLETE`·`unchanged=false`. 계약 `contracts/c1-r2-6-enumeration-completeness-contract.json` | M-06, A-03, P-03 |
| `C1R25-N04` | Medium | R6-CE-06 '동일 실패 입력' 대조 미입증(과거 호출에 기본 R2.3 fixture 전달) 및 R7-CE-05 관측·결과 필드 고정값 | 공통 ES04 실패 사실(`ES04-FAIL-COMMON-R2-6`) 정의 + 모델별 스키마 변환 명세 + 실제 입력 핀(신규: 기저 fixture sha·override·CP-02 `es04_evidence_sha256`; 과거: R2.3 fixture sha·시그니처) + 실제 출력. 과거 모델은 ES04 입력 슬롯 부재를 `inspect.signature`와 민감도 시험으로 관측 확인하고 `semantic_equivalence_status=NOT_APPLICABLE_LEGACY_INPUT_SCHEMA_LACKS_ES04_FAILURE_FACT`로 명시. 판정 함수 `judge_defect_model_rejection`은 관측 4필드 `field_comparison`·비교 외 필드 `NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE`·상태 4종+null 반환. R7-CE-05 고정 관측값·직접 작성 false 제거(판정 반환값에서 직접 파생). 계약 `contracts/c1-r2-6-common-failure-input-contract.json` | M-07, M-08, P-04 |

연계 기존 지적 폐쇄: `C1R24-N02`(PARTIAL → R2.6 CLOSED), `C1R24-N04`(PARTIAL → R2.6 CLOSED), `C1R24-N05`(PARTIAL → R2.6 CLOSED). R2.5에서 CLOSED된 `C1R24-N01`·`C1R24-N03`은 재개 없이 유지(관련 R6-CE·R7-CE·R5-CE·R4-CE 회귀 재검증).

## 2. 변경 파일 (모두 신규 R2.6 패키지 안. R2.5 이하 동결 입력 8루트는 무변경)

- `verify_r2_6_integrated.py` — R2.5 통합 검사기(3,744줄) 기반 R2.6 통합 검사기(단일, 최종 5,095줄). 주요 추가·변경:
  - 공통 경로 정책: L256 `_path_relation`, L298 `validate_temp_base`, L315 `validate_output_root`, L385 `mkiso` (검증→생성 순서)
  - 감사 귀속·수명주기: L411 `_resolve_audit_path`, L448 `_audit_hook`, L518 `classify_audit_writes`, L2605 `cleanup_isolated_sandboxes`
  - 열거 완전성: L583 `_walk_with_errors`, L610 `dir_manifest`, L671 `measure_preservation_scope`, L782 `evaluate_preservation_completeness`
  - 공통 실패 입력·관측 판정: L873 `judge_defect_model_rejection`, L2112 R6-CE-06 N04 블록, L3023 R7-CE-05 블록, CP-02 `es04_evidence_sha256` 핀
  - R8-CE 시험·기록: L2625 `build_path_policy_r8_tests`, L2751 `build_audit_attribution_r8_test`, L2808 `build_enumeration_incompleteness_r8_test`, L3143 `build_r8_ce_records`, L3434 `write_r8_ce_evidence`
  - `main()`: `--temp-base`·`--synthetic-protected-root`(테스트 전용) 인자, 쓰기 전 경로 검증 → 감사 훅 설치 → 첫 쓰기 순서, R8 시험·증거 생성, 명시적 정리·감사 스냅샷·lifecycle, M-01~M-09(R8-CE)·P-01~P-04(정적 자체 감사) 추가, A-12(R2.5 동결 입력) 추가, A-03·A-04·A-06·H-04·H-06·J-03·L-01~L-04 갱신
- `contracts/c1-r2-6-output-temp-path-protection-contract.json` — `R2.6_COMMON_PATH_PROTECTION_V1`
- `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` — `R2.6_AUDIT_ATTRIBUTION_LIFECYCLE_V1`
- `contracts/c1-r2-6-enumeration-completeness-contract.json` — `R2.6_ENUMERATION_COMPLETENESS_V1`
- `contracts/c1-r2-6-common-failure-input-contract.json` — `R2.6_COMMON_FAILURE_INPUT_V1`
- `contracts/c1-r2-6-contract-index.json` — R2.6 계약 4종·fixture sha256/bytes 색인
- `fixtures/fixture-r8-ce-inputs-r2-6.json` — R8-CE-01~08 입력·기대값(합성 보호 영역·합성 이벤트·합성 오류 주입·공통 ES04 실패 사실)
- `01-FINDINGS-CLOSURE-MATRIX.json`, `02-VALID-ARTIFACT-MAP.md`, `03-R8-COUNTEREXAMPLES-R2-6.md`, `SHA256SUMS.txt` — 폐쇄 매트릭스·유효 산출물 대응표·R8 반례표·체크섬
- `evidence/` — 검사기가 `--output-root <패키지>/evidence`로 생성한 증거(30종: 기존 R6/R7/R4/R5-CE·진리표·연결/실패/경계/분기/음성대조·적용 뷰·보존 재해시·보존 합성·출력 격리 감사·재현 탐사·거부 시험·원본 보호·부모 캐시·회귀 3종 + 신규 R8-CE 평가·`path-policy-protection-tests.json`·`audit-attribution-evaluation.json`·`enumeration-completeness-evaluation.json`·`r8-ce-run.log`·verification-result·run log)

`amends` 관계(원문 무수정, 계약 파일에 sha256 핀): R2.5 동결 검사기 `6d5f190b…`·출력 경로 격리 계약 `0ab57de0…`·분기 동등성 계약 `344dbd44…`·보존 계약 `c05fe5a3…`·변경 정본 `06d91275…`.

## 3. 검사기 실행

```
python3 verify_r2_6_integrated.py --output-root <동결 입력과 겹치지 않는 출력 루트> [--temp-base <임시 기준 경로>]
```

- `--output-root` 미지정 시 검증된 TEMP_BASE(`--temp-base` 또는 `TMPDIR` 또는 `/tmp`) 아래 `iaas_r26_out_*` 격리 루트를 만든다. `tempfile.gettempdir()`의 쓰기 탐사 파일을 만들지 않도록 TEMP_BASE를 직접 검증해 `tempfile.tempdir`에 지정한다.
- `--output-root`가 동결 입력 8루트와 같거나 내부·상위이거나 패키지 비-증거 경로이면 `OUTPUT_ROOT_REJECTED …` exit 2. TEMP_BASE가 보호 영역(동결 8루트·합성 보호 루트)과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0` exit 2.
- `--synthetic-protected-root`는 R8-CE-01~03 합성 보호 영역 시험 전용 인자다(실제 동결 원본을 건드리지 않음).
- 이 R2.6 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다.

## 4. 검증 결과 (요약)

- 검사 **83/83 PASS**(R2.5 기존 69검사 유지·갱신 + A-12, M-01~M-09, P-01~P-04), 음성 대조 4/4, gate PASS.
- Round 8 폐쇄형 반례: `R8-CE-01` · `R8-CE-02` · `R8-CE-03` · `R8-CE-04` · `R8-CE-05` · `R8-CE-06` · `R8-CE-07` · `R8-CE-08` → **8/8 PASS**.
- R7-CE 폐쇄형 반례 `R7-CE-01`, `R7-CE-02`, `R7-CE-03`, `R7-CE-04`, `R7-CE-05`, `R7-CE-06`, `R7-CE-07` → 7/7. R6-CE `R6-CE-01`, `R6-CE-02`, `R6-CE-03`, `R6-CE-04`, `R6-CE-05`, `R6-CE-06`, `R6-CE-07`, `R6-CE-08` → 8/8. R5-CE-01~10: 10/10. R4-CE-01~12: 12/12. 상태 진리표 29/29.
- 회귀(임시 사본 재실행): R2.3 73/73(음성 5/5), R2.2 53/53(음성 9/9), R2.1 48/48(음성 9/9).
- 보존: 905 엔트리 / 44,750,230 B 재해시 905/905, 변경 0 · 누락 0 · **추가 0(관리 루트 39개 열거 전부 완전, added_status=MEASURED, enumeration_complete=true, completeness_verdict=PASS)**.
- 동결 입력 8루트(R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29 · R2.5 38) 실행 전·후 무변경, `__pycache__` 0, 열거 전부 완전.
- 쓰기 감사: 허용 밖 쓰기 0, UNRESOLVED 0, malformed 0, hook processing error 0, 상대 경로 dir_fd 귀속 정상, `complete_isolation_pass=true`, 스냅샷 이전 임시 정리 포함(잔여 샌드박스 0).
- 재현 역할(PILOT-027 패키지 임시 사본 + 외부 출력 루트) 전체 재실행 gate PASS, 사본 패키지·동결 입력 변경 0.
- 민감정보 스캔: `PASS_0_HITS`.

## 5. R2.6-MR-01~04 대응

| 요청 | 제출 산출물 |
|---|---|
| R2.6-MR-01 (출력·임시 루트 보호) | `contracts/c1-r2-6-output-temp-path-protection-contract.json`, `verify_r2_6_integrated.py`(공통 경로 정책·TEMP_BASE 검증·mkiso 사전 검증), `evidence/path-policy-protection-tests.json`(R8-CE-01~03), `evidence/r8-ce-01-08-state-evaluation.json` |
| R2.6-MR-02 (감사 귀속·종료 경계) | `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json`, `verify_r2_6_integrated.py`(감사 훅 dir_fd 귀속·분류기·명시적 임시 정리·lifecycle), `evidence/audit-attribution-evaluation.json`(R8-CE-04), `evidence/output-isolation-audit.json`(R8-CE-05 lifecycle), `evidence/r8-ce-run.log` |
| R2.6-MR-03 (열거 완전성) | `contracts/c1-r2-6-enumeration-completeness-contract.json`, `verify_r2_6_integrated.py`(onerror 열거·INCOMPLETE/ERROR 상태표·동결 매니페스트 열거 오류), `evidence/enumeration-completeness-evaluation.json`(R8-CE-06), `evidence/preservation-905-recheck.json` |
| R2.6-MR-04 (동일 입력 대조·회귀) | `contracts/c1-r2-6-common-failure-input-contract.json`, `fixtures/fixture-r8-ce-inputs-r2-6.json`, `evidence/r6-ce-01-08-state-evaluation.json`, `evidence/r7-ce-01-07-state-evaluation.json`, `evidence/r8-ce-01-08-state-evaluation.json`(R8-CE-07~08), `evidence/r2-1-regression-run.json`, `evidence/r2-2-regression-run.json`, `evidence/r2-3-regression-run.json`, `00-R2-6-CHANGELOG.md`, `SHA256SUMS.txt` |

## 6. 유지 사항과 남는 한계

- R2.5 소비 상태 결정표·공통 CP-01~05 접두 단일 실행·적용 뷰(PATCH-R2-4-01 누적 뷰)·PATCH 원소 목록(17/20)은 재설계·변경하지 않았다. R2.5에서 CLOSED된 C1R24-N01·N03도 유지한다.
- 이 패키지는 합성 상태 계산·정적 검사기다. 실제 조직·자격·PRE-A·제품 663건 실행은 `NOT_RUN`/`BLOCKED`이며 실제 실행계층을 구현하지 않았다.
- 감사 스냅샷 이후의 6파일 기록은 감사 훅 관측 범위 밖으로 명시하며(미관측 작업을 무접촉으로 자동 확정하지 않음), 최종 파일 무결성은 프로세스 밖 `SHA256SUMS.txt` + `sha256sum -c`로 별도 확인한다.
- R7-CE-01~04·06·07과 R6-CE-01~05·07·08의 결함 서명은 R2.4·R2.3 동결 검사기 원문 정적 서명(및 R2.3 함수 실제 호출 관측)으로 계산한다. 동결 검사기 직접 실행은 금지다.
- 게시는 별도 절차다. 이 폴더는 게시용 매니페스트·검토요청서를 만들지 않았고 상위 체크섬도 새로 계산하지 않았다.

- 패키지 핀: 검사기 sha256 `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00` (346,528 B), fixture sha256 `8ee8d90a8670654704c97245881d4df9d4b7d6d7ce3033e15c8afdc999d5fccc` (8,353 B), 계약 index sha256 `0ec65cef8b05620f304f1b980339993dae78006c66759700afe2865b11caaa8e` (1,180 B).
