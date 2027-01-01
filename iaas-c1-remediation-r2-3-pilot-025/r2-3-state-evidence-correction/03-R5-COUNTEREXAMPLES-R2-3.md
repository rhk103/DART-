# 03 — R5-CE-01~10 결과 표 · R4-CE-01~12 재검증 · 음성 대조 (R2.3)

근거: `evidence/r5-ce-01-10-state-evaluation.json`, `evidence/r4-ce-01-12-state-evaluation-r2-3.json`, `evidence/connected-path-transition-log.json`, `evidence/entry-state-truth-table-r2-3.json`. 모든 값은 `verify_r2_3_integrated.py`가 R2.3 계약·입력에서 계산한 결과다. 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개)은 전건 0이며, 합성 전이 횟수는 `synthetic_state_transitions`에 별도 기록한다.

## 1. R5-CE-01~10 (Round 5 §14 폐쇄 조건)

| ID | 지적 | 입력 | R2.3 계산 결과 | 결함 모델(R2.2 검사기 재현) | 판정 |
|---|---|---|---|---|---|
| R5-CE-01 | C1R22-N01 | effects 객체 미입력(주) + crr 누락·문자열 타입·eol 누락 P2·dispatch null·cro 미관측 = 6 케이스 | `DER-15_R2_3` · `STATE_INPUT_UNKNOWN` · BLOCKED · effect_state UNKNOWN · first_entry_confirmed=false | R2.2 `evaluate_entry_state`는 같은 입력을 `PROCEED_FIRST_CONSUMPTION`으로 판정 | 정상 수락 / 결함 거부 |
| R5-CE-02 | C1R22-N01 | recovery_status 누락(주)·null·미허용 값, context.bound_a1_ref 누락 P2, execution_plan_sha256 누락, 스냅샷 플래그 null, run_attempt 누락 = 7 케이스 | `DER-15_R2_3` · `STATE_INPUT_UNKNOWN` · BLOCKED (NORMAL 기본값·비교 생략 없음) | R2.2는 recovery_status 누락을 NORMAL로, bound_a1_ref 누락을 비교 생략으로 처리해 `PROCEED_FIRST_CONSUMPTION` | 정상 수락 / 결함 거부 |
| R5-CE-03 | C1R22-N02 | S08 정상 최초 입력이지만 crr·cro·소비 레코드=false, a1=true, eol·dispatch=false (consumption_binding 없음) | `DER-16_R2_3` · `PHASE2_FIRST_ENTRY_CONFIRMED_CONSUMPTION_UNBOUND` · BLOCKED · eol_creation_allowed=false · first_entry_confirmed=true · consumption_binding_confirmed=false · **DISPATCH_ELIGIBLE=false**(false atoms: PHASE2_FIRST_ENTRY_CONFIRMED, CONSUMPTION_CONFIRMED_R2_3, CONSUMPTION_BINDING_MATCHES_ANCHOR) · consumption_state=CONSUMED_CONFIRMED_BY_ANCHOR | R2.2 `DER-09_R2_2`는 `PROCEED_FIRST_PHASE2` · eol_creation_allowed=true | 정상 수락 / 결함 거부 |
| R5-CE-04 | C1R22-N04 | ES04-01~05 전부 present, ES04-03 verdict=FAIL (주) + UNKNOWN·fresh=false·binding_matches=false·readable=false 변형 + 전부 PASS 양성 + 존재-only 구 양성 | produced=true · **POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED=false** · CONSUMPTION_ELIGIBLE=false · `S04_G1_VERIFICATION_FAILED` (es04_states: ES04-03=PRESENT_VERIFICATION_FAILED, 나머지 VERIFIED_PASS) | R2.2는 존재 불리언 전부 true를 `CONSUMPTION_ELIGIBLE=true`로 판정 | 정상 수락 / 결함 거부 |
| R5-CE-05 | C1R22-N02 | `fixture-connected-normal-path.json` 연결 경로 10단계 | 10/10 단계 통과 · synthetic_state_transitions `{crr_created:1, approval_consumed:1, a1_fixed:1, eol_created:1, candidate1_dispatched:1}` · external_side_effects_actual 전부 0 · CP-10 재진입 DER-12_R2_2 BLOCKED_NO_REENTRY | 소비 확정 연결 생략(R2.2 CE-02 입력으로 S08 평가) → DER-16_R2_3에서 경로 단절(eol·dispatch 0) | 정상 수락 / 결함 거부 |
| R5-CE-06 | C1R22-N02 | (A) CP-05 후 S08 실행 신원 불일치(run_attempt 2≠1) / (B) S08 entry 후 환경 재검증 원소 false / (C) EOL 소실 의심(R4-CE-07 입력) | (A) DER-04_R2_2 BLOCKED · consumption_state=CONSUMED_CONFIRMED 보존 · 전이 crr1·소비1·a1 1·eol 0·dispatch 0 · auto_reconsume 0·auto_resume 0 / (B) DISPATCH_ELIGIBLE=false(false atom CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED) · 소비 보존 · eol·dispatch 0 / (C) DER-03_R2_2 BLOCKED · CONSUMED_CONFIRMED_BY_ANCHOR | R2.2는 CE-07에서 `consumption_state=NOT_CONSUMED_BLOCKED`(확정된 소비를 미소비로 표기) | 정상 수락 / 결함 거부 |
| R5-CE-07 | C1R22-N03 | R2.2 게시 PRE_FINAL fixture 원문(음성 대조): existing 3·next_seq 4·anchor_seq 4·RESULT_CAPTURED | seq_check=INVALID · payload_check=INVALID · overall=INVALID · **gate=FAIL** | R2.2 `fixture_seq_admissible`도 INVALID였으나 C-06 성공 조건은 payload_check만 확인해 PASS | 정상 수락 / 결함 거부 |
| R5-CE-08 | C1R22-N03 | 정정 PRE_FINAL 양성의 plan_state만 RESULT_CAPTURED로 변경 | seq_check=VALID · **payload_check=INVALID** · `PRE_FINAL_PLAN_STATE_NOT_ALLOWED` · overall=INVALID · gate=FAIL | R2.2 페이로드 검사는 plan_state 허용 목록을 보지 않아 VALID | 정상 수락 / 결함 거부 |
| R5-CE-09 | C1R22-N03 | 종결 후보 4개(1~4) 중 영수증 order 4 누락(주) · order 4 중복 · order 4 candidate_id=cand-99 · STOP_ON_FIRST_FAILURE 범위 1~2에 order 3 포함 · 양성(원형) | 누락 `PRE_FINAL_RECEIPTS_INCOMPLETE` · 중복 `PRE_FINAL_RECEIPT_DUPLICATE` · 다른 후보 `PRE_FINAL_RECEIPT_CANDIDATE_MISMATCH` · 범위 외 `PRE_FINAL_RECEIPT_OUT_OF_SCOPE` · 양성 overall=VALID/PASS 전부 INVALID·gate FAIL | R2.2는 비어 있지 않은 목록만 확인해 누락(3개)을 VALID로 통과 | 정상 수락 / 결함 거부 |
| R5-CE-10 | C1R22-N05 | 관측 ledger_instance_id=L2, anchor_seq=2, p2, c2 (발급은 L1) + 같은 원장 양성 | **CROSS_LEDGER_REOBSERVATION_REJECTED** · overall=INVALID · reobservation_allowed=false / 같은 원장 양성: REOBSERVATION_OF_EXISTING_ANCHOR · 신규 발급 0 | R2.2는 anchor_seq만 색인해 L2 관측을 REOBSERVATION_OF_EXISTING_ANCHOR(허용)로 판정 | 정상 수락 / 결함 거부 |

**집계**: 총 10건 · match 10/10 · 정상 모델 수락 10/10 · 결함 모델 거부 10/10 · all_pass=true (`evidence/r5-ce-01-10-state-evaluation.json`). 세부 케이스: R5-CE-01 6케이스, R5-CE-02 7케이스, R5-CE-04 7케이스, R5-CE-06 3케이스, R5-CE-09 5케이스, R5-CE-10 2케이스.

## 2. R4-CE-01~12 재검증 (R2.3 규칙)

| ID | R2.3 계산 결과 | 비고 |
|---|---|---|
| R4-CE-01 | FIRST_ENTRY_CONFIRMED · PROCEED_FIRST_CONSUMPTION (DER-08_R2_2) | 정상 최초 P1 유지 |
| R4-CE-02 | 정정 양성: PHASE2_FIRST_ENTRY_CONFIRMED · PROCEED_FIRST_PHASE2 (DER-09_R2_3) · eol_creation_allowed=true · CONSUMED_CONFIRMED / **R2.2 게시 입력은 음성 대조**: DER-16_R2_3 BLOCKED (R2.2 검사기는 PROCEED) | 정정 양성 + 음성 대조 |
| R4-CE-03 | A1 이전 RECOVERY_RESOLUTION A2: seq/payload/overall VALID · 결함(ANCHOR_PAYLOAD_CONTRADICTION·REQUIRED_FIELD_MISSING) 거부 | 불변 |
| R4-CE-04 | S09 직후 FIRST_DISPATCH_FIXED A2(영수증 0): VALID · 결함 거부 | 불변 |
| R4-CE-05 | ES04 미생산(전부 false): CONSUMPTION_ELIGIBLE=false(S04_G1_EVIDENCE_INCOMPLETE) · ES04 상태 객체 양성(전부 PASS): true · **구 존재-only 양성은 음성 대조**: false (R2.2 was true) | 정정 |
| R4-CE-06 | DER-01_R2_2 BLOCKED · consumption_state=NOT_CONSUMED(PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS) | 불변·상태 표기 정밀화 |
| R4-CE-07 | DER-03_R2_2 BLOCKED · consumption_state=CONSUMED_CONFIRMED_BY_ANCHOR (R2.2: NOT_CONSUMED_BLOCKED) | 소비 보존 정정 |
| R4-CE-08 | S04 DER-10_R2_2 / S08 DER-04_R2_2 BLOCKED | 불변 |
| R4-CE-09 | DER-13_R2_2 ENTRY_OR_EFFECT_UNCERTAIN BLOCKED (읽기 불능은 DER-06_R2_2) | 불변 |
| R4-CE-10 | S08 entry gate 적용 뷰 필수 원소 존재 · 원소 제거 변조 4종 FAIL | 불변 |
| R4-CE-11 | ledger-bound 정정 fixture 재열람 허용(신규 발급 0) · 교차 원장/충돌/누락/혼합/중복 거부 | 정정 |
| R4-CE-12 | R2.2 뷰 S04 순서 VALID · R2.1 뷰 역전 FAIL · 역전 변조 FAIL | 불변 |

**집계**: 12/12 match · 정상 수락 12/12 · 결함 모델 거부 12/12 · all_pass=true (`evidence/r4-ce-01-12-state-evaluation-r2-3.json`).

## 3. 상태 진실표 (R2.3 규칙)

`evidence/entry-state-truth-table-r2-3.json`: S04 14행 + S08 15행 = **29/29 일치**. 신규 행: S04 `13_EFFECT_STATE_UNKNOWN_CRR_MISSING`(DER-15_R2_3), `14_RECOVERY_STATUS_MISSING`(DER-15_R2_3), S08 `13_CONSUMPTION_UNBOUND_A1_ONLY`(DER-16_R2_3), `14_LEGACY_CE02_NO_CONSUMPTION_RECORDS`(DER-16_R2_3), `15_EFFECT_STATE_UNKNOWN_EOL_MISSING`(DER-15_R2_3), `01_FIRST_ENTRY_NORMAL_P2_CONSUMPTION_BOUND`(DER-09_R2_3).

## 4. 음성 대조(결함 재현) 집계 — J-01~J-05

| 검사 | 내용 | 결과 |
|---|---|---|
| J-01 | R5-CE-01~10 전건: R2.2 검사기(같은 입력)는 통과·허용으로 판정함을 실제 호출로 재현 | 10/10 |
| J-02 | R2.2 게시 잘못된 양성 2종(PRE_FINAL fixture·ledger 없는 재열람 fixture): R2.2 VALID / R2.3 INVALID | 검출 |
| J-03 | R4-CE-02 R2.2 입력·R4-CE-05 존재-only 양성: R2.2 통과 / R2.3 차단 | 검출 |
| J-04 | R2.1 DER-01/03 규칙은 정상 최초 S04·S08 진입을 BLOCKED(원 Critical 결함 재현) | 검출 |
| J-05 | 규칙 변조 민감도(DER-15_R2_3·DER-16_R2_3 decision 변조, DER-09_R2_3 결합 조건 제거 시 통과로 뒤집힘) + S08 원소 제거·S04 순서 역전 변형 검출 | 검출 |
