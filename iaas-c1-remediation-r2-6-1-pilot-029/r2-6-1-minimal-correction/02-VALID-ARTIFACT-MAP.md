# 02-VALID-ARTIFACT-MAP — R2.6.1 유효 산출물 대응표

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1`
- Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-028` / Round 9
- 부모: `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` / R2.6 (동결, 원본 무수정)

## 1. 유효 검사기·계약·fixture sha256 핀

| 산출물 | sha256 | bytes |
|---|---|---:|
| `verify_r2_6_1_integrated.py` | `5c259e5529af7fc3005b893fd2ca1f4f1cd7e9dc7ffd10edffa27440293966f3` | 399752 |
| `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json` | `d44fcc5d1b0b51c0b3a8ab139a7ee16c7e414990025e34403349d2f567e79f33` | 7982 |
| `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json` | `0429dc8781b352c1cf55430218cb084c28c60884e72d28a548415059d3b3d416` | 7513 |
| `fixtures/fixture-r9-ce-inputs-r2-6-1.json` | `41bb71992fa1649a5ae4d0e939f1851267a0f6704bea2b7b67f53966c3243c15` | 6154 |
| `contracts/c1-r2-6-1-contract-index.json` | `2874ac44ca106c71665b5327fb9db92069f971f24802b422fc8e7ba2a4421fed` | 842 |

## 2. 지적 → 계약 → 검사 ID → 증거

| 지적 | 계약 | 검사 ID | 증거 (output root) |
|---|---|---|---|
| `C1R26-N01` | `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json` | N-01, N-02, N-05, Q-01, L-03, M-01, M-02, M-03, A-13, H-06 | `r9-path-policy-priority-tests.json`, `r9-ce-01-04-state-evaluation.json`, `r9-ce-run.log`, `output-root-rejection-tests.json`, `path-policy-protection-tests.json` |
| `C1R26-N02` | `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json` | N-03, N-05, Q-02, L-01, P-02, A-13 | `r9-audit-start-default-output-test.json`, `r9-ce-01-04-state-evaluation.json`, `r9-ce-run.log`, `output-isolation-audit.json` |
| `C1R26-N03` | `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json` | N-04, N-05, Q-03, L-01, A-13 | `r9-audit-stats-unit-test.json`, `r9-ce-01-04-state-evaluation.json`, `r9-ce-run.log`, `output-isolation-audit.json` |
| `C1R25-N01` (연결 PARTIAL) | `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json` | N-01, N-02, N-05, Q-01 | `r9-path-policy-priority-tests.json`, `r9-ce-01-04-state-evaluation.json`, `r9-ce-run.log`, `path-policy-protection-tests.json` |
| `C1R25-N02` (연결 PARTIAL) | `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json` | N-03, N-04, N-05, Q-02, Q-03 | `r9-audit-start-default-output-test.json`, `r9-audit-stats-unit-test.json`, `r9-ce-01-04-state-evaluation.json`, `output-isolation-audit.json` |
| `C1R24-N02` (연결 PARTIAL) | 두 amendment 계약 | N-01, N-03, L-01, L-02, A-13, H-06 | `output-isolation-audit.json`, `original-protection-audit.json`, `r9-path-policy-priority-tests.json`, `r9-audit-start-default-output-test.json` |

## 3. R2.6.1-MR 대응(Round 9 §19 additional_material_requests)

| 요청 | 제출 산출물 |
|---|---|
| R2.6.1-MR-01 (보호 경로 우선순위) | `verify_r2_6_1_integrated.py`(`evaluate_output_root_policy`·`decide_output_policy_combination`·`validate_output_root`), `contracts/c1-r2-6-1-output-temp-path-protection-amendment.json`, `04-VERIFIER-DIFF-R2-6-TO-R2-6-1.patch`, `evidence/r9-path-policy-priority-tests.json`, `evidence/r9-ce-01-04-state-evaluation.json` |
| R2.6.1-MR-02 (감사 개시 및 측정 단위) | `verify_r2_6_1_integrated.py`(`initialize_output_and_audit`·`record_audit_start_observation`·`create_default_output_root`·`classify_audit_writes`), `contracts/c1-r2-6-1-audit-attribution-lifecycle-amendment.json`, `evidence/r9-audit-start-default-output-test.json`, `evidence/r9-audit-stats-unit-test.json`, `evidence/output-isolation-audit.json`, `evidence/r9-ce-run.log` |
| R2.6.1-MR-03 (회귀 및 원본 보호) | `evidence/verification-result.json`(기존 83검사 + 신규 9검사 전건), `evidence/verification-run.log`, `evidence/r8-ce-01-08-state-evaluation.json`, `evidence/original-protection-audit.json`, `evidence/preservation-905-recheck.json`, `04-VERIFIER-DIFF-R2-6-TO-R2-6-1.patch`, `00-R2-6-1-CHANGELOG.md`, `SHA256SUMS.txt` |

## 4. 동결 입력 핀(무변경 참조)

| 입력 | 파일 수 | 핀 |
|---|---:|---|
| R2 원본 3폴더 | 78 | A-01 재해시 일치 |
| R2.1 | 31 | A-07 / H-06 |
| R2.2 | 32 | `SHA256SUMS.txt` 30/30 OK (A-09) |
| R2.3 | 30 | `SHA256SUMS.txt` 28/28 OK (A-08) |
| R2.4 | 29 | `SHA256SUMS.txt` 27/27 OK, 검사기 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` (A-11) |
| R2.5 | 38 | `SHA256SUMS.txt` 36/36 OK, 검사기 `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0` (A-12) |
| 부모 R2.6 | 43 | `SHA256SUMS.txt` 41/41 OK, 검사기 `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00`, 계약 `957e494b…`·`4caa3cd5…`, 변경 정본 `8d2095c9…` (A-13). 원본 폴더 직접 재실행 금지 |

보존 905엔트리 / 44,750,230 B: 변경 0 · 누락 0 · 추가 0(관리 루트 39개 열거 전부 완전, `added_status=MEASURED`).

## 5. 재현

```
python3 verify_r2_6_1_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트> [--temp-base <임시 기준 경로>]
```

`--output-root`가 동결 입력 8루트·부모 R2.6과 같거나 내부·상위이거나 패키지 비-증거 경로이면 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)로 거부한다. TEMP_BASE가 보호 영역과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0` exit 2로 거부한다. 이 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다. 테스트 전용 인자 `--synthetic-protected-root`(합성 보호 루트), `--audit-start-probe`(R9-CE-03 개시 순서 탐사)는 실제 동결 원본에 쓰지 않는다.
