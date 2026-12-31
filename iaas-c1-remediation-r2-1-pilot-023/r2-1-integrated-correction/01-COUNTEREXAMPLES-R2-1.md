# 01 — R2.1 직접 관련 반례 시험 케이스 (C1R2-N01 ~ N06)

정적 시나리오다. 실제 제품·실제 원장·실제 조직 시험 결과가 아니다(실행 0).
Astra Round 3 §14.1이 요구한 하위 사례 11개(CE-01b, CE-02b, CE-13b, CE-13c, CE-13d, CE-15b, CE-15c, EC-12b, EC-12c, GC-02b, GC-02c) 전부와, R2.1이 추가한 3건(CE-01c, CE-01d, CE-02c)을 포함한다.
각 행의 "검증"은 `verify_r2_1_integrated.py`의 검사 ID와 `evidence/verification-result.json` 결과를 가리킨다(전건 PASS).

## 1. C1R2-N02 — 사전 시작 자격·GO·사후 검증 / dispatch 유일성

### CE-13b — 최초 정상 후보의 선행 조건이 사후 증거 없이 충족 가능

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N02 |
| 입력 | PRE-A SATISFIED · HK-D7 유효 · S06 소비 완료 · S07 A1 확인 · S08 RV-30 통과·`DISPATCH_ELIGIBLE=true` · S09 lease 취득·후보 1 Eligibility·Dispatch 완료(`DISPATCH_MARKED`, 후보 1 `GO_ALLOWED`, dispatch record 영속) · child 없음 · `GO_SENT` 없음 · `GO_INVARIANTS_VERIFIED` 없음 |
| 적용 | R2.1 `CANDIDATE_PRESTART_ALLOWED`(= `PRODUCT_START_ALLOWED`) all_of 10원소 |
| 기대 | `PRODUCT_START_ALLOWED = true`(fork 허용). R2 원본에서는 `GO_INVARIANTS_VERIFIED` 원소 때문에 false/UNKNOWN → 정상 시작 차단(순환). |
| 오출력(R2 원본) | 정상 경로인데 `PRODUCT_START_ALLOWED=false 또는 UNKNOWN` → 후보 1 미시작 |
| 검증 | `B-01`(R2.1 그래프 순환 0) · `B-NEG-01`(R2 원본 모델 순환 검출) · `B-02`(생산 ordinal < 평가 ordinal 위반 0) · `B-04` |

### CE-13c — 이미 dispatch된 첫 후보에 대한 중복 dispatch 0

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N02 |
| 입력 | S09 완료 직후: 후보 1 `GO_ALLOWED`, dispatch record `dispatch/<execution_id>/1-<candidate_id>.json` 존재. S10 진입 |
| 적용 | R2.1 S10 entry gate("후보 1 Eligibility·Dispatch를 재평가·재영속하지 않는다") + `uniqueness_invariant` + create-only CAS |
| 기대 | S10은 후보 1 `CANDIDATE_RUNNING`(substate `GO_ALLOWED`)부터. 후보 1 dispatch 전이 총 1회. 같은 후보에 두 번째 `CANDIDATE_DISPATCH`나 `GO_SIGNAL`을 시도하면 `DISPATCH_ALREADY_PERSISTED`로 거부(상태 변경 0). |
| 오출력(R2 원본) | S10이 후보 1 Eligibility를 다시 평가하며 substate `PENDING`을 요구 → 이미 `GO_ALLOWED`인 후보를 PENDING으로 오판하거나 dispatch를 다시 영속할 해석 → 중복 dispatch 가능 |
| 검증 | `B-05`(후보별 dispatch 1회, 후보 1 stage=S09) · `B-NEG-02`(중복 모델에서 2회 검출) · `B-08`(패치 적용 시퀀스 뷰) · `B-07` |

### CE-13d — GO 사후 검증 실패 시 실제 실행 여부 보존

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N02 |
| 입력 | 후보 1: `PRODUCT_START_ALLOWED=true` → fork → RUNNING 영속 → `GO_RELEASE_ALLOWED=true` → GO 신호 → `GO_SENT` 영속 후 8개 불변조건 재조회 중 `go_sent_child_pid_matches=false` |
| 적용 | `GO_RECORD_ACCEPTED` all_of 실패 → `if_false` |
| 기대 | `approval_consumed=true`, `approval_reuse_allowed=false`, `automatic_retry=false`, `product_started=UNKNOWN`(실측 전 false로 채우지 않는다), plan `EXECUTION_UNCERTAIN`, 후보 substate `BLOCKED`+classification `EXECUTION_UNCERTAIN`, 자동 재개 0, HK 전용 해소. R8.1 8불변조건은 삭제·약화 없음. |
| 오출력(R2 원본) | 같은 실패를 "제품 시작 자격 false"로 처리하면 사후 조건이 사전 자격인 순환이 남아 실행 여부 보존 규칙과 충돌 |
| 검증 | `B-01` · `B-04` · `B-06` · `G-04`(R2-A failure-preservation F-01/불변식과 필드 일치) |

## 2. C1R2-N03 — 앵커 종류와 전역 고유 순번

### CE-15b — 정상적인 연속 A2 기록은 고유 순번으로 수락

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N03 |
| 입력 | `A0_GENESIS seq0` → `A1 seq1` → `A2 FIRST_DISPATCH_FIXED seq2` → `A2 CANDIDATE_PROGRESS(subject 1) seq3` → `A2 PRE_FINAL_ACCEPTANCE seq4` → `A3_FINAL seq5` (payload 모두 상이) |
| 적용 | `validate_anchor_seq` VR-01~09 |
| 기대 | 유효(errors 0). 두 번째·세 번째 A2가 서로 다른 전역 순번을 받아 충돌하지 않는다. |
| 오출력(R2 원본) | 두 A2 모두 `anchor_seq=2` → AC-03 동일 (ledger, seq) 상이 내용 → `ANCHOR_CONFLICT` 오판 |
| 검증 | `D-01` · `D-02` |

### CE-15c — 실제 동일 순번·상이한 내용만 충돌 판정

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N03 |
| 입력 | `A0 seq0` → `A1 seq1` → `A2 FIRST_DISPATCH_FIXED seq2(payload p2)` + `A2 CANDIDATE_PROGRESS seq2(payload px)` → 이후 |
| 적용 | AC-03_R2_1 |
| 기대 | `ANCHOR_CONFLICT` — fail-closed, HK 전용 해소. 같은 seq·같은 payload는 재열람(충돌 아님). |
| 오출력 | 충돌이 아니라고 통과시키면 회귀·이중 고정을 놓친다 |
| 검증 | `D-NEG-01`(고정 seq 두 A2, 간격, A3 선행, A1 중복, 사유 불일치 각각 거부) · `D-NEG-02`(R2 원본의 'A2 seq=2 고정 + A2 다중 발급' 동시 성립 재현) |

### CE-15d (보강) — 복구 해소 A2가 A1보다 앞서는 정상 예

| 항목 | 값 |
|---|---|
| 입력 | `A0 seq0` → `A2 RECOVERY_RESOLUTION seq1`(소비 결과 미확정 해소) → `A1 seq2` → `A2 PRE_FINAL_ACCEPTANCE seq3` → `A3 seq4` |
| 기대 | 유효. AC-09의 "A1은 `RECOVERY_RESOLUTION`이 아닌 A2보다 먼저" 규칙으로 허용. |
| 검증 | `D-01`(recovery_example_sequence errors 0) |

## 3. C1R2-N01 — 공통 저장소 회귀와 미확인 재개 금지

### CE-01b — 소비·소비 요청 기록 동시 미확인(직접 반례 A)

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N01 |
| 입력 | HSA-P1(`pre_assigned_consumption_request_id=R1`, `single_consumption_attempt=true`)이 `iaas-approvals`에 존재. iaas-evidence는 저장소 전체 복원으로 `ledger/v1`·`consumption-requests/v1`이 모두 소비 이전 정상 상태로 관측(CRR·CRO·소비 레코드 없음), A1 없음. 두 브랜치 내부 정합성 검사는 정상. |
| 적용 | DER-01 → `CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT` |
| 기대 | `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → **BLOCKED(소비 0, 실행 0), 자동 재소비 0**, HK 전용 해소. |
| 오출력(R2 원본) | 두 브랜치 내부 정합성 모두 정상이므로 새 run이 같은 승인을 다시 소비(이중 소비) |
| 검증 | `C-01` · `C-02` · `C-03` · `C-04` · `C-NEG-01` · `C-05` |

### CE-02b — A1 이후 원장·소유권 공통 미확인(직접 반례 B)

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N01 |
| 입력 | A1(`iaas-anchors`) 존재. HSA-P2(`execution_id=E1`, `phase2_run_id=P2a`, `ownership_epoch=1`)가 `iaas-approvals`에 존재. iaas-evidence는 A1 수준 상태로 관측 — EOL lease 없음, dispatch record 없음, 후보 영수증 없음 |
| 적용 | DER-03 → `PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT` |
| 기대 | `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → **BLOCKED(시작 0), 재개 금지**, EXECUTION_UNCERTAIN 보존, HK 전용 해소. 다른 run·re-run은 HSA-P2의 `phase2_run_id` 불일치(DER-04)로도 차단. |
| 오출력(R2 원본) | A1·현재 원장·EOL이 모두 겉보기 정상인 과거 상태이므로 새 run이 같은 execution을 다시 시작(이중 실행) |
| 검증 | `C-01` · `C-02` · `C-03` · `C-04` · `C-05` |

### CE-01c — 최신 앵커 RSC보다 아래로 세 브랜치 동시 되감기

| 항목 | 값 |
|---|---|
| 입력 | 최신 앵커(A1/A2)의 `evidence_repo_ref_snapshot`에 `consumption-requests/v1=head X`, `execution-ownership/v1=head Y`가 기록됨. 현재 두 ref가 소실되었거나 X·Y의 조상·동일이 아님 |
| 적용 | RSC-V1 → DER-05 |
| 기대 | `COMMON_REPO_REGRESSION_DETECTED` → BLOCKED |
| 검증 | `C-02` |

### CE-02c — 독립 저장소 읽기 실패

| 항목 | 값 |
|---|---|
| 입력 | `CRED-HK-READER` 읽기 실패(권한 회수·네트워크 오류·응답 형식 오류·레거시 앵커에 스냅샷 필드 없음) |
| 적용 | DER-06 |
| 기대 | `INDEPENDENT_EVIDENCE_UNAVAILABLE` → fail-closed BLOCKED |
| 검증 | `C-03` |

### CE-01d — HSA-P1만 있고 Phase-1 job이 시작 전 취소된 정상 경로

| 항목 | 값 |
|---|---|
| 입력 | HK가 Phase-1 dispatch 직후 job이 runner 배정 전 취소. HSA-P1은 존재, CRR 이하 없음 |
| 적용 | DER-01(보수적 동일 판정) |
| 기대 | BLOCKED. HK가 해소 레코드(iaas-anchors)로 "미실행 확인"을 기록해야 새 시도(새 HSA-P1·request_seq+1 또는 새 승인) 가능. 시스템 자동 재개 0. |
| 검증 | `C-03` |

## 4. C1R2-N06 — 활성 시점 계약 통일

### EC-12b — 유효 manifest에서 소비 전 VM-2 입력 검증 지시 0

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N06 |
| 입력 | R2-C 원본 `execution-input-manifest.json`(445건 `PRE-A + EXECUTION_PRE_CONSUME + POST`) → `PATCH-02` 적용 뷰 |
| 기대 | 원본 445건 구형 검출(음성 대조) → 적용 뷰 445/445가 `PRE-A + S08_EXECUTION_VM_REVALIDATION + POST`, 구형 활성 0건, 다른 엔트리 필드 변경 0 |
| 오출력(R2 원본) | VM-1 시점에 제품 입력 445건 검증을 지시 → VM-1이 제품 입력을 접촉해야 하는 모순 |
| 검증 | `G-NEG-02` · `G-02` · `G-07` |

### EC-12c — PRE-A JSON과 R2-A S08 시점 일치

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N06 |
| 입력 | R2-C 원본 PRE-A JSON L1272-1294(`원장 승인 소비 → DURABLE GO`, `원장 소비 전 차단(exit 78)`, S08 0건) → `PATCH-01` 적용 뷰 |
| 기대 | `position`에 S08 포함, `revalidation_stage=S08`, `pre_consumption_revalidation_required=false`, `vm1_product_input_access_required=false`, S08 불일치 시 `approval_consumed=true`·`approval_reuse_allowed=false`·`automatic_retry=false`·`product_started=false`·`execution=BLOCKED`, 구형 활성 0건, `semantic_invariants` 6종(Astra §13.3 C) |
| 오출력(R2 원본) | 소비 전 VM-2 재검증을 지시 → 방안 A(S06 소비 후 S08 재검증)와 충돌 |
| 검증 | `G-NEG-01` · `G-01` · `G-06` · `G-05`(MD 부록) · `G-03`(R2.1 계약 0건) · `G-04` |

## 5. C1R2-N04 · N05 — 자격 범위와 수명주기

### GC-02b — 발급 전 정책 검증과 발급 후 실효 권한 검증 구분

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N05 |
| 입력 | PRE-A #27(`TR-GATE-05-PR-02`) 진행 시점에는 CRED-* 자격이 아직 발급 전(HK-D7 이전) |
| 기대 | L1(=`PRE-A-27`)은 `requires_actual_issued_credential=false`, 증거 E27-01~05(정책·발급 통제·격리 구조), 비밀값 요구 0. L2(`S04-G1`)는 HK-D7·자격 발급 이후·S04 이전에 `requires_actual_issued_credential=true`, 증거 ES04-01~05. 어느 쪽도 다른 쪽을 대신하지 않는다. #27에 실제 발급 자격을 요구하는 모델은 순서 모순으로 거부. |
| 오출력(R2 원본) | #27이 실제 발급 자격의 실효 권한을 요구 → 자격이 존재할 수 없어 영원히 충족 불가, 또는 없는 상태를 PASS로 간주 |
| 검증 | `F-01` · `F-02` · `F-NEG-01` · `F-03` · `F-04` · `F-05` |

### GC-02c — HK Reader의 2저장소 균일 읽기 권한과 설명 일치

| 항목 | 값 |
|---|---|
| 연결 | C1R2-N04 |
| 입력 | `CRED-HK-READER`: `iaas-approvals`=`contents: read`, `iaas-anchors`=`contents: read`, 나머지 `no access` |
| 기대 | 하나의 범위 그룹(`HK_APPROVAL_ANCHOR_READ_GROUP`, 저장소 2개, 균일 `contents: read`). 정본 문구 "하나의 기계 자격 = 하나의 명시적 저장소 범위 그룹 + 하나의 균일 권한 집합". 금지 표현("토큰 1개당 저장소 1개" 등) 활성 문구 0건. |
| 오출력(R2 원본 문서) | "토큰 1개당 저장소 1개"라고 설명하지만 실제 자격은 2개 저장소를 읽음 → 정책·문서 불일치 |
| 검증 | `E-01` · `E-02` · `E-03` · `E-NEG-01` · `E-04` · `E-05` |

---

## 6. 반례 → 검사 ID 요약

| 반례 | 지적 | 결과 | 검사 ID |
|---|---|---|---|
| CE-13b | N02 | PASS(정상 시작 가능) | B-01, B-NEG-01, B-02, B-04 |
| CE-13c | N02 | PASS(중복 dispatch 0) | B-05, B-NEG-02, B-07, B-08 |
| CE-13d | N02 | PASS(실행 여부 보존) | B-01, B-04, B-06, G-04 |
| CE-15b | N03 | PASS(연속 A2 수락) | D-01, D-02 |
| CE-15c | N03 | PASS(실충돌만 거부) | D-NEG-01, D-NEG-02 |
| CE-15d | N03 | PASS(복구 A2 선행) | D-01 |
| CE-01b | N01 | PASS(BLOCKED) | C-01, C-02, C-03, C-04, C-NEG-01, C-05 |
| CE-02b | N01 | PASS(BLOCKED) | C-01, C-02, C-03, C-04, C-05 |
| CE-01c | N01 | PASS(BLOCKED) | C-02 |
| CE-01d | N01 | PASS(BLOCKED·HK 해소) | C-03 |
| CE-02c | N01 | PASS(BLOCKED) | C-03 |
| EC-12b | N06 | PASS(구형 0) | G-NEG-02, G-02, G-07 |
| EC-12c | N06 | PASS(S08 일치) | G-NEG-01, G-01, G-03, G-04, G-05, G-06 |
| GC-02b | N05 | PASS(발급 전후 분리) | F-01, F-02, F-NEG-01, F-03, F-04, F-05 |
| GC-02c | N04 | PASS(2저장소 균일) | E-01, E-02, E-03, E-NEG-01, E-04, E-05 |

기존 CE-01~17(R2-A 반례)은 폐기하지 않았다. R2.1은 위 하위 사례만 추가하며, CE-13은 R2.1의 `B-01`·`B-02`가 정상 경로 전체 논리곱 대입을 계산으로 대신한다.
