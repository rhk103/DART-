# 00 — IAAS C1 R2.1 통합 정정 정본 (C1R2-N01 ~ C1R2-N06)

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.1` (권고 처분 `RETURN_FOR_NARROW_INTEGRATION_CORRECTION_R2_1` 대응) |
| 지적 범위 | Round 3 신규 6건 — **Critical 1 / High 4 / Medium 1** (정정 집계) |
| 근거 회신 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-PILOT-022-R3/reply-raw.txt` · 3,294줄 / 138,301 B · sha256 `108137ce90c954636d6433ea671031df1aa8087951ae01515f0c0e1743bd7072` · Handover v14.13 · 기준 시각 2026-12-31 17:46:36 KST |
| 게시 기준 | `Pilot-022` 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` (`rhk103/DART-`, `iaas-c1-remediation-r2-pilot-022/`) |
| R2 원본 | 3폴더 78파일 / 3,560,817 B — **읽기 전용, 무변경** (R2.1 작업 후 재해시 78/78 일치, 추가·누락 0) |
| 보존 기준선 | 905엔트리 / 44,750,230 B — **독립 재해시 0/0/0** (`evidence/preservation-905-recheck.json`) |
| 문서 성격 | R2.1 설계 정정본 — 승인 기록 아님. 구현·실측·자격 발급·조직 변경·게시 0 |
| 상태 | `approval_issued=false` · `real_execution_layer_ready=false` · `pre_a=NOT_RUN` · `hk_d7=NOT_ISSUED` · `real_product_663=NOT_RUN` · `execution=BLOCKED` · `d03_isolated=true` · `d03_mixed=false` · `iaas_only=true` |

> 이 정정본은 **전체 78개 R2 원본을 반복 제출하지 않는다.** R2 원본은 그대로 두고, 신규 6건과 직접 관련된 계약·섹션만 `contracts/`(R2.1 정본)와 `patches/`(R2 원본 대비 정확한 delta)로 관리한다. 모든 변경 파일은 Pilot-022 커밋과 R2 원본 핀을 그대로 참조한다.

---

## 1. Round 3 판정 요약과 정정 집계

- Round 3 판정: **FAIL** — "트랙 간 통합 계약의 제한적 재수정 필요".
- 기존 `C1R1-N01~N09`: CLOSED 6 / PARTIAL 3 / OPEN 0 (CLOSED 6건은 재개하지 않는다).
- 신규 6건(`C1R2-N01~N06`): 회신 첫머리·§1의 `1/3/2` 집계는 오기이며, **§18.1·§24·§26 최종 JSON 기준 `Critical 1 / High 4 / Medium 1`**이 최종 유효 집계다(`count_erratum`). 본 정정본은 최종 유효 집계를 사용한다.

| ID | 최종 심각도 | 연결 기존 항목 | 결함 | R2.1 정본 산출물 |
|---|---|---|---|---|
| `C1R2-N01` | **High** | C1R1-N01 | CRR/CRO·EOL과 원장의 공통 저장소 회귀 한계 | `contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json` · `PATCH-03/04/06/10` · `CE-01b/01c/01d/02b/02c` |
| `C1R2-N02` | **Critical** | C1R1-N03 | `PRODUCT_START_ALLOWED`의 GO 사후 불변조건 순환 및 S09/S10 첫 dispatch 중복 가능성 | `contracts/c1-r2-1-go-release-and-dispatch-contract.json` · `PATCH-04/05/06/10` · `CE-13b/13c/13d` |
| `C1R2-N03` | **High** | C1R1-N01 | A2 다중 발급과 고정 `anchor_seq` 충돌 | `contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json` · `PATCH-03/10` · `CE-15b/15c` |
| `C1R2-N04` | **Medium** | C1R1-N04 관련 | 자격 1개당 저장소 1개 표현과 HK Reader 2저장소 정책 불일치 | `contracts/c1-r2-1-credential-scope-group-contract.json` · `PATCH-07/08` · `GC-02c` |
| `C1R2-N05` | **High** | C1R1-N04 관련 | 실제 자격 생성 시점과 `PRE-A #27` 실측 경계 공백 | `contracts/c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` · `PATCH-04/06/07/09` · `GC-02b` |
| `C1R2-N06` | **High** | C1R1-N07 | R2-C의 소비 전 VM 재검증·입력 측정 지시 잔존 | `contracts/c1-r2-1-s08-timing-unification-contract.json` · `c1-r2-1-measurement-phase-mapping-contract.json` · `PATCH-01/02/09` · `EC-12b/12c` |

---

## 2. C1R2-N02 (Critical) — 사전 시작 자격 · GO 전달 자격 · 사후 영속 검증의 단일 상태표

**결함**: R2의 `PRODUCT_START_ALLOWED` 논리곱은 `GO_INVARIANTS_VERIFIED`를 원소로 갖는데, 그 검증은 child spawn·RUNNING·GO_SENT 영속 **이후**에만 가능하다. 첫 후보의 정상 시작이 순환에 빠지고, S09에서 후보 1 `GO_ALLOWED`를 만든 뒤 S10이 다시 `PENDING` Eligibility를 요구할 수 있어 dispatch가 두 번 일어날 해석이 남는다(Astra §6.2~§6.5, 회신 L630~839).

**정정** (`contracts/c1-r2-1-go-release-and-dispatch-contract.json`):

1. 명칭 고정 — `PRODUCT_START_ALLOWED`는 **사전 시작 자격(`CANDIDATE_PRESTART_ALLOWED`)의 별칭**이며 의미는 "child fork 이전 판정" 하나다. `GO_INVARIANTS_VERIFIED`는 사전 자격 논리곱에서 **제거**해 `forbidden_atoms`로 못 박았다.
2. 세 판정 분리:
   - `CANDIDATE_PRESTART_ALLOWED` (= `PRODUCT_START_ALLOWED`): S10, **child fork 직전**. `all_of` = `DISPATCH_ELIGIBLE ∧ APPROVAL_CONSUMPTION_DURABLE ∧ DISPATCH_MARK_DURABLE ∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ NO_REVOCATION_OR_EXPIRY ∧ CONSUMPTION_ANCHOR_CONFIRMED ∧ CANDIDATE_ELIGIBILITY_PASSED ∧ CANDIDATE_DISPATCH_PERSISTED ∧ CANDIDATE_NEVER_STARTED_BEFORE ∧ PRIOR_CANDIDATES_SUCCESS_IF_REQUIRED`(k>1). 모든 원소의 근거가 평가 시점 **이전**에 생산된다.
   - `GO_RELEASE_ALLOWED`: S10, **child 준비·RUNNING 영속 후, GO 신호 직전**. `CANDIDATE_PRESTART_ALLOWED ∧ CHILD_PREPARED_OBSERVED ∧ RUNNING_RECORD_PERSISTED ∧ GO_NOT_YET_SENT ∧ COMMON_GO_CONDITIONS_REVALIDATED(CG-01~CG-12) ∧ NO_REVOCATION_OR_EXPIRY ∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ INV_D03`.
   - `GO_RECORD_ACCEPTED`(사후): `CHILD_START_OBSERVED ∧ RUNNING_RECORD_PERSISTED ∧ GO_SENT_RECORD_PERSISTED ∧ GO_INVARIANTS_VERIFIED`. **R8.1 GO 8개 불변조건은 삭제·약화하지 않았고**, 평가 시점만 GO_SENT 영속 이후로 옮겼다. 실패 시 `approval_consumed=true`·`approval_reuse_allowed=false`·`automatic_retry=false`·`product_started=UNKNOWN` 보존, plan `EXECUTION_UNCERTAIN`.

3. **단일 상태표** (정상 경로):

| 순간 | plan_state | candidate_state | child_pid | GO_SENT | 사전 시작 자격 | GO 전달 자격 | 사후 검증 |
|---|---|---|---|---|---|---|---|
| Eligibility 전 | AUTHORIZED / RUNNING | PENDING | 없음 | 없음 | 미평가 | 해당 없음 | 해당 없음 |
| Eligibility 후 | AUTHORIZED / RUNNING | PENDING | 없음 | 없음 | **평가 가능**(모든 원소 근거 존재) | 해당 없음 | 해당 없음 |
| Dispatch 후 | DISPATCH_MARKED / RUNNING | GO_ALLOWED | 없음 | 없음 | 평가 가능 | 해당 없음 | 해당 없음 |
| Child 준비 후(fork+RUNNING 영속) | RUNNING | RUNNING | 관측됨 | 없음 | 통과 보존 | **평가 지점** | 미수행 |
| GO 신호 후(GO_SENT 영속) | RUNNING | RUNNING | 관측됨 | 영속 | 통과 보존 | 통과 보존 | **평가 가능** |
| Completion | RESULT_CAPTURED → VERIFIED(또는 비성공) | VERIFIED(또는 비성공) | 관측값 | 영속 | 재사용 금지 | 재사용 금지 | `GO_RECORD_ACCEPTED`로 연결 |

4. **4후보 정상 경로의 단계별 근거 존재 시점** — 계약의 `normal_path_steps`(52단계)와 `atoms.*.produced_by_event`, `gate_evaluations_normal_path`(12개 gate 평가)로 기계화했다. 검사기 `B-02`가 4후보 × 3gate × 원소 전부에 대해 `생산 ordinal < 평가 ordinal`를 계산해 위반 0을 확인한다(표는 `evidence/verification-result.json`의 `truth_table`).
5. **S09/S10 dispatch 유일성 (안 1 채택)**:
   - S09: EOL lease 취득 → 후보 1 `CANDIDATE_ELIGIBILITY`(여기서 **1회만**) → 후보 1 `CANDIDATE_DISPATCH`(`AUTHORIZED→DISPATCH_MARKED` + 후보 1 `GO_ALLOWED` + `dispatch/<execution_id>/1-<candidate_id>.json` create-only CAS + `CANDIDATE_DISPATCH_MARKED` 이벤트 + readback). **S09는 `PRODUCT_START_ALLOWED`를 평가하지 않고 child를 만들지 않는다.**
   - S10: 후보 1은 **`CANDIDATE_RUNNING`(GO_ALLOWED 진입)부터 시작** — `CANDIDATE_PRESTART_ALLOWED` 평가 → child fork → RUNNING 영속 → `GO_RELEASE_ALLOWED` → GO 신호 → GO_SENT 영속 → GO 8불변조건(사후) → `GO_RECORD_ACCEPTED` → 완료. 후보 2~4는 S10에서 Eligibility → Dispatch → Running → Completion.
   - 후보별 dispatch 전이는 정확히 1회. 두 번째 시도는 `DISPATCH_ALREADY_PERSISTED`로 거부(상태 변경·GO 신호 0).
6. **후보 2~4 선행 성공 및 공통 GO 조건**: `PRIOR_CANDIDATES_TERMINAL_SUCCESS`(직전 후보까지 전원 VERIFIED·영수증 존재·failure_policy 미발동)를 사전 시작 자격의 k>1 원소로 두고, `CG-01~CG-10`(R2 유지)에 `CG-11 COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`(N01)·`CG-12 CANDIDATE_CREDENTIAL_ISOLATION_RECHECK`(N05)를 더해 **매 후보 새로 평가**한다(INV-P7). 후보 비성공 시 `STOP_ON_FIRST_FAILURE`, 남은 후보 `NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE`.

---

## 3. C1R2-N01 (High) — 공통 저장소 회귀 신뢰 경계(L-A1 / L-A2)와 독립 최신성

**결함**: CRR/CRO(`consumption-requests/v1`)·EOL(`execution-ownership/v1`)·원장(`ledger/v1`)은 같은 `iaas-evidence` 저장소·같은 쓰기 자격·같은 관리 경계를 공유한다. 저장소 전체 재작성·복원은 세 브랜치를 함께 과거로 되돌리므로, A1 이전(반례 A)과 A1 이후(반례 B) 모두에서 같은 저장소 안에 독립 근거가 없다(Astra §5.3, 회신 L530~604).

**정정** (`contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json`):

| 수준 | 보호 범위 | 근거 |
|---|---|---|
| **L-A1** (유지) | `ledger/v1` 단일 브랜치 회귀 | 기존 A0~A3 앵커·CRR/CRO·EOL lease·P1-R/P2-A1/LS/CR 검사 |
| **L-A2** (신설) | `iaas-evidence` **전체**(3브랜치) 회귀 및 소비·Phase-2 시작 사실의 원장 외 소실 | **HK 통제 저장소에만** 두는 독립 기록 3종 + fail-closed 정책 |

- **HK_RSC** (HK Repository State Checkpoint, `iaas-anchors`, HK 전용 write): 모든 앵커 payload에 `evidence_repo_ref_snapshot`으로 포함 — `ledger/v1`·`consumption-requests/v1`·`execution-ownership/v1`의 head OID 스냅샷. `RSC-V1`: 기록된 각 ref head가 현재 ref의 조상·동일이 아니거나 ref가 없으면 `COMMON_REPO_REGRESSION_DETECTED` → BLOCKED.
- **HSA-P1** (HK Phase-1 Start Authorization, `iaas-approvals`, HK 전용 write): HK가 Phase-1 consume workflow를 dispatch할 때(= VM-1 job 시작 전) 커밋. `{approval_record_id, execution_id, execution_plan_sha256, pre_assigned_consumption_request_id, request_seq, phase1_run_id, single_consumption_attempt=true}`. VM-1의 `CRR.request_id`는 이 사전 지정 값과 **같아야 한다**.
- **HSA-P2** (HK Phase-2 Start Authorization, `iaas-approvals`): HK가 Phase-2 execute workflow를 dispatch할 때 커밋. `{execution_id, execution_plan_sha256, bound_a1_ref, phase2_run_id, ownership_epoch, single_start_authorization=true}`. 같은 execution_id에 다른 run의 HSA-P2가 있으면 `SECOND_PHASE2_START_AUTHORIZATION_CONFLICT`.
- **파생 상태**(순서대로 적용):
  - 반례 A(CE-01b): HSA-P1은 있는데 그 request_id의 CRR·CRO·소비 레코드가 전혀 없음 → `CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT` → `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → **BLOCKED, 자동 재소비 0**.
  - 반례 B(CE-02b): HSA-P2는 있는데 같은 execution_id의 EOL lease·dispatch record가 없음 → `PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT` → **BLOCKED(시작 0), 재개 금지**.
  - 읽기 실패·형식 오류·스냅샷 필드 부재 → `INDEPENDENT_EVIDENCE_UNAVAILABLE` → fail-closed BLOCKED.
  - `recovery_status != NORMAL` → AC-07 유지, 소비·시작 0.
- **미확인 상태 재개 금지 근거**(NR-01~05): HSA 기록은 iaas-evidence 전체 복원으로 지워지지 않으므로 "소비 시도 승인 사실·Phase-2 시작 승인 사실"이 원장 밖에 남는다. 독립 기록이 있는데 원장·요청·소유권 기록이 없으면 시스템은 "미실행"이 아니라 **"미확인"으로 판정**하고 차단한다. 재개는 HK 전용 해소 레코드(iaas-anchors, `ownership_epoch` 상승)로만 가능하며 이전 epoch는 `STALE_FENCE`로 거부된다(OL-07 유지).
- **자격 논리곱 편입**: `CONSUMPTION_ELIGIBLE`에 `HK_PHASE1_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`, `DISPATCH_ELIGIBLE`에 `HK_PHASE2_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`, 매 후보 GO에 CG-11.
- **남는 한계(정직)**: iaas-approvals·iaas-anchors·HK 계정까지 함께 침해하는 조직 전체 재작성은 범위 밖이다. HSA 기록은 HK의 수동 dispatch에 포함되는 절차 통제이며, 누락 시 S04/S08이 fail-closed로 차단한다. HSA-P1이 있지만 job이 시작 전 취소된 정상 경우도 보수적으로 차단되며 HK 해소 레코드로만 닫는다(CE-01d).

---

## 4. C1R2-N03 (High) — `anchor_kind`와 전역 단조 고유 `anchor_seq` 분리

**결함**: R2는 A2의 다중 발급(후보별 추가·최종 수락 전 필수·복구 해소)을 허용하면서 `anchor_seq=2`로 고정했다. 두 번째 A2는 같은 `(ledger_instance_id, anchor_seq)`에 다른 내용이므로 AC-03 충돌이 된다. 또 S09 직후 선택 A2의 사전조건("후보 영수증")은 그 시점에 존재할 수 없다(Astra §7.2~§7.3).

**정정** (`contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json`, `PATCH-03`):

- `anchor_kind ∈ {A0_GENESIS, A1_CONSUMPTION_OWNERSHIP, A2_EXECUTION_PROGRESS, A3_FINAL}` — **종류별 고정 순번 없음**.
- `anchor_seq` = `ledger_instance_id`별 **전역 유일·단조, 0부터 간격 없이 1씩** 발행 순서대로 부여. 필수 필드: `anchor_kind, anchor_seq, execution_id, checkpoint_reason, previous_checkpoint_ref, previous_receipt_sha256` + 기존 앵커 필수 10필드 + `evidence_repo_ref_snapshot`(HK_RSC).
- `AC-02_R2_1`: 단조 증가·직전 앵커 참조(종류 무관). `AC-03_R2_1`: 같은 seq·다른 payload → `ANCHOR_CONFLICT`; 같은 seq·다른 kind도 충돌; 같은 seq·같은 payload는 재열람. `AC-08`: A0 정확히 1(seq 0), A1 정확히 1, A2 1개 이상(`PRE_FINAL_ACCEPTANCE` 1개 필수), A3 정확히 1·마지막. `AC-09`: A1은 `FIRST_DISPATCH_FIXED`·`CANDIDATE_PROGRESS`·`PRE_FINAL_ACCEPTANCE` A2보다 먼저(`RECOVERY_RESOLUTION` A2는 A1보다 앞설 수 있다). `AC-10`: `CANDIDATE_PROGRESS`는 후보별 최대 1회, `FIRST_DISPATCH_FIXED`는 execution당 최대 1회.
- **선택적 고정점 정의**:
  - `FIRST_DISPATCH_FIXED`(S09 직후, 선택): 사전조건 = 원장 head에 **S09 dispatch 기록**(`DISPATCH_MARKED`+후보 1 dispatch record+`CANDIDATE_DISPATCH_MARKED`) 포함. **후보 영수증은 요구하지 않는다.**
  - `CANDIDATE_PROGRESS`(후보 1~3 영수증 직후, 선택, 후보별 최대 1회): 해당 후보 receipt 커밋.
  - `PRE_FINAL_ACCEPTANCE`(S12, 필수): 모든(또는 종결 후보까지) 영수증. 최종 수락 행 이전.
  - `RECOVERY_RESOLUTION`(HK 복구 해소 시, 필수): 해소 대상 레코드+HK 결정, A1 앞설 수 있음.
- 정상 예시: `A0(0) → A1(1) → A2 FIRST_DISPATCH_FIXED(2) → A2 CANDIDATE_PROGRESS(3) → A2 PRE_FINAL_ACCEPTANCE(4) → A3(5)`. 복구 예시: `A0(0) → A2 RECOVERY_RESOLUTION(1) → A1(2) → A2 PRE_FINAL_ACCEPTANCE(3) → A3(4)`.
- 반례: **정상 추가 A2**(서로 다른 고유 순번)는 수락(CE-15b), **실제 충돌 A2**(같은 순번·다른 내용)만 `ANCHOR_CONFLICT`(CE-15c). 검사기 `D-01`·`D-NEG-01`·`D-NEG-02`가 양성/음성 대조로 계산 확인.

---

## 5. C1R2-N04 (Medium) — 자격 = 저장소 범위 그룹 1개 + 균일 권한 집합 1개

**결함**: 상위 요약의 "토큰 1개당 저장소 1개" 표현과 실제 `CRED-HK-READER`(`iaas-approvals`·`iaas-anchors` 2개 저장소, 둘 다 `contents: read`)가 어긋난다. R2-B 계약 `design_principle`(L56)은 이미 정확했고, 설계 문서 L125의 문구가 부정확했다.

**정정** (`contracts/c1-r2-1-credential-scope-group-contract.json`, `PATCH-07`, `PATCH-08`):

- 정본 문구: **"하나의 기계 자격 = 하나의 명시적 저장소 범위 그룹(집합) + 그 집합 전체에 균일하게 적용되는 하나의 권한 집합"**.
- 범위 그룹 4종: `GITHUB_TOKEN` → `WF_REPO_READ_GROUP`{iaas-sim: contents read, actions read} · `CRED-EVIDENCE-WRITER` → `EVIDENCE_RW_GROUP`{iaas-evidence: contents read+write} · `CRED-HK-READER` → `HK_APPROVAL_ANCHOR_READ_GROUP`{iaas-approvals, iaas-anchors: contents read} · `CANDIDATE_CREDENTIAL` → 없음.
- **HK Reader 2저장소 읽기 구조**: Phase-1 검증 스텝은 approvals(승인 payload·게시 영수증·link·철회 등록부·HSA-P1)와 anchors(앵커 체인·최신 앵커·복구 해소 레코드)를, Phase-2 검증 스텝은 approvals(승인·철회 등록부·HSA-P2)와 anchors(전체 체인·RSC 스냅샷)를 읽는다. 후보 접근 0, 쓰기 시도 0. 물리 저장소 2개를 쪼개 새 자격을 만들 필요는 없다(균일 읽기 권한).
- 문서 정정: R2-B 설계 L125 1행(`PATCH-08`). 계약 쪽은 `repository_scope_groups`·`design_principle_ko` 추가(`PATCH-07`).

---

## 6. C1R2-N05 (High) — 발급 전 정책 검증 / 발급 후 실효 권한 / 실행 직전 / 종료 후 회수

**결함**: `CRED-EVIDENCE-WRITER`·`CRED-HK-READER`는 HK-D7 발급 이후에만 생성되는데, PRE-A #27은 실제 workflow 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한의 실측 기록을 요구한다. #27은 HK-D7 이전이므로 실제 발급 자격의 권한을 그 시점에 측정할 수 없다 — 발급 전·후 무엇을 어디서 검증하는지가 없다(Astra §8.5).

**정정** (`contracts/c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json`, `PATCH-07`, `PATCH-04`, `PATCH-06`, `PATCH-09`):

| 단계 | 게이트 | 시점 | 실제 발급 자격 요구 | 검증 대상 |
|---|---|---|---|---|
| **L1** | `PRE-A-27` (`TR-GATE-05-PR-02`, `pre_a_item_27_measurement`, JSON items[26] / L1164-1195) | PRE-A, HK-D7 이전 | **아니오** | 조직·저장소 권한 인벤토리(E27-01), workflow permissions 선언 대조(E27-02), 발급 통제·발급 주체 분리(E27-03), 자격별 허용 범위 정책 대조(E27-04), 후보 자격 격리 구조(E27-05) |
| **L2** | `S04-G1` (**신규**) | HK-D7·실제 자격 발급 **이후**, S04 이전 | **예** | 실제 선택 저장소 범위, 실제 부여 권한 집합, 자격 수명주기(created/expires), 대상별 읽기 접근 결과(상태코드+permissions 원문 해시), 발급 주체·실행 주체 분리, 후보 환경·supervisor 인증 자료 분리 (ES04-01~05) |
| **L3** | `S08`(RV-19·RV-20) + 매 후보 GO `CG-12` | 실행 VM·후보 GO | 예 | 후보 컨텍스트 자격 0(env 화이트리스트·읽기 불가·git helper 없음·docker socket 없음), supervisor만 root 0600 보유 |
| **L4** | `DG-6 CLOSURE EVIDENCE` | 최종 수락 또는 차단/중단 직후 | 예 | 회수·만료·잔존 확인(시각·수행자·잔존 secret 0). 누락 시 `FINAL_ACCEPTANCE_UNCONFIRMED` |

- **PRE-A #27 정확한 증거 정의**: E27-01~05가 모두 존재하고 독립 검증자 기록을 가질 때만 SATISFIED. `not_satisfied_by` = 실제 발급 토큰의 실효 권한(S04-G1 소관), 비밀값·토큰·세션·OIDC JWT, 구현 후에만 관측 가능한 런타임 값. 현재 상태 `NOT_RUN` 유지.
- **순서 모순 차단 규칙**: 발급 전 게이트에 `requires_actual_issued_credential=true`를 요구하는 계약은 순서 모순(UNSAT)으로 판정한다(검사기 `F-NEG-01`이 변조 모델에서 모순을 검출, 본 계약은 0).
- **HK-D6 결정 사항**: #27 문언을 유지하고 증거를 "발급 전 정책 검증"으로 한정 해석하며 실제 자격 검증을 `S04-G1`로 분리하는 변경. `CONSUMPTION_ELIGIBLE`에 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED` 원소 추가.

---

## 7. C1R2-N06 (High) — R2-C 활성 계약의 S08 시점 통일

**결함**: R2-A는 S06 소비 → S07 A1 → S08 VM-2 재검증으로 바꿨으나 R2-C `01-PRE-A-28-CHECKLIST-R2.json`의 `c1_execution_environment_revalidation`(L1272-1294)은 "실제 실행 VM 생성 → [이 계층] → PRE-B → 원장 승인 소비 → DURABLE GO → 제품 후보", on_mismatch "원장 소비 전 차단(exit 78)"을 유지하고 `S08` 문자열이 0건이다. 입력 manifest 445건 전부 `measurement_phase = "PRE-A + EXECUTION_PRE_CONSUME + POST"`다(Astra §13).

**정정** (`contracts/c1-r2-1-s08-timing-unification-contract.json`, `c1-r2-1-measurement-phase-mapping-contract.json`, `PATCH-01`, `PATCH-02`, `PATCH-09`):

- `PATCH-01`(PRE-A JSON, L1272-1294 객체 교체): `position` = "S06 승인 소비 → S07 HK A1 → S08 VM-2 실제 환경 재검증(RV-30) → DISPATCH_ELIGIBLE → S09/S10 제품 시작 절차", `revalidation_stage=S08`, `revalidation_vm=VM-2`, `pre_consumption_revalidation_required=false`, `vm1_product_input_access_required=false`, `sequence_id=C1-R2A-SEQ-1`. `on_mismatch` = `DISPATCH_ELIGIBLE=false` · `product_started=false` · `approval_consumed=true` 보존 · `approval_reuse_allowed=false` · `automatic_retry=false` · 기존 PRE-A 증거 수정 금지 · 계획 BLOCKED(만료·철회는 ABORTED) · `execution=BLOCKED` · HK 보고 · 새 시도는 새 HK-D7. `contract_file`/`revalidation_matrix_ref` = `r2-a-sequence-ledger/contracts/c1-r2a-phase-verification-scope-matrix.json`. `semantic_invariants` 6종 추가(Astra §13.3 C).
- `PATCH-02`(manifest 445건): `measurement_phase` = **`PRE-A + S08_EXECUTION_VM_REVALIDATION + POST`**(Astra 방법 1). 다른 엔트리 필드 변경 0, 최상위 `measurement_phase_contract_r2_1` 추가. 구형 값을 읽는 실행 로직은 거부(매핑 계약 `precedence_rule`).
- `PATCH-09`(PRE-A MD §5 부록): MD에는 구형 문구 자체가 없으므로, JSON과 같은 "현재 유효 시점"과 #27 증거 정의를 부록으로 명시.
- 과거 문구는 패치 문서·차이표에 `HISTORICAL_QUOTE_NOT_ACTIVE`로만 남는다. **활성 계약의 의미상 역행 0건**을 검사기가 계산한다(`G-NEG-01/02` 원본 검출, `G-01/02/03` 패치 적용 뷰·R2.1 계약 0건).

---

## 8. 패치·계약 목록

### 8.1 R2.1 정본 계약 (`contracts/`)

| 파일 | 지적 | 내용 |
|---|---|---|
| `c1-r2-1-go-release-and-dispatch-contract.json` | N02 | 단일 상태표·3판정·원소 생산 시점·정상 경로 52단계·12 gate 평가·S09/S10 dispatch 유일성·후보 2~4 조건 |
| `c1-r2-1-ledger-common-rollback-boundary-contract.json` | N01 | L-A1/L-A2·HK_RSC/HSA-P1/HSA-P2·파생 상태 DER-01~07·재개 금지 NR-01~05·반례 매핑 |
| `c1-r2-1-anchor-seq-and-checkpoint-contract.json` | N03 | 전역 고유 `anchor_seq`·종류 정원·사유 enum·선택적 고정점 4종·정상/복구 예시·판정 규칙 |
| `c1-r2-1-credential-scope-group-contract.json` | N04 | 범위 그룹 4종·균일성 불변식·HK Reader 2저장소 읽기 구조·문구 정정 |
| `c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` | N05 | L1~L4 단계·#27 증거 정의 E27-01~05·S04-G1 ES04-01~05·순서 모순 규칙 |
| `c1-r2-1-s08-timing-unification-contract.json` | N06 | 활성 시점·PRE-A JSON 교체 객체·measurement_phase 교체·의미상 회귀 불변조건 |
| `c1-r2-1-measurement-phase-mapping-contract.json` | N06 | 445건 구형→신형 매핑·선행 규칙·매핑 거부 값 |
| `c1-r2-1-contract-index.json` | 전체 | 계약·패치 sha256/bytes 색인, Astra `R2.1-MR-01~04` 대응 |

### 8.2 R2 원본 대비 패치 (`patches/`)

| 패치 | 대상 R2 원본 | 지적 | 내용 |
|---|---|---|---|
| `PATCH-01.json` | R2-C `01-PRE-A-28-CHECKLIST-R2.json` | N06 | `c1_execution_environment_revalidation` 교체(L1272-1294)·`semantic_invariants` 확장·`r2_1_correction` |
| `PATCH-02.json` | R2-C `execution-input-manifest.json` | N06 | `measurement_phase` 445건 교체·`measurement_phase_contract_r2_1` |
| `PATCH-03.json` | R2-A `c1-r2a-anchor-cadence-contract.json` | N03·N01 | AC-02/03 개정·AC-08~10·A2 고정 seq 제거·사유별 사전조건·선택 고정점 |
| `PATCH-04.json` | R2-A `c1-r2a-eligibility-separation-contract.json` | N02·N01·N05 | `PRODUCT_START_ALLOWED` 정정·`GO_RELEASE_ALLOWED`/`GO_RECORD_ACCEPTED`·N01/N05 원소 |
| `PATCH-05.json` | R2-A `c1-r2a-candidate-go-and-parent-invariants-contract.json` | N02 | 후보 단계 순서 분리·후보 1 S09 단일 지점·CG-11/12·CHK-CG-09~11·INV-P11/12 |
| `PATCH-06.json` | R2-A `c1-r2a-single-execution-sequence.json` | N02·N01·N05 | S09 후보 1 dispatch 단일 지점·S10 후보 1 Running부터·S04/S05 진입 조건 |
| `PATCH-07.json` | R2-B `c1-approval-and-authority-boundary.json` | N04·N05 | 범위 그룹·균일 권한·자격 수명주기 4단계 연결 |
| `PATCH-08-r2b-design-wording.md` | R2-B 설계 MD L125 | N04 | 문구 정정(1행) |
| `PATCH-09-prea-md-addendum.md` | R2-C PRE-A MD 끝 | N06·N05 | §5 활성 시점·#27 증거 정의 부록 |
| `PATCH-10-r2a-design-md.md` | R2-A 설계 MD L104·L133-141·L147·L266-270·A2 행·최신성 절 | N02·N03·N01 | 계약 JSON 정정을 MD 본문에 반영하는 교체 명세 |

각 JSON 패치는 `target_original.sha256`, op별 `expected_old_canonical_sha256`, `applied_view.sha256/bytes`를 담는다. 적용 뷰 해시는 검사기 `A-07`이 매 실행 재계산해 대조한다.

---

## 9. 통합 교차 정합성 검사 (`verify_r2_1_integrated.py`)

- 3개 트랙 전체에 적용하는 **단일 검사기**. R2 원본 3폴더·R2.1 계약·패치를 읽어 계산하며 결과값을 하드코딩하지 않는다.
- 실행 결과: **총 48검사 — 48 PASS / 0 FAIL, 음성 대조 9/9 검출, gate = PASS** (`evidence/verification-result.json`, 로그 `evidence/verification-run.log`).
- 그룹별:
  - `A_INPUT_INTEGRITY` 7 — R2 원본 78파일 재해시, R2 자체 SHA256SUMS 3종, 905엔트리/44,750,230 B 0/0/0, 경계 플래그, 민감정보 스캔 `PASS_0_HITS`, 색인 일치, 패치 적용 뷰 해시.
  - `B_N02_GO_RELEASE` 10(음성 2) — 순환 0(R2.1)/순환 검출(R2 원본 모델), 12 gate 평가 × 원소 생산 시점 위반 0, dispatch 후보별 1회/중복 모델 검출, 패치 적용 뷰 일치.
  - `C_N01_ROLLBACK_BOUNDARY` 6(음성 1) — 독립 기록 HK 저장소·기계 쓰기 불가, 공통 저장소 모델 위반 검출, RSC/HSA 규칙, DER/NR, 반례 매핑, 패치 적용 뷰.
  - `D_N03_ANCHOR_SEQ` 4(음성 2) — 정상·복구 시퀀스 수락, 충돌·간격·A3 선행·A1 중복·사유 불일치 거부, R2 원본 결함 재현, 패치 적용 뷰.
  - `E_N04_SCOPE_GROUP` 6(음성 1) — R2-B 원본 권한 행렬 균일성 실측, HK Reader 2저장소, 범위 그룹 계약, 비균일 모델 검출, 금지 문구 0건, 패치 적용 뷰.
  - `F_N05_CREDENTIAL_LIFECYCLE` 6(음성 1) — 4단계 분리, 순서, 순서 모순 모델 검출, #27 증거 정의, S04-G1 6요소, 패치 적용 뷰.
  - `G_N06_S08_UNIFICATION` 9(음성 2) — 원본 구형 검출(JSON 객체·445건), 패치 적용 뷰 구형 0, S08 실패 보존 일치, MD 부록 일치, 불변조건 6종, 매핑 계약.
- `evidence/verification-result.json`의 `truth_table`에 4후보 정상 경로 gate 평가 12행(원소 수·최대 생산 ordinal·평가 ordinal·ok)이 남는다.
- 재실행 안내: `python3 verify_r2_1_integrated.py --out /tmp/verification-result.json`처럼 다른 출력 경로를 주면 봉인된 `evidence/verification-result.json`(SHA256SUMS 대상)을 덮어쓰지 않는다. 기본 경로로 재실행하면 그 파일이 새 결과로 바뀌므로 `sha256sum -c` 대상이 달라진다.

---

## 10. HK 결정 게이트 DG-1 ~ DG-6 현황 (Round 3 판정 기준, R2.1이 바꾸지 않음)

| Gate | Round 3 판정 | R2.1 상태 | HK 결정·확인 필요 |
|---|---|---|---|
| **DG-1** 설계 확정 | CONDITIONAL | **정정 제출 완료, 결정 대기** | 방안 A(소비 후 S08 재검증·소비 소진 위험 수용) 유지 여부, N01의 HSA-P1/HSA-P2 절차·HK_RSC 필드 추가 채택, N05의 `S04-G1` 신규 게이트·#27 해석 분리(HK-D6), `/workspace/c1/` 제어 루트(제안값, 미승인), ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개 |
| **DG-2** 읽기 전용 상태 확인 | PASS(설계) | 변경 없음 | HK 선택 시 R2.1과 병행. 조직 Free 플랜·현재 권한·Actions 정책·저장소 HEAD·복구/보호 정책·사용량 읽기 전용 확보 |
| **DG-3** capability probe | CONDITIONAL | 변경 없음 | 별도 승인 전 실행 0 |
| **DG-4** 구현·반영 | CONDITIONAL | BUILD-OFFLINE 후보(구현 0) | 오프라인 구현 대상(입력 manifest 정규화·precheck runner·output guard·검증기·합성 fixture·phase 진리표)은 분리 가능, APPLY·BACKEND-CONFORMANCE 보류 |
| **DG-5** 실제 PRE-A | FAIL | **정정 반영, 실측 0** | #27 증거 정의 확정 후. PRE-A 28 = VERIFIED_READONLY 4 / NOT_RUN 24 / SATISFIED 0 유지 |
| **DG-6** 실제 승인·실행 | FAIL | **정정 반영, 차단 유지** | `HK_D7_ISSUANCE_AUTHORIZED=false`, `REAL_663_EXECUTION_AUTHORIZED=false`, `REAL_EXECUTION_LAYER_READY=false`, `EXECUTION=BLOCKED` 유지 |

---

## 11. 투명 고지 (미확정·제안값)

- **DG-1 대기**: 방안 A, HSA-P1/HSA-P2·HK_RSC, `S04-G1`, #27 해석 분리는 모두 HK 결정 대상이며 본 정정본은 채택을 선언하지 않는다.
- **제안값**: 코드 루트 `/workspace/c1/`은 Round 3에서도 미승인 제안값이다(§11.5). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로다.
- **`execution_plan_sha256=null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.1에서도 임의 값·digest를 만들지 않는다. `candidate_roster_sha256`(제출값 `509d10bb…4c56`)도 독립 재산출하지 않았다.
- **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건, Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷. 모두 HK 기존 수동 commit 흐름에 붙는다. HSA-P1이 있는데 job이 시작되지 않은 정상 취소도 보수적으로 차단되며 HK 해소 레코드로 닫는다.
- **검증 성격**: R2.1은 설계·계약·정적 검사만 했다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 78파일 외부 대조는 하지 않았고 로컬 R2 원본 폴더(읽기 전용)를 기준으로 했다.
- **R2-B 체크섬 제외 규칙**(Astra §15.6): 이 패키지의 `SHA256SUMS.txt` 제외 규칙은 `전체 파일 수 − SHA256SUMS.txt − 체크섬 검증 후 생성되는 evidence/sha256sums-check.txt`다.

---

## 12. 다음 단계 (`Pilot-023` 게시 참조)

- 게시 단위: `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` (Round 4), 상위 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.1`.
- 부모 커밋: `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` (Pilot-022). R2 원본 78파일은 재게시하지 않고 부모 커밋 핀으로 참조한다.
- 게시 대상 폴더: 본 패키지 `downloads/iaas-c1-r2-1-integrated-correction-20261231/` 전체(계약 8 + 패치 10 + 문서 4 + 검사기 + 증거 + `SHA256SUMS.txt`).
- Astra 추가 자료 요청(`R2.1-MR-01~04`) 대응은 `contracts/c1-r2-1-contract-index.json`의 `astra_request` 필드에 매핑돼 있다.
- 본 정정본은 게시·구현·실행을 승인하지 않는다. 게시는 별도 단계(Pilot-023)다.
