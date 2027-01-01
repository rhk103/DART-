# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R4 최종 수락 하드닝 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` (`RDR4-N01·N02 + OBS-01`, `RR-01~76`) |
| 기준 판정 | Astra `IAAS-READINESS-R3-PILOT-009` Round 4 본 판정 `FAIL — FINAL ACCEPTANCE HARDENING REQUIRED` (Handover v13.5, `/workspace/iaas-interop/inbox/IAAS-READINESS-R3-PILOT-009-R4/reply-raw.txt`, 97,051B, sha256 `6656e04749c779d9242aa88b935a7124a45eac3525b90f0c589fc037966af592`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r4/` |
| 상태 | **R4 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·R1 36·R2 41·**R3 43파일** 전건 무수정(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` 미접촉. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R4-A ~ R4-D)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R4-A | `RDR4-N01` High / P0 | 두 래퍼 `verify_final_evidence()`: `results_dir` 의 `_evidence_file_kind()` 반환값이 **`"dir"` 이 아닌 모든 경우**(`error:<Type>`, `missing`, `symlink`, `regular`, `other`)에 `FAIL_RESULTS_DIR_INVALID` + 구체 사유(`error:<Type>` 는 `RESULTS_DIR_STATE_UNVERIFIABLE:<kind>`)를 기록하고 재측정 단계를 수행하지 않는다. `directory_state_verified`·`directory_boundary_verified`·`listing_verified`·`raw_remeasurement_completed`(bool)·`remeasured_output_names` 를 기록하고, `accepted=true` 는 `acceptance_conditions` 전부의 AND 로만 성립한다. |
| R4-B | `RDR4-N02` High / P0 | 고정 필수 원시 출력 집합 `REQUIRED_OUTPUT_NAMES`(E2E 4개 / Mailbox 2개)를 상수화하고 실제 검증 대상은 항상 이 고정 집합이다. `allowed_output_names` 는 기본값 `None` 이거나 고정 집합과 **정확히 일치**(문자열 `list`, 중복 0)할 때만 허용; 축소·초과·중복·오타·비목록 자료형은 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`(+`_DETAIL:*`)로 명시 거부한다. 실제 재측정 완료 집합이 고정 집합과 정확히 일치하는지 `accepted=true` 조건에 직접 결합했다. |
| R4-C | `RDR4-OBS-01` Medium / 권고 | `run_rr_tests.py`: 기대 RR ID 집합 `EXPECTED_RR_IDS`(RR-01~76, 76개)를 상수화. 시험 ID 유일성·등록==기대·결과==등록·추적표==결과·부정 시험 필수 6그룹(`RR-61~65·72`) 존재를 검사하는 `evaluate_suite_integrity()` 를 실행기 자체에 결합해 누락·중복·불일치 시 `rc != 0`. 제품 계약 동등성 생성 오류도 `PARITY_GENERATION_ERROR:<Type>`/`PARITY_RESULT_NOT_OK` 별도 실패 상태로 명시하고 `rc != 0` 조건에 포함. |
| R4-D | 교정 전 재현·회귀·후보·보존 | **`pre-fix-repro-r4.json` 2/2 재현 → 2/2 교정**(R3 래퍼 원본에서 RDR4-N01·N02 재현, R4 래퍼에서 동일 입력 명시 거부 — E2E·Mailbox 양쪽), **`rr-01-76-results.json` 76/76 PASS**(parity PASS, suite_integrity errors 0), `final-evidence-acceptance-negative-results.json`(R3 6그룹 유지 + RR-73~75 + 교정 전후 비교), `real-execution-approval-candidate.r4.json` 재생성(R3 후보 `8c30749d…` supersede), `hash-verification-r4.json`(361/26/19/R1 36/R2 41/R3 43 전건 무변경, `all_identical=true`), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. 신규 결함 RDR4-N01·N02·OBS-01 해소표

| 결함 | 심각도 | 해소 위치 | 핵심 교정 | 검증 RR |
|---|---|---|---|---|
| RDR4-N01 | High / P0 | R4-A · 래퍼 2종 `0.5.0-r4`/`0.4.0-r4` | `results_dir` 상태 단일 허용(`dir`), 그 외 전건 `FAIL_RESULTS_DIR_INVALID`; `raw_remeasurement_completed`·`remeasured_output_names` 를 `accepted=true` AND 조건에 직접 결합 | RR-73, RR-75, PRE-R4-01 |
| RDR4-N02 | High / P0 | R4-B · 래퍼 2종 | `REQUIRED_OUTPUT_NAMES` 고정(4/2), `allowed_output_names` 정확 일치만 허용·그 외 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`; 재측정 완료 집합 == 고정 집합을 `accepted=true` 조건에 직접 결합 | RR-74, RR-75, PRE-R4-02 |
| RDR4-OBS-01 | Medium / 권고 | R4-C · `run_rr_tests.py` | `EXPECTED_RR_IDS`(76) 상수, 등록·결과·추적표·필수 6그룹·동등성 상태 완전성 검사, 위반 시 실행기 `rc != 0` | RR-76 |

- R3 교정(R3-A~D, RR-01~72)과 선행 CLOSED 9건은 그대로 유지된다(RR-01~72 전건 PASS).
- `RDR3-N01`·`RDR2-N05` PARTIAL 의 원인(디렉터리 측정 오류 통과·호출자 목록에 의한 필수 집합 대체)이 R4-A/B 로 직접 종결된다.

## 3. 교정 전 실패 재현 (`pre-fix-repro-r4.json`, 2/2 → 2/2)

| ID | 결함 | 교정 전(R3 래퍼 0.4.0-r3 / 0.3.0-r3) | 교정 후(R4 래퍼 0.5.0-r4 / 0.4.0-r4) |
|---|---|---|---|
| PRE-R4-01 | RDR4-N01 | 정상 봉인 후 `results_dir` 의 `_evidence_file_kind()` 만 `error:PermissionError` 반환하도록 시험용 주입(파일 무변경) → **E2E·Mailbox 모두 `accepted=true`, `reasons=[]`** (재측정 전체 생략, 재현) | 양쪽 모두 `accepted=false`, `RESULTS_DIR_STATE_UNVERIFIABLE:error:PermissionError` + `FAIL_RESULTS_DIR_INVALID`, `directory_state_verified=false`, `raw_remeasurement_completed=false`, `remeasured_output_names=[]`, `results_dir_kind_is_dir=false` |
| PRE-R4-02 | RDR4-N02 | 필수 원시 파일 1개 삭제 + 축소된 `allowed_output_names`(필수 집합 − 1) 전달 → **E2E·Mailbox 모두 `accepted=true`, `reasons=[]`** (검증 범위·누락 탐지 기준 축소, 재현) | 양쪽 모두 `accepted=false`, `FAIL_ALLOWED_OUTPUT_SET_MISMATCH` + `REQUIRED_OUTPUT_MISSING:<삭제 파일>`, `required_raw_output_files` 는 고정 4/2 유지, `remeasured_output_names` E2E 3개/Mailbox 1개, `raw_remeasurement_completed=false` |

기존 재현 자료 byte 동일 보존 사본(R4 `evidence/`):
- R1 7건 `pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`)
- R2 6건 `pre-fix-repro-r2-preserved.json` (7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`)
- R3 5건 `pre-fix-repro-r3-preserved.json` (10,416B, sha256 `79bd1367dacc8d50…`)

## 4. RR-01~76 검증 결과 (`rr-01-76-results.json`)

- 집계: **총 76 / PASS 76 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만), `parity_status=PASS`, `suite_integrity.integrity_ok=true`(`integrity_errors=[]`).
- RR-01~72 는 R3 시험을 그대로 유지(동일 시험 함수, R4 래퍼·fixture 로 재실행)하고 **RR-73~76** 을 신규 추가했다. 추적표 `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 입력 및 상황 | 필수 기대 결과 | 판정 |
|---|---|---|---|
| RR-73 | `results_dir` 상태 측정 오류(`error:PermissionError` 주입)·심볼릭 링크·파일 경로, 원시 파일 1개 측정 실패 주입(E2E·Mailbox 양쪽) | 전건 `FAIL_RESULTS_DIR_INVALID` 명시 거부·`accepted=false`·`raw_remeasurement_completed=false`·재측정 완료 집합 누락 확인 | **PASS** |
| RR-74 | `allowed_output_names` 축소(3/1)·확장(5/3)·중복·오타·문자열·정수·dict·혼합 list, 필수 파일 삭제+축소 목록(E2E·Mailbox 양쪽) + 정확 일치 목록 양성 대조 | 불일치·비목록 전건 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH` 거부, `required_raw_output_files` 고정 4/2 유지, 삭제 파일 누락 `REQUIRED_OUTPUT_MISSING` 유지, 정확 일치 목록은 `accepted=true` | **PASS** |
| RR-75 | 정상 증거 양성 + 필수 파일 삭제·디렉터리 교체·추가 파일 부정(E2E·Mailbox 양쪽) | 양성 `accepted=true`, `raw_remeasurement_completed=true`, `remeasured_output_names` == E2E 4개/Mailbox 2개, `acceptance_conditions` 전부 true. 부정은 완료 집합 불일치/`listing_verified=false` 로 `accepted=false` | **PASS** |
| RR-76 | 등록·결과·추적표·필수 6그룹 누락·중복·불일치·동등성 생성 오류 시뮬레이션 + 실행기 CLI 서브프로세스 스펙 7종 | `EXPECTED_RR_IDS`(RR-01~76) 집합 일치·중복 0. CLI: valid `rc=0`, missing/duplicate/result mismatch/trace mismatch/group missing/parity error 전건 `rc=1` | **PASS** |

## 5. 최종 증거 수락 부정·양성 시험 (`final-evidence-acceptance-negative-results.json`)

- 수록 그룹: `RR-61, RR-62, RR-63, RR-64, RR-65, RR-72`(필수 6그룹, **전건 존재**) + `RR-73, RR-74, RR-75`(R4 신규) — `summary.all_pass=true`, `required_case_groups_present=true`.
- 각 사례에 `accepted`, `reasons`, `results_dir_kind`, `required_raw_output_files`, `allowed_output_set_verified`, `directory_state_verified`, `directory_boundary_verified`, `listing_verified`, `raw_remeasurement_completed`, `remeasured_output_names`, `acceptance_conditions`, 파일별 `recorded_bytes`·`recorded_sha256`·`measured_kind`·`measured_bytes`·`measured_sha256`·`bytes_match`·`sha256_match` 를 포함.
- `pre_fix_repro` 블록에 `pre-fix-repro-r4.json` 요약·항목별 관측(R3→R4 동일 반례 교정 전후 비교, E2E·Mailbox 양쪽)을 수록했다.
- 모든 부정 사례는 **독립 실행한 정상 합성 시나리오**에서 그 시나리오의 봉인 직후에 변형·주입을 가한 것(동결 제품·361/26/19/R1/R2/R3 무변경). 양성 기준선(RR-72·RR-75)은 E2E 4파일·Mailbox 2파일을 독립 재측정해 `manifest.outputs`·기록값·현재 디스크 SHA가 모두 일치함을 확인한 뒤 `accepted=true` 를 얻는다.

## 6. 실측·산출물 검증 수치

### 6.1 신규 래퍼 2종 (R4)

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | `0.5.0-r4` | 130,842 | `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` |
| `mailbox_130_collector_wrapper.py` | `0.4.0-r4` | 139,209 | `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` |

R3 래퍼(보존, 무수정): E2E `0.4.0-r3` 123,598B `2fd29122a40d25eb…` · Mailbox `0.3.0-r3` 131,959B `8d3695a24b105106…`. `mailbox_130_expected_ids.json` 1,640B `481368b0577c9910…` (R1·R2·R3와 byte 동일).

### 6.2 실제 실행 승인 후보 R4 (`real-execution-approval-candidate.r4.json`)

- 78,727 bytes, sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.independent_execution=NOT_RUN`, `d03_isolated=true`
- `supersedes`: `real-execution-approval-candidate.r3.json` (76,145B, `8c30749d5b1dd979…`) — R1/R2/R3 원문 무수정 보존 기록
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·**`final_evidence_verifier_v4_contract_consistent=true`**
- `wrapper_pins` 가 R4 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.5.0-r4 130,842B, Mailbox 0.4.0-r4 139,209B)
- mailbox/e2e target `final_evidence_verifier_contract`: `verifier_version="r4"`, `fixed_required_output_set=true`, `required_raw_output_count` 2/4, `allowed_output_names_cannot_shrink_or_replace=true`, `results_dir_non_dir_kind_rejected=true`, `raw_remeasurement_completion_is_acceptance_condition=true`, R4 record_type/schema(`*_R4`, `r4.0`)

### 6.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- 15,083 bytes, sha256 `2501cfc783de3281fd5bff61b4a01740bb88288522aea1bf790b8d4026a517c3`, `ok=true` — R4 래퍼의 `validate_result_structure`·`validate_trace_document`·`check_trace_z04_consistency`·상세 의미 검증 함수를 실제 동결 제품 결과·trace(읽기 전용)에 적용해 통과 확인. 동결 제품 실행 0.

### 6.4 보존 해시 검증 (`hash-verification-r4.json`)

- 7,388 bytes, sha256 `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f`, `all_identical=true`
- 전 세트 전후 실측 `changed/missing/added = 0`
  - `361`: 361파일, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`
  - `26`: 26파일, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`
  - `19`: 19파일, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`
  - `r1_36`: 36파일 760,757B, aggregate `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d`, SHA256SUMS 35/35 OK
  - `r2_41`: 41파일 956,373B, aggregate `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef`, SHA256SUMS 40/40 OK
  - `r3_43`: 43파일 1,324,323B, aggregate `219882653efe78153efc0e31243f7a66695506d09d4c3d877854393fbecb6df0`, SHA256SUMS 42/42 OK

### 6.5 기타 산출물

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `pre-fix-repro-r4.json` | 11,871 | `8b2a8cc52e6a423f206c8a44436a54c187e050bbb0c5f56ab6a0e1e505fb9641` |
| `rr-01-76-results.json` | 344,883 | `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` |
| `rr-traceability.json` | 23,983 | `0fe52cdac53c52a6d5184c244e0ec7d1ece6acf749228d63778b09d3004b25d1` |
| `final-evidence-acceptance-negative-results.json` | 271,538 | `8fcdb2637aaed8088fbcdcdd88f3daa45b156477d5607f3be3936c30a5360485` |
| `hash-verification-r4.json` | 7,388 | `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f` |
| `real-execution-approval-candidate.r4.json` | 78,727 | `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` |

## 7. 게이트·승인 경계·금지 사항

- `approval_issued=false`, `NOT_READY / BLOCKED`, `ledger_consumable=false`.
- `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED 유지(자동 승격 없음).
- 실제 제품 663건 독립 실행 = `NOT_RUN` (Runtime 296 / Adapter 128 / Mailbox 130 / E2E 109).
- D-03 완전 분리, 운영 PostgreSQL·네트워크·추가 비용 $0, GitHub push 0.
- 실제 실행은 별도 hk 승인 레코드 발급 전 금지.

## 8. 다음 단계 (READINESS-01 Round 5 검토 자료 — RDR4-M01~M03 대응)

1. `RDR4-M01`: `e2e_109_collector_wrapper.py`, `mailbox_130_collector_wrapper.py`, `final-evidence-acceptance-negative-results.json` — 디렉터리 측정 오류·잘못된 필수 출력 목록·재측정 미완료에 대한 동일 합성 반례의 교정 전후 결과 수록.
2. `RDR4-M02`: `run_rr_tests.py`, `rr-01-76-results.json`, `rr-traceability.json`, `pre-fix-repro-r4.json` — RR-01~72 유지 + RR-73~76 및 실행기 집합 완전성 확인.
3. `RDR4-M03`: `real-execution-approval-candidate.r4.json`, `hash-verification-r4.json`, `SHA256SUMS.txt` — 새 핀·미발급 후보·기존 361/26/19/R1/R2/R3 분리 보존 확인.
4. 게시(GitHub push)와 ZIP 전달은 메인 에이전트가 별도 수행한다(이 작업에서 push 미수행).

## 9. 산출물 검증 한계

- 본 보고서의 모든 검증은 합성 fixture 와 정적 대조만 수행했다. 실제 동결 제품 실행·독립 재실행은 0건이며, RR 76/76 은 제출 기준 합성·정적 결과다.
- 보존 해시 검증은 361/26 = 기대 목록 파일 범위, 19 = 디렉터리 전체 열거, R1/R2/R3 = 디렉터리 전체 열거 + SHA256SUMS.txt 전수 대조 범위다.
- 임시 작업 디렉터리(`/workspace/.tmp/iaas_readiness_r4/`)는 완료 후 삭제했고 `__pycache__`/`.pyc` 는 남기지 않았다.
