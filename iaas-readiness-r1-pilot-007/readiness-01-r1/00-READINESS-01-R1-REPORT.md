# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R1 일괄 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (R1-A~R1-G + RR-01~44) |
| 기준 판정 | Astra `IAAS-READINESS-PILOT-006` Round 1 본 판정 `FAIL — REMEDIATION REQUIRED` (Handover v13.0, `iaas-interop/inbox/IAAS-READINESS-PILOT-006-R1/reply-raw.txt`, sha256 `a98c97886885de4b49c5d4a823aa86e19da8d7320f652b0bada1d00f64a14149`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r1/` |
| 상태 | **R1 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`, `real_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 기존 READINESS-01 19파일·361파일·26파일·동결 제품 원본 **무변경**(전후 SHA 실측). `/workspace/dart` 무변경. GitHub 변경·네트워크·외부 계정·추가 비용($0)·미승인 chmod 0건. |

## 1. 한눈 요약 (R1-A ~ R1-G)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R1-A | `RDR1-N01`·`N02`·`N04` | `e2e_109_collector_wrapper.py` **0.2.0-r1**: 최상위/내부 재진입을 구조적 토큰 계약으로 분리(최상위 `--no-out`·`--simulate-fail` always 64, 내부는 정확 조합만 허용·1회용 소비), 프록시 판별/실행 분리·예외 fallback 0·자식 PID/종료 상태 기록, 합성 pin-set 으로 실제와 **동일 제어 로직** 통과(`--allow-unpinned-source-for-synthetic-validation` 제거) |
| R1-B | `RDR1-N03`·`N06`·`N07` | 원본 rc / 수집 검증 상태 / 최종 rc 3단 분리(rc==0 이어도 manifest_ok=false 면 비-0), `manifest_ok` 직접 조건에 행 스키마·readback·trace 해시 동일성·중첩 횟수·temp 정리·remap 1필드·승인 출력 정확 목록·truncated 반영, 기대 ID 핀 검증 PRE 이동·사후 변경 대조·관측 순서 원형 보존+차이 기록·불완전 증거 보존(재실행 금지) |
| R1-C | `RDR1-N05`·`OBS-01` | `config_dir`·`state_dir` 포함 **모든 쓰기 경로 완전 일치** 강제, 원장·control·타 후보 슬롯·이전 트랙 침범 금지, 기존 파일 덮어쓰기 금지(O_EXCL), 승인 출력 **정확 파일명 허용 목록** 재분류 + 예상 밖 출력 별도 위반, 정책 사본·로그·매니페스트 관측 포함. OBS-01: OS 강제(L3)와 L0+L1+L2 자동 동등 인정 안 함·`UNCONFIRMED` 유지·hk 위험 수용과 기술 PASS 엄격 분리 |
| R1-D | `RDR1-N08`·`N09` | Runtime 위치 인자 `…/iaas-runtime-build-v0284/candidate` 정정(env_verify.py·runtime_build.py 존재·SHA 정적 확인 결합). Adapter 원시 키 `checks[]`→**`results[]`**(128행), 최종 성공 계약(stdout `artifact_readback_ok=true`·results[] 128·artifact_bytes·integrity 재계산·stdout/디스크 불일치 0) 명시 |
| R1-E | `RDR1-N10` | `mailbox_130_collector_wrapper.py` **0.1.0-r1** 신규: TRACK_C 전용 슬롯 전환, DELIVERABLES 프록시로 Z-04 재독해 대상을 신규 trace 로 일치, T-05 정확 파일명 허용목록 재분류(raw 보존), SUITE-02 `--inner-force-fail` 중첩 자식 구조적 재진입(이전 경로 차단·fallback 0), 기존 영역 삭제 방지, `/tmp` 사전조건, 최종 readback·exit 5 보존, 130건+신규 trace 결합, 동결 trace 미사용·무변경, 예상 밖 출력 검출 |
| R1-F | `RDR1-N11`·`OBS-03~05` | `real-execution-approval-candidate.r1.json` 재생성: G1~G5 `phase_split` **15개 배열 실항목(공란 0)**, `blocks_dispatch`/`blocks_final_acceptance` 분리(순환 0), 템플릿 `approved_by=null`+`required_approver="HK"`, 래퍼 정규 식별자 2종·실제 SHA 결합, 후보별 확정 argv·결과 키 정본, 0/5·NOT_READY/BLOCKED·0건 유지 |
| R1-G | `RR-01~44`·`OBS-07` | `run_rr_tests.py` + 합성 fixture 소스 포함, **RR-01~44 전건 44/44 PASS**, 교정 전 실패 재현 **7/7**(`pre-fix-repro.json`), 361/26/19 전후 SHA 무변경(`all_identical=true`), `SHA256SUMS.txt` 자체 검증 |

## 2. RDR1-N01~11 해소표

| 결함 | 심각도 | 해소 위치 | 교정 요약 | 검증 RR |
|---|---|---|---|---|
| RDR1-N01 | HIGH/P0 | R1-A · `e2e_109_collector_wrapper.py` 0.2.0-r1 | 최상위/내부 재진입 구조적 분리(토큰+계약 레코드+ppid+정확 인수+1회용) | RR-03,04,05,06 |
| RDR1-N02 | HIGH/P0 | R1-A | 프록시 판별/실행 분리, 예외 fallback 0, EXECUTION_UNCERTAIN, 자식 PID·종료 상태 기록 | RR-07,08 |
| RDR1-N03 | HIGH/P0 | R1-B | 3단 종료 분리, manifest_ok=false → 원본 rc 0 이어도 최종 비-0 | RR-10,22,23 |
| RDR1-N04 | HIGH/P1 | R1-A | 합성 pin-set 으로 실제 제어 분기 동일 통과, 미핀 우회 옵션 제거 | RR-01,02,06 |
| RDR1-N05 | HIGH/P1 | R1-C · 래퍼 2종 | config/state 포함 완전 일치, 덮어쓰기 금지, 정확 파일명 허용목록, 예상 밖 출력 위반 | RR-24,25,26,27,28 |
| RDR1-N06 | HIGH/P1 | R1-B | manifest_ok 직접 조건 확장(행 스키마·readback·trace 해시·중첩·temp·remap·허용목록·truncated) | RR-13~20,22 |
| RDR1-N07 | MEDIUM/P1 | R1-B | 기대 ID 핀 PRE 검증·사후 변경 대조·순서 원형 보존·불완전 증거 보존·재실행 금지 | RR-11,12,16,21,44 |
| RDR1-N08 | HIGH/P0 | R1-D | Runtime 위치 인자 `/workspace/downloads/iaas-runtime-build-v0284/candidate` 정정 + 정적 확인 | RR-29,30,43 |
| RDR1-N09 | HIGH/P1 | R1-D | Adapter 원시 키 `results[]`(128행)·최종 성공 계약 명시 | RR-31,32,43 |
| RDR1-N10 | HIGH/P0 | R1-E · `mailbox_130_collector_wrapper.py` 0.1.0-r1 | TRACK_C 전용 슬롯·Z-04 신규 trace 일치·T-05 분류 보존·중첩 자식 재진입·영역 삭제 방지·/tmp·exit 5·130+신규 trace 결합·동결 trace 미사용 | RR-33,34,35,36 |
| RDR1-N11 | HIGH/P1 | R1-F | G1~G5 `phase_split` 15배열 실항목(공란 0), 순환 제거 기계 계약 | RR-37,38,39,43 |
| OBS-01 | — | R1-C · `ready-03-readonly-protection-r1.md` | OS 강제 미실측 `UNCONFIRMED` 유지, L0+L1+L2 defense-in-depth 명시, 자동 동등 인정 금지, hk 위험 수용≠기술 PASS | RR-40 |
| OBS-03 | — | R1-F | `blocks_dispatch` vs `blocks_final_acceptance` 분리(open items 28개), `post_items_blocking_dispatch=0` | RR-38 |
| OBS-04 | — | R1-F | 템플릿 `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false` | RR-41 |
| OBS-05 | — | R1-F | 래퍼 정규 ID 2종만 사용(초안 별칭 제거), 실제 파일 SHA·바이트 결합 | RR-42,43 |
| OBS-07 | — | R1-G | 합성 fixture 소스(`fixtures/`)·`run_rr_tests.py`·`pre-fix-repro.json` 재현 자료 포함 | 전체 |
| OBS-02/06/08 | — | 잔여(미확정) | 실제 작성자 통제·스냅샷 안정성/환경 측정 시점 표기/361 전체 세부 원문 검토는 이번 R1 범위 밖 — 아래 §7 참조 | — |

## 3. 교정 전 실패 재현 (`pre-fix-repro.json`, 7/7)

| 결함 | 내용 | 재현 방식 | 결과 |
|---|---|---|---|
| RDR1-N01 | 실제 모드에서 SUITE-02 중첩 자식을 스스로 차단 (rc 64 vs 요구 rc 1) | STATIC_CONDITION_REPRO | 재현 |
| RDR1-N02 | 중첩 프로세스 예외 시 원본 미치환 명령 자동 fallback | EXECUTABLE_CODE_REPRO (old draft _SubprocessProxy read-only import) | 재현 |
| RDR1-N03 | manifest_ok=false 와 원본 rc=0 동시 발생 시 래퍼가 0 반환 | STATIC_AST_AND_EXPRESSION_REPRO | 재현 |
| RDR1-N08 | Runtime 실행 위치 인자가 candidate 디렉터리가 아닌 루트 디렉터리 | STATIC_AND_IMPORT_PROBE (no product execution) | 재현 |
| RDR1-N09 | Adapter 원시 결과 배열 키가 checks[] 가 아니라 results[] | STATIC_JSON_CROSS_CHECK | 재현 |
| RDR1-N10 | Mailbox TRACK_C 단독 치환으로 Z-04 고정 trace 재독해·T-05 분류·중첩 자식 경계 해결 불가 | STATIC_SOURCE_CROSS_CHECK | 재현 |
| RDR1-N11 | G1~G5 기계 판독형 phase_split 15개 배열 전부 공란 | STATIC_JSON_COUNT | 재현 |

## 4. RR-01~44 검증 매트릭스 결과 (`rr-01-44-results.json`)

- 집계: **총 44 / PASS 44 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만)
- 추적표: `rr-traceability.json` (RR↔요구사항·결함·테스트 함수)

| RR | 검증 내용 | 기대 결과 | 판정 |
|---|---|---|---|
| RR-01 | 합성 전용 핀을 이용한 실제 정책 분기 | 합성 전용 fixture pin-set 으로 실제 핀 검사·금지 인수·경로 경계 분기를 동일 통과 | **PASS** |
| RR-02 | 정상 최상위 요청 | 허용된 합성 범위에서 최상위 정상 요청이 성공 | **PASS** |
| RR-03 | 최상위 --no-out | 최상위 요청의 --no-out 은 항상 차단 | **PASS** |
| RR-04 | 최상위 --simulate-fail | 최상위 요청의 --simulate-fail 은 항상 차단 | **PASS** |
| RR-05 | 정상 SUITE-02 내부 재진입 | 구조적 토큰 계약으로 내부 재진입이 허용되고 자식 종료코드 1 이 관측됨 | **PASS** |
| RR-06 | 잘못된 내부 재진입 인수 | 허용된 정확 조합이 아니면 내부 재진입 차단(구조적 계약) | **PASS** |
| RR-07 | 중첩 실행 시간 초과 | timeout 시 EXECUTION_UNCERTAIN 보존·원본 추가 실행 0 | **PASS** |
| RR-08 | 프로세스 생성 오류 | 재진입 명령 spawn 오류 시 원본 fallback 0 | **PASS** |
| RR-09 | 중첩 자식 잘못된 실패 수 | 자식이 잘못된 실패 수(fail=0) 보고 시 수집기 성공 불인정 | **PASS** |
| RR-10 | manifest_ok=false, 원본 rc=0 | 원본 종료코드 0 이어도 manifest_ok=false 이면 최종 실패 종료 | **PASS** |
| RR-11 | 기대 ID 파일 미존재 | 기대 ID 파일 미존재 시 실행 전 차단(exit 78, 쓰기 0) | **PASS** |
| RR-12 | 기대 ID 파일 핀 불일치 | 기대 ID 파일 핀 불일치 시 실행 전 차단(exit 78, 쓰기 0) | **PASS** |
| RR-13 | 109개 구조의 합성 ID 정상 수집 | 109개 합성 ID 전수 수집·집합/상태/상세 확인 | **PASS** |
| RR-14 | 개수 유지·중복 ID | 중복 ID(개수 유지) 차단 | **PASS** |
| RR-15 | 누락·예상 밖 ID | 누락 ID / 예상 밖 ID 차단 | **PASS** |
| RR-16 | 순서 차이 | 관측 순서 원형 보존 + 순서 차이 별도 기록(판정은 집합 기준) | **PASS** |
| RR-17 | detail 누락 | PASS 행 detail 누락 차단 | **PASS** |
| RR-18 | truncated=true | 행 truncated=true 차단 | **PASS** |
| RR-19 | 허위 readback 성공 표시 | artifact_readback.ok=true 허위 표시를 독립 재계산으로 검출 | **PASS** |
| RR-20 | 첫 trace 해시와 최종 trace 불일치 | trace 최초↔최종 해시 불일치 차단(test-results.json 과 구분) | **PASS** |
| RR-21 | 결과 JSON 마지막 부분 잘림 | 결과 JSON 잘림 시 불완전 증거·실패 매니페스트 보존(재실행 금지) | **PASS** |
| RR-22 | 보조 산출물 누락 | 보조 산출물 누락 시 실패 종료 | **PASS** |
| RR-23 | 동결 더미 파일 변경 | 동결 더미 파일 변경 시 실패 종료 | **PASS** |
| RR-24 | 승인 외 예상하지 않은 출력 | 승인 외 예상 밖 출력 파일 위반 검출 | **PASS** |
| RR-25 | 승인되지 않은 config 경로 | 승인되지 않은 config 경로는 쓰기 전 차단 | **PASS** |
| RR-26 | 승인되지 않은 state 경로 | 승인되지 않은 state 경로는 쓰기 전 차단 | **PASS** |
| RR-27 | 이미 존재하는 이전 결과 파일 | 기존 결과 파일 덮어쓰기 금지 | **PASS** |
| RR-28 | 서로 다른 후보 슬롯 침범 | 타 후보 슬롯 침범 차단 | **PASS** |
| RR-29 | Runtime 루트 잘못 지정 | Runtime 루트(=/candidate 누락) 지정 시 정적 계약 검증 실패 | **PASS** |
| RR-30 | Runtime candidate 지정 | Runtime candidate 지정 시 정적 계약 검증 통과 | **PASS** |
| RR-31 | Adapter results[] 입력 | Adapter results[] 입력 128개 구조 정상 변환(원시 형식 보존) | **PASS** |
| RR-32 | Adapter readback=false·rc=0 | Adapter readback=false 인데 rc=0 이면 차단 | **PASS** |
| RR-33 | Mailbox 신규 trace 정상 재독해 | Mailbox 신규 trace 정상 재독해·130건 결합 성공 | **PASS** |
| RR-34 | 기존 trace만 존재 | 기존 동결 trace 만 존재하면 신규 증거 불인정 | **PASS** |
| RR-35 | Mailbox 중첩 자식 이전 경로 접근 시도 | 이전 TRACK_C 경로로의 중첩 자식 접근 차단 | **PASS** |
| RR-36 | Mailbox 기존 영역 비어 있지 않음 | 전용 영역(track_c)이 비어 있지 않으면 실행 전 차단(삭제 금지) | **PASS** |
| RR-37 | G1~G5 단계 배열 누락 | G1~G5 phase_split 배열 공란은 기계 계약 검증 실패 | **PASS** |
| RR-38 | POST 증거가 실행 전 필수 완료 조건에 포함 | POST/IN 증거가 dispatch 차단 조건에 포함되면 순환 검출 | **PASS** |
| RR-39 | 미확인 게이트의 자동 PASS | 미확인 게이트를 근거 없이 PASS/CONFIRMED 로 올리면 차단 | **PASS** |
| RR-40 | L0+L1+L2만 존재하고 OS 강제 PASS 표시 | L0+L1+L2 만으로 OS 강제 PASS 표시 거부(OBS-01) | **PASS** |
| RR-41 | 미발급 승인 후보의 실행 요청 | 미발급 승인 후보에 대한 실행 요청 거부 | **PASS** |
| RR-42 | 변경된 래퍼 핀과 기존 승인 후보 결합 | 래퍼 핀 불일치(변경된 래퍼)와 기존 승인 후보 결합 거부 | **PASS** |
| RR-43 | 후보별 명령·파일명·결과 키 불일치 | 후보별 명령·파일명·결과 키 불일치 시 기계 계약 검증 실패 | **PASS** |
| RR-44 | 원장 또는 증거 미완료 상태 | 증거 미완료 상태를 불확실로 보존하고 재실행 금지 | **PASS** |

## 5. 실측·산출물 검증 수치

### 5.1 보존 대상 무변경 (전후 SHA-256, `hash-verification-r1.json`)

| 세트 | 파일 | 바이트 | 전후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |

- `all_identical = true`. 각 세트는 동결 기대 목록과도 일치(`matches_frozen_expected_list=true`).

### 5.2 신규 래퍼 2종

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | 0.2.0-r1 | 75,370 | `ea6acbe093f02037350f8094444bfb6a89a47c5cc35261d4fedaf0a441cd5d9f` |
| `mailbox_130_collector_wrapper.py` | 0.1.0-r1 | 68,820 | `5a025a64560686b775a44170cae1cc402494509ea79b8dd51a956ff5b2b36d07` |

### 5.3 합성 정상 실행 (`evidence/synthetic-validation-r1.json`)

| 항목 | E2E (109-ID fixture) | Mailbox (130-ID fixture) |
|---|---|---|
| `manifest_ok` | True | True |
| collector status / 원본 rc / 최종 rc | PASS / 0 / 0 | PASS / 0 / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 중첩 재진입 자식 rc | [1] | [1] |
| 승인 출력 감사 분류 | approved 4 / raw external 4 / external 0 | approved 1 / raw external 1 / external 0 |
| 동결 폴더 무변경 | True | True |
| 동결 trace | — | unchanged True, used_as_z04_target False |
| Z-04 신규 trace 재독해 | — | True |
| 이전 트랙 temp | `/workspace/.tmp/iaas_offline_e2e_01` untouched True | `/workspace/.tmp/iaas_transition_01/track_c` untouched True |

### 5.4 승인 후보 R1 (`real-execution-approval-candidate.r1.json`)

- sha256 `c816229779cbd02330e3f4c9543d4366cba5556c10b41244df37f59b8ef27878`, 69,334 bytes
- `candidate_validator.py` 전 항목 PASS: `readiness_gates_phase_arrays_complete=true`, `empty_readiness_phase_arrays=0`, `cycle_removed_no_post_item_blocks_dispatch=true`, `post_or_in_items_blocking_dispatch=0`, `unconfirmed_gate_auto_pass_blocked=true`, `os_readonly_not_auto_equivalent_to_l0_l1_l2=true`, `not_issued_candidate_execution_refused=true`(`REFUSED_APPROVAL_NOT_ISSUED`), `approval_template_not_issued_separated=true`, `wrapper_pins_match_actual_files=true`, `candidate_contracts_consistent=true`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`
- 템플릿 `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `open_items_before_execution`: 27개 (dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0)

### 5.5 기대 ID 핀

- E2E 109: `e2e_109_expected_ids.json`(기존 19파일, sha `5d19a8f0…`) ↔ 동결 `expected-test-ids.json`(66,614B, sha `11aeed55…`, 목록 sha `046e48f5…`) — 기존 값 유지
- Mailbox 130: `mailbox_130_expected_ids.json` (실제 130 IDs: bytes 1,640, sha `481368b0…`, 목록 sha `6a14509b…`) — 동결 `test-results.json` checks[] 130행에서 생성(합성 fixture 는 별도 130 synthetic IDs 사용)

## 6. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r1/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R1-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.2.0-r1** (R1-A/B/C) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.1.0-r1** (R1-E, 신규) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(동결 test-results.json checks[] 에서 생성) |
| `real-execution-approval-candidate.r1.json` | R1 승인 후보 재생성(미발급·NOT_READY/BLOCKED) |
| `candidate_validator.py` | 승인 후보·게이트 기계 계약 검증기(RR-29~32, 37~43) |
| `build_candidate_r1.py` | 승인 후보 R1 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~44 실행기 → `rr-01-44-results.json`, `rr-traceability.json`, `evidence/*` |
| `run_pre_fix_repro.py` | 교정 전 실패 재현기 → `pre-fix-repro.json` |
| `r1_harness.py` | 합성 시나리오·pin-set 하네스 |
| `hash_verify.py` | 361/26/19 전후 SHA 대조기 → `hash-verification-r1.json` |
| `fixtures/synth_e2e/` | E2E 109-ID 합성 fixture(`e2e_integration_tests.py`·`e2e_integrator.py`·`e2e_child_runner.py`·`e2e_integration_policy.json`) |
| `fixtures/synth_mailbox/` | Mailbox 130-ID 합성 fixture(`mailbox_tests.py`·`durable_mailbox.py`·`e2e-demo-trace.json` 기존 trace 대역) |
| `e2e_109_collector_spec-r1.md` · `mailbox_130_collector_spec-r1.md` | 수집 래퍼 계약 R1 |
| `ready-03-readonly-protection-r1.md` · `ready-04-dedicated-paths-r1.md` · `ready-06-readback-preservation-r1.md` · `ready-09-gate-phasing-r1.md` | READY 문서 R1 교정본 |
| `ready-01-10-matrix-r1.json` | READY-01~10 R1 상태 매트릭스 |
| `rr-01-44-results.json` · `rr-traceability.json` | RR-01~44 결과·추적표 |
| `pre-fix-repro.json` | 교정 전 실패 재현 7건 |
| `hash-verification-r1.json` | 361/26/19 무변경 실측 |
| `evidence/` | 정상 합성 매니페스트 2종·합성 pin-set 2종·`synthetic-validation-r1.json`·사전 해시 스냅샷(`hash-before-snapshot.json`) |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` OK) |

## 7. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** R1 의 모든 실행 검증은 합성 fixture(제품 코드 아님)와 정적 검증이다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN` (`independent_pass/fail/na = null`).
- **`ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED 유지.** PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가. 실행자 호스트에서 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED`. **L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다.** hk 의 위험 수용 결정은 기술 PASS 와 별개다 (`OBS-01`).
- **실제 readback 실측 미수행**: 래퍼·계약·합성 검증까지이며 제품 문서의 readback 실측은 CONTROLLED RUN 대기(`ELR1-F07-G4 UNCONFIRMED`).
- **보호 범위·경로·실행자·원장·승인 레코드 미승인**: 전부 hk 결정 사항(결정 요청 7건 유지).
- **`RDR1-OBS-02`(스냅샷 안정성 실제 작성자 통제)·`OBS-06`(환경 수치 측정 시점 표기)·`OBS-08`(361 전체 세부 원문 검토 보충)** 은 이번 R1 교정 범위 밖으로 남아 있다(기존 상태 유지·미확인).
- **합성 fixture 한계**: E2E fixture 는 109-ID 구조·분기(중첩 재진입·readback·감사 분류·경로 치환)만 모사하며 제품 E2E v0.1.2의 실제 시나리오 동작을 대체하지 않는다. Mailbox fixture 도 동일(130 체크는 구조 모사용 ID).
- **`runner` 환경 의존**: 실제 래퍼 승인 명령은 `/usr/local/bin/python3.12 -I -B -S` 기준이며 실행자 호스트의 Python 경로·버전은 PRE_EXEC 에서 재확인해야 한다.
- **`/tmp` 사전조건**: R1 작업 동안 `/tmp` 항목 0 유지. Mailbox 실행 전 `/tmp` 가 비어 있지 않으면 래퍼가 차단하며 어떤 파일도 삭제하지 않는다.

## 8. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.
