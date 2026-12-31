# 02 — R1 → R2-A 변경 차이표 및 지적별 추적표

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2/R2-A` |
| 회신 대상 | Pilot-021 Round 2 `FAIL` (`d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb`, 146,725 B) |
| 정본 JSON | `contracts/c1-r2a-finding-closure-traceability.json`, `contracts/c1-r2a-single-execution-sequence.json` |
| 상태 | R2-A 설계 초안 — 승인 기록 아님. `approval_issued=false` · `PRE_A=NOT_RUN` · `REAL_663=NOT_RUN` · `EXECUTION=BLOCKED` · D-03 분리 |

## 1. 필수 산출물 10개 대응 (§21.2)

| # | 산출물 | 정본 artifact | 상태 |
|---:|---|---|---|
| 1 | 단일 2단계 실행 시퀀스 (C1R1-N07 선후관계 모순 완전 제거) | `contracts/c1-r2a-single-execution-sequence.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#1` | DELIVERED_DESIGN |
| 2 | 소비 자격·실행 자격·제품 시작 자격 분리 계약 | `contracts/c1-r2a-eligibility-separation-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#2` | DELIVERED_DESIGN |
| 3 | Phase별 검증 범위 매트릭스 (VM-1 vs VM-2 검증 가능/불가) | `contracts/c1-r2a-phase-verification-scope-matrix.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#3` | DELIVERED_DESIGN |
| 4 | A0/A1/A2/A3 구체적 의미 및 필수 시점 정의 (C1R1-N01) | `contracts/c1-r2a-anchor-cadence-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#4` | DELIVERED_DESIGN |
| 5 | 소비 요청 미확인 상태(in-doubt/unknown)의 영속 근거 및 복구 규칙 | `contracts/c1-r2a-in-doubt-request-and-recovery-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#5` | DELIVERED_DESIGN |
| 6 | 특정 실행 소유권(execution ownership lease/fence)과 자동 재시작 금지 계약 | `contracts/c1-r2a-execution-ownership-lease-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#6` | DELIVERED_DESIGN |
| 7 | 후보별 GO 선후관계 및 상위 상태 불변조건 (C1R1-N03) | `contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#7` | DELIVERED_DESIGN |
| 8 | 실행 중 승인 만료·철회 처리 규칙 | `contracts/c1-r2a-expiry-revocation-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#8` | DELIVERED_DESIGN |
| 9 | 원장 회귀(rollback/stale head) 및 부분 실행 소실 반례 시나리오 | `contracts/c1-r2a-counterexample-scenarios.json`, `01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#9` | DELIVERED_DESIGN |
| 10 | VM-2 실패 시 이미 소비된 승인 보존 규칙 (재사용 절대 금지) | `contracts/c1-r2a-failure-preservation-contract.json`, `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md#10` | DELIVERED_DESIGN |

## 2. 지적별 요구사항 → 산출물 추적

### C1R1-N01 (Critical) — A1 전후 최신성 및 실행 소유권 공백

- 종결 조건(Astra): 독립 미결 소비·시작 소유권·회귀 거부 계약
- 관련 반례: CE-01, CE-02, CE-03, CE-04, CE-05, CE-06, CE-07, CE-08, CE-11, CE-15, CE-16

| 요구 ID | 요구사항 | 충족 산출물 | 검사 ID | 상태 |
|---|---|---|---|---|
| N01-R1 | 소비 전 독립적인 미결 요청 식별 | contracts/c1-r2a-in-doubt-request-and-recovery-contract.json (CRR: requests/<approval_record_id>/<request_seq>.json, consumption-requests/v1); contracts/c1-r2a-single-execution-sequence.json S05 | P1-R7, P1-R9 | ADDRESSED_IN_R2A_DESIGN |
| N01-R2 | 소비 완료 또는 미확인 상태에서 동일 승인 자동 재소비 금지 | contracts/c1-r2a-in-doubt-request-and-recovery-contract.json derived_consumption_state + RG-01..RG-09; S06 on_failure | P1-R6, P1-R7, CR-IND-1, CR-IND-2, CR-IND-3 | ADDRESSED_IN_R2A_DESIGN |
| N01-R3 | A1에 실행 계획과 Phase-2 실행자 식별 계약 연결 | contracts/c1-r2a-anchor-cadence-contract.json A1(bound_execution_plan_sha256, bound_execution_id, bound_approval_record_id, bound_consumption_request_id, designated_phase2_executor_contract, ownership_epoch, ownership_policy) | P2-A1-R8, P2-A1-R9 | ADDRESSED_IN_R2A_DESIGN |
| N01-R4 | 기존 Phase-2 실행 여부가 미확인이라면 새로운 시작 금지 | contracts/c1-r2a-execution-ownership-lease-contract.json OL-04·OL-05·LS-03·LS-07 | LS-03, LS-07 | ADDRESSED_IN_R2A_DESIGN |
| N01-R5 | 과거 A0/A1과 현재 HEAD의 정합성만으로 재개 금지 | contracts/c1-r2a-execution-ownership-lease-contract.json OL-07; S08·S09 진입 조건(lease 확인) | LS-01, LS-02, LS-03, LS-04 | ADDRESSED_IN_R2A_DESIGN |
| N01-R6 | A2가 필수인 지점과 선택인 지점 명시 | contracts/c1-r2a-anchor-cadence-contract.json a2_mandatory_points / a2_optional_points | P2-A1-R10 | ADDRESSED_IN_R2A_DESIGN |
| N01-R7 | 독립 고정점에 의한 최신성 범위를 과장하지 않음 | contracts/c1-r2a-anchor-cadence-contract.json freshness_scope (guaranteed_detection / NOT_guaranteed); contracts/c1-r2a-in-doubt-request-and-recovery-contract.json independence_limit; contracts/c1-r2a-execution-ownership-lease-contract.json independence_limit | — | ADDRESSED_IN_R2A_DESIGN |
| N01-R8 | 세 사실(소비 요청 개시 / 소비 완료 / 실행 소유권 배정)의 독립 관리 | CRR·CRO (요청 개시·결과); C_consume + A1 (소비 완료); EOL lease (실행 소유권 배정) | P1-R7, P2-A1-R1, LS-01 | ADDRESSED_IN_R2A_DESIGN |
| N01-R9 | A1 이후 공백(반례 B)에 대한 독립 dispatch 요청의 동일 실행 소유권 연결 | contracts/c1-r2a-execution-ownership-lease-contract.json (EOL ownership/<execution_id>.json create-only CAS, owner_identity=(run_id,run_attempt), fence_epoch) | LS-01, LS-02, LS-03, LS-05 | ADDRESSED_IN_R2A_DESIGN |

### C1R1-N03 (High) — 상위 상태와 GO 불변조건 시점 충돌

- 종결 조건(Astra): 상태별 검사 순서·후속 후보 공통 조건
- 관련 반례: CE-09, CE-12, CE-13, CE-14

| 요구 ID | 요구사항 | 충족 산출물 | 검사 ID | 상태 |
|---|---|---|---|---|
| N03-R1 | 후보별 네 단계 분리 — Candidate Eligibility / Candidate Dispatch / Candidate Running / Candidate Completion (허용 상태·검증 분리) | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json candidate_stages | CHK-CG-01, CHK-CG-02, CHK-CG-03, CHK-CG-08 | ADDRESSED_IN_R2A_DESIGN |
| N03-R2 | 상위 실행 상태와 후보 하위 상태를 서로 다른 필드로 유지 | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json parent_states / candidate_substates / parent_state_invariants | CHK-CG-07 | ADDRESSED_IN_R2A_DESIGN |
| N03-R3 | 후속 후보에 대해서도 공통 GO 조건을 재사용하고 후보별 추가 조건만 더하는 구조 | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json common_go_conditions(CG-01..CG-10) / candidate_1_additional / candidate_k_gt_1_additional / INV-P7 | CHK-CG-01, CHK-CG-04, CHK-CG-06 | ADDRESSED_IN_R2A_DESIGN |
| N03-R4 | plan_state ∈ {AUTHORIZED, DISPATCH_MARKED}와 state_is_running의 동시 조건 충돌 해소 — 순차 검사 명시 | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json CANDIDATE_RUNNING.post_go_required_plan_state / INV-P6 / resolution_summary; contracts/c1-r2a-eligibility-separation-contract.json PRODUCT_START_ALLOWED.stage_order_note | CHK-CG-01, CHK-CG-03 | ADDRESSED_IN_R2A_DESIGN |
| N03-R5 | 후속 후보에도 승인 만료·철회·실행 소유권·보호 상태·자원 집행 상태·독립 앵커 및 원장 정합성·후보 자신의 PID/GO 표식 검사 재적용 | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json CG-02..CG-07, CG-08..CG-10; contracts/c1-r2a-expiry-revocation-contract.json T3 | CHK-EX-03, LS-02, CHK-CG-01, CHK-CG-06, CHK-CG-03 | ADDRESSED_IN_R2A_DESIGN |

### C1R1-N07 (Critical) — Phase-1 소비와 Phase-2 실제 VM 사전검증 모순

- 종결 조건(Astra): 단일 실행 시퀀스 및 자격 분리
- 관련 반례: CE-09, CE-10, CE-13

| 요구 ID | 요구사항 | 충족 산출물 | 검사 ID | 상태 |
|---|---|---|---|---|
| N07-R1 | 단일 2단계 실행 시퀀스 — 모든 문서·JSON·반례에서 동일한 순서 사용(선후관계 모순 제거) | contracts/c1-r2a-single-execution-sequence.json (sequence_id C1-R2A-SEQ-1, S01..S14); superseded_statements 14건; 00 문서 §1 | CHK-SEQ-01 | ADDRESSED_IN_R2A_DESIGN |
| N07-R2 | CONSUMPTION_ELIGIBLE / DISPATCH_ELIGIBLE / PRODUCT_START_ALLOWED 분리 | contracts/c1-r2a-eligibility-separation-contract.json | CHK-SEP-01, CHK-SEP-02 | ADDRESSED_IN_R2A_DESIGN |
| N07-R3 | Phase-2 실패 시 approval_consumed=true, product_started=false, automatic_retry=false, approval_reuse=false 및 종료 상태·HK 재승인 필요 여부 확정, 소비 영구 보존 | contracts/c1-r2a-failure-preservation-contract.json mandatory_invariants_after_vm2_failure / failure_cases F-01..F-10 | CHK-FP-01, CHK-FP-02 | ADDRESSED_IN_R2A_DESIGN |
| N07-R4 | Phase별 검증 범위(VM-1 vs VM-2 검증 가능/불가 구분) | contracts/c1-r2a-phase-verification-scope-matrix.json rows RV-01..RV-30 + phase1_only_checks P1-E1..E4 | P2-RV-01 | ADDRESSED_IN_R2A_DESIGN |
| N07-R5 | Round 1의 '소비 전 실제 실행 VM 재검증' 요구 변경 사실을 명시하고 HK 판단에 맡김 | contracts/c1-r2a-single-execution-sequence.json selected_option + supersedes; 00 문서 §1.3 | CHK-SEQ-01 | ADDRESSED_IN_R2A_DESIGN |

## 3. R1 문구 대체 목록 (원본 무수정)

| # | R1 파일 | 행 | R1 발췌 | R2-A 대체 | 대체 위치 |
|---:|---|---:|---|---|---|
| 1 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 24 | 실제 실행 VM에서 원장 소비 전 C1_EXECUTION_ENVIRONMENT_REVALIDATION 계층으로 PRE-A 환경 계약 30항목을 재검증한다(C1D-N08). | 실제 실행 VM 재검증(RV-30)은 S08(Phase-2, 소비·A1 이후·제품 시작 이전)에서 수행한다. | S08 |
| 2 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 52 | 실제 실행 VM 원장 소비 전 C1_EXECUTION_ENVIRONMENT_REVALIDATION 30항목 재검증 매트릭스 | 30항목 재검증 계층은 S08(Phase-2)로 이동한다. 항목 내용은 계승, 시점만 변경. | S08 |
| 3 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 271 | DISPATCH_ELIGIBLE = PRE_A_28_SATISFIED ∧ ... ∧ CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED ∧ PROTECTION_READY ∧ NETWORK_BOUNDARY_READY ∧ RESOURCE_ENFORCEMENT_READY ∧ ... | DISPATCH_ELIGIBLE(R1)은 CONSUMPTION_ELIGIBLE(S04, VM-1)과 DISPATCH_ELIGIBLE(S08, VM-2)로 분리한다. VM-2 측정 원소는 소비 전 자격에서 제거한다. | contracts/c1-r2a-eligibility-separation-contract.json |
| 4 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 320 | 원장 소비 직전에 실행 VM의 환경 계약을 재검증한다. | 소비 직전 재검증은 'Phase-1 자체 환경 계약(P1-E1)'으로 한정한다. 실행 VM 계약 재검증은 소비 후 S08. | S04, S08 |
| 5 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 171 | 후보 1: plan AUTHORIZED→DISPATCH_MARKED(소비·dispatch 영속), GO 8불변조건, 실행 소유권, HK 소비 후 앵커 A1 확인, 철회·만료 없음, 재검증 통과. | 후보별 4단계(Candidate Eligibility/Dispatch/Running/Completion)와 단계별 허용 상태·검사로 대체(§7 계약). | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json |
| 6 | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` | 579 | C1_EXECUTION_ENVIRONMENT_REVALIDATION 30항목 재검증 계층(소비 전) | 재검증 계층(소비 후·A1 후·제품 시작 전, Phase-2) | S08 |
| 7 | `downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-ledger-state-and-recovery-contract.json` | 102 | phase_1_consume_job: verify PRE-B + revalidation -> consume approval (expectedHeadOid CAS) -> write consumption receipt -> exit; no product started | phase_1_consume_job은 Phase-1 자체 환경 계약(P1-E1)만 검증한다. 실행 VM 재검증은 phase_2로 이동. | S04-S06, S08 |
| 8 | `downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-ledger-state-and-recovery-contract.json` | 96 | anchor_cadence A0/A1/A2/A3 (A2: HK may anchor; required at final acceptance) | R2-A §4 앵커 계약: A2 필수/선택 시점 명시(§4 표). | contracts/c1-r2a-anchor-cadence-contract.json |
| 9 | `downloads/iaas-c1-remediation-design-r1-20261231/02-HK-DECISION-GATE-R1.md` | 169 | DG-6 실제 실행 VM에서 소비 전 재검증 계층으로 환경 계약 재확인(§3.2) | DG-6 실제 실행 VM(VM-2)에서 소비·A1 이후 재검증(§3 매트릭스, S08). | S08 |
| 10 | `downloads/iaas-c1-remediation-design-r1-20261231/01-PRE-A-28-CHECKLIST-R1.md` | 16 | 실제 실행 VM에서 원장 소비 전 C1_EXECUTION_ENVIRONMENT_REVALIDATION 계층으로 환경 계약을 재검증한다 | R2-A S08로 시점 변경(소비 후). | S08 |
| 11 | `downloads/iaas-c1-remediation-design-r1-20261231/01-PRE-A-28-CHECKLIST-R1.md` | 377 | 원장 소비 전에 재검증한다(C1D-N08). | R2-A S08로 시점 변경(소비 후). | S08 |
| 12 | `downloads/iaas-c1-remediation-design-r1-20261231/01-PRE-A-28-CHECKLIST-R1.md` | 380 | 불일치 시: 원장 소비 전 차단(exit 78) | 불일치 시: 이미 소비된 승인을 보존한 채 제품 시작만 차단(§10, S08 on_failure). | S08, contracts/c1-r2a-failure-preservation-contract.json |
| 13 | `downloads/iaas-c1-remediation-design-r1-20261231/evidence/c1-execution-environment-revalidation-matrix.json` | 6 | position: actual execution VM creation -> [this layer] -> PRE-B -> ledger approval consumption -> DURABLE GO -> product candidate | position: ledger approval consumption (VM-1) -> A1 (HK) -> actual execution VM creation (VM-2) -> [this layer: RV-30 revalidation] -> A1/eligibility recheck -> ownership lease -> DURABLE GO -> product candidates | S08 |
| 14 | `downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-four-candidate-execution-plan-contract.json` | 116 | candidate_go_conditions.candidate_1: plan state AUTHORIZED/DISPATCH_MARKED with approval consumed durably; GO invariants verified; ... | 후보별 4단계 계약(공통 GO 조건 + 후보별 추가 조건, 단계별 허용 상위 상태)으로 대체. | contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json |

## 4. 변경하지 않은 것

- R1 기준선 디렉터리 전체(무수정, `sha256sum -c` 재검증 OK) · Pilot-021 원본 · 905 보존 엔트리 · 외부 저장소·자격·Actions·커밋 변경 0회.
- 12상태·22전이·122금지, 후보 4종 순서·기대 건수(296/128/130/109=663)·STOP_ON_FIRST_FAILURE, RV-30 항목 내용, PRE-A 28 ID·집계(4/24/0).
- 모든 미승인 경계: `approval_issued=false`, `HK_D7_ISSUANCE_AUTHORIZED=false`, `REAL_663_EXECUTION_AUTHORIZED=false`, `PRE_A=NOT_RUN`, `REAL_663=NOT_RUN`, `D03_ISOLATED=true`/`D03_MIXED=false`.
