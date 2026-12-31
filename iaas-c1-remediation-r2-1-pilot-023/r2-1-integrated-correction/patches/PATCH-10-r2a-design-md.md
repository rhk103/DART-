# PATCH-10 — R2-A 통합 설계 문서(MD) 문구 정정 (C1R2-N02 · C1R2-N03 · C1R2-N01)

| 항목 | 값 |
|---|---|
| 대상 원본(읽기 전용, 무수정) | `downloads/iaas-c1-r2-a-sequence-ledger-20261231/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` (343줄, 34,541 B, sha256 `c2310fb170b5d885aac61c5704f6cc37bfcdae7df485d4d14a6b0294a1a0b798`) |
| 연결 지적 | C1R2-N02 (Critical), C1R2-N03 (High), C1R2-N01 (High) |
| 성격 | 계약 JSON 정정(PATCH-03~06)과 같은 문장을 MD 본문에도 반영하는 교체 명세. MD 원본 파일은 수정하지 않는다. |

## 교체 1 — L104 (3자격 표의 PRODUCT_START_ALLOWED 행)

원문:

```text
| `PRODUCT_START_ALLOWED` | S09–S10 (후보별) | VM-2 | 특정 후보 프로세스를 지금 spawn·GO 해도 되는가 | 해당 후보 미시작·BLOCKED |
```

교체:

```text
| `PRODUCT_START_ALLOWED` (= `CANDIDATE_PRESTART_ALLOWED`) | S10 (후보별, child fork 직전) | VM-2 | 특정 후보 프로세스를 지금 생성(child fork)해도 되는가 — GO 전달이 아니다 | 해당 후보 미시작(child fork 0)·BLOCKED |
| `GO_RELEASE_ALLOWED` | S10 (후보별, child 준비·RUNNING 영속 후 GO 신호 직전) | VM-2 | 실제 제품 실행 신호를 보내도 되는가 | GO 신호 0, 후보 BLOCKED |
| `GO_RECORD_ACCEPTED` (사후) | S10 (GO_SENT 영속 후) | VM-2 | GO 사후 영속·소유권·기록이 정상인가 | plan EXECUTION_UNCERTAIN, product_started=UNKNOWN |
```

## 교체 2 — L133~L141 (PRODUCT_START_ALLOWED 논리곱 블록)

원문(133~141행):

```text
**PRODUCT_START_ALLOWED** (후보별, 후보 k GO 직전):

```
DISPATCH_ELIGIBLE ∧ APPROVAL_CONSUMPTION_DURABLE ∧ DISPATCH_MARK_DURABLE
∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ NO_REVOCATION_OR_EXPIRY
∧ CONSUMPTION_ANCHOR_CONFIRMED ∧ CANDIDATE_ELIGIBILITY_PASSED
∧ CANDIDATE_DISPATCH_PERSISTED ∧ CANDIDATE_NEVER_STARTED_BEFORE
∧ GO_INVARIANTS_VERIFIED
[∧ PRIOR_CANDIDATES_TERMINAL_SUCCESS  (k>1)]
```
```

교체(R2.1):

```text
**CANDIDATE_PRESTART_ALLOWED = PRODUCT_START_ALLOWED** (후보별, child fork 직전, 사전 시작 자격):

```
DISPATCH_ELIGIBLE ∧ APPROVAL_CONSUMPTION_DURABLE ∧ DISPATCH_MARK_DURABLE
∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ NO_REVOCATION_OR_EXPIRY
∧ CONSUMPTION_ANCHOR_CONFIRMED ∧ CANDIDATE_ELIGIBILITY_PASSED
∧ CANDIDATE_DISPATCH_PERSISTED ∧ CANDIDATE_NEVER_STARTED_BEFORE
[∧ PRIOR_CANDIDATES_TERMINAL_SUCCESS  (k>1)]
```

**GO_RELEASE_ALLOWED** (후보별, child 준비·RUNNING 영속 후, GO 신호 직전):

```
CANDIDATE_PRESTART_ALLOWED ∧ CHILD_PREPARED_OBSERVED ∧ RUNNING_RECORD_PERSISTED
∧ GO_NOT_YET_SENT ∧ COMMON_GO_CONDITIONS_REVALIDATED(CG-01~CG-12)
∧ NO_REVOCATION_OR_EXPIRY ∧ EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN ∧ INV_D03
```

**GO_RECORD_ACCEPTED** (사후 조건 — GO_SENT 영속 이후):

```
CHILD_START_OBSERVED ∧ RUNNING_RECORD_PERSISTED ∧ GO_SENT_RECORD_PERSISTED ∧ GO_INVARIANTS_VERIFIED
```
```

## 교체 3 — L147 (GO_INVARIANTS_VERIFIED 설명 문단)

원문:

```text
> `GO_INVARIANTS_VERIFIED`는 GO_SENT **이후** R8.1 `_verify_persistent_go_record()`가 영속 기록을 재조회해 검증하는 8개 불변조건이다 — Candidate Running 단계 전용이며, Eligibility/Dispatch의 허용 상태와 같은 시점 조건이 아니다(§7).
```

교체:

```text
> `GO_INVARIANTS_VERIFIED`는 GO_SENT **이후** R8.1 `_verify_persistent_go_record()`가 영속 기록을 재조회해 검증하는 8개 불변조건이다 — 사후 조건이며 어떤 사전 자격의 원소도 아니다(§7). R2.1에서 `PRODUCT_START_ALLOWED`(사전 시작 자격)의 논리곱에서 제거했고 `GO_RECORD_ACCEPTED`로만 연결한다(C1R2-N02). 실패 시 `approval_consumed=true`·`approval_reuse_allowed=false`·`automatic_retry=false`를 보존하고 `product_started`는 실측 전 UNKNOWN, plan은 EXECUTION_UNCERTAIN이다.
```

## 교체 4 — L266~L270 (§7 후보 4단계 표)

원문 268~270행(헤더 L266, 구분 L267):

```text
| Candidate Eligibility | `AUTHORIZED`,`DISPATCH_MARKED` / `RUNNING` | `PENDING` | CHK-CG-01·04·05·06 | 없음(읽기 전용) |
| Candidate Dispatch | `AUTHORIZED` / `RUNNING` | `PENDING`,`GO_ALLOWED` | CHK-CG-02·01 | 후보1: `AUTHORIZED→DISPATCH_MARKED` + GO_ALLOWED + dispatch record / k>1: GO_ALLOWED + dispatch record |
| Candidate Running | `DISPATCH_MARKED` / `RUNNING` | `GO_ALLOWED` | CHK-CG-02·03·07 | child spawn → 후보1 `DISPATCH_MARKED→RUNNING`(child_pid) / k>1 substate→RUNNING → GO_SENT → GO 불변조건 8 재조회 |
```

교체(R2.1):

```text
| Candidate Eligibility | `AUTHORIZED`,`DISPATCH_MARKED` / `RUNNING` | `PENDING` | CHK-CG-01·04·05·06 | 없음(읽기 전용). **후보 1은 S09에서 1회만 평가**(S10 재평가 금지), 후보 2~4는 S10 |
| Candidate Dispatch | `AUTHORIZED` / `RUNNING` | `PENDING`,`GO_ALLOWED` | CHK-CG-02·01 | 후보1: S09에서 `AUTHORIZED→DISPATCH_MARKED` + GO_ALLOWED + dispatch record(단일 지점) / k>1: S10에서 GO_ALLOWED + dispatch record. 후보당 정확히 1회, 중복 시 DISPATCH_ALREADY_PERSISTED |
| Candidate Running | `DISPATCH_MARKED` / `RUNNING` | `GO_ALLOWED` | CHK-CG-02·03·07·09·10·11 | CANDIDATE_PRESTART_ALLOWED 평가 → child fork → RUNNING(child_pid) 영속 → GO_RELEASE_ALLOWED 평가 → GO 신호 → GO_SENT 영속 → GO 불변조건 8 재조회(사후) → GO_RECORD_ACCEPTED |
```

## 교체 5 — §4 A2 행 (L205~L210 부근, anchor cadence 표)

원문 A2 행의 `seq 2` 표기와 "DURABLE GO 직후; 후보 1~3 영수증 직후(후보별 최대 1회)" 문구는 R2.1에서 다음으로 바꾼다:

- A2의 `anchor_seq`는 고정 2가 아니라 **발행 시점의 전역 다음 순번**이다(A0=0, A1 다음 첫 A2=다음 번호 …). 종류별 고정 순번은 없다.
- 선택 A2의 사유별 사전조건: `FIRST_DISPATCH_FIXED`(S09 dispatch record 포함), `CANDIDATE_PROGRESS`(해당 후보 receipt), `PRE_FINAL_ACCEPTANCE`(필수), `RECOVERY_RESOLUTION`(해소 대상 레코드; A1 앞설 수 있음). 정본: `contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json`.

## 교체 6 — L214~L220 (최신성 보장/비보장 절 — N01)

원문 "보장하지 않음" 목록 끝에 다음 항목을 추가한다:

```text
- R2.1 L-A2: 공통 저장소(iaas-evidence 전체) 회귀는 최신 앵커의 evidence_repo_ref_snapshot(HK_RSC, iaas-anchors)과 HSA-P1/HSA-P2(iaas-approvals) 대조로 탐지·차단한다. 독립 기록이 없거나 읽을 수 없으면 fail-closed로 차단한다. 정본: contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json.
```
