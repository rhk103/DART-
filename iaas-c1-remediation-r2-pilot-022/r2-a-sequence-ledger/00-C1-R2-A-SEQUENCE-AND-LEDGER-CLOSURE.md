# 00 — IAAS C1 R2-A 통합 설계: 실행 순서 및 독립 원장 종결

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2/R2-A` (R2-A 실행 순서 및 독립 원장 종결) |
| 대상 지적 | **C1R1-N01 (Critical)**, **C1R1-N03 (High)**, **C1R1-N07 (Critical)** |
| 근거 원문 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2/reply-raw.txt` (Handover v14.12, 146,725 B, sha256 `d5b11459…`) §4.2, §4.4, §6, §17.7, §21.2 |
| 이전 기준선 | `downloads/iaas-c1-remediation-design-r1-20261231/` (읽기 전용, 무수정) |
| 문서 성격 | R2-A 설계 초안 — HK·Astra 검토용. 승인 기록 아님 |
| 상태 | `approval_issued=false` · `PRE_A=NOT_RUN` · `HK_D7=NOT_ISSUED` · `REAL_663=NOT_RUN` · `EXECUTION=BLOCKED` · `C1_IMPLEMENTATION=NOT_IMPLEMENTED` · `D03_ISOLATED=true`/`D03_MIXED=false` |

> **이 문서가 닫는 것**: ① Phase-1 소비와 Phase-2 실제 실행 VM 사전검증의 선후관계 모순(C1R1-N07), ② A1 전후 최신성·실행 소유권 공백(C1R1-N01), ③ 상위 실행 상태와 후보별 GO 불변조건의 시점 충돌(C1R1-N03).
> **이 문서가 하지 않는 것**: 구현·실측·승인·자격 발급·저장소 생성·PRE-A 실행·663건 실행. R2-B(권한·승인 바인딩)·R2-C(입력 manifest·PRE-A 안전 경로)와 중복하지 않는다.

계약 원문(SSOT):

- `contracts/c1-r2a-single-execution-sequence.json` — 단일 2단계 실행 시퀀스
- `contracts/c1-r2a-eligibility-separation-contract.json` — 소비/실행/제품 시작 자격 분리
- `contracts/c1-r2a-phase-verification-scope-matrix.json` — Phase별 검증 범위
- `contracts/c1-r2a-anchor-cadence-contract.json` — A0/A1/A2/A3
- `contracts/c1-r2a-in-doubt-request-and-recovery-contract.json` — CRR/CRO·in-doubt·복구
- `contracts/c1-r2a-execution-ownership-lease-contract.json` — 실행 소유권 lease/fence
- `contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json` — 후보 4단계 GO·상위 불변조건
- `contracts/c1-r2a-expiry-revocation-contract.json` — 만료·철회 처리
- `contracts/c1-r2a-failure-preservation-contract.json` — VM-2 실패 소비 보존
- `contracts/c1-r2a-counterexample-scenarios.json` — 회귀·부분 소실 반례 17건
- `contracts/c1-r2a-finding-closure-traceability.json` — 지적별 요구사항 추적표

---

## 1. 단일 2단계 실행 시퀀스 (`C1-R2A-SEQ-1`)

**채택안**: Astra §6.3 **방안 A** — 현재 2단계 구조 유지 + 소비 자격·실행 자격·제품 시작 자격 분리.
**한 줄 요약**: `Phase-1(VM-1): 소비 자격 → CRR → 1회 소비 → CRO` → `HK: A1` → `Phase-2(VM-2): RV-30 재검증 → A1·바인딩·실행자·최신성 확인 → EOL lease → DURABLE GO 기록 → 후보 4종 순차(4단계) → 수락 행 전 A2 → 최종 수락 행 → A3`.

### 1.1 정본 시퀀스 (S01~S14)

| stage | 단계 | 실행 주체 | VM | 승인 소비 상태 | 제품 실행 상태 | 독립 고정점/영속 기록 | 실패 시 처리 |
|---|---|---|---|---|---|---:|---|
| S01 | DG-4 APPLY — 원장 genesis + A0 | HK | 없음 | NOT_REQUESTED | NOT_EXECUTED | A0 | 원장 미초기화, 차단 |
| S02 | PRE-A (DG-5) 측정 + 독립 검증 | 측정 job + 독립 검증자 | 측정 VM | NOT_REQUESTED | NOT_EXECUTED | PRE-A 원자료·검증 레코드 | PRE_A_SATISFIED=0, 차단 |
| S03 | HK-D7 승인 발급 | HK | 없음 | NOT_REQUESTED | NOT_EXECUTED | 승인 원본(iaas-approvals) | NOT_ISSUED |
| S04 | Phase-1 소비 자격 `CONSUMPTION_ELIGIBLE` | Phase-1 supervisor | VM-1 | NOT_REQUESTED | NOT_EXECUTED | 읽기 전용 | exit 78, 소비 0, CRR 미기록 |
| S05 | 소비 요청 예약 **CRR** 기록 | Phase-1 | VM-1 | REQUEST_ONLY_NOT_CONSUMED | NOT_EXECUTED | CRR (consumption-requests/v1) | 소비 시도 0, 자동 재시도 0 |
| S06 | 승인 소비 단일 CAS 커밋 + **CRO** | Phase-1 | VM-1 | CONSUMPTION_ATTEMPTED(결과 확정 전) | NOT_EXECUTED | 소비 커밋 C_consume + CRO | 불명이면 IN_DOUBT, HK 전용 복구 |
| S07 | **HK 앵커 A1** (소비 확인 + 실행자 계약 + ownership_epoch) | HK | 없음 | CONSUMED_CONFIRMED | NOT_EXECUTED | A1 | A1 부재 → Phase-2 차단; 소비는 보존 |
| S08 | VM-2 실제 실행 VM 재검증 **RV-30** + A1·바인딩·실행자·최신성 → `DISPATCH_ELIGIBLE` | Phase-2 supervisor | VM-2 | CONSUMED_CONFIRMED | NOT_STARTED | RV-30 실측 원자료 | 제품 0, approval_consumed=true 보존, BLOCKED/ABORTED |
| S09 | **DURABLE GO 기록** — EOL lease 취득 + DISPATCH_MARKED + 후보 1 dispatch | Phase-2 supervisor | VM-2 | CONSUMED_CONFIRMED | NOT_STARTED | EOL lease + DISPATCH_MARKED | 제품 0, BLOCKED/EXECUTION_UNCERTAIN |
| S10 | 후보 k=1..4 순차: Eligibility → Dispatch → Running → Completion | supervisor + 후보 프로세스 | VM-2 | CONSUMED_CONFIRMED | STARTED_PARTIAL | candidate receipt | STOP_ON_FIRST_FAILURE, 자동 진행/재개 0 |
| S11 | 실행 종료 정리 + 증거 반출·manifest | Phase-2 supervisor | VM-2 | CONSUMED_CONFIRMED | STARTED_COMPLETE | evidence manifest + ownership_outcome | EXECUTION_UNCERTAIN 유지 |
| S12 | **HK 앵커 A2** (사전 수락 필수 체크포인트) | HK | 없음 | CONSUMED_CONFIRMED | STARTED_COMPLETE | A2 | A2 부재 → 최종 수락 행 기록 불가 |
| S13 | 최종 수락 별도 행 기록 | 독립 검증자 | 해당 범위 | CONSUMED_CONFIRMED | STARTED_COMPLETE | final_acceptance 행 | FINAL_ACCEPTANCE_UNCONFIRMED |
| S14 | **HK 앵커 A3** (최종 고정) | HK | 없음 | CONSUMED_CONFIRMED | STARTED_COMPLETE | A3 | 수락 기록 유지, 최종 증거 공개 보류 |

- 승인 소비(`approvals/<approval_record_id>.json` 생성)는 **S06 한 곳, 단일 CAS 커밋, 최대 1회**뿐이다(SR-04).
- 제품 후보 child spawn은 **S10 Candidate Running**에서만 일어난다(SR-05). S09는 dispatch/GO 영속 표식만 기록한다.
- 어떤 단계도 실패·불확실·재개 시 이전 단계로 되돌아가지 않는다(SR-06).

### 1.2 Astra §17.7 9행 상태·시점표 대응

| # | 단계 | 실행 주체 | VM | 승인 소비 상태 | 제품 실행 상태 | 독립 고정점 | 실패 시 처리 | 대응 stage |
|---:|---|---|---|---|---|---|---|---|
| 1 | PRE-A | 역할별 | 측정 VM | 미소비 | 미실행 | 측정 증거 | 차단 | S02 |
| 2 | HK-D7 | HK | 해당 없음 | 미소비 | 미실행 | 승인 원본 | 미발급 | S03 |
| 3 | 소비 준비 | 지정 실행자 | VM-1 | 미소비(예약까지) | 미실행 | 미결 요청(CRR) | 자동 재시도 금지 | S04–S05 |
| 4 | 소비 | 지정 실행자 | VM-1 | 소비 또는 불명 | 미실행 | 소비 영수증(CRO) | 독립 대조·IN_DOUBT 차단 | S06 |
| 5 | A1 | HK | 해당 없음 | 소비 확인 | 미실행 | 소비·소유권(A1) | 실행 금지 | S07 |
| 6 | 실행 준비 | 지정 실행자 | VM-2 | 이미 소비 | 미실행 | 재검증(RV-30) | 소비 보존 | S08 |
| 7 | GO | supervisor | VM-2 | 소비 | 착수 상태 | GO 영속 기록(EOL+DISPATCH_MARKED) | 불확실 처리 | S09–S10 |
| 8 | 후보 종료 | supervisor | VM-2 | 소비 | 부분·전체 | 후보 영수증 | 자동 재개 금지 | S10–S11 |
| 9 | 최종 | 검증자·HK | 해당 범위 | 소비 | 실제 결과 | A2·별도 행·A3 | 미확정 유지 | S12–S14 |

### 1.3 Round 1 요구 변경 사실 (HK 판단 대상)

방안 A는 Round 1의 "실제 실행 VM 재검증을 원장 소비 이전에 수행"이라는 요구를 **의도적으로 변경**한다. 이유: VM-2는 Phase-1 소비·A1 이후에만 생성되므로 그 요구와 2단계 구조는 동시에 성립하지 않는다(C1R1-N07). 변경된 결론은 다음과 같다.

- 실행 VM 재검증(RV-30)은 **소비·A1 이후, 제품 시작 이전**(S08)에 수행한다.
- 소비 이전에 수행하는 환경 검증은 **Phase-1 VM-1 자체의 환경 계약(P1-E1~E4)**으로 한정한다.
- 소비 이후 S08에서 실패하면 **이미 소비된 승인은 보존되고 재사용할 수 없다**(§10).

R1 문서에서 위와 충돌하는 문구 14건은 `superseded_statements`에 원문 파일·행·발췌와 대체 위치를 기록했다(R1 파일은 무수정, 읽기 전용). 주요 대체 대상: `00-C1-R1-DESIGN-REMEDIATION.md` L24·L52·L171·L271·L320·L579, `contracts/c1-ledger-state-and-recovery-contract.json` L96·L102, `02-HK-DECISION-GATE-R1.md` L169, `01-PRE-A-28-CHECKLIST-R1.md` L16·L377·L380, `evidence/c1-execution-environment-revalidation-matrix.json` position, `contracts/c1-four-candidate-execution-plan-contract.json` candidate_go_conditions.

### 1.4 시퀀스 규칙

- SR-01 모든 R2 문서·JSON·반례는 `C1-R2A-SEQ-1`의 stage order만 사용한다.
- SR-02 RV-30 재검증은 S08(VM-2, 소비·A1 이후·제품 시작 이전)에서만 수행한다.
- SR-03 VM-1은 VM-2 전용 원소를 평가하거나 통과로 간주하지 않는다. VM-1 측정은 VM-2 재검증을 대신하지 않는다.
- SR-04 승인 소비는 S06에서만 1회.
- SR-05 제품 시작은 S10 Candidate Running에서만.
- SR-06 역행·자동 재시도·자동 재개 0.
- SR-07 소비 성공 ≠ 실행 성공.
- SR-08 A1 이전 제품 시작 금지. A1 이후에도 A0/A1·현재 HEAD 정합성만으로 재개하지 않는다(§6).

---

## 2. 소비 자격 · 실행 자격 · 제품 시작 자격 분리

정본: `contracts/c1-r2a-eligibility-separation-contract.json`

| 자격 | 평가 stage | VM | 의미 | 거짓이면 |
|---|---|---|---|---|
| `CONSUMPTION_ELIGIBLE` | S04 | VM-1 | 승인을 원장에서 1회 소비해도 되는가 | exit 78, CRR 미기록, 소비 0 |
| `DISPATCH_ELIGIBLE` | S08 | VM-2 | 이미 소비된 계획을 실제 이 VM에서 시작해도 되는가 | 제품 0, 소비 보존, BLOCKED/ABORTED |
| `PRODUCT_START_ALLOWED` | S09–S10 (후보별) | VM-2 | 특정 후보 프로세스를 지금 spawn·GO 해도 되는가 | 해당 후보 미시작·BLOCKED |

**CONSUMPTION_ELIGIBLE** (OFFLINE_PRE·VM-1 평가 원소 + 공통 원소 INV_D03·NO_OTHER_DISPATCH_BLOCKERS):

```
PRE_A_28_SATISFIED ∧ HK_D7_AUTHENTIC_AND_VALID ∧ PRE_A_APPROVAL_LINK_VERIFIED
∧ PRE_B_2_VERIFIED ∧ REAL_MEASUREMENT_INDEPENDENTLY_VERIFIED ∧ LEDGER_DURABILITY_VERIFIED
∧ COST_CEILING_CONFIRMED ∧ ACTUAL_EXECUTION_EXPLICITLY_AUTHORIZED ∧ INV_D03
∧ NO_OTHER_DISPATCH_BLOCKERS
∧ LEDGER_ANCHOR_PRE_CONSUME_CHECKS_PASS   (P1-R1~R6)
∧ CONSUMPTION_REQUEST_STATE_CLEAR         (P1-R7, P1-R9)
∧ EXECUTION_ID_UNIQUE                     (P1-R8)
∧ PHASE1_ENVIRONMENT_CONTRACT_VERIFIED    (P1-E1~E4)
∧ APPROVAL_WINDOW_OPEN_AT_CONSUME         (CHK-EX-01)
∧ NO_REVOCATION_AT_CONSUME                (CHK-EX-04)
```

**DISPATCH_ELIGIBLE** (VM-2 평가 원소 + 공통 원소 INV_D03·NO_OTHER_DISPATCH_BLOCKERS):

```
CONSUMPTION_ANCHOR_CONFIRMED ∧ CONSUMPTION_BINDING_MATCHES_ANCHOR
∧ CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED (P2-RV-01, RV-01~RV-30)
∧ PROTECTION_READY ∧ NETWORK_BOUNDARY_READY ∧ RESOURCE_ENFORCEMENT_READY
∧ EXECUTOR_INDEPENDENCE_VERIFIED ∧ DESIGNATED_PHASE2_EXECUTOR_MATCHES
∧ EXECUTION_OWNERSHIP_FREE_OR_HELD_BY_THIS_RUN
∧ NO_REVOCATION_OR_EXPIRY_AT_DISPATCH ∧ EXECUTION_PLAN_BINDING_MATCHES_A1
∧ NO_OTHER_DISPATCH_BLOCKERS ∧ INV_D03
```

**PRODUCT_START_ALLOWED** (후보별, 후보 k GO 직전):

```
DISPATCH_ELIGIBLE ∧ APPROVAL_CONSUMPTION_DURABLE ∧ DISPATCH_MARK_DURABLE
∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ NO_REVOCATION_OR_EXPIRY
∧ CONSUMPTION_ANCHOR_CONFIRMED ∧ CANDIDATE_ELIGIBILITY_PASSED
∧ CANDIDATE_DISPATCH_PERSISTED ∧ CANDIDATE_NEVER_STARTED_BEFORE
∧ GO_INVARIANTS_VERIFIED
[∧ PRIOR_CANDIDATES_TERMINAL_SUCCESS  (k>1)]
```

분리 규칙: SEP-01(상호 추론 금지), SEP-02(VM-2 원소는 소비 자격에 불포함), SEP-03(소비 자격 ⇒ 실행 자격 아님), SEP-04(실행 자격은 VM-1에서 평가 금지), SEP-05(소비 후 소비 자격은 영구 재사용 불가), SEP-06(unknown은 null/UNKNOWN), SEP-07(자격 평가는 읽기 전용).

> R1 `DISPATCH_ELIGIBLE` 15원소 논리곱은 이 계약에서 `CONSUMPTION_ELIGIBLE`(소비 전 평가 가능 원소)과 `DISPATCH_ELIGIBLE`(VM-2 실측 원소)로 분리된다. R1 `PRODUCT_START_ALLOWED` 7원소는 전부 유지하고 후보별 조건을 추가한다(`r1_mapping`).
> `GO_INVARIANTS_VERIFIED`는 GO_SENT **이후** R8.1 `_verify_persistent_go_record()`가 영속 기록을 재조회해 검증하는 8개 불변조건이다 — Candidate Running 단계 전용이며, Eligibility/Dispatch의 허용 상태와 같은 시점 조건이 아니다(§7).

---

## 3. Phase별 검증 범위 매트릭스 (VM-1 vs VM-2)

정본: `contracts/c1-r2a-phase-verification-scope-matrix.json` (RV ID 30개는 R1과 동일, 내용 계승, 시점만 재배정)

치환 금지 규칙: **NEVER** — VM-1의 측정·기록은 VM-2 재검증(REQUIRED_GATE)을 대신하지 않는다. 모든 30항목은 VM-2에서 평가되며 **25항목 REQUIRED_GATE + 5항목 RECORD_ONLY**(RV-02·03·07·26·28)다.

| RV | 항목 | VM-1 | VM-2 |
|---|---|---|---|
| RV-01 | runner_image_identifier_version | GATE | REQUIRED_GATE |
| RV-02 | runner_application_version | RECORD_ONLY | RECORD_ONLY |
| RV-03 | kernel_version | RECORD_ONLY | RECORD_ONLY |
| RV-04 | python_path_realpath | GATE | REQUIRED_GATE |
| RV-05 | python_full_version | GATE | REQUIRED_GATE |
| RV-06 | python_executable_sha256 | GATE | REQUIRED_GATE |
| RV-07 | sqlite_runtime_version | RECORD_ONLY | RECORD_ONLY |
| RV-08 | uid_gid | RECORD_ONLY | REQUIRED_GATE |
| RV-09 | umask | RECORD_ONLY | REQUIRED_GATE |
| RV-10 | capability_state | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-11 | mount_namespace | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-12 | network_namespace | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-13 | tmp_empty | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-14 | workspace_layout | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-15 | input_445_hashes | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-16 | baseline_361_26_hashes | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-17 | frozen_112_30_hashes | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-18 | l3_actual_enforcement_current_vm | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-19 | candidate_uid_privilege_drop | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-20 | supervisor_token_unreachable_by_candidate | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-21 | resource_limits_applied | NOT_APPLICABLE_TO_VM1 | REQUIRED_GATE |
| RV-22 | output_slots_empty | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-23 | protected_roots_immutable | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-24 | oidc_claims | GATE | REQUIRED_GATE |
| RV-25 | run_identity | GATE | REQUIRED_GATE |
| RV-26 | timezone_locale | RECORD_ONLY | RECORD_ONLY |
| RV-27 | filesystem_type | NOT_VERIFIABLE_IN_VM1 | REQUIRED_GATE |
| RV-28 | fmt_aslr_env_noise | RECORD_ONLY | RECORD_ONLY |
| RV-29 | no_previous_run_state | GATE(원장 측) | REQUIRED_GATE |
| RV-30 | approval_authenticity_pre_b | GATE(PRE-B) | REQUIRED_GATE(불변·창·철회 재확인) |

- VM-1 전용 게이트(별도): **P1-E1** 코드/워크플로 커밋=승인 `workflow_sha`·event=workflow_dispatch, **P1-E2** Phase-1 인터프리터(RV-04/05/06), **P1-E3** Phase-1 OIDC claim·run identity, **P1-E4** 제품 슬롯·입력 미접촉 + 원장 쓰기 자격 iaas-evidence 한정.
- VM-2 마스터 게이트 **P2-RV-01**: 30항목 전부 REQUIRED_GATE PASS + 기록 완료.
- 이전 R1의 매트릭스 `position` 문자열("… → PRE-B → ledger approval consumption → DURABLE GO …")은 본 계약에서 `S06 → S07 → VM-2 생성 → [RV-30] → S08 → DISPATCH_ELIGIBLE → S09 → S10`으로 정정했다(`rv30_position_correction`).

---

## 4. A0 / A1 / A2 / A3 — 의미·필수 시점·최신성 범위

정본: `contracts/c1-r2a-anchor-cadence-contract.json` (R1 앵커 10필수 필드 전부 유지 + 공통 필드·체인 규칙 추가)

| 앵커 | kind | 작성 | 필수 시점 | 선택 시점 | 핵심 내용 | 증명하는 것 | 증명하지 않는 것 |
|---|---|---|---|---|---|---|---|
| **A0** | `A0_GENESIS` (seq 0) | HK | S01(DG-4 APPLY genesis 커밋 H0 직후), 승인 발급 이전 | — | genesis_commit_oid·ledger_instance_id·epoch=1·seq=0 | 원장 계보의 시작점 | 이후 소비·실행 사실 |
| **A1** | `A1_CONSUMPTION_OWNERSHIP` (seq 1) | HK | **S07** — 소비 커밋 C_consume·CRO 확인 직후, S08 이전. A1 부재 → DISPATCH/PRODUCT_START 불가 | — | R1 10필드 + `bound_approval_record_id`·`bound_approval_record_commit_sha`·`bound_execution_plan_sha256`·`bound_execution_id`·`bound_consumption_request_id`·`consumption_commit_oid`·`designated_phase2_executor_contract`·`ownership_epoch`·`ownership_policy=SINGLE_EXECUTION_OWNERSHIP` | 소비 커밋 존재·계획/승인/요청 결합·단일 실행 소유권 정책·Phase-2 실행자 계약 | Phase-2 미시작 여부(→ EOL lease), A1 이후 head 회귀 |
| **A2** | `A2_EXECUTION_PROGRESS` (seq 2) | HK | **① 최종 수락 별도 행 기록 이전(S12)** ② HK 복구 해소 이전 | DURABLE GO 직후; 후보 1~3 영수증 직후(후보별 최대 1회); 기타 HK 판단 시점 | last_trusted_head_oid ≥ 모든 후보 영수증 포함 head, `latest_candidate_receipts`, execution_state_snapshot | HK가 receipt head를 관측·고정 → 그 아래로의 회귀 탐지 | 최종 수락 완료·증거 공개 가능성 |
| **A3** | `A3_FINAL` (seq 3) | HK | **S14** — final_acceptance 행 커밋 직후 | — | last_trusted_head_oid ≥ C_final, final_acceptance_commit_oid·sha, evidence_manifest_sha256 | 최종 수락 행·증거 manifest가 원장에 있고 HK가 고정 | 제품 실행 성공 그 자체 |

체인 규칙: AC-01 HK 전용 write(실행자 read only) · AC-02 anchor_seq 단조·previous_anchor_commit 체인 · AC-03 같은 seq 상충 앵커 → ANCHOR_CONFLICT 차단 · AC-04 genesis/epoch 불변 · AC-05 소비 다이제스트 A1 확정 후 불변 · AC-06 앵커는 탐지·차단이며 예방 아님 · AC-07 recovery_status≠NORMAL이면 실행 0.

검증 검사(정의 ID): Phase-1 `P1-R1~R6`(구 R1–R6), Phase-2 `P2-A1-R1~R10`(G1·G2·G4·G5·G6 확장) + `P2-CR-1`(CRO↔소비 레코드↔A1 바인딩).

**최신성 범위 — 과장하지 않음**
- 보장: 앵커 head가 현재 head의 조상이 아님 → ROLLBACK_DETECTED · genesis/epoch 불일치 → 거부 · event_seq 하락 → 차단 · 해시 체인 불일치 → INTEGRITY_FAILURE · 같은 seq 상충 → ANCHOR_CONFLICT.
- 보장하지 않음: `A1.head` 자손 상태로의 회귀는 A1만으로 탐지되지 않는다. 그 구간은 ① CRR/CRO(소비 요청 브랜치) ② EOL lease(소유권 브랜치) ③ 다음 필수 앵커(A2)가 막고, A2 도달 즉시 탐지된다. 앵커는 "지금 최신"을 실시간 보증하지 않는 freshness floor이며, force-push·저장소 전체 복원의 예방은 하지 못한다(보호 브랜치 가용성은 DG-2 전까지 NOT_ESTABLISHED). GitHub 밖(VM·프로세스)의 상태를 증명하지 않는다.

---

## 5. 소비 요청 미확인(in-doubt / unknown)의 영속 근거와 복구

정본: `contracts/c1-r2a-in-doubt-request-and-recovery-contract.json`

**A1 이전 공백의 해법**: 소비 커밋 전에 **CRR(소비 요청 예약)**을 남기고, 결과를 **CRO**로 기록한다. 둘 다 `iaas-evidence`의 **별도 orphan 브랜치 `consumption-requests/v1`**에 create-only·CAS로 기록해 `ledger/v1` 브랜치 롤백으로 지워지지 않는다(같은 원장 쓰기 자격 사용, 새 자격 없음).

- CRR: `requests/<approval_record_id>/<request_seq>.json` — request_id, request_seq, approval_record_id·commit_sha·approval_sha256, execution_id, execution_plan_sha256, requester_identity(run_id·run_attempt·…), requested_at_utc, pre_consumption_ledger_head_oid, state=REQUESTED.
- CRO: `request_outcomes/<approval_record_id>/<request_seq>.json` — outcome ∈ {`CONSUMED_COMMITTED`(+consumption_commit_oid), `NOT_CONSUMED_CAS_CONFLICT_CONFIRMED`, `NOT_CONSUMED_ELIGIBILITY_LOST_CONFIRMED`, `IN_DOUBT_OUTCOME_UNKNOWN`}.
- 소비 커밋(단일 CAS): `approvals/<id>.json`(consumption_request_id·request_seq 포함) + `executions/<execution_id>.json`(AUTHORIZED) + transitions + events. readback 성공 후 CRO 기록.

**파생 소비 상태**(순서대로 첫 일치 적용):

| 순서 | check | 조건 | 상태 | 효과 |
|---:|---|---|---|---|
| 1 | CR-READ-1 | CRR 브랜치·원장·앵커 읽기 실패 | `READ_FAILURE_BLOCKED` | fail-closed |
| 2 | CR-AN-1 | 앵커가 소비를 지시하나 원장에 소비 기록 없음/불일치 | `ROLLBACK_SUSPECTED` | 차단, HK |
| 3 | CR-IND-2 | CRO=CONSUMED_COMMITTED인데 원장 소비 기록 없음/불일치 | `IN_DOUBT` | 차단, HK 전용 |
| 4 | CR-CON-1 | 원장에 approvals/<id>.json 존재 + request_id가 CRR과 일치 | `CONSUMED_CONFIRMED` | 재소비 영구 금지 |
| 5 | CR-HK-1 | HK 해소 레코드 CONFIRMED_CONSUMED | `CONSUMED_CONFIRMED` | 재소비 영구 금지 |
| 6 | CR-IND-3 | 원장에 소비 기록이 있으나 대응 CRR 없음/request_id 불일치 | `IN_DOUBT` | 차단, HK |
| 7 | CR-IND-1 | CRR은 있는데 CRO 없음/UNKNOWN | `IN_DOUBT` | 차단, HK 전용 |
| 8 | CR-OK-1 | 최신 request의 CRO가 NOT_CONSUMED_* 확인 | `REQUEST_ONLY_NOT_CONSUMED_CONFIRMED` | 새 request_seq만 허용 |
| 9 | CR-OK-2 | CRR·CRO·소비·앵커 지시 모두 없음 | `NOT_REQUESTED` | S04 진행 가능 |

- P1-R7(상태가 NOT_REQUESTED 또는 REQUEST_ONLY_NOT_CONSUMED_CONFIRMED일 때만 소비 자격 통과), P1-R9(seq 단조·기존 request 전원 터미널 NOT_CONSUMED 확인)로 소비 전 검증.
- 복구(RG-01~RG-09): IN_DOUBT에서는 새 CRR·소비·Phase-2 전면 금지, **HK 전용** 해소(iaas-anchors 해소 레코드: resolution_of_request_id, consumption_outcome_resolution ∈ {CONFIRMED_CONSUMED, CONFIRMED_NOT_CONSUMED}). CONFIRMED_NOT_CONSUMED일 때만 새 HK dispatch의 request_seq+1 허용. CRR 생성자 requester_identity(run_id·run_attempt)와 일치하는 실행자만 S06을 시도한다(RG-09).
- 한계(정직): 두 브랜치는 `ledger/v1` 롤백에는 독립이나 같은 저장소 쓰기 자격의 저장소 전체 재작성에는 독립이 아니다 — 그 경우 앵커(A1/A2) 탐지 대상이며, A1 전에는 CRR 브랜치가 유일한 흔적이다. `independence_limit`에 명시.

---

## 6. 특정 실행 소유권 — Execution Ownership Lease(EOL)와 fence, 자동 재시작 금지

정본: `contracts/c1-r2a-execution-ownership-lease-contract.json`

- 저장: `iaas-evidence`의 orphan 브랜치 `execution-ownership/v1` — `ownership/<execution_id>.json`(create-only CAS, 최초 1인 승리), `ownership_outcomes/<execution_id>.json`(CLOSED_COMPLETED/CLOSED_FAILED/CLOSED_UNCERTAIN).
- lease 필드: lease_id, execution_id, execution_plan_sha256, approval_record_id, approval_consumption_commit_oid, anchor_a1_ref, **owner_identity{repository, workflow_ref, workflow_sha, run_id, run_attempt, runner_name, actor, event, ref}**, **fence_epoch(=A1.ownership_epoch)**, ownership_policy, acquired_at_utc, single_use=true.
- OL-01 execution_id당 lease 최대 1개 · OL-02 소유자 식별은 (run_id, run_attempt) 쌍, Actions Re-run(run_attempt+1)은 다른 실행 시도 · OL-03 소유자만 Phase-2 원장 쓰기(모든 쓰기에 lease_id·fence_epoch 동봉) · OL-04 다른 소유자의 lease 존재 시 새 run은 시작·재개·원장 진행 금지 · OL-05 lease는 있는데 outcome 없음 → 착수 여부 미확인, 새 시작 금지, run 상태로 확인 불가 시 EXECUTION_UNCERTAIN · OL-06 HK 복구 앵커가 ownership_epoch를 올리면 이전 epoch는 STALE_FENCE 거부 · **OL-07 A0/A1·현재 HEAD 정합성만으로는 재개하지 않는다** · OL-08 삭제·수정 금지.
- 자동 재시작 금지: `automatic_retry=0`, `automatic_resume=false`, `automatic_rerun=false`, Actions Re-run으로 재개 불가, HK만 복구·재실행 권한(이미 소비된 승인은 재실행에 재사용 금지, 새 시도=새 승인), 동일 execution_id 재실행 금지.
- 검사 ID: P1-R8(execution_id 유일성), LS-01(FREE)~LS-07(lease 있음·outcome 없음).
- 한계: `ledger/v1` 롤백에는 독립, 저장소 전체 재작성에는 독립 아님(앵커 탐지 대상).

---

## 7. 후보별 GO 선후관계(4단계)와 상위 상태 불변조건 — C1R1-N03 해소

정본: `contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json` (상위 12상태·22전이·후보 10상태는 R1 유지)

**충돌 해소 요지**: 상위 `plan_state`와 후보 하위 상태를 다른 필드로 두고, 후보마다 4단계를 순차 통과시킨다. `plan_state ∈ {AUTHORIZED, DISPATCH_MARKED}`는 Eligibility/Dispatch 단계의 허용 상태이고, GO 불변조건 `state_is_running`은 Running 단계에서 실행 표식(DISPATCH_MARKED→RUNNING)이 영속된 뒤 GO_SENT와 함께 재조회로만 검증한다 — 같은 시점 조건이 아닌 순차 검사임을 계약에 명시했다.

| 단계 | 허용 상위 상태 (후보1 / 후보 k>1) | 허용 후보 substate | 필수 검사 | 영속 변화 |
|---|---|---|---|---|
| Candidate Eligibility | `AUTHORIZED`,`DISPATCH_MARKED` / `RUNNING` | `PENDING` | CHK-CG-01·04·05·06 | 없음(읽기 전용) |
| Candidate Dispatch | `AUTHORIZED` / `RUNNING` | `PENDING`,`GO_ALLOWED` | CHK-CG-02·01 | 후보1: `AUTHORIZED→DISPATCH_MARKED` + GO_ALLOWED + dispatch record / k>1: GO_ALLOWED + dispatch record |
| Candidate Running | `DISPATCH_MARKED` / `RUNNING` | `GO_ALLOWED` | CHK-CG-02·03·07 | child spawn → 후보1 `DISPATCH_MARKED→RUNNING`(child_pid) / k>1 substate→RUNNING → GO_SENT → GO 불변조건 8 재조회 |
| Candidate Completion | `RUNNING` | `RUNNING` | CHK-CG-08·04 | readback·기대 ID 대조 → `RESULT_CAPTURED→VERIFIED`(또는 비성공) + receipt |

**공통 GO 조건**(후보 1~4 모두, 매 후보 새로 평가 — INV-P7): CG-01 DISPATCH_ELIGIBLE 재평가 · CG-02 만료·철회 최신 확인 · CG-03 소유권 lease 보유·fence 일치 · CG-04 보호 상태(RV-11/18/23) 유효 · CG-05 자원 집행(RV-21) · CG-06 네트워크 경계(RV-12) · CG-07 앵커·원장 정합성 · CG-08 후보 순서·정책 바인딩 · CG-09 CANDIDATE_NEVER_STARTED_BEFORE · CG-10 dispatch 표식 영속 후에만 spawn/GO.
**후보 1 추가**: 허용 상태 {AUTHORIZED, DISPATCH_MARKED} + A1 확인. **후보 k>1 추가**: `RUNNING` + 이전 후보 전원 VERIFIED·영수증 존재·failure_policy 미발동 + 재소비 없음.

**상위 상태 불변조건**: INV-P1(열거된 전이만 동반) · INV-P2(DISPATCH_MARKED는 후보1 Dispatch~Running 사이만) · INV-P3(RUNNING은 후보1 Running~종료까지 유지, 후보 2~4는 상위 전이 없음) · INV-P4(k>1 Eligibility는 RUNNING & 이전 VERIFIED & receipt) · INV-P5(RESULT_CAPTURED는 마지막 결과 확보 후, 이후 새 후보 없음) · **INV-P6(state_is_running은 Running post-GO에서만)** · INV-P7(공통 조건 매 후보 재평가) · INV-P8(후보는 승인을 소비하지 않음) · INV-P9(시작된 후보 재실행 금지) · INV-P10(sub-state 허용 전이표).

상위 전이 매핑 16개는 모두 R1 22허용 전이표 안이며 자체검사가 이를 기계 확인한다(CAND-05). 예: S06 `REQUESTED→VALIDATED→AUTHORIZED`, S09 `AUTHORIZED→DISPATCH_MARKED`, 후보1 Running `DISPATCH_MARKED→RUNNING`, 완료 시 `RUNNING→RESULT_CAPTURED→VERIFIED→COMPLETED`, 실패 `RUNNING→RESULT_CAPTURED→BLOCKED` 또는 `EXECUTION_UNCERTAIN`.

---

## 8. 실행 중 승인 만료·철회 처리

정본: `contracts/c1-r2a-expiry-revocation-contract.json` (revocations/<approval_record_id>.json, iaas-approvals read-only)

- 검사 시점: **T1** S04 · **T2** S08 · **T3** 후보 k Eligibility/GO 직전(매 후보) · **T4** 후보 RUNNING 중 관찰. 매번 신선 조회(캐시 금지), 읽기 실패는 fail-closed. 후보 GO 시점 남은 창 ≥ 360초(후보 timeout 300 + 여유 60, 제안값).
- 결과(P-1~P-7): 소비 전 → 소비 0·미소비 유지/CRR 후면 `NOT_CONSUMED_ELIGIBILITY_LOST_CONFIRMED`; **소비 후 → approval_consumed=true 영구 보존, product_started=false(또는 진행 후보만 유한 종료), 계획 ABORTED/BLOCKED, 승인 재사용 금지, 새 시도는 새 HK-D7 승인**; RUNNING 중 만료·철회 → 진행 후보는 kill 없이 timeout 내 종료·결과는 증거로만(`COMPLETED_UNDER_REVOKED_OR_EXPIRED_APPROVAL_EVIDENCE_ONLY`), 후속 후보 NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE; 후보 전원 VERIFIED 후 철회 → 결과 증거 보존, 성공 수락 금지(HK 예외 결정 없이는).
- 규칙 RE-01~RE-06: 만료·철회는 소비를 취소하지 않는다(재사용 절대 금지). 검사 ID CHK-EX-01~05.

---

## 9. 원장 회귀·부분 실행 소실 반례 시나리오 (17건)

정본: `contracts/c1-r2a-counterexample-scenarios.json` · 요약 문서 `01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md`

| ID | 시나리오 | 검출 검사 | 기대 결과 |
|---|---|---|---|
| CE-01 | A1 이전 회귀(Astra 반례 A): 소비 후 A1 전 H0 복귀 → 새 소비 | CR-IND-2, P1-R7, P1-R9 | IN_DOUBT 차단, 새 CRR 0, HK 전용 |
| CE-02 | A1 이후 회귀(Astra 반례 B): lease·후보1 후 C1 복귀 | LS-03, LS-07 | 시작 금지, EXECUTION_UNCERTAIN |
| CE-03 | A2 고정 이후 회귀 | P2-A1-R3, P2-A1-R10, P1-R3 | ROLLBACK_DETECTED |
| CE-04 | 두 Phase-1 run의 CRR 경쟁 | CR-IND-1, P1-R7 | 1건만 CRR, 패배 run 소비 0 |
| CE-05 | 소비 커밋 응답 유실 | CR-IND-1, P1-R7 | IN_DOUBT, 자동 재소비 0 |
| CE-06 | 부분 실행 소실(후보1 영수증 후 회귀, lease 존재) | LS-03, LS-07 | 재개 금지, EXECUTION_UNCERTAIN |
| CE-07 | 후보1 시작 표식 소실·lease만 존재 | LS-07, LS-03 | 새 시작 금지 |
| CE-08 | lease 취득 직후(DISPATCH_MARKED 전) VM-2 소실 | LS-03, LS-07 | 시작 금지, 자동 재시도 0 |
| CE-09 | 후보2 후 후보3 GO 직전 만료 | CHK-EX-03, CHK-EX-04 | 후보3 BLOCKED, 후보4 NOT_RUN…, BLOCKED |
| CE-10 | 후보2 RUNNING 중 철회 | CHK-EX-04, CHK-EX-05 | 유한 종료·증거만, 후속 후보 중단 |
| CE-11 | Actions Re-run(run_attempt+1) 재개 시도 | LS-02, LS-03 | 거부, 자동 재개 0 |
| CE-12 | 후보1 실패 후 후보2 자동 진행/2번부터 시작 | CHK-CG-04, CHK-CG-05 | NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE |
| CE-13 | 후보1 정상 경로 — 상태 시점 분리 순차 통과 | CHK-CG-01, CHK-CG-02, CHK-CG-03 | 순차 PASS, 동시 충돌 없음 |
| CE-14 | 후보 2~4 공통 GO 조건 재평가 누락(fence 변경) | LS-04, CHK-CG-01 | STALE_FENCE, 후보3 BLOCKED |
| CE-15 | 상충 앵커(같은 anchor_seq) | P1-R1, P2-A1-R1, P2-A1-R10 | ANCHOR_CONFLICT 차단 |
| CE-16 | 소비 커밋 성공 직후 CRO 전 VM-1 소실 | CR-CON-1, P1-R7, P1-R6 | CONSUMED_CONFIRMED, 재소비 차단 |
| CE-17 | S08 VM-2 RV-30 불일치 — 소비 보존·재사용 금지 | P2-RV-01, CHK-FP-01 | 제품 0, BLOCKED, approval_consumed=true 보존 |

---

## 10. VM-2 실패 시 이미 소비된 승인 보존 규칙

정본: `contracts/c1-r2a-failure-preservation-contract.json`

- 필수 불변식(모든 VM-2 실패): `approval_consumed=true`, `approval_reuse_allowed=false`, `automatic_retry=false`, `automatic_resume=false`, `consumption_record_deletable=false`, `consumption_record_revertible=false`, 제품 시작 후 EXECUTION_ZERO 기록 금지. `product_started`는 S08–S09 실패면 false, S10 이후면 true(또는 UNKNOWN).
- FP-01~FP-10: 승인 레코드·소비 커밋 이력 불변 증거 · 승인 재사용 절대 금지 · 재시도는 새 HK-D7 승인(새 approval_record_id·execution_id·계획 바인딩) 필요 · 실행자·검증자·HK도 소비를 취소·번복 불가 · 소비 성공 ≠ 실행 성공 · 실패 종결 분류·failure receipt 기록(기록 불가 시 UNKNOWN) · 자동 재실행·재개·재dispatch 금지 · A1은 실행 실패와 무관하게 소비 확인으로 유효 · 정리는 일회성 scratch 한정 · 실패를 미소비로 오인하게 하는 상태 기록 금지.
- 실패 케이스 F-01~F-10: S08 RV-30 불일치 → BLOCKED; A1/바인딩/실행자 실패 → BLOCKED; CRO·binding 불일치 → BLOCKED(IN_DOUBT 표시); lease 경합·타 소유·미확인 → EXECUTION_UNCERTAIN/BLOCKED; 만료·철회 → ABORTED; 후보1 Running 불변조건 실패 → EXECUTION_UNCERTAIN; 후보 k 비성공 → BLOCKED/EXECUTION_UNCERTAIN + STOP_ON_FIRST_FAILURE; VM-2 소실 → UNKNOWN 보존·EXECUTION_UNCERTAIN; 증거 반출 실패 → FINAL_ACCEPTANCE_UNCONFIRMED; lease CAS 패배 → LS-05.
- 모든 케이스에서 `approval_consumed_after=true`, `approval_reuse_allowed=false`, `automatic_retry=false`다.

---

## 11. R1 대비 변경 요약

- 문구·순서 대체 14건: `contracts/c1-r2a-single-execution-sequence.json` `superseded_statements` (파일·행·발췌·대체 위치). 상세 차이표는 `02-R1-TO-R2A-DIFF-AND-TRACEABILITY.md`.
- 계약 신설: 단일 시퀀스, 자격 분리, Phase 검증 범위, 앵커 주기(R1 대체), in-doubt CRR/CRO, 실행 소유권 lease, 후보 4단계 GO, 만료·철회, VM-2 실패 보존, 반례 17건, 지적 추적표.
- R1에서 유지(재검토 불필요 항목): 12상태·22전이·122금지, CAS 단일 방식, 후보 4종 순서·기대 건수(296/128/130/109=663)·STOP_ON_FIRST_FAILURE, RV-30 항목 내용, 승인 19필드 의미(비순환 구조는 R2-B), PRE-A 28 ID·4/24/0, 905 보존.

---

## 12. 자체검사·보존 대조·한계

- 자체검사 스크립트 `tools/selfcheck_r2a.py` → 결과 `evidence/selfcheck-result.json` (JSON 문법·중복 키, 경계값 일관성, 참조 무결성, 시퀀스/자격/매트릭스/앵커/CRR/lease/후보 4단계/만료/실패/반례/추적/MD↔JSON 일치, R1 기준선 무변경 검증).
- 보존 대조 `tools/preservation_scan.py` → `evidence/preservation-905-before.json`·`after.json`·`comparison.json` (905 엔트리·44,750,230 B, changed/missing/added 0/0/0).
- 민감정보 스캔 `tools/sensitive_scan.py` → `evidence/sensitive-scan-result.json`.
- 입력 핀 `evidence/source-reference-pins.json`, 패키지 체크섬 `SHA256SUMS.txt` (`sha256sum -c` 전수 OK).
- 검증 범위: R2-A는 **설계 문서·계약 JSON·정적 자기검사**만 수행했다. 구현 0·외부 접속 0·저장소 생성/자격 발급/커밋/push 0·DG-3/5/6 실행 0·PRE-A 실측 0·제품 663건 0·비용 $0. 판단·지정·발급은 HK 단독이다.
