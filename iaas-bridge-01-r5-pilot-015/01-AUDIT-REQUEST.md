# 01 — IAAS 실제 실행 브릿지 R5 (`IAAS-REAL-EXECUTION-BRIDGE-01-R5`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R5-PILOT-015`)

- 케이스 ID: `IAAS-BRIDGE-01-R5-PILOT-015` · 파일럿 ID: `IAAS-BRIDGE-01-R5-PILOT-015` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R5` — Astra Handover v14.4 (`FAIL — LIMITED R5 REMEDIATION REQUIRED`, `REB5-N02` High · `REB5-N01` Medium · `REB5-OBS-01~03`) 대응 `R5-A~R5-D` 일괄 교정 + 합성 통합 검증(R5) **37파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R5` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.4**, `IAAS-BRIDGE-01-R4-PILOT-014` Round 5 판정 **`FAIL — LIMITED R5 REMEDIATION REQUIRED`** — 선행 8건 중 `6 CLOSED`·`2 PARTIAL`(`REB4-N02`·`REB4-N04`), 신규 High 1건 `REB5-N02` · Medium 1건 `REB5-N01` · 비차단 관찰 3건 `REB5-OBS-01`·`REB5-OBS-02`·`REB5-OBS-03` · 신규 Critical 0건; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R4-PILOT-014-R5/reply-raw.txt`, 128,047B, 2,703행, SHA-256 `c9ed8e5f8f6a97cacbe6331c293b695d2e1b62d594793a68536cdda18240509b`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R5 재검토(round 6)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#179330`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R5` 제한 교정 착수 (`R5-A~D` 일괄 교정, 기존 728엔트리 보호, 완료 시 `Pilot-015` 자동 게시)", 카드 `#179326`) · HK `#179141` · HK `#179137` · HK `#178946` · HK `#178936` · HK `#178608` · HK `#178255` · HK `#178502` · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T09:23:16Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-da09e73c1a349a759abaabb315400cac` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r5/` **37파일**은 R5 산출물 **원본 바이트 그대로**입니다(`bridge-01-r5/SHA256SUMS.txt` **36/36 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **39/39 OK** = 제어 2파일 + `bridge-01-r5/` 37파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `5435a261dbe659b6b36906f6099cc83ec2727525`(현재 `main` HEAD = `D-03 P2-R9` 게시 커밋, 무수정)입니다. 직전 IAAS 게시물은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`, 같은 `BRIDGE-01` 스레드 R4)이며, 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.4(`IAAS-BRIDGE-01-R4-PILOT-014` Round 5 판정 **`FAIL — LIMITED R5 REMEDIATION REQUIRED`**)의 지적 **`REB5-N02`**(High) · **`REB5-N01`**(Medium)과 비차단 관찰 **`REB5-OBS-01~03`** 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R5`를 완료했습니다. 세부 교정(`R5-A~R5-D`)과 R5 합성 통합 검증이 지적의 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **실패 정리 파일 객체 소유권**(R5-A — `bridge_output_guard.py` `_capture_opened_identity(fd)`가 `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW` open 직후 `fstat(fd)`로 `(dev, ino, regular)`를 기록하고, `_cleanup_created_file(fd, path, opened_identity)`가 FD를 닫은 뒤 `lstat(path)`가 정규 파일(비심볼릭)이면서 `(dev, ino)`가 열린 객체와 정확히 같을 때만 `os.unlink(path)`를 수행(`REMOVED_OWN_CREATED_OBJECT`), 그 외에는 삭제하지 않고 잔존을 보고(`PRESERVED_OPENED_IDENTITY_UNAVAILABLE`·`PRESERVED_PATH_NOW_SYMLINK`·`PRESERVED_PATH_NOT_REGULAR_FILE`·`PRESERVED_OBJECT_IDENTITY_MISMATCH`·`PRESERVED_LSTAT_FAILED:*`·`PRESERVED_UNLINK_FAILED:*`·`ALREADY_ABSENT`), `residue_zero_prioritized_over_safety=false`, `FILE_OBJECT_CLEANUP_POLICY`·`REPLACE_OWNERSHIP_POLICY` 선언, OUT-11~15), ② **교체 함수 소유권 게이트**(R5-A — `guarded_replace_text()`가 생성 소유권 기록(dev/ino) 또는 호출자 `owned_identity` 토큰을 먼저 확인해 소유권 근거가 없으면 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 현재 객체 `(dev, ino)`가 소유 토큰과 다르면 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 open/ftruncate 전에 거부하고, open 후에도 열린 파일 객체 `(dev, ino)`를 한 번 더 확인, OUT-14), ③ **승인 연결 사건의 동률 순서 증명**(R5-B — `bridge_phase_evidence.PHASE_SEQUENCE=("PRE_A","HK_D7","PRE_A_APPROVAL_LINK","PRE_B","DISPATCH")`, `build_phase_after_approval`이 `HK_D7` 직후 `PRE_A_APPROVAL_LINK` 사건(seq 2, `at_utc=linked_at_utc`, `link_sha256`)을 체인에 실제 추가, `bridge_approval.check_phase_order()`가 5단계 접두 순서·`seq` 일치·`link_sha256` 일치·저널 시각 일치를 검증하고 인접 4쌍의 동률일 때만 `EQUAL_TIMESTAMP_ORDER_PROVEN_<LEFT>__<RIGHT>`(left seq < right seq) 검사를 적용, `equal_timestamp_order_proofs`·`tie_break_policy`·`STAGE_TIME_RELATION_CONTRACT` 일치, TS-07~10), ④ **최종 수용 확정 행·사건·봉인 해시 교차검증**(R5-C — `bridge_ledger.final_acceptance_state()`가 ① 실행 행 바인딩 ② `sealed_receipt_sha256` ↔ `EXECUTION_COMPLETED` 이벤트 detail 봉인 해시 ③ `confirmation_event_seq`가 해당 실행의 `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq·execution_id·event_type·detail 해시 5종)를 가리키는지 확인, 결과 `checks` 4항목·`mismatch_reasons`, 행 부재(`FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`)와 내용 불일치(`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH` + 사유 코드) 분리, `recover()`·`verify_integrity()` 동일 판정, FT-13·FT-15), ⑤ **확정 커밋과 사후 재조회 상태 분리**(R5-C — `bridge_pipeline.py` `final_acceptance_transaction_committed` vs `final_acceptance_post_commit_reread_verified`·`final_acceptance_post_read_state`(`POST_COMMIT_REREAD_VERIFIED`/`POST_COMMIT_REREAD_UNCONFIRMED`)·`final_acceptance_post_state`, 사후 재조회 실패 fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL`는 commit 성공을 취소하지 않고 재조회 미확인만 별도로 남김, FT-14), ⑥ **R4 반례 계측 필드 정오표 분리**(R5-D — R4 원본 무수정, 신규 `r4-counterexample-field-errata.json` + `bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` + 보고서 §8 정오표, `transition_failure_injected=true`·`transition_attempts=1`·`transition_failure_directly_observed=true`·`failure_string_exposed_in_returned_summary=false`·`reread_persistent_state_after=RUNNING`·`r3_explicitly_terminated_reported=true` 분리, R4 반례 유효성 유지, POST-04), ⑦ **구형 세대 시험 설명 정리**(R5-D — `TR-04`·`OUT-01` R5, `POST-01` 728 기준 문자열, `STAGE_SEPARATION` 728 갱신, 기존 190 시험 ID 전원 유지, POST-05), ⑧ **R5 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `execution_id=EXEC-SYNTH-TRIAL-R5`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_transaction_committed=true`·`final_acceptance_post_commit_reread_verified=true`·`final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`·`final_acceptance_post_state.checks` 4/4, `go_persistent_verification.ok=true`, 봉인·독립 비교 `all_match=true`), ⑨ **보존 728·사고 기록·경계**(728엔트리 / 33,857,874B `0/0/0`, 시험 구간 18:06:00~18:08:06 KST + 별도 사후 대조 `post-validation.json` 18:06:00~18:09:42 KST, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존 + R3/R4/R5 신규 사고 0건, R3 시작 시각 정오표 13:01:15→13:01:11 KST 원본 무수정, `d03_isolated`, 실제 제품 663건 0회, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED`), ⑩ **회귀·추적 정합성**(교정 전 반례 3/3, 전체 시험 204/204(기존 190 ID 전원 보존 + R5 신규 14), 기대값·픽스처 갱신 8건 `TS-05`·`POST-01`·`TR-02`·`RE-05`·`RI-09`·`TR-04`·`DEP-02`·`DEP-03`, `trace-consistency-check.json` `all_consistent=true`, 요구 키 182개, 카운터 출처 4분류).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB5-N02`·`REB5-N01`·`REB5-OBS-01`·`REB5-OBS-02`·`REB5-OBS-03` = 5항목), `test_verification`(204 시험 재검증 집계), `pre_fix_repro_verification`(3건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R5-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 40파일 전체를 담은 **단일 원문 번들**(`all40.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R5 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r5-pilot-015/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r5-pilot-015/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r5/` 37파일 = 39줄 체크섬, 자기 제외 비순환, 39/39 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r5-pilot-015/SHA256SUMS.txt` |

### 1.2 `bridge-01-r5/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R5` 37파일 (원본 그대로, 1,908,761B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r5-pilot-015/bridge-01-r5/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r5/00-BRIDGE-01-R5-REPORT.md` | 25,670 | `b6f81159627a984be63449e0531c1505a8e5a43c0bffe138f8265a6bac24ca10` | R5 종합 보고서 (REB5-N02·N01 + OBS-01~03 대응표·R5-A~D·교정 전 반례 3/3·204/204·R5 합성 파이프라인·보존 728 0/0/0·사후 대조·§8 정오표·한계) |
| `bridge-01-r5/SHA256SUMS.txt` | 3,304 | `69b562599016c3fcd953d9b69a24a7a6f601d5fcda593ecdb896d94427edb7dd` | bridge-01-r5 36파일 체크섬 목록 (자기 제외, 비순환, 36/36 OK; 원본 그대로) |
| `bridge-01-r5/bridge_approval.py` | 76,623 | `ae3a3c31b694fbe0abb336efdb21de7a8edce6367630f785acf0ddaf31f3c9d2` | R5-B 승인 검증기 (check_phase_order 5사건 체인·PRE_A_APPROVAL_LINK 필수·동률 EQUAL_TIMESTAMP_ORDER_PROVEN_* 사건 순번 증명·equal_timestamp_order_proofs·tie_break_policy) |
| `bridge-01-r5/bridge_boundary.py` | 20,982 | `9768f0fb0eeaa3d6408fe47809d765dd1baab5f7de77326d9b9509078b5f2934` | R5 출력/임시 루트·보호 목록 갱신 (R4 산출물·R4 임시 루트 포함, 728 대상) |
| `bridge-01-r5/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (변경 없음, 회귀 유지) |
| `bridge-01-r5/bridge_dependency_manifest.py` | 25,431 | `400cd50125e415bfbbed865ca6cabb2279092e79bb2cbc9ca6346e82c5a2b502` | R5 의존성 매니페스트 빌더 (r5_execution_dependency_set·CB-FINAL 3집합·AST 9/관리 12·r4_12_vs_r5_12 관계) |
| `bridge-01-r5/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R2 코드 유지, 회귀 기준) |
| `bridge-01-r5/bridge_ledger.py` | 72,002 | `cd84e35bc4605ec91bfc3988934727eb9ba80edba6bd46a74d19be809b6e9fc0` | R5-C 원장 (final_acceptance_state 완전 교차검증: 확정 사건 seq·유형·해시관계, 봉인 해시↔EXECUTION_COMPLETED 이벤트, checks 4·mismatch_reasons 분리·recover/verify_integrity 동일 판정) |
| `bridge-01-r5/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (변경 없음, 회귀 유지) |
| `bridge-01-r5/bridge_output_guard.py` | 35,240 | `76aa349c603221cac3e5d8c8567f6146e6e663a4cd78eb21245b85a8598e3bc6` | R5-A 출력 루트 강제 가드 (_capture_opened_identity·_cleanup_created_file dev/ino 일치 시에만 unlink·guarded_replace_text 소유권 게이트·FILE_OBJECT_CLEANUP_POLICY·REPLACE_OWNERSHIP_POLICY·R4_N06_COUNTEREXAMPLE_FIELD_ERRATA·R2 사고 기록·EXIT_CODE_CONTRACT) |
| `bridge-01-r5/bridge_phase_evidence.py` | 34,530 | `5196542a0c566ba732c7ae233392c030c1536daaad95164adbd5f4c0f1c5da2d` | R5-B PRE-A 항목별 관측 계약 28·PHASE_SEQUENCE 5단계(PRE_A_APPROVAL_LINK 포함)·build_phase_after_approval link 사건(seq 2)·STAGE_TIME_RELATION_CONTRACT 동률 정책 갱신 |
| `bridge-01-r5/bridge_pipeline.py` | 73,764 | `0c5845befd8cff9b25587412ae9ddb0e039e95b70222945ebdf388708e8ca13c` | R5-C 파이프라인 (final_acceptance_transaction_committed vs final_acceptance_post_commit_reread_verified·final_acceptance_post_read_state 분리·FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL, R4-A 9e·R4-B 공통 처리 유지) |
| `bridge-01-r5/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (변경 없음, 회귀 유지) |
| `bridge-01-r5/bridge_supervisor.py` | 50,078 | `e9625e6e6bad6f1ea2a2ceedc784e710fbb8529c8e0a8b9cbcbe55d4fbe8a39d` | R4-E Supervisor auto_rerun_allowed=false 상시·execution_certainty·rerun_permission_source·approval_reuse_allowed=false (변경 없음, 회귀 유지) |
| `bridge-01-r5/bridge_test_child.py` | 4,938 | `1131c37ab3b112a0f21f407a1ede8159ec61be3bb9cb0db7aa5021505ce9b0a7` | 합성 시험 자식 (제품 아님; R5 경로·설명 문자열만 갱신) |
| `bridge-01-r5/build_execution_dependency_manifest.py` | 2,069 | `1142cc06ca194cc01d29d052b4d5b098d0f5cc13ba5ae3fa629b4371028ffa2c` | R5 의존성 매니페스트 빌더·자기검증 (guarded_create_text 전용 생성) |
| `bridge-01-r5/capture_r5_preservation_snapshot.py` | 12,507 | `b43bb282f4be095cff828e18852a0e52b1ee8093f6129cb50717ab149f3669b0` | R5 보존 스냅샷 캡처 스크립트 (728 엔트리, guarded_create_text) |
| `bridge-01-r5/compare_r5_preservation.py` | 10,932 | `e71530bdf8b0fa4d63ecdf79c903dec9849affe83639572c871cc68671a4e513` | R5 보존 전후 대조 스크립트 (시험 구간 관측·observation_stage_separation·claim_scope) |
| `bridge-01-r5/emit_r4_counterexample_field_errata.py` | 4,397 | `8dfd29d39da66c814445f1225e21a8d98673d30c899406fd0bc271528bb13565` | REB5-OBS-02 정오표 기록 방출 스크립트 (r4-counterexample-field-errata.json, guarded_create_text 전용 생성) |
| `bridge-01-r5/emit_synthetic_trial_artifact.py` | 9,288 | `4e9fc1278ae3cd05c1c350a6b21b33371da1ffaad63dcd9d84e58a3e0010313d` | R5 합성 통합 1회 시험 산출물 생성 스크립트 (사후 재조회 상태 분리 포함) |
| `bridge-01-r5/execution-input-manifest.json` | 26,341 | `5f61a6413ac526ee7f6026604da7f13b4f145de86b78ccb760a8f4919d25e2c1` | R5 최신 실행 의존성 매니페스트 (schema reb.r5.execution-input-manifest.1, AST 9 + 명시 3 = 12파일/453,541B, CB-FINAL 3집합, r3_dependency_relationship) |
| `bridge-01-r5/final-validation.json` | 13,874 | `8762280b84dacaa38f9348eea7f22282b1d29f05e8df710f71369adf8fc0b95c` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 728 동일·시험 204/204·원본 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34, all_valid=true) |
| `bridge-01-r5/finalize_r5_validation.py` | 22,162 | `a34539568600c3138c8012f2bf24100e8dfe0d0e0038ae86dac48cf6b1794cd6` | 최종 검증 스크립트 (guarded_create_text) |
| `bridge-01-r5/post-validation.json` | 5,981 | `e4fa04a86bd4bdc0e00ce3c84b05095c5ef18296c718023fd15ab73cd39f8c61` | 최종 728엔트리 별도 사후 대조 (시험 단계와 분리된 별도 산출물, 0/0/0, all_identical=true) |
| `bridge-01-r5/post_validate_r5.py` | 8,289 | `60628d47b8184d5a5c9fba78e1afd5f2ab82e9cf81b28454dff37bff516cba70` | 최종 728 사후 대조 스크립트 (별도 단계, guarded_create_text 전용 생성) |
| `bridge-01-r5/pre-fix-counterexamples-r5.json` | 5,007 | `beb3011e8e57640144c906b8e60f1e5e1fd91e043081c30a4f93c9b6f4430588` | 교정 전 반례 재현 3/3 결과 (R4 35파일 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치, r4_originals_untouched=true) |
| `bridge-01-r5/preservation-after.json` | 272,411 | `159ae2660c646c2f759f6c52499918fcfb2b60834a98ddb4083c3d07d0f4df0e` | 보존 대상 R5 작업 후 SHA-256 스냅샷 (728 엔트리) |
| `bridge-01-r5/preservation-before.json` | 272,411 | `6cf94f7ef97521509ad2d2a3a08bce34754d2e9e0d534858317f727a3548c010` | 보존 대상 R5 작업 전 SHA-256 스냅샷 (728 엔트리) |
| `bridge-01-r5/preservation-comparison.json` | 9,996 | `99ea01e5fa2afd1df94a496dd6f3728850f4e1d1d667beabef714f966f3f081f` | 보존 전후 대조 결과 (728엔트리 33,857,874B, 0/0/0, observation_window 126초·claim_scope·stage separation) |
| `bridge-01-r5/r4-counterexample-field-errata.json` | 2,309 | `8925044530d70ce4027b0d7252f4bbedaba1b188bcdbd02a9455f4d13e16c7e6` | REB5-OBS-02 정오표 신규 기록 (R4 N06 uncertainty_transition_failed 필드 의미 분리, R4 원본 무수정) |
| `bridge-01-r5/reproduce_r5_prefix_counterexamples.py` | 20,794 | `2ee8f48deb333ebf4b43968eedbd55413f1a833f10e241bdf05cdbbd7af7dfd3` | 교정 전 반례 재현 스크립트 (R4 읽기 전용 import) |
| `bridge-01-r5/requirements-trace.json` | 39,589 | `c1f59c0010d6b38458b17d2de30695946f3a5d6f661d041f77416178cfa7c09d` | 요구사항↔시험 추적표 (요구 키 182개·시험 204건, REB5-N01·N02·OBS-01~03·R5-OUT/TS/FT/POST 포함) |
| `bridge-01-r5/run_bridge_r5_tests.py` | 401,193 | `d2f1ce381fbcea38bcc3ccac2f904e9af4d8f7708ef906daa282b76a749968ee` | 204 시험 실행기 (기존 190 + R5 14 OUT/TS/FT/POST, --output-root 가드, 감사 훅, 카운터 출처) |
| `bridge-01-r5/synthetic-pipeline-trial.json` | 46,422 | `f0d618bd2c9fa878996925a7782a9d7f8f9c9557fef41033c24bee52e43a7103` | R5 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·FINAL_ACCEPTANCE_CONFIRMED 기록·사후 재조회 상태 |
| `bridge-01-r5/test-log.txt` | 24,478 | `e422deec50ef0ef12c8c9da5f48dd291ae8697f53b0b8cf07afc57c1f9118061` | 204 시험 로그 (PASS/FAIL, 18:07:30~18:08:01 KST) |
| `bridge-01-r5/test-results.json` | 189,804 | `13b94858b4b8cba290ab6dd19e6260ef448b764cfdca8e888651fb6f3c5d7f4b` | 204/204 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, synthetic_only=true) |
| `bridge-01-r5/trace-consistency-check.json` | 561 | `baf1689a549d410fa0b2ea6e4aa75fa8542acb44ae6a6ee594b11b1ead77a25f` | 추적 정합성 검사 (계획 204=결과 204=추적 204, preserved_190_ids_present, r5_new_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r5/00-BRIDGE-01-R5-REPORT.md` — R5 종합 보고서 (`REB5-N02`·`N01`+`OBS-01~03` 대응표·R5-A~D·교정 전 반례 3/3·204/204·R5 합성 파이프라인·보존 728 0/0/0·사후 대조·정오표·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r5/pre-fix-counterexamples-r5.json` · `bridge-01-r5/synthetic-pipeline-trial.json` — 교정 전 반례 재현 3/3(R4 35파일 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치) · R5 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증·사후 재조회 상태
3. `bridge-01-r5/test-results.json` · `bridge-01-r5/test-log.txt` · `bridge-01-r5/requirements-trace.json` · `bridge-01-r5/trace-consistency-check.json` — 204/204 시험 결과·로그·추적표(요구 키 182개)·정합성 검사
4. `bridge-01-r5/bridge_output_guard.py` — R5-A 출력 루트 강제 가드(`_capture_opened_identity`·`_cleanup_created_file`·`_create_guarded`·`guarded_create_text`/`guarded_create_bytes`/`guarded_replace_text`·`verify_open_file_object`·`FILE_OBJECT_CLEANUP_POLICY`·`REPLACE_OWNERSHIP_POLICY`·`EXIT_CODE_CONTRACT`·`R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`)
5. `bridge-01-r5/bridge_phase_evidence.py` · `bridge-01-r5/bridge_approval.py` — R5-B `PHASE_SEQUENCE` 5단계·`PRE_A_APPROVAL_LINK` 사건(seq 2)·`build_phase_after_approval`·`check_phase_order()` 동률 `EQUAL_TIMESTAMP_ORDER_PROVEN_*`·`equal_timestamp_order_proofs`·`tie_break_policy`·`STAGE_TIME_RELATION_CONTRACT`
6. `bridge-01-r5/bridge_ledger.py` · `bridge-01-r5/bridge_pipeline.py` — R5-C `final_acceptance_state()` 완전 교차검증(`checks` 4·`mismatch_reasons`)·`final_acceptance_transaction_committed` vs `final_acceptance_post_commit_reread_verified`·`final_acceptance_post_read_state`·`FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL`
7. `bridge-01-r5/r4-counterexample-field-errata.json` · `bridge-01-r5/emit_r4_counterexample_field_errata.py` — REB5-OBS-02 정오표 신규 기록(R4 원본 무수정)
8. `bridge-01-r5/bridge_boundary.py` · `bridge-01-r5/bridge_dependency_manifest.py` · `bridge-01-r5/execution-input-manifest.json` — R5 경로·보호 목록(728), R5 의존성 매니페스트(schema `reb.r5.execution-input-manifest.1`, AST closure 9 + 명시 비-AST 3 = 관리 12파일 / 453,541B, CB-FINAL 3집합, `r3_dependency_relationship`의 R5 관계)
9. `bridge-01-r5/capture_r5_preservation_snapshot.py` · `bridge-01-r5/compare_r5_preservation.py` · `bridge-01-r5/post_validate_r5.py` · `bridge-01-r5/preservation-before.json` · `bridge-01-r5/preservation-after.json` · `bridge-01-r5/preservation-comparison.json` · `bridge-01-r5/post-validation.json` — 728 스냅샷·시험 구간 전후 대조·별도 단계 최종 728 사후 대조
10. `bridge-01-r5/reproduce_r5_prefix_counterexamples.py` · `bridge-01-r5/run_bridge_r5_tests.py` · `bridge-01-r5/emit_synthetic_trial_artifact.py` · `bridge-01-r5/build_execution_dependency_manifest.py` · `bridge-01-r5/finalize_r5_validation.py` · `bridge-01-r5/final-validation.json` · `bridge-01-r5/SHA256SUMS.txt` — 교정 전 반례 재현기·204 시험 실행기·산출물 빌더·최종 검증·원본 체크섬(36/36 OK)
11. `bridge-01-r5/bridge_command_pins.py` · `bridge-01-r5/bridge_evidence.py` · `bridge-01-r5/bridge_manifest_verify.py` · `bridge-01-r5/bridge_precheck_guard.py` · `bridge-01-r5/bridge_supervisor.py` · `bridge-01-r5/bridge_test_child.py` — R1/R2/R4 코드 유지(6파일, 회귀 기준·무변경; `bridge_test_child.py`는 경로·설명 문자열만 R5 갱신)

> 참고: R4 기준선 35파일은 직전 게시물 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)의 `bridge-01-r4/`에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)의 `bridge-01-r3/`에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 초기 검토는 첨부 번들로 제출됐습니다. R5 폴더에는 R5 산출물 37파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R5`)

아래 각 지적에 대해 **R5 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.4 신규 결함·관찰 5건 해소 확인 (`REB5-N02`·`REB5-N01`·`REB5-OBS-01~03`)

| ID | 심각도 | v14.4 지적(요지) | R5 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB5-N02** | High | 실패 정리 시 파일 객체 소유권 미확인 경로 삭제 — 생성 직후 연 객체와 현재 경로의 객체가 같은지 확인하지 않고 정규 파일이면 unlink할 수 있다. 또한 기존 파일 명시 교체 함수에 이번 작업 소유권 확인이 없다 | R5-A · `bridge_output_guard.py`, `bridge_boundary.py` | `_capture_opened_identity(fd)` — `os.open(O_WRONLY\|O_CREAT\|O_EXCL\|O_NOFOLLOW)` 직후 `fstat(fd)`로 `(dev, ino, regular)` 기록. `_cleanup_created_file(fd, path, opened_identity)` — FD를 한 번 닫고 `lstat(path)`가 **정규 파일(비심볼릭)이면서 `(dev, ino)`가 열린 객체와 정확히 같을 때만** `os.unlink(path)`(`REMOVED_OWN_CREATED_OBJECT`), 그 외 삭제 금지·잔존 보고(`PRESERVED_OPENED_IDENTITY_UNAVAILABLE`, `PRESERVED_PATH_NOW_SYMLINK`, `PRESERVED_PATH_NOT_REGULAR_FILE`, `PRESERVED_OBJECT_IDENTITY_MISMATCH`, `PRESERVED_LSTAT_FAILED:*`, `PRESERVED_UNLINK_FAILED:*`, `ALREADY_ABSENT`). 정리 결과는 `OutputRootGuardError.cleanup` / `.cleanup_record`·`_CLEANUP_EVENTS`에 첨부. `residue_zero_prioritized_over_safety=false`. `guarded_replace_text()` — 생성 소유권 기록(dev/ino) 또는 호출자 `owned_identity` 토큰 확인, 근거 없으면 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 현재 객체 `(dev, ino)` 불일치 시 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 open/ftruncate 전에 거부, open 후 열린 객체 `(dev, ino)` 재확인. `FILE_OBJECT_CLEANUP_POLICY`·`REPLACE_OWNERSHIP_POLICY` 선언, `PROTECTED_ROOTS`에 R4 산출물·R4 임시 루트 추가(728 대상). 시험 OUT-11~15 |
| **REB5-N01** | Medium | 승인 연결 사건의 동률 순서 증명 공백 — `stage_events`에 승인 연결 사건이 없어 승인 연결↔PRE-B 동률에서 `check_phase_order`가 `>=` 비교만으로 `order_proven=true`를 반환한다 | R5-B · `bridge_phase_evidence.py`, `bridge_approval.py` | `PHASE_SEQUENCE = ("PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH")`. `build_phase_after_approval`이 `HK_D7` 직후 **`PRE_A_APPROVAL_LINK` 사건**(`seq=2`, `at_utc=linked_at_utc`, `link_sha256`, 승인 바인딩·PRE-A digest 포함)을 실제 체인에 추가(모든 사건 `seq`·`prev_digest`/`digest` 체인 유지). `check_phase_order()` — `verify_chain`이 5단계 접두 순서·`seq` 일치·`link_sha256` 일치·저널 시각과 단계 시각 일치 검증, 필수 사건 목록에 `PRE_A_APPROVAL_LINK` 포함; 인접 4쌍(`PRE_A→HK_D7`, `HK_D7→PRE_A_APPROVAL_LINK`, `PRE_A_APPROVAL_LINK→PRE_B`, `PRE_B→DISPATCH`)의 **동률일 때만** `EQUAL_TIMESTAMP_ORDER_PROVEN_<LEFT>__<RIGHT>`(왼쪽·오른쪽 사건 존재 + `seq(left) < seq(right)`) blocking 검사, 누락·역순이면 `order_proven=false`. 결과에 `equal_timestamp_order_proofs`·`tie_break_policy`, `STAGE_TIME_RELATION_CONTRACT`에 `tie_break_requires_event_seq=true`·`event_chain_stages`·`approval_link_event_stage`·`equal_relation_pairs`. 시험 TS-07~10 |
| **REB5-OBS-01** | Medium(비차단 보강) | 최종 수용 확정 행·확정 사건·봉인 해시 교차검증 부족 — 확정 행의 `confirmation_event_seq`·`sealed_receipt_sha256` 변조를 잡지 못하고, 확정 커밋 성공과 사후 재조회 성공을 분리 표시하지 않는다 | R5-C · `bridge_ledger.py`, `bridge_pipeline.py` | `final_acceptance_state()` — ① 실행 행 바인딩 ② `sealed_receipt_sha256` ↔ `EXECUTION_COMPLETED` 이벤트 detail 봉인 해시 ③ `confirmation_event_seq`가 해당 실행의 `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq·execution_id·event_type·detail 내 해시 5종)를 가리키는지 확인. 결과 `checks` 4항목(`execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`)·`mismatch_reasons`. 행 부재(`record_present=false`, `FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`)와 행 존재·내용 불일치(`record_present=true`, `FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH` + 사유 코드 `EXECUTION_ROW_BINDING_MISMATCH`, `SEALED_RECEIPT_COMPLETION_EVENT_MISMATCH`, `CONFIRMATION_EVENT_SEQ_NOT_FOUND_IN_LEDGER_EVENTS`, `CONFIRMATION_EVENT_TYPE_MISMATCH:*`, `CONFIRMATION_EVENT_BELONGS_TO_OTHER_EXECUTION`, `CONFIRMATION_EVENT_HASH_RELATION_MISMATCH`) 분리. `recover()`·`verify_integrity()` 동일 판정. `bridge_pipeline.py` — `final_acceptance_transaction_committed=true/false`, `final_acceptance_post_commit_reread_verified=true/false`, `final_acceptance_post_read_state`(`POST_COMMIT_REREAD_VERIFIED` / `POST_COMMIT_REREAD_UNCONFIRMED`), `final_acceptance_post_state`, fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL`. 시험 FT-13~15 |
| REB5-OBS-02 | Low(비차단) | R4 `pre-fix-counterexamples-r4.json`의 REB4-N06 관측 필드 `uncertainty_transition_failed=false`는 전이 성공이 아니라 "실패 문자열 반환 노출 여부"를 계산한 값이다 | R5-D · `bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`, `r4-counterexample-field-errata.json`, 보고서 §8 | R4 원본 **무수정**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`, R4 `SHA256SUMS.txt` 핀 일치). 신규 `r4-counterexample-field-errata.json`(18:08:27 KST, `emit_r4_counterexample_field_errata.py`가 `guarded_create_text`로 전용 생성)과 상수·보고서 §8에 분리 기록: `transition_failure_injected=true`, `transition_attempts=1`, `transition_failure_directly_observed=true`, `failure_string_exposed_in_returned_summary=false`, `reread_persistent_state_after=RUNNING`, `r3_explicitly_terminated_reported=true`. N06 반례 유효성 유지. 시험 POST-04 |
| REB5-OBS-03 | Low(비차단) | 기존 시험 설명 문자열에 구형 세대 표기(`R3`·`658`) 잔존 | R5-D · `run_bridge_r5_tests.py` 설명 문자열, `STAGE_SEPARATION` | 기존 190 시험 ID 전원 유지, 설명만 현재 세대 기준 정리: `TR-04` "latest **R5** dependency manifest…", `OUT-01` "valid **R5** output/tmp roots accepted", `POST-01` "stage test vs final **728** post-validation separated". `STAGE_SEPARATION` `final_728_post_validation`·728엔트리(693+R4 35). 시험 POST-05 |

### 2.2 R5-A~R5-D 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R5-A | 실패 정리 파일 객체 소유권·교체 소유권 (`REB5-N02`) | `bridge_output_guard.py`, `bridge_boundary.py` | `_capture_opened_identity`·`_cleanup_created_file`(dev/ino 일치 시에만 unlink)·`guarded_replace_text` 소유권 게이트·정책 상수·보호 목록 728, OUT-11~15 |
| R5-B | 승인 연결 사건 동률 순서 증명 (`REB5-N01`) | `bridge_phase_evidence.py`, `bridge_approval.py` | `PHASE_SEQUENCE` 5단계·`PRE_A_APPROVAL_LINK` 사건(seq 2)·`EQUAL_TIMESTAMP_ORDER_PROVEN_*`·`equal_timestamp_order_proofs`·`tie_break_policy`·계약 갱신, TS-07~10 |
| R5-C | 최종 수용 확정 행·사건·봉인 해시 교차검증·사후 재조회 분리 (`REB5-OBS-01`) | `bridge_ledger.py`, `bridge_pipeline.py` | `final_acceptance_state()` 교차검증 4항목·사유 분리·`post_read_state`·fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL`, FT-13~15 |
| R5-D | 계측 필드 정오표 분리·구형 시험 설명 정리 (`REB5-OBS-02`·`REB5-OBS-03`) | `emit_r4_counterexample_field_errata.py`, `r4-counterexample-field-errata.json`, `bridge_output_guard.py`, 보고서 §8, `run_bridge_r5_tests.py` | R4 원본 무수정·정오표 신규 기록·상수·보고서 §8, 설명 문자열 R5/728 정리, POST-04~05 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r5.json`)

R4 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r4/`(35파일, `SHA256SUMS.txt` **34/34 일치**·원본 바이트 sha256 `d1899f846b88b46f01edaaaf710e30adbbfe481a90d92952a4e6cca4e4b14474`·읽기 전용 import/열람, 1바이트도 변경 없음)와 R3 기준선(`34/34 일치`), R2 기준선(`31/31 일치`), R1 기준선(`27/27 일치`)에서 3건 전부 재현(`counterexample_count=3`, `defect_reproduced_count=3`, `all_defects_reproduced=true`, `r4_originals_untouched=true`, `prefix_temp_root_residue=0`):

| ID | 심각도 | 관측값(R4 코드·산출물) |
|---|---|---|
| **REB5-N02** | High | R4 `_create_guarded` 실패 정리에서 경로에 놓인 **다른 객체를 삭제**(`r4_foreign_object_still_present_after_failure_cleanup=false`·`r4_foreign_object_content_after=null`), `r4_cleanup_used_os_stat_regular_then_unlink=true`, `r4_cleanup_checks_dev_ino_before_unlink=false`, `r4_guarded_replace_has_ownership_gate=false` |
| **REB5-N01** | Medium | R4 `stage_events`/`phase_sequence` = `[PRE_A, HK_D7, PRE_B, DISPATCH]`(`r4_link_stage_present_in_chain=false`), link==PRE-B 동률에서 `r4_check_phase_order_ok_with_tie=true`·`r4_order_proven_with_tie=true`, `r4_has_equal_timestamp_order_proofs=false` |
| **REB5-OBS-01** | Medium | R4 확정 행의 `confirmation_event_seq=999999`·`sealed_receipt_sha256=0*64` 변조 후에도 `r4_final_acceptance_state_after_tamper.confirmed=true`·`FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT`, `checks`/`mismatch_reasons` 부재, `r4_recover_completion_accepted_after_tamper=true`, 파이프라인 commit/사후재조회 상태 필드 부재 |

교정 후 동일 입력은 `test-results.json`의 OUT-11~15·TS-07~10·FT-13~15·POST-04~05에서 전부 차단·보존·거부·별도 상태로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R5)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → `confirm_final_acceptance()`(FINAL_ACCEPTANCE_CONFIRMED 행+이벤트 단일 트랜잭션) → 사후 재조회(`final_acceptance_post_state` 4/4, `POST_COMMIT_REREAD_VERIFIED`)**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R5`, `approval_record_id=SYNTH-TRIAL-APPROVAL-R5`(합성, 실제 발급 아님), `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_state.confirmed=true`(checks 4/4), `ledger_events` 11개(`APPROVAL_CONSUMED`…`EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**), `final_acceptance_record`(confirmation_event_seq 11, confirmed_at_utc `2026-12-30T09:08:23.962671Z`), `supervisor_result.go_persistent_verification.ok=true`, `auto_rerun_allowed=false`, `approval_reuse_allowed=false`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_evidence_revalidated=true`, 독립 비교 `all_match=true`; 증거 sha256 `f3f5b959dcc5acb97da640325c66879c274e23cefeb041f8593296d28013d4fd`(11,375B), 결과 sha256 `df367b3b44a6aa7dabeb652aca013a1a8179f895e4075972d0255a8f1647fd3e`(136B), 봉인 영수증 sha256 `b9b38dbd09afee1d65d89d2763341162ded62bbcac5b6cd716f1fb5ec710b36b`, 명령 핀 sha256 `9e57d65a41aaf0d88171147990b7a34af0bd18af6a2f77a77193482cf7baf651`, 승인 sha256 `fbe12ca1769c35f0f2e5fb3ef9a7d0bce94b42a34663e60c6d3e11057b6db102`.
- R5 교정 경로 확인: 실패 정리 시 경로에 다른 객체가 놓이면 타 객체 보존·잔존 보고(OUT-11) / 소유권 일치 시에만 자신이 만든 객체 삭제(OUT-12) / 소유권 확인 불가·심볼릭·비정규 시 보존+보고(OUT-13) / 교체 소유권 게이트(OUT-14) / 승인 연결 동률 seq 증명·누락·역순 차단(TS-07~09) / 확정 행 변조 검출·부재↔내용 불일치 분리(FT-13) / 커밋 성공+사후 재조회 실패 별도 상태(FT-14).
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(RI-01). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `file_object_ownership_cleanup_review` | R5-A · `REB5-N02` | `bridge_output_guard.py` `_capture_opened_identity(fd)`(open 직후 `fstat` dev/ino/regular 기록)·`_cleanup_created_file(fd, path, opened_identity)`(FD 닫기 후 `lstat` 정규 파일 + dev/ino 정확 일치 시에만 `os.unlink`, 그 외 보존·보고 코드)·`residue_zero_prioritized_over_safety=false`·`_CLEANUP_EVENTS`·예외 `.cleanup`/`.cleanup_record`·`_create_guarded` 2개 except 경로 모두 단일 헬퍼 사용·`FILE_OBJECT_CLEANUP_POLICY` 선언·`PROTECTED_ROOTS` R4 산출물·임시 루트 포함(728)·OUT-11~13·OUT-15 |
| `guarded_replace_ownership_review` | R5-A · `REB5-N02` | `guarded_replace_text()` — 생성 소유권 기록(dev/ino) 또는 호출자 `owned_identity` 토큰 확인(호출자 인자 확인), 근거 없으면 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`·불일치 시 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 open/ftruncate 전 거부·open 후 열린 파일 객체 `(dev, ino)` 재확인·`REPLACE_OWNERSHIP_POLICY`·OUT-14 |
| `approval_link_equal_timestamp_order_review` | R5-B · `REB5-N01` | `bridge_phase_evidence.PHASE_SEQUENCE` 5단계·`PRE_A_APPROVAL_LINK` 사건(seq 2, `at_utc=linked_at_utc`, `link_sha256`) 체인 추가·`build_phase_after_approval`·`bridge_approval.check_phase_order()` 5단계 접두·`seq`·`link_sha256`·저널 시각 검증·인접 4쌍 동률 `EQUAL_TIMESTAMP_ORDER_PROVEN_<LEFT>__<RIGHT>`(`seq(left) < seq(right)`)·`equal_timestamp_order_proofs`·`tie_break_policy`·`STAGE_TIME_RELATION_CONTRACT`(`tie_break_requires_event_seq=true`·`event_chain_stages`·`approval_link_event_stage`·`equal_relation_pairs`)·TS-07~10 |
| `final_acceptance_cross_verification_review` | R5-C · `REB5-OBS-01` | `bridge_ledger.final_acceptance_state()` — 실행 행 바인딩·`sealed_receipt_sha256` ↔ `EXECUTION_COMPLETED` 이벤트·`confirmation_event_seq` ↔ `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq·execution_id·event_type·detail 해시 5종)·`checks` 4항목·`mismatch_reasons`·행 부재(`FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`)↔내용 불일치(`FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH` + 사유 코드) 분리·`recover()`·`verify_integrity()` 동일 판정·FT-13·FT-15 |
| `post_commit_reread_state_separation_review` | R5-C · `REB5-OBS-01` | `bridge_pipeline.py` `final_acceptance_transaction_committed` vs `final_acceptance_post_commit_reread_verified`·`final_acceptance_post_read_state`(`POST_COMMIT_REREAD_VERIFIED`/`POST_COMMIT_REREAD_UNCONFIRMED`)·`final_acceptance_post_state`·fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL`(commit 성공 취소 없이 재조회 미확인만 별도)·FT-14 |
| `r4_counterexample_field_errata_review` | R5-D · `REB5-OBS-02` | R4 원본 무수정(sha256 `e219824b…41606d`·R4 `SHA256SUMS.txt` 핀 일치·`r4_original_unchanged_vs_sha256sums=true`)·`r4-counterexample-field-errata.json` 신규 기록·`bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·보고서 §8 정오표·`separated_observations` 6항목(`transition_failure_injected=true`, `transition_attempts=1`, `transition_failure_directly_observed=true`, `failure_string_exposed_in_returned_summary=false`, `reread_persistent_state_after=RUNNING`, `r3_explicitly_terminated_reported=true`)·POST-04 |
| `legacy_test_description_currentness_review` | R5-D · `REB5-OBS-03` | `run_bridge_r5_tests.py` 시험 설명 문자열 `TR-04`·`OUT-01` R5, `POST-01` 728·`STAGE_SEPARATION` 728 기준·기존 190 시험 ID 전원 보존(204 계획)·구형 `R3`·`658` 잔존 0·POST-05 |
| `synthetic_pipeline_r5_review` | R5 · `RI-01~10` · `synthetic-pipeline-trial.json` | R5 교정 경로 단일 흐름(PRE-A 원문→승인→합성 원장→Supervisor gate+영속 GO 검증→합성 자식→결과 캡처→디스크 재독해 증거→독립 비교→봉인→`VERIFIED`→최종 사전검증→`COMPLETED`→`confirm_final_acceptance()`→사후 재조회), `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_state.checks` 4/4, `ledger_events` 마지막 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11), `final_acceptance_record` 해시 5종 바인딩, `go_persistent_verification.ok=true`, `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, `comparison.all_match=true`, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_incident_record_review` | 728 보존·사고 기록·경계 | `preservation-comparison.json` 관리상 합계 **728엔트리 / 33,857,874B** `changed/missing/added=0/0/0`(기존 598 27,956,627B·R1 28 1,098,989B·R2 32 1,403,369B·R3 35 1,616,811B·R4 35 1,782,078B 각각 identical), 관측 구간 18:06:00~18:08:06 KST(126초), `post-validation.json` 728/728 `0/0/0`(별도 단계 18:06:00~18:09:42 KST), `claim_scope.proven_whole_period_no_change_warranty=false`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 `SHA256SUMS` 20/20·R1 27/27·R2 31/31·R3 34/34·R4 34/34, R2 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존(`R2_WRITE_INCIDENT_RECORD`, `original_write_prohibition_complied=false`)·**R3/R4/R5 신규 사고 0건**, R3 시작 시각 정오표 13:01:15→13:01:11 KST(R3 원본 무수정), `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, `approval_issued=false`·`REAL_EXECUTION_LAYER_READY=False`·`PRE_A=NOT_RUN`·`EXECUTION=BLOCKED` |
| `regression_and_trace_consistency_review` | 시험 204·추적·기대값 갱신 8건 | `test-results.json` **204/204 PASS / 0 FAIL**, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `preserved_130_ids_preserved=true`, `preserved_164_ids_preserved=true`, `preserved_190_ids_preserved=true`, `registered_ids_match_plan=true`, R5 신규 14(OUT-11~15·TS-07~10·FT-13~15·POST-04~05), 기대값·픽스처 갱신 8건(`TS-05` tie 픽스처·`POST-01` 728·`TR-02`·`RE-05`·`RI-09` 계획 총수 190→204·`TR-04`·`DEP-02`·`DEP-03` R5 매니페스트 키), `trace-consistency-check.json` `all_consistent=true`·`plan_equals_results=true`·`results_equals_trace=true`·`r5_new_ids_present=true`, `requirements-trace.json` 요구 키 **182개**, 카운터 전부 0·`counter_provenance` 4분류·`audit_measured` |

### 2.6 시험 매트릭스 확인 포인트 (204/204)

- `test-results.json`(schema `reb.r5.test-results.1`): **총 204 / PASS 204 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `preserved_130_ids_preserved=true`, `preserved_164_ids_preserved=true`, `preserved_190_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T18:07:30~18:08:01+09:00`, `output_root_guard.required_arg="--output-root"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- R3 신규 34개: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- R4 신규 26개(기존 164 ID 전원 보존): PA-06~10(5) · TS-04~06(3) · FT-07~12(6) · CF-01~04(4) · AR-01~03(3) · OUT-07~10(4) · POST-03(1).
- **R5 신규 14개**(기존 190 ID 전원 보존): OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2).
- 기존 190개 ID 중 기대값·픽스처를 갱신한 시험(보고, **8건**): ① `TS-05` — tie 픽스처가 승인 연결 저널 사건(`PRE_A_APPROVAL_LINK`) 시각까지 일치시킨 뒤(`_restamp_link`가 저널 사건·체인 재해시) 동률 시험 구성(동일 ID·동일 의미). ② `POST-01` — `FINAL_728_POST_VALIDATION`·728엔트리 기준. ③ `TR-02`·`RE-05`·`RI-09` — 시험 총수 190→204, `PRESERVED_190_IDS` 기준 추가. ④ `TR-04`·`DEP-02`·`DEP-03` — 의존성 매니페스트 키 `r5_execution_dependency_set`·`r4_12_vs_r5_12_relationship_documented` 반영. (`R-05`·`RI-10`·`TR-03`·`POST-03`은 이전 세대 관측 스냅샷·정오표 검증 그대로 유지.) 레거시 ID·의미는 보존.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=204`, `results_total=204`, `legacy_66_ids_present=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `preserved_190_ids_present=true`, `r5_new_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **182개** (`REB5-N02`·`REB5-N01`·`REB5-OBS-01~03`·`R5-OUT11~15`·`R5-TS07~10`·`R5-FT13~15`·`R5-POST04~05`·`R4-*`·`REB4-*`·`R3-*`·`REB3-*`·`REB2-*`·`R2-*` 등), 시험 204건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(24,478B, 205행 — 시작 헤더 1 + 시험 204).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER_READY=False` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R5 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지 + R3/R4/R5 신규 사고 0건)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R5 보고서 §6·이 요청서에 유지했습니다(`original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`). R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `31/31 OK`, R3 `34/34 OK`, R4 `34/34 OK`, R1·R2·R3·R4·기존 598 모두 전후 동일입니다. **R3·R4·R5 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(OUT-11~15, subprocess rc 78 확인). REB5-N02는 정적 결함이었고 실제 신규 보호 파일 손실은 관측되지 않았습니다(`R4_INCIDENT_STATUS_NOTE`).
- **투명 기재 ②(R3 시작 시각 정오표)**: R3 보고서의 시험 시작 시각 13:01:15 KST는 오기이며, 원시 기록(`test-results.json` `started_at_kst` `2026-12-30T13:01:11+09:00`, `test-log.txt` 첫 줄 `13:01:11.408`) 기준 **13:01:11 KST**가 정확합니다(R3 종료 시각 13:02:09 양쪽 일치). R3 원본 파일은 수정하지 않았고 R5에서도 그대로 유지합니다. `bridge_output_guard.R3_START_TIME_ERRATA`·R4 보고서 §8에 정오표로 기록되어 있습니다.
- **투명 기재 ③(R4 N06 반례 계측 필드 정오표, REB5-OBS-02)**: R4 `pre-fix-counterexamples-r4.json` 원본은 **수정하지 않았고**(sha256 `e219824b2123d5955f13a9c9031a3c7af455b840221483c1f42c7982aa41606d`, R4 `SHA256SUMS.txt` 핀 일치), 신규 `r4-counterexample-field-errata.json`·`bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·R5 보고서 §8에 `uncertainty_transition_failed=false`의 실제 의미(실패 문자열이 반환 summary에 노출됐는가)와 분리된 관측 6항목을 기록했습니다.
- **투명 기재 ④(종료 코드 계약 0/2/78)**: rc 0=OK, rc 2=CLI_USAGE_ERROR(argparse 필수 인자 누락 — 검사·쓰기 전), rc 78=POLICY_DENIED(보호/비허용/위험 대상 — guard 거부)로 의미를 구분해 `EXIT_CODE_CONTRACT`로 문서화되어 있습니다(REB4-OBS-01 유지).
- **투명 기재 ⑤(728 관측 구간)**: `preservation-comparison.json`의 대조는 `18:06:00~18:08:06 KST`(126초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 시험 종료 후 별도 단계(`18:06:00~18:09:42 KST`)의 최종 728 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 728엔트리 / 33,857,874B는 중복 미제거 관리 집계(기존 693 = 598 + R1 28 + R2 32 + R3 35, + R4 35)이며 신규 동결 범위 승인이 아닙니다.
- **투명 기재 ⑥(시험 기대값 갱신 8건)**: 기존 190개 시험 ID 중 기대값·픽스처를 갱신한 8건(`TS-05`, `POST-01`, `TR-02`, `RE-05`, `RI-09`, `TR-04`, `DEP-02`, `DEP-03`)을 보고서 §2.6에 명시했습니다. 레거시 ID·의미는 보존합니다.
- **투명 기재 ⑦(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다(§2.1·§2.6).
- **투명 기재 ⑧(R5-A 정리 정책)**: R5는 소유권 미확인 잔존을 자동 삭제하지 않고 보존·보고하는 정책을 채택했습니다(`residue_zero_prioritized_over_safety=false`). 잔존 0이 안전성보다 우선하지 않습니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R5 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R5-A~R5-D)**: R5-A 실패 정리 파일 객체 소유권·교체 소유권(`REB5-N02`) / R5-B 승인 연결 사건 동률 순서 증명(`REB5-N01`) / R5-C 최종 수용 확정 행·사건·봉인 해시 교차검증·사후 재조회 분리(`REB5-OBS-01`) / R5-D 계측 필드 정오표 분리·구형 시험 설명 정리(`REB5-OBS-02`·`REB5-OBS-03`).
- **교정 전 반례 재현**: **3/3 재현** (`pre-fix-counterexamples-r5.json`, 5,007B; R4 35파일 `SHA256SUMS.txt` 34/34 일치·무변경, R3 34/34, R2 31/31, R1 27/27 일치, `r4_originals_untouched=true`, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **204/204 PASS · 0 FAIL** (`test-results.json`, 189,804B; `test-log.txt`, 24,478B), 기존 190 ID 전원 보존 + R5 신규 14, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(39,589B) 요구 키 182개, 시험 204건 전원 `all_pass=true`; `trace-consistency-check.json`(561B) `all_consistent=true`(계획 204 = 결과 204 = 추적 204, 레거시 102·보존 130·보존 164·보존 190 ID 전원, `REB5-*`·`R5-*` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(46,422B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R5`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_state.checks` 4/4, `ledger_events` 11개(마지막 `FINAL_ACCEPTANCE_CONFIRMED`, seq 11), `final_acceptance_record`(증거 sha256 `f3f5b959dcc5acb97da640325c66879c274e23cefeb041f8593296d28013d4fd`, 결과 sha256 `df367b3b44a6aa7dabeb652aca013a1a8179f895e4075972d0255a8f1647fd3e`, 봉인 영수증 sha256 `b9b38dbd09afee1d65d89d2763341162ded62bbcac5b6cd716f1fb5ec710b36b`, 명령 핀 sha256 `9e57d65a41aaf0d88171147990b7a34af0bd18af6a2f77a77193482cf7baf651`, 승인 sha256 `fbe12ca1769c35f0f2e5fb3ef9a7d0bce94b42a34663e60c6d3e11057b6db102`, `confirmation_event_seq=11`, `confirmed_at_utc=2026-12-30T09:08:23.962671Z`), 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 독립 비교 `all_match=true`, 샌드박스 종료 후 삭제.
- **보존 검증(728엔트리)**: `preservation-comparison.json`(9,996B) — 기존 598(27,956,627B) + R1 28(1,098,989B) + R2 32(1,403,369B) + R3 35(1,616,811B) + R4 35(1,782,078B) = **관리상 합계 728엔트리 / 33,857,874B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 18:06:00~18:08:06 KST(126초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(5,981B) 별도 단계 최종 728 사후 대조 `728/728`, `0/0/0`, `all_identical=true`(18:06:00~18:09:42 KST); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·파일 수 28 유지, R2 `31/31`·파일 수 32 유지, R3 `34/34`·파일 수 35 유지, R4 `34/34`·파일 수 35 유지.
- **출력 루트 강제 가드**: `bridge_output_guard.py`(35,240B) — `--output-root` 필수, 허용 루트 2곳(`/workspace/downloads/iaas-real-execution-bridge-01-r5`, `/workspace/.tmp/iaas_bridge_01_r5`) 외 rc 78 hard-fail, `guarded_create_text()` O_EXCL·`verify_open_file_object()`(dev/ino·`/proc/self/fd`), `_capture_opened_identity`·`_cleanup_created_file`·`guarded_replace_text` 소유권 게이트, `FILE_OBJECT_CLEANUP_POLICY`·`REPLACE_OWNERSHIP_POLICY`, `EXIT_CODE_CONTRACT`(0/2/78), `R2_WRITE_INCIDENT_RECORD`·`R3_START_TIME_ERRATA`·`R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(26,341B) — schema `reb.r5.execution-input-manifest.1`, `cb_final_pin_sets` 3집합(`new_frozen_scope_approved=false`), R5 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 453,541B**, `r3_dependency_relationship`(`r4_12_vs_r5_12` 관계 포함), legacy 4집합 참조, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(13,874B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트(35파일 1,891,583B — 최종 검증·체크섬 생성 전 기준), 임시 잔존 0, 시험 204/204, 원본 20/20, R1 27/27, R2 31/31, R3 34/34, R4 34/34, 보존 728 동일.
- **원본 체크섬**: `bridge-01-r5/SHA256SUMS.txt` 36항목 `sha256sum -c` **36/36 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R5의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 3건과 204개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(18:06:00~18:08:06 KST 시험 구간 및 18:09:42 KST 별도 사후 대조) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 728엔트리 / 33,857,874B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원(R1 `SHA256SUMS` 27/27 OK)을 `R2_WRITE_INCIDENT_RECORD`·보고서 §6·매니페스트·이 요청서에 그대로 유지했습니다. R3·R4·R5 신규 사고 0건입니다.
- **R3 시작 시각 정오표**: R3 원본은 수정하지 않았고, R3 보고서 13:01:15 KST는 오기이며 원시 기록 기준 13:01:11 KST가 정확합니다(R4 보고서 §8·`R3_START_TIME_ERRATA`·R5에서 유지).
- **R4 N06 계측 필드 정오표**: R4 원본은 수정하지 않았고, 신규 기록 `r4-counterexample-field-errata.json`·상수·R5 보고서 §8에 분리했습니다(REB5-OBS-02).
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R4 기준선 35파일은 `iaas-bridge-01-r4-pilot-014/`(커밋 `a5ca83bafc0114a5dc1514fa08c642cdf176cada`)에, R3 기준선 35파일은 `iaas-bridge-01-r3-pilot-013/`(커밋 `168c6ab607967c41d6028732e1d30f0ca11fcf72`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 40파일 전체를 담은 **단일 원문 번들**(`all40.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r5/00-BRIDGE-01-R5-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R5 보고서 — REB5-N02·N01 정식 교정 + OBS-01~03 보강, 합성 회귀 204/204, 보존 728 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 제한 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R5` (Astra Handover v14.4 / `Pilot-014` Round 5 `FAIL — LIMITED R5 REMEDIATION REQUIRED` 반영, 기존 원본·R1·R2·R3·R4 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R4-PILOT-014-R5/reply-raw.txt` (2,703행, sha256 `c9ed8e5f8f6a97cacbe6331c293b695d2e1b62d594793a68536cdda18240509b`, 2026-12-30 15:36:13 KST 기준) |
| 기준선(수정 금지) | R4 `/workspace/downloads/iaas-real-execution-bridge-01-r4/` 35파일/1,782,078 B — `SHA256SUMS.txt` **34/34 OK** (sha256 `d1899f84…b14474`) · R3 35파일 **34/34 OK** · R2 32파일 **31/31 OK** · R1 28파일 **27/27 OK** · 원본 bridge-01 21파일 **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r5/` (임시 `/workspace/.tmp/iaas_bridge_01_r5/` — 종료 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **728엔트리 / 33,857,874 B** (기존 693 = 598 + R1 28 + R2 32 + R3 35, + R4 35) 전후 대조 **changed/missing/added = 0/0/0** |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 190개 시험 ID 보존·통과 | **190/190 PASS** (레거시 66 + R1 36 + R2 28 + R3 34 + R4 26 — ID 전원 유지) |
| R5 신규 시험 | **14/14 PASS** — OUT-11~15(5) · TS-07~10(4) · FT-13~15(3) · POST-04~05(2) |
| 전체 합성 시험 | **204/204 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) — 시험 구간 18:07:30~18:08:01 KST |
| 교정 전 반례 재현(pre-fix) | **3/3 재현** (`pre-fix-counterexamples-r5.json`, 18:08:18 KST) — `REB5-N02` · `REB5-N01` · `REB5-OBS-01` 핵심, R4 폴더를 읽기 전용 import/열람, R4 34/34·R3 34/34·R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **728엔트리 / 33,857,874 B** `0/0/0` — before 18:06:00 → after 18:08:06 KST (126초), 기존 693(598+R1 28+R2 32+R3 35) 및 R4 35 각각 동일 (`preservation-comparison.json`) |
| 최종 사후 대조(별도 단계) | `post_validate_r5.py` → `post-validation.json` **728엔트리 `0/0/0`** (별도 시점 fresh 스냅샷, 전용 생성 `guarded_create_text` 경유, 시험 단계와 분리) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_state.confirmed=true`(checks 4/4), `ledger_events` 마지막 사건 `FINAL_ACCEPTANCE_CONFIRMED`(seq 11) |
| 출력 루트 강제 가드 | `bridge_output_guard.py` — `--output-root` 필수, 보호 경로(R4 산출물·R4 임시 포함)·비허용·심볼릭 이탈·prefix 혼동·traversal 시 **rc 78**, 인자 누락 시 **rc 2**, 신규 산출물 **O_EXCL + 파일 객체 정합** 전용 생성, 실패 정리 **소유권(dev/ino) 확인 후에만 unlink**, 교체는 **이번 작업 소유 객체로 한정** |
| 의존성 매니페스트 | `execution-input-manifest.json` — R5 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 453,541 B**, CB-FINAL 3집합 분리 유지, self-verification `ok=true` |

---

## 1. REB5-N02·N01 + OBS-01~03 대응표

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| **REB5-N02** (REB4-N04 잔여) | **High** | R5-A | `bridge_output_guard.py` — `_cleanup_created_file` 단일 정리 소유자, `_capture_opened_identity`(open 직후 fstat dev/ino), `guarded_replace_text` 소유권 게이트, `FILE_OBJECT_CLEANUP_POLICY`·`REPLACE_OWNERSHIP_POLICY` | OUT-11~15 |
| **REB5-N01** (REB4-N02 잔여) | **Medium** | R5-B | `bridge_phase_evidence.py` — `PHASE_SEQUENCE` 5단계 + `PRE_A_APPROVAL_LINK` 사건(seq 2) 체인 포함, `STAGE_TIME_RELATION_CONTRACT` 동률 정책 갱신 / `bridge_approval.py` — `check_phase_order` 동률 시 사건 순번 증명 강제(`EQUAL_TIMESTAMP_ORDER_PROVEN_*`), `equal_timestamp_order_proofs`·`tie_break_policy` | TS-07~10 |
| **REB5-OBS-01** | Medium | R5-C | `bridge_ledger.py` — `final_acceptance_state` 완전 교차검증(확정 사건 seq·유형·해시관계, 봉인 해시↔`EXECUTION_COMPLETED` 이벤트, 부재/내용불일치 사유 분리) / `bridge_pipeline.py` — `final_acceptance_transaction_committed` vs `final_acceptance_post_commit_reread_verified`/`final_acceptance_post_read_state` 분리, 사후 조회 실패 fault | FT-13~15 |
| **REB5-OBS-02** | Low·비차단 | R5-D | R4 원본 무수정 — `R4_N06_COUNTEREXAMPLE_FIELD_ERRATA` 상수 + 신규 기록 `r4-counterexample-field-errata.json`(`emit_r4_counterexample_field_errata.py`) + 본 보고서 **§8 정오표** | POST-04 |
| **REB5-OBS-03** | Low·비차단 | R5-D | 기존 시험 설명 문자열 정리(TR-04·OUT-01 R5, POST-01 728) — 190개 시험 ID 보존 | POST-05 |

---

## 2. 지적별 교정 상세

### 2.1 REB5-N02 (High) — 실패 정리 시 파일 객체 소유권 미확인 삭제 차단(R5-A)

- **교정 전 R4 동작**(`pre-fix-counterexamples-r5.json` `REB5-N02`): R4 `_create_guarded`는 `os.open(O_EXCL)` 후 검증·쓰기에 실패하면 `except OutputRootGuardError`에서 `os.stat(p)`가 정규 파일이기만 하면 `os.unlink(p)`를 수행했고, `except Exception`에서는 무조건 `os.unlink(p)`를 시도했다. 경로에 다른 객체가 놓이면 **그 다른 객체를 삭제**한다(재현 관측: `r4_foreign_object_still_present_after_failure_cleanup=false`, `r4_cleanup_checks_dev_ino_before_unlink=false`, `r4_guarded_replace_has_ownership_gate=false`).
- **R5 교정**:
  - `_capture_opened_identity(fd)` — `os.open(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW)` 직후 `fstat(fd)`로 이번 작업이 연 파일 객체의 `(dev, ino, regular)`를 기록한다(O_EXCL이므로 직전까지 경로에 없던 객체임이 보장됨).
  - `_cleanup_created_file(fd, path, opened_identity)` — **FD 생명주기와 정리 책임을 한 곳에서 관리**하는 단일 헬퍼. FD를 한 번 닫고, `lstat(path)`가 **정규 파일(비심볼릭)이면서 (dev, ino)가 열린 객체와 정확히 같을 때만** `os.unlink(path)` 수행(`REMOVED_OWN_CREATED_OBJECT`). 그 외에는 삭제하지 않고 잔존을 보고한다:
    - `PRESERVED_OPENED_IDENTITY_UNAVAILABLE` (fstat 실패 등 소유권 확인 불가)
    - `PRESERVED_PATH_NOW_SYMLINK` / `PRESERVED_PATH_NOT_REGULAR_FILE`
    - `PRESERVED_OBJECT_IDENTITY_MISMATCH` (경로에 다른 객체가 놓임 — 타 객체 보존)
    - `PRESERVED_LSTAT_FAILED:*`, `PRESERVED_UNLINK_FAILED:*`, `ALREADY_ABSENT`
    정리 결과는 예외의 `.cleanup`(OutputRootGuardError) / `.cleanup_record`(기타 예외)에 첨부되고, `_CLEANUP_EVENTS`에 계측 기록이 남는다. **잔존 0을 안전성보다 우선하지 않는다**(`residue_zero_prioritized_over_safety=false`).
  - `guarded_replace_text` — §8.7 보강: **이번 작업 소유권**을 먼저 확인한다. ① 이 가드가 `guarded_create_*`로 전용 생성한 경로의 생성 소유권 기록(dev/ino), 또는 ② 호출자가 이번 작업에서 넘긴 `owned_identity` 토큰. 소유권 근거가 없으면 `WRITE_REPLACE_OWNERSHIP_UNCONFIRMED`, 현재 객체의 (dev, ino)가 소유 토큰과 다르면 `WRITE_REPLACE_OWNERSHIP_MISMATCH`로 **open/ftruncate 전에 거부**하며, open 후에도 열린 파일 객체의 (dev, ino)가 소유 토큰과 같은지 한 번 더 확인한다. 기존 세대·원본은 이미 `PROTECTED_ROOTS`에서 open 전에 거부된다. 최종 제출 산출물은 전부 신규 전용 생성(`guarded_create_text`)만 사용한다.
  - `PROTECTED_ROOTS`에 **R4 산출물 폴더·R4 임시 루트**(`iaas_bridge_01_r4`, `_trial`, `_prefix`)를 추가해 728엔트리 보호 집합을 강제한다.
  - `R2_WRITE_INCIDENT_RECORD`에 `r5_new_protected_write_incidents_reported=0`을 추가(과거 08:49 위반 기록은 `original_write_prohibition_complied=false` 그대로 보존). `R4_INCIDENT_STATUS_NOTE` — R4 신규 사고 0, REB5-N02는 **정적 결함**이며 실제 사고 관측이 아니다.
- 시험: OUT-11(경로 교체 후 실패 → 타 객체 보존 `PRESERVED_OBJECT_IDENTITY_MISMATCH`·잔존 보고, 열린 자신의 inode는 이동 보존), OUT-12(소유권 일치 시 자신이 만든 객체만 삭제·`_CLEANUP_EVENTS` 기록), OUT-13(소유권 확인 불가·심볼릭 링크·비정규 파일·fstat 실패 시 모두 보존+보고), OUT-14(교체 소유권: 미소유 기존 파일 거부·가드 생성 파일 허용·객체 교체 거부·명시 토큰 허용/불일치 거부), OUT-15(R4 기준선 보호·728 정책 상수·사고 기록 보존).

### 2.2 REB5-N01 (Medium) — 승인 연결 사건의 동률 순서 증명(R5-B)

- **교정 전 R4 동작**(`pre-fix-counterexamples-r5.json` `REB5-N01`): R4 `stage_events`는 `[PRE_A, HK_D7, PRE_B, DISPATCH]` 4개뿐이라 `PRE_A_APPROVAL_LINK` 사건이 없었고, 승인 연결↔PRE-B 동률에서 `check_phase_order`는 `>=` 비교만으로 `ok=true`·`order_proven=true`를 반환했다(관측: `r4_link_stage_present_in_chain=false`, `r4_order_proven_with_tie=true`, `r4_has_equal_timestamp_order_proofs=false`).
- **R5 교정**:
  - `bridge_phase_evidence.PHASE_SEQUENCE = ("PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH")`. `build_phase_after_approval`이 `HK_D7` 직후 **`PRE_A_APPROVAL_LINK` 사건**(`seq=2`, `at_utc=linked_at_utc`, `link_sha256`, 승인 바인딩·PRE-A digest 포함)을 실제로 체인에 추가한다(모든 사건에 명시 `seq` 기록·`prev_digest`/`digest` 체인 유지).
  - `bridge_approval.check_phase_order`: `verify_chain`이 5단계 접두 순서·`seq` 필드 일치·link 사건의 `link_sha256` 일치·저널 시각과 단계 시각 일치를 검증하고, 필수 사건 목록에 `PRE_A_APPROVAL_LINK`를 포함한다. 이어서 인접 관계 4쌍(`PRE_A→HK_D7`, `HK_D7→PRE_A_APPROVAL_LINK`, `PRE_A_APPROVAL_LINK→PRE_B`, `PRE_B→DISPATCH`)에 대해 **동률일 때만** `EQUAL_TIMESTAMP_ORDER_PROVEN_<LEFT>__<RIGHT>` 검사를 추가한다 — 왼쪽·오른쪽 사건이 모두 체인에 있고 `seq(left) < seq(right)`여야 통과. 누락·역순이면 이 코드가 blocking에 들어가고 `order_proven=false`가 된다. 결과에 `equal_timestamp_order_proofs`(4쌍 각각 `equal/proven/method/left_seq/right_seq`)와 `tie_break_policy`를 기록한다.
  - `STAGE_TIME_RELATION_CONTRACT`에 `tie_break_requires_event_seq=true`, `event_chain_stages`, `approval_link_event_stage`, `equal_relation_pairs`를 명시해 선언과 구현이 일치한다.
- 시험: TS-07(link==PRE-B 동률 → seq 2<3으로 증명·통과), TS-08(동률인데 link 사건 누락 또는 link/PRE-B 사건 역순 → `EQUAL_TIMESTAMP_ORDER_PROVEN_PRE_A_APPROVAL_LINK__PRE_B` 차단·`order_proven=false`), TS-09(HK-D7==link 동률 동일 정책: 증명 통과/누락 거부), TS-10(엄격 증가 정상·1µs 역전 2종 회귀 유지·체인 seq 0..4).

### 2.3 REB5-OBS-01 (Medium) — 최종 수용 확정 행·확정 사건·봉인 해시 교차검증(R5-C)

- **교정 전 R4 동작**(`pre-fix-counterexamples-r5.json` `REB5-OBS-01`): R4 `final_acceptance_state`는 실행 행과 evidence/result/command_pin/approval 4개 해시만 비교했고, `confirmation_event_seq`와 `sealed_receipt_sha256`은 확인하지 않았다. 확정 행의 `confirmation_event_seq=999999`·`sealed_receipt_sha256=0*64`로 변조해도 `confirmed=true`·`FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT`로 보고됐다.
- **R5 교정**:
  - `bridge_ledger.final_acceptance_state`가 ① 실행 행 바인딩 ② `sealed_receipt_sha256` ↔ `EXECUTION_COMPLETED` 이벤트 detail의 봉인 해시 대조 ③ `confirmation_event_seq`가 **해당 실행의** `FINAL_ACCEPTANCE_CONFIRMED` 이벤트(seq·execution_id·event_type·detail 내 해시 5종 관계)를 가리키는지 확인한다. 결과에 `checks` 4항목과 `mismatch_reasons`를 담고, **행 부재**(`record_present=false`, `FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT`)와 **행 존재·내용 불일치**(`record_present=true`, `FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH` + 사유 코드: `EXECUTION_ROW_BINDING_MISMATCH`, `SEALED_RECEIPT_COMPLETION_EVENT_MISMATCH`, `CONFIRMATION_EVENT_SEQ_NOT_FOUND_IN_LEDGER_EVENTS`, `CONFIRMATION_EVENT_TYPE_MISMATCH:*`, `CONFIRMATION_EVENT_BELONGS_TO_OTHER_EXECUTION`, `CONFIRMATION_EVENT_HASH_RELATION_MISMATCH`)를 구분한다. `recover()`·`verify_integrity()`도 이 강화된 판정을 그대로 사용한다.
  - `bridge_pipeline.py` — 확정 트랜잭션 **commit 성공**과 **사후 재조회 성공**을 별도 상태로 표시: `final_acceptance_transaction_committed=true/false`, `final_acceptance_post_commit_reread_verified=true/false`, `final_acceptance_post_read_state`(`POST_COMMIT_REREAD_VERIFIED` / `POST_COMMIT_REREAD_UNCONFIRMED`), `final_acceptance_post_state`(재조회 시 `final_acceptance_state` 결과). 사후 재조회 실패 fault `FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL` 추가 — commit 성공은 취소하지 않고 재조회 미확인만 별도로 남긴다.
- 시험: FT-13(정상 교차검증 4/4·확정 사건 seq 일치 / 확정 행 부재 사유 분리 / 봉인 해시 변조·확정 사건 seq 부재·유형 불일치·행 증거 해시 변조 각각 검출, 변조 ledger는 샌드박스 및 트리거 복원 후 재개방), FT-14(commit 성공+사후 재조회 실패 시 완료·확정은 참이나 재조회 미확인 별도 필드, 새 연결 recover는 완료 수용·승인 재사용 금지 / 정상 실행은 VERIFIED), FT-15(정상 흐름에서 확정 행 ↔ `FINAL_ACCEPTANCE_CONFIRMED` 이벤트 ↔ `EXECUTION_COMPLETED` 봉인 해시의 end-to-end 관계).

### 2.4 REB5-OBS-02 (Low) — N06 반례 계측 필드 의미 분리(R5-D)

- R4 `pre-fix-counterexamples-r4.json`의 `observation.uncertainty_transition_failed=false`는 실제 전이 실패 여부가 아니라 **실패 문자열이 반환 summary에 노출됐는지**를 계산한 값이었다(R3가 예외를 삼켰기 때문에 false). R4 원본은 **수정하지 않았다**(sha256 `e219824b…41606d`, R4 `SHA256SUMS.txt` 핀과 일치).
- 신규 기록 `r4-counterexample-field-errata.json`(18:08:27 KST, `emit_r4_counterexample_field_errata.py`가 `guarded_create_text`로 전용 생성)과 `bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`·본 보고서 **§8 정오표**에 다음을 분리 기록: `transition_failure_injected=true`, `transition_attempts=1`, `transition_failure_directly_observed=true`, `failure_string_exposed_in_returned_summary=false`, `reread_persistent_state_after=RUNNING`, `r3_explicitly_terminated_reported=true`. 반례 N06 자체의 유효성(반환 명시 종결 true ↔ 영속 RUNNING 모순)은 유지한다.
- 시험: POST-04(상수 분리 필드·R4 원본 해시 불변·방출 스크립트 가드 경계 확인).

### 2.5 REB5-OBS-03 (Low) — 구형 세대 표기 시험 설명 정리(R5-D)

- 기존 시험 ID 190개는 전부 유지하고, 설명 문자열만 현재 세대 기준으로 정리했다: `TR-04` "latest **R5** dependency manifest…", `OUT-01` "valid **R5** output/tmp roots accepted", `POST-01` "stage test vs final **728** post-validation separated (OBS-01)". `STAGE_SEPARATION`도 `final_728_post_validation`·"728엔트리(693+R4 35)" 기준으로 갱신.
- 시험: POST-05(세 설명 문자열이 R5/728 기준이며 R3·658 잔존 없음, 190개 기존 ID가 204 계획에 전원 존재).

### 2.6 기존 190개 시험 유지 및 기대값 갱신(문서화)

- 190개 ID 전원 보존 — 연속 ID 확장: OUT-11~15 · TS-07~10 · FT-13~15 · POST-04~05 추가.
- 계약 변화에 따른 기대값·픽스처 갱신:
  1. `TS-05` — tie 픽스처가 이제 승인 연결 저널 사건(`PRE_A_APPROVAL_LINK`) 시각까지 일치시킨 뒤(테스트 헬퍼 `_restamp_link`가 저널 사건·체인 재해시) 동률 시험을 구성한다(동일 ID·동일 의미: link==PRE-B 동률 허용, 이제 사건 순번 증명으로 통과).
  2. `POST-01` — 별도 후처리 산출물 명칭 `FINAL_728_POST_VALIDATION`·728엔트리 기준으로 단언 갱신.
  3. `TR-02`·`RE-05`·`RI-09` — 시험 총수 190→204, `PRESERVED_190_IDS` 기준 추가.
  4. `TR-04`·`DEP-02`·`DEP-03` — 의존성 매니페스트 키 `r5_execution_dependency_set`·`r4_12_vs_r5_12_relationship_documented` 반영(검증 강도 동일).
  5. `R-05`·`RI-10`·`TR-03`·`POST-03` — 이전 세대(R1·R2·R3) 관측 스냅샷·정오표 검증 그대로 유지(R3·R2·R1 원본 무수정 확인).

---

## 3. 합성 회귀시험 204/204

| 세대 | 그룹 | 시험 수 | PASS |
|---|---|---:|---:|
| 원본 | A·B·C·D·F·G·R·Z | 66 | 66 |
| R1 추가 | RE·RB·RC·RF·RI | 36 | 36 |
| R2 추가 | AP·SG·EV·TR | 28 | 28 |
| R3 추가 | OUT(6)·PA(5)·TS(3)·GO(5)·FT(6)·REC(4)·DEP(3)·POST(2) | 34 | 34 |
| R4 추가 | PA-06~10(5)·TS-04~06(3)·FT-07~12(6)·CF-01~04(4)·AR-01~03(3)·OUT-07~10(4)·POST-03(1) | 26 | 26 |
| **R5 추가** | **OUT-11~15(5)·TS-07~10(4)·FT-13~15(3)·POST-04~05(2)** | **14** | **14** |
| **합계** | | **204** | **204** |

- 시험 시각 18:07:30~18:08:01 KST(약 31초), `test-results.json` `total=204/passed=204/failed=0/all_pass=true`, `preserved_190_ids_preserved=true`, `r5_new_tests_total=14`.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `preserved_130_ids_present=true`, `preserved_164_ids_present=true`, `preserved_190_ids_present=true`, `r5_new_ids_present=true`, `required_requirement_keys_present=true`, `result_failed_ids=[]`, `all_consistent=true`.
- 요구 추적 신규 키: `REB5-N01`·`REB5-N02`·`REB5-OBS-01`·`REB5-OBS-02`·`REB5-OBS-03` + `R5-OUT11~15`·`R5-TS07~10`·`R5-FT13~15`·`R5-POST04~05`.

---

## 4. 교정 전 반례 재현 3/3 (`pre-fix-counterexamples-r5.json`, 18:08:18 KST)

| ID | R4 기준선 재현 관측 | 증거 유형 |
|---|---|---|
| REB5-N02 | R4 `_create_guarded` 실패 정리에서 경로에 놓인 **다른 객체를 삭제**(`r4_foreign_object_still_present_after_failure_cleanup=false`), dev/ino 확인 없음, `guarded_replace_text` 소유권 게이트 없음 | 실행 관측(R4 가드 읽기 전용 import) |
| REB5-N01 | R4 `stage_events`=[PRE_A, HK_D7, PRE_B, DISPATCH]에 승인 연결 사건 없음, link==PRE-B 동률에서 `order_proven=true`, 동률 순번 증명 필드 없음 | 실행 관측(R4 phase/approval import) |
| REB5-OBS-01 | R4 확정 행의 `confirmation_event_seq=999999`·`sealed_receipt_sha256=0*64` 변조 후에도 `final_acceptance_state` `confirmed=true`·`RECORD_PRESENT`, `checks`/`mismatch_reasons` 부재, 파이프라인 commit/사후재조회 상태 필드 부재 | 실행 관측(R4 ledger import, 샌드박스 변조 ledger) |

R4 기준선 35파일 `SHA256SUMS` 34/34 일치(sha256 `d1899f84…b14474`), R3 34/34·R2 31/31·R1 27/27 일치, 임시 잔존 0. R4/R3/R2/R1 폴더에는 어떤 쓰기도 하지 않았다.

---

## 5. 합성 EX-08급 통합 파이프라인 (`synthetic-pipeline-trial.json`, 18:08:23 KST)

- execution_id `EXEC-SYNTH-TRIAL-R5`, approval_record_id `SYNTH-TRIAL-APPROVAL-R5`(합성, 실제 발급 아님), `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- 상태 전이 8단계: `REQUESTED → VALIDATED → AUTHORIZED → DISPATCH_MARKED → RUNNING → RESULT_CAPTURED → VERIFIED → COMPLETED`.
- 영속 사건 11개: `APPROVAL_CONSUMED`, `DISPATCH_OWNERSHIP_ACQUIRED`, `PRE_GO_GATES_VERIFIED`, `SPAWN_GATE_CONFIRMED`, `CHILD_SPAWNED`, `GO_SENT`, `RESULT_CAPTURED`, `EVIDENCE_RECORDED`, `EVIDENCE_SEALED`, `EXECUTION_COMPLETED`, **`FINAL_ACCEPTANCE_CONFIRMED`**(seq 11).
- 증거 sha256 `f3f5b959…d4fd`(11,375 B), 결과 `df367b3b…fd3e`(136 B), 봉인 영수증 `b9b38dbd…0b36b`(1,754 B), 명령 핀 `9e57d65a…f651`, 합성 승인 원문 sha256 `fbe12ca1…db102`.
- 최종 수용 확정: `final_acceptance_confirmed=true`, `final_acceptance_confirmation_recorded=true`, `final_acceptance_transaction_committed=true`, `final_acceptance_post_commit_reread_verified=true`, `final_acceptance_post_read_state=POST_COMMIT_REREAD_VERIFIED`, `final_acceptance_post_state.checks` 4/4(`execution_row_binding`, `completion_event_sealed_receipt_recorded`, `sealed_receipt_matches_completion_event`, `confirmation_event_seq_bound`), `confirmation_event_seq=11`.
- 완료 전 검증 11개 조건 `confirmed=true`, 증거 생성바이트=디스크 바이트, 디스크 재독해 해시=원장 해시, GO 영속 재조회 8개 조건 충족.

---

## 6. 보존 728엔트리 대조

| 항목 | 시험 구간(before→after) | 별도 사후(post-validation) |
|---|---:|---:|
| before | 18:06:00 KST | 18:06:00 KST |
| after | 18:08:06 KST | 18:09:42 KST |
| 엔트리 | 728 | 728 |
| 바이트 | 33,857,874 | 33,857,874 |
| changed / missing / added | 0 / 0 / 0 | 0 / 0 / 0 |
| 기존 598 / R1 28 / R2 32 / R3 35 / R4 35 동일 | true / true / true / true / true | true / true / true / true / true |
| 이전 693 합계 동일 | true (32,075,796 B) | true |
| 연속 무변경 보증 | false (시점 간 동일성만 입증) | false |

728 = 기존 693(598 + R1 28 + R2 32 + R3 35) + R4 35(1,782,078 B). 중복 미제거 관리 집계이며 신규 동결 범위 승인이 아니다. R2 08:49 KST R1 4파일 덮어쓰기 사고 기록은 `R2_WRITE_INCIDENT_RECORD`에 `original_write_prohibition_complied=false`·`incident_disclosed=true`·`byte_restore_reported=true`로 그대로 보존. R3/R4/R5 신규 보호 쓰기 사고 0건.

---

## 7. 실행 의존성 매니페스트 (`execution-input-manifest.json`)

- R5 AST import closure **9파일**: `bridge_approval.py`, `bridge_boundary.py`, `bridge_command_pins.py`, `bridge_evidence.py`, `bridge_ledger.py`, `bridge_phase_evidence.py`, `bridge_pipeline.py`, `bridge_precheck_guard.py`, `bridge_supervisor.py`.
- 명시 비-AST **3파일**: `bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_test_child.py`.
- 관리 의존 집합 **12파일 / 453,541 B** — AST 9 + 명시 3, 중복 0. R2 11 → R3 12 → R4 12 → R5 12 동일 집합(내부 변경만).
- CB-FINAL 3집합 유지: `CB_FINAL_TRUST_BASELINE_5`(5) / `CB_FINAL_RUNTIME_MEASURE_5`(5) / `CB_FINAL_UNION_REFERENCE_6`(6, 관계 표현 전용·`new_frozen_scope_approved=false`).
- 보존 참조: bridge-01 원본 21, R1 28, R2 32, R3 35, R4 35(신규 추가, 읽기 전용). `self_verification_on_build.ok=true`.

---

## 8. 정오표 (REB5-OBS-02)

**대상: R4 `pre-fix-counterexamples-r4.json`의 REB4-N06 관측 필드 `uncertainty_transition_failed` (R4 원본 무수정)**

| 구분 | 값/의미 |
|---|---|
| R4 필드 `uncertainty_transition_failed` | `false` — 실제로는 **"실패 문자열이 반환 summary에 노출되었는가"**를 계산한 값(R3가 예외를 삼켜 문자열이 노출되지 않아 false) |
| 전이 실패 주입 여부 | `true` — 반례 생성기의 wrapper가 `mark_uncertain` 호출 시 `RuntimeError('INJECTED_PREFIX_R4_UNCERTAIN_RECORD_FAILURE')`를 발생시킴 |
| 전이 시도 횟수 | `1` |
| 전이 실패 직접 관측 여부 | `true` (주입 예외 발생) |
| 실패 문자열의 반환 객체 노출 여부 | `false` (위 R4 필드가 실제로 측정한 값) |
| 재조회한 영속 상태 | `RUNNING` |
| R4 보고 `r3_explicitly_terminated` | `true` — 반환값과 영속 상태의 모순은 유효 |

**정정: R4 N06 반례의 유효성은 유지하되, `uncertainty_transition_failed=false`를 "전이 성공"으로 해석해서는 안 된다.** 위 다섯 항목은 신규 기록 `r4-counterexample-field-errata.json`과 `bridge_output_guard.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA`에 분리 기록했다. R4 원본 JSON sha256 `e219824b…41606d`는 R4 `SHA256SUMS.txt` 핀과 동일하다.

---

## 9. 경계·미확인 사항

- `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 실제 제품 663건 NOT_RUN · `D-03` 완전 분리 · `/workspace/dart` 무변경(보호 목록·가드 시험으로 지지, 독립 호스트 실측 미수행).
- 실제 HK 승인 채널·외부 실행자·원장 위치·L3 실측은 미확정이며 이번 R5는 합성·정적 범위다. 독립 재실행·전 파일 원본 바이트 재해시는 Astra 검토 단계 몫이다.
- 미관측 과금·OS 전체 쓰기를 0으로 승격하지 않는다(카운터 출처 4분류 `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED` 유지).
- R1·R2·R3·R4 원본 및 08:49 사고 기록은 변경·축소 없이 보존한다.
- REB5-N02는 정적 결함이었고 실제 신규 보호 파일 손실은 관측되지 않았다. R5는 소유권 미확인 잔존을 자동 삭제하지 않고 보존·보고하는 정책을 채택했다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 5건(`REB5-N02`·`REB5-N01`·`REB5-OBS-01`·`REB5-OBS-02`·`REB5-OBS-03`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R5-A~R5-D 트랙별 확인 결과, ④ 204개 시험(기존 190 + R5 신규 14 OUT/TS/FT/POST) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 3/3 재현 타당성 확인, ⑥ R5 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 728엔트리 `0/0/0`·관측 범위(시험 구간/별도 사후 대조)·08:49 KST 사고 기록 보존 및 R3/R4/R5 신규 사고 0건·R3 시작 시각 정오표(13:01:15→13:01:11 KST)·R4 N06 계측 필드 정오표 분리·종료 코드 계약·기대값 갱신 8건·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R5-PILOT-015"`
- `pilot_id`: `"IAAS-BRIDGE-01-R5-PILOT-015"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R5"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-da09e73c1a349a759abaabb315400cac"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `6` (BRIDGE-01 스레드 — Handover v14.4 `FAIL` 이후 R5 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R5 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **5개 항목** 배열 — `REB5-N02`, `REB5-N01`, `REB5-OBS-01`, `REB5-OBS-02`, `REB5-OBS-03`. 각 원소: `{"id": "REB5-N02", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 204, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_190_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (204 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 3, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 3건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `file_object_ownership_cleanup_review`, `guarded_replace_ownership_review`, `approval_link_equal_timestamp_order_review`, `final_acceptance_cross_verification_review`, `post_commit_reread_state_separation_review`, `r4_counterexample_field_errata_review`, `legacy_test_description_currentness_review`, `synthetic_pipeline_r5_review`, `preservation_and_incident_record_review`, `regression_and_trace_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r5/00-BRIDGE-01-R5-REPORT.md`, `bridge-01-r5/test-results.json`, `bridge-01-r5/bridge_output_guard.py`, `bridge-01-r5/bridge_phase_evidence.py`, `bridge-01-r5/bridge_approval.py`, `bridge-01-r5/bridge_ledger.py`, `bridge-01-r5/bridge_pipeline.py`, `bridge-01-r5/bridge_boundary.py`, `bridge-01-r5/bridge_dependency_manifest.py`, `bridge-01-r5/execution-input-manifest.json`, `bridge-01-r5/pre-fix-counterexamples-r5.json`, `bridge-01-r5/r4-counterexample-field-errata.json`, `bridge-01-r5/synthetic-pipeline-trial.json`, `bridge-01-r5/preservation-comparison.json`, `bridge-01-r5/post-validation.json` 등). 최소한 `REQUEST`와 `bridge-01-r5/00-BRIDGE-01-R5-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T10:30:00Z`)
- (권장, 선택) `track_review`(R5-A~R5-D), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R5-PILOT-015",
  "pilot_id": "IAAS-BRIDGE-01-R5-PILOT-015",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R5",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-da09e73c1a349a759abaabb315400cac",
  "round": 6,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB5-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB5-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB5-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB5-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB5-OBS-03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 204,
    "verified_pass": 204,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_190_ids_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 3,
    "verified_reproduced": 3,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "file_object_ownership_cleanup_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "guarded_replace_ownership_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "approval_link_equal_timestamp_order_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "final_acceptance_cross_verification_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "post_commit_reread_state_separation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r4_counterexample_field_errata_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "legacy_test_description_currentness_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r5_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "regression_and_trace_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r5/00-BRIDGE-01-R5-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T10:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all40.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
