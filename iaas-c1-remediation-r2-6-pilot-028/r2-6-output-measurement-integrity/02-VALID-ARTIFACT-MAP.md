# 02-VALID-ARTIFACT-MAP — R2.6 유효 산출물 대응표

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6`
- Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` / Round 8

## 1. 유효 검사기·계약·fixture sha256 핀

| 산출물 | sha256 | bytes |
|---|---|---:|
| `verify_r2_6_integrated.py` | `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00` | 346528 |
| `contracts/c1-r2-6-output-temp-path-protection-contract.json` | `957e494bf59785378cb6a3273ebe9d62e52106fd947494f1e4c3d17ee0519a2e` | 6460 |
| `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | `4caa3cd5bf98904392688b5b84b1c408c58d1842f11ecae6e08572822640382d` | 6206 |
| `contracts/c1-r2-6-enumeration-completeness-contract.json` | `6231e3f067ad0e1d992186d277a66ed792ff7177d01bf9f23093f82349900947` | 5528 |
| `contracts/c1-r2-6-common-failure-input-contract.json` | `8e3d5bb098c7c4e44a5881c7640203005204603bb294c8399efd69e30017f330` | 7507 |
| `fixtures/fixture-r8-ce-inputs-r2-6.json` | `8ee8d90a8670654704c97245881d4df9d4b7d6d7ce3033e15c8afdc999d5fccc` | 8353 |
| `contracts/c1-r2-6-contract-index.json` | `0ec65cef8b05620f304f1b980339993dae78006c66759700afe2865b11caaa8e` | 1180 |

## 2. 지적 → 계약 → 검사 ID → 증거

| 지적 | 계약 | 검사 ID | 증거 (output root) |
|---|---|---|---|
| `C1R25-N01` | `contracts/c1-r2-6-output-temp-path-protection-contract.json` | M-01, M-02, M-03, P-01, L-03, A-12, H-06 | `path-policy-protection-tests.json`, `r8-ce-01-08-state-evaluation.json`, `r8-ce-run.log`, `output-root-rejection-tests.json`, `output-isolation-audit.json` |
| `C1R25-N02` | `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | M-04, M-05, M-09, L-01, L-02, P-02 | `audit-attribution-evaluation.json`, `output-isolation-audit.json`, `r8-ce-01-08-state-evaluation.json`, `original-protection-audit.json` |
| `C1R25-N03` | `contracts/c1-r2-6-enumeration-completeness-contract.json` | M-06, M-09, A-03, P-03, L-02 | `enumeration-completeness-evaluation.json`, `preservation-905-recheck.json`, `r8-ce-01-08-state-evaluation.json`, `preservation-scope-synthetic-test.json` |
| `C1R25-N04` | `contracts/c1-r2-6-common-failure-input-contract.json` | M-07, M-08, M-09, P-04, F-01, K-05, J-01, J-02 | `r8-ce-01-08-state-evaluation.json`, `r8-ce-run.log`, `r6-ce-01-08-state-evaluation.json`, `r7-ce-01-07-state-evaluation.json`, `negative-control-evaluation-r2-6.json` |
| `C1R24-N02` | `contracts/c1-r2-6-output-temp-path-protection-contract.json` · `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | M-01, M-02, M-03, M-04, M-05, L-01, L-02, L-03, K-02, K-06, A-12, H-06 | `output-isolation-audit.json`, `original-protection-audit.json`, `path-policy-protection-tests.json`, `audit-attribution-evaluation.json`, `output-root-rejection-tests.json`, `output-isolation-reproduction-probe.json` |
| `C1R24-N04` | `contracts/c1-r2-6-common-failure-input-contract.json` | M-07, M-08, K-05, F-01, J-01, J-02, P-04 | `r8-ce-01-08-state-evaluation.json`, `r6-ce-01-08-state-evaluation.json`, `r7-ce-01-07-state-evaluation.json`, `negative-control-evaluation-r2-6.json` |
| `C1R24-N05` | `contracts/c1-r2-6-enumeration-completeness-contract.json` | M-06, A-03, P-03, L-02 | `preservation-905-recheck.json`, `enumeration-completeness-evaluation.json`, `preservation-scope-synthetic-test.json` |

## 3. R2.6-MR 대응(Round 8 §20 additional_material_requests)

| 요청 | 제출 산출물 |
|---|---|
| R2.6-MR-01 | `contracts/c1-r2-6-output-temp-path-protection-contract.json`, `verify_r2_6_integrated.py`, `evidence/path-policy-protection-tests.json`, `evidence/r8-ce-01-08-state-evaluation.json` |
| R2.6-MR-02 | `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json`, `verify_r2_6_integrated.py`, `evidence/audit-attribution-evaluation.json`, `evidence/output-isolation-audit.json`, `evidence/r8-ce-run.log` |
| R2.6-MR-03 | `contracts/c1-r2-6-enumeration-completeness-contract.json`, `verify_r2_6_integrated.py`, `evidence/enumeration-completeness-evaluation.json`, `evidence/preservation-905-recheck.json` |
| R2.6-MR-04 | `contracts/c1-r2-6-common-failure-input-contract.json`, `fixtures/fixture-r8-ce-inputs-r2-6.json`, `evidence/r6-ce-01-08-state-evaluation.json`, `evidence/r7-ce-01-07-state-evaluation.json`, `evidence/r8-ce-01-08-state-evaluation.json`, `evidence/r2-1-regression-run.json`, `evidence/r2-2-regression-run.json`, `evidence/r2-3-regression-run.json`, `00-R2-6-CHANGELOG.md`, `SHA256SUMS.txt` |

## 4. 동결 입력 핀(무변경 참조, 8루트)

| 입력 | 파일 수 | 핀 |
|---|---:|---|
| R2 원본 3폴더 | 78 | A-01 재해시 일치 |
| R2.1 | 31 | A-07 / H-06 |
| R2.2 | 32 | `SHA256SUMS.txt` 30/30 OK (A-09) |
| R2.3 | 30 | `SHA256SUMS.txt` 28/28 OK (A-08) |
| R2.4 | 29 | `SHA256SUMS.txt` 27/27 OK, 검사기 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` (A-11) |
| R2.5 | 38 | `SHA256SUMS.txt` 36/36 OK, 검사기 `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0` (A-12) |

## 5. 재현

```
python3 verify_r2_6_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트> [--temp-base <임시 기준 경로>]
```

`--output-root`가 동결 입력 8루트와 같거나 내부·상위이거나 패키지 비-증거 경로이면 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)로 거부한다. TEMP_BASE가 보호 영역과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0` exit 2로 거부한다. 이 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다.
