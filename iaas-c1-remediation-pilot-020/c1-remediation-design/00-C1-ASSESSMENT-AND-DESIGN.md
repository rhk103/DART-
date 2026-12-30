# 00 — C1 보완형 환경·PRE-A 설계 (`rhk103-iaas-lab`)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **읽기 전용 설계·실측 초안 — HK 검토용**. 승인 기록·환경 지정서·실행 권한 아님 |
| 승인 단위(제안) | `IAAS-C1-REMEDIATION-DESIGN-01`(이 설계 확정) → 후속 `IAAS-C1-REMEDIATION-BUILD-01`(C1 어댑터·워크플로 구현·합성 검증) → `IAAS-C1-PRE-A-01`(PRE-A 실측) |
| 기준 시각 | 2026-12-31 (KST) |
| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 **`PASS`**(Handover v14.10, 2026-12-30 23:03:48 KST) · HK 직접 승인 **`#180228`**(2026-12-31 00:01:37 KST, `C1 보완형`) · `IAAS-C1-REVIEW-V139` `C1 = PARTIAL`(Handover v13.9) |
| 현재 상태 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `real_product_execution_count=0` · 실제 663건 `NOT_RUN` |
| 경계 | 읽기 전용 설계·실측만. 외부 접속·SSH·GitHub API·push·설치·권한 변경·chmod **0회** · `rhk103/dart`·`D-03` 미접촉 · 추가 비용 `$0` · `C2`(자택 PC/WSL) 제외 |
| 보존 기준선 | **905엔트리 / 44,750,230 B** (`870엔트리 / 42,368,874 B` + `BRIDGE-01 R8.1 산출물 35파일 / 2,381,356 B`) — 작업 전후 무변경 확인(§6) |
| 산출물 | 이 문서 · `01-PRE-A-28-CHECKLIST.json` · `01-PRE-A-28-CHECKLIST.md` · `02-HK-DECISION-GATE.md` · `SHA256SUMS.txt` |

---

## 0. 핵심 결론

1. **C1(`rhk103-iaas-lab`)은 조건부 재사용 후보(`PARTIAL`)다.** HK `#180228` 결정으로 `C2`(자택 PC/WSL)는 제외됐고, 본 설계는 **C1 보완형**을 전제로 한다. C1은 구조적 장점(전용 Free 조직·HK 단독 관리·일회성 GitHub-hosted VM·`$0` 후보)이 있으나 **현 상태로는 실행 불가**다.
2. **5대 미충족 항목과 최소 보완 설계**:

| # | 미충족 항목 | 현 상태(C1) | 보완 설계(한 줄) |
|---:|---|---|---|
| ① | **영속 원장(Persistent Ledger)** | 일회성 runner VM과 함께 로컬 sqlite 원장 소멸 · runner 밖 영속 백엔드 없음 | **GitHub-native 영속 원장**: `rhk103-iaas-lab/iaas-evidence` 저장소 `ledger/v1` 브랜치에 CAS 커밋 기반 단일사용 원장·해시 체인·HK 앵커(§2.1) |
| ② | **`/workspace` 절대경로 의존** | 래퍼 2종 `/workspace` 참조 35·42회, `readonly_precheck.py` `WORKSPACE=/workspace`, 슬롯 12개 절대경로 | **코드·동결 자산 무수정**: C1 runner에서 prepare 단계로 `/workspace` 레이아웃을 동일 문자열로 재현·격리하고 4집합 분리 반입(§2.2) |
| ③ | **권한 독립성** | hk 단독 org·Pickle 앱 미공유 기록뿐 실제 증빙 0 | HK 단독 소유 org · HK 트리거 `workflow_dispatch` · 최소 권한 토큰 · 증거 저장소 분리 · run identity/OIDC 증빙(§2.3) |
| ④ | **HK 통제 증거 보관** | `iaas-evidence` 비어 있음 · 자동 수신 0 · HK-D1~D7 미결 | `iaas-evidence` 커밋 기반 증거(`evidence-record-v1`+SHA256SUMS)·HK 앵커·`HK-D7` 승인 레코드 발급/연결(`PRE_A → HK_D7 → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH`)(§2.4) |
| ⑤ | **L3 보호 전제조건** | L3 실측 0(`UNCONFIRMED`) · 네트워크 경계 미승인 · 자원 경계 미실측 | capability probe로 L3 가능성 실측 → 채택 또는 HK-D3 대안 위험 수용 · 신규 C1 output guard · 일회성 VM 격리(tmpfs `/tmp`·network namespace·자원 한도)(§2.5) |

3. **최소 변경 묶음** = ⓐ 조직 설정 변경 1회(`iaas-sim` 한정 Actions 허용·hosted runner 정책 확인) ⓑ 신규 자격 1개(`iaas-evidence` `contents: write` 한정 fine-grained App/PAT, 실행 job에만 주입) ⓒ `iaas-sim`에 C1 워크플로·prepare/guard/ledger 어댑터 파일 추가(신규 커밋, 동결 R8.1 파일 무수정). 모두 HK 별도 승인 대상이다.
4. **추가 비용 `$0`(전제)**: 기존 Free 조직 포함 범위 내 1 job·≤10분·추가 VM/유료 API/유료 저장소 0. 단 **실제 과금 관측은 불가(`null` 유지)**이고 포함량·정책 현황은 `UNCONFIRMED`이므로 HK UI 확인을 전제로 한다(§3).
5. **작업 단계 Phase 1~3, 예상 왕복 5~8회(Astra 정적 검토 라운드 기준; HK 승인·자원 대기 별도)**(§4).

---

## 1. 기준선과 C1 현재 상태

### 1.1 확정 사실 (원문 핀 기준)

| 항목 | 확인값 | 출처(로컬 원문) |
|---|---|---|
| BRIDGE-01 R8.1 판정 | **PASS — 합성·정적 기술 검토 종결** (Round 10, Handover v14.10) | `iaas-interop/inbox/IAAS-BRIDGE-01-R8-1-PILOT-019-R10/reply-raw.txt` 110,494 B · sha256 `1dda2dff…` |
| Case / Message / Commit | `IAAS-BRIDGE-01-R8.1-PILOT-019` · `MSG-a9942dfc9a2cdef837dc294c433ea15e` · `5773d6b64f75a1cf2f495031ee9e2eba99127dab` | 위 회신 §2.1 |
| 합성 회귀 | 244/244 PASS(제출 증거) · 기존 244 시험 ID 보존 · 신규 ID 0 · 지적 4/4 CLOSED · 신규 차단 결함 0 | BRIDGE-01 R8.1 보고서 · `test-results.json` |
| R8.1 산출물 | 35파일 / 2,381,356 B | `final-validation.json` · 로컬 재해시(§6) |
| 차기 잠정 관리 집계 | **905엔트리 / 44,750,230 B** (870 + 35, 중복 미제거·신규 동결 아님) | 위 회신 §15.2 · §17.4 |
| HK 직접 승인 | **`#180228`**(2026-12-31 00:01:37 KST) — 선택지 ① "네, C1 보완형(rhk103-iaas-lab) 환경·PRE-A 전제조건 설계 착수" | 12-31 사용자 결정 기록 |
| C1 판정 | **`C1 = PARTIAL`** — 조건부 재사용 후보, 현 상태로 실행 불가 | `iaas-interop/inbox/IAAS-C1-REVIEW-V139/reply-raw.txt` 48,230 B · sha256 `2006dfbe…` (Handover v13.9) |
| 유지 상태 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 663건 `NOT_RUN` · `D-03` 완전 분리 | 위 회신 §14.3 · §17.6 |

**BRIDGE-01이 종결한 것과 아직 아닌 것**: `BRIDGE-01 R8.1`은 실행 제어·영속 단일사용 원장·출력 보호·승인 연결의 **합성·정적 기술 범위**를 PASS로 종결했다. 실제 실행 계층 연결·HK 승인 레코드 발급·PRE-A 실측·L3 적용·663건 실행은 **아직 NOT_READY / BLOCKED**다(Astra Round 10 §14.3·§15.4).

**C1 v13.9의 핵심 지적(이번 설계의 출발점)**:
- `C1-RV-N01`(High): 실승인용 실행 계층 부재 — 합성 가드 단순 삭제가 아니라 별도 계층/어댑터 필요(이후 `BRIDGE-01`이 합성·정적 범위 구현·PASS).
- **영속 원장 미충족**: 일회성 runner 종료 시 로컬 sqlite 원장 소멸, runner 밖 영속 백엔드 없음.
- **`/workspace` 이식 문제**: 래퍼·후보·사전검사 도구·슬롯 12개 절대경로 하드코딩, 526엔트리 반입·파일 예산(30파일) 충돌.
- `C1-RV-N03`(Medium): `361+26=387`이며 `526`은 READINESS 이력 포함 **관리상 보존 집계**. 보존 집합과 실행 입력 집합을 분리해야 한다(Astra §7.2 네 집합).
- `C1-RV-N04`(Medium): Supervisor `RLIMIT_FSIZE=0`과 실제 수집기 결과 쓰기 호환성 확인 필요.
- `C1-RV-N05`(Medium): GitHub UI 상태 확인을 공통 구현의 선행 차단으로 두지 않음(병렬 정보 확보).

### 1.2 C1 기록 상태 — 전부 `UNCONFIRMED` (이번 작업에서 외부 접속 0회)

| 확인 항목(7값 + 관련) | 12-26~27 기록 인용 | 현재 상태 |
|---|---|---|
| 조직 플랜 | GitHub Free, People 1(hk 단독) | `UNCONFIRMED` |
| 조직 Actions 정책 | Disabled | `UNCONFIRMED` |
| standard hosted runner 정책 유효값 | `Disable` 체크 표시, **서버 저장 오류 이력 OPEN** | `UNCONFIRMED` |
| `iaas-sim` HEAD·파일 | 4파일 / 99,840 B / 2커밋(`ed9fe80`→`e5fd207`) | `UNCONFIRMED` |
| `iaas-evidence` 상태 | Private·Empty | `UNCONFIRMED` |
| 등록 runner 수 | 0(self-hosted 0) | `UNCONFIRMED` |
| 예산·사용량 | 예산 4 SKU `$0.00`·`Usage blocked` 화면 기록 · Free 포함 Compute `$12`/월·Artifact `500MB`(공식 문서 인용) | `UNCONFIRMED` |
| Pickle GitHub 앱의 org 접근 | 미공유(12-27 기록) | `UNCONFIRMED` |
| `iaas-sim` 원격 4파일 SHA-256 독립 검증(REPO-D02) | 미확인 잔존 | `UNCONFIRMED` |

> **구분 원칙**: 위 표는 과거 세션의 화면·문서 기록 인용이며 이번 작업의 실측이 아니다. 이번 작업은 외부 접속·GitHub API·SSH **0회**다.

### 1.3 이 설계가 바꾸지 않는 것

- 승인 레코드 발급 0 · PRE-A 실측 0 · 실제 제품 663건 실행 0 · 게이트 승격 0.
- 동결 원본·기존 산출물 수정·chmod·삭제 0 · **905엔트리 / 44,750,230 B** 무변경.
- `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 신규 호스트 미검토.
- `D-03` 완전 분리 · `rhk103/dart` 미접촉.

---

## 2. 5대 보완 항목 설계

### 2.1 ① 영속 원장 (Persistent Ledger) — 저장소·원자적 기록·백업/복구

#### 2.1.1 요구 계약 (변경 금지 기준선 — BRIDGE-01 R8.1 `bridge_ledger.py`)

`bridge_ledger.py`(102,133 B · sha256 `71134749…`)가 정의한 계약을 C1에서도 그대로 만족해야 한다.

| 요구 | 내용 |
|---|---|
| 영속 파일 | 원장은 실행별 임시 디렉터리·`/tmp`·보호 루트 **밖**의 실제 영속 저장소에 있어야 한다(EL-02, `NON_DURABLE_LEDGER_INSIDE_EXECUTION_TEMP_ROOT`·`NON_DURABLE_LEDGER_UNDER_TMP` 거부) |
| 원자적 단일사용 | 승인 1건은 최대 1회 소비(PK `approval_record_id`), 동시 소비 시 **정확히 1명만 성공**(`BEGIN IMMEDIATE` + PK), 소비 기록은 프로세스 재시작·호스트 소멸을 넘어 생존 |
| 무결성 | 승인 내용 바인딩(`approval_sha256` + `binding_sha256` of approval_record_id/execution_id/approval_sha256/candidate_id) 불일치 시 롤백 |
| append-only | `state_transitions`·`ledger_events`·`approval_consumption` UPDATE/DELETE 금지 트리거, `executions` DELETE 금지, `final_acceptance` UPDATE/DELETE 금지 |
| 재초기화 금지 | 기존 원장 재-init 거부(`LEDGER_ALREADY_EXISTS_REFUSING_REINIT`), 누락·손상 시 `LedgerFailClosedError`(fail-closed) |
| 회복 의미 | 중단·불확실 실행은 `EXECUTION_UNCERTAIN`로만 분류, 자동 재개·자동 재소비 **0**(`recover()`는 재dispatch 안 함) |
| 상태 | 11상태(REQUESTED → VALIDATED → AUTHORIZED → … → COMPLETED/ABORTED/EXECUTION_UNCERTAIN 등) · R8의 **별도 `final_acceptance` 확정 행 필수** 계약 유지 |
| 확인된 합성 시험 | `C-01`~`C-12`(중복 소비 거부·동시 소비 1승자·재시작 생존·누락/손상 fail-closed·비영속 거부·재init 거부·트리거 삭제 차단·불확실 무자동재개 등), `RC-01`~`RC-06`(승인 원본·소비 일치, 불일치 롤백, 6프로세스 경쟁 1승자 등) 전부 PASS |

#### 2.1.2 C1 구조 충돌

- GitHub-hosted runner는 **job 종료와 함께 VM이 폐기**된다 → VM 안에 만든 sqlite 원장은 소비 기록과 함께 소멸한다(재시작·재사용 차단 불변조건 성립 불가).
- GitHub Actions Artifact는 트랜잭션 저장소가 아니고 90일 보존·권한자 삭제 가능(AB-21) → 단일사용 원장 매체로 부적합. Cache도 부적합.
- C1 밖 영속 호스트(C2/C3/외부 DB)는 제외 결정(C2) 또는 신규 네트워크·비용(C3/외부 DB) 대상 → 본 설계 범위 밖.
- **따라서 C1 내부(같은 org·`$0`)에서 영속성을 확보하는 유일한 구조는 GitHub 저장소를 원장 매체로 쓰는 것이다.**

#### 2.1.3 옵션 비교

| 옵션 | 방식 | 장점 | 한계 | 판정 |
|---|---|---|---|---|
| **L-A (권고)** | `iaas-evidence` 저장소(비공개·HK 단독) `ledger/v1` 브랜치에 CAS 커밋으로 원장 기록. 실행 job은 `iaas-evidence` `contents: write` 한정 **fine-grained App/PAT**(단기 만료)로만 씀 | 증거 저장소와 같은 HK 통제 영역 · 개발자 접근 0 · CAS 원자성 · Git 이력이 영구 백업 · `$0` | **신규 기계 자격 1개 필요(현재 금지 경계 → HK 승인)** · Free private repo branch protection 지원 `UNCONFIRMED` · GitHub API 의존 | **권고** |
| L-B (차선) | `iaas-sim` 저장소에 원장 브랜치를 워크플로 `GITHUB_TOKEN`(`contents: write`)으로 갱신 | 신규 자격 **0** (워크플로 토큰 재사용) | 실행 워크플로가 코드 저장소에 쓰기 권한 → 코드·워크플로 변조 표면 증가 · 원장↔코드 분리 약함 · 같은 저장소 권한으로 증거 분리 취지 약화 | HK가 신규 자격 불허 시 차선 |
| L-C (제외) | 외부 영속 호스트/DB(C2·C3·외부 서비스) | sqlite 원장 구현 재사용 가능 | C2 제외 · 신규 네트워크·자격·비용 · C1 전제 붕괴 | 제외 |
| L-D (제외) | Artifact / cache | 추가 설정 최소 | 비트랜잭션·90일 만료·삭제 가능(AB-21) → 단일사용 소비 영속 불성립 | 제외 |

#### 2.1.4 권고 설계 (L-A) — `ledger/v1` 브랜치

**저장소·브랜치**: `rhk103-iaas-lab/iaas-evidence`(Private, HK 단독 관리)의 orphan 브랜치 `ledger/v1`. 브랜치 보호/ruleset이 가능하면 force-push·삭제 금지(가능 여부는 HK 확인 항목).

**레이아웃**:

```text
ledger/v1/
  meta.json                              # schema_version, genesis_sha256, created_at_utc
  approvals/<approval_record_id>.json    # 소비 기록(단일사용). 파일 존재 = 소비됨
  executions/<execution_id>.json         # execution_id, state, approval_sha256, binding_sha256,
                                         # candidate_id, consumer_run_identity, owner_token
  events.jsonl                           # append-only 이벤트 — 해시 체인(seq, prev_hash, event_hash)
  transitions.jsonl                      # 상태 전이 — append-only
  final_acceptance/<execution_id>.json   # 별도 확정 행(필수, R8 계약)
```

**승인 소비 레코드 필수 필드(예시 스키마 — 설계안)**:

```json
{
  "record_type": "IAAS_C1_LEDGER_APPROVAL_CONSUMPTION",
  "approval_record_id": "…",
  "execution_id": "…",
  "approval_sha256": "<64hex>",
  "binding_sha256": "<64hex of canonical(approval_record_id, execution_id, approval_sha256, candidate_id)>",
  "candidate_id": "runtime|exec_adapter|durable_mailbox|e2e_integration",
  "consumed_at_utc": "2026-…Z",
  "consumer_run_identity": {
    "repository": "rhk103-iaas-lab/iaas-sim",
    "workflow_ref": "…@<commit_sha>",
    "run_id": 0, "run_attempt": 1,
    "triggering_actor_id": 0,
    "runner_name": "…"
  },
  "prev_event_hash": "<64hex>",
  "event_hash": "<64hex>"
}
```

**원자적 단일사용 소비 프로토콜(실행 순서)**:

1. 현재 원장 head 커밋 SHA `H`와 트리 내용을 읽는다.
2. `approvals/<approval_record_id>.json`를 `H`에서 조회한다. **존재하면 `APPROVAL_ALREADY_CONSUMED`로 거부(실행 0)**.
3. 소비 레코드 + `events.jsonl` append(해시 체인) + `executions/<execution_id>.json` 상태 전이(AUTHORIZED)를 하나의 커밋으로 만든다.
4. GitHub `createCommitOnBranch`(또는 Git Data API + `PATCH refs` `force=false`)를 **`expectedHeadOid = H`** 로 제출한다. GitHub의 ref/commit CAS가 **원자적 단일 승자**를 보장한다.
5. 성공 → 커밋 SHA `C`를 받아 **readback 검증**(head==C, 파일 존재·내용·해시 체인 검증). 실패(conflict) → head 재조회; 소비 파일이 있으면 거부, 없으면 **fail-closed(`LEDGER_CAS_CONFLICT`, 자동 재시도 0·실행 0)**.
6. 응답 유실 등 모호 실패 → head 재조회로 소비 여부 판정. 소비 확인 시 **소비된 것으로 취급(재실행 금지)**, 미확인/미소비 시 fail-closed 보고(자동 재시도 금지).

**동시성**: `N`개 프로세스가 같은 승인을 동시에 소비 시도해도 `expectedHeadOid` CAS를 만족하는 커밋은 최대 1개이며, 소비 파일 경로 자체가 1회용 PK 역할(이중 확인). 6프로세스 경쟁 시험·재시작 시험은 Phase 2 합성 시험에서 재현한다.

**백업·복구**:

| 항목 | 설계 |
|---|---|
| 영구 백업 | Git 이력 자체(모든 상태 = 커밋, 부모 체인). 각 커밋의 blob SHA로 무결성 확인 |
| HK 미러 | HK가 실행 후/주기적으로 `iaas-evidence`를 로컬로 clone/mirror(수동 확인·보관). 미러 HEAD SHA를 기록 |
| 앵커 | HK-D7 승인 레코드에 `pre_a_evidence_sha256`과 함께 **원장 초기 유효 head SHA** 기록 · 실행 후 `anchors/<execution_id>.json`(HK 계정 커밋)에 소비 커밋 SHA·최종 head SHA·증거 커밋 SHA 고정 |
| 복구 | 임의 커밋에서 clone → 해시 체인 재계산·소비 파일·executions 정합 검증 → 통과 시 그 head로 재개(재실행은 별도 HK 결정). 검증 실패 시 **fail-closed**: 자동 재초기화·자동 삭제·자동 재실행 금지, HK·Astra 보고 |
| 보존 | 영구. 자동 삭제 0. 원장 브랜치 삭제·force-push는 HK 결정 사항(수행 시 기록) |

**한계·잔여 위험(명시)**:
- GitHub Free **private** 저장소의 branch protection·ruleset 지원 여부는 `UNCONFIRMED`. 가능하면 force-push·삭제 차단을 규칙으로 강제하고, 불가하면 **HK 앵커 + HK 미러 + 해시 체인**으로 **변조 탐지**만 보장(차단 아님). 변조는 org admin(HK)만 가능(1인 구조 잔여 위험 유지).
- 신규 기계 자격(App/PAT)은 현재 금지 경계 → HK 승인 필수. 최소 scope(`iaas-evidence` contents write only, 만료 단기)·즉시 회수 절차를 함께 승인한다.
- API rate limit·네트워크 오류·토큰 만료 → 모두 fail-closed(실행 0).
- 커밋 작성자 신원은 GitHub 토큰 계정 기반. 서명(GPG/SSH) 검증은 선택 강화.

#### 2.1.5 C1 원장 어댑터 (신규 파일 · R8.1 동결 무수정)

- 가칭 `c1_github_ledger.py` — `bridge_ledger.py`의 상태 머신·오류 코드·불변조건(`STATES`, `ALLOWED_TRANSITIONS`, `consume_approval` 바인딩 검사, `recover` 무자동재개, `verify_integrity`, 별도 `final_acceptance` 행)을 **동일 의미로 구현**하고 저장 백엔드만 GitHub CAS로 교체한다.
- `bridge_ledger.py`(R8.1, 102,133 B, `71134749…`)는 **수정하지 않는다**(905 보존).

---

### 2.2 ② `/workspace` 절대경로 의존 제거·독립 실행 디렉터리 매핑

#### 2.2.1 현재 의존 실측(로컬 원문 대조)

| 대상 | 하드코딩 현황 | 영향 |
|---|---|---|
| E2E 래퍼 `0.5.0-r4` | 130,842 B · sha256 `3f5ba558…` · `/workspace` 참조 35회 | 경로 바꾸면 핀 파손 → 새 래퍼·새 승인(RR-42) |
| Mailbox 래퍼 `0.4.0-r4` | 139,209 B · sha256 `e4319d90…` · `/workspace` 참조 42회 | 동일 |
| `readonly_precheck.py` | 16,851 B · `5b853875…` · `WORKSPACE = Path("/workspace")` · 361/26 디렉터리 목록 하드코딩 | C1에서 그대로 실행하려면 `/workspace`가 있어야 함 |
| 후보 4종 argv | 전부 `/workspace/downloads/...`·`/workspace/.tmp/...` 절대경로 · `/usr/local/bin/python3.12` | 동일 |
| 승인 슬롯 12개 | `approved_paths_proposed.exact_slots` 전부 `/workspace/...` 절대경로 | 래퍼 `resolve()` 완전 일치 강제(불일치 exit 64) |
| 기대 ID 핀 | `mailbox_130_expected_ids.json` 1,640 B `481368b0…` / `expected-test-ids.json` 66,614 B `11aeed55…` | 로컬 해시 일치 확인(읽기 전용) |

#### 2.2.2 원칙 — "의존 제거"는 코드 수정이 아니라 **경로 계약의 재현·격리**

- 래퍼·후보·`readonly_precheck.py`는 **1바이트도 수정하지 않는다**(핀 보존, RR-42).
- C1에서는 GitHub-hosted runner의 임시 VM에 **`/workspace` 레이아웃을 동일 절대경로 문자열로 재현(prepare 단계)**하고, **영속이 필요한 원장만 호스트 밖(`ledger/v1`)으로 이동**한다.
- 경로 문자열이 같으므로 후보 argv·슬롯·래퍼·기대 ID 핀을 **변경 없이** 그대로 쓴다.

#### 2.2.3 4집합 분리 (Astra §7.2 · BRIDGE-01 `execution-input-manifest` 계열)

| 집합 | 의미 | C1 처리 |
|---|---|---|
| `PRESERVATION_SET` | 과거 증거·산출물 보존 범위(526엔트리 / 24,682,815 B 관리상 집계) | **보존만**. 전부를 runner에 반입하지 않는다 |
| `EXECUTION_INPUT_SET` | 실제 663건 실행에 필요한 동결 소스·후보 | 반입(해시 핀 대조) |
| `VERIFICATION_SET` | 독립 검증기가 읽는 계약·핀·기대값(레거시 64 등) | 반입·측정 대상 |
| `EVIDENCE_OUTPUT_SET` | 실행 후 생성되는 결과·증거 | 실행 후 `iaas-evidence`로 반출 · runner VM과 함께 소멸 |

- **로컬 읽기 전용 실측(중복 제거 합집합)**: `preserved_361` + `legacy_26` + `readiness01_19` + `readiness_r4_39` = **445엔트리 / 23,371,529 B** (로컬 파일 존재·누락 0 확인; 2026-12-31). 정확한 실행 입력 집합은 Phase 2 `execution-input-manifest` 작성 시 확정한다.
- BRIDGE-01 `execution-input-manifest.json`의 `transplant_classification` 8클래스(`COPY_TO_ISOLATED_EXECUTION_ENV` · `FROZEN_MEASURE_IN_PLACE` · `FROZEN_TRUST_BASELINE_IN_PLACE` · `MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER` · `PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A` · `PRESERVE_IN_PLACE_READ_ONLY_REFERENCE` · `CREATE_AT_REAL_EXECUTION_PENDING_HK` · `TOOL_NOT_EXECUTION_INPUT`)을 제품 실행 입력에 동일 적용한다.
- **ENV-V 30파일·50MB 예산은 환경 검증 전용**이다(Astra §7.3). 제품 실행 입력 예산을 따로 신설해야 한다 — **초안: ≤500엔트리 / ≤30,000,000 B**(445/23.37MB + C1 어댑터·워크플로·manifest 여유). 최종값은 Phase 2 manifest로 HK 확정.

#### 2.2.4 C1 runner `/workspace` 레이아웃 재현(prepare 단계)

- 실행 호스트: GitHub-hosted **`runs-on: ubuntu-24.04` 고정**(`ubuntu-latest` 금지 — 이미지 변동 방지), 일회성 VM.
- 준비 단계(신규 스크립트 가칭 `c1_prepare_workspace.py`, 새 핀):
  1. `/workspace` 루트 생성(hk 승인 하에 runner의 sudo 가능 여부는 capability probe에서 확인).
  2. 고정 커밋/번들(`iaas-sim` 고정 SHA 또는 동봉 번들)에서 **445엔트리를 정확한 절대경로 문자열**로 복원 → 파일별 SHA-256 핀 대조(불일치 시 exit 78·실행 0).
  3. `/usr/local/bin/python3.12` 준비(측정된 runner python3.12에 연결) → `-I -B -S`에서 stdlib `sqlite3`·`resource`·`fcntl` import 확인.
  4. 소유자·`st_mode` 기록, L1/L3 적용(§2.5).
  5. manifest·해시·환경 사실 기록(증거).

**경로 매핑표(동일 문자열 · 원장만 외부)**:

| 논리 슬롯 | 경로 | 성격 | 수명 |
|---|---|---|---|
| 전용 임시 루트 | `/workspace/.tmp/iaas_real_exec_02/` | 쓰기(임시) | VM과 함께 소멸 |
| 전용 출력 루트 | `/workspace/downloads/iaas-real-exec-02/` | 쓰기(결과) | 실행 후 `iaas-evidence`로 반출, VM 소멸 |
| 동결 입력 | `/workspace/downloads/<동결 디렉터리들>` (445엔트리) | **읽기 전용** | VM과 함께 소멸(원본은 로컬 보존) |
| 원장 | **runner에 생성 안 함** → `iaas-evidence` `ledger/v1` | 외부 영속 | 영구 |
| Python | `/usr/local/bin/python3.12` | 실행 도구 | VM |
| `/tmp` | 빈 tmpfs(마운트 네임스페이스) | 임시 | VM |

**남은 함정(반드시 실측)**:
- **Mailbox 래퍼 `/tmp` 항목 0 사전 확인** → 기본 runner `/tmp`는 비어 있지 않다 → `unshare -m` + 빈 tmpfs `/tmp` 마운트(권한 필요) 없으면 실행 전 차단됨(삭제 0 원칙).
- **소유자 uid**: runner 계정은 일반적으로 uid 1001(`runner`) — 동결 원본 `owner_uid 1000` 전제 재측정 필요.
- E2E/Mailbox temp root basename 규칙(`iaas_offline_e2e_01`, `track_c`)과 `/workspace/.tmp/` 하위 강제 → exact_slots와 동일 문자열이므로 충족.
- runner 이미지의 python 마이너 버전 변동 → capability probe에서 측정, 버전·경로 기록.
- 대안(비권고): 래퍼·후보 경로 재작성(새 버전·새 핀·RR-42 재승인·합성 재검증) 또는 Docker 이미지.

---

### 2.3 ③ 권한 독립성 (실행자·검증자·HK 통제 증거 분리)

#### 2.3.1 역할 모델

| 역할 | 주체 | 권한 | 금지 | 증빙 |
|---|---|---|---|---|
| 최종 승인자 | HK(단독) | org 소유자·admin, 승인 레코드 발급·앵커 기록 | — | `#180228` 등 결정 기록, GitHub People/audit |
| 실행자(Executor) | **HK가 트리거한 GitHub Actions 워크플로**(GitHub-hosted `ubuntu-24.04` 일회성 VM) | 승인된 범위에서만 실행·결과 생성·원장 소비·증거 커밋 | 승인 없이 실행·재실행·범위 확장 | run identity, OIDC claims, 실행 로그 |
| 개발자(Developer) | Pickle | org·저장소 접근 **0**(GitHub App 미설치 기록) · 로컬 보존 자산만 읽기 | `iaas-sim`·`iaas-evidence` 쓰기·워크플로 변경·원장/증거 쓰기 | org People 1·collaborator 0·App 설치 0 |
| 검증자(Verifier) | Astra | HK가 게시한 증거 번들 읽기 전용 정적 검토 | 저장소 직접 접근·실행 | 검토 회신 |
| 증거 보관자(Custodian) | HK | `iaas-evidence` admin | — | repo settings·커밋 이력·앵커 |

#### 2.3.2 실제 분리 메커니즘(표 ≠ 실제 권한 분리)

1. **조직 접근**: `rhk103-iaas-lab` 멤버 HK 1명·collaborator 0·Pickle GitHub App 미설치(기록, HK UI 재확인 필요). → 개발자는 실행·원장·증거에 직접 접근 불가.
2. **트리거**: `on: workflow_dispatch`만 · 워크플로는 고정 커밋 SHA의 파일 · write/admin 권한은 HK 계정뿐 → **HK만 dispatch 가능**.
3. **권한 최소화**: 워크플로 최상위 `permissions: {}` · checkout job `contents: read` · 원장/증거 커밋 job만 `iaas-evidence` `contents: write` 한정 **fine-grained App 설치 토큰**(1시간 만료, job 종료 시 폐기).
4. **동시성**: `concurrency: group: iaas-real-exec-<execution_id>`, `cancel-in-progress: false` → 동시 실행 1.
5. **실행자 신원 증빙**: `repository`, `workflow_ref@commit`, `run_id`, `run_attempt`, `event_name=workflow_dispatch`, `actor`/`triggering_actor`, `runner_name`, OIDC 토큰 claims(`repository`, `job_workflow_ref`, `run_id`)를 실행·증거 레코드에 기록(TR-GATE-01-PR-01/02·TR-GATE-05-PR-02 근거).
6. **증거 분리**: 증거·원장은 `iaas-evidence`(HK admin)에만. 실행 워크플로는 **신규 경로에만** 쓰기(덮어쓰기 0), 삭제 API 호출 0.
7. **증빙 제출물(HK)**: org People 화면, repo collaborators/settings, App installations 0, 워크플로 파일 diff, run 로그, 승인·증거 커밋 SHA. "표에 역할을 적어두었다는 사실과 실제로 권한이 분리된 사실을 구분"한다.

#### 2.3.3 잔여 위험

- **1인(HK) 구조**: 승인자·org admin·증거 보관자 겸임(EV-D 잔여 위험 유지, 자동 해소 불가).
- GitHub 자체 신뢰(Actions·API·저장소) 의존.
- App/PAT 토큰 유출 시 원장·증거 쓰기 가능 → 최소 scope·단기 만료·secret 주입·즉시 회수 절차로 완화.
- `iaas-sim` 워크플로·코드 변경 권한은 HK에게 있음 → 홀로 변경 시 감지 수단은 커밋 이력.

---

### 2.4 ④ HK 통제 증거 보관 (HK-D1~D7, 특히 HK-D7 승인 게이트 흐름)

#### 2.4.1 저장 구조 — `iaas-evidence` (Private · HK admin)

```text
approvals/<execution_id>.json                       # HK 발급 승인 레코드 (HK 계정 커밋만)
evidence/<execution_id>/<run_id>-<run_attempt>/
  manifest.json · SHA256SUMS.txt                    # 파일별 바이트·SHA-256
  results/runtime/runtime-test-results.json
  results/adapter/… · results/mailbox/… · results/e2e/…
  receipts/…                                        # 수집기 manifest·final receipt·seal
  environment-facts.json                            # runner·python·uid·mount·L3 상태
  ledger-receipts.json                              # 소비 커밋 SHA·상태 전이·최종 head
anchors/<execution_id>.json                         # HK 기록: approval commit · consumption commit · evidence commit
```

- 증거 레코드는 `evidence-record-v1` 계열 + BRIDGE-01의 미관측 필드(`actual_billing_microusd`·`os_wide_external_writes`·`l3_actual_enforcement`)는 **`null` 유지**(0 대체 금지).
- 보관 규율: **영구 보존·자동 삭제 0** · 워크플로에 삭제 호출 0 · Artifact는 보조(90일·AB-21)로만.
- 무결성: SHA256SUMS + 커밋 SHA + HK 앵커. 사후 독립 검증은 Astra(게시 번들).

#### 2.4.2 HK-D1~D7 — 현재 상태와 C1 보완 관련 사항

| 결정 | 내용 | 현재 | C1에서 필요한 것/개정 |
|---|---|---|---|
| **HK-D1** | 361파일 보존 후보 확정(526 신규 동결 여부) | 미결 | 유지(기준선 재확인) |
| **HK-D2** | 전용 경로 레이아웃 승인(`/workspace/.tmp/iaas_real_exec_02/`·`/workspace/downloads/iaas-real-exec-02/`·원장 위치·exact_slots 12) | 미결 | **C1 개정**: runner `/workspace` 재현 레이아웃 + 원장 위치는 `/workspace/iaas-executor-ledger/`가 아니라 `iaas-evidence` `ledger/v1` |
| **HK-D3** | OBS-01 — L3 채택 또는 L0+L1+L2 대안 위험 수용 | 미결(실측 후) | capability probe 실측(`UNSUPPORTED_MEASURED` 가능) 후 결정 |
| **HK-D4** | R4 래퍼 2종 승인 + SHA-256 핀 고정 | 미결 | 유지(핀 동일) |
| **HK-D5** | Legacy 26 보호 범위 승인 | 미결 | 유지 |
| **HK-D6** | 독립 실행자 지정·독립성 증빙·원장 영속 위치 | 미결 | **C1 개정**: 실행자 = HK 트리거 GitHub-hosted workflow(`rhk103-iaas-lab/iaas-sim`), 원장 = GitHub `ledger/v1`, 독립성 증빙 = org/run identity |
| **HK-D7** | 실제 승인 레코드 발급 여부 | **미발급** | 아래 §2.4.3 흐름으로 발급 판단 |

#### 2.4.3 HK-D7 승인 게이트 흐름 (BRIDGE-01 `bridge_phase_evidence` 계약 준수)

BRIDGE-01 `bridge_phase_evidence.py`(35,017 B)의 단계 순서와 바인딩 계약을 그대로 따른다:
`PRE_A → HK_D7_ISSUANCE → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH` (`PRE_A_STAGE_ORDER`).

| 단계 | 입력 | 산출(레코드) | 검증·불변조건 | 금지 |
|---|---|---|---|---|
| 1. `PRE_A` | 28개 관측 원자료 | `IAAS_BRIDGE_R2_PRE_A_EVIDENCE` (`reb.r2.pre-a-evidence.1`) — 28개 observation entry, 각 `observed`는 5필드(`measurement_source` ∈ {`SYNTHETIC_TEST`,`REAL_IN_PLACE_MEASUREMENT`}, `synthetic_measurement` bool, `metric`=`pre_a_item_XX_measurement`, `measured_value`(미관측 sentinel 금지), `raw_evidence_sha256` 64hex) · `pre_a_evidence_sha256`(canonical digest) · protection state 재계산 · `execution_id`·`candidate_id`·`candidate_aggregate_sha256`·`execution_environment`·`completed_at_utc` | `PRE_APPROVAL_FORBIDDEN_KEYS`(`approval_record_id`·`approval_sha256`) **포함 금지**(발급 전 기록) · `REAL_IN_PLACE_MEASUREMENT`는 독립 검증 경로 레코드가 있어야 SATISFIED 승격 가능(BRIDGE-01 레지스트리는 비어 있음 → C1 PRE-A 실측 검증 경로를 별도로 세워야 함) | 승인 레코드 참조·실제 실행 |
| 2. `HK_D7` | PRE-A 28 전원 충족 · 실행 대상·경로·보호 수준·실행자·원장·비용·유효 창 확정 | HK 발급 승인 레코드 `approvals/<execution_id>.json` — `approval_status=APPROVED`, `fixture_only=false`, `ledger_consumable=true`, `execution_id`, `approved_by`, `approved_at_kst`, `expires_at_kst`, `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]`, `authorized_candidates`, `authorized_paths`, `authorized_command_pins`, `resource_limits`(최종값), `pre_a_evidence_sha256` | HK 계정 커밋(작성자 신원)·레코드 필드 구조 검증 · 유효 창 1회·단일 실행 ID · 승인 재사용 금지 | 발급 전 어떤 실행도 금지 |
| 3. `PRE_A_APPROVAL_LINK` | PRE-A digest + 발급 승인 | `IAAS_BRIDGE_R2_PRE_A_APPROVAL_LINK` (`reb.r2.pre-a-approval-link.1`) — `link_sha256`이 (pre_a digest, approval_record_id, approval_sha256, execution_id, candidate_id/aggregate, linked_at_utc)를 덮음 | 순서 `PRE_A ≤ HK_D7_ISSUANCE ≤ PRE_A_APPROVAL_LINK ≤ PRE_B ≤ DISPATCH`(동시각 허용, 동률은 검증된 `stage_events` 배열 위치) | 링크 없이 PRE-B 진행 금지 |
| 4. `PRE_B` (2항목) | 발급 승인 + 링크 | `TR-GATE-02-PR-01`·`TR-GATE-05-PR-01` 검증 결과 | **승인 채널 진본성**: approval 커밋 작성자=HK 계정 · 커밋 서명 검증(가능 시) · `workflow_dispatch` actor=HK · repo/org 일치 + **범위·유효성**: execution_id·유효 창·승인 후보·핀·경로·자원 한도 일치 | 미검증 시 dispatch 0 |
| 5. `DISPATCH` | PRE-A 28 + HK-D7 + PRE-B 2 | 원장 소비 → GO 게이트 → 후보 4종 순차 실행 → 증거 커밋 → 사후 검증 → 별도 `final_acceptance` 행 → 최종 원장 전이 | `DISPATCH = (PRE-A 28 SATISFIED) AND (HK-D7 ISSUED) AND (PRE-B 2 VERIFIED) AND (INV-D03=TRUE)` · 승인 단일사용(원장 CAS) · 자동 재시도 0 | 자동 재실행·승인 재사용 |

- 발급된 승인은 `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]` 외의 권한을 부여하지 않는다.
- 실패 시: `EXIT_BLOCKED(78)`·실행 0·사유 기록. 승인이 발급됐더라도 PRE-B 미통과면 dispatch 0(승인 소비 전 잔존은 만료·기록).

---

### 2.5 ⑤ L3 보호 전제조건 (`bridge_output_guard`, 격리 환경, 네트워크/자원 경계)

#### 2.5.1 보호 계층 스택(L0~L3)

| 계층 | 수단 | C1 적용 | 현재 상태 |
|---|---|---|---|
| L0 | 전후 SHA-256 전수 대조(361+26, 112+30) | PRE-A·IN/POST 측정 | `UNCONFIRMED`(PRE-A 실측 0) |
| L1 | `chmod a-w`(실행 창, 원래 `st_mode` 스냅샷·원복) | 채택 시(조건부) | 미채택 |
| L2 | 래퍼 audit-hook 쓰기 거부 + C1 output guard | 실행 중 관측 | 미실측 |
| L3 | OS read-only bind-mount(커널 강제) | capability probe로 가능성 실측 → 채택 또는 HK-D3 대안 위험 수용 | **`UNCONFIRMED`**(초기) |

- **L3 5상태 모델**(별도 축): `support_possibility`(`UNCONFIRMED`→`SUPPORTED_MEASURED`/`UNSUPPORTED_MEASURED`) · `actual_enforcement`(`UNCONFIRMED`→`ENFORCEMENT_CONFIRMED`) · `risk_acceptance`(`NOT_DECIDED`→`ALTERNATIVE_RISK_ACCEPTED`).
- 불변조건: `l0_l1_l2_equivalent_to_l3=false` · `l0_l1_l2_defense_in_depth_only=true` · 가능성 실측→강제 입증 승격 금지 · 불가 실측→자동 대안 승인 금지 · 위험 수용→L3 달성 승격 금지 · 미실측 상태 dispatch 금지.
- **C1 runner에서 실측할 L3 후보 수단**(capability probe): `sudo mount --bind -o ro`(read-only bind-mount), `unshare -m`+mount namespace, `chattr +i`, Docker `-v …:ro`. 필요 권한·가능 여부는 실측 전제(`UNCONFIRMED`).

#### 2.5.2 `bridge_output_guard`의 C1 적용

- 현 R8.1 `bridge_output_guard.py`(62,897 B · `d74bc715…`)는 R8.1 작업 단위의 **active work-unit anchor**와 고정 출력 루트(`/workspace/downloads/iaas-real-execution-bridge-01-r8-1`)에 묶여 있어 C1에서 수정 없이 재사용할 수 없고, **수정도 금지**(905 보존).
- C1용 **신규 guard 가칭 `c1_output_guard.py`**(새 파일·새 핀) — 동일 불변조건을 C1 경로에 매핑:
  - 필수 `--output-root`; 허용 루트는 `/workspace/downloads/iaas-real-exec-02`(output)와 `/workspace/.tmp/iaas_real_exec_02`(scratch) 및 하위만;
  - 보호 루트(동결 입력·`/workspace/dart`·`/workspace/iaas-interop`·`/tmp` 등)·승인 밖 경로·prefix 혼동·심볼릭 탈출은 mkdir/open/delete **이전 하드 거부**;
  - 신규 쓰기는 O_CREAT|O_EXCL|O_NOFOLLOW 독점 생성 + 개방 FD 재검증(dev/ino, `/proc/self/fd`);
  - 실패 정리는 **자동 삭제 포기**(보존·보고, fail-safe);
  - exit code 0/2/78 계약.
- 래퍼 자체의 exact-slot guard(불일치 exit 64·쓰기 0)와 L2 audit-hook(핀 보존)은 그대로 둔다.

#### 2.5.3 격리 환경

- GitHub-hosted `ubuntu-24.04` 일회성 VM · job당 1 VM · matrix 0 · self-hosted 0 · `concurrency` 단일 실행.
- 후보 4종 **순차 실행**(`SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME`).
- prepare가 만든 `/workspace`만 사용(guard가 다른 경로 쓰기 거부).
- `/tmp`는 마운트 네임스페이스 안 빈 tmpfs → Mailbox `/tmp` 0 항목 요구 충족(실패 시 차단).
- Python `-I -B -S` 격리.

#### 2.5.4 네트워크 경계

- 위협: GitHub-hosted runner는 기본 인터넷 egress 허용 → 프로그램 수준 차단 필요.
- 강제: 후보 프로세스를 **network namespace 없음(`unshare -n`, loopback only)** 또는 **Docker `--network none`** 안에서 실행(가능 여부는 capability probe에서 실측; 불가하면 해당 후보 차단).
- 인프라 제어 통신(runner↔GitHub, 원장·증거 커밋)은 별도 채널 → **AB-20 예외**(합성 프로그램 외부 통신 0 vs 검증 인프라 제어·결과 전달 통신 분리) **명시 승인 필요**.
- 관측: child 네트워크 시도 0 기록(EV-T06 등).

#### 2.5.5 자원 경계

| 항목 | 템플릿 기준선(초안 — 최종값은 HK-D7) |
|---|---:|
| `synthetic_seconds` | 300 |
| `job_seconds` | 600 (`timeout-minutes: 10`) |
| `cpu_millicores` | 1,000 |
| `memory_bytes` | 536,870,912 (512 MiB) |
| `processes` | 64 |
| `automatic_retries` | 0 |
| `additional_charge_microusd` | 0 |
| `temp_files_limit` | 30 |
| `temp_bytes_limit` | 50,000,000 |

- supervisor 계약 기준선: wall timeout→SIGKILL · stdout/stderr 바이트 상한→SIGKILL · `RLIMIT_CORE=0` · `PR_SET_PDEATHSIG=SIGKILL` · 정상/비정상/시그널/타임아웃(`TIMEOUT_KILLED`) 분리 기록.
- **미해결 확인**: `RLIMIT_FSIZE=0`이 실제 수집기의 결과 파일 쓰기와 충돌할 가능성(`C1-RV-N04` Medium) → Phase 1 capability probe에서 실측·조정(HK 승인).

---

## 3. 추가 비용 `$0` 근거와 한계

### 3.1 근거

| 항목 | 근거 | 상태 |
|---|---|---|
| 호스팅 | 기존 `rhk103-iaas-lab` GitHub Free 조직 · GitHub-hosted standard runner(추가 실행기 구매 0) | `UNCONFIRMED`(현재 플랜·정책) |
| 실행량 | 1 job ≤10분 · 실행 1회 · matrix 0 · 자동 재시도 0 | 계획값 |
| 포함량 기록 | 12-27 화면: 예산 4 SKU `$0.00` · `Usage blocked` · Free 조직 포함 Compute `$12`/월·Artifact `500MB`(EF-01~08 공식 문서 인용) · ENV-V 계획 2 job `$0.120`·전체 `$0.260`(포함량 2.17%) — **계획값, 실측 아님** | 기록 인용 |
| 저장 | 원장·증거를 **Git 저장소 커밋**으로 보관(Artifact 저장 과금 회피) | 설계 |
| 네트워크·API | 유료 API·외부 서비스·신규 VM 0 · `$0` 상한(`additional_charge_microusd=0`) | 설계 |

### 3.2 한계(반드시 유지)

- **실제 과금 관측 불가** → `actual_billing_microusd=null` 유지(0 대체 금지, `TR-GATE-03-PO-02`). 청구 API 토큰·UI 확인 필요.
- Actions 정책·standard hosted runner 유효값·포함량 잔여분은 `UNCONFIRMED` → HK의 GitHub UI 읽기 전용 확인 전제.
- 포함량 초과·정책 변경 시 과금 가능 → 조직 budget/spending limit `$0`·`Usage blocked` **재확인**을 선행.
- GitHub 약관·가격·러너 이미지 변동 위험.
- HK의 수작업 시간(UI 확인·승인·앵커 기록·미러)은 비용 `$0`에 포함되지 않는다.

---

## 4. 작업 단계(Phase 1~3)와 예상 왕복

| 단계 | 범위 | 산출물 | 변경 성격 | 예상 왕복 |
|---|---|---|---|---:|
| **Phase 1** — 상태 확인·capability probe | ⓐ HK GitHub UI 읽기 전용 7값 확인 ⓑ (HK 승인 시) `iaas-sim` 한정 Actions 허용 + 최소 프로브 1 job(≤10분): runner python3.12 경로·버전, sudo, `/workspace` 생성, `unshare -m/-n`, `mount -o ro`, `/tmp` tmpfs, uid, L3 가능성, 사용량 | 7값 기록 · capability 보고 | 읽기 0변경(ⓐ) + 승인된 설정 변경 1회(ⓑ) | 1~2 |
| **Phase 2** — C1 어댑터·워크플로 구현 + 합성 검증 | `c1_github_ledger.py` · `c1_prepare_workspace.py` · `c1_output_guard.py` · evidence exporter · workflow YAML · `execution-input-manifest` · 합성 시험(CAS 경쟁·재개·실패 주입) · 핀 고정 · 905 보존 대조 | 구현 세트 + 합성 시험 결과 + 핀 | `iaas-sim` 신규 커밋·신규 자격(App/PAT)·`ledger/v1` 초기화 | 2~3 |
| **Phase 3** — PRE-A 28 실측 → HK-D7 → PRE-B → DISPATCH | PRE-A 28 관측(증거 레코드) → HK-D7 승인 레코드 발급 → `PRE_A_APPROVAL_LINK` → PRE-B 2 → DISPATCH(663건) — **실제 663건은 별도 최종 HK 승인** | PRE-A 증거 · 승인 레코드 · 실행 증거 · 최종 수락 | C1 runner 실행(일회성)·원장 소비 | 2~3 |
| **합계** | | | | **5~8회** (Astra 정적 검토 라운드 기준; HK 승인·자원 대기 별도) |

- Phase 1의 ⓑ는 **제품 663건·PRE-A 실측·동결 자산 대량 반입을 포함하지 않는다**(최소 프로브만).
- 각 Phase는 별도 HK 승인 단위다(§ `02-HK-DECISION-GATE.md`).

---

## 5. 미확인(UNCONFIRMED) 목록

1. `rhk103-iaas-lab` 7값: 플랜 · 조직 Actions 정책 · standard hosted runner 유효값(저장 오류) · `iaas-sim` HEAD/4파일/99,840B · `iaas-evidence` Empty · 등록 runner 0 · 예산·사용량.
2. Pickle GitHub 앱의 org 접근 미공유(현재).
3. GitHub-hosted `ubuntu-24.04` runner: python3.12 경로·마이너 버전, `-I -B -S` stdlib(sqlite3·resource·fcntl), sudo 가능 여부, `/workspace` 생성 권한, uid(`runner`=1001?), `/tmp` 내용.
4. `unshare -m`/`unshare -n`·`mount --bind -o ro`·`chattr +i`·Docker `--network none` 가능 여부 = L3·네트워크 강제 가능성.
5. `RLIMIT_FSIZE=0`과 수집기 결과 쓰기 호환성(C1-RV-N04).
6. Git 저장소 원장 CAS(`createCommitOnBranch`/ref update) 동작·API rate limit·Private Free branch protection/ruleset 지원.
7. GitHub Actions·과금 실제 관측(`ACTUAL_BILLING`), 포함량.
8. 실제 HK 승인 채널 진본성 수단(커밋 서명 채택 여부).
9. `iaas-sim` 원격 4파일 SHA-256 독립 검증(REPO-D02).
10. 커밋·워크플로·이미지 등 러너 환경의 시간적 변동.

---

## 6. 보존 검증 — 905엔트리 / 44,750,230 B 무변경

- **구성**: `870엔트리 / 42,368,874 B`(`preservation-after.json` 전 집합 파일별 SHA-256) + `R8.1 산출물 35파일 / 2,381,356 B`(`/workspace/downloads/iaas-real-execution-bridge-01-r8-1/`).
- **검증 방법(읽기 전용 해시)**: 870파일 전수 SHA-256 재산출 → 불일치 0·누락 0·총 42,368,874 B. R8.1 35파일 → `SHA256SUMS.txt` 34/34 OK·총 2,381,356 B(디렉터리의 `SHA256SUMS.txt`는 자기 제외 항목 34개).
- **결과**: `870 + 35 = 905엔트리`, `42,368,874 + 2,381,356 = 44,750,230 B` **일치**(작업 전·후 동일). 이 작업은 어느 보존 파일도 쓰지 않았다.
- 이 패키지 디렉터리 `/workspace/downloads/iaas-c1-remediation-design-20261231/`는 905 기준선에 포함되지 않는다(신규 산출물, 보존 집합 밖).

---

## 7. 참조 원문 (source pins)

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `iaas-interop/inbox/IAAS-BRIDGE-01-R8-1-PILOT-019-R10/reply-raw.txt` | 110,494 | `1dda2dff91af8a03f4d3a42f33978871409d1a8a08505ba9074cd534442fe15f` |
| `iaas-interop/inbox/IAAS-C1-REVIEW-V139/reply-raw.txt` | 48,230 | `2006dfbe092d1fbfca7f5fa94565b6f76d7a9651cc100a7db62e8aeb622711b7` |
| `iaas-interop/inbox/IAAS-EXEC-02-R1-PRE-REVIEW/reply-raw.txt` | 37,376 | `eae7cde2039c4eb07b364455a1bc31a4b552925acf3de27c6055e8f356d9b563` |
| `iaas-interop/inbox/IAAS-EXEC-PRE-R1-PASS/reply-raw.txt` | 44,514 | `f14feb2ac8bdeace9395bc2b5ab0fdf9d546c2d67540a716b79dcc9c8f9350ed` |
| `iaas-interop/case/IAAS-BRIDGE-01-R8.1-PILOT-019/published_payload/00-CASE-MANIFEST.json` | 58,294 | `f1ac96ebe17a1864ef873d78d891b2fd591168cf00774a3e2280e00d3d88dcd3` |
| `…/bridge-01-r8-1/00-BRIDGE-01-R8.1-REPORT.md` | 18,717 | `2355310bc479057ae0221b966d7ef8b4b1611301d42d15afdcd09fcc960dcd48` |
| `…/bridge-01-r8-1/bridge_ledger.py` | 102,133 | `71134749f1868173e8fc2046f1615f4fc81814d94213b9d2e8a8145c7ed3ecef` |
| `…/bridge-01-r8-1/bridge_output_guard.py` | 62,897 | `d74bc715b850c21defd0db2048c0ad037107d33a6419bbe1273af4642d085961` |
| `…/bridge-01-r8-1/bridge_boundary.py` | 21,341 | `9fcaed4cef3603da432cb3c2f609bfe914fca12cc85cc50f52508ea332ae05c4` |
| `…/bridge-01-r8-1/bridge_pipeline.py` | 88,868 | `4ece70cae779caa6f416e7d75888b3b2f07e8f5bfc9055c03dac8862a5e9ffc2` |
| `…/bridge-01-r8-1/execution-input-manifest.json` | 27,767 | `76c93415aad06c36997d5f541c2bef086e7bd426f7a6bcbfc121c8fa5e7f06c9` |
| `…/bridge-01-r8-1/preservation-after.json` | 318,358 | `518c1354216f1f4aab213719159acc713b579194a31b8ff4cbde3dd5d088a361` |
| `…/bridge-01-r8-1/final-validation.json` | 20,468 | `e6c00c543728d7bb4a787af8baee0f9554d8560f8e964af86dfb7fed15606a8e` |
| `…/bridge-01-r8-1/post-validation.json` | 21,433 | `3cd84c65bbc2f743ba1424ec14f78a137544221f3a91b9001107751ca112b3ba` |
| `…/bridge-01-r8-1/test-results.json` | 279,813 | `cebc9c5ab43fa562ad4ee2c56d4847db61f536c3d1d3f5fbaeaa9eb08dbbdf53` |
| `attachments/2026-12-29/iaas-c1-feasibility-check-20261229.zip` | 39,270 | `2161a7b562241719372471e4b21c3f48c0b88488c52f0fff9fa8d7f5eb0cd5df` |
| `attachments/2026-12-29/iaas-exec-02-r1-prereq-package-r1-20261229.zip` | 93,564 | `5a23fd71f4e7d7f6b1845d706d151ee6b9bcda626986a034eda9064627d80819` |
| `…/c1/00-C1-FEASIBILITY-REPORT.md` (zip 내) | 43,403 | `7ed2b3f7a7dc6b31c029c13aab005df963361a427643f5817c07b7257267a7db` |
| `…/c1/c1-checklist.json` (zip 내) | 76,166 | `8bd2291e7a7a34b3aac34e6713815eda15cdbe956285eb6e3c9046af5a2b584b` |
| `…/exec02/gates-matrix.json` (zip 내) | 126,620 | `2dbd14be32281df619832303867388cd5e39fc6a9a4357b559f380421e350bb7` |
| `…/exec02/exec-02-r1-approval-package.json` (zip 내) | 38,390 | `40c6d12c6847a5286846fdd2fc63a5e54321e7fde04af47f1a30f5d8b43a1591` |
| `…/exec02/02-EXEC-02-R1-EXECUTION-PLAN-DRAFT.md` (zip 내) | 27,574 | `4075a650be59fdca1c225343cedbaf49e866b2903bfde35c340d5a6ae7323214` |
| `…/exec02/04-EXECUTOR-HOST-CANDIDATES.md` (zip 내) | 13,651 | `0664a9b90be0b063c6358308b456ef40903941bc1cef4f9ae52e25fa342d183e` |
| `…/exec02/01-GATES-AND-PREREQUISITES-MATRIX.md` (zip 내) | 84,008 | `8ae12d8afb9f78c8356381505b9a3f7c8464d777bbcb5061071f49a8184edc34` |
| `…/exec02/00-READINESS-CLOSURE-RECORD.md` (zip 내) | 21,199 | `0ffee343eb150094f55a75c1d7e3705cc4a174fa2cb2d39a7f6aa7c0cd2fd33f` |
| `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` | 78,727 | `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` |
| `downloads/iaas-independent-execution-readiness-01-r4/rr-01-76-results.json` | 344,883 | `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` |
| `downloads/iaas-independent-execution-readiness-01-r4/e2e_109_collector_wrapper.py` | 130,842 | `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` |
| `downloads/iaas-independent-execution-readiness-01-r4/mailbox_130_collector_wrapper.py` | 139,209 | `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` |
| `downloads/iaas-independent-execution-readiness-01/readonly_precheck.py` | 16,851 | `5b853875a64afa21b988b673c07407e3778841a431d19bc358096a0454680664` |
| `downloads/iaas-independent-execution-readiness-01/preserved-361-baseline.json` | 166,833 | `7164c3d8f4bb9999d351f95b4dbe0063811214333001843be002fc9054333de9` |
| `downloads/iaas-independent-execution-readiness-01/legacy-26-dependencies.json` | 14,602 | `fb583c52ba61a61f34ce4cf772eec3f7e19cec5a5d1ae03b7183a9945c98f9ba` |

---

## 8. 검증 범위·한계

- **직접 수행(읽기 전용)**: 로컬 원문·코드·JSON 열람, 파일 존재·바이트·SHA-256 재산출(905 보존 대조·361/26/112/30 aggregate·래퍼/기대 ID 핀·R4 후보/ RR 결과), 445엔트리 합집합 산출. 모두 읽기 전용이며 어떤 파일도 수정·chmod·삭제하지 않았다.
- **수행하지 않은 것**: 외부 접속·네트워크·SSH·GitHub API·push **0회** · C1 실측 0회 · PRE-A 실측 **0회** · 실제 제품 663건 **0회** · 승인 레코드 발급 0 · 게이트 승격 0 · 비용 `$0`.
- **성격**: 이 문서는 설계 초안이며 승인 기록·환경 지정이 아니다. 판단·지정·발급은 HK 단독이다.
- **현재 상태 요약**: `C1=PARTIAL / C1_REMEDIATION_DESIGN=DRAFT_FOR_HK_REVIEW / C1_CURRENT_STATE=UNCONFIRMED / PRE_A=NOT_RUN / HK_D7=NOT_ISSUED / REAL_EXECUTION_LAYER_READY=false / EXECUTION=BLOCKED / APPROVAL_ISSUED=false`
