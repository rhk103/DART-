# 00 — IAAS C1 R2.3 제한적 상태검증 정정 (C1R22-N01 ~ C1R22-N05)

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.3` (권고 처분 `RETURN_FOR_NARROW_STATE_SEMANTICS_CORRECTION_R2_3` 대응) |
| 지적 범위 | Round 5 신규 5건 — **Critical 0 / High 3 / Medium 2** (`C1R22-N01~N05`) + 직접 반례 `R5-CE-01~10` + `R4-CE-01~12` 재검증 |
| 근거 회신 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-2-PILOT-024-R5/reply-raw.txt` · 2,119줄 / 101,651 B · sha256 `fc76774a78245d65ecbdf14f3733cb548943f2852791fb7aafd244cb04cfea8c` · Handover v14.16 · 기준 시각 2026-12-31 22:01:55 KST |
| 게시 기준(부모) | `Pilot-024` 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` (`rhk103/DART-`, `iaas-c1-remediation-r2-2-pilot-024/`) — **재게시하지 않음** |
| 논리 부모 | `Pilot-023` `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` (R2.1) / 손자 부모 `Pilot-022` `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` (R2 원본) |
| R2 원본 | 78파일 — **읽기 전용, 무변경** (재해시 78/78 일치) |
| R2.1 산출물 | 31파일 — **읽기 전용, 무변경** (핀 31/31, `SHA256SUMS` 29/29 OK) |
| R2.2 산출물 | 32파일 — **읽기 전용, 무변경** (`SHA256SUMS` 30/30 OK, 파일 수 32) |
| 보존 기준선 | 905엔트리 / 44,750,230 B — **재해시 905 OK · 변경/누락/추가 0/0/0** (`evidence/preservation-905-recheck.json`) |
| 문서 성격 | R2.3 설계 정정본 — 승인 기록 아님. 구현·실측·자격 발급·조직 변경·제품 실행 0 |
| 상태 | `approval_issued=false` · `real_execution_layer_ready=false` · `pre_a=NOT_RUN` · `hk_d7=NOT_ISSUED` · `real_product_663=NOT_RUN` · `execution=BLOCKED` · `d03_isolated=true` · `d03_mixed=false` · `iaas_only=true` |

> R2.3은 **R2 원본 78파일, R2.1 31파일, R2.2 32파일을 변경하지 않는다.** R2.3의 JSON 패치 `PATCH-R2-3-01`은 R2.2 `PATCH-R2-2-02` 누적 적용 뷰를 베이스로 **누적 적용**된다. 대응 규범은 R2.3 계약 4종이 R2.2 계약의 해당 절을 대체(supersede)한다. 유효 검사기·입력·계약 대응은 `02-VALID-ARTIFACT-MAP.md`에 고정했다.

---

## 1. Round 5 결과와 정정 집계

- Round 5(Handover v14.16) 판정: **FAIL — 제한적 상태 검증 정정 필요**. 기존 지적: C1R21-N02·N03 CLOSED 유지, C1R21-N01·N04 PARTIAL 유지. R2.2-MR-01~04: ACCEPTED 1 / PARTIAL 3.
- 신규 5건: `C1R22-N01`(High) · `C1R22-N02`(High) · `C1R22-N03`(High) · `C1R22-N04`(Medium) · `C1R22-N05`(Medium). 권고 단위 `R2.3`, 자료 요청 `R2.3-MR-01~04`.
- 정정은 **기존 상태 평가기·검사 fixture의 의미 정합성**에만 집중했다(새 아키텍처 제안 아님). 폐쇄 매트릭스는 `01-FINDINGS-CLOSURE-MATRIX.json`.

| ID | 심각도 | 결함 (Round 5) | R2.3 정정 계약·패치 | 검증 |
|---|---|---|---|---|
| `C1R22-N01` | **High** | effects 누락을 빈 객체로, 필수 효과값 누락을 false로, recovery_status 누락을 NORMAL로 계산 → 미관측 부재 판정 가능 | `contracts/c1-r2-3-state-input-completeness-contract.json` · `verify_r2_3_integrated.py` | `B-01~B-08`, `R5-CE-01·02` |
| `C1R22-N02` | **High** | 미소비 Phase-2 입력(R4-CE-02)을 정상 EOL·dispatch 도달로 판정, Phase-2 소비 상태 오출력, 합성 전이↔실제 부작용 혼용 | `contracts/c1-r2-3-connected-synthetic-path-contract.json` · `PATCH-R2-3-01` · `fixtures/fixture-connected-normal-path.json` · `verify_r2_3_integrated.py` | `C-01~C-10`, `R5-CE-03·05·06` |
| `C1R22-N03` | **High** | PRE_FINAL 정상 fixture 순번(3≠4)·비허용 plan_state(RESULT_CAPTURED)·영수증 완전성·C-06의 overall 미확인 | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` · `fixtures/fixture-pre-final-acceptance-r2-3.json` · `verify_r2_3_integrated.py` | `D-01~D-09`, `R5-CE-07·08·09` |
| `C1R22-N04` | **Medium** | ES04 증거 존재를 내용 검증 성공과 동일시 | `contracts/c1-r2-3-es04-verification-state-contract.json` · `verify_r2_3_integrated.py` | `E-01~E-06`, `R5-CE-04` |
| `C1R22-N05` | **Medium** | 앵커 재열람에서 `ledger_instance_id` 결합 미검사 | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` · `fixtures/fixture-anchor-reobservation-r2-3.json` · `verify_r2_3_integrated.py` | `F-01~F-06`, `R5-CE-10` |

---

## 2. 정정 요점 (지적별 · 변경 파일 · 라인 · 근거)

### 2.1 C1R22-N01 (High) — 입력 스키마 선검증 + 효과 기록 3상태 (Round 5 §4.4, §17.2 R23-A, §17.3)

- **변경 파일**: `contracts/c1-r2-3-state-input-completeness-contract.json`(신규) · `verify_r2_3_integrated.py` · `evidence/r5-ce-inputs.json` · `evidence/r5-ce-01-10-state-evaluation.json` · `evidence/entry-state-truth-table-r2-3.json`
- **검사기 라인**:
  - `verify_r2_3_integrated.py` L197–318 `validate_state_input()` — 원자 술어 계산 전에 전체 입력 스키마를 검증한다. 필수 top-level 키(evaluation_point, current_run, context, common_repo, recovery_status, hsa_record, hsa_registry, anchors, effects), current_run `{run_id, run_attempt≥1}`, phase별 context 필수 키(S04: approval_record_id·execution_id·execution_plan_sha256 / S08: + ownership_epoch·bound_a1_ref), common_repo `{readable, refs}`, recovery_status 허용 값 `{NORMAL, RECOVERY_REQUIRED, ROLLBACK_SUSPECTED}`, hsa_registry·anchors 필수 키, 스냅샷 부재 플래그(boolean 강제)·`captured_at_utc`, effects 필수 키·boolean 강제.
  - L321–338 `classify_effects()` — **PRESENT**(true) / **ABSENT_VERIFIED**(false) / **UNKNOWN**(누락·null·문자열 등 그 외 전부).
  - L386–577 `compute_predicates_r2_3()` — `REQUIRED_STATE_INPUT_UNKNOWN = len(input_errors)>0`, `EFFECT_ABSENT = phase 필수 효과 전부 ABSENT_VERIFIED`, `EFFECT_ALL_CONFIRMED = Phase-1 4키 모두 PRESENT`, `FIRST_ENTRY_CONFIRMED`은 입력이 완전할 때만 참, `RECOVERY_STATUS_NOT_NORMAL`은 허용 값이며 NORMAL이 아닐 때만 참(누락을 NORMAL로 만들지 않음), `context.bound_a1_ref`는 S08 필수 문맥으로서 누락 시 미관측(비교 생략 금지).
  - 규칙: `DER-15_R2_3`(priority 5, condition `REQUIRED_STATE_INPUT_UNKNOWN`, state `STATE_INPUT_UNKNOWN`, decision `BLOCKED`) — 계약 `state_evaluation_rules`에 정의. 기존 14규칙과 함께 16규칙(priority 순)으로 평가된다.
- **금지 기본값 6종(계약 `forbidden_defaults`, 모두 allowed=false)**: FD-01 effects 누락→빈 객체, FD-02 효과 필드 누락→false, FD-03 recovery_status 누락→NORMAL, FD-04 bound_a1_ref 누락→비교 생략, FD-05 잘못된 종류 값→bool(), FD-06 스냅샷 부재 플래그 null→암묵 변환.
- **검증**: `R5-CE-01`(effects 객체 누락·crr 누락·문자열 타입·eol 누락 P2·dispatch null·cro 미관측 = 6 케이스) 전부 `STATE_INPUT_UNKNOWN` BLOCKED·first_entry_confirmed=false, `R5-CE-02`(recovery_status 누락/null/미허용 값, bound_a1_ref 누락 P2, execution_plan_sha256 누락, 스냅샷 플래그 null, run_attempt 누락 = 7 케이스) 전부 BLOCKED. 같은 입력을 R2.2 검사기(`evaluate_entry_state`)로 평가하면 PROCEED로 남음을 음성 대조로 재현.

### 2.2 C1R22-N02 (High) — S04→S09 연결 합성 경로·소비 상태 보존·전이/부작용 분리 (Round 5 §7.2~7.4, §17.2 R23-B, §17.4)

- **변경 파일**: `contracts/c1-r2-3-connected-synthetic-path-contract.json`(신규) · `patches/PATCH-R2-3-01.json` · `fixtures/fixture-connected-normal-path.json` · `verify_r2_3_integrated.py` · `evidence/connected-path-transition-log.json` · `evidence/r4-ce-inputs-r2-3.json`
- **검사기 라인**:
  - L360–384 `_binding_match()` — `effects.consumption_binding {approval_record_id, execution_id, consumption_request_id, a1_anchor_seq, cro_record_sha256}`가 context·A1 앵커(`bound_consumption_request_id`·`bound_approval_record_id`)와 결합 일치하는지 검사.
  - L580–617 `derive_consumption_state()` — 증거에서만 소비 상태를 계산(decision과 독립). Phase-1: `NOT_CONSUMED`(qualifier FIRST_ENTRY_PROCEED/BLOCKED/PRIOR_ATTEMPT_EVIDENCE…), `CONSUMED_CONFIRMED`, `UNKNOWN`. **Phase-2는 `CONSUMED_CONFIRMED` / `CONSUMED_CONFIRMED_BY_ANCHOR` / `UNKNOWN`만 출력**(NOT_CONSUMED 계열 미출력). `approval_must_not_become_unconsumed=true`.
  - L783–824 `evaluate_dispatch_eligibility_r2_3()` — 적용 뷰 `DISPATCH_ELIGIBLE.all_of` 17원소(16개 + `CONSUMPTION_CONFIRMED_R2_3`)를 상태에서 평가. 누락 원소는 MISSING → false.
  - L1392–1513 `run_connected_normal_path()` — CP-01 `S04_ENTRY`(DER-08_R2_2) → CP-02 `S04_G1a/G1b`(ES04 상태 객체, CONSUMPTION_ELIGIBLE) → CP-03 합성 CRR → CP-04 합성 소비 확정(CRO·소비 레코드·consumption_binding) → CP-05 합성 A1 고정 → CP-06 `S08_ENTRY`(DER-09_R2_3, 소비 결합 확인) → CP-07 `S08_DISPATCH_ELIGIBILITY`(17원소) → CP-08 합성 EOL → CP-09 합성 후보 1 dispatch → CP-10 재진입 검사(DER-12_R2_2 BLOCKED_NO_REENTRY). 각 단계는 `input_state_sha256 == 직전 단계 output_state_sha256`(linked_from_previous=true)으로 연결을 기록.
  - L1516–1552 `run_connected_blocked_variant()` — R5-CE-06 변형(소비 확정 후 S08 실행 신원 불일치 / DISPATCH_ELIGIBLE 원소 실패 / EOL 소실 의심).
  - L1568–1877 `build_r4_ce_records()`의 R4-CE-02: 정정 양성(소비 확정 결합 포함, DER-09_R2_3)과 **R2.2 게시 입력을 음성 대조로 보존**(DER-16_R2_3 BLOCKED). R2.2 검사기는 같은 입력에서 `eol_creation_allowed=true`였음을 재현.
- **규칙**(`c1-r2-3-state-input-completeness-contract.json`): `DER-16_R2_3`(S08, priority 65): `FIRST_ENTRY_CONFIRMED ∧ EFFECT_ABSENT ∧ NOT_CONSUMPTION_BINDING_CONFIRMED → BLOCKED`(eol_creation_allowed=false). `DER-09_R2_3`(priority 70): `FIRST_ENTRY_CONFIRMED ∧ EFFECT_ABSENT ∧ CONSUMPTION_BINDING_CONFIRMED → PROCEED_FIRST_PHASE2`.
- **패치**: `PATCH-R2-3-01` — 베이스 R2.2 `PATCH-R2-2-02` 누적 적용 뷰(sha256 `567f317d8b3a1516…`, 23,167 B)에 `/DISPATCH_ELIGIBLE`(16→17원소), `/atoms`(`CONSUMPTION_CONFIRMED_R2_3` 추가, `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`·`PHASE2_FIRST_ENTRY_CONFIRMED` 정의 보강), `/r2_3_correction` 추가. 누적 적용 뷰 sha256 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` / 25,157 B.
- **검증**: `R5-CE-03`(A1 존재, CRO·소비 레코드 부재 → DER-16_R2_3 BLOCKED, DISPATCH_ELIGIBLE=false, false atoms=PHASE2_FIRST_ENTRY_CONFIRMED·CONSUMPTION_CONFIRMED_R2_3·CONSUMPTION_BINDING_MATCHES_ANCHOR), `R5-CE-05`(10단계 전부 통과, 합성 전이 crr·소비·a1·eol·dispatch 각 1, 실제 외부 부작용 전부 0), `R5-CE-06`(3변형 모두 소비 보존: CONSUMED_CONFIRMED / CONSUMED_CONFIRMED_BY_ANCHOR, auto_reconsume 0, auto_resume 0, eol·dispatch 0).

### 2.3 C1R22-N03 (High) — PRE_FINAL 순번·허용 plan_state·영수증 완전성·overall 전수 확인 (Round 5 §5.5, §17.2 R23-C, §17.5)

- **변경 파일**: `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json`(신규) · `fixtures/fixture-pre-final-acceptance-r2-3.json`(신규) · `verify_r2_3_integrated.py`
- **검사기 라인**:
  - L940–1020 `_pre_final_checks()` — `execution_state_snapshot` 필수 키(plan_state, candidates_verified, termination_mode, terminal_candidates), plan_state 허용 목록 `{COMPLETED, VERIFIED, BLOCKED, EXECUTION_UNCERTAIN}` 외 → `PRE_FINAL_PLAN_STATE_NOT_ALLOWED`; 종결 후보 order 집합(terminal_candidates)과 영수증 order 집합 비교: 누락 `PRE_FINAL_RECEIPTS_INCOMPLETE`, 중복 `PRE_FINAL_RECEIPT_DUPLICATE`, 범위 외 `PRE_FINAL_RECEIPT_OUT_OF_SCOPE`, 같은 order 다른 candidate_id `PRE_FINAL_RECEIPT_CANDIDATE_MISMATCH`, 영수증 필수 필드(order/candidate_id/receipt_sha256) 누락 `PRE_FINAL_RECEIPT_FIELD_MISSING`, 개수 불일치(completed_candidates·candidates_verified·len(terminal_candidates)·len(receipts)) `PRE_FINAL_SCOPE_INCONSISTENT`. 종결 범위는 `termination_mode`(ALL_COMPLETE는 1..completed, STOP_ON_FIRST_FAILURE는 snapshot.terminal_candidates 기준)로 비교.
  - L1023–1087 `validate_a2_payload_r2_3()` — PRE_FINAL은 R2.3 spec(`pre_final_acceptance_r2_3`) 적용, 나머지 사유는 R2.2 계약 유지 절 그대로.
  - L1090–1103 `fixture_seq_admissible()` / `anchor_fixture_gate()` — `anchor_seq == next_seq == len(existing_anchor_kinds)`; `overall = VALID iff seq_check==VALID ∧ payload_check==VALID`; **gate PASS iff seq_check·payload_check·overall 세 값 모두 VALID**(R2.2 C-06은 payload_check만 확인).
- **정정 fixture**(`fixtures/fixture-pre-final-acceptance-r2-3.json`): 기존 앵커 4개 개별 열거(A0_GENESIS, A1_CONSUMPTION_OWNERSHIP, A2_EXECUTION_PROGRESS:FIRST_DISPATCH_FIXED, A2_EXECUTION_PROGRESS:CANDIDATE_PROGRESS), next_seq=4, anchor_seq=4, plan_state=COMPLETED, candidates_verified=4, termination_mode=ALL_COMPLETE, terminal_candidates 1~4, 영수증 1~4. 양성 변형 3종(STOP_ON_FIRST_FAILURE/BLOCKED, VERIFIED, EXECUTION_UNCERTAIN). 결함 변형 8종.
- **음성 대조 보존**: R2.2 `fixtures/fixture-pre-final-acceptance.json` 원문(무변경) — R2.3 seq INVALID·overall INVALID·gate FAIL, R2.2 payload_check VALID(C-06 PASS 조건 충족) 재현.
- **검증**: `R5-CE-07`(기존 3개·next_seq 4 → seq INVALID·gate FAIL), `R5-CE-08`(RESULT_CAPTURED → PRE_FINAL_PLAN_STATE_NOT_ALLOWED), `R5-CE-09`(누락·중복·다른 후보·범위 외 거부 + 양성 통과).

### 2.4 C1R22-N04 (Medium) — ES04 존재와 내용 검증 성공 분리 (Round 5 §6.4, §17.2 R23-D)

- **변경 파일**: `contracts/c1-r2-3-es04-verification-state-contract.json`(신규) · `verify_r2_3_integrated.py` · `evidence/r4-ce-inputs-r2-3.json`
- **검사기 라인**:
  - L692–715 `_classify_es04()` — ES04 항목 `{present, readable, binding_matches, verdict(PASS|FAIL|UNKNOWN), fresh}` → `VERIFIED_PASS` / `ABSENT` / `PRESENT_VERIFICATION_FAILED` / `UNKNOWN`(+ present_state PRESENT/ABSENT/UNKNOWN 분리). R2.2 형식 불리언 맵은 '존재만 주장'으로 해석(verdict UNKNOWN).
  - L718–780 `evaluate_consumption_eligibility_r2_3()` — `effective_permission_evidence_produced = credential_issued ∧ 전부 present` / `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED = credential_issued ∧ 전부 VERIFIED_PASS`. 사유: `CREDENTIAL_NOT_ISSUED`, `S04_G1_EVIDENCE_INCOMPLETE`, `S04_G1_VERIFICATION_FAILED`, `S04_G1_VERIFICATION_UNKNOWN`, `OTHER_ATOM_FALSE`. 출력에 `es04_states`·`es04_present_states`·failed/unknown/absent ids.
- **검증**: `R5-CE-04`(ES04-03 FAIL → produced=true·verified=false·eligible=false), UNKNOWN/fresh/binding/readable 변형 4종, 전부 PASS 양성, 존재-only 구 양성은 음성 대조.

### 2.5 C1R22-N05 (Medium) — 재열람 (ledger_instance_id, anchor_seq) 복합 신원 (Round 5 §5.6, §17.2 R23-E)

- **변경 파일**: `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json`(공동) · `fixtures/fixture-anchor-reobservation-r2-3.json`(신규) · `verify_r2_3_integrated.py`
- **검사기 라인**: L1165–1221 `validate_anchor_observations_r2_3()` — 모든 발급·관측 행에 `ledger_instance_id` 필수(누락 `LEDGER_IDENTITY_MISSING`), 발급 목록 전체 단일 원장 강제(혼합 `LEDGER_INSTANCE_MIXED` → seq_check INVALID), `(ledger_instance_id, anchor_seq)` 복합키 색인·대조, 다른 원장 관측은 순번·payload·commit이 같아도 `CROSS_LEDGER_REOBSERVATION_REJECTED`(overall INVALID). 같은 원장 동일 payload·동일 commit은 `REOBSERVATION_OF_EXISTING_ANCHOR`(허용, 신규 발급 0). 기존 `ANCHOR_CONFLICT`·`ANCHOR_REISSUE_CONFLICT` 유지.
- **검증**: `R5-CE-10`(L2 관측 → 거부, R2.2는 허용했음 재현), 같은 원장 양성, R2.2 게시 fixture(ledger_instance_id 없음)는 음성 대조.

---

## 3. 적용 순서와 적용 뷰

```text
1) PILOT-022 R2 원본 78파일 (c90dbcaf…) — 무변경 참조
2) PILOT-023 R2.1 PATCH-01~07 적용 뷰 31파일 (dd2727a0…) — 무변경 참조
3) PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 32파일 (9ac52453…) — 무변경 참조
4) PILOT-025 R2.3: PATCH-R2-3-01을 3)의 PATCH-R2-2-02 누적 적용 뷰 사본 위에 누적 적용
5) 최종 유효 적용 뷰(eligibility view 17원소) + R2.3 계약 4종
```

| R2.3 패치 | 베이스(R2.2 적용 뷰) | 대상 R2 원본 | R2.3 적용 뷰 sha256 | B |
|---|---|---|---|---:|
| `PATCH-R2-3-01` | `PATCH-R2-2-02` · `567f317d8b3a1516…` | `c1-r2a-eligibility-separation-contract.json` | `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` | 25,157 |

- R2.2 적용 뷰 3종·R2.1 적용 뷰 7종은 재계산으로 무변경 일치 확인(`A-07`, `A-09`). R2.3 계약 4종의 `supersedes.r2_2_contract.sha256`은 실제 R2.2 계약 파일 해시와 일치(`H-04`).

---

## 4. 산출물 구성

| 경로 | 역할 |
|---|---|
| `00-R2-3-CHANGELOG.md` | 본 변경 정본 |
| `01-FINDINGS-CLOSURE-MATRIX.json` | `C1R22-N01~N05` 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계) |
| `02-VALID-ARTIFACT-MAP.md` | 유효 검사기·계약·입력·fixture 대응표(sha256 핀 포함), 재실행 방법 |
| `03-R5-COUNTEREXAMPLES-R2-3.md` | `R5-CE-01~10` 결과 표 + `R4-CE-01~12` 재검증 표 |
| `contracts/c1-r2-3-state-input-completeness-contract.json` | N01 정본(입력 스키마·3상태·DER-15_R2_3·DER-16_R2_3·DER-09_R2_3·금지 기본값) |
| `contracts/c1-r2-3-connected-synthetic-path-contract.json` | N02 정본(연결 경로 10단계·소비 상태 모델·17원소 DISPATCH_ELIGIBLE) |
| `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` | N03·N05 정본(PRE_FINAL 허용 상태·영수증 범위·복합 신원 재열람) |
| `contracts/c1-r2-3-es04-verification-state-contract.json` | N04 정본(ES04 5속성·존재≠검증) |
| `contracts/c1-r2-3-contract-index.json` | 계약·패치·fixture·입력 색인, R2.3-MR-01~04 매핑, 적용 순서 |
| `patches/PATCH-R2-3-01.json` | N02·N04 누적 패치(eligibility 뷰 17원소) |
| `fixtures/fixture-pre-final-acceptance-r2-3.json` | PRE_FINAL 정정 양성 + 양성 변형 3 + 결함 변형 8 |
| `fixtures/fixture-anchor-reobservation-r2-3.json` | 재열람 정정 양성 + 결함 변형 6 |
| `fixtures/fixture-connected-normal-path.json` | 연결 합성 경로 초기 상태·ES04 양성·소비 결합·A1 앵커·Phase-2 atoms |
| `verify_r2_3_integrated.py` | R2.3 통합 검사기(73검사, 음성 대조 5/5, R5-CE·R4-CE·진실표·회귀) |
| `run_r5_ce_state_evaluation.py` | `R5-CE-01~10` 단독 실행 스크립트 |
| `evidence/r5-ce-inputs.json` | `R5-CE-01~10` 입력 상태·케이스·기대 결과 |
| `evidence/r4-ce-inputs-r2-3.json` | `R4-CE` 재검증 입력(R4-CE-02 정정 양성·음성 대조, R4-CE-05 ES04 상태 객체 양성) |
| `evidence/r5-ce-01-10-state-evaluation.json` | `R5-CE-01~10` 상태 계산 결과(정상 모델 수락·결함 모델 거부·부작용·합성 전이) |
| `evidence/r4-ce-01-12-state-evaluation-r2-3.json` | `R4-CE-01~12` R2.3 재평가 결과 |
| `evidence/entry-state-truth-table-r2-3.json` | S04 14행 + S08 15행 = 29행 상태 진실표 |
| `evidence/connected-path-transition-log.json` | 연결 합성 경로 10단계 전이 로그(상태 sha·전이 횟수·외부 부작용 0) |
| `evidence/applied-views-r2-3.json` | R2.1·R2.2·R2.3 적용 뷰 해시 기록 |
| `evidence/verification-result.json` | 통합 검사기 실행 결과 |
| `evidence/verification-run.log` | 통합 검사기 실행 로그 |
| `evidence/r5-ce-run.log` | `R5-CE-01~10` 단독 실행 로그 |
| `evidence/r2-2-regression-run.json` | R2.2 검사기 임시 사본 재실행 결과(53/53) |
| `evidence/r2-1-regression-run.json` | R2.1 검사기 임시 사본 재실행 결과(48/48) |
| `evidence/preservation-905-recheck.json` | 보존 905엔트리/44,750,230B 재해시 결과(0/0/0) |
| `evidence/sha256sums-check.txt` | `sha256sum -c SHA256SUMS.txt` 결과(체크섬 대상 제외) |
| `SHA256SUMS.txt` | 자기 자신과 `evidence/sha256sums-check.txt`를 제외한 전 파일 체크섬 |

---

## 5. 검증 결과 요약

- **R2.3 통합 검사**: 총 **73검사 — 73 PASS / 0 FAIL**, 음성 대조 **5/5 검출**, **gate = PASS**(`evidence/verification-result.json`).
  - `A_INPUT_INTEGRITY` 10 — R2 원본 78·R2.1 31파일·R2.2 32파일 무변경, 적용 뷰 재계산(R2.1·R2.2·R2.3), 905엔트리/44,750,230 B 0/0/0, 경계 플래그, 민감정보 스캔 `PASS_0_HITS`, 색인 핀.
  - `B_N01_UNKNOWN_EVIDENCE` 8 — 입력 스키마·3상태·금지 기본값·DER-15_R2_3 최우선, `R5-CE-01`(6 케이스)·`R5-CE-02`(7 케이스), 명시적 부재 vs 미관측 분리, 최초성 확정 차단, FEP 결합 보존.
  - `C_N02_CONNECTED_PATH` 10 — `R5-CE-03`·`R5-CE-05`(10단계 연결·전이 5종 각 1·외부 0)·`R5-CE-06`(3변형 소비 보존), 연결 sha 일치, 재진입 차단, Phase-2 소비 상태 불변식(모든 S08 결과 NOT_CONSUMED* 없음), 17원소.
  - `D_N03_PREFINAL_RECEIPTS` 9 — 정정 양성 seq·payload·overall 전부 VALID·gate PASS, `R5-CE-07`(음성)·`R5-CE-08`·`R5-CE-09`(1 누락·중복·다른 후보·범위 외 + STOP_ON_FIRST_FAILURE 양성), 허용 plan_state 4종, fixture 전후 차이.
  - `E_N04_ES04_MODEL` 6 — `R5-CE-04`(ES04-03 FAIL), 속성 6변형, 양성, 존재-only 음성, 스키마 5속성, produced/verified 분리 출력.
  - `F_N05_LEDGER_BINDING` 6 — `R5-CE-10`(교차 원장 거부), 같은 원장 양성, 계약 복합 신원, R2.2 게시 fixture 음성, 충돌 조건 보존, 혼합 원장·중복 행.
  - `G_R4_RECHECK` 10 — `R4-CE-01~12` 12/12 일치·결함 모델 거부 12/12, R4-CE-02 정정 양성+음성 대조, R4-CE-05 정정, 진실표 29/29, 증거 파일 디스크 대조, 기록 필수 항목.
  - `H_REGRESSION` 6 — R2.2 재실행 53/53·음성 9/9, R2.1 재실행 48/48·음성 9/9, R2.1 CLOSED 불변(GO 3판정·S09 단일 dispatch·앵커 규칙·범위 그룹 핀), supersedes 핀, R2.1 계약 7종 핀, 경계 유지.
  - `I_MATRIX_DOC` 3 — 폐쇄 매트릭스 정합, 문서 존재·기재, 유효 산출물 대응표 핀.
  - `J_NEGATIVE_CONTROL` 5(음성 대조) — R2.2 검사기 결함 재현 10/10, R2.2 잘못된 양성 2종, R4-CE-02 R2.2 입력·R4-CE-05 존재-only 양성, R2.1 정상 진입 차단 재현, 규칙 변조 민감도.
- **도달 가능성(정의 변경)**: `NORMAL_PATH_REACHABLE` = **연결 합성 경로 10단계 완주**(S04→S05→S06→S07→S08→S09→후보 1 dispatch)이며 개별 최초성 결과의 논리곱이 아니다. `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_PATH_REACHABLE=true` · `R5_CE_ALL_PASS=true` · `R4_CE_ALL_PASS=true` → gate PASS.
- **R5-CE-01~10**: 정상 모델 수락 **10/10**, 결함 모델 거부 **10/10**, 일치 **10/10**. 합성 전이(경로 완주 시) crr·소비·a1·eol·dispatch 각 1회, 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개) 전건 0.
- **R4-CE-01~12**: 재검증 **12/12**(R4-CE-02 R2.2 게시 입력은 음성 대조로 이동, R4-CE-05 존재-only 양성도 음성 대조).
- **상태 진실표**: 29/29 (S04 14 + S08 15).
- **R2.2 회귀**: 임시 사본 재실행 53/53·음성 9/9·gate PASS. **R2.1 회귀**: 48/48·음성 9/9·gate PASS.
- **재실행 안내**: `verify_r2_3_integrated.py`를 기본 경로로 다시 실행하면 `evidence/verification-result.json`·`evidence/preservation-905-recheck.json`의 시각이 바뀌어 `SHA256SUMS`가 달라진다. 재검증 시에는 `--out /tmp/…`처럼 다른 출력 경로를 주거나, 재실행 후 `SHA256SUMS.txt`를 다시 생성하라. R2.1·R2.2 회귀는 임시 사본으로 실행하므로 원본을 건드리지 않는다.

---

## 6. 이전 판정 보존 · 잔여 한계 · 투명 고지

- **보존**: C1R21-N02·N03 CLOSED 유지(구조 변경 없음, G-01), C1R21-N01·N04 PARTIAL 유지(미관측 처리·통합 소비 상태 보강), C1R2-N02·N04·N06 CLOSED 유지(H-03). BRIDGE-01 R8.1·READINESS-01·EL-R1·C1D CLOSED 9건·C1R1 CLOSED 6건 재개 안 함.
- **폐쇄 주장 범위**: 폐쇄는 설계·계약·상태 계산 수준의 주장이며 Astra Round 6 독립 검토 전까지 최종 확정이 아니다. 실제 구현·조직 관측·자격 발급·PRE-A·제품 663건 실행은 0이다.
- **잔여 한계**: ① 조직 전체 동시 침해는 범위 밖. ② 연결·소비 결합·ES04 상태 입력은 합성 스키마이며 실제 원장·환경 레코드와의 매핑은 DG-4 구현 단계 과제. ③ 실제 공통 저장소·레지스트리 판독 스키마 강제, VM-2 환경 재검증·RV-30 실제 관측은 미수행. ④ 첫 재dispatch 보수적 차단 정책·`/workspace/c1/`·ownership_epoch 초기 1·후보 잔여 360초는 DG-1 HK 결정 사안 유지. ⑤ `execution_plan_sha256=null/NOT_COMPUTED` 유지.
- **역사적 경계 유지**: 905엔트리는 잠정 기준선이며 최종 동결 승인 아님. `original_write_prohibition_complied=false` 미변경. 비용 미관측값을 0으로 기록하지 않는다.
- **투명 고지(작업 중 일시적 접촉)**: R2.2 검사기를 import(읽기 전용 재현)하는 과정에서 Python 바이트코드 캐시(`__pycache__`)가 R2.2 폴더에 생겼음을 발견하고 즉시 제거해 R2.2 32파일·`SHA256SUMS` 30/30 원상태를 확인했다. R2.3 검사기는 `sys.dont_write_bytecode=True`로 같은 현상을 방지하며, `A-10`이 R2.2 폴더 파일 수(32)와 체크섬을 검사한다. R2.2 파일 내용은 변경되지 않았다.

---

## 7. 다음 단계 — `Pilot-025` 게시 참조 (게시는 본 패키지 작업 이후 별도 실행)

- 게시 폴더(권고): `iaas-c1-remediation-r2-3-pilot-025/` (`rhk103/DART-` `main`, 부모 커밋 = `Pilot-024` `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, 단일 비강제 fast-forward).
- **재게시 금지(미재게시 대상)**: ① R2 원본 78파일(`Pilot-022` `c90dbcaf…` 참조), ② R2.1 산출물 31파일(`Pilot-023` `dd2727a0…` 참조), ③ R2.2 산출물 32파일(`Pilot-024` `9ac52453…` 참조) — 게시물에는 R2.3 증분(본 폴더 전체)만 올린다.
- 게시 전 사전 안전 스캔 `PASS_0_HITS` 재확인, 게시 후 커밋 고정 raw URL 바이트·SHA-256 대조. R2.1 31파일 핀·R2.2 32파일 체크섬이 게시 전후 불변인지 확인.
- `00-CASE-MANIFEST.json`에는 `parent_iaas_commit=9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, `grandparent_reference_commit=dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `r2_78_files_republished=false`, `r2_1_31_files_republished=false`, `r2_2_32_files_republished=false`, `approval_issued=false`, `d03_isolated=true`, `d03_mixed=false`, `iaas_only=true`를 명시한다.
- 재실행으로 증거 파일 시각이 바뀌지 않도록 **게시 전에는 검사기를 기본 경로로 다시 실행하지 말 것**.
