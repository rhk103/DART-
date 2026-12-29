# READY-09-R1 — 게이트 기계 매핑과 순환 제거 (`R1-F`, `RDR1-N11`, `OBS-03`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`
- 기존 `ready-09-gate-phasing.md`(19파일, 무수정)의 개념(PRE_EXEC / IN_EXEC / POST_EXEC)은 유지하고, **기계 판독 계약**을 완성했다.
- 산출물: `real-execution-approval-candidate.r1.json` — `readiness_gates[*].phase_split` 15개 배열 전부 비어 있지 않음(공란 0; 기존 초안 15개 공란).

## 1. G1~G5 `phase_split` (요약)

| 게이트 | PRE_EXEC (blocks_dispatch=true) | IN_EXEC (blocks_dispatch=false) | POST_EXEC (blocks_dispatch=false) |
|---|---|---|---|
| G1 동결 원본 무변경 | readonly_precheck 361+26 대조 · L3 가능성 실측 · L1 chmod 적용(모드 기록) · L2 활성 · OBS-01 기준 | 후보 경계 해시 샘플 · deliverables_write_events=0 · 래퍼 frozen_write_violations=0 | 재대조 aggregate 동일/changed 0 · L1 원복 후 재해시 · L3 ro 기록 |
| G2 전용 출력 위치 | hk 경로 승인 · 빈 디렉터리·권한 초기화 · 후보별 확정 argv 확인 · 기본 경로 미지정 차단 | 실제 쓰기 경로 전수 기록 · 전용 경로 밖 쓰기 0 | 결과·증거·원장 위치 대조 · 임시 정리 후 잔존 확인 |
| G3 109개 ID 전수 | 래퍼 2종 승인·핀 고정 · 동결/기대 ID 핀 대조 · remap 사본 계약·합성 검증 확인 | E2E 109행 수집·재진입 자식 rc=1 · Mailbox 130행·신규 trace·Z-04·T-05 | collected=109/130 · set_equal · all_pass · manifest_ok · 동결 무변경 |
| G4 readback 보존 | 정적 추적 · `--no-out` 금지 계약 · Adapter 최종 성공 계약 · Runtime 캡처 재검증 계약 | 저장 직후 readback 수행 관측 · 래퍼 독립 재계산·trace 해시 대조 | 최종 파일 독립 재검증 · Mailbox exit 5 불변 · Adapter results[] 128·artifact_bytes·재계산 |
| G5 이전 의존성 26 | 26파일 보호 범위 승인 · PRE 대조 | 후보 경계 해시 대조 · Mailbox legacy 의존성 핀 | POST 재대조 changed/missing/added 0 |

각 단계 항목은 `{item_id, check, observable_at, blocks_dispatch, blocks_final_acceptance, status:"UNCONFIRMED", verification_method, evidence_ref}` 객체이며, 비어 있는 배열이나 사유 없는 공란은 없다. TR-GATE-01~05 도 `phase_placement` 문자열을 동일 형식의 `phase_split` 객체 배열(PRE_EXEC/IN_EXEC/POST_EXEC)로 변환했다.

## 2. 순환 제거: `blocks_dispatch` vs `blocks_final_acceptance` (`RDR1-OBS-03`)

- `blocks_dispatch`: **PRE_EXEC 시점에 관측·확정 가능한 항목만** 실행 착수(dispatch)를 차단한다.
- `blocks_final_acceptance`: IN_EXEC·POST_EXEC 관측을 포함해 게이트 완료·최종 기술 수용 여부를 결정한다.
- `open_items_before_execution` 28개 항목은 모두 `required_phase`(PRE_EXEC / IN_EXEC / POST_EXEC)와 두 불리언으로 분리했다. PRE_EXEC 항목은 `blocks_dispatch=true && blocks_final_acceptance=true`, IN/POST 항목은 `blocks_dispatch=false && blocks_final_acceptance=true`.
- `dispatch_gate_contract`: `dispatch_blocking_item_count`, `final_acceptance_only_item_count`, `post_items_blocking_dispatch: 0`.
- 기계 검증(RR-38): IN_EXEC/POST_EXEC 단계 항목이나 IN/POST `required_phase` 열린 항목이 `blocks_dispatch=true` 이면 `CYCLE_DETECTED` 로 실패한다. 기존 초안(분리 필드 없음)은 검증 실패, R1 후보는 통과.
- `pre_pass_means_gate_complete=false`, `auto_promotion_allowed=false`, `privilege_expansion_granted=false`, 게이트 상태 전부 `UNCONFIRMED` 유지(RR-39: 확인 기록 없는 `CONFIRMED`/자동 승격은 거부).

## 3. 승인 후보 R1 상태 경계

| 필드 | 값 |
|---|---|
| `approval_issued` | `false` |
| `draft_status` / `overall_status` | `NOT_READY` / `BLOCKED` |
| `real_execution_readiness` / `real_execution_status` | `NOT_READY` / `BLOCKED` |
| `readiness_gates_confirmed` / `tr_gates_confirmed` | `0/5` / `0/5` |
| `real_execution_count` | `0` (`independent_execution: NOT_RUN`) |
| `auto_promotion_allowed` | `false` |
| `d03_isolated` | `true` |
| `approval_record_skeleton_not_issued` | 템플릿: `approved_by: null`, `required_approver: "HK"`, `ledger_consumable: false`, `approval_status: "TEMPLATE_NOT_ISSUED"` (`OBS-04`) |

- `wrapper_pins`: 정규 식별자 `e2e_109_collector_wrapper.py`(0.2.0-r1)·`mailbox_130_collector_wrapper.py`(0.1.0-r1) 2종만 두고 실제 파일 SHA·바이트와 결합(`OBS-05`). 래퍼가 바뀌면 핀이 깨져 기존 승인 후보·레코드 사용 불가(RR-42).


---

## R2 부록 — 게이트 단계 분리 구조 유지 (변경 없음)

- G1~G5 · TR-GATE-01~05 단계 배열, dispatch-blocking 과 final-acceptance-only 분리, 미확인 자동 승격 차단, L0+L1+L2↔L3 비동등, 미발급 승인 거부 구조는 R1 에서 CLOSED/적합 판정을 받았고 R2 에서 변경하지 않는다.
- R2 후보(`real-execution-approval-candidate.r2.json`)는 게이트 충족 상태를 승격하지 않는다: `ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED, `approval_issued=false`, `NOT_READY / BLOCKED`, `product_execution_count=0`, `independent_execution=NOT_RUN`.
- R2 검증: RR-37~41 · RR-43 유지 PASS, RR-43 에 역할 ID 계약(합성 역할 ID 거부)·최종 봉인 계약 검사 추가.

---

## R3 부록 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`)

- 게이트 단계·판정 계약 변경 없음: `ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED 유지.
- R3 후보는 `approval_issued=false`, `NOT_READY/BLOCKED`, `product_execution_count=0` 유지.
- R3-A 최종 수락은 `verify_final_evidence(manifest, receipt, caller_rc, results_dir)` r3 계약 전건 만족 시에만 `accepted=true`.
