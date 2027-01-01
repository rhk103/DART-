# IAAS-EXECUTION-LAYER-INTEGRATED-R1 — 실행·검증 통합 보고서

- 작업 단위: `IAAS-EXECUTION-LAYER-INTEGRATED-R1` (사용자 승인 `#175424`, Astra 독립 감사 `2026-12-28 18:09:59 KST` / `Handover v11.2` EL-01~08 지적)
- 보고서 생성: 2026-12-28 (KST) · 계층 `IAAS-EXECUTION-LAYER-INTEGRATED-R1` v1.1.0
- 산출물 폴더: `/workspace/downloads/iaas-execution-layer-r1/` (평탄, 비순환 `SHA256SUMS.txt` 검증 완료)
- 전용 임시 루트: `/workspace/.tmp/iaas_execution_layer_r1/` (완료 시 잔여 0파일 / 0B)
- **합성 시험 결과: 125/125 PASS · 0 FAIL · 위반 0** (기존 v1.0.0 74건 ID 전부 목적·기대값 유지 회귀 통과 + 신규 R1 복합 반례 43건 + 신규 경계/전역 8건)
- **보존 142파일(동결 112 + v1.0.0 원본 30) 작업 전/후 SHA-256 전수 동일**
- **실제 제품 663건 재실행 0 · E2E v0.1.3 개발 0 · 실제 승인/인증 발급 0 · 외부/네트워크/설치/외부 AI/운영 DB/D-03 접촉 0 · 추가 비용 $0**
- 이 산출물은 **합성(fixture_only=true, independent_execution=false, real_candidate_executed=false)** 기계시험이며 실제 독립 검증 완료가 아니다. `TR-GATE-01~05` 는 **0/5** 유지, 다음 실제 실행 초안은 **NOT_READY / BLOCKED** 이다.

---

## 1. 산출물 구성 (`/workspace/downloads/iaas-execution-layer-r1/`)

### 1.1 보고·초안·분석
| 파일 | 내용 |
|---|---|
| `00-EXECUTION-LAYER-R1-REPORT.md` | 본 통합 보고서 |
| `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1.md` | EX-10 실제 실행 승인 초안 갱신(R1). EL-08A/B/C·TR-GATE 시점 분리(PRE/CONTROLLED RUN/POST)·원장 위치 정책 포함. 상태 `NOT_READY / BLOCKED` |
| `ex10-next-real-execution-approval-draft-r1.json` | 위 초안의 기계 판독본(승인 레코드 템플릿은 v1.1 스키마 구조 만족, 계층이 항상 거부) |
| `pre-fix-el-repro.json` | 교정 전 v1.0.0 원본 읽기 전용 반례 재현 결과(EL-01~08 핵심 결함 10종 전부 `reproduced=true`) |
| `el08-readonly-analysis.json` | EL-08 읽기 전용 분석: E2E `--no-out` 계약 분석 + 이전 버전 의존성 26파일 경로·SHA-256 고정 목록 |

### 1.2 실행 계층 R1 코드
| 파일 | 역할 (R1 교정 요점) |
|---|---|
| `iaas_exec_common.py` | 공통 상수·해시·쓰기 경계 + **EL-05** 쓰기/재시도 인앱 텔레메트리, `observation_record`(4필드 분리), `build_resource_usage_record`, `proc_liveness`(/proc 관찰), **EL-06** 전체 스냅샷 검증 `validate_full_snapshot_record`·전체vs전체/부분vs전체 비교 규칙 분리, 142파일(v100 30) 스냅샷 |
| `ex01_approval_contract.py` | 승인 레코드 v1.1 엄격 검증기(v1.0.0 동일 계약, R1 경로 사용) |
| `ex02_baseline_authorization.py` | 동결 기준선·승인 연결 레코드(핀 원본 무변경, R1 승인 단위 기본값·신규 합성 시나리오 등록) |
| `ex03_additional_registry.py` | 실행별 추가 반례 등록부(미등록→BLOCK, 등록실패→FAIL, 미실시→NOT_RUN, 미승인 NA→BLOCK) |
| `ex04_execution_ledger.py` | **EL-01** 원본 승인·연결·등록부·명령핀·후보·fixture 해시 최초 기록 / **EL-02** `acquire_dispatch(token)` 원자적 소유권, `mark_running/capture_result` 소유권 토큰 요구 / **EL-03** 결과 바인딩 불변·`mark_verified(bound_result_sha256)` 대조·`complete()` 가 **기록된 증거 SHA 일치·파일 존재** 없으면 거부 / **EL-04** `record_evidence()` / **EL-06** `record_snapshot_before()` 불변 링크. 11상태·append-only 트리거 유지 |
| `ex05_boundary_check.py` | 실행 전 경계·allowlist·OS 보호 프로브·정적 자기감사(v1.0.0 동일) |
| `ex06_supervisor.py` | **EL-07** `ChildProcessError`→종료코드 0 대체 제거(`wait_status_observed=False`, `exit_code=None`, `UNKNOWN_TERMINATION`), `child_process_error` 기록 / **EL-02** `on_spawn` 반환 False 시 fork 자식 즉시 SIGKILL·실행 안 함, `/proc/<pid>` 스폰 시점 관찰 기록 |
| `ex07_evidence.py` | **EL-04** 불확실 전용 규칙 `UNCERTAIN_DEDICATED_RULE_V1`(바이패스 제거), `validate_evidence` 는 불확실 증거 거부, BLOCKED 전용 규칙 / **EL-07** 7단 독립 판정 `combine_verdicts`(BLOCK>FAIL>UNCONFIRMED>NOT_RUN>PASS, PASS 는 6성분 전부 PASS 일 때만) / **EL-03** `result_integrity` 블록 / **EL-06** `snapshot_before`·`snapshot_compare` 블록 / **EL-05** 구조화 쓰기 관측 |
| `ex08_pipeline.py` | **EL-01** 신규·재개 공통 `_common_gate` / **EL-02** 소유권 획득 후에만 자식 생성, `spawn_receipts.jsonl` 독립 관찰, 원 실행자 생존 시 takeover 거부·아니면 불확실(재실행 0) / **EL-03** 결과 무결성 대조 후에만 승격, 불일치 시 원본 보존·불일치 증거 / **EL-04** `VERIFIED→` 최종 스냅샷→증거 영속→읽기 검증→원장 기록→`COMPLETED`, 신규 fault 경계 4개 / **EL-06** dispatch 전 스냅샷 영속·재개 시 복원만(재독 fallback 없음) / **EL-07** 7단 판정 |
| `fixture_synthetic_child.py` | 합성 자식(R1): 정상 시 고정 3건 + 등록된 추가 3건 행 출력, `normal_slow`, `failing_check`, `missing_id`, `duplicate_id`, `extra_unregistered` 시나리오 추가 |
| `ex08_fault_harness.py` | 12개 장애 경계(SIGKILL) 매트릭스 + 자식 시나리오 7 + 승인 게이트 5 + 원장 실패 5 + 소비 동시성 |
| `ex09_track_bc_bridge.py` | 동결 Track C-R1 비교기·Track B-R1 검증기 읽기 전용 연동(v1.0.0 동일, R1 경로) |
| `ex10_approval_package.py` | EX-10 R1 초안 생성 + EL-08 읽기 전용 스캐너 + TR-GATE 단계 분리 + 원장 위치 정책 |
| `run_all_tests.py` | 전체 기계시험 실행기(기존 74건 회귀 + 신규 + 142파일 전후 스냅샷 + 자원·관측 기록) |
| `r1_compound_harness.py` | R1 신규 복합 반례 43건(TCR-01~08) |
| `r1_pre_fix_repro.py` | 교정 전 반례 재현기(원본 v1.0.0 읽기 전용 import, TMP_ROOT 메모리 내 R1 임시 루트로만 리다이렉트) |

### 1.3 스키마·결과
| 파일 | 내용 |
|---|---|
| `approval-record-v1.1.schema.json`, `execution-authorization-v1.schema.json`, `additional-registry-v1.1.schema.json`, `evidence-record-v1.schema.json`, `execution-layer-display-v1.schema.json` | v1.0.0 계약 스키마 유지(무변경 사본) |
| `test-results.json` | 125건 시험 ID·판정·상세, 그룹 집계, 74건 회귀 핀 결과, 전역 검사 |
| `ex08-fault-matrix-results.json` | 장애 12경계·시나리오·원장 실패·동시성 원시 결과 |
| `ex09-track-bc-bridge-results.json` | Track C-R1 11시나리오·규칙 4·Track B-R1 읽기 전용 재사용 |
| `resource-usage.json` / `observation-metrics.json` | **EL-05** 구조화 관측 레코드(정책한도/관측값/방법/커버리지 분리) + 러너 텔레메트리 |
| `evidence-sample-fixture-normal.json` / `evidence-sample-execution-uncertain.json` | 정상·불확실 증거 샘플(R1 7단 판정 포함) |
| `frozen-baseline-142-sha256.json` | 142파일 작업 전/후 개별 SHA-256·aggregate·비교 |
| `SHA256SUMS.txt` | 자기 제외 전 산출물 목록(비순환). 검증 0 mismatch |

### 1.4 채팅 전달용 평탄 분할 ZIP (각 10파일 이하, `testzip()=None`)
`SHA256SUMS.txt` 생성 후 아래 순서(UTF-8 파일명 정렬)로 9, 9, 9, 8파일(총 35파일)로 4개 ZIP을 만들었다:
- `iaas-execution-layer-r1-part1.zip` ~ `iaas-execution-layer-r1-part4.zip` (`/workspace/downloads/`)
- 각 부분의 파일명·바이트·SHA-256은 **최종 보고 메시지** 및 ZIP 밖 매니페스트 `/workspace/downloads/iaas-execution-layer-r1-zip-parts-manifest.json` 에 기록했다(ZIP 자신의 해시를 ZIP 내부 문서에 넣으면 순환하므로 보고서에는 넣지 않는다).

---

## 2. 교정 전 반례 확인 (`pre-fix-el-repro.json`, 동결 v1.0.0 읽기 전용)

방법: v1.0.0 30파일을 원본 경로에서 `python3 -I -B -S` 로만 import(바이트코드 쓰기 0). 유일한 조정은 `iaas_exec_common.TMP_ROOT` 를 R1 전용 임시 루트로 메모리 내 리다이렉트한 것(구 v1.0.0 임시 루트는 타 트랙 공간이어서 쓰기 금지). v1.0.0 30파일 before/after SHA-256 동일(`v100_source_unchanged=true`).

| 반례 | v1.0.0 실제 관찰 (재현 결과) | 재현 |
|---|---|---|
| EL-01 승인 만료 후 AUTHORIZED 재개 | `BEFORE_APPROVAL_CONSUMPTION` 킬(state `AUTHORIZED`) 후 만료 시점(승인+120s) 재개 → 자식 1개 실행, `COMPLETED` | true |
| EL-01 승인 파일 변조 후 재개 | `approval.json` 변조 후 재개 → 자식 1개 실행, `COMPLETED` (원장 해시 대조 없음) | true |
| EL-02 소유권 없는 dispatch 분기 | state `DISPATCH_MARKED`(타 소유자)에서 `_execute_from_dispatch(skip_consume=True)` 호출 → 자식 1개 생성 | true |
| EL-02 동시 재개 관측 | 3프로세스 동시 재개: 최종 `EXECUTION_UNCERTAIN`, 원장 자식 이벤트 0, 소비 1 — 한 워커는 `INVALID_TRANSITION:EXECUTION_UNCERTAIN->RUNNING` 오류(독립 스폰 관측 수단 없음) | 관측 |
| EL-03 결과 변조 후 RESULT_CAPTURED 재개 | `result.json` 변조(관측 FAIL、verdict 변조) → 원장 `result_sha256` ≠ 현재 파일 해시인데도 `COMPLETED` 승격 | true |
| EL-04 불확실 증거 검증 생략 | `evidence_validation == {"ok": true, "issues": []}`(규칙 필드 없음, 검증기 미호출·하드코딩). v1.0 검증기는 변조된 `exit_code=0` 도 통과(추가 결함) | true |
| EL-04 완료 선기록 | 증거 생성 `OSError` 주입 시 원장은 `COMPLETED` 인데 `evidence.json` 부재 | true |
| EL-05 고정 0 리터럴 | `run_all_tests.py`: `external_writes_outside_allowed_roots: 0`, `automatic_retries: 0`, `additional_charge_microusd: 0` / `ex08_pipeline.py`: `write_outside_allowlist_violations: 0` / `resource-usage.json`·증거 샘플 모두 고정 0 | true |
| EL-06 부분 스냅샷·복구 재독 | result `snapshot_before` 키 `{file_count, aggregate_sha256}` 뿐 → 전체 스냅샷과 비교 시 `identical=false`, `added=112`(파일 추가로 오분류). 원장에 `snapshot_before_*` 컬럼 없음, 코드 `snap_before = self.snapshot_before_cache or C.frozen_baseline_snapshot()` (복구 시점 재독 fallback) | true |
| EL-07 판정 혼합 | 체크 1건 FAIL 포함 유효 JSON·exit 0 → `verdict == "PASS"` / supervisor `except ChildProcessError` → `NORMAL_EXIT_0`, `exit_code 0` / `final_trust_verdict` 필드 자체 없음 / EX-09 S7: 비교기 exit 0 + EX-03 BLOCK 1 인데 결합 판정 없음 | true |
| EL-08 E2E `--no-out`·의존성 | `--no-out` 블록(4043~4051행) 출력 키 11개, `"checks": summary["total"]` 정수(109건 배열 없음). 승인 초안 E2E 명령 `--no-out` 사용. 이전 버전 의존성 4디렉터리(26파일) 존재·112 동결 미포함, 하네스 참조 확인 | true |

---

## 3. EL-01~EL-08 교정 전/후

| ID | 감사 지적 (전) | R1 교정 (후) | 검증 시험 (PASS) |
|---|---|---|---|
| **R1-01 / EL-01** | `AUTHORIZED` 재개가 `_validate_inputs()` 를 건너뛰어 만료·변조·취소를 재검증하지 않음 | 신규·재개의 **동일 실행 직전 게이트 `_common_gate`**: 원장 최초 기록 해시(승인 파일·연결 레코드 core·추가 반례 등록부·명령 핀·후보·fixture) vs 현재 파일 대조 + EX-01 만료/상태/금지/핀 전체 재평가 + EX-02·EX-03·EX-05 + 취소 마커. 이미 소비한 승인은 재소비하지 않지만 소비 사실을 영구 허가로 해석하지 않음(소비 후 변조도 차단). 불일치·만료·미확인 시 자식 생성 전 `BLOCKED` + 증거 기록 | `TCR-01-EXPIRED_ON_RESUME_BLOCKED`, `TCR-01-APPROVAL_MODIFIED_ON_RESUME_BLOCKED`, `TCR-01-CONSUMED_APPROVAL_NOT_PERMANENT_PERMISSION`, `TCR-01-AUTHORIZATION_MODIFIED_ON_RESUME_BLOCKED`, `TCR-01-REGISTRY_MODIFIED_ON_RESUME_BLOCKED`, `TCR-01-CANCELLED_ON_RESUME_BLOCKED`, `TCR-01-APPROVAL_REJECTED_ON_RESUME_BLOCKED`, `EX08-GATE-*` 5건 |
| **R1-02 / EL-02** | 단일 소비와 실제 단일 dispatch 분리, `state != AUTHORIZED` 면 `mark_dispatch` 생략하고 자식 생성 | `acquire_dispatch(owner_token)` **원자적 소유권**(BEGIN IMMEDIATE, state=AUTHORIZED + 소비 완료 + 토큰 NULL 조건부 UPDATE, 단일 승자). 소유권 실패 경로는 원장 무변경·자식 0으로 즉시 종료(`DISPATCH_NOT_OWNED`). `mark_running`/`capture_result` 도 토큰 일치 요구, `on_spawn` 거부 시 supervisor 가 fork 자식 즉시 SIGKILL. **독립 자식 관찰** `spawn_receipts.jsonl`(pid, 토큰, `/proc/<pid>` 스폰 시점 존재, append-only)을 원장 `CHILD_SPAWNED` 이벤트와 분리 기록. 동일 실행 ID 동시 재개 4프로세스 → 실제 자식 1(원장 이벤트 1·영수증 1·소비 1·완료 1). 복구 시 원 실행자 생존(`/proc` 관찰)이면 takeover 거부(`EXECUTOR_ACTIVE_NO_TAKEOVER`)·상태 무변경, 죽었으면 `EXECUTION_UNCERTAIN`·자동 재실행 0. **원장 위치 정책 문서화**: 실제 실행 원장은 실행별 임시 폴더 비종속·독립 실행자 소유 영속 위치(`ledger_location_policy`, EX-10 초안 §6) | `TCR-02-CONCURRENT_RESUME_SINGLE_CHILD`, `TCR-02-DISPATCH_OWNERSHIP_NOT_ACQUIRED_NO_CHILD`, `TCR-02-EXECUTOR_ALIVE_REFUSES_TAKEOVER`, `TCR-02-INDEPENDENT_SPAWN_RECEIPT_OBSERVED`, `EX04-CONCURRENCY-SINGLE_CONSUMPTION`, `EX08-FAULT-*` 12경계 |
| **R1-03 / EL-03** | `RESULT_CAPTURED` 재개·`VERIFIED`·`COMPLETED` 증거 재생성에 원장 최초 `result_sha256` 대조 없음 | 원장 `capture_result` 가 path·sha·execution_id·approval_id **불변 최초 기록**. 모든 재개·증거 재생성 경로에서 현재 파일 SHA-256·경로·실행 ID·승인 ID 를 원장 원본과 필수 대조(`result_integrity`). 불일치·누락·손상 시 완료 승격 금지(`BLOCKED`), 원본/변조 파일 보존 + 불일치 증거 기록(`result_integrity_mismatch_preserved=true`), 자동 재실행 0. `mark_verified(bound_result_sha256)`·`complete()` 가 원장 결과 SHA·증거 파일 SHA 일치 강제. `COMPLETED` 증거 재생성은 결과 바인딩 대조 통과 후에만(실패 시 `ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED` + 불일치 증거 별도 보존), 증거 파일 변조는 덮어쓰지 않고 탐지 | `TCR-03-RESULT_TAMPERED_AFTER_CAPTURE_BLOCKED`, `TCR-03-RESULT_MISSING_ON_RESUME_BLOCKED`, `TCR-03-RESULT_CORRUPT_ON_RESUME_BLOCKED`, `TCR-03-VERIFIED_STATE_RESULT_MISMATCH_BLOCKED`, `TCR-03-COMPLETED_EVIDENCE_REGENERATION_BOUND_TO_LEDGER`, `TCR-03-COMPLETED_REGEN_TAMPERED_RESULT_REFUSED`, `TCR-03-COMPLETED_EVIDENCE_TAMPERED_DETECTED`, `EX04-RESULT_PERSISTENCE_FAILURE_TO_UNCERTAIN` |
| **R1-04 / EL-04** | 불확실 증거 검증 `{"ok": True}` 우회, `complete()` 가 증거보다 먼저 | 우회 제거. **불확실 전용 규칙 `UNCERTAIN_DEDICATED_RULE_V1`**(자식 상태 미관측: `spawned=null/False` + exit/signal/wall 전부 null + 리소스 미관측 + 결과 미영속; 자식 종료·결과 미영속: 종료 상태 회계 필수 + 결과 미영속; 공통으로 result_parse/integrity/comparison/additional = NOT_RUN/UNCONFIRMED, evidence=UNCONFIRMED, final=UNCONFIRMED, 모든 미검증 항목 `unverified_items` 에 NOT_RUN/UNCONFIRMED 표기, 기존 우회 형태 거부). 표준 검증기는 불확실 증거를 거부. **완료 순서**: 결과 무결성·스냅샷 복원→`VERIFIED`→최종 스냅샷→증거 영속→읽기 재검증(증거 attestation 필수)→원장 증거 SHA 기록→`COMPLETED`. `ledger.complete()` 는 기록된 증거 SHA·파일 존재·파일 SHA 일치 없이는 거부. 신규 fault 경계 4개(`AFTER_VERIFIED`, `DURING_EVIDENCE_GENERATION`, `AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD`, `AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE`) SIGKILL 후 재개 전부 증거 기록·검증 후 `COMPLETED`. 증거 검증 실패·쓰기 실패 주입 시 `COMPLETED` 전이 0 | `TCR-04-UNCERTAIN_DEDICATED_RULE_NO_BYPASS`, `TCR-04-EVIDENCE_VALIDATION_FAILURE_BLOCKS_COMPLETE`, `TCR-04-EVIDENCE_WRITE_FAILURE_BLOCKS_COMPLETE`, `TCR-04-COMPLETE_REQUIRES_RECORDED_EVIDENCE_FILE_SHA`, `TCR-04-VERIFIED_CORRUPT_EVIDENCE_BLOCKS_COMPLETION`, `EX08-FAULT-AFTER_VERIFIED/DURING_EVIDENCE_GENERATION/AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD/AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE` |
| **R1-05 / EL-05** | 외부 쓰기 0·재시도 0·비용 $0 이 고정 리터럴 | R1 소스에서 4개 레거시 고정 0 리터럴 0건(정적 검증). `policy_limit`·`observed_value`·`observation_method`·`coverage` 4필드 분리(`resource-usage.json`·`observation-metrics.json`·증거 `boundary_observation.write_observation`). **허용 경로 쓰기**(`allowed_root_writes=244`, `allowed_root_write_bytes=782,244`, tmp 237/out 7) 와 **거부된 쓰기 시도**(`refused_write_attempts=3`) 분리 관측, **`outside_allowed_roots_writes` observed_value = `null`**(OS 전수 감사 미실시), **`additional_charge_microusd` observed_value = `null`**(실제 청구 미관측; 정책 한도 0과 분리), `automatic_retries` 는 계기 카운터(0, 재시도 코드 경로 없음). 앱 내부 관측과 OS 커널 강제(`RLIMIT_FSIZE=0`, 자식 단위) 구분 | `TCR-05-NO_FIXED_ZERO_LITERALS_IN_R1`, `TCR-05-WRITE_TELEMETRY_SEPARATE_AND_UNOBSERVED_NULL`, `TCR-05-EVIDENCE_STRUCTURED_WRITE_OBSERVATION`, `GLOBAL-OBSERVATION-STRUCTURED-NULL-UNOBSERVED` |
| **R1-06 / EL-06** | result 에 파일 수+aggregate 만 저장(부분), 복구 시 현재 상태 재독 fallback | dispatch **이전**에 실행별 전체 기준선 스냅샷(112파일 개별 목록 포함) `snapshot_before.json` 영속화 + 파일 SHA·건수·aggregate 를 원장 불변 기록(`record_snapshot_before`). 재개 시 **원장에 연결된 그 파일만 복원**(현재 상태 재독 없음). 복원 불가(파일 누락·SHA 불일치·부분/손상) → `SNAPSHOT_UNCONFIRMED_BLOCKED`·자식 0·최종 `UNCONFIRMED`. 부분 스냅샷과 전체 스냅샷 비교는 `identical=None`·`UNCONFIRMED_PARTIAL_SNAPSHOT`(boolean True/False 금지). 최종 스냅샷 전체vs전체 비교에서 변경·누락·추가 감지 시 신뢰 완료 차단(`FROZEN_BASELINE_CHANGED_TRUSTED_COMPLETION_BLOCKED`) | `TCR-06-PRE_DISPATCH_SNAPSHOT_PERSISTED_PER_FILE`, `TCR-06-RESUME_RESTORES_PERSISTED_PRE_DISPATCH_SNAPSHOT`, `TCR-06-SNAPSHOT_UNRESTORABLE_UNCONFIRMED_NO_CHILD`, `TCR-06-PARTIAL_SNAPSHOT_COMPARISON_SEPARATED_UNCONFIRMED`, `TCR-06-FROZEN_CHANGE_BLOCKS_TRUSTED_COMPLETION`, `TCR-06-COMPLETED_REGENERATION_REQUIRES_RESTORABLE_SNAPSHOT` |
| **R1-07 / EL-07** | 프로세스 성공=감사 PASS 혼합, `ChildProcessError`→0 대체, EX-03 BLOCK vs 비교기 exit 0 미결합 | 증거 `verdicts` **7단 독립 판정**(process_status, result_parse_status, result_integrity_status, comparison_status, additional_case_status, evidence_status, final_trust_verdict). 결합 규칙 `BLOCK > FAIL > UNCONFIRMED > NOT_RUN > PASS`, **`final_trust_verdict=PASS` 는 6성분 전부 PASS 일 때만**(검증기가 마스킹 위반 탐지). supervisor `ChildProcessError`→`UNKNOWN_TERMINATION`·`exit_code=None`·`wait_status_observed=False`. 실제 감사 실패 반례 end-to-end: 유효 JSON·exit 0 이어도 FAIL 체크→final `FAIL`, 누락 ID→`FAIL`(MISSING_ID), 중복 ID→`FAIL`(DUPLICATE_ID), 미등록 추가 결과→`BLOCK`(UNREGISTERED_ADDITIONAL_RESULT_BLOCK). EX-09 S7(비교기 exit 0 + EX-03 BLOCK 1)→결합 최종 `BLOCK`(≠PASS). 레거시 `verdict`(프로세스 분류)와 최종 판정 분리 표기 | `TCR-07-SEVEN_VERDICTS_NORMAL_ALL_PASS`, `TCR-07-SUCCESS_CANNOT_MASK_FAILURE_AND_EX03_BLOCK_CONFLICT`, `TCR-07-INTERNAL_FAIL_CHECK`, `TCR-07-MISSING_FIXED_ID`, `TCR-07-DUPLICATE_FIXED_ID`, `TCR-07-UNREGISTERED_ADDITIONAL_BLOCK`, `TCR-07-SUPERVISOR_CHILD_PROCESS_ERROR_NOT_ZERO`, `TCR-07-PROCESS_PARSE_VERDICTS_INDEPENDENT`, `EX09-R1-CONFLICT-FINAL-VERDICT-NOT-PASS` |
| **R1-08 / EL-08** | E2E `--no-out` count-only, 이전 버전 의존성 112 밖, TR-GATE 전부 실행 전 확인 순환 | `el08-readonly-analysis.json` + EX-10 초안 갱신·TR-GATE `PRE / CONTROLLED RUN / POST` 분리 초안(초안만, Gate 승격·권한 확대 0). 상세 §4 | `TCR-08-E2E_NO_OUT_COUNTS_ONLY_CONTRACT`, `TCR-08-LEGACY_DEPENDENCY_INVENTORY_PINNED`, `TCR-08-TRGATE_PHASE_SPLIT_AND_LEDGER_POLICY_DRAFT`, `EX10-01~04` |

---

## 4. EL-08 읽기 전용 분석 요약

### 4.1 EL-08A E2E v0.1.2 `--no-out` (원본 무수정, SHA-256 `783184f9…a77d03`)
- `e2e_integration_tests.py` 4043~4051행 `if args.no_out:` 블록 출력 키 11개: `checks, pass, fail, exit_code, integrity_ok, regression_24, new_counterexamples, recovery_final, fault_points_all_match, recovery_matrix_all_match, simulated_fail_present`.
- **`"checks": summary["total"]` = 시험 개수 정수**이며 개별 109건 ID 배열(`CHECKS`)·상세 근거·fault point/recovery matrix 전문·trace 전문·산출물 readback 은 출력하지 않는다(`contains_checks_array=false`, `prints_individual_test_ids=false` 확인).
- 상세 결과는 `--no-out` 없이 실행할 때만 `HERE/test-results.json`, `e2e-trace.json`, `fault-point-results.json`, `recovery-invariant-results.json` 에 쓰이나 HERE 는 동결 원본 폴더이고 정책 `temp_area.root=/workspace/.tmp/iaas_offline_e2e_01`(이전 트랙 임시 루트, 정책 파일 SHA-256 `d442cac9…4a4d6e`) 이 하드코딩이다.
- 수집 계약 제안(모두 **미검증 제안**, 제품 실행 금지로 실측 불가):
  - **A** OS mount-namespace remap(unshare -m bind): 출력 4경로 + 정책 temp root 만 승인 R1 전용 영역으로 bind-mount 후 `--no-out` 없이 실행해 `checks[]` 109건 상세 수집. 요건: namespace 권한 확인(UNCONFIRMED), 실행 전 원본 산출물 4종 SHA-256 기록·후 무변경 대조, CONTROLLED RUN 별도 hk 승인.
  - **B** 승인된 별도 wrapper(경로 remap 계층): 동결 원본 무수정, wrapper 별도 설계·해시 핀·승인.
  - **C** `--no-out` 요약만 수용: **부적격(REJECTED_INSUFFICIENT_FOR_INDEPENDENT_COMPARISON)** — 독립 비교 입력 109건 ID 확보 불가.
- EX-10 초안의 E2E 명령 초안에서 `--no-out` 제거, `detail_collection_status = BLOCKED_NO_DETAILED_RESULTS_WITH_NO_OUT` 명시. Runtime 은 stdout 에 `checks` 배열이 있어 상세 수집 가능, Adapter/Mailbox 는 `--out`/`--results` 지정 시 `checks[]` 수집 가능.

### 4.2 EL-08B 이전 버전 읽기 의존성 고정 목록 (26파일, 1,822,768B, 112 동결 미포함, 원본 무수정)
| 디렉터리 | 파일 수 | 바이트 | aggregate SHA-256 | 112 포함 |
|---|---:|---:|---|---|
| `iaas-exec-adapter-v010` | 6 | 183,449 | `e9a1c6f919613915e0609c495031d4af94e072b24291d38b6549a9c395e16704` | false |
| `iaas-mailbox-offline-v010` | 6 | 290,911 | `ae3aab496a3c078d9e2417a03f0c8f8eb785e14f099ac40d41c5ad1ea5e995b8` | false |
| `iaas-mailbox-offline-v011` | 7 | 622,360 | `4f3cd661fdcb70fc49e16c844567035dfa7af70d2b020a3a275d8c19a45d8c4f` | false |
| `iaas-mailbox-offline-v012` | 7 | 726,048 | `9dd0bb382aa501e515fe674e679c80d0a6a44c0385da29e8010279b8119b8af6` | false |

참조 근거: `iaas-exec-adapter-v011/exec_adapter_tests.py`(V010 기본 경로 + `load_v010()` → `iaas-exec-adapter-v010/exec_adapter.py` read-only import), `iaas-mailbox-offline-v013/mailbox_tests.py`(V010/V011/V012 상수 → 각 `durable_mailbox.py` read-only load). 파일별 SHA-256 26건 전문은 `el08-readonly-analysis.json` → `legacy_dependency_inventory.dirs[*].files`.

### 4.3 EL-08C TR-GATE 확인 시점 분리 초안 (문서만)
| 단계 | 목적 | 실제 후보 실행 | 자동 승인 |
|---|---|---|---|
| `PRE` | 독립 실행자·권한·격리·입력·관측 기능 준비 확인 | `FORBIDDEN` | false |
| `CONTROLLED RUN` | 별도 hk 승인 아래 제한된 실제 계측·검증 | `REQUIRES_SEPARATE_HK_APPROVAL` | false |
| `POST` | 실제 관측 결과·증거·내구성·독립성 최종 판정 | `EVALUATION_ONLY` | false |

5개 Gate 각각의 PRE/CONTROLLED RUN/POST 항목은 `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1.md` §5. **PRE 통과 ≠ Gate 완료**, **권한 확대 0**, **TR-GATE 상태 표기는 기존 `UNCONFIRMED` 유지(0/5)**.

---

## 5. EX-10 승인 초안 갱신 (R1-10)
- `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1.md` + `ex10-next-real-execution-approval-draft-r1.json`: 제안 단위 `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`, 상태 **`NOT_READY` / `BLOCKED`**, 4후보 663건(296/128/130/109) 순차, aggregate 핀 일치.
- 갱신: E2E 명령 초안에서 `--no-out` 제거 + 상세 수집 차단 명시, 후보별 `detail_result_available/detail_result_source/legacy_read_dependencies`, EL-08 의존성 고정 표, TR-GATE 단계 배치, `ledger_location_policy`(`EXECUTION_LEDGER_MUST_NOT_BE_EPHEMERAL_PER_EXECUTION_TEMP`, `BLOCKED_UNTIL_DURABLE_LOCATION_APPROVED`), 열린 차단 항목 10건(`EX10-OPEN-08` E2E 상세 수집 계약, `EX10-OPEN-09` 의존성 26파일 보호 범위 승인, `EX10-OPEN-10` 원장 영속 위치).
- 승인 레코드 템플릿(v1.1 구조 만족·`fixture_only=false`·`approval_status=REQUESTED`)은 계층이 `NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER` 로 항상 거부(실행 권한 0).

---

## 6. 보존 142파일 SHA-256 검증 (`frozen-baseline-142-sha256.json`)
| 구분 | 파일 수 | aggregate SHA-256 (작업 전=후) | 변화 |
|---|---:|---|---|
| 동결 112파일(제품 68 + 검증도구 44) | 112 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` | 변경 0 · 누락 0 · 추가 0 |
| 실행 계층 v1.0.0 원본 30파일 (`downloads/iaas-execution-layer-01/`, 533,408B) | 30 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` | 변경 0 · 누락 0 · 추가 0 |
| **합계** | **142** | 두 aggregate 모두 핀 일치 | `protected_142_unchanged=true` |

- 전 과정 `python3 -I -B -S`·바이트코드 쓰기 0: 산출물 폴더·동결 11디렉터리·v1.0.0 폴더에 `__pycache__`/`*.pyc` 0.
- `track-c-r1-baseline-pins.json` SHA-256 `0fc49ce7…438fd` 무변경·`approved_execution_ids=[]` 유지, 빈 `independent-additional-cases.json` 무변경, ENV-V 배포 후보 299,948B 무변경(112 스냅샷에 포함, EX09 Track B 읽기 전용 재사용 입력 16파일 전후 동일).

---

## 7. 시험 집계 (R1-09)

### 7.1 전체 125건 — 125 PASS / 0 FAIL
| 그룹 | 건수 | PASS | FAIL | 비고 |
|---|---:|---:|---:|---|
| EX-01 | 7 | 7 | 0 | v1.0.0 회귀 (EX01-01~07) |
| EX-02 | 5 | 5 | 0 | 회귀 (EX02-01~05) |
| EX-03 | 5 | 5 | 0 | 회귀 (EX03-01~05) |
| EX-04 | 7 | 7 | 0 | 회귀 5 + 동시 소비 + 11상태 |
| EX-05 | 2 | 2 | 0 | 회귀 (EX05-01~02) |
| EX-06 | 7 | 7 | 0 | 회귀 자식 시나리오 7종 |
| EX-07 | 2 | 2 | 0 | 회귀 샘플 2종 (아래 §7.2 기대값 1건 정정) |
| EX-08 | 18 | 18 | 0 | 회귀 장애 8 + 신규 경계 4 + 요약 1 + 게이트 음성 5 = 18 |
| EX-09 | 18 | 18 | 0 | 회귀 17 + **신규** `EX09-R1-CONFLICT-FINAL-VERDICT-NOT-PASS` |
| EX-10 | 4 | 4 | 0 | 회귀 (EX10-01~04), R1 초안 기준 |
| **R1-COMPOUND (신규)** | **43** | **43** | **0** | TCR-01~08 (§7.3) |
| GLOBAL | 7 | 7 | 0 | 회귀 4 + **신규** v100 30 무변경 / 74회귀 핀 / 구조화 관측 |

- **기존 74건 회귀 핀**: v1.0.0 `test-results.json` 의 74개 시험 ID 전부 R1 에서 동일 ID 로 존재·PASS(`missing_ids=[]`, `failed_regression_ids=[]`, `all_present_and_passed=true`). v1.0.0 소스는 읽기만 함.
- **기대값 1건 정정(EL-04 순서 교정의 직접 결과)**: `EX07-EVIDENCE-SAMPLE-NORMAL` 의 `state_transitions` 길이 8→7. 증거가 **`COMPLETED` 전이보다 먼저** 영속화·검증·기록되도록 순서를 바꾼 결과, 증거 내부 전이 목록은 `VERIFIED` 까지 7건이고 `COMPLETED` 전이는 증거 SHA 원장 기록 뒤 추가된다(목적: 정상 증거 유효·마커·인과사슬·전이 이력 유지). 최종 원장 전이는 8건(`COMPLETED` 포함)이며 fault 매트릭스에서 매번 확인된다.

### 7.2 장애 경계 12개(SIGKILL) 매트릭스 — 위반 0
| 경계 | 킬 직후 상태 | 재개 결과 | 자식 수(원장/영수증) | 소비 |
|---|---|---|---:|---:|
| `BEFORE_APPROVAL_CONSUMPTION` (v1.0) | AUTHORIZED | COMPLETED | 1/1 | 1 |
| `AFTER_APPROVAL_CONSUMED` (v1.0) | AUTHORIZED | COMPLETED | 1/1 | 1 |
| `AFTER_DISPATCH_MARKED` (v1.0) | DISPATCH_MARKED | EXECUTION_UNCERTAIN (자동 재실행 0) | 0/0 | 1 |
| `AFTER_CHILD_STARTED` (v1.0) | RUNNING | EXECUTION_UNCERTAIN (PDEATHSIG 고아 종료) | 1/1 | 1 |
| `AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST` (v1.0) | RUNNING | EXECUTION_UNCERTAIN | 1/1 | 1 |
| `AFTER_RESULT_PERSISTED` (v1.0) | RESULT_CAPTURED | COMPLETED | 1/1 | 1 |
| `BEFORE_VERIFIER_CALL` (v1.0) | RESULT_CAPTURED | COMPLETED | 1/1 | 1 |
| **`AFTER_VERIFIED` (신규)** | VERIFIED | COMPLETED (스냅샷 복원·증거 검증·SHA 원장 기록) | 1/1 | 1 |
| **`DURING_EVIDENCE_GENERATION` (신규)** | VERIFIED (증거 파일 존재·원장 미기록) | COMPLETED | 1/1 | 1 |
| **`AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD` (신규)** | VERIFIED | COMPLETED | 1/1 | 1 |
| **`AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE` (신규)** | VERIFIED (증거 기록됨) | COMPLETED (기존 증거 재사용·재기록 없음) | 1/1 | 1 |
| `AFTER_FINAL_COMPLETED` (v1.0) | COMPLETED | RESUME_REFUSED `ALREADY_COMPLETED_NO_REEXEC` | 1/1 | 1 |

공통 확인: 승인 중복 소비 0 · 불확실 자동 재실행 0 · 완료 후 중복 실행 0 · 원장·증거 소실 0 · 동결 변경 0 · 미관측 정상값 대체 0 · `ledger.verify_integrity()` PASS · 재개 완료 경계의 `final_trust_verdict=PASS`·`snapshot_before.status=FULL_RESTORED_VALIDATED`·`snapshot_compare.rule=FULL_VS_FULL(identical=true)`·`ledger.evidence_sha256 == SHA256(evidence.json)`.

### 7.3 신규 복합 반례 43건(TCR-01~08) 전부 PASS
- **EL-01 (7)**: 만료 재개 차단, 승인 파일 변조(미소비/소비 후 모두) 차단, 연결 레코드 변조 차단, 등록부 변조 차단, 취소 마커 차단, 승인 상태 REJECTED 차단.
- **EL-02 (4)**: 동일 실행 ID 동시 재개 4프로세스→자식 1·소비 1·완료 1, 소유권 없는 dispatch 분기→자식 0·상태 무변경, 원 실행자 생존 시 takeover 거부, 독립 스폰 영수증(pid·토큰·/proc 존재) 일치.
- **EL-03 (7)**: 캡처 후 결과 변조/삭제/손상 차단·원본 보존, VERIFIED 상태 변조 차단, COMPLETED 증거 재생성 결과 바인딩 대조 통과/변조 시 거부+불일치 증거 보존, 증거 변조 탐지.
- **EL-04 (5)**: 불확실 전용 규칙(우회 거부·변조 거부·기존 우회 형태 거부), 증거 검증 실패/쓰기 실패 시 COMPLETED 0, `complete()` 증거 기록·파일·SHA 강제, VERIFIED 증거 손상 차단.
- **EL-05 (3)**: 고정 0 리터럴 0건(v1.0 대비), 쓰기 텔레메트리 분리·미관측 null, 증거 구조화 쓰기 관측.
- **EL-06 (6)**: dispatch 전 전체 스냅샷 영속·원장 연결, 재개 시 영속 스냅샷 복원(킬 이전 캡처 시각), 복원 불가(변조/누락) UNCONFIRMED·자식 0, 부분vs전체 비교 UNCONFIRMED, 동결 변경 시 신뢰 완료 차단, COMPLETED 재생성 스냅샷 복원 필수.
- **EL-07 (8)**: 정상 7단 전부 PASS, 마스킹 금지+EX-03 BLOCK 결합, 내부 FAIL 체크/누락 ID/중복 ID/미등록 추가 결과 end-to-end 차단, supervisor ChildProcessError→UNKNOWN_TERMINATION, 프로세스·파싱 판정 독립(exit1: process FAIL·parse PASS).
- **EL-08 (3)**: E2E `--no-out` 계약 static 검증, 의존성 26파일 고정 인벤토리, TR-GATE 단계 분리·원장 정책 초안.

---

## 8. 자원·관측 실측 (전용 임시 루트 `/workspace/.tmp/iaas_execution_layer_r1/`)
| 지표 | 정책 한도 | 관측값 | 관측 방법 | 커버리지 |
|---|---:|---:|---|---|
| 임시 파일 최대 | 30 | **19** | 인앱 샘플러 5ms (8,696회 샘플) | 샘플링(연속 아님) |
| 임시 용량 최대 | 50,000,000B | **419,792B** | 동일 | 샘플링 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 정리 후 자체 임시 루트 전체 순회 | 자체 루트 전수 |
| 시험 시간(전체 1회) | 300s(합성) / 600s(Job) | **45.36s** | monotonic clock | 전체 실행 wall |
| 허용 경로 쓰기(러너 프로세스) | 허용 루트만 | **244회 / 782,244B** (tmp 237 / out 7) | 인앱 `safe_write_bytes` 카운터 | 인앱 텔레메트리만(자식 프로세스는 별도 프로세스 카운터로 증거에 기록) |
| 거부된 쓰기 시도 | 0 | **3회**(테스트가 유발한 allowlist 밖 쓰기: `/tmp`·상위 폴더·동결 폴더 등) | `WriteBoundaryError` 카운터 | 인앱 |
| 허용 루트 밖 쓰기(OS 전수) | 0 | **null (미관측)** | OS 수준 파일시스템 감사 미실시 | 미관측 |
| 자동 재시도 | 0 | 0 (계기 카운터; 재시도 코드 경로 없음) | 인앱 카운터 | 인앱 |
| 추가 비용(실제 청구) | 0 | **null (미관측)** | 오프라인 청구 피드 없음 | 미관측 |
| 자식 쓰기 차단 | `RLIMIT_FSIZE=0` | 합성 `write_violation` 자식 1회 차단 관측 | 커널 rlimit | 자식 단위만, FS 전수 감사 아님 |

- 자동 재시도 0·추가 비용 없음은 **정책 한도이자 제출 기록**이며 실제 청구·OS 전수 감사 관측으로 승격하지 않는다(관측값 `null`).
- 전 기간 외부 네트워크·설치·GitHub·Actions·외부 AI·Codex·운영 DB·DATA-5·D-03 접촉 0. 실제 제품 663건 실행 0, E2E v0.1.3 개발 0, 실제 승인/인증 발급 0.

---

## 9. 미확인 / 차단 항목 (기계시험 PASS와 별개 — 실제 검증으로 승격 금지)
1. **TR-GATE-01~05 0/5** — 실행자 독립성·실메모리 코드 동일성·실제 승인 진본성·실후보 자원 관측·Mailbox 내구성·인증/권한. PRE/CONTROLLED RUN/POST 배치 초안만 정리, Gate 승격·권한 확대 없음.
2. **OS 수준 동결 원본 읽기 전용 강제 미입증** — 부모 allowlist + 자식 `RLIMIT_FSIZE=0` + 전후 스냅샷만. 프로세스 수 제한은 관측만.
3. **EL-08A E2E v0.1.2 109건 상세 결과 수집 계약 미확정** — `--no-out` 은 counts only. namespace remap(옵션 A)/승인 wrapper(옵션 B) 는 미검증 제안이며 실제 제품 실행 금지로 실측하지 않았다. E2E 후보 실행 차단.
4. **EL-08B 이전 버전 의존성 26파일 보호 범위 승인 필요** — 목록·해시 고정만 완료(원본 무수정). 실제 실행 스냅샷 보호 범위에 포함할지 hk 승인 필요.
5. **EL-02 원장 영속 위치 승인 필요** — 실제 실행 원장은 실행별 임시 폴더 비종속·독립 실행자 소유 영속 위치여야 한다(정책 문서화만, 위치 미확정).
6. **OS 수준 외부 쓰기 전수 관측·실제 청구 관측은 `null`(미관측)** — 인앱 텔레메트리·샘플링만 존재.
7. **합성 결과 경계** — 모든 산출물 `fixture_only=true`, `independent_execution=false`, `real_candidate_executed=false`. 합성 125건 PASS 는 제품 663건 또는 독립 검증에 합산하지 않는다. 실제 663건 독립 실행 `NOT_RUN`.
8. **남은 실제 실행 차단 항목 10건**(EX-10 초안 §7): TR-GATE, OS 강제, Mailbox/E2E temp root remap, 출력 경로 강제, Runtime 자원 재관측, 독립 실행자 지정, hk 실제 승인 레코드 발급, E2E 상세 수집 계약, 의존성 보호 범위, 원장 영속 위치.

---

## 10. 경계 준수 진술
- 보존 대상 142파일(동결 112 + v1.0.0 원본 30): 작업 전/후 개별 SHA-256 전수 대조 결과 변경·누락·추가 0.
- 모든 Python 실행 `python3 -I -B -S`, `shell=False`, stdout/stderr 메모리 수집, 바이트코드 쓰기 0, `/tmp` 쓰기 0, 타 트랙 임시 공간 쓰기 0(교정 전 재현은 v1.0.0 `TMP_ROOT` 를 R1 전용 루트로 메모리 내 리다이렉트).
- 전용 임시 루트 한도(30파일/50,000,000B) 준수, 정리 후 잔여 0.
- 자원/비용/외부/실행 금지 경계 전부 준수(§8). 자동 재시도 0, 추가 비용 $0(정책 기준, 실제 청구 미관측).
