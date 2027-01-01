# 02 — 최초 실제 663건 독립 실행까지 최소 경로 (Critical Path)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **읽기 전용 준비 문서** — 승인 기록 아님, 어떤 권한도 부여하지 않는다(`approval_issued=false`) |
| 기준 시각 | 2027-01-01 (KST) |
| 현재 위치 | `C1 설계 정정 R2.6.1` Round 10 **PASS(기술 정정 종결)** → **다음 단계: DG-1 HK 정책 결정** |
| 현재 상태 | `PRE_A: NOT_RUN` (VERIFIED_READONLY 4 · NOT_RUN 24 · SATISFIED 0/28) · `HK-D7: NOT_ISSUED` · `execution_plan_sha256=null (NOT_COMPUTED)` · `REAL_EXECUTION_LAYER_READY=false` · `C1_IMPLEMENTATION=NOT_IMPLEMENTED` · **EXECUTION: BLOCKED** · 실제 663건 `NOT_RUN` |
| 원문 근거 | Astra Round 10 `reply-raw.txt` §13(실가동까지 가장 빠른 최소 경로) · R1 설계 §4.6 job 예산표 · `02-HK-DECISION-GATE.md` · R2-A `C1-R2A-SEQ-1` |

---

## 0. 현재 위치 (Astra Round 10 §13.1 진행 사슬)

```text
핵심 프로그램 개발                     ✅
실행계층 합성 검증                      ✅
READINESS-01 · BRIDGE-01 R8.1          ✅
C1 설계 정정 R2.6.1 (PILOT-029)         ✅ Round 10 PASS — 설계 정정 종료, 주 경로에서 제거
HK 정책 통합 결정 (DG-1)                 ◀ 지금 여기 (이 팩 00)
DG-3 실제 환경 구성 + capability probe   대기 — HK 승인 ②
DG-4 실제 실행계층 연결 구현              대기 — HK 승인 ④
DG-5 PRE-A 28개 실제 실측                 대기 — HK 승인 ⑤
Astra PRE-A 독립 검토                     (HK 승인 아님 — 게이트)
DG-6 HK-D7 실행 승인 발급                 미발급 — HK 승인 ⑥
DG-6 실제 663건 실행 승인 + PRE-B 2/DISPATCH  대기 — HK 승인 ⑦
실제 663건 독립 실행                      BLOCKED
```

---

## 1. 최소 경로 한눈에 보기

| 순번 | 단계 | HK 승인·결정 | 실행 주체 | job·시간(ESTIMATE) | 완료 조건(산출) |
|---:|---|---|---|---|---|
| 0 | 읽기 전용 준비(이 팩) | **0회** (기존 승인 범위) | Pickle·HK | 0 job · `$0` | 00 결정 카드 · 01 PRE-A 대응표 · 02 최소 경로 |
| 1 | **DG-1** 정책 통합 결정 | **승인 ①** | HK (Pickle 준비) | 0 job · `$0` | 00 카드 21건 결정 기록 → DG-1 `PASS` |
| 2 | **DG-3** capability probe (+AB-20) | **승인 ②** | HK(Actions 트리거) | 1 job ≤600 s (≤10 job-min) | L3 가능성·호스트 실측 → DG-4 전제 확인 |
| 2.5 | **HK-D3** L3 채택/위험 수용 | **결정 ③** | HK | 0 job · `$0` | `SUPPORTED/UNSUPPORTED_MEASURED`에 따른 L3 결정 기록 |
| 3 | **DG-4** 구현·자격·저장소 | **승인 ④** | HK·구현 | 0~1 job ≤600 s (0~10 job-min) | 구현 세트 + 합성 시험 + `ledger/v1` + 자격 1개 + 저장소 2개 |
| 4 | **DG-5** PRE-A 28 실제 실측 | **승인 ⑤** | 실행자(HK 트리거 job) | 1 job ≤600 s (≤10 job-min) | PRE-A 28 관측 기록(승인 슬롯) → Astra 검토로 SATISFIED |
| 5 | Astra PRE-A 독립 검토 | (HK 승인 아님 — 게이트) | Astra | 0 job | `PRE_A_28_SATISFIED` · `pre_a_evidence_sha256` 확정 |
| 6 | **DG-6a** HK-D7 승인 레코드 발급 | **승인 ⑥** | HK 계정 커밋 | 0 job · `$0` | `approvals/<execution_id>.json` + `PRE_A_APPROVAL_LINK` |
| 7 | **DG-6b** 실제 실행 승인 + DISPATCH | **승인 ⑦** | HK 트리거 → PHASE-1/2 | Phase-1 1 job ≤600 s (10 job-min) + Phase-2 1 job ≤1,500 s (25 job-min) | PRE-B 2 검증 → 원장 소비 → 4후보 순차 실행 → 증거·최종 수락 |

**HK 승인·결정 = 최소 7회** (정식 게이트 5: DG-1·3·4·5·6 / 중간 결정 1: HK-D3 / DG-6 이중 승인 분리 1: HK-D7 발급 ≠ 663건 실행 승인). **DG-2는 이미 `PASS` 유지 — 추가 승인 0회**. Astra 검토·PRE-B 검증은 HK 승인이 아닌 게이트다.

> 참고: DG-3와 DG-4는 승인 범위를 갖춘 즉시 **병렬 착수**가 권고된다(Astra §13.2 Track C·D). 한 카드에 두 승인 단위를 함께 담아도 **각 승인 기록은 분리**된다. DG-6의 `HK-D7 발급`과 `663건 실행 승인`은 계약상 **별개의 명시적 결정**이며 한쪽에서 다른 쪽을 추정할 수 없다.

---

## 2. 단계별 상세

### Stage 0 — 지금(승인 0, 완전 읽기 전용)

- 이 팩(`00-DG1-HK-DECISION-CARD.md` · `01-PRE-A-28-EVIDENCE-MAP.json/.md` · `02-CRITICAL-PATH-TO-FIRST-663.md`)이 Stage 0 산출물이다.
- **Track A**(DG-1 정책 결정 카드 통합)와 **Track B**(PRE-A 28개 증거·미충족 원인 대응)는 기존 읽기 전용 승인 범위로 즉시 진행 가능(Astra `DG-2: PASS 유지`).
- 외부 접속·조직/저장소 변경·자격 발급·PRE-A 실측·663건 실행 **0회**.

### Stage 1 — HK 승인 ①: DG-1 정책 통합 결정

- **결정 내용**: `00-DG1-HK-DECISION-CARD.md`의 21건(핵심 정책 11 · HK-D 방향 8 · MINOR 2).
- **변경 범위**: 없음(결정 기록만). 명령 0 · 파일 0 · 비용 `$0`.
- **완료 조건**: 21건 결정 기록 → DG-1 `PASS` 전환 → DG-3·DG-4 승인 범위 성립.
- **롤백**: 불필요(기록은 이력 보존). **중단 조건**: 차단 항목(15건) 또는 조건부 차단(4건)이 미결정이면 DG-3 이후 대기.
- **여기서 풀리는 PRE-A 항목(승인 기록형 7건)**: #6 · #10 · #14 · #16 · #18 · #21 · #28 (HK 결정 참조가 붙은 기록 확인 항목 — 단, #18의 run identity·OIDC 증빙은 실행 시점 값).

### Stage 2 — HK 승인 ②: DG-3 capability probe (+ AB-20 통신 예외)

- **승인 대상 변경**: ① 조직 Actions 정책을 **`rhk103-iaas-lab/iaas-sim` 저장소 한정 허용**으로 변경 ② standard hosted runner 유효 정책 확인(필요 시 재저장) ③ `iaas-sim`에 최소 프로브 워크플로 1개 추가 커밋(기존 4파일 무수정): `.github/workflows/iaas-c1-capability-probe.yml` — `on: workflow_dispatch`만 · `permissions: {}` · `runs-on: ubuntu-24.04` · `timeout-minutes: 10` · 동시성 단일 · 외부 action 0 · secret 참조 0 ④ HK가 `workflow_dispatch`로 1회 실행(≤10분). + **AB-20**(GitHub 서비스 제어 통신 예외, DG-3 이전).
- **측정 항목(읽기 전용·더미만)**: 호스트·계정(`id`·`uname`·`hostname`·`nproc`·`free`) · Python 3.12 경로·버전 · sudo · `/workspace` 생성 가능성 · L3 가능성(`unshare -m` · `sudo mount --bind -o ro` · `chattr +i`) · 네트워크 격리(`unshare -n` · 사전 존재 승인 이미지 한정 docker) · `/tmp` 상태 · 자원 한도(`ulimit`) · job 후 Actions 분 사용량(HK UI).
- **여기서 실측되는 PRE-A 항목**: #2 `ELR1-F07-G1-PR-02`(L3 가능성) · #19 `TR-GATE-01-PR-02`(실행 호스트·권한 경계).
- **롤백**: ⓐ 조직 Actions 다시 **Disabled** ⓑ 워크플로 커밋 `revert`(HK) 또는 파일 삭제 커밋 ⓒ 남는 것은 GitHub run 로그·사용 분(90일 보존)뿐.
- **중단 조건**: python3.12 부재 · sudo 불가 · `/workspace` 생성 불가 등 → C1 전제 재판정, DG-4 보류.
- **비용**: `$0` 전제(포함 사용량 잔여는 DG-2 7값 확인 필요 — 현재 이 팩에서 **UNCONFIRMED**).

### Stage 2.5 — HK 결정 ③: HK-D3 (DG-3 실측 직후)

- L3 `SUPPORTED_MEASURED` → L3 채택 계획·실제 강제 실측(`ENFORCEMENT_CONFIRMED`)으로 진행.
- `UNSUPPORTED_MEASURED` → HK가 **L0+L1+L2 defense-in-depth 잔여 위험 수용**(`ALTERNATIVE_RISK_ACCEPTED`) 여부 결정. `l0_l1_l2_equivalent_to_l3=false` · 자동 승격 금지 · `UNCONFIRMED` 상태에서 실행 불가.
- PRE-A #2 · #3(L1 조건부) · #5의 결정 기록.

### Stage 3 — HK 승인 ④: DG-4 C1 보완 구현 반영 (환경 구성 + 실행계층 연결)

- **`iaas-sim` 신규 파일·신규 커밋**(기존 4파일·ENV-V 동결 워크플로 무수정): `c1_prepare_workspace.py`(레이아웃 재현·핀 대조) · `c1_github_ledger.py`(GitHub CAS 원장 어댑터) · `c1_output_guard.py`(C1 전용 guard) · evidence exporter · 실행용 워크플로 YAML · `execution-input-manifest.json`(4집합 분류) · 합성 시험.
- **`iaas-evidence`**: orphan 브랜치 `ledger/v1` 생성(`meta.json`만) · `approvals/`·`evidence/`·`anchors/` 디렉터리 규약(초기화는 HK 계정 커밋).
- **자격 1개**: fine-grained App 또는 fine-grained PAT — `iaas-evidence` 한정 `Contents: Read and write`(그 외 0) · 단기 만료 · secret으로만 주입.
- **신규 저장소 2개**: `iaas-approvals` · `iaas-anchors`(HK 전용 write · 실행자 read only).
- (가능 시) `iaas-evidence` branch protection/ruleset — Free private 지원 여부 **UNCONFIRMED** → 불가 시 HK 앵커+미러+해시 체인으로 탐지.
- **백엔드 적합성(conformance)**: 오프라인 구현이면 0 job, runner 시험 시 0~1 job(≤600 s).
- **완료 조건**: 구현 세트 + 합성 시험 결과(원장 CAS 경쟁·재시작·손상 fail-closed·재초기화 거부·자동 삭제 금지·guard 경로 거부·출력 O_EXCL) + 핀 고정 + 905엔트리/44,750,230 B 보존 대조(0/0/0).
- **롤백**: App 설치 해제/PAT 폐기 → `iaas-evidence` `ledger/v1` 브랜치 삭제(HK) → `iaas-sim` 추가 커밋 `revert`(HK). 원장은 소비 기록 0인 초기 상태.
- **중단 조건**: 합성 시험 실패(동시 소비 2승자 · 재초기화 성공 · 손상 시 fail-open 등) → 반영 중단·HK 보고.

### Stage 4 — HK 승인 ⑤: DG-5 PRE-A 28개 실제 실측

- **실행 내용(측정만)**: prepare로 runner `/workspace`에 입력(445엔트리)을 핀 대조로 복원 → PRE-A 28항목 실측 job 1회(≤600 s).
- **실측 대상(이 팩 분류)**: DG-5 측정형 **12건**(#1·3·4·7·8·9·11·12·17·20·24·27) + DG-3 결과 재사용 2건(#2·19) + 정적·설계 검토 3건(#13·25·26) + VERIFIED_READONLY 4건(#5·15·22·23) 재확인 + HK 기록형 7건(#6·10·14·16·18·21·28).
- **기록 계약**: 각 관측을 BRIDGE-01 계약 5필드(`measurement_source`·`synthetic_measurement`·`metric`·`measured_value`·`raw_evidence_sha256`)로 기록. PRE-A 증거 레코드 `IAAS_BRIDGE_R2_PRE_A_EVIDENCE`(`reb.r2.pre-a-evidence.1`) — **`approval_record_id`·`approval_sha256` 포함 금지**(발급 전 기록). `iaas-evidence` `evidence/<execution_id>/pre-a/`에 커밋. `REAL_IN_PLACE_MEASUREMENT` 관측은 별도 독립 검증자 확인 레코드 필요.
- **쓰기 범위**: 승인 슬롯·측정 job의 전용 일회성 경로·`iaas-evidence` evidence 커밋만. 동결 원본 chmod/수정 0 · 제품 663건 0 · 승인 레코드 발급 0 · 게이트 자동 승격 0.
- **완료 조건**: PRE-A 28개 관측 기록 완비 → Stage 5 Astra 독립 검토.
- **롤백·복구**: 측정 산출물·증거 삭제 0 · 자동 재실행 0 · 실패 시 실패 기록 후 HK 보고.
- **중단 조건**: 기준선 불일치 · 루트 누락 · 슬롯 비어 있지 않음 · 경로 이탈 · 기존 엔트리 존재 → 즉시 중단(exit 64/78, 쓰기 0).
- **비용**: `$0` 전제.

### Stage 5 — Astra PRE-A 독립 검토 (HK 승인 아님)

- PRE-A 28 전원의 관측 근거를 Astra가 독립 검토 → `PRE_A_28_SATISFIED` 판정, `pre_a_evidence_sha256` 계산.
- 구현자 자기보고만으로 실제 충족을 확정하지 않는다.

### Stage 6 — HK 승인 ⑥: DG-6a HK-D7 승인 레코드 발급

- HK 계정 커밋: `iaas-evidence` `approvals/<execution_id>.json` — `approval_status="APPROVED"` · `fixture_only=false` · `ledger_consumable=true` · `execution_id` · `approved_by` · `approved_at_kst` · `expires_at_kst` · `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]` · `authorized_candidates` · `authorized_paths` · `authorized_command_pins` · `resource_limits`(최종값) · `pre_a_evidence_sha256`.
- `PRE_A_APPROVAL_LINK`(`reb.r2.pre-a-approval-link.1`) 생성 — `pre_a_evidence_sha256` · approval id · approval sha256 · execution_id · candidate · linked_at 바인딩.
- 이 단계에서 `execution_plan_sha256`이 계산된다(현재 `null`/`NOT_COMPUTED` — 임의 값 생성 금지).
- 발급만으로 실행 불가 · 승인 1회용 · 승인 재사용 금지 · 자동 재시도 0.
- **취소**: dispatch 전 문제 발견 시 HK가 `approvals/<execution_id>.revoked.json` 커밋(사유·시각) 후 dispatch하지 않는다. 소비 전 승인은 만료로 종료.

### Stage 7 — HK 승인 ⑦: DG-6b 실제 663건 실행 승인 + DISPATCH

- HK가 `workflow_dispatch`로 실행 워크플로 트리거(inputs: `execution_id`, `approval_commit_sha`, `approval_sha256`, `run_nonce`).
- **PRE-B 2 검증**: `TR-GATE-02-PR-01`(승인 채널 진본성: 커밋 작성자=HK 계정 · 서명 검증 · dispatch actor=HK) · `TR-GATE-05-PR-01`(채널 증빙) + 범위·유효성(execution_id · 유효 창 · 후보 · 핀 · 경로 · 한도).
- **Phase-1 consume job(≤600 s)**: 원장 CAS 소비 → GO. (HSA-P1·HSA-P2 수동 커밋 반영)
- **Phase-2 execute job(≤1,500 s · `timeout-minutes: 25`)**: prepare · S08 VM-2 재검증(RV-30) · PRE-B · GO · **후보 4종 순차**(runtime · exec_adapter · durable_mailbox · e2e_integration) · 증거 반출 · 사후 검증 · 별도 `final_acceptance` 행 · 최종 원장 전이.
- **DISPATCH 불변조건**: `DISPATCH = (PRE-A 28 SATISFIED) AND (HK-D7 ISSUED) AND (PRE-B 2 VERIFIED) AND (INV-D03=TRUE)` (+ `PRE_A_APPROVAL_LINK` 검증 · 실제 측정 독립 검증 · 실행 환경 재검증 · 보호/네트워크/자원/비용 조건).
- **롤백·취소**: 소비 후에는 되돌리지 않는다(재실행 금지 · 실패 기록 · HK 보고). 실패 시 산출물 보존·자동 재실행 0.

---

## 3. 병렬 가능 구간 (Astra Round 10 §13.2 트랙)

| 트랙 | 작업 | 선행 조건 | 병렬 구간 |
|---|---|---|---|
| A | DG-1 정책 결정 카드 통합 | 즉시(읽기 전용) | **지금** (Stage 0~1) |
| B | PRE-A 28 증거·미충족 원인 대응(이 팩 01) | 기존 읽기 전용 승인 | **지금** (Stage 0~4 내내 갱신) |
| C | 실제 환경 구성·원본 보호 (DG-3·DG-4 인프라) | HK 승인 ②④ | 승인 즉시 — **D와 병렬** |
| D | 실제 실행계층 연결 구현 (DG-4 코드·원장 어댑터) | HK 승인 ④ | 승인 즉시 — **C와 병렬** (오프라인 구현 준비는 선행 가능) |
| E | 독립 검증·증거 수집 준비 | 해당 범위 승인(④~⑤) | Stage 3~5 |
| F | `FV-PILOT-01-R1` | 별도 병렬 · **본선 비차단** (현행 재현 스크립트 직접 실행 보류) | 언제든 별도 |

- Stage 2.5(HK-D3)는 Stage 2(DG-3) 결과에 의존하므로 Stage 3과 병렬 불가.
- Stage 4(DG-5)는 Stage 3(DG-4) 완료에 의존. Stage 5(Astra 검토)는 Stage 4 이후. Stage 6은 Stage 5 이후. Stage 7은 Stage 6 + HK 승인 ⑦ 이후.

---

## 4. HK 승인·결정 지점 정리 (최소 7회)

| # | 지점 | 성격 | 내용(한 줄) | 변경 범위 | 비용 |
|---:|---|---|---|---|---|
| ① | **DG-1** | 승인 | 이 카드 21건 정책 결정(DG-1 설계 확정) | 기록만 | `$0` |
| ② | **DG-3** | 승인 | 조직 Actions `iaas-sim` 한정 허용 + 최소 프로브 워크플로 1커밋 + 1회 실행 + AB-20 통신 예외 | 조직 설정 1회·워크플로 커밋 1개 | `$0` |
| ③ | **HK-D3** | 결정 | DG-3 실측 후 L3 채택 또는 L0+L1+L2 위험 수용 | 기록만 | `$0` |
| ④ | **DG-4** | 승인 | `iaas-sim` 구현 커밋 · `iaas-evidence ledger/v1` · 자격 1개 · `iaas-approvals`·`iaas-anchors` 생성 · backend conformance(0~1 job) | 저장소 3개·커밋·자격 1개 | `$0` |
| ⑤ | **DG-5** | 승인 | PRE-A 28개 실측 job 1회(≤10분) · 승인 슬롯 기록 | 측정 job 1회 | `$0` |
| ⑥ | **DG-6a** | 승인 | HK-D7 승인 레코드 발급(`approvals/<execution_id>.json`) + `PRE_A_APPROVAL_LINK` | HK 커밋 1건 | `$0` |
| ⑦ | **DG-6b** | 승인 | 실제 663건 실행 승인(`REAL_663_EXECUTION_AUTHORIZED`) + `workflow_dispatch` | Phase-1·2 job 2회 | `$0` |

- (승인 아님) Astra PRE-A 독립 검토(Stage 5) · PRE-B 2 검증(Stage 7 내부) · `PRE_A_APPROVAL_LINK` 검증.
- (승인 0) **DG-2** 읽기 전용 상태 확인 — 이미 `PASS` 유지.
- **묶음 가능성**: ②와 ④는 승인 범위가 갖춰지는 즉시 병렬 착수 권고 — 한 카드에 함께 담더라도 승인 단위 기록은 분리. 어떤 묶음에서도 **⑥과 ⑦은 계약상 별개 승인**이다.

---

## 5. 자원·시간·비용 요약 (ESTIMATE — R1 설계 §4.6 · 계획 상한, 실측 아님)

| 단계 | 승인 job 수 | 단일 job 상한 | 계획 최대 job-minutes |
|---|---:|---:|---:|
| DG-3 capability probe | 1 | 600 s | 10 |
| DG-4 backend conformance(합성) | 0~1 | 600 s | 0~10 |
| DG-5 PRE-A 측정 | 1 | 600 s | 10 |
| DG-6 Phase-1 consume | 1 | 600 s | 10 |
| DG-6 Phase-2 execute | 1 | 1,500 s | 25 |
| 복구·재검증 | 0 | — | 0 |
| **합계(최대)** | **4~5** | — | **55~65 job-minutes** |

- 비용: `additional_charge_ceiling_microusd=0`(상한) · `actual_billing_microusd=null`(미관측) · 비용 상한 `$0`(추가 과금 유발 요소 미사용 전제). 포함 사용량 잔여(≥65분) 확인은 DG-2 7값 확인 필요 — **현재 UNCONFIRMED**(미확인이면 `COST_CEILING_CONFIRMED=false` → DISPATCH 차단).
- 실제 사용량·청구는 아직 관측되지 않았다 — 0으로 대체하지 않는다.

---

## 6. 지금(승인 0) vs 승인 후

- **지금 바로 가능(승인 0, 읽기 전용)**: 이 팩 검토·DG-1 결정 준비 · PRE-A 28 대응표 갱신 · 기존 읽기 전용 조사 4건 최신성 확인 · 미실행 24건 원인 분류 · 권한 분리 문서 확인 · DG-2 7값 중 미확인 값 확인(읽기 전용).
- **승인 ① 이후**: DG-3·DG-4 승인 카드/범위 확정.
- **승인 ② 이후**: 실제 환경 구성·프로브 실행(DG-3).
- **승인 ④ 이후**: 구현·자격 발급·저장소 생성(DG-4).
- **승인 ⑤ 이후**: PRE-A 실측(DG-5).
- **승인 ⑥⑦ 이후**: HK-D7 레코드 발급 → PRE-B 2 검증 → DISPATCH → 663건 실행.

---

## 7. 경계 (이 문서가 하지 않는 것·절대 완화하지 않는 것)

- 실제 제품 663건 실행 · `HK-D7` 발급 · 승인 소비 · Dispatch · PRE-A 실측 · 조직/저장소 변경 · 자격 발급 **0회**.
- 동결 원본 무접촉 · 논리 경로 검사만으로 L3 인정 금지 · 승인 중복 소비·재사용 금지 · UNKNOWN 자동 정상 승격 금지 · 미측정 결과 PASS 승격 금지 · 자동 재시도·자동 재개 금지 · `D-03` 완전 분리.
- **최종 승인권자 HK 단독**. 이 문서는 IAAS 전용이며 D-03 자료를 포함하지 않는다(미혼합).

---

## 8. 출처

- Astra Round 10 회신 원문 `reply-raw.txt` §12(DG-1~DG-6)·§13(최소 경로)·§14(안전 경계)·§16(권고) — `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-6-1-PILOT-029-R10/reply-raw.txt` · sha256 `5d5b446fd90fa2f7cd1e79a27b620284b64b53b1e2b88166c5717b1a12192ef4`
- `downloads/iaas-c1-remediation-design-20261231/02-HK-DECISION-GATE.md` (DG-1~DG-6 승인 단위·변경·롤백·중단 조건)
- `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` §4.6 (job 예산표) · §4.4 (AB-20 승인 시점 DG-3 이전 정정)
- `downloads/iaas-c1-r2-1-integrated-correction-20261231/…/00-R2-1-INTEGRATED-CORRECTION.md` §3·§6 (HSA·HK_RSC·S04-G1)
- `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/…/00-R2-2-CHANGELOG.md` §2.1 (HSA 확장 필드)
- `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.json` (`e22b0358…`)
- `downloads/iaas-c1-r2-6-1-minimal-correction-20270101/` (R2.6.1 원본 47파일) · Pilot-029 매니페스트 `1bce018e…`
