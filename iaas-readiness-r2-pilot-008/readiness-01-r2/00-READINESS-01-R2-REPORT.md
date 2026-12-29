# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R2 일괄 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` (`R2-A~R2-G`, `RR-01~60`) |
| 기준 판정 | Astra `IAAS-READINESS-R1-PILOT-007` Round 2 본 판정 `FAIL — REMEDIATION REQUIRED` (Handover v13.3, `iaas-interop/inbox/IAAS-READINESS-R1-PILOT-007-R2/reply-raw.txt`, sha256 `ba132f955d0e9602f73ced4112cad96e2659554a1c5acfc787a407dc296141af`, 95,104 bytes) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r2/` |
| 상태 | **R2 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·기존 READINESS-01-R1 36파일 **무수정**(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R2-A ~ R2-G)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R2-A | `RDR2-N01` Critical, `RDR1-N10` | `mailbox_130_collector_wrapper.py` **0.2.0-r2**: 필수 핵심 역할 ID 를 합성 전용 `MB-Z04`/`MB-SUITE-02` → **실제 동결 Mailbox v0.13 ID `Z-04`/`SUITE-02`** 로 교정. PRE 에서 래퍼 `REQUIRED_ROLE_IDS` ↔ 기대 ID 목록(`mailbox_130_expected_ids.json`) 정적 상호 대조 강제(각 1회 존재·합성 별칭 `MB-` 혼입 즉시 거부·별칭 자동 허용 금지). 불일치 시 `REQUIRED_ROLE_ID_CONTRACT_MISMATCH` exit 78, 제품 호출 전 거부·결과 디렉터리 쓰기 0 |
| R2-B | `RDR2-N07` High, `RDR1-N04`, `OBS-07` | `fixtures/synth_mailbox/` 를 실제 제품 ID 체계 **130개·18그룹**으로 전환(`MB-*` 제거), `fixtures/synth_e2e/` 도 동결 v0.1.2 실제 ID **109개·23그룹**으로 전환(`SYN-*` 제거). `product-contract-parity-results.json`: 동결 Mailbox v0.13·E2E v0.1.2 결과(읽기 전용)와 구조 대조 — 핵심 역할 ID 각 정확히 1건, ID 집합·순서·그룹 일치, 상세 의미 계약 일치, 원본 파일 전후 SHA 무변경 |
| R2-C | `RDR2-N02` High, `RDR1-N06` | E2E·Mailbox `SUITE-02` 행은 `status==PASS` 만으로 통과하지 않는다. Mailbox: `child_returncode==1`, `child_exit_code_field==1`, `child_totals.FAIL>=1`, `child_totals.PASS==0`, `child_fail_ids`(비어있지 않은 문자열 목록 + `SUITE-INNER-FORCED-FAIL`), `child_results_removed==true`, `child_results_bytes>=1`. Z-04: `trace_written_and_matches==true`, `summary.counterexamples_all_expected_match==true`, `counterexamples_total>=1`. E2E: `simulate_fail_exit_code==1`, `exit_code_nonzero==true`, `nested_summary.checks==110·pass==109·fail==1·exit_code==1·integrity_ok==true·simulated_fail_present==true`, `pass+fail==checks`, 자식 rc=1. 하나라도 모순이면 수집 실패(`core_detail_semantics_ok=false`) |
| R2-D | `RDR2-N03` High, `RDR1-N07` | 래퍼 2종: JSON 문법 검증과 구조 검증(`validate_result_structure`) 분리. `checks` 비배열·비문자열 ID·잘못된 `group`/`status`·`totals`/`groups`/`harness`/`artifact_readback`/`summary`/`integrity`/`exit_code` 자료형 오류를 예외 없이 기록하고 정상 집계·재계산 경로를 실행하지 않음. `FAIL_STRUCTURE_ERROR`(구조 오류)/`FAIL_EVIDENCE_INCOMPLETE`(파싱 실패)로 종료, 원본 결과 파일(bytes·sha256) 보존, 실패 매니페스트·영수증 기록, `re_execution_allowed=false`, `automatic_retry=false`. 매니페스트 작성 실패 시 상위 기록 계약(`MANIFEST_WRITE_FAILED` + 비-0) |
| R2-E | `RDR2-N04` Med, `RDR2-N05` High, `RDR1-N05` | (1) 기존 영역 관측을 `existence_unchanged` / `directory_entries_unchanged` / `content_snapshot_unchanged`(허용된 합성 temp 영역에서만 전 트리 SHA-256) / `content_snapshot_status` 로 분리하고, 현장 관측 불가 범위는 `transient_writes_status="UNCONFIRMED"`, `os_readonly_enforcement="UNCONFIRMED"`, `full_untouched_certified=false` 로 유지(과장 없음). 실제 이전 영역은 무단 스캔하지 않고 `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`·`null`. (2) 매니페스트는 `PROVISIONAL_COLLECTOR_MANIFEST`(잠정), 최종 판정은 최종 봉인 영수증 `*-collector-final-receipt.json`(`manifest.sha256`·`post_manifest_observation`·`final_decision`·`final_consistent`·`process_exit_code`·`acceptance_rule`)과 상위 `verify_final_evidence()` 계약(영수증·manifest sha·호출자 반환코드·디렉터리 허용 목록 일치, conflict 파일 부재)으로만 수락. 매니페스트 단독 성공 확정 불가. 영수증 후 추가 출력은 conflict 기록+비-0 |
| R2-F | `RDR2-N06` Med | `hash_verify.py` R2: 기대 목록(expected)·실행 전 실측(pre)·실행 후 실측(post) 분리. `changed`(전후 bytes·sha256 쌍), `missing`(실측 전 존재→후 부재), `added`(승인 관측 범위=디렉터리 전체 열거에서만), `unobserved_scope` 표기. 합성 복제 대상 함수(`snapshot_dir_tree`·`diagnose_maps`)로 RR-59/60 검증(실제 361/26/19 변조 0) |
| R2-G | RR-01~60·교정 전 반례·후보 | **RR-01~60 60/60 PASS**(`rr-01-60-results.json`, `rr-traceability.json`), 교정 전 실패 재현 **6/6**(`pre-fix-repro-r2.json`, 기존 R1 7건 재현은 byte 동일 별도 보존), `real-execution-approval-candidate.r2.json` 재생성(교정 래퍼 SHA·바이트 핀 결합, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5, 0건), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. RDR2-N01~N07 해소표

| 결함 | 심각도 | 해소 위치 | 교정 요약 | 검증 RR |
|---|---|---|---|---|
| RDR2-N01 | Critical | R2-A · R2-B · 래퍼 0.2.0-r2 | 필수 핵심 ID `Z-04`/`SUITE-02` 교정(합성 `MB-Z04`/`MB-SUITE-02` 제거), PRE 역할 ID 정적 상호 대조, 실제 ID 기반 합성 fixture | RR-45, 46, 47, 48, 49, 52, 33 |
| RDR2-N02 | High | R2-C · 래퍼 2종 | `SUITE-02`·`Z-04` 상세 필드 독립 의미 대조(상태 PASS 만으로 통과 불가) | RR-50, 51, 52, 09 |
| RDR2-N03 | High | R2-D · 래퍼 2종 | JSON 문법/구조 검증 분리, 구조 오류에도 실패 매니페스트·원본 보존·재실행 금지 | RR-53, 54, 55, 21, 44 |
| RDR2-N04 | Medium | R2-E · 래퍼 2종 | 기존 영역 관측 범위 분리(존재/항목/내용 스냅샷/UNCONFIRMED 명시) | RR-56 |
| RDR2-N05 | High | R2-E · 래퍼 2종 | 잠정 매니페스트 + 최종 봉인 영수증 + `verify_final_evidence()` 상위 불일치 거부 계약 | RR-57, 58, 27 |
| RDR2-N06 | Medium | R2-F · `hash_verify.py` | 전후 실측 비교 기반 파일별 changed/missing/added 진단·관측 범위 명시 | RR-59, 60 |
| RDR2-N07 | High | R2-B · `product_contract_parity.py` | 합성 fixture 실제품 ID 체계 전환 + 동결 결과(읽기 전용) 구조 대조(역할 ID 각 1건) | RR-45, 49, 13, 16 |

## 3. 교정 전 실패 재현 (`pre-fix-repro-r2.json`, 6/6)

| ID | 결함 | 내용 | 재현 방식(합성·정적 전용) | 재현 | R2 교정 |
|---|---|---|---|---|---|
| PRE-R2-01 | RDR2-N01 | R1 Mailbox 래퍼(0.1.0-r1)에 실제 130 ID 정상 결과를 넣으면 `collected=130·set_equal=true·all_pass=true` 인데도 `trace_z04_row_pass=false`·`nested_suite02_row_pass=false` → `manifest_ok=false`, rc 1(합성 ID 조건 충돌) | R1 래퍼 + R2 실제-ID fixture/기대 목록 | True | True (R2 래퍼 rc 0·manifest_ok true) |
| PRE-R2-02 | RDR2-N02 | E2E `SUITE-02` 행 `status=PASS`, `nested_summary.fail=0` 모순인데 R1 래퍼는 `nested_suite02_row_pass=true`·rc 0·`manifest_ok=true` 로 통과 | fixture fault `suite02_detail_fail0` | True | True (R2 `SUITE02_NESTED_FAIL_NOT_1` 검출) |
| PRE-R2-03 | RDR2-N03 | 유효 JSON 문서에서 `checks` 를 정수 123 으로 바꾸면 R1 래퍼가 `TypeError` 로 중단 → 실패 매니페스트 미기록(증거 보존 우회) | fixture fault `structure_checks_not_list` | True | True (R2 `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존) |
| PRE-R2-04 | RDR2-N05 | 매니페스트 파일 생성 직후 백그라운드 프로세스가 추가 출력을 쓰면 R1 래퍼는 rc 1 을 반환하면서도 저장 manifest 에 `manifest_ok=true`·`collector_validation_status="PASS"`·`final_exit_code=0` 을 남김(최종 봉인 receipt 없음) | fixture fault `extra_after_manifest` | True | True (R2 영수증 `process_exit_code=1`·`FAIL_EXTRA_OUTPUT_AFTER_MANIFEST`·`final_consistent=false`+conflict) |
| PRE-R2-05 | RDR2-N04 | 기존 영역 `evidence.txt` 를 같은 이름·같은 길이로 내용만 변경 → R1 래퍼는 디렉터리 항목 동일만으로 `untouched=true`(실제 내용 SHA 변경) | fixture fault `mutate_old_track`, 합성 old_track | True | True (R2 `content_snapshot_status="MISMATCH"`, `observed_scope_unchanged=false`) |
| PRE-R2-06 | RDR2-N06 | 합성 복제 대상에서 R1 `hash_verify` compare 실행: `identical=false`·aggregate 불일치인데 `changed=[]`·`changed_count=0`(기준선 목록끼리 비교) | R1 hash_verify 를 합성 경로로 제한 실행 | True | True (R2 `diagnose_maps` → `changed=[synthetic-target-file.txt]`+전후 SHA) |

기존 R1 교정 전 재현 7건은 byte 동일 사본으로 별도 보존: `evidence/pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` = R1 원본과 동일).

## 4. RR-01~60 검증 결과 (`rr-01-60-results.json`)

- 집계: **총 60 / PASS 60 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만).
- RR-01~44 는 R1 시험을 유지(실제 ID 체계 fixture 로 재실행). RR-43 에는 후보 `required_role_ids` 합성 ID 변형 검출·`final_seal_receipt_contract_declared` 검사를 추가했다.
- 추적표: `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 검증 내용 | 판정 |
|---|---|---|
| RR-01~12 | 재진입·사전 거부 (R1 유지, RR-12 기대 ID 변조는 실제 ID 기준) | 전건 PASS |
| RR-13~24 | 결과·증거 검증 (R1 유지, 실제 ID 체계) | 전건 PASS |
| RR-25~32 | 경계·Runtime·Adapter (R1 유지) | 전건 PASS |
| RR-33~36 | Mailbox 신규 trace·이전 경로·영역 보호 (R1 유지, 실제 ID) | 전건 PASS |
| RR-37~44 | 게이트·승인 후보 (RR-43 확장) | 전건 PASS |
| RR-45 | 실제 130 기대 ID 기반 합성 정상 결과 — Z-04/SUITE-02 인식·정상 수집. 동일 입력이 R1 수집기에서는 실패(RDR2-N01 반례) | **PASS** |
| RR-46 | 실제 기대 ID 계약에 `MB-Z04` 혼입 → 사전 계약 검증 실패(exit 78, 제품 호출 0) | **PASS** |
| RR-47 | 실제 기대 ID 계약에 `MB-SUITE-02` 혼입 → 사전 계약 검증 실패 | **PASS** |
| RR-48 | 래퍼 필수 역할 ID와 기대 목록 불일치(중복·부재) → 제품 호출 전 거부 + 후보 계약의 `MB-` 역할 ID 거부 | **PASS** |
| RR-49 | 실제 Mailbox 동결 결과 읽기 전용 구조 대조 — 역할 ID 각 정확히 1건, 상세 의미 계약·ID/그룹 일치, 원본 무변경 | **PASS** |
| RR-50 | E2E `SUITE-02` PASS·`nested fail=0` 모순 → 수집 실패(R1 래퍼는 통과하는 대비 기록) | **PASS** |
| RR-51 | E2E `simulated_fail_present=false`·PASS 모순 → 수집 실패 | **PASS** |
| RR-52 | Mailbox `SUITE-02` PASS 이나 child rc/FAIL/detail/fail_ids/removed 모순(4종) → 수집 실패 | **PASS** |
| RR-53 | `checks` 비배열 유효 JSON → 정상 실패 매니페스트·원본 보존·재실행 금지(E2E·Mailbox) | **PASS** |
| RR-54 | 비문자열 ID·잘못된 `group`/`status` 자료형 → 구조 오류 기록·자동 재실행 금지(4종) | **PASS** |
| RR-55 | `artifact_readback`/`harness.final_results_integrity` 자료형 오류 → 원본·실패 증거 보존 | **PASS** |
| RR-56 | 기존 영역 동일 파일명·내용 변경 합성 → 허용 범위 내용 해시 불일치 검출 + 범위 밖 UNCONFIRMED 정직 표기 | **PASS** |
| RR-57 | 매니페스트 작성 이후 추가 출력 → 잠정 PASS 매니페스트, 영수증 불일치·conflict·상위 수락 거부 | **PASS** |
| RR-58 | 성공 매니페스트와 비정상 반환코드 충돌·manifest 변조 → 최종 수락 거부·불일치 증거 | **PASS** |
| RR-59 | 합성 기준선 파일 내용만 변경 → `changed` 정확 표시(전후 bytes·SHA) | **PASS** |
| RR-60 | 합성 기준선 파일 누락·추가 → `missing`/`added` 정확 구분 | **PASS** |

## 5. 실측·산출물 검증 수치

### 5.1 신규 래퍼 2종

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | 0.3.0-r2 | 101,483 | `a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c` |
| `mailbox_130_collector_wrapper.py` | 0.2.0-r2 | 102,505 | `21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe` |

R1 래퍼(보존): E2E `ea6acbe093f0…d5d9f` 75,370B · Mailbox `5a025a645606…6d07` 68,820B — 무수정.

### 5.2 실제 실행 승인 후보 R2 (`real-execution-approval-candidate.r2.json`)

- 72,085 bytes, sha256 `c7ef18f4bf9de7f30dad092262ba0191fc8b3d8d95b7f223d808cb4f2035288e`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.real_execution_count=0`, `independent_execution=NOT_RUN`, `d03_isolated=true`
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`
- `wrapper_pins` 가 교정 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.3.0-r2·Mailbox 0.2.0-r2)
- mailbox/e2e target `result_capture` 에 `required_role_ids`(실제 동결 ID), `required_role_detail_semantics`, `final_receipt_file`, `final_acceptance_requires_receipt=true` 추가
- `open_items_before_execution` 27개(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN dispatch 0)
- `approval_record_skeleton_not_issued`: `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `supersedes`: `real-execution-approval-candidate.r1.json` (sha·bytes 기록, R1 후보 원문 무수정 보존)

### 5.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false`
- Mailbox 동결 v0.13: 130행·고유 130·18그룹, `Z-04` 1건·`SUITE-02` 1건. 래퍼 `check_z04_detail`·`check_suite02_detail` 를 실제 동결 행에 적용 → 둘 다 ok. 실제 SUITE-02 상세(child_returncode 1·child_exit_code_field 1·child_totals FAIL 1/PASS 0·child_fail_ids `["SUITE-INNER-FORCED-FAIL"]`·child_results_bytes 1,592·child_results_removed true)가 래퍼 상수 계약과 일치. fixture ID 집합·순서·그룹 = 실제 제품과 동일, 합성 `MB-` 역할 ID 0건. 동결 원본 전후 sha 무변경.
- E2E 동결 v0.1.2: 109행·고유 109·23그룹, `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건, 래퍼 `check_suite02_detail` 를 실제 동결 행에 적용 → ok. fixture ID 집합·순서·그룹 일치, `SYN-*` 0건. 동결 원본 전후 sha 무변경.

### 5.4 보존 대상 무변경 (`hash-verification-r2.json`, R2-F 실측 진단)

| 세트 | 파일 | 바이트 | 실행 후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |

- `all_identical=true`. 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19 = 디렉터리 전체 열거(added 관측 포함).
- **기존 READINESS-01-R1 36파일 무수정**: `sha256sum -c SHA256SUMS.txt` **35/35 OK** (SHA256SUMS.txt 자체 sha256 `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb`).
- `/tmp` 항목 0 유지. `/workspace/.tmp/iaas_readiness_r2/` 작업 디렉터리는 완료 시 삭제(산출물 외 잔존 0).

### 5.5 합성 정상 실행 (`evidence/synthetic-validation-r2.json`)

| 항목 | E2E (실제 109 ID) | Mailbox (실제 130 ID) |
|---|---|---|
| `manifest_ok` / collector status / 원본 rc | True / PASS / 0 | True / PASS / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 핵심 상세 의미 | `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` ok | `Z-04`·`SUITE-02` ok, 역할 ID 각 1건 |
| 중첩 재진입 자식 rc | [1] | [1] |
| 최종 봉인 영수증 | `e2e-collector-final-receipt.json` (process_exit_code 0, final_consistent true) | `mailbox-collector-final-receipt.json` (process_exit_code 0, final_consistent true) |
| 기존 영역 관측 | 내용 스냅샷 범위 밖 → `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`, transient/L3 `UNCONFIRMED`, `full_untouched_certified=false` | 동일 |
| 동결 폴더·동결 trace 무변경 | True | True / 신규 trace 재독해·동결 trace 미사용 |

## 6. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r2/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R2-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.3.0-r2** (R2-B/C/D/E) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.2.0-r2** (R2-A/C/D/E) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(실제 동결 v0.13, R1 과 byte 동일) |
| `e2e_109_collector_spec-r2.md` · `mailbox_130_collector_spec-r2.md` | 수집 래퍼 계약 R2 |
| `ready-03-readonly-protection-r2.md` · `ready-04-dedicated-paths-r2.md` · `ready-06-readback-preservation-r2.md` · `ready-09-gate-phasing-r2.md` | READY 문서 R2(R1 본문 + R2 부록) |
| `ready-01-10-matrix-r2.json` | READY-01~10 R2 상태 매트릭스(R1 + R2 부록) |
| `real-execution-approval-candidate.r2.json` | R2 승인 후보 재생성(미발급·NOT_READY/BLOCKED·0/5) |
| `candidate_validator.py` | 승인 후보·게이트·역할 ID 계약·최종 봉인 계약 기계 검증기 |
| `build_candidate_r2.py` | 승인 후보 R2 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~60 실행기 → `rr-01-60-results.json`, `rr-traceability.json`, `evidence/*` |
| `run_pre_fix_repro.py` | 교정 전 실패 재현기 → `pre-fix-repro-r2.json` (+ R1 7건 byte 보존) |
| `r2_harness.py` | 합성 시나리오·pin-set 하네스(실제품 ID 기대 목록) |
| `product_contract_parity.py` · `product-contract-parity-results.json` | 실제품 계약 동등성 읽기 전용 대조 |
| `hash_verify.py` · `hash-verification-r2.json` | 361/26/19 전후 실측 SHA 대조·파일별 changed/missing/added 진단 |
| `fixtures/synth_e2e/` | E2E 실제 ID 109개 합성 fixture(+ R2 fault 주입) |
| `fixtures/synth_mailbox/` | Mailbox 실제 ID 130개·18그룹 합성 fixture(+ R2 fault 주입) |
| `rr-01-60-results.json` · `rr-traceability.json` | RR-01~60 결과·추적표 |
| `pre-fix-repro-r2.json` | 교정 전 실패 재현 6건(+ R1 7건 보존 메타) |
| `evidence/` | 정상 합성 매니페스트·최종 봉인 영수증 2종, 합성 pin-set 2종, `synthetic-validation-r2.json`, `hash-before-snapshot.json`, `pre-fix-repro-r1-preserved.json` |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` 전건 OK) |

## 7. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** 모든 검증은 합성 fixture(동결 제품 코드 아님)와 정적 검증이다. 실제 Runtime 296·Adapter 128·Mailbox 130·E2E 109 결과는 `NOT_RUN`.
- **`ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED 유지.** R2 코드가 게이트를 승격하지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: `os_readonly_enforcement="UNCONFIRMED"` 유지. L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다. 실행 중 일시 쓰기(transient writes)는 관측 수단이 없어 `UNCONFIRMED` 로 표기한다.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역(`old_track_temp_root`)은 승인 관측 범위 밖이므로 내용 스냅샷을 수행하지 않고 UNCONFIRMED 로 둔다. 합성 시나리오의 승인 temp 영역에서만 내용 해시 대조로 내용 변경을 검출한다(RR-56). 이는 실제 이전 영역의 내용 변경을 입증했다는 뜻이 아니다.
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 는 미관측이다(`added_detection_scope="NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY"`). 19 집합만 디렉터리 전체 열거 범위다.
- **교정 전 재현 6건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아니다.
- **후보·래퍼는 미승인 초안**이다: `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 실행·원장 소비·게시는 hk 별도 승인 사항이다.
- **R2-B 의 E2E fixture 실제 ID 전환**은 합성 상세 값을 실제 ID 행에 붙인 구조 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않는다.

## 8. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.
