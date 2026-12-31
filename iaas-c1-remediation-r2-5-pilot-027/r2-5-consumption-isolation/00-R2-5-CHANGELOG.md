# 00-R2-5-CHANGELOG — IAAS-C1-REMEDIATION-DESIGN-01-R2.5

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.5`
- 감사 Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` / Round 7 (Astra Round 7 원문 `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-4-PILOT-026-R7/reply-raw.txt`, sha256 `5270625ff311591f66aceee678b4a33e241688eba667e399f722266e4284c6a8`, 2,483줄)
- 직전 동결 입력: `IAAS-C1-REMEDIATION-DESIGN-01-R2.4` (`downloads/iaas-c1-r2-4-state-binding-correction-20261231/`, 29파일, `SHA256SUMS.txt` 27/27 OK, 검사기 sha256 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca`) — **읽기 전용, 어떤 파일도 수정·재실행하지 않았다.**
- 성격: 설계·계약·합성 상태 전이·검사기 소스의 **제한적 직접 정정(R2.5 단일 통합 정정)**. 실제 실행계층 구현 아님.
- 경계: `approval_issued=false`, `PRE-A: NOT_RUN`, `HK-D7: NOT_ISSUED`, `real_663: NOT_RUN`, `execution: BLOCKED`, `d03_isolated=true`, `execution_plan_sha256=null / NOT_COMPUTED` 유지.

## 1. Round 7 지적과 R2.5 정정 요약

| ID | 심각도 | 결함(Round 7) | R2.5 정정 |
|---|---|---|---|
| `C1R24-N01` | High | CP-04에서 소비 확정 뒤 CP-05 A1 결합 실패 시 실패 결과가 소비 이전 상태(`NOT_APPLICABLE_BEFORE_CONSUMPTION`, `consumption_preserved=false`)를 반환 | 접두 실패 결과를 **실제 합성 전이 카운터 + 공통 소비 상태 결정표(`derive_consumption_state_r2_4`)** 에서 도출(`derive_prefix_consumption_outcome`). CP-05 실패 → `consumption_outcome=CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED`, `consumption_state=CONSUMED_CONFIRMED`, `consumption_preserved=true`, qualifier `ANCHOR_NOT_FIXED_AFTER_CONSUMPTION`·`BLOCKED_CONSUMPTION_PRESERVED`·`APPROVAL_REUSE_FORBIDDEN`, `blocked=true`, `auto_reconsume=0`, `auto_resume=0`. CP-04 결합 실패 → `CRR_CREATED_CONSUMPTION_NOT_CONFIRMED`(공통 결정표 `UNKNOWN`/`PARTIAL_CONSUMPTION_EVIDENCE`). CP-01~03 → `BEFORE_CONSUMPTION`. 계약: `contracts/c1-r2-5-post-consumption-failure-contract.json` (R2.4 공통 전이 계약의 `request_identity_mismatch` 단일 행을 CP-04 행과 CP-05 행으로 분리 대체) |
| `C1R24-N02` | High | `--out`으로 최종 결과만 분리하고 보조 증거 다수를 `HERE/evidence`에 직접 덮어씀 | **모든 생성 파일을 `--output-root` 아래로만** 기록(`out_path()` 단일 쓰기 헬퍼, 벗어나면 예외). `--output-root`가 동결 입력과 같거나 내부·상위이거나 패키지 비-증거 경로이면 **실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)**. `sys.addaudithook`으로 모든 쓰기 이벤트를 기록해 허용 밖 쓰기 0을 실측. 실행 전·후 동결 입력 7개 루트 전체 매니페스트 대조. 패키지 임시 사본 + 외부 출력 루트에서 전체 검사 재실행(재현 역할)으로 격리 재현 검증. 계약: `contracts/c1-r2-5-output-path-isolation-contract.json` |
| `C1R24-N03` | Medium | `s08_normal` 분기가 공통 CP-01~05를 두 번 실행하고 첫 결과를 대체, `blocked=false` 고정 | `run_connected_failure_branch`가 접두를 **분기당 정확히 1회** 실행(`PREFIX_CALL_COUNTER`로 실측)하고 `state_after_cp05`를 `run_connected_normal_path_r2_5(ctx, prefix=prefix)`에 직접 인계(정상 후속 접두 호출 0). `cp05_output_state_pin == cp06_input_state_pin` 확인. `blocked`는 `COMPUTED_NORMAL_PATH(all_pass, DISPATCH_ELIGIBLE)` / `COMPUTED_DISPATCH_ELIGIBILITY(...)` / `COMPUTED_S08_ENTRY_STATE(decision)`에서 파생. 계약: `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` |
| `C1R24-N04` | Medium | R6-CE-06 `defect_model_rejected=True` 상수 | `judge_defect_model_rejection(observation, expected_defect)`가 **실제 R2.3 `consume_to_s07` 호출 관측**(step id·CP-02 부재·전이 1/1/1/0/0)과 신규 공통 경로의 동일 실패 입력 차단(CP-02·전이 0)을 기대 결함 서명과 대조해 계산. 미재현 시 `NOT_REPRODUCED`·`defect_model_rejected=false`. R7-CE-05 대조 입력(최초 진입 실패)에서 같은 판정 함수가 `NOT_REPRODUCED`를 반환함을 확인 |
| `C1R24-N05` | Medium | A-03이 추가 경로를 열거하지 않고 `changed_missing_added = bad/miss/0` | `measure_preservation_scope()`가 기준선 905 엔트리의 상위 2경로 요소로 도출한 **관리 루트 39개** 아래 현재 파일 전부를 `os.walk`로 열거해 기준선 경로 집합과의 차집합을 `added`/`added_paths`로 기록. 관리 엔트리 수(905)·고유 경로 수·중복 수를 각각 계산. 측정 범위 미정의는 `added=null`·`added_status=NOT_MEASURED`·`changed_missing_added=bad/miss/NOT_MEASURED`(0 하드코딩 금지). 계약: `contracts/c1-r2-5-preservation-management-scope-contract.json` |

## 2. 변경 파일 (모두 신규 R2.5 패키지 안. R2.4 이하 동결 입력은 무변경)

- `verify_r2_5_integrated.py` — R2.4 검사기 기반 R2.5 통합 검사기(단일). 주요 추가·변경 함수:
  - `validate_output_root` / `out_path` / `dump_out` / `write_text_out` / `mkiso` / `_audit_hook` / `classify_audit_writes`
  - `dir_manifest` / `frozen_manifests` / `compare_manifests` / `target_snapshot`
  - `derive_management_roots` / `measure_preservation_scope` / `build_preservation_synthetic_test`
  - `derive_prefix_consumption_outcome` / `run_connected_prefix_cp01_cp05`(래퍼: 호출 계수 + 소비 경계 도출) / `_run_connected_prefix_cp01_cp05_impl`(원 R2.4 접두 구현, CP-05 실패 시 `state_after_failure`·`effects_at_failure` 보존)
  - `judge_defect_model_rejection`
  - `run_connected_normal_path_r2_5(ctx, variant=None, prefix=None)` — 접두 인계·호출 횟수·핀 기록
  - `run_connected_failure_branch` — 분기당 접두 1회, `s08_normal` 접두 인계, `blocked` 계산 파생, 신규 분기 `cp04_binding_request_mismatch`·`cp05_a1_request_mismatch`
  - `run_boundary_probes` / `build_post_consumption_boundary` / `build_branch_parity_doc`
  - `build_r7_ce_records` / `write_r7_ce_evidence` / `run_output_root_rejection_tests` / `run_reproduction_probe`
  - `build_r6_ce_records`의 R6-CE-06 결함 모델 계산 교체
  - `main()` — `--output-root`·`--reproduction-role`, 출력 검증·감사 훅·동결 매니페스트 전·후 대조, A~J 기존 56검사 유지 + A-11, K-01~K-08(R7-CE), L-01~L-04(격리·원본 보호)
- `contracts/c1-r2-5-post-consumption-failure-contract.json` — `rule_version=R2.5_POST_CONSUMPTION_V1`, 접두 결과 4행, 부작용 경계 진리표 8행(CP-01·CP-02·CP-03·CP-04·CP-05·CP-06·CP-07·정상 dispatch), 폐쇄 조건.
- `contracts/c1-r2-5-output-path-isolation-contract.json` — `rule_version=R2.5_OUTPUT_ISOLATION_V1`, 입력 7루트·출력 규칙·거부 규칙·감사 훅·원본 보호·생성 증거 목록.
- `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` — `rule_version=R2.5_BRANCH_PARITY_NEGATIVE_CONTROL_V1`, 접두 1회·인계 핀·차단 파생·결함 판정 규칙.
- `contracts/c1-r2-5-preservation-management-scope-contract.json` — `rule_version=R2.5_PRESERVATION_SCOPE_V1`, 관리 루트 도출·열거·NOT_MEASURED 규칙.
- `contracts/c1-r2-5-contract-index.json` — 계약 4종·fixture sha256/bytes 색인.
- `fixtures/fixture-r7-ce-inputs-r2-5.json` — R7-CE-01~07 입력·기대값(정상 경로 fixture는 R2.4 동결 fixture를 읽기 전용 참조).
- `01-FINDINGS-CLOSURE-MATRIX.json`, `02-VALID-ARTIFACT-MAP.md`, `03-R7-COUNTEREXAMPLES-R2-5.md`, `SHA256SUMS.txt` — 폐쇄 매트릭스·유효 산출물 대응표·R7 반례표·체크섬.
- `evidence/` — 검사기가 `--output-root`로 생성한 증거(증거 25종: R6/R7-CE 평가, R4/R5 재평가, 진리표, 연결/실패 분기/경계 진리표/분기 동등성/음성 대조, 적용 뷰, 보존 재해시, 보존 합성 시험, 출력 격리 감사·재현 탐사·거부 시험, 원본 보호 감사, 부모 캐시·출력 경로, R2.3/R2.2/R2.1 회귀, verification-result·run log).

`amends` 관계(원문 무수정, 계약 파일에 sha256 핀으로 명시):
- R2.4 공통 전이 계약 `d61a1e5c…` — `failure_branches_r2_4[branch=request_identity_mismatch]` 행 분리 대체.
- R2.4 공통 소비 상태 계약 `75ff13b7…` — 결정표 7행 유지, 적용 범위를 접두 실패 결과까지 확장.
- R2.4 검사기 `da109b2d…` — 동결 원문은 대체 구현의 근거로만 참조.
- R2.4 변경 정본 `7095e79e…` L121~124 재현 안내 — `--output-root` 격리 안내로 대체.

## 3. 검사기 실행

```
python3 verify_r2_5_integrated.py --output-root <동결 입력과 겹치지 않는 출력 루트>
```

- `--output-root` 미지정 시 시스템 임시 격리 루트(`tempfile.mkdtemp(prefix="iaas_r25_out_")`)를 만들어 그 경로를 보고한다. 패키지 디렉터리는 기본 출력이 아니다.
- 이 R2.5 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다(패키지의 `evidence/`만 허용되는 지정 경로). 그 밖의 외부 경로는 `EXTERNAL_OUTPUT_ROOT`로 허용된다.
- `--reproduction-role reproduction`은 재현 탐사(R7-CE-02)의 중첩 실행에만 쓰는 역할 표식이다.

## 4. 검증 결과 (요약)

- 검사 69/69 PASS(기존 R2.4 56검사 유지 + A-11, K-01~K-08, L-01~L-04), 음성 대조 4/4, gate PASS.
- Round 7 폐쇄형 반례: `R7-CE-01` · `R7-CE-02` · `R7-CE-03` · `R7-CE-04` · `R7-CE-05` · `R7-CE-06` · `R7-CE-07` → 7/7 PASS.
- R6-CE-01~08: 8/8. R5-CE-01~10: 10/10. R4-CE-01~12: 12/12. 상태 진리표 29/29.
- 회귀(임시 사본 재실행): R2.3 73/73(음성 5/5), R2.2 53/53(음성 9/9), R2.1 48/48(음성 9/9).
- 보존: 905 엔트리 / 44,750,230 B 재해시 905/905, 변경 0 · 누락 0 · **추가 0(관리 루트 39개 실측, added_status=MEASURED)**.
- 동결 입력: R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29 파일 실행 전·후 무변경(다이제스트 동일), `__pycache__` 0.
- 쓰기 감사: 허용 밖 쓰기 0(출력 루트 + 격리 임시 샌드박스만).
- 민감정보 스캔: `PASS_0_HITS`.

## 5. 유지 사항과 남는 한계

- R2.4에서 CLOSED된 C1R23-N01·N03·N04 및 PARTIAL이던 N02의 공통 전이·ES04 선행 검증은 그대로 유지·재검증한다(재개 없음).
- 이 패키지는 합성 상태 계산·정적 검사기다. 실제 조직·자격·PRE-A·제품 663건 실행은 `NOT_RUN`/`BLOCKED`이며 실제 실행계층을 구현하지 않았다.
- 결함 모델 판정 중 R6-CE-06은 실제 R2.3 함수 호출 관측으로, R7-CE-01~04·06·07의 결함 서명은 R2.4 동결 검사기 원문의 정적 서명으로 계산한다(실제 R2.4 실행은 금지).
- 게시는 별도 절차다. 이 폴더는 게시용 매니페스트·검토요청서를 만들지 않았고 상위 체크섬도 새로 계산하지 않았다.
