# 00 — DG-1 HK 정책 결정 통합 카드 (C1 보완형 · Round 10 PASS 기준)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **HK 단독 승인 판단용 결정 카드 — 승인 기록 아님**. 이 문서는 어떤 권한도 부여하지 않는다(`approval_issued=false`) |
| 기준 시각 | 2027-01-01T13:10:11+09:00 (KST) |
| 근거 판정 | Astra Round 10 `IAAS-C1-REMEDIATION-DESIGN-R2.6.1 / PILOT-029` **PASS — C1 설계 정정 종결** · Handover **v14.25** · 신규 차단 결함 0건 · 기존 6/6 CLOSED · MINOR 백로그 2건 |
| 기준선 | `PILOT-029` 커밋 `9fe125e940e7f05ff50ed51206f26e4814032714` · 매니페스트 `1bce018e841b777166c83729f0f545e91b82dfae59dbaed9b3e55d120c6ab7af` · C1=`PARTIAL` · `C1_CURRENT_STATE=UNCONFIRMED` · `C1_IMPLEMENTATION=NOT_IMPLEMENTED` |
| 현재 상태 | `PRE_A: NOT_RUN` (VERIFIED_READONLY 4 · NOT_RUN 24 · **SATISFIED 0/28**) · `HK-D7: NOT_ISSUED` · `execution_plan_sha256=null (NOT_COMPUTED)` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION: BLOCKED` · 실제 663건 `NOT_RUN` · 비용 상한 `$0`(추가 과금 0) |
| 원문 근거 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-6-1-PILOT-029-R10/reply-raw.txt` (1,654줄 · sha256 `5d5b446fd90fa2f7cd1e79a27b620284b64b53b1e2b88166c5717b1a12192ef4`) |
| 짝 문서 | `01-PRE-A-28-EVIDENCE-MAP.md/.json` (PRE-A 28개 대응표) · `02-CRITICAL-PATH-TO-FIRST-663.md` (최소 경로) |

> **이 카드는 `DG-1`(설계 확정·HK 정책 결정) 하나만 다룬다.** `DG-3`(실제 환경 구성)·`DG-4`(구현·자격·저장소)·`DG-5`(PRE-A 실측)·`DG-6`(HK-D7·실행)은 승인 단위가 다르며, 이 카드는 그 권한도 **요청하지 않는다**.

---

## 0. 핵심 가동 지표 (Astra Round 10 §13.3 요청 형식)

| 핵심 가동 지표 | 이전 | 현재 | 증감 | 미충족 원인 |
|---|---:|---:|---:|---|
| PRE-A 실제 충족 | 0/28 | **0/28** | 0 | 실측 0회 · HK 결정 · Astra 판정 미수행 (`VERIFIED_READONLY 4` · `NOT_RUN 24`) |
| 실제 실행자 확보 | 미확정 | **미확정** (C1 개정안: HK 트리거 GitHub Actions 워크플로) | — | HK-D6 미결정(DG1-17) |
| L3 원본 보호 | 미충족 | **UNCONFIRMED**(미실측) | — | DG-3 capability probe 전(DG1-14) |
| 실제 원장 영속성 | 미확정 | **미확정** (`iaas-evidence ledger/v1` 설계) | — | DG-4 구현 전 · HK-D2/D6 미결정(DG1-13·DG1-17) |
| HK 결정 잔여 | 미확정 | **21건**(이 카드) | — | DG-1 미결정 |
| 실제 구현 완료 | 미구현 | **미구현** (`C1_IMPLEMENTATION=NOT_IMPLEMENTED`) | — | DG-4 승인 전 |
| 실행 차단 High 이상 | 대상별 관리 | **0건**(신규 차단 결함 0 · MINOR 2건 비차단) | — | — |

**Round 10 PASS는 C1 설계·계약·합성 검증기 정정의 종결이며, HK 승인이나 실제 실행 허가가 아니다.** 실제 663건 독립 실행은 `BLOCKED`를 유지한다.

---

## 1. 사용 방법

- 아래 **21건**이 이번에 `hk`님이 결정할 전부다. 각 항목에 **권고안**을 붙였다.
- 가장 짧은 답변: **"권고 전체 채택"** (21건 모두 ①안 = 권고안. DG1-20·21은 '백로그 유지 + 증거 수집기 규약 반영').
- 일부만 바꾸려면 번호로 지목: 예) "DG1-06은 ② 대체 경로로, 나머지는 권고대로".
- 모든 선택지의 장점·단점·차단 여부를 항목별로 적었다. **차단 표시가 있는 항목이 미결정이면 다음 단계(DG-3 이후)로 진행할 수 없다.**
- 이 카드의 결정은 **정책 기록만** 남긴다(파일 생성·명령 실행·비용 `$0`). 실환경 변경은 별도 승인(DG-3·DG-4)이다.

---

## 2. 결정 항목 요약표 (21건)

| 번호 | 결정 항목 | 제안값·현재 상태 | 권고 | 실가동 차단 |
|---|---|---|---|---|
| DG1-01 | 방안 A — 2단계 실행 시퀀스(S01~S14) 유지 | R2-A 채택안 · HK 결정 대기 | ① 기존 방향 채택 | **차단** |
| DG1-02 | HSA-P1/HSA-P2 수동 승인 경계 | 절차 설계 확정 · 미채택 | ① 수동 경계 유지 | **차단** |
| DG1-03 | HSA 확장 필드 3종 채택 | R2.2 N01 설계 | ① 채택 | **차단** |
| DG1-04 | 최초 재dispatch 보수적 차단 | R2.1 N01 설계 | ① 유지 | **차단** |
| DG1-05 | S04-G1 신규 게이트와 PRE-A #27 해석 분리 | R2.1 N05 설계 | ① 분리 해석 유지 | **차단** |
| DG1-06 | `/workspace/c1/` 제어 루트 | **제안값 · 미승인** | ① 실제 경로 충돌 확인 조건부 채택 | 조건부 차단 |
| DG1-07 | ALL_445 (445엔트리 전량 반입) | 제안(445엔트리 · 23,371,529 B) | ① 실제 대상 일치 확인 조건부 유지 | 조건부 차단 |
| DG1-08 | 읽기·쓰기 자격 분리 | 범위 그룹 4종 설계 | ① 분리 유지 | **차단** |
| DG1-09 | 신규 저장소 2개 (`iaas-approvals` · `iaas-anchors`) | 미생성 | ① 필요성·권한·비용 확인 후 구성 | **차단** |
| DG1-10 | `ownership_epoch` 초기값 1 | **제안값** | ① 최초 초기화 조건 충족 시 채택 | 조건부 차단 |
| DG1-11 | 후보 잔여 창 360초 | **제안값** | ① 실제 환경 지연 검증 후 확정 | 조건부 차단 |
| DG1-12 | HK-D1 — 361 보존 후보 확정(526 신규 동결 여부) | 미확정 | ① 기존 유지 또는 명시 확정 | **차단** |
| DG1-13 | HK-D2 C1 개정 — 경로 레이아웃 · 원장 `ledger/v1` | 개정안 제출 · 미승인 | ① 개정 승인 | **차단** |
| DG1-14 | HK-D3 — L3 채택 또는 L0+L1+L2 위험 수용 | 결정 순서 확인 | ① "DG-3 실측 후 결정" 순서 확인 | **차단** |
| DG1-15 | HK-D4 — R4 래퍼 2종 승인 + 핀 고정 + 계약 | 미승인 | ① 승인 | **차단** |
| DG1-16 | HK-D5 — Legacy 26 보호 범위 | 미승인 | ① 승인 | **차단** |
| DG1-17 | HK-D6 C1 개정 — 실행자 · 원장 · 독립성 증빙 | 개정안 제출 · 미승인 | ① 개정 승인 | **차단** |
| DG1-18 | HK-D7 분리 승인 원칙 (HK-D7 발급 ≠ 663건 실행) | 미발급 · BLOCKED 유지 | ① 분리 유지 | **차단**(DG-6) |
| DG1-19 | AB-20 GitHub 서비스 제어 통신 예외 | 미승인 | ① DG-3 이전 승인 | **차단**(DG-3) |
| DG1-20 | C1R261-M01 (Low · MINOR · 비차단) — 시각 순서 | OPEN | ① 백로그 유지 + 증거 수집기 반영 | 비차단 |
| DG1-21 | C1R261-M02 (Info · MINOR · 비차단) — 과거 버전 명칭 | OPEN | ① 백로그 유지 + 수집기 규약 반영 | 비차단 |

**차단 집계**: 즉시 차단 15건(01~05, 08, 09, 12~19) · 조건부 차단 4건(06, 07, 10, 11) · 비차단 2건(20, 21) = **21건**.

---

## 3. A. 핵심 정책 결정 (DG1-01 ~ DG1-11)

### DG1-01 — 방안 A: 2단계 실행 시퀀스(S01~S14) 유지

- **무엇을 결정하나**: R2-A가 Astra §6.3 **방안 A**(현재 2단계 구조 유지 + 소비 자격·실행 자격·제품 시작 자격 분리)를 채택해 `S01~S14` 단일 시퀀스를 확정했다. Phase-1(VM-1)에서 승인 소비(CRR·CRO) → HK A1 앵커 → Phase-2(VM-2)에서 실제 환경 재검증(S08 · RV-30) → `DISPATCH_ELIGIBLE` → 제품 시작. Round 1의 "VM-2 재검증을 원장 소비 **이전**에" 요구를 **의도적으로 변경**하고 "소비 후 재검증·소비 소진 위험"을 수용하는 결정이다. 현재 계약·검증기(92/92 PASS)는 이 방안 기준이다.
- **선택지**
  - ① **방안 A 채택 (권고)** — 장점: 확정 계약·검증기와 정합, DG-4 구현 착수 가능. 단점: 소비 후 재검증 실패 시 승인은 소진 상태(`approval_consumed=true` · 재사용 금지 · 자동 재시도 0).
  - ② 소비 전 재검증 요구 복원 — 장점: 소비 소진 위험 제거. 단점: VM-2가 소비·A1 이후에만 생성되는 구조와 충돌 → 설계·계약 재작성(추가 정정 회차) 필요. 비권고.
  - ③ 유보 — 실가동 전면 대기.
- **권고**: ① (Astra §12.2 "기존 방향 채택 권고").
- **실가동 차단**: **차단**(미결정 시 DG-4 구현 불가).
- **관련**: PRE-A 전 항목의 전제 · HK-D6.

### DG1-02 — HSA-P1/HSA-P2 수동 승인 경계 유지

- **무엇을 결정하나**: 승인·앵커 채널을 HK 전용 수동 커밋으로 유지하는 절차를 채택한다.
  - **HSA-P1**(HK Phase-1 Start Authorization, `iaas-approvals`, HK 전용 write): HK가 Phase-1 consume 워크플로 dispatch 시(= VM-1 job 시작 전) 커밋 — `approval_record_id, execution_id, execution_plan_sha256, pre_assigned_consumption_request_id, request_seq, phase1_run_id, single_consumption_attempt=true`. VM-1의 `CRR.request_id`는 이 사전 지정 값과 같아야 한다.
  - **HSA-P2**(HK Phase-2 Start Authorization, `iaas-approvals`): HK가 Phase-2 execute 워크플로 dispatch 시 커밋 — `execution_id, execution_plan_sha256, bound_a1_ref, phase2_run_id, ownership_epoch, single_start_authorization=true`.
  - **HK_RSC**(HK Repository State Checkpoint, `iaas-anchors`, HK 전용 write): 앵커 payload마다 `ledger/v1`·`consumption-requests/v1`·`execution-ownership/v1` head OID 스냅샷. 기록된 head가 현재 ref의 조상·동일이 아니면 `COMMON_REPO_REGRESSION_DETECTED` → BLOCKED.
- **선택지**
  - ① **수동 경계 유지 (권고)** — 장점: `iaas-evidence` 저장소 전체가 과거로 되돌아가도 "승인 시도·Phase-2 시작 사실"이 HK 전용 저장소에 남아 탐지(L-A2). 단점: HK 수동 커밋 부담 — 소비 시도 1회당 HSA-P1 1건, Phase-2 1건, 앵커 1건당 RSC 1건.
  - ② 자동 기록(기계 자격 쓰기 허용) — 장점: HK 부담 0. 단점: 승인·앵커 채널 격리(SEP-09) 붕괴 → 비권고.
- **권고**: ① (Astra §12.2 "수동 승인 경계 유지 권고").
- **실가동 차단**: **차단**.
- **관련**: PRE-A #22(합성 원장 시험) · #18 · #21.

### DG1-03 — HSA 확장 필드 3종 채택 (HK dispatch 수동 동작 포함)

- **무엇을 결정하나**: R2.2 N01이 추가한 HSA 확장 필드를 채택한다 — `bound_run_identity {run_id, run_attempt}`(비교 단위를 쌍으로 고정) · `start_authorization_seq`(대상별 1부터 단조) · `prestart_common_repo_ref_snapshot`(dispatch 시점 세 ref head + `crr_absent_for_approval`/`a1_absent_for_execution` 등 부재 플래그).
- **선택지**
  - ① **채택 (권고)** — 장점: 최초 진입 증명(FEP-01~06)·"같은 run_id 다른 attempt" 재진입 차단. 단점: HK가 dispatch 시 수동 커밋에 필드를 함께 기록.
  - ② 미채택 — 장점: HK 입력 감소. 단점: 최초 진입·재진입 증명 공백 → 비권고.
  - ③ 부분 채택 — 필드 일부 누락 시 스냅샷 회귀 판정(DER-05_R2_2) 불가.
- **권고**: ① (Astra §12.2 "채택 권고").
- **실가동 차단**: **차단**.

### DG1-04 — 최초 재dispatch 보수적 차단 유지

- **무엇을 결정하나**: HSA-P1은 있으나 job이 시작 전 취소된 **정상 경우도 보수적으로 차단**한다(`CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT` → `COMMON_REPO_LOSS_OR_RESTORE_SUSPECTED` → BLOCKED · 자동 재소비 0). 재개는 HK 전용 해소 레코드(`iaas-anchors` · `ownership_epoch` 상승)로만 가능하고 이전 epoch는 `STALE_FENCE`로 거부된다. (반례 CE-01d)
- **선택지**
  - ① **보수적 차단 유지 (권고)** — 장점: "미확인을 미실행으로 자동 승격 금지" 원칙 유지. 단점: 정상 취소도 HK 해소 레코드 1건 필요.
  - ② 자동 해제 — 장점: HK 조치 0. 단점: 미확인 상태를 정상으로 승격 → 비권고.
- **권고**: ① (Astra §12.2 "보수적 차단 유지").
- **실가동 차단**: **차단**.

### DG1-05 — S04-G1 신규 게이트와 PRE-A #27 해석 분리

- **무엇을 결정하나**: R2.1 N05 — PRE-A #27(`TR-GATE-05-PR-02`)은 HK-D7 **이전**의 "발급 전 정책 검증"(E27-01~05: 조직·저장소 권한 인벤토리 · workflow permissions 선언 대조 · 발급 통제·발급 주체 분리 · 자격별 허용 범위 정책 대조 · 후보 자격 격리 구조)으로 한정 해석하고, 실제 발급 자격의 실효 권한 검증(ES04-01~05)은 HK-D7·자격 발급 **이후** S04 이전의 신규 게이트 **S04-G1**로 분리한다.
- **선택지**
  - ① **분리 해석 채택 (권고)** — 장점: #27이 발급 전에 실제 발급 토큰을 요구하는 순서 모순(UNSAT) 해소. 단점: 게이트 1개 추가(이미 계약·검증기 반영, 92/92).
  - ② 원문 유지 해석 — 장점: 문언 변경 0. 단점: PRE-A 단계에서 #27 측정 불가(순서 모순) → 비권고.
- **권고**: ① (Astra §12.2 "기존 분리 해석 유지").
- **실가동 차단**: **차단**. **관련**: PRE-A #27.

### DG1-06 — `/workspace/c1/` 제어 루트 채택 (**제안값 · 미승인**)

- **무엇을 결정하나**: 신규 C1 코드·제어 루트를 `/workspace/c1/`으로 둔다. 현재 **미승인 제안값**이다(HK-D2 경로 레이아웃 승인 대상). Astra 권고는 "**실제 경로 충돌 확인을 조건으로 채택**"이다(DG-3 capability probe에서 `/workspace` 실제 상태·충돌 확인).
- **선택지**
  - ① **조건부 채택 (권고)** — 장점: C1 준비물과 동결 입력 경로를 분리. 단점: DG-3 probe에서 충돌이 확인되면 대체 경로 확정 필요.
  - ② 다른 경로 지정 — 장점: 충돌 사전 회피. 단점: 문서·계약 경로 문자열 재정합 필요.
  - ③ 유보 — DG-4 구현 전 확정 필요.
- **권고**: ①. **실가동 차단**: **조건부 차단**(DG-4·DG-5 전 확정 필수).

### DG1-07 — ALL_445 (445엔트리 전량 반입) 유지

- **무엇을 결정하나**: 실행 입력 manifest **445엔트리(23,371,529 B)** 전량을 runner `/workspace`에 prepare·반입한다. 조건: "실제 대상과 일치 확인". 참고: 126 최소 반입안은 361 집합에서 271파일(11,172,610 B), 26 집합에서 17파일(1,385,793 B)이 누락된다.
- **선택지**
  - ① **유지 (권고)** — 장점: #1·#17·#20 등 전수 재산출·대조 가능. 단점: 반입 크기 445엔트리.
  - ② 126 최소 반입 — 장점: 반입 축소. 단점: 누락 288파일 → 다수 항목 측정 불가. 비권고.
- **권고**: ① (Astra §12.2 "실제 대상과 일치 확인을 조건으로 유지").
- **실가동 차단**: **조건부 차단**.

### DG1-08 — 읽기·쓰기 자격 분리 유지

- **무엇을 결정하나**: 자격을 권한 경계별로 분리한 **범위 그룹 4종**을 유지한다 — `GITHUB_TOKEN` → `iaas-sim` read(contents·actions read) · `CRED-EVIDENCE-WRITER` → `iaas-evidence` contents read+write(fine-grained · short expiry) · `CRED-HK-READER` → `iaas-approvals`·`iaas-anchors` contents read · `CANDIDATE_CREDENTIAL` → 없음(후보는 저장소 자격 0).
- **선택지**
  - ① **분리 유지 (권고)** — 장점: 쓰기 토큰이 `iaas-evidence` 밖으로 못 감. 단점: 자격 1개 추가 발급(DG-4).
  - ② 단일 토큰 — 장점: 단순. 단점: 승인·앵커 채널까지 쓰기 가능 → 권한 경계 붕괴. 비권고.
- **권고**: ① (Astra §12.2 "분리 유지").
- **실가동 차단**: **차단**.

### DG1-09 — 신규 저장소 2개 (`iaas-approvals` · `iaas-anchors`)

- **무엇을 결정하나**: HK 전용 저장소 2개를 구성한다 — `iaas-approvals`(HK-D7 승인 레코드·철회 등록부·HSA) · `iaas-anchors`(독립 최신성 앵커·RSC·복구 해소 레코드). 둘 다 HK 전용 write, 실행자 read-only. (별도로 `iaas-evidence` 저장소·`ledger/v1` 브랜치 생성은 DG-4 소관)
- **선택지**
  - ① **구성 승인 (권고)** — 장점: L-A2 독립 기록 성립. 단점: HK 관리 저장소 2개 증가(Free private · 비용 `$0` 전제, 필요성·권한·비용 확인 후).
  - ② 미승인 — `APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED` · `EXECUTOR_INDEPENDENCE_VERIFIED=false` → 실행 BLOCKED.
- **권고**: ① (Astra §12.2 "필요성·권한·비용 확인 후 구성").
- **실가동 차단**: **차단**.

### DG1-10 — `ownership_epoch` 초기값 1 (**제안값**)

- **무엇을 결정하나**: 최초 원장 초기화(제네시스) 시 `ownership_epoch=1`을 초기값으로 한다. 재개(복구)는 HK 해소 레코드와 epoch 상승으로만 가능하고 이전 epoch는 거부(`STALE_FENCE`).
- **선택지**
  - ① **최초 초기화 조건 충족 시 채택 (권고)** — 장점: 0/1 기동값 표준화. 단점: 초기화 시 재확인 필요.
  - ② 다른 초기값 — 특별한 이점 없음.
  - ③ HK-D7 발급 시 확정으로 유보 — 장점: 결정 1건 감소. 단점: 초기화 전 확정 필요.
- **권고**: ① (Astra §12.2 "최초 초기화 조건 충족 시 채택 가능").
- **실가동 차단**: **조건부 차단**(원장 초기화 전 확정).

### DG1-11 — 후보 잔여 창 360초 (제안값)

- **무엇을 결정하나**: 후보 GO 시점에 유효 창이 최소 **360초** 남아 있어야 한다는 하한(`candidate_go_min_remaining_window_seconds=360`, 제안값). 최종 한도·유효 창 값은 HK-D7 승인 레코드에서 확정된다.
- **선택지**
  - ① **360초 채택 · 실제 환경 지연 검증 후 확정 (권고)** — 장점: 설계안과 정합. 단점: 실제 runner 지연 실측으로 재검증 필요.
  - ② 실측 후 조정 — 장점: 실측 근거 기반. 단점: 확정 시점이 DG-5 이후.
  - ③ HK-D7에서 최종 확정 — 위 ①·②와 병행 가능.
- **권고**: ① (Astra §12.2 "실제 환경 지연 검증 후 확정").
- **실가동 차단**: **조건부 차단**.

---

## 4. B. HK-D 방향·개정 확인 (DG1-12 ~ DG1-19)

> 이 8건은 `HK-D1~D6`·`AB-20`·`HK-D7 분리 승인 원칙`이다. 성격상 **DG-1에서 방향을 확정**하고, 실제 환경 변경·자격 발급·승인 발급은 각각의 후속 게이트(DG-3·DG-4·DG-6)에서 별도로 받는다.

### DG1-12 — HK-D1: 361 보존 후보 확정 (526 신규 동결 여부)

- **무엇을 결정하나**: 361파일 보존 후보를 확정한다(526 신규 동결 여부 포함). **권고: 기존 유지 또는 명시 확정.** 시점: DG-1/DG-5 전.
- **선택지**: ① 기존 유지·명시 확정(권고) — 장점: 기준선 불변, 변경 0. / ② 526 신규 동결 추가 — 장점: 확장. 단점: 기준선 재산출·재검증. / ③ 유보 — DG-5 전 확정 필요.
- **실가동 차단**: **차단**(PRE-A #1 · #16 · #20).

### DG1-13 — HK-D2 C1 개정: 경로 레이아웃

- **무엇을 결정하나**: (a) runner 내부 레이아웃은 기존 `exact_slots`와 **동일 문자열**을 prepare로 재현; (b) 원장 위치는 `/workspace/iaas-executor-ledger/`를 쓰지 않고 **`rhk103-iaas-lab/iaas-evidence` 저장소 `ledger/v1` 브랜치**로 대체; (c) C1 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/`)를 승인 경로 레이아웃에 포함; (d) 445 입력 목적지 절대경로는 정정 manifest(`/workspace/...`)를 따름.
- **선택지**: ① **개정 승인 (권고)** — 장점: GitHub-hosted 일회성 VM에서 원장 영속 가능. 단점: 경로 계약 개정 기록 필요. / ② 원 레이아웃 유지 — VM 소멸 시 원장 소실 → 비권고. / ③ 유보 — 차단.
- **실가동 차단**: **차단**(PRE-A #6 · #7 · #8 · #21).

### DG1-14 — HK-D3: L3 채택 또는 L0+L1+L2 위험 수용 (DG-3 실측 후 결정)

- **무엇을 결정하나**: L3(read-only bind-mount) 가능성·실제 강제를 DG-3 capability probe에서 실측한 뒤, ① 가능 → L3 채택·`ENFORCEMENT_CONFIRMED`, ② 불가(`UNSUPPORTED_MEASURED`) → HK가 L0+L1+L2 defense-in-depth 잔여 위험 수용(`ALTERNATIVE_RISK_ACCEPTED`) 여부를 결정한다. `l0_l1_l2_equivalent_to_l3=false` · 자동 승격 금지.
- **선택지**: ① **"DG-3 실측 후 결정" 순서 확인 (권고)** / ② 지금 선결정(미실측 위험 수용) — 비권고.
- **실가동 차단**: **차단**(PRE-A #2 · #3 · #5).

### DG1-15 — HK-D4: R4 래퍼 2종 승인 + SHA-256 핀 고정 + 계약 승인

- **무엇을 결정하나**: E2E 래퍼 `0.5.0-r4`(130,842 B · `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e`) · Mailbox 래퍼 `0.4.0-r4`(139,209 B · `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86`) 승인·핀 고정, 그리고 `--no-out` 금지 계약 및 Adapter 최종 성공 계약(stdout `artifact_readback_ok` · `results[]` 128 · `artifact_bytes` · 무결성 재계산) 승인. (두 래퍼 파일은 로컬 재해시로 핀 일치 확인됨)
- **실가동 차단**: **차단**(PRE-A #4 · #10 · #11 · #12 · #14).

### DG1-16 — HK-D5: Legacy 26 보호 범위 승인

- **무엇을 결정하나**: `legacy-26-dependencies.json` 26파일 / 1,822,768 B / aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` 보호 범위 승인.
- **실가동 차단**: **차단**(PRE-A #16 · #17).

### DG1-17 — HK-D6 C1 개정: 실행자·원장·독립성 증빙

- **무엇을 결정하나**: 실행자 = **HK가 트리거하는 GitHub Actions 워크플로**(`rhk103-iaas-lab/iaas-sim`, GitHub-hosted `ubuntu-24.04` 일회성 VM); 원장 위치 = `iaas-evidence ledger/v1`; 독립성 증빙 = org People·collaborator·App 설치·run identity(OIDC 포함). #27 해석 분리(DG1-05) 포함.
- **실가동 차단**: **차단**(PRE-A #18 · #21 · #22 · #27 · #28).

### DG1-18 — HK-D7 분리 승인 원칙 (이중 승인)

- **무엇을 결정하나**: DG-6 `dg6_dual_authorization` — **`HK_D7_ISSUANCE_AUTHORIZED`(승인 레코드 발급)** 와 **`REAL_663_EXECUTION_AUTHORIZED`(실제 663건 실행)** 를 별개의 명시적 결정으로 분리하고, 한쪽에서 다른 쪽을 추정하지 않는다. 현재 `HK-D7: NOT_ISSUED` · `execution_plan_sha256=null (NOT_COMPUTED)` · `EXECUTION: BLOCKED` · 실제 663건 `NOT_RUN` 유지.
- **선택지**: ① **분리 유지 · 현재 미발급 유지 (권고)** / ② 통합 승인 — "기술 PASS ≠ 승인"·이중 승인 원칙 위반 → 비권고.
- **실가동 차단**: **차단**(DG-6).

### DG1-19 — AB-20 GitHub 서비스 제어·결과 전달 통신 예외

- **무엇을 결정하나**: Actions runner의 GitHub 제어 통신을 승인된 인프라 예외로 승인한다. **R1 C1D-N14 정정: 승인 경계는 DG-4 이전이 아니라 DG-3 이전**(Actions 활성화·runner 실행 시점부터 통신 발생). 제품 후보·테스트 코드 외부 통신·임의 이미지 다운로드는 금지.
- **선택지**: ① **DG-3 승인에 포함 (권고)** / ② 유보 — DG-3 진행 불가.
- **실가동 차단**: **차단**(DG-3).

---

## 5. C. 비차단 MINOR 백로그 2건 (DG1-20 ~ DG1-21)

### DG1-20 — C1R261-M01 (Low · MINOR · 비차단): 계약 생성 시각과 게시 매니페스트 시각의 순서

- **무엇을 결정하나**: 기록 시각 불일치 — 감사 실행 12:32:46 KST · 감사 스냅샷 12:32:56 · 게시 매니페스트 12:38:26 · 신규 계약 2종 `generated_at_kst` 12:40:00. **실제 파일이 매니페스트 생성 이후 변경됐다는 증거는 아니다.** Astra: 현재 R2.6.1 원본 수정·재게시 불필요, `R2.6.2/R2.7` 정정 회차 불필요, PRE-A 비차단.
- **후속 권고**: 향후 기록에서 ① 계약 작성 기준 시각 ② 실제 증거 관측 시각 ③ 결과 패키지 생성 시각 ④ 게시 시각을 분리. **단, 실제 PRE-A에서 승인 유효기간·사건 순서 판정에 쓰이는 시각이라면 같은 불일치를 MINOR로 취급하지 말고 해당 증거 유효성 확인까지 차단.**
- **선택지**: ① **백로그 유지 + 증거 수집기 규약 반영 (권고)** — 장점: 추가 정정 회차 0. 단점: 없음. / ② 지금 정정(원본 수정 — 불필요). / ③ 백로그만 유지(규약 미반영 — 비권고).
- **실가동 차단**: **비차단**(단, 실증거의 판정 시각에 같은 불일치가 있으면 차단 조건으로 승격).

### DG1-21 — C1R261-M02 (Info · MINOR · 비차단): 일부 증거의 과거 버전 명칭 유지

- **무엇을 결정하나**: `output-isolation-audit.json` 등 일부 하위 증거가 R2.6 계보의 `record_type`·`schema`·`work_unit` 명칭을 유지. 고정 커밋·경로·핀으로 식별 가능. Astra: 별도 재정정 회차 불필요, 비차단.
- **후속 권고**: 향후 실제 증거 수집기는 버전 문자열 하나로 귀속하지 말고 **Case·실행 ID·기준선 핀·산출물 핀을 함께 연결**.
- **선택지**: ① **백로그 유지 + 수집기 규약 반영 (권고)** / ② 지금 정정(불필요) / ③ 백로그만 유지(비권고).
- **실가동 차단**: **비차단**.

---

## 6. 차단 매트릭스 — 어떤 결정이 무엇을 막는가

| 게이트 | 이 카드로 풀리는 것 | 아직 별도 승인이 필요한 것 |
|---|---|---|
| **DG-1** (설계 확정) | **이 카드 21건 결정** → DG-1 `PASS` 전환 | — |
| **DG-2** (읽기 전용) | 이미 `PASS` 유지 — 새 승인 불요 | — (DG-2 7값 중 미확인 값은 후속 확인) |
| **DG-3** (capability probe) | DG1-14(순서) · DG1-19(AB-20) | **별도 승인**: 조직 Actions `iaas-sim` 한정 허용 · 최소 프로브 워크플로 커밋 1개 · HK `workflow_dispatch` 1회(≤10분) |
| **DG-3 후** | DG1-14 — 실측 결과로 **HK-D3 결정**(L3 채택 또는 L0+L1+L2 위험 수용) | **별도 결정**: HK-D3 값 |
| **DG-4** (구현·자격·저장소) | DG1-06 · DG1-07 · DG1-08 · DG1-09 · DG1-13 · DG1-15 · DG1-16 · DG1-17 | **별도 승인**: `iaas-sim` 신규 파일·커밋 · `iaas-evidence` `ledger/v1` 브랜치 · fine-grained 자격 1개 · `iaas-approvals`·`iaas-anchors` 생성 · backend conformance(0~1 job) |
| **DG-5** (PRE-A 28 실측) | DG1-10 · DG1-11 조건 확정 | **별도 승인**: PRE-A 측정 job 1회(≤10분) · 승인 슬롯 기록 |
| **DG-6** (HK-D7·실행) | DG1-18 원칙 | **별도 승인 2건 분리**: ① HK-D7 승인 레코드 발급 → ② 실제 663건 실행 승인 + `workflow_dispatch` |

---

## 7. 이 카드가 승인하지 않는 것 (경계)

- 실제 제품 **663건 실행** · `HK-D7` 발급 · 승인 소비 · 실제 Dispatch · PRE-A 실측.
- 조직·저장소 설정 변경, `iaas-sim`·`iaas-evidence`·`iaas-approvals`·`iaas-anchors` 생성·커밋, 자격·토큰 발급.
- 동결 원본 수정·chmod·삭제, 905엔트리 / 44,750,230 B 보존 기준선 변경, `rhk103/dart`·운영 서버·`D-03` 접촉.
- 추가 비용·유료 자원(`additional_charge_ceiling_microusd=0` · 비용 상한 `$0` 전제 · `actual_billing_microusd=null` 미관측).

**경계 원칙(절대 완화 금지)**: HK 단독 승인 · 보호 원본 무접촉 · 논리 경로 검사만으로 L3 인정 금지 · 승인 중복 소비·재사용 금지 · UNKNOWN 자동 정상 승격 금지 · 미측정 결과의 PASS 승격 금지 · 자동 재시도·자동 재개 금지 · 구현자 자기보고만으로 실제 충족 확정 금지 · D-03 완전 분리.

---

## 8. 출처 핀 (읽기 전용 재해시)

| 자료 | 경로 | sha256 |
|---|---|---|
| Astra Round 10 회신 원문 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-6-1-PILOT-029-R10/reply-raw.txt` (1,654줄) | `5d5b446fd90fa2f7cd1e79a27b620284b64b53b1e2b88166c5717b1a12192ef4` |
| Pilot-029 매니페스트 | `.tmp/iaas_c1_r2_6_1_pilot029_stage/iaas-c1-remediation-r2-6-1-pilot-029/00-CASE-MANIFEST.json` | `1bce018e841b777166c83729f0f545e91b82dfae59dbaed9b3e55d120c6ab7af` (= 게시 핀) |
| PRE-A 28 체크리스트 원본 | `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.json` | `e22b0358ec999ed609a86ef1a60707ca1edd8200e1579e4de63d0be0325c2a65` |
| R1 설계(job 예산표) | `downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md` §4.6 | (본 카드에서 참조) |
| HK 결정 게이트 원문 | `downloads/iaas-c1-remediation-design-20261231/02-HK-DECISION-GATE.md` | (본 카드에서 참조) |
| R2.1 통합 정정 | `downloads/iaas-c1-r2-1-integrated-correction-20261231/…/00-R2-1-INTEGRATED-CORRECTION.md` | (본 카드에서 참조) |
| R2.2 변경 정본 | `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/…/00-R2-2-CHANGELOG.md` | (본 카드에서 참조) |

**한계**: 이 카드의 제안값(`/workspace/c1/` · `ownership_epoch=1` · 360초 · `HK-D3` 미결정)은 실제 채택 전이며, 구현·환경 값은 DG-4 핀·HK 승인으로 확정된다. 미확인 항목은 `UNCONFIRMED`로 남긴다. **최종 승인권자는 HK 단독**이며, 이 문서는 IAAS 전용으로 D-03 자료를 포함하지 않는다(미혼합).
