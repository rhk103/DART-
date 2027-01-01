# 01 — IAAS 실행 제어 계층 R1 집중 교정 재감사 요청서 (`IAAS-EL-R1-REMED-PILOT-002`)

- 케이스 ID: `IAAS-EL-R1-REMED-PILOT-002` · 단계: **Phase 2 / 재감사(round 2)** — R1 집중 교정(`ELR1-F01~07`) 38파일 독립 재감사 의견 요청
- 승인 단위: `IAAS-EL-R1-REMED-PILOT-002` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`**
- 직전 라운드(round 1): `IAAS-EL-R1-PILOT-001` — 커밋 `c28c1b90a4b494a183ea96e5a6d31477c380ae9d`의 `iaas-el-r1-pilot-001/` 47파일, ASTRA 판정 **`FAIL`**, 지적 `ELR1-F01~07`(Severity: Critical 1 · High 3 · Medium 3), `approval_issued: false`
- 교정 승인: HK `#175912`(집중 교정 착수) · 게시 승인: HK `cht_01maydwnha7whg0hk2seg4b7qv:1`
- 생성: 2026-12-28T14:12:17Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-c0c00c0b06dec153a278d64aac6b541c` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r1-remed/` 38파일은 **바이트 그대로의 원본(동결)** 입니다. 승인 발급은 하지 않으며, **감사 의견만** 회신해 주세요.

## 0. 목적과 회신 요청 (요약)

1. round 1에서 지적하신 **`ELR1-F01~07` 7개 항목**이 이번 집중 교정(`IAAS-EXECUTION-LAYER-R1-FOCUSED-REMEDIATION`, `IAAS-EXECUTION-LAYER-INTEGRATED-R1-REMED` v1.2.0-remed)에서 실제로 해소되었는지 원문 코드·시험 결과·교정 전 반례 재현 결과를 기준으로 독립 재감사해 주세요.
2. 이전에 지적되지 않은 **신규 결함**이 교정 과정에서 생겼는지도 함께 확인해 주세요.
3. **회신 형식**: 기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여 달라.

이 요청은 **독립 감사 의견 수집**용입니다. 승인 발급, 실제 663건 회귀 실행, 운영 권한 확대는 요청 범위가 아닙니다. 이 산출물은 합성(fixture_only=true) 기계시험이며 실제 독립 검증 완료가 아닙니다. `TR-GATE-01~05`는 **0/5**, EX-10 후속 초안은 **`NOT_READY / BLOCKED`**입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-remed-pilot-002/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-remed-pilot-002/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (전체 40파일 체크섬, 자기 제외 비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-remed-pilot-002/SHA256SUMS.txt` |

### 1.2 `r1-remed/` — R1 집중 교정 38파일 (원본 그대로, 1,119,025B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-remed-pilot-002/r1-remed/<파일명>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `r1-remed/00-EXECUTION-LAYER-R1-REMED-REPORT.md` | 27,425 | `268c32b326f0fda697809371442614b6df69d3efd544fa2c8cc2fa2b326b6095` | 집중 교정 보고서 (ELR1-F01~07 교정 전→후, 157/157 PASS, 동결 186파일 불변) |
| `r1-remed/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md` | 25,069 | `c8592fddb5e96f86b645465490fc36327d093e066d3e28fcd53a1ebcc5ca781b` | EX-10 후속 초안 문서 (ELR1-F07 준비 게이트 5조건, NOT_READY/BLOCKED) |
| `r1-remed/SHA256SUMS.txt` | 3,501 | `9d53e13165e7cf628b7e5f091de483d8db98704661fd80c757decc7a142d75da` | r1-remed 37파일 체크섬 목록 (자기 제외, 비순환, 37/37 OK) |
| `r1-remed/additional-registry-v1.1.schema.json` | 3,574 | `8ec41763a4d83ff91897b563edd01d79b73e9e73f11b36de5ef00e487a736ff8` | 추가 반례 등록부 v1.1 스키마 (R1 원문과 바이트 동일, 무변경) |
| `r1-remed/approval-record-v1.1.schema.json` | 6,035 | `fb03e161b283c20b625d6e3279690cf1fd6b20521c2258c8759a821741e322f6` | 승인 레코드 v1.1 스키마 (무변경) |
| `r1-remed/el08-readonly-analysis.json` | 14,348 | `e4a2c775a5749e9b7363b5ebad503edbf6aba25d713f2c732762d8949eaf978a` | EL-08 읽기 전용 분석 (E2E --no-out 계약, 이전 버전 의존성 26파일 핀) |
| `r1-remed/elr1_remed_harness.py` | 57,116 | `802030af6f38513b6f905fb8574ac2c594838e1e1ea2adfb6bc5c7948d0865f0` | 신규: ELR1-F01~07 독립 부정 시험 31건 하네스 |
| `r1-remed/evidence-record-v1.schema.json` | 1,803 | `fa0ee56c8c3223bd9416f72ea329025d4bfb063fe4cdd54c6f80999fab988c56` | 증거 레코드 v1 스키마 (무변경) |
| `r1-remed/evidence-sample-execution-uncertain.json` | 19,441 | `7dd4db21c24535b0a54519d7ab681be0bc7474ffc02f818676ebd3ad0df77a42` | 실행 불확실 증거 샘플 (교정 후 7단 판정·재검증 블록 포함) |
| `r1-remed/evidence-sample-fixture-normal.json` | 29,091 | `01ea1ce57fb54838fa532a35af78e9771ec90ba39f7e79576cb6aa186881f56b` | 정상 픽스처 증거 샘플 (교정 후 7단 판정·소비 계약 포함) |
| `r1-remed/ex01_approval_contract.py` | 18,284 | `61382c06006eed6b86b4493ff5c41860792a43e3b9e7ce0eaeb1eafa140ddeb0` | 승인 레코드 v1.1 엄격 검증기 (무변경) |
| `r1-remed/ex02_baseline_authorization.py` | 23,610 | `a2518e0a08e5b3e3b7fa7e0325eb923c4eb63080f86017d582cf6a5e8b58be99` | 동결 기준선·승인 연결 레코드 (무변경) |
| `r1-remed/ex03_additional_registry.py` | 15,310 | `5b9e37cab1400c90cb8af4a08e420640e12dbd900cd1c6fdbee70d7e7309785a` | 실행별 추가 반례 등록부 (무변경) |
| `r1-remed/ex04_execution_ledger.py` | 36,649 | `bd8a96844a736af1afa3b0fa2501bbfd42bce594de1ff339fa0d86254164a9ef` | 실행 원장 (무변경) |
| `r1-remed/ex05_boundary_check.py` | 10,745 | `e297a41cbf8293a5a2f5e1ddfb2fab0a5993436bf3e48a4c9502d1b0ed2f2d6e` | 실행 전 경계·allowlist·자기감사 (무변경) |
| `r1-remed/ex06_supervisor.py` | 19,855 | `8e7c40bfdf1ef2492005251f432c6eb777dd65185b7fdc776a1f387f4a00aa19` | 교정: ELR1-F03 fork→execve 전 부모 GO 파이프 게이트, fork·프로그램 진입 분리 관측 |
| `r1-remed/ex07_evidence.py` | 38,970 | `ed841c303989cc6f019f04a68c0dd70e47e992096c411fa16e3f0e33db7c3c94` | 교정: ELR1-F02 강제 non-PASS, F03 게이트·진입 필드, F05 결정 입력 기록, F06 VERDICT_CONSUMPTION_CONTRACT·consume_audit_verdict |
| `r1-remed/ex08-fault-matrix-results.json` | 43,912 | `2ab3aaee9cdb225c57e9a06bcc87e9676deb813a53149c8f2fc9c9c42747fa08` | 장애 12경계·자식 시나리오 7·승인 게이트 5·원장 실패 5·동시성 원시 결과 |
| `r1-remed/ex08_fault_harness.py` | 37,878 | `58267dd3a4bbcbff9bcff44c1cb5799dd1ecfd823d79776b1e52b565b978b86c` | 12개 장애 경계(SIGKILL) 매트릭스 하네스 (무변경) |
| `r1-remed/ex08_pipeline.py` | 106,904 | `d91f58bf1272777cac5c5bc7ab22e3be5ea79f961ec19bbd1bcff0aa6cff2c59` | 교정: ELR1-F01/F02/F04/F05/F06 (+F03 파이프라인 배선) |
| `r1-remed/ex09-track-bc-bridge-results.json` | 20,792 | `d57c501f85906706e4316e70774487110c059d33aab0cd680b745a1274eebf48` | Track C-R1 비교기·Track B-R1 검증기 교량 결과 |
| `r1-remed/ex09_track_bc_bridge.py` | 24,116 | `8874bb8ba227a8bdd2a522711dfb3a867a6cbbee6ce50dab588f5007035babfe` | Track C-R1·Track B-R1 읽기 전용 연동 교량 (무변경) |
| `r1-remed/ex10-next-real-execution-approval-draft-r1-remed.json` | 50,244 | `8213261337d3803318de8813b28d48de9d65a6c743584379703eb64997e9bf88` | EX-10 후속 초안 기계 판독본 (NOT_READY/BLOCKED, 5게이트 UNCONFIRMED, TR-GATE 0/5) |
| `r1-remed/ex10_approval_package.py` | 51,622 | `872519e78c8ae92286d9bd2ec4e3ffef160504c45751bb3d7687ac771fdfc60f` | 교정: ELR1-F07 준비 게이트 5조건·승격 규칙·후속 출력 파일명 |
| `r1-remed/execution-authorization-v1.schema.json` | 5,992 | `e93cdfb7b8a3c01cc45e3003102b9a29efe2ebbf6ff5b3bf145d5382fb96a48e` | 실행 권한 v1 스키마 (무변경) |
| `r1-remed/execution-layer-display-v1.schema.json` | 2,758 | `09923150450a4053a15e0fde915f681134a10419288a393e2d254bf6d96e40ed` | 표시 레이어 v1 스키마 (무변경) |
| `r1-remed/fixture_synthetic_child.py` | 6,030 | `c52c7063dca37ac0c8d919e177a3e70f29bc81f2f6c93d7223a45f8f7cdf492f` | 교정: ELR1-F03 독립 프로그램 진입 관측(0바이트 beacon), 전용 임시 루트 경로 |
| `r1-remed/frozen-186-unchanged-proof.json` | 2,961 | `cf3822157918ca8dc30a8ea75451db5b5465034dc2c7a013d793daa1567c5eec` | 동결 186파일(112+30+35+9) 전/후 SHA-256 비교 증명 (aggregate 6902d04b…) |
| `r1-remed/frozen-baseline-142-sha256.json` | 67,886 | `1c5019c9e29f278d3aaa8b08c38c4caf5998a528226a9dd6fa7c268c5a46ba5a` | 동결 142파일(112 + v1.0.0 30) 전후 비교 기준선 (러너 산출) |
| `r1-remed/frozen_186_snapshot.py` | 7,927 | `fc613c78c7c27c42b9fad60d54a51ed2ac04db06f87632910d94932131f390f1` | 신규: 186파일 전/후 스냅샷·비교 도구 |
| `r1-remed/iaas_exec_common.py` | 32,164 | `95e506722ff5025ea3cd1513c7d3e12b11bdb175ec3984ca45c28c797995f426` | 경로 상수·레이어 ID만 변경 (결함 교정 아님) |
| `r1-remed/observation-metrics.json` | 5,438 | `0de8bc4f1b42af7b8eac265949f1425cd01f7926ea0541112d32de905d0613ef` | EL-05 구조화 관측 레코드 (정책한도/관측값/방법/커버리지) |
| `r1-remed/pre-fix-elr1-repro.json` | 11,676 | `ca5c87a1c1eca97d559354058c59eb0a2ec9a5bb0d0561674269448247c63489` | 교정 전 반례 재현 결과 (ELR1-F01~07 7/7 reproduced=true) |
| `r1-remed/r1_compound_harness.py` | 78,588 | `05734ad7adf38bd04dcfea427c987f93d838cd9ceeb8d2f4ac89bfc68f5710b3` | R1 복합 반례 43건(TCR-01~08) 하네스 (무변경) |
| `r1-remed/r1_remed_pre_fix_repro.py` | 19,412 | `b7cc113d4df8845e2fb82a84791150d039674f5fc13b1ee363279f56724cfad0` | 신규: 교정 전 반례 재현기 (교정 전 remed 복사본 실행) |
| `r1-remed/resource-usage.json` | 5,125 | `a3fa55c2c52cefd91d981297a5b823d45f3591b4796e446dd505147d4a1f8fd8` | EL-05 자원·쓰기 관측 레코드 |
| `r1-remed/run_all_tests.py` | 53,191 | `6c4a3f5099bfb76e9cb1e5f03ae8973f0889e7bea586a17d30a12ad36d43ac5b` | 배선: elr1_remed_harness·frozen_186_snapshot 연동 (기존 125건 시험 정의 무변경) |
| `r1-remed/test-results.json` | 133,583 | `1de8a521d4a2895b7365cd0a5945187c4e041b6ca4601e8bcd15b4d077c68f7e` | 157건 시험 결과 (R1 125 + ELR1-REMED 31 + GLOBAL 1, 157/157 PASS · 0 FAIL) |

### 1.3 먼저 읽을 순서 (권장)

1. `r1-remed/00-EXECUTION-LAYER-R1-REMED-REPORT.md` — 교정 전→후 요약, 파일별 변경점, 시험 결과, 동결 186파일 검증, 제한사항
2. `r1-remed/pre-fix-elr1-repro.json` — 교정 전 코드에서 `ELR1-F01~07` 7/7이 실제 재현(`reproduced=true`)되었다는 반례 재현 기록
3. `r1-remed/test-results.json` — 157건 시험 ID·판정·상세 (`summary`: 157/157 PASS · 0 FAIL)
4. 핵심 교정 코드: `r1-remed/ex08_pipeline.py`, `r1-remed/ex06_supervisor.py`, `r1-remed/ex07_evidence.py`, `r1-remed/ex10_approval_package.py`, `r1-remed/fixture_synthetic_child.py`, `r1-remed/elr1_remed_harness.py`
5. `r1-remed/frozen-186-unchanged-proof.json`, `r1-remed/ex10-next-real-execution-approval-draft-r1-remed.json`

## 2. `ELR1-F01~07` 재감사 체크리스트

아래 7개 항목 각각에 대해 **round 1 지적이 교정되었는지**를 원문 코드·시험 결과 기준으로 독립 확인해 주세요. 각 항목 판정은 `PASS` / `CONDITIONAL` / `FAIL` / `NOT_VERIFIED` 중 하나로 주세요. 교정 전 반례 재현(`pre-fix-elr1-repro.json`)과 교정 후 시험(`test-results.json`)을 함께 대조해 주세요.

| ID | 심각도(round 1) | round 1 지적(요지) | R1-REMED 교정 요약 | 핵심 확인 파일 | 대표 교정 후 시험 |
|---|---|---|---|---|---|
| **ELR1-F01** | Critical | `EXECUTION_UNCERTAIN` 기존 증거 재개 경로가 파일의 `verdicts`를 검증 없이 그대로 반환(원장 SHA·식별값·상태·전용 검증기 미확인) | `_resume_uncertain` 신설: 재개 시 ① 원장 기록 증거 SHA-256 vs 현재 파일 SHA ② 원장 증거 경로 = 현재 경로 ③ 증거 `execution_id`·`approval_record_id` = 원장 값 ④ 증거 상태 `EXECUTION_UNCERTAIN` ⑤ 전용 검증기 `validate_evidence_uncertain(require_attestation=True)` 재확인. 불일치 시 `UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED`(rc 78)·`UNCONFIRMED` 고정, PASS 승격 금지. 원장 SHA가 있는데 파일 없으면 재생성 없이 차단 | r1-remed/ex08_pipeline.py, r1-remed/elr1_remed_harness.py, r1-remed/pre-fix-elr1-repro.json | ELR1-F01-* 5건 (VALID_RESPONSE_NO_PASS / EVIDENCE_TAMPERED_BLOCKED_NO_PASS / EVIDENCE_MISSING_BLOCKED_NO_PASS / EVIDENCE_IDENTITY_MISMATCH_BLOCKED / FORGED_COMPLETED_EVIDENCE_BLOCKED) |
| **ELR1-F02** | High | 증거 저장 실패 시 상태·원장은 BLOCKED인데 반환 `final_trust_verdict=PASS`(검증 직후 계산값 재사용) | `_evidence_finalize` 재구성: ① 검증 ② 영속 ③ readback+attestation 재검증 ④ 통과 시에만 원장 `record_evidence` ⑤ `ok = 영속 AND readback AND 검증 AND (원장 기록 또는 skip)`. 실패 시 `force_non_pass_verdicts()`로 반환·메모리·디스크 `verdicts`를 non-PASS로 강제(`disk_evidence_downgraded`). 주입 플래그 `--inject-evidence-readback-failure`, `--inject-ledger-record-failure` | r1-remed/ex08_pipeline.py, r1-remed/ex07_evidence.py, r1-remed/elr1_remed_harness.py | ELR1-F02-* 5건 (EVIDENCE_WRITE_FAILURE_RETURNED_NOT_PASS / EVIDENCE_READBACK_FAILURE_RETURNED_NOT_PASS / LEDGER_RECORD_FAILURE_RETURNED_NOT_PASS / COMPLETE_REFUSED_VERDICTS_NOT_PASS / FORCE_NON_PASS_UNIT_INVARIANT) |
| **ELR1-F03** | High | 자식이 fork 직후 독립적으로 `execve`를 진행하고 부모는 그 후 `on_spawn` 호출(거부는 사후 SIGKILL일 뿐 실행 개시 전 차단 아님) | `os.pipe()` GO 게이트: 자식은 fork 후 `execve` 전에 게이트 read로 블록하고 부모가 `on_spawn`(소유권+원장 `mark_running`) 성공 후 GO 바이트(`b"G"`)를 쓸 때만 execve. 거부·예외·원장 기록 실패·부모 사망 시 자식 `exit 125`(**프로그램 진입 0회**). fork 관측(`fork_observed`, `pre_exec_cmdline_is_supervisor`, `spawn_receipts.jsonl` `FORK_OBSERVED_BEFORE_EXECVE`)과 프로그램 진입 관측(fixture가 execve 직후 0바이트 `program_entry_<pid>.beacon` 생성) 분리. 신규 fault `AFTER_FORK_BEFORE_GATE_GO`, `--inject-mark-running-failure` | r1-remed/ex06_supervisor.py, r1-remed/fixture_synthetic_child.py, r1-remed/ex08_pipeline.py, r1-remed/elr1_remed_harness.py | ELR1-F03-* 5건 (FORK_EXEC_GATE_BLOCKS_UNTIL_PARENT_GO / LEDGER_RECORD_FAILURE_PROGRAM_ENTRY_ZERO / PARENT_DEATH_BEFORE_GO_PROGRAM_ENTRY_ZERO / NORMAL_GATE_GO_PROGRAM_ENTRY_OBSERVED / ON_SPAWN_EXCEPTION_PROGRAM_ENTRY_ZERO) |
| **ELR1-F04** | High | `COMPLETED` 재개 시 기존 증거가 유효하면 현재 결과 파일 존재·최초 결과 SHA를 확인하지 않고 `evidence_chain_valid=true` 반환 | `_resume_completed`에서 `evidence_record_self_valid`(원장 SHA·파싱·식별 일치·`validate_evidence(require_attestation=True)`)와 `result_chain_valid`(결과 파일 존재·원장 최초 결과 SHA/경로/실행ID/승인ID 일치)와 `decision_input_identity_verified`를 분리 계산하고 `evidence_chain_valid = self_valid AND result_chain_valid AND decision_input_identity_verified`. 결과 누락·손상·변조 시 `ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME`·`evidence_chain_valid=false`·강제 non-PASS(`FAIL`), 이벤트 `COMPLETED_RESUME_RESULT_INTEGRITY_MISMATCH` | r1-remed/ex08_pipeline.py, r1-remed/elr1_remed_harness.py, r1-remed/evidence-sample-fixture-normal.json | ELR1-F04-* 4건 (COMPLETED_RESULT_MISSING_CHAIN_INVALID / RESULT_CORRUPT_CHAIN_INVALID / RESULT_TAMPERED_CHAIN_INVALID / VALID_CHAIN_PASS) |
| **ELR1-F05** | Medium | 완료·재생성 단계에서 최초 승인 시점의 판정 기준(`registry`·`authorization`) 원본과 현재 판정 입력의 동일성을 확인하지 않음 | `_decision_input_identity` 신설: 원장 최초 기록 `approval_sha256`·`authorization_sha256`·`registry_sha256`·`command_pin_sha256` vs 현재 파일 대조. `_verify_complete`(RESULT_CAPTURED/VERIFIED) 불일치 시 `DECISION_INPUT_CHANGED_BLOCKED`, `_resume_completed` 불일치 시 재생성 없이 `ALREADY_COMPLETED_DECISION_INPUT_CHANGED`·`evidence_chain_valid=false`·강제 non-PASS, 이벤트 `COMPLETED_RESUME_DECISION_INPUT_CHANGED` | r1-remed/ex08_pipeline.py, r1-remed/ex07_evidence.py, r1-remed/elr1_remed_harness.py | ELR1-F05-* 5건 (REGISTRY_CHANGED_RESULT_CAPTURED_BLOCKED / AUTHORIZATION_CHANGED_VERIFIED_BLOCKED / APPROVAL_CHANGED_RESULT_CAPTURED_BLOCKED / COMPLETED_REGEN_DECISION_INPUT_CHANGED_REFUSED / COMPLETED_DECISION_INPUT_CHANGED_CHAIN_INVALID) |
| **ELR1-F06** | Medium | legacy `verdict=PASS`·`status=COMPLETED`와 `final_trust_verdict=FAIL/BLOCK` 공존 시 외부 소비자 오판 방지 계약 부재 | `VERDICT_CONSUMPTION_CONTRACT` 명시(권위 필드는 `verdicts.final_trust_verdict` 하나; 감사 PASS는 `final_trust_verdict=='PASS' AND evidence_status=='COMPLETED' AND evidence_validation.ok AND evidence_chain_valid!=False`), 소비자 헬퍼 `consume_audit_verdict(result, evidence)`(레거시 PASS + 최종 FAIL/BLOCK → `audit_pass=false`, `legacy_verdict_would_misjudge=true`), 결과 JSON에 `verdict_scope: LEGACY_PROCESS_CLASSIFICATION_NOT_AUDIT_PASS`·`verdict_consumption_contract`, COMPLETED 증거 누락 시 `VERDICT_CONSUMPTION_CONTRACT_MISSING` 거부 | r1-remed/ex07_evidence.py, r1-remed/ex08_pipeline.py, r1-remed/evidence-sample-fixture-normal.json | ELR1-F06-* 4건 (LEGACY_PASS_FINAL_FAIL_NOT_AUDIT_PASS / LEGACY_PASS_FINAL_BLOCK_NOT_AUDIT_PASS / NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN / CONSUMPTION_CONTRACT_EXPLICIT) |
| **ELR1-F07** | Medium | EX-10 초안에 `NOT_READY/BLOCKED` 표기만 있고 5개 준비 조건을 묶는 준비 게이트·승격 규칙 부재 | `ex10_approval_package.py`에 `REAL_EXECUTION_READINESS_GATES`(ELR1-F07-G1~G5: `frozen_original_immutable`, `dedicated_output_location`, `detail_109_ids_complete`, `readback_validation_preserved`, `legacy_dependency_pins`, 각 `status=UNCONFIRMED`, `blocking=true`), `READINESS_PROMOTION_RULE`(`ALL_FIVE_READINESS_GATES_CONFIRMED_REQUIRED`, `self_promotion_allowed=false`, `confirmed_count_now=0/5`), `real_execution_readiness=NOT_READY`, `real_execution_status=BLOCKED`, 열린 차단 항목 `EX10-OPEN-11~15`, 후속 파일명 분리(`…-r1-remed.json`·`…-R1-REMED.md`) | r1-remed/ex10_approval_package.py, r1-remed/ex10-next-real-execution-approval-draft-r1-remed.json, r1-remed/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md | ELR1-F07-* 3건 (EX10_DRAFT_NOT_READY_BLOCKED_WITH_5_GATES / GATE_CONFIRMATION_CONTENT / SUCCESSOR_OUTPUTS_DEDICATED) |

참고: 전체 시험 결과는 `r1-remed/test-results.json`(157건), `r1-remed/ex08-fault-matrix-results.json`, `r1-remed/ex09-track-bc-bridge-results.json`, `r1-remed/pre-fix-elr1-repro.json`(교정 전 7/7 재현), `r1-remed/frozen-186-unchanged-proof.json`(동결 186파일 전/후 동일)에 있습니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **시험**: `test-results.json` — **157/157 PASS · 0 FAIL**
  - 기존 R1 `125건` 회귀: 원본 R1 시험 ID 125건 전부 존재·PASS(목적·기대값 수정 0; `r1_compound_harness.py`·`ex08_fault_harness.py` 원문 무변경 복사, 기존 74건 v1.0 회귀 핀 누락 0·실패 0)
  - 신규 `ELR1-REMED` 부정 시험 `31건`: F01 5 · F02 5 · F03 5 · F04 4 · F05 5 · F06 4 · F07 3 — 31/31 PASS
  - 신규 전역 검증 `1건`(`GLOBAL-FROZEN-186-UNCHANGED`): PASS (GLOBAL 그룹 8건 중 1건)
- **교정 전 반례 재현 → 교정 후 PASS**: `pre-fix-elr1-repro.json` — `ELR1-F01~07` 전건 **`pre-fix reproduced=true`** (7/7), 교정 전 remed 복사본 실행, 재현 전/후 remed 소스 SHA-256 동일(`remed_source_unchanged_during_repro=true`) → 교정 후 `ELR1-REMED` 부정 시험 31/31 **PASS** (`test-results.json`)
- **동결 186파일 전/후 불변**: `frozen-186-unchanged-proof.json` — 112(동결 기준선) + 30(v1.0.0 원본) + 35(R1 원본) + 9(Track A 원본) = 186파일, aggregate SHA-256 `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` before = after, `changed=[]`·`missing=[]`·`added=[]`
- **경계·자원**: `fixture_only=true`, `independent_execution=false`, `real_candidate_executed=false`; 실제 `663건` 실행 0; 외부 쓰기/네트워크/설치 0; 추가 비용 `$0`; 전용 임시 루트 피크 `19파일 / 419,792B`, 완료 후 잔여 `0파일 / 0B`; 시험 시간 `89.48초`; `__pycache__`/`*.pyc` 0
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-r1-remed.json` — `real_execution_readiness=NOT_READY`, `real_execution_status=BLOCKED`, `tr_gates_confirmed=0/5`, ELR1-F07 준비 게이트 5조건 전부 `UNCONFIRMED`, `no_execution_authorized=true` (승인 기록 아님)
- **직전 제출 대비 차이**: round 1의 `r1/` 35파일과 Track A 9파일은 그대로 보존되었고(커밋 `c28c1b90a4b494a183ea96e5a6d31477c380ae9d`), 이번 폴더에는 교정본 38파일만 추가로 공개 게시합니다. round 1에서 무변경으로 남은 파일(`ex01`~`ex05`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `r1_compound_harness.py`, 스키마 5종)도 이 폴더의 `r1-remed/`에 바이트 동일 사본으로 포함되어 있습니다.

### 3.1 제출물이 스스로 밝힌 제한사항 (보고서 §7)

1. 합성 fixture 기계시험이며 독립 외부 감사(Astra)의 재검토·재실행은 아직 없다. `TR-GATE-01~05` 0/5.
2. ELR1-F03의 "프로그램 진입 0회" 관측은 fixture가 execve 직후 작업 디렉터리에 0바이트 beacon을 만드는 합성 수단에 한정된다.
3. ELR1-F02의 readback·원장 기록 실패는 합성 주입 플래그로 재현했다. 디스크 강등 재기록은 best effort이며 이중 장애 시 원본 파일에 성공 표기가 남을 수 있으나 원장 SHA는 미기록·완료 전이 차단.
4. ELR1-F01의 "불확실 증거 미기록 상태 재생성" 경로는 직접 부정 시험으로 별도 고정하지 않았다.
5. OS 수준 전수 파일시스템 쓰기 관측·실제 청구 관측은 미실시(`null`).
6. EX-10 후속 초안은 `NOT_READY / BLOCKED`, 열린 차단 항목 15건. 실제 663건 실행·승인 발급은 범위 밖.
7. `iaas_exec_common.py`의 경로 상수 변경은 새 폴더 적응용이며 결함 교정이 아니다.

## 4. 회신 형식 (필독)

**기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 감사 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. round 1 회신처럼 ① 전체 판정과 근거, ② `ELR1-F01~07` 항목별 판정 표(항목·판정·근거·확인 파일·행·시험 ID), ③ 원문 코드 대조 근거(파일:행 인용), ④ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑤ 시험 결과·교정 전 반례 재현·동결 186파일 불변 주장에 대한 검토, ⑥ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-EL-R1-REMED-PILOT-002"`
- `reply_to_message_id`: `"MSG-c0c00c0b06dec153a278d64aac6b541c"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `2` (같은 실행 계층 감사 스레드의 2라운드; 1라운드는 `IAAS-EL-R1-PILOT-001`, 판정 `FAIL`)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(ELR1-F01~07 교정을 모두 확인) / `"FAIL"`(미흡·결함 발견) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `elr1_assessment`: **7개 항목**(`ELR1-F01`~`ELR1-F07`) 배열. 각 원소: `{"id": "ELR1-F01", "verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·시험 ID"}`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r1-remed/ex08_pipeline.py` 등). 최소한 `REQUEST`와 `r1-remed/00-EXECUTION-LAYER-R1-REMED-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-28T15:00:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — round 1과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-EL-R1-REMED-PILOT-002",
  "reply_to_message_id": "MSG-c0c00c0b06dec153a278d64aac6b541c",
  "round": 2,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "elr1_assessment": [
    {"id": "ELR1-F01", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  ],
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-28T00:00:00Z"
}
```

## 5. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- `r1-remed/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1-REMED.md`·`r1-remed/ex10-next-real-execution-approval-draft-r1-remed.json`은 **초안(`NOT_READY / BLOCKED`)** 이며 승인 기록이 아닙니다.
- 동결 186파일(동결 112 + v1.0.0 원본 30 + R1 원본 35 + Track A 원본 9)은 공개 게시하지 않았으며(이 폴더에는 교정본 38파일만), `frozen-186-unchanged-proof.json`의 해시 증명만 제출합니다. 필요 시 `additional_material_requests`로 요청해 주세요.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.

