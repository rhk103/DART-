# 02 — R2.4 유효 산출물 대응표 (VALID-ARTIFACT-MAP)

| 항목 | 값 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.4` |
| 유효 검사기 | `verify_r2_4_integrated.py` · sha256 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` · 156,811 B |
| 계약 세트 | R2.4 계약 3종(R2.3 계약의 해당 절 supersede) + R2.3 계약 4종(계승) + R2.2/R2.1 계약(읽기 전용) |
| 패치 | `PATCH-R2-4-01`(R2.3 `PATCH-R2-3-01` 뷰 위 누적) |
| 번들 기준 커밋(부모) | `Pilot-025` `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` — 재게시 안 함 |

## 1. R2.4 산출물 sha256 핀

| 경로 | sha256 | B |
|---|---|---:|
| `verify_r2_4_integrated.py` | `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` | 156,811 |
| `contracts/c1-r2-4-strict-eligibility-atom-contract.json` | `7cc578efb379d9bd97eeb2a4c36ebcedb0e3c7989ac9bfa7828e63e8560c6f8b` | 10,562 |
| `contracts/c1-r2-4-common-transition-request-binding-contract.json` | `d61a1e5c45eb389bc8fdd55fe26fe112eac794e29a7ac8c78ad845f67ff9825f` | 17,052 |
| `contracts/c1-r2-4-consumption-state-common-v1-contract.json` | `75ff13b7267aeb0fca25b4eb9bf4a11e8542bbe28917e63d1f71cbe636d0b06d` | 9,184 |
| `contracts/c1-r2-4-contract-index.json` | `ae7aff944ff619c68fd221648e84be11ea7bd0110e2f786494485b5ba2935071` | 4,312 |
| `patches/PATCH-R2-4-01.json` | `384541f332df83142775fd01c6ea0f61c7f02c998e34528148d957b646c1f0f8` | 3,502 |
| `fixtures/fixture-connected-normal-path-r2-4.json` | `4089b712f50638d81695b311d9c6134765ba22c945a9482619e9483899ae563a` | 7,872 |
| `fixtures/fixture-r6-ce-inputs.json` | `274d4474755c259addcad5e55379f4255e037732e857f2284f555e566497961a` | 9,821 |

## 2. 유효 규범·입력·fixture 대응

| 영역 | 유효 정본(R2.4) | 대체·계승 관계 | 유효 fixture·입력 | 검사기 진입점 |
|---|---|---|---|---|
| N01 자격 원소 자료형 | `contracts/c1-r2-4-strict-eligibility-atom-contract.json` | R2.3 state-input 계약 FD-05 확장, connected-path 계약 `dispatch_eligibility_evaluation` 대체 | `fixtures/fixture-r6-ce-inputs.json#R6-CE-01,05`, `fixtures/fixture-connected-normal-path-r2-4.json` | `classify_atom_status`, `evaluate_dispatch_eligibility_r2_4`, `evaluate_consumption_eligibility_r2_4` |
| N02 공통 전이 | `contracts/c1-r2-4-common-transition-request-binding-contract.json` | R2.3 connected-path 계약 `connected_path_steps` CP-01/02 on_pass 대체, CP-03~10 계승·보강 | `fixtures/fixture-connected-normal-path-r2-4.json`, `evidence/failure-branch-evaluation-r2-4.json` | `run_connected_prefix_cp01_cp05`, `run_connected_normal_path_r2_4`, `run_connected_failure_branch` |
| N03 요청 신원·CP-02 추적 | `contracts/c1-r2-4-common-transition-request-binding-contract.json` | R2.3 connected-path 계약 `context_binding_rule_ko` 보강 | `fixtures/fixture-connected-normal-path-r2-4.json`, `evidence/connected-path-transition-log-r2-4.json` | `verify_request_identity_chain`, `cp02_evidence_complete` |
| N04 소비 상태 | `contracts/c1-r2-4-consumption-state-common-v1-contract.json` | R2.3 connected-path 계약 `consumption_state_model` 대체 | `fixtures/fixture-r6-ce-inputs.json#R6-CE-04,08` | `compute_predicates_r2_4`, `derive_consumption_state_r2_4` |
| 적용 뷰 | `patches/PATCH-R2-4-01.json` | R2.3 `PATCH-R2-3-01` 뷰(sha256 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed`, 25,157 B) 위 누적 → sha256 `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` 26,595 B | 적용 뷰 `DISPATCH_ELIGIBLE.all_of` 17원소 · `CONSUMPTION_ELIGIBLE.all_of` 20원소 | `load_context`/PATCH 적용(A-10) |
| 입력 스키마·DER 규칙(계승) | `downloads/iaas-c1-r2-3-state-evidence-correction-20261231/contracts/c1-r2-3-state-input-completeness-contract.json` (읽기 전용) | R2.4 변경 없음 | R2.3 fixtures/inputs (읽기 전용) | `evaluate_entry_state_r2_4`(R2.3 규칙 엔진 + R2.4 소비 상태) |
| ES04 상태 모델(계승) | `downloads/iaas-c1-r2-3-state-evidence-correction-20261231/contracts/c1-r2-3-es04-verification-state-contract.json` (읽기 전용) | R2.4 변경 없음 | `fixtures/fixture-connected-normal-path-r2-4.json#es04_all_pass` | `evaluate_consumption_eligibility_r2_4` |
| 앵커·재열람(계승) | `downloads/iaas-c1-r2-3-state-evidence-correction-20261231/contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` (읽기 전용) | R2.4 변경 없음 | R2.3 fixtures (읽기 전용) | R4-CE-03·04·11·12 재평가(G-01) |

## 3. 읽기 전용 기준선(핀)

| 산출물 | 파일 수 | 체크섬 | 커밋 |
|---|---:|---|---|
| R2 원본 | 78 | 자체 `SHA256SUMS` 3종 전수 OK | `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` |
| R2.1 | 31 | `SHA256SUMS` 29/29 OK | `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` |
| R2.2 | 32 | `SHA256SUMS` 30/30 OK | `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` |
| R2.3 | 30 | `SHA256SUMS` 28/28 OK | `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` |
| 보존 기준선 | 905엔트리 | 44,750,230 B · 0/0/0 | — |

## 4. R2.4-MR-01~04 대응 자료

| 요청 | 대응 산출물 |
|---|---|
| R2.4-MR-01 자격식 입력 자료형 강제 | `contracts/c1-r2-4-strict-eligibility-atom-contract.json`, `fixtures/fixture-r6-ce-inputs.json`, `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-01,05` |
| R2.4-MR-02 공통 상태 전이·실패 분기 | `contracts/c1-r2-4-common-transition-request-binding-contract.json`, `verify_r2_4_integrated.py`, `evidence/failure-branch-evaluation-r2-4.json`, `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-02,06` |
| R2.4-MR-03 요청·증거 결합 | `contracts/c1-r2-4-common-transition-request-binding-contract.json`, `fixtures/fixture-connected-normal-path-r2-4.json`, `evidence/connected-path-transition-log-r2-4.json`, `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-03,07` |
| R2.4-MR-04 소비 상태·회귀·원본 보호 | `contracts/c1-r2-4-consumption-state-common-v1-contract.json`, `evidence/r6-ce-01-08-state-evaluation.json#R6-CE-04,08`, `evidence/r2-3-regression-run.json`, `evidence/r2-2-regression-run.json`, `evidence/r2-1-regression-run.json`, `evidence/r4-ce-01-12-state-evaluation-r2-4.json`, `evidence/r5-ce-01-10-state-evaluation-r2-4.json`, `evidence/entry-state-truth-table-r2-4.json`, `evidence/preservation-905-recheck.json`, `evidence/parent-cache-contact-and-output-path.json`, `SHA256SUMS.txt` |

## 5. 재실행 방법

```bash
cd downloads/iaas-c1-r2-4-state-binding-correction-20261231
# 1) 독립 재현(별도 출력 경로): 기존 결과·체크섬을 건드리지 않는다
python3 verify_r2_4_integrated.py --out /tmp/r24-result.json
# 2) 기본 출력으로 재생성(패키지 작성용)
python3 verify_r2_4_integrated.py
# 3) 체크섬 확인
sha256sum -c SHA256SUMS.txt
```

- 검사기는 `sys.dont_write_bytecode = True`로 시작하고 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본에 복사한 뒤에만 읽는다. 부모 경로(R2/R2.1/R2.2/R2.3)에는 어떤 파일도 쓰지 않는다.
- 기본 출력 경로 재실행은 `evidence/*`의 체크섬을 바꾸므로 독립 재현에는 반드시 `--out`을 지정한다.
