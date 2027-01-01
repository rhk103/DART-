# 01 — PRE-A 28개 실제 근거 대응표 (읽기 전용 준비 팩)

| 구분 | 내용 |
|---|---|
| 생성 시각(KST) | 2027-01-01T13:09:07+09:00 |
| 문서 성격 | **HK 결정·PRE-A 준비 참고용 읽기 전용 대응표** — 승인 기록 아님, 어떤 권한도 부여하지 않는다(`approval_issued=false`) |
| 기준 상태 | C1 설계 정정 R2.6.1 `PILOT-029` Round 10 **PASS** (Handover v14.25) · `PRE_A: NOT_RUN` · `SATISFIED 0/28` · `HK-D7: NOT_ISSUED` · `EXECUTION: BLOCKED` · 실제 663건 `NOT_RUN` |
| 조건 정의 원본 | `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.json` (`e22b0358…`, 수정 0) · R2.1 `PATCH-01` 적용 뷰가 유효 계약 |
| 기계용 대응표 | `01-PRE-A-28-EVIDENCE-MAP.json` (이 문서와 동일 데이터) |

## 0. 상태 요약

| 상태 | 건수 | 의미 |
|---|---:|---|
| VERIFIED_READONLY | 4 | 로컬 동결 문서·JSON 정적 대조만으로 기대값 일치를 확인. **C1 호스트 실측·HK 승인·Astra 최종 판정을 대체하지 않으며 PRE-A SATISFIED가 아니다** |
| NOT_RUN | 24 | 아직 측정하지 않음(실측 0회) |
| **SATISFIED** | **0** | 실제 충족 0/28 |

- VERIFIED_READONLY 4건: `ELR1-F07-G1-PR-05`(#5), `ELR1-F07-G4-PR-03`(#15), `TR-GATE-02-PR-03`(#22), `TR-GATE-03-PR-01`(#23)
- 28/28 `blocks_dispatch=true` · `blocks_final_acceptance=true` · 담당 분포: 실행자 17 · HK 7 · Astra 4
- HK 결정 참조 분포(항목별 등장 횟수): HK-D1 3 · HK-D2 4 · HK-D3 3 · HK-D4 5 · HK-D5 2 · HK-D6 6

### 예정 검증 단계별 분포 (이 팩의 계획 분류 — ESTIMATE)

| 예정 단계 | 건수 | 항목 |
|---|---:|---|
| DG-1 HK 결정·기록 (실행 job 0) | 7 | #6 `ELR1-F07-G2-PR-01`, #10 `ELR1-F07-G3-PR-01`, #14 `ELR1-F07-G4-PR-02`, #16 `ELR1-F07-G5-PR-01`, #18 `TR-GATE-01-PR-01`, #21 `TR-GATE-02-PR-02`, #28 `TR-GATE-05-PR-03` |
| DG-3 capability probe (1 job, ≤600 s) | 2 | #2 `ELR1-F07-G1-PR-02`, #19 `TR-GATE-01-PR-02` |
| DG-5 PRE-A 측정 job (1 job, ≤600 s) | 12 | #1 `ELR1-F07-G1-PR-01`, #3 `ELR1-F07-G1-PR-03`, #4 `ELR1-F07-G1-PR-04`, #7 `ELR1-F07-G2-PR-02`, #8 `ELR1-F07-G2-PR-03`, #9 `ELR1-F07-G2-PR-04`, #11 `ELR1-F07-G3-PR-02`, #12 `ELR1-F07-G3-PR-03`, #17 `ELR1-F07-G5-PR-02`, #20 `TR-GATE-01-PR-03`, #24 `TR-GATE-03-PR-02`, #27 `TR-GATE-05-PR-02` |
| PRE-A 정적·설계 검토 (job 0, Astra·실행자) | 3 | #13 `ELR1-F07-G4-PR-01`, #25 `TR-GATE-04-PR-01`, #26 `TR-GATE-04-PR-02` |
| VERIFIED_READONLY 완료 — 재확인만 (job 0) | 4 | #5 `ELR1-F07-G1-PR-05`, #15 `ELR1-F07-G4-PR-03`, #22 `TR-GATE-02-PR-03`, #23 `TR-GATE-03-PR-01` |

### 실행 비용·시간 예산 (ESTIMATE — R1 설계 §4.6 · 실측·청구 아님)

| 단계 | 승인 job 수 | 단일 job 상한 | 계획 최대 job-minutes | 비고 |
|---|---:|---:|---:|---|
| DG-3 capability probe | 1 | 600 | 10 | AB-20 통신 예외 승인 필요(R1 정정: DG-3 이전) |
| DG-4 backend conformance(합성) | 0~1 | 600 | 0~10 | 오프라인 구현이면 0, runner 시험 시 1 |
| DG-5 PRE-A 측정 | 1 | 600 | 10 | — |
| DG-6 Phase-1 consume | 1 | 600 | 10 | 제품 실행 0 |
| DG-6 Phase-2 execute | 1 | 1500 | 25 | 후보 4종 포함 |
| 복구·재검증 | 0 | — | 0 | 별도 HK 승인 없이는 0 |
| **합계(최대)** | **4~5** | — | **55~65** | 계획 상한, 실사용·청구 아님 |

- `additional_charge_ceiling_microusd=0`(상한) · `actual_billing_microusd=null`(미관측) · `cost_ceiling_usd=0`(추가 과금 유발 요소 미사용 전제). 포함 사용량 잔여(≥65분) 확인은 DG-2 7값 확인 필요 — **현재 UNCONFIRMED**.

## 1. 28개 전수 요약표

| # | 조건 ID | 무엇을 확인해야 하는가 | 현재 상태 | 예정 단계 | 필요한 HK 승인·입력 | 담당 |
|---:|---|---|---|---|---|---|
| 1 | `ELR1-F07-G1-PR-01` | C1 precheck runner(c1_precheck_runner.py) 경유로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…) — legacy 직접 호… | NOT_RUN | DG-5 측정 | HK-D1(361 보존 후보 확정 — DG1-12) 기록 필요. 실행 승인: DG-5. 별도 추가 입력 없음. | 실행자 |
| 2 | `ELR1-F07-G1-PR-02` | 실행자 호스트 L3(read-only bind-mount) 가능성 실측(불가 시 UNSUPPORTED_MEASURED 로 기록) | NOT_RUN | DG-3 probe | HK-D3(실측 후 L3 채택 또는 L0+L1+L2 위험 수용 — DG1-14) 결정 필요. DG-3 승인 + AB-20 통신 예외(DG1-19) + HK workflow_dispatch 1회 트리거. | 실행자 |
| 3 | `ELR1-F07-G1-PR-03` | L1 채택 시 원래 모드(st_mode) 스냅샷 기록 후 chmod a-w 적용·write 비트 0 확인 | NOT_RUN | DG-5 측정 | HK-D3 결정에 따라 L1 채택 시에만 수행(미채택 시 NOT_APPLICABLE_CONDITION_NOT_MET 근거 기록). 실행 승인: DG-5. | 실행자 |
| 4 | `ELR1-F07-G1-PR-04` | 래퍼 L2 audit-hook 쓰기 거부 활성 확인(E2E·Mailbox 래퍼 frozen_write_violations=0 설계) | NOT_RUN | DG-5 측정 | HK-D4(래퍼 2종 승인·핀 고정 — DG1-15). 실행 승인: DG-5. | 실행자 |
| 5 | `ELR1-F07-G1-PR-05` | OBS-01: L0+L1+L2 를 L3 동등으로 자동 인정하지 않음 · OS 강제 미실측은 UNCONFIRMED 유지 | VERIFIED_READONLY | 완료(재확인) | HK-D3(결정 ③) 참조. 정적 확인 항목 — 별도 승인 기록 불요(최종 판정 권위 Astra·HK). | Astra |
| 6 | `ELR1-F07-G2-PR-01` | hk 가 경로 레이아웃 승인(/workspace/.tmp/iaas_real_exec_02/, /workspace/downloads/iaas-real-exec-02/, 원장 위치) | NOT_RUN | DG-1 기록 | HK-D2 C1 개정 승인(DG1-13) + 승인 카드/레코드에 C1 경로 레이아웃 명시(§2.2 매핑표 — runner /workspace 재현, 원장은 GitHub ledger/v1로 대체, c1_precheck 일회성 scra… | HK |
| 7 | `ELR1-F07-G2-PR-02` | 빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인 | NOT_RUN | DG-5 측정 | HK-D2 C1 개정(경로 레이아웃) 선행. 실행 승인: DG-5. | 실행자 |
| 8 | `ELR1-F07-G2-PR-03` | 후보별 확정 argv 가 전용 경로만 가리킴 확인(Runtime candidate 위치 인자·Adapter --out/--sandbox·Mailbox 래퍼 --results/--trace/--tr… | NOT_RUN | DG-5 측정 | HK-D2 C1 개정 선행. 실행 승인: DG-5. | 실행자 |
| 9 | `ELR1-F07-G2-PR-04` | 기본 경로 미지정 차단 확인(래퍼 pre-refusal EXIT 64) | NOT_RUN | DG-5 측정 | 별도 HK-D 없음(기존 승인 범위 내 PRE-A 실측) — 실행 승인: DG-5. | 실행자 |
| 10 | `ELR1-F07-G3-PR-01` | hk 가 E2E 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 승인 + SHA-256 핀 고정 | NOT_RUN | DG-1 기록 | HK-D4 승인(DG1-15): E2E 래퍼 0.5.0-r4(130,842 B · 3f5ba558…) · Mailbox 래퍼 0.4.0-r4(139,209 B · e4319d90…) 승인 + SHA-256 핀 고정. | HK |
| 11 | `ELR1-F07-G3-PR-02` | 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 109·130 핀 대조(PRE 검증, 실패 시 exit 78) | NOT_RUN | DG-5 측정 | HK-D4 선행. 실행 승인: DG-5. | 실행자 |
| 12 | `ELR1-F07-G3-PR-03` | 정책 remap 1필드(temp_area.root) 사본 계약·합성 RR-01~44 검증 완료 확인 | NOT_RUN | DG-5 측정 | HK-D4 선행. 실행 승인: DG-5. | 실행자 |
| 13 | `ELR1-F07-G4-PR-01` | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인(R1) | NOT_RUN | 정적 검토 | 별도 HK-D 없음 — Astra 정적 추적(HK 확인). | Astra |
| 14 | `ELR1-F07-G4-PR-02` | --no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok·results[] 128·artifact_bytes·무결성 재계산) 승인 | NOT_RUN | DG-1 기록 | HK-D4 승인(DG1-15): --no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok · results[] 128 · artifact_bytes · 무결성 재계산). | HK |
| 15 | `ELR1-F07-G4-PR-03` | Runtime stdout 원문 바이트 캡처·재검증 계약 확인 | VERIFIED_READONLY | 완료(재확인) | 별도 HK-D 없음. 최종 판정은 Astra. | 실행자 |
| 16 | `ELR1-F07-G5-PR-01` | hk 가 26파일 보호 범위 승인(legacy-26-dependencies.json, 26/1,822,768B, aggregate e9591cc2…) | NOT_RUN | DG-1 기록 | HK-D5 승인(DG1-16) + HK-D1(DG1-12): legacy-26-dependencies.json 26파일 / 1,822,768 B / aggregate e9591cc2… 보호 범위 승인. | HK |
| 17 | `ELR1-F07-G5-PR-02` | PRE_EXEC 26파일 SHA-256 대조 일치 | NOT_RUN | DG-5 측정 | HK-D5 선행. 실행 승인: DG-5. | 실행자 |
| 18 | `TR-GATE-01-PR-01` | 실행자 신원·독립성 증빙 | NOT_RUN | DG-1 기록 | HK-D6 C1 개정(DG1-17) + 실행자 독립성 증빙 기록: org People(HK 1) · collaborator 0 · Pickle App 미설치(재확인) · 워크플로 트리거 주체(HK) · run identity(run… | HK |
| 19 | `TR-GATE-01-PR-02` | 실행 호스트·권한 경계 확인 | NOT_RUN | DG-3 probe | HK-D6 선행. DG-3 승인 + HK workflow_dispatch 1회. | 실행자 |
| 20 | `TR-GATE-01-PR-03` | 실행 전 112+30파일 SHA-256 독립 재산출 | NOT_RUN | DG-5 측정 | HK-D1 선행. 실행 승인: DG-5. | 실행자 |
| 21 | `TR-GATE-02-PR-02` | 원장 영속 위치(비임시) 승인 | NOT_RUN | DG-1 기록 | HK-D2·HK-D6 C1 개정 승인(DG1-13·DG1-17): 원장 영속 위치 = rhk103-iaas-lab/iaas-evidence ledger/v1 브랜치(권장 L-A). /workspace/iaas-executor-led… | HK |
| 22 | `TR-GATE-02-PR-03` | 합성 원장 시험 결과 대조 | VERIFIED_READONLY | 완료(재확인) | HK-D6 참조. 최종 판정은 Astra. | Astra |
| 23 | `TR-GATE-03-PR-01` | 관측 기능·자원 한도 집행 설정 확인 | VERIFIED_READONLY | 완료(재확인) | 별도 HK-D 없음 — 최종 한도 값은 HK-D7 발급 레코드에서 확정. | 실행자 |
| 24 | `TR-GATE-03-PR-02` | 합성 관측으로 계측기 검증 | NOT_RUN | DG-5 측정 | 별도 HK-D 없음 — 실행 승인: DG-5. | 실행자 |
| 25 | `TR-GATE-04-PR-01` | 실제 Mailbox 후보의 내구성 시험 설계·저장소 위치 확인 (Mailbox 저장소 내구성·원자성 대상 — GitHub 승인 원장과 무관) | NOT_RUN | 정적 검토 | 별도 HK-D 없음 — PRE-A 정적·설계 확인(실행자 주담당, Astra 검증). | 실행자 |
| 26 | `TR-GATE-04-PR-02` | 실제 Mailbox v0.13 합성 내구성 검증 범위·잔여 한계 확인 (GitHub 승인 원장 CAS 시험 아님) | NOT_RUN | 정적 검토 | 별도 HK-D 없음 — Astra 주담당, 실행자 병행. | Astra |
| 27 | `TR-GATE-05-PR-02` | 실제 인증·권한 경계 독립 확인 | NOT_RUN | DG-5 측정 | HK-D6(DG1-17) 참조. 실행 승인: DG-5. 실제 발급 자격의 실효 권한 검증은 HK-D7 이후 S04-G1(ES04-01~05)로 분리(DG1-05). | 실행자 |
| 28 | `TR-GATE-05-PR-03` | 개발자/실행자 권한 분리 | NOT_RUN | DG-1 기록 | HK-D6 C1 개정(DG1-17) + 개발자/실행자 권한 분리 기록: org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한. | HK |

## 2. 항목별 1:1 상세

### 2.1 DG-1 HK 결정·기록형 (실행 job 0)

#### #6 `ELR1-F07-G2-PR-01` — 전용 출력 위치 확정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | hk 가 경로 레이아웃 승인(/workspace/.tmp/iaas_real_exec_02/, /workspace/downloads/iaas-real-exec-02/, 원장 위치) |
| 기대값 | HK의 경로 레이아웃 승인 기록 존재: `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). · C1 precheck 일회성 scratch `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/` |
| 필요한 HK 승인·입력 | HK-D2 C1 개정 승인(DG1-13) + 승인 카드/레코드에 C1 경로 레이아웃 명시(§2.2 매핑표 — runner /workspace 재현, 원장은 GitHub ledger/v1로 대체, c1_precheck 일회성 scratch 경로 포함). |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미승인 상태이면 dispatch 차단. 승인 없이 경로를 만들거나 쓰지 않음. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK (병행: Astra) |
| HK 결정 참조 | HK-D2 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-c1-r2-c-manifest-prea-20261231/execution-input-manifest.json` · sha256 `194cb339aaeabe1cf0a832f3da53a1ffce7958bc45b03012a67377c452b34110` · 540,559 B
  - 확인 내용: 445 입력 목적지 절대경로(/workspace/…) 정본

**비고**: 현재 HK 승인 기록 없음 → NOT_RUN.

**C1 정정 메모(원문)**: C1 보완형은 원장을 runner 밖 `iaas-evidence` `ledger/v1`로 옮기므로 HK-D2 결정의 C1 개정이 필요하다(§2.1·§2.2·02-HK-DECISION-GATE). R2-C(C1R1-N06·N09): precheck 일회성 scratch 경로를 경로 레이아웃 승인 범위에 추가하고, 445 입력 목적지 절대경로를 `/workspace/...`로 전수 정정한 manifest를 참조한다.

**확인 방법(원문 요약 없이 그대로)**: HK 승인 기록(HK-D2 결정) 확인: 승인 카드/레코드 참조에 C1 경로 레이아웃(§2.2 매핑표 — runner `/workspace` 재현, 원장 위치는 GitHub `ledger/v1`로 대체) 명시. 또한 C1 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json` 및 `.../probe`)를 승인 경로 레이아웃에 포함하고, 445 입력 목적지 절대경로는 정정 manifest(`execution-input-manifest.json`, destination=`/workspace/...`)를 따른다.

#### #10 `ELR1-F07-G3-PR-01` — 109개 ID 전수 확보

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | hk 가 E2E 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 승인 + SHA-256 핀 고정 |
| 기대값 | HK의 래퍼 2종 승인·핀 고정 기록 존재(미승인·핀 불일치 시 dispatch 차단). |
| 필요한 HK 승인·입력 | HK-D4 승인(DG1-15): E2E 래퍼 0.5.0-r4(130,842 B · 3f5ba558…) · Mailbox 래퍼 0.4.0-r4(139,209 B · e4319d90…) 승인 + SHA-256 핀 고정. |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미승인 또는 핀 불일치 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK (병행: Astra) |
| HK 결정 참조 | HK-D4 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-independent-execution-readiness-01-r4/e2e_109_collector_wrapper.py` · sha256 `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` · 130,842 B
  - 확인 내용: E2E 래퍼 0.5.0-r4 파일 실재·해시 일치
- `downloads/iaas-independent-execution-readiness-01-r4/mailbox_130_collector_wrapper.py` · sha256 `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` · 139,209 B
  - 확인 내용: Mailbox 래퍼 0.4.0-r4 파일 실재·해시 일치

**비고**: 현재 HK 승인 기록 없음 → NOT_RUN.

**C1 정정 메모(원문)**: C1에서도 래퍼 바이트 무수정(핀 동일).

**확인 방법(원문 요약 없이 그대로)**: HK 승인 기록(HK-D4) 확인: E2E 래퍼 `0.5.0-r4`(130,842 B, `3f5ba558…`)·Mailbox 래퍼 `0.4.0-r4`(139,209 B, `e4319d90…`) 승인 + SHA-256 핀 고정.

#### #14 `ELR1-F07-G4-PR-02` — readback 검증 보존

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | --no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok·results[] 128·artifact_bytes·무결성 재계산) 승인 |
| 기대값 | HK가 계약을 승인한 기록 존재(미승인 시 dispatch 차단). |
| 필요한 HK 승인·입력 | HK-D4 승인(DG1-15): --no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok · results[] 128 · artifact_bytes · 무결성 재계산). |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미승인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK |
| HK 결정 참조 | HK-D4 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 현재 HK 승인 기록 없음 → NOT_RUN.

**C1 정정 메모(원문)**: C1에서도 동일 계약(변경 없음).

**확인 방법(원문 요약 없이 그대로)**: HK 승인 기록 확인: `--no-out` 금지 계약 및 Adapter 최종 성공 계약(stdout `artifact_readback_ok`·`results[]` 128·`artifact_bytes`·integrity 재계산).

#### #16 `ELR1-F07-G5-PR-01` — 이전 의존성 고정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | hk 가 26파일 보호 범위 승인(legacy-26-dependencies.json, 26/1,822,768B, aggregate e9591cc2…) |
| 기대값 | HK의 26파일 보호 범위 승인 기록 존재(미승인 시 dispatch 차단). |
| 필요한 HK 승인·입력 | HK-D5 승인(DG1-16) + HK-D1(DG1-12): legacy-26-dependencies.json 26파일 / 1,822,768 B / aggregate e9591cc2… 보호 범위 승인. |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미승인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK (병행: Astra) |
| HK 결정 참조 | HK-D1, HK-D5 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-independent-execution-readiness-01/legacy-26-dependencies.json` · sha256 `fb583c52ba61a61f34ce4cf772eec3f7e19cec5a5d1ae03b7183a9945c98f9ba` · 14,602 B
  - 확인 내용: 26파일 의존성 목록 원본
- `downloads/iaas-c1-r2-c-manifest-prea-20261231/verifiability-361-26-112-30.json` · sha256 `654453d290d02901a3e762ac1ec046cbcb90c734ceea75ff6baa6e78d4f6c5fd` · 6,177 B
  - 확인 내용: legacy_26: 26 files · 1,822,768 B · aggregate e9591cc2… matches pin

**비고**: 현재 HK 승인 기록 없음 → NOT_RUN.

**C1 정정 메모(원문)**: C1에서도 변경 없음.

**확인 방법(원문 요약 없이 그대로)**: HK 승인 기록(HK-D5) 확인: 이전 의존성 26파일 보호 범위 승인(`legacy-26-dependencies.json`, 26파일/1,822,768 B, aggregate `e9591cc2…`).

#### #18 `TR-GATE-01-PR-01` — 실행 소스·실제 메모리 코드 동일성, 실행자 독립성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실행자 신원·독립성 증빙 |
| 기대값 | 개발자와 분리된 실행자(주체·호스트·계정)가 지정·증빙 기록됨. |
| 필요한 HK 승인·입력 | HK-D6 C1 개정(DG1-17) + 실행자 독립성 증빙 기록: org People(HK 1) · collaborator 0 · Pickle App 미설치(재확인) · 워크플로 트리거 주체(HK) · run identity(run_id·run_attempt·workflow_ref@commit·triggering_actor) · OIDC claims. |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미지정·미증빙 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK (병행: 실행자, Astra) |
| HK 결정 참조 | HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 현재 기록 없음 → NOT_RUN. run identity·OIDC claims는 DG-3·실행 시점에 생성된다.

**C1 정정 메모(원문)**: C1 실행자 = HK 트리거 GitHub Actions workflow on `rhk103-iaas-lab/iaas-sim`, GitHub-hosted `ubuntu-24.04` 일회성 VM. 증빙은 §2.3 참조.

**확인 방법(원문 요약 없이 그대로)**: HK-D6 결정 기록 + 실행자 독립성 증빙: org People(HK 1)·collaborator 0·Pickle App 미설치(재확인)·워크플로 트리거 주체(HK)·run identity(`run_id`·`run_attempt`·`workflow_ref@commit`·`triggering_actor`)·OIDC claims를 기록.

#### #21 `TR-GATE-02-PR-02` — 승인 단일사용·영속성·다중 실행자 원자성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 원장 영속 위치(비임시) 승인 |
| 기대값 | 원장 영속 위치(비임시)를 승인한 기록 존재(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). |
| 필요한 HK 승인·입력 | HK-D2·HK-D6 C1 개정 승인(DG1-13·DG1-17): 원장 영속 위치 = rhk103-iaas-lab/iaas-evidence ledger/v1 브랜치(권장 L-A). /workspace/iaas-executor-ledger/는 runner에 만들지 않음. |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미승인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK |
| HK 결정 참조 | HK-D2, HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 현재 HK 승인 기록 없음 → NOT_RUN.

**C1 정정 메모(원문)**: C1은 `/workspace/iaas-executor-ledger/`를 runner에 만들지 않는다. 영속 위치는 `rhk103-iaas-lab/iaas-evidence` `ledger/v1` 브랜치(권장 L-A). HK-D2/D6 개정 결정 필요.

**확인 방법(원문 요약 없이 그대로)**: HK 승인 기록 확인(원장 영속 위치).

#### #28 `TR-GATE-05-PR-03` — 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 개발자/실행자 권한 분리 |
| 기대값 | 개발자/실행자 권한 분리가 확인·기록됨(분리 미확인 시 dispatch 차단). |
| 필요한 HK 승인·입력 | HK-D6 C1 개정(DG1-17) + 개발자/실행자 권한 분리 기록: org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한. |
| 예상 실행 비용·시간 | 0 job · $0 · DG-1 통합 결정 카드 1건에 포함(문서 기록만) · 추가 과금 0 전제(additional_charge_ceiling_microusd=0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 분리 미확인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | HK (병행: 실행자) |
| HK 결정 참조 | HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: C1: 개발자(Pickle) org 미가입·App 미설치(재확인 필요) · 실행자 = HK 트리거 워크플로 · 증거 = HK 통제 저장소.

**C1 정정 메모(원문)**: C1: 개발자(Pickle) org 미가입·App 미설치(재확인 필요) · 실행자 = HK 트리거 워크플로 · 증거 = HK 통제 저장소.

**확인 방법(원문 요약 없이 그대로)**: 개발자/실행자 권한 분리 확인·기록(HK-D6): org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한.

### 2.2 DG-3 capability probe 실측형 (1 job ≤600 s)

#### #2 `ELR1-F07-G1-PR-02` — 동결 원본 무변경

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실행자 호스트 L3(read-only bind-mount) 가능성 실측(불가 시 UNSUPPORTED_MEASURED 로 기록) |
| 기대값 | 실행자 호스트에서 L3(read-only bind-mount) 가능 여부의 명령·출력·오류 실측 기록. 가능 → L3 채택 계획 / 불가 → `UNSUPPORTED_MEASURED`(HK-D3 위험 수용 근거, 0·PASS 승격 금지). |
| 필요한 HK 승인·입력 | HK-D3(실측 후 L3 채택 또는 L0+L1+L2 위험 수용 — DG1-14) 결정 필요. DG-3 승인 + AB-20 통신 예외(DG1-19) + HK workflow_dispatch 1회 트리거. |
| 예상 실행 비용·시간 | DG-3 capability probe 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 실측 자체를 하지 않으면 G1 PRE 미충족으로 dispatch 중단. `UNSUPPORTED_MEASURED` 는 중단 사유가 아니라 HK 결정 ③(위험 수용 여부)로 넘기는 근거. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra, HK(결정 ③)) |
| HK 결정 참조 | HK-D3 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-exec-02-r1-prereq-package-r1-20261229/gates-matrix.json` · sha256 `2dbd14be32281df619832303867388cd5e39fc6a9a4357b559f380421e350bb7` · 126,620 B
  - 확인 내용: exec_pre_n03_l3_states.current_state={support_possibility:UNCONFIRMED, actual_enforcement:UNCONFIRMED, risk_acceptance:NOT_DECIDED}
- `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` · sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` · 78,727 B
  - 확인 내용: os_readonly_enforcement.status=UNCONFIRMED · measured=false · l0_l1_l2_equivalent_to_l3=false · l0_l1_l2_defense_in_depth_only=true

**비고**: 후보 수단(sudo mount --bind -o ro · unshare -m · chattr +i · docker -v :ro) 전부 미실측(UNCONFIRMED). support_possibility 축에 SUPPORTED_MEASURED 또는 UNSUPPORTED_MEASURED로만 기록.

**C1 정정 메모(원문)**: C1 = GitHub-hosted `ubuntu-24.04` runner. 후보 수단: `sudo mount --bind -o ro`, `unshare -m` 마운트 네임스페이스, `chattr +i`, Docker `-v :ro`. 모두 미실측(`UNCONFIRMED`).

**확인 방법(원문 요약 없이 그대로)**: C1 runner(ubuntu-24.04) capability probe(승인된 최소 1 job ≤10분): `id`·`uname -a`·`sudo -n true`·`unshare -m true`·`sudo mount --bind -o ro <더미> <더미마운트>`·`unshare -n true`·`chattr +i`·`docker --version`·`/tmp` 마운트 상태를 명령·출력·오류와 함께 기록. 결과를 `support_possibility` 축에 `SUPPORTED_MEASURED` 또는 `UNSUPPORTED_MEASURED`로만 기록(강제 입증 아님).

#### #19 `TR-GATE-01-PR-02` — 실행 소스·실제 메모리 코드 동일성, 실행자 독립성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실행 호스트·권한 경계 확인 |
| 기대값 | 실행 호스트·계정·권한 경계 실측 기록. |
| 필요한 HK 승인·입력 | HK-D6 선행. DG-3 승인 + HK workflow_dispatch 1회. |
| 예상 실행 비용·시간 | DG-3 capability probe 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 경계가 불명확하면 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 실측 항목: hostname·uname·uid(1001 추정)·sudo 가능 여부·/workspace 생성 가능 여부·마운트·네임스페이스·권한 경계.

**C1 정정 메모(원문)**: C1 = GitHub-hosted runner. 실측 항목: uid(1001 추정), sudo, `/workspace` 생성 가능 여부, 마운트·네임스페이스.

**확인 방법(원문 요약 없이 그대로)**: C1 runner capability probe에서 hostname·uname·uid·sudo 가능 여부·마운트/네임스페이스·권한 경계 실측 기록.

### 2.3 DG-5 PRE-A 측정 job 실측형 (1 job ≤600 s)

#### #1 `ELR1-F07-G1-PR-01` — 동결 원본 무변경

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | C1 precheck runner(c1_precheck_runner.py) 경유로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…) — legacy 직접 호출 금지 |
| 기대값 | 361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · 26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · raw는 전용 일회성 scratch에만 생성 · 최종 결과는 C1 output guard가 승인 결과 슬롯에 독점 생성 · raw/최종 파일 해시·측정 메타데이터 기록 완비. 의미 불변조건 4종 참. |
| 필요한 HK 승인·입력 | HK-D1(361 보존 후보 확정 — DG1-12) 기록 필요. 실행 승인: DG-5. 별도 추가 입력 없음. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고. 승인 결과 슬롯에 대한 legacy 직접 호출, scratch 밖 쓰기, C1 output guard 외의 최종 결과 생성이 확인되면 즉시 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측). 단, 일회성 scratch 정리 상태는 runner가 관찰·기록(probe_dir_cleanup_observed)하며, 정리 미확인 상태에서 추가 삭제를 하지 않고 승인 슬롯·보호 원본은 자동 삭제하지 않는다. |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D1 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-c1-r2-c-manifest-prea-20261231/verifiability-361-26-112-30.json` · sha256 `654453d290d02901a3e762ac1ec046cbcb90c734ceea75ff6baa6e78d4f6c5fd` · 6,177 B
  - 확인 내용: preserved_361: 361 files · 19,449,397 B · aggregate fddf421e… == pin(fddf421e…) · aggregate_matches_pin=true / legacy_26: 26 files · 1,822,768 B · aggregate e9591cc2… == pin(e9591cc2…) · aggregate_matches_pin=true
- `downloads/iaas-c1-r2-c-manifest-prea-20261231/execution-input-manifest.json` · sha256 `194cb339aaeabe1cf0a832f3da53a1ffce7958bc45b03012a67377c452b34110` · 540,559 B
  - 확인 내용: 445 엔트리 실행 입력 manifest(목적지 절대경로 /workspace/…)

**로컬 예비 관측(참고 — C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출(전용 스크립트, 파일 쓰기 0): 361/361 일치 changed 0 missing 0 aggregate=fddf421e… / 26/26 일치 changed 0 missing 0 aggregate=e9591cc2…

**비고**: 로컬 예비 재산출 361/361·26/26 일치(changed 0, missing 0) — C1 runner 실측 기록이 아니다(NOT_RUN).

**C1 정정 메모(원문)**: R2-C(C1R1-N09): R1 #01 measurement_method에 남아 있던 legacy direct 호출(승인 슬롯을 --out으로 전달)을 제거했다. c1_precheck_runner.py 경유 · 일회성 scratch · C1 output guard 독점 생성 경계로 교체. 동결 readonly_precheck.py 무수정(5b853875…). 로컬 예비 재산출은 일치하나 이는 C1 PRE-A 실측 기록이 아니다.

**확인 방법(원문 요약 없이 그대로)**: C1 precheck runner(c1_precheck_runner.py)가 승인된 PRE-A 측정을 시작한다. (1) runner가 새 실행 단위의 일회성 scratch를 만들고 기존 동결 precheck의 `--out`을 전용 일회성 scratch /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json 로, `--probe-dir`를 전용 disposable probe /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe 로 지정한다. 두 경로는 사전 비어 있고 승인 결과 슬롯·보호 원본과 분리된다. (2) 동결 /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py 호출은 runner 내부에서만(서브프로세스) 일어난다. readonly_precheck.py는 수정하지 않는다(16,851 B 5b853875…). 승인 결과 슬롯으로 향하는 직접 호출은 금지한다(0건). (3) 원본 361+26 재계산은 기존 동결 검증 기능을 그대로 쓴다. runner가 raw JSON을 읽어 expected/measured aggregate 2종·changed/missing/size_mismatch/added_in_watched_dirs 계약을 검증한다. (4) 최종 결과 JSON은 C1 output guard(c1_output_guard.py)가 승인 결과 슬롯에 O_CREAT|O_EXCL|O_NOFOLLOW + FD 재검증으로 독점 생성한다. (5) 원자료(raw) 파일 해시와 최종 결과 파일 해시를 C1 evidence record로 기록한다. 측정 시각·hostname(runner)·python 버전·argv·raw_exit_code를 기록한다. 의미 불변조건: PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true · DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false · RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true · FINAL_RESULT_CREATOR_IS_C1_GUARD=true.

#### #3 `ELR1-F07-G1-PR-03` — 동결 원본 무변경

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | L1 채택 시 원래 모드(st_mode) 스냅샷 기록 후 chmod a-w 적용·write 비트 0 확인 |
| 기대값 | 스냅샷 기록 후 `chmod a-w` 적용·write 비트 0 실측·원복 후 재해시 동일. 스냅샷 없는 chmod 금지. |
| 필요한 HK 승인·입력 | HK-D3 결정에 따라 L1 채택 시에만 수행(미채택 시 NOT_APPLICABLE_CONDITION_NOT_MET 근거 기록). 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 스냅샷 미기록 상태에서 chmod 를 시도하면 즉시 중단. 원복 실패 시 실행 중단·즉시 복구 절차·HK 보고. |
| 롤백·복구 | 실행 창 종료 시 또는 중단 시 원래 st_mode 로 원복하고 재해시 동일 확인(G1-PO-02). |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D3 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: L1 채택 조건부 항목 — 스냅샷 없는 chmod 금지 · 원복 후 재해시 동일 확인(G1-PO-02). C1 runner 파일 소유자·uid(1000 아닐 가능성) 스냅샷 포함.

**C1 정정 메모(원문)**: C1 runner의 파일 소유자는 runner 계정(uid 1000이 아닐 가능성) — 스냅샷·소유자 uid 재측정 포함.

**확인 방법(원문 요약 없이 그대로)**: L1 채택 시에만: 361+26 파일의 원래 `st_mode`(및 소유자 uid) 스냅샷 JSON 기록 → `chmod a-w` → write 비트 0 확인 → 실행 창 종료/중단 시 원래 모드 원복 → 재해시 동일 확인. 미채택 시 `NOT_APPLICABLE_CONDITION_NOT_MET` 근거 기록.

#### #4 `ELR1-F07-G1-PR-04` — 동결 원본 무변경

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 래퍼 L2 audit-hook 쓰기 거부 활성 확인(E2E·Mailbox 래퍼 frozen_write_violations=0 설계) |
| 기대값 | 래퍼 2종 SHA가 핀과 일치하고 L2 audit-hook 쓰기 거부가 활성임을 자기시험/로그로 확인. |
| 필요한 HK 승인·입력 | HK-D4(래퍼 2종 승인·핀 고정 — DG1-15). 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 핀 불일치(RR-42 계약) 또는 hook 비활성 확인 시 dispatch 중단(기존 승인 후보 사용 불가). |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D4 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-independent-execution-readiness-01-r4/e2e_109_collector_wrapper.py` · sha256 `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` · 130,842 B
  - 확인 내용: E2E 래퍼 0.5.0-r4 — 130,842 B · sha256 3f5ba558… 핀 일치(로컬 재해시)
- `downloads/iaas-independent-execution-readiness-01-r4/mailbox_130_collector_wrapper.py` · sha256 `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` · 139,209 B
  - 확인 내용: Mailbox 래퍼 0.4.0-r4 — 139,209 B · sha256 e4319d90… 핀 일치(로컬 재해시)

**로컬 예비 관측(참고 — C1 실측 아님)**: 2026-12-31 로컬 sha256sum: E2E 3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e(130,842 B) 일치 / Mailbox e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86(139,209 B) 일치. L2 자기시험 미실행.

**비고**: 로컬 파일 해시는 핀과 일치 확인. L2 audit-hook 쓰기 거부 자기시험은 미실행.

**C1 정정 메모(원문)**: C1 runner prepare 후 래퍼 해시 재확인 + L2 자기시험 실행. 로컬 해시는 핀과 일치 확인(읽기 전용).

**확인 방법(원문 요약 없이 그대로)**: 래퍼 2종 SHA-256 재산출(E2E `3f5ba558…` 130,842 B / Mailbox `e4319d90…` 139,209 B)과 L2 audit-hook 쓰기 거부 자기시험/로그 확인.

#### #7 `ELR1-F07-G2-PR-02` — 전용 출력 위치 확정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인 |
| 기대값 | 승인 슬롯 비어 있음·권한 확인 완료·기존 파일 0(덮어쓰기 금지 O_EXCL). |
| 필요한 HK 승인·입력 | HK-D2 C1 개정(경로 레이아웃) 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 슬롯이 비어 있지 않거나 기존 파일이 있으면 실행 전 차단(삭제 0). |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 |
| HK 결정 참조 | HK-D2 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 일회성 runner VM은 새 VM이라 슬롯이 신규 — prepare 단계가 슬롯을 미리 만들지 않음을 확인.

**C1 정정 메모(원문)**: 일회성 runner VM은 새 VM이라 슬롯이 신규이나, prepare 단계가 슬롯을 미리 만들지 않음을 확인한다.

**확인 방법(원문 요약 없이 그대로)**: C1 runner prepare 후 승인 슬롯이 비어 있음(또는 미존재)·권한 초기화 완료·기존 파일 0 확인. prepare가 슬롯을 만들지 않았음을 기록.

#### #8 `ELR1-F07-G2-PR-03` — 전용 출력 위치 확정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 후보별 확정 argv 가 전용 경로만 가리킴 확인(Runtime candidate 위치 인자·Adapter --out/--sandbox·Mailbox 래퍼 --results/--trace/--track-c·E2E 래퍼 4경로) |
| 기대값 | 4후보 확정 argv가 exact_slots와 완전 일치(불일치 exit 64·쓰기 0). |
| 필요한 HK 승인·입력 | HK-D2 C1 개정 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 하나라도 다르면 exit 64·쓰기 0 으로 차단, 실행 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D2 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-exec-02-r1-prereq-package-r1-20261229/02-EXEC-02-R1-EXECUTION-PLAN-DRAFT.md` · sha256 `4075a650be59fdca1c225343cedbaf49e866b2903bfde35c340d5a6ae7323214` · 27,574 B
  - 확인 내용: EXEC-02-R1 계획 §6의 4후보 argv(문서)
- `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` · sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` · 78,727 B
  - 확인 내용: approved_paths_proposed.exact_slots

**로컬 예비 관측(참고 — C1 실측 아님)**: EXEC-02-R1 계획 §6의 4후보 argv가 R4 후보 exact_slots와 문자열상 일치함을 문서 대조 확인(명령 실제 조립·실행 대조는 미수행).

**비고**: 문서상 argv 문자열 일치만 로컬 대조 확인 — 명령 실제 조립·실행 대조는 미수행.

**C1 정정 메모(원문)**: C1 runner에서도 동일 절대경로 문자열을 재현하므로 argv 변경 0. runner 전용 추가 경로 없음(원장만 호스트 밖).

**확인 방법(원문 요약 없이 그대로)**: 4후보 확정 argv를 R4 후보 `approved_paths_proposed.exact_slots`와 `resolve()` 기준 완전 일치 대조(타 후보 슬롯·이전 트랙·금지 루트 0).

#### #9 `ELR1-F07-G2-PR-04` — 전용 출력 위치 확정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 기본 경로 미지정 차단 확인(래퍼 pre-refusal EXIT 64) |
| 기대값 | 기본 경로 미지정·승인 밖 경로 지정 시 래퍼 pre-refusal EXIT 64·쓰기 0 자기시험 통과. |
| 필요한 HK 승인·입력 | 별도 HK-D 없음(기존 승인 범위 내 PRE-A 실측) — 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 차단이 작동하지 않으면 dispatch 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: 래퍼 2종 pre-refusal 자기시험(기본 경로 미지정·승인 밖 경로 → exit 64·쓰기 0).

**C1 정정 메모(원문)**: C1 runner prepare 후 동일 자기시험.

**확인 방법(원문 요약 없이 그대로)**: 래퍼 2종 pre-refusal 자기시험: 기본 경로 미지정 또는 승인 밖 경로 지정 시 exit 64·쓰기 0 확인.

#### #11 `ELR1-F07-G3-PR-02` — 109개 ID 전수 확보

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 109·130 핀 대조(PRE 검증, 실패 시 exit 78) |
| 기대값 | 동결 소스 핀·기대 ID 핀 대조 일치, 래퍼 PRE 검증 exit 78 미발생. |
| 필요한 HK 승인·입력 | HK-D4 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 불일치 시 래퍼 PRE 검증 exit 78 로 dispatch 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D4 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json` · sha256 `11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3` · 66,614 B
  - 확인 내용: expected-test-ids.json — 66,614 B · sha256 11aeed55… (로컬 읽기 전용 확인)
- `downloads/iaas-independent-execution-readiness-01-r1/mailbox_130_expected_ids.json` · sha256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` · 1,640 B
  - 확인 내용: mailbox_130_expected_ids.json — 1,640 B · sha256 481368b0… (로컬 읽기 전용 확인)

**로컬 예비 관측(참고 — C1 실측 아님)**: 2026-12-31 로컬: mailbox_130_expected_ids.json sha256 481368b0…(1,640 B)·expected-test-ids.json sha256 11aeed55…(66,614 B) 일치. 래퍼 PRE 검증 exit 78 시험은 미실행.

**비고**: 동결 소스 핀(E2E 4파일·Mailbox 2파일)·기대 ID 핀(E2E 109 046e48f5… · Mailbox 130 6a14509b…) 대조와 래퍼 PRE 검증 exit 78 시험은 미실행.

**C1 정정 메모(원문)**: C1 runner prepare 후 래퍼 PRE 검증 실행. 로컬 기대 ID 파일 해시는 일치 확인.

**확인 방법(원문 요약 없이 그대로)**: 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 핀(E2E 109 `046e48f5…`·Mailbox 130 `6a14509b…`) 대조 + 래퍼 PRE 검증 exit 78 미발생 확인.

#### #12 `ELR1-F07-G3-PR-03` — 109개 ID 전수 확보

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 정책 remap 1필드(temp_area.root) 사본 계약·합성 RR-01~44 검증 완료 확인 |
| 기대값 | 정책 remap이 `temp_area.root` 1필드 사본 계약임이 확인되고 합성 RR 검증 완료 기록 대조. |
| 필요한 HK 승인·입력 | HK-D4 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 계약 위반(2필드 이상 변경 등) 확인 시 dispatch 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D4 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-independent-execution-readiness-01-r4/rr-01-76-results.json` · sha256 `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` · 344,883 B
  - 확인 내용: rr-01-76-results.json summary: total 76 · pass 76 · fail 0 · parity_status PASS (로컬 읽기 전용 확인)

**로컬 예비 관측(참고 — C1 실측 아님)**: rr-01-76-results.json summary: total 76 · pass 76 · fail 0 · parity_status PASS (로컬 읽기 전용 확인).

**비고**: 정책 remap temp_area.root 1필드 사본 계약 문서는 별도 확인 필요(C1 runner는 기존 경로 재현이라 remap 변경 없음).

**C1 정정 메모(원문)**: C1 runner는 기존 경로 재현이므로 remap 계약 변경 없음. 로컬 RR 결과 76/76 PASS 확인. remap 1필드 계약 문서는 별도 확인 필요.

**확인 방법(원문 요약 없이 그대로)**: 정책 remap `temp_area.root` 1필드 사본 계약 기록 확인 + 합성 RR-01~76(포함 RR-01~44) 결과 대조.

#### #17 `ELR1-F07-G5-PR-02` — 이전 의존성 고정

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | PRE_EXEC 26파일 SHA-256 대조 일치 |
| 기대값 | PRE_EXEC 26파일 SHA-256 대조 aggregate `e9591cc2…` 일치. |
| 필요한 HK 승인·입력 | HK-D5 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 불일치 시 dispatch 중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 |
| HK 결정 참조 | HK-D5 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-c1-r2-c-manifest-prea-20261231/verifiability-361-26-112-30.json` · sha256 `654453d290d02901a3e762ac1ec046cbcb90c734ceea75ff6baa6e78d4f6c5fd` · 6,177 B
  - 확인 내용: legacy_26: 26 files · 1,822,768 B · aggregate e9591cc2… matches pin
- `downloads/iaas-independent-execution-readiness-01/legacy-26-dependencies.json` · sha256 `fb583c52ba61a61f34ce4cf772eec3f7e19cec5a5d1ae03b7183a9945c98f9ba` · 14,602 B
  - 확인 내용: 26파일 목록

**로컬 예비 관측(참고 — C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출: 26/26 일치, changed 0, missing 0, aggregate=e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 (1,822,768 B).

**비고**: 로컬 예비 재산출 26/26 일치(changed 0, missing 0) — C1 runner 실측 아님.

**C1 정정 메모(원문)**: C1 runner에서 재산출. 로컬 예비 재산출은 일치 확인.

**확인 방법(원문 요약 없이 그대로)**: C1 runner prepare 후 26파일 SHA-256 재산출 → aggregate `e9591cc2…` 대조.

#### #20 `TR-GATE-01-PR-03` — 실행 소스·실제 메모리 코드 동일성, 실행자 독립성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실행 전 112+30파일 SHA-256 독립 재산출 |
| 기대값 | 실행 전 112+30파일 SHA-256 재산출 값이 기준선 핀과 일치(112=`708d637b…`, 30=`773f7a6f…`). |
| 필요한 HK 승인·입력 | HK-D1 선행. 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 불일치 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D1 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- `downloads/iaas-c1-r2-c-manifest-prea-20261231/verifiability-361-26-112-30.json` · sha256 `654453d290d02901a3e762ac1ec046cbcb90c734ceea75ff6baa6e78d4f6c5fd` · 6,177 B
  - 확인 내용: FROZEN_112: 112 files · 12,050,981 B · aggregate 708d637b… matches pin / V100_30: 30 files · 533,408 B · aggregate 773f7a6f… matches pin

**로컬 예비 관측(참고 — C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출: FROZEN_112 112/112 aggregate=708d637b… 일치(12,050,981 B), V100_30 30/30 aggregate=773f7a6f… 일치(533,408 B).

**비고**: 로컬 예비 재산출 112/112·30/30 일치 — C1 runner 실측 아님.

**C1 정정 메모(원문)**: C1 runner에서 독립 재산출. 로컬 예비 재산출은 일치 확인.

**확인 방법(원문 요약 없이 그대로)**: C1 runner prepare 후 112+30파일 SHA-256 독립 재산출(대응 aggregate 대조).

#### #24 `TR-GATE-03-PR-02` — 실제 시간·CPU·메모리·비용 관측

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 합성 관측으로 계측기 검증 |
| 기대값 | 합성 관측으로 계측기 검증 기록 존재(미검증 시 dispatch 차단). |
| 필요한 HK 승인·입력 | 별도 HK-D 없음 — 실행 승인: DG-5. |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미검증 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: C1 runner에서 동일 계측기 검증(또는 C1 실행 계층 합성 시험에 포함).

**C1 정정 메모(원문)**: C1 runner에서 동일 계측기 검증(또는 C1 실행 계층 합성 시험에 포함).

**확인 방법(원문 요약 없이 그대로)**: 합성 관측으로 계측기(wall/CPU/RSS/임시 용량) 검증 기록 확인.

#### #27 `TR-GATE-05-PR-02` — 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실제 인증·권한 경계 독립 확인 |
| 기대값 | 실제 인증·권한 경계 독립 확인 기록. |
| 필요한 HK 승인·입력 | HK-D6(DG1-17) 참조. 실행 승인: DG-5. 실제 발급 자격의 실효 권한 검증은 HK-D7 이후 S04-G1(ES04-01~05)로 분리(DG1-05). |
| 예상 실행 비용·시간 | DG-5 PRE-A 측정 1 job(≤600 s, timeout-minutes: 10) 내 포함 · 최대 10 job-minutes · 추가 job 0 · $0 상한(추가 과금 0) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미확인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | true |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: C1: top-level permissions: {} · job별 최소 권한 · iaas-evidence contents: write 한정 토큰 · secret 최소 노출.

**C1 정정 메모(원문)**: C1: top-level `permissions: {}`·job별 최소 권한·`iaas-evidence` contents: write 한정 토큰·secret 최소 노출.

**확인 방법(원문 요약 없이 그대로)**: 실제 인증·권한 경계 독립 확인: 워크플로 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한 실측 기록.

### 2.4 PRE-A 정적·설계 검토형 (job 0)

#### #13 `ELR1-F07-G4-PR-01` — readback 검증 보존

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인(R1) |
| 기대값 | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 추적 결과 우회 0. |
| 필요한 HK 승인·입력 | 별도 HK-D 없음 — Astra 정적 추적(HK 확인). |
| 예상 실행 비용·시간 | 0 job · $0 · 정적 문서 대조(실행 시간 없음) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 우회가 발견되면 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | Astra (병행: HK) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- 현재 실제 근거 파일: **없음** — 미실측(NOT_RUN)

**비고**: C1의 prepare·guard·ledger 어댑터도 동일 정적 추적 대상.

**C1 정정 메모(원문)**: C1의 prepare·guard·ledger 어댑터도 동일 정적 추적 대상.

**확인 방법(원문 요약 없이 그대로)**: 래퍼·경로가 readback 코드 경로를 우회하지 않음의 정적 추적(Astra) — 우회 0 기록.

#### #25 `TR-GATE-04-PR-01` — 실제 Mailbox 저장소 내구성·원자성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실제 Mailbox 후보의 내구성 시험 설계·저장소 위치 확인 (Mailbox 저장소 내구성·원자성 대상 — GitHub 승인 원장과 무관) |
| 기대값 | 다음 7개 항목이 기록으로 확인됨: ① 실제 Mailbox 저장 경로 2종 + 출력 슬롯 3종(exact_slots 일치) ② 격리 파일시스템(실행별 1회용 track_c, DB 없음·JSONL) ③ 원자성 시험 조건(V1 보존·V2 임시 슬롯·fsync·read-back·os.replace·torn tail·addendum 멱등) ④ 재시작 조건(SIGKILL 후 재오픈·복구 1회) ⑤ ENOSPC 시험 대상·안전 범위(격리 scratch 한정, 실제 ENOSPC 미실측이면 명시) ⑥ 실제 후보(v0.13 120,432 B `834fbcba…`)와 합성 fixture(3,650 B) 구분 ⑦ VM 소실≠프로세스 재시작 구분(VM 소실 시 Mailbox 상태 소멸, C1 범위 밖). GitHub 승인 원장(`iaas-evidence` `ledger/v1`) 시험은 이 항목의 검증 대상이 아니다. |
| 필요한 HK 승인·입력 | 별도 HK-D 없음 — PRE-A 정적·설계 확인(실행자 주담당, Astra 검증). |
| 예상 실행 비용·시간 | 0 job · $0 · 정적 문서 대조(실행 시간 없음) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 설계·위치 중 하나라도 미확인이거나 GitHub 승인 원장 시험으로 대체된 경우 dispatch 차단(실행 0). |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` · sha256 `4c3708fa9e4cdf0ce5716c0180ec1ada2b9c313a538f91982126e6cfebe5a24a` · 30,874 B
  - 확인 내용: v0.13 오프라인 보고서(시험 범위·한계 절)
- `downloads/iaas-mailbox-offline-v013/durable_mailbox.py` · sha256 `834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be` · 120,432 B
  - 확인 내용: v0.13 durable_mailbox.py — 120,432 B · sha256 834fbcba…
- `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` · sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` · 78,727 B
  - 확인 내용: approved_paths_proposed.exact_slots: mailbox_track_c · mailbox_state_dir · mailbox 결과 슬롯 3종

**조건 정의 원본이 기재한 상태 근거**

- R1 설계 §3.4 (C1D-N16 복원 계약)
- EXEC-02-R1 gates-matrix.json TR-GATE-04 원문

**비고**: GitHub 승인 원장 시험은 이 항목 대상 아님(#21·#22 및 C1 원장 사전 계약 LC-01~15로 분리).

**C1 정정 메모(원문)**: R1(C1D-N16) 복원: Pilot-020은 이 항목을 `iaas-evidence` `ledger/v1` 저장 위치 확인으로 대응시켰으나 원문 TR-GATE-04 대상은 실제 Mailbox 저장소의 내구성·원자성이다. Mailbox 저장소와 승인 원장은 별개 계약이다. GitHub 원장 시험(CAS·재시작·롤백)은 #21·#22와 C1 원장 사전 계약(LC-01~15)으로 이동했다.

**확인 방법(원문 요약 없이 그대로)**: PRE-A 정적·설계 확인(실행 전): (1) 실제 Mailbox 후보가 사용할 저장 경로 — R4 `approved_paths_proposed.exact_slots`의 `mailbox_track_c`=`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c`(저널·증거 슬롯) 및 `mailbox_state_dir`=`/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state`; 결과 슬롯 `mailbox_results`·`mailbox_trace`·`mailbox_manifest`는 `/workspace/downloads/iaas-real-exec-02/results/mailbox/`. (2) 시험용 격리 파일시스템·데이터베이스 — Mailbox v0.13은 로컬 JSONL 저널 + 증거 슬롯(별도 DB 없음, 운영 PostgreSQL 범위 밖)이며, C1에서는 VM 내 동일 호스트 파일시스템의 실행별 1회용 `track_c` 슬롯만 사용하고 이전 실행·타 후보 슬롯을 재사용하지 않는다. (3) 원자성 시험 조건 — 기존 정상 증거 V1 보존, V2 별도 임시 슬롯(`.next`) `flush+fsync+read-back` 후 `os.replace()`, 갱신 중단·가드 거부·부분 쓰기·torn tail·`recovery_id` addendum 멱등. (4) 재시작 조건 — 같은 VM 안에서 자식 프로세스 SIGKILL 후 재오픈·복구 1회 적용·동일 재오픈 3회 무변경. (5) ENOSPC 시험 대상·안전 범위 — C1 전용 격리 scratch(`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c` 등)만 대상; 보호 원본·`/workspace/downloads`·`/tmp`·타 후보 슬롯 대상 0; 실제 디스크 고갈 유발이 불가·금지이면 `fault_inject` 예외 주입과 제한 용량 더미로 대체하고 '실제 ENOSPC 미실측'을 명시. (6) 실제 후보와 합성 fixture의 차이 — R4 `fixtures/synth_mailbox/durable_mailbox.py` 3,650 B는 collector 자기시험용 최소 fixture이고, 실제 후보는 `iaas-mailbox-offline-v013/durable_mailbox.py` 120,432 B(`834fbcba…`)이다; 합성 fixture 결과를 실제 후보 내구성 충족으로 대체하지 않는다. (7) VM 소실과 프로세스 재시작의 차이 — 프로세스 재시작은 동일 VM 디스크의 저널로 복구 가능하나, GitHub-hosted VM 소실 시 VM 내부 `track_c`·저널·증거 슬롯은 함께 소멸한다; C1의 Mailbox 내구성 범위는 '동일 VM 프로세스 재시작'이며 'VM 소실을 넘는 Mailbox 상태 영속'은 C1 범위 밖(미제공)으로 명시한다.

#### #26 `TR-GATE-04-PR-02` — 실제 Mailbox 저장소 내구성·원자성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 실제 Mailbox v0.13 합성 내구성 검증 범위·잔여 한계 확인 (GitHub 승인 원장 CAS 시험 아님) |
| 기대값 | 다음이 기록으로 확인됨: ① Mailbox v0.13 합성 내구성 검증 범위(B1-01~06·v0.12 회귀, 제출 보고 기준 PASS) ② 잔여 한계 MBL-04(실 ENOSPC/fsync 미검증)·MBL-05(ACKED↔HK 승인권한 분리 정책 단계)·MBL-06(세부 미확인) ③ C1 IN_EXEC에서 재현할 내구성 반례 목록 ④ Track B-R1 읽기 전용 재판정 대체 불가 ⑤ 합성 시험≠실제 저장소 검증 구분 ⑥ GitHub 승인 원장 시험 분리 확인. '합성 PASS'를 '실제 Mailbox 저장소 내구성 충족'으로 승격하지 않는다. |
| 필요한 HK 승인·입력 | 별도 HK-D 없음 — Astra 주담당, 실행자 병행. |
| 예상 실행 비용·시간 | 0 job · $0 · 정적 문서 대조(실행 시간 없음) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 범위·한계 미확인, 합성→실제 승격, 또는 GitHub 원장 시험으로 대체된 경우 dispatch 차단(실행 0). |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | Astra (병행: 실행자) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **NOT_RUN** — PRE-A 실측 미수행 — 측정 전 상태 |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` · sha256 `4c3708fa9e4cdf0ce5716c0180ec1ada2b9c313a538f91982126e6cfebe5a24a` · 30,874 B
  - 확인 내용: §⑪·§⑬ B1-01~06 · v0.12 회귀 · MBL-04~06 잔여(세부 일부 로컬 문서 미확인)
- `downloads/iaas-mailbox-offline-v013/durable_mailbox.py` · sha256 `834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be` · 120,432 B
  - 확인 내용: v0.13 durable_mailbox.py — 120,432 B · sha256 834fbcba…

**조건 정의 원본이 기재한 상태 근거**

- R1 설계 §3.4 (C1D-N16 복원 계약)
- iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md §⑪·§⑬

**비고**: MBL-06 세부 정의는 로컬 문서에서 미확인 → 미확인 유지. 합성 PASS를 실제 Mailbox 저장소 내구성 충족으로 승격하지 않는다.

**C1 정정 메모(원문)**: R1(C1D-N16) 복원: Pilot-020은 이 항목을 GitHub 원장의 CAS 경쟁·모호 실패 복구 검증으로 대응시켰다(오류). 합성 내구성 범위·실제 재현 반례·Track B 한계를 Mailbox 저장소 대상으로 되돌리고, GitHub 원장 시험은 #21·#22 및 신규 C1 원장 사전 계약으로 분리했다.

**확인 방법(원문 요약 없이 그대로)**: PRE-A 범위 확인(Astra 주담당, 실행자 병행): (1) 기존 Mailbox v0.13의 합성 내구성 검증 범위 — `iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` §⑪·§⑬의 B1-01~06(기존 증거 보존·원자 교체·손상+tail 개방 거부·addendum 멱등·반복 재오픈) 및 v0.12 회귀 시험 결과 대조. (2) 기존 MBL 잔여 항목 — MBL-04(ENOSPC·flush/fsync 실패 등 OS 수준 장애, 디렉터리 fsync 미검증), MBL-05(`ACKED` 상태와 실제 HK 승인 권한의 분리, 정책 문서 단계), MBL-06(원문 라벨 'MBL-04~06 잔여'에만 존재; 로컬 문서에서 세부 정의 미확인 → 미확인 유지). (3) 실제 C1에서 재현할 내구성 반례 — 갱신 도중 SIGKILL(V1 또는 완성 V2 보존), 손상 증거+복구 가능 tail 동시 존재 시 개방 거부(`RECOVERY_EVIDENCE_CORRUPT`), 동일 `recovery_id` 재개 addendum 중복 0, 정상 복구 후 3회 재오픈 무변경, 가드 거부 시 기존 증거 바이트 불변. (4) 기존 Track B 한계 — Track B-R1은 읽기 전용 재판정으로 실제 저장소 내구성을 대체할 수 없다. (5) 합성 시험이 실제 저장소 검증을 대체하지 못하는 이유 — 합성은 `fault_inject` 예외·SIGKILL 모사이며 실제 디스크 고갈·실제 fsync 실패·전원 손실을 재현하지 않는다; 실제 C1 IN_EXEC(TR-GATE-04-IN-01)에서 실제 후보 저장 경로 대상 계측이 별도로 필요하다. (6) GitHub 승인 원장 CAS·재초기화·모호 실패 시험은 이 항목 대상이 아니며 #21·#22 및 C1 원장 사전 계약(LC-01~15)으로 이동.

### 2.5 VERIFIED_READONLY 완료 — 재확인만

#### #5 `ELR1-F07-G1-PR-05` — 동결 원본 무변경

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | OBS-01: L0+L1+L2 를 L3 동등으로 자동 인정하지 않음 · OS 강제 미실측은 UNCONFIRMED 유지 |
| 기대값 | L0+L1+L2를 L3로 자동 승격한 곳 0. `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true` 유지. `os_readonly_enforcement`는 5상태 모델의 별도 축으로만 전이하며 초기 상태는 UNCONFIRMED. |
| 필요한 HK 승인·입력 | HK-D3(결정 ③) 참조. 정적 확인 항목 — 별도 승인 기록 불요(최종 판정 권위 Astra·HK). |
| 예상 실행 비용·시간 | 0 job · $0 (정적 대조 완료 — 재확인만) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 자동 승격 또는 근거 없는 OS 강제 PASS 표시가 보이면 `OS_ENFORCEMENT_CLAIM_BLOCKED` 로 판정 무효·중단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | Astra (병행: HK) |
| HK 결정 참조 | HK-D3 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **VERIFIED_READONLY** — 로컬 동결 문서·JSON 정적 기록 대조만(호스트 실측 아님). 최종 판정 권위는 Astra·HK. |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-exec-02-r1-prereq-package-r1-20261229/gates-matrix.json` · sha256 `2dbd14be32281df619832303867388cd5e39fc6a9a4357b559f380421e350bb7` · 126,620 B
  - 확인 내용: exec_pre_n03_l3_states: 3축 초기 상태 + invariants(l0_l1_l2_equivalent_to_l3=false, l0_l1_l2_defense_in_depth_only=true 포함)
- `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` · sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` · 78,727 B
  - 확인 내용: os_readonly_enforcement: status=UNCONFIRMED · measured=false · os_readonly_enforcement_verified=false · l0_l1_l2_equivalent_to_l3=false · l0_l1_l2_defense_in_depth_only=true · hk_risk_acceptance_separate_from_technical_pass=true

**조건 정의 원본이 기재한 상태 근거**

- gates-matrix.json os_readonly_enforcement: status=UNCONFIRMED, measured=false, l0_l1_l2_defense_in_depth_only=true, l0_l1_l2_equivalent_to_l3=false, hk_risk_acceptance_separate_from_technical_pass=true
- gates-matrix.json exec_pre_n03_l3_states.current_state={support_possibility:UNCONFIRMED, actual_enforcement:UNCONFIRMED, risk_acceptance:NOT_DECIDED} · invariants 5개 그대로
- iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json os_readonly_enforcement: 동일 flags · status UNCONFIRMED

**비고**: 로컬 동결 문서·JSON 정적 기록 대조만(호스트 실측 아님). VERIFIED_READONLY 4건 중 1건.

**C1 정정 메모(원문)**: C1에서도 동일 불변조건 유지. C1 부록 L3 5상태 기록은 같은 축(`support_possibility`/`actual_enforcement`/`risk_acceptance`)을 쓴다.

**확인 방법(원문 요약 없이 그대로)**: 정적 기록 대조: `gates-matrix.json`의 `exec_pre_n03_l3_states`·`os_readonly_enforcement` 및 R4 후보 `os_readonly_enforcement`에서 `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true`, 초기 3축(`support_possibility=UNCONFIRMED`·`actual_enforcement=UNCONFIRMED`·`risk_acceptance=NOT_DECIDED`) 확인. 자동 승격 기록 0 확인.

#### #15 `ELR1-F07-G4-PR-03` — readback 검증 보존

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | Runtime stdout 원문 바이트 캡처·재검증 계약 확인 |
| 기대값 | Runtime stdout 원문 바이트 캡처·재검증 계약이 기록으로 확인됨(실행 시 재검증은 IN_EXEC). |
| 필요한 HK 승인·입력 | 별도 HK-D 없음. 최종 판정은 Astra. |
| 예상 실행 비용·시간 | 0 job · $0 (정적 대조 완료 — 재확인만) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 미확인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: Astra) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **VERIFIED_READONLY** — 로컬 동결 후보 JSON·계획 문서의 계약 기록 대조만. IN_EXEC 재검증은 별도. |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` · sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` · 78,727 B
  - 확인 내용: targets[0].result_capture: mode=STDOUT_JSON_CAPTURE · raw_result_array_key=checks · detail_source="stdout JSON checks[] (296 rows)" · source_results_sha256=f5add676…
- `downloads/iaas-exec-02-r1-prereq-package-r1-20261229/02-EXEC-02-R1-EXECUTION-PLAN-DRAFT.md` · sha256 `4075a650be59fdca1c225343cedbaf49e866b2903bfde35c340d5a6ae7323214` · 27,574 B
  - 확인 내용: §5.4 Runtime: stdout JSON checks[] 296행 원문 바이트 캡처 → runtime-test-results.json, stdout 원문 재검증

**조건 정의 원본이 기재한 상태 근거**

- real-execution-approval-candidate.r4.json targets[0].result_capture: mode=STDOUT_JSON_CAPTURE, raw_result_array_key=checks, detail_source='stdout JSON checks[] (296 rows)', source_results_sha256=f5add676ccad7f3497ff6afe805ffb85de88ef4c3d092eef524d78f5b2623bf7
- 02-EXEC-02-R1-EXECUTION-PLAN-DRAFT.md §5.4 Runtime: 'stdout JSON checks[] 296행 원문 바이트 캡처 → runtime-test-results.json', 'stdout 원문 재검증'

**비고**: 계약 기록 대조만. IN_EXEC 재검증은 별도. VERIFIED_READONLY 4건 중 1건.

**C1 정정 메모(원문)**: C1 runner에서도 동일 캡처·재검증 계약 적용(stdout 원문을 `runtime-test-results.json`으로 영속 후 재검증).

**확인 방법(원문 요약 없이 그대로)**: 기록 대조: R4 후보 `targets[0].result_capture`(mode `STDOUT_JSON_CAPTURE`, `raw_result_array_key=checks`, `detail_source=stdout JSON checks[] (296 rows)`, `source_results_sha256=f5add676…`, command `-I -B -S`) 및 EXEC-02-R1 계획 §5.4 Runtime 행 확인.

#### #22 `TR-GATE-02-PR-03` — 승인 단일사용·영속성·다중 실행자 원자성

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 합성 원장 시험 결과 대조 |
| 기대값 | 합성 원장 시험(단일사용·동시 1승자·재시작 생존·fail-closed·재초기화 거부·트리거 차단·6프로세스 경쟁) 결과 대조·기록. |
| 필요한 HK 승인·입력 | HK-D6 참조. 최종 판정은 Astra. |
| 예상 실행 비용·시간 | 0 job · $0 (정적 대조 완료 — 재확인만) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 불일치·미확인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | Astra (병행: 실행자) |
| HK 결정 참조 | HK-D6 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **VERIFIED_READONLY** — 기존 BRIDGE-01 R8.1 합성 원장 시험 결과(로컬 기록) 대조만. C1 GitHub-native 어댑터 시험은 Phase 2 별도. |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-real-execution-bridge-01-r8-1/test-results.json` · sha256 `cebc9c5ab43fa562ad4ee2c56d4847db61f536c3d1d3f5fbaeaa9eb08dbbdf53` · 279,813 B
  - 확인 내용: total=244 · passed=244 · failed=0 · all_pass=true (원장 시험 C-01~C-12·RC-01~RC-06 포함)
- `downloads/iaas-independent-execution-readiness-01-r4/rr-01-76-results.json` · sha256 `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` · 344,883 B
  - 확인 내용: summary: total 76 · pass 76 · fail 0 · parity_status PASS

**조건 정의 원본이 기재한 상태 근거**

- BRIDGE-01 R8.1 test-results.json: total=244, passed=244, failed=0, all_pass=true
- C-01 single-use duplicate rejected · C-02 concurrent exactly one winner · C-03 persists across restart · C-04/C-05 fail-closed · C-06 non-persistent refused · C-07 re-init refused · C-08 wipe prevented by triggers · C-09 uncertain no auto-resume · C-11 happy path · C-12 protected root refused — 전부 ok=true
- RC-01~RC-06 (approval content binding·rollback·dispatch identity·6-process race·restart no reuse·unverified authority) ok=true

**비고**: 기존 BRIDGE-01 R8.1 합성 원장 시험 결과 대조만. C1 GitHub-native 원장 어댑터 시험은 DG-4(Phase 2)에서 같은 합성 시험 세트로 별도 재수행 필요.

**C1 정정 메모(원문)**: C1 GitHub-native 원장 어댑터도 같은 합성 시험 세트를 Phase 2에서 재수행해야 한다(기존 sqlite 결과만으로 C1 어댑터 통과를 대신하지 않음).

**확인 방법(원문 요약 없이 그대로)**: 합성 원장 시험 결과 대조: BRIDGE-01 R8.1 `test-results.json` 244/244 PASS 중 원장 시험(C-01~C-12, RC-01~RC-06) 항목 확인 + R4 RR-01~76 결과.

#### #23 `TR-GATE-03-PR-01` — 실제 시간·CPU·메모리·비용 관측

| 필드 | 내용 |
|---|---|
| 무엇을 확인해야 하는가 | 관측 기능·자원 한도 집행 설정 확인 |
| 기대값 | 관측 기능·자원 한도 집행 설정 확인(템플릿 기준선: synthetic 300s·job 600s·cpu 1000m·mem 536,870,912 B·processes 64·temp 30파일/50,000,000 B·자동 재시도 0·additional_charge 0). 최종 한도 값은 HK-D7 발급 레코드에서 확정. |
| 필요한 HK 승인·입력 | 별도 HK-D 없음 — 최종 한도 값은 HK-D7 발급 레코드에서 확정. |
| 예상 실행 비용·시간 | 0 job · $0 (정적 대조 완료 — 재확인만) |
| 비용·시간 근거 | ESTIMATE — R1 설계 §4.6(C1D-N17) DG별 누적 job 수·시간표 기준(단일 job 상한 600 s). 계획 상한이며 실측·청구가 아니다. |
| 실패 시 중단 조건 | 설정 미확인 시 dispatch 차단. |
| 롤백·복구 | 해당 없음(읽기 전용 관측) |
| 담당 | 실행자 (병행: HK) |
| HK 결정 참조 | 없음 |
| 차단 | dispatch=true · final_acceptance=true · 검증=STATIC_OR_MEASURED |
| 현재 상태 | **VERIFIED_READONLY** — 템플릿 기준선 값 존재·확인 기록 대조만. C1 runner 집행 설정 실측과 최종 한도 확정(HK-D7)은 별도. |
| C1 호스트 실측 필요 | false |

**현재 실제 근거 파일**

- `downloads/iaas-exec-02-r1-prereq-package-r1-20261229/exec-02-r1-approval-package.json` · sha256 `40c6d12c6847a5286846fdd2fc63a5e54321e7fde04af47f1a30f5d8b43a1591` · 38,390 B
  - 확인 내용: resource_and_cost_ceiling: status=TEMPLATE_BASELINE_PENDING_HK_FINALIZATION · template_resource_limits={synthetic_seconds 300, job_seconds 600, cpu_millicores 1000, memory_bytes 536870912, processes 64, automatic_retries 0, additional_charge_microusd 0, temp_files_limit 30, temp_bytes_limit 50000000} · cost_ceiling_usd 0

**조건 정의 원본이 기재한 상태 근거**

- exec-02-r1-approval-package.json resource_and_cost_ceiling: status=TEMPLATE_BASELINE_PENDING_HK_FINALIZATION, template_resource_limits={synthetic_seconds:300, job_seconds:600, cpu_millicores:1000, memory_bytes:536870912, processes:64, automatic_retries:0, additional_charge_microusd:0, temp_files_limit:30, temp_bytes_limit:50000000}, cost_ceiling_usd=0

**비고**: 템플릿 기준선 값 대조만. C1 runner timeout·supervisor 한도 집행 설정, RLIMIT_FSIZE=0과 수집기 쓰기 호환(C1-RV-N04) 실측은 DG-5 잔여.

**C1 정정 메모(원문)**: C1에서 `timeout-minutes: 10`(600 s)·supervisor 한도·`additional_charge_microusd=0`을 설정 실측 확인해야 한다. `RLIMIT_FSIZE=0`과 수집기 쓰기 호환(C1-RV-N04) 확인 필요.

**확인 방법(원문 요약 없이 그대로)**: 템플릿 기준선·설정 확인: `exec-02-r1-approval-package.json` `resource_and_cost_ceiling.template_resource_limits` 값 대조 및 R4 후보 한도 기록 확인. C1 runner의 supervisor/워크플로 timeout·자원 한도 집행 설정 실측은 별도.

## 3. 공통 규칙·한계

- 이 표는 읽기 전용 준비 산출물이다. 외부 접속·조직/저장소 변경·자격 발급·PRE-A 실측·실제 663건 실행·동결 원본 수정 **0회**.
- 미실측·미확인은 `NOT_RUN`/`UNCONFIRMED`로 그대로 표기했고, 미측정 결과를 0 또는 PASS로 승격하지 않았다.
- `VERIFIED_READONLY`는 로컬 동결 문서 정적 대조일 뿐 C1 실행 호스트 실측이 아니며 PRE-A SATISFIED가 아니다(원문 status_legend).
- 모든 28개 항목이 `blocks_dispatch=true` — PRE-A 28개 전원 SATISFIED + 독립 검증 없이는 DISPATCH 불가.
- `HK-D7` 승인 레코드·`execution_plan_sha256`은 HK-D7 단계에서 HK가 발급·부여한다(현재 `null`/`NOT_COMPUTED` 유지).
- 이 문서는 HS 단독 승인권을 대체하지 않는다 — **최종 승인권자 HK**. IAAS 전용이며 D-03 자료를 포함하지 않는다(미혼합).

