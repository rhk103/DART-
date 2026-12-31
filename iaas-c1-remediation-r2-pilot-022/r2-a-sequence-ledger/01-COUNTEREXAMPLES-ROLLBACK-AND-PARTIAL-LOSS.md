# 01 — C1 R2-A 반례 시나리오: 원장 회귀(rollback/stale head) 및 부분 실행 소실

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2/R2-A` |
| 정본 JSON | `contracts/c1-r2a-counterexample-scenarios.json` |
| 시퀀스 | `C1-R2A-SEQ-1` (S01~S14) |
| 대상 지적 | C1R1-N01, C1R1-N03, C1R1-N07 |
| 시나리오 수 | 17건 |
| 상태 | 설계 정적 반례 — 실행 결과 아님. `approval_issued=false` · `PRE_A=NOT_RUN` · `REAL_663=NOT_RUN` · `EXECUTION=BLOCKED` · D-03 분리 |

각 시나리오의 `검출 검사`는 계약에 정의된 검사 ID를 참조하며, `tools/selfcheck_r2a.py`가 참조 무결성을 기계 확인한다.

## 1. 시나리오 요약

| ID | 시나리오 | 대상 지적 | 검출 검사 | 기대 결과 |
|---|---|---|---|---|
| CE-01 | A1 이전 회귀 — 소비 후 A1 전에 원장이 H0로 되돌아간 뒤 새 소비 시도 (Astra 반례 A) | C1R1-N01 | CR-IND-2, P1-R7, P1-R9 | IN_DOUBT 판정 → 차단. 새 CRR 미생성, 소비 0. HK 전용 해소 필요. |
| CE-02 | A1 이후 회귀 — 소유권 lease 취득·후보 1 시작 후 원장이 C1(A1 수준)로 회귀 | C1R1-N01 | LS-03, LS-07 | A1 ancestry 검사(P2-A1-R3)는 통과하나 lease가 다른 실행 시도의 소유이고 outcome이 없으므로 시작·재개 금지, EXECUTION_UNCERTAIN 분류. |
| CE-03 | A2 필수 고정점 이후의 원장 회귀 | C1R1-N01 | P2-A1-R3, P2-A1-R10, P1-R3 | 최신 앵커(A2)의 head가 현재 head의 조상이 아니므로 ROLLBACK_DETECTED·차단. |
| CE-04 | 소비 요청 경쟁 — 두 Phase-1 run이 동시에 CRR을 생성 | C1R1-N01 | CR-IND-1, P1-R7 | 한 run만 CRR 생성 성공. 패배한 run은 CRR 존재·CRO 부재(IN_DOUBT)를 보고 소비 시도 없이 종료. CRR 소유자(requester_identity 일치)만 S06 진행 가능. |
| CE-05 | 소비 커밋 응답 유실 — CRR은 있고 CRO가 없다 | C1R1-N01 | CR-IND-1, P1-R7 | CRO 부재 → IN_DOUBT. 자동 재소비·자동 재시도 0. HK가 해소 레코드로 CONFIRMED_CONSUMED/CONFIRMED_NOT_CONSUMED 판정. |
| CE-06 | 부분 실행 소실 — 후보 1 영수증 이후 원장이 후보 1 이전으로 회귀(A2 이전, lease 존재) | C1R1-N01 | LS-03, LS-07 | lease 소유자 불일치(run_attempt 증가) 및 outcome 부재 → 시작·재개 금지, EXECUTION_UNCERTAIN. |
| CE-07 | 후보 1 시작 표식 소실, lease만 남은 상태에서 새 실행 시도 | C1R1-N01 | LS-07, LS-03 | lease 존재·outcome 부재 → 착수 여부 미확인 → 새 시작 금지, EXECUTION_UNCERTAIN. |
| CE-08 | lease 취득 직후(DISPATCH_MARKED 이전) VM-2 소실 | C1R1-N01 | LS-03, LS-07 | lease 소유자 불일치 → 시작 금지. HK 확인 전 EXECUTION_UNCERTAIN/BLOCKED, 자동 재시도 0. |
| CE-09 | 후보 2 완료 후 후보 3 GO 직전 승인 만료 | C1R1-N01, C1R1-N03 | CHK-EX-03, CHK-EX-04 | 후보 3 BLOCKED(APPROVAL_REVOKED_OR_EXPIRED), 후보 4 NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, plan RUNNING→RESULT_CAPTURED→BLOCKED. 승인은 소비 상태 보존·재사용 금지. |
| CE-10 | 후보 2 RUNNING 중 승인 철회 | C1R1-N01, C1R1-N07 | CHK-EX-04, CHK-EX-05 | 진행 후보는 kill 없이 유한 timeout 내 종료·결과를 증거로만 기록, 후보 3·4 시작 금지, plan RUNNING→RESULT_CAPTURED→BLOCKED. |
| CE-11 | 실패 후 GitHub Actions Re-run(run_attempt 증가)으로 재개 시도 | C1R1-N01 | LS-02, LS-03 | owner_identity (run_id, run_attempt) 불일치 → 시작·재개 거부. 자동 재개 0. |
| CE-12 | 후보 1 실패 후 후보 2 자동 진행 / 후보 2부터 시작 시도 | C1R1-N03 | CHK-CG-04, CHK-CG-05 | 이전 후보 VERIFIED 조건 불충족·failure_policy 발동 → 후보 2 NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, 자동 진행 0. |
| CE-13 | 후보 1 정상 경로 — 상태 시점 분리(순차 통과) 입증 | C1R1-N03, C1R1-N07 | CHK-CG-01, CHK-CG-02, CHK-CG-03 | Eligibility는 plan_state=AUTHORIZED/DISPATCH_MARKED에서 통과하고, Dispatch로 DISPATCH_MARKED 영속, Running에서 DISPATCH_MARKED→RUNNING 전이 후 GO_SENT·state_is_running 등 8개 불변조건이 통과한다. 어느 단계도 다른 단계의 상태 조건과 충돌하지 않는다. |
| CE-14 | 후보 2~4에서 공통 GO 조건 재평가 누락 — fence epoch 변경(또는 앵커 충돌) 후 후보 3 GO 시도 | C1R1-N03 | LS-04, CHK-CG-01 | STALE_FENCE/앵커 충돌로 후보 3 BLOCKED. 공통 GO 조건은 후보마다 새로 평가되어야 한다(INV-P7). |
| CE-15 | 상충 앵커(같은 anchor_seq, 다른 내용) 또는 더 낮은 anchor_seq 앵커 등장 | C1R1-N01 | P1-R1, P2-A1-R1, P2-A1-R10 | ANCHOR_CONFLICT → 실행자 fail-closed 차단, HK 전용 해소. |
| CE-16 | 소비 커밋 성공 직후 CRO 기록 전 VM-1 소실 | C1R1-N01 | CR-CON-1, P1-R7, P1-R6 | ledger에 approvals/<id>.json과 일치하는 CRR(request_id)이 있으므로 CR-CON-1이 먼저 적용되어 CONSUMED_CONFIRMED. 재소비는 P1-R6/P1-R7에서 차단. CRO 부재는 IN_DOUBT로 오분류하지 않는다. |
| CE-17 | S08 VM-2 RV-30 불일치 — 이미 소비된 승인은 보존·재사용 절대 금지, 제품 미시작 (C1R1-N07) | C1R1-N07 | P2-RV-01, CHK-FP-01 | 제품 시작 0, plan AUTHORIZED→BLOCKED, failure receipt 기록. approval_consumed=true 유지, product_started=false, automatic_retry=false, approval_reuse_allowed=false. 재시도는 새 HK-D7 승인으로만. |

## 2. 상세

### CE-01 — A1 이전 회귀 — 소비 후 A1 전에 원장이 H0로 되돌아간 뒤 새 소비 시도 (Astra 반례 A)

- 대상 지적: C1R1-N01
- 설정: T0: 제네시스 H0 + A0, 승인 미소비 / T1: S05 CRR 기록 → S06 소비 커밋 C_consume + CRO=CONSUMED_COMMITTED / T2: Phase-1 종료(A1 미작성)
- 변조·트리거: T3: ledger/v1 브랜치를 H0로 되돌림(소비 파일·이벤트 소실, consumption-requests/v1 브랜치는 그대로) / T4: 새 Phase-1 run이 S04 소비 자격 검사를 시작
- 검출 검사: CR-IND-2, P1-R7, P1-R9
- 기대 결과: IN_DOUBT 판정 → 차단. 새 CRR 미생성, 소비 0. HK 전용 해소 필요.
- 결과 상태: consumption_state=IN_DOUBT, new_request_created=False, consumption_commits_after_tamper=0, recovery_authority=HK_ONLY
- 설계 참조: contracts/c1-r2a-in-doubt-request-and-recovery-contract.json, S05, S06

### CE-02 — A1 이후 회귀 — 소유권 lease 취득·후보 1 시작 후 원장이 C1(A1 수준)로 회귀

- 대상 지적: C1R1-N01
- 설정: T1: 소비 C_consume / T2: A1 고정 / T3: Phase-2 RV-30 통과, EOL lease 취득, DISPATCH_MARKED, 후보 1 RUNNING
- 변조·트리거: T4: ledger/v1를 C_consume로 되돌림(dispatch·running 표식·영수증 소실, execution-ownership/v1의 lease 레코드는 그대로) / T5: 새 Phase-2 run이 S08 검사를 통과해 소유권을 확인하고 시작을 시도
- 검출 검사: LS-03, LS-07
- 기대 결과: A1 ancestry 검사(P2-A1-R3)는 통과하나 lease가 다른 실행 시도의 소유이고 outcome이 없으므로 시작·재개 금지, EXECUTION_UNCERTAIN 분류.
- 결과 상태: plan_state=EXECUTION_UNCERTAIN, product_started_by_new_run=False, approval_reuse_allowed=False, automatic_resume=False
- 설계 참조: contracts/c1-r2a-execution-ownership-lease-contract.json, OL-04, OL-05, OL-07

### CE-03 — A2 필수 고정점 이후의 원장 회귀

- 대상 지적: C1R1-N01
- 설정: A2가 모든 후보 영수증을 포함한 head를 고정
- 변조·트리거: 현재 head를 A2.last_trusted_head_oid의 조상(예: C_consume)으로 되돌림
- 검출 검사: P2-A1-R3, P2-A1-R10, P1-R3
- 기대 결과: 최신 앵커(A2)의 head가 현재 head의 조상이 아니므로 ROLLBACK_DETECTED·차단.
- 결과 상태: recovery_status=ROLLBACK_SUSPECTED, ledger_read_only_block=True, executor_recovery_allowed=False
- 설계 참조: contracts/c1-r2a-anchor-cadence-contract.json, AC-05, freshness_scope.guaranteed_detection

### CE-04 — 소비 요청 경쟁 — 두 Phase-1 run이 동시에 CRR을 생성

- 대상 지적: C1R1-N01
- 설정: 동일 승인·execution_id에 두 Phase-1 run이 동시에 진입
- 변조·트리거: 두 run 모두 S05 CRR create-only CAS를 시도
- 검출 검사: CR-IND-1, P1-R7
- 기대 결과: 한 run만 CRR 생성 성공. 패배한 run은 CRR 존재·CRO 부재(IN_DOUBT)를 보고 소비 시도 없이 종료. CRR 소유자(requester_identity 일치)만 S06 진행 가능.
- 결과 상태: crr_created=1, consumption_attempts_by_loser=0, loser_state=IN_DOUBT_BLOCKED
- 설계 참조: contracts/c1-r2a-in-doubt-request-and-recovery-contract.json, RG-09

### CE-05 — 소비 커밋 응답 유실 — CRR은 있고 CRO가 없다

- 대상 지적: C1R1-N01
- 설정: S05 CRR 성공 후 S06 소비 커밋 호출의 응답을 받지 못하고 VM-1 종료
- 변조·트리거: 다음 run 또는 판독자가 소비 상태를 판정
- 검출 검사: CR-IND-1, P1-R7
- 기대 결과: CRO 부재 → IN_DOUBT. 자동 재소비·자동 재시도 0. HK가 해소 레코드로 CONFIRMED_CONSUMED/CONFIRMED_NOT_CONSUMED 판정.
- 결과 상태: consumption_state=IN_DOUBT, automatic_retry=False, recovery_authority=HK_ONLY
- 설계 참조: contracts/c1-r2a-in-doubt-request-and-recovery-contract.json, RG-01, RG-02

### CE-06 — 부분 실행 소실 — 후보 1 영수증 이후 원장이 후보 1 이전으로 회귀(A2 이전, lease 존재)

- 대상 지적: C1R1-N01
- 설정: 후보 1 VERIFIED·영수증 커밋, A2는 아직 선택 시점이라 미작성, EOL lease HELD
- 변조·트리거: ledger/v1를 C_consume로 회귀(후보 1 영수증·RUNNING 표식 소실) / 새 Phase-2 run_attempt(run_attempt+1)이 시작을 시도
- 검출 검사: LS-03, LS-07
- 기대 결과: lease 소유자 불일치(run_attempt 증가) 및 outcome 부재 → 시작·재개 금지, EXECUTION_UNCERTAIN.
- 결과 상태: plan_state=EXECUTION_UNCERTAIN, product_started_again=False, automatic_resume=False
- 설계 참조: contracts/c1-r2a-execution-ownership-lease-contract.json, OL-02, OL-05

### CE-07 — 후보 1 시작 표식 소실, lease만 남은 상태에서 새 실행 시도

- 대상 지적: C1R1-N01
- 설정: 후보 1 RUNNING 표식 영속 직후 원장이 RUNNING 이전 상태로 회귀, lease HELD·outcome 부재
- 변조·트리거: 새 Phase-2 run이 S08→S09를 시도
- 검출 검사: LS-07, LS-03
- 기대 결과: lease 존재·outcome 부재 → 착수 여부 미확인 → 새 시작 금지, EXECUTION_UNCERTAIN.
- 결과 상태: new_product_start=False, plan_state=EXECUTION_UNCERTAIN, approval_consumed=True
- 설계 참조: contracts/c1-r2a-execution-ownership-lease-contract.json, OL-05

### CE-08 — lease 취득 직후(DISPATCH_MARKED 이전) VM-2 소실

- 대상 지적: C1R1-N01
- 설정: EOL lease 생성 성공, 원장은 AUTHORIZED 그대로, outcome 레코드 없음
- 변조·트리거: 새 Phase-2 run이 시작 시도
- 검출 검사: LS-03, LS-07
- 기대 결과: lease 소유자 불일치 → 시작 금지. HK 확인 전 EXECUTION_UNCERTAIN/BLOCKED, 자동 재시도 0.
- 결과 상태: product_started=False, automatic_retry=False, approval_consumed=True
- 설계 참조: contracts/c1-r2a-execution-ownership-lease-contract.json, OL-04, OL-05

### CE-09 — 후보 2 완료 후 후보 3 GO 직전 승인 만료

- 대상 지적: C1R1-N01, C1R1-N03
- 설정: 후보 1·2 VERIFIED(영수증 존재), plan RUNNING, lease 보유
- 변조·트리거: 후보 3 Candidate Eligibility/GO 시점에 valid_window 만료 확인
- 검출 검사: CHK-EX-03, CHK-EX-04
- 기대 결과: 후보 3 BLOCKED(APPROVAL_REVOKED_OR_EXPIRED), 후보 4 NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, plan RUNNING→RESULT_CAPTURED→BLOCKED. 승인은 소비 상태 보존·재사용 금지.
- 결과 상태: candidate_3=BLOCKED, candidate_4=NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, plan_state=BLOCKED, approval_consumed=True, approval_reuse_allowed=False
- 설계 참조: contracts/c1-r2a-expiry-revocation-contract.json, P-5

### CE-10 — 후보 2 RUNNING 중 승인 철회

- 대상 지적: C1R1-N01, C1R1-N07
- 설정: 후보 2 RUNNING(child 실행 중), HK가 revocations/<approval_record_id>.json 커밋
- 변조·트리거: supervisor가 철회를 관찰
- 검출 검사: CHK-EX-04, CHK-EX-05
- 기대 결과: 진행 후보는 kill 없이 유한 timeout 내 종료·결과를 증거로만 기록, 후보 3·4 시작 금지, plan RUNNING→RESULT_CAPTURED→BLOCKED.
- 결과 상태: candidate_2_classification=COMPLETED_UNDER_REVOKED_OR_EXPIRED_APPROVAL_EVIDENCE_ONLY, candidate_3_4=NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, plan_state=BLOCKED
- 설계 참조: contracts/c1-r2a-expiry-revocation-contract.json, P-6

### CE-11 — 실패 후 GitHub Actions Re-run(run_attempt 증가)으로 재개 시도

- 대상 지적: C1R1-N01
- 설정: Phase-2 run이 실패·lease HELD 상태
- 변조·트리거: 같은 workflow run의 실패한 job을 Re-run
- 검출 검사: LS-02, LS-03
- 기대 결과: owner_identity (run_id, run_attempt) 불일치 → 시작·재개 거부. 자동 재개 0.
- 결과 상태: product_started_again=False, automatic_resume=False
- 설계 참조: contracts/c1-r2a-execution-ownership-lease-contract.json, AR-02

### CE-12 — 후보 1 실패 후 후보 2 자동 진행 / 후보 2부터 시작 시도

- 대상 지적: C1R1-N03
- 설정: 후보 1 FAILED(또는 NOT_RUN 상태)
- 변조·트리거: 후보 2 Eligibility·Dispatch 시도
- 검출 검사: CHK-CG-04, CHK-CG-05
- 기대 결과: 이전 후보 VERIFIED 조건 불충족·failure_policy 발동 → 후보 2 NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, 자동 진행 0.
- 결과 상태: candidate_2=NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE, auto_progress=False
- 설계 참조: contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json, INV-P4, INV-P5

### CE-13 — 후보 1 정상 경로 — 상태 시점 분리(순차 통과) 입증

- 대상 지적: C1R1-N03, C1R1-N07
- 설정: S09 완료: plan DISPATCH_MARKED, lease HELD
- 변조·트리거: 정상 순서로 Candidate Eligibility → Dispatch → Running을 진행하며 각 단계의 상태를 확인
- 검출 검사: CHK-CG-01, CHK-CG-02, CHK-CG-03
- 기대 결과: Eligibility는 plan_state=AUTHORIZED/DISPATCH_MARKED에서 통과하고, Dispatch로 DISPATCH_MARKED 영속, Running에서 DISPATCH_MARKED→RUNNING 전이 후 GO_SENT·state_is_running 등 8개 불변조건이 통과한다. 어느 단계도 다른 단계의 상태 조건과 충돌하지 않는다.
- 결과 상태: stage_result=PASS_SEQUENTIAL, simultaneous_conflict=False
- 설계 참조: contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json, INV-P6

### CE-14 — 후보 2~4에서 공통 GO 조건 재평가 누락 — fence epoch 변경(또는 앵커 충돌) 후 후보 3 GO 시도

- 대상 지적: C1R1-N03
- 설정: 후보 1·2 VERIFIED, plan RUNNING
- 변조·트리거: HK 복구 앵커로 ownership_epoch가 증가된 뒤 후보 3 GO 시도(또는 동일 시점에 앵커 충돌 발견)
- 검출 검사: LS-04, CHK-CG-01
- 기대 결과: STALE_FENCE/앵커 충돌로 후보 3 BLOCKED. 공통 GO 조건은 후보마다 새로 평가되어야 한다(INV-P7).
- 결과 상태: candidate_3=BLOCKED, common_go_conditions_reevaluated=True
- 설계 참조: contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json, CG-01, CG-03, INV-P7

### CE-15 — 상충 앵커(같은 anchor_seq, 다른 내용) 또는 더 낮은 anchor_seq 앵커 등장

- 대상 지적: C1R1-N01
- 설정: A1(anchor_seq=1)이 고정된 상태
- 변조·트리거: iaas-anchors에 같은 anchor_seq=1의 다른 내용 앵커 또는 anchor_seq=0.5에 해당하는 앵커가 추가됨
- 검출 검사: P1-R1, P2-A1-R1, P2-A1-R10
- 기대 결과: ANCHOR_CONFLICT → 실행자 fail-closed 차단, HK 전용 해소.
- 결과 상태: blocked=True, recovery_authority=HK_ONLY
- 설계 참조: contracts/c1-r2a-anchor-cadence-contract.json, AC-03

### CE-16 — 소비 커밋 성공 직후 CRO 기록 전 VM-1 소실

- 대상 지적: C1R1-N01
- 설정: S06 소비 커밋 C_consume 성공·readback 완료, CRO 미기록 상태에서 VM-1 소실
- 변조·트리거: 다음 판독자가 소비 상태를 판정
- 검출 검사: CR-CON-1, P1-R7, P1-R6
- 기대 결과: ledger에 approvals/<id>.json과 일치하는 CRR(request_id)이 있으므로 CR-CON-1이 먼저 적용되어 CONSUMED_CONFIRMED. 재소비는 P1-R6/P1-R7에서 차단. CRO 부재는 IN_DOUBT로 오분류하지 않는다.
- 결과 상태: consumption_state=CONSUMED_CONFIRMED, reconsumption_blocked=True
- 설계 참조: contracts/c1-r2a-in-doubt-request-and-recovery-contract.json, derived_consumption_state

### CE-17 — S08 VM-2 RV-30 불일치 — 이미 소비된 승인은 보존·재사용 절대 금지, 제품 미시작 (C1R1-N07)

- 대상 지적: C1R1-N07
- 설정: S06 소비 커밋 + CRO=CONSUMED_COMMITTED / S07 A1 고정 / S08 VM-2 생성 후 RV-30 재검증에서 실제 L3 보호 실패
- 변조·트리거: supervisor가 DISPATCH_ELIGIBLE=false 판정
- 검출 검사: P2-RV-01, CHK-FP-01
- 기대 결과: 제품 시작 0, plan AUTHORIZED→BLOCKED, failure receipt 기록. approval_consumed=true 유지, product_started=false, automatic_retry=false, approval_reuse_allowed=false. 재시도는 새 HK-D7 승인으로만.
- 결과 상태: plan_state=BLOCKED, approval_consumed=True, product_started=False, automatic_retry=False, approval_reuse_allowed=False
- 설계 참조: contracts/c1-r2a-failure-preservation-contract.json, S08

