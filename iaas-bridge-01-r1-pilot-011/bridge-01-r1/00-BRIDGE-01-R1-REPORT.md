# IAAS-REAL-EXECUTION-BRIDGE-01-R1 보고서 — REB1-N01~08 전수 교정 및 합성 전용 EX-08급 통합 파이프라인

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R1` (HK 승인 `#178255` ①: R1-A~H 일괄 교정 + 합성 EX-08급 통합 파이프라인, 기존 원본 무변경, 실제 실행 0회) |
| 기준 시각 | 2026-12-30 00:21 KST (시험 실행 00:21:11~00:21:16 KST) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-V140/reply-raw.txt` (Astra Handover v14.0, 1,517행, 58,881B, FAIL) |
| 대상 원본 | `/workspace/downloads/iaas-real-execution-bridge-01/` 21파일 — **1바이트도 변경 없음**(`SHA256SUMS.txt` 20/20 OK, 전후 스냅샷 동일) |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r1/` (임시 작업 `/workspace/.tmp/iaas_bridge_01_r1/` — 시험 종료 후 삭제, 잔존 0) |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건(및 일부) 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 교정 전 반례 재현(pre-fix) | **8/8 재현** (`01-prefix-counterexamples.json`) — 기존 bridge-01 원본을 읽기 전용 import |
| 교정 후 전체 시험 | **102/102 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`) — 기존 66개 식별자 유지 + 신규 36개(RE-01~06, RB-01~06, RC-01~06, RF-01~08, RI-01~10) |
| 요구 추적 일치 | `trace-consistency-check.json` `all_consistent=true` (계획 102 = 결과 102 = 추적 102, 레거시 66 식별자 전원 존재, `REB-E`·`REB1-N01~08`·`RB/RC/RF/RI` 요구 키 전원 존재) |
| 보존 전후 대조 | **598 엔트리**(관리상 보존 526 + 역사 51 + 원본 bridge-01 21) `changed/missing/added = 0/0/0` (`preservation-comparison.json`) |
| 합성 통합 파이프라인 | RI-02 및 독립 1회 시험(`02-synthetic-pipeline-trial.json`) `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true` |
| 실제 실행 경로 | `run_real_execution_request()` 는 `REAL_EXECUTION_LAYER_READY=False` 로 **영구 BLOCKED** — 테스트용 production-profile 픽스처가 `ALLOW_REAL_DISPATCH` 를 받아도 실행 0 (RI-01) |

**한 줄 결론**: Astra Handover v14.0의 `REB1-N01`(Critical)·`N02~N05`(High)·`N06~N08`(Medium) 전부를 계약 수준에서 교정하고, 합성 전용 EX-08급 단일 흐름(승인 구조 검증 → 사전검사 → 합성 원장 소비 → dispatch 소유권 → Supervisor gate → 합성 자식 → 증거 수집 → 독립 대조 → 원장 종료)을 구현·검증했다. 실제 승인·실제 실행·PRE-A·L3는 0회이며 `approval_issued=false` / `EXECUTION=BLOCKED` 상태를 유지한다.

---

## 1. REB1-N01~08 대응표

### 1.1 REB1-N01 (Critical) — 합성/실제 승인 결정 완전 분리 (`R1-A`)

- **교정 위치**: `bridge_approval.py`
- **판정 체계(결정값·종료코드 완전 분리)**:

| 결정값 | 종료코드 | 조건 |
|---|---:|---|
| `ALLOW_REAL_DISPATCH` | 0 | non-`test_only` AND `production_ready=True`(결과 AND 플러그인 양쪽) AND 유효 `evidence_sha256`(64hex) AND 승인 원문 바인딩 일치 AND `dispatch.requested=true` AND 모든 검증 통과 |
| `SYNTHETIC_VALIDATION_PASS` | 10 | 모든 계약 검증 통과 + `test_only=True` 검증 수단 (실행 허용 아님) |
| `AWAITING_DISPATCH_REQUEST` | 11 | 모든 검증 통과 + 전제 완료 + `dispatch.requested=false` |
| `BLOCKED` | 78 | 검증 실패·미연결·비운영 검증 수단·근거 부재 |

- `production_ready` 정규화: `result.production_ready is True AND plugin.production_ready is True AND not test_only`. `test_only=True` 플러그인이 `production_ready=True`를 주장해도 정규화에서 `False`로 무효화.
- 최종 하드 불변조건: `ALLOW_REAL_DISPATCH` 직전 `test_only is False and production_ready is True and evidence_sha256 유효 and dispatch_requested` 재확인(위반 시 `invariant_violation` 기록 + `BLOCKED`).
- 연결된 플러그인인데 `production_ready=False`(test_only 아님)면 `AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY`로 **BLOCKED**. 운영 검증 수단에 `evidence_sha256` 없음/무효 → `AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH`로 **BLOCKED**. 응답에 `approval_sha256`가 있으면 승인 원문 해시와 대조(불일치 → `AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH`).
- `SyntheticOnlyAuthenticityPlugin`(test_only=True, production_ready=False)을 합성 파이프라인 전용으로 추가. 기본 플러그인 `UnconnectedAuthenticityPlugin`은 fail-closed 유지.
- **B-01 기대값 교정**: 기존 `ALLOW_REAL_DISPATCH` 기대 → `SYNTHETIC_VALIDATION_PASS`(exit 10)·`real_dispatch_allowed=False` 기대. 잘못된 기존 판정은 `01-prefix-counterexamples.json`의 `REB1-N01` 케이스로 교정 전 증거 보존.
- **시험**: B-01, RB-01(합성 정상 → 실제 허용값 생성 불가), RB-02(운영 준비 미확인 수단 불가), RB-03(근거 누락·미확인·바인딩 차단, production-profile 양성 경로는 `ALLOW_REAL_DISPATCH` 도달 가능 확인)

### 1.2 REB1-N02 (High) — dispatch 요청·단계 증거 결합 (`R1-B`)

- **교정 위치**: `bridge_approval.py` (`check_phase_order`, `build_phase_state`)
- `phase_state` 최상위·단계별 `execution_id`/`approval_record_id`/`approval_sha256` 결합 필수.
- PRE-A 28 / PRE-B 2: 중복 목록 항목(`PRE_A_NO_DUPLICATE_ITEMS`, `PRE_B_NO_DUPLICATE_ITEMS`), `satisfied`↔`items` 상충(`*_NO_CONFLICTING_STATES`), 미등록 ID(`*_ITEMS_COMPLETE`/`PRE_B_2_ITEMS_VERIFIED`), 자료형 오류 거부.
- PRE-A 증거 객체(`pre_a_evidence_sha256`·후보 집계·실행환경·보호 상태) → HK-D7 `pre_a_evidence_sha256` 및 승인 원문 핀 결합, PRE-B 동일 승인 ID/원문 핀 검증.
- 단계 시각 단조성(`PRE_A ≤ HK_D7 ≤ PRE_B ≤ DISPATCH`) + **해시 사슬 `stage_events` 저널**(stage·시각·실행ID·승인ID·승인해시·`prev_digest`→`digest`)로 순서 입증(`STAGE_EVENT_CHAIN_VALID`, `STAGE_ORDER_EVIDENCE_PROVEN`).
- `dispatch.requested`는 엄격 bool 필수. 전제 완료인데 요청 없음 → `AWAITING_DISPATCH_REQUEST`(11), 실행 허용/합성 통과와 구분.
- **시험**: B-12, B-13, RB-04(실행 ID·단계 증거 결합 불일치 차단), RB-05(요청 전 상태 구분), RB-06(중복·충돌·미등록 거부)

### 1.3 REB1-N03 (High) — 원장 승인 원문 결합 (`R1-C`)

- **교정 위치**: `bridge_ledger.py` (스키마 `bridge-1-r1`, 테이블에 `binding_sha256` 추가)
- `create_execution`이 `approval_sha256` + `binding_sha256 = sha256({approval_record_id, execution_id, approval_sha256, candidate_id})` 등록(64hex 형식 검증).
- `consume_approval()`: **동일 BEGIN IMMEDIATE 트랜잭션 안에서** 등록된 `execution.approval_sha256`·`binding_sha256`과 소비 해시 대조. 불일치 → 전량 ROLLBACK, 사유 `APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD`, 소비 레코드·사건·상태 승격 없음.
- `acquire_dispatch(execution_id, owner_token, *, approval_record_id, approval_sha256)` — 승인 ID·해시·소비 레코드(동일 ID/실행/해시/바인딩) 재검증 후 CAS. 불일치 사유 `DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION` / `DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION` / `DISPATCH_CONSUMPTION_CONTENT_BINDING_MISMATCH` / `DISPATCH_REQUIRES_CONSUMED_APPROVAL`.
- `record_event()` 추가(append-only trigger 적용), CLI `--dispatch-worker`(소비+dispatch 획득 원샷) 추가. `verify_integrity()`가 소비↔실행 해시·바인딩 불일치를 검출.
- 기존 PK·UNIQUE·BEGIN IMMEDIATE·6프로세스 동시성·재시작·append-only·보호 루트 거부 유지.
- **시험**: C-01~C-12, RC-01(내용 일치), RC-02(불일치 전량 롤백), RC-03(dispatch 재확인), RC-04(6프로세스 경쟁: 승자 1·소비 1행·dispatch 토큰 1), RC-05(중단·재시작 후 재사용 금지), RC-06(권한 미확인·기록 실패 시 후속 실행 금지)

### 1.4 REB1-N04 (High) — 사전검사 집계 완전성 (`R1-D`)

- **교정 위치**: `bridge_precheck_guard.py` (`evaluate_precheck`)
- 기대 ID 정확 집합 `C01 7 + C02 5 + C03 5 = 17` — 누락(`missing_ids`)·중복(`duplicate_ids`)·추가/미등록(`unknown_ids`)·섹션 오배치(`wrong_section_ids`)·미등록 verdict(`invalid_verdict_items`)·`block_dispatch` 비bool(`invalid_block_dispatch_items`)·비객체 항목(`structural_errors`) 전부 거부.
- `NOT_APPLICABLE` 은 명시 허용 조건부 ID(`C03-03`)만 인정하고, `C03-04`의 `basis="적용 조건 미성립"`·`l1_adopted=False`·PASS 근거가 없으면 `NOT_APPLICABLE_WITHOUT_EXPLICIT_BASIS`로 거부. 필수 항목의 `NOT_APPLICABLE`은 `ILLEGAL_NOT_APPLICABLE`.
- `protection_ready`는 전달 표시값을 신뢰하지 않고 **C02 상태축·환경·HK 결정 근거·해당 항목 verdict 에서 직접 재계산**(`recomputed_protection_ready`)하여 bool 타입과 일치를 강제(`PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION`).
- 전체 17개 필수 항목 존재·유일·PASS·비차단 완수가 성공 필요조건(`mandatory_complete`).
- **시험**: F-01~F-07, RF-01~RF-03, RF-07, RF-08

### 1.5 REB1-N05 (High) — Supervisor 실제 진입 계약 (`R1-E`)

- **교정 위치**: `bridge_supervisor.py` (`gate_contract`, `validate_gate_contract`, `run_child` 개정)
- `gate_contract`(REAL/SYNTHETIC 모드) 제공 시 fork 전에 다음을 강제:
  - `on_spawn` 게이트 콜백 **필수**(없으면 `BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN`), 정확한 bool True만 진행.
  - 승인 보고 결정 검증(REAL: `ALLOW_REAL_DISPATCH` & exit 0; SYNTHETIC: `SYNTHETIC_VALIDATION_PASS`, `ALLOW_REAL_DISPATCH` 금지), 사전검사(`dispatch_allowed`·`protection_ready`·재계산 일치·17개 완수), 단계 순서·증거 결합·`dispatch_requested` 재검증.
  - 원장 상태 `DISPATCH_MARKED`·`dispatch_token == owner_token`·승인 ID/해시·소비 레코드 일치 검증.
  - 승인된 후보 명령 핀(N07) 일치 검증.
  - fork 전 `PRE_GO_GATES_VERIFIED` 원장 사건 기록(실패 시 `BLOCKED_PRE_GO_EVENT_RECORD_FAILED`, spawn 0).
- GO 이전 중단(on_spawn 거부·GO 쓰기 실패)은 `PRE_GO_ABORTED` 사건으로 원장에 기록.
- **GO 전송 후 기록 실패**: `on_gate_sent` 예외·False 응답을 삼키지 않고 `execution_uncertain=True`, `gate_event_record_ok=False`, 원장 `mark_uncertain()` 호출 → `EXECUTION_UNCERTAIN`, `auto_rerun_allowed=False`, `terminal_classification=EXECUTION_UNCERTAIN`.
- `bridge_pipeline.run_real_execution_request()`: `REAL_EXECUTION_LAYER_READY=False` — 어떤 승인 보고도 원장 생성·fork 없이 `REAL_EXECUTION_LAYER_NOT_READY`로 차단.
- **시험**: D-01~D-14, RI-01(실제 모드 검증 수단 부재 시 실행 0), RI-03(원장 전이 실패 → spawn 0), RI-04(GO 이전 중단 `PRE_GO_ABORTED` 기록), RI-05(GO 이후 기록 실패 → `EXECUTION_UNCERTAIN`·자동 재실행 금지), RI-06(수집기 출처 분리)

### 1.6 REB1-N06 (Medium) — 개별 사전검사 입력 일관성

- **교정 위치**: `bridge_precheck_guard.py`
- ① `c01_01_from_observation`: `is_symlink_observed=None`→`UNCONFIRMED`, `True`→`STOP`, `False`+부재 확인→진행. `symlink_components=None`(미관측)→`UNCONFIRMED` vs `[]`(빈 목록)→통과를 엄격 구분. 비bool/비list 입력은 PASS 불가. `c01_01_output_slot_absent`도 `exists_any_entry=False`·`is_symlink=False`·`inside_output_root=True`·`symlink_components=[]` 동시 확인.
- ② `c01_06_cleanup`: `remaining_count`는 **엄격 int**(bool·str·float 거부), 음수 거부, `remaining_paths` 문자열 리스트 필수, 수·목록 불일치 FAIL, `count=0`인데 목록 비어있지 않으면 FAIL, 목록 미관측 None→UNCONFIRMED.
- ③ `c02_l3_state`: `UNSUPPORTED_MEASURED + ENFORCEMENT_CONFIRMED` 및 `UNCONFIRMED + ENFORCEMENT_CONFIRMED` 모순 차단(`axis_contradiction`), 측정 환경 ID 필수·기대 환경 일치(`environment_binding_ok`), `ALTERNATIVE_RISK_ACCEPTED`는 HK 결정 원본(`risk_acceptance_decision_record_id`+64hex `risk_acceptance_decision_sha256`) 확보 시에만 성립.
- **시험**: RF-04(심링크 관측), RF-05(잔존 수·목록·자료형), RF-06(상태축 모순·환경·HK 결정 원본), F-01~F-06

### 1.7 REB1-N07 (Medium) — 후보별 전체 명령 핀 결합

- **교정 위치**: `bridge_command_pins.py`(신규), `bridge_supervisor.py`, `bridge_approval.py` 확장 필드 `authorized_command_pins`(v1.1 코어 스키마는 그대로 `ex01.validate_schema_subset` 로 검증)
- 후보 핀 구성: Python 실제 경로·정확 버전·`-I -B -S` 격리 플래그, 스크립트 경로·sha256·바이트, **전체 argv 정확 일치**, 결과 슬롯(승인 경계 내), 작업 디렉터리, 허용 환경 변수 최소집합(정확 dict 일치), 자원 상한(cpu/memory/timeout/stdout/stderr/write policy cap), 핀 정규 다이제스트(`pin_digest`) → 승인 `authorized_command_pins[candidate_id]` 와 요청 `command_pin_sha256` 결합(`CANDIDATE_COMMAND_PIN_MATCH`).
- `bridge_supervisor.run_child(..., approved_command_pin=...)` 는 관측 런타임(전체 argv·Python·스크립트·작업경로·환경·자원·쓰기 정책)과 핀을 전부 대조, 하나라도 다르면 `BLOCKED_COMMAND_PIN_MISMATCH`.
- **시험**: RI-07(정확 일치 + 여분 argv/Python 버전/작업경로/환경/상한/타임아웃 변조 거부 + 승인 핀 변조 차단 + Supervisor 변조 핀 거부), RI-02(파이프라인에서 핀 적용 실행)

### 1.8 REB1-N08 (Medium) — REB-E 직접 회귀시험 추적 및 A-01 핀 5건 정합화

- **교정 위치**: `bridge_manifest_verify.py`(신규), `run_bridge_r1_tests.py`, `requirements-trace.json`
- `REB-E` 전용 시험군 **RE-01~RE-06** 추가:
  - RE-01: 4집합 실측(526 / 24,682,815B, 50 / 6,184,283B, 64 / 3,138,325B, 20 planned) + 산술 정정 + 디스크 640개 항목 전수 대조(불일치 0·누락 0)
  - RE-02: 필수 필드·집합 내 중복·역할 충돌(출력 슬롯을 입력으로 오용, 동일 역할 중복 등) 검출
  - RE-03: 실행 입력 50·검증 입력 64 누락/핀 변경 검출
  - RE-04: CB-FINAL 핵심 핀 **5종 직접 검증**(ex01·common·ex04·ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`) 및 인벤토리 5건 일치
  - RE-05: 기대 시험 ID·결과·추적표 완전성
  - RE-06: 이식 분류(반입·원위치 실측·보존+재측정·실행 시 생성)와 PRE-A 387(21,272,165B) 재측정 의무 유지 확인
- **A-01 정합화**: `t_A01_pins`가 4개가 아닌 **5개 핵심 핀을 직접 해싱·대조**(결과 detail `core_pin_count_directly_verified=5`). 보고 문구도 5/5 직접 검증으로 정정.
- **기존 66개 시험 식별자 유지**: A-01~06, B-01~13, C-01~12, D-01~14, F-01~07, G-01~08, R-01~05, Z-01 전원 그대로(`legacy_66_ids_preserved=true`).

---

## 2. R1-A~H 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R1-A | 합성/실제 승인 판정 분리 | `bridge_approval.py` | 결정값 4분류·종료코드 분리, 하드 불변조건, RB-01~03·B-01 |
| R1-B | PRE-A/HK-D7/PRE-B 단계 증거 결합 | `bridge_approval.py` | 단계별 실행ID·승인원문·증거 사슬·타임스탬프·해시 사슬 저널, RB-04~06·B-12/13 |
| R1-C | 원장 승인 원문 결합 | `bridge_ledger.py` | 동일 트랜잭션 해시 대조·롤백·dispatch 재검증·6프로세스 경쟁, RC-01~06·C-01~12 |
| R1-D | C01~03 전체 검사 완전성 | `bridge_precheck_guard.py` | 17개 정확 집합·유일성·verdict/자료형·protection_ready 재계산, RF-01~08·F-01~07 |
| R1-E | Supervisor 및 명령 전체 핀 | `bridge_supervisor.py`, `bridge_command_pins.py` | gate_contract 필수화·GO 후 불확실 보존·전체 핀 결합, RI-01~05·RI-07·D-01~14 |
| R1-F | 실행 입력·검증 매니페스트 | `bridge_manifest_verify.py` | 4집합 무결성·이식 분류, RE-01~06·RI-08 |
| R1-G | 합성 통합 EX-08급 연결 | `bridge_pipeline.py` | 단일 흐름 완주 RI-02 + 시험 산출물 `02-synthetic-pipeline-trial.json` |
| R1-H | 교정 전후 반례·전체 회귀·보존 | `reproduce_prefix_counterexamples.py`, `capture_r1_preservation_snapshot.py`, `compare_r1_preservation.py` | 반례 8/8, 102/102, 보존 598 동일, RI-10·Z-01 |

---

## 3. 교정 전(pre-fix) 반례 재현 — `01-prefix-counterexamples.json`

원본 `/workspace/downloads/iaas-real-execution-bridge-01/` (21파일, `SHA256SUMS` 20/20 일치 확인)을 읽기 전용으로 import해 8건 전부 재현:

| 지적 | 재현 관측값(교정 전 원본) |
|---|---|
| REB1-N01 Critical | B-01 합성 경로: `decision=ALLOW_REAL_DISPATCH`, `exit_code=0`, `test_only=true`, `production_ready=false`, `blocking=[]` |
| REB1-N02 High | 전제 완료·`dispatch.requested` 없음에도 `ALLOW_REAL_DISPATCH` 반환; 실행 ID·승인 결합 없는 최소 `phase_state` 도 통과 |
| REB1-N03 High | 원장 등록 해시 `a×64`, 소비 입력 `b×64` 로 `consume_approval` 이 `consumed=true` 반환·소비 레코드에 다른 해시 기록 |
| REB1-N04 High | C01 1개 + C02 빈 items·`protection_ready=True` 표시값으로 `evaluate_precheck` 가 `dispatch_allowed=true` |
| REB1-N05 High | `on_spawn` 미제공 시 spawn·GO·exit 0; `on_gate_sent` 예외 발생 시 삼키고 exit 0·불확실 필드 없음 |
| REB1-N06 Medium | `is_symlink_observed=None` 인데 C01-01 `PASS`; `remaining_count=0` + 잔존 경로 존재인데 `PASS`; `UNSUPPORTED_MEASURED+ENFORCEMENT_CONFIRMED` 인데 `protection_ready=true` |
| REB1-N07 Medium | 승인 핀에 없는 추가 인수(`--unauthorised-extra x`)를 붙여도 `_validate_command` `ok=true` |
| REB1-N08 Medium | `requirements-trace.json` 에 `REB-E` 없음, A-01 핀 4건·결과 checks 4건 |

교정 후 동일 입력은 `test-results.json`의 B-01·RB-01~06·RC-01~06·RF-01~08·RI-01~02·RI-07 에서 전부 차단/합성 통과로 뒤집힘을 확인했다.

---

## 4. 교정 후 전체 시험 결과 — 102/102 PASS

- 실행: `python3 -I -B -S run_bridge_r1_tests.py` (표준 라이브러리만, 네트워크 0, 샌드박스 `/workspace/.tmp/iaas_bridge_01_r1/` 만 사용 → Z-01 삭제·잔존 0)
- 기간: 2026-12-30 00:21:11 ~ 00:21:16 KST

| 시험군 | 수 | 결과 | 대표 근거 |
|---|---:|---|---|
| 레거시 A-01~06 | 6 | PASS | 핀 5종 직접 일치, ex01 보호 가드 생존, ex04/ex06 경계 |
| 레거시 B-01~13 | 13 | PASS | B-01 `SYNTHETIC_VALIDATION_PASS`(exit 10) 전환, 순서·핀·모의 승인 차단 |
| 레거시 C-01~12 | 12 | PASS | 단일사용·6프로세스·재시작·삭제 트리거·보호 루트 |
| 레거시 D-01~14 | 14 | PASS | 역할 분리 경계·자식 전용 RLIMIT_FSIZE·BOUNDED_FILE_WRITE·timeout |
| 레거시 F-01~07 | 7 | PASS | C01-01 AND 조건·C01-04 null=UNCONFIRMED·C01-06 잔존 0·C02 공식·C03 L1 |
| 레거시 G-01~08 | 8 | PASS | 영수증 대조·원시 증거·미관측 null·합성→실실행 승격 거부 |
| 레거시 R-01~05 | 5 | PASS | CB-FINAL ex01 가드·plan-only·동결 112·v1.0.0 30·보존 598 동일 |
| 레거시 Z-01 | 1 | PASS | 임시 루트 잔존 0 |
| REB-E 직접 RE-01~06 | 6 | PASS | 4집합 실측(디스크 640항목 불일치 0)·구조/중복/역할 충돌·누락/핀 변경·핀 5/5·추적 완전성·이식 분류 |
| 승인 R1 RB-01~06 | 6 | PASS | 합성 플러그인 실제 허용 불가·비운영 검증 수단 차단·근거/바인딩 차단·실행ID/단계 결합·`AWAITING_DISPATCH_REQUEST` 구분·중복/충돌/미등록 거부 |
| 원장 R1 RC-01~06 | 6 | PASS | 내용 일치·불일치 전량 롤백·dispatch 재확인·6프로세스 승자 1(`rcs [0,78,78,78,78,78]`, 소비 1행·dispatch 토큰 1)·재사용 금지·권한/기록 실패 시 후속 금지 |
| 사전검사 R1 RF-01~08 | 8 | PASS | 17개 정확 집합·누락/중복/추가/오배치·verdict/자료형·심링크·잔존 일치·상태축 모순·재계산 일치·조건부 비적용 근거 |
| 통합 R1 RI-01~10 | 10 | PASS | 아래 §5 |
| **합계** | **102** | **102 PASS / 0 FAIL** | |

시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`.

---

## 5. 합성 전용 EX-08급 통합 파이프라인 (`bridge_pipeline.py`)

단일 흐름 구현: 합성 요청 → 승인 계약 검증(`SyntheticOnlyAuthenticityPlugin` → `SYNTHETIC_VALIDATION_PASS`) → 단계 증거 결합 → 사전검사 17개 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→승인 소비→dispatch 소유권) → Supervisor gate(PRE_GO 사건 → on_spawn → GO → mark_running/GO_SENT) → 승인된 합성 자식(BOUNDED_FILE_WRITE 결과 슬롯) → 결과 캡처 → 증거 조립(SYNTHETIC_TEST_COLLECTOR) → 봉인·독립 비교 → VERIFIED → COMPLETED.

- **RI-02 정상 완주**: `ledger_states = [REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 사건 `[APPROVAL_CONSUMED, DISPATCH_OWNERSHIP_ACQUIRED, PRE_GO_GATES_VERIFIED, SPAWN_GATE_CONFIRMED, CHILD_SPAWNED, GO_SENT, RESULT_CAPTURED, EVIDENCE_RECORDED, EVIDENCE_SEALED, EXECUTION_COMPLETED]`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- **RI-01 실제 모드**: 기본 미연결 플러그인 → `CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED`; production-profile 픽스처가 `ALLOW_REAL_DISPATCH` 를 받아도 `REAL_EXECUTION_LAYER_NOT_READY` 로 `execution_started=false`·`child_spawned=false`·`execution_count=0`·샌드박스 미생성; test-only 플러그인도 실행 0.
- **RI-03 원장 전이 실패**: `DISPATCH_TRANSITION_FAILED` → `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED]`, spawn 0, beacon 0.
- **RI-04 GO 이전 중단**: `BLOCKED_ON_SPAWN_REJECTED`, 사건 `PRE_GO_GATES_VERIFIED`·`PRE_GO_ABORTED` 기록, 상태 `DISPATCH_MARKED`, `GO_SENT` 없음, beacon 0.
- **RI-05 GO 이후 기록 실패**: `execution_uncertain=true`, `auto_rerun_allowed=false`, `uncertainty_recorded=true`, 상태 `EXECUTION_UNCERTAIN`, `recover` → `REFUSE_AUTO_RERUN_UNCERTAIN`, `auto_resume_allowed=false` (child는 GO 후 beacon 1 — 실행 개시 가능성 보존).
- **RI-06 출처 분리**: 합성 파이프라인은 `REAL_EXECUTION_COLLECTOR` 거부; 실제 맥락 없는 `REAL_EXECUTION_COLLECTOR` 증거는 `REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT` 로 무효; 합성 증거는 `synthetic_test_only=true`·`real_execution_claimed=false` 로만 PASS.
- **RI-07 명령 핀**: 전체 argv·Python·작업경로·환경·자원/쓰기 상한 정확 일치 시 PASS, 변조 6종·승인 핀 변조·Supervisor 변조 핀 전부 차단.
- **RI-08~10**: 매니페스트 디스크 640항목 불일치 0·누락 0, 계획 산출 20개 미생성 유지; 등록·결과·추적 집합 일치; CB-FINAL·R4·bridge-01 originals 보존 확인.
- 독립 1회 시험 산출물 `02-synthetic-pipeline-trial.json` 에 파이프라인 요약·합성 증거·봉인 영수증을 기록(샌드박스는 삭제).

---

## 6. 보존 검증

- `preservation-before.json` → `preservation-after.json` 전 파일 per-file SHA-256 대조(`preservation-comparison.json`):
  - 관리상 보존 **526** (361+26+19+36+41+43, 24,682,815B) 동일 (`managed_526_identical=true`)
  - 역사 **51** (R4 39·EXEC-PRE R1 9·C1 3) 동일 (`historical_51_identical=true`)
  - 원본 bridge-01 **21파일** (1,090,538B) 동일 (`bridge01_21_identical=true`)
  - 총 **598 엔트리**, `total_changed=0`, `total_missing=0`, `total_added=0`, `all_identical=true`
- bridge-01 `SHA256SUMS.txt` 20개 항목 `sha256sum -c` 전건 OK, 브리지 폴더 파일 수 21 유지.
- 모든 신규 쓰기는 `/workspace/downloads/iaas-real-execution-bridge-01-r1/` 및 임시 `/workspace/.tmp/iaas_bridge_01_r1/`(삭제)·trial 임시(삭제)에서만 발생.

---

## 7. 변경점 요약 (원본 bridge-01 대비, 원본은 무변경)

| 파일(R1) | 상태 | 주요 변경 |
|---|---|---|
| `bridge_approval.py` | 교정 | 결정값 4분류·종료코드(0/10/11/78)·하드 불변조건·`production_ready` 정규화·증거 요건·승인 원문 바인딩·`authorized_command_pins` 확장·`check_phase_order` 증거 결합/중복/충돌/해시 사슬 저널·`build_phase_state`·`SyntheticOnlyAuthenticityPlugin` |
| `bridge_ledger.py` | 교정 | 스키마 `bridge-1-r1`·`binding_sha256` 컬럼·`consume_approval` 해시 대조 롤백·`acquire_dispatch` 필수 승인 인자 재검증·`record_event`·`verify_integrity` 바인딩 검사·CLI `--dispatch-worker`·보호 루트에 r1 폴더 추가 |
| `bridge_supervisor.py` | 교정 | `gate_contract`/`validate_gate_contract`·`on_spawn` 필수·PRE_GO/PRE_GO_ABORTED 사건·GO 후 기록 실패 불확실 처리·`approved_command_pin` 통합 검증·결과 필드 확장 |
| `bridge_precheck_guard.py` | 교정 | 17개 기대 ID 완전성·유일성·섹션·verdict/자료형·`protection_ready` 재계산·조건부 NA 근거 강제·C01-01 심링크 독립조건·C01-06 int/목록 일치·C02 상태축 모순/환경/HK 결정 증거 |
| `bridge_boundary.py` | 소폭 | 보호 루트에 r1 산출/임시 폴더 추가 (그 외 동일) |
| `bridge_evidence.py` | 소폭 | 실제 수집기 출처에 실제 실행 맥락 강제(`REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT`), 합성 출처 불일치 검사 |
| `bridge_test_child.py` | 확장 | `emit_result` 모드(합성 결과 파일 + 영수증) 추가, `--execution-id` |
| `bridge_command_pins.py` | 신규 | 후보별 전체 명령 핀 생성·구조 검증·런타임 정확 대조·정규 다이제스트 |
| `bridge_pipeline.py` | 신규 | 합성 EX-08급 단일 흐름 파이프라인·fault 주입·실제 진입 영구 차단 |
| `bridge_manifest_verify.py` | 신규 | 4집합 매니페스트 검증(디스크 대조 포함)·역할 충돌·이식 분류 |
| `run_bridge_r1_tests.py` | 신규 | 102 시험 실행기(레거시 66 + RE/RB/RC/RF/RI 36) |
| `reproduce_prefix_counterexamples.py` | 신규 | 교정 전 반례 8건 재현 |
| `capture_r1_preservation_snapshot.py` / `compare_r1_preservation.py` | 신규 | 598 엔트리 전후 스냅샷·대조 |
| `emit_synthetic_trial_artifact.py` | 신규 | 합성 통합 1회 시험 산출물 생성 |

---

## 8. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r1/`)

| 파일 | 역할 |
|---|---|
| `00-BRIDGE-01-R1-REPORT.md` | 본 종합 보고서 |
| `01-prefix-counterexamples.json` | 교정 전 반례 재현 8/8 결과(원본 20/20 해시 일치 포함) |
| `02-synthetic-pipeline-trial.json` | 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증 |
| `bridge_approval.py` | R1-A/B 실승인 검증기(결정 분리·phase 증거 결합) |
| `bridge_ledger.py` | R1-C 영속 단일사용 원장(승인 원문 결합) |
| `bridge_boundary.py` | 역할 분리 쓰기 경계(R1 보호 루트 반영) |
| `bridge_supervisor.py` | R1-E Supervisor 진입 계약·GO 이후 불확실 보존 |
| `bridge_precheck_guard.py` | R1-D 사전검사 완전성·N06 일관성 |
| `bridge_evidence.py` | 증거 조립·검증(R1 출처 분리) |
| `bridge_command_pins.py` | R1-E/N07 후보별 전체 명령 핀 |
| `bridge_pipeline.py` | R1-G 합성 EX-08급 통합 파이프라인(+실제 진입 차단) |
| `bridge_manifest_verify.py` | R1-F/REB-E 매니페스트 검증·이식 분류 |
| `bridge_test_child.py` | 합성 시험 자식(제품 아님) |
| `run_bridge_r1_tests.py` | 102 시험 실행기 |
| `test-results.json` / `test-log.txt` / `requirements-trace.json` / `trace-consistency-check.json` | 시험 원시 결과·로그·추적표·정합성 검사 |
| `reproduce_prefix_counterexamples.py` | 교정 전 반례 재현 스크립트 |
| `emit_synthetic_trial_artifact.py` | 합성 통합 시험 산출물 스크립트 |
| `capture_r1_preservation_snapshot.py` / `compare_r1_preservation.py` | 보존 스냅샷·대조 스크립트 |
| `preservation-before.json` / `preservation-after.json` / `preservation-comparison.json` | 보존 전후 스냅샷·대조 결과(598 엔트리) |
| `final-validation.json` | 최종 검증(전 파일 UTF-8·임시 잔존 0·보존 동일·시험 102/102·원본 20/20) |
| `finalize_r1_validation.py` | 최종 검증 스크립트 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외 27항목, 총 28파일), `sha256sum -c` 27/27 OK |

---

## 9. 절대 제약 준수 확인

| 제약 | 결과 |
|---|---|
| 기존 bridge-01 21파일 1바이트도 변경 금지 | 준수 — 전후 스냅샷·`SHA256SUMS` 20/20 OK |
| 보존 526 + 역사 51 + CB-FINAL v1.3.1 + R4 + EXEC-PRE R1 무변경 | 준수 — 598 엔트리 changed/missing/added 0/0/0 |
| D-03 프로젝트 완전 분리 | 준수 — 접근·혼합 없음 |
| `/workspace/dart` 수정·외부 GitHub push 금지 | 준수 |
| 실제 제품 663건(일부 포함) 실행 0 | 준수 — `real_product_execution_count=0` |
| 실제 HK 승인 레코드 발급 0 | 준수 — `approval_issued=false`, `approval_record_issued_by_bridge=false` |
| 실제 PRE-A 실측·L3 적용·원본 chmod 0 | 준수 — 각 카운터 0 |
| 네트워크/SSH/Actions/설치/외부 AI/추가 비용 $0 | 준수 — 표준 라이브러리만, 외부 접속 0 |
| 신규 산출물은 R1 폴더에만 | 준수 — 임시 루트 삭제·잔존 0 |

---

## 10. 남은 한계 — 다음 단계 (자동 승격 금지)

1. **실제 HK 승인 채널 진본성 검증 수단 미연결** — `UnconnectedAuthenticityPlugin`(fail-closed)이 기본이며 운영용 검증 수단은 HK가 지정·연결해야 한다. 현재 `production_ready=True` 검증자는 시험용 구조 픽스처뿐이다.
2. **`REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `approval_issued=false` 유지** — 실제 실행 진입(`run_real_execution_request`)은 하드 차단 상태다.
3. **실제 경로 승인 미완(`PENDING_HK`)** — EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 아직 승인 전이며 아무것도 생성되지 않았다. 이식 분류(`transplant_policy`): 실행 입력 50 반입 / 검증 입력 64 원위치 실측 / 보존 526 보존+재측정(PRE-A 387 의무 유지) / 산출 20 실행 시 생성. 114파일을 최종 이식 단위로 자동 확정하지 않는다.
4. **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한 산정** — 승인 리소스 한도에서 HK가 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용.
5. 실제 663건 실행·실제 PRE-A 실측·L3 실측·`ELR1-F07`/`TR-GATE` 0/5 는 별도 HK 승인·실행자·환경 확정 후에만 진행한다.
