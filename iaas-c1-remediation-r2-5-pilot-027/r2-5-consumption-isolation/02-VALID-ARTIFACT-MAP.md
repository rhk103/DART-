# 02-VALID-ARTIFACT-MAP — R2.5 유효 산출물 대응표

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.5`
- Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` / Round 7

## 1. 유효 검사기·계약·fixture sha256 핀

| 산출물 | sha256 | bytes |
|---|---|---:|
| `verify_r2_5_integrated.py` | `6d5f190bb16b565cad8f69c2095c395801a6a224129c5feb87b8cbbc6c37c4a0` | 248346 |
| `contracts/c1-r2-5-post-consumption-failure-contract.json` | `9109a53256a4b424bc0facbda4f9745a6aad1dba900f53128ee3407dd7d38d05` | 10620 |
| `contracts/c1-r2-5-output-path-isolation-contract.json` | `0ab57de0fb970a176319cb2e56a98e8b908e63ac2cb987f02abf07106e703caf` | 6578 |
| `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` | `344dbd44b1a28fa2094e845ec937094d24766dd664dbde90b64b5257113166e3` | 4695 |
| `contracts/c1-r2-5-preservation-management-scope-contract.json` | `c05fe5a36640bdf09ad5e57f9cea9a80e6c98a16bc10b60becc12e02d8acf1e1` | 4530 |
| `fixtures/fixture-r7-ce-inputs-r2-5.json` | `f1e231b2185afce33957c2f69d0cb4207c2c7cfbb226c06da1f3f558e3fa6c93` | 4440 |
| `contracts/c1-r2-5-contract-index.json` | `e2fd06308d836073c28777256ff7761414e6def66b348b01abd76006212fc28b` | 1069 |

## 2. 지적 → 산출물 → 검사 ID → 증거

| 지적 | 계약 | 검사 ID | 증거 (output root) |
|---|---|---|---|
| `C1R24-N01` | `contracts/c1-r2-5-post-consumption-failure-contract.json` | C-01, C-03, C-04, K-01, K-07, K-08, L-04 | `r7-ce-01-07-state-evaluation.json`, `post-consumption-boundary-evaluation-r2-5.json`, `failure-branch-evaluation-r2-5.json`, `r7-ce-run.log` |
| `C1R24-N02` | `contracts/c1-r2-5-output-path-isolation-contract.json` | L-01, L-02, L-03, L-04, K-02, K-06, K-08, A-11, H-06 | `output-isolation-audit.json`, `original-protection-audit.json`, `output-root-rejection-tests.json`, `output-isolation-reproduction-probe.json`, `parent-cache-contact-and-output-path.json` |
| `C1R24-N03` | `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` | C-03, C-04, C-07, K-04, K-08, L-04 | `branch-parity-evaluation-r2-5.json`, `failure-branch-evaluation-r2-5.json`, `connected-path-transition-log-r2-5.json`, `r6-ce-01-08-state-evaluation.json` |
| `C1R24-N04` | `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json` | J-01, J-02, K-05, K-08, F-01, L-04 | `r6-ce-01-08-state-evaluation.json`, `negative-control-evaluation-r2-5.json`, `r7-ce-01-07-state-evaluation.json` |
| `C1R24-N05` | `contracts/c1-r2-5-preservation-management-scope-contract.json` | A-03, K-03, K-08, H-06 | `preservation-905-recheck.json`, `preservation-scope-synthetic-test.json` |

## 3. R2.5-MR 대응(Round 7 §22 additional_material_requests)

| 요청 | 제출 산출물 |
|---|---|
| R2.5-MR-01 | `contracts/c1-r2-5-post-consumption-failure-contract.json`, `fixtures/fixture-r7-ce-inputs-r2-5.json`, `evidence/post-consumption-boundary-evaluation-r2-5.json`, `evidence/failure-branch-evaluation-r2-5.json`, `evidence/connected-path-transition-log-r2-5.json` |
| R2.5-MR-02 | `verify_r2_5_integrated.py`, `contracts/c1-r2-5-output-path-isolation-contract.json`, `evidence/output-isolation-audit.json`, `evidence/original-protection-audit.json`, `evidence/output-root-rejection-tests.json`, `evidence/output-isolation-reproduction-probe.json`, `evidence/parent-cache-contact-and-output-path.json` |
| R2.5-MR-03 | `verify_r2_5_integrated.py`, `contracts/c1-r2-5-branch-parity-and-negative-control-contract.json`, `evidence/branch-parity-evaluation-r2-5.json`, `evidence/negative-control-evaluation-r2-5.json`, `evidence/r6-ce-01-08-state-evaluation.json`, `evidence/r7-ce-01-07-state-evaluation.json` |
| R2.5-MR-04 | `contracts/c1-r2-5-preservation-management-scope-contract.json`, `evidence/preservation-905-recheck.json`, `evidence/preservation-scope-synthetic-test.json`, `evidence/r2-1-regression-run.json`, `evidence/r2-2-regression-run.json`, `evidence/r2-3-regression-run.json`, `evidence/verification-result.json`, `SHA256SUMS.txt` |

## 4. 동결 입력 핀(무변경 참조)

| 입력 | 파일 수 | 핀 |
|---|---:|---|
| R2 원본 3폴더 | 78 | `evidence/r2-originals-baseline.json` 재해시 일치(A-01) |
| R2.1 | 31 | A-07 / H-06 |
| R2.2 | 32 | `SHA256SUMS.txt` 30/30 OK(A-09) |
| R2.3 | 30 | `SHA256SUMS.txt` 28/28 OK(A-08) |
| R2.4 | 29 | `SHA256SUMS.txt` 27/27 OK, 검사기 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca`(A-11) |

## 5. 재현

```
python3 verify_r2_5_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트>
```

`--output-root`가 동결 입력과 같거나 내부·상위이면 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)로 거부한다. 이 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했다.
