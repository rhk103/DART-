# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R3 제한 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` (`R3-A~R3-D`, `RR-01~72`) |
| 기준 판정 | Astra `IAAS-READINESS-R2-PILOT-008` Round 3 본 판정 `FAIL — LIMITED REMEDIATION REQUIRED` (Handover v13.4, `iaas-interop/inbox/IAAS-READINESS-R2-PILOT-008-R3/reply-raw.txt`, 88,991B, sha256 `43428c06f4c1d7eba23d3c70d9df4d2050bb94f0955adc489832b8b879a0ad21`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r3/` |
| 상태 | **R3 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·R1 36·**R2 41파일** 전건 무수정(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` HEAD 무변경. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R3-A ~ R3-D)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R3-A | `RDR3-N01` High, `RDR3-N05` Med, `RDR2-N05` PARTIAL | 두 래퍼 `verify_final_evidence()` 통합 강화. **`results_dir` 필수화**(생략 `RESULTS_DIR_REQUIRED`, 부재 `RESULTS_DIR_MISSING`, 파일 `RESULTS_DIR_NOT_DIRECTORY`, 심볼릭 `RESULTS_DIR_SYMLINK_REJECTED`) + 승인 디렉터리 경계(E2E `manifest.paths.out_dir`, Mailbox `paths.results_file`/`trace_file` 부모 == `results_dir`). **필수 원시 파일 전건 실재·일반 파일(심볼릭 거부)** + **봉인 `manifest.outputs` 대비 현재 디스크 파일별 바이트 수·SHA-256 직접 재측정**(`REQUIRED_OUTPUT_BYTES_MISMATCH:*`/`REQUIRED_OUTPUT_SHA256_MISMATCH:*` — 동일 크기 내용 변경 검출). 잘린/비객체 manifest 파싱 예외를 `MANIFEST_UNREADABLE:<Type>`/`MANIFEST_NOT_OBJECT` 명시 거부로 변환. 종료코드 **정확 정수형 검사(`type(x) is int`, bool·float 제외)**. `record_type`·`record_role`(manifest `PROVISIONAL_COLLECTOR_MANIFEST`, receipt `FINAL_SEAL_RECEIPT`)·schema 및 top-level↔outcome `manifest_ok` 중복 성공 필드 일관성 직접 검증. manifest 기록 후 receipt 작성 전 출력 재측정(`FAIL_OUTPUT_CHANGED_AFTER_MANIFEST`). |
| R3-B | `RDR3-N02` High, `RDR3-N03` High, `RDR1-N06`/`N07` PARTIAL | E2E `validate_result_structure()` 가 `resources.parent_audit_*` 내부 `approved_output_unique_paths`·`deliverables_unique_paths`(문자열 목록), `unexpected_external_writes`·`external_writes`·`approved_output_writes`(객체 목록), 정수/bool 필드, `child_external_write_violations` 를 `set/sorted/list` 전에 검증(null·객체·혼합 자료형 → `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증). `main()` 의 감사 추출도 타입 안전 헬퍼로 차단. 원시 문서 `exit_code == 외부 관측 rc`, `exit_code == 요약/integrity 기대값`, `integrity.ok is True`, 원시 `integrity` == 독립 재계산 `integrity`(8필드 의미 동등성)을 `manifest_ok` 조건에 직접 결합. |
| R3-C | `RDR3-N04` High, `RDR2-N07` PARTIAL, `RDR1-N10` PARTIAL | `fixtures/synth_mailbox/` 합성 trace 를 실제 동결 Mailbox v0.13 trace 와 동등 구조로 보강(최상위 12키, 4단계 steps 객체 배열 17/15/14/6, `counterexamples.entries` 83건 = 실제 ID 목록·순서, summary 6필드). Z-04 detail 의 단계·반례 수는 생성 배열 길이에서 계산(고정값 제거). 수집기 `validate_trace_document()` + `check_trace_z04_consistency()` 가 최종 trace 파일 자체의 스키마·단계 구조·83건·summary 를 독립 검증하고 Z-04 상세 필드와 대조(`trace_schema_valid`·`trace_z04_detail_consistent_with_trace`). `product_contract_parity.py` 가 실제 동결 trace(읽기 전용) ↔ 합성 trace 구조·ID·counterexamples·summary 와 수집기 검증기를 대조. |
| R3-D | RR·교정 전 반례·후보·보존 검증 | **RR-01~72 72/72 PASS**(`rr-01-72-results.json`, `rr-traceability.json`), **교정 전 재현 5/5 → 교정 후 5/5**(`pre-fix-repro-r3.json`; R1 7건·R2 6건 byte 동일 별도 보존), `final-evidence-acceptance-negative-results.json`(RR-61~65·72), `real-execution-approval-candidate.r3.json` 재생성(래퍼 SHA·바이트 핀 결합, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5, 0건), `hash-verification-r3.json`(361/26/19/R1 36/R2 41 무변경), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. 신규 결함 RDR3-N01~N05 및 잔여 PARTIAL 해소표

| 결함 | 심각도 | 해소 위치 | 핵심 교정 | 검증 RR |
|---|---|---|---|---|
| RDR3-N01 | High / P0 | R3-A · 래퍼 2종 `0.4.0-r3`/`0.3.0-r3` | `verify_final_evidence()` — `results_dir` 필수·승인 경계·필수 원시 파일 실재(일반 파일)·바이트·SHA-256 현재 디스크 재측정·목록 허용/누락/conflict 검사 | RR-61, 62, 63, 64, 72 |
| RDR3-N02 | High / P1 | R3-B · E2E 래퍼 | `resources` 중첩 감사 배열/필드 자료형을 set/sorted/list 전에 검증 → 구조 오류에도 실패 매니페스트·원본 보존 경로 도달 | RR-66, 67 (+53~55 유지) |
| RDR3-N03 | High / P1 | R3-B · E2E 래퍼 | `doc_exit_code == rc`, `doc_exit_code == expected(integrity, summary)`, `doc_integrity_ok`, `doc_integrity == recomputed_integrity` 를 `manifest_ok` 조건에 결합 | RR-68, 69 (+13~20 유지) |
| RDR3-N04 | High / P1 | R3-C · Mailbox fixture·래퍼·parity | 실제 trace 구조(4단계 객체 배열 17/15/14/6 + 83 entries + summary)로 fixture 보강, 수집기 최종 trace 독립 검증·Z-04 상세 대조, 계약 83건 고정 | RR-70, 71 (+45~49 유지) |
| RDR3-N05 | Medium / P1 | R3-A · 래퍼 2종 | 잘린/비객체 manifest 예외 변환, 정확 정수 종료코드(`type(x) is int`), `record_type`/`record_role`·중복 성공 필드 일관성 검증 | RR-65, 61 |
| RDR2-N03 | High(PARTIAL) | R3-B | 중첩 감사 필드 자료형 공백 해소 | RR-66, 67 |
| RDR2-N05 | High(PARTIAL) | R3-A | 최종 수락 시 원시 파일 누락·변경 재검증 | RR-61~64, 72 |
| RDR2-N07 | High(PARTIAL) | R3-C | Mailbox trace 스키마 동등성 + 최종 trace 내용·Z-04 결합 | RR-70, 71, 49 (parity) |
| RDR1-N06 | PARTIAL | R3-B | E2E 원시 종료코드·integrity 자기모순 직접 결합 | RR-68, 69 |
| RDR1-N07 | PARTIAL | R3-B / R3-A | 중첩 자료형 + 최종 검증기 예외 처리 강화 | RR-65~67 |
| RDR1-N10 | PARTIAL | R3-C | 최종 trace 문서 실제 구조·내용 독립 대조 | RR-70, 71 |

*기존 CLOSED(RDR2-N01·N02·N04·N06, RDR1-N04·N05·OBS-07)는 그대로 유지된다(RR-45~60 그대로 PASS, 60/60 유지).*

## 3. 교정 전 실패 재현 (`pre-fix-repro-r3.json`, 5/5 → 5/5)

| ID | 결함 | 교정 전(R2 래퍼 0.3.0-r2 / 0.2.0-r2) | 교정 후(R3 래퍼 0.4.0-r3 / 0.3.0-r3) |
|---|---|---|---|
| PRE-R3-01 | RDR3-N01 | 정상 봉인 후 결과 JSON 삭제해도 E2E·Mailbox 모두 `verify_final_evidence(results_dir=...)` `accepted=true` (재현) | 양쪽 모두 `accepted=false`, `REQUIRED_OUTPUT_MISSING:<결과파일>`·`RESULTS_DIR_REQUIRED_FILES_MISSING` |
| PRE-R3-02 | RDR3-N01 | 동일 파일명·동일 크기(`"fixture": true`→`TRUE`) 내용 변경 후에도 양쪽 `accepted=true` (재현) | 양쪽 모두 `accepted=false`, `REQUIRED_OUTPUT_SHA256_MISMATCH:<결과파일>`, `bytes_match=true`·`sha256_match=false` |
| PRE-R3-03 | RDR3-N02 | E2E `approved_output_unique_paths=null` → `set(None)` TypeError 로 중단, 실패 매니페스트 미기록 (재현) | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증 기록, `AUDIT_STRING_LIST_FIELD_NOT_LIST`, `re_execution_allowed=false`, `automatic_retry=false` |
| PRE-R3-04 | RDR3-N03 | E2E 원시 `exit_code=1` 또는 `integrity.ok=false` 모순인데 `manifest_ok=true`·rc 0 (재현, 2종) | 양쪽 모두 `manifest_ok=false`·rc≠0, `doc_exit_code_matches_original_rc`/`doc_integrity_ok_is_true`/`doc_integrity_matches_recomputed` 조건 false |
| PRE-R3-05 | RDR3-N04 | Mailbox Z-04 행 PASS 인데 최종 trace 단계 수 1개 부족 또는 summary/반례 수 82·false 모순 → `manifest_ok=true`·rc 0 (재현, 2종) | 양쪽 모두 `manifest_ok=false`·rc≠0, Z-04 행 PASS 유지하되 `trace_schema_valid=false`·`trace_z04_consistency_ok=false` |

기존 재현 자료 byte 동일 보존: R1 7건 `evidence/pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`), R2 6건 `evidence/pre-fix-repro-r2-preserved.json` (7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`).

## 4. RR-01~72 검증 결과 (`rr-01-72-results.json`)

- 집계: **총 72 / PASS 72 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만).
- RR-01~60 은 R2 시험을 그대로 유지(동일 시험 함수, R3 래퍼·fixture 로 재실행)하고 **RR-61~72 12개 묶음**을 신규 추가했다. 추적표 `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 입력 및 상황 | 필수 기대 결과 | 판정 |
|---|---|---|---|
| RR-61 | 정상 봉인 이후 필수 결과 파일 누락 (E2E `e2e-test-results.json`·Mailbox `mailbox-test-results.json`) | 최종 수락 거부 — `REQUIRED_OUTPUT_MISSING:*`, `RESULTS_DIR_REQUIRED_FILES_MISSING` | **PASS** |
| RR-62 | 정상 봉인 이후 trace/보조 출력 누락 (E2E `e2e-trace.json`+`e2e-fault-point-results.json`, Mailbox `mailbox-e2e-demo-trace.json`) | 최종 수락 거부 | **PASS** |
| RR-63 | 정상 봉인 이후 동일 파일명·같은 크기 내용 변경 (`"fixture": true`→`TRUE`) | SHA 불일치 거부 (`bytes_match=true`, `sha256_match=false`) | **PASS** |
| RR-64 | 결과 디렉터리 미제공·부재·다른 후보 디렉터리·파일 경로 | 최종 수락 거부 — `RESULTS_DIR_REQUIRED`/`RESULTS_DIR_MISSING`/`MANIFEST_OUTSIDE_RESULTS_DIR`+`RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR`/`RESULTS_DIR_NOT_DIRECTORY` | **PASS** |
| RR-65 | 잘린 manifest·비객체 manifest·`process_exit_code=false/0.0`·`outcome.final_exit_code=false`·record_type/record_role 불일치·중복 `manifest_ok` 불일치 (E2E·Mailbox 각 7사례) | 예외 없이 명시적 거부 및 오류 분류 | **PASS** |
| RR-66 | E2E `approved_output_unique_paths` = null / `[{}]` / `["ok",7]` / 문자열 4종 | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증·재실행 금지 | **PASS** |
| RR-67 | E2E `unexpected_external_writes` = 정수/null/객체, `child_external_write_violations` = 문자열 | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존 | **PASS** |
| RR-68 | E2E 외부 관측 rc=0, 원시 문서 `exit_code=1` | 수집 실패 (`doc_exit_code_matches_original_rc`·`doc_exit_code_consistent_with_summary_integrity` false) | **PASS** |
| RR-69 | E2E 재계산 integrity 정상, 원시 `integrity.ok=false` 또는 세부 필드 모순 | 수집 실패 (`doc_integrity_ok_is_true`/`doc_integrity_matches_recomputed` false) | **PASS** |
| RR-70 | Mailbox 실제 trace 구조 기반 합성 정상 자료 | 단계 17/15/14/6·summary·83건 결합 성공 (`trace_schema_valid`, `z04_trace_consistency_ok`) | **PASS** |
| RR-71 | Mailbox Z-04 행 PASS 이나 최종 trace 단계 수·summary 모순 2종 | 수집 실패 (Z-04 행 PASS 유지, trace 스키마·Z-04 일관성 false) | **PASS** |
| RR-72 | 정상 전체 증거 및 최종 수락 통합 양성 시험 | E2E 4파일·Mailbox 2파일 재측정 후 `verify_final_evidence` `accepted=true` (목록·바이트·SHA·중복 필드 일관) | **PASS** |

## 5. 최종 증거 수락 부정·양성 시험 (`final-evidence-acceptance-negative-results.json`)

- RR-61~65 + RR-72 관측 전건 수록(전건 `status=PASS`, `summary.all_pass=true`). 각 사례에 `accepted=true/false`, 거부 `reasons`, `results_dir`/`required_evidence_files`/`results_dir_missing_files`, 파일별 `recorded_bytes`·`recorded_sha256`·`measured_bytes`·`measured_sha256`·`measured_kind`·`bytes_match`·`sha256_match`, manifest/receipt 종료코드·타입을 포함.
- 모든 부정 사례는 **독립 실행한 정상 합성 시나리오**에서 그 시나리오의 봉인 직후에 변형을 가한 것(동결 제품·361/26/19/R1/R2 무변경). 양성 기준선(RR-72)은 E2E 4파일·Mailbox 2파일을 독립 재측정해 `manifest.outputs`·기록값·현재 디스크 SHA가 모두 일치함을 확인한 뒤 `accepted=true` 를 얻는다.

## 6. 실측·산출물 검증 수치

### 6.1 신규 래퍼 2종 (R3)

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | `0.4.0-r3` | 123,598 | `2fd29122a40d25eb6588b503318933cf0583bdb82a146aaa2e6c791294239252` |
| `mailbox_130_collector_wrapper.py` | `0.3.0-r3` | 131,959 | `8d3695a24b1051061782d226b86702ea34e315ae481c9aeb583d65bc5eeb4210` |

R2 래퍼(보존): E2E `0.3.0-r2` 101,483B `a2604f7b…` · Mailbox `0.2.0-r2` 102,505B `21852f2f…` — 무수정. `mailbox_130_expected_ids.json` 1,640B `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (R1·R2와 byte 동일).

### 6.2 실제 실행 승인 후보 R3 (`real-execution-approval-candidate.r3.json`)

- 76,145 bytes, sha256 `8c30749d5b1dd979c6ae9205b3f159eddbc82f4f45ad7652ed29a7a7568b8ed2`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.independent_execution=NOT_RUN`, `d03_isolated=true`
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·**`final_evidence_verifier_v3_contract_consistent=true`**
- `wrapper_pins` 가 R3 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.4.0-r3 123,598B, Mailbox 0.3.0-r3 131,959B)
- mailbox/e2e target `result_capture` 에 `final_evidence_verifier_contract` 추가(`verifier_version=r3`, `results_dir_required=true`, `required_raw_output_files`, `reverify_current_disk_bytes_and_sha256=true`, `exact_integer_exit_code_type=true`, R3 record_type/record_role, wrapper_version, Mailbox trace 계약 17/15/14/6·83, E2E 중첩 감사·원시 일관성 조건)
- `open_items_before_execution` 27개(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN dispatch 0), `approval_record_skeleton_not_issued.approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `supersedes`: `real-execution-approval-candidate.r2.json` (72,085B, `c7ef18f4…`), `r2_previous_artifact_dir_preserved` 기록 — R1·R2 원문 무수정 보존

### 6.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- 15,083 bytes, sha256 `fada8fe03d25f8a81c6e4619ed06e558b88346b8bedb318d7112f2a44752f31d`
- `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false` · `product_execution_count=0`
- Mailbox 동결 v0.13 결과: 130행·고유 130·18그룹, `Z-04` 1건·`SUITE-02` 1건, 래퍼 상세 검증·구조 대조 통과.
- Mailbox 동결 trace(`e2e-demo-trace.json`): `trace_parity.ok=true` — trace_version·최상위 12키·4단계 `{steps,result}`·step 키 5종·단계 수 17/15/14/6·counterexamples 키·entries 83건(실제 ID 목록·순서 동일)·공통 6키·summary 값 동일, `validate_trace_document(실제 trace)` ok, `check_trace_z04_consistency(실제 trace, 실제 Z-04 detail)` ok, 합성 trace 도 두 검증 통과. 동결 결과·trace 전후 sha·bytes 무변경.
- E2E 동결 v0.1.2 결과: 109행·고유 109·23그룹, `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건, 강화된 `validate_result_structure(실제 결과)` ok(중첩 감사 포함), 원시 exit_code 일관성 true, fixture ID 집합·순서·그룹 일치.

### 6.4 보존 대상 무변경 (`hash-verification-r3.json`, 실측 전후 진단)

| 세트 | 파일 | 바이트 | 실행 후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |
| 기존 READINESS-01-R1 36파일 | 36 | 760,757 | `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d` | True | 0/0/0 (SHA256SUMS 35/35 OK) |
| 기존 READINESS-01-R2 41파일 | 41 | 956,373 | `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef` | True | 0/0/0 (SHA256SUMS 40/40 OK) |

- `all_identical=true`. 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19·R1·R2 = 디렉터리 전체 열거(added 관측 포함) + R1/R2 는 `SHA256SUMS.txt` 전수 대조.
- `hash-verification-r3.json` 6,325B sha256 `b4d20151999c4862ec839456ddb19477a805f3d61a8c6afa9be9e022a2fe9c8a`.
- `/tmp` 항목 0 유지. `/workspace/.tmp/iaas_readiness_r3/` 작업 디렉터리는 완료 시 삭제(산출물 외 잔존 0).

### 6.5 합성 정상 실행 (`evidence/synthetic-validation-r3.json`)

| 항목 | E2E (실제 109 ID) | Mailbox (실제 130 ID) |
|---|---|---|
| `manifest_ok` / collector status / 원본 rc | True / PASS / 0 | True / PASS / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 핵심 상세 의미 | `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` ok | `Z-04`·`SUITE-02` ok, 역할 ID 각 1건 |
| 원시 문서 일관성 | doc exit 0==rc, integrity==재계산 ok | doc exit 0 |
| trace 구조 | — | 4단계 17/15/14/6, counterexamples 83, schema ok, Z-04 일관 ok |
| 최종 봉인 영수증 | `e2e-collector-final-receipt.json` (process_exit_code 0, final_consistent true) | `mailbox-collector-final-receipt.json` (process_exit_code 0, final_consistent true) |
| 최종 수락 검증 | `verify_final_evidence(..., results_dir=out_dir)` accepted True | 동일 |
| 기존 영역 관측 | 내용 스냅샷 범위 밖 → `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`, transient/L3 `UNCONFIRMED`, `full_untouched_certified=false` | 동일 |
| 동결 폴더·동결 trace 무변경 | True | True / 신규 trace 재독해·동결 trace 미사용 |

## 7. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r3/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R3-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.4.0-r3** (R3-A/B) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.3.0-r3** (R3-A/C) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(실제 동결 v0.13, R1·R2 와 byte 동일) |
| `e2e_109_collector_spec-r3.md` · `mailbox_130_collector_spec-r3.md` | 수집 래퍼 계약 R3 (R2 계약 + R3-A/B/C 절) |
| `ready-03-readonly-protection-r3.md` · `ready-04-dedicated-paths-r3.md` · `ready-06-readback-preservation-r3.md` · `ready-09-gate-phasing-r3.md` | READY 문서 R3 (R2 본문 + R3 부록) |
| `ready-01-10-matrix-r3.json` | READY-01~10 R3 상태 매트릭스(R2 + `r3_addendum`) |
| `real-execution-approval-candidate.r3.json` | R3 승인 후보 재생성(미발급·NOT_READY/BLOCKED·0/5) |
| `candidate_validator.py` | 승인 후보·게이트·역할 ID·최종 봉인·**R3 최종 증거 검증기 계약** 기계 검증기 |
| `build_candidate_r3.py` | R3 후보 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~72 실행기 → `rr-01-72-results.json`, `rr-traceability.json`, `final-evidence-acceptance-negative-results.json`, `evidence/*` |
| `run_pre_fix_repro.py` | R3 교정 전/후 재현기 → `pre-fix-repro-r3.json` (+ R1 7·R2 6 byte 보존) |
| `r3_harness.py` | 합성 시나리오·pin-set 하네스 |
| `product_contract_parity.py` · `product-contract-parity-results.json` | 실제품 결과·trace 읽기 전용 계약 동등성 대조(R3-C trace parity 포함) |
| `hash_verify_r3.py` · `hash-verification-r3.json` | 361/26/19 + R1 36/R2 41 전후 실측 SHA 대조·파일별 진단 |
| `fixtures/synth_e2e/` | E2E 실제 ID 109개 합성 fixture(+ R2 fault + R3-B fault 11종) |
| `fixtures/synth_mailbox/` | Mailbox 실제 ID 130개·18그룹 합성 fixture + **실제 trace 구조 4단계·83건 합성 trace**(+ R3-C fault 2종) |
| `final-evidence-acceptance-negative-results.json` | R3-A 최종 증거 수락 부정·양성 시험 관측(RR-61~65·72) |
| `rr-01-72-results.json` · `rr-traceability.json` | RR-01~72 결과·추적표 |
| `pre-fix-repro-r3.json` | 교정 전 실패 재현 5건(+ R1 7·R2 6 보존 메타) |
| `evidence/` | 정상 합성 매니페스트·최종 봉인 영수증 2종, 합성 pin-set 2종, `synthetic-validation-r3.json`, `hash-before-snapshot-r3.json`, `pre-fix-repro-r1-preserved.json`, `pre-fix-repro-r2-preserved.json` |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` 전건 OK) |

## 8. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** 모든 검증은 합성 fixture(동결 제품 코드 아님)와 정적 검증이다. 실제 Runtime 296·Adapter 128·Mailbox 130·E2E 109 결과는 `NOT_RUN`.
- **`ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED 유지.** R3 코드가 게이트를 승격하지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: `os_readonly_enforcement="UNCONFIRMED"` 유지. L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다. 실행 중 일시 쓰기도 `UNCONFIRMED`.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역은 승인 관측 범위 밖이라 내용 스냅샷 없이 UNCONFIRMED 유지(합성 승인 temp 영역에서만 내용 해시 대조, RR-56).
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 미관측(`NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY`). 19·R1·R2 만 디렉터리 전체 열거 범위.
- **Mailbox 합성 trace 는 구조 동등**이다 — 4단계 step action 이름·길이·counterexamples ID/구조·summary 는 실제 동결 trace 와 동일하되, 각 step 의 input/observed 값·entry detail 은 합성 fixture 값이다(실제 제품 동작 재현이 아님).
- **E2E fixture 상세값**은 실제 ID 행에 합성 값·상세를 붙인 구조/계약 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않는다.
- **교정 전 재현 5건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아니다.
- **후보·래퍼는 미승인 초안**이다: `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 실행·원장 소비·게시는 hk 별도 승인 사항이다.

## 9. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` 제한 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.
