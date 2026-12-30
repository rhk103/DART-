# 00 — IAAS C1 설계 보완 R1 통합 설계서 (`C1D-N01~N18` 전건 해소)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R1 통합 보완 설계 초안 — HK·Astra 검토용**. 승인 기록·환경 지정서·실행 권한 아님 |
| 차기 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R1` (권고 disposition `RETURN_FOR_TARGETED_REMEDIATION_R1` 응답) |
| 회신 대상 | `IAAS-C1-REMEDIATION-DESIGN-PILOT-020` Round 1 독립 검토 (`MSG-722cb48138b3ae638409b5a2061419ff`, `reply-raw.txt` 3,586줄 147,281 B, sha256 `de9059fc7c757dfbc8f09b0c664ab27539ad9c7d4be283c2261eeee1dbbd5870`, Handover v14.11) |
| 선행 제출 | `IAAS-C1-REMEDIATION-DESIGN-01` Pilot-020 (`00-C1-ASSESSMENT-AND-DESIGN.md` 등 4문서 181,454 B + `SHA256SUMS.txt` 370 B = 181,824 B, 게시 커밋 `d402459c994001bef6f7fd87c78e717514488c43`) — **원본 무변경** |
| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `IAAS-C1-REVIEW-V139` C1 `PARTIAL` · C2(자택 PC/WSL) 제외(2026-12-29 HK 결정) · C3 미검토 · `D-03` 완전 분리 |
| 현재 상태 | `C1_REMEDIATION_DESIGN_R1 = DRAFT_FOR_ASTRA_R2_AND_HK_REVIEW` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `HK_D7=NOT_ISSUED` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` · `actual_billing_microusd=null` · `additional_charge_ceiling_microusd=0` |
| 경계 | 외부 접속·GitHub API·push·설치·권한 변경·Actions 활성화·프로브·PRE-A 실측·제품 실행 **0회** · `rhk103/dart`·`D-03` 미접촉 · 보존 기준선 **905엔트리 / 44,750,230 B** 작업 전후 `0/0/0` |
| 산출물 | 이 문서 · `01-PRE-A-28-CHECKLIST-R1.json` · `01-PRE-A-28-CHECKLIST-R1.md` · `02-HK-DECISION-GATE-R1.md` · `03-MR-01-TO-07-EVIDENCE.md` · `04-TRACEABILITY-N01-N18.json` · `05-DIFF-SUMMARY.md` · `contracts/` 3종 · `inputs/` 2종 · `evidence/` 5종 · `mr07/` 2종 · `iaas-c1-remediation-pilot-020-all8.zip` · `SHA256SUMS.txt` |

---

## 0. 핵심 결론

1. **Astra Round 1의 `C1D-N01~N18` (Critical 4 · High 12 · Medium 2) 18건 전건과 `MR-01~07` 자료 요청에 대해 하나의 통합 R1 보완안을 제시한다.** 각 결함은 §7의 1:1 매핑표에서 설계 절·계약 파일·반례 시험·잔여 한계로 추적된다.
2. **선행 설계의 방향은 유지한다**: C1(`rhk103-iaas-lab`) 주 추진 후보, 일회성 GitHub-hosted `ubuntu-24.04` runner, 동결 코드 무수정, `/workspace` 절대경로 재현, 4집합 분리, HK 단독 승인, 추가 비용 `$0` 상한, L3 미확인 자동 승격 금지, C2 제외, `D-03` 완전 분리.
3. **구조적으로 바뀐 것 (R1의 본질)**:
   - **승인·앵커를 실행자 쓰기 권한에서 떼어냈다** — 저장소 단위 분리(`iaas-approvals`·`iaas-anchors` HK 전용, `iaas-evidence`만 실행자 쓰기 자격)와 `Contents: write` 경로 공백 제거(C1D-N06).
   - **최신성 앵커를 독립 저장소로 옮기고 소비 후 앵커를 2단계 DISPATCH의 필수 조건으로 넣었다** — 과거 정상 HEAD 롤백·소비 소실 차단(C1D-N02).
   - **1회 승인 = 1개 실행 계획(4후보 전체) 소비**로 상위·하위 단위를 분리하고 후보별 독립 실행 상태·부분 실행 정책을 고정했다(C1D-N03).
   - **DG-3/5/6의 별도 VM을 동일 환경으로 보지 않고**, 실제 실행 VM에서 원장 소비 전 `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 계층으로 PRE-A 환경 계약 30항목을 재검증한다(C1D-N08).
   - **실제 관측(`REAL_IN_PLACE_MEASUREMENT`)은 측정자와 분리된 독립 검증자 레코드로만 SATISFIED 승격**하며, 동결 모듈을 패치하지 않고 명시 인자 경로(`verification_paths=`)와 C1 검증 어댑터로 상위 PRE-A까지 연결한다(C1D-N09).
   - **PRE-A #25·#26의 대상을 GitHub 승인 원장에서 실제 Mailbox 저장소 내구성·원자성으로 복원**하고, GitHub 원장 시험은 #21·#22·C1 원장 사전 계약(`LC-01~15`)으로 이동했다(C1D-N16).
   - **기존 `readonly_precheck.py`는 무수정**하되, C1 전용 호출 래퍼(`c1_precheck_runner.py`)로 직접 쓰기·자동 삭제를 전용 일회성 scratch 안에만 가두고 승인 슬롯·증거 기록은 C1 output guard가 독점 생성한다(C1D-N13).
   - **후보별 쓰기 정책(`NO_FILE_WRITE` / `BOUNDED_FILE_WRITE`)과 자원 상한을 확정**하고 `RLIMIT_FSIZE=0` ↔ 결과 기록 충돌을 후보별 계약으로 해소한다(C1D-N15).
   - **상태 수 11→12 정정**, **참조 핀 표 32행 정정 + `bridge_phase_evidence.py` 전체 핀 추가**(C1D-N04·N18).

### 0.1 §17.2 세 가지 기술적 가능성에 대한 R1 답

Astra가 "구현에 시간을 쓰기 전에 먼저 확인해야 한다"고 한 세 질문에 대해, R1은 **$0·신규 외부 서비스 0 전제에서 가능한 경로와 그 한계를 조건부로 명시**한다(실행 전 실측은 0회, 조건 미충족 시 정직하게 NOT_ESTABLISHED·BLOCKED로 표기).

| 질문 | R1 답 | 전제 조건 | 미충족 시 정직한 상태 |
|---|---|---|---|
| ① 추가 비용·신규 외부 서비스 없이 독립된 단일사용 원장 최신성 보호가 가능한가? | **조건부 가능** — 같은 조직 내 **HK 전용 `iaas-anchors` 저장소**(신규 비용 $0)와 **소비 후 HK 앵커(A1) + 2단계 DISPATCH**로 과거 정상 HEAD 회귀를 차단한다(§2.2). | HK가 `iaas-anchors` 저장소 1개와 그 읽기 scope를 승인 · HK가 소비 커밋 후 앵커 커밋을 실제로 수행 · Free private 브랜치 보호 없음 전제 | `PERSISTENT_LEDGER_BACKEND=AVAILABLE_CANDIDATE` · `APPEND_ONLY_ENFORCEMENT=NOT_ESTABLISHED` · `ROLLBACK_RESISTANCE=NOT_ESTABLISHED` · `SINGLE_USE_DURABILITY=NOT_VERIFIED` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` |
| ② 승인·앵커를 실행 측 쓰기 권한으로부터 실제로 분리할 수 있는가? | **조건부 가능** — 저장소 단위 자격 분리: 실행자 쓰기 자격은 `iaas-evidence` 1개 저장소 한정, `iaas-approvals`·`iaas-anchors`는 HK 전용(실행자는 read-only), `iaas-sim`도 read-only(§2.5). GitHub는 모든 플랜에서 저장소 단위 권한을 강제한다. | HK가 저장소 2개(`iaas-approvals`·`iaas-anchors`) 및 fine-grained 기계 자격 scope 승인 · 개발자 접근 0 유지 | `APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED` · `EXECUTOR_INDEPENDENCE_VERIFIED=false` · `EXECUTION=BLOCKED` |
| ③ 일회성 VM에서 제품 후보의 실행 권한과 제어 자격을 충분히 격리할 수 있는가? | **미확인 — DG-3 실측 조건부** — Phase-2 실행 VM에서 후보를 전용 무권한 uid(`iaas_exec`)로 강하(no-new-privs, caps 0, env 소독), 제어 자격은 root supervisor만 보유. sudo·uid 강하·`/proc/<sup>/environ` 차단·cap 0은 DG-3/DG-5에서 실측해야 성립. | DG-3·DG-5 실측에서 `sudo -n`·`setpriv`/`runuser`·`unshare -m/-n`·capability 제거 확인 · 미확인 시 DISPATCH 차단 | `EXECUTOR_INDEPENDENCE_VERIFIED=false` · `PROTECTION_READY=false` · 후보 시작 금지 |

### 0.2 18건 요약 (상세는 §7)

| ID | 심각도 | R1 해소 한 줄 | 절 |
|---|---|---|---|
| C1D-N01 | High | `createCommitOnBranch` + `expectedHeadOid` 단일 방식 확정, `PATCH refs force=false`는 자동 fallback 제외. 소비 성공과 실행 성공 분리 기록 | §2.1 |
| C1D-N02 | Critical | HK 전용 `iaas-anchors` 체크포인트(10필드) + 소비 후 앵커 A1 필수 2단계 DISPATCH + ancestry/seq 단조/제네시스/epoch 검증 + 롤백 탐지 시 차단 | §2.2 |
| C1D-N03 | Critical | 실행 계획(4후보·순서·전체 핀) ↔ 승인 1회 소비 ↔ 후보별 독립 레코드/Candidate GO/영수증/최종 수락. `EXECUTION_PLAN_V1` 바인딩. `STOP_ON_FIRST_FAILURE`, 자동 재개 0 | §2.3 |
| C1D-N04 | High | 12상태·22허용 전이·금지 전이 전수 거부·별도 final_acceptance 행·recover() 무자동재개·GO 8불변조건·owner_token 다이제스트 | §2.4 |
| C1D-N05 | High | 445엔트리 전수 manifest(15필드) 생성·재해시 일치, 반입 매체(고정 SHA `iaas-sim` `c1-inputs/`), 승인 범위, 폐쇄성 절차, 12개 필수 시험 매핑 | §3.1 |
| C1D-N06 | Critical | 저장소 단위 분리(`iaas-evidence`만 실행자 write, `iaas-approvals`·`iaas-anchors` HK 전용), 권한표 10행, Free private 보호 브랜치 미가정 | §2.5 |
| C1D-N07 | High | 2단계 job 구조(Phase-1 소비 VM / Phase-2 실행 VM), `permissions:{}`·job 최소 권한, OIDC claim 검증 목록, 전역 `concurrency` 그룹, 단일 VM 격리 입증 조건 | §4.1 |
| C1D-N08 | Critical | 실제 실행 VM 원장 소비 전 `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목 재검증 매트릭스, 불일치 시 차단·자동재실행 금지·PRE-A 무수정 | §3.2 |
| C1D-N09 | High | 독립 검증자 레코드 계약·역할 분리·시각 규칙·동결 모듈 무패치 명시 인자 연결·C1 검증 어댑터·합성/실측 구분 | §3.3 |
| C1D-N10 | High | HK 승인 바인딩 19필드·저장소 격리+행위자 신원+내용 재해시, 서명 정책(없으면 PRE-B `SIGNATURE_NOT_VERIFIED` + 채널 격리 필수), DG-6 이중 권한 분리(둘 다 false) | §2.6 |
| C1D-N11 | High | 단계별 영속 영수증 8단계, 독립 상태 불리언 7개, 모호 실패 8분류표, 실행 후 네트워크 오류를 실행 0으로 기록 금지, 영수증 멱등 재시도만 허용 | §2.7 |
| C1D-N12 | High | 준비·제어 주체(root, sudo) vs 제품 실행 주체(`iaas_exec` uid), 권하 절차·실제 관측 9항목·L3 강제 검증 근거 8항목·금지 전이 6행 | §4.2 |
| C1D-N13 | High | `readonly_precheck.py` 무수정, `c1_precheck_runner.py` 래퍼로 `--out`/`--probe-dir`를 일회성 C1 scratch에만 구현, 최종 승인 슬롯은 guard 독점 생성, 직접 호출 금지 계약 | §4.3 |
| C1D-N14 | High | DG-3에서 기존 이미지 inspection만·`--pull=never`·외부 action/설치 0, `--rm`은 승인된 임시 프로브 한정, AB-20 통신 예외 승인 시점은 **DG-3부터** | §4.4 |
| C1D-N15 | High | 후보별 쓰기 정책(runtime NO_FILE_WRITE, 나머지 BOUNDED_FILE_WRITE 8 MiB), 자원 상한 확정표, 3예산 구분, 감시자·후보 계약 모사 합성시험 | §4.5 |
| C1D-N16 | High | #25·#26을 실제 Mailbox 저장소 내구성·원자성으로 복원(경로·격리·원자성·재시작·ENOSPC·fixture 구분·VM 소실 구분), GitHub 원장 시험은 #21·#22·LC로 이동 | §3.4 |
| C1D-N17 | Medium | DG별 job 수·상한 누적표(DG-3 600s·DG-4 600s·DG-5 600s·DG-6 1,500s = 최대 55 job-min), 비용 필드 `null` 유지·상한 0 | §4.6 |
| C1D-N18 | Medium | 참조 핀 표 32행 정정·분류 7종·전건 재검증 32/32 OK, `bridge_phase_evidence.py` 35,017 B `23a1e0b5…` 전체 핀 추가 | §5.1 |

---

## 1. 기준선·경계·상태 유지

### 1.1 변경하지 않는 것

- `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 **PASS(합성·정적)** 유지 · `READINESS-01`·`EL-R1` 종결 유지 · BRIDGE-01 재개 없음 · 기존 결함 ID와 신규 `C1D-N*` 혼합 없음.
- `C1 = PARTIAL` 유지, `C1_CURRENT_STATE = UNCONFIRMED` 유지(실제 조직 상태 미관측).
- C2(자택 PC/WSL) **제외** · C3 미검토 · 운영 Oracle VM 범위 밖 · `D-03` 완전 분리(`d03_isolated=true`, `d03_mixed=false`).
- L0+L1+L2 → L3 자동 승격 금지 · `l3_actual_enforcement=null` · L-A 우선 후보 유지, **L-B 자동 강등 금지**(L-B는 별도 위험 재평가 없이는 채택 안 함).
- 보존: `historical_original_write_incident=true` · `original_write_prohibition_complied=false`(과거 R2 원본 쓰기 사고 기록 소급 변경 금지) · 905엔트리 / 44,750,230 B 산술은 **관리상 집계**이며 신규 동결 승인 아님.
- 상태값: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, `REAL_REGRESSION_663=NOT_RUN`, `actual_billing_microusd=null`, `os_wide_external_writes=null`, `additional_charge_ceiling_microusd=0`, `automatic_rerun_allowed=false`, `automatic_resume_allowed=false`, `approval_reuse_allowed=false`, `automatic_gate_promotion_allowed=false`.

### 1.2 R1 작업의 검증 범위 (읽기 전용)

| 항목 | 결과 | 산출 |
|---|---|---|
| 905 보존 기준선 작업 전 스캔 | 905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0 | `evidence/preservation-905-before.json` |
| 905 보존 기준선 작업 후 스캔·전후 비교 | 905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0 | `evidence/preservation-905-after.json`, `evidence/preservation-905-comparison.json` |
| 참조 핀 32행 + `bridge_phase_evidence.py` 전체 핀 재검증 | 32/32 OK · 35,017 B `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` OK | `evidence/source-pin-verification-r1.json` |
| 445엔트리 반입 후보 manifest 재생성 | 445 / 23,371,529 B · 불일치 0 · 누락 0 · 잔여 55엔트리 / 6,628,471 B | `inputs/execution-input-manifest.json` |
| 민감정보 스캔 | `PASS_0_HITS` | `evidence/sensitive-scan-result.json` |
| Pilot-020 게시 8파일 단일 묶음 | 8파일 바이트 보존 zip(내부 해시 8/8 일치) | `iaas-c1-remediation-pilot-020-all8.zip` |
| 외부 변경 | 0회 (GitHub 설정·Actions·자격·프로브·PRE-A·제품 663건·D-03 접촉 0) | — |

---

## 2. R1-A — 원장 및 승인 신뢰 모델

> 계약 원문: `contracts/c1-ledger-state-and-recovery-contract.json`, `contracts/c1-approval-and-authority-boundary.json`, `contracts/c1-four-candidate-execution-plan-contract.json`

### 2.1 C1D-N01 — 원장 갱신 원자성 방식 단일화 (`expectedHeadOid` CAS)

**결함**: Pilot-020은 `createCommitOnBranch(expectedHeadOid)`와 `PATCH refs force=false`를 동일한 CAS로 기술했다. GitHub REST의 ref 갱신은 대상 SHA + `force`의 fast-forward 계약이며 `expectedHeadOid` 비교 필드가 아니다.

**R1 계약**:
1. C1 원장의 모든 커밋(소비·상태 전이·이벤트·후보 영수증·수락 행)은 **GraphQL `createCommitOnBranch` + `expectedHeadOid=H` 단일 방식**만 사용한다.
2. `PATCH refs`(force=false 포함), Git Data API+ref 갱신, 기타 ref 갱신은 **자동 fallback에서 제외**한다. 대체 방식을 쓰려면 별도 원자성 계약·시험이 먼저 승인되어야 하며, R1에서는 폐기한다.
3. 모든 상태 전이·소비·영수증 커밋에 **동일한 정책**을 적용한다. 충돌(CAS 불일치) 시 `LEDGER_CAS_CONFLICT` fail-closed(자동 재시도 0·실행 0). 응답 유실 시 head 재조회로 소비 여부만 분류(§2.7).
4. **1회 소비 성공과 1회 제품 실행 성공을 분리 기록**한다 — `APPROVAL_CONSUMED`(소비 기록) ≠ `PRODUCT_EXECUTION_SUCCESS`(후보 실행 결과·final acceptance). 한쪽에서 다른 쪽을 추론하지 않는다.
5. 커밋 내용은 `H`의 트리에서 계산하며, 커밋 응답으로 받은 `C`에 대해 readback(head==C, 파일 존재·내용·해시 체인·앵커 ancestry)을 수행한다.

### 2.2 C1D-N02 — 과거 정상 HEAD 롤백·소비 소실 차단 (독립 최신성 앵커)

**반례(원문 유지)**: H0(genesis, 내부 정합 유효) → 승인 A 발급 → H1(소비) → H2(착수) → 장애·복구로 H0이 "내부 검증 통과" 상태로 복원 → 소비 레코드 없음 → 동일 승인 재소비. 내부 해시 체인만으로는 "과거에 유효했으나 지금은 재사용하면 안 되는 상태"를 식별할 수 없다.

**R1 구조 — 신뢰의 분리**:
- **원장 저장소** `iaas-evidence` `ledger/v1`: 실행자 쓰기 자격의 유일한 대상. 내부 해시 체인(events.jsonl)과 `meta.json`(제네시스 포함).
- **독립 체크포인트 저장소** `iaas-anchors` (HK 전용, 실행자 자격은 **contents: read만**): HK가 체크포인트 레코드 `IAAS_C1_INDEPENDENT_CHECKPOINT`를 커밋한다. 실행자 쓰기 자격으로는 앵커를 만들거나 낮출 수 없다.
- 앵커 레코드 필수 필드(원문 10필드 전부): `ledger_instance_id`, `genesis_commit_oid`, `ledger_epoch`, `last_trusted_head_oid`, `last_trusted_event_seq`, `latest_consumption_receipt`, `approval_consumption_digest`, `independent_checkpoint_ref`, `recovery_authority`, `recovery_status` (+ `anchor_seq`, `checkpoint_commit_sha`, `issued_by_actor`, `issued_at_utc`, 선택 `anchor_signature_optional`).

**앵커 주기(2단계 DISPATCH)**:

```text
DG-4  원장 초기화(genesis) ── HK 앵커 A0: genesis_commit_oid·ledger_instance_id·ledger_epoch=1·event_seq=0

DG-6  Phase-1 CONSUME JOB (VM-1)
        PRE-B 검증 → [실행 VM 재검증은 Phase-2에서] → expectedHeadOid CAS 소비 커밋 C_consume
        → 소비 영수증 기록 → job 종료 (제품 후보 실행 0)
      HK ANCHOR STEP (사람, iaas-anchors에 커밋)
        A1: last_trusted_head_oid=C_consume, latest_consumption_receipt=…, approval_consumption_digest=…
      Phase-2 EXECUTE JOB (VM-2, 별도 VM)
        재검증 계층 → PRE-B 재확인 → 앵커 A1 검증(현재 head가 A1.head를 포함·descendant) → DURABLE GO
        → 후보 1~4 순차 실행 → 후보별 영수증 커밋 → 최종 검증 → 별도 final_acceptance 행
      HK ANCHOR STEP
        A3: 최종 head·final_acceptance commit 고정
```

**소비 전·GO 전 검증 알고리즘**:
- `R1` `meta.json`과 `iaas-anchors`의 해당 `ledger_instance_id` 최신 체크포인트를 읽는다.
- `R2` `anchor.genesis_commit_oid == meta.genesis_commit_oid` 및 `anchor.ledger_epoch == meta.ledger_epoch` 불일치 → **재초기화/제네시스 변경** 거부.
- `R3` `anchor.last_trusted_head_oid`가 현재 HEAD `H`의 조상인지(`git merge-base --is-ancestor`) 확인. **아니면 `ROLLBACK_DETECTED`** — 롤백 후보 상태(H0 등)는 여기서 차단된다.
- `R4` 현재 `event_seq >= anchor.last_trusted_event_seq`. 미만이면 `ROLLBACK_DETECTED`.
- `R5` 앵커 시점→H 구간 해시 체인 재계산 불일치 → `INTEGRITY_FAILURE`.
- `R6` 소비 전: `approvals/<approval_record_id>.json` 부재 + 앵커의 `latest_consumption_receipt`에 동일 승인 소비 없음. 불명이면 fail-closed.
- `G1~G3`(GO 전): 앵커 A1의 `last_trusted_head_oid`가 소비 커밋 `C_consume`을 포함하는지(또는 같음), `approval_consumption_digest` 재계산 일치, `C_consume..head` 체인 재계산. **A1이 없으면 `PRODUCT_START_ALLOWED=false`.**

**롤백 탐지 시**: `recovery_status=ROLLBACK_SUSPECTED`, 원장 읽기 전용 차단, 실행자에 의한 복구 금지, HK 보고. `recovery_authority=HK_ONLY`; `recovery_status ∈ {NORMAL, ROLLBACK_SUSPECTED, RECOVERY_UNDER_HK_REVIEW, POST_RECOVERY_VERIFIED}`.

**한계(정직 표기)**: Free private 저장소에서 브랜치 보호/ruleset은 기본 안전장치로 가정하지 않는다. 즉 앵커로 **탐지·차단**은 성립하지만, `iaas-evidence` 안에서 쓰기 자격이 이력을 force-push로 변경하는 것 자체의 **예방**은 플랜 상위 기능(보호 브랜치) 확인 전까지 `NOT_ESTABLISHED`다. 이는 §17.2 ①에 명시한 조건이며, HK가 `iaas-approvals`·`iaas-anchors` 및 scope를 승인하지 않으면 아래 상태로 정직하게 남긴다.

```text
PERSISTENT_LEDGER_BACKEND = AVAILABLE_CANDIDATE
APPEND_ONLY_ENFORCEMENT = NOT_ESTABLISHED
ROLLBACK_RESISTANCE = NOT_ESTABLISHED
SINGLE_USE_DURABILITY = NOT_VERIFIED
REAL_EXECUTION_LAYER_READY = false
```

### 2.3 C1D-N03 — 1회 승인 ↔ 4후보 순차 실행 바인딩·부분 실행·중단/복구

**단위 분리**:

| 계층 | 역할 | 저장/식별 |
|---|---|---|
| 상위 Execution Plan | 승인된 후보 4종·순서·전체 입력·명령 핀·슬롯·자원 한도 고정 | `IAAS_C1_EXECUTION_PLAN` · `execution_plan_sha256` |
| 상위 Approval Consumption | 계획 전체에 대한 **1회 소비** | `approvals/<approval_record_id>.json` · `approval_consumption_scope=EXECUTION_PLAN` |
| 하위 Candidate Record | 각 후보 단위의 독립 실행 상태 | `executions/<execution_id>.json` 내 후보 서브레코드 + `candidate_receipts/` |
| Candidate GO | 해당 후보의 실행 허가 및 선행 상태 확인 | 후보 GO 조건(아래) |
| Candidate Receipt | 결과·증거·중단·사용량 | `candidate_receipts/<execution_id>/<order>-<candidate_id>.json` |
| Final Acceptance | 4후보·전체 실행 계약 최종 판정 | `final_acceptance/<execution_id>.json` (별도 영속 행) |

**필수 바인딩 필드(전부 plan에 포함)**: `execution_plan_sha256`, `ordered_candidate_ids`(=`["runtime","exec_adapter","durable_mailbox","e2e_integration"]`), `candidate_aggregate_sha256`, `candidate_command_pins`, `candidate_exact_slots`(12개), `candidate_resource_limits`, `expected_test_ids`(296/128/130/109=663), `execution_order`(`SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME`), `failure_policy`(`STOP_ON_FIRST_FAILURE`), `retry_policy`(`ZERO_AUTOMATIC_RETRIES`), `approval_consumption_scope`(`EXECUTION_PLAN`).

**바인딩 해시(어댑터 규격 명시)**: C1 원장 어댑터는 `binding_mode = "EXECUTION_PLAN_V1"`로 `c1_binding_sha256 = sha256(canonical(approval_record_id, execution_id, approval_sha256, execution_plan_sha256, candidate_aggregate_sha256))`를 기록한다. R8.1 `bridge_ledger.py`의 단수 `candidate_id` 기반 `_binding_sha256`은 동결 코드를 수정하지 않고 **신규 C1 어댑터 규격에서 위 바인딩으로 대응**시킨다. 하위 후보를 위해 사후에 임의의 승인 ID·소비 레코드를 만들어 내는 방식은 **금지**한다(후보는 승인을 소비하지 않는다).

**Candidate GO 조건**:
- 후보 1: plan `AUTHORIZED`→`DISPATCH_MARKED`(소비·dispatch 영속), GO 8불변조건, 실행 소유권, **HK 소비 후 앵커 A1 확인**, 철회·만료 없음, 재검증 통과.
- 후보 k>1: 이전 후보 전원 `VERIFIED`(terminal-success), 순서 일치, failure_policy 미발동, 이전 후보 영수증 존재, **해당 후보 레코드가 이전에 시작된 적 없음**(재실행 금지).

**부분 실행·중단·복구**:
- 후보 k가 `FAILED/BLOCKED/ABORTED/EXECUTION_UNCERTAIN/TIMEOUT_KILLED` → 남은 후보는 `NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE`, Final Acceptance 실패. **자동 진행·자동 재개 0**.
- 중단 후 재개는 새 HK 승인 없이는 불가. `recover()`는 `EXECUTION_UNCERTAIN`/`FINAL_ACCEPTANCE_UNCONFIRMED`로만 분류.
- 후보별 상태: `PENDING → GO_ALLOWED → RUNNING → RESULT_CAPTURED → VERIFIED` (또는 `FAILED/TIMEOUT_KILLED/BLOCKED/ABORTED/NOT_RUN_BLOCKED_BY_PRIOR_CANDIDATE`).

**원문 필수 반례 10건 대응**: ①후보 누락 → plan hash/필드 불일치 거부 ②중복 → 집합≠4 unique 거부 ③순서 변경 → plan sha 불일치 거부 ④2번부터 시작 → GO조건(이전 후보 VERIFIED) 거부 ⑤Runtime 성공 후 재실행 → 후보 레코드 존재 시 거부 ⑥Adapter 실패 후 Mailbox 자동 진행 → `STOP_ON_FIRST_FAILURE`로 차단 ⑦중단 후 자동 재개 → `recover()` 무자동재개 ⑧동일 승인으로 다른 계획 → `execution_plan_sha256` 바인딩 불일치 거부 ⑨argv만 변경 → command pin sha 불일치 거부 ⑩집계 일치·개별 ID 상이 → `ordered_candidate_ids`+후보별 기대 ID 목록 해시 대조 거부.

### 2.4 C1D-N04 — 원장 12상태 이식·전이·복구·최종 수락 동등성

**정정**: Pilot-020의 `11상태` 표기는 오류이며 R8.1 `bridge_ledger.py` L51~75의 `STATES`는 **12개**다.

| # | 상태 | 비고 |
|---:|---|---|
| 1 | `REQUESTED` | |
| 2 | `VALIDATED` | |
| 3 | `AUTHORIZED` | |
| 4 | `DISPATCH_MARKED` | |
| 5 | `RUNNING` | |
| 6 | `RESULT_CAPTURED` | 사후 중간 상태 |
| 7 | `VERIFIED` | 사후 중간 상태 |
| 8 | `COMPLETED` | |
| 9 | `FINAL_ACCEPTANCE_UNCONFIRMED` | **R8 별도 최종 수락 행 의미 보존** |
| 10 | `BLOCKED` | |
| 11 | `ABORTED` | |
| 12 | `EXECUTION_UNCERTAIN` | |

**허용 전이(원문 그대로, 22간선)**:

| 출발 | 허용 도착 |
|---|---|
| `REQUESTED` | `VALIDATED`, `BLOCKED`, `ABORTED` |
| `VALIDATED` | `AUTHORIZED`, `BLOCKED`, `ABORTED` |
| `AUTHORIZED` | `DISPATCH_MARKED`, `BLOCKED`, `ABORTED`, `EXECUTION_UNCERTAIN` |
| `DISPATCH_MARKED` | `RUNNING`, `ABORTED`, `EXECUTION_UNCERTAIN` |
| `RUNNING` | `RESULT_CAPTURED`, `EXECUTION_UNCERTAIN` |
| `RESULT_CAPTURED` | `VERIFIED`, `BLOCKED`, `EXECUTION_UNCERTAIN` |
| `VERIFIED` | `COMPLETED`, `BLOCKED`, `EXECUTION_UNCERTAIN` |
| `COMPLETED` | `FINAL_ACCEPTANCE_UNCONFIRMED` |
| `FINAL_ACCEPTANCE_UNCONFIRMED`·`BLOCKED`·`ABORTED`·`EXECUTION_UNCERTAIN` | 없음(종료) |

- **금지 전이**: 위 표 밖의 모든 순서쌍(자기 자신 포함 12×12−22=122쌍) 전수 거부 시험.
- **동등성 계약(이식 항목 전부)**: 12상태 · 허용 전이 · 금지 전이 전수 거부 · 승인 소비(단일사용·내용 바인딩, `EXECUTION_PLAN_V1`) · 소비와 전이의 원자성(단일 커밋) · dispatch 표식 GO 이전 영속 · 실행 소유자(run identity·소유권) · 실패 복구(자동 재시작·재소비 금지) · `verify_integrity()`(소비·전이·이벤트·실행·수락 정합 + 앵커) · `recover()`(미확인 보수적 처리) · 최종 수락(별도 영속 행 독립 검증) · 재초기화 금지(제네시스 앵커 불변).
- **`final_acceptance` 별도 행 필수 필드**(R8.1 계약): `execution_id`, `confirmed_at_utc`, `evidence_sha256`, `result_sha256`, `sealed_receipt_sha256`, `command_pin_sha256`, `approval_sha256`, `confirmation_event_seq`; 체크: `execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`; 별도 레코드 누락 시 `SEPARATE_RECORD_REQUIRED_MISSING`(성공 추론 금지).
- **원격 실행 신원·로컬 PID 대응**: 같은 VM 안의 GO 불변조건 8개(`state_is_running`, `child_pid_matches`, `dispatch_ownership_matches`, `go_sent_event_present`, `go_sent_execution_id_matches`, `go_sent_child_pid_matches`, `go_sent_owner_token_matches`, `ledger_read_ok`)는 유지하되, **다른 VM으로 넘어간 복구에서 로컬 PID는 실행자 식별 근거로 쓰지 않는다**. `recover()`는 GitHub run 신원(`run_id`, `run_attempt`, `workflow_ref@commit`, runner/job)과 run 상태로 실행자 존재를 판정하고, 확인 불가 시 `EXECUTION_UNCERTAIN`(자동 재개 0).
- **`owner_token` 규칙**: 원장에는 공개 식별자(`owner_identity`: run_id·run_attempt·runner_name)와 `owner_token_sha256` 다이제스트만 기록한다. **재사용 가능한 비밀값 원문을 장기 보관 원장에 기록하지 않는다.** 실행 중 프로세스만 비밀값을 보유(단기 secret)하고 검증 시 해시 비교.

### 2.5 C1D-N06 — `Contents: write` 권한 공백 제거 (강제된 승인·기록 독립성)

**문제**: `iaas-evidence`에 `Contents: write`를 주면 저장소 내 경로별 분리(`approvals/`·`anchors/` HK 전용 vs `ledger/v1`·`evidence/` 실행자)가 GitHub에 의해 **강제되지 않는다**. 또한 원장 이벤트·상태 파일 갱신은 "신규 파일 생성"이 아니라 기존 파일 내용 변경 커밋이다.

**R1 해결 — 저장소 단위 권한 경계**(Free private에서도 GitHub가 강제):

| 저장소 | 소유/쓰기 | 실행자 기계 자격 scope | 내용 |
|---|---|---|---|
| `iaas-sim` | HK | `contents: read` | C1 workflow·어댑터 코드·pinned input bundle·manifest |
| `iaas-evidence` | HK admin / 실행자 제한 쓰기 | `contents: write` (**이 저장소만**) | `ledger/v1`·증거·연결 레코드·영수증 |
| `iaas-approvals` | **HK 전용** | `contents: read` | HK-D7 승인 레코드(불변 커밋 SHA로 참조) |
| `iaas-anchors` | **HK 전용** | `contents: read` | 독립 체크포인트(최신성 앵커) |

**권한표(원문 10영역 그대로, `contracts/c1-approval-and-authority-boundary.json`)**:

| 영역 | HK | 원장 기록 주체 | 제품 후보 | 개발자 |
|---|---:|---:|---:|---:|
| 승인 원본 생성 | 허용 | 금지 | 금지 | 금지 |
| 승인 원본 수정·삭제 | 통제된 별도 절차 | 금지 | 금지 | 금지 |
| 원장 초기화 | 별도 결정 | 금지 | 금지 | 금지 |
| 승인 소비 | 통제 | 제한적 허용 | 금지 | 금지 |
| 상태 전이 | 통제 | 제한적 허용 | 금지 | 금지 |
| 원장 롤백 | 일반 경로 금지 | 금지 | 금지 | 금지 |
| 실행 증거 작성 | 확인 | 신규 증거 한정 | 제한된 로컬 출력만 | 금지 |
| HK 앵커 생성 | 허용 | 금지 | 금지 | 금지 |
| 앵커 변경 | 별도 통제 | 금지 | 금지 | 금지 |
| 증거 검증 | 허용 | 자기 검증만으로 종결 금지 | 금지 | 독립 검증자 아님 |

- **경로 분리 → 저장소 분리로 전환**: `approvals/`·`anchors/`는 `iaas-evidence` 안에 두지 않는다. 승인·앵커는 실행자 쓰기 자격이 존재하지 않는 저장소에 둔다.
- **브랜치 보호 미가정**: `$0 + Free + private` 전제에서 보호 브랜치/ruleset을 기본 안전장치로 채택하지 않는다. `iaas-evidence` 내 이력 재작성은 앵커(§2.2)로 **탐지·차단**하며, 예방은 플랜 확인 전 `NOT_ESTABLISHED`.
- **신규 저장소 2개·자격 scope 변경은 HK 승인 대상**이며 R1은 발급·생성을 하지 않는다(요청만 기록). 미승인 시 `APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED` → 실행 차단.
- 개발자 접근 0 목표 유지(org People 1·collaborator 0·Pickle App 미설치 재확인은 DG-2 읽기 전용 확인 항목).

### 2.6 C1D-N10 — HK 승인 진본성·서명 정책·DG-6 이중 권한 분리

- **진본성 3요소**: ① `iaas-approvals` 저장소(HK 전용 write 경계 — 기계 자격은 read-only) ② HK 계정 행위자 신원 + 유효 시간·철회 최신 확인 ③ 승인 레코드 원본 독립 재해시·필드 검증. "커밋이 HK 계정과 연결"과 "HK가 직접 승인 의사결정"은 동일 취급하지 않는다.
- **승인 레코드 필수 바인딩 19필드**: `approval_record_sha256`, `approval_record_id`, `approval_record_commit_sha`, `approval_status=APPROVED`, `fixture_only=false`, `ledger_consumable=true`, `execution_plan_sha256`, `ordered_candidate_ids`, `candidate_aggregate_sha256`, `candidate_command_pins`, `candidate_exact_slots`, `candidate_resource_limits`, `execution_id`, `valid_window`, `revocation_status`, `reuse_prohibited`, `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]`, `pre_a_evidence_sha256`, `approved_by=HK`.
- **서명 정책(모순 제거)**: `OPTIONAL_STRENGTHENING_WITH_DETERMINISTIC_PRE_B_RULE`.
  - 서명 있고 유효 → PRE-B `approval_signature_status=VERIFIED`.
  - 서명 없음 → PRE-B `SIGNATURE_NOT_VERIFIED`; **`APPROVAL_CHANNEL_ISOLATION_VERIFIED=true`(HK 전용 저장소·행위자 HK·기계 쓰기 자격 부재가 실제로 확인된 경우)일 때만 통과**, 아니면 `BLOCKED`.
  - 서명이 있으나 무효 → 항상 `BLOCKED`.
  - 결과 상태: `VERIFIED` / `SIGNATURE_NOT_VERIFIED` / `NOT_VERIFIED` / `BLOCKED`.
- **DG-6 이중 권한 분리(둘 다 현재 `false`)**:

| 권한 | 의미 | 현재 |
|---|---|---|
| `HK_D7_ISSUANCE_AUTHORIZED` | 실승인 레코드 발급 절차 승인 | **false** |
| `REAL_663_EXECUTION_AUTHORIZED` | 실제 4후보·663건 실행 권한 | **false** |

하나의 승인에서 명시되지 않은 권한을 자동 유추하지 않는다. 실제 실행은 `REAL_663_EXECUTION_AUTHORIZED=true`의 별도 명시가 필요하다.

- **실행 논리곱(원문 그대로 채택)**: `DISPATCH_ELIGIBLE = PRE_A_28_SATISFIED ∧ HK_D7_AUTHENTIC_AND_VALID ∧ PRE_A_APPROVAL_LINK_VERIFIED ∧ PRE_B_2_VERIFIED ∧ REAL_MEASUREMENT_INDEPENDENTLY_VERIFIED ∧ CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED ∧ PROTECTION_READY ∧ NETWORK_BOUNDARY_READY ∧ RESOURCE_ENFORCEMENT_READY ∧ EXECUTOR_INDEPENDENCE_VERIFIED ∧ LEDGER_DURABILITY_VERIFIED ∧ COST_CEILING_CONFIRMED ∧ ACTUAL_EXECUTION_EXPLICITLY_AUTHORIZED ∧ INV_D03 ∧ NO_OTHER_DISPATCH_BLOCKERS`; `PRODUCT_START_ALLOWED = DISPATCH_ELIGIBLE ∧ APPROVAL_CONSUMPTION_DURABLE ∧ DISPATCH_MARK_DURABLE ∧ GO_INVARIANTS_VERIFIED ∧ EXECUTION_OWNERSHIP_VERIFIED ∧ NO_REVOCATION_OR_EXPIRY ∧ CONSUMPTION_ANCHOR_CONFIRMED`. BRIDGE 8 GO 조건·사전 완료·최종 수락 계약은 생략하지 않는다.
- **PRE-A 발급 전 금지 키**: `approval_record_id`, `approval_sha256` — 루트 객체뿐 아니라 하위 observation·metadata·evidence reference·중첩 배열·확장 필드·자동 생성 연결 레코드까지 **재귀 검사**. HK-D1~D6 선행 결정 기록과 HK-D7 실제 승인 레코드는 구분한다.

### 2.7 C1D-N11 — VM 소실·반출 실패·네트워크 오류 대비 단계별 영속 영수증

- **모호 실패 8분류표(원문 표 채택)**:

| 장애 위치 | 소비 상태 | 제품 상태 | 필수 처리 |
|---|---|---|---|
| 소비 요청 전 실패 | 미소비 확인 가능 | 미실행 | `BLOCKED` |
| 소비 요청 중 응답 유실 | 미확인 | 미실행 또는 불명 | 실행 금지·독립 대조(앵커·head) |
| 소비 커밋 성공 후 readback 실패 | 소비 가능성 있음 | 미실행 | 승인 재사용 금지 |
| 소비 확인 후 GO 전 실패 | 소비됨 | 미실행 | ABORTED 가능 여부 검증 |
| GO 영속 기록 중 응답 유실 | 소비됨 | 불명 가능 | 자동 재개 금지 |
| 후보 1 실행 후 통신 실패 | 소비됨 | **부분 실행** | **실행 0으로 기록 금지** |
| 결과 저장 후 원장 갱신 실패 | 소비됨 | 실행됨 | 최종 수락 차단 |
| 최종 수락 행 기록 실패 | 소비됨 | 실행됨 | 미확정 상태 보존 |

- **독립 상태 불리언 7개**: `approval_consumed`, `dispatch_marked`, `go_confirmed`, `child_started`, `child_completed`, `evidence_exported`, `final_acceptance_persisted`. 서로 독립 판정. 모르는 값은 `null` 또는 명시적 `UNKNOWN`(0/false로 채우지 않음).
- **단계별 영속 영수증 8단계**: ① 승인 전 PRE-A 원자료·검증 영수증 ② HK 승인 + 연결 레코드 ③ 소비 영수증(소비 커밋 + 앵커 A1) ④ dispatch·GO 표식 ⑤ 후보별 종료 영수증(`candidate_receipts/<execution_id>/<order>-<candidate_id>.json`) ⑥ 실패 영수증(`failure_receipts/<execution_id>/<seq>-<stage>.json`: 실패 시점·확인 가능한 마지막 상태·위 불리언) ⑦ 최종 검증 manifest·검증 결과 ⑧ 별도 수락 행 + HK 앵커 A3.
- **영속 규칙**: 신규 고유 경로만(덮어쓰기 0). 영수증 커밋은 동일 경로·동일 내용에 한해 최대 3회 멱등 재시도 허용(다르면 conflict 차단). **승인 소비·제품 실행은 재시도 0.** VM 소실 시 커밋된 영수증만 살아남으며, 확인되지 않은 증거는 `PRESERVED`로 표시하지 않는다.
- **원문 강제 요구 반영**: "네트워크 오류 시 실행 0" 설명은 **제품 실행 전 실패에만 적용**한다. 제품 실행 이후 오류를 실행 0으로 기록하면 실제 발생한 실행 이력이 사라지므로 금지한다.

---

## 3. R1-B — C1 실행 환경 및 실제 관측

### 3.1 C1D-N05 — 445엔트리 반입 매체·승인 범위·폐쇄성·파일별 역할

**실측 재생성**: `inputs/execution-input-manifest.json` — 4집합 합집합 **445엔트리 / 23,371,529 B**, 경로 중복 0, 모든 파일 실제 존재·재해시 완료(기록값 불일치 0·누락 0), 심볼릭 0. 예산: 500엔트리/30,000,000 B 대비 잔여 **55엔트리 / 6,628,471 B**(사용률 89.00% / 77.91%).

| 집합 | 엔트리 | 바이트 | 반입 필수(required)로 분류 | 비고 |
|---|---:|---:|---:|---|
| preserved_361 | 361 | 19,449,397 | — | 361 기준선(files_361) |
| legacy_26 | 26 | 1,822,768 | — | Adapter v0.1.0·Mailbox v0.10~v0.12 |
| readiness01_19 | 19 | 369,197 | — | 최초 READINESS 산출물 |
| readiness_r4_39 | 39 | 1,730,167 | — | R4 후보·래퍼·기대 ID·검증 자료 |
| **합계** | **445** | **23,371,529** | **126엔트리 / 9,824,714 B** | 나머지 319건은 reference_only |

- **파일별 manifest 15필드 전부 포함**: `logical_id`, `source_artifact_id`, `source_commit_or_bundle`, `source_path`, `destination_absolute_path`, `bytes`, `sha256`, `roles`, `transplant_classification`(8분류), `owner_policy`, `mode_policy`, `required_by`, `allow_write`, `measurement_phase`, `approval_scope_ref` (+ `set_membership`, `transport_required_in_execution_vm`).
- **분류 분포**: `COPY_TO_ISOLATED_EXECUTION_ENV` 98 · `PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A` 283 · `FROZEN_TRUST_BASELINE_IN_PLACE` 13 · `PRESERVE_IN_PLACE_READ_ONLY_REFERENCE` 51. `roles`는 복수 역할 허용(예: 보존+검증), 단 신규 쓰기 대상과 보호 원본이 같은 실체로 연결되지 않음(`allow_write=false` 전건).
- **반입 매체(확정안)**: `iaas-sim` 저장소의 고정 커밋에 `c1-inputs/` 새 디렉터리로 445파일을 **바이트 동일 복사**해 커밋(신규 커밋, 기존 동결 파일 무수정) → workflow가 `actions/checkout`(또는 고정 SHA fetch)으로 그 커밋을 받아 `c1_prepare_workspace.py`가 manifest 순서대로 `/workspace/<destination>`에 복원·해시 대조. 외부 아티팩트·외부 다운로드·유료 서비스 0. **용량 23.37 MB ≤ 30 MB 예산**, 신규 C1 어댑터·워크플로·manifest(≤25엔트리 예약) 포함해도 예산 내.
- **승인 범위**: 445파일의 `iaas-sim` 반입 커밋 + C1 신규 파일·워크플로는 **DG-4 APPLY** 승인 대상. 기존 동결 원본·905 보존 대상은 무변경. HK가 더 좁은 반입을 원하면 manifest의 `transport_required_in_execution_vm=true` 126건만 반입하는 최소안도 가능(동일 manifest·동일 검증).
- **폐쇄성 절차**: DG-4 `BUILD-OFFLINE`에서 각 후보·래퍼를 격리 실행해 **실제 로드·import 경로 추적**(`-I -B -S` + audit/import 관찰)으로 정적 manifest에 없는 파일 참조가 0임을 입증. 누락 발견 시 manifest 추가(잔여 55엔트리/6.63 MB 내) → 새 커밋. 동적 의존성 폐쇄는 구현 단계 실증 대상이며 R1은 "정적 후보 manifest 완성" 상태를 정직하게 표기한다.
- **원문 필수 시험 12건 전건 차단 위치**: prepare 단계(제품 호출 이전)에서 ① 필수 입력 누락 ② 동일 경로 상이 해시 ③ 동일 논리 ID 중복 ④ 승인되지 않은 추가 파일 ⑤ 반입 밖으로 탈출하는 경로 ⑥ 후보가 참조하는 누락 의존성 ⑦ 검증기 기대값 파일 교체 ⑧ 파일/디렉터리 경로 충돌 ⑨ 500엔트리 초과 ⑩ 30,000,000 B 초과 ⑪ 예상 밖 심볼릭 링크 ⑫ 출력 위치와 입력 위치 실체 중복(realpath+dev/ino) — 모두 exit 78·실행 0. 상세 절차는 `inputs/input-closure-and-transport-analysis.md`.

### 3.2 C1D-N08 — DG-3/5/6 별도 VM 간 동일성 오류 → 실제 실행 VM 재검증

- `DG-3`(VM-A, capability probe) → 소멸, `DG-5`(VM-B, PRE-A 28 측정) → 소멸, `DG-6`(VM-C, 소비·실행) — **서로 다른 일회성 VM**이다. VM-B 측정만으로 VM-C 안전을 보증하지 않는다.
- **R1 추가 차단 계층**: `C1_EXECUTION_ENVIRONMENT_REVALIDATION` — PRE-A/PRE-B 항목을 늘리지 않고, **원장 소비 직전**에 실행 VM의 환경 계약을 재검증한다. 매트릭스 30항목(`evidence/c1-execution-environment-revalidation-matrix.json`):

| 분류 | 의미 | 예시(항목 수) |
|---|---|---|
| `IMMUTABLE_VALUE_EXACT_MATCH` | 정확 일치 | 코드 SHA·후보·명령·실행 계획, 445 해시, 361/26 aggregate, 112/30 aggregate (RV-04·15·16·17) |
| `APPROVED_POLICY_VALUE_RANGE` | 승인 정책 충족 | Python 허용 버전·UID 정책·umask·OIDC claim (RV-05·08·09·24) |
| `PER_RUN_VARIABLE_RECORD_ONLY` | 실행별 실제값 기록 | runner image 식별·커널·run identity·TZ/LANG (RV-01·02·03·07·25·26·28) |
| `PER_RUN_MANDATORY_REMEASURE` | 현 VM 직접 재측정 | mount/ro·network ns·`/tmp` 빈 상태·layout·L3 실제 강제·후보 uid 권한·supervisor 토큰 차단·자원 한도·출력 슬롯 비어 있음·보호 루트 무변경 (RV-10~14·18~23·27·29) |
| `APPROVAL_AUTHENTICITY_PRE_B` | PRE-B 독립 검증 | HK 승인·바인딩·유효 창 (RV-30) |

- **불일치 시**: 원장 소비 전 차단(exit 78) · 자동 재실행 금지 · 기존 PRE-A 증거 수정 금지 · 신규 증거 필요 여부 판정 · HK에 차이 보고.
- **기록 항목(원문 §5.6 필수)**: runner image identifier/version, runner application version, kernel, Python 실제 경로·전체 버전·실행 파일 해시, SQLite runtime version, mount namespace, uid/gid, umask, capability 상태, 파일시스템 종류, 시간대·locale. `ubuntu-24.04` 문자열 동일만으로 동일 환경 인정 금지.

### 3.3 C1D-N09 — `REAL_IN_PLACE_MEASUREMENT` 독립 검증 경로

- **역할 분리**: 측정자(실행자 측정 job)는 원자료·해시만 기록하고 `independently_verified`를 만들 수 없다. **독립 검증자**(Astra 독립 검토 또는 HK가 지정한 측정자 분리 검증자)가 사전 고정 규칙(`verification_rule_id`, `verification_rule_sha256`)으로 원자료를 재검증하고 검증 레코드(`IAAS_C1_REAL_MEASUREMENT_INDEPENDENT_VERIFICATION`)를 HK 통제 영역(`iaas-anchors` 또는 HK 앵커 고정)에 남긴다. `independence_attestation_sha256 == raw_evidence_sha256`, `independently_verified=true`는 이 검증자 레코드에만 존재한다.
- **검증 항목(원문 표 전부)**: 원자료·정확 바이트 해시·PRE-A ID 1:1 매핑·측정 환경(runner image·run identity)·검증자 ≠ 측정자·사전 고정 규칙·검증 시각 < 승인 발급·결론 `SATISFIED | NOT_SATISFIED | UNCONFIRMED`·독립성 증명·검증기 핀.
- **동결 모듈 연결(무패치)**:
  - `bridge_phase_evidence.py`(35,017 B `23a1e0b5…`)는 **수정·monkeypatch·전역 변이 금지**. 모듈 전역 `REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS`는 `{}`로 둔다.
  - 동결 모듈이 제공하는 명시 인자 경로 `validate_observation_for_item(item_id, payload, verification_paths=c1_registry)`를 사용한다.
  - `verify_pre_a_evidence(record)`에는 `verification_paths` 인자가 없어 REAL 관측이면 기본 빈 레지스트리로 실패한다 — 이는 우회·패치 대상이 아니라, C1이 **신규 검증 어댑터 `c1_pre_a_verifier.py`**(새 핀)를 두어야 하는 근거다. 어댑터는 동결 모듈의 공용 함수·상수(`validate_observation_for_item`, `observation_source_summary`, `compute_pre_a_evidence_digest`, `recompute_protection_ready`, `PRE_A_ITEMS`, 금지 키)를 import해 그대로 쓰고, 나머지 검사(5필드·타입·metric 계약·미관측 sentinel·합성/실측 혼합 금지·28개 ID 누락/중복/미등록)를 동일 적용한다. 동결 synthetic fixture에 대한 **차등 동등성 시험**으로 일치를 입증한다.
  - 상위 전달: C1 PRE-A evidence record → `pre_a_evidence_sha256` → HK-D7 승인 레코드 → `PRE_A_APPROVAL_LINK` → PRE-B → DISPATCH.
- **합성/실측 구분**: 합성 제품 실행과 "실제 검증자가 제출된 합성 결과 문서를 대조한 사실"은 다르다. 후자는 검증 행위의 관측 출처가 `REAL_IN_PLACE_MEASUREMENT`(검증 경로 레코드 필요)다. C1 최종 실승인 경로는 실측과 합성 observation이 **섞인 PRE-A 레코드를 거부**한다(`mixed_synthetic_and_real=true` → 거부).
- 계약 파일: `evidence/c1-real-measurement-verification-contract.json`.

### 3.4 C1D-N16 — PRE-A #25·#26 Mailbox 검증 대상 복원 (GitHub 원장 CAS와 완전 분리)

**잘못된 대응**: Pilot-020 JSON L992·L1024에서 #25를 `iaas-evidence` `ledger/v1` 저장 위치로, #26을 GitHub 원장 CAS 시험으로 대응시켰다. 원문 `EXEC-02-R1` `gates-matrix.json` TR-GATE-04(`[66815,69229)` 구간) 대상은 **실제 Mailbox 저장소의 내구성·원자성**이다. 승인 원장(Approval Execution Ledger)과 Durable Mailbox는 별개 저장·내구성 계약이다.

**복원 내용(01 체크리스트 R1에 반영)**:
- **#25 `TR-GATE-04-PR-01` (실행자)**: ① 실제 Mailbox 후보 저장 경로 — `mailbox_track_c`=`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c`, `mailbox_state_dir`=`/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state`, 출력 슬롯 3종(`mailbox_results`·`mailbox_trace`·`mailbox_manifest`) ② 시험용 격리 파일시스템·DB — 로컬 JSONL 저널+증거 슬롯(별도 DB 없음, 운영 PostgreSQL 범위 밖), 실행별 1회용 슬롯 ③ 원자성 시험 조건(V1 보존→V2 `.next` 작성→`flush+fsync+read-back`→`os.replace()`, torn tail, addendum 멱등) ④ 재시작 조건(같은 VM 자식 SIGKILL 후 재오픈·복구 1회) ⑤ ENOSPC 시험 대상·안전 범위(격리 scratch 한정, 실제 ENOSPC 미실측은 명시) ⑥ 실제 후보 v0.13 `durable_mailbox.py` 120,432 B `834fbcba…` vs 합성 fixture 3,650 B 구분 ⑦ **VM 소실 ≠ 프로세스 재시작**(VM 소실 시 VM 내부 상태 소멸, C1 범위 밖 명시).
- **#26 `TR-GATE-04-PR-02` (Astra)**: ① Mailbox v0.13 합성 내구성 검증 범위(B1-01~06·v0.12 회귀, 제출 보고 PASS) ② 잔여 `MBL-04`(ENOSPC·flush/fsync 실패 등 OS 수준 장애, 디렉터리 fsync 미검증)·`MBL-05`(ACKED 상태↔실제 HK 승인 권한 분리, 정책 단계)·`MBL-06`(원문 라벨에만 존재, 세부 미확인) ③ C1 IN_EXEC에서 재현할 내구성 반례 ④ Track B-R1 읽기 전용 재판정 대체 불가 ⑤ 합성 시험이 실제 저장소 검증을 대체하지 못하는 이유.
- **GitHub 승인 원장 시험의 재배치**: #21(`TR-GATE-02-PR-02` 원장 위치 승인)·#22(`TR-GATE-02-PR-03` 원장 시험) + 신규 C1 원장 사전 계약 하위 시험 `LC-01~LC-15`(Astra §16.1). **PRE-A ID 추가 없음**(28개 유지).
- 28개 항목 집계 유지: `VERIFIED_READONLY=4`, `NOT_RUN=24`, `PRE_A_SATISFIED=0`.

### 3.5 D2 보강 — `/workspace`·Python·UID·tmp

- `/workspace` 절대경로 재현 원칙 유지, prepare가 `/workspace` 레이아웃 생성(기존 경로 상태 우선 기록, 승인된 범위만).
- `/usr/local/bin/python3.12`: 기존 존재 시 본래 대상 확인, `resolve()` 결과·전체 버전·실행파일 해시·`-I -B -S` 계약·stdlib(sqlite3·resource·fcntl) import 확인. 부재 시 임의 설치·기존 실행 파일 교체 **금지**(차단·보고).
- UID 정책: runner 기본 계정과 별도로 후보는 전용 무권한 uid(`iaas_exec`), 소유자 uid 1000 전제는 실측 전제로만 기록(자동 소유권 변경 미승인).
- `/tmp`: 기존 엔트리 일괄 삭제 금지, `unshare -m` + 빈 tmpfs 마운트로 빈 `/tmp` 제공(실패 시 차단). Mailbox `/tmp` 0 항목 계약과 guard의 `/tmp` 쓰기 금지를 함께 검증.

---

## 4. R1-C — 가드·격리·자원·비용

### 4.1 C1D-N07 — 실제 job 구조·OIDC 최소 권한·전역 직렬화

**확정 구조 — 2단계(Phase) 분리, 각 Phase 1 job 1 VM**:

| job | VM | 역할 | GitHub 권한 | 원장 쓰기 자격 | 제품 후보 |
|---|---|---|---|---|---|
| `DG-3 probe` | VM-A | 읽기 전용 capability discovery | `contents: read` (+`id-token: write` 선택) | 없음 | 없음 |
| `DG-5 pre-a` | VM-B | PRE-A 28 측정·원자료 수집 | `contents: read` (+OIDC) | 증거 기록용 제한(선택) | 없음 |
| `DG-6 Phase-1 consume` | VM-1 | 재검증·PRE-B·**승인 소비**·소비 영수증 | `contents: read`, `id-token: write` | `iaas-evidence` write | 없음 |
| HK anchor A1 | (사람) | `iaas-anchors`에 소비 커밋 체크포인트 | HK | — | — |
| `DG-6 Phase-2 execute` | VM-2 | 재검증·앵커 검증·DURABLE GO·후보 4종·증거 반출·final acceptance | `contents: read`, `id-token: write` | **supervisor만** `iaas-evidence` write(간접) — 후보 접근 불가 | 있음 |

- **최상위 `permissions: {}`**; checkout 필요 job만 `contents: read`; OIDC 증빙 수집 주체만 `id-token: write`. 후보 프로세스는 인증·토큰 접근 0.
- **OIDC 최소 검증 claim 15개**: iss, aud, repository, repository_id, repository_owner_id, workflow_ref, workflow_sha, ref, run_id, run_attempt, actor, triggering_actor, event_name, iat, exp. 재사용 워크플로 종속 claim을 일반 워크플로에 항상 존재한다고 가정하지 않는다. **원본 토큰을 장기 증거에 포함하지 않는다**(claims 요약·해시만).
- **전역 직렬화**: `concurrency: group: iaas-c1-global-execution-singleton, cancel-in-progress: false`. 기존 `iaas-real-exec-<execution_id>`는 같은 ID만 제한하고 다른 ID 동시 실행을 막지 못하므로 **전역 그룹 1개**로 교체. 별도 불변조건 4개: 전역 단일 실행(concurrency) · execution_id 중복 차단(원장) · 승인 단일사용(PK 소비 경로) · 원장 CAS 경쟁 제어(expectedHeadOid). 대기 중이던 run은 시작 시 승인·앵커를 다시 확인한다.
- **단일 VM 격리 입증 조건(Phase-2)**: 후보가 원장 쓰기 자격·증거 쓰기 자격·OIDC 요청 자격·Git 인증 설정·checkout 잔존 자격·Actions 환경 명령 파일·Docker 제어 소켓·실행자 프로세스 민감 환경값에 접근 불가함을 **실제 후보 컨텍스트에서** 입증. 미입증 시 `EXECUTOR_INDEPENDENCE_VERIFIED=false` → 차단(§4.2).
- **대안(실패 시)**: sudo·uid 강하 미확인 시 후보 시작 금지. 3-job 분리(증거 전달에는 GitHub Actions artifact가 필요하나 외부 action·추가 저장 비용은 별도 HK 승인 대상)는 자동 대체하지 않는다.

### 4.2 C1D-N12 — 준비·제어 주체 vs 제품 실행 주체 분리 및 잔존 capability 제거·증명

| 준비·제어 주체(root supervisor, sudo) | 제품 실행 주체(`iaas_exec` uid) |
|---|---|
| 승인된 레이아웃 생성·보호 설정(mount ro·net ns·tmpfs) | 입력 읽기 |
| Python 경로 준비·자원 한도 설정 | 보호 설정 변경 금지 |
| 원장·증거 통신(자격 보유) | 인증 자격 없음 |
| 결과 회수·가드 출력 | 승인 슬롯 출력만 |
| 리소스/프로세스 트리 감시 | 한도 상향 불가 |

- **권하 절차**: root supervisor가 `setpriv --reuid=<iaas_exec> --regid=<iaas_exec> --clear-groups --no-new-privs --inh-caps=-all --bounding-set=-all`(또는 동등 `capsh`/`setuid`)로 후보를 fork. 후보 env는 최소 허용 목록만(토큰·OIDC·Actions 변수 제거).
- **실제 후보 컨텍스트 관측 9항목**: effective UID/GID, supplementary groups(0), effective/permitted/inheritable/bounding capabilities(0), no_new_privs(1), privilege escalation 제한(`sudo -n` 거부), mount namespace(ro 강제 유지), network namespace(격리), 쓰기 가능 경로(승인 슬롯만), inherited fds(0/1/2+승인 fd만), 민감 소켓·제어 인터페이스 접근 불가(Docker 소켓 등).
- **L3 강제 검증 근거 8항목**: 해당 VM 실제 마운트 상태 · 보호 대상 범위 · 후보 실행 UID · 후보 실제 권한 · 승인된 더미 경로 쓰기 거부(동결 원본 직접 쓰기 시도 금지) · 보호 대상의 별도 쓰기 가능 경로 부재 · 실행 중 보호 미해제 확인 · 실행 종료 후 원본 해시.
- **L3 금지 전이(원문)**: `SUPPORTED_MEASURED→ENFORCEMENT_CONFIRMED` 금지 · `UNSUPPORTED_MEASURED→ALTERNATIVE_RISK_ACCEPTED` 금지 · `ALTERNATIVE_RISK_ACCEPTED→L3 달성` 금지 · L0+L1+L2→L3 동등 금지 · 과거 VM 강제 확인→새 VM 강제 확인 금지 · exit 0→실제 원본 보호 확인 금지. 축 3개(`support_possibility`, `actual_enforcement`, `risk_acceptance`)는 별도 관리.
- **실행 종료·중단 후에도** 원본 해시 재확인(무변경)을 POST로 남긴다.

### 4.3 C1D-N13 — 기존 `readonly_precheck.py` 충돌 해소 (직접 호출 금지 계약)

**확인한 원문 동작**(16,851 B `5b853875…`): `probe_dir.mkdir`·`dummy.write_text`·`os.chmod`·`dummy.unlink`·`shutil.rmtree(probe_dir, ignore_errors=True)`·`out_path.parent.mkdir`·`out_path.write_text` (L208·246·254·260·287·345·364~365). 신규 guard 계약(덮어쓰기 0·독점 생성·nofollow·FD 재검증·자동 삭제 포기·0/2/78)과 직접 충돌한다.

**R1 선택안 — 옵션 1+2 결합(무수정 래퍼 + 전용 일회성 scratch)**:
1. **동결 파일 무수정**(SHA-256 `5b853875…` 유지). 어떤 스크립트·워크플로도 `readonly_precheck.py`를 **직접 호출하지 않는다**(직접 호출 금지 계약).
2. 신규 `c1_precheck_runner.py`(새 핀)만 호출한다:
   - `--out`을 **승인 결과 슬롯이 아닌** C1 전용 일회성 scratch 경로(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json`)로 지정 — precheck의 `write_text`·`mkdir`는 이 격리 경로에만 발생.
   - `--probe-dir`도 같은 일회성 scratch(`…/<run_nonce>/probe`, 사전 비어 있음)로 지정 — precheck의 `rmtree`는 자기 일회성 probe 디렉터리만 대상. 이 범위를 `PROBE_SCOPE_DISPOSABLE=true`로 계약하고, rmtree(`ignore_errors=True`) 후 runner가 정리 여부를 관찰·기록한다(`probe_dir_cleanup_observed`). 보호 원본·증거·승인 슬롯 대상 삭제 0.
   - runner가 raw JSON을 읽어 계약 검증(361/26 aggregate·changed/missing/added) 후 **최종 결과 JSON은 C1 output guard로 승인 결과 슬롯에 O_CREAT|O_EXCL|O_NOFOLLOW + FD 재검증으로 독점 생성**한다. raw·final 파일 해시를 evidence에 남긴다.
   - **종료코드 보존**: precheck 원 반환값(`raw_exit_code`)을 버리지 않고 기록. 매핑: precheck 0→C1 0, 1→C1 78(차단, raw=1 보존), 구조화 입력 오류→2; 래퍼 64는 별도 유지; supervisor는 신호·시간초과·애플리케이션 오류를 구분.
3. `DG-5` 기존 예시의 직접 호출 명령은 폐기하고 래퍼 호출로 대체한다. 옵션 3(신규 측정기+동등성 시험)은 래퍼가 실패할 경우의 예비안으로만 남긴다.
4. 계약 충돌표는 설계 문서·체크리스트에 보존: 승인 슬롯·증거 슬롯에 대한 guard 불변조건은 그대로 유효하고, precheck의 직접 쓰기·삭제는 **격리된 일회성 scratch 내부로 한정**된다.

### 4.4 C1D-N14 — DG-3 Docker 이미지·추가 쓰기 방지 및 AB-20 통신 승인 시점

- **DG-3 원칙**: 기본은 기존 설치 상태·기능 확인만. **추가 이미지 다운로드 금지 · 외부 action 금지 · 추가 설치 금지**. Docker 시험은 로컬에 이미 존재하는 이미지만 대상으로 `docker image ls --digests`/`docker version`을 기록하고, 실제 컨테이너 시험이 필요하면 **사전 존재하는 승인 이미지의 `sha256:` image ID를 핀해 `docker run --rm --pull=never --network none <pinned_image_id> true`**만 허용. 이미지 미존재 → `DOCKER_IMAGE_NOT_PRESENT` 기록, Docker 격리는 `UNSUPPORTED_MEASURED`(pull 시도 0). 기존 예시 `docker run --rm --network none alpine true`는 삭제.
- **`--rm` 구분**: DG-3의 **일회성 승인 프로브 컨테이너 정리**에만 한정. 보호 대상 증거·승인 슬롯·실행 증거에는 자동 삭제 정책 금지.
- **AB-20 범위별 통신 정의**:

| 주체 | 통신 용도 | 상태 |
|---|---|---|
| Actions runner | GitHub 제어 통신 | 승인된 인프라 예외 |
| 입력 반입 | 승인된 원본 획득(GitHub checkout) | 별도 허용 범위 |
| 원장·증거 기록 | 승인 소비·상태·증거 커밋 | 별도 허용 범위 |
| OIDC 검증 | 실행 신원 증명 | 별도 허용 범위 |
| 제품 후보·테스트 코드 | 외부 통신 | **금지** |
| 임의 이미지 다운로드 | — | **금지** |

- **승인 시점 정정**: Actions를 활성화하고 runner를 돌리는 **DG-3부터** GitHub 제어 통신이 발생하므로 **AB-20 승인 경계는 DG-4 이전이 아니라 DG-3 이전**이다. DG-3 단계에서 필요한 인프라 통신 예외를 명시 승인받는다.
- **네트워크 4상태 구분**: `NETWORK_ATTEMPTS=0`(관측 장치 기록 0) / `NETWORK_SUCCESS=0` / `NETWORK_ENFORCEMENT_CONFIRMED`(정책적 강제 차단) / `NETWORK_ATTEMPTS=null`(미관측 — 0 대체 금지). network namespace 격리가 외부 통신 "시도 0"까지 증명하지 않는다.

### 4.5 C1D-N15 — `RLIMIT_FSIZE` ↔ 후보 결과 파일 기록 호환성·자원 상한 확정

- R8.1 supervisor는 이미 `NO_FILE_WRITE`(RLIMIT_FSIZE=0)와 `BOUNDED_FILE_WRITE`(양수 `max_file_bytes`) 두 쓰기 정책을 지원한다(동결 무수정). C1은 **후보별로 계약을 확정**한다:

| 후보 | 결과 생성 방식 | write profile | `max_file_bytes` | 근거 |
|---|---|---|---:|---|
| runtime | stdout JSON 캡처(`checks[]` 296) — 결과 파일은 supervisor가 기록 | `NO_FILE_WRITE` | 0 | 파일 기반 결과 아님(실측 stdout 296행 계약) |
| exec_adapter | `--out` 결과 JSON + `--sandbox` 산출물 | `BOUNDED_FILE_WRITE` | 8,388,608 (8 MiB) | 파일 기반 결과 기록과 충돌 방지 |
| durable_mailbox | wrapper `--results`/`--trace`/`--state-dir` + `track_c` 저널 | `BOUNDED_FILE_WRITE` | 8,388,608 | 영수증·결과·임시 파일 생성 |
| e2e_integration | wrapper `--out-dir` 5파일 + temp | `BOUNDED_FILE_WRITE` | 8,388,608 | 결과·증거·임시 파일 생성 |

- **supervisor·수집기·guard의 결과 기록**은 자식 rlimit 밖(제어 주체)이며 C1 output guard가 승인 슬롯에 독점 생성한다(개별 결과 파일 상한 16 MiB, 총 evidence output 상한 별도).
- **자원 상한 확정표(제안값 — HK-D7에서 최종 확정)**:

| 항목 | 값 | 범위 해석 |
|---|---:|---|
| `job_seconds`(DG-3/DG-5) | 600 (`timeout-minutes: 10`) | 해당 job 전체 |
| `job_seconds`(DG-6 Phase-1) | 600 | 소비·검증 job 전체 |
| `job_seconds`(DG-6 Phase-2) | **1,500 (`timeout-minutes: 25`)** | prepare·재검증·PRE-B·GO·4후보·증거 반출·수락 포함 |
| `overhead_reserve_seconds` | 180 | prepare·재검증·PRE-B·GO·반출·수락 |
| `candidate_wall_timeout_seconds` | 300(후보별) ×4 = 1,200 | 후보별 wall timeout→SIGKILL(`TIMEOUT_KILLED`) |
| `cpu_millicores` | 1,000 | 후보 subtree(집행 수단 cgroup/affinity 실측 가능할 때 `ENFORCED`, 아니면 `BEST_EFFORT_RLIMIT_CPU`로 표기) |
| `cpu_limit_seconds` | 300(후보별 `RLIMIT_CPU`) | CPU 시간 상한 |
| `memory_bytes` | 536,870,912 (512 MiB) | cgroup `memory.max` 가능 시 `ENFORCED`, 아니면 `RLIMIT_AS` best-effort 표기 |
| `processes` | 64 | 후보 전용 uid의 `RLIMIT_NPROC`=64(손자 포함) |
| `temp_files_peak` | 30 | 후보 scratch의 순간 최대 파일 수(읽기 전용 445 입력·승인 출력 슬롯 제외). 누적 생성 수는 별도 기록 |
| `temp_bytes_peak` | 50,000,000 | 후보 scratch 순간 최대 바이트 |
| `automatic_retries` | 0 | — |
| `additional_charge_ceiling_microusd` | 0 | — |

- **세 예산 구분(혼동 금지)**: ENV-V 반입 예산(30파일/50 MB, 환경 검증 전용) · 실제 제품 입력 예산(500엔트리/30,000,000 B, 현재 445/23,371,529 B) · 실행 중 임시 산출물 예산(30파일/50,000,000 B, 후보 scratch 순간 최대). 숫자가 겹쳐도 의미가 다르다.
- **관측·집행 구분**: CPU·메모리·프로세스·임시 파일의 실제 집행 방식(cgroup vs rlimit)을 실측해 `ENFORCED`/`BEST_EFFORT`로 라벨링하고, 초과 시 SIGKILL·`RESOURCE_LIMIT_KILLED`/`TIMEOUT_KILLED`로 기록. supervisor 자체의 자원 사용량도 별도 기록.
- **합성 시험**: 더미 1개 쓰기 실패만 보지 않고 **후보별 결과 생성 계약을 모사**하는 합성 시험(정상 결과 파일 생성 허용 + 상한 초과 `EFBIG`/`SIGXFSZ` → `FILE_LIMIT_EXCEEDED`/범위 밖 쓰기 `EROFS` 거부)으로 양 목표(승인 결과 정상 기록 · 비승인 대량/범위 밖 쓰기 차단)를 동시에 검증한다.

### 4.6 C1D-N17 — DG별 누적 job 수·시간·비용표

| 단계 | 승인 job 수 | 단일 job 상한 | 계획 최대 job-minutes | 비고 |
|---|---:|---:|---:|---|
| DG-3 capability probe | 1 | 600 s | 10 | AB-20 통신 승인 필요 |
| DG-4 backend conformance(합성) | 0~1 | 600 s | 0~10 | 오프라인 구현이면 0; runner 시험 시 1 |
| DG-5 PRE-A 측정 | 1 | 600 s | 10 | — |
| DG-6 Phase-1 consume | 1 | 600 s | 10 | 제품 실행 0 |
| DG-6 Phase-2 execute | 1 | 1,500 s | 25 | 후보 4종 포함 |
| 복구·재검증 | 0 | — | 0 | 별도 HK 승인 없이는 0 |
| **합계(최대)** | **4~5** | — | **55~65 job-minutes** | 계획 상한, 실사용·청구 아님 |

- 비용 필드: `additional_charge_microusd=0`(상한) · `actual_billing_microusd=null` · `included_usage_remaining=UNCONFIRMED` · `budget_enforcement_verified=UNCONFIRMED` · `standard_runner_policy_verified=UNCONFIRMED` · `cost_ceiling_confirmed=UNCONFIRMED` · `paid_api_authorized=false` · `paid_resource_authorized=false`.
- `$0` 상한은 포함량 잔여분(DG-2에서 확인)이 65분 이상임을 전제로 한다. 미확인이면 `COST_CEILING_CONFIRMED=false` → DISPATCH 차단. 사용 분수 0이 아니어도 추가 청구 0일 수 있고, 사용량 미확인 상태에서 실제 비용 0으로 기록하지 않는다.

---

## 5. R1-D — 정합성 및 증거

### 5.1 C1D-N18 — 참조 핀 표 32행 정정 + `bridge_phase_evidence.py` 전체 핀

- 검토 요청서의 "원문 핀 30행" 표기는 **오류**이며, Pilot-020 설계 §7 게시 표(L386~417)의 실제 행 수는 **32행**이다(`417−386+1=32`). 제외 규칙은 없었으며 **32행으로 정정**한다.
- 분류(원문 기준): 과거 회신 원문 4 · R8.1 매니페스트·보고서·코드·결과 11 · 과거 ZIP 2 · C1 원문 2 · EXEC-02-R1 관련 6 · READINESS R4 후보·회귀·래퍼 4 · 최초 READINESS precheck·기준선 3 = **32**.
- **재검증 결과**: 32행 전건 로컬 파일/zip 내부 멤버 바이트 SHA-256 재산출 → **32/32 OK**(`evidence/source-pin-verification-r1.json`).
- **추가 핀**: `downloads/iaas-real-execution-bridge-01-r8-1/bridge_phase_evidence.py` — **35,017 B**, sha256 `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` (재검증 OK). R1 검토 회신 원문 핀(`de9059fc…`, 147,281 B)도 함께 기록.

### 5.2 상태·수치·JSON/MD 정합성

- 원장 상태 수: 11 → **12** (R8.1 `STATES`, `bridge_ledger.py` L51~75) · 허용 전이 22간선 · 금지 전이 122쌍(자기 포함).
- 체크리스트 28항목: ID·순서 28/28 일치, `VERIFIED_READONLY=4`·`NOT_RUN=24`·`PRE_A_SATISFIED=0`, 담당 17/7/4, `all_blocks_dispatch=true`. JSON↔MD 기계 대조 결과는 `04-TRACEABILITY-N01-N18.json`의 `consistency_checks`에 기록.
- HK 결정 참조 분포: 기존 15건 유지 + 8개 항목에 필요한 참조만 추가 → `HK-D1 3 · HK-D2 4 · HK-D3 3 · HK-D4 5 · HK-D5 2 · HK-D6 6 · HK-D7 0`(합계 23). 사유는 체크리스트 §5·JSON `c1_r1_summary_updates`에 기록.
- 445엔트리·23,371,529 B, 잔여 55/6,628,471 B — 재산출 일치.
- 설계 문서 수치: 905 = 870+35, 44,750,230 = 42,368,874+2,381,356 — 전후 스캔 일치. 설계 5파일 181,824 B(4문서 181,454+370) 산술 유지.

### 5.3 905 보존 대조의 정확한 범위

- 기준선 = `preservation-after.json`의 870엔트리(42,368,874 B) + `/workspace/downloads/iaas-real-execution-bridge-01-r8-1/` 35파일(2,381,356 B) = **905엔트리 / 44,750,230 B**.
- 작업 전(before)·작업 후(after) 두 시점에 905파일 전수 SHA-256 재산출·기록값 대조 → changed 0 · missing 0 · added 0. 비교 JSON=`evidence/preservation-905-comparison.json`.
- 한계: 단일 시점 관측 스냅샷이며 전후 두 시점의 파일별 SHA-256 동일성만 입증한다. 905는 **신규 동결 승인이 아니며** 물리 중복 제거 미수행 관리상 집계다. 과거 원본 쓰기 사고 기록(`historical_original_write_incident=true`, `original_write_prohibition_complied=false`)은 소급 변경하지 않는다.
- 이 R1 패키지 디렉터리 `/workspace/downloads/iaas-c1-remediation-design-r1-20261231/`는 905 기준선 밖 신규 산출물이다. Pilot-020 원본(`/workspace/downloads/iaas-c1-remediation-design-20261231/`, sha256 `6d1d92db…` 등)은 무변경.

### 5.4 산출물·MR 요청 대응

`03-MR-01-TO-07-EVIDENCE.md`에 MR-01~07 경로·해시·비교표를 정리했다. 요약:
- MR-01: `iaas-c1-remediation-pilot-020-all8.zip` (게시 8파일 바이트 보존, 내부 8/8 해시 일치).
- MR-02: R1 4문서 + `05-DIFF-SUMMARY.md` + `SHA256SUMS.txt`.
- MR-03: `contracts/` 3개 JSON.
- MR-04: `inputs/execution-input-manifest.json` + `inputs/input-closure-and-transport-analysis.md`.
- MR-05: `evidence/c1-real-measurement-verification-contract.json` + `evidence/c1-execution-environment-revalidation-matrix.json`.
- MR-06: `evidence/preservation-905-before.json` · `-after.json` · `-comparison.json`.
- MR-07: `mr07/IAAS-BRIDGE-01-R8-1-PILOT-019-R10-reply-raw.txt` · `mr07/IAAS-C1-REVIEW-V139-reply-raw.txt` (로컬 원문 존재 → 포함, 해시 대조).

---

## 6. 구현 단계 최소 반례 시험 39개 매핑 (Astra §16)

| ID | 반례 | R1 차단·기대 결과 | 설계 절 |
|---|---|---|---|
| LC-01 | 동일 승인 6개 소비자 경쟁 | `expectedHeadOid` CAS + 소비 파일 PK: 정상 조건 1승자 | §2.1 |
| LC-02 | 동일 승인·상이한 실행 ID | 중복 소비 거부(`DUPLICATE_CONSUMPTION`) | §2.1·2.3 |
| LC-03 | 동일 실행 ID·상이한 승인 | 바인딩 불일치 거부 | §2.3 |
| LC-04 | 소비 요청 응답 유실 | 자동 재시도 0·head 재조회 분류 | §2.7 |
| LC-05 | 소비 성공 후 readback 실패 | 승인 재사용 차단 | §2.7 |
| LC-06 | 이전 정상 HEAD 복구 | 앵커 ancestry/seq 불일치 → `ROLLBACK_DETECTED` 차단 | §2.2 |
| LC-07 | genesis 변경 | 앵커 `genesis_commit_oid`/`ledger_epoch` 불일치 차단 | §2.2 |
| LC-08 | 소비 파일 누락 | 무결성 실패(앵커 `latest_consumption_receipt`·`approval_consumption_digest` 불일치) | §2.2·2.4 |
| LC-09 | 이벤트 체인 누락 | 해시 체인 재계산 실패 | §2.4 |
| LC-10 | 재초기화 | 제네시스 앵커 불변으로 거부 | §2.2·2.4 |
| LC-11 | 최종 수락 행 누락 | `COMPLETED` 승격 금지(`SEPARATE_RECORD_REQUIRED_MISSING`) | §2.4 |
| LC-12 | 최종 수락 행 타입·값 불일치 | 거부(`SEPARATE_RECORD_CONTENT_MISMATCH`) | §2.4 |
| LC-13 | 실행자 신원 불일치 | run identity/owner 불일치 차단 | §2.4·4.1 |
| LC-14 | 부분 후보 실행 후 재개 | 자동 재개 금지·`EXECUTION_UNCERTAIN` | §2.3·2.4 |
| LC-15 | 별도 승인 없는 후보 추가 | 실행 금지(plan·바인딩 불일치) | §2.3 |
| EC-01 | DG-5와 실제 VM 이미지 변경 | 정책 재검증 또는 차단 | §3.2 |
| EC-02 | Python 경로 불일치 | 실행 전 차단(exit 78) | §3.2·3.5 |
| EC-03 | 예상 UID 불일치 | 정책 위반 차단 | §3.2·4.2 |
| EC-04 | `/tmp` 기존 엔트리 | 삭제 0·차단 | §3.5 |
| EC-05 | L3 지원 가능·실제 강제 실패 | 자동 승격 금지 | §4.2 |
| EC-06 | 승인된 L3가 실행 시 미적용 | 차단 | §3.2·4.2 |
| EC-07 | 실제 관측 독립 검증 없음 | PRE-A 미충족(`REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH`) | §3.3 |
| EC-08 | 합성·실측 관측 혼합 | 거부(혼합 금지) | §3.3 |
| EC-09 | 누락·중복 PRE-A 항목 | 거부(28개 정확·중복 0) | §3.3 |
| EC-10 | 승인 전 금지 키 포함 | 거부(재귀 검사) | §2.6 |
| EC-11 | Mailbox 검증을 승인 원장 시험으로 대체 | 거부(#25·#26 대상 복원) | §3.4 |
| EC-12 | 입력 의존 파일 누락 | prepare 차단(실행 전) | §3.1 |
| GC-01 | 후보의 승인 원본 접근 시도 | 권한 차단(`iaas-approvals` read-only·격리 uid) | §2.5·4.2 |
| GC-02 | 실행 기록 주체의 HK 앵커 변경 | 권한 차단(`iaas-anchors` HK 전용) 또는 독립 검증 실패 | §2.2·2.5 |
| GC-03 | 기존 결과 파일 존재 | 덮어쓰기 0(O_EXCL·exit 78) | §4.3·4.5 |
| GC-04 | 다른 실행 단위 출력 루트 | 생성 전 거부 | §4.5 |
| GC-05 | 기존 precheck 직접 쓰기 경로 | 승인 결과 슬롯 우회 불가(scratch 격리+guard 독점 기록) | §4.3 |
| GC-06 | 실패 후 자동 삭제 | 금지(보존·보고) | §2.7·4.3 |
| GC-07 | 통신 차단 설정 실패 | 후보 시작 금지 | §4.4 |
| GC-08 | 결과 파일 한도 충돌 | 정상 결과 허용·초과 차단(후보별 write profile) | §4.5 |
| GC-09 | 후보 종료 후 증거 반출 실패 | 최종 수락 금지 | §2.7 |
| GC-10 | 다른 실행 ID 동시 trigger | 전역 concurrency 그룹 직렬화 | §4.1 |
| GC-11 | run attempt 재실행 | 별도 권한 없으면 거부(단일사용·앵커) | §2.2·2.3 |
| GC-12 | 승인 만료·철회 | 원장 소비·실행 차단 | §2.6 |

> 이 39개는 기존 244개 시험을 대체하지 않는 C1 신규 구조의 추가 최소 반례다. 각 유형에 하위 사례가 필요할 수 있다.

---

## 7. C1D-N01~N18 1:1 매핑·종결 조건 충족표

| ID | 심각도 | 결함(원문 요약) | R1 보완 설계 | 계약·증거 파일 | 절 | 반례 | 결함 종결 조건 | R1 상태 |
|---|---|---|---|---|---|---|---|---|
| C1D-N01 | High | 명시적 HEAD CAS와 fast-forward 동등 취급 | `expectedHeadOid` 단일 방식, 대체 fallback 제외, 소비/실행 성공 분리 | `contracts/c1-ledger-state-and-recovery-contract.json` | §2.1 | LC-01~03 | 단일 방식 확정/동등성 입증 | **R1 설계 해소(구현·재검토 대기)** |
| C1D-N02 | Critical | 과거 정상 HEAD 회귀·소비 소실 | HK 전용 `iaas-anchors` + 10필드 앵커 + 소비 후 A1 필수 2단계 + ancestry/seq/제네시스 검증 | 동 계약 `freshness_anchor_contract` · `c1-approval-and-authority-boundary.json` | §2.2 | LC-06~10, GC-02, GC-11 | 독립 최신성 앵커·회귀 차단 | **R1 설계 해소** |
| C1D-N03 | Critical | 1회 승인↔4후보 실행 단위 불일치 | 실행 계획·계획 1회 소비·후보 서브레코드·Candidate GO·영수증·최종 수락, `EXECUTION_PLAN_V1` 바인딩 | `contracts/c1-four-candidate-execution-plan-contract.json` | §2.3 | LC-02·03·14·15 | 상위 계획·소비·후보 바인딩 | **R1 설계 해소** |
| C1D-N04 | High | 원장 11상태 표기·이식 계약 미완성 | 12상태·22전이·금지 전이 거부·final_acceptance 행·recover 무자동재개·GO 8불변조건·owner_token 다이제스트 | `contracts/c1-ledger-state-and-recovery-contract.json` · `01-PRE-A-28-CHECKLIST-R1.json` `ledger_12_state_alignment` | §2.4 | LC-11~13 | 12상태·전이·복구 동등성 | **R1 설계 해소** |
| C1D-N05 | High | 445개 입력 폐쇄성·전달 경로 미정 | 445 manifest 15필드·반입 매체(`iaas-sim` `c1-inputs/`)·승인 범위·폐쇄성 절차·12시험 | `inputs/execution-input-manifest.json` · `inputs/input-closure-and-transport-analysis.md` | §3.1 | EC-12, EC-02 | 전수 manifest·의존성 검증 | **R1 설계 해소(동적 폐쇄는 DG-4 실증)** |
| C1D-N06 | Critical | 실행 측 자격이 승인·앵커 기록에 영향 | 저장소 단위 분리(`iaas-evidence`만 write, `iaas-approvals`·`iaas-anchors` HK 전용)·권한표·보호 브랜치 미가정 | `contracts/c1-approval-and-authority-boundary.json` | §2.5 | GC-01·02 | 강제된 승인·기록 독립성 | **R1 설계 해소(저장소·자격 HK 승인 대기)** |
| C1D-N07 | High | job 수·OIDC·자격·전역 동시성 불명확 | 2단계 job 구조·`permissions:{}`·OIDC claim 15·전역 concurrency 그룹·단일 VM 격리 조건 | `contracts/c1-approval-and-authority-boundary.json` `job_structure_n07` | §4.1 | GC-10, GC-07 | 실제 권한 모델 확정 | **R1 설계 해소(실측 대기)** |
| C1D-N08 | Critical | PRE-A VM↔실행 VM 동등성 오류 | `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목 재검증 계층(소비 전), 불일치 차단 | `evidence/c1-execution-environment-revalidation-matrix.json` · `01-PRE-A-28-CHECKLIST-R1.json` | §3.2 | EC-01~06 | 실행 VM 독립 재검증 | **R1 설계 해소** |
| C1D-N09 | High | 실제 PRE-A 독립 검증 경로 미구현 | 측정자/독립 검증자 분리·검증 레코드·무패치 명시 인자·C1 검증 어댑터·혼합 금지 | `evidence/c1-real-measurement-verification-contract.json` | §3.3 | EC-07~09 | 실측 검증기·상위 판정 연동 | **R1 설계 해소(검증기 구현 DG-4)** |
| C1D-N10 | High | HK 진본성·실행 권한 모호 | 승인 19필드·저장소 격리+신원+재해시·서명 정책(PRE-B 규칙)·DG-6 이중 권한 분리 | `contracts/c1-approval-and-authority-boundary.json` | §2.6 | EC-10, GC-12 | 독립 승인 채널·명시적 실행 권한 | **R1 설계 해소** |
| C1D-N11 | High | VM 소실 시 증거·상태 보존 불충분 | 단계별 영속 영수증 8단계·독립 불리언 7·모호 실패 8표·실행 후 오류를 0으로 기록 금지·멱등 재시도 규칙 | `contracts/c1-ledger-state-and-recovery-contract.json` | §2.7 | LC-04·05, GC-06·09 | 단계별 영속 영수증·불확실 처리 | **R1 설계 해소** |
| C1D-N12 | High | 준비 권한↔제품 실행 권한 분리 미확립 | root 준비 vs `iaas_exec` 강하·관측 9항목·L3 검증 8항목·금지 전이 6 | 본 문서 §4.2 · `contracts/c1-approval-and-authority-boundary.json` | §4.2 | EC-05·06, GC-01 | 실제 권한 강하·보호 강제 검증 | **R1 설계 해소(DG-3 실측 대기)** |
| C1D-N13 | High | 기존 precheck 직접 쓰기·삭제 충돌 | 무수정 래퍼 `c1_precheck_runner.py`·일회성 scratch 격리·guard 독점 기록·직접 호출 금지·종료코드 보존 | `01-PRE-A-28-CHECKLIST-R1.json`(항목 1·25 관계) · 본 문서 §4.3 | §4.3 | GC-03·05 | 신규 안전 호출 경로 | **R1 설계 해소(구현 DG-4)** |
| C1D-N14 | High | DG-3 이미지 반입·통신 예외 경계 미정 | 기존 이미지만·`--pull=never`·외부 action/설치 0·`--rm` 한정·AB-20 DG-3부터 승인·네트워크 4상태 | `02-HK-DECISION-GATE-R1.md` DG-3 · 본 문서 §4.4 | §4.4 | GC-07 | 프로브 범위·AB-20 정정 | **R1 설계 해소** |
| C1D-N15 | High | `RLIMIT_FSIZE=0`↔결과 기록 충돌 | 후보별 write profile·상한 확정표·3예산 구분·계약 모사 합성시험 | `contracts/c1-four-candidate-execution-plan-contract.json` `candidate_resource_limits` | §4.5 | GC-08 | 후보별 쓰기·자원 시험 | **R1 설계 해소** |
| C1D-N16 | High | PRE-A #25·#26이 Mailbox 대신 Git 원장 검증 | #25·#26 대상 복원(경로·격리·원자성·재시작·ENOSPC·fixture·VM 소실)·GitHub 원장 시험 #21·#22·LC로 이동 | `01-PRE-A-28-CHECKLIST-R1.json`·`.md` | §3.4 | EC-11 | Mailbox 검증 대상 복원 | **R1 설계 해소** |
| C1D-N17 | Medium | 1 job 기준↔전체 누적 예산 불일치 | DG별 job 수·상한 누적표(최대 55~65 job-min)·비용 필드 `null` 유지 | 본 문서 §4.6 · `02-HK-DECISION-GATE-R1.md` | §4.6 | — | DG별 누적 비용표 | **R1 설계 해소** |
| C1D-N18 | Medium | 핀 30행 주장↔실제 32행, phase evidence 핀 누락 | 32행 정정·분류 7종·32/32 재검증·`bridge_phase_evidence.py` 전체 핀 추가 | `evidence/source-pin-verification-r1.json` | §5.1 | — | 행 수·제외 규칙 정정 | **R1 설계 해소** |

---

## 8. 미확인·잔여 위험

기존 10항목(U1~U10)은 삭제·번호 변경 없이 유지하고, Astra가 요구한 U11~U20을 추가한다.

| ID | 항목 | 상태 |
|---|---|---|
| U1 | 조직 7값(플랜·Actions 정책·runner 정책·`iaas-sim`·`iaas-evidence`·self-hosted 0·사용량/예산) | UNCONFIRMED |
| U2 | Pickle App org 접근 여부 | UNCONFIRMED |
| U3 | runner Python·uid·환경 | UNCONFIRMED |
| U4 | L3·namespace·Docker 가능성 | UNCONFIRMED |
| U5 | `RLIMIT_FSIZE=0` 호환성 | 설계 해소(후보별 write profile) · 실측 UNCONFIRMED |
| U6 | Git CAS·보호 정책 | 공식 문서 보완, 실환경 UNCONFIRMED |
| U7 | 실제 과금 | `null` |
| U8 | HK 승인 채널 진본성 | 설계 해소(저장소 분리·서명 정책) · 실제 채널·서명 채택 HK 결정 대기 |
| U9 | REPO-D02 | UNCONFIRMED |
| U10 | 이미지·워크플로 변동 | UNCONFIRMED |
| U11 | 독립 최신성 앵커·원장 회귀 방지 | R1 설계(`iaas-anchors`·A1 2단계) · 저장소·자격 HK 승인 및 실측 대기 |
| U12 | 실행 측 자격으로 승인·앵커 변경 불가 | R1 설계(저장소 단위 분리) · 실제 권한 증빙 대기 |
| U13 | 4후보 상위 승인 계약 | R1 설계(`EXECUTION_PLAN_V1`) · 구현 대기 |
| U14 | DG-5↔실행 VM 환경 재검증 | R1 설계(30항목) · 실측 대기 |
| U15 | 실제 관측 독립 검증 경로 | R1 설계(검증 어댑터·레지스트리) · 구현·독립 검증자 지정 대기 |
| U16 | 445 입력 폐쇄성·전달 경로 | 정적 manifest 완성 · 동적 폐쇄 DG-4 실증 대기 |
| U17 | 실제 Mailbox 내구성 검증 경로 | #25·#26 복원 · IN_EXEC 실측 대기 |
| U18 | VM 소실 시 필수 증거 보존 | R1 설계(단계별 영속 영수증) · 구현 대기 |
| U19 | PRE-A 전용 안전 출력 경로 | R1 설계(`c1_precheck_runner.py`·guard) · 구현 대기 |
| U20 | 전체 DG 누적 포함량·승인별 자원 한도 | 표 제시 · 포함량 잔여 UNCONFIRMED |

**잔여 위험(정직하게 남김)**:
- 1인(HK) 구조: 승인자·org admin·증거 보관자 겸임 — 자동 해소 불가.
- Free private 보호 브랜치 미제공 전제 → `iaas-evidence` 내 이력 재작성은 **탐지·차단**(앵커)이며 **예방**은 `NOT_ESTABLISHED`.
- Phase-2 실행 VM에서 후보 격리는 sudo·uid 강하·cap 제거 실측 전까지 미확인 — 미확인 시 차단.
- GitHub 서비스 자체 신뢰(API·Actions·저장소)에 의존.
- R1은 **설계 보완**이며 구현·프로브·PRE-A·실제 실행은 별도 HK 승인 대상이다.

---

## 9. 최종 상태 블록

```text
CASE = IAAS-C1-REMEDIATION-DESIGN-PILOT-020
WORK_UNIT = IAAS-C1-REMEDIATION-DESIGN-01-R1
ROUND = 1 (R1 response to FAIL)

C1 = PARTIAL
C1_REMEDIATION_DESIGN_R1 = DRAFT_FOR_ASTRA_R2_AND_HK_REVIEW
C1_CURRENT_STATE = UNCONFIRMED
BRIDGE_R8_1_SYNTHETIC_STATIC_PASS = PRESERVED

FINDINGS_ADDRESSED_IN_R1_DESIGN = 18 (N01..N18)
FINDINGS_IMPLEMENTED = 0
C1_IMPLEMENTATION = NOT_IMPLEMENTED

PRE_A_TOTAL = 28
PRE_A_VERIFIED_READONLY = 4
PRE_A_NOT_RUN = 24
PRE_A_SATISFIED = 0

HK_D7 = NOT_ISSUED
HK_D7_ISSUANCE_AUTHORIZED = false
REAL_663_EXECUTION_AUTHORIZED = false
APPROVAL_ISSUED = false
REAL_EXECUTION_LAYER_READY = false
EXECUTION = BLOCKED
REAL_REGRESSION_663 = NOT_RUN

PRESERVATION_905_ENTRIES = 905
PRESERVATION_905_BYTES = 44750230
PRESERVATION_CHANGED_MISSING_ADDED = 0/0/0

ACTUAL_BILLING_MICROUSD = null
OS_WIDE_EXTERNAL_WRITES = null
L3_ACTUAL_ENFORCEMENT = null
ADDITIONAL_CHARGE_CEILING_MICROUSD = 0

D03_ISOLATED = true
D03_MIXED = false
```

---

## 10. 검증 범위·한계 (R1 작업)

- **직접 수행(읽기 전용)**: reply 원문 정독, 로컬 동결 코드·문서·JSON 열람, 905 보존 전후 전수 해시 비교, 32핀+추가핀 재해시, 445 manifest 재생성(전수 해시), 체크리스트 R1 재구성·JSON/MD 대조, MR-01 8파일 zip 바이트 보존 검증, MR-07 원문 사본 해시 대조, 민감정보 스캔.
- **수행하지 않은 것**: 외부 접속·네트워크·SSH·GitHub API·push·Actions 활성화·자격 발급·저장소 생성 **0회** · DG-3 프로브 **0회** · PRE-A 실측 **0회** · 실제 제품 663건 **0회** · 원장 초기화 0 · 승인 발급 0 · 게이트 승격 0 · 비용 `$0`.
- **성격**: R1 설계 보완 패키지이며 승인 기록·환경 지정이 아니다. 판단·지정·발급은 HK 단독이다.
