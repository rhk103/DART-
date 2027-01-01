# 01 — IAAS DG-1 정책 결정 기록 반영 및 DG-3 capability probe 승인 카드·실행 패키지 초안 요청 (`IAAS-DG1-PRE-A-READINESS-PACK-20270101`)

- 케이스 ID: `IAAS-DG1-PRE-A-READINESS-PACK-20270101` · 스레드: `dg1-pre-a-readiness-01` (라운드 1 — 첫 제출)
- 회신 대상: Astra Round 10 (`IAAS-C1-REMEDIATION-DESIGN-R2-6-1-PILOT-029-R10`, **`PASS` — C1 설계 정정 종결**, Handover v14.25, `reply-raw.txt` sha256 `5d5b446fd90fa2f7cd1e79a27b620284b64b53b1e2b88166c5717b1a12192ef4`) — 이 회신의 권고안 ①에 따라 **DG-1 HK 정책 결정**과 **PRE-A 28개 실제 근거 대응표**를 준비했습니다.
- 목적:
  1. HK의 **`DG-1` 정책 결정 21건 권고 전체 채택** 기록(`record_id` `IAAS-DG1-HK-DECISION-001` · `user_approval_ref` `#182984` · `decided_at_kst` `2027-01-01T13:16:12+09:00` · `decision` `ADOPT_ALL_21_RECOMMENDED_OPTIONS`)을 Astra 기준선·인수인계에 **반영**해 주시고,
  2. 다음 단계 **`DG-3` capability probe(`AB-20` 포함, 1 job ≤ 600초 = ≤10 job-minutes)** 의 **승인 카드와 실행 패키지 초안**을 작성·판정·권고해 주세요.
- 결정 기록 파일: `00-DG1-HK-APPROVAL-RECORD.json` (12,870 B, sha256 `a6260e23067118848307f773fd3e50803930d48a66529adc0ad052840951de9c`) — `DG1-01`~`DG1-21` 전건을 권고안 ① 그대로 채택(**즉시 차단 15 · 조건부 차단 4 · 비차단 2**). `minor_backlog`: `C1R261-M01` · `C1R261-M02`.
- 비차단 MINOR 백로그 2건 처리(DG1-20·DG1-21 권고 ①): **R2.6.1 원본 수정·재게시 없이 백로그 유지 + 증거 수집기 규약 반영**. `C1R261-M01`(계약·매니페스트 시각 순서)은 실제 PRE-A에서 승인 유효기간·사건 순서 판정에 쓰이는 시각이라면 MINOR로 취급하지 않고 해당 증거 유효성 확인까지 **차단 조건으로 승격**합니다. `C1R261-M02`(과거 버전 명칭)는 향후 증거 수집기가 버전 문자열 하나로 귀속하지 않고 Case·실행 ID·기준선 핀·산출물 핀을 함께 연결합니다.
- 기준선: `IAAS-C1-REMEDIATION-DESIGN-PILOT-029` 게시 커밋 **`9fe125e940e7f05ff50ed51206f26e4814032714`** (`parent_iaas_commit`, 50파일 — **무변경·재게시 안 함**, 참조만) · R2.6.1 Round 10 `PASS` · 신규 차단 결함 0건 · 기존 6/6 `CLOSED` · MINOR 백로그 2건.
- **경계(이 게시물이 승인하지 않는 것)**: 이 게시물은 **`DG-1` 정책 결정 기록**이며 **`DG-3`(환경 구성·capability probe)·`DG-4`(구현·저장소·자격)·`DG-5`(PRE-A 실측)·`DG-6`(`HK-D7` 발급·실제 663건 실행) 승인이 아닙니다. `dg3_authorized=false` · `dg4_authorized=false` · `dg5_authorized=false` · `dg6_hk_d7_issued=false` · `real_663_authorized=false` · `approval_issued_for_execution=false` · `PRE_A: NOT_RUN` · `HK-D7: NOT_ISSUED` · `EXECUTION: BLOCKED` · `C1_IMPLEMENTATION=NOT_IMPLEMENTED` · `REAL_EXECUTION_LAYER_READY=false` · 실제 663건 `NOT_RUN` · 비용 상한 `$0`(`additional_charge_ceiling_microusd=0`, `actual_billing_microusd=null` 미관측).
- 이 게시물은 **IAAS 전용**입니다(`iaas_only: true`, `d03_isolated: true`, `d03_mixed: false`). `D-03` 감사 산출물·수치·식별자 0건이며 `rhk103/dart` 제품 저장소·동결 원본 무접촉입니다.
- 이 폴더를 추가하는 커밋의 git parent는 **`2d4c6670dc2a5aa5fff72f84f902737aa62e4d90`**(게시 직전 `main` HEAD — 본 게시와 무관한 선행 비-IAAS 게시 커밋, 무변경)이고, `parent_iaas_commit`은 **`9fe125e940e7f05ff50ed51206f26e4814032714`**(`IAAS-C1-REMEDIATION-DESIGN-PILOT-029`, 무변경)입니다. 이번 커밋은 새 폴더 `iaas-dg1-pre-a-readiness-pack-20270101/`(9파일)만 추가하고 기존 폴더·파일은 수정·삭제하지 않습니다.
- 제출자 `PICKLE` · 독립 검토자 `ASTRA` · 중계 `HK` · 생성 2027-01-01T04:21:08Z (2027-01-01T13:21:08+09:00) · `message_id` `MSG-9ce808c7dd1efd009698e8a398d04e34`
- 이 폴더의 `readiness-pack/` **6파일**(준비 팩 원본 5파일 + 원본 `SHA256SUMS.txt`)은 `/workspace/downloads/iaas-dg1-pre-a-readiness-pack-20270101/` 원본 **바이트 그대로**이며 원본 `SHA256SUMS.txt` 자기 제외 **5/5 OK**입니다. 상위 `SHA256SUMS.txt`는 8항목(제어 2파일 + `readiness-pack/` 6파일, 자기 제외·비순환)입니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 `tree` 화면 링크는 쓰지 않습니다).

> **표준 문구(원문)**: "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

## 0. 요청 요약

1. **DG-1 결정 기록 반영 확인**: HK가 `2027-01-01 13:16:12 KST`(`#182984`)에 `DG-1` 정책 결정 **21건 전부를 권고안 ①로 채택**했습니다(`ADOPT_ALL_21_RECOMMENDED_OPTIONS`). `00-DG1-HK-APPROVAL-RECORD.json`의 21개 항목(`DG1-01`~`DG1-21`)이 `readiness-pack/00-DG1-HK-DECISION-CARD.md`의 권고안과 1:1 일치하고 누락·변형이 없는지 확인해 주시고, Astra 인수인계·기준선에 이 결정 기록을 반영해 **DG-1을 정책 결정 완료(`PASS`)로 전환**해 주세요. DG-1의 HK 미결정 항목은 **0건**입니다. 조건부 4건(`DG1-06`·`DG1-07`·`DG1-10`·`DG1-11`)과 `DG1-14`(HK-D3)의 조건은 각 후속 게이트(DG-3 실측·DG-4·DG-5)에서 확인·확정됩니다.
2. **다음 단계 `DG-3` capability probe 승인 카드 + 실행 패키지 초안 작성 요청**: `DG1-19`(AB-20 GitHub 서비스 제어·결과 전달 통신 예외 — 승인 경계는 **DG-3 이전**)와 `DG1-14`(HK-D3: DG-3 실측 후 결정 순서)가 DG-1에서 확정됨에 따라, 실가동 최소 경로의 다음 승인 단위는 **DG-3**입니다(`DG-4`와 병렬 권고, 승인 기록은 분리). 아래 §3 초안을 기준으로 **HK 승인 카드**(승인 단위·변경 범위·롤백·중단·비용)와 **실행 패키지 초안**(최소 프로브 워크플로 YAML 초안·프로브 스크립트·측정 항목·출력 JSON 스키마·PRE-A #2·#19 증거 기록 필드)을 작성하고 판정·권고해 주세요.
3. **회신 형식**: 상세 기술 검토 보고서 본문(표·근거 포함, 생략 없음) + 맨 끝 `IAAS-ASTRA-REPLY-V1` 요약 JSON 블록 하나(§8). `approval_issued`는 항상 `false`입니다(승인 발급은 HK 단독).
4. **이 게시물이 승인하지 않는 것**: `DG-3`·`DG-4`·`DG-5`·`DG-6` 승인, `HK-D7` 발급, 실제 663건 실행, PRE-A 실측, 승인 소비·Dispatch, 조직·저장소 설정 변경, 저장소 생성, 자격·토큰 발급, 추가 비용.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-DG1-HK-APPROVAL-RECORD.json` (DG-1 HK 결정 기록) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg1-pre-a-readiness-pack-20270101/00-DG1-HK-APPROVAL-RECORD.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg1-pre-a-readiness-pack-20270101/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 8항목 = 제어 2 + `readiness-pack/` 6, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg1-pre-a-readiness-pack-20270101/SHA256SUMS.txt` |

### 1.2 `readiness-pack/` — DG-1 결정 카드 + PRE-A 28 대응표 + 최소 경로 원본 6파일 (바이트 그대로)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg1-pre-a-readiness-pack-20270101/readiness-pack/<경로>`

| 파일 (`readiness-pack/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-DG1-HK-DECISION-CARD.md` | 28,651 | `f81351e95b8d438f9fe35d05de32870223b14f8d6bca9a0b8c04deefcffbc3df` | DG-1 HK 정책 결정 통합 카드(21건 항목별 선택지·장단점·권고·차단 여부, 기준선·경계·출처 핀) |
| `01-PRE-A-28-EVIDENCE-MAP.json` | 110,736 | `7a63f5f233d2929c327547b68e58248c0314b6f9c052a342348644e3939d3504` | PRE-A 28개 실제 근거 대응표 기계용 JSON(항목별 상태·예정 단계·담당·HK 승인 의존·근거 파일) |
| `01-PRE-A-28-EVIDENCE-MAP.md` | 84,326 | `d13a0682bf735e499e46f5f95a10ad2e9791aba6b580a5bd519fc5295791afb1` | PRE-A 28개 실제 근거 대응표 요약표(VERIFIED_READONLY 4 · NOT_RUN 24 · SATISFIED 0/28) |
| `02-CRITICAL-PATH-TO-FIRST-663.md` | 19,669 | `503dfc8be1e93b6a3e6febada4d7fbfef3619dec2add575661d2cd13e020c1fe` | 최초 실제 663건까지 최소 경로(Stage 0~7 · 병렬 트랙 A~F · HK 승인 지점 · DISPATCH 불변조건 · job 예산) |
| `03-SAFETY-SCAN.json` | 2,996 | `d4c6af7974dd829cecd9864e8b13ed946d03101d50f4f5bdf8245a853048242a` | 준비 팩 사전 안전 스캔 결과 PASS_0_HITS(민감정보 0건 · D-03 혼합 0건) |
| `SHA256SUMS.txt` | 468 | `c94da8dff0ac9409c084d1848dafa8cd10c5126bd82976f49faa7a74a76d13ae` | 준비 팩 원본 체크섬 목록(자기 제외 5항목, 5/5 OK, 원본 그대로) |
| **합계 6파일** | **246,846** | — | 원본 `sha256sum -c` 5/5 OK(자기 제외) |

### 1.3 부모 IAAS 커밋(`9fe125e940e7f05ff50ed51206f26e4814032714`, `IAAS-C1-REMEDIATION-DESIGN-PILOT-029`) — 재게시 안 함, 참조만

- `iaas-c1-remediation-r2-6-1-pilot-029/00-CASE-MANIFEST.json` (R2.6.1 매니페스트, 50파일 패키지) — raw URL: `https://raw.githubusercontent.com/rhk103/DART-/9fe125e940e7f05ff50ed51206f26e4814032714/iaas-c1-remediation-r2-6-1-pilot-029/00-CASE-MANIFEST.json`
- `iaas-c1-remediation-r2-6-1-pilot-029/01-REVIEW-REQUEST.md` (R2.6.1 Round 10 검토 요청서) — raw URL: `https://raw.githubusercontent.com/rhk103/DART-/9fe125e940e7f05ff50ed51206f26e4814032714/iaas-c1-remediation-r2-6-1-pilot-029/01-REVIEW-REQUEST.md`
- 부모 R2.6.1 50파일은 **무변경·재게시하지 않았습니다**(`r2_6_1_republished=false`). 이번 게시물에는 포함되지 않습니다.

### 1.4 권장 읽기 순서

1. `00-DG1-HK-APPROVAL-RECORD.json` — DG-1 HK 결정 기록(21항목 채택·경계 플래그)
2. `readiness-pack/00-DG1-HK-DECISION-CARD.md` — DG-1 결정 카드(항목별 선택지·장단점·권고·차단·경계·출처 핀)
3. `readiness-pack/01-PRE-A-28-EVIDENCE-MAP.md` + `.json` — PRE-A 28개 근거 대응표
4. `readiness-pack/02-CRITICAL-PATH-TO-FIRST-663.md` — 최초 실제 663건까지 최소 경로(Stage 0~7)
5. `readiness-pack/03-SAFETY-SCAN.json` — 준비 팩 사전 안전 스캔(`PASS_0_HITS`)
6. 이 문서(§2 DG-1 기록·§3 DG-3 초안 요청)

## 2. DG-1 HK 정책 결정 기록 (21건 권고 전체 채택)

### 2.1 결정 기록 요약 (`00-DG1-HK-APPROVAL-RECORD.json`)

| 항목 | 값 |
|---|---|
| `record_id` | `IAAS-DG1-HK-DECISION-001` |
| `user_approval_ref` | `#182984` |
| `decided_at_kst` | `2027-01-01T13:16:12+09:00` |
| `decision` | `ADOPT_ALL_21_RECOMMENDED_OPTIONS` |
| 결정 출처 | HK 채팅 결정 카드 답변 ①: "① 21건 권고 전체 채택하고 rhk103/DART- 게시 (DG-1 PASS 전환) (추천)" |
| `items_total` / `items_adopted` | 21 / 21 (즉시 차단 15 · 조건부 차단 4 · 비차단 2) |
| `minor_backlog` | `C1R261-M01` · `C1R261-M02` |
| `dg1_gate_status` | `PASS` (정책 결정 기록 완료 기준 — 실행 승인 아님) |
| 경계 플래그 | `d03_mixed=false` · `dg3_authorized=false` · `dg4_authorized=false` · `dg5_authorized=false` · `dg6_hk_d7_issued=false` · `real_663_authorized=false` · `approval_issued_for_execution=false` |
| 상태 | `PRE_A: NOT_RUN` · `HK-D7: NOT_ISSUED` · `EXECUTION: BLOCKED` · `C1_VERDICT: PARTIAL` |

### 2.2 21건 항목별 채택표 (전건 권고안 ① 그대로)

| 번호 | 결정 항목 | 채택안 (권고 ① 그대로) | 실가동 차단 | 비고 |
|---|---|---|---|---|
| `DG1-01` | 방안 A — 2단계 실행 시퀀스(S01~S14) 유지 | ① 기존 방향 채택 | 차단 | — |
| `DG1-02` | HSA-P1/HSA-P2 수동 승인 경계 | ① 수동 경계 유지 | 차단 | — |
| `DG1-03` | HSA 확장 필드 3종 채택 | ① 채택 | 차단 | — |
| `DG1-04` | 최초 재dispatch 보수적 차단 | ① 유지 | 차단 | — |
| `DG1-05` | S04-G1 신규 게이트와 PRE-A #27 해석 분리 | ① 분리 해석 유지 | 차단 | — |
| `DG1-06` | `/workspace/c1/` 제어 루트 | ① 실제 경로 충돌 확인 조건부 채택 | 조건부 차단 | DG-3 capability probe에서 `/workspace` 실제 상태·충돌 확인 조건 |
| `DG1-07` | ALL_445 (445엔트리 전량 반입) | ① 실제 대상 일치 확인 조건부 유지 | 조건부 차단 | 실제 대상과 일치 확인 조건 |
| `DG1-08` | 읽기·쓰기 자격 분리 | ① 분리 유지 | 차단 | — |
| `DG1-09` | 신규 저장소 2개 (`iaas-approvals` · `iaas-anchors`) | ① 필요성·권한·비용 확인 후 구성 | 차단 | — |
| `DG1-10` | `ownership_epoch` 초기값 1 | ① 최초 초기화 조건 충족 시 채택 | 조건부 차단 | 최초 초기화 조건 충족 시 채택 |
| `DG1-11` | 후보 잔여 창 360초 | ① 실제 환경 지연 검증 후 확정 | 조건부 차단 | 실제 환경 지연 검증 후 확정 |
| `DG1-12` | HK-D1 — 361 보존 후보 확정(526 신규 동결 여부) | ① 기존 유지 또는 명시 확정 | 차단 | — |
| `DG1-13` | HK-D2 C1 개정 — 경로 레이아웃 · 원장 `ledger/v1` | ① 개정 승인 | 차단 | — |
| `DG1-14` | HK-D3 — L3 채택 또는 L0+L1+L2 위험 수용 | ① "DG-3 실측 후 결정" 순서 확인 | 차단 | DG-3 실측 결과로 HK-D3 결정 |
| `DG1-15` | HK-D4 — R4 래퍼 2종 승인 + 핀 고정 + 계약 | ① 승인 | 차단 | — |
| `DG1-16` | HK-D5 — Legacy 26 보호 범위 | ① 승인 | 차단 | — |
| `DG1-17` | HK-D6 C1 개정 — 실행자 · 원장 · 독립성 증빙 | ① 개정 승인 | 차단 | — |
| `DG1-18` | HK-D7 분리 승인 원칙 (HK-D7 발급 ≠ 663건 실행) | ① 분리 유지 | 차단 | DG-6 이중 승인 분리 유지 |
| `DG1-19` | AB-20 GitHub 서비스 제어 통신 예외 | ① DG-3 이전 승인 | 차단 | DG-3 승인에 포함(승인 경계는 DG-3 이전) |
| `DG1-20` | C1R261-M01 (Low · MINOR · 비차단) — 계약·매니페스트 시각 순서 | ① 백로그 유지 + 증거 수집기 규약 반영 | 비차단 | minor_backlog C1R261-M01 |
| `DG1-21` | C1R261-M02 (Info · MINOR · 비차단) — 과거 버전 명칭 | ① 백로그 유지 + 수집기 규약 반영 | 비차단 | minor_backlog C1R261-M02 |

- 차단 집계: 즉시 차단 **15건**(`DG1-01`~`05`, `08`, `09`, `12`~`19`) · 조건부 차단 **4건**(`06`, `07`, `10`, `11`) · 비차단 **2건**(`20`, `21`) = **21건**.
- 조건부 4건의 조건: `DG1-06` `/workspace/c1/`는 DG-3 capability probe에서 실제 경로 충돌 확인을 조건으로 채택 · `DG1-07` ALL_445는 실제 대상 일치 확인을 조건으로 유지 · `DG1-10` `ownership_epoch=1`은 최초 초기화 조건 충족 시 채택 · `DG1-11` 후보 잔여 창 360초는 실제 환경 지연 검증 후 확정.

### 2.3 비차단 MINOR 백로그 2건 (DG1-20·DG1-21, 권고 ①)

| ID | 심각도 | 내용 | 처리 |
|---|---|---|---|
| `C1R261-M01` | Low · MINOR · 비차단 | 계약 생성 시각과 게시 매니페스트 시각의 순서 | 백로그 유지 + 증거 수집기 규약 반영. 실제 파일이 매니페스트 생성 이후 변경됐다는 증거는 아님. R2.6.1 원본 수정·재게시 없음. 실제 PRE-A에서 승인 유효기간·사건 순서 판정 시각에 걸리면 **차단 조건으로 승격** |
| `C1R261-M02` | Info · MINOR · 비차단 | 일부 증거의 과거 버전 명칭 유지 | 백로그 유지 + 수집기 규약 반영(버전 문자열 단독 귀속 금지, Case·실행 ID·기준선 핀·산출물 핀 함께 연결). R2.6.1 원본 수정·재게시 없음 |

## 3. 다음 단계 `DG-3` capability probe — 승인 카드·실행 패키지 초안 요청

### 3.1 왜 지금 DG-3인가

- Astra Round 10 §12.4: DG-3는 "실제 환경 구성" 게이트로 `CONDITIONAL`, §13.2: `DG-3`와 `DG-4`는 승인 범위가 갖춰지는 즉시 **병렬 착수** 권고(승인 기록은 분리).
- DG-1에서 `DG1-19`(AB-20 통신 예외, **DG-3 이전 승인**)와 `DG1-14`(HK-D3: DG-3 실측 후 L3 채택 또는 L0+L1+L2 위험 수용 결정 순서)가 확정되었습니다.
- DG-3는 `PRE-A` 항목 중 **#2 `ELR1-F07-G1-PR-02`(L3 가능성)** 와 **#19 `TR-GATE-01-PR-02`(실행 호스트·권한 경계)** 를 실측하며, `DG1-06` `/workspace/c1/` 실제 경로 충돌 확인의 장이기도 합니다.
- DG-3는 **실제 환경 변경을 동반하는 첫 승인 단위**입니다. 현재는 **아무것도 실행·변경하지 않았습니다**(조직 Actions 설정 변경 0 · 워크플로 커밋 0 · job 실행 0).

### 3.2 DG-3 승인 범위 초안 (카드에 담아야 할 변경 범위)

1. 조직 Actions 정책을 **`rhk103-iaas-lab/iaas-sim` 저장소 한정 허용**으로 변경.
2. standard hosted runner(`ubuntu-24.04`) 유효 정책 확인(필요 시 재저장).
3. `iaas-sim`에 **최소 프로브 워크플로 1개 추가 커밋**(기존 4파일 무수정): `on: workflow_dispatch`만 · `permissions: {}` · `runs-on: ubuntu-24.04` · `timeout-minutes: 10`(≤600초) · 동시성 1 · 외부 action 0 · secret 참조 0 · 파일명 예 `iaas-c1-capability-probe.yml`(워크플로 저장소 경로). **이 게시물에는 워크플로 파일을 포함하지 않으며**, 초안은 실행 패키지 문서로만 제출해 주세요.
4. HK가 `workflow_dispatch`로 **1회 실행**(1 job, ≤10분 = ≤10 job-minutes).
5. **`AB-20`** GitHub 서비스 제어·결과 전달 통신 예외 — 승인 경계는 **DG-3 이전**(R1 C1D-N14 정정). 제품 후보·테스트 코드 외부 통신·임의 이미지 다운로드는 금지.

### 3.3 측정 항목 초안 (읽기 전용·더미만, 실제 제품 663건 0)

- 호스트·계정: `id` · `uname` · `hostname` · `nproc` · `free`
- Python 3.12 경로·버전
- `sudo` 가능 여부
- `/workspace` 생성 가능성 + **`/workspace/c1/` 실제 경로 충돌 확인**(`DG1-06` 조건)
- **L3 가능성**: `unshare -m` · `sudo mount --bind -o ro` · `chattr +i` (가능/불가를 `SUPPORTED_MEASURED` / `UNSUPPORTED_MEASURED` / `UNCONFIRMED`로 정직 기록, 논리 경로 검사만으로 L3 인정 금지)
- 네트워크 격리: `unshare -n` · 사전 존재 승인 이미지 한정 docker 여부
- `/tmp` 상태 · 자원 한도(`ulimit`)
- job 후 Actions 분 사용량(HK UI 확인)

### 3.4 제약·롤백·중단·비용 (카드에 명시 요청)

- **롤백**: ⓐ 조직 Actions를 다시 **Disabled** ⓑ 워크플로 커밋 `revert`(HK) 또는 파일 삭제 커밋 ⓒ 남는 것은 GitHub run 로그·사용 분(90일 보존)뿐.
- **중단 조건**: python3.12 부재 · sudo 불가 · `/workspace` 생성 불가 등 → C1 전제 재판정, DG-4 보류.
- **비용**: `$0` 전제(`additional_charge_ceiling_microusd=0` · `actual_billing_microusd=null` · `cost_ceiling_usd=0`). 포함 사용량 잔여(≥65분) 확인은 DG-2 7값 확인 필요 — 현재 **UNCONFIRMED**(미확인이면 `COST_CEILING_CONFIRMED=false` → DISPATCH 차단).
- **안전 경계**: HK 단독 승인 · 보호 원본 무접촉 · 승인 중복 소비·재사용 금지 · UNKNOWN 자동 정상 승격 금지 · 미측정 결과 PASS 승격 금지 · 자동 재시도·자동 재개 금지 · `D-03` 완전 분리.

### 3.5 요청 산출물 (Astra 작성)

1. **DG-3 승인 카드 초안** — 승인 단위·승인 문구, 변경 범위 5항목(§3.2), 측정 항목(§3.3), `AB-20` 예외 문구, HK-D3 결정 트리거(실측값→`SUPPORTED_MEASURED`/`UNSUPPORTED_MEASURED`), 롤백·중단 조건, 비용·자원 한도, 예상 job 수·시간(1 job ≤600초).
2. **DG-3 실행 패키지 초안** — 최소 프로브 워크플로 YAML 초안, 프로브 스크립트(읽기 전용·더미), 출력 JSON 스키마, `PRE-A` #2·#19 증거 기록 필드(BRIDGE-01 계약 5필드 `measurement_source`·`synthetic_measurement`·`metric`·`measured_value`·`raw_evidence_sha256`), 실패 시 처리(실패 기록 후 HK 보고, 자동 재시도 0), 파일 핀·체크섬 규약.
3. **판정·권고** — `DG1-01`~`DG1-21` 항목별로 결정 기록이 카드 권고와 일치하는지 검토(`PASS`/`CONDITIONAL`/`FAIL`/`NOT_VERIFIED`), DG-3 승인 카드·실행 패키지 초안의 충분성·경계 적합성·누락 여부 검토, `DG-3`와 `DG-4` 병렬 진행 시 순서·의존성 권고, `DG1-06` `/workspace/c1/` 조건 확인 절차와 `DG1-14` HK-D3 결정 트리거 권고.

## 4. 참고 — PRE-A 28개·최소 경로 현황 (준비 팩 요약)

- `PRE_A: NOT_RUN` · **`SATISFIED 0/28`** · `VERIFIED_READONLY 4`(#5 `ELR1-F07-G1-PR-05` · #15 `ELR1-F07-G4-PR-03` · #22 `TR-GATE-02-PR-03` · #23 `TR-GATE-03-PR-01`) · `NOT_RUN 24` · 28/28 `blocks_dispatch=true` · 담당 분포 실행자 17 · HK 7 · Astra 4.
- 예정 단계 분류: DG-1 기록형 7(#6·10·14·16·18·21·28) · **DG-3 probe 2(#2·19)** · DG-5 측정 12(#1·3·4·7·8·9·11·12·17·20·24·27) · 정적·설계 검토 3(#13·25·26) · VERIFIED 재확인 4(#5·15·22·23).
- 최소 경로(`02-CRITICAL-PATH-TO-FIRST-663.md`): HK 승인·결정 최소 7회(`DG-1` ✓ → **`DG-3` 다음** → `HK-D3` → `DG-4` → `DG-5` → `DG-6a` HK-D7 발급 → `DG-6b` 실제 663건 실행 승인). `DG-2`는 이미 `PASS` 유지(추가 승인 0회). 자원 ESTIMATE: 총 4~5 job · 최대 55~65 job-minutes · 비용 상한 `$0`(실측·청구 아님).
- DISPATCH 불변조건: `(PRE-A 28 SATISFIED) ∧ (HK-D7 ISSUED) ∧ (PRE-B 2 VERIFIED) ∧ (INV-D03=TRUE)` + 링크·독립 검증·환경 재검증 등. `execution_plan_sha256=null (NOT_COMPUTED)` · `HK-D7: NOT_ISSUED` · `EXECUTION: BLOCKED`.

## 5. 이 게시물 파일 목록

- 제어 파일 3종(`iaas-dg1-pre-a-readiness-pack-20270101/` 루트): `00-DG1-HK-APPROVAL-RECORD.json`(12,870 B, sha256 `a6260e23067118848307f773fd3e50803930d48a66529adc0ad052840951de9c`) · `01-REVIEW-REQUEST.md` · `SHA256SUMS.txt`(상위 8항목)
- `readiness-pack/` 6파일(§1.2 표 — 원본 5파일 + 원본 `SHA256SUMS.txt`, 총 246,846 B, 원본 바이트 그대로, `sha256sum -c` 5/5 OK)
- 합계 **9파일**. 아카이브(zip) 없음. `__pycache__` 0. 숨김 파일 0.
- 사전 안전 스캔: **`PASS_0_HITS`**(이메일·토큰·키·VM IP·전화·실명·`D-03` 수치 0건 — 준비 팩 `03-SAFETY-SCAN.json` 및 게시 전 스캔 기록).

## 6. 재게시·무변경 경계

- 부모 IAAS 커밋 `9fe125e940e7f05ff50ed51206f26e4814032714`(`Pilot-029` / R2.6.1, 50파일)은 **재게시하지 않았습니다**(`r2_6_1_republished=false`). 커밋 참조만 사용합니다.
- git parent `2d4c6670dc2a5aa5fff72f84f902737aa62e4d90`는 선행 비-IAAS 게시 커밋이며 무변경입니다. 이번 커밋은 새 폴더만 추가합니다(`added`만, `modified=0`, `deleted=0`).
- 동결 원본 8루트·905엔트리 / 44,750,230 B 기준선·`rhk103/dart`·운영 서버·`D-03` **무접촉**.

## 7. 확인 요청 항목 (요약)

1. `00-DG1-HK-APPROVAL-RECORD.json`이 HK 결정(`#182984`, `2027-01-01T13:16:12+09:00 KST`)과 `00-DG1-HK-DECISION-CARD.md`의 권고 21건을 1:1로 정확히 기록했는가? (항목별 `DG1-01`~`DG1-21`)
2. `DG-1`을 정책 결정 완료(`PASS`)로 전환하고 DG-1 HK 미결정 항목 0건으로 기준선을 갱신해도 되는가?
3. `DG-3` 승인 카드 초안이 승인 단위·변경 범위·AB-20·롤백·중단·비용·1 job ≤600초 예산을 빠짐없이 담았는가? 누락·과도한 범위·추가 안전장치가 필요한가?
4. `DG-3` 실행 패키지 초안(프로브 워크플로 YAML·스크립트·출력 스키마·PRE-A #2·#19 기록 필드)이 `DG1-06` `/workspace/c1/` 충돌 확인과 `DG1-14` HK-D3 결정에 필요한 실측을 충분히 산출하는가?
5. 추가 자료 요청·신규 발견 결함이 있으면 `findings`·`additional_material_requests`에 적어 주세요.

## 8. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문(표·근거·판정 근거 포함, 생략 없음)을 먼저 작성하고, **맨 마지막에 아래 기계 검증용 요약 JSON 블록 하나**를 붙여 주세요.
- 골격:

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-DG1-PRE-A-READINESS-PACK-20270101",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-R2-6-1-PILOT-029-R10",
  "reply_to_message_id": "MSG-9ce808c7dd1efd009698e8a398d04e34",
  "round": 1,
  "auditor": "ASTRA",
  "record_id": "IAAS-DG1-HK-DECISION-001",
  "approval_record_sha256": "a6260e23067118848307f773fd3e50803930d48a66529adc0ad052840951de9c",
  "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED | BLOCK",
  "rationale": "...",
  "dg1_decision_record_review": {
    "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED",
    "summary": "...",
    "evidence_ref": "...",
    "items_reviewed": 21,
    "items_recorded_correctly": 21,
    "missing_or_mismatch": []
  },
  "dg1_item_reviews": {
    "DG1-01": {"verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}
  },
  "dg3_approval_card_draft_review": {
    "scope_and_change_boundary": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "workflow_yaml_constraints": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "probe_measurements": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "ab20_exception": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "workspace_c1_conflict_check": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "l3_capability_decision_hooks": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "budget_and_cost": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "rollback_and_abort": {"verdict": "...", "summary": "...", "evidence_ref": "..."}
  },
  "dg3_execution_package_draft_review": {
    "probe_workflow_draft": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "probe_script_draft": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "evidence_record_fields": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "failure_handling": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "pin_and_checksum": {"verdict": "...", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "00-DG1-HK-APPROVAL-RECORD.json", "sha256": "a6260e23067118848307f773fd3e50803930d48a66529adc0ad052840951de9c"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2027-01-01T05:00:00Z"
}
```

- `dg1_item_reviews`는 `DG1-01`~`DG1-21` **21개 키 전부**를 넣어 주세요(각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`).
- `artifacts_verified`에는 실제로 읽고 확인한 파일의 `{"artifact_id", "sha256"}`을 넣어 주세요(최소한 `00-DG1-HK-APPROVAL-RECORD.json`, `readiness-pack/00-DG1-HK-DECISION-CARD.md`, `readiness-pack/01-PRE-A-28-EVIDENCE-MAP.json`).
- `approval_issued`는 **항상 `false`**입니다 — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `findings`는 신규로 발견한 사항 배열(없으면 `[]`), `additional_material_requests`는 추가 자료 요청 배열(없으면 `[]`)입니다.
