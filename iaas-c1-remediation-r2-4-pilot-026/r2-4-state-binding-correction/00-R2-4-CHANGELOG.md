# 00 — IAAS C1 R2.4 상태결합·실패경로 제한적 정정 (C1R23-N01 ~ C1R23-N04)

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.4` (권고 처분 `RETURN_FOR_NARROW_STATE_BINDING_AND_BRANCH_PARITY_CORRECTION_R2_4` 대응) |
| 지적 범위 | Round 6 신규 4건 — **Critical 0 / High 2 / Medium 2** (`C1R23-N01~N04`) + 폐쇄형 반례 `R6-CE-01~08` + `R5-CE-01~10`·`R4-CE-01~12` 재평가 + R2.3·R2.2·R2.1 회귀 |
| 근거 회신 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-3-PILOT-025-R6/reply-raw.txt` · 2,391줄 / 112,058 B · sha256 `1cebbb59dfea10802aadd657e1e24be9d0796894d7bcbad0a54164f7255ad558` · Handover v14.17 · 기준 시각 2026-12-31 22:53:51 KST |
| 게시 기준(부모) | `Pilot-025` 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` (`rhk103/DART-`, `iaas-c1-remediation-r2-3-pilot-025/`) — **재게시하지 않음** |
| 논리 부모 | `Pilot-024` `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` (R2.2) / `Pilot-023` `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` (R2.1) / `Pilot-022` `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` (R2 원본) |
| R2 원본 | 78파일 — **읽기 전용, 무변경** (재해시 78/78 일치) |
| R2.1 산출물 | 31파일 — **읽기 전용, 무변경** (`SHA256SUMS` 29/29 OK) |
| R2.2 산출물 | 32파일 — **읽기 전용, 무변경** (`SHA256SUMS` 30/30 OK) |
| R2.3 산출물 | 30파일 — **읽기 전용, 무변경** (`SHA256SUMS` 28/28 OK, 자체 파일 수 30) |
| 보존 기준선 | 905엔트리 / 44,750,230 B — **재해시 905 OK · 변경/누락/추가 0/0/0** (`evidence/preservation-905-recheck.json`) |
| 문서 성격 | R2.4 설계 정정본 — 승인 기록 아님. 구현·실측·자격 발급·조직 변경·제품 실행 0 |
| 상태 | `approval_issued=false` · `real_execution_layer_ready=false` · `pre_a=NOT_RUN` · `hk_d7=NOT_ISSUED` · `real_product_663=NOT_RUN` · `execution=BLOCKED` · `d03_isolated=true` · `d03_mixed=false` · `iaas_only=true` |

> R2.4는 **R2 원본 78파일, R2.1 31파일, R2.2 32파일, R2.3 30파일을 변경하지 않는다.** R2.4의 JSON 패치 `PATCH-R2-4-01`은 R2.3 `PATCH-R2-3-01` 누적 적용 뷰를 베이스로 **누적 적용**된다. 대응 규범은 R2.4 계약 3종이 R2.3 계약의 해당 절을 대체(supersede)한다. 과거 검사기(R2.3/R2.2/R2.1)는 **격리된 임시 사본에서만** import/실행했고 부모 폴더에는 `__pycache__`를 포함해 어떤 파일도 생성·수정·삭제하지 않았다(`evidence/parent-cache-contact-and-output-path.json`).

---

## 1. Round 6 결과와 정정 집계

- Round 6(Handover v14.17) 판정: **FAIL — 상태 결합 및 실패 경로의 제한적 정정 필요**. 기존 지적 처분: C1R22-N01·N03·N04·N05 **CLOSED**, C1R22-N02 **PARTIAL**. R2.3-MR-01~04: ACCEPTED 2 / PARTIAL 2.
- 신규 4건: `C1R23-N01`(High) · `C1R23-N02`(High) · `C1R23-N03`(Medium) · `C1R23-N04`(Medium). 폐쇄형 반례 `R6-CE-01~08`. 자료 요청 `R2.4-MR-01~04`.
- 정정은 **기존 검사기의 상태 처리와 증거 기록 직접 수정**에만 집중했다(새 아키텍처 설계·별도 승인 체계·전체 과거 계약 재검토 없음). 폐쇄 매트릭스는 `01-FINDINGS-CLOSURE-MATRIX.json`.

| ID | 심각도 | 결함 (Round 6) | R2.4 정정 계약·패치 | 검증 |
|---|---|---|---|---|
| `C1R23-N01` | **High** | dispatch 자격식의 비동적 원소를 `bool()`로 변환해 문자열 `"false"`·숫자 1·객체 등이 참으로 승격. 소비 자격식 `first_entry_confirmed` 주입에도 `bool()` 존재 | `contracts/c1-r2-4-strict-eligibility-atom-contract.json` · `PATCH-R2-4-01` · `verify_r2_4_integrated.py` | `B-01~B-05`, `R6-CE-01·05` |
| `C1R23-N02` | **High** | 실패 경로 준비 함수 `consume_to_s07()`가 ES04·실효 권한·CONSUMPTION_ELIGIBLE 검증을 건너뛰고 CRR·소비·A1 생성. `dispatch_atom_false` 분기가 `blocked=true` 고정 | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `verify_r2_4_integrated.py` | `C-01~C-08`, `R6-CE-02·06` |
| `C1R23-N03` | **Medium** | HSA-P1 사전 소비 요청과 후속 CRR·CRO·소비·A1 직접 결합 부족. CP-02 입력·출력 상태 해시 null, C-03이 null 인접 비교 생략 | `contracts/c1-r2-4-common-transition-request-binding-contract.json` · `fixtures/fixture-connected-normal-path-r2-4.json` · `verify_r2_4_integrated.py` | `D-01~D-05`, `R6-CE-03·07` |
| `C1R23-N04` | **Medium** | Phase-1 소비 상태가 CRR·CRO·소비 레코드 3개 부재만으로 `NOT_CONSUMED` 반환(독립 A1·과거 시도 근거 무시) | `contracts/c1-r2-4-consumption-state-common-v1-contract.json` · `verify_r2_4_integrated.py` | `E-01~E-05`, `R6-CE-04·08` |

---

## 2. 정정 요점 (지적별 · 변경 파일 · 라인 · 근거)

### 2.1 C1R23-N01 (High) — 자격 원소 엄격 boolean 타입 검사 (Round 6 §5.5, §14.3, §17 R6-CE-01·05, §19.2)

- **변경 파일**: `contracts/c1-r2-4-strict-eligibility-atom-contract.json`(신규) · `patches/PATCH-R2-4-01.json`(신규) · `verify_r2_4_integrated.py` · `fixtures/fixture-r6-ce-inputs.json` · `evidence/r6-ce-01-08-state-evaluation.json`
- **검사기 라인** (`verify_r2_4_integrated.py`, 2,412줄):
  - **L223–233 `classify_atom_status()`** — `TRUE`(정확한 boolean true) / `FALSE`(정확한 boolean false) / `MISSING`(키 누락) / `UNKNOWN`(null) / `INVALID_TYPE`(문자열·숫자·배열·객체). `type(v) is not bool → INVALID_TYPE` 강제. `bool()`·truthiness·`is not None` 변환 없음.
  - **L246–310 `evaluate_dispatch_eligibility_r2_4()`** — 적용 뷰 `DISPATCH_ELIGIBLE.all_of` 17원소를 13개 상태 입력 원소 + 4개 동적 원소로 나눠 평가. 상태 입력 원소는 `classify_atom_status()`로만 분류하고 `TRUE` 이외(INVALID_TYPE·FALSE·UNKNOWN·MISSING)가 하나라도 있으면 `DISPATCH_ELIGIBLE=false`. 출력에 `INVALID_ATOM_TYPE`, `invalid_type_atoms`, `unknown_atoms`, `missing_atoms`, `false_atoms`, `atom_status`, `atom_values`를 추가한다. R2.3 L766의 `bool(state_atoms.get(a))` 경로를 제거했다.
  - **L312–401 `evaluate_consumption_eligibility_r2_4()`** — 소비 자격식 20원소에도 같은 엄격 규칙 적용. `credential_issued`는 정확한 boolean true만 인정. **`first_entry_confirmed` 주입은 `type(v) is bool`일 때만** 허용하고 문자열 `"false"` 등은 `INVALID_ATOM_TYPE`으로 소비 불허(R2.3 L699–700 `bool(state["first_entry_confirmed"])` 경로 제거). `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`는 ES04 5속성 검증 성공에서 계산한 정확한 boolean.
  - **L470–490 `install_r2_4_patch()`** — 격리 사본의 R2.3 검사기 모듈 계산 함수를 R2.4 구현으로 교체(R2.3 파일 자체는 무변경).
- **패치**: `PATCH-R2-4-01` — 베이스 R2.3 `PATCH-R2-3-01` 누적 적용 뷰(sha256 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` / 25,157 B)에 `/DISPATCH_ELIGIBLE/atom_type_rule_r2_4`, `/CONSUMPTION_ELIGIBLE/atom_type_rule_r2_4`, `/r2_4_binding_correction`를 추가. **원소 목록은 17/20 그대로**이며 이름 집합도 동일(J-04). 누적 적용 뷰 sha256 `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` / 26,595 B.
- **근거**: R6 §5.5 E "TRUE 이외의 상태가 하나라도 있으면 해당 자격식은 false여야 한다". FD-05(잘못된 종류 값→`bool()`) 금지를 자격 원소 전체로 확장.
- **검증**: `R6-CE-01`(정상 경로 CP-07 원소 `CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED="false"` → `INVALID_TYPE`·`DISPATCH_ELIGIBLE=false`·EOL 0·dispatch 0, R2.3 검사기는 같은 상태를 참으로 승격해 통과 — 음성 대조), `R6-CE-05`(숫자 1·`"UNKNOWN"`·객체·배열·null·false + 13개 상태 입력 원소 × 잘못된 자료형 4종 전수 거부, 소비 자격식 `first_entry_confirmed="false"`·원소 `1` 거부).

### 2.2 C1R23-N02 (High) — 정상·실패 경로 공통 CP-01~05 상태 전이 (Round 6 §5.6, §5.8, §19.3)

- **변경 파일**: `contracts/c1-r2-4-common-transition-request-binding-contract.json`(신규) · `verify_r2_4_integrated.py` · `evidence/connected-path-transition-log-r2-4.json` · `evidence/failure-branch-evaluation-r2-4.json`
- **검사기 라인**:
  - **L571–762 `run_connected_prefix_cp01_cp05()`** — 소비 상태(CRR·CRO·소비 레코드·A1)를 만드는 **유일한 공통 전이 함수**. CP-01 `S04_ENTRY` 최초성 → CP-02 `evaluate_consumption_eligibility_r2_4`(ES04·실효 권한·`CONSUMPTION_ELIGIBLE` 검증) → CP-03 합성 CRR → CP-04 합성 소비 확정 → CP-05 합성 A1 고정. CP-01·CP-02 실패 시 즉시 종료(부작용 0).
  - **L764–883 `run_connected_normal_path_r2_4()`** — 공통 접두 호출 후 CP-06~CP-10 진행. `all_pass`와 `full_normal_reachability`는 접두의 `cp02_evidence_complete`·요청 사슬 일치·10단계 전부 통과·합성 전이 각 1회·외부 부작용 0을 모두 만족할 때만 참.
  - **L885–954 `run_connected_failure_branch()`** — 실패 분기(`es04_fail_at_cp02`·`s08_normal`·`s08_run_identity_mismatch`·`s08_revalidation_fail`)도 **같은 공통 접두**를 호출하고 분기 이후만 다르다. `blocked`는 `DISPATCH_ELIGIBLE`·entry decision 계산값에서 파생하며 고정 `true`를 쓰지 않는다(R2.3 L1454–1466의 고정 `blocked: True` 제거).
  - **L956–1006 `run_connected_blocked_variant_r2_4()`** — R5-CE-06 호환 변형도 공통 접두를 거친다. 사전 소비 주입 시험은 `evaluation_mode="PRECONSUMED_FIXTURE_UNIT_TEST"`, 연결 실패 분기는 `CONNECTED_END_TO_END_FAILURE_PATH`로 표기.
  - **구 `consume_to_s07()` 함수 없음** — 검사기 소스에 실패 전용 소비 생성 함수가 없고 `approval_consumed` 증가 지점은 공통 접두 1곳뿐(C-08 정적 확인).
- **근거**: R6 §5.6 E "정상·실패 경로에서 별도의 소비 생성 함수를 유지하지 않는다. 하나의 공통 상태 전이 함수로 처리한다." §17 R6-CE-06 "공통 전이 및 선행 검증 동일, 분기 이후만 차이".
- **검증**: `R6-CE-02`(ES04-03 FAIL + S08 실패 변형 요청 → CP-02 종료, 합성 전이 5종 모두 0; R2.3 `consume_to_s07()`은 같은 입력에서 CRR·소비·A1 1/1/1 생성 — 음성 대조), `R6-CE-06`(세 분기 접두 CP-01~05 5단계 해시·판정 동일, 정상만 EOL·dispatch 1, 실패 분기는 소비 보존·차단), `R5-CE-06` 3변형 재평가 통과.

### 2.3 C1R23-N03 (Medium) — 소비 요청 신원 전파 사슬 · CP-02 상태 핀·판정 근거 (Round 6 §5.7, §5.8, §19.4)

- **변경 파일**: `contracts/c1-r2-4-common-transition-request-binding-contract.json`(공동) · `fixtures/fixture-connected-normal-path-r2-4.json`(신규) · `verify_r2_4_integrated.py` · `evidence/connected-path-transition-log-r2-4.json`
- **검사기 라인**:
  - **L515–534 `verify_request_identity_chain()`** — `consumption_request_chain`의 `HSA_P1_PRE_ASSIGNED = S05_CRR = S06_CRO_CONSUMPTION = S07_A1 = S08_REVALIDATION_TARGET` 동일성과 HSA-P1 값 일치를 확인.
  - **CP-03(L664–689)** — 합성 CRR 레코드(`s05_crr_record`)의 `consumption_request_id`를 fixture 복사가 아니라 **`state.hsa_record.pre_assigned_consumption_request_id`에서 생성**한다. **CP-04(L691–733)** — 소비 결합의 `consumption_request_id`가 CP-03 CRR 요청과 다르면 `REQUEST_IDENTITY_MISMATCH`로 그 단계에서 거부(소비 확정 0). **CP-05(L735–760)** — A1 `bound_consumption_request_id`가 CP-04 소비 결합 요청과 다르면 거부. **CP-06(L786–807)** — S08 상태의 `consumption_binding.consumption_request_id`까지 사슬 재확인.
  - **CP-02(L625–662)** — 입력 상태 핀(`input_state_sha256`, CP-01 출력과 동일)·판정 근거 핀(`decision_evidence_sha256`, `decision_evidence` 레코드의 canonical sha)·출력 상태 핀(`output_state_sha256`, `decision_trace["CP-02"]`를 기록한 상태, CP-03 입력과 동일)을 모두 비-null로 기록. `decision_evidence`는 `evaluation_type`·`input_state_sha256`·`credential_issued`·`first_entry_confirmed`·`es04_states`·`POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`·`CONSUMPTION_ELIGIBLE`·`reason_codes`를 포함.
  - **L536–558 `cp02_evidence_complete()`** — 세 핀 중 null/누락, 판정 근거 레코드 누락·핀 불일치, 직전 출력과의 미연결을 검사해 하나라도 있으면 `CONNECTION_EVIDENCE_INCOMPLETE`로 `all_pass=false`·`full_normal_reachability=false`.
- **근거**: R6 §5.7 D "HSA-P1 사전 지정 요청 = S05 CRR = S06 CRO·소비 = S07 A1 = S08 재검증 대상 요청", "CP-02는 입력 상태와 자격 판정 결과까지 포함한 출력 상태를 기록하거나 상태 불변을 명시하고 동일 핀과 별도 판정 근거 핀을 기록한다".
- **검증**: `R6-CE-03`(HSA-P1 `CRQ-001`·후속 소비 결합/A1 `CRQ-002` → CP-04 불일치 거부, 소비 0; R2.3 정상 경로는 같은 fixture를 10단계 통과 — 음성 대조), `R6-CE-07`(CP-02 입력 핀·출력 핀·판정 근거 각각 누락 3변형 → 연결 증거 불완전으로 정상 도달 PASS 금지; R2.3 게시 `connected-path-transition-log.json` CP-02 해시 null 결함 재현), `D-05`(HSA-P1만 `CRQ-009`로 바꾸면 CP-03 CRR이 `CRQ-009`로 생성되고 CP-04에서 불일치 — 독립 입력 맞춤이 아님을 입증).

### 2.4 C1R23-N04 (Medium) — Phase-1·Phase-2 공통 소비 상태 결정표 (Round 6 §10.2, §11, §19.5)

- **변경 파일**: `contracts/c1-r2-4-consumption-state-common-v1-contract.json`(신규) · `verify_r2_4_integrated.py` · `fixtures/fixture-r6-ce-inputs.json` · `evidence/r6-ce-01-08-state-evaluation.json`
- **검사기 라인**:
  - **L403–427 `compute_predicates_r2_4()`** — R2.3 술어 계산 유지 + `a1_evidence_state`(PRESENT / ABSENT_VERIFIED / UNKNOWN)와 `consumption_evidence_conflict`(공통 기록 3종 모두 ABSENT_VERIFIED ∧ A1 증거 PRESENT)를 Phase-1·Phase-2 모두 계산. 술어 `A1_EVIDENCE_STATE_PRESENT/UNKNOWN/ABSENT_VERIFIED`, `CONSUMPTION_EVIDENCE_CONFLICT` 추가.
  - **L429–458 `derive_consumption_state_r2_4()`** — Phase-1·Phase-2 **단일 공통 결정표(R2.4_COMMON_V1, 7행)**. `NOT_CONSUMED`는 `Phase-1 ∧ CRR·CRO·소비 레코드 모두 ABSENT_VERIFIED ∧ a1_evidence_state==ABSENT_VERIFIED ∧ PRIOR_ATTEMPT_EVIDENCE=false`일 때만 출력한다. (i) 독립 A1 증거 존재 → `CONSUMED_CONFIRMED_BY_ANCHOR` + `CONSUMPTION_EVIDENCE_CONFLICT`, (ii) A1 증거 확인 불가 → `UNKNOWN` + `A1_EVIDENCE_UNKNOWN` + `CONSUMPTION_EVIDENCE_CONFLICT`, (iii) 과거 시도 근거 충돌 → `UNKNOWN` + `PRIOR_ATTEMPT_EVIDENCE_CONFLICT` + `PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS`, (iv) Phase-2는 `NOT_CONSUMED` 계열 값 자체를 출력하지 않는다.
  - **L460–468 `evaluate_entry_state_r2_4()`** — R2.4 소비 상태 규칙 버전·`a1_evidence_state`·`consumption_evidence_conflict`를 결과에 기록. `approval_must_not_become_unconsumed=true`, 충돌 시 `reuse_state=REUSE_FORBIDDEN`, `auto_resume_state=DISABLED` 유지.
- **근거**: R6 §11.4 수정 요구 1~5 "Phase-1의 NOT_CONSUMED는 A1 증거 부재까지 확인된 경우로 제한, Phase-1과 Phase-2의 소비 상태 도출 규칙을 한 함수 또는 공통 판정표로 관리".
- **검증**: `R6-CE-04`(Phase-1 공통 기록 부재 + 독립 A1 앵커 → `CONSUMED_CONFIRMED_BY_ANCHOR` + `CONSUMPTION_EVIDENCE_CONFLICT` + BLOCKED + `REUSE_FORBIDDEN`; R2.3 `derive_consumption_state`는 같은 입력에서 `NOT_CONSUMED` — 음성 대조), `R6-CE-08`(과거 시도 근거 충돌 → `UNKNOWN` + `PRIOR_ATTEMPT_EVIDENCE_CONFLICT` + BLOCKED + 재사용 금지; R2.3은 `NOT_CONSUMED` — 음성 대조). 정상 최초 진입은 계속 `NOT_CONSUMED(FIRST_ENTRY_PROCEED)`(E-04 과차단 0). N04 의도된 의미 변경: `R4-CE-06`은 `UNKNOWN`(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)로 바뀌고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR` 유지(G-06).

---

## 3. 적용 순서와 적용 뷰

```text
1) PILOT-022 R2 원본 78파일 (c90dbcaf…) — 무변경 참조
2) PILOT-023 R2.1 PATCH-01~07 적용 뷰 31파일 (dd2727a0…) — 무변경 참조
3) PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 32파일 (9ac52453…) — 무변경 참조
4) PILOT-025 R2.3 PATCH-R2-3-01 누적 적용 뷰 30파일 (71a143a0…) — 무변경 참조
5) R2.4(Pilot-026): PATCH-R2-4-01을 4)의 PATCH-R2-3-01 누적 적용 뷰 사본 위에 누적 적용
6) 최종 유효 적용 뷰(dispatch 17원소·consumption 20원소 + 엄격 타입 규칙 표식) + R2.4 계약 3종
```

| R2.4 패치 | 베이스(R2.3 적용 뷰) | 대상 R2 원본 | R2.4 적용 뷰 sha256 | B |
|---|---|---|---|---:|
| `PATCH-R2-4-01` | `PATCH-R2-3-01` · `be89bf9ef9ce80f3…` | `c1-r2a-eligibility-separation-contract.json` | `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` | 26,595 |

- R2.1 적용 뷰 7종·R2.2 적용 뷰 3종·R2.3 적용 뷰는 재계산으로 무변경 일치 확인(`A-07`, `A-09`, `A-10`). R2.4 계약 3종의 `supersedes.*.sha256`은 실제 R2.3 계약 파일 해시와 일치(`H-04`).

---

## 4. R6-CE-01~08 및 회귀 결과 요약

| ID | 지적 | 시나리오 | R2.4 결과 | 결함 모델(음성 대조) |
|---|---|---|---|---|
| R6-CE-01 | C1R23-N01 | dispatch 원소 하나 `"false"` | `INVALID_TYPE`·`DISPATCH_ELIGIBLE=false`·EOL 0·dispatch 0 | R2.3은 bool 승격으로 참 |
| R6-CE-02 | C1R23-N02 | ES04-03 FAIL + S08 실패 변형 요청 | CP-02 종료, 전이 0/0/0/0/0 | R2.3 `consume_to_s07`은 CRR·소비·A1 1/1/1 |
| R6-CE-03 | C1R23-N03 | HSA-P1 `CRQ-001`, 후속 `CRQ-002` | CP-04 `REQUEST_IDENTITY_MISMATCH`, 소비 0 | R2.3은 10단계 정상 통과 |
| R6-CE-04 | C1R23-N04 | Phase-1 기록 부재 + 독립 A1 | `CONSUMED_CONFIRMED_BY_ANCHOR`·충돌 true·BLOCKED | R2.3은 `NOT_CONSUMED` |
| R6-CE-05 | C1R23-N01 | 숫자 1·`"UNKNOWN"`·객체·배열·null·false | 전부 거부(13원소×4종 전수) + 소비 자격식 `first_entry_confirmed="false"` 거부 | R2.3은 bool() 참 승격 |
| R6-CE-06 | C1R23-N02 | CP-01~05 후 S08 정상·신원 불일치·재검증 실패 | 접두 5단계 동일, 분기만 상이·소비 보존 | R2.3은 공통 접두 없음 |
| R6-CE-07 | C1R23-N03 | CP-02 핀·판정 근거 누락 3변형 | 연결 증거 불완전, 정상 도달 PASS 금지 | R2.3 CP-02 해시 null |
| R6-CE-08 | C1R23-N04 | 과거 시도 근거 충돌 + 기록 부재 | `UNKNOWN`·`PRIOR_ATTEMPT_EVIDENCE_CONFLICT`·BLOCKED | R2.3은 `NOT_CONSUMED` |

- `verification-run.log` 기준: **총 56검사 통과 56/56 · 음성 대조 4/4 · gate PASS**. R6-CE 8/8 일치·정상 모델 수락 8/8·결함 모델 거부 8/8.
- 회귀: R2.3 `73/73`(음성 대조 5/5, gate PASS) · R2.2 `53/53`(음성 대조 9/9) · R2.1 `48/48`(음성 대조 9/9) — 모두 임시 사본 재실행. R4-CE-01~12 `12/12`, R5-CE-01~10 `10/10`, 상태 진리표 `29/29`(S04 14 + S08 15).

---

## 5. 산출물 구성

| 경로 | 역할 |
|---|---|
| `00-R2-4-CHANGELOG.md` | 본 변경 정본 |
| `01-FINDINGS-CLOSURE-MATRIX.json` | `C1R23-N01~N04` 폐쇄 매트릭스(변경 파일·라인·검사·반례·음성 대조·잔여 한계) |
| `02-VALID-ARTIFACT-MAP.md` | 유효 검사기·계약·패치·입력·fixture 대응표(sha256 핀 포함), 재실행 방법 |
| `03-R6-COUNTEREXAMPLES-R2-4.md` | `R6-CE-01~08` 결과 표 + `R4-CE-01~12`·`R5-CE-01~10` R2.4 재평가 표 |
| `contracts/c1-r2-4-strict-eligibility-atom-contract.json` | N01 정본(엄격 boolean 5상태·금지 변환 6종·17원소 분류) |
| `contracts/c1-r2-4-common-transition-request-binding-contract.json` | N02·N03 정본(공통 CP-01~05·요청 신원 사슬·CP-02 핀·실패 분기·시험 유형) |
| `contracts/c1-r2-4-consumption-state-common-v1-contract.json` | N04 정본(공통 결정표 7행·NOT_CONSUMED 허용 조건·재사용 금지) |
| `contracts/c1-r2-4-contract-index.json` | R2.4 계약·패치·fixture 색인 |
| `patches/PATCH-R2-4-01.json` | R2.3 뷰 위 누적 패치(엄격 타입 규칙 표식 추가) |
| `fixtures/fixture-connected-normal-path-r2-4.json` | 요청 신원 사슬·CP-02 핀 기대값을 포함한 연결 정상 경로 fixture |
| `fixtures/fixture-r6-ce-inputs.json` | R6-CE-01~08 입력·변형·기대값 |
| `verify_r2_4_integrated.py` | 단일 통합 검사기(56검사) |
| `evidence/*` | R6-CE 평가·로그, R4/R5 재평가, 진리표, 연결/실패 분기 로그, 적용 뷰, 보존 재해시, R2.3/R2.2/R2.1 회귀, 부모 캐시 접촉·출력 경로 기록, 검증 결과·로그, 체크섬 확인 |
| `SHA256SUMS.txt` | R2.4 산출물 체크섬(`sha256sum -c` OK) |

---

## 6. 재현 방법과 주의점

- 기본 실행: `python3 verify_r2_4_integrated.py` (기본 출력 `evidence/verification-result.json`).
- **독립 재현은 반드시 별도 출력 경로를 사용한다**: `python3 verify_r2_4_integrated.py --out /tmp/r24-result.json`. 기본 출력 경로로 재실행하면 기존 `evidence/verification-result.json`과 `SHA256SUMS.txt` 핀이 바뀔 수 있다(R2.3 §15.4와 동일 원칙).
- 검사기는 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본으로만 읽고 `sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`로 실행한다. R2.3 부모 캐시 접촉 이력(`R2.3-PARENT-CACHE-CONTACT-01`)은 소급 승인하지 않고 운영 이력으로만 보존하며, R2.4 실행 중 부모 경로 쓰기는 0이다.

---

## 7. 잔여 한계와 경계

- 이 정정은 **합성 상태 계산·정적 검사**이며 실제 조직·자격·VM·비용·제품 663건을 관측하거나 실행하지 않는다.
- `execution_plan_sha256=null`·`NOT_COMPUTED`, `PRE-A NOT_RUN`, `HK-D7 NOT_ISSUED`, `EXECUTION BLOCKED`, `REAL_REGRESSION_663_AUTHORIZED=false`, `approval_reuse_allowed=false`, `automatic_reconsume_allowed=false`, `automatic_resume_allowed=false` 유지.
- 보존 905엔트리는 중복 제거 고유 파일 수가 아닌 관리 엔트리 기준선이며, 최종 보존 동결 승인은 발급하지 않았다.
- 이전 CLOSED 항목(C1R22-N01·N03·N04·N05, BRIDGE-01-R8.1, READINESS-01, EL-R1 등)은 재개하지 않았고 직접 회귀만 유지했다.
- R2.4-MR-01~04 대응 자료는 `02-VALID-ARTIFACT-MAP.md`와 `contracts/c1-r2-4-contract-index.json`에 고정했다.
