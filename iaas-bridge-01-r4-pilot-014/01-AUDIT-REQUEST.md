# 01 — IAAS 실제 실행 브릿지 R4 (`IAAS-REAL-EXECUTION-BRIDGE-01-R4`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R4-PILOT-014`)

- 케이스 ID: `IAAS-BRIDGE-01-R4-PILOT-014` · 파일럿 ID: `IAAS-BRIDGE-01-R4-PILOT-014` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R4` — Astra Handover v14.3 (`FAIL — LIMITED R4 REMEDIATION REQUIRED`, `REB4-N01~N06` + `REB4-OBS-01~02`) 대응 `R4-A~R4-G` 일괄 교정 + 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인(R4) **35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R4` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.3**, `IAAS-BRIDGE-01-R4-PILOT-014` 이전 라운드 = `IAAS-BRIDGE-01-R3-PILOT-013` Round 4 판정 **`FAIL — LIMITED R4 REMEDIATION REQUIRED`** — 선행 9건 중 `6 CLOSED`·`3 PARTIAL`, 신규 High 3건 `REB4-N01`·`N03`·`N06` · Medium 3건 `REB4-N02`·`N04`·`N05` · 비차단 관찰 2건 `REB4-OBS-01`·`REB4-OBS-02` · 신규 Critical 0건; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R3-PILOT-013-R4/reply-raw.txt`, 125,599B, 2,772행, SHA-256 `173c373a7f45a8f978a69b8058ddc2acbf9b6b18e2d2381416fe7b37a1083dfc`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R4 재검토(round 5)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#179141`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R4` 제한 교정 착수 (`REB4-N01~06` + `OBS-01~02`, 기존 693엔트리 보호, 완료 시 `Pilot-014` 자동 게시)", 카드 `#179137`) · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T04:54:15Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-6ae43789f9e33a5110c83b8666227e37` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r4/` **35파일**은 R4 산출물 **원본 바이트 그대로**입니다(`bridge-01-r4/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r4/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `168c6ab607967c41d6028732e1d30f0ca11fcf72`(현재 `main` HEAD = 직전 IAAS 게시물 `iaas-bridge-01-r3-pilot-013/`, 같은 `BRIDGE-01` 스레드 R3)입니다. 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.3(`IAAS-BRIDGE-01-R3-PILOT-013` Round 4 판정 **`FAIL — LIMITED R4 REMEDIATION REQUIRED`**)의 지적 **`REB4-N01~N06`**(High 3 · Medium 3)과 비차단 관찰 **`REB4-OBS-01~02`** 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R4`를 완료했습니다. 세부 교정(`R4-A~R4-G`)과 R4 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인이 지적의 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **최종 수용 확인의 영속성**(R4-A — `bridge_ledger.py` 스키마 `bridge-1-r4` append-only `final_acceptance` 테이블(execution_id PK·UPDATE/DELETE 트리거 차단), `confirm_final_acceptance()` 단일 트랜잭션으로 `FINAL_ACCEPTANCE_CONFIRMED` 이벤트와 행 함께 COMMIT, 해시 5종 바인딩·동일 해시 멱등·다른 해시 불변 충돌 거부, `recover()` COMPLETED 분기 확정 기록 있을 때만 `ALREADY_COMPLETED_REFUSE_RERUN`·없으면 `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`completion_accepted=false`·`auto_rerun_allowed=false`·승인 재사용 금지, `reopen_final_acceptance()` 확정 후 `REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED`, `verify_integrity()` 확정 기록 해시 재검증, 파이프라인 9e 확정 기록·복합 실패 fault 5종, 파일 기반 재시작 회복시험 FT-07~12), ② **일반 자식 실패 분기 영속 종결 확인**(R4-B — `bridge_pipeline._persistent_uncertain_termination()` 공통 처리 5분기: 자식 비정상 종료·결과 슬롯 부재·결과 읽기 실패·결과 JSON 파싱 실패·`capture_result` 실패, 실패 사건 기록 성공 여부 `failure_event_recorded` 분리, `EXECUTION_UNCERTAIN` 전이 시도·원장 재조회로 실제 확인된 경우에만 `explicitly_terminated=true`, 미확인 시 `explicitly_terminated=false`·`explicitly_terminated_unconfirmed=true`·`ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`, `auto_rerun_allowed=false`·`approval_reuse_allowed=false` 유지, `bridge_test_child.py` `exit_nonzero` 모드(rc 3), CF-01~04), ③ **PRE-A 항목별 관측 의미·원시 증거 결합**(R4-C — `bridge_phase_evidence.PRE_A_ITEM_OBSERVATION_CONTRACTS` 28개 항목 계약(`expected_metric`·`measurement_meaning`·`value_type`·`synthetic_measured_value`·`synthetic_raw_token`), `validate_observation_for_item()` — `ITEM_ID_NOT_IN_OBSERVATION_CONTRACT`·`METRIC_ITEM_CONTRACT_MISMATCH`·`MEASURED_VALUE_ITEM_CONTRACT_MISMATCH`·`CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`·`RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX`·`RAW_EVIDENCE_SHA256_INVALID`·`RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH`·`REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH`, `verify_pre_a_evidence()` 항목별 `item_id` 전달, PA-06~10), ④ **승인 연결과 PRE-B 시간 관계**(R4-D — `bridge_approval.check_phase_order()` `PRE_B_NOT_BEFORE_PRE_A_LINK`(PRE-B `performed_at_utc` ≥ link `linked_at_utc`) 추가·`order_proven` 차단 목록 반영, `bridge_phase_evidence.STAGE_TIME_RELATION_CONTRACT` 비감소 `>=` 정책·동일 시각은 append-only `stage_events` 순번 판정·필수 관계 4개(`PRE_A <= HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK <= PRE_B <= DISPATCH`), `phase.stage_order_contract.time_relation_contract`·`check_phase_order` 반환 `time_relation_contract` 동일 기록, TS-04~06), ⑤ **자동 재실행 허용 표현 정리**(R4-E — `bridge_supervisor.py` `auto_rerun_allowed=false` 상시, `execution_certainty`(관측 라벨)·`rerun_permission_source="LEDGER_AND_APPROVAL_POLICY_ONLY"`·`auto_rerun_denied_reason`·`approval_reuse_allowed=false` 분리, 정상·불확실·차단 모든 반환 동일, 원장 `recover()` 정책과 일치, AR-01~03), ⑥ **경로 검사와 실제 파일 기록의 파일 객체 보호**(R4-F — `bridge_output_guard.guarded_create_text()`/`guarded_create_bytes()`: `assert_write_target` 후 부모·대상 realpath 재확인 → `os.open(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW)` 전용 생성 → `verify_open_file_object(fd, validated_resolved)` (fstat 정규 파일·dev/ino 일치·`/proc/self/fd/{fd}` 링크 경로 일치) → 쓰기·`fsync`·크기 재확인, 기존 파일 `WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED` 거부, `guarded_replace_text()` 명시적 교체 전용, 후처리 스크립트 전부 전용 생성 전환, 보호 목록 R3 산출물·R3 임시 루트 추가(693 대상), OUT-07~09), ⑦ **종료 코드 계약·R3 시작 시각 정오표**(R4-G — `bridge_output_guard.EXIT_CODE_CONTRACT` rc 0=OK·rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락, 검사·쓰기 전)·rc 78=POLICY_DENIED(보호/비허용/prefix 혼동/심볼릭 이탈/traversal/기존 대상/파일 객체 불일치), OUT-10; `R3_START_TIME_ERRATA` 13:01:15 → 13:01:11 KST(R3 `test-results.json` `started_at_kst`·`test-log.txt` 첫 줄 13:01:11.408), R3 원본 무수정, 보고서 §8 정오표, POST-03), ⑧ **R4 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `execution_id=EXEC-SYNTH-TRIAL-R4`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `go_persistent_verification.ok=true`, 봉인·독립 비교 `all_match=true`), ⑨ **보존 693·사고 기록·경계**(693엔트리 / 32,075,796B `0/0/0`, 시험 구간 13:40:43~13:43:22 KST + 별도 사후 대조 `post-validation.json` 13:43:50 KST, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존 + R3/R4 신규 사고 0건, `d03_isolated`, 실제 제품 663건 0회), ⑩ **회귀·추적 정합성**(교정 전 반례 8/8, 전체 시험 190/190(기존 164 ID 전원 보존 + R4 신규 26), 기대값만 갱신 7건 `TR-02`·`RE-05`·`RI-09`·`TR-04`·`DEP-02`·`DEP-03`·`POST-01`, `trace-consistency-check.json` `all_consistent=true`, 요구 키 163개, 카운터 출처 4분류).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB4-N01`~`REB4-N06` + `REB4-OBS-01` + `REB4-OBS-02` = 8항목), `test_verification`(190 시험 재검증 집계), `pre_fix_repro_verification`(8건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R4-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R4 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER=NOT_READY`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r4-pilot-014/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r4-pilot-014/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r4/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r4-pilot-014/SHA256SUMS.txt` |

### 1.2 `bridge-01-r4/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R4` 35파일 (원본 그대로, 1,782,078B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r4-pilot-014/bridge-01-r4/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r4/00-BRIDGE-01-R4-REPORT.md` | 24,251 | `bc153f1a8931f03dfa16bf2b9b86d2a0b7480dfa5631ac573b3ff3922c82d631` | R4 종합 보고서 (REB4-N01~06 + OBS-01~02 대응표·R4-A~G·교정 전 재현 8/8·190/190·R4 합성 파이프라인·보존 693 0/0/0·사후 대조·§8 정오표·한계) |
| `bridge-01-r4/SHA256SUMS.txt` | 3,097 | `d1899f846b88b46f01edaaaf710e30adbbfe481a90d92952a4e6cca4e4b14474` | bridge-01-r4 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r4/bridge_approval.py` | 72,817 | `befce39fe2346d51e61ca1a4c87a58a5abdac7eeb2b6b2eb7d8284779a8c2d72` | R4-D 승인 검증기 (PRE_B_NOT_BEFORE_PRE_A_LINK·STAGE_TIME_RELATION_CONTRACT·order_proven·time_relation_contract) |
| `bridge-01-r4/bridge_boundary.py` | 20,982 | `18572f9a16f3494e5914fb1e59b2ec3c7a127fe11496048e1c1a30c903741022` | R4 출력/임시 루트·보호 목록 갱신 (R3 산출물·R3 임시 루트 포함, 693 대상) |
| `bridge-01-r4/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (변경 없음, 회귀 유지) |
| `bridge-01-r4/bridge_dependency_manifest.py` | 24,796 | `caa66da6eedbb97f3be959669a1c962c6688da49ca841a1a911c247e10e3c73b` | R4 의존성 매니페스트 빌더 (r4_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12) |
| `bridge-01-r4/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R2 코드 유지, 회귀 기준) |
| `bridge-01-r4/bridge_ledger.py` | 67,027 | `dd8bae3e3ed2092e7c77ccd299f1e676297bfc6542f28e184c5c6ffd0137857e` | R4-A 원장 (스키마 bridge-1-r4·append-only final_acceptance 테이블·confirm_final_acceptance·final_acceptance_state·reopen 확정 후 거부·recover 확정 기록 분기·verify_integrity) |
| `bridge-01-r4/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (변경 없음, 회귀 유지) |
| `bridge-01-r4/bridge_output_guard.py` | 22,642 | `b9d86c1b2e0f6e956dd3b58f21877d1c174d4d9691e5ac4589853e7b45295ad7` | R4-F/G 출력 루트 강제 가드 (guarded_create_text O_EXCL·verify_open_file_object dev/ino·guarded_replace_text·EXIT_CODE_CONTRACT 0/2/78·R3_START_TIME_ERRATA·R2 사고 기록) |
| `bridge-01-r4/bridge_phase_evidence.py` | 33,069 | `2b1759f40a28f496baa05d585383cad88ba17d6ee701231d50e5d118470d0780` | R4-C/D PRE-A 항목별 관측 계약 28·validate_observation_for_item·64-hex 강제·item-digest 결합·STAGE_TIME_RELATION_CONTRACT |
| `bridge-01-r4/bridge_pipeline.py` | 72,224 | `f7dfbb54ff82bc7d3176047a8b75261e6df15814f8e6ab55c94587d42e0bcfe3` | R4-A 9e 최종 수용 확정 기록·복합 실패 fault 5종, R4-B _persistent_uncertain_termination 공통 처리(5분기) |
| `bridge-01-r4/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (변경 없음, 회귀 유지) |
| `bridge-01-r4/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false 상시·execution_certainty·rerun_permission_source·approval_reuse_allowed=false |
| `bridge-01-r4/bridge_test_child.py` | 4,938 | `63d0d50ba6801bd04f905ad87fa19ad1ab37fbccd7f6d3847595f03ae8612a76` | 합성 시험 자식 (제품 아님, R4-B exit_nonzero 모드 rc 3 추가) |
| `bridge-01-r4/build_execution_dependency_manifest.py` | 2,069 | `e39aabb03bbdbc224c36a0b0cfbb419a345837b8596a2b3b9cae07c6b3121979` | R4 의존성 매니페스트 빌더·자기검증 (guarded_create_text 전용 생성) |
| `bridge-01-r4/capture_r4_preservation_snapshot.py` | 12,012 | `d92f9610e6938da54537c93c7a7355211aaa6c18aeedb8ea9ad0a41bfbc2a7d7` | R4 보존 스냅샷 캡처 스크립트 (693 엔트리, guarded_create_text) |
| `bridge-01-r4/compare_r4_preservation.py` | 9,737 | `feb0b7029e8d75d69d06e79cad214d2aabd76dc9e4780a75d9fd22ed14a4f336` | R4 보존 전후 대조 스크립트 (시험 구간 관측·observation_stage_separation·claim_scope) |
| `bridge-01-r4/emit_synthetic_trial_artifact.py` | 9,288 | `bef83fc52f04c898b286cdc87b3c2859001658ad707786d0b84c8095b91bdde5` | R4 합성 통합 1회 시험 산출물 생성 스크립트 (final_acceptance 확정 기록 포함) |
| `bridge-01-r4/execution-input-manifest.json` | 25,593 | `a43bf366be8baf83cd5c56c7bda17d13cc3c36dd0677022e5299112466a4e8e6` | R4 최신 실행 의존성 매니페스트 (schema reb.r4.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/429,161B, CB-FINAL 3집합, r3_dependency_relationship) |
| `bridge-01-r4/final-validation.json` | 10,569 | `1847505f64f9a15debf95eee0dface6e5fb48bf6caf0b7bc1b89a975099c6c8e` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 693 동일·시험 190/190·원본 20/20·R1 27/27·R2 31/31·R3 34/34, all_valid=true) |
| `bridge-01-r4/finalize_r4_validation.py` | 18,512 | `64d0231eee4e53c074ede14b13d1e2b9cf26828e9d249a3ca1b2a9ac006efd27` | 최종 검증 스크립트 (guarded_create_text) |
| `bridge-01-r4/post-validation.json` | 5,616 | `063c04fde132f7292308d0b98c9af9ad5848d096d5085a3809c5d8dcdc1003d6` | 최종 693엔트리 별도 사후 대조 (시험 단계와 분리된 별도 산출물, 0/0/0, all_identical=true) |
| `bridge-01-r4/post_validate_r4.py` | 8,049 | `08b99370a3534b070a965aa230974d8d4cbbf88e38aa885cb336a7e03e49645e` | 최종 693 사후 대조 스크립트 (별도 단계, guarded_create_text 전용 생성) |
| `bridge-01-r4/pre-fix-counterexamples-r4.json` | 7,275 | `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d` | 교정 전 반례 재현 8/8 결과 (R3 35파일 34/34·R2 31/31·R1 27/27 해시 일치, r3_originals_untouched=true) |
| `bridge-01-r4/preservation-after.json` | 261,268 | `805a14f81f8962089ddf1a9c48a920bb06e359ef5fb136c6dcad4dcd78fd4910` | 보존 대상 R4 작업 후 SHA-256 스냅샷 (693 엔트리) |
| `bridge-01-r4/preservation-before.json` | 261,268 | `a60f3b1b5928265abebf1b04dbe4346aa650e0818d964ecae5fec58fe3a03454` | 보존 대상 R4 작업 전 SHA-256 스냅샷 (693 엔트리) |
| `bridge-01-r4/preservation-comparison.json` | 9,169 | `e2289763daa371e01f2c770bf8c9f36cfdeb6a60b8a1fc56544a97ac5f249e5e` | 보존 전후 대조 결과 (693엔트리 32,075,796B, 0/0/0, observation_window 159초·claim_scope·stage separation) |
| `bridge-01-r4/reproduce_r4_prefix_counterexamples.py` | 29,676 | `e214e3a188a73b0f4c88893917b0a7628242ba6af4da3b93d81e0aab76a1f016` | 교정 전 반례 재현 스크립트 (R3 읽기 전용 import) |
| `bridge-01-r4/requirements-trace.json` | 36,168 | `97aad5f82a97012381f6ecfa00de1833226c7c88ee4d85ce49d3237cd8f69921` | 요구사항↔시험 추적표 (요구 키 163개·시험 190건, REB4-N01~06·REB4-OBS-01~02·R4-PA/TS/FT/CF/AR/OUT/OBS/POST 포함) |
| `bridge-01-r4/run_bridge_r4_tests.py` | 361,099 | `8533d33855006bc0c566b6cd896a97ece49c3c36ec294c3ff7d6204263019373` | 190 시험 실행기 (기존 164 + R4 26 PA/TS/FT/CF/AR/OUT/POST, --output-root 가드, 감사 훅, 카운터 출처) |
| `bridge-01-r4/synthetic-pipeline-trial.json` | 45,144 | `2b98572a0ddaf0ddef0e463408a8c146fc119c26330d412385d41e40429cc68f` | R4 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록 |
| `bridge-01-r4/test-log.txt` | 22,257 | `f0ba2c833dc291ad58f1ce67a4a2d1a4318c5db9dc4c7bf20d4961058dea5f7b` | 190 시험 로그 (PASS/FAIL, 13:42:38~13:43:19 KST) |
| `bridge-01-r4/test-results.json` | 165,479 | `0f352020014260408d9e962d26311b060571b0746f0a810cdc7a48263dec8688` | 190/190 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, synthetic_only=true) |
| `bridge-01-r4/trace-consistency-check.json` | 525 | `0f7e8af55be0911e1550a8d624046189f3069963255a1fdee1a9803c2a0a97e4` | 추적 정합성 검사 (계획 190=결과 190=추적 190, preserved_164_ids_present, r4_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r4/00-BRIDGE-01-R4-REPORT.md` — R4 종합 보고서 (`REB4-N01~N06`+`OBS-01~02` 대응표·R4-A~R4-G·교정 전 반례 8/8·190/190·R4 합성 파이프라인·보존 693 0/0/0·사후 대조·정오표·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r4/pre-fix-counterexamples-r4.json` · `bridge-01-r4/synthetic-pipeline-trial.json` — 교정 전 반례 재현 8/8(R3 35파일 34/34·R2 31/31·R1 27/27 해시 일치) · R4 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증
3. `bridge-01-r4/test-results.json` · `bridge-01-r4/test-log.txt` · `bridge-01-r4/requirements-trace.json` · `bridge-01-r4/trace-consistency-check.json` — 190/190 시험 결과·로그·추적표(요구 키 163개)·정합성 검사
4. `bridge-01-r4/bridge_ledger.py` — R4-A 원장(스키마 `bridge-1-r4`, append-only `final_acceptance` 테이블·`confirm_final_acceptance()`·`final_acceptance_state()`·`reopen_final_acceptance()` 확정 후 거부·`recover()` COMPLETED 확정 기록 분기·`verify_integrity()` 해시 재검증)
5. `bridge-01-r4/bridge_pipeline.py` · `bridge-01-r4/bridge_test_child.py` — R4-A 9e 최종 수용 확정 기록·복합 실패 fault 5종, R4-B `_persistent_uncertain_termination()` 공통 처리·자식 실패 분기 5개, `exit_nonzero` 모드
6. `bridge-01-r4/bridge_phase_evidence.py` · `bridge-01-r4/bridge_approval.py` — R4-C `PRE_A_ITEM_OBSERVATION_CONTRACTS`(28)·`validate_observation_for_item()`, R4-D `STAGE_TIME_RELATION_CONTRACT`·`PRE_B_NOT_BEFORE_PRE_A_LINK`·`order_proven`
7. `bridge-01-r4/bridge_supervisor.py` — R4-E `auto_rerun_allowed=false` 상시·`execution_certainty`·`rerun_permission_source`·`auto_rerun_denied_reason`·`approval_reuse_allowed=false`
8. `bridge-01-r4/bridge_output_guard.py` · `bridge-01-r4/bridge_boundary.py` — R4-F `guarded_create_text`/`guarded_create_bytes`/`guarded_replace_text`/`verify_open_file_object`(O_EXCL·dev/ino·`/proc/self/fd` 확인), R4-G `EXIT_CODE_CONTRACT`(0/2/78)·`R3_START_TIME_ERRATA`, `R2_WRITE_INCIDENT_RECORD` 보존, R4 경로·보호 목록 갱신(693)
9. `bridge-01-r4/bridge_dependency_manifest.py` · `bridge-01-r4/execution-input-manifest.json` — R4-G/S 의존성 매니페스트(schema `reb.r4.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 429,161B, CB-FINAL 3집합, `r3_dependency_relationship`)
10. `bridge-01-r4/capture_r4_preservation_snapshot.py` · `bridge-01-r4/compare_r4_preservation.py` · `bridge-01-r4/post_validate_r4.py` · `bridge-01-r4/preservation-before.json` · `bridge-01-r4/preservation-after.json` · `bridge-01-r4/preservation-comparison.json` · `bridge-01-r4/post-validation.json` — 693 스냅샷·시험 구간 전후 대조·별도 단계 최종 693 사후 대조
11. `bridge-01-r4/reproduce_r4_prefix_counterexamples.py` · `bridge-01-r4/run_bridge_r4_tests.py` · `bridge-01-r4/emit_synthetic_trial_artifact.py` · `bridge-01-r4/build_execution_dependency_manifest.py` · `bridge-01-r4/finalize_r4_validation.py` · `bridge-01-r4/final-validation.json` · `bridge-01-r4/SHA256SUMS.txt` — 교정 전 반례 재현기·190 시험 실행기·산출물 빌더·최종 검증·원본 체크섬(34/34 OK)
12. `bridge-01-r4/bridge_command_pins.py` · `bridge-01-r4/bridge_evidence.py` · `bridge-01-r4/bridge_manifest_verify.py` · `bridge-01-r4/bridge_precheck_guard.py` — R1/R2 코드 유지(4파일, 회귀 기준·무변경)

> 참고: R3 기준선 35파일은 직전 게시물 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R4 폴더에는 R4 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R4`)

아래 각 지적에 대해 **R4 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.3 신규 결함·관찰 8건 해소 확인 (`REB4-N01`~`REB4-N06` + `REB4-OBS-01`~`02`)

| ID | 심각도 | v14.3 지적(요지) | R4 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB4-N01** | High | PRE-A 관측 공통 스키마는 강화됐으나 검증 함수가 항목 ID별 기대 측정명과 측정값의 의미를 결합하지 않고 원시 증거 해시의 형식 이상을 해당 검증 분기에서 확인하지 않는다 | R4-C · `bridge_phase_evidence.py` | `PRE_A_ITEM_OBSERVATION_CONTRACTS` 28개 항목 계약 — 항목별 `expected_metric`(`pre_a_item_01_measurement`…`28`)·`measurement_meaning`·`value_type`·`synthetic_measured_value`(`SYNTH-OBS-01`…`28`)·`synthetic_raw_token`(`SYNTHETIC_TEST_RAW_OBSERVATION:{item_id}:SYNTH-OBS-NN`). `validate_observation_for_item(item_id, payload)` 신설 — `ITEM_ID_NOT_IN_OBSERVATION_CONTRACT`(계약 없는 항목 ID 거부)·`METRIC_ITEM_CONTRACT_MISMATCH`(항목↔기대 측정명 불일치)·`MEASURED_VALUE_ITEM_CONTRACT_MISMATCH`(계약값과 다른 합성 측정값, 결론 `SATISFIED` 모순 시 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE` 동반)·`RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX`·`RAW_EVIDENCE_SHA256_INVALID`(정규식 `^[0-9a-f]{64}$`, 대문자·63/65자·비16진수 거부)·`RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH`(합성 원시 토큰 sha256 ≠ `raw_evidence_sha256`, 다른 항목 근거 수용 불가)·`REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH`(`REAL_IN_PLACE_MEASUREMENT` 출처는 독립 확인 기록 없이 `SATISFIED` 승격 불가, `REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS` 빈 레지스트리 = 미연결). `verify_pre_a_evidence()`가 항목별 `item_id`를 전달하도록 교체. 시험 PA-06~10 |
| REB4-N02 | Medium | HK-D7 발급 이후 승인 연결과 HK-D7 이후 PRE-B는 각각 검사하지만 PRE-B가 승인 연결보다 이르지 않아야 한다는 직접 관계가 확인되지 않는다 | R4-D · `bridge_phase_evidence.py`, `bridge_approval.py` | `check_phase_order()`에 **`PRE_B_NOT_BEFORE_PRE_A_LINK`**(PRE-B `performed_at_utc` ≥ link `linked_at_utc`) 직접 검사 추가 — 기존 `PRE_B_NOT_BEFORE_HK_D7`·`PRE_A_LINK_NOT_BEFORE_HK_D7`와 함께 `order_proven` 차단 목록에 포함. `STAGE_TIME_RELATION_CONTRACT` — 비감소 `>=` 비교(동일 시각 허용), 동일 시각 선후는 append-only `stage_events` 순번 판정, 필수 관계 4개(`PRE_A <= HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK <= PRE_B <= DISPATCH`). `phase.stage_order_contract.time_relation_contract`와 `check_phase_order` 반환 `time_relation_contract`에 동일 기록. 정상 fixture(T, T+15s, T+30s, T+45s, T+60s)와 검증기 비감소 허용 순서를 계약에 분리 문서화. 시험 TS-04~06 |
| **REB4-N03** | High | COMPLETED 영속 커밋과 최종 수용 확인이 분리돼 있다. 커밋 후 최종 확인 전 중단·최종 확인 실패와 재개방 기록 실패가 결합되면 완료 상태가 잔존할 수 있으며 재시작에서 수용 확정을 독립 판별할 영속 사건이 부족하다 | R4-A · `bridge_ledger.py`, `bridge_pipeline.py` | Astra 권고 **방안 B** 채택. 원장 스키마 `bridge-1-r4` — append-only **`final_acceptance` 테이블**(execution_id PK, confirmed_at_utc, evidence/result/sealed_receipt/command_pin/approval sha256, confirmation_event_seq; UPDATE/DELETE 트리거 차단). `confirm_final_acceptance()` — 한 트랜잭션에서 ① 상태 `COMPLETED` ② 해시 바인딩 일치 ③ 기존 기록 부재 확인 후 **`FINAL_ACCEPTANCE_CONFIRMED` 이벤트 + `final_acceptance` 행** 함께 COMMIT; 동일 해시 재호출만 멱등·다른 해시는 불변 충돌 거부. `final_acceptance_state()`·`recover()` COMPLETED 분기 — 확정 기록 있을 때만 `ALREADY_COMPLETED_REFUSE_RERUN`(`completion_accepted=true`, `final_acceptance_confirmed=true`), 없으면 `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`(`state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`) — 실패 기록 부재만으로 성공을 추정하지 않음. `reopen_final_acceptance()` 확정 후 `REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED`. `verify_integrity()` 확정 기록·실행 행 해시 일치 재검증. 파이프라인 9e — 최종 재조회·파일 대조 통과 후에만 확정 기록, 실패 시 재개방 시도(성공 `FINAL_ACCEPTANCE_UNCONFIRMED`, 실패 시 `COMPLETED` 무기록 잔존), 반환 `completed=false`·`final_acceptance_confirmed=false`·`final_acceptance_confirmation_recorded=false`; 정상 경로 `ledger_events`는 `EXECUTION_COMPLETED` 뒤 `FINAL_ACCEPTANCE_CONFIRMED`. fault 5종(`CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY`·`FINAL_LEDGER_READ_AND_REOPEN_FAIL`·`FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL`·`FINAL_ACCEPTANCE_CONFIRM_RECORD_FAIL`·`FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL`), 재개방 호출도 fault 프록시 경유. 시험 FT-07~12 |
| REB4-N04 | Medium | 출력 경로 정책 검사는 교정됐지만 경로 확인과 실제 파일 열기·기록이 분리돼 있다. 신규 출력 대상 전용 생성과 파일 객체 보호 계약, 후처리 스크립트의 일관된 기록 경계 필요 | R4-F · `bridge_output_guard.py`+후처리 스크립트 전부, `bridge_boundary.py` | `guarded_create_text(path, text, output_root)`/`guarded_create_bytes()` — `assert_write_target` → 부모·대상 realpath 재확인 → **`os.open(O_WRONLY\|O_CREAT\|O_EXCL\|O_NOFOLLOW)`** 전용 생성 → **`verify_open_file_object(fd, validated_resolved)`**(① `fstat` 정규 파일 ② `fstat(dev,ino) == stat(validated path)` ③ `/proc/self/fd/{fd}` 링크 검증 경로 일치) → 쓰기·`fsync`·크기 재확인; 기존 파일 `WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED` 거부. `guarded_replace_text()` 명시적 교체 전용(심볼릭·비정규 거부 후 파일 객체 정합 재확인). `guarded_write_text()` 기본값 전용 생성(`exclusive=True`). 후처리 스크립트 전부 `guarded_create_text`만 사용(`Path.write_text` 제거): `run_bridge_r4_tests.py`·`capture_r4_preservation_snapshot.py`·`compare_r4_preservation.py`·`post_validate_r4.py`·`finalize_r4_validation.py`·`emit_synthetic_trial_artifact.py`·`build_execution_dependency_manifest.py`·`reproduce_r4_prefix_counterexamples.py`. 보호 목록 R3 산출물 폴더·R3 임시 루트 추가(693 대상). 시험 OUT-07~09 |
| REB4-N05 | Medium | 정상 합성 자식 결과에서 `auto_rerun_allowed=true`가 실제 제출되며 Supervisor는 이를 실행 불확실 여부의 부정값으로 계산한다. COMPLETED 원장 회복은 자동 재실행을 금지한다 | R4-E · `bridge_supervisor.py` | `auto_rerun_allowed` **상시 `false`** — `execution_uncertain`(관측)과 분리. `execution_certainty`(관측 라벨), `rerun_permission_source=\"LEDGER_AND_APPROVAL_POLICY_ONLY\"`, `auto_rerun_denied_reason=\"AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY\"`, `approval_reuse_allowed=false` 추가. 정상·불확실·차단 모든 반환에 동일. 원장 `recover()` `auto_rerun_allowed=false` 정책과 일치. 시험 AR-01~03 |
| **REB4-N06** | High | 일반 자식 실행 실패 분기에서 사건 기록·불확실 상태 기록 예외를 무시한 후 `explicitly_terminated=true`를 설정할 수 있다. GO 실패의 영속 상태 재확인 원칙을 다른 자식 실패 분기에도 적용 필요 | R4-B · `bridge_pipeline.py`, `bridge_test_child.py` | `_persistent_uncertain_termination()` 공통 처리 — 자식 비정상 종료(`classification != NORMAL_EXIT_0`), 결과 슬롯 부재, 결과 읽기 실패, 결과 JSON 파싱 실패, `capture_result` 실패의 5개 분기가 모두 사용: ① 실패 사건 기록 시도(성공 여부 `failure_event_recorded`·오류 `failure_event_record_error` 분리) ② `EXECUTION_UNCERTAIN` 전이 시도(`uncertainty_transition_error`) ③ 원장 재조회로 실제 `EXECUTION_UNCERTAIN` 확인(`uncertainty_confirmed_in_ledger`·`ledger_state_after_failure`) ④ **확인된 경우에만** `explicitly_terminated=true`, 실패·재조회 실패 시 `explicitly_terminated=false`·`explicitly_terminated_unconfirmed=true`·`ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`; `auto_rerun_allowed=false`·`approval_reuse_allowed=false` 상시. `bridge_test_child.py` `exit_nonzero` 모드(rc 3) 추가. 시험 CF-01~04 |
| REB4-OBS-01 | Low(비차단) | 보호 경로·정책 거부는 rc 78이지만 필수 CLI 인자 누락은 실제 rc 2다. 두 종료 코드의 의미를 구분해 문서화하거나 계약을 통일 | R4-G · `bridge_output_guard.py` | `EXIT_OK=0`·`EXIT_CLI_USAGE_ERROR=2`·`EXIT_POLICY_DENIED=78`·`EXIT_CODE_CONTRACT`(의미·발생 조건·직렬화 처리기 해석 규칙: rc 78만 정책 거부, rc 2는 CLI 사용 오류, 둘 다 쓰기 없이 비정상 종료) 명시 — 모듈 docstring에도 기재. 시험 OUT-10이 guard CLI·스냅샷 스크립트의 rc 2와 보호 루트 rc 78·JSON `OUTPUT_ROOT_IS_PROTECTED`·계약 상수를 대조 |
| REB4-OBS-02 | Low(비차단) | R3 보고서 시험 시작 시각 13:01:15 KST이나 결과 JSON·시험 로그는 13:01:11 KST | R4-G · `bridge_output_guard.R3_START_TIME_ERRATA`, 보고서 §8 정오표 | R3 원본 무수정. `R3_START_TIME_ERRATA`(`r3_report_stated_kst=13:01:15`, `raw_record_stated_kst=13:01:11`, `r3_test_results_started_at_kst=2026-12-30T13:01:11+09:00`, `r3_test_log_first_line_prefix=13:01:11.408`, `end_kst_agreed=13:02:09`, `corrected_value_kst=13:01:11`, `r3_originals_modified=false`). 시험 POST-03이 R3 보고서(13:01:15)·R3 `test-results.json`(`started_at_kst` 13:01:11+09:00)·R3 `test-log.txt` 첫 줄(13:01:11.408)·R3 원본 해시 불변(보존 before 스냅샷 `r3_35` 대조)을 검증 |

### 2.2 R4-A~R4-G 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R4-A | 최종 수용 확인의 영속성·복합 실패 (`REB4-N03`) | `bridge_ledger.py`, `bridge_pipeline.py`, `emit_synthetic_trial_artifact.py` | `final_acceptance` 테이블·`confirm_final_acceptance()`·`recover()` 확정 기록 분기·`reopen_final_acceptance()` 확정 후 거부·fault 5종·재시작 회복, FT-07~12 |
| R4-B | 일반 자식 실패 분기 영속 종결 확인 (`REB4-N06`) | `bridge_pipeline.py`, `bridge_test_child.py` | `_persistent_uncertain_termination()` 공통 처리·5분기·원장 재확인 시에만 명시 종결·`exit_nonzero` 모드, CF-01~04 |
| R4-C | PRE-A 항목별 관측 의미·원시 증거 결합 (`REB4-N01`) | `bridge_phase_evidence.py` | 28개 항목 계약·`validate_observation_for_item()`·64-hex 강제·item-digest 관계·실측 출처 미승격, PA-06~10 |
| R4-D | 승인 연결과 PRE-B 시간 관계 (`REB4-N02`) | `bridge_phase_evidence.py`, `bridge_approval.py` | `PRE_B_NOT_BEFORE_PRE_A_LINK`·`STAGE_TIME_RELATION_CONTRACT`·`order_proven` 반영·계약 기록, TS-04~06 |
| R4-E | 자동 재실행 허용 표현 정리 (`REB4-N05`) | `bridge_supervisor.py` | `auto_rerun_allowed=false` 상시·`execution_certainty`·`rerun_permission_source`·`approval_reuse_allowed=false`, AR-01~03 |
| R4-F | 기록 대상 보호·신규 산출물 쓰기 일관성 (`REB4-N04`) | `bridge_output_guard.py`+후처리 스크립트 전부, `bridge_boundary.py` | O_EXCL 전용 생성·`verify_open_file_object`(dev/ino·`/proc/self/fd`)·`guarded_replace_text`·후처리 스크립트 전환·보호 목록 693, OUT-07~09 |
| R4-G | 종료 코드 계약·정오표 (`REB4-OBS-01~02`) | `bridge_output_guard.py`, `00-BRIDGE-01-R4-REPORT.md` §8 | `EXIT_CODE_CONTRACT`(0/2/78)·`R3_START_TIME_ERRATA`·R3 원본 무수정, OUT-10·POST-03 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r4.json`)

R3 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r3/`(35파일, `SHA256SUMS.txt` **34/34 일치**·원본 바이트 sha256 `ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232`·읽기 전용 import/열람, 1바이트도 변경 없음)와 R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 8건 전부 재현(`counterexample_count=8`, `defect_reproduced_count=8`, `all_defects_reproduced=true`, `r3_originals_untouched=true`, `prefix_temp_root_residue=0`):

| ID | 심각도 | 관측값(R3 코드·산출물) |
|---|---|---|
| REB4-N01 | High | R3 `verify_pre_a_evidence`가 항목 0의 관측에 항목 1의 payload를 넣고 digest를 재계산해도 `ok=true`(항목 결합 계약 없음·`r3_has_item_contract=false`) |
| REB4-N02 | Medium | link 시각을 PRE-B 이후(DISPATCH 이전)로 옮겨도 R3 `check_phase_order` `ok=true`·`order_proven=true`, `PRE_B_NOT_BEFORE_PRE_A_LINK` 검사 부재 |
| REB4-N03 | High | 정상 완료 R3 원장에 `FINAL_ACCEPTANCE_CONFIRMED` 기록 없음(반환값에만 존재), 최종 검증 없이 COMPLETED 커밋된 행을 R3 `recover`가 `ALREADY_COMPLETED_REFUSE_RERUN`·`TERMINAL_COMPLETED`로 분류 |
| REB4-N04 | Medium | R3 `guarded_write_text`가 `open(p,"w")`(O_EXCL·파일 객체 확인 없음), `post_validate_r3.py`·`capture_r3_*`는 `assert_write_target` 후 별도 `Path.write_text` |
| REB4-N05 | Medium | R3 정상 합성(`NORMAL_EXIT_0`) Supervisor 결과 `auto_rerun_allowed=true` ↔ 같은 원장 `recover` `auto_rerun_allowed=false` 모순 |
| REB4-N06 | High | R3 일반 자식 실패 분기에서 불확실 전이 실패를 주입해도 `explicitly_terminated=true`·원장 RUNNING 잔존 |
| REB4-OBS-01 | Low(비차단) | R3 OUT-05 `missing_arg_rc=2`, 종료 코드 계약 부재인데 보고서는 `rc 78`로 기술 |
| REB4-OBS-02 | Low(비차단) | R3 보고서 13:01:15 vs R3 `test-results.json` 13:01:11 vs R3 `test-log.txt` 13:01:11.408 |

교정 후 동일 입력은 `test-results.json`의 PA-06~10·TS-04~06·FT-07~12·CF-01~04·AR-01~03·OUT-07~10·POST-03에서 전부 차단·거부·명시 상태로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R4)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재검증**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R4`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R4`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(confirmation_event_seq 11, confirmed_at_utc `2026-12-30T04:43:48.163194Z`), `supervisor_result.go_persistent_verification.ok=true`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match=true`; 증거 sha256 `0489146e5a3f44c2ecd70b94442dd040b1881852892a37623694d6818f99683b`(11,375B), 결과 sha256 `a9a613fc87cbf68a45b4fc035da628aee61ef1027f71134f881763a76cc04f5b`, 봉인 영수증 sha256 `198eb15f5c17cec35ba2411352450458530f65c200c9422848f445b45ed17daa`, 명령 핀 sha256 `8d1dad29edc0d93dfe7e00cc81044bd6de4c2fc9c9311a421e39aa452e2eca54`.
- R4 교정 경로 확인: 확정 기록 실패·재개방 실패 결합 → `completed=false`·미확정 유지 / 재시작 `recover()`가 확정 기록 유무로 완료·미확정을 독립 판별 / 일반 자식 실패 → 원장 재확인 시에만 `explicitly_terminated=true` / 항목 교체 관측 → `METRIC_ITEM_CONTRACT_MISMATCH` 등 거부 / `auto_rerun_allowed` 상시 `false` / 보호 경로·기존 파일 쓰기 → rc 78 전용 생성 거부.
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(RI-01). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `durable_final_acceptance_review` | R4-A · `REB4-N03` | `bridge_ledger.py` 스키마 `bridge-1-r4` append-only `final_acceptance` 테이블(execution_id PK, confirmed_at_utc, evidence/result/sealed_receipt/command_pin/approval sha256, confirmation_event_seq, UPDATE/DELETE 트리거 차단)·`confirm_final_acceptance()` 단일 트랜잭션(COMPLETED 상태·해시 5종 바인딩·기존 기록 부재 확인 후 `FINAL_ACCEPTANCE_CONFIRMED` 이벤트+행 COMMIT·동일 해시 멱등·다른 해시 충돌 거부)·`final_acceptance_state()`·`recover()` COMPLETED 분기(확정 기록 있을 때만 `ALREADY_COMPLETED_REFUSE_RERUN`, 없으면 `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`completion_accepted=false`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`)·`reopen_final_acceptance()` 확정 후 `REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED`·`verify_integrity()` 해시 재검증·`bridge_pipeline.py` 9e 확정 기록·복합 실패 fault 5종·`synthetic-pipeline-trial.json` `FINAL_ACCEPTANCE_CONFIRMED` seq 11·FT-07~12(파일 기반 재시작 회복 포함) |
| `child_failure_termination_review` | R4-B · `REB4-N06` | `bridge_pipeline._persistent_uncertain_termination()` 공통 처리 5분기(자식 비정상 종료·결과 슬롯 부재·결과 읽기 실패·JSON 파싱 실패·`capture_result` 실패)·`failure_event_recorded`/`failure_event_record_error` 분리·`EXECUTION_UNCERTAIN` 전이 시도·원장 재조회 확인(`uncertainty_confirmed_in_ledger`·`ledger_state_after_failure`)·확인된 경우에만 `explicitly_terminated=true`·미확인 시 `explicitly_terminated=false`·`explicitly_terminated_unconfirmed=true`·`ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`·`auto_rerun_allowed=false`·`approval_reuse_allowed=false`·`bridge_test_child.py` `exit_nonzero`(rc 3)·CF-01~04 |
| `pre_a_item_observation_contract_review` | R4-C · `REB4-N01` | `bridge_phase_evidence.py` `PRE_A_ITEM_OBSERVATION_CONTRACTS` 28항목(`expected_metric`·`measurement_meaning`·`value_type`·`synthetic_measured_value`·`synthetic_raw_token`)·`validate_observation_for_item()` 거부 코드(`ITEM_ID_NOT_IN_OBSERVATION_CONTRACT`·`METRIC_ITEM_CONTRACT_MISMATCH`·`MEASURED_VALUE_ITEM_CONTRACT_MISMATCH`·`CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`·`RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX`·`RAW_EVIDENCE_SHA256_INVALID`·`RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH`·`REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH`)·`verify_pre_a_evidence()` item_id 전달·`default_observations()` 계약 생성·PA-06~10(PA-07 항목 간 payload 교체 거부·PA-08 64-hex 4종·PA-10 실측 출처 미승격) |
| `approval_link_pre_b_time_relation_review` | R4-D · `REB4-N02` | `bridge_approval.check_phase_order()` `PRE_B_NOT_BEFORE_PRE_A_LINK`(PRE-B ≥ link)·`order_proven` 차단 목록 포함·`bridge_phase_evidence.STAGE_TIME_RELATION_CONTRACT` 비감소 `>=`·동일 시각 `stage_events` 순번 판정·필수 관계 4개·`phase.stage_order_contract.time_relation_contract`·반환 `time_relation_contract` 동일 기록·TS-04~06(TS-04 PRE-B<link 거부·order_proven=false, TS-05 동률 허용·정책 문서, TS-06 1µs 역전 거부) |
| `auto_rerun_permission_semantics_review` | R4-E · `REB4-N05` | `bridge_supervisor.py` `auto_rerun_allowed=false` 상시(정상·불확실·차단 모든 반환)·`execution_certainty` 관측 라벨 분리·`rerun_permission_source="LEDGER_AND_APPROVAL_POLICY_ONLY"`·`auto_rerun_denied_reason`·`approval_reuse_allowed=false`·원장 `recover()` 정책 일치·`synthetic-pipeline-trial.json` `supervisor_result.auto_rerun_allowed=false`·AR-01~03 |
| `file_object_write_protection_review` | R4-F · `REB4-N04` | `bridge_output_guard.guarded_create_text()`/`guarded_create_bytes()` — `assert_write_target` 후 realpath 재확인·`os.open(O_WRONLY\|O_CREAT\|O_EXCL\|O_NOFOLLOW)` 전용 생성·`verify_open_file_object(fd, validated_resolved)`(fstat 정규 파일·dev/ino 일치·`/proc/self/fd/{fd}` 링크 경로 일치)·쓰기·`fsync`·크기 재확인·기존 파일 `WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED` 거부·`guarded_replace_text()` 명시적 교체 전용·`guarded_write_text()` 기본 `exclusive=True`·후처리 스크립트 전부 전용 생성(`Path.write_text` 제거)·보호 목록 R3 산출물·R3 임시 루트 추가(693)·OUT-07~09(OUT-07 O_EXCL·dev/ino·재생성 거부, OUT-08 심볼릭·비정규·R3 보호 경로 거부, OUT-09 전 스크립트 정적 일관성+subprocess rc 78/0/78) |
| `exit_code_contract_and_errata_review` | R4-G · `REB4-OBS-01~02` | `bridge_output_guard.EXIT_CODE_CONTRACT`(0=OK, 2=CLI_USAGE_ERROR argparse 필수 인자 누락·검사·쓰기 전, 78=POLICY_DENIED 보호/비허용/prefix 혼동/심볼릭 이탈/traversal/기존 대상/파일 객체 불일치)·`EXIT_OK`·`EXIT_CLI_USAGE_ERROR`·`EXIT_POLICY_DENIED` 상수·OUT-10(guard CLI rc 2·보호 루트 rc 78·`OUTPUT_ROOT_IS_PROTECTED`·계약 상수 대조)·`R3_START_TIME_ERRATA`(13:01:15 → 13:01:11 KST, R3 결과 JSON·로그 원시 기록 근거)·R3 원본 무수정·보고서 §8 정오표·POST-03 |
| `synthetic_pipeline_r4_review` | R4 · `RI-01~10` · `synthetic-pipeline-trial.json` | R4 교정 경로 단일 흐름(PRE-A 원문→승인→합성 원장→Supervisor gate+영속 GO 검증→합성 자식→결과 캡처→디스크 재독해 증거→독립 비교→봉인→`VERIFIED`→최종 사전검증→`COMPLETED`→`confirm_final_acceptance()`→사후 재검증), `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_record` 해시 5종 바인딩, `go_persistent_verification.ok=true`, `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, `comparison.all_match=true`, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_incident_record_review` | 693 보존·사고 기록·경계 | `preservation-comparison.json` 관리상 합계 **693엔트리 / 32,075,796B** `changed/missing/added=0/0/0`(기존 598·R1 28·R2 32·R3 35 각각 identical), 관측 구간 13:40:43~13:43:22 KST(159초), `post-validation.json` 693/693 `0/0/0`(별도 단계 13:40:43~13:43:50 KST), `claim_scope.proven_whole_period_no_change_warranty=false`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 `SHA256SUMS` 20/20·R1 27/27·R2 31/31·R3 34/34, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존(`R2_WRITE_INCIDENT_RECORD`, `original_write_prohibition_complied=false`)·**R3/R4 신규 사고 0건**, `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0` |
| `regression_and_trace_consistency_review` | 시험 190·추적·기대값 갱신 7건 | `test-results.json` **190/190 PASS / 0 FAIL**, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `preserved_130_ids_preserved=true`, `preserved_164_ids_preserved=true`, `registered_ids_match_plan=true`, R4 신규 26(PA-06~10·TS-04~06·FT-07~12·CF-01~04·AR-01~03·OUT-07~10·POST-03), 기대값만 갱신 7건(`TR-02`·`RE-05`·`RI-09` 계획 총수 164→190, `TR-04`·`DEP-02`·`DEP-03` R4 매니페스트 키, `POST-01` `post_validate_r4.py`·`FINAL_693_POST_VALIDATION`), `trace-consistency-check.json` `all_consistent=true`·`plan_equals_results=true`·`results_equals_trace=true`·`r4_new_ids_present=true`, `requirements-trace.json` 요구 키 **163개**, 카운터 전부 0·`counter_provenance` 4분류·`audit_measured` |

### 2.6 시험 매트릭스 확인 포인트 (190/190)

- `test-results.json`(schema `reb.r4.test-results.1`): **총 190 / PASS 190 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `preserved_130_ids_preserved=true`, `preserved_164_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T13:42:38~13:43:19+09:00`, `output_root_guard.required_arg="--output-root"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- **R4 신규 26개**(기존 164 ID 전원 보존): PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- 기존 164개 ID 중 기대값만 갱신한 시험(보고, **7건**): ① `TR-02`·`RE-05`·`RI-09` — 계획 총수 164→190, `RI-09`의 164 체크 → 190(TR-02/RE-05의 164 체크 → 190). ② `TR-04`·`DEP-02`·`DEP-03` — 의존성 매니페스트 키 `r4_execution_dependency_set`·`r3_dependency_relationship`·검사명 `r4_dependency_all_exist_and_match` 정합 반영(검증 강도 동일). ③ `POST-01` — 별도 후처리 스크립트 `post_validate_r4.py`·`FINAL_693_POST_VALIDATION`·`guarded_create_text` 존재 확인(658→693). 레거시 ID·의미는 보존.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=190`, `results_total=190`, `legacy_66_ids_present=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `r4_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **163개** (`REB4-N01~06`·`REB4-OBS-01~02`·`R4-PA06~10`·`R4-TS04~06`·`R4-FT01~06`·`R4-CF01~04`·`R4-AR01~03`·`R4-OUT07~09`·`R4-OBS01`·`R4-POST03`·`R3-*`·`REB3-*`·`REB2-*`·`R2-*` 등), 시험 190건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(22,257B, 191행 — 시작 헤더 1 + 시험 190).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R4 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R4 보고서 §6·이 요청서에 유지했습니다(`original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`). R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `31/31 OK`, R3 `34/34 OK`, R1·R2·R3·기존 598 모두 전후 동일입니다. **R3·R4 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(OUT-07~10, subprocess rc 78 확인).
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서(L124)의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST**가 정확합니다(R3 종료 시각 13:02:09 양쪽 일치). R3 원본 파일은 수정하지 않았고 POST-03이 R3 해시 불변(`r3_35` 스냅샷)을 검증했습니다. `bridge_output_guard.R3_START_TIME_ERRATA`·보고서 §8에 정오표로 기록했습니다.
- **투명 기재 ③(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT`로 문서화했습니다(REB4-OBS-01).
- **투명 기재 ④(693 관측 구간)**: `preservation-comparison.json`의 대조는 `13:40:43~13:43:22 KST`(159초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 시험 종료 후 별도 단계(`13:43:50 KST`)의 최종 693 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 693엔트리 / 32,075,796B는 중복 미제거 관리 집계입니다.
- **투명 기재 ⑤(시험 기대값 갱신 7건)**: 기존 164개 시험 ID 중 기대값만 갱신 7건(`TR-02`, `RE-05`, `RI-09`, `TR-04`, `DEP-02`, `DEP-03`, `POST-01`)을 보고서 §3에 명시했습니다. 레거시 ID·의미는 보존합니다.
- **투명 기재 ⑥(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다(§2.1·§2.6).

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R4 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R4-A~R4-G)**: R4-A 최종 수용 확인 영속성(`REB4-N03`) / R4-B 일반 자식 실패 영속 종결(`REB4-N06`) / R4-C PRE-A 항목별 관측 계약(`REB4-N01`) / R4-D 승인 연결·PRE-B 시간 관계(`REB4-N02`) / R4-E 자동 재실행 허용 표현(`REB4-N05`) / R4-F 파일 객체 보호·전용 생성(`REB4-N04`) / R4-G 종료 코드 계약·정오표(`REB4-OBS-01~02`).
- **교정 전 반례 재현**: **8/8 재현** (`pre-fix-counterexamples-r4.json`, 7,275B; R3 35파일 `SHA256SUMS.txt` 34/34 일치·무변경, R2 31/31, R1 27/27 일치, `r3_originals_untouched=true`, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **190/190 PASS · 0 FAIL** (`test-results.json`, 165,479B; `test-log.txt`, 22,257B), 기존 164 ID 전원 보존 + R4 신규 26, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(36,168B) 요구 키 163개, 시험 190건 전원 `all_pass=true`; `trace-consistency-check.json`(525B) `all_consistent=true`(계획 190 = 결과 190 = 추적 190, 레거시 102·보존 130·보존 164 ID 전원, `REB4-*`·`R4-*` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(45,144B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R4`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 11개(마지막 `FINAL_ACCEPTANCE_CONFIRMED`, seq 11), `final_acceptance_record`(증거 sha256 `0489146e5a3f44c2ecd70b94442dd040b1881852892a37623694d6818f99683b`, 결과 sha256 `a9a613fc87cbf68a45b4fc035da628aee61ef1027f71134f881763a76cc04f5b`, 봉인 영수증 sha256 `198eb15f5c17cec35ba2411352450458530f65c200c9422848f445b45ed17daa`, 명령 핀 sha256 `8d1dad29edc0d93dfe7e00cc81044bd6de4c2fc9c9311a421e39aa452e2eca54`, 승인 sha256 `1493aceacc6430e1dad2d7f4da12444450cfed868fe73438cc151d6b5c7db1dc`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T04:43:48.163194Z`), 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 독립 비교 `all_match=true`, 샌드박스 종료 후 삭제.
- **보존 검증(693엔트리)**: `preservation-comparison.json`(9,169B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) = **관리상 합계 693엔트리 / 32,075,796B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 13:40:43~13:43:22 KST(159초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(5,616B) 별도 단계 최종 693 사후 대조 `693/693`, `0/0/0`, `all_identical=true`(13:40:43~13:43:50 KST); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·파일 수 28 유지, R2 `31/31`·파일 수 32 유지, R3 `34/34`·파일 수 35 유지.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(22,642B) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r4`, `/workspace/.tmp/iaas_bridge_01_r4`) 외 rc 78 hard-fail, `guarded_create_text()` O_EXCL·`verify_open_file_object()`(dev/ino·`/proc/self/fd`), `EXIT_CODE_CONTRACT`(0/2/78), `R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(25,593B) — schema `reb.r4.execution-input-manifest.1`, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), R4 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 429,161B**, `r3_dependency_relationship`, legacy 4집합 참조, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(10,569B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(33파일 1,768,412B), 임시 잔존 0, 시험 190/190, 원본 20/20, R1 27/27, R2 31/31, R3 34/34, 보존 693 동일.
- **원본 체크섬**: `bridge-01-r4/SHA256SUMS.txt`(3,097B) 34항목 `sha256sum -c` **34/34 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R4의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 8건과 190개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(13:40:43~13:43:22 KST 시험 구간 및 13:43:50 KST 별도 사후 대조) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 693엔트리 / 32,075,796B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서 §6·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(보고서 §8·`R3_START_TIME_ERRATA`·POST-03).
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r4/00-BRIDGE-01-R4-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R4 보고서 — REB4-N01~06 + OBS-01~02 전수 교정, 합성 회귀 190/190, 보존 693 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R4` (Astra Handover v14.3 / `Pilot-013` Round 4 FAIL 지적 반영, 기존 원본·R1·R2·R3 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R3-PILOT-013-R4/reply-raw.txt` (2,772행, sha256 `173c373a7f45a8f978a69b8058ddc2acbf9b6b18e2d2381416fe7b37a1083dfc`, 2026-12-30 13:11:39 KST 기준) |
| 기준선(수정 금지) | R3 `/workspace/downloads/iaas-real-execution-bridge-01-r3/` 35파일 — `SHA256SUMS.txt` **34/34 OK**(sha256 `ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232`) · R2 32파일 — **31/31 OK** · R1 28파일 — **27/27 OK** · 원본 bridge-01 21파일 — **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r4/` (임시 `/workspace/.tmp/iaas_bridge_01_r4/` — 종료 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **693엔트리 / 32,075,796 B** (기존 598 + R1 28 + R2 32 + R3 35) 전후 대조 **changed/missing/added = 0/0/0** |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 164개 시험 ID 보존·통과 | **164/164 PASS** (레거시 66 + R1 36 + R2 28 + R3 34 — ID 전원 유지) |
| R4 신규 시험 | **26/26 PASS** — PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1) |
| 전체 합성 시험 | **190/190 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) — 시험 구간 13:42:38~13:43:19 KST |
| 교정 전 반례 재현(pre-fix) | **8/8 재현** (`pre-fix-counterexamples-r4.json`, 13:43:45 KST) — R3 폴더를 읽기 전용 import/열람, R3 34/34·R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **693엔트리 / 32,075,796 B** `0/0/0` — before 13:40:43 → after 13:43:22 KST (159초), 기존 598·R1 28·R2 32·R3 35 각각 동일 (`preservation-comparison.json`) |
| 최종 사후 대조(별도 단계) | `post_validate_r4.py` → `post-validation.json` **693엔트리 `0/0/0`** (13:40:43 → 13:43:50 KST; 시험 단계와 분리된 별도 산출물, 전용 생성 `guarded_create_text` 경유) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `ledger_events` 마지막 사건 `FINAL_ACCEPTANCE_CONFIRMED` |
| 출력 루트 강제 가드 | `bridge_output_guard.py` — `--output-root` 필수, 보호 경로(R3 산출물·R3 임시 포함)·비허용·심볼릭 이탈·prefix 혼동·traversal 시 **rc 78**, 인자 누락 시 **rc 2** (계약 상수 `EXIT_CODE_CONTRACT`), 신규 산출물 **O_EXCL + 파일 객체 정합** 전용 생성 |
| 의존성 매니페스트 | `execution-input-manifest.json` — R4 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 429,161 B**, CB-FINAL 3집합 분리 유지 |

---

## 1. REB4-N01~06 + OBS-01~02 대응표

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| REB4-N01 | High | R4-C | `bridge_phase_evidence.py` (항목별 관측 계약 28개 + `validate_observation_for_item`) | PA-06~10 |
| REB4-N02 | Medium | R4-D | `bridge_phase_evidence.py` (`STAGE_TIME_RELATION_CONTRACT`), `bridge_approval.py` (`PRE_B_NOT_BEFORE_PRE_A_LINK`·`order_proven`) | TS-04~06 |
| REB4-N03 | High | R4-A | `bridge_ledger.py` (`FINAL_ACCEPTANCE_CONFIRMED` 영속 기록·`final_acceptance` 테이블·`recover` 분기), `bridge_pipeline.py` (9e 확정 기록·복합 실패 fault) | FT-07~12 |
| REB4-N04 | Medium | R4-F | `bridge_output_guard.py` (`guarded_create_text`·`guarded_replace_text`·`verify_open_file_object`), 후처리 스크립트 전부 전환 | OUT-07~09 |
| REB4-N05 | Medium | R4-E | `bridge_supervisor.py` (`auto_rerun_allowed=false` 상시, `execution_certainty`·`rerun_permission_source` 분리) | AR-01~03 |
| REB4-N06 | High | R4-B | `bridge_pipeline.py` (`_persistent_uncertain_termination` 공통 처리) | CF-01~04 |
| REB4-OBS-01 | Low·비차단 | R4-G | `bridge_output_guard.py` `EXIT_CODE_CONTRACT`·상수, 시험·보고서 계약 문서화 | OUT-10 |
| REB4-OBS-02 | Low·비차단 | R4-G | R3 원본 무수정 — `R3_START_TIME_ERRATA` + 본 보고서 **§8 정오표** | POST-03 |

---

## 2. 지적별 교정 상세

### 2.1 REB4-N01 (High) — PRE-A 항목별 관측 의미·원시 증거 결합

- `PRE_A_ITEM_OBSERVATION_CONTRACTS`: 28개 항목 ID 각각에 선언적 관측 계약을 정의 — `expected_metric`(항목 01→`pre_a_item_01_measurement` … 28), `measurement_meaning`, `value_type`, `synthetic_measured_value`(`SYNTH-OBS-01`…`28`), `synthetic_raw_token`(`SYNTHETIC_TEST_RAW_OBSERVATION:{item_id}:SYNTH-OBS-NN`).
- `validate_observation_for_item(item_id, payload)` 신설 — 기존 공통 5필드 스키마 검사(`validate_observation_payload`)에 **항목 결합**을 추가:
  - `ITEM_ID_NOT_IN_OBSERVATION_CONTRACT` (계약 없는 항목 ID 거부)
  - `METRIC_ITEM_CONTRACT_MISMATCH` (항목 ID ↔ 기대 측정명 불일치)
  - `MEASURED_VALUE_ITEM_CONTRACT_MISMATCH` (합성 측정값이 해당 항목의 계약값과 다름 — 결론 `SATISFIED`와 측정값 모순 시 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE` 동반)
  - `RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX` + `RAW_EVIDENCE_SHA256_INVALID` (정규식 `^[0-9a-f]{64}$` 강제 — 대문자·63/65자·비16진수 거부)
  - `RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH` (합성 원시 토큰 sha256 ≠ `raw_evidence_sha256`; 다른 항목의 근거를 해당 항목 근거로 수용 불가)
  - `REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH` — `REAL_IN_PLACE_MEASUREMENT` 출처는 독립 확인 기록(`REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS`, 현재 빈 레지스트리 = 미연결) 없이 `SATISFIED`로 승격 불가
- `verify_pre_a_evidence()`가 항목별 `item_id`를 검증 함수에 전달하도록 교체. 생성기(`default_observations`)와 검증기는 같은 선언 계약을 읽되, 검증은 **제출된 payload 자체**를 계약과 독립 대조한다.
- 시험: PA-06 측정명 불일치 거부, PA-07 항목 간 관측 payload 교체 거부(측정명·측정값·digest 3중 불일치, digest 재계산 일치 상태에서도 거부), PA-08 64-hex 강제 4종+관계 검증+정상 관계 확인, PA-09 결론-측정값 모순 거부, PA-10 실측 출처 미승격·레지스트리 유무 경계.

### 2.2 REB4-N02 (Medium) — 승인 연결과 PRE-B 시간 관계

- `check_phase_order()`에 **`PRE_B_NOT_BEFORE_PRE_A_LINK`**(PRE-B `performed_at_utc` ≥ link `linked_at_utc`) 직접 검사 추가. 기존 `PRE_B_NOT_BEFORE_HK_D7`·`PRE_A_LINK_NOT_BEFORE_HK_D7`와 함께 `order_proven` 계산의 차단 목록에 포함.
- 동률 정책 명시: `STAGE_TIME_RELATION_CONTRACT` — 비교는 비감소 `>=`(동일 시각 허용), 동일 시각의 선후는 append-only `stage_events` 순번으로 판정. 필수 관계 4개: `PRE_A <= HK_D7_ISSUANCE`, `HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK`, `PRE_A_APPROVAL_LINK <= PRE_B`, `PRE_B <= DISPATCH`. `phase.stage_order_contract.time_relation_contract`와 `check_phase_order` 반환 `time_relation_contract`에 동일 기록.
- 정상 fixture 생성 순서(엄격 증가 T, T+15s, T+30s, T+45s, T+60s)와 검증기 허용 순서(비감소)를 계약에 분리 문서화.
- 시험: TS-04 HK-D7 이후·link 이전의 PRE-B 거부(`order_proven=false`), TS-05 link==PRE-B 동률 허용과 정책 문서 확인, TS-06 link가 PRE-B보다 1µs 늦는 역전 거부 + phase 내 계약 기록 확인.

### 2.3 REB4-N03 (High) — 최종 수용 확인의 영속성 (Astra 권고 **방안 B** 채택)

- 원장 스키마 `bridge-1-r4`: append-only **`final_acceptance` 테이블**(execution_id PK, confirmed_at_utc, evidence/result/sealed_receipt/command_pin/approval sha256, confirmation_event_seq; UPDATE/DELETE 트리거 차단) 추가.
- `confirm_final_acceptance(execution_id, evidence_sha256, result_sha256, sealed_receipt_sha256, command_pin_sha256, approval_sha256)`: **한 트랜잭션**에서 ① 상태 `COMPLETED` ② 해시 바인딩 일치 ③ 기존 기록 부재 확인 후 **`FINAL_ACCEPTANCE_CONFIRMED` 이벤트 + `final_acceptance` 행**을 함께 COMMIT. 동일 해시 재호출만 멱등, 다른 해시는 불변 충돌 거부.
- `final_acceptance_state()`·`recover()`의 `COMPLETED` 분기: **확정 기록이 있을 때만** `ALREADY_COMPLETED_REFUSE_RERUN`(`completion_accepted=true`, `final_acceptance_confirmed=true`)을 반환. 기록이 없으면 `COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`(`state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`) — **실패 기록 부재만으로 성공을 추정하지 않는다**.
- `reopen_final_acceptance()`는 확정 기록이 있으면 `REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED`. `verify_integrity()`가 확정 기록과 실행 행의 해시 일치를 재검증.
- 파이프라인 9e: 최종 재조회·파일 대조 통과 후에만 확정 기록. 확정 기록 실패 시 재개방을 시도하고(성공 시 `FINAL_ACCEPTANCE_UNCONFIRMED`, 실패 시 `COMPLETED` 무기록 잔존), 어느 경우든 반환 `completed=false`·`final_acceptance_confirmed=false`·`final_acceptance_confirmation_recorded=false`. 정상 경로는 `ledger_events`에 `EXECUTION_COMPLETED` 뒤 `FINAL_ACCEPTANCE_CONFIRMED`가 남는다.
- fault 주입: `CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY`(COMPLETED 커밋 직후 SimulatedProcessStop), `FINAL_LEDGER_READ_AND_REOPEN_FAIL`, `FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL`, `FINAL_ACCEPTANCE_CONFIRM_RECORD_FAIL`, `FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL`. 재개방 호출도 fault 프록시 경유로 일원화.
- 시험(파일 기반 재시작 회복 포함): FT-07 커밋 직후 중단 → 새 연결 recover 미확정 확인 → 재개방 성공 → `FINAL_ACCEPTANCE_UNCONFIRMED` 유지; FT-08 최종 원장 조회 실패+재개방 실패 결합; FT-09 최종 파일 대조 실패+재개방 실패 결합; FT-10 확정 기록 실패(재개방 성공/실패 양쪽); FT-11 정상 확정의 재시작 후 복원; FT-12 미확정·확정 양쪽 승인 재사용 금지.

### 2.4 REB4-N04 (Medium) — 경로 검사와 실제 파일 기록의 파일 객체 보호

- `guarded_create_text(path, text, output_root)` / `guarded_create_bytes`: `assert_write_target` → 부모·대상 realpath 재확인 → **`os.open(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW)`** 전용 생성 → **`verify_open_file_object(fd, validated_resolved)`** — ① `fstat` 정규 파일 ② `fstat(dev,ino) == stat(validated path)` ③ `/proc/self/fd/{fd}` 링크가 검증 경로와 일치 → 쓰기·`fsync`·크기 재확인. 기존 파일은 `WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED`로 거부.
- `guarded_replace_text()`: 명시적 교체 전용 — 심볼릭 링크/비정규 파일 거부 후 열린 파일 객체 정합 재확인.
- 기존 `guarded_write_text()` 기본값을 전용 생성으로 변경(`exclusive=True`).
- 후처리 스크립트 보호 경계 일관화: `run_bridge_r4_tests.py`(산출물 4종), `capture_r4_preservation_snapshot.py`, `compare_r4_preservation.py`, `post_validate_r4.py`, `finalize_r4_validation.py`, `emit_synthetic_trial_artifact.py`, `build_execution_dependency_manifest.py`, `reproduce_r4_prefix_counterexamples.py` 전부 `guarded_create_text`만으로 기록(단순 `Path.write_text` 제거).
- 보호 목록 강화: R3 산출물 폴더·R3 임시 루트(`iaas_bridge_01_r3`, `_trial`, `_prefix`) 추가(693 대상).
- 시험: OUT-07 전용 생성·dev/ino 일치·재생성 거부·원본 불변·교체 경로, OUT-08 심볼릭 링크·파일 객체 불일치 검출·R3 보호 경로 거부(검사만, 쓰기 없음)·R3 파일 해시 불변, OUT-09 전 스크립트 정적 일관성 + `post_validate_r4.py` 서브프로세스로 기존 대상 rc 78 불변·신규 대상 rc 0·허용 밖 대상 rc 78.

### 2.5 REB4-N05 (Medium) — 자동 재실행 허용 표현 정리

- `bridge_supervisor.py`: `auto_rerun_allowed`는 **상시 `false`** — `execution_uncertain`(관측)과 분리. `execution_certainty`(관측 라벨), `rerun_permission_source="LEDGER_AND_APPROVAL_POLICY_ONLY"`, `auto_rerun_denied_reason="AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY"`, `approval_reuse_allowed=false` 추가. 정상·불확실·차단 모든 반환에 동일.
- 원장 `recover()`의 `auto_rerun_allowed=false` 정책과 일치.
- 시험: AR-01 정상 Supervisor 결과 `auto_rerun_allowed=false`·정책 출처·원장 복구 일치, AR-02 불확실 종료의 확실성 필드 분리, AR-03 정상 완료가 재실행 권한이 아님·소비된 승인 재사용 거부.

### 2.6 REB4-N06 (High) — 일반 자식 실패 분기 영속 종결 확인

- `bridge_pipeline._persistent_uncertain_termination()` 공통 처리 도입 — 자식 실행 실패(`classification != NORMAL_EXIT_0`), 결과 슬롯 부재, 결과 읽기 실패, 결과 JSON 파싱 실패, `capture_result` 실패의 5개 분기가 모두 이 함수를 사용:
  1. 실패 사건 기록 시도(성공 여부 `failure_event_recorded`, 오류 `failure_event_record_error`로 분리)
  2. `EXECUTION_UNCERTAIN` 전이 시도(`uncertainty_transition_error`)
  3. 원장 재조회로 실제 `EXECUTION_UNCERTAIN` 확인(`uncertainty_confirmed_in_ledger`, `ledger_state_after_failure`)
  4. **확인된 경우에만** `explicitly_terminated=true`; 전이·재조회 실패 시 `explicitly_terminated=false`, `explicitly_terminated_unconfirmed=true`, `ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`
  - `auto_rerun_allowed=false`, `approval_reuse_allowed=false` 항상 유지.
- `bridge_test_child.py`에 `exit_nonzero` 모드(rc 3) 추가(합성 자식 실패 유도).
- 시험: CF-01 정상적 불확실 종결 확인, CF-02 불확실 상태 기록 실패(원장 RUNNING 잔존·명시 종결 미표시), CF-03 상태 재확인 읽기 실패(원장은 EXECUTION_UNCERTAIN이나 확인 못 했으므로 미표시), CF-04 사건 기록 실패와 상태 전이 성공의 분리.

### 2.7 REB4-OBS-01 (Low) — 종료 코드 계약 rc 2 vs rc 78

- `bridge_output_guard.py`에 `EXIT_OK=0`, `EXIT_CLI_USAGE_ERROR=2`, `EXIT_POLICY_DENIED=78`, `EXIT_CODE_CONTRACT`(의미·발생 조건·직렬화 처리기 해석 규칙) 명시 — 모듈 docstring에도 기재.
- 필수 인자 누락은 argparse 기본 사용 오류 **rc 2**(검사 전·쓰기 없음), 보호/비허용/위험 대상은 guard **rc 78**. 시험 OUT-10이 guard CLI·스냅샷 스크립트의 rc 2와 보호 루트 rc 78·JSON `OUTPUT_ROOT_IS_PROTECTED`·계약 상수를 대조.

### 2.8 REB4-OBS-02 (Low) — R3 시험 시작 시각 정오표

- R3 원본 무수정. `bridge_output_guard.R3_START_TIME_ERRATA`와 본 보고서 §8 정오표에 원시 기록 기준 정정. 시험 POST-03이 R3 보고서(13:01:15)·R3 `test-results.json`(`started_at_kst` 13:01:11+09:00)·R3 `test-log.txt` 첫 줄(`13:01:11.408`)·R3 원본 해시 불변(보존 before 스냅샷 `r3_35` 대조)을 검증.

---

## 3. 합성 회귀시험 190/190

| 세대 | 그룹 | 시험 수 | PASS |
|---|---|---:|---:|
| 원본 | A·B·C·D·F·G·R·Z | 66 | 66 |
| R1 추가 | RE·RB·RC·RF·RI | 36 | 36 |
| R2 추가 | AP·SG·EV·TR | 28 | 28 |
| R3 추가 | OUT(6)·PA(5)·TS(3)·GO(5)·FT(6)·REC(4)·DEP(3)·POST(2) | 34 | 34 |
| **R4 추가** | **PA-06~10(5)·TS-04~06(3)·FT-07~12(6)·CF-01~04(4)·AR-01~03(3)·OUT-07~10(4)·POST-03(1)** | **26** | **26** |
| **합계** | | **190** | **190** |

- 기존 164개 ID 전원 보존(연속 ID 확장 — R4 신규는 기존 그룹 뒤 번호 연장 및 신규 그룹 CF·AR). `preserved_164_ids_preserved=true`.
- **기존 시험 기대값 갱신(문서화)**: ① `TR-02`·`RE-05`·`RI-09` — 계획 총수 164→190, `RI-09`의 164 체크 → 190, `TR-02`/`RE-05`의 164 체크 → 190. ② `TR-04`·`DEP-02`·`DEP-03` — 의존성 매니페스트 키 `r4_execution_dependency_set`·`r3_dependency_relationship`·검사명 `r4_dependency_all_exist_and_match` 정합 반영(검증 강도 동일). ③ `POST-01` — 별도 후처리 스크립트 `post_validate_r4.py`, `FINAL_693_POST_VALIDATION`, `guarded_create_text` 존재 확인(658→693). 그 외 기존 시험 단언은 유지.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `r4_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `all_consistent=true`.

---

## 4. 교정 전 반례 재현 8/8 (`pre-fix-counterexamples-r4.json`)

| ID | R3 기준선 재현 관측 | 증거 유형 |
|---|---|---|
| REB4-N01 | R3 `verify_pre_a_evidence`가 항목 0의 관측에 항목 1의 payload를 넣고 digest 재계산해도 `ok=true`(항목 계약 없음) | 실행 관측(R3 read-only import) |
| REB4-N02 | link 시각을 PRE-B 이후(DISPATCH 이전)로 옮겨도 R3 `check_phase_order` `ok=true`·`order_proven=true`, `PRE_B_NOT_BEFORE_PRE_A_LINK` 검사 부재 | 실행 관측 |
| REB4-N03 | 정상 완료 R3 원장에 `FINAL_ACCEPTANCE_CONFIRMED` 기록 없음(반환값에만 존재), 최종 검증 없이 COMPLETED 커밋된 행을 R3 `recover`가 `ALREADY_COMPLETED_REFUSE_RERUN`·`TERMINAL_COMPLETED`로 분류 | 실행 관측 |
| REB4-N04 | R3 `guarded_write_text`는 `open(p,"w")`(O_EXCL·파일 객체 확인 없음), `post_validate_r3.py`·`capture_r3_*`는 `assert_write_target` 후 별도 `Path.write_text` | 정적 소스 분석(보호 경로 쓰기 없음) |
| REB4-N05 | R3 정상 합성(`NORMAL_EXIT_0`) Supervisor 결과 `auto_rerun_allowed=true` ↔ 같은 원장 `recover` `auto_rerun_allowed=false` 모순 | 실행 관측 |
| REB4-N06 | R3 일반 자식 실패 분기에서 불확실 전이 실패를 주입해도 `explicitly_terminated=true`·원장 RUNNING 잔존 | 실행 관측 |
| REB4-OBS-01 | R3 OUT-05 `missing_arg_rc=2`, 종료 코드 계약 부재인데 보고서는 `rc 78`로 기술 | 결과·계약 대조 |
| REB4-OBS-02 | R3 보고서 13:01:15 vs R3 `test-results.json` 13:01:11 vs `test-log.txt` 13:01:11.408 | 원시 시각 대조 |

R3 기준선 35파일 `SHA256SUMS` 34/34 일치, R2 31/31·R1 27/27 일치, 임시 잔존 0. R3/R2/R1 폴더에는 어떤 쓰기도 하지 않았다.

---

## 5. 합성 EX-08급 통합 파이프라인 (`synthetic-pipeline-trial.json`, 13:43:48 KST)

- execution_id `EXEC-SYNTH-TRIAL-R4`, approval_record_id `SYNTH-TRIAL-APPROVAL-R4`(합성, 실제 발급 아님), `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- 상태 전이: `REQUESTED → VALIDATED → AUTHORIZED → DISPATCH_MARKED → RUNNING → RESULT_CAPTURED → VERIFIED → COMPLETED`.
- 영속 사건 11개: `APPROVAL_CONSUMED`, `DISPATCH_OWNERSHIP_ACQUIRED`, `PRE_GO_GATES_VERIFIED`, `SPAWN_GATE_CONFIRMED`, `CHILD_SPAWNED`, `GO_SENT`, `RESULT_CAPTURED`, `EVIDENCE_RECORDED`, `EVIDENCE_SEALED`, `EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**.
- 증거 sha256 `0489146e5a3f44c2ecd70b94442dd040b1881852892a37623694d6818f99683b`(11,375 B), 결과 `a9a613fc87cbf68a45b4fc035da628aee61ef1027f71134f881763a76cc04f5b`, 봉인 영수증 `198eb15f5c17cec35ba2411352450458530f65c200c9422848f445b45ed17daa`(1,754 B), 명령 핀 `8d1dad29edc0d93dfe7e00cc81044bd6de4c2fc9c9311a421e39aa452e2eca54`.
- 최종 수용 확정 기록: `final_acceptance` 행 + `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq 11, confirmed_at 2026-12-30T04:43:48Z), 증거·결과·봉인·핀·승인 sha 바인딩.

---

## 6. 보존 693엔트리 대조

| 항목 | 시험 구간(before→after) | 별도 사후(post-validation) |
|---|---:|---:|
| before | 13:40:43 KST | 13:40:43 KST |
| after | 13:43:22 KST | 13:43:50 KST |
| 엔트리 | 693 | 693 |
| 바이트 | 32,075,796 | 32,075,796 |
| changed / missing / added | 0 / 0 / 0 | 0 / 0 / 0 |
| 기존 598 / R1 28 / R2 32 / R3 35 동일 | true / true / true / true | true / true / true / true |
| 연속 무변경 보증 | false (시점 간 동일성만 입증) | false |

693 = 기존 598 + R1 28 + R2 32 + R3 35(관리상 중복 미제거 합계). 신규 동결 범위 승인이 아니며, 전체 기간 연속 무변경 보증이 아니다. R4 신규 사고 0건(위반 정황 없음). R2 08:49 KST R1 4파일 덮어쓰기 사고 기록은 `R2_WRITE_INCIDENT_RECORD`에 `original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`로 그대로 보존.

---

## 7. 실행 의존성 매니페스트 (`execution-input-manifest.json`)

- R4 AST import closure **9파일**: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`.
- 명시 비-AST **3파일**: `bridge_manifest_verify.py`(매니페스트 검증 지원), `bridge_output_guard.py`(출력 보호 가드), `bridge_test_child.py`(합성 시험 자식).
- 관리 의존 집합 **12파일 / 429,161 B** — AST 9 + 명시 3, 중복 0. R3 관계(12) → R4 관계(12) 동일 집합(내부 변경만 존재).
- CB-FINAL 3집합 유지: `CB_FINAL_TRUST_BASELINE_5`(5) / `CB_FINAL_RUNTIME_MEASURE_5`(5) / `CB_FINAL_UNION_REFERENCE_6`(6, 관계 표현 전용·`new_frozen_scope_approved=false`).
- 보존 참조: bridge-01 원본 21, R1 28, R2 32, R3 35(신규 추가, 읽기 전용). 매니페스트 자체 검증 `ok=true`.

---

## 8. 정오표 (REB4-OBS-02)

**대상: R3 보고서(`00-BRIDGE-01-R3-REPORT.md`, R3 원본 무수정)**

| 자료 | 시험 시작 시각 |
|---|---|
| R3 보고서 기재 (L124) | 13:01:15 KST — **오기** |
| R3 `test-results.json` `started_at_kst` | **2026-12-30T13:01:11+09:00** |
| R3 `test-log.txt` 첫 줄 | **13:01:11.408 KST** |
| 종료 시각(양쪽 일치) | 13:02:09 KST |

**정정: R3 합성 시험 시작 시각은 13:01:11 KST(원시 로그 13:01:11.408)이다.** 13:01:15는 보고서 편집상 오기이며 시험 결과·보존 구간 판정에는 영향이 없다. 근거: Astra Handover v14.3 §13.4, R3 원시 기록 2종. R3 파일은 수정하지 않았고 해시가 보존 전 스냅샷(`r3_35`)과 동일함을 POST-03이 검증했다.

---

## 9. 경계·미확인 사항

- `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 실제 제품 663건 NOT_RUN · `D-03` 완전 분리 · `/workspace/dart` 무변경(보호 목록·가드 시험으로 지지, 독립 호스트 실측 미수행).
- 실제 HK 승인 채널·외부 실행자·원장 위치·L3 실측은 미확정이며 이번 R4는 합성·정적 범위다. 독립 재실행·전 파일 원본 바이트 재해시는 Astra 검토 단계 몫이다.
- 미관측 과금·OS 전체 쓰기를 0으로 승격하지 않는다(카운터 출처 4분류 `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED` 유지).
- R1·R2·R3 원본 및 08:49 사고 기록은 변경·축소 없이 보존한다.
- R4 신규 자동 재실행 금지 표현은 Supervisor 전 반환에 적용했으며, 실제 실행 경로는 여전히 하드 차단(`run_real_execution_request` → `execution_started=false`, `execution_count=0`).

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 8건(`REB4-N01`~`REB4-N06`+`REB4-OBS-01`+`REB4-OBS-02`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R4-A~R4-G 트랙별 확인 결과, ④ 190개 시험(기존 164 + R4 신규 26 PA/TS/FT/CF/AR/OUT/POST) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 8/8 재현 타당성 확인, ⑥ R4 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 693엔트리 `0/0/0`·관측 범위(시험 구간/별도 사후 대조)·08:49 KST 사고 기록 보존 및 R3/R4 신규 사고 0건·R3 시작 시각 정오표·종료 코드 계약·기대값 갱신 7건·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R4-PILOT-014"`
- `pilot_id`: `"IAAS-BRIDGE-01-R4-PILOT-014"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R4"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-6ae43789f9e33a5110c83b8666227e37"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `5` (BRIDGE-01 스레드 — Handover v14.3 `FAIL` 이후 R4 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R4 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **8개 항목** 배열 — `REB4-N01`~`REB4-N06` + `REB4-OBS-01` + `REB4-OBS-02`. 각 원소: `{"id": "REB4-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 190, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_164_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (190 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 8, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 8건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `durable_final_acceptance_review`, `child_failure_termination_review`, `pre_a_item_observation_contract_review`, `approval_link_pre_b_time_relation_review`, `auto_rerun_permission_semantics_review`, `file_object_write_protection_review`, `exit_code_contract_and_errata_review`, `synthetic_pipeline_r4_review`, `preservation_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r4/00-BRIDGE-01-R4-REPORT.md`, `bridge-01-r4/test-results.json`, `bridge-01-r4/bridge_ledger.py`, `bridge-01-r4/bridge_pipeline.py`, `bridge-01-r4/bridge_phase_evidence.py`, `bridge-01-r4/bridge_approval.py`, `bridge-01-r4/bridge_supervisor.py`, `bridge-01-r4/bridge_output_guard.py`, `bridge-01-r4/bridge_dependency_manifest.py`, `bridge-01-r4/execution-input-manifest.json`, `bridge-01-r4/pre-fix-counterexamples-r4.json`, `bridge-01-r4/synthetic-pipeline-trial.json`, `bridge-01-r4/preservation-comparison.json`, `bridge-01-r4/post-validation.json` 등). 최소한 `REQUEST`와 `bridge-01-r4/00-BRIDGE-01-R4-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T05:30:00Z`)
- (권장, 선택) `track_review`(R4-A~R4-G), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R4-PILOT-014",
  "pilot_id": "IAAS-BRIDGE-01-R4-PILOT-014",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R4",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-6ae43789f9e33a5110c83b8666227e37",
  "round": 5,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB4-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB4-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 190,
    "verified_pass": 190,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_164_ids_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 8,
    "verified_reproduced": 8,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "durable_final_acceptance_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "child_failure_termination_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "pre_a_item_observation_contract_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "approval_link_pre_b_time_relation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "auto_rerun_permission_semantics_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "file_object_write_protection_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "exit_code_contract_and_errata_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r4_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r4/00-BRIDGE-01-R4-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T05:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
