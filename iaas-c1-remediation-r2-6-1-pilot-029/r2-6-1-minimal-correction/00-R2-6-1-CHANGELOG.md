# 00-R2-6-1-CHANGELOG — IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1` (최소 증분 정정)
- 감사 Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-028` / Round 9 (Astra Round 9 원문 `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-6-PILOT-028-R9/reply-raw.txt`, sha256 `858e6900995988b7fb5324146ebb413879024b00eaf41f95f06c18d166475b93`, 2,142줄 / 95,976 B)
- 부모 동결 입력: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6` (`downloads/iaas-c1-r2-6-output-measurement-integrity-20270101/`, 43파일, `SHA256SUMS.txt` 41/41 OK, 검사기 sha256 `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00`) — **읽기 전용, 원본 폴더 직접 재실행·수정 없음.**
- 동결 입력 8루트(R2 원본 3폴더·R2.1~R2.5, 905엔트리 / 44,750,230 B)도 전부 읽기 전용이며 변경 0 · 누락 0 · 추가 0(`MEASURED`)이다. `R2.4`·`R2.5`·`R2.6` 원본 직접 재실행 금지.
- 성격: Round 9 신규 3건(`C1R26-N01`~`N03`)과 필수 반례 `R9-CE-01`~`04`만 최소 정정. 소비 상태 결정표·공통 접두 단일 실행·적용 뷰·열거 완전성·공통 실패 입력은 재작성하지 않고 그대로 보존한다.
- 경계: `approval_issued=false`, `PRE-A: NOT_RUN`, `HK-D7: NOT_ISSUED`, `real_663: NOT_RUN`, `execution: BLOCKED`, `d03_isolated=true`, `d03_mixed=false`, `execution_plan_sha256=null / NOT_COMPUTED` 유지.

## 1. Round 9 지적과 R2.6.1 정정 요약

| ID | 심각도 | 결함(Round 9) | R2.6.1 정정 | 주요 검사 |
|---|---|---|---|---|
| `C1R26-N01` | High | `validate_output_root`가 지정 패키지 `evidence/` 경로면 보호 루트 충돌 검사보다 먼저 `ACCEPTED`를 반환해, 지정 evidence 예외가 필수 보호 정책을 앞지를 수 있음 | `evaluate_output_root_policy`로 경로 정책을 일원화: P1 필수 보호 루트(동결 8루트·부모 R2.6·독립 합성 보호 루트) 충돌(SAME/INSIDE/ANCESTOR) 최우선 → P2 패키지 동일·상위 금지 → P3 실제 위치 확인 → P4 패키지 내부 금지 → P5 지정 evidence 제한 예외(패키지 내부 금지에만 적용) → P6 허용 기록 후 생성. `validate_output_root`의 지정 evidence 조기 반환 제거. `decide_output_policy_combination` 3조건 8조합 truth table로 "보호 충돌 1이면 항상 REJECTED" 불변식 검증. 충돌 시 쓰기 전 `OUTPUT_ROOT_REJECTED … writes_performed=0` exit 2 | N-01, N-02, N-05, Q-01, L-03, M-01~M-03, A-13, H-06 |
| `C1R26-N02` | Medium | 기본 출력 루트 분기에서 `validate_output_root` 안의 `tempfile.mkdtemp`가 감사 훅 활성화보다 먼저 디렉터리를 생성했고, lifecycle은 "최초 쓰기 전 감사 설치"로 기록 | `validate_output_root`를 `mkdtemp`·`makedirs`·쓰기 `open`이 없는 판정 단계로 분리. `initialize_output_and_audit`: temp base 검증 → 출력 루트 판정(쓰기 0) → 감사 훅 활성화 → 최초 파일시스템 생성(기본이면 `create_default_output_root`의 mkdtemp, 명시적이면 makedirs). `record_audit_start_observation`이 실제 `start_sequence`와 감사 이벤트의 최초 `os.mkdir(OUT)` 관측 여부(`output_root_creation_observed_by_audit`, `first_fs_creation_observation_status`)를 기록. 이미 존재하던 출력 루트는 creation 미관측으로 명시. 허위 "최초 쓰기 전 감사" 선언 문구 제거. `--audit-start-probe`로 정상 기본 출력 생성 경로를 하위 프로세스에서 실측 | N-03, N-05, Q-02, L-01, P-02, A-13 |
| `C1R26-N03` | Low | `classify_audit_writes`가 `(path, event)` 조합으로 중복 제거한 값을 `unique_written_paths`로 반환해 고유 경로 수와 명칭 불일치 | `write_events_total`(기록된 전체 쓰기 이벤트, 미귀속 포함), `unique_resolved_paths`(귀속 확인된 고유 실제 대상 경로 수), `unique_resolved_path_event_pairs`(경로·이벤트 종류 조합 수), `unique_affected_paths`(별칭), `unique_written_paths`(호환 별칭 — 조합 수와 같은 값, 고유 경로 수가 아님), `relative_dirfd_events`, `unresolved_events` 분리 및 `measurement_unit_definitions_ko` 정의 명시. 미귀속 이벤트는 경로·조합 수에서 제외 | N-04, N-05, Q-03, L-01, A-13 |

연결 지적 구분(독립 감사 판정 대기): `C1R25-N01`·`C1R25-N02`·`C1R24-N02`는 직접 연결된 PARTIAL이며 이번 정정으로 해당 원인을 보완했으나, CLOSED 선언은 Astra Round 10 판정 사항이다. R2.6에서 CLOSED된 `C1R25-N03`·`C1R25-N04`·`C1R24-N04`·`C1R24-N05`는 재개하지 않고 회귀만 확인한다.

## 2. 변경 파일 (모두 신규 R2.6.1 패키지 안. 부모 R2.6 및 8루트 원본 무변경)

- `verify_r2_6_1_integrated.py` — R2.6 통합 검사기(5,095줄) 기반 R2.6.1 최소 정정 통합 검사기(단일). 주요 변경:
  - 경로 정책: `mandatory_protected_roots`, `decide_output_policy_combination`, `evaluate_output_root_policy`, 쓰기 없는 `validate_output_root`, `create_default_output_root`, 3조건 8조합 truth table·실제 경로 6조합 시험 `build_path_policy_r9_tests`
  - 감사 개시: `record_audit_start_observation`, `initialize_output_and_audit`, `run_audit_start_probe`, CLI `--audit-start-probe`, lifecycle `audit_start_observation` 실측 필드
  - 감사 통계: `classify_audit_writes` 단위 분리 필드·정의
  - R9-CE 기록·시험: `build_path_policy_r9_tests`, `build_audit_start_r9_test`, `build_audit_stats_r9_test`, `build_r9_ce_records`, `write_r9_ce_evidence`, 검사 `A-13`, `N-01`~`N-05`, `Q-01`~`Q-03`
  - 부모 보호: `R26` 동결 루트를 절대 보호·출력 거부 시험·H-06 무접촉 대조·A-13 핀에 추가. R2.6 fixture는 부모 폴더에서 읽기 전용으로 참조
  - 결과: `verification-result.json` work_unit `IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1`, case `PILOT-028`, source_round 9
- `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json` — `R2.6.1_PATH_POLICY_PRIORITY_V1` (R2.6 출력·임시 경로 계약 amend)
- `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json` — `R2.6.1_AUDIT_START_AND_MEASUREMENT_UNIT_V1` (R2.6 감사 귀속·수명주기 계약 amend)
- `contracts/c1-r2-6-1-contract-index.json` — R2.6.1 계약 2종·fixture 1종 sha256/bytes 색인
- `fixtures/fixture-r9-ce-inputs-r2-6-1.json` — R9-CE-01~04 입력·기대값(합성 경로·합성 보호 영역·합성 이벤트·격리 임시 디렉터리)
- `04-VERIFIER-DIFF-R2-6-TO-R2-6-1.patch` — R2.6 검사기 → R2.6.1 검사기 unified diff(증분 변경 목록)
- `01-FINDINGS-CLOSURE-MATRIX.json`, `02-VALID-ARTIFACT-MAP.md`, `03-R9-COUNTEREXAMPLES-R2-6-1.md`, `SHA256SUMS.txt`
- `evidence/` — 정정 검사기가 `--output-root <패키지>/evidence`로 생성: R9-CE 평가·로그(`r9-ce-01-04-state-evaluation.json`, `r9-ce-run.log`), R9 시험 3종(`r9-path-policy-priority-tests.json`, `r9-audit-start-default-output-test.json`, `r9-audit-stats-unit-test.json`) + R2.6 기존 증거 생성기 전체(회귀) + `output-isolation-audit.json`·`original-protection-audit.json`·`verification-result.json`·`verification-run.log`·`sha256sums-check.txt`

`amends` 관계(원문 무수정, 계약 파일에 sha256 핀): R2.6 검사기 `bed3d8d5…`·출력 경로 계약 `957e494b…`·감사 귀속 계약 `4caa3cd5…`·변경 정본 `8d2095c9…`.

## 3. 검사기 실행

```
python3 verify_r2_6_1_integrated.py --output-root <동결 입력과 겹치지 않는 출력 루트> [--temp-base <임시 기준 경로>]
```

- `--output-root` 미지정 시 검증된 TEMP_BASE 아래 `iaas_r261_out_*` 격리 루트를 **감사 훅 활성화 후에** 만든다.
- `--output-root`가 동결 입력 8루트·부모 R2.6과 같거나 내부·상위이거나 패키지 비-증거 경로이면 `OUTPUT_ROOT_REJECTED … writes_performed=0` exit 2. TEMP_BASE가 보호 영역과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0` exit 2.
- `--synthetic-protected-root`(R8/R9 경로 정책 시험 전용), `--audit-start-probe`(R9-CE-03 개시 순서 탐사 전용)는 실제 동결 원본을 건드리지 않는다.
- 이 R2.6.1 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다.

## 4. 검증 결과 (요약)

- 검사 **92/92 PASS**(R2.6 기존 83검사 전건 유지·회귀 + A-13, N-01~N-05, Q-01~Q-03), 음성 대조 유지, gate PASS.
- Round 9 필수 반례 `R9-CE-01`·`R9-CE-02`·`R9-CE-03`·`R9-CE-04` → **4/4 PASS**, 결함 모델 4/4 거부(R2.6 원문 정적 서명에서 계산).
- R8-CE-01~08 → 8/8 유지. R7-CE 7/7 · R6-CE 8/8 · R5-CE 10/10 · R4-CE 12/12 · 진리표 29/29 유지.
- 회귀(임시 사본 재실행): R2.3 73/73(음성 5/5), R2.2 53/53(음성 9/9), R2.1 48/48(음성 9/9).
- 보존: 905 엔트리 / 44,750,230 B 재해시 905/905, 변경 0 · 누락 0 · 추가 0(관리 루트 39개 열거 전부 완전, `added_status=MEASURED`, `completeness_verdict=PASS`).
- 동결 입력 8루트(78·31·32·30·29·38파일)와 부모 R2.6(43파일) 실행 전·후 무변경, `__pycache__` 0, 열거 전부 완전.
- 쓰기 감사: 허용 밖 쓰기 0, UNRESOLVED 0, malformed 0, hook processing error 0, `complete_isolation_pass=true`, 스냅샷 이전 임시 정리 포함(잔여 샌드박스 0). 집계는 `write_events_total`·`unique_resolved_paths`·`unique_resolved_path_event_pairs` 분리 표기.
- 재현 역할(PILOT-028 패키지 임시 사본 + 외부 출력 루트) 전체 재실행 gate PASS, 사본 패키지·동결 입력 변경 0.
- 민감정보 스캔: `PASS_0_HITS`.

## 5. R2.6.1-MR-01~03 대응

| 요청 | 제출 산출물 |
|---|---|
| R2.6.1-MR-01 (보호 경로 우선순위) | `verify_r2_6_1_integrated.py`(`evaluate_output_root_policy`·`decide_output_policy_combination`·`validate_output_root`), `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json`, `04-VERIFIER-DIFF-R2-6-TO-R2-6-1.patch`, `evidence/r9-path-policy-priority-tests.json`(R9-CE-01~02), `evidence/r9-ce-01-04-state-evaluation.json` |
| R2.6.1-MR-02 (감사 개시 및 측정 단위) | `verify_r2_6_1_integrated.py`(`initialize_output_and_audit`·`record_audit_start_observation`·`create_default_output_root`·`classify_audit_writes`), `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json`, `evidence/r9-audit-start-default-output-test.json`(R9-CE-03), `evidence/r9-audit-stats-unit-test.json`(R9-CE-04), `evidence/output-isolation-audit.json`, `evidence/r9-ce-run.log` |
| R2.6.1-MR-03 (회귀 및 원본 보호) | `evidence/verification-result.json`(기존 83 + 신규 9), `evidence/verification-run.log`, `evidence/r8-ce-01-08-state-evaluation.json`(R8-CE-01~08 유지), `evidence/original-protection-audit.json`, `evidence/preservation-905-recheck.json`, `04-VERIFIER-DIFF-R2-6-TO-R2-6-1.patch`, `00-R2-6-1-CHANGELOG.md`, `SHA256SUMS.txt` |

## 6. 유지 사항과 남는 한계

- R2.6 소비 상태 결정표·공통 CP-01~05 접두 단일 실행·적용 뷰(PATCH-R2-4-01 누적 뷰)·열거 완전성·공통 실패 입력은 재설계·변경하지 않았다.
- 이 패키지는 합성 상태 계산·정적 검사기다. 실제 조직·자격·PRE-A·제품 663건 실행은 `NOT_RUN`/`BLOCKED`이며 실제 실행계층을 구현하지 않았다.
- 감사 스냅샷 이후의 6파일 기록은 감사 훅 관측 범위 밖으로 명시하며, 최종 파일 무결성은 프로세스 밖 `SHA256SUMS.txt` + `sha256sum -c`로 별도 확인한다.
- R2~R2.6 원본 폴더는 재게시하지 않았다. 이 패키지는 R2.6.1 신규 변경분과 그 직접 증거만 포함한다.
- 게시는 별도 절차다. 이 폴더는 게시용 매니페스트·검토요청서를 만들지 않았고 상위 체크섬도 새로 계산하지 않았다.
